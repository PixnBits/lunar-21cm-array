"""P32 placement-tolerance budget for redundant calibration and the 21 cm spectrum.

The study informs DEC-009 and DEC-010. It does not change DEC-005 through
DEC-010, it does not close an issue, and it does not edit the decision log.
Issues #11 and #13 remain open.

True visibilities for an unknown offset use the perturbed core. Grouping and
the design matrix use the nominal grid, as in sim.beamformer_cal Section 7.
A known offset is removed by the visibility ratio y(nominal) / y(surveyed)
before that same solver runs. The power-spectrum maps are first-order.

Planning estimates in this module: the unknown-offset grid, the realization
counts other than the Section 7 count, the 10 percent SNR-loss budget, the
spacing and beam re-placement thresholds, the orientation threshold, the
30 degree off-zenith example, and the halo offset grid aside from the
published DEX 0.30 m level.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Sequence

from sim.beamformer_cal import (
    BASELINE_TOL_M,
    C_M_S,
    N_REALIZATIONS,
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    SEED,
    SKY_SOURCES,
    SPACING_M,
    _draw_gains,
    _grating_seeds,
    _half_power,
    _perturb,
    _project,
    antenna_bases,
    baseline_key,
    build_core_system,
    clock_frequencies_hz,
    halo_coordinates,
    make_rng,
    natural_psf,
    nonredundancy_phase_rms,
    p32_configuration,
    phase_error_scale_deg,
    recovery_rms,
    sky_visibility,
    solve_gains,
    solve_halo_gain,
    synthesize_visibilities,
)
from sim.emissions_budget import near_field_boundary_m, study_frequencies_hz
from sim.extract_sites import ROUGHNESS_SPAN_M, SLOPE_BASELINE_M
from sim.halo_link import ALLAN_DEVIATION, phase_drift_deg
from sim.intercluster_scaling import THRESHOLDS
from sim.pathfinder_ref import (
    D2S_MK2,
    DUMP_S,
    Z_EVAL,
    format_fixed,
    format_sci,
    max_baseline_m,
    observed_frequency_hz,
    system_temperature_k,
    wavelength_m,
)

CSV_NAME = "placement_tolerance_v1.csv"
MD_NAME = "placement_tolerance_v1.md"
DOC_NAME = "placement-tolerance-v1.md"

# Main unknown-offset grid (metres). Planning estimates. The subset
# 0, 0.05, 0.20, 0.50, 1.0 is sim.beamformer_cal.POSITION_SIGMA_M.
SIGMA_U_M: tuple[float, ...] = (0.0, 0.005, 0.01, 0.02, 0.05, 0.10, 0.20, 0.50, 1.0)
KNOWN_SIGMA_M: tuple[float, ...] = (0.05, 0.20, 1.0)
MIXED_SIGMA_KNOWN_M: tuple[float, ...] = (0.20, 1.0)
MIXED_SIGMA_U_M: tuple[float, ...] = (0.0, 0.05, 1.0)
PSF_SIGMA_M: tuple[float, ...] = (0.05, 0.20, 0.50, 1.0, 2.0)
HALO_SIGMA_M: tuple[float, ...] = (0.05, 0.20, 0.30, 1.0)
ORIENT_DEG: tuple[float, ...] = (0.5, 1.0, 2.0, 5.0, 10.0)

N_KNOWN = 4
N_MIXED = 4
N_SINGLE = 4
N_REFINE = 8
N_PSF = 4
N_SIDELOBE = 2
N_HALO = 8
N_GEOMETRY = N_REALIZATIONS

SNR_LOSS_BUDGET = 0.10
SPACING_KEEP_FRACTION = 0.90
FWHM_CHANGE_FRACTION = 0.10
SIDELOBE_RISE_DB = 1.0
ORIENT_SIN_MAX = 0.05
OFF_ZENITH_DEG = 30.0
Y_ABS_MIN = 1.0e-8
EXTEND_STEPS = 5
TOP_SITES: tuple[str, ...] = ("ISAEV", "MARE_MOSCOVIENSE", "TSIOLKOVSKY")

BUDGET_SNR = "snr_loss_10"
BUDGET_L1 = "leakage_snr1"
BUDGET_L5 = "leakage_snr5"

CSV_HEADERS: tuple[str, ...] = (
    "record",
    "item",
    "case",
    "quantity",
    "value",
    "unit",
    "result_class",
)

ROOT = Path(__file__).resolve().parents[1]
SITES_PATH = ROOT / "data" / "candidate_sites_v1.csv"
RANK_PATH = ROOT / "results" / "ranking_adopted.csv"
FOOT_PATH = ROOT / "data" / "footprint_check_v1.csv"


def _sigma_tag(sigma_m: float) -> str:
    """Match beamformer_cal's six-decimal tag, except below 5e-4 m.

    f"{sigma:.6f}" collapses every sigma under 5e-7 m onto the zero tag.
    Refinement points below 5e-4 m keep twelve decimals so the seed stays
    distinct. The Section 7 points are all at or above 0.05 m.
    """
    if sigma_m == 0.0 or sigma_m >= 5.0e-4:
        return f"{sigma_m:.6f}"
    return f"{sigma_m:.12f}"


def _freq_tag(frequency_hz: float) -> str:
    return f"{frequency_hz:.6f}"


def _num(value: float) -> str:
    if value == 0.0:
        return "0"
    magnitude = abs(value)
    if 1.0e-3 <= magnitude < 1.0e6:
        return format_fixed(value, 6)
    return format_sci(value)


def _mhz(frequency_hz: float) -> str:
    return format_fixed(frequency_hz / 1.0e6, 6)


def _dex_metres() -> tuple[float, float]:
    """Published DEX figures as literals in sim.delivery_relay."""
    text = Path(delivery_source()).read_text(encoding="utf-8")
    horizontal = "format_fixed(0.30, 2)"
    planarity = "format_fixed(0.19, 2)"
    if horizontal not in text or planarity not in text:
        raise RuntimeError("DEX location literals in sim.delivery_relay changed")
    return 0.30, 0.19


def delivery_source() -> Path:
    from sim import delivery_relay

    return Path(delivery_relay.__file__)


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _loglog(s0: float, m0: float, s1: float, m1: float, target: float) -> float:
    if min(s0, s1, m0, m1, target) <= 0.0:
        raise ValueError("log-log interpolation needs positive inputs")
    if m0 == m1:
        raise ValueError("log-log interpolation needs a changing metric")
    frac = (math.log(target) - math.log(m0)) / (math.log(m1) - math.log(m0))
    return math.exp(math.log(s0) + frac * (math.log(s1) - math.log(s0)))


def _close(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=0.0, abs_tol=1.0e-12)


@dataclass(frozen=True)
class UnknownRow:
    frequency_hz: float
    sigma_m: float
    n_real: int
    rms_amp_db: float
    rms_phase_deg: float
    phase_scale_deg: float
    nonredundancy_deg: float
    gamma: float
    gamma_group: float
    incoherent: float
    snr_loss: float
    epsilon_rms: float
    leakage: float
    groups_split: int
    n_true_keys: int
    y_min: float
    y_near_zero: int


@dataclass(frozen=True)
class KnownRow:
    frequency_hz: float
    sigma_m: float
    n_real: int
    rms_amp_db: float
    rms_phase_deg: float
    y_near_zero: int


@dataclass(frozen=True)
class MixedRow:
    sky: str
    frequency_hz: float
    sigma_known_m: float
    sigma_u_m: float
    n_real: int
    rms_amp_db: float
    rms_phase_deg: float


@dataclass(frozen=True)
class GeometryRow:
    sigma_m: float
    n_real: int
    n_edges: int
    min_nn_mean_m: float
    min_nn_worst_m: float
    mean_nn_m: float


@dataclass(frozen=True)
class BudgetRow:
    frequency_hz: float
    budget: str
    target: float
    status: str
    sigma_m: float | None
    sigma_over_lambda: float | None
    lo_sigma_m: float | None
    hi_sigma_m: float | None
    lo_metric: float | None
    hi_metric: float | None
    method: str


@dataclass(frozen=True)
class PsfStat:
    frequency_hz: float
    sigma_m: float
    n_fwhm: int
    n_sidelobe: int
    fwhm_l_deg: float
    fwhm_m_deg: float
    fwhm_l_ratio: float
    fwhm_m_ratio: float
    sidelobe_abs: float
    sidelobe_db: float
    sidelobe_delta_db: float


@dataclass(frozen=True)
class TerrainRow:
    site_id: str
    rank: int | None
    slope_deg: float
    roughness_m: float
    delta_h_m: float
    footprint_5_slope_deg: float | None
    footprint_10_slope_deg: float | None
    footprint_5_rough_m: float | None
    footprint_10_rough_m: float | None
    note: str = ""


@dataclass(frozen=True)
class OrientRow:
    alpha_deg: float
    copolar: float
    copolar_db: float
    crosspolar: float
    crosspolar_db: float
    leakage_ratio_db: float
    classification: str


@dataclass(frozen=True)
class HaloRow:
    frequency_hz: float
    sigma_m: float
    mode: str
    n_real: int
    phase_scale_deg: float
    visibility_phase_rms_deg: float
    unknown_tie_phase_deg: float
    unknown_tie_amp: float
    known_tie_phase_deg: float
    known_tie_amp: float
    radius_bias_m: float
    radius_rms_m: float


@dataclass(frozen=True)
class SummaryRow:
    mode: str
    classification: str
    threshold: str


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class Study:
    frequencies_hz: tuple[float, ...]
    psf_frequencies_hz: tuple[float, ...]
    dex_horizontal_m: float
    dex_planarity_m: float
    signal_mK: float
    snr1_ratio: float
    snr5_ratio: float
    spacing_limit_m: float
    n_edges: int
    n_multi_groups: int
    clock_residual_50_deg: float
    unknown: tuple[UnknownRow, ...]
    known: tuple[KnownRow, ...]
    mixed: tuple[MixedRow, ...]
    geometry: tuple[GeometryRow, ...]
    budgets: tuple[BudgetRow, ...]
    nominal_psf: tuple[PsfStat, ...]
    psf: tuple[PsfStat, ...]
    terrain: tuple[TerrainRow, ...]
    terrain_span: tuple[TerrainRow, ...]
    orientation: tuple[OrientRow, ...]
    halo: tuple[HaloRow, ...]
    summary: tuple[SummaryRow, ...]
    checks: tuple[Check, ...]

    @property
    def sane(self) -> bool:
        return all(item.passed for item in self.checks)


def _require_anchors(system) -> tuple[float, float, float, float]:
    if SEED != 20261229 or N_REALIZATIONS != 16:
        raise RuntimeError("beamformer realization anchor changed")
    if SPACING_M != 17.0 or Z_EVAL != 51.0 or D2S_MK2 != 0.44:
        raise RuntimeError("pathfinder anchor changed")
    if SLOPE_BASELINE_M != 500.0 or ROUGHNESS_SPAN_M != 1000.0:
        raise RuntimeError("terrain window anchor changed")
    if BASELINE_TOL_M != 1.0e-6:
        raise RuntimeError("baseline key tolerance changed")
    freqs = study_frequencies_hz()
    if freqs != clock_frequencies_hz():
        raise RuntimeError("study frequencies and clock frequencies differ")
    if abs(freqs[2] - observed_frequency_hz(Z_EVAL)) > 0.0:
        raise RuntimeError("z = 51 frequency is not observed_frequency_hz")
    names = {name for name, _value in THRESHOLDS}
    if names != {"snr_1", "snr_5"}:
        raise RuntimeError("intercluster SNR thresholds changed")
    snr1 = dict(THRESHOLDS)["snr_1"]
    snr5 = dict(THRESHOLDS)["snr_5"]
    if snr1 != 1.0 or snr5 != 0.2:
        raise RuntimeError("SNR ratio thresholds are not 1 and 0.2")
    layout = p32_configuration()
    if len(system.coords) != 24 or layout.n_halo != 8 or layout.halo_radius_m != 500.0:
        raise RuntimeError("P32 layout anchor changed")
    if len(system.equations) != 276 or len(system.groups) != 38:
        raise RuntimeError("core baseline census changed")
    if len(SKY_SOURCES) < 2:
        raise RuntimeError("sky model lost its sources")
    dex_h, dex_p = _dex_metres()
    return dex_h, dex_p, snr1, snr5


def _signal_mK() -> float:
    return math.sqrt(D2S_MK2)


def _leakage(epsilon_rms: float, frequency_hz: float, signal_mK: float) -> float:
    sky_mK = system_temperature_k(frequency_hz) * 1000.0
    return (sky_mK / signal_mK) ** 2 * epsilon_rms ** 2


def _epsilon_for_unit_leakage(frequency_hz: float, signal_mK: float, target: float) -> float:
    sky_mK = system_temperature_k(frequency_hz) * 1000.0
    return math.sqrt(target) * signal_mK / sky_mK


def _pair_vector(coords, eq) -> tuple[float, float]:
    return (
        coords[eq.i][0] - coords[eq.j][0],
        coords[eq.i][1] - coords[eq.j][1],
    )


def _correct(system, visibilities, coords_true, coords_model, wavelength_m_value, sky_fn):
    corrected: list[complex] = []
    near = 0
    y_min = math.inf
    for eq, visibility in zip(system.equations, visibilities):
        dx_t, dy_t = _pair_vector(coords_true, eq)
        dx_m, dy_m = _pair_vector(coords_model, eq)
        y_true = sky_fn(dx_t, dy_t, wavelength_m_value)
        y_model = sky_fn(dx_m, dy_m, wavelength_m_value)
        y_min = min(y_min, abs(y_true), abs(y_model))
        if abs(y_true) < Y_ABS_MIN or abs(y_model) < Y_ABS_MIN:
            near += 1
            corrected.append(visibility)
        else:
            corrected.append(visibility * y_model / y_true)
    return corrected, near, y_min


def _retention(system, eta_hat, phi_hat, eta, phi) -> tuple[float, float, float, float]:
    amp_basis, phase_basis = antenna_bases(system.coords)
    eta_error = _project([a - b for a, b in zip(eta_hat, eta)], amp_basis)
    phi_error = _project([a - b for a, b in zip(phi_hat, phi)], phase_basis)
    residual = []
    for index in range(len(system.coords)):
        amplitude = math.exp(eta_error[index])
        residual.append(
            complex(
                amplitude * math.cos(phi_error[index]),
                amplitude * math.sin(phi_error[index]),
            )
        )
    factors = []
    for eq in system.equations:
        factors.append(residual[eq.i] * residual[eq.j].conjugate())
    gamma = abs(sum(factors) / len(factors))
    group_sum = 0.0
    for indexes in system.group_eqs:
        mean = sum(factors[index] for index in indexes) / len(indexes)
        group_sum += abs(mean)
    gamma_group = group_sum / len(system.group_eqs)
    incoherent = sum(abs(factor) ** 2 for factor in factors) / len(factors)
    epsilon = math.sqrt(
        sum(abs(residual[index] - 1.0) ** 2 for index in range(len(residual))) / len(residual)
    )
    return gamma, gamma_group, incoherent, epsilon


def _split_and_keys(system, coords) -> tuple[int, int]:
    splits = 0
    for indexes in system.group_eqs:
        vectors = [_pair_vector(coords, system.equations[index]) for index in indexes]
        split = False
        for left in range(len(vectors)):
            for right in range(left + 1, len(vectors)):
                gap = math.hypot(
                    vectors[left][0] - vectors[right][0],
                    vectors[left][1] - vectors[right][1],
                )
                if gap > BASELINE_TOL_M:
                    split = True
                    break
            if split:
                break
        if split:
            splits += 1
    keys = set()
    for eq in system.equations:
        dx, dy = _pair_vector(coords, eq)
        keys.add(baseline_key(dx, dy))
    return splits, len(keys)


def _nominal_edges(coords) -> tuple[tuple[int, int], ...]:
    edges = []
    for i in range(len(coords)):
        for j in range(i + 1, len(coords)):
            distance = math.hypot(coords[i][0] - coords[j][0], coords[i][1] - coords[j][1])
            if abs(distance - SPACING_M) <= 1.0e-9:
                edges.append((i, j))
    return tuple(edges)


def _unknown_once(system, frequency_hz: float, sigma_m: float, index: int, sky_fn):
    wavelength = C_M_S / frequency_hz
    rng_gains = make_rng("gains", index)
    rng_position = make_rng("position", index, _sigma_tag(sigma_m), _freq_tag(frequency_hz))
    eta, phi, gains = _draw_gains(rng_gains, len(system.coords))
    coords = _perturb(system.coords, sigma_m, rng_position)
    if sky_fn is sky_visibility:
        visibilities = synthesize_visibilities(system, coords, gains, wavelength, None, None)
    else:
        visibilities = []
        for eq in system.equations:
            dx, dy = _pair_vector(coords, eq)
            visibilities.append(gains[eq.i] * gains[eq.j].conjugate() * sky_fn(dx, dy, wavelength))
    eta_hat, phi_hat = solve_gains(system, visibilities)
    rms_db, rms_deg = recovery_rms(eta_hat, phi_hat, eta, phi, system.coords)
    return eta, phi, gains, coords, visibilities, eta_hat, phi_hat, rms_db, rms_deg


def _mean_unknown(system, frequency_hz: float, sigma_m: float, n_real: int, signal_mK: float) -> UnknownRow:
    amp = 0.0
    phase = 0.0
    scatter = 0.0
    gamma = 0.0
    gamma_group = 0.0
    incoherent = 0.0
    loss = 0.0
    epsilon = 0.0
    splits = None
    keys = None
    y_min = math.inf
    y_near = 0
    wavelength = C_M_S / frequency_hz
    for index in range(n_real):
        eta, phi, _gains, coords, vis, eta_hat, phi_hat, rms_db, rms_deg = _unknown_once(
            system, frequency_hz, sigma_m, index, sky_visibility
        )
        amp += rms_db
        phase += rms_deg
        scatter += nonredundancy_phase_rms(system, coords, wavelength)
        g_val, g_group, incoh, eps = _retention(system, eta_hat, phi_hat, eta, phi)
        gamma += g_val
        gamma_group += g_group
        incoherent += incoh
        loss += 1.0 - g_val * g_val
        epsilon += eps
        split_count, key_count = _split_and_keys(system, coords)
        splits = split_count if splits is None else splits
        keys = key_count if keys is None else keys
        if split_count != splits or key_count != keys:
            splits = -1
            keys = -1
        _corrected, near, this_min = _correct(
            system, vis, coords, system.coords, wavelength, sky_visibility
        )
        y_near += near
        y_min = min(y_min, this_min)
    count = float(n_real)
    eps_mean = epsilon / count
    return UnknownRow(
        frequency_hz=frequency_hz,
        sigma_m=sigma_m,
        n_real=n_real,
        rms_amp_db=amp / count,
        rms_phase_deg=phase / count,
        phase_scale_deg=phase_error_scale_deg(sigma_m, wavelength),
        nonredundancy_deg=scatter / count,
        gamma=gamma / count,
        gamma_group=gamma_group / count,
        incoherent=incoherent / count,
        snr_loss=loss / count,
        epsilon_rms=eps_mean,
        leakage=_leakage(eps_mean, frequency_hz, signal_mK),
        groups_split=int(splits if splits is not None else -1),
        n_true_keys=int(keys if keys is not None else -1),
        y_min=y_min,
        y_near_zero=y_near,
    )


def _mean_known(system, frequency_hz: float, sigma_m: float, n_real: int) -> KnownRow:
    wavelength = C_M_S / frequency_hz
    amp = 0.0
    phase = 0.0
    near_total = 0
    for index in range(n_real):
        eta, phi, _gains, coords, vis, _eh, _ph, _db, _deg = _unknown_once(
            system, frequency_hz, sigma_m, index, sky_visibility
        )
        corrected, near, _ymin = _correct(system, vis, coords, system.coords, wavelength, sky_visibility)
        near_total += near
        eta_hat, phi_hat = solve_gains(system, corrected)
        rms_db, rms_deg = recovery_rms(eta_hat, phi_hat, eta, phi, system.coords)
        amp += rms_db
        phase += rms_deg
    count = float(n_real)
    return KnownRow(
        frequency_hz=frequency_hz,
        sigma_m=sigma_m,
        n_real=n_real,
        rms_amp_db=amp / count,
        rms_phase_deg=phase / count,
        y_near_zero=near_total,
    )


def _one_source(dx_m: float, dy_m: float, wavelength: float) -> complex:
    ell, em, flux = SKY_SOURCES[0]
    phase = -2.0 * math.pi / wavelength * (dx_m * ell + dy_m * em)
    return complex(flux * math.cos(phase), flux * math.sin(phase))


def _mixed_case(
    system,
    frequency_hz: float,
    sigma_known_m: float,
    sigma_u_m: float,
    n_real: int,
    sky: str,
) -> MixedRow:
    wavelength = C_M_S / frequency_hz
    sky_fn = sky_visibility if sky == "multi" else _one_source
    amp = 0.0
    phase = 0.0
    for index in range(n_real):
        rng_gains = make_rng("gains", index)
        rng_known = make_rng(
            "position-known",
            index,
            _sigma_tag(sigma_known_m),
            _freq_tag(frequency_hz),
            sky,
        )
        rng_unknown = make_rng("position", index, _sigma_tag(sigma_u_m), _freq_tag(frequency_hz))
        eta, phi, gains = _draw_gains(rng_gains, len(system.coords))
        known = _perturb(system.coords, sigma_known_m, rng_known)
        unknown = _perturb(system.coords, sigma_u_m, rng_unknown)
        true = tuple(
            (
                system.coords[i][0]
                + (known[i][0] - system.coords[i][0])
                + (unknown[i][0] - system.coords[i][0]),
                system.coords[i][1]
                + (known[i][1] - system.coords[i][1])
                + (unknown[i][1] - system.coords[i][1]),
            )
            for i in range(len(system.coords))
        )
        visibilities = []
        for eq in system.equations:
            dx, dy = _pair_vector(true, eq)
            visibilities.append(gains[eq.i] * gains[eq.j].conjugate() * sky_fn(dx, dy, wavelength))
        corrected, _near, _ymin = _correct(
            system, visibilities, known, system.coords, wavelength, sky_fn
        )
        eta_hat, phi_hat = solve_gains(system, corrected)
        rms_db, rms_deg = recovery_rms(eta_hat, phi_hat, eta, phi, system.coords)
        amp += rms_db
        phase += rms_deg
    count = float(n_real)
    return MixedRow(
        sky=sky,
        frequency_hz=frequency_hz,
        sigma_known_m=sigma_known_m,
        sigma_u_m=sigma_u_m,
        n_real=n_real,
        rms_amp_db=amp / count,
        rms_phase_deg=phase / count,
    )


def _geometry_rows(coords, edges) -> tuple[GeometryRow, ...]:
    rows = []
    for sigma in SIGMA_U_M:
        minima = []
        means = []
        for index in range(N_GEOMETRY):
            rng = make_rng("core-geometry", index, _sigma_tag(sigma))
            moved = _perturb(coords, sigma, rng)
            lengths = [
                math.hypot(moved[i][0] - moved[j][0], moved[i][1] - moved[j][1]) for i, j in edges
            ]
            minima.append(min(lengths))
            means.append(sum(lengths) / len(lengths))
        rows.append(
            GeometryRow(
                sigma_m=sigma,
                n_real=N_GEOMETRY,
                n_edges=len(edges),
                min_nn_mean_m=sum(minima) / len(minima),
                min_nn_worst_m=min(minima),
                mean_nn_m=sum(means) / len(means),
            )
        )
    return tuple(rows)


def _budget_from_points(
    frequency_hz: float,
    budget: str,
    target: float,
    points: Sequence[tuple[float, float]],
) -> BudgetRow:
    ordered = tuple(sorted(points, key=lambda item: item[0]))
    positive = tuple(item for item in ordered if item[0] > 0.0 and item[1] > 0.0)
    if not positive:
        raise RuntimeError(f"{budget} has no positive metric")
    bracket = None
    for left, right in zip(positive, positive[1:]):
        if (left[1] - target) * (right[1] - target) <= 0.0:
            bracket = (left, right)
            break
    wave = wavelength_m(frequency_hz)
    if bracket is None:
        if positive[-1][1] < target:
            return BudgetRow(
                frequency_hz, budget, target, "above", None, None,
                positive[-1][0], positive[-1][0], positive[-1][1], positive[-1][1],
                "log-log; metric stays under the target through the last computed sigma",
            )
        return BudgetRow(
            frequency_hz, budget, target, "below", None, None,
            positive[0][0], positive[0][0], positive[0][1], positive[0][1],
            "log-log; metric already exceeds the target at the smallest computed sigma",
        )
    (s0, m0), (s1, m1) = bracket
    if m0 > m1:
        s0, m0, s1, m1 = s1, m1, s0, m0
    sigma = _loglog(s0, m0, s1, m1, target)
    return BudgetRow(
        frequency_hz, budget, target, "inside", sigma, sigma / wave,
        s0, s1, m0, m1,
        "log-log interpolation of sigma against the metric",
    )


def _extend_loss(system, frequency_hz: float, signal_mK: float, series: list[UnknownRow]) -> list[UnknownRow]:
    rows = list(series)
    sigma = rows[-1].sigma_m
    if rows[-1].snr_loss >= SNR_LOSS_BUDGET:
        return rows
    for _step in range(EXTEND_STEPS):
        sigma *= 2.0
        rows.append(_mean_unknown(system, frequency_hz, sigma, N_REFINE, signal_mK))
        if rows[-1].snr_loss >= SNR_LOSS_BUDGET:
            break
    return rows


def _leak_points(system, frequency_hz: float, signal_mK: float, reference: UnknownRow, target: float):
    eps_target = _epsilon_for_unit_leakage(frequency_hz, signal_mK, target)
    if reference.epsilon_rms <= 0.0:
        raise RuntimeError("reference epsilon is zero")
    sigma = reference.sigma_m * eps_target / reference.epsilon_rms
    points = [(reference.sigma_m, reference.leakage)]
    for _attempt in range(3):
        row = _mean_unknown(system, frequency_hz, sigma, N_REFINE, signal_mK)
        points.append((row.sigma_m, row.leakage))
        if row.leakage <= 0.0:
            sigma *= 3.0
            continue
        if (row.leakage - target) * (reference.leakage - target) < 0.0:
            break
        scale = math.sqrt(target / row.leakage)
        sigma *= scale
    return points


def _element_psf(ell: float, em: float, coords, wave: float) -> float:
    count = len(coords)
    k = 2.0 * math.pi / wave
    real = 0.0
    imag = 0.0
    for x_m, y_m in coords:
        phase = k * (x_m * ell + y_m * em)
        real += math.cos(phase)
        imag += math.sin(phase)
    power = real * real + imag * imag
    return (power - count) / (count * (count - 1))


def _half_width(eval_psf, axis: str, wave: float, b_max_m: float) -> float:
    step = wave / (256.0 * b_max_m)

    def value(offset: float) -> float:
        if axis == "l":
            return eval_psf(offset, 0.0)
        return eval_psf(0.0, offset)

    def crossing(sign: float) -> float:
        lo = 0.0
        hi = None
        offset = step
        while offset <= 1.0:
            if value(sign * offset) <= 0.5:
                hi = offset
                lo = max(0.0, offset - step)
                break
            offset += step
        if hi is None:
            raise ValueError("half-power crossing is outside the visible hemisphere")
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if value(sign * mid) > 0.5:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    positive = crossing(1.0)
    negative = crossing(-1.0)
    return math.degrees(math.asin(positive) + math.asin(negative))


def _polish_peak(eval_psf, ell: float, em: float, step: float, main_radius: float) -> tuple[float, float, float]:
    best = abs(eval_psf(ell, em))
    current_l = ell
    current_m = em
    for _ in range(24):
        improved = False
        for dl, dm in ((step, 0.0), (-step, 0.0), (0.0, step), (0.0, -step)):
            trial_l = current_l + dl
            trial_m = current_m + dm
            if trial_l * trial_l + trial_m * trial_m > 1.0:
                continue
            if math.hypot(trial_l, trial_m) <= main_radius:
                continue
            trial = abs(eval_psf(trial_l, trial_m))
            if trial > best + 1.0e-7:
                best = trial
                current_l = trial_l
                current_m = trial_m
                improved = True
        if not improved:
            step *= 0.5
            if step < 1.0e-5:
                break
    return current_l, current_m, best


def _sidelobe(coords, wave: float, b_max_m: float, half_l_rad: float, half_m_rad: float) -> float:
    main_radius = 3.0 * max(half_l_rad, half_m_rad, 1.0e-4)
    step = wave / (4.0 * b_max_m)
    best = 0.0
    best_l = 0.0
    best_m = 0.0
    n_step = int(math.floor(1.0 / step))
    for iy in range(-n_step, n_step + 1):
        em = iy * step
        for ix in range(-n_step, n_step + 1):
            ell = ix * step
            radius = math.hypot(ell, em)
            if radius > 1.0 or radius <= main_radius:
                continue
            value = abs(_element_psf(ell, em, coords, wave))
            if value > best:
                best = value
                best_l = ell
                best_m = em
    _pl, _pm, polished = _polish_peak(
        lambda ell, em: _element_psf(ell, em, coords, wave),
        best_l,
        best_m,
        step / 4.0,
        main_radius,
    )
    best = max(best, polished)
    for ell, em in _grating_seeds(wave):
        for sign_l in (1.0, -1.0):
            for sign_m in (1.0, -1.0):
                seed_l = sign_l * ell
                seed_m = sign_m * em
                if math.hypot(seed_l, seed_m) <= main_radius:
                    continue
                _ql, _qm, seed_peak = _polish_peak(
                    lambda a, b: _element_psf(a, b, coords, wave),
                    seed_l,
                    seed_m,
                    step / 4.0,
                    main_radius,
                )
                best = max(best, seed_peak)
    if best <= 0.0:
        raise RuntimeError("sidelobe search found no sample outside the main lobe")
    return best


def _nominal_psf(system, frequency_hz: float, halo) -> PsfStat:
    wave = wavelength_m(frequency_hz)
    b_max = max_baseline_m(system.coords)

    def eval_natural(ell: float, em: float) -> float:
        return natural_psf(ell, em, wave, system.coords, halo, False)

    _l_half, fwhm_l = _half_power(eval_natural, "l", wave, b_max)
    _m_half, fwhm_m = _half_power(eval_natural, "m", wave, b_max)
    asymmetric_l = _half_width(eval_natural, "l", wave, b_max)
    asymmetric_m = _half_width(eval_natural, "m", wave, b_max)
    if abs(asymmetric_l - fwhm_l) > 1.0e-4 or abs(asymmetric_m - fwhm_m) > 1.0e-4:
        raise RuntimeError("asymmetric FWHM disagrees with _half_power on the nominal core")
    peak = 0.0
    for ell, em in _grating_seeds(wave):
        peak = max(peak, abs(eval_natural(ell, em)))
    if not _grating_seeds(wave):
        peak = _sidelobe(system.coords, wave, b_max, _l_half, _m_half)
    if peak <= 0.0:
        raise RuntimeError("nominal sidelobe is zero")
    return PsfStat(
        frequency_hz=frequency_hz,
        sigma_m=0.0,
        n_fwhm=1,
        n_sidelobe=1,
        fwhm_l_deg=fwhm_l,
        fwhm_m_deg=fwhm_m,
        fwhm_l_ratio=1.0,
        fwhm_m_ratio=1.0,
        sidelobe_abs=peak,
        sidelobe_db=20.0 * math.log10(peak),
        sidelobe_delta_db=0.0,
    )


def _psf_rows(system, frequencies, halo) -> tuple[PsfStat, ...]:
    nominal = {row.frequency_hz: row for row in (_nominal_psf(system, freq, halo) for freq in frequencies)}
    b_max = max_baseline_m(system.coords)
    rows = []
    for sigma in PSF_SIGMA_M:
        samples = {freq: [] for freq in frequencies}
        for index in range(N_PSF):
            rng = make_rng("psf-position", index, _sigma_tag(sigma))
            coords = _perturb(system.coords, sigma, rng)
            for freq in frequencies:
                wave = wavelength_m(freq)
                fwhm_l = _half_width(
                    lambda ell, em, coords=coords, wave=wave: _element_psf(ell, em, coords, wave),
                    "l",
                    wave,
                    b_max,
                )
                fwhm_m = _half_width(
                    lambda ell, em, coords=coords, wave=wave: _element_psf(ell, em, coords, wave),
                    "m",
                    wave,
                    b_max,
                )
                side = None
                if index < N_SIDELOBE:
                    half_l = math.sin(math.radians(fwhm_l / 2.0))
                    half_m = math.sin(math.radians(fwhm_m / 2.0))
                    side = _sidelobe(coords, wave, b_max, half_l, half_m)
                samples[freq].append((fwhm_l, fwhm_m, side))
        for freq in frequencies:
            base = nominal[freq]
            bunch = samples[freq]
            fwhm_l = sum(item[0] for item in bunch) / len(bunch)
            fwhm_m = sum(item[1] for item in bunch) / len(bunch)
            sides = [item[2] for item in bunch if item[2] is not None]
            side = sum(sides) / len(sides)
            side_db = 20.0 * math.log10(side)
            rows.append(
                PsfStat(
                    frequency_hz=freq,
                    sigma_m=sigma,
                    n_fwhm=N_PSF,
                    n_sidelobe=len(sides),
                    fwhm_l_deg=fwhm_l,
                    fwhm_m_deg=fwhm_m,
                    fwhm_l_ratio=fwhm_l / base.fwhm_l_deg,
                    fwhm_m_ratio=fwhm_m / base.fwhm_m_deg,
                    sidelobe_abs=side,
                    sidelobe_db=side_db,
                    sidelobe_delta_db=side_db - base.sidelobe_db,
                )
            )
    return tuple(nominal[freq] for freq in frequencies), tuple(rows)


def _load_terrain() -> tuple[tuple[TerrainRow, ...], tuple[TerrainRow, ...]]:
    with SITES_PATH.open(encoding="utf-8", newline="") as handle:
        sites = list(csv.DictReader(handle))
    with RANK_PATH.open(encoding="utf-8", newline="") as handle:
        ranking = list(csv.DictReader(handle))
    with FOOT_PATH.open(encoding="utf-8", newline="") as handle:
        footprint = list(csv.DictReader(handle))
    by_id = {row["site_id"]: row for row in sites}
    rank_by_id = {row["site_id"]: int(row["rank"]) for row in ranking}
    top = [row["site_id"] for row in ranking if int(row["rank"]) in (1, 2, 3)]
    if tuple(top) != TOP_SITES:
        raise RuntimeError("DEC-003 top three sites are not the ranking file order")
    for site_id in TOP_SITES:
        ranked = next(row for row in ranking if row["site_id"] == site_id)
        if ranked["mean_slope_deg"] != by_id[site_id]["mean_slope_deg"]:
            raise RuntimeError(f"slope mismatch for {site_id}")
        if ranked["roughness_m"] != by_id[site_id]["roughness_m"]:
            raise RuntimeError(f"roughness mismatch for {site_id}")

    def foot(site_id: str, radius_km: str, column: str) -> float | None:
        matches = [
            row for row in footprint
            if row["site_id"] == site_id and row["radius_km"] == radius_km
        ]
        if len(matches) != 1:
            return None
        return float(matches[0][column])

    def make(site_id: str) -> TerrainRow:
        slope = float(by_id[site_id]["mean_slope_deg"])
        rough = float(by_id[site_id]["roughness_m"])
        return TerrainRow(
            site_id=site_id,
            rank=rank_by_id.get(site_id),
            slope_deg=slope,
            roughness_m=rough,
            delta_h_m=SPACING_M * math.tan(math.radians(slope)),
            footprint_5_slope_deg=foot(site_id, "5.0", "mean_slope_deg"),
            footprint_10_slope_deg=foot(site_id, "10.0", "mean_slope_deg"),
            footprint_5_rough_m=foot(site_id, "5.0", "roughness_m"),
            footprint_10_rough_m=foot(site_id, "10.0", "roughness_m"),
        )

    chosen = tuple(make(site_id) for site_id in TOP_SITES)
    span_ids = (
        min(sites, key=lambda row: float(row["mean_slope_deg"]))["site_id"],
        max(sites, key=lambda row: float(row["mean_slope_deg"]))["site_id"],
        min(sites, key=lambda row: float(row["roughness_m"]))["site_id"],
        max(sites, key=lambda row: float(row["roughness_m"]))["site_id"],
    )
    notes = (
        "minimum slope",
        "maximum slope",
        "minimum roughness",
        "maximum roughness",
    )
    span = tuple(
        replace(make(site_id), note=note) for note, site_id in zip(notes, span_ids)
    )
    return chosen, span


def _orientation_rows() -> tuple[OrientRow, ...]:
    rows = []
    for alpha_deg in ORIENT_DEG:
        alpha = math.radians(alpha_deg)
        copolar = math.cos(alpha)
        cross = math.sin(alpha)
        kind = "tolerate" if cross <= ORIENT_SIN_MAX else "must correct"
        rows.append(
            OrientRow(
                alpha_deg=alpha_deg,
                copolar=copolar,
                copolar_db=20.0 * math.log10(copolar),
                crosspolar=cross,
                crosspolar_db=20.0 * math.log10(cross),
                leakage_ratio_db=20.0 * math.log10(math.tan(alpha)),
                classification=kind,
            )
        )
    return tuple(rows)


def _gain_errors(recovered: complex, truth: complex) -> tuple[float, float]:
    if abs(truth) == 0.0:
        raise RuntimeError("halo gain draw is zero")
    amp = abs(abs(recovered) / abs(truth) - 1.0)
    delta = math.atan2(recovered.imag, recovered.real) - math.atan2(truth.imag, truth.real)
    delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
    return amp, abs(math.degrees(delta))


def _halo_rows(system, halo, frequencies) -> tuple[HaloRow, ...]:
    rows = []
    core = system.coords
    radius = math.hypot(halo[0][0], halo[0][1])
    for sigma in HALO_SIGMA_M:
        for mode in ("radial", "azimuthal"):
            bucket = {
                freq: {
                    "vis": 0.0,
                    "vis_n": 0,
                    "unk_phase": 0.0,
                    "unk_amp": 0.0,
                    "known_phase": 0.0,
                    "known_amp": 0.0,
                    "tie_n": 0,
                    "bias": 0.0,
                    "rms": 0.0,
                    "len_n": 0,
                }
                for freq in frequencies
            }
            for index in range(N_HALO):
                rng = make_rng("halo-offset", mode, index, _sigma_tag(sigma))
                true = []
                for x_m, y_m in halo:
                    radial = math.hypot(x_m, y_m)
                    ux = x_m / radial
                    uy = y_m / radial
                    draw = rng.gauss(0.0, sigma) if sigma > 0.0 else 0.0
                    if mode == "radial":
                        true.append((x_m + draw * ux, y_m + draw * uy))
                    else:
                        true.append((x_m - draw * uy, y_m + draw * ux))
                true_t = tuple(true)
                lengths = [math.hypot(x_m, y_m) - radius for x_m, y_m in true_t]
                rng_gains = make_rng("halo-placement-gains", index)
                _eta, _phi, core_gains = _draw_gains(rng_gains, len(core))
                _eta_h, _phi_h, halo_gains = _draw_gains(rng_gains, len(halo))
                for freq in frequencies:
                    wave = wavelength_m(freq)
                    slot = bucket[freq]
                    for h_index, gain_h in enumerate(halo_gains):
                        vis = []
                        model_nominal = []
                        model_true = []
                        for c_index, core_gain in enumerate(core_gains):
                            dx_t = true_t[h_index][0] - core[c_index][0]
                            dy_t = true_t[h_index][1] - core[c_index][1]
                            dx_n = halo[h_index][0] - core[c_index][0]
                            dy_n = halo[h_index][1] - core[c_index][1]
                            y_true = sky_visibility(dx_t, dy_t, wave)
                            y_nominal = sky_visibility(dx_n, dy_n, wave)
                            vis.append(gain_h * core_gain.conjugate() * y_true)
                            model_nominal.append(y_nominal)
                            model_true.append(y_true)
                            delta = math.atan2(y_true.imag, y_true.real) - math.atan2(
                                y_nominal.imag, y_nominal.real
                            )
                            delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
                            slot["vis"] += delta * delta
                            slot["vis_n"] += 1
                        unknown = solve_halo_gain(vis, core_gains, model_nominal)
                        known = solve_halo_gain(vis, core_gains, model_true)
                        unk_amp, unk_phase = _gain_errors(unknown, gain_h)
                        known_amp, known_phase = _gain_errors(known, gain_h)
                        slot["unk_phase"] += unk_phase
                        slot["unk_amp"] += unk_amp
                        slot["known_phase"] += known_phase
                        slot["known_amp"] += known_amp
                        slot["tie_n"] += 1
                    for length in lengths:
                        slot["bias"] += length
                        slot["rms"] += length * length
                        slot["len_n"] += 1
            for freq in frequencies:
                slot = bucket[freq]
                wave = wavelength_m(freq)
                rows.append(
                    HaloRow(
                        frequency_hz=freq,
                        sigma_m=sigma,
                        mode=mode,
                        n_real=N_HALO,
                        phase_scale_deg=math.degrees(2.0 * math.pi * sigma / wave),
                        visibility_phase_rms_deg=math.degrees(math.sqrt(slot["vis"] / slot["vis_n"])),
                        unknown_tie_phase_deg=slot["unk_phase"] / slot["tie_n"],
                        unknown_tie_amp=slot["unk_amp"] / slot["tie_n"],
                        known_tie_phase_deg=slot["known_phase"] / slot["tie_n"],
                        known_tie_amp=slot["known_amp"] / slot["tie_n"],
                        radius_bias_m=slot["bias"] / slot["len_n"],
                        radius_rms_m=math.sqrt(slot["rms"] / slot["len_n"]),
                    )
                )
    return tuple(rows)


def _height_phase_deg(delta_z_m: float, frequency_hz: float, cos_theta: float) -> float:
    return math.degrees(2.0 * math.pi * delta_z_m * cos_theta / wavelength_m(frequency_hz))


def _lookup_unknown(rows: Sequence[UnknownRow], frequency_hz: float, sigma_m: float) -> UnknownRow:
    for row in rows:
        if row.frequency_hz == frequency_hz and _close(row.sigma_m, sigma_m):
            return row
    raise KeyError((frequency_hz, sigma_m))


def _spacing_cross(
    geometry: Sequence[GeometryRow], limit_m: float
) -> tuple[float | None, float | None, float | None]:
    """Failing grid sigma, linear crossing, and the last grid sigma still above the limit."""
    previous = None
    for row in geometry:
        if row.min_nn_mean_m < limit_m:
            interpolated = None
            lo_sigma = None
            if previous is not None and previous.min_nn_mean_m != row.min_nn_mean_m:
                frac = (previous.min_nn_mean_m - limit_m) / (
                    previous.min_nn_mean_m - row.min_nn_mean_m
                )
                interpolated = previous.sigma_m + frac * (row.sigma_m - previous.sigma_m)
                lo_sigma = previous.sigma_m
            return row.sigma_m, interpolated, lo_sigma
        previous = row
    return None, None, None


def _budget_lookup(study: Study, frequency_hz: float, budget: str) -> BudgetRow:
    for row in study.budgets:
        if row.frequency_hz == frequency_hz and row.budget == budget:
            return row
    raise KeyError((frequency_hz, budget))


def _summary(
    budgets: Sequence[BudgetRow],
    geometry: Sequence[GeometryRow],
    psf: Sequence[PsfStat],
    terrain: Sequence[TerrainRow],
    dex_planarity_m: float,
    spacing_limit_m: float,
) -> tuple[SummaryRow, ...]:
    def budget_text(budget: str) -> str:
        parts = []
        for row in budgets:
            if row.budget != budget:
                continue
            label = _mhz(row.frequency_hz)
            if row.status == "inside" and row.sigma_m is not None:
                parts.append(f"{label} MHz {_num(row.sigma_m)} m")
            elif row.status == "below":
                parts.append(f"{label} MHz below 0.005 m")
            else:
                edge = row.hi_sigma_m if row.hi_sigma_m is not None else 1.0
                parts.append(f"{label} MHz above {_num(edge)} m")
        return "; ".join(parts)

    spacing_grid, spacing_interp, spacing_lo = _spacing_cross(geometry, spacing_limit_m)
    spacing_clause = (
        f"mean minimum nearest neighbour stays at or above {_num(spacing_limit_m)} m "
        f"({format_fixed(SPACING_KEEP_FRACTION, 2)} of {format_fixed(SPACING_M, 0)} m, planning estimate)"
    )
    if spacing_grid is None:
        spacing_clause += " through the 1.00 m grid (calculated)"
    else:
        spacing_clause += (
            f"; the mean minimum first drops below that at the {_num(spacing_grid)} m grid point"
        )
        if spacing_interp is not None and spacing_lo is not None:
            spacing_clause += (
                f", between {_num(spacing_lo)} m and {_num(spacing_grid)} m; "
                f"a linear interpolation in sigma crosses {_num(spacing_limit_m)} m at "
                f"{_num(spacing_interp)} m"
            )
        spacing_clause += " (calculated)"

    beam_cross = None
    for row in psf:
        change = max(abs(row.fwhm_l_ratio - 1.0), abs(row.fwhm_m_ratio - 1.0))
        if change > FWHM_CHANGE_FRACTION or row.sidelobe_delta_db > SIDELOBE_RISE_DB:
            beam_cross = row.sigma_m
            break
    beam_clause = (
        f"core natural FWHM changes by at most {format_fixed(100.0 * FWHM_CHANGE_FRACTION, 0)} percent "
        f"and the peak sidelobe rises by at most {format_fixed(SIDELOBE_RISE_DB, 0)} dB "
        "(planning estimates)"
    )
    if beam_cross is None:
        beam_clause += " through the 2.00 m PSF grid (calculated)"
    else:
        beam_clause += f"; a grid point fails at {_num(beam_cross)} m (calculated)"

    planarity_bits = []
    for row in terrain:
        relation = "is under" if row.delta_h_m <= dex_planarity_m else "is over"
        planarity_bits.append(
            f"{row.site_id} slope-implied neighbour height {_num(row.delta_h_m)} m {relation} "
            f"{format_fixed(dex_planarity_m, 2)} m"
        )
    return (
        SummaryRow(
            "unknown core horizontal offset",
            "survey-and-model",
            "Sensitivity budget SNR loss <= 10 percent (planning estimate): "
            + budget_text(BUDGET_SNR)
            + ". Leakage proxy L <= 1 and L <= 0.2 (first-order, not a placement specification): "
            + budget_text(BUDGET_L1)
            + " and "
            + budget_text(BUDGET_L5)
            + ". DEC-009 reference band 0.05-0.20 m (planning estimate).",
        ),
        SummaryRow(
            "known core horizontal offset",
            "survey-and-model",
            "Model the surveyed position. Re-place (must correct) when the spacing rule or the beam rule fails. "
            + spacing_clause
            + ". "
            + beam_clause
            + ". Calibration residual after the visibility correction is numerical (calculated).",
        ),
        SummaryRow(
            "height and planarity",
            "survey-and-model",
            "Zenith height phase is a per-antenna phase and is absorbed by the gain phase. "
            "Off-zenith height phase is modeled once the height is surveyed. "
            "Re-level (must correct) when a planarity survey exceeds the published DEX 0.19 m figure. "
            + "; ".join(planarity_bits)
            + " (calculated from the 500 m mean slope; that baseline does not resolve 17 m).",
        ),
        SummaryRow(
            "dipole orientation",
            "tolerate / must correct",
            f"Tolerate while sin(alpha) <= {format_fixed(ORIENT_SIN_MAX, 2)} (planning estimate). "
            "Must correct (re-align) above that cross-polar fraction. "
            "A scalar co-polar factor cos(alpha) is antenna-based and is absorbed by the redundant amplitude solution.",
        ),
        SummaryRow(
            "halo radial",
            "survey-and-model",
            "A known radial offset is removed by using the surveyed halo coordinate in the tie-in. "
            "An unknown radial offset leaves a core-halo phase. "
            "Compare the ring-radius error with the published DEX 0.30 m location figure. "
            "Re-place when that location figure is the requirement being applied and the radial error exceeds it.",
        ),
        SummaryRow(
            "halo azimuthal",
            "survey-and-model",
            "Same known-versus-unknown split as the radial error for the tie-in phase. "
            "The 500 m ring radius changes only at second order in an azimuthal offset (calculated).",
        ),
    )


def _checks(study: Study) -> tuple[Check, ...]:
    checks: list[Check] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append(Check(name, passed, detail))

    identity = {
        (50.0e6, 0.05): "0.702684",
        (50.0e6, 0.20): "2.009451",
        (50.0e6, 1.0): "8.552867",
    }
    for (freq, sigma), text in identity.items():
        row = _lookup_unknown(study.unknown, freq, sigma)
        add(
            f"identity_{_mhz(freq)}_{sigma}",
            format_fixed(row.rms_phase_deg, 6) == text,
            f"{format_fixed(row.rms_phase_deg, 6)} vs {text}",
        )
    for freq in study.frequencies_hz:
        series = [row for row in study.unknown if row.frequency_hz == freq and any(_close(row.sigma_m, sigma) for sigma in SIGMA_U_M)]
        series.sort(key=lambda row: row.sigma_m)
        phase_ok = all(later.rms_phase_deg >= earlier.rms_phase_deg for earlier, later in zip(series, series[1:]))
        # A slightly negative loss is the convexity of exp(eta) while phase errors
        # are still tiny. Once the loss is clearly positive it must not fall.
        loss_ok = True
        for earlier, later in zip(series, series[1:]):
            if later.snr_loss < -1.0e-3:
                loss_ok = False
            if earlier.snr_loss > 1.0e-4 and later.snr_loss + 1.0e-9 < earlier.snr_loss:
                loss_ok = False
        add(f"phase_monotone_{_mhz(freq)}", phase_ok, "phase RMS versus sigma")
        add(f"loss_monotone_{_mhz(freq)}", loss_ok, "SNR loss versus sigma")
        zero = series[0]
        add(
            f"zero_sigma_{_mhz(freq)}",
            zero.rms_phase_deg < 1.0e-9 and zero.groups_split == 0 and zero.n_true_keys == 38,
            f"phase {zero.rms_phase_deg} splits {zero.groups_split} keys {zero.n_true_keys}",
        )
    for sigma in SIGMA_U_M:
        if sigma == 0.0:
            continue
        phases = [
            _lookup_unknown(study.unknown, freq, sigma).rms_phase_deg for freq in study.frequencies_hz
        ]
        add(
            f"freq_order_{sigma}",
            phases == sorted(phases) and phases[0] < phases[-1],
            ",".join(_num(value) for value in phases),
        )
    for row in study.known:
        unknown = _lookup_unknown(study.unknown, row.frequency_hz, row.sigma_m)
        ratio = row.rms_phase_deg / unknown.rms_phase_deg if unknown.rms_phase_deg else 1.0
        add(
            f"known_ratio_{_mhz(row.frequency_hz)}_{row.sigma_m}",
            ratio < 1.0e-6 and row.y_near_zero == 0,
            f"ratio {ratio} near {row.y_near_zero}",
        )
    mixed_zero = [row for row in study.mixed if row.sky == "multi" and row.sigma_u_m == 0.0]
    add(
        "mixed_zero_independent",
        bool(mixed_zero) and all(row.rms_phase_deg < 1.0e-8 for row in mixed_zero),
        _num(max(row.rms_phase_deg for row in mixed_zero)) if mixed_zero else "missing",
    )
    single = [row for row in study.mixed if row.sky == "single" and row.sigma_u_m > 0.0]
    grouped: dict[tuple[float, float], list[MixedRow]] = {}
    for row in single:
        grouped.setdefault((row.frequency_hz, row.sigma_u_m), []).append(row)
    single_ok = True
    for bunch in grouped.values():
        phases = [row.rms_phase_deg for row in bunch]
        if max(phases) - min(phases) > 1.0e-6:
            single_ok = False
    add("single_source_depends_on_sigma_u", single_ok and bool(grouped), "phase spread across known offsets")
    for row in study.unknown:
        if row.sigma_m == 0.0 or row.groups_split < 0:
            continue
        if row.sigma_m + 1.0e-15 < 0.005:
            continue
        add(
            f"split_{_mhz(row.frequency_hz)}_{row.sigma_m}",
            row.groups_split == study.n_multi_groups and row.n_true_keys == 276,
            f"splits {row.groups_split} keys {row.n_true_keys}",
        )
    for row in study.budgets:
        if row.status == "inside":
            metric_ok = (
                row.lo_metric is not None
                and row.hi_metric is not None
                and row.lo_metric <= row.target <= row.hi_metric
                and row.sigma_m is not None
                and row.lo_sigma_m is not None
                and row.hi_sigma_m is not None
                and min(row.lo_sigma_m, row.hi_sigma_m) <= row.sigma_m <= max(row.lo_sigma_m, row.hi_sigma_m)
            )
        elif row.status == "above":
            metric_ok = row.lo_metric is not None and row.lo_metric < row.target
        else:
            metric_ok = row.lo_metric is not None and row.lo_metric > row.target
        add(f"budget_{row.budget}_{_mhz(row.frequency_hz)}", metric_ok, row.status)
    for freq in study.frequencies_hz:
        leak = next(row for row in study.budgets if row.frequency_hz == freq and row.budget == BUDGET_L1)
        sens = next(row for row in study.budgets if row.frequency_hz == freq and row.budget == BUDGET_SNR)
        leak_sigma = leak.sigma_m if leak.sigma_m is not None else (0.0 if leak.status == "below" else 1.0e9)
        sens_sigma = sens.sigma_m if sens.sigma_m is not None else (0.0 if sens.status == "below" else 1.0e9)
        add(
            f"budget_order_{_mhz(freq)}",
            leak_sigma < sens_sigma,
            f"leak {leak_sigma} sens {sens_sigma}",
        )
    y_near = sum(row.y_near_zero for row in study.unknown) + sum(row.y_near_zero for row in study.known)
    add("y_near_zero", y_near == 0, str(y_near))
    finite = True
    for row in study.unknown:
        if not all(math.isfinite(value) for value in (
            row.rms_phase_deg, row.snr_loss, row.epsilon_rms, row.leakage, row.gamma
        )):
            finite = False
    add("finite_metrics", finite, "unknown rows")
    add("edges", study.n_edges == 38, str(study.n_edges))
    add("summary_count", len(study.summary) == 6, str(len(study.summary)))
    add(
        "nominal_50_fwhm",
        abs(next(row for row in study.nominal_psf if abs(row.frequency_hz - 50.0e6) < 1.0).fwhm_l_deg - 2.9368) < 5.0e-4,
        "core natural FWHM l at 50 MHz",
    )
    return tuple(checks)


def evaluate_study() -> Study:
    system = build_core_system()
    dex_h, dex_p, snr1, snr5 = _require_anchors(system)
    frequencies = study_frequencies_hz()
    psf_frequencies = (frequencies[2], frequencies[3])
    signal = _signal_mK()
    edges = _nominal_edges(system.coords)
    if len(edges) != 38:
        raise RuntimeError(f"nominal nearest-neighbour edge count is {len(edges)}")
    n_multi = sum(1 for group in system.groups if group.count > 1)
    unknown_rows = []
    for frequency in frequencies:
        for sigma in SIGMA_U_M:
            unknown_rows.append(_mean_unknown(system, frequency, sigma, N_REALIZATIONS, signal))
    known_rows = []
    for frequency in frequencies:
        for sigma in KNOWN_SIGMA_M:
            known_rows.append(_mean_known(system, frequency, sigma, N_KNOWN))
    mixed_rows = []
    mixed_frequencies = (frequencies[1], frequencies[3])
    for frequency in mixed_frequencies:
        for sigma_k in MIXED_SIGMA_KNOWN_M:
            for sigma_u in MIXED_SIGMA_U_M:
                mixed_rows.append(
                    _mixed_case(system, frequency, sigma_k, sigma_u, N_MIXED, "multi")
                )
    for sigma_k in MIXED_SIGMA_KNOWN_M:
        for sigma_u in MIXED_SIGMA_U_M:
            mixed_rows.append(
                _mixed_case(system, frequencies[3], sigma_k, sigma_u, N_SINGLE, "single")
            )
    geometry = _geometry_rows(system.coords, edges)
    budgets = []
    by_freq: dict[float, list[UnknownRow]] = {}
    for row in unknown_rows:
        by_freq.setdefault(row.frequency_hz, []).append(row)
    for frequency in frequencies:
        series = sorted(by_freq[frequency], key=lambda row: row.sigma_m)
        extended = _extend_loss(system, frequency, signal, series)
        budgets.append(
            _budget_from_points(
                frequency,
                BUDGET_SNR,
                SNR_LOSS_BUDGET,
                tuple((row.sigma_m, row.snr_loss) for row in extended if row.sigma_m > 0.0),
            )
        )
        reference = _lookup_unknown(series, frequency, 0.005)
        for budget, target in ((BUDGET_L1, snr1), (BUDGET_L5, snr5)):
            points = _leak_points(system, frequency, signal, reference, target)
            budgets.append(_budget_from_points(frequency, budget, target, points))
    layout = p32_configuration()
    halo = halo_coordinates(layout.n_halo, layout.halo_radius_m)
    nominal_psf, psf = _psf_rows(system, psf_frequencies, halo)
    terrain, span = _load_terrain()
    orientation = _orientation_rows()
    halo_rows = _halo_rows(system, halo, frequencies)
    clock = 0.5 * phase_drift_deg(DUMP_S, 50.0e6, ALLAN_DEVIATION)
    summary = _summary(budgets, geometry, psf, terrain, dex_p, SPACING_M * SPACING_KEEP_FRACTION)
    study = Study(
        frequencies_hz=frequencies,
        psf_frequencies_hz=psf_frequencies,
        dex_horizontal_m=dex_h,
        dex_planarity_m=dex_p,
        signal_mK=signal,
        snr1_ratio=snr1,
        snr5_ratio=snr5,
        spacing_limit_m=SPACING_M * SPACING_KEEP_FRACTION,
        n_edges=len(edges),
        n_multi_groups=n_multi,
        clock_residual_50_deg=clock,
        unknown=tuple(unknown_rows),
        known=tuple(known_rows),
        mixed=tuple(mixed_rows),
        geometry=geometry,
        budgets=tuple(budgets),
        nominal_psf=nominal_psf,
        psf=psf,
        terrain=terrain,
        terrain_span=span,
        orientation=orientation,
        halo=halo_rows,
        summary=summary,
        checks=(),
    )
    filled = Study(
        frequencies_hz=study.frequencies_hz,
        psf_frequencies_hz=study.psf_frequencies_hz,
        dex_horizontal_m=study.dex_horizontal_m,
        dex_planarity_m=study.dex_planarity_m,
        signal_mK=study.signal_mK,
        snr1_ratio=study.snr1_ratio,
        snr5_ratio=study.snr5_ratio,
        spacing_limit_m=study.spacing_limit_m,
        n_edges=study.n_edges,
        n_multi_groups=study.n_multi_groups,
        clock_residual_50_deg=study.clock_residual_50_deg,
        unknown=study.unknown,
        known=study.known,
        mixed=study.mixed,
        geometry=study.geometry,
        budgets=study.budgets,
        nominal_psf=study.nominal_psf,
        psf=study.psf,
        terrain=study.terrain,
        terrain_span=study.terrain_span,
        orientation=study.orientation,
        halo=study.halo,
        summary=study.summary,
        checks=_checks(study),
    )
    return filled


def _csv_add(rows: list[tuple[str, ...]], record: str, item: str, case: str, quantity: str, value: str, unit: str, result_class: str) -> None:
    rows.append((record, item, case, quantity, value, unit, result_class))


def csv_rows(study: Study) -> tuple[tuple[str, ...], ...]:
    rows: list[tuple[str, ...]] = []
    add = _csv_add
    add(rows, "anchor", "seed", "", "seed", str(SEED), "1", RESULT_PLANNING)
    add(rows, "anchor", "realizations", "calibration", "count", str(N_REALIZATIONS), "1", RESULT_PLANNING)
    add(rows, "anchor", "spacing", "", "spacing_m", format_fixed(SPACING_M, 0), "m", RESULT_PLANNING)
    add(rows, "anchor", "d2s", "", "d2s_mk2", format_fixed(D2S_MK2, 2), "mK^2", RESULT_CALCULATED)
    add(rows, "anchor", "signal_amplitude", "", "t_sig_mk", _num(study.signal_mK), "mK", RESULT_CALCULATED)
    add(rows, "anchor", "dex_horizontal", "", "accuracy_m", format_fixed(study.dex_horizontal_m, 2), "m", RESULT_PUBLISHED)
    add(rows, "anchor", "dex_planarity", "", "accuracy_m", format_fixed(study.dex_planarity_m, 2), "m", RESULT_PUBLISHED)
    add(rows, "anchor", "snr_loss_budget", "", "fraction", format_fixed(SNR_LOSS_BUDGET, 2), "1", RESULT_PLANNING)
    add(rows, "anchor", "spacing_keep", "", "fraction", format_fixed(SPACING_KEEP_FRACTION, 2), "1", RESULT_PLANNING)
    add(rows, "anchor", "baseline_tol", "", "tol_m", _num(BASELINE_TOL_M), "m", RESULT_CALCULATED)
    for row in study.unknown:
        case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
        add(rows, "unknown", "core", case, "rms_amp_db", _num(row.rms_amp_db), "dB", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "rms_phase_deg", _num(row.rms_phase_deg), "deg", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "phase_scale_deg", _num(row.phase_scale_deg), "deg", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "nonredundancy_deg", _num(row.nonredundancy_deg), "deg", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "gamma", _num(row.gamma), "1", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "gamma_group", _num(row.gamma_group), "1", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "incoherent_m2", _num(row.incoherent), "1", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "snr_loss", _num(row.snr_loss), "1", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "epsilon_rms", _num(row.epsilon_rms), "1", RESULT_CALCULATED)
        add(rows, "unknown", "core", case, "leakage_L", _num(row.leakage), "1", RESULT_CALCULATED)
        add(rows, "redundancy", "core", case, "groups_split", str(row.groups_split), "1", RESULT_CALCULATED)
        add(rows, "redundancy", "core", case, "n_true_keys", str(row.n_true_keys), "1", RESULT_CALCULATED)
        add(rows, "known_ignored", "core", case, "rms_phase_deg", _num(row.rms_phase_deg), "deg", RESULT_CALCULATED)
    for row in study.known:
        case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
        add(rows, "known_corrected", "core", case, "rms_amp_db", _num(row.rms_amp_db), "dB", RESULT_CALCULATED)
        add(rows, "known_corrected", "core", case, "rms_phase_deg", _num(row.rms_phase_deg), "deg", RESULT_CALCULATED)
        add(rows, "known_corrected", "core", case, "y_near_zero", str(row.y_near_zero), "1", RESULT_CALCULATED)
    for row in study.mixed:
        case = f"sky={row.sky};f={_mhz(row.frequency_hz)};sk={_num(row.sigma_known_m)};su={_num(row.sigma_u_m)}"
        add(rows, "mixed", row.sky, case, "rms_phase_deg", _num(row.rms_phase_deg), "deg", RESULT_CALCULATED)
        add(rows, "mixed", row.sky, case, "rms_amp_db", _num(row.rms_amp_db), "dB", RESULT_CALCULATED)
    for row in study.geometry:
        case = f"sigma={_num(row.sigma_m)}"
        add(rows, "spacing", "core_nn", case, "min_nn_mean_m", _num(row.min_nn_mean_m), "m", RESULT_CALCULATED)
        add(rows, "spacing", "core_nn", case, "min_nn_worst_m", _num(row.min_nn_worst_m), "m", RESULT_CALCULATED)
        add(rows, "spacing", "core_nn", case, "mean_nn_m", _num(row.mean_nn_m), "m", RESULT_CALCULATED)
    for row in study.budgets:
        case = f"f={_mhz(row.frequency_hz)};budget={row.budget}"
        add(rows, "budget", row.budget, case, "status", row.status, "text", RESULT_CALCULATED)
        add(rows, "budget", row.budget, case, "target", _num(row.target), "1", RESULT_PLANNING if row.budget == BUDGET_SNR else RESULT_CALCULATED)
        if row.sigma_m is None:
            add(rows, "budget", row.budget, case, "sigma_m", row.status, "m", RESULT_CALCULATED)
        else:
            add(rows, "budget", row.budget, case, "sigma_m", _num(row.sigma_m), "m", RESULT_CALCULATED)
            add(rows, "budget", row.budget, case, "sigma_over_lambda", _num(row.sigma_over_lambda or 0.0), "1", RESULT_CALCULATED)
        add(rows, "survey", row.budget, case, "sigma_survey_m", "below 0.005" if row.status == "below" else ("above last" if row.status == "above" else _num(row.sigma_m or 0.0)), "m", RESULT_CALCULATED)
    for row in study.nominal_psf:
        case = f"f={_mhz(row.frequency_hz)};sigma=0"
        add(rows, "psf", "nominal", case, "fwhm_l_deg", _num(row.fwhm_l_deg), "deg", RESULT_CALCULATED)
        add(rows, "psf", "nominal", case, "fwhm_m_deg", _num(row.fwhm_m_deg), "deg", RESULT_CALCULATED)
        add(rows, "psf", "nominal", case, "sidelobe_db", _num(row.sidelobe_db), "dB", RESULT_CALCULATED)
    for row in study.psf:
        case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
        add(rows, "psf", "offset", case, "fwhm_l_deg", _num(row.fwhm_l_deg), "deg", RESULT_CALCULATED)
        add(rows, "psf", "offset", case, "fwhm_m_deg", _num(row.fwhm_m_deg), "deg", RESULT_CALCULATED)
        add(rows, "psf", "offset", case, "fwhm_l_ratio", _num(row.fwhm_l_ratio), "1", RESULT_CALCULATED)
        add(rows, "psf", "offset", case, "fwhm_m_ratio", _num(row.fwhm_m_ratio), "1", RESULT_CALCULATED)
        add(rows, "psf", "offset", case, "sidelobe_db", _num(row.sidelobe_db), "dB", RESULT_CALCULATED)
        add(rows, "psf", "offset", case, "sidelobe_delta_db", _num(row.sidelobe_delta_db), "dB", RESULT_CALCULATED)
    for row in study.terrain:
        case = row.site_id
        add(rows, "terrain", "adopted", case, "slope_deg", _num(row.slope_deg), "deg", RESULT_CALCULATED)
        add(rows, "terrain", "adopted", case, "roughness_m", _num(row.roughness_m), "m", RESULT_CALCULATED)
        add(rows, "terrain", "adopted", case, "delta_h_m", _num(row.delta_h_m), "m", RESULT_CALCULATED)
        if row.footprint_5_slope_deg is not None:
            add(rows, "terrain", "adopted", case, "footprint_5_slope_deg", _num(row.footprint_5_slope_deg), "deg", RESULT_CALCULATED)
        if row.footprint_10_slope_deg is not None:
            add(rows, "terrain", "adopted", case, "footprint_10_slope_deg", _num(row.footprint_10_slope_deg), "deg", RESULT_CALCULATED)
    for row in study.terrain_span:
        case = row.note
        add(rows, "terrain", "span", case, "site_id", row.site_id, "text", RESULT_CALCULATED)
        add(rows, "terrain", "span", case, "slope_deg", _num(row.slope_deg), "deg", RESULT_CALCULATED)
        add(rows, "terrain", "span", case, "roughness_m", _num(row.roughness_m), "m", RESULT_CALCULATED)
        add(rows, "terrain", "span", case, "delta_h_m", _num(row.delta_h_m), "m", RESULT_CALCULATED)
        for freq in study.frequencies_hz:
            phase_z = _height_phase_deg(row.delta_h_m, freq, 1.0)
            phase_off = _height_phase_deg(row.delta_h_m, freq, math.cos(math.radians(OFF_ZENITH_DEG)))
            tag = f"{case};f={_mhz(freq)}"
            add(rows, "terrain", "phase", tag, "zenith_deg", _num(phase_z), "deg", RESULT_CALCULATED)
            add(rows, "terrain", "phase", tag, "offzenith_deg", _num(phase_off), "deg", RESULT_CALCULATED)
            add(rows, "terrain", "phase", tag, "differential_deg", _num(phase_z - phase_off), "deg", RESULT_CALCULATED)
    for row in study.orientation:
        case = f"alpha={format_fixed(row.alpha_deg, 1)}"
        add(rows, "orientation", "dipole", case, "copolar_db", _num(row.copolar_db), "dB", RESULT_CALCULATED)
        add(rows, "orientation", "dipole", case, "crosspolar_db", _num(row.crosspolar_db), "dB", RESULT_CALCULATED)
        add(rows, "orientation", "dipole", case, "class", row.classification, "text", RESULT_PLANNING)
    for row in study.halo:
        case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)};mode={row.mode}"
        add(rows, "halo", row.mode, case, "phase_scale_deg", _num(row.phase_scale_deg), "deg", RESULT_CALCULATED)
        add(rows, "halo", row.mode, case, "visibility_phase_rms_deg", _num(row.visibility_phase_rms_deg), "deg", RESULT_CALCULATED)
        add(rows, "halo", row.mode, case, "unknown_tie_phase_deg", _num(row.unknown_tie_phase_deg), "deg", RESULT_CALCULATED)
        add(rows, "halo", row.mode, case, "known_tie_phase_deg", _num(row.known_tie_phase_deg), "deg", RESULT_CALCULATED)
        add(rows, "halo", row.mode, case, "radius_bias_m", _num(row.radius_bias_m), "m", RESULT_CALCULATED)
        add(rows, "halo", row.mode, case, "radius_rms_m", _num(row.radius_rms_m), "m", RESULT_CALCULATED)
    for row in study.summary:
        add(rows, "summary", row.mode, "", "class", row.classification, "text", RESULT_PLANNING)
        add(rows, "summary", row.mode, "", "threshold", row.threshold, "text", RESULT_CALCULATED)
    for item in study.checks:
        add(rows, "check", item.name, "", "passed", "pass" if item.passed else "fail", "text", RESULT_CALCULATED)
    return tuple(rows)


def render_csv(study: Study) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADERS)
    for row in csv_rows(study):
        if len(row) != len(CSV_HEADERS):
            raise RuntimeError("CSV row width does not match the header")
        writer.writerow(row)
    return buffer.getvalue()


def _budget_phrase(row: BudgetRow) -> str:
    if row.status == "inside" and row.sigma_m is not None:
        waves = row.sigma_over_lambda or 0.0
        return f"{_num(row.sigma_m)} m ({_num(waves)} wavelengths, calculated)"
    if row.status == "below":
        return "below 0.005 m (calculated)"
    edge = row.hi_sigma_m if row.hi_sigma_m is not None else 1.0
    return f"above {_num(edge)} m (calculated)"


def render_markdown(study: Study) -> str:
    lines: list[str] = []
    lines.append("# P32 placement-tolerance budget (v1)")
    lines.append("")
    lines.append(
        "Calculated quantities use `sim.placement_tolerance`. "
        "Primary inputs are `sim/beamformer_cal.py`, `sim/pathfinder_ref.py`, "
        "`sim/emissions_budget.py`, `sim/intercluster_scaling.py`, "
        "`data/candidate_sites_v1.csv`, and `results/ranking_adopted.csv`. "
        "No quantity in this file is a measurement of a placed antenna. "
        "This study changes no decision. It closes no issue. "
        "DEC-005 through DEC-010 stay as adopted. "
        "Issue #11 and issue #13 remain open."
    )
    lines.append("")
    lines.append("## Definitions")
    lines.append("")
    lines.append(
        "An unknown offset is the Section 7 model. Each core coordinate is an independent "
        f"Gaussian of standard deviation sigma_u. The seed is {SEED}. "
        f"The calibration mean uses {N_REALIZATIONS} realizations (planning estimate, the DEC-009 count). "
        "True visibilities use the perturbed positions. Grouping and the design matrix use the nominal grid. "
        "The main sweep is noiseless."
    )
    lines.append("")
    lines.append(
        "A known offset is removed before that solve. "
        "With several sky sources a baseline error is not one phase factor, so the correction is "
        "V_corr = V_meas * y(b_nominal) / y(b_true), where y is sky_visibility. "
        "Gains cancel in the ratio. "
        f"A denominator or a model amplitude below {format_sci(Y_ABS_MIN)} refuses the correction and is counted. "
        "The refused count in this run is zero (calculated). "
        "Imaging with surveyed positions uses the true geometry. "
        "The visibility ratio is the redundant-calibration form of that statement."
    )
    lines.append("")
    lines.append(
        "Positions that are known but ignored by the solver are the unknown case. "
        f"A nominal group splits when two member baselines differ by more than {format_sci(BASELINE_TOL_M)} m, "
        "the numerical key tolerance in `sim.pathfinder_ref`. "
        f"The core has {next(row.n_true_keys for row in study.unknown if row.sigma_m == 0.0)} nominal groups, "
        f"of which {study.n_multi_groups} have more than one member (calculated)."
    )
    lines.append("")
    lines.append(
        "The first-order sensitivity factor uses the residual complex gains after the same degeneracy projection as recovery_rms. "
        "r_i = g_hat_i / g_i in that subspace. "
        "m_ij = r_i conj(r_j). "
        "Gamma is the absolute value of the mean of m_ij over the 276 core baselines. "
        "The within-group retention is the mean over the 38 groups of the absolute value of the mean of m_ij inside the group. "
        "The incoherent retention is the mean of |m_ij|^2. "
        "The power-spectrum signal is taken to scale as Gamma^2, so SNR_eff/SNR = Gamma^2 and the SNR loss is 1 - Gamma^2. "
        "The reported loss is the mean of that quantity over realizations. "
        f"The sensitivity budget is an SNR loss of {format_fixed(100.0 * SNR_LOSS_BUDGET, 0)} percent or less (planning estimate). "
        "k = 0.1 Mpc^-1 is the pathfinder mode. This factor multiplies the signal. It does not recompute the Koopmans noise formula."
    )
    lines.append("")
    lines.append(
        "The first-order leakage model takes epsilon_rms as the RMS, over the 24 core elements, of |r_i - 1|. "
        "The reported epsilon_rms is the mean of that RMS over realizations. "
        "The leaked foreground amplitude fraction is epsilon_rms. The leaked power fraction is epsilon_rms^2. "
        f"T_sig = sqrt(D2s) = {_num(study.signal_mK)} mK, from D2s = {format_fixed(D2S_MK2, 2)} mK^2 "
        "(calculated, published; Mondal and Barkana 2023, arXiv:2305.08593). "
        "T_sky is system_temperature_k(nu), converted from K to mK. "
        "L = (T_sky / T_sig)^2 * epsilon_rms^2. "
        "L is leaked power over signal power. "
        f"The SNR = 1 threshold in `sim.intercluster_scaling` is D2n/D2s = {format_fixed(study.snr1_ratio, 0)}. "
        f"The SNR = 5 threshold is D2n/D2s = {format_fixed(study.snr5_ratio, 1)}. "
        "L <= 1 means the leaked power is at most the signal, which equals the noise at the SNR = 1 threshold. "
        "L <= 0.2 means the leaked power is at most the noise at the SNR = 5 threshold. "
        "Foreground avoidance and subtraction are omitted. "
        "A published Dark Ages foreground-to-signal leakage requirement was not found in the sources reviewed. "
        "The leakage column is a proxy. It is not a placement specification."
    )
    lines.append("")
    lines.append("## Unknown-offset calibration")
    lines.append("")
    lines.append(
        "Phase RMS at 50 MHz is 0.702684 deg at 0.05 m, 2.009451 deg at 0.20 m, and 8.552867 deg at 1.00 m "
        "(calculated). Those three values match `position_rows` in `sim.beamformer_cal` at six decimal places. "
        "The phase scale is 2 pi sigma sqrt(2) / lambda (calculated)."
    )
    lines.append("")
    cal_body = []
    for row in study.unknown:
        cal_body.append((
            _mhz(row.frequency_hz),
            _num(row.sigma_m),
            _num(row.rms_amp_db),
            _num(row.rms_phase_deg),
            _num(row.phase_scale_deg),
            _num(row.nonredundancy_deg),
            str(row.groups_split),
            str(row.n_true_keys),
        ))
    lines.append(_table(
        ("Frequency (MHz)", "sigma_u (m)", "Amp RMS (dB)", "Phase RMS (deg)", "Phase scale (deg)", "Non-redundancy (deg)", "Groups split", "True keys"),
        cal_body,
    ))
    lines.append("")
    lines.append(
        "At every sigma_u above zero in this grid, all "
        f"{study.n_multi_groups} multi-member groups split and the 276 baselines have 276 distinct true keys (calculated). "
        "The key tolerance is 1e-6 m, so any deployment-scale offset splits the exact groups. "
        "The calibration error that matters is the phase RMS, not the split count. "
        "With the positions in the model, the split does not set the residual."
    )
    lines.append("")
    lines.append("## Known offset")
    lines.append("")
    lines.append(
        f"The corrected residual below uses the first {N_KNOWN} realizations of the same position and gain draws (planning estimate for the shorter count). "
        "It is numerical beside the unknown residual."
    )
    lines.append("")
    known_body = []
    for row in study.known:
        unknown = _lookup_unknown(study.unknown, row.frequency_hz, row.sigma_m)
        known_body.append((
            _mhz(row.frequency_hz),
            _num(row.sigma_m),
            _num(row.rms_phase_deg),
            _num(unknown.rms_phase_deg),
            _num(row.rms_amp_db),
            str(row.y_near_zero),
        ))
    lines.append(_table(
        ("Frequency (MHz)", "sigma (m)", "Corrected phase (deg)", "Unknown phase (deg)", "Corrected amp (dB)", "Refused corrections"),
        known_body,
    ))
    lines.append("")
    lines.append(
        "Known positions that the solver ignores reproduce the unknown column. "
        "Redundancy loss matters for calibration when the solver ignores the positions."
    )
    lines.append("")
    lines.append("## Mixed known offset and survey residual")
    lines.append("")
    lines.append(
        "The surveyed coordinate is the nominal grid plus the known offset. "
        "The true coordinate adds an independent unknown residual of standard deviation sigma_u. "
        "The correction uses y(b_nominal) / y(b_surveyed). "
        f"The multi-source rows use {N_MIXED} realizations at 17 MHz and 50 MHz (planning estimate). "
        "A one-source control uses the first entry of SKY_SOURCES."
    )
    lines.append("")
    mixed_body = []
    for row in study.mixed:
        mixed_body.append((
            row.sky,
            _mhz(row.frequency_hz),
            _num(row.sigma_known_m),
            _num(row.sigma_u_m),
            _num(row.rms_phase_deg),
            _num(row.rms_amp_db),
        ))
    lines.append(_table(
        ("Sky", "Frequency (MHz)", "sigma_known (m)", "sigma_u (m)", "Phase RMS (deg)", "Amp RMS (dB)"),
        mixed_body,
    ))
    lines.append("")
    lines.append(
        "At sigma_u = 0 the corrected phase is numerical for every known offset in the table (calculated). "
        "The one-source residual is the same at both known offsets for a fixed sigma_u (calculated): "
        "a single phase factor depends only on the unknown baseline. "
        "The four-source sky does not factor that way. "
        "Its corrected phase tracks sigma_u and also moves with the known offset (calculated)."
    )
    lines.append("")
    lines.append("## Power-spectrum map")
    lines.append("")
    ps_body = []
    for row in study.unknown:
        ps_body.append((
            _mhz(row.frequency_hz),
            _num(row.sigma_m),
            _num(row.gamma),
            _num(row.gamma_group),
            _num(row.incoherent),
            _num(row.snr_loss),
            _num(row.epsilon_rms),
            _num(row.leakage),
        ))
    lines.append(_table(
        ("Frequency (MHz)", "sigma_u (m)", "Gamma", "Group Gamma", "Mean \\|m\\|^2", "SNR loss", "epsilon_rms", "L"),
        ps_body,
    ))
    lines.append("")
    lines.append(
        "Labels on this table: Gamma, the SNR loss, epsilon_rms, and L are first-order and calculated. "
        "sigma_u is a planning estimate. "
        f"The epsilon that produces L = 1 is T_sig / T_sky. "
        "At "
        + ", ".join(
            f"{_mhz(freq)} MHz it is {_num(_epsilon_for_unit_leakage(freq, study.signal_mK, 1.0))}"
            for freq in study.frequencies_hz
        )
        + " (calculated). "
        "A pure phase error of that size is approximately that many radians. "
        "The small-angle translation is a reading aid. The tabulated epsilon_rms already includes amplitude and phase. "
        "At 5 MHz through 1.00 m, Gamma sits slightly above 1 and the SNR loss is slightly negative (calculated). "
        "The projected log-amplitude residuals have mean zero, and exp(eta) is convex, so the coherent amplitude "
        "factor sits above 1 while the phase errors are still a fraction of a degree. "
        "That bias is below 1e-4 on the tabulated grid. It is not a sensitivity gain. "
        "The 10 percent budget is the later crossing, where phase washout drives Gamma below 1."
    )
    lines.append("")
    sky_bits = []
    for freq in study.frequencies_hz:
        sky_bits.append(f"{_mhz(freq)} MHz sky temperature {_num(system_temperature_k(freq))} K")
    lines.append(
        "Sky temperatures, from system_temperature_k, are "
        + "; ".join(sky_bits)
        + " (calculated). The model is 5000 K (nu/50 MHz)^-2.5 (planning estimate, published; Polidan et al. 2024 eq. 2, arXiv:2404.03840)."
    )
    lines.append("")
    lines.append("## Allowable unknown sigma")
    lines.append("")
    lines.append(
        "Each allowable sigma is a log-log interpolation between computed points. "
        f"The SNR-loss search extends past 1.00 m by doubling, at most {EXTEND_STEPS} times, when the main sweep stays under 10 percent. "
        f"Those extension points use {N_REFINE} realizations (planning estimate). "
        "The leakage search places extra points below 0.005 m around the sigma implied by a linear epsilon, then interpolates. "
        "A result outside the computed points is reported as below 0.005 m or above the last computed sigma."
    )
    lines.append("")
    budget_body = []
    for row in study.budgets:
        budget_body.append((
            _mhz(row.frequency_hz),
            row.budget,
            _num(row.target),
            row.status,
            _budget_phrase(row),
        ))
    lines.append(_table(
        ("Frequency (MHz)", "Budget", "Target", "Status", "Allowable sigma_u"),
        budget_body,
    ))
    lines.append("")
    lines.append(
        "The required survey accuracy is this allowable sigma_u. "
        "The unknown residual is the survey error. "
        f"On the sensitivity budget the allowable residual at 50 MHz is {_budget_phrase(_budget_lookup(study, study.frequencies_hz[3], BUDGET_SNR))}. "
        f"At 5 MHz it is {_budget_phrase(_budget_lookup(study, study.frequencies_hz[0], BUDGET_SNR))}. "
        f"The leakage proxy at 50 MHz for L = 1 is {_budget_phrase(_budget_lookup(study, study.frequencies_hz[3], BUDGET_L1))}. "
        "The sensitivity figures are the operative calibration budget (planning estimate of the 10 percent loss; sigma calculated). "
        "The leakage figures are the first-order proxy and are not a placement specification. "
        "Rover odometry and visual-localization accuracy: not found in the sources reviewed. "
        "In-situ self-calibration accuracy of antenna positions from visibilities: not found in the sources reviewed. "
        "Orosz et al. 2019 Table 1 gives HERA position levels of 0.004 m, 0.02 m, and 0.1 m "
        "(published levels, arXiv:1809.09728; not a survey accuracy achieved here). "
        f"The published DEX location figure is <= {format_fixed(study.dex_horizontal_m, 2)} m, "
        f"and the published planarity figure is <= {format_fixed(study.dex_planarity_m, 2)} m "
        "(Brinkerink et al. 2025, arXiv:2504.03418). "
        "The DEC-009 planning tolerance is 0.05 m to 0.20 m. "
        "Those three statements are requirements or input levels. They are not measured placement accuracies. "
        "At 50 MHz the allowable sensitivity residual is wider than the published DEX 0.30 m location figure and wider than the DEC-009 band. "
        "The leakage-proxy residual is far smaller than both. "
        "Polidan et al. 2024 state that array geometry must be known to a high degree (published, arXiv:2404.03840). "
        "They do not give a metre tolerance in the sources used here."
    )
    lines.append("")
    lines.append("## Re-placement of a known offset")
    lines.append("")
    lines.append(
        "A surveyed offset can be modeled. Re-placement is for a geometry change the model does not undo. "
        f"The spacing rule uses {format_fixed(SPACING_KEEP_FRACTION, 2)} of the {format_fixed(SPACING_M, 0)} m core spacing, "
        f"which is {_num(study.spacing_limit_m)} m (planning estimate). "
        "The statistic is the mean, over "
        f"{N_GEOMETRY} geometry realizations, of the minimum length among the {study.n_edges} nominal nearest-neighbour edges. "
        "An emissions limit on reduced spacing: not found in the sources reviewed. "
        "DEC-007 uses 17 m as a fixed core-spacing distance. "
        "The near-field boundary lambda / (2 pi) is reported as context from `sim.emissions_budget` and is not a placement limit."
    )
    lines.append("")
    space_body = []
    for row in study.geometry:
        space_body.append((
            _num(row.sigma_m),
            _num(row.min_nn_mean_m),
            _num(row.min_nn_worst_m),
            _num(row.mean_nn_m),
            "yes" if row.min_nn_mean_m < study.spacing_limit_m else "no",
        ))
    lines.append(_table(
        ("sigma (m)", "Mean of min NN (m)", "Worst min NN (m)", "Mean edge (m)", "Below 0.90 spacing"),
        space_body,
    ))
    lines.append("")
    near_body = []
    for freq in study.frequencies_hz:
        near_body.append((_mhz(freq), _num(near_field_boundary_m(freq))))
    lines.append(_table(("Frequency (MHz)", "Near-field boundary (m)"), near_body))
    lines.append("")
    lines.append(
        "The beam rule is a core natural-weight beam. "
        "FWHM uses the half-power definition in `sim.beamformer_cal`. "
        "On the nominal grid it calls `_half_power`. "
        "On an offset grid the two sides are measured separately because the symmetry check in `_half_power` is for the regular grid. "
        "The sidelobe is the maximum of |PSF| outside three half-widths of the main lobe, "
        "from an element-sum grid with step lambda / (4 b_max) and a local polish, including the grating seeds. "
        "That element sum is the natural-weight definition in `natural_psf`. "
        f"FWHM uses {N_PSF} realizations and the sidelobe uses {N_SIDELOBE} (planning estimates). "
        f"Re-place when the mean FWHM changes by more than {format_fixed(100.0 * FWHM_CHANGE_FRACTION, 0)} percent "
        f"or the mean peak sidelobe rises by more than {format_fixed(SIDELOBE_RISE_DB, 0)} dB (planning estimates)."
    )
    lines.append("")
    psf_body = []
    for row in list(study.nominal_psf) + list(study.psf):
        psf_body.append((
            _mhz(row.frequency_hz),
            _num(row.sigma_m),
            _num(row.fwhm_l_deg),
            _num(row.fwhm_m_deg),
            _num(row.fwhm_l_ratio),
            _num(row.fwhm_m_ratio),
            _num(row.sidelobe_db),
            _num(row.sidelobe_delta_db),
        ))
    lines.append(_table(
        ("Frequency (MHz)", "sigma (m)", "FWHM l (deg)", "FWHM m (deg)", "l ratio", "m ratio", "Sidelobe (dB)", "Sidelobe change (dB)"),
        psf_body,
    ))
    lines.append("")
    lines.append(
        "The nominal peak outside the main lobe is the core grating lobe. "
        "It is 0 dB once that lobe is inside the visible hemisphere (calculated). "
        "At the grating coordinate the wavelength cancels, so a fixed physical offset moves that lobe by the same factor at both PSF frequencies (calculated). "
        "The lobe falls as the offset grows. "
        "The re-placement rule trips when the lobe rises by more than 1 dB. A fall does not trip it. "
        "The FWHM ratio is nearly the same at the two frequencies because both beams scale with wavelength (calculated)."
    )
    lines.append("")
    spacing_grid, spacing_interp, spacing_lo = _spacing_cross(study.geometry, study.spacing_limit_m)
    spacing_sentence = (
        f"Re-place a known offset when the mean minimum nearest neighbour is below {_num(study.spacing_limit_m)} m, "
        f"or when either core FWHM ratio leaves the {format_fixed(100.0 * FWHM_CHANGE_FRACTION, 0)} percent band, "
        f"or when the grating lobe rises by more than {format_fixed(SIDELOBE_RISE_DB, 0)} dB "
        "(planning estimates for the three thresholds)."
    )
    if spacing_grid is not None and spacing_interp is not None and spacing_lo is not None:
        spacing_sentence += (
            f" The mean minimum crosses {_num(study.spacing_limit_m)} m between {_num(spacing_lo)} m and {_num(spacing_grid)} m. "
            f"Linear interpolation in sigma places that crossing at {_num(spacing_interp)} m (calculated)."
        )
    lines.append(spacing_sentence)
    lines.append("")
    lines.append(
        "The DEC-009 reference band remains 0.05 m to 0.20 m (planning estimate). "
        "This study does not replace that band. "
        "Inside the band, a known offset is surveyed and modeled. "
        "Re-placement follows the spacing rule and the beam rule above. "
        "Through the 2.00 m PSF grid the FWHM change stays inside 10 percent and the grating lobe falls, "
        "so the beam rule does not call for re-placement (calculated)."
    )
    lines.append("")
    lines.append("## Height and planarity")
    lines.append("")
    lines.append(
        f"Neighbour height is {format_fixed(SPACING_M, 0)} m * tan(mean slope). "
        f"The slope baseline is {format_fixed(SLOPE_BASELINE_M, 0)} m and the roughness window is {format_fixed(ROUGHNESS_SPAN_M, 0)} m "
        "(planning estimates; `sim.extract_sites`, method in `docs/site-candidates-v1.md`). "
        "Neither window resolves 17 m. "
        "The adopted slopes are the `candidate_sites_v1.csv` values joined to `ranking_adopted.csv`. "
        "The 5 km and 10 km rows in `footprint_check_v1.csv` are a radius check, not the adopted slope. "
        f"The off-zenith example is {format_fixed(OFF_ZENITH_DEG, 0)} degrees (planning estimate). "
        "Phase is 2 pi delta_z cos(theta_z) / lambda. "
        "At zenith, cos(theta_z) = 1 and the phase is a direction-independent antenna phase, absorbed by the gain phase. "
        "The difference between zenith and the example angle is not absorbed by one gain phase."
    )
    lines.append("")
    terrain_body = []
    for row in study.terrain:
        terrain_body.append((
            row.site_id,
            str(row.rank or ""),
            _num(row.slope_deg),
            _num(row.roughness_m),
            _num(row.delta_h_m),
            _num(row.footprint_5_slope_deg or 0.0),
            _num(row.footprint_10_slope_deg or 0.0),
        ))
    lines.append(_table(
        ("Site", "Rank", "Slope (deg)", "Roughness (m)", "Neighbour height (m)", "5 km slope (deg)", "10 km slope (deg)"),
        terrain_body,
    ))
    lines.append("")
    span_bits = []
    for row in study.terrain_span:
        span_bits.append(
            f"{row.note}: {row.site_id}, slope {_num(row.slope_deg)} deg, roughness {_num(row.roughness_m)} m, "
            f"neighbour height {_num(row.delta_h_m)} m"
        )
    lines.append(
        "The slope and roughness extremes over the 13 candidate sites are "
        + "; ".join(span_bits)
        + " (calculated)."
    )
    lines.append("")
    phase_body = []
    samples = list(study.terrain) + [
        TerrainRow(
            "DEX_PLANARITY",
            None,
            float("nan"),
            study.dex_planarity_m,
            study.dex_planarity_m,
            None,
            None,
            None,
            None,
        )
    ]
    for row in samples:
        for freq in study.frequencies_hz:
            zenith = _height_phase_deg(row.delta_h_m, freq, 1.0)
            off = _height_phase_deg(row.delta_h_m, freq, math.cos(math.radians(OFF_ZENITH_DEG)))
            phase_body.append((
                row.site_id,
                _mhz(freq),
                _num(row.delta_h_m),
                _num(zenith),
                _num(off),
                _num(zenith - off),
            ))
    lines.append(_table(
        ("Case", "Frequency (MHz)", "delta_z (m)", "Zenith phase (deg)", "30 deg phase (deg)", "Differential (deg)"),
        phase_body,
    ))
    lines.append("")
    lines.append(
        "Roughness on the 1000 m window is an alternate height scale, not a 17 m planarity measurement. "
        f"It is larger than the published {format_fixed(study.dex_planarity_m, 2)} m planarity figure at every adopted site (calculated). "
        "That comparison does not by itself fail the DEX planarity requirement."
    )
    lines.append("")
    lines.append("## Dipole orientation")
    lines.append("")
    lines.append(
        "The element pattern in the calibration model is isotropic. "
        "A rotation alpha multiplies the co-polar voltage by cos(alpha) and the cross-polar voltage by sin(alpha). "
        "The co-polar factor is antenna-based, so the redundant amplitude solution absorbs it. "
        "Cross-polar leakage is outside that single-polarization model. "
        f"The planning threshold is sin(alpha) = {format_fixed(ORIENT_SIN_MAX, 2)}. "
        "A direction-dependent beam difference between redundant elements is not calculated."
    )
    lines.append("")
    orient_body = []
    for row in study.orientation:
        orient_body.append((
            format_fixed(row.alpha_deg, 1),
            _num(row.copolar_db),
            _num(row.crosspolar),
            _num(row.crosspolar_db),
            _num(row.leakage_ratio_db),
            row.classification,
        ))
    lines.append(_table(
        ("alpha (deg)", "Co-polar (dB)", "sin(alpha)", "Cross-polar (dB)", "tan(alpha) (dB)", "Class"),
        orient_body,
    ))
    lines.append("")
    lines.append("## Halo ring")
    lines.append("")
    lines.append(
        "Eight halo elements sit on the 500 m ring (planning estimate, DEC-005). "
        "A radial offset is along the radius. An azimuthal offset is the tangential displacement in metres. "
        f"The ensemble has {N_HALO} realizations (planning estimate). "
        "The phase scale is 2 pi sigma / lambda for a fully projected one-element offset (calculated). "
        "The visibility phase is the RMS argument difference between the true and nominal core-halo sky visibilities. "
        "The unknown tie-in solves each halo gain with the nominal sky model. "
        "The known tie-in uses the true sky model. "
        f"The DEC-006 first-order clock residual at 50 MHz over the {format_fixed(DUMP_S, 0)} s dump is "
        f"{_num(study.clock_residual_50_deg)} deg (calculated)."
    )
    lines.append("")
    halo_body = []
    for row in study.halo:
        if row.frequency_hz not in (study.frequencies_hz[2], study.frequencies_hz[3]) and row.sigma_m not in (0.05, 0.30):
            continue
        halo_body.append((
            _mhz(row.frequency_hz),
            row.mode,
            _num(row.sigma_m),
            _num(row.phase_scale_deg),
            _num(row.visibility_phase_rms_deg),
            _num(row.unknown_tie_phase_deg),
            _num(row.known_tie_phase_deg),
            _num(row.radius_bias_m),
            _num(row.radius_rms_m),
        ))
    lines.append(_table(
        ("Frequency (MHz)", "Mode", "sigma (m)", "Scale (deg)", "Visibility RMS (deg)", "Unknown tie (deg)", "Known tie (deg)", "Radius bias (m)", "Radius RMS (m)"),
        halo_body,
    ))
    lines.append("")
    lines.append(
        "The full halo grid, including 5 MHz and 17 MHz, is in `results/placement_tolerance_v1.csv`. "
        "A known halo position drives the tie-in phase to the numerical floor (calculated). "
        "An unknown halo position leaves the tie-in residual in the table (calculated). "
        "The visibility-phase RMS is the argument of the four-source sky model, so it does not have to rise at every step in frequency. "
        "The geometric scale in the scale column does. "
        "The same known-versus-unknown split applies to the halo as to the core: a surveyed halo coordinate is modeled, and an unknown halo coordinate remains in the tie-in."
    )
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(
        "Classes are tolerate, survey-and-model, and must correct (re-place or re-level). "
        "Thresholds carry the labels in the threshold cell."
    )
    lines.append("")
    summary_body = [(row.mode, row.classification, row.threshold) for row in study.summary]
    lines.append(_table(("Error mode", "Class", "Threshold"), summary_body))
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    check_body = [(item.name, "pass" if item.passed else "fail", item.detail) for item in study.checks]
    lines.append(_table(("Check", "Result", "Detail"), check_body))
    lines.append("")
    lines.append(
        "Regenerate the tables with `python3 -m sim.placement_tolerance`. "
        "The machine-readable grid is `results/placement_tolerance_v1.csv`."
    )
    lines.append("")
    return "\n".join(lines)


def render_document(study: Study | None = None) -> str:
    result = study if study is not None else evaluate_study()
    lines = [
        "# Placement tolerance of the P32 array (v1)",
        "",
        "This note is the placement-tolerance budget for one P32 cluster. "
        "It informs DEC-009 (issue #11) and DEC-010 (issue #13). "
        "It changes no decision. It closes no issue. "
        "DEC-005, DEC-006, DEC-007, DEC-008, DEC-009, and DEC-010 stay as adopted. "
        "Issue #11 and issue #13 remain open "
        "([PixnBits/lunar-21cm-array#11](https://github.com/PixnBits/lunar-21cm-array/issues/11), "
        "[PixnBits/lunar-21cm-array#13](https://github.com/PixnBits/lunar-21cm-array/issues/13)). "
        "Package 6 in the Phase-1 program still has no adopted pass/fail statistic. "
        "The thresholds below are planning estimates of this study unless a row says published or calculated.",
        "",
        "Regenerate the result tables with `python3 -m sim.placement_tolerance`. "
        "That command writes `results/placement_tolerance_v1.csv` and `results/placement_tolerance_v1.md`. "
        "This narrative is `render_document()` in `sim/placement_tolerance.py` and embeds that result text.",
        "",
        "## Method",
        "",
        "The core is the 6 by 4 grid at 17 m. The halo is eight elements on a 500 m ring. "
        "Both are the P32 layout from `sim.pathfinder_ref` (planning estimates, DEC-005). "
        "Frequencies are 5 MHz, 17 MHz, the z = 51 line `observed_frequency_hz(51)`, and 50 MHz. "
        "The unknown-offset solver, the sky, the degeneracy projection, and the natural beam definition are imported from `sim.beamformer_cal`. "
        "Constants are not re-typed. "
        "The redundant-calibration degeneracy structure follows Liu et al. 2010 (arXiv:1001.5268) and Dillon et al. 2020 (arXiv:2003.08399), as already used in that module.",
        "",
        "Four position cases are separated. "
        "Unknown: the solver sees the nominal groups while the sky is evaluated on the true baselines. "
        "Known and used: the measured visibility is multiplied by y(b_nominal) / y(b_true) and the same solver runs. "
        "Known and ignored: the positions are recorded and then withheld from the solver, which returns the unknown residual. "
        "Mixed: the surveyed baseline replaces the true baseline in the denominator, so the residual is what the survey missed.",
        "",
        "The power-spectrum maps are first-order. "
        "SNR loss is 1 - Gamma^2 with Gamma the coherent baseline retention of the residual gains. "
        "Leakage L multiplies (T_sky / T_sig)^2 by epsilon_rms^2. "
        "T_sky is the pathfinder sky temperature. T_sig is sqrt(D2s). "
        "No foreground filter is applied. "
        "Allowable sigma values use log-log interpolation on the computed curve.",
        "",
        "Terrain heights use the SLDEM2015 slope and roughness already reduced in `data/candidate_sites_v1.csv`. "
        "The reduction method is `docs/site-candidates-v1.md`. "
        "The DEC-003 order is `results/ranking_adopted.csv`.",
        "",
        "## Results",
        "",
        "\n".join(render_markdown(result).rstrip().splitlines()[2:]),
        "",
        "## Limitations",
        "",
        "The element pattern is isotropic and the main sweep is noiseless. "
        f"Calibration means use {N_REALIZATIONS} realizations. "
        f"Known-offset residuals use {N_KNOWN}. Mixed rows use {N_MIXED}. "
        f"Beam sidelobes use {N_SIDELOBE} realizations on a step of lambda / (4 b_max). "
        "That search follows the natural-weight element sum. It is coarser than `peak_sidelobe`.",
        "",
        "The leakage proxy treats the whole sky temperature as a foreground that leaks at fraction epsilon_rms. "
        "Avoidance and subtraction are omitted, so L is far above 1 across the 0.005 m to 1.00 m grid. "
        "A published Dark Ages leakage requirement was not found in the sources reviewed. "
        "The proxy is reported beside the sensitivity budget and is not used as the re-placement rule.",
        "",
        "The 500 m slope baseline and the 1000 m roughness window do not resolve a 17 m spacing. "
        "Neighbour height from the mean slope is a calculated scale, not a surveyed antenna height. "
        "Rover placement accuracy, hopper landing accuracy, and in-situ position self-calibration accuracy were not found in the sources reviewed.",
        "",
        "An emissions limit that tightens when the core spacing shrinks was not found in the sources reviewed. "
        "The 0.90 spacing threshold and the beam thresholds are planning estimates of this note. "
        "They do not edit DEC-007 or DEC-009.",
        "",
        "The four-source sky makes a mixed residual that depends on the known offset as well as on sigma_u. "
        "The one-source control is the case that depends only on sigma_u. "
        "At 5 MHz the coherent retention can sit slightly above 1 while phase errors are a fraction of a degree. "
        "The sensitivity budget uses the later crossing where that retention falls.",
        "",
        "## References",
        "",
        "- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010. https://arxiv.org/abs/1001.5268",
        "- Dillon et al. 2020. https://arxiv.org/abs/2003.08399",
        "- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019. https://arxiv.org/abs/1809.09728",
        "- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840",
        "- Brinkerink et al. 2025, DEX. https://arxiv.org/abs/2504.03418",
        "- Mondal and Barkana 2023. https://arxiv.org/abs/2305.08593",
        "- Repo method notes: `docs/beamformer-cal-v1.md`, `docs/delivery-relay-v1.md`, `docs/emissions-budget-v1.md`, `docs/pathfinder-reference-v1.md`, `docs/site-candidates-v1.md`, `docs/intercluster-scaling-v1.md`.",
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
    result = study if study is not None else evaluate_study()
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(result), encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(result), encoding="utf-8", newline="\n")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.placement_tolerance",
        description=(
            "Write the P32 placement-tolerance tables. "
            "Adopted decisions are unchanged."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help=(
            "Directory for placement_tolerance_v1.csv and "
            "placement_tolerance_v1.md. Default: results."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        prepare_output_dir(args.output_dir)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    try:
        study = evaluate_study()
        csv_path, md_path = write_results(args.output_dir, study)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    if not study.sane:
        print("error: sanity checks failed", file=sys.stderr)
        for item in study.checks:
            if not item.passed:
                print(f"fail {item.name}: {item.detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
