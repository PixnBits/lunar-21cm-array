"""Inter-cluster scaling of the P32 21 cm power-spectrum noise.

This study does not change an adopted decision. It does not close issues
#4, #10, or #13.

D2n is the core-only thermal noise from Koopmans et al. 2015 eq. 5.1, as
implemented by sim.pathfinder_ref.power_spectrum_noise_mk2. That expression
is proportional to T_sys^2 / (n_core * A_eff**1.5) and to 1 / T_int. The
noise core of one P32 is 24 elements. Halo elements are counted in the
element total, the baseline totals, and the correlator, and they are left
out of D2n. Total elements are 32 * N_c.

Three architectures:

1. incoherent_ps_average. Each cluster correlates its own elements and
   forms its own power spectrum. Averaging N_c independent spectra reduces
   the K15 noise amplitude as 1/sqrt(N_c). Local baselines = N_c * 496.
   The correlator load is N_c times one P32 correlator.

2. coherent_visibility_stack. Each cluster still correlates locally.
   Identical redundant baselines are averaged as visibilities before the
   power spectrum. Visibility variance falls as 1/N_c, and D2n is taken
   proportional to that variance, so D2n falls as 1/N_c. The clusters are
   assumed identical, the redundant baselines perfectly aligned, and the
   inter-cluster calibration loss zero. Local baselines = N_c * 496.
   Distinct redundant copies = N_c.

3. full_coherent_compact_core. All 32 * N_c elements are correlated.
   The clusters are tiled into one filled compact core at the same 17 m
   spacing and the same core/halo fraction, so the noise core is
   24 * N_c. The pathfinder formula then scales D2n as 1/N_c. Total
   baselines = N(N-1)/2 with N = 32 * N_c. The correlator rate is
   correlator_mbit_s(N), which scales as O(N^2). Separated clusters would
   add long baselines at other k and would not necessarily increase
   redundancy at k = 0.1 Mpc^-1. That layout is not modeled here.

Single-frequency element inputs only: baseline_point and one cached
solve_drive. Do not sweep the spectrum and do not search for resonance.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from sim.delivery_relay import (
    ALLOWANCE_CASES_KG,
    N_ELEMENTS,
    STARSHIP_CAPACITY_T,
    check_dec005_battery,
    cluster_mass_kg,
    landing_count,
    mass_cases,
    scale_rows,
)
from sim.dipole_em_fullwave import (
    HEIGHT_BASELINE_M,
    N_BASELINE,
    _metrics,
    baseline_point,
    baseline_stack,
    solve_drive,
)
from sim.dipole_regolith import EPS_FARSIDE, FRONT_HIGH_Z, build_row, require_option
from sim.night_power_sizing import NIGHT_HOURS_EQUATORIAL
from sim.pathfinder_ref import (
    A_EFF_M2,
    B_PS_HZ,
    CONFIGURATIONS,
    D2S_MK2,
    K_PER_MPC,
    SPACING_M,
    T_INT_S,
    Z_EVAL,
    correlator_mbit_s,
    evaluate_reference,
    format_fixed,
    format_sci,
    observed_frequency_hz,
    point_source_rms_mjy,
    power_spectrum_noise_mk2,
    shared_evaluation,
)

CSV_NAME = "intercluster_scaling_v1.csv"
MD_NAME = "intercluster_scaling_v1.md"
DOC_NAME = "intercluster-scaling-v1.md"

INCOHERENT = "incoherent_ps_average"
VISIBILITY = "coherent_visibility_stack"
COMPACT = "full_coherent_compact_core"
ARCHITECTURES: tuple[str, ...] = (INCOHERENT, VISIBILITY, COMPACT)

PLACEHOLDER = "dec005_placeholder"
FULLWAVE = "package1_fullwave"
ANALYTIC_E1 = "dec008_e1"

GRID_N: tuple[int, ...] = (1, 10, 100, 1000)
INTEGRATION_H: tuple[float, ...] = (1000.0, 5000.0, 10000.0)
THRESHOLDS: tuple[tuple[str, float], ...] = (("snr_1", 1.0), ("snr_5", 0.2))
RELATIVE_TOLERANCE = 1.0e-12

CSV_HEADERS: tuple[str, ...] = (
    "architecture",
    "element_baseline",
    "t_int_h",
    "t_int_s",
    "lunar_nights",
    "row_kind",
    "ratio_limit",
    "n_clusters",
    "n_elements",
    "core_noise_count",
    "local_baselines",
    "redundant_copies",
    "full_baselines",
    "d2n_mk2",
    "d2n_over_d2s",
    "snr",
    "correlator_mbit_s",
    "correlator_load_relative",
    "mass_low_kg",
    "mass_high_kg",
    "landings_low_100t",
    "landings_high_100t",
)


def _require_anchors() -> tuple[int, int, int]:
    if Z_EVAL != 51.0 or K_PER_MPC != 0.1 or B_PS_HZ != 10.0e6:
        raise RuntimeError("pathfinder frequency anchors changed")
    if T_INT_S != 1000.0 * 3600.0 or A_EFF_M2 != 30.0 or SPACING_M != 17.0:
        raise RuntimeError("pathfinder sensitivity anchors changed")
    if D2S_MK2 != 0.44:
        raise RuntimeError("D2s is not 0.44 mK^2")
    if STARSHIP_CAPACITY_T != 100.0:
        raise RuntimeError("Starship capacity is not 100 t")
    if NIGHT_HOURS_EQUATORIAL != 354.0:
        raise RuntimeError("equatorial night is not 354 h")
    if 0.0 not in ALLOWANCE_CASES_KG or 500.0 not in ALLOWANCE_CASES_KG:
        raise RuntimeError("delivery allowance cases are not 0 kg and 500 kg")
    matches = [item for item in CONFIGURATIONS if item.name == "P32"]
    if len(matches) != 1:
        raise RuntimeError("CONFIGURATIONS must contain one P32")
    layout = matches[0]
    n_core = layout.nx * layout.ny
    n_halo = layout.n_halo
    n_total = n_core + n_halo
    if n_core != 24 or n_halo != 8 or n_total != 32 or N_ELEMENTS != 32:
        raise RuntimeError("P32 is not 24 core elements plus 8 halo elements")
    if N_BASELINE != 25:
        raise RuntimeError("Package 1 baseline segment count is not 25")
    return n_core, n_halo, n_total


def _integration_s(hours: float) -> float:
    if hours == 1000.0:
        return T_INT_S
    return hours * 3600.0


def _noise(
    tsys_k: float,
    a_eff_m2: float,
    n_core: int,
    integration_s: float,
    wavelength_m: float,
    dc_mpc: float,
    ddc_mpc: float,
) -> float:
    """K15 eq. 5.1 through power_spectrum_noise_mk2. Proportional to 1/n_core."""
    return power_spectrum_noise_mk2(
        tsys_k,
        B_PS_HZ,
        integration_s,
        a_eff_m2,
        n_core,
        SPACING_M,
        wavelength_m,
        dc_mpc,
        ddc_mpc,
        K_PER_MPC,
    )


def _scaled_noise(
    architecture: str,
    d2n_one: float,
    n_clusters: int,
    tsys_k: float,
    a_eff_m2: float,
    n_core: int,
    integration_s: float,
    wavelength_m: float,
    dc_mpc: float,
    ddc_mpc: float,
) -> float:
    """Apply one of the three stated laws. Does not iterate over clusters.

    Incoherent averaging reduces the noise amplitude as 1/sqrt(N_c).
    Visibility stacking reduces it as 1/N_c because D2n is taken
    proportional to visibility variance. The compact core evaluates the
    same formula at n_core * N_c, which is the 1/N_c law.
    """
    if n_clusters <= 0:
        raise ValueError("n_clusters must be positive")
    if architecture == INCOHERENT:
        return d2n_one / math.sqrt(n_clusters)
    if architecture == VISIBILITY:
        return d2n_one / n_clusters
    if architecture == COMPACT:
        return _noise(
            tsys_k,
            a_eff_m2,
            n_core * n_clusters,
            integration_s,
            wavelength_m,
            dc_mpc,
            ddc_mpc,
        )
    raise ValueError(f"unknown architecture {architecture}")


def _threshold_count(
    architecture: str,
    d2n_one: float,
    ratio_limit: float,
    tsys_k: float,
    a_eff_m2: float,
    n_core: int,
    integration_s: float,
    wavelength_m: float,
    dc_mpc: float,
    ddc_mpc: float,
) -> int:
    """Smallest positive integer N_c with D2n/D2s <= ratio_limit.

    The guess is the closed-form inverse. At most a few integers are then
    checked, so a binary boundary cannot walk the count.
    """
    if ratio_limit <= 0.0:
        raise ValueError("ratio_limit must be positive")
    ceiling = ratio_limit * D2S_MK2
    if d2n_one <= ceiling:
        guess = 1
    else:
        required = d2n_one / ceiling
        if architecture == INCOHERENT:
            required = required ** 2
        guess = max(1, int(math.ceil(required - 1.0e-9)))

    def meets(count: int) -> bool:
        noise = _scaled_noise(
            architecture,
            d2n_one,
            count,
            tsys_k,
            a_eff_m2,
            n_core,
            integration_s,
            wavelength_m,
            dc_mpc,
            ddc_mpc,
        )
        return noise / D2S_MK2 <= ratio_limit

    raised = 0
    while not meets(guess):
        guess += 1
        raised += 1
        if raised > 4:
            raise RuntimeError("threshold correction exceeded a few integers")
    lowered = 0
    while guess > 1 and meets(guess - 1):
        guess -= 1
        lowered += 1
        if lowered > 4:
            raise RuntimeError("threshold correction exceeded a few integers")
    return guess


@dataclass(frozen=True)
class ElementBaseline:
    name: str
    title: str
    a_eff_m2: float
    tsys_k: float
    t_antenna_k: float | None
    t_receiver_k: float | None
    ds_mjy: float
    height_m: float | None
    placement: str
    noise_factor: float


@dataclass(frozen=True)
class ScalingRow:
    architecture: str
    element_baseline: str
    t_int_h: float
    t_int_s: float
    lunar_nights: float
    row_kind: str
    ratio_limit: float | None
    n_clusters: int
    n_elements: int
    core_noise_count: int
    local_baselines: int | None
    redundant_copies: int | None
    full_baselines: int | None
    d2n_mk2: float
    d2n_over_d2s: float
    snr: float
    correlator_mbit_s: float
    correlator_load_relative: float
    mass_low_kg: float
    mass_high_kg: float
    landings_low_100t: int
    landings_high_100t: int


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class Study:
    rows: tuple[ScalingRow, ...]
    baselines: tuple[ElementBaseline, ...]
    checks: tuple[Check, ...]
    frequency_hz: float
    wavelength_m: float
    tsys_sky_k: float
    dc_mpc: float
    ddc_mpc: float
    p32_d2n_mk2: float
    p32_ratio: float
    p32_ds_mjy: float
    rate_p32_mbit_s: float
    n_core: int
    n_total: int

    @property
    def sane(self) -> bool:
        return bool(self.checks) and all(item.passed for item in self.checks)


def _element_baselines(
    frequency_hz: float,
    tsys_sky_k: float,
    n_total: int,
) -> tuple[ElementBaseline, ...]:
    """Three element inputs. Package 1 uses one cached drive at z = 51."""
    placeholder_ds = point_source_rms_mjy(tsys_sky_k, A_EFF_M2, n_total, B_PS_HZ, T_INT_S)
    placeholder = ElementBaseline(
        name=PLACEHOLDER,
        title="DEC-005 placeholder",
        a_eff_m2=A_EFF_M2,
        tsys_k=tsys_sky_k,
        t_antenna_k=None,
        t_receiver_k=None,
        ds_mjy=placeholder_ds,
        height_m=None,
        placement="area placeholder",
        noise_factor=tsys_sky_k**2 / A_EFF_M2**1.5,
    )

    # baseline_point caches the drive. The following solve_drive is that cache.
    point = baseline_point(frequency_hz, n_seg=N_BASELINE)
    drive = solve_drive(
        frequency_hz,
        baseline_stack(),
        n_seg=N_BASELINE,
        with_pattern=True,
    )
    _gain, area, _peak, antenna, referred, _divider, _flag, sensitivity = _metrics(drive)
    if area != point.a_eff_sky_m2 or sensitivity != point.ds_fullwave_mjy:
        raise RuntimeError("Package 1 metrics do not match baseline_point")
    if drive.n_seg != N_BASELINE or drive.stack.height_m != HEIGHT_BASELINE_M:
        raise RuntimeError("Package 1 drive is not the N=25 baseline stack")
    fullwave_tsys = antenna + referred
    fullwave = ElementBaseline(
        name=FULLWAVE,
        title="Package 1 full-wave",
        a_eff_m2=area,
        tsys_k=fullwave_tsys,
        t_antenna_k=antenna,
        t_receiver_k=referred,
        ds_mjy=sensitivity,
        height_m=drive.stack.height_m,
        placement="elevated above a flat interface",
        noise_factor=fullwave_tsys**2 / area**1.5,
    )

    analytic = build_row(require_option("E1"), FRONT_HIGH_Z, EPS_FARSIDE, frequency_hz)
    if analytic.t_rx_ref_k is None or analytic.ds_highz_eta1_lower_mjy is None:
        raise RuntimeError("E1 high-Z temperature or sensitivity is missing")
    e1_tsys = analytic.t_a_lower_k + analytic.t_rx_ref_k
    e1_area = analytic.a_match_sky_lower_m2
    analytic_e1 = ElementBaseline(
        name=ANALYTIC_E1,
        title="DEC-008 analytic E1",
        a_eff_m2=e1_area,
        tsys_k=e1_tsys,
        t_antenna_k=analytic.t_a_lower_k,
        t_receiver_k=analytic.t_rx_ref_k,
        ds_mjy=analytic.ds_highz_eta1_lower_mjy,
        height_m=analytic.height_m,
        placement="surface-laid",
        noise_factor=e1_tsys**2 / e1_area**1.5,
    )
    return (placeholder, fullwave, analytic_e1)


def _cargo(n_clusters: int, battery_low: float, battery_high: float) -> tuple[float, float, int, int]:
    mass_low = cluster_mass_kg(n_clusters, battery_low, 0.0, "per_cluster")[3]
    mass_high = cluster_mass_kg(n_clusters, battery_high, 500.0, "per_cluster")[3]
    return (
        mass_low,
        mass_high,
        landing_count(mass_low, STARSHIP_CAPACITY_T),
        landing_count(mass_high, STARSHIP_CAPACITY_T),
    )


def _select(rows: Sequence[ScalingRow], **wanted: object) -> list[ScalingRow]:
    found: list[ScalingRow] = []
    for row in rows:
        if all(getattr(row, key) == value for key, value in wanted.items()):
            found.append(row)
    return found


def _one(rows: Sequence[ScalingRow], **wanted: object) -> ScalingRow:
    found = _select(rows, **wanted)
    if len(found) != 1:
        raise RuntimeError(f"expected one scaling row for {wanted}, found {len(found)}")
    return found[0]


def _build_rows(
    baselines: Sequence[ElementBaseline],
    n_core: int,
    n_total: int,
    wavelength_m: float,
    dc_mpc: float,
    ddc_mpc: float,
    rate_p32: float,
) -> tuple[ScalingRow, ...]:
    battery_low, battery_high = check_dec005_battery()
    local_one = n_total * (n_total - 1) // 2
    cargo_cache: dict[int, tuple[float, float, int, int]] = {}
    rows: list[ScalingRow] = []
    for architecture in ARCHITECTURES:
        for baseline in baselines:
            for hours in INTEGRATION_H:
                seconds = _integration_s(hours)
                nights = hours / NIGHT_HOURS_EQUATORIAL
                d2n_one = _noise(
                    baseline.tsys_k,
                    baseline.a_eff_m2,
                    n_core,
                    seconds,
                    wavelength_m,
                    dc_mpc,
                    ddc_mpc,
                )
                planned: list[tuple[str, int, float | None]] = [
                    ("grid", count, None) for count in GRID_N
                ]
                for kind, limit in THRESHOLDS:
                    count = _threshold_count(
                        architecture,
                        d2n_one,
                        limit,
                        baseline.tsys_k,
                        baseline.a_eff_m2,
                        n_core,
                        seconds,
                        wavelength_m,
                        dc_mpc,
                        ddc_mpc,
                    )
                    planned.append((kind, count, limit))
                for kind, count, limit in planned:
                    if count not in cargo_cache:
                        cargo_cache[count] = _cargo(count, battery_low, battery_high)
                    mass_low, mass_high, land_low, land_high = cargo_cache[count]
                    n_elements = n_total * count
                    if architecture == COMPACT:
                        local_baselines = None
                        copies = None
                        full_baselines = n_elements * (n_elements - 1) // 2
                        core_noise = n_core * count
                        rate = correlator_mbit_s(n_elements)
                        relative = rate / rate_p32
                    else:
                        local_baselines = count * local_one
                        copies = count if architecture == VISIBILITY else None
                        full_baselines = None
                        core_noise = n_core
                        rate = count * rate_p32
                        relative = float(count)
                    d2n = _scaled_noise(
                        architecture,
                        d2n_one,
                        count,
                        baseline.tsys_k,
                        baseline.a_eff_m2,
                        n_core,
                        seconds,
                        wavelength_m,
                        dc_mpc,
                        ddc_mpc,
                    )
                    rows.append(
                        ScalingRow(
                            architecture=architecture,
                            element_baseline=baseline.name,
                            t_int_h=hours,
                            t_int_s=seconds,
                            lunar_nights=nights,
                            row_kind=kind,
                            ratio_limit=limit,
                            n_clusters=count,
                            n_elements=n_elements,
                            core_noise_count=core_noise,
                            local_baselines=local_baselines,
                            redundant_copies=copies,
                            full_baselines=full_baselines,
                            d2n_mk2=d2n,
                            d2n_over_d2s=d2n / D2S_MK2,
                            snr=D2S_MK2 / d2n,
                            correlator_mbit_s=rate,
                            correlator_load_relative=relative,
                            mass_low_kg=mass_low,
                            mass_high_kg=mass_high,
                            landings_low_100t=land_low,
                            landings_high_100t=land_high,
                        )
                    )
    return tuple(rows)


def _check_identity(rows: Sequence[ScalingRow], p32_d2n: float, p32_ratio: float) -> Check:
    matched = _select(
        rows,
        row_kind="grid",
        n_clusters=1,
        element_baseline=PLACEHOLDER,
        t_int_h=1000.0,
    )
    passed = len(matched) == len(ARCHITECTURES)
    for row in matched:
        if row.d2n_mk2 != p32_d2n or row.d2n_over_d2s != p32_ratio:
            passed = False
    detail = (
        "N_c = 1, DEC-005 placeholder, 1000 h, every architecture: "
        f"D2n/D2s = {p32_ratio} ({format_sci(p32_ratio)}), equal to "
        "evaluate_reference() P32 (calculated)."
    )
    return Check("p32_identity", passed, detail)


def _check_mass(rows: Sequence[ScalingRow]) -> Check:
    battery_low, battery_high = check_dec005_battery()
    cases = {(item.battery_name, item.allowance_kg): item for item in mass_cases()}
    scales = {
        (item.n_clusters, item.battery_name, item.allowance_kg, item.deployer_mode): item
        for item in scale_rows()
    }
    literals = {
        1: (755.8592481203008, 1, 2593.5284210526315, 1),
        10: (7558.592481203007, 1, 25935.284210526315, 1),
        100: (75585.92481203008, 1, 259352.84210526317, 3),
    }
    passed = True
    seen: set[int] = set()
    for row in rows:
        mass_low, mass_high, land_low, land_high = _cargo(
            row.n_clusters, battery_low, battery_high
        )
        if (
            row.mass_low_kg != mass_low
            or row.mass_high_kg != mass_high
            or row.landings_low_100t != land_low
            or row.landings_high_100t != land_high
        ):
            passed = False
        known = literals.get(row.n_clusters)
        if known is not None and (
            row.mass_low_kg != known[0]
            or row.landings_low_100t != known[1]
            or row.mass_high_kg != known[2]
            or row.landings_high_100t != known[3]
        ):
            passed = False
        if row.n_clusters == 1:
            low_case = cases[("low", 0.0)]
            high_case = cases[("high", 500.0)]
            if row.mass_low_kg != low_case.total_kg or row.mass_high_kg != high_case.total_kg:
                passed = False
        if row.n_clusters in (10, 100):
            low_scale = scales[(row.n_clusters, "low", 0.0, "per_cluster")]
            high_scale = scales[(row.n_clusters, "high", 500.0, "per_cluster")]
            if (
                row.mass_low_kg != low_scale.total_kg
                or row.landings_low_100t != low_scale.landings_100t
                or row.mass_high_kg != high_scale.total_kg
                or row.landings_high_100t != high_scale.landings_100t
            ):
                passed = False
        seen.add(row.n_clusters)
    if not {1, 10, 100} <= seen:
        passed = False
    detail = (
        "Per-cluster margined mass and 100 t landings at N_c = 1, 10, and 100 "
        "match mass_cases, scale_rows, cluster_mass_kg, and landing_count "
        "(calculated). Low/high at one cluster: "
        f"{format_fixed(literals[1][0], 4)} kg / {literals[1][1]} landing and "
        f"{format_fixed(literals[1][2], 4)} kg / {literals[1][3]} landing."
    )
    return Check("mass_landing_identity", passed, detail)


def _unique_by_count(rows: Sequence[ScalingRow]) -> list[ScalingRow] | None:
    by_count: dict[int, ScalingRow] = {}
    for row in rows:
        prior = by_count.get(row.n_clusters)
        if prior is None:
            by_count[row.n_clusters] = row
            continue
        if prior.d2n_mk2 != row.d2n_mk2 or prior.d2n_over_d2s != row.d2n_over_d2s:
            return None
    return [by_count[count] for count in sorted(by_count)]


def _check_monotone_count(rows: Sequence[ScalingRow]) -> Check:
    passed = True
    seen = 0
    for architecture in ARCHITECTURES:
        for baseline in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1):
            for hours in INTEGRATION_H:
                group = _select(
                    rows,
                    architecture=architecture,
                    element_baseline=baseline,
                    t_int_h=hours,
                )
                ordered = _unique_by_count(group)
                if ordered is None or len(ordered) < 2:
                    passed = False
                    continue
                seen += 1
                for left, right in zip(ordered, ordered[1:]):
                    if not right.d2n_over_d2s < left.d2n_over_d2s:
                        passed = False
    if seen != len(ARCHITECTURES) * 3 * len(INTEGRATION_H):
        passed = False
    detail = (
        "D2n/D2s is strictly decreasing in N_c for every architecture, element "
        "baseline, and integration time, on the grid counts and the threshold "
        "counts (calculated)."
    )
    return Check("monotone_nc", passed, detail)


def _check_monotone_time(rows: Sequence[ScalingRow]) -> Check:
    passed = True
    for architecture in ARCHITECTURES:
        for baseline in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1):
            for count in GRID_N:
                group = _select(
                    rows,
                    architecture=architecture,
                    element_baseline=baseline,
                    row_kind="grid",
                    n_clusters=count,
                )
                ordered = sorted(group, key=lambda item: item.t_int_h)
                if [item.t_int_h for item in ordered] != list(INTEGRATION_H):
                    passed = False
                    continue
                for left, right in zip(ordered, ordered[1:]):
                    if not right.d2n_over_d2s < left.d2n_over_d2s:
                        passed = False
            for kind, _limit in THRESHOLDS:
                counts = [
                    _one(
                        rows,
                        architecture=architecture,
                        element_baseline=baseline,
                        t_int_h=hours,
                        row_kind=kind,
                    ).n_clusters
                    for hours in INTEGRATION_H
                ]
                if not (counts[0] > counts[1] > counts[2]):
                    passed = False
    detail = (
        "D2n/D2s is strictly decreasing from 1000 h to 5000 h to 10000 h at "
        "each grid N_c (calculated). The integer SNR threshold also falls as "
        "the integration time rises."
    )
    return Check("monotone_tint", passed, detail)


def _check_thresholds(
    rows: Sequence[ScalingRow],
    baselines: Sequence[ElementBaseline],
    n_core: int,
    wavelength_m: float,
    dc_mpc: float,
    ddc_mpc: float,
) -> Check:
    by_name = {item.name: item for item in baselines}
    passed = True
    checked = 0
    for row in rows:
        if row.row_kind not in {"snr_1", "snr_5"}:
            continue
        checked += 1
        limit = 1.0 if row.row_kind == "snr_1" else 0.2
        if row.ratio_limit != limit or row.d2n_over_d2s > limit:
            passed = False
            continue
        baseline = by_name[row.element_baseline]
        d2n_one = _noise(
            baseline.tsys_k,
            baseline.a_eff_m2,
            n_core,
            row.t_int_s,
            wavelength_m,
            dc_mpc,
            ddc_mpc,
        )
        again = _scaled_noise(
            row.architecture,
            d2n_one,
            row.n_clusters,
            baseline.tsys_k,
            baseline.a_eff_m2,
            n_core,
            row.t_int_s,
            wavelength_m,
            dc_mpc,
            ddc_mpc,
        )
        if again != row.d2n_mk2 or again / D2S_MK2 > limit:
            passed = False
        if row.n_clusters == 1:
            continue
        previous = _scaled_noise(
            row.architecture,
            d2n_one,
            row.n_clusters - 1,
            baseline.tsys_k,
            baseline.a_eff_m2,
            n_core,
            row.t_int_s,
            wavelength_m,
            dc_mpc,
            ddc_mpc,
        )
        if previous / D2S_MK2 <= limit:
            passed = False
    expected = len(ARCHITECTURES) * len(baselines) * len(INTEGRATION_H) * len(THRESHOLDS)
    if checked != expected:
        passed = False
    detail = (
        f"{checked} threshold rows meet D2n/D2s <= 1 (SNR = 1) or "
        "D2n/D2s <= 0.2 (SNR = 5). The previous integer fails that inequality "
        "(calculated). No threshold in this grid is N_c = 1."
    )
    return Check("threshold_inequality", passed, detail)


def _check_architectures(rows: Sequence[ScalingRow], rate_p32: float) -> Check:
    passed = True
    for baseline in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1):
        for hours in INTEGRATION_H:
            for count in GRID_N:
                trio = {
                    architecture: _one(
                        rows,
                        architecture=architecture,
                        element_baseline=baseline,
                        t_int_h=hours,
                        row_kind="grid",
                        n_clusters=count,
                    )
                    for architecture in ARCHITECTURES
                }
                incoherent = trio[INCOHERENT]
                visibility = trio[VISIBILITY]
                compact = trio[COMPACT]
                local_expected = count * (32 * 31 // 2)
                if incoherent.local_baselines != local_expected:
                    passed = False
                if visibility.local_baselines != local_expected or visibility.redundant_copies != count:
                    passed = False
                if incoherent.redundant_copies is not None or incoherent.full_baselines is not None:
                    passed = False
                if visibility.full_baselines is not None:
                    passed = False
                if compact.local_baselines is not None or compact.redundant_copies is not None:
                    passed = False
                if compact.n_elements != 32 * count:
                    passed = False
                if compact.full_baselines != compact.n_elements * (compact.n_elements - 1) // 2:
                    passed = False
                if compact.core_noise_count != 24 * count:
                    passed = False
                if incoherent.core_noise_count != 24 or visibility.core_noise_count != 24:
                    passed = False
                if count == 1:
                    if not (incoherent.d2n_mk2 == visibility.d2n_mk2 == compact.d2n_mk2):
                        passed = False
                    if not (
                        incoherent.correlator_mbit_s
                        == visibility.correlator_mbit_s
                        == compact.correlator_mbit_s
                        == rate_p32
                    ):
                        passed = False
                else:
                    if not (
                        incoherent.d2n_over_d2s > visibility.d2n_over_d2s
                        and incoherent.d2n_over_d2s > compact.d2n_over_d2s
                    ):
                        passed = False
                    if compact.full_baselines == incoherent.local_baselines:
                        passed = False
                    if not compact.correlator_mbit_s > incoherent.correlator_mbit_s:
                        passed = False
                if not math.isclose(
                    visibility.d2n_over_d2s,
                    compact.d2n_over_d2s,
                    rel_tol=RELATIVE_TOLERANCE,
                    abs_tol=0.0,
                ):
                    passed = False
                if incoherent.correlator_mbit_s != visibility.correlator_mbit_s:
                    passed = False
                if incoherent.correlator_load_relative != float(count):
                    passed = False
                if visibility.correlator_load_relative != float(count):
                    passed = False
            for kind, _limit in THRESHOLDS:
                visibility = _one(
                    rows,
                    architecture=VISIBILITY,
                    element_baseline=baseline,
                    t_int_h=hours,
                    row_kind=kind,
                )
                compact = _one(
                    rows,
                    architecture=COMPACT,
                    element_baseline=baseline,
                    t_int_h=hours,
                    row_kind=kind,
                )
                incoherent = _one(
                    rows,
                    architecture=INCOHERENT,
                    element_baseline=baseline,
                    t_int_h=hours,
                    row_kind=kind,
                )
                if visibility.n_clusters != compact.n_clusters:
                    passed = False
                if not math.isclose(
                    visibility.d2n_over_d2s,
                    compact.d2n_over_d2s,
                    rel_tol=RELATIVE_TOLERANCE,
                    abs_tol=0.0,
                ):
                    passed = False
                if incoherent.n_clusters <= visibility.n_clusters:
                    passed = False
    detail = (
        "At fixed N_c and integration time, visibility stacking and the compact "
        f"core agree in D2n/D2s to a relative tolerance of {RELATIVE_TOLERANCE:.0e}. "
        "Incoherent averaging is larger for N_c > 1. They coincide at N_c = 1. "
        "Baseline accounting differs: N_c * 496 local baselines, N_c redundant "
        "copies, or N(N-1)/2 full baselines (calculated)."
    )
    return Check("architecture_distinction", passed, detail)


def _check_ordering(rows: Sequence[ScalingRow], baselines: Sequence[ElementBaseline]) -> Check:
    by_name = {item.name: item for item in baselines}
    passed = True
    for architecture in ARCHITECTURES:
        for hours in INTEGRATION_H:
            for count in GRID_N:
                trio = {
                    name: _one(
                        rows,
                        architecture=architecture,
                        element_baseline=name,
                        t_int_h=hours,
                        row_kind="grid",
                        n_clusters=count,
                    )
                    for name in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1)
                }
                if not (
                    trio[PLACEHOLDER].d2n_over_d2s
                    < trio[FULLWAVE].d2n_over_d2s
                    < trio[ANALYTIC_E1].d2n_over_d2s
                ):
                    passed = False
    factor_order = (
        by_name[PLACEHOLDER].noise_factor
        < by_name[FULLWAVE].noise_factor
        < by_name[ANALYTIC_E1].noise_factor
    )
    rms_order = (
        by_name[PLACEHOLDER].ds_mjy
        < by_name[FULLWAVE].ds_mjy
        < by_name[ANALYTIC_E1].ds_mjy
    )
    if not factor_order or not rms_order:
        passed = False
    reference = _one(
        rows,
        architecture=INCOHERENT,
        element_baseline=PLACEHOLDER,
        t_int_h=1000.0,
        row_kind="grid",
        n_clusters=1,
    )
    fullwave = _one(
        rows,
        architecture=INCOHERENT,
        element_baseline=FULLWAVE,
        t_int_h=1000.0,
        row_kind="grid",
        n_clusters=1,
    )
    analytic = _one(
        rows,
        architecture=INCOHERENT,
        element_baseline=ANALYTIC_E1,
        t_int_h=1000.0,
        row_kind="grid",
        n_clusters=1,
    )
    detail = (
        "At equal N_c and integration time the calculated order is placeholder "
        f"< Package 1 < E1. At N_c = 1 and 1000 h the ratios are "
        f"{reference.d2n_over_d2s}, {fullwave.d2n_over_d2s}, and "
        f"{analytic.d2n_over_d2s}. Point-source rms values are "
        f"{format_fixed(by_name[PLACEHOLDER].ds_mjy, 4)}, "
        f"{format_fixed(by_name[FULLWAVE].ds_mjy, 4)}, and "
        f"{format_fixed(by_name[ANALYTIC_E1].ds_mjy, 4)} mJy. "
        "The same order follows from T_sys^2 / A_eff^1.5, which is "
        f"{format_sci(by_name[PLACEHOLDER].noise_factor)}, "
        f"{format_sci(by_name[FULLWAVE].noise_factor)}, and "
        f"{format_sci(by_name[ANALYTIC_E1].noise_factor)} (calculated)."
    )
    return Check("baseline_ordering", passed, detail)


def evaluate_study() -> Study:
    """Build the scaling grid, the SNR thresholds, and the consistency checks."""
    n_core, _n_halo, n_total = _require_anchors()
    sky = shared_evaluation()
    frequency = observed_frequency_hz(Z_EVAL)
    if sky.nu_mhz * 1.0e6 != frequency:
        raise RuntimeError("shared_evaluation frequency does not match z = 51")
    baselines = _element_baselines(frequency, sky.tsys_k, n_total)
    rate_p32 = correlator_mbit_s(n_total)
    rows = _build_rows(
        baselines,
        n_core,
        n_total,
        sky.wavelength_m,
        sky.dc_mpc,
        sky.ddc_mpc,
        rate_p32,
    )
    _ref_sky, ref_rows = evaluate_reference()
    p32 = next(item for item in ref_rows if item.config.name == "P32")
    checks = (
        _check_identity(rows, p32.d2n_mk2, p32.d2n_over_d2s),
        _check_mass(rows),
        _check_monotone_count(rows),
        _check_monotone_time(rows),
        _check_thresholds(rows, baselines, n_core, sky.wavelength_m, sky.dc_mpc, sky.ddc_mpc),
        _check_architectures(rows, rate_p32),
        _check_ordering(rows, baselines),
    )
    return Study(
        rows=rows,
        baselines=baselines,
        checks=checks,
        frequency_hz=frequency,
        wavelength_m=sky.wavelength_m,
        tsys_sky_k=sky.tsys_k,
        dc_mpc=sky.dc_mpc,
        ddc_mpc=sky.ddc_mpc,
        p32_d2n_mk2=p32.d2n_mk2,
        p32_ratio=p32.d2n_over_d2s,
        p32_ds_mjy=p32.ds_mjy,
        rate_p32_mbit_s=rate_p32,
        n_core=n_core,
        n_total=n_total,
    )


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _fmt_e6(value: float) -> str:
    return format(value, ".6e")


def _fmt_kg(value: float) -> str:
    if abs(value) >= 1.0e11:
        return format_sci(value)
    return format_fixed(value, 4)


def _fmt_rate(value: float) -> str:
    if abs(value) >= 1.0e6:
        return format_sci(value)
    return format_fixed(value, 6)


def _fmt_load(value: float) -> str:
    if 0.0 < value < 2.0**53 and value == math.floor(value):
        return str(int(value))
    if abs(value) >= 1.0e6:
        return format_sci(value)
    return format_fixed(value, 6)


def _na_int(value: int | None) -> str:
    if value is None:
        return "na"
    return str(value)


def _csv_opt_int(value: int | None) -> str:
    if value is None:
        return ""
    return str(value)


def _csv_opt_float(value: float | None) -> str:
    if value is None:
        return ""
    return repr(value)


def render_csv(study: Study) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADERS)
    for row in study.rows:
        cells = (
            row.architecture,
            row.element_baseline,
            repr(row.t_int_h),
            repr(row.t_int_s),
            repr(row.lunar_nights),
            row.row_kind,
            _csv_opt_float(row.ratio_limit),
            str(row.n_clusters),
            str(row.n_elements),
            str(row.core_noise_count),
            _csv_opt_int(row.local_baselines),
            _csv_opt_int(row.redundant_copies),
            _csv_opt_int(row.full_baselines),
            repr(row.d2n_mk2),
            repr(row.d2n_over_d2s),
            repr(row.snr),
            repr(row.correlator_mbit_s),
            repr(row.correlator_load_relative),
            repr(row.mass_low_kg),
            repr(row.mass_high_kg),
            str(row.landings_low_100t),
            str(row.landings_high_100t),
        )
        if len(cells) != len(CSV_HEADERS):
            raise RuntimeError("CSV row width does not match the header")
        writer.writerow(cells)
    return buffer.getvalue()


def _baseline_table(study: Study) -> str:
    body = []
    for item in study.baselines:
        if item.t_antenna_k is None or item.t_receiver_k is None:
            temperatures = "sky Tsys only"
        else:
            temperatures = (
                f"{format_fixed(item.t_antenna_k, 4)} + {format_fixed(item.t_receiver_k, 4)}"
            )
        height = "na" if item.height_m is None else format_fixed(item.height_m, 2)
        body.append(
            (
                item.title,
                item.name,
                format_fixed(item.a_eff_m2, 6),
                format_fixed(item.tsys_k, 4),
                temperatures,
                format_fixed(item.ds_mjy, 4),
                format_sci(item.noise_factor),
                height,
                item.placement,
            )
        )
    return _table(
        (
            "Element baseline",
            "Key",
            "A_eff (m^2)",
            "T_sys (K)",
            "T_A + T_rx (K)",
            "P32 dS (mJy)",
            "T_sys^2/A_eff^1.5",
            "h (m)",
            "Placement",
        ),
        body,
    )


def _constants_table(study: Study) -> str:
    return _table(
        ("Item", "Value", "Unit", "Label"),
        (
            ("Redshift", format_fixed(Z_EVAL, 0), "1", "planning estimate"),
            ("Observed frequency", format_fixed(study.frequency_hz / 1.0e6, 6), "MHz", "calculated"),
            ("Wavelength", format_fixed(study.wavelength_m, 6), "m", "calculated"),
            ("Sky Tsys", format_fixed(study.tsys_sky_k, 4), "K", "calculated"),
            ("Comoving distance Dc", format_fixed(study.dc_mpc, 6), "Mpc", "calculated"),
            ("Comoving depth dDc", format_fixed(study.ddc_mpc, 6), "Mpc", "calculated"),
            ("k", format_fixed(K_PER_MPC, 1), "Mpc^-1", "planning estimate"),
            ("Bandwidth", format_fixed(B_PS_HZ / 1.0e6, 0), "MHz", "planning estimate, published"),
            ("Spacing", format_fixed(SPACING_M, 0), "m", "planning estimate"),
            ("D2s", format_fixed(D2S_MK2, 2), "mK^2", "calculated, published"),
            ("P32 D2n", format_sci(study.p32_d2n_mk2), "mK^2", "calculated"),
            ("P32 D2n/D2s", format_sci(study.p32_ratio), "1", "calculated"),
            ("P32 correlator", format_fixed(study.rate_p32_mbit_s, 6), "Mbit/s", "calculated"),
            ("Equatorial night", format_fixed(NIGHT_HOURS_EQUATORIAL, 0), "h", "published"),
            ("Starship capacity", format_fixed(STARSHIP_CAPACITY_T, 0), "t", "published"),
        ),
    )


def _nights_table(study: Study) -> str:
    body = []
    approximate = {1000.0: "2.8", 5000.0: "14.1", 10000.0: "28.2"}
    labels = {
        1000.0: "pathfinder baseline; planning estimate, published",
        5000.0: "planning estimate",
        10000.0: "planning estimate",
    }
    seen: list[float] = []
    for row in study.rows:
        if row.t_int_h in seen:
            continue
        seen.append(row.t_int_h)
        body.append(
            (
                format_fixed(row.t_int_h, 0),
                format_fixed(row.lunar_nights, 9),
                format_fixed(row.lunar_nights, 6),
                approximate[row.t_int_h],
                labels[row.t_int_h],
            )
        )
    return _table(
        (
            "T_int (h)",
            "Nights, 9 decimals",
            "Nights, 6 decimals",
            "About",
            "Label",
        ),
        body,
    )


def _grid_table(study: Study) -> str:
    body = []
    for row in study.rows:
        if row.row_kind != "grid":
            continue
        body.append(
            (
                row.architecture,
                row.element_baseline,
                format_fixed(row.t_int_h, 0),
                str(row.n_clusters),
                str(row.n_elements),
                str(row.core_noise_count),
                _na_int(row.local_baselines),
                _na_int(row.redundant_copies),
                _na_int(row.full_baselines),
                format_sci(row.d2n_mk2),
                format_sci(row.d2n_over_d2s),
                format_sci(row.snr),
                _fmt_rate(row.correlator_mbit_s),
                _fmt_load(row.correlator_load_relative),
                _fmt_kg(row.mass_low_kg),
                _fmt_kg(row.mass_high_kg),
                str(row.landings_low_100t),
                str(row.landings_high_100t),
            )
        )
    return _table(
        (
            "Architecture",
            "Baseline",
            "t (h)",
            "N_c",
            "Elements",
            "Core noise",
            "Local bl",
            "Copies",
            "Full bl",
            "D2n",
            "D2n/D2s",
            "SNR",
            "Corr. (Mbit/s)",
            "Rel. load",
            "m low (kg)",
            "m high (kg)",
            "Land low",
            "Land high",
        ),
        body,
    )


def _threshold_table(study: Study, hours: float | None) -> str:
    body = []
    for row in study.rows:
        if row.row_kind not in {"snr_1", "snr_5"}:
            continue
        if hours is not None and row.t_int_h != hours:
            continue
        target = "1" if row.row_kind == "snr_1" else "5"
        body.append(
            (
                row.architecture,
                row.element_baseline,
                format_fixed(row.t_int_h, 0),
                target,
                str(row.n_clusters),
                str(row.n_elements),
                str(row.core_noise_count),
                _fmt_e6(row.d2n_over_d2s),
                _fmt_e6(row.snr),
                _fmt_load(row.correlator_load_relative),
                _fmt_kg(row.mass_low_kg),
                str(row.landings_low_100t),
                _fmt_kg(row.mass_high_kg),
                str(row.landings_high_100t),
            )
        )
    return _table(
        (
            "Architecture",
            "Baseline",
            "t (h)",
            "SNR target",
            "N_c",
            "Elements",
            "Core noise",
            "D2n/D2s",
            "SNR",
            "Rel. load",
            "m low (kg)",
            "Land low",
            "m high (kg)",
            "Land high",
        ),
        body,
    )


def _scale_table(study: Study) -> str:
    body = []
    for count in GRID_N:
        row = _one(
            study.rows,
            architecture=INCOHERENT,
            element_baseline=PLACEHOLDER,
            t_int_h=1000.0,
            row_kind="grid",
            n_clusters=count,
        )
        source = "mass_cases" if count == 1 else "scale_rows" if count in (10, 100) else "cluster_mass_kg"
        body.append(
            (
                str(count),
                _fmt_kg(row.mass_low_kg),
                str(row.landings_low_100t),
                _fmt_kg(row.mass_high_kg),
                str(row.landings_high_100t),
                source,
            )
        )
    return _table(
        ("N_c", "m low (kg)", "Land low", "m high (kg)", "Land high", "Identity"),
        body,
    )


def _correlator_table(study: Study) -> str:
    body = []
    for count in GRID_N:
        local = _one(
            study.rows,
            architecture=INCOHERENT,
            element_baseline=PLACEHOLDER,
            t_int_h=1000.0,
            row_kind="grid",
            n_clusters=count,
        )
        compact = _one(
            study.rows,
            architecture=COMPACT,
            element_baseline=PLACEHOLDER,
            t_int_h=1000.0,
            row_kind="grid",
            n_clusters=count,
        )
        body.append(
            (
                str(count),
                _fmt_rate(local.correlator_mbit_s),
                _fmt_load(local.correlator_load_relative),
                _fmt_rate(compact.correlator_mbit_s),
                _fmt_load(compact.correlator_load_relative),
                _na_int(local.local_baselines),
                _na_int(compact.full_baselines),
            )
        )
    return _table(
        (
            "N_c",
            "Local rate (Mbit/s)",
            "Local load",
            "Compact rate (Mbit/s)",
            "Compact load",
            "Local baselines",
            "Full baselines",
        ),
        body,
    )


def _checks_table(study: Study) -> str:
    body = tuple(
        (item.name, "pass" if item.passed else "fail", item.detail) for item in study.checks
    )
    return _table(("Check", "Status", "Detail"), body)


def _law_paragraph() -> str:
    return (
        "D2n_1 is power_spectrum_noise_mk2 at n_core = 24, s = 17 m, "
        "B = 10 MHz, k = 0.1 Mpc^-1, and the Dc, dDc, and wavelength from "
        "shared_evaluation at z = 51. With Omega = lambda^2 / A_eff, "
        "A_core = n_core s^2, and A_coll = n_core A_eff, "
        "D2n_1 = (2/pi) k^1.5 sqrt(Dc^2 dDc Omega) (T_sys^2 / (B t)) "
        "(A_core A_eff / A_coll^2). That is proportional to "
        "T_sys^2 / (n_core A_eff^1.5 t). "
        "Incoherent average: D2n = D2n_1 / sqrt(N_c). "
        "Visibility stack: D2n = D2n_1 / N_c. "
        "Compact core: the same formula at n_core = 24 N_c, which equals "
        "D2n_1 / N_c. SNR = D2s / D2n with D2s = 0.44 mK^2. "
        "The SNR = 1 threshold is the smallest integer with D2n/D2s <= 1. "
        "The SNR = 5 threshold uses D2n/D2s <= 0.2. "
        "The continuous inverses are N_c = (D2n_1 / (D2s r))^2 for the "
        "incoherent average and N_c = D2n_1 / (D2s r) for the two linear "
        "laws, with r = 1 or r = 0.2, before the integer boundary check."
    )


def render_markdown(study: Study) -> str:
    """Generated tables. The funding narrative is docs/intercluster-scaling-v1.md."""
    lines = [
        "# Inter-cluster 21 cm power-spectrum scaling (v1)",
        "",
        (
            "Calculated quantities use `sim.intercluster_scaling`. Primary inputs "
            "are `sim/pathfinder_ref.py`, `sim/delivery_relay.py`, "
            "`sim/dipole_em_fullwave.py`, and `sim/dipole_regolith.py`. "
            "No quantity in this file is measured. This study does not change "
            "any adopted decision. Issues #4, #10, and #13 remain open. "
            "The Phase-1 rollup is not edited."
        ),
        "",
        "## Laws",
        "",
        _law_paragraph() + " (calculated).",
        "",
        (
            "Core noise count is the n_core argument of the noise formula: 24 "
            "for the incoherent average and the visibility stack, and 24 N_c "
            "for the compact core. The ground core is 24 N_c elements in every "
            "architecture. Total elements are 32 N_c. An `na` cell does not "
            "apply to that architecture."
        ),
        "",
        "## Constants",
        "",
        "Labels apply to the value in that row. Dc and dDc are calculated.",
        "",
        _constants_table(study),
        "",
        "## Element baselines",
        "",
        (
            "The DEC-005 row uses A_eff = 30 m^2 (planning estimate, published) "
            "and the pathfinder sky Tsys (calculated). Package 1 is the cached "
            f"baseline at h = {format_fixed(HEIGHT_BASELINE_M, 2)} m, eps_r = 3, "
            "tan d = 0.005/3, N = 25 (calculated areas and temperatures). "
            "DEC-008 E1 is surface-laid, h = 0 m, with A_match_sky_lower and "
            "high-Z eta = 1 (calculated). E1 and Package 1 are different heights."
        ),
        "",
        _baseline_table(study),
        "",
        "## Lunar nights",
        "",
        (
            "The equatorial night is 354 h (published, `sim.night_power_sizing`). "
            "The quotients below are calculated. Six decimals are half-up. "
            "The one-decimal column is the planning shorthand."
        ),
        "",
        _nights_table(study),
        "",
        "## Grid at 1, 10, 100, and 1000 clusters",
        "",
        (
            "D2n and D2n/D2s in this table are four significant figures "
            "(calculated). Full precision is in the CSV. Mass is the margined "
            "per-cluster delivery total (calculated). Landings use a 100 t "
            "Starship (published capacity; landing count calculated)."
        ),
        "",
        _grid_table(study),
        "",
        "## SNR = 1 and SNR = 5 at 1000 h",
        "",
        (
            "Threshold ratios use six-digit scientific notation so a value just "
            "below the limit remains visible (calculated). Relative load is "
            "the correlator rate divided by one P32 correlator."
        ),
        "",
        _threshold_table(study, 1000.0),
        "",
        "## SNR thresholds at 5000 h and 10000 h",
        "",
        "5000 h and 10000 h are planning estimates. The ratios are calculated.",
        "",
        _threshold_rows_except_1000(study),
        "",
        "## Delivery identity",
        "",
        (
            "Low mass is the low battery and zero allowance. High mass is the "
            "high battery and 500 kg allowance. Deployer mode is per_cluster. "
            "N_c = 1 matches mass_cases. N_c = 10 and 100 match scale_rows. "
            "N_c = 1000 uses the same cluster_mass_kg call (calculated)."
        ),
        "",
        _scale_table(study),
        "",
        "## Correlator",
        "",
        (
            "Local load is N_c times `correlator_mbit_s(32)` (calculated). "
            "Compact load is `correlator_mbit_s(32 N_c)`, which grows as O(N^2) "
            "(calculated). The rate does not depend on the element baseline or "
            "the integration time."
        ),
        "",
        _correlator_table(study),
        "",
        "## Checks",
        "",
        "Every check is required to pass.",
        "",
        _checks_table(study),
        "",
        (
            "Regenerate with `python3 -m sim.intercluster_scaling`. "
            "Foreground wedge, horizon-limit loss, inter-cluster mutual coupling, "
            "site topography, and inter-cluster backhaul mass are outside this model."
        ),
        "",
    ]
    return "\n".join(lines)


def _threshold_rows_except_1000(study: Study) -> str:
    """Threshold table for the two planning-estimate integration times."""
    full = _threshold_table(study, None)
    lines = []
    for index, line in enumerate(full.split("\n")):
        if index < 2:
            lines.append(line)
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) > 2 and cells[2] == "1000":
            continue
        lines.append(line)
    return "\n".join(lines)


def render_funding_report(study: Study | None = None) -> str:
    """Funding-ready narrative. Result tables match render_markdown."""
    result = study if study is not None else evaluate_study()
    by_name = {item.name: item for item in result.baselines}
    placeholder = by_name[PLACEHOLDER]
    fullwave = by_name[FULLWAVE]
    analytic = by_name[ANALYTIC_E1]

    def threshold(architecture: str, baseline: str, hours: float, kind: str) -> ScalingRow:
        return _one(
            result.rows,
            architecture=architecture,
            element_baseline=baseline,
            t_int_h=hours,
            row_kind=kind,
        )

    def grid(architecture: str, baseline: str, hours: float, count: int) -> ScalingRow:
        return _one(
            result.rows,
            architecture=architecture,
            element_baseline=baseline,
            t_int_h=hours,
            row_kind="grid",
            n_clusters=count,
        )

    ph_inc_1 = threshold(INCOHERENT, PLACEHOLDER, 1000.0, "snr_1")
    ph_lin_1 = threshold(VISIBILITY, PLACEHOLDER, 1000.0, "snr_1")
    ph_compact_1 = threshold(COMPACT, PLACEHOLDER, 1000.0, "snr_1")
    ph_inc_5 = threshold(INCOHERENT, PLACEHOLDER, 1000.0, "snr_5")
    ph_lin_5 = threshold(VISIBILITY, PLACEHOLDER, 1000.0, "snr_5")
    one = grid(INCOHERENT, PLACEHOLDER, 1000.0, 1)
    ten = grid(INCOHERENT, PLACEHOLDER, 1000.0, 10)
    hundred = grid(VISIBILITY, PLACEHOLDER, 1000.0, 100)
    thousand = grid(VISIBILITY, PLACEHOLDER, 1000.0, 1000)
    thousand_inc = grid(INCOHERENT, PLACEHOLDER, 1000.0, 1000)

    lines = [
        "# Inter-cluster 21 cm power-spectrum scaling (v1)",
        "",
        (
            "This study calculates how the core-only 21 cm power-spectrum noise "
            "of one P32 cluster changes when the cluster is copied. It is the "
            "calculation left open by the Phase-1 statement that inter-cluster "
            "performance was not modeled. It is a standalone study. It does not "
            "change any adopted decision. It does not edit the Phase-1 rollup. "
            "DEC-005, DEC-008, and DEC-010 stay as adopted. "
            "[Issue #4](https://github.com/PixnBits/lunar-21cm-array/issues/4), "
            "[Issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10), "
            "and [Issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13) "
            "remain open."
        ),
        "",
        (
            "No number below is a measurement of the lunar sky or of hardware. "
            "Each quantitative statement is labeled calculated, planning estimate, "
            "or published. The rest frequency 1420.405751768 MHz that underlies "
            "the observing frequency is measured; the frequency used here is calculated "
            "from it. Primary computational sources are `sim/pathfinder_ref.py`, "
            "`sim/delivery_relay.py`, `sim/dipole_em_fullwave.py`, and "
            "`sim/dipole_regolith.py`. Paper citations for those formulas are the "
            "ones already recorded in `docs/pathfinder-reference-v1.md`, "
            "`docs/dipole-regolith-v1.md`, `docs/dipole-em-fullwave-v1.md`, and "
            "`docs/delivery-relay-v1.md`. This worktree has no `docs/sources.md` "
            "file, so this study does not invent a second bibliography."
        ),
        "",
        "## Result in brief",
        "",
        (
            f"One P32 cluster at 1000 h on the DEC-005 placeholder has "
            f"D2n/D2s = {one.d2n_over_d2s} ({format_sci(one.d2n_over_d2s)}) and "
            f"D2n = {format_sci(one.d2n_mk2)} mK^2 (calculated). The three "
            "architectures coincide at N_c = 1. SNR = D2s/D2n = "
            f"{format_sci(one.snr)} (calculated). "
            "A 10-cluster incoherent average reduces that ratio only by sqrt(10), "
            f"to {format_sci(ten.d2n_over_d2s)} (calculated). "
            "A 100-cluster visibility stack or compact core reduces it by 100, "
            f"to {format_sci(hundred.d2n_over_d2s)} (calculated). "
            f"A 1000-cluster linear copy leaves {format_sci(thousand.d2n_over_d2s)} "
            f"(calculated). The incoherent 1000-cluster ratio is "
            f"{format_sci(thousand_inc.d2n_over_d2s)} (calculated). "
            "None of those copies reaches D2n/D2s = 1."
        ),
        "",
        (
            "On the placeholder at 1000 h, D2n/D2s = 1 requires "
            f"{ph_inc_1.n_clusters} clusters if spectra are averaged incoherently, "
            f"and {ph_lin_1.n_clusters} clusters if noise falls as 1/N_c "
            "(calculated). D2n/D2s = 0.2, written here as SNR = 5, requires "
            f"{ph_inc_5.n_clusters} and {ph_lin_5.n_clusters} clusters on those "
            "same two laws (calculated). The low-battery, zero-allowance Starship "
            f"landing counts at those four thresholds are {ph_inc_1.landings_low_100t}, "
            f"{ph_lin_1.landings_low_100t}, {ph_inc_5.landings_low_100t}, and "
            f"{ph_lin_5.landings_low_100t} "
            "(calculated; the table also lists the high-battery landings). These counts apply "
            "the DEC-010 delivery model. They are not a proposed flight manifest."
        ),
        "",
        (
            "The 1000 h threshold table covers three element baselines and three "
            "architectures. 5000 h and 10000 h, both planning estimates, are in "
            "the later table. Because D2n_1 scales as 1/t, the continuous cluster "
            "threshold scales as 1/t for the two linear architectures and as "
            "1/t^2 for the incoherent average (calculated). The reported integer "
            "is the ceiling of that inverse after a boundary check."
        ),
        "",
        _threshold_table(result, 1000.0),
        "",
        "## Scaling equations",
        "",
        _law_paragraph() + " All of these evaluations are calculated.",
        "",
        (
            "Local baselines are N_c * 32 * 31 / 2 = N_c * 496 (calculated). "
            "The visibility stack counts the same local baselines and sets the "
            "number of redundant copies to N_c. The compact core uses "
            "N(N-1)/2 baselines with N = 32 N_c (calculated). "
            "The local correlator rate is N_c * correlator_mbit_s(32). "
            "The compact rate is correlator_mbit_s(32 N_c) (calculated). "
            "Delivered mass is the margined total from cluster_mass_kg(N_c, "
            "battery, allowance, per_cluster). Landings are landing_count of "
            "that mass at 100 t (published capacity; count calculated)."
        ),
        "",
        (
            "The incoherent law treats D2n as a noise amplitude, so independent "
            "spectra improve it by sqrt(N_c). The visibility law treats D2n as "
            "proportional to visibility variance, so aligned copies improve it "
            "by N_c. Those are different operations. They are not two writings "
            "of one factor."
        ),
        "",
        "## Constants",
        "",
        (
            "z = 51, k = 0.1 Mpc^-1, B = 10 MHz, t = 1000 h, s = 17 m, and "
            "A_eff = 30 m^2 are the pathfinder evaluation choices (planning "
            "estimates; B, t, and A_eff are also published as planning estimates). "
            "D2s = 0.44 mK^2 is the pathfinder signal (calculated, published; "
            "Mondal and Barkana 2023, as used in `sim/pathfinder_ref.py`). "
            "The noise formula is Koopmans et al. 2015 eq. 5.1, as coded there. "
            "Sky Tsys is 5000 K (nu/50 MHz)^-2.5 (planning estimate, published; "
            "Polidan et al. 2024 eq. 2) evaluated at the calculated frequency. "
            "Dc and dDc come from shared_evaluation (calculated)."
        ),
        "",
        _constants_table(result),
        "",
        "## Element baselines",
        "",
        (
            f"The placeholder uses A_eff = {format_fixed(placeholder.a_eff_m2, 0)} m^2 "
            f"and sky Tsys = {placeholder.tsys_k} K (calculated from the sky model). "
            "It does not add a receiver temperature. The P32 point-source rms on "
            f"that input is {format_fixed(placeholder.ds_mjy, 4)} mJy (calculated)."
        ),
        "",
        (
            "Package 1 is one cached full-wave drive at the z = 51 frequency, "
            f"N = {N_BASELINE}, eps_r = {format_fixed(EPS_FARSIDE, 0)}, "
            "tan d = 0.005/3, and "
            f"h = {format_fixed(fullwave.height_m or 0.0, 2)} m "
            "(baseline geometry as in `sim/dipole_em_fullwave.py`). "
            f"A_eff_sky = {fullwave.a_eff_m2} m^2 (calculated). "
            f"T_A = {fullwave.t_antenna_k} K and T_rx_ref = {fullwave.t_receiver_k} K, "
            f"so T_sys = {fullwave.tsys_k} K (calculated from `_metrics` on that drive). "
            f"The P32 high-Z point-source rms is {format_fixed(fullwave.ds_mjy, 4)} mJy "
            "(calculated). SkyPoint does not store Tsys; the temperatures are the "
            "`_metrics` fields."
        ),
        "",
        (
            "DEC-008 E1 is the analytic surface-laid dipole, "
            f"h = {format_fixed(analytic.height_m or 0.0, 0)} m, high-impedance "
            "front end, eps_r = 3, eta_rad = 1. "
            f"A_match_sky_lower = {analytic.a_eff_m2} m^2 (calculated). "
            f"T_A lower = {analytic.t_antenna_k} K and T_rx_ref = {analytic.t_receiver_k} K, "
            f"so T_sys = {analytic.tsys_k} K (calculated). "
            f"The high-Z eta = 1 point-source rms is {format_fixed(analytic.ds_mjy, 4)} mJy "
            "(calculated). E1 is surface-laid. Package 1 is at "
            f"{format_fixed(HEIGHT_BASELINE_M, 2)} m. This study keeps that height "
            "difference and does not retune either model."
        ),
        "",
        (
            "At fixed n_core and integration time, D2n scales as T_sys^2 / A_eff^1.5. "
            f"Those factors are {format_sci(placeholder.noise_factor)}, "
            f"{format_sci(fullwave.noise_factor)}, and "
            f"{format_sci(analytic.noise_factor)} (calculated). "
            "They order the power-spectrum ratios as placeholder, then Package 1, "
            "then E1. The point-source rms values "
            f"{format_fixed(placeholder.ds_mjy, 4)}, "
            f"{format_fixed(fullwave.ds_mjy, 4)}, and "
            f"{format_fixed(analytic.ds_mjy, 4)} mJy have the same order (calculated). "
            "The power-spectrum order is the calculated order. It was not adjusted "
            "to match the point-source order."
        ),
        "",
        _baseline_table(result),
        "",
        "## Architectures",
        "",
        (
            "Incoherent spectral average. Each P32 correlates its own 32 elements. "
            "N_c clusters form N_c power spectra, and those spectra are averaged. "
            "D2n falls as 1/sqrt(N_c) (calculated law). The correlator load is "
            "N_c separate P32 correlators (calculated)."
        ),
        "",
        (
            "Coherent visibility stack. Correlation remains local. Identical "
            "redundant baselines from the N_c clusters are averaged before the "
            "power spectrum is formed. Visibility variance falls as 1/N_c, and "
            "D2n falls as 1/N_c (calculated law). The assumption is that the "
            "clusters are identical, the redundant baselines are perfectly "
            "aligned, and inter-cluster calibration loss is zero (planning "
            "assumptions of this study)."
        ),
        "",
        (
            "Full coherent compact core. All 32 N_c elements are correlated as "
            "one array. The clusters are tiled into one filled core at 17 m "
            "with the same 24/32 core fraction, so the noise core is 24 N_c "
            "(planning assumption of the layout). D2n then follows the pathfinder "
            "formula and falls as 1/N_c (calculated). Halo elements enter the "
            "baseline count and the correlator. They stay out of D2n, as in "
            "`sim/pathfinder_ref.py`. Separated clusters would add long baselines "
            "at other k and would not necessarily increase redundancy at "
            "k = 0.1 Mpc^-1. This study does not model that separated layout."
        ),
        "",
        (
            "At N_c = 1 the three laws return the same D2n (calculated). "
            "For N_c > 1 the incoherent ratio is larger. The visibility stack "
            "and the compact core match in D2n/D2s and differ in baseline count "
            "and correlator rate (calculated)."
        ),
        "",
        "## Integration time",
        "",
        (
            "1000 h is the pathfinder baseline (planning estimate, published). "
            "5000 h and 10000 h are planning estimates of this study. "
            "Dividing by the published 354 h equatorial night gives "
            f"{format_fixed(1000.0 / NIGHT_HOURS_EQUATORIAL, 9)}, "
            f"{format_fixed(5000.0 / NIGHT_HOURS_EQUATORIAL, 9)}, and "
            f"{format_fixed(10000.0 / NIGHT_HOURS_EQUATORIAL, 9)} "
            "(calculated). Half-up to six decimals these are "
            f"{format_fixed(1000.0 / NIGHT_HOURS_EQUATORIAL, 6)}, "
            f"{format_fixed(5000.0 / NIGHT_HOURS_EQUATORIAL, 6)}, and "
            f"{format_fixed(10000.0 / NIGHT_HOURS_EQUATORIAL, 6)}, "
            "about 2.8, 14.1, and 28.2 lunar nights."
        ),
        "",
        _nights_table(result),
        "",
        "## Comparison at 1, 10, 100, and 1000 clusters",
        "",
        (
            "The grid is calculated. Four-significant-figure ratios match the "
            "pathfinder display convention. The CSV holds the full float repr. "
            "Core noise is 24 on the first two architectures and 24 N_c on the "
            "compact core. Mass and landings depend only on N_c."
        ),
        "",
        _grid_table(result),
        "",
        "## SNR = 1 and SNR = 5",
        "",
        (
            "Each row is the smallest integer N_c that meets the limit for that "
            "architecture, element baseline, and integration time (calculated). "
            "The 1000 h block is repeated above. This table adds 5000 h and "
            "10000 h. A ratio printed just below 1.000000e+00 or 2.000000e-01 "
            "is the passing side of the limit; the previous integer is on the "
            "failing side."
        ),
        "",
        _threshold_rows_except_1000(result),
        "",
        "## Starship landings and the correlator",
        "",
        (
            "The delivery model is DEC-010 with deployer_mode per_cluster: one "
            "reference rover per cluster, the low or high battery, zero or 500 kg "
            "allowance, and the 20% margin inside cluster_mass_kg (calculated). "
            "N_c = 1 reproduces mass_cases because one cluster has one rover. "
            "N_c = 10 and N_c = 100 reproduce scale_rows. "
            f"Ten clusters are {format_fixed(ten.mass_low_kg, 4)} kg and "
            f"{ten.landings_low_100t} landing on the low case, and "
            f"{format_fixed(ten.mass_high_kg, 4)} kg and {ten.landings_high_100t} "
            "landing on the high case (calculated). One hundred clusters are "
            f"{format_fixed(hundred.mass_low_kg, 4)} kg and {hundred.landings_low_100t} "
            f"landing, or {format_fixed(hundred.mass_high_kg, 4)} kg and "
            f"{hundred.landings_high_100t} landings (calculated). "
            "One thousand clusters are "
            f"{format_fixed(thousand.mass_low_kg, 4)} kg and "
            f"{thousand.landings_low_100t} landings on the low case, and "
            f"{format_fixed(thousand.mass_high_kg, 4)} kg and "
            f"{thousand.landings_high_100t} landings on the high case (calculated). "
            "The noise thresholds are a different scale. The placeholder SNR = 1 "
            f"linear threshold is {ph_lin_1.n_clusters} clusters, "
            f"{_fmt_kg(ph_lin_1.mass_low_kg)} kg and {ph_lin_1.landings_low_100t} "
            f"low-case landings, or {_fmt_kg(ph_lin_1.mass_high_kg)} kg and "
            f"{ph_lin_1.landings_high_100t} high-case landings (calculated). "
            "The incoherent SNR = 1 threshold is "
            f"{ph_inc_1.n_clusters} clusters and {ph_inc_1.landings_low_100t} "
            "low-case landings (calculated). Package 1 and E1 require still more "
            "clusters because their D2n_1 values are higher (calculated)."
        ),
        "",
        _scale_table(result),
        "",
        (
            f"One P32 correlator is {format_fixed(result.rate_p32_mbit_s, 6)} Mbit/s "
            "(calculated, `correlator_mbit_s(32)`). Copying clusters and correlating "
            "each one locally multiplies that rate by N_c. Tiling them into one "
            "compact core replaces the rate with correlator_mbit_s(32 N_c), which "
            "scales as the number of baselines, O(N^2). At 10 clusters the local "
            f"load is {_fmt_load(grid(INCOHERENT, PLACEHOLDER, 1000.0, 10).correlator_load_relative)} "
            "and the compact load is "
            f"{_fmt_load(grid(COMPACT, PLACEHOLDER, 1000.0, 10).correlator_load_relative)} "
            "(calculated). At the placeholder linear SNR = 1 threshold the compact "
            f"relative load is {_fmt_load(ph_compact_1.correlator_load_relative)} "
            "(calculated). A detection-scale compact core is one O(N^2) correlator. "
            "The visibility stack keeps N_c copies of the P32 correlator under the "
            "assumption of perfect redundant alignment."
        ),
        "",
        _correlator_table(result),
        "",
        "## Checks",
        "",
        (
            "The implementation prints these checks and requires each one to pass. "
            "They tie N_c = 1 to `evaluate_reference()`, tie N_c = 1, 10, and 100 "
            "to `delivery_relay`, and test monotonicity, the threshold inequality, "
            "the architecture split, and the element-baseline order."
        ),
        "",
        _checks_table(result),
        "",
        "## Limitations",
        "",
        (
            "Foreground wedge and horizon-limit loss are outside this model. "
            "Inter-cluster mutual coupling is outside this model. "
            "Site-topography layout optimization is outside this model. "
            "Inter-cluster fiber or optical backhaul mass is outside this model. "
            "The within-cluster halo fiber already inside `sim/delivery_relay.py` "
            "remains in the copied cluster mass (calculated)."
        ),
        "",
        (
            "The DEC-005 30 m^2 placeholder is unchanged. Analytic and full-wave "
            "areas are comparison inputs in this study. They are not written back "
            "into the P32 reference. DEC-008 is not reopened. Issue #10 remains "
            "open pending Package 3 measurement. Issue #4 and Issue #13 are "
            "untouched. This study does not change any adopted decision."
        ),
        "",
        (
            "The compact-core law assumes a filled 17 m grid. A dispersed set of "
            "clusters is a different uv coverage and is not given a noise number "
            "here. The visibility-stack law assumes perfect alignment and zero "
            "inter-cluster calibration loss. The pathfinder treatment of D2n also "
            "omits foregrounds, sample variance, and calibration error, and it "
            "treats the thermal noise as an order-of-magnitude estimate. Those "
            "omissions carry forward."
        ),
        "",
        (
            "Regenerate the result tables with `python3 -m sim.intercluster_scaling`. "
            "The machine-readable grid is `results/intercluster_scaling_v1.csv`."
        ),
        "",
    ]
    return "\n".join(lines)


def prepare_output_dir(output_dir: str | Path) -> Path:
    if isinstance(output_dir, bool) or not isinstance(output_dir, (str, Path)):
        raise ValueError("output-dir must be a path")
    if isinstance(output_dir, str) and output_dir.strip() == "":
        raise ValueError("output-dir must be a non-empty path")
    directory = Path(output_dir)
    if directory.exists() and not directory.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    parent = directory.parent
    if parent != directory and parent.exists() and not parent.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    return directory


def write_results(output_dir: str | Path, study: Study | None = None) -> tuple[Path, Path]:
    directory = prepare_output_dir(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    result = study if study is not None else evaluate_study()
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(result), encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(result), encoding="utf-8", newline="\n")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.intercluster_scaling",
        description=(
            "Write the inter-cluster power-spectrum scaling tables. "
            "Adopted decisions are unchanged."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help=(
            "Directory for intercluster_scaling_v1.csv and "
            "intercluster_scaling_v1.md. Default: results."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        study = evaluate_study()
        csv_path, md_path = write_results(args.output_dir, study)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    if not study.sane:
        print("error: sanity checks failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
