"""Phase-1 synthesis ledger for the pathfinder baseline.

The command imports the Phase-1 simulation modules and reports their
constants and computed outputs. It does not reimplement their formulas and
it does not read committed result files. Cross-module checks run before any
output is written. A failed check exits nonzero and writes nothing.

Result classes are measured, calculated, planning estimate, or published.
A row may carry more than one class when both apply.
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

from sim import adopted_ranking, beamformer_cal, delivery_relay, dipole_em_fullwave, dipole_regolith
from sim import emissions_budget, halo_link, intercluster_scaling, night_power_sizing, pathfinder_ref, relay_orbit
from sim.rf_options import load_magnetic_flags
from sim.site_fom import load_sites

CSV_NAME = "phase1_summary_v1.csv"
MD_NAME = "phase1_summary_v1.md"
REPO_ROOT = Path(__file__).resolve().parent.parent
SITES_PATH = REPO_ROOT / "data" / "candidate_sites_v1.csv"
FLAGS_PATH = REPO_ROOT / "data" / "magnetic_flags_v2.csv"
SOURCES_PATH = REPO_ROOT / "data" / "candidate_sources_v1.csv"
# Ledger orbits at the baseline elevation mask. Contact figures are calculated.
# The ELFO period, apoapsis hemisphere, polar altitude, and mask are planning estimates.
_RELAY_LEDGER_ORBITS: tuple[tuple[str, str], ...] = (
    ("l2_halo_north", "halo_n"),
    ("l2_halo_south", "halo_s"),
    ("elfo_12h_apo_south", "elfo12s"),
    ("polar100_n1", "polar100"),
)
# One ELFO and one polar case where joint Earth/site duty is below site contact duty.
_RELAY_JOINT_CASES: tuple[tuple[str, str, str], ...] = (
    ("ISAEV", "polar100_n1", "polar100"),
    ("MARE_MOSCOVIENSE", "elfo_12h_apo_south", "elfo12s"),
)
_RELAY_TOP_IDS: tuple[str, ...] = ("ISAEV", "MARE_MOSCOVIENSE", "TSIOLKOVSKY")
_RELAY_SANITY_NAMES: tuple[str, ...] = (
    "kepler_residual",
    "horizon_gamma",
    "l2_axis_elevation",
    "l2_axis_earth_block",
    "spherical_cap",
    "mask_monotonicity",
    "constellation_monotonicity",
)
# Visibility stacking and the compact core share one threshold row. Incoherent averaging is separate.
_IC_LINEAR = intercluster_scaling.VISIBILITY
_IC_COMPACT = intercluster_scaling.COMPACT
_IC_INCOHERENT = intercluster_scaling.INCOHERENT
_IC_BASELINES: tuple[str, ...] = (
    intercluster_scaling.PLACEHOLDER,
    intercluster_scaling.FULLWAVE,
    intercluster_scaling.ANALYTIC_E1,
)
_IC_BASELINE_LABELS: dict[str, str] = {
    intercluster_scaling.PLACEHOLDER: "DEC-005 30 m^2 placeholder",
    intercluster_scaling.FULLWAVE: "Package 1 full-wave",
    intercluster_scaling.ANALYTIC_E1: "DEC-008 E1",
}
_IC_HOURS: tuple[float, ...] = intercluster_scaling.INTEGRATION_H
_IC_SNRS: tuple[str, ...] = tuple(kind for kind, _limit in intercluster_scaling.THRESHOLDS)
_IC_SNR_LABELS: dict[str, str] = {"snr_1": "SNR = 1", "snr_5": "SNR = 5"}
_IC_THRESHOLD_METRICS: tuple[tuple[str, str], ...] = (
    ("nc", "cluster threshold"),
    ("elements", "total elements"),
    ("land_low", "low-battery Starship 100 t landings"),
    ("land_high", "high-battery Starship 100 t landings"),
)
_IC_LINEAR_LABEL = "coherent visibility stacking and compact core"
_IC_INCOHERENT_LABEL = "incoherent power-spectrum averaging"
_IC_CORR_COUNTS: tuple[int, ...] = (10, 100, 1000)

_ALLOWED_CLASSES = ("measured", "calculated", "planning estimate", "published")
_CACHE: dict[str, object] = {}


class Phase1ConsistencyError(Exception):
    """Shared parameters or overlapping outputs disagree across modules."""

    def __init__(self, checks: Sequence["Check"]) -> None:
        self.checks = tuple(checks)
        failed = [item.name for item in checks if not item.passed]
        super().__init__("cross-module consistency checks failed: " + ", ".join(failed))


@dataclass(frozen=True)
class Check:
    name: str
    left_source: str
    left_value: str
    right_source: str
    right_value: str
    passed: bool


@dataclass(frozen=True)
class Quantity:
    quantity_id: str
    section: str
    item: str
    quantity: str
    value: str
    unit: str
    result_class: str
    source_module: str
    source_decision: str


def clear_cache() -> None:
    """Drop cached module evaluations. Checks always re-read live constants."""
    _CACHE.clear()
    dipole_em_fullwave.clear_solver_cache()


def _once(key: str, factory):
    if key not in _CACHE:
        _CACHE[key] = factory()
    return _CACHE[key]


def _require_class(result_class: str) -> str:
    parts = [part.strip() for part in result_class.split(",")]
    if not parts or any(part not in _ALLOWED_CLASSES for part in parts):
        raise ValueError(f"result class is not an allowed label: {result_class}")
    return result_class


def _same(left: object, right: object) -> bool:
    if isinstance(left, str) or isinstance(right, str):
        return str(left) == str(right)
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        left_f = float(left)
        right_f = float(right)
        if not math.isfinite(left_f) or not math.isfinite(right_f):
            return False
        return math.isclose(left_f, right_f, rel_tol=1e-9, abs_tol=1e-7)
    return left == right


def _show(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, int):
        return str(value)
    number = float(value)
    if not math.isfinite(number):
        return str(number)
    if number.is_integer() and abs(number) < 1e15:
        return str(int(number))
    return pathfinder_ref.format_fixed(number, 6)


def _check(name: str, left_source: str, left: object, right_source: str, right: object) -> Check:
    return Check(name, left_source, _show(left), right_source, _show(right), _same(left, right))


def _config(module_name: str, configs: Sequence[object]):
    matches = [item for item in configs if item.name == "P32"]
    if len(matches) != 1:
        raise Phase1ConsistencyError(
            (
                Check(
                    f"{module_name}_p32_present",
                    module_name,
                    str(len(matches)),
                    "required",
                    "1",
                    False,
                ),
            )
        )
    return matches[0]


def _element_count(config) -> int:
    return config.nx * config.ny + config.n_halo


def _source_names() -> dict[str, str]:
    with SOURCES_PATH.open(newline="", encoding="utf-8") as handle:
        return {row["site_id"]: row["source_name"] for row in csv.DictReader(handle)}


def _ranking():
    def load():
        sites = load_sites(SITES_PATH)
        flags = load_magnetic_flags(FLAGS_PATH, [site.site_id for site in sites])
        rows, _excluded = adopted_ranking.ranking_rows(sites, flags)
        return rows

    return _once("ranking", load)


def _pathfinder():
    return _once("pathfinder", pathfinder_ref.evaluate_reference)


def _p32_row():
    _shared, rows = _pathfinder()
    matches = [row for row in rows if row.config.name == "P32"]
    if len(matches) != 1:
        raise RuntimeError("pathfinder evaluation does not contain one P32 row")
    return matches[0]


def _dipole_rows():
    return _once("dipole", dipole_regolith.evaluate_study)


def _beamformer():
    return _once("beamformer", beamformer_cal.evaluate_study)


def _emissions():
    return _once("emissions", emissions_budget.evaluate_study)


def _delivery():
    return _once("delivery", delivery_relay.evaluate_study)


def _relay():
    return _once("relay", relay_orbit.evaluate_study)


def _e1_baseline():
    rows = [
        row
        for row in _dipole_rows()
        if row.option_id == "E1"
        and row.front_end == dipole_regolith.FRONT_HIGH_Z
        and abs(row.eps_r - dipole_regolith.EPS_FARSIDE) < 1e-12
    ]
    if not rows:
        raise RuntimeError("E1 baseline at the FARSIDE permittivity is missing")
    rows.sort(key=lambda row: row.frequency_hz)
    return tuple(rows)


def _dipole_at(frequency_hz: float):
    matches = [row for row in _e1_baseline() if abs(row.frequency_hz - frequency_hz) < 1.0]
    if len(matches) != 1:
        raise RuntimeError(f"E1 baseline does not have one row at {frequency_hz} Hz")
    return matches[0]


def _attenuation_rows(role: str, n_emitters: int):
    study = _emissions()
    return tuple(
        row
        for row in study.rows
        if row.distance.role == role
        and row.n_emitters == n_emitters
        and row.area_name == emissions_budget.AREA_DIPOLE
        and row.sum_mode == emissions_budget.SUM_INCOHERENT
    )


def _span(rows) -> tuple[float, float]:
    values = [row.a_req_adopted_db for row in rows]
    if not values:
        raise RuntimeError("attenuation span has no rows")
    return min(values), max(values)


def _largest_feedthrough():
    best = max(emissions_budget.FEEDTHROUGHS, key=lambda item: item.il_10mhz_db)
    tied = [
        item
        for item in emissions_budget.FEEDTHROUGHS
        if item.il_10mhz_db == best.il_10mhz_db
    ]
    if len(tied) != 1:
        raise RuntimeError("the largest 10 MHz feedthrough insertion loss is not unique")
    index = emissions_budget.FEEDTHROUGHS.index(best)
    return index, best


def _clock_row():
    study = _beamformer()
    nu = halo_link.NU_TIMING_HZ
    tau = beamformer_cal.DUMP_S
    matches = [
        row
        for row in study.clock
        if abs(row.frequency_hz - nu) <= 1e-6 and abs(row.tau_s - tau) <= 1e-9
    ]
    if len(matches) != 1:
        raise RuntimeError("beamformer clock table has no row at the halo timing frequency and dump")
    return matches[0]


def _position_row(sigma_m: float):
    study = _beamformer()
    matches = [
        row
        for row in study.position
        if row.snr is None
        and abs(row.frequency_hz - halo_link.NU_TIMING_HZ) <= 1e-6
        and abs(row.sigma_m - sigma_m) <= 1e-12
    ]
    if len(matches) != 1:
        raise RuntimeError(f"no noiseless  placement row at sigma {sigma_m} m")
    return matches[0]


def _psf(subset: str, weighting: str):
    study = _beamformer()
    matches = [
        row
        for row in study.psf
        if row.subset == subset
        and row.weighting == weighting
        and abs(row.frequency_hz - halo_link.NU_TIMING_HZ) <= 1e-6
    ]
    if len(matches) != 1:
        raise RuntimeError(f"no  beam row for {subset} {weighting}")
    return matches[0]


def _snapshot_low_duty():
    config = _config("sim.halo_link", halo_link.CONFIGURATIONS)
    duty = min(halo_link.CAPTURE_DUTIES)
    matches = [
        row
        for row in halo_link.snapshot_rows(config)
        if row.product == halo_link.PRODUCT_L0 and abs(row.duty - duty) <= 1e-12
    ]
    if len(matches) != 1:
        raise RuntimeError("P32 L0 snapshot row at the lowest capture duty is missing")
    return matches[0]


def _reverse_l0():
    config = _config("sim.halo_link", halo_link.CONFIGURATIONS)
    matches = [row for row in halo_link.reverse_rows(config) if row.level == "L0"]
    if len(matches) != 1:
        raise RuntimeError("P32 L0 reverse-broadcast row is missing")
    return matches[0]


def _timing_baseline():
    study = _delivery()
    speed = delivery_relay.PLANNING_SPEEDS_M_S[0]
    matches = [
        row
        for row in study.timing
        if row.path == "baseline" and abs(row.speed_m_s - speed) <= 1e-12
    ]
    if len(matches) != 1:
        raise RuntimeError("baseline traverse timing at the first planning speed is missing")
    return matches[0]


def _duty_case(kind: str):
    cases = delivery_relay.duty_cases()
    if kind == "published":
        matches = [item for item in cases if item.result_class == delivery_relay.RESULT_PUBLISHED]
    elif kind == "lowest_planning":
        planning = [item for item in cases if item.result_class == delivery_relay.RESULT_PLANNING]
        if not planning:
            raise RuntimeError("delivery relay has no planning-estimate duty")
        lowest = min(item.duty for item in planning)
        matches = [item for item in planning if item.duty == lowest]
    else:
        raise ValueError(kind)
    if len(matches) != 1:
        raise RuntimeError(f"duty selection {kind} is not unique")
    return matches[0]


def _burst(duty: float):
    study = _delivery()
    matches = [row for row in study.bursts if abs(row.duty - duty) <= 1e-12]
    if len(matches) != 1:
        raise RuntimeError(f"burst row at duty {duty} is missing")
    return matches[0]


def _mass_case(battery_name: str, allowance_kg: float):
    study = _delivery()
    matches = [
        row
        for row in study.cases
        if row.battery_name == battery_name and abs(row.allowance_kg - allowance_kg) <= 1e-12
    ]
    if len(matches) != 1:
        raise RuntimeError(f"mass case {battery_name} allowance {allowance_kg} is missing")
    return matches[0]


def _scale_case(n_clusters: int, battery_name: str, allowance_kg: float):
    if n_clusters == 1:
        battery = (
            delivery_relay.battery_mass_kg(delivery_relay.BATTERY_LOW_W)
            if battery_name == "low"
            else delivery_relay.battery_mass_kg(delivery_relay.BATTERY_HIGH_W)
        )
        _subtotal, _deployer, _margin, total = delivery_relay.cluster_mass_kg(
            n_clusters, battery, allowance_kg, "per_cluster"
        )
        return total
    matches = [
        row
        for row in _delivery().scales
        if row.n_clusters == n_clusters
        and row.battery_name == battery_name
        and abs(row.allowance_kg - allowance_kg) <= 1e-12
        and row.deployer_mode == "per_cluster"
    ]
    if len(matches) != 1:
        raise RuntimeError("scale row is missing")
    return matches[0].total_kg


def _relay_coverage(site_id: str, orbit_id: str, mask_deg: float | None = None):
    mask = relay_orbit.BASELINE_MASK_DEG if mask_deg is None else mask_deg
    matches = [
        row
        for row in _relay().coverage
        if row.site_id == site_id and row.orbit_id == orbit_id and abs(row.mask_deg - mask) <= 1e-9
    ]
    if len(matches) != 1:
        raise RuntimeError(f"relay coverage {site_id} {orbit_id} mask {mask} is not unique")
    return matches[0]


def _relay_site_name(site_id: str) -> str:
    if site_id == "MARE_MOSCOVIENSE":
        return "Mare Moscoviense"
    return _source_names()[site_id]


def _burst_matches(rate: float, duty: float, burst: float | None) -> bool:
    """True when the stored burst is rate/duty. Zero duty stores no burst."""
    if not math.isfinite(duty) or duty <= 0.0:
        return burst is None
    if duty > 1.0 or burst is None:
        return False
    return _same(burst, delivery_relay.burst_mbit_s(rate, duty))


def _expected_burst(rate: float, duty: float) -> float | None:
    if not math.isfinite(duty) or duty <= 0.0 or duty > 1.0:
        return None
    return delivery_relay.burst_mbit_s(rate, duty)


def _gap_matches(rate: float, blackout_h: float, gap_gb: float) -> bool:
    if not math.isfinite(blackout_h) or blackout_h < 0.0:
        return False
    return _same(gap_gb, delivery_relay.volume_gb(rate, blackout_h))


def _relay_constant_checks() -> list[Check]:
    checks: list[Check] = []
    implied_bytes = 1.0e6 * 3600.0 / 8.0 / delivery_relay.volume_gb(1.0, 1.0)
    checks.append(
        _check(
            "relay_gb_bytes_vs_delivery",
            "sim.relay_orbit.GB_BYTES",
            relay_orbit.GB_BYTES,
            "sim.delivery_relay.GB_BYTES",
            delivery_relay.GB_BYTES,
        )
    )
    checks.append(
        _check(
            "relay_gb_bytes_vs_volume_formula",
            "sim.relay_orbit.GB_BYTES",
            relay_orbit.GB_BYTES,
            "1e6*3600/8/sim.delivery_relay.volume_gb(1 Mbit/s, 1 h)",
            implied_bytes,
        )
    )
    checks.append(
        _check(
            "relay_night_hours_vs_delivery",
            "sim.relay_orbit.NIGHT_HOURS_EQUATORIAL",
            relay_orbit.NIGHT_HOURS_EQUATORIAL,
            "sim.delivery_relay.NIGHT_HOURS_EQUATORIAL",
            delivery_relay.NIGHT_HOURS_EQUATORIAL,
        )
    )
    checks.append(
        _check(
            "relay_baseline_mask_deg",
            "sim.relay_orbit.BASELINE_MASK_DEG",
            relay_orbit.BASELINE_MASK_DEG,
            "10 deg planning-estimate elevation mask",
            10.0,
        )
    )
    return checks


def _relay_checks() -> list[Check]:
    checks: list[Check] = []
    study = _relay()
    rate = delivery_relay.correlator_rate_mbit_s()
    checks.append(
        _check(
            "relay_rate_vs_delivery",
            "sim.relay_orbit.study.rate_mbit_s",
            study.rate_mbit_s,
            "sim.delivery_relay.correlator_rate_mbit_s",
            rate,
        )
    )
    coverage = study.coverage
    burst_ok = sum(1 for row in coverage if _burst_matches(rate, row.duty, row.burst_mbit_s))
    gap_ok = sum(1 for row in coverage if _gap_matches(rate, row.blackout_h, row.buffer_gap_gb))
    positive = sum(1 for row in coverage if row.duty > 0.0)
    checks.append(
        _check(
            "relay_coverage_has_positive_duty",
            "sim.relay_orbit.coverage rows with duty > 0 exist",
            1 if positive > 0 else 0,
            "required",
            1,
        )
    )
    checks.append(
        _check(
            "relay_burst_identity_vs_delivery",
            "sim.relay_orbit.coverage rows with burst = rate/duty",
            burst_ok,
            "sim.relay_orbit.coverage row count",
            len(coverage),
        )
    )
    checks.append(
        _check(
            "relay_gap_buffer_vs_volume_gb",
            "sim.relay_orbit.coverage rows with gap buffer = volume_gb(rate, blackout_h)",
            gap_ok,
            "sim.relay_orbit.coverage row count",
            len(coverage),
        )
    )
    north = _relay_coverage("TSIOLKOVSKY", "l2_halo_north")
    south = _relay_coverage("TSIOLKOVSKY", "l2_halo_south")
    checks.append(
        _check(
            "relay_burst_tsiolkovsky_north_vs_delivery",
            "sim.relay_orbit.coverage TSIOLKOVSKY l2_halo_north mask 10 burst_mbit_s",
            north.burst_mbit_s,
            "sim.delivery_relay.burst_mbit_s(P32 rate, site duty)",
            _expected_burst(rate, north.duty),
        )
    )
    checks.append(
        _check(
            "relay_gap_tsiolkovsky_south_vs_volume",
            "sim.relay_orbit.coverage TSIOLKOVSKY l2_halo_south mask 10 buffer_gap_gb",
            south.buffer_gap_gb,
            "sim.delivery_relay.volume_gb(P32 rate, blackout_h)",
            delivery_relay.volume_gb(rate, south.blackout_h),
        )
    )
    adopted = tuple(site for site in study.sites if not site.reference)
    adopted_ids = tuple(site.site_id for site in adopted)
    ranked = _ranking()[:3]
    ranked_ids = tuple(row["site_id"] for row in ranked)
    checks.append(
        _check(
            "relay_adopted_site_count",
            "sim.relay_orbit non-reference site count",
            len(adopted),
            "DEC-003 top-three count",
            len(_RELAY_TOP_IDS),
        )
    )
    checks.append(
        _check(
            "relay_top3_ids_vs_ranking",
            "sim.relay_orbit non-reference site_ids",
            ",".join(adopted_ids),
            "sim.adopted_ranking top three site_ids",
            ",".join(ranked_ids),
        )
    )
    checks.append(
        _check(
            "relay_top3_ids_are_dec003",
            "sim.adopted_ranking top three site_ids",
            ",".join(ranked_ids),
            "DEC-003 Isaev, Mare Moscoviense, Tsiolkovsky",
            ",".join(_RELAY_TOP_IDS),
        )
    )
    by_id = {site.site_id: site for site in adopted}
    for row in ranked:
        site = by_id.get(row["site_id"])
        token = row["site_id"].lower()
        if site is None:
            checks.append(
                _check(
                    f"relay_site_{token}_present",
                    "sim.relay_orbit non-reference site_ids",
                    ",".join(adopted_ids),
                    f"sim.adopted_ranking {row['site_id']}",
                    row["site_id"],
                )
            )
            continue
        checks.append(
            _check(
                f"relay_lat_{token}_vs_ranking",
                f"sim.relay_orbit.sites {site.site_id} lat_deg",
                site.lat_deg,
                f"sim.adopted_ranking {site.site_id} lat_deg",
                float(row["lat_deg"]),
            )
        )
        checks.append(
            _check(
                f"relay_lon_{token}_vs_ranking",
                f"sim.relay_orbit.sites {site.site_id} lon_deg",
                site.lon_deg,
                f"sim.adopted_ranking {site.site_id} lon_deg",
                float(row["lon_deg"]),
            )
        )
    names = tuple(item.name for item in study.sanity)
    passed = sum(1 for item in study.sanity if item.passed)
    checks.append(
        _check(
            "relay_sanity_count",
            "sim.relay_orbit.sanity count",
            len(study.sanity),
            "expected geometry sanity count",
            len(_RELAY_SANITY_NAMES),
        )
    )
    checks.append(
        _check(
            "relay_sanity_names",
            "sim.relay_orbit.sanity names",
            ",".join(names),
            "expected geometry sanity names",
            ",".join(_RELAY_SANITY_NAMES),
        )
    )
    checks.append(
        _check(
            "relay_sanity_passed",
            "sim.relay_orbit.sanity passed count",
            passed,
            "sim.relay_orbit.sanity count",
            len(study.sanity),
        )
    )
    return checks


def _append_relay_quantities(rows: list[Quantity]) -> None:
    mask = relay_orbit.BASELINE_MASK_DEG
    mask_text = _fixed(mask, 0)
    rows.append(
        _qty(
            "relay_mask_deg",
            "Relay orbit",
            "baseline elevation mask",
            "elevation mask",
            mask_text,
            "deg",
            "planning estimate",
            "sim.relay_orbit",
            "DEC-010",
        )
    )
    labels = {orbit.orbit_id: orbit.label for orbit in _relay().orbits}
    for entry in _ranking()[:3]:
        site_id = entry["site_id"]
        site_name = _relay_site_name(site_id)
        token = site_id.lower()
        for orbit_id, orbit_token in _RELAY_LEDGER_ORBITS:
            coverage = _relay_coverage(site_id, orbit_id, mask)
            if coverage.buffer_peak_gb is None or coverage.burst_mbit_s is None:
                raise RuntimeError(
                    f"relay baseline {site_id} {orbit_id} has undefined peak buffer or burst"
                )
            item = (
                f"{site_name}, {labels[orbit_id]}, "
                f"{mask_text} deg elevation mask (planning estimate)"
            )
            prefix = f"relay_{token}_{orbit_token}"
            rows.append(
                _qty(
                    f"{prefix}_duty",
                    "Relay orbit",
                    item,
                    "site contact duty",
                    _fixed(coverage.duty, 6),
                    "1",
                    "calculated",
                    "sim.relay_orbit",
                    "DEC-010",
                )
            )
            rows.append(
                _qty(
                    f"{prefix}_blackout_h",
                    "Relay orbit",
                    item,
                    "maximum blackout",
                    _fixed(coverage.blackout_h, 6),
                    "h",
                    "calculated",
                    "sim.relay_orbit",
                    "DEC-010",
                )
            )
            rows.append(
                _qty(
                    f"{prefix}_peak_gb",
                    "Relay orbit",
                    item,
                    "peak running-balance buffer",
                    _fixed(coverage.buffer_peak_gb, 4),
                    "GB",
                    "calculated",
                    "sim.relay_orbit",
                    "DEC-010",
                )
            )
            rows.append(
                _qty(
                    f"{prefix}_burst_mbit_s",
                    "Relay orbit",
                    item,
                    "downlink burst rate",
                    _fixed(coverage.burst_mbit_s, 6),
                    "Mbit/s",
                    "calculated",
                    "sim.relay_orbit",
                    "DEC-010",
                )
            )
    for site_id, orbit_id, orbit_token in _RELAY_JOINT_CASES:
        coverage = _relay_coverage(site_id, orbit_id, mask)
        item = (
            f"{_relay_site_name(site_id)}, {labels[orbit_id]}, "
            f"{mask_text} deg elevation mask (planning estimate)"
        )
        rows.append(
            _qty(
                f"relay_{site_id.lower()}_{orbit_token}_joint_duty",
                "Relay orbit",
                item,
                "joint Earth/site duty",
                _fixed(coverage.joint_duty, 6),
                "1",
                "calculated",
                "sim.relay_orbit",
                "DEC-010",
            )
        )


def _relay_introduction() -> str:
    mask_text = _fixed(relay_orbit.BASELINE_MASK_DEG, 0)
    catalog = _source_names()["MARE_MOSCOVIENSE"]
    polar = _relay_coverage("ISAEV", "polar100_n1")
    elfo = _relay_coverage("MARE_MOSCOVIENSE", "elfo_12h_apo_south")
    return (
        f"Geometric site contact at the {mask_text} deg elevation mask (planning estimate) "
        "for Isaev, Mare Moscoviense, and Tsiolkovsky, the top three DEC-003 sites. "
        f"The published catalog spelling of the second site is {catalog}. "
        "Duty is site contact duty (calculated). "
        "The peak buffer is the running-balance store-and-forward depth (calculated). "
        "The gap buffer is the correlator volume over the longest blackout (calculated). "
        "Northern and southern L2 halo contact uses the planning-estimate amplitudes in sim.relay_orbit. "
        "The comparison cases are a 12 h ELFO with southern apoapsis and one 100 km polar spacecraft. "
        "The ELFO period, apoapsis hemisphere, and polar altitude are planning estimates. "
        "Some ELFO and polar cases have a lower joint Earth/site duty (calculated). "
        f"At Isaev the 100 km polar joint duty is {_fixed(polar.joint_duty, 6)} (calculated). "
        f"At Mare Moscoviense the 12 h southern-apoapsis ELFO site duty is {_fixed(elfo.duty, 6)} "
        f"and the joint duty is {_fixed(elfo.joint_duty, 6)} (calculated). "
        "The Moon is a sphere. Crater-rim terrain masking, RF link margin, and measured contact "
        "are outside this calculation. DEC-010 is unchanged. Issue #13 remains open."
    )


def _intercluster():
    return _once("intercluster", intercluster_scaling.evaluate_study)


def _ic_row(
    architecture: str,
    baseline: str,
    hours: float,
    kind: str,
    n_clusters: int | None = None,
):
    found = []
    for row in _intercluster().rows:
        if row.architecture != architecture or row.element_baseline != baseline:
            continue
        if row.t_int_h != hours or row.row_kind != kind:
            continue
        if n_clusters is not None and row.n_clusters != n_clusters:
            continue
        found.append(row)
    if len(found) != 1:
        raise RuntimeError(
            "expected one intercluster row for "
            f"{architecture} {baseline} {hours} {kind} n_clusters={n_clusters}, found {len(found)}"
        )
    return found[0]


def _ic_baseline(name: str):
    found = [item for item in _intercluster().baselines if item.name == name]
    if len(found) != 1:
        raise RuntimeError(f"intercluster baseline {name} is not unique")
    return found[0]


def _ic_hours_phrase(hours: float) -> str:
    text = str(int(hours)) if float(hours).is_integer() else _fixed(hours, 0)
    if hours == 1000.0:
        return f"{text} h (planning estimate, published)"
    return f"{text} h (planning estimate)"


def _ic_count(row, metric: str) -> str:
    if metric == "nc":
        return str(row.n_clusters)
    if metric == "elements":
        return str(row.n_elements)
    if metric == "land_low":
        return str(row.landings_low_100t)
    if metric == "land_high":
        return str(row.landings_high_100t)
    raise RuntimeError(f"unknown intercluster metric {metric}")


def _ic_decision(baseline: str, metric: str) -> str:
    if metric in ("land_low", "land_high"):
        return "DEC-010"
    if baseline == intercluster_scaling.PLACEHOLDER:
        return "DEC-005"
    return "DEC-008"


def _ic_penalty(baseline: str) -> float:
    reference = _ic_row(_IC_LINEAR, intercluster_scaling.PLACEHOLDER, 1000.0, "snr_1")
    other = _ic_row(_IC_LINEAR, baseline, 1000.0, "snr_1")
    if reference.n_clusters <= 0:
        raise RuntimeError("placeholder cluster threshold is not positive")
    return other.n_clusters / reference.n_clusters


def _ic_threshold_signature(architecture: str) -> str:
    parts: list[str] = []
    for baseline in _IC_BASELINES:
        for hours in _IC_HOURS:
            for kind in _IC_SNRS:
                row = _ic_row(architecture, baseline, hours, kind)
                parts.append(
                    f"{row.n_clusters}:{row.n_elements}:{row.landings_low_100t}:{row.landings_high_100t}"
                )
    return ",".join(parts)


def _ic_delivery_mass(n_clusters: int, battery_name: str) -> float:
    if battery_name == "low":
        battery = delivery_relay.battery_mass_kg(delivery_relay.BATTERY_LOW_W)
        allowance = min(delivery_relay.ALLOWANCE_CASES_KG)
    elif battery_name == "high":
        battery = delivery_relay.battery_mass_kg(delivery_relay.BATTERY_HIGH_W)
        allowance = max(delivery_relay.ALLOWANCE_CASES_KG)
    else:
        raise RuntimeError(f"unknown battery case {battery_name}")
    _subtotal, _deployer, _margin, total = delivery_relay.cluster_mass_kg(
        n_clusters, battery, allowance, "per_cluster"
    )
    return total


def _intercluster_checks() -> list[Check]:
    checks: list[Check] = []
    study = _intercluster()
    one = _ic_row(_IC_INCOHERENT, intercluster_scaling.PLACEHOLDER, 1000.0, "grid", 1)
    p32 = _p32_row()
    checks.append(
        _check(
            "ic_p32_ratio_vs_pathfinder",
            "sim.intercluster_scaling N_c=1 dec005_placeholder 1000 h D2n/D2s",
            one.d2n_over_d2s,
            "sim.pathfinder_ref.P32.d2n_over_d2s",
            p32.d2n_over_d2s,
        )
    )
    frequency = pathfinder_ref.observed_frequency_hz(pathfinder_ref.Z_EVAL)
    checks.append(
        _check(
            "ic_frequency_vs_pathfinder",
            "sim.intercluster_scaling.frequency_hz",
            study.frequency_hz,
            "sim.pathfinder_ref.observed_frequency_hz(Z_EVAL)",
            frequency,
        )
    )
    low_case = _mass_case("low", min(delivery_relay.ALLOWANCE_CASES_KG))
    high_case = _mass_case("high", max(delivery_relay.ALLOWANCE_CASES_KG))
    checks.append(
        _check(
            "ic_mass_low_vs_delivery",
            "sim.intercluster_scaling N_c=1 mass_low_kg",
            one.mass_low_kg,
            "sim.delivery_relay.mass_cases low",
            low_case.total_kg,
        )
    )
    checks.append(
        _check(
            "ic_mass_high_vs_delivery",
            "sim.intercluster_scaling N_c=1 mass_high_kg",
            one.mass_high_kg,
            "sim.delivery_relay.mass_cases high",
            high_case.total_kg,
        )
    )
    checks.append(
        _check(
            "ic_landings_low_vs_delivery",
            "sim.intercluster_scaling N_c=1 landings_low_100t",
            one.landings_low_100t,
            "sim.delivery_relay.landing_count(low mass, 100 t)",
            delivery_relay.landing_count(low_case.total_kg, delivery_relay.STARSHIP_CAPACITY_T),
        )
    )
    checks.append(
        _check(
            "ic_landings_high_vs_delivery",
            "sim.intercluster_scaling N_c=1 landings_high_100t",
            one.landings_high_100t,
            "sim.delivery_relay.landing_count(high mass, 100 t)",
            delivery_relay.landing_count(high_case.total_kg, delivery_relay.STARSHIP_CAPACITY_T),
        )
    )
    threshold = _ic_row(_IC_LINEAR, intercluster_scaling.PLACEHOLDER, 1000.0, "snr_1")
    threshold_mass = _ic_delivery_mass(threshold.n_clusters, "low")
    checks.append(
        _check(
            "ic_threshold_mass_low_vs_delivery",
            "sim.intercluster_scaling placeholder 1000 h SNR=1 mass_low_kg",
            threshold.mass_low_kg,
            "sim.delivery_relay.cluster_mass_kg(N_c, low, min allowance)",
            threshold_mass,
        )
    )
    checks.append(
        _check(
            "ic_threshold_landings_low_vs_delivery",
            "sim.intercluster_scaling placeholder 1000 h SNR=1 landings_low_100t",
            threshold.landings_low_100t,
            "sim.delivery_relay.landing_count(threshold mass, 100 t)",
            delivery_relay.landing_count(threshold_mass, delivery_relay.STARSHIP_CAPACITY_T),
        )
    )
    fullwave = _ic_baseline(intercluster_scaling.FULLWAVE)
    point = dipole_em_fullwave.baseline_point(frequency, n_seg=dipole_em_fullwave.N_BASELINE)
    checks.append(
        _check(
            "ic_fw_aeff_vs_fullwave",
            "sim.intercluster_scaling package1_fullwave a_eff_m2",
            fullwave.a_eff_m2,
            "sim.dipole_em_fullwave.baseline_point a_eff_sky_m2",
            point.a_eff_sky_m2,
        )
    )
    drive = dipole_em_fullwave.solve_drive(
        frequency,
        dipole_em_fullwave.baseline_stack(),
        n_seg=dipole_em_fullwave.N_BASELINE,
        with_pattern=True,
    )
    _gain, _area, _peak, antenna, referred, _divider, _flag, _sensitivity = dipole_em_fullwave._metrics(drive)
    checks.append(
        _check(
            "ic_fw_tsys_vs_fullwave",
            "sim.intercluster_scaling package1_fullwave tsys_k",
            fullwave.tsys_k,
            "sim.dipole_em_fullwave._metrics T_A+T_rx at z=51",
            antenna + referred,
        )
    )
    analytic = _ic_baseline(intercluster_scaling.ANALYTIC_E1)
    e1 = _dipole_at(frequency)
    if e1.t_rx_ref_k is None:
        raise RuntimeError("E1 high-Z receiver temperature is missing")
    checks.append(
        _check(
            "ic_e1_aeff_vs_dipole",
            "sim.intercluster_scaling dec008_e1 a_eff_m2",
            analytic.a_eff_m2,
            "sim.dipole_regolith.a_match_sky_lower_m2 at z=51",
            e1.a_match_sky_lower_m2,
        )
    )
    checks.append(
        _check(
            "ic_e1_tsys_vs_dipole",
            "sim.intercluster_scaling dec008_e1 tsys_k",
            analytic.tsys_k,
            "sim.dipole_regolith T_A lower + T_rx_ref at z=51",
            e1.t_a_lower_k + e1.t_rx_ref_k,
        )
    )
    checks.append(
        _check(
            "ic_rate_p32_vs_pathfinder",
            "sim.intercluster_scaling N_c=1 correlator_mbit_s",
            one.correlator_mbit_s,
            "sim.pathfinder_ref.correlator_mbit_s(32)",
            pathfinder_ref.correlator_mbit_s(32),
        )
    )
    for count in _IC_CORR_COUNTS:
        compact = _ic_row(
            _IC_COMPACT,
            intercluster_scaling.PLACEHOLDER,
            1000.0,
            "grid",
            count,
        )
        elements = study.n_total * count
        checks.append(
            _check(
                f"ic_compact_rate_{count}_vs_pathfinder",
                f"sim.intercluster_scaling compact N_c={count} correlator_mbit_s",
                compact.correlator_mbit_s,
                f"sim.pathfinder_ref.correlator_mbit_s({elements})",
                pathfinder_ref.correlator_mbit_s(elements),
            )
        )
    checks.append(
        _check(
            "ic_visibility_thresholds_vs_compact",
            "sim.intercluster_scaling coherent_visibility_stack threshold N_c, elements, landings",
            _ic_threshold_signature(_IC_LINEAR),
            "sim.intercluster_scaling full_coherent_compact_core threshold N_c, elements, landings",
            _ic_threshold_signature(_IC_COMPACT),
        )
    )
    larger = 0
    for baseline in _IC_BASELINES:
        for hours in _IC_HOURS:
            for kind in _IC_SNRS:
                incoherent = _ic_row(_IC_INCOHERENT, baseline, hours, kind)
                linear = _ic_row(_IC_LINEAR, baseline, hours, kind)
                if incoherent.n_clusters > linear.n_clusters:
                    larger += 1
    expected = len(_IC_BASELINES) * len(_IC_HOURS) * len(_IC_SNRS)
    checks.append(
        _check(
            "ic_incoherent_nc_exceeds_linear",
            "sim.intercluster_scaling incoherent threshold rows with N_c above the linear law",
            larger,
            "sim.intercluster_scaling threshold grid size",
            expected,
        )
    )
    return checks


def _append_intercluster_quantities(rows: list[Quantity]) -> None:
    for arch, label in ((_IC_LINEAR, _IC_LINEAR_LABEL), (_IC_INCOHERENT, _IC_INCOHERENT_LABEL)):
        arch_token = "lin" if arch == _IC_LINEAR else "inc"
        for baseline in _IC_BASELINES:
            for hours in _IC_HOURS:
                for kind in _IC_SNRS:
                    row = _ic_row(arch, baseline, hours, kind)
                    item = (
                        f"{label}, {_IC_BASELINE_LABELS[baseline]}, "
                        f"{_ic_hours_phrase(hours)}, {_IC_SNR_LABELS[kind]}"
                    )
                    for metric, quantity in _IC_THRESHOLD_METRICS:
                        rows.append(
                            _qty(
                                f"ic_{arch_token}_{baseline}_{int(hours)}_{kind}_{metric}",
                                "Inter-cluster scaling",
                                item,
                                quantity,
                                _ic_count(row, metric),
                                "count",
                                "calculated",
                                "sim.intercluster_scaling",
                                _ic_decision(baseline, metric),
                            )
                        )
    for count in _IC_CORR_COUNTS:
        compact = _ic_row(
            _IC_COMPACT,
            intercluster_scaling.PLACEHOLDER,
            1000.0,
            "grid",
            count,
        )
        rows.append(
            _qty(
                f"ic_compact_corr_{count}",
                "Inter-cluster scaling",
                f"full coherent compact core, N_c = {count} (planning estimate)",
                "correlator rate",
                _fixed(compact.correlator_mbit_s, 6),
                "Mbit/s",
                "calculated",
                "sim.intercluster_scaling",
                "DEC-005",
            )
        )
    for baseline in (intercluster_scaling.FULLWAVE, intercluster_scaling.ANALYTIC_E1):
        rows.append(
            _qty(
                f"ic_penalty_{baseline}",
                "Inter-cluster scaling",
                (
                    f"{_IC_BASELINE_LABELS[baseline]} over the DEC-005 30 m^2 placeholder, "
                    f"{_IC_LINEAR_LABEL}, {_ic_hours_phrase(1000.0)}, SNR = 1"
                ),
                "cluster-count penalty",
                _fixed(_ic_penalty(baseline), 2),
                "1",
                "calculated",
                "sim.intercluster_scaling",
                "DEC-008",
            )
        )


def _intercluster_introduction() -> str:
    one = _ic_row(_IC_INCOHERENT, intercluster_scaling.PLACEHOLDER, 1000.0, "grid", 1)
    rate = _fixed(one.correlator_mbit_s, 3)
    package = _fixed(_ic_penalty(intercluster_scaling.FULLWAVE), 2)
    analytic = _fixed(_ic_penalty(intercluster_scaling.ANALYTIC_E1), 2)
    return (
        "Core-only thermal-noise thresholds for copied P32 clusters, from sim.intercluster_scaling (calculated). "
        "D2n follows Koopmans et al. 2015 eq. 5.1 as implemented in sim.pathfinder_ref, "
        "at z = 51, k = 0.1 Mpc^-1, and 10 MHz. "
        "SNR = 1 is D2n/D2s <= 1. SNR = 5 is D2n/D2s <= 0.2. "
        "D2s = 0.44 mK^2 (calculated, published). "
        "Halo elements are in the element total and the correlator and are left out of D2n. "
        "Coherent visibility stacking and the full coherent compact core share one integer N_c, "
        "the same element total, and the same Starship landing counts (calculated). "
        "The ledger lists that shared row once. A consistency check requires the two architectures to match. "
        "Incoherent averaging of separate power spectra is the comparison row set. "
        "Its noise falls as 1/sqrt(N_c). The other two laws fall as 1/N_c (calculated). "
        "Cluster counts, element counts, and landing counts are exact integers. "
        "1000 h is the pathfinder integration (planning estimate, published). "
        "5000 h and 10000 h are planning estimates. "
        "Landings use the DEC-010 per-cluster mass model and the published 100 t capacity (count calculated). "
        f"At N_c = 1, the DEC-005 placeholder, and 1000 h, D2n/D2s is {_sci(one.d2n_over_d2s)} (calculated), "
        "equal to the P32 value from sim.pathfinder_ref. "
        "Compact-core correlator rates are correlator_mbit_s(32 N_c) at N_c = 10, 100, and 1000 (calculated). "
        f"One P32 correlator is correlator_mbit_s(32) = {rate} Mbit/s (calculated). "
        f"On the linear law at 1000 h and SNR = 1, the cluster-count penalty versus the 30 m^2 placeholder "
        f"is {package}x for Package 1 and {analytic}x for DEC-008 E1 (calculated). "
        "The Package 3 A_eff measurement governs which factor applies. "
        "The visibility stack assumes identical clusters, perfect redundant alignment, "
        "and zero inter-cluster calibration loss (planning assumptions). "
        "Inter-cluster calibration remains unmodeled. "
        "The compact core is one filled 17 m grid, not a dispersed layout. "
        "Foreground wedge and horizon-limit loss, mutual coupling, topography, "
        "and inter-cluster backhaul mass remain unmodeled. "
        "DEC-005, DEC-008, and DEC-010 are unchanged. Issues #4, #10, and #13 remain open."
    )


def _cheap_checks() -> list[Check]:
    checks: list[Check] = []
    pf = _config("sim.pathfinder_ref", pathfinder_ref.CONFIGURATIONS)
    halo_cfg = _config("sim.halo_link", halo_link.CONFIGURATIONS)
    dipole_cfg = _config("sim.dipole_regolith", dipole_regolith.CONFIGURATIONS)
    emissions_cfg = _config("sim.emissions_budget", emissions_budget.CONFIGURATIONS)
    beam_cfg = _config("sim.beamformer_cal", beamformer_cal.CONFIGURATIONS)
    geometry = beamformer_cal.build_geometry()
    emissions_n_core, emissions_n_total, _array_n = emissions_budget.layout_counts()
    halo_core = halo_link.p32_core_row()
    pf_n = _element_count(pf)
    halo_n = _element_count(halo_cfg)
    dipole_n = dipole_regolith.p32_element_count()
    delivery_parts = delivery_relay.N_CORE_X * delivery_relay.N_CORE_Y + delivery_relay.N_HALO

    checks.append(_check("p32_count_delivery_vs_pathfinder", "sim.delivery_relay.N_ELEMENTS", delivery_relay.N_ELEMENTS, "sim.pathfinder_ref.P32", pf_n))
    checks.append(_check("p32_count_parts_vs_dipole", "sim.delivery_relay.N_CORE_X*N_CORE_Y+N_HALO", delivery_parts, "sim.dipole_regolith.p32_element_count", dipole_n))
    checks.append(_check("p32_count_geometry_vs_emissions", "sim.beamformer_cal.geometry.n_total", geometry.n_total, "sim.emissions_budget.layout_counts.n_total", emissions_n_total))
    checks.append(_check("p32_count_halo_vs_pathfinder", "sim.halo_link.P32", halo_n, "sim.pathfinder_ref.P32", pf_n))
    checks.append(_check("p32_count_beamformer_config_vs_dipole", "sim.beamformer_cal.P32", _element_count(beam_cfg), "sim.dipole_regolith.P32", _element_count(dipole_cfg)))
    checks.append(_check("core_count_delivery_vs_emissions", "sim.delivery_relay.N_CORE_X*N_CORE_Y", delivery_relay.N_CORE_X * delivery_relay.N_CORE_Y, "sim.emissions_budget.layout_counts.n_core", emissions_n_core))
    checks.append(_check("core_count_halo_vs_geometry", "sim.halo_link.p32_core_row.n_core", halo_core.n_core, "sim.beamformer_cal.geometry.n_core", geometry.n_core))
    checks.append(_check("halo_count_delivery_vs_geometry", "sim.delivery_relay.N_HALO", delivery_relay.N_HALO, "sim.beamformer_cal.geometry.n_halo", geometry.n_halo))

    checks.append(_check("spacing_pathfinder_vs_emissions", "sim.pathfinder_ref.SPACING_M", pathfinder_ref.SPACING_M, "sim.emissions_budget.SPACING_M", emissions_budget.SPACING_M))
    checks.append(_check("spacing_beamformer_vs_delivery", "sim.beamformer_cal.SPACING_M", beamformer_cal.SPACING_M, "sim.delivery_relay.SPACING_M", delivery_relay.SPACING_M))
    implied_spacing = geometry.core_extent_x_m / (beam_cfg.nx - 1)
    checks.append(_check("spacing_extent_vs_pathfinder", "sim.beamformer_cal.geometry.core_extent_x/(nx-1)", implied_spacing, "sim.pathfinder_ref.SPACING_M", pathfinder_ref.SPACING_M))
    core_distance = next(item.meters for item in emissions_budget.distance_cases() if item.role == "core_spacing")
    checks.append(_check("spacing_emissions_distance_vs_pathfinder", "sim.emissions_budget.distance.core_spacing", core_distance, "sim.pathfinder_ref.SPACING_M", pathfinder_ref.SPACING_M))
    grating = beamformer_cal.grating_onset_hz()
    checks.append(_check("grating_vs_pathfinder_c_over_spacing", "sim.beamformer_cal.grating_onset_hz", grating, "sim.pathfinder_ref.C_M_S/SPACING_M", pathfinder_ref.C_M_S / pathfinder_ref.SPACING_M))

    checks.append(_check("halo_radius_pathfinder_vs_delivery", "sim.pathfinder_ref.P32.halo_radius_m", pf.halo_radius_m, "sim.delivery_relay.HALO_RADIUS_M", delivery_relay.HALO_RADIUS_M))
    halo_distance = next(item.meters for item in emissions_budget.distance_cases() if item.role == "halo_radius")
    checks.append(_check("halo_radius_emissions_vs_geometry", "sim.emissions_budget.distance.halo_radius", halo_distance, "sim.beamformer_cal.geometry.halo_radius_m", geometry.halo_radius_m))
    checks.append(_check("halo_radius_halo_config_vs_delivery", "sim.halo_link.P32.halo_radius_m", halo_cfg.halo_radius_m, "sim.delivery_relay.HALO_RADIUS_M", delivery_relay.HALO_RADIUS_M))

    night = night_power_sizing.NIGHT_HOURS_EQUATORIAL
    checks.append(_check("night_hours_night_power_vs_pathfinder", "sim.night_power_sizing.NIGHT_HOURS_EQUATORIAL", night, "sim.pathfinder_ref.NIGHT_HOURS_EQUATORIAL", pathfinder_ref.NIGHT_HOURS_EQUATORIAL))
    checks.append(_check("night_hours_halo_vs_delivery", "sim.halo_link.NIGHT_HOURS_EQUATORIAL", halo_link.NIGHT_HOURS_EQUATORIAL, "sim.delivery_relay.NIGHT_HOURS_EQUATORIAL", delivery_relay.NIGHT_HOURS_EQUATORIAL))
    checks.append(_check("night_hours_in_delivery_outage", "sim.night_power_sizing.NIGHT_HOURS_EQUATORIAL in sim.delivery_relay.OUTAGE_HOURS", 1 if night in delivery_relay.OUTAGE_HOURS else 0, "required", 1))
    snapshot_default = halo_link.snapshot_volume_gb.__defaults__[-1]
    checks.append(_check("night_hours_snapshot_default_vs_night_power", "sim.halo_link.snapshot_volume_gb default hours", snapshot_default, "sim.night_power_sizing.NIGHT_HOURS_EQUATORIAL", night))

    checks.append(_check("dump_pathfinder_vs_halo", "sim.pathfinder_ref.DUMP_S", pathfinder_ref.DUMP_S, "sim.halo_link.DUMP_S", halo_link.DUMP_S))
    checks.append(_check("dump_pathfinder_vs_beamformer", "sim.pathfinder_ref.DUMP_S", pathfinder_ref.DUMP_S, "sim.beamformer_cal.DUMP_S", beamformer_cal.DUMP_S))
    dump_in_drift = 1 if any(abs(tau - pathfinder_ref.DUMP_S) <= 1e-12 for tau in halo_link.DRIFT_TAUS_S) else 0
    checks.append(_check("dump_in_halo_drift_taus", "sim.pathfinder_ref.DUMP_S in sim.halo_link.DRIFT_TAUS_S", dump_in_drift, "required", 1))

    pf_rate = pathfinder_ref.correlator_mbit_s(pf_n)
    checks.append(_check("correlator_pathfinder_vs_delivery", "sim.pathfinder_ref.correlator_mbit_s(P32)", pf_rate, "sim.delivery_relay.correlator_rate_mbit_s", delivery_relay.correlator_rate_mbit_s()))
    compute = beamformer_cal.compute_summary(geometry)
    checks.append(_check("correlator_beamformer_vs_pathfinder", "sim.beamformer_cal.compute_summary.correlator_mbit_s", compute.correlator_mbit_s, "sim.pathfinder_ref.correlator_mbit_s(P32)", pf_rate))
    channel_hz = pathfinder_ref.RF_BAND_HZ / pathfinder_ref.NCHAN
    cmac_from_pathfinder = geometry.n_total_baselines * pathfinder_ref.N_POL_PRODUCTS * pathfinder_ref.RF_BAND_HZ
    checks.append(_check("cmac_beamformer_vs_pathfinder_constants", "sim.beamformer_cal.compute_summary.cmac_per_s", compute.cmac_per_s, "sim.pathfinder_ref N_baselines*N_pol*RF_BAND_HZ", cmac_from_pathfinder))
    if channel_hz <= 0:
        checks.append(_check("channel_width_positive", "sim.pathfinder_ref.RF_BAND_HZ/NCHAN", channel_hz, "required", 1))

    total_low = pf_n * pathfinder_ref.W_LOW
    total_high = pf_n * pathfinder_ref.W_HIGH
    checks.append(_check("power_low_pathfinder_vs_delivery", "sim.pathfinder_ref.P32*W_LOW", total_low, "sim.delivery_relay.BATTERY_LOW_W", delivery_relay.BATTERY_LOW_W))
    checks.append(_check("power_high_pathfinder_vs_delivery", "sim.pathfinder_ref.P32*W_HIGH", total_high, "sim.delivery_relay.BATTERY_HIGH_W", delivery_relay.BATTERY_HIGH_W))
    halo_total_low = halo_n * halo_link.W_LOW
    halo_total_high = halo_n * halo_link.W_HIGH
    checks.append(_check("power_low_halo_binding_vs_delivery", "sim.halo_link.P32*W_LOW", halo_total_low, "sim.delivery_relay.BATTERY_LOW_W", delivery_relay.BATTERY_LOW_W))
    checks.append(_check("power_high_halo_binding_vs_delivery", "sim.halo_link.P32*W_HIGH", halo_total_high, "sim.delivery_relay.BATTERY_HIGH_W", delivery_relay.BATTERY_HIGH_W))
    checks.append(_check("core_power_low_halo_vs_pathfinder_core", "sim.halo_link.p32_core_row.power_low_w", halo_core.power_low_w, "sim.pathfinder_ref.n_core*W_LOW", (pf.nx * pf.ny) * pathfinder_ref.W_LOW))

    storage_low = night_power_sizing.storage_mass_kg(
        delivery_relay.BATTERY_LOW_W,
        night_power_sizing.NIGHT_HOURS_EQUATORIAL,
        night_power_sizing.LI_ION_SOA_WH_PER_KG,
        night_power_sizing.LUSEE_USABLE_FRACTION,
        night_power_sizing.LUSEE_DISCHARGE_EFFICIENCY,
    )
    storage_high = night_power_sizing.storage_mass_kg(
        delivery_relay.BATTERY_HIGH_W,
        night_power_sizing.NIGHT_HOURS_EQUATORIAL,
        night_power_sizing.LI_ION_SOA_WH_PER_KG,
        night_power_sizing.LUSEE_USABLE_FRACTION,
        night_power_sizing.LUSEE_DISCHARGE_EFFICIENCY,
    )
    checks.append(_check("battery_mass_low_night_power_vs_pathfinder", "sim.night_power_sizing.storage_mass_kg(low)", storage_low, "sim.pathfinder_ref.li_ion_mass_kg(low)", pathfinder_ref.li_ion_mass_kg(pathfinder_ref.W_LOW * pf_n)))
    checks.append(_check("battery_mass_low_delivery_vs_pathfinder", "sim.delivery_relay.battery_mass_kg(low)", delivery_relay.battery_mass_kg(delivery_relay.BATTERY_LOW_W), "sim.pathfinder_ref.li_ion_mass_kg(low)", pathfinder_ref.li_ion_mass_kg(total_low)))
    checks.append(_check("battery_mass_high_night_power_vs_delivery", "sim.night_power_sizing.storage_mass_kg(high)", storage_high, "sim.delivery_relay.battery_mass_kg(high)", delivery_relay.battery_mass_kg(delivery_relay.BATTERY_HIGH_W)))

    checks.append(_check("baselines_geometry_vs_combinatorial", "sim.beamformer_cal.geometry.n_total_baselines", geometry.n_total_baselines, "N(N-1)/2 from sim.delivery_relay.N_ELEMENTS", delivery_relay.N_ELEMENTS * (delivery_relay.N_ELEMENTS - 1) // 2))
    checks.append(_check("core_baselines_geometry_vs_combinatorial", "sim.beamformer_cal.geometry.n_core_baselines", geometry.n_core_baselines, "n_core(n_core-1)/2", geometry.n_core * (geometry.n_core - 1) // 2))
    checks.append(_check("redundancy_margin_vs_definition", "sim.beamformer_cal.geometry.margin", geometry.margin, "n_core_baselines-(n_core+n_unique)", geometry.n_core_baselines - (geometry.n_core + geometry.n_unique_core)))
    checks.append(_check("a_eff_pathfinder_vs_dipole", "sim.pathfinder_ref.A_EFF_M2", pathfinder_ref.A_EFF_M2, "sim.dipole_regolith.A_EFF_M2", dipole_regolith.A_EFF_M2))
    e1 = dipole_regolith.require_option("E1")
    z_hz = pathfinder_ref.observed_frequency_hz(pathfinder_ref.Z_EVAL)
    receiver = dipole_em_fullwave.receiver_impedance(z_hz)
    analytic_receiver = dipole_regolith.receiver_impedance(z_hz)
    checks.append(_check("fw_length_vs_e1", "sim.dipole_em_fullwave.LENGTH_M", dipole_em_fullwave.LENGTH_M, "sim.dipole_regolith.E1.length_m", e1.length_m))
    checks.append(_check("fw_radius_vs_dipole", "sim.dipole_em_fullwave.RADIUS_M", dipole_em_fullwave.RADIUS_M, "sim.dipole_regolith.WIRE_RADIUS_M", dipole_regolith.WIRE_RADIUS_M))
    checks.append(_check("fw_eps_vs_dipole", "sim.dipole_em_fullwave.baseline_stack.eps_r", dipole_em_fullwave.baseline_stack().eps_r, "sim.dipole_regolith.EPS_FARSIDE", dipole_regolith.EPS_FARSIDE))
    checks.append(_check("fw_tand_vs_dipole", "sim.dipole_em_fullwave.baseline_stack.tan_d", dipole_em_fullwave.baseline_stack().tan_d, "sim.dipole_regolith.TAN_D_BASELINE", dipole_regolith.TAN_D_BASELINE))
    checks.append(_check("fw_aeff_vs_pathfinder", "sim.dipole_em_fullwave.A_EFF_M2", dipole_em_fullwave.A_EFF_M2, "sim.pathfinder_ref.A_EFF_M2", pathfinder_ref.A_EFF_M2))
    checks.append(_check("fw_c_vs_pathfinder", "sim.dipole_em_fullwave.C_M_S", dipole_em_fullwave.C_M_S, "sim.pathfinder_ref.C_M_S", pathfinder_ref.C_M_S))
    checks.append(_check("fw_halfwave_vs_pathfinder_c", "sim.dipole_em_fullwave.halfwave_hz", dipole_em_fullwave.halfwave_hz(), "sim.pathfinder_ref.C_M_S/(2 L)", pathfinder_ref.C_M_S / (2.0 * dipole_em_fullwave.LENGTH_M)))
    checks.append(_check("fw_halfwave_vs_dipole_ideal", "sim.dipole_em_fullwave.halfwave_hz", dipole_em_fullwave.halfwave_hz(), "sim.dipole_regolith.ideal_halfwave_hz(E1, n_eff=1)", dipole_regolith.ideal_halfwave_hz(e1.length_m, 1.0)))
    checks.append(_check("fw_z51_hz_vs_pathfinder", "sim.dipole_em_fullwave.study_frequencies_hz z=51", dipole_em_fullwave.study_frequencies_hz()[3], "sim.pathfinder_ref.observed_frequency_hz(Z_EVAL)", z_hz))
    checks.append(_check("fw_element_count_vs_pathfinder", "sim.dipole_em_fullwave.p32_element_count", dipole_em_fullwave.p32_element_count(), "sim.pathfinder_ref.P32", pf_n))
    checks.append(_check("fw_tmoon_vs_dipole", "sim.dipole_em_fullwave.T_MOON_K", dipole_em_fullwave.T_MOON_K, "sim.dipole_regolith.T_MOON_K", dipole_regolith.T_MOON_K))
    checks.append(_check("fw_receiver_r_vs_dipole", "sim.dipole_em_fullwave.receiver_impedance(z=51) real", receiver.real, "sim.dipole_regolith.receiver_impedance(z=51) real", analytic_receiver.real))
    checks.append(_check("fw_receiver_x_vs_dipole", "sim.dipole_em_fullwave.receiver_impedance(z=51) imag", receiver.imag, "sim.dipole_regolith.receiver_impedance(z=51) imag", analytic_receiver.imag))

    raw = halo_link.raw_voltage_mbit_s()
    checks.append(_check("voltage_halo_vs_pathfinder", "sim.halo_link.raw_voltage_mbit_s", raw, "sim.pathfinder_ref.voltage_element_mbit_s", pathfinder_ref.voltage_element_mbit_s()))
    checks.append(_check("voltage_beamformer_vs_halo", "sim.beamformer_cal.compute_summary.voltage_element_mbit_s", compute.voltage_element_mbit_s, "sim.halo_link.raw_voltage_mbit_s", raw))
    reverse = _reverse_l0()
    n_core_delivery = delivery_relay.N_CORE_X * delivery_relay.N_CORE_Y
    checks.append(_check("reverse_n_core_vs_delivery", "sim.halo_link.reverse_L0.n_core", reverse.n_core, "sim.delivery_relay.N_CORE_X*N_CORE_Y", n_core_delivery))
    checks.append(_check("reverse_rate_vs_function", "sim.halo_link.reverse_L0.broadcast_mbit_s", reverse.broadcast_mbit_s, "sim.halo_link.reverse_broadcast_mbit_s(delivery n_core, raw)", halo_link.reverse_broadcast_mbit_s(n_core_delivery, raw)))

    snapshot = _snapshot_low_duty()
    duty = min(halo_link.CAPTURE_DUTIES)
    checks.append(_check("snapshot_duty_rate_vs_function", "sim.halo_link.snapshot_L0.average_return_mbit_s", snapshot.average_return_mbit_s, "sim.halo_link.average_return_mbit_s(raw, min duty)", halo_link.average_return_mbit_s(raw, duty)))
    checks.append(_check("snapshot_noise_vs_function", "sim.halo_link.snapshot_L0.noise_factor", snapshot.noise_factor, "sim.halo_link.noise_factor(min duty)", halo_link.noise_factor(duty)))
    checks.extend(_relay_constant_checks())
    if any(not item.passed for item in checks):
        return checks

    drift = halo_link.phase_drift_deg(beamformer_cal.DUMP_S, halo_link.NU_TIMING_HZ, halo_link.ALLAN_DEVIATION)
    clock = _clock_row()
    checks.append(_check("clock_drift_halo_vs_beamformer_row", "sim.halo_link.phase_drift_deg(dump, NU_TIMING_HZ)", drift, "sim.beamformer_cal.clock.end_phase_deg", clock.end_phase_deg))
    checks.append(_check("coherence_limit_halo_vs_beamformer", "sim.halo_link.coherence_tau_limit_s", halo_link.coherence_tau_limit_s(), "sim.beamformer_cal.compute_summary.tau_limit_s", compute.tau_limit_s))
    phase_dump = beamformer_cal.phase_drift_deg(beamformer_cal.DUMP_S, halo_link.NU_TIMING_HZ, beamformer_cal.ALLAN_DEVIATION)
    checks.append(_check("clock_drift_beamformer_binding_vs_halo", "sim.beamformer_cal.phase_drift_deg(dump, NU_TIMING_HZ, beamformer ALLAN_DEVIATION)", phase_dump, "sim.halo_link.phase_drift_deg(dump, NU_TIMING_HZ)", drift))

    day = delivery_relay.volume_24h_gb()
    checks.append(_check("volume_24h_delivery_vs_pathfinder", "sim.delivery_relay.volume_24h_gb", day, "sim.pathfinder_ref.gb_per_24h(P32)", pathfinder_ref.gb_per_24h(pf_n)))
    night_volume = delivery_relay.volume_gb(pathfinder_ref.correlator_mbit_s(pf_n), night_power_sizing.NIGHT_HOURS_EQUATORIAL)
    checks.append(_check("volume_night_mixed_sources_vs_delivery", "volume_gb(pathfinder rate, night_power hours)", night_volume, "sim.delivery_relay.night_volume_gb", delivery_relay.night_volume_gb()))
    return checks


def _derived_checks() -> list[Check]:
    checks: list[Check] = []
    row = _p32_row()
    geometry = _beamformer().geometry
    checks.append(_check("baselines_pathfinder_row_vs_geometry", "sim.pathfinder_ref.P32.n_baselines", row.n_baselines, "sim.beamformer_cal.geometry.n_total_baselines", geometry.n_total_baselines))
    checks.append(_check("unique_core_pathfinder_vs_geometry", "sim.pathfinder_ref.P32.n_unique_core", row.n_unique_core, "sim.beamformer_cal.geometry.n_unique_core", geometry.n_unique_core))
    checks.append(_check("margin_pathfinder_vs_geometry", "sim.pathfinder_ref.P32.redundancy_margin", row.redundancy_margin, "sim.beamformer_cal.geometry.margin", geometry.margin))
    checks.append(_check("power_low_pathfinder_row_vs_delivery", "sim.pathfinder_ref.P32.power_total_low_w", row.power_total_low_w, "sim.delivery_relay.BATTERY_LOW_W", delivery_relay.BATTERY_LOW_W))
    checks.append(_check("power_high_pathfinder_row_vs_delivery", "sim.pathfinder_ref.P32.power_total_high_w", row.power_total_high_w, "sim.delivery_relay.BATTERY_HIGH_W", delivery_relay.BATTERY_HIGH_W))
    checks.append(_check("mass_low_pathfinder_row_vs_delivery", "sim.pathfinder_ref.P32.mass_total_low_kg", row.mass_total_low_kg, "sim.delivery_relay.battery_mass_kg(low)", delivery_relay.battery_mass_kg(delivery_relay.BATTERY_LOW_W)))
    checks.append(_check("mass_high_pathfinder_row_vs_delivery", "sim.pathfinder_ref.P32.mass_total_high_kg", row.mass_total_high_kg, "sim.delivery_relay.battery_mass_kg(high)", delivery_relay.battery_mass_kg(delivery_relay.BATTERY_HIGH_W)))
    checks.append(_check("rate_pathfinder_row_vs_delivery", "sim.pathfinder_ref.P32.rate_mbit_s", row.rate_mbit_s, "sim.delivery_relay.correlator_rate_mbit_s", delivery_relay.correlator_rate_mbit_s()))
    checks.append(_check("gb24_pathfinder_row_vs_delivery", "sim.pathfinder_ref.P32.gb_per_24h", row.gb_per_24h, "sim.delivery_relay.volume_24h_gb", _delivery().volume_24h_gb))

    z_hz = pathfinder_ref.observed_frequency_hz(pathfinder_ref.Z_EVAL)
    dipole_z = _dipole_at(z_hz)
    checks.append(_check("placeholder_rms_dipole_vs_pathfinder", "sim.dipole_regolith.E1.ds_placeholder_mjy", dipole_z.ds_placeholder_mjy, "sim.pathfinder_ref.P32.ds_mjy", row.ds_mjy))
    if dipole_z.a_match_sky_lower_m2 != dipole_z.a_del_eta1_lower_m2:
        checks.append(_check("dipole_sky_area_equals_eta1_delivered", "a_match_sky_lower_m2", dipole_z.a_match_sky_lower_m2, "a_del_eta1_lower_m2", dipole_z.a_del_eta1_lower_m2))
    area_30 = _dipole_at(30.0e6)
    checks.append(_check("dipole_30mhz_sky_area_equals_eta1", "sim.dipole_regolith.a_match_sky_lower_m2 at 30 MHz", area_30.a_match_sky_lower_m2, "sim.dipole_regolith.a_del_eta1_lower_m2 at 30 MHz", area_30.a_del_eta1_lower_m2))
    bad_flags = [item for item in _e1_baseline() if item.model_flag != dipole_regolith.FLAG_OK]
    checks.append(_check("e1_baseline_rows_unflagged", "E1 eps_r=3 rows flagged", len(bad_flags), "required", 0))
    dominated = [item.sky_noise_dominated for item in _e1_baseline()]
    transitions = sum(left != right for left, right in zip(dominated, dominated[1:]))
    checks.append(_check("dipole_noise_regime_single_transition", "E1 sky-noise flag transitions", transitions, "required", 1))

    core_one = _attenuation_rows("core_spacing", 1)
    core_four = _attenuation_rows("core_spacing", emissions_budget.N_NEIGHBORS)
    halo_one = _attenuation_rows("halo_radius", 1)
    checks.append(_check("core_attenuation_far_field", "core-spacing dipole rows flagged near field", sum(row.near_field for row in core_one), "required", 0))
    checks.append(_check("halo_attenuation_far_field", "halo-radius dipole rows flagged near field", sum(row.near_field for row in halo_one), "required", 0))
    factor = emissions_budget.sum_factor_db(emissions_budget.N_NEIGHBORS, False)
    paired = 0
    worst = 0.0
    for row_n in core_four:
        partner = [
            item
            for item in core_one
            if item.spectrum.nu_hz == row_n.spectrum.nu_hz and item.emitter.name == row_n.emitter.name
        ]
        if len(partner) != 1:
            paired = -1
            break
        delta = row_n.a_req_adopted_db - partner[0].a_req_adopted_db
        worst = max(worst, abs(delta - factor))
        paired += 1
    checks.append(_check("neighbor_sum_matches_row_delta", "max |A_req(N=4)-A_req(N=1)-sum_factor_db|", 0.0 if paired > 0 and worst <= 1e-9 else worst + 1.0, "required", 0.0))
    index, feed = _largest_feedthrough()
    minimum_row = min(core_four, key=lambda item: item.a_req_adopted_db)
    predicted = emissions_budget.remaining_enclosure_db(minimum_row.a_req_adopted_db, feed.il_10mhz_db)
    checks.append(_check("feedthrough_remainder_vs_row", "sim.emissions_budget.remaining_enclosure_db(min N=4, max IL)", predicted, "budget row remain_db at that feedthrough", minimum_row.remain_db[index]))

    low_allow = min(delivery_relay.ALLOWANCE_CASES_KG)
    high_allow = max(delivery_relay.ALLOWANCE_CASES_KG)
    one_low = _mass_case("low", low_allow)
    one_high = _mass_case("high", high_allow)
    checks.append(_check("cluster_mass_one_low_vs_mass_case", "sim.delivery_relay.cluster_mass_kg(1, low, min allowance)", _scale_case(1, "low", low_allow), "sim.delivery_relay.mass_cases low", one_low.total_kg))
    checks.append(_check("cluster_mass_one_high_vs_mass_case", "sim.delivery_relay.cluster_mass_kg(1, high, max allowance)", _scale_case(1, "high", high_allow), "sim.delivery_relay.mass_cases high", one_high.total_kg))
    for count in delivery_relay.SCALE_COUNTS:
        for name, allowance in (("low", low_allow), ("high", high_allow)):
            battery = delivery_relay.battery_mass_kg(
                delivery_relay.BATTERY_LOW_W if name == "low" else delivery_relay.BATTERY_HIGH_W
            )
            _sub, _dep, _margin, total = delivery_relay.cluster_mass_kg(count, battery, allowance, "per_cluster")
            checks.append(
                _check(
                    f"scale_{count}_{name}_vs_cluster_mass",
                    f"sim.delivery_relay.scale_rows {count} {name}",
                    _scale_case(count, name, allowance),
                    "sim.delivery_relay.cluster_mass_kg",
                    total,
                )
            )
    timing = _timing_baseline()
    speed = delivery_relay.PLANNING_SPEEDS_M_S[0]
    checks.append(_check("traverse_hours_vs_function", "sim.delivery_relay.timing baseline hours", timing.hours, "sim.delivery_relay.traverse_hours(baseline, first planning speed)", delivery_relay.traverse_hours(_delivery().traverse.baseline_m, speed)))
    checks.append(_check("placement_stops_vs_timing", "sim.delivery_relay.timing.stop_hours", timing.stop_hours, "sim.delivery_relay.placement_stop_hours", delivery_relay.placement_stop_hours()))
    published = _duty_case("published")
    lowest = _duty_case("lowest_planning")
    for duty in (published.duty, lowest.duty):
        burst = _burst(duty)
        checks.append(_check(f"burst_{duty:.2f}_vs_function", "sim.delivery_relay.burst_rows", burst.burst_mbit_s, "sim.delivery_relay.burst_mbit_s", delivery_relay.burst_mbit_s(_delivery().rate_mbit_s, duty)))
    ranked = _ranking()
    checks.append(
        _check(
            "ranking_has_five_sites",
            "sim.adopted_ranking kept-site count is at least 5",
            1 if len(ranked) >= 5 else 0,
            "required",
            1,
        )
    )
    if len(ranked) >= 5:
        checks.append(_check("ranking_top_is_kept_order", "sim.adopted_ranking rank 1", int(ranked[0]["rank"]), "required", 1))

    z_hz = pathfinder_ref.observed_frequency_hz(pathfinder_ref.Z_EVAL)
    area_30, _rms_30, _placeholder_30 = dipole_em_fullwave.comparison_anchors(30.0e6)
    _area_z, rms_e1, placeholder = dipole_em_fullwave.comparison_anchors(z_hz)
    checks.append(_check("fw_e1_area_30_vs_dipole", "sim.dipole_em_fullwave.comparison_anchors area at 30 MHz", area_30, "sim.dipole_regolith.a_match_sky_lower_m2 at 30 MHz", _dipole_at(30.0e6).a_match_sky_lower_m2))
    checks.append(_check("fw_e1_rms_z51_vs_dipole", "sim.dipole_em_fullwave.comparison_anchors E1 rms at z=51", rms_e1, "sim.dipole_regolith.ds_highz_eta1_lower_mjy at z=51", _dipole_at(z_hz).ds_highz_eta1_lower_mjy))
    checks.append(_check("fw_placeholder_rms_vs_pathfinder", "sim.dipole_em_fullwave.comparison_anchors placeholder rms", placeholder, "sim.pathfinder_ref.P32.ds_mjy", _p32_row().ds_mjy))
    coarse = dipole_em_fullwave.baseline_point(z_hz, 15)
    production = dipole_em_fullwave.baseline_point(z_hz)
    fine = dipole_em_fullwave.baseline_point(z_hz, 35)
    for label, point in (("N=15", coarse), ("N=25", production), ("N=35", fine)):
        passive = 1 if point.z_in.real > 0.0 and 0.0 < point.f_sky < 1.0 else 0
        checks.append(_check(f"fw_z51_{label[2:]}_passive", f"sim.dipole_em_fullwave.baseline_point {label} R>0 and 0<f_sky<1", passive, "required", 1))
    low, high = dipole_em_fullwave.two_layer_rms_span()
    checks.append(_check("fw_two_layer_frequency_vs_pathfinder", "sim.dipole_em_fullwave.two_layer_rms_span frequency", low.frequency_hz, "sim.pathfinder_ref.observed_frequency_hz(Z_EVAL)", z_hz))
    checks.append(_check("fw_two_layer_frequency_pair", "sim.dipole_em_fullwave.two_layer_rms_span maximum-rms case frequency", high.frequency_hz, "sim.dipole_em_fullwave.two_layer_rms_span minimum-rms case frequency", low.frequency_hz))
    checks.extend(_relay_checks())
    checks.extend(_intercluster_checks())
    return checks


def run_consistency_checks() -> tuple[Check, ...]:
    """Read live module state, then cached evaluations, and return every check.

    Raises Phase1ConsistencyError before any caller writes output when a check fails.
    """
    cheap = _cheap_checks()
    if any(not item.passed for item in cheap):
        raise Phase1ConsistencyError(cheap)
    derived = _derived_checks()
    checks = tuple(cheap) + tuple(derived)
    if any(not item.passed for item in checks):
        raise Phase1ConsistencyError(checks)
    return checks


def _qty(
    quantity_id: str,
    section: str,
    item: str,
    quantity: str,
    value: str,
    unit: str,
    result_class: str,
    source_module: str,
    source_decision: str,
) -> Quantity:
    return Quantity(
        quantity_id,
        section,
        item,
        quantity,
        value,
        unit,
        _require_class(result_class),
        source_module,
        source_decision,
    )


def _fixed(value: float, places: int) -> str:
    return pathfinder_ref.format_fixed(value, places)


def _sci(value: float) -> str:
    return pathfinder_ref.format_sci(value)


def build_quantities() -> tuple[Quantity, ...]:
    """Build the ledger. Caller must already have passed run_consistency_checks."""
    rows: list[Quantity] = []
    names = _source_names()
    ranked = _ranking()
    for entry in ranked[:5]:
        rank = entry["rank"]
        site_id = entry["site_id"]
        published = names[site_id]
        rows.append(_qty(f"site_rank_{rank}_id", "Sites", f"rank {rank}", "site_id", site_id, "1", "published", "sim.adopted_ranking", "DEC-003"))
        rows.append(_qty(f"site_rank_{rank}_name", "Sites", f"rank {rank}", "published source name", published, "1", "published", "data/candidate_sources_v1.csv", "DEC-002"))
        rows.append(_qty(f"site_rank_{rank}_fom", "Sites", f"rank {rank} {site_id}", "adopted FoM", entry["fom"], "1", "calculated", "sim.adopted_ranking", "DEC-003"))

    night = night_power_sizing.NIGHT_HOURS_EQUATORIAL
    kg_per_w = night_power_sizing.storage_mass_kg(
        1.0,
        night,
        night_power_sizing.LI_ION_SOA_WH_PER_KG,
        night_power_sizing.LUSEE_USABLE_FRACTION,
        night_power_sizing.LUSEE_DISCHARGE_EFFICIENCY,
    )
    crossover = night_power_sizing.MMRTG_MASS_KG / kg_per_w
    rows.append(_qty("night_hours", "Night power", "equatorial lunar night used for sizing", "duration", _fixed(night, 0), "h", "published", "sim.night_power_sizing", "DEC-004"))
    rows.append(_qty("li_ion_kg_per_w", "Night power", "usable-basis Li-ion, 160 Wh/kg, usable fraction 0.70, discharge efficiency 0.95", "specific mass", _fixed(kg_per_w, 6), "kg/W", "calculated", "sim.night_power_sizing", "DEC-004"))
    rows.append(_qty("mmrtg_crossover_w", "Night power", "one MMRTG mass equals usable-basis Li-ion mass", "crossover power", _fixed(crossover, 2), "W", "calculated", "sim.night_power_sizing", "DEC-004"))

    p32 = _p32_row()
    pf = p32.config
    rows.append(_qty("p32_n_core", "Pathfinder", "P32 wired core", "element count", str(p32.n_core), "count", "planning estimate", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_n_halo", "Pathfinder", "P32 wireless halo", "element count", str(pf.n_halo), "count", "planning estimate", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_spacing_m", "Pathfinder", "P32 core grid", "spacing", _fixed(pathfinder_ref.SPACING_M, 0), "m", "planning estimate", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_halo_radius_m", "Pathfinder", "P32 halo ring", "radius", _fixed(pf.halo_radius_m, 0), "m", "planning estimate", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_n_baselines", "Pathfinder", "P32 full array", "unique unordered baselines", str(p32.n_baselines), "count", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_resolution_deg", "Pathfinder", "P32 full array at z=51", "resolution lambda/b_max", _fixed(p32.theta_full_deg, 3), "deg", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_area_m2", "Pathfinder", "P32 full array, 30 m^2 placeholder per element", "collecting area", _fixed(p32.a_coll_full_m2, 0), "m^2", "calculated, planning estimate", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_rms_mjy", "Pathfinder", "P32 full array, placeholder A_eff and T_sys = T_sky", "point-source rms", _fixed(p32.ds_mjy, 3), "mJy", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_d2n_over_d2s", "Pathfinder", "P32 core, z=51, k=0.1 Mpc^-1, 10 MHz, 1000 h", "D2n/D2s", _sci(p32.d2n_over_d2s), "1", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_correlator_mbit_s", "Pathfinder", "P32 uncompressed correlator output", "rate", _fixed(p32.rate_mbit_s, 3), "Mbit/s", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_power_low_w", "Pathfinder", "P32 total, low per-element envelope", "night power", pathfinder_ref.format_watts(p32.power_total_low_w), "W", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_power_high_w", "Pathfinder", "P32 total, high per-element envelope", "night power", pathfinder_ref.format_watts(p32.power_total_high_w), "W", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_mass_low_kg", "Pathfinder", "P32 total, usable-basis Li-ion, low power", "battery mass", _fixed(p32.mass_total_low_kg, 1), "kg", "calculated", "sim.pathfinder_ref", "DEC-005"))
    rows.append(_qty("p32_mass_high_kg", "Pathfinder", "P32 total, usable-basis Li-ion, high power", "battery mass", _fixed(p32.mass_total_high_kg, 1), "kg", "calculated", "sim.pathfinder_ref", "DEC-005"))

    raw = halo_link.raw_voltage_mbit_s()
    snapshot = _snapshot_low_duty()
    reverse = _reverse_l0()
    clock = _clock_row()
    rows.append(_qty("halo_raw_mbit_s", "Halo link", "one halo element, L0", "raw voltage rate", _fixed(raw, 3), "Mbit/s", "calculated", "sim.halo_link", "DEC-006"))
    rows.append(_qty("halo_duty_low", "Halo link", "lowest snapshot capture duty", "duty cycle", _fixed(snapshot.duty, 2), "1", "planning estimate", "sim.halo_link", "DEC-006"))
    rows.append(_qty("halo_duty_low_mbit_s", "Halo link", "L0 average return at the lowest capture duty", "rate", _fixed(snapshot.average_return_mbit_s, 3), "Mbit/s", "calculated", "sim.halo_link", "DEC-006"))
    rows.append(_qty("halo_duty_low_noise", "Halo link", "noise scale 1/sqrt(duty) at the lowest capture duty", "factor", _fixed(snapshot.noise_factor, 6), "1", "calculated", "sim.halo_link", "DEC-006"))
    rows.append(_qty("halo_reverse_mbit_s", "Halo link", "L0 core-to-halo broadcast, one transmission", "rate", _fixed(reverse.broadcast_mbit_s, 3), "Mbit/s", "calculated", "sim.halo_link", "DEC-006"))
    rows.append(_qty("halo_drift_dump_deg", "Halo link", "first-order phase at the correlator dump and halo timing frequency", "phase drift", _fixed(clock.end_phase_deg, 4), "deg", "calculated", "sim.halo_link", "DEC-006"))

    for point in _emissions().spectrum:
        freq = emissions_budget.format_mhz(point.nu_hz)
        rows.append(
            _qty(
                f"emissions_t_adopted_{freq.replace('.', 'p')}",
                "Emissions",
                f"{freq} MHz, binding {point.binding}",
                "adopted allowed temperature",
                emissions_budget.format_mk(point.adopted_k),
                "mK",
                "calculated",
                "sim.emissions_budget",
                "DEC-007",
            )
        )
    core_min, core_max = _span(_attenuation_rows("core_spacing", 1))
    halo_min, halo_max = _span(_attenuation_rows("halo_radius", 1))
    rows.append(_qty("emissions_core_db_min", "Emissions", "17 m core spacing, N=1, dipole area, far field", "minimum adopted attenuation", emissions_budget.format_db(core_min), "dB", "calculated", "sim.emissions_budget", "DEC-007"))
    rows.append(_qty("emissions_core_db_max", "Emissions", "17 m core spacing, N=1, dipole area, far field", "maximum adopted attenuation", emissions_budget.format_db(core_max), "dB", "calculated", "sim.emissions_budget", "DEC-007"))
    rows.append(_qty("emissions_halo_db_min", "Emissions", "500 m halo radius, N=1, dipole area, far field", "minimum adopted attenuation", emissions_budget.format_db(halo_min), "dB", "calculated", "sim.emissions_budget", "DEC-007"))
    rows.append(_qty("emissions_halo_db_max", "Emissions", "500 m halo radius, N=1, dipole area, far field", "maximum adopted attenuation", emissions_budget.format_db(halo_max), "dB", "calculated", "sim.emissions_budget", "DEC-007"))
    factor = emissions_budget.sum_factor_db(emissions_budget.N_NEIGHBORS, False)
    _index, feed = _largest_feedthrough()
    four = _attenuation_rows("core_spacing", emissions_budget.N_NEIGHBORS)
    minimum_four = min(row_n.a_req_adopted_db for row_n in four)
    remainder = emissions_budget.remaining_enclosure_db(minimum_four, feed.il_10mhz_db)
    rows.append(_qty("emissions_neighbor_db", "Emissions", "four incoherent neighbors", "sum factor", emissions_budget.format_db(factor), "dB", "calculated", "sim.emissions_budget", "DEC-007"))
    rows.append(_qty("emissions_feedthrough_il_db", "Emissions", f"{_fixed(feed.capacitance_nF, 0)} nF feedthrough, 10 MHz", "insertion loss", emissions_budget.format_db(feed.il_10mhz_db), "dB", "published", "sim.emissions_budget", "DEC-007"))
    rows.append(_qty("emissions_feedthrough_remainder_db", "Emissions", "minimum core-spacing N=4 dipole row after that feedthrough", "unmet attenuation", emissions_budget.format_db(remainder), "dB", "calculated", "sim.emissions_budget", "DEC-007"))

    baseline = _e1_baseline()
    z_row = _dipole_at(pathfinder_ref.observed_frequency_hz(pathfinder_ref.Z_EVAL))
    row_30 = _dipole_at(30.0e6)
    sky = [item for item in baseline if item.sky_noise_dominated == "yes"]
    receiver = [item for item in baseline if item.sky_noise_dominated == "no"]
    rows.append(_qty("dipole_eps_r", "Dipole", "E1 baseline regolith", "relative permittivity", _fixed(dipole_regolith.EPS_FARSIDE, 2), "1", "published", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_f_res_mhz", "Dipole", "E1, eps_r = 3, sinusoidal model", "resonance", _fixed(baseline[0].f_res_hz / 1e6, 6), "MHz", "calculated", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_area_30mhz_m2", "Dipole", "E1, eps_r = 3, 30 MHz, sky-side matched area; equals high-Z delivered area at eta_rad = 1", "area", _fixed(row_30.a_match_sky_lower_m2, 4), "m^2", "calculated", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_crossover_sky_mhz", "Dipole", "E1, eps_r = 3, high-Z, last sky-noise-dominated study frequency", "frequency", _fixed(sky[-1].frequency_hz / 1e6, 6), "MHz", "calculated", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_crossover_rx_mhz", "Dipole", "E1, eps_r = 3, high-Z, first receiver-noise-dominated study frequency", "frequency", _fixed(receiver[0].frequency_hz / 1e6, 6), "MHz", "calculated", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_ratio_sky", "Dipole", "T_A/T_rx_ref at the last sky-noise-dominated frequency", "ratio", _sci(sky[-1].ratio_ta_over_trxref_lower), "1", "calculated", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_ratio_rx", "Dipole", "T_A/T_rx_ref at the first receiver-noise-dominated frequency", "ratio", _sci(receiver[0].ratio_ta_over_trxref_lower), "1", "calculated", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_rms_analytic_mjy", "Dipole", "E1 high-Z, eps_r = 3, z=51, eta_rad = 1", "P32 analytic rms", _fixed(z_row.ds_highz_eta1_lower_mjy, 4), "mJy", "calculated", "sim.dipole_regolith", "DEC-008"))
    rows.append(_qty("dipole_rms_placeholder_mjy", "Dipole", "same geometry, DEC-005 30 m^2 placeholder, not substituted", "P32 placeholder rms", _fixed(z_row.ds_placeholder_mjy, 3), "mJy", "calculated", "sim.dipole_regolith", "DEC-008"))

    z_hz = pathfinder_ref.observed_frequency_hz(pathfinder_ref.Z_EVAL)
    z_mhz = _fixed(z_hz / 1e6, 6)
    resonance_hz, _resonance_z = dipole_em_fullwave.baseline_resonance()
    fw_30 = dipole_em_fullwave.baseline_point(30.0e6)
    fw_25 = dipole_em_fullwave.baseline_point(z_hz)
    fw_35 = dipole_em_fullwave.baseline_point(z_hz, 35)
    fw_low, fw_high = dipole_em_fullwave.two_layer_rms_span()
    rows.append(_qty("fw_f_res_mhz", "Package 1", "baseline regolith, eps_r = 3, tan d = 0.005/3, h = 0.05 m (planning estimate), N = 25", "first reactance zero", _fixed(resonance_hz / 1e6, 6), "MHz", "calculated", "sim.dipole_em_fullwave", "DEC-008"))
    rows.append(_qty("fw_area_30mhz_m2", "Package 1", "baseline regolith, N = 25, 30 MHz (planning estimate)", "sky-side effective area", _fixed(fw_30.a_eff_sky_m2, 4), "m^2", "calculated", "sim.dipole_em_fullwave", "DEC-008"))
    rows.append(_qty("fw_rms_z51_n25_mjy", "Package 1", f"baseline regolith, N = 25, {z_mhz} MHz (calculated), high-Z", "P32 rms", _fixed(fw_25.ds_fullwave_mjy, 4), "mJy", "calculated", "sim.dipole_em_fullwave", "DEC-008"))
    rows.append(_qty("fw_two_rms_min_mjy", "Package 1", f"two-layer depths 3, 5, and 10 m (planning estimates) at bedrock eps_r = 7.5; minimum is {fw_low.case} at {_fixed(fw_low.depth_m, 0)} m (planning estimate)", "P32 rms", _fixed(fw_low.rms_mjy, 4), "mJy", "calculated", "sim.dipole_em_fullwave", "DEC-008"))
    rows.append(_qty("fw_two_rms_max_mjy", "Package 1", f"two-layer depths 3, 5, and 10 m (planning estimates) at bedrock eps_r = 7.5; maximum is {fw_high.case} at {_fixed(fw_high.depth_m, 0)} m (planning estimate)", "P32 rms", _fixed(fw_high.rms_mjy, 4), "mJy", "calculated", "sim.dipole_em_fullwave", "DEC-008"))
    rows.append(_qty("fw_rms_z51_n35_mjy", "Package 1", f"baseline regolith, N = 35, {z_mhz} MHz (calculated), high-Z, compared with N = 25", "P32 rms", _fixed(fw_35.ds_fullwave_mjy, 4), "mJy", "calculated", "sim.dipole_em_fullwave", "DEC-008"))

    geometry = _beamformer().geometry
    compute = _beamformer().compute
    rows.append(_qty("bf_core_baselines", "Beamformer", "6 by 4 core", "baselines", str(geometry.n_core_baselines), "count", "calculated", "sim.beamformer_cal", "DEC-009"))
    rows.append(_qty("bf_core_groups", "Beamformer", "core, b identified with -b", "unique groups", str(geometry.n_unique_core), "count", "calculated", "sim.beamformer_cal", "DEC-009"))
    rows.append(_qty("bf_margin", "Beamformer", "core redundancy margin", "count", str(geometry.margin), "count", "calculated", "sim.beamformer_cal", "DEC-009"))
    rows.append(_qty("bf_grating_mhz", "Beamformer", "first core grating condition c/spacing", "frequency", _fixed(_beamformer().grating_onset_hz / 1e6, 6), "MHz", "calculated", "sim.beamformer_cal", "DEC-009"))
    for subset in ("core", "full"):
        for weighting in ("natural", "uniform"):
            beam = _psf(subset, weighting)
            prefix = f"bf_{subset}_{weighting}"
            label = f"{subset} array, {weighting} weighting, timing frequency"
            rows.append(_qty(f"{prefix}_fwhm_l_deg", "Beamformer", label, "FWHM l", _fixed(beam.fwhm_l_deg, 4), "deg", "calculated", "sim.beamformer_cal", "DEC-009"))
            rows.append(_qty(f"{prefix}_fwhm_m_deg", "Beamformer", label, "FWHM m", _fixed(beam.fwhm_m_deg, 4), "deg", "calculated", "sim.beamformer_cal", "DEC-009"))
            rows.append(_qty(f"{prefix}_sidelobe_db", "Beamformer", label, "peak sidelobe", _fixed(beam.sidelobe_db, 4), "dB", "calculated", "sim.beamformer_cal", "DEC-009"))
    for sigma in beamformer_cal.POSITION_SIGMA_M:
        if sigma == 0.0 or sigma not in (0.05, 0.20, 1.0) and abs(sigma - 0.05) > 1e-12 and abs(sigma - 0.20) > 1e-12 and abs(sigma - 1.0) > 1e-12:
            continue
        if sigma == 0.0:
            continue
        placed = _position_row(sigma)
        token = _fixed(sigma, 2).replace(".", "p")
        rows.append(_qty(f"bf_phase_rms_{token}_deg", "Beamformer", f"core placement sigma {_fixed(sigma, 2)} m, no thermal noise, timing frequency", "phase RMS", _fixed(placed.rms_phase_deg, 6), "deg", "calculated", "sim.beamformer_cal", "DEC-009"))
    rows.append(_qty("bf_coherence_s", "Beamformer", "first-order halo clock coherence limit", "time", _fixed(compute.tau_limit_s, 3), "s", "calculated", "sim.beamformer_cal", "DEC-009"))
    rows.append(_qty("bf_cmac_per_s", "Beamformer", "full-band P32 correlator complex multiply-adds", "rate", _sci(compute.cmac_per_s), "1/s", "calculated", "sim.beamformer_cal", "DEC-009"))

    study = _delivery()
    low_allow = min(delivery_relay.ALLOWANCE_CASES_KG)
    high_allow = max(delivery_relay.ALLOWANCE_CASES_KG)
    low_case = _mass_case("low", low_allow)
    high_case = _mass_case("high", high_allow)
    rows.append(_qty("del_mass_low_kg", "Delivery", "low battery, minimum allowance, 20% margin", "delivered mass", _fixed(low_case.total_kg, 4), "kg", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_mass_high_kg", "Delivery", "high battery, maximum allowance, 20% margin", "delivered mass", _fixed(high_case.total_kg, 4), "kg", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_capacity_t", "Delivery", "Starship-class cargo target", "capacity", _fixed(delivery_relay.STARSHIP_CAPACITY_T, 0), "t", "published", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_fraction_low", "Delivery", "low-battery delivered mass over 100 t", "cargo fraction", _fixed(delivery_relay.cargo_fraction(low_case.total_kg, delivery_relay.STARSHIP_CAPACITY_T), 6), "1", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_fraction_high", "Delivery", "high-battery delivered mass over 100 t", "cargo fraction", _fixed(delivery_relay.cargo_fraction(high_case.total_kg, delivery_relay.STARSHIP_CAPACITY_T), 6), "1", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_landings_low", "Delivery", "low-battery case on the 100 t target", "landings", str(delivery_relay.landing_count(low_case.total_kg, delivery_relay.STARSHIP_CAPACITY_T)), "count", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_landings_high", "Delivery", "high-battery case on the 100 t target", "landings", str(delivery_relay.landing_count(high_case.total_kg, delivery_relay.STARSHIP_CAPACITY_T)), "count", "calculated", "sim.delivery_relay", "DEC-010"))
    timing = _timing_baseline()
    rows.append(_qty("del_traverse_m", "Delivery", "baseline rover traverse", "distance", _fixed(study.traverse.baseline_m, 6), "m", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_speed_m_s", "Delivery", "first planning traverse speed", "speed", _fixed(timing.speed_m_s, 2), "m/s", "planning estimate", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_traverse_h", "Delivery", "baseline traverse at that speed, motion only", "duration", _fixed(timing.hours, 4), "h", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_stop_h", "Delivery", "placement stops, 1 h per element applied to 32 elements", "duration", _fixed(timing.stop_hours, 4), "h", "planning estimate, published", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_total_h", "Delivery", "motion plus stops, compared with the 354 h night", "duration", _fixed(timing.total_hours, 4), "h", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_gb_24h", "Delivery", "correlator output, 24 h", "volume", _fixed(study.volume_24h_gb, 4), "GB", "calculated", "sim.delivery_relay", "DEC-010"))
    rows.append(_qty("del_gb_night", "Delivery", "correlator output over the equatorial night", "volume", _fixed(study.volume_night_gb, 4), "GB", "calculated", "sim.delivery_relay", "DEC-010"))
    for kind, qid in (("published", "del_burst_published"), ("lowest_planning", "del_burst_low_duty")):
        duty_case = _duty_case(kind)
        burst = _burst(duty_case.duty)
        duty_class = "published" if kind == "published" else "planning estimate"
        rows.append(_qty(f"{qid}_duty", "Delivery", duty_case.label, "duty cycle", _fixed(duty_case.duty, 2), "1", duty_class, "sim.delivery_relay", "DEC-010"))
        rows.append(_qty(f"{qid}_mbit_s", "Delivery", duty_case.label, "burst rate", _fixed(burst.burst_mbit_s, 6), "Mbit/s", "calculated", "sim.delivery_relay", "DEC-010"))

    _append_relay_quantities(rows)

    scale_counts = (1,) + tuple(delivery_relay.SCALE_COUNTS)
    for count in scale_counts:
        for name, allowance in (("low", low_allow), ("high", high_allow)):
            total = _scale_case(count, name, allowance)
            elements = count * delivery_relay.N_ELEMENTS
            fraction = delivery_relay.cargo_fraction(total, delivery_relay.STARSHIP_CAPACITY_T)
            landings = delivery_relay.landing_count(total, delivery_relay.STARSHIP_CAPACITY_T)
            tag = f"scale_{count}_{name}"
            item = f"{count} cluster(s), {name} battery, allowance {_fixed(allowance, 0)} kg, one deployer per cluster"
            count_class = "planning estimate" if count == 1 else "planning estimate"
            rows.append(_qty(f"{tag}_clusters", "Scaling", item, "clusters", str(count), "count", count_class, "sim.delivery_relay", "DEC-010"))
            rows.append(_qty(f"{tag}_elements", "Scaling", item, "elements", str(elements), "count", "calculated, planning estimate", "sim.delivery_relay", "DEC-010"))
            rows.append(_qty(f"{tag}_mass_kg", "Scaling", item, "margined mass", _fixed(total, 4), "kg", "calculated", "sim.delivery_relay", "DEC-010"))
            rows.append(_qty(f"{tag}_fraction", "Scaling", item, "fraction of 100 t", _fixed(fraction, 6), "1", "calculated", "sim.delivery_relay", "DEC-010"))
            rows.append(_qty(f"{tag}_landings", "Scaling", item, "landings at 100 t", str(landings), "count", "calculated", "sim.delivery_relay", "DEC-010"))
    _append_intercluster_quantities(rows)
    return tuple(rows)


def _escape(value: str) -> str:
    return value.replace("|", "\\|")


def _markdown_table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [
        "| " + " | ".join(_escape(cell) for cell in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in body:
        lines.append("| " + " | ".join(_escape(cell) for cell in row) + " |")
    return "\n".join(lines)


def render_csv(quantities: Sequence[Quantity], checks: Sequence[Check]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        (
            "record",
            "quantity_id",
            "section",
            "item",
            "quantity",
            "value",
            "unit",
            "result_class",
            "source_module",
            "source_decision",
            "check_status",
        )
    )
    for row in quantities:
        writer.writerow(
            (
                "quantity",
                row.quantity_id,
                row.section,
                row.item,
                row.quantity,
                row.value,
                row.unit,
                row.result_class,
                row.source_module,
                row.source_decision,
                "",
            )
        )
    for check in checks:
        writer.writerow(
            (
                "check",
                check.name,
                "Consistency",
                check.left_source,
                check.right_source,
                check.left_value,
                "1",
                "calculated",
                check.right_value,
                "",
                "pass" if check.passed else "fail",
            )
        )
    return buffer.getvalue()


def render_markdown(quantities: Sequence[Quantity], checks: Sequence[Check]) -> str:
    headers = (
        "ID",
        "Item",
        "Quantity",
        "Value",
        "Unit",
        "Class",
        "Module",
        "Decision",
    )
    sections: list[str] = []
    seen: list[str] = []
    for row in quantities:
        if row.section not in seen:
            seen.append(row.section)
    night_h = pathfinder_ref.format_fixed(night_power_sizing.NIGHT_HOURS_EQUATORIAL, 0)
    soa = pathfinder_ref.format_fixed(night_power_sizing.LI_ION_SOA_WH_PER_KG, 0)
    usable = pathfinder_ref.format_fixed(night_power_sizing.LUSEE_USABLE_FRACTION, 2)
    discharge = pathfinder_ref.format_fixed(night_power_sizing.LUSEE_DISCHARGE_EFFICIENCY, 2)
    area = pathfinder_ref.format_fixed(pathfinder_ref.A_EFF_M2, 0)
    eps = pathfinder_ref.format_fixed(dipole_regolith.EPS_FARSIDE, 2)
    introductions = {
        "Sites": "Top five sites kept by the DEC-003 screen, in adopted rank order. FoM is calculated. The published source name is the FarView table spelling.",
        "Night power": (
            f"The {night_h} h duration is the published equatorial night used to size storage. "
            "DEC-010 also uses that length as the deployment-time comparison window. "
            f"The specific-mass inputs {soa} Wh/kg, usable fraction {usable}, and discharge efficiency {discharge} are published constants in sim.night_power_sizing."
        ),
        "Pathfinder": (
            f"P32 reference quantities from sim.pathfinder_ref. The {area} m^2 element area is a placeholder "
            "(planning estimate, published). Analytic dipole areas are not substituted."
        ),
        "Halo link": "Halo rates, the lowest capture duty, the L0 reverse broadcast, and the dump-length clock drift.",
        "Emissions": "Adopted allowed temperatures and far-field attenuation ranges. The feedthrough row is unmet attenuation after the largest published 10 MHz insertion loss, not spare margin.",
        "Dipole": (
            f"E1 analytic comparison at the published eps_r = {eps} case. "
            f"The placeholder rms stays on the DEC-005 {area} m^2 area (planning estimate, published)."
        ),
        "Package 1": (
            "Thin-wire full-wave dipole on the baseline regolith "
            "(eps_r = 3, tan d = 0.005/3, h = 0.05 m, planning estimate). "
            f"The DEC-005 {area} m^2 placeholder is not replaced. "
            "Input impedance near the antiresonance is not mesh-converged. "
            "Sky-side area and P32 rms move only modestly from N = 25 to N = 35 (calculated). "
            "The two-layer rms range is the minimum and maximum of the 3, 5, and 10 m depths "
            "(planning estimates) at bedrock eps_r = 7.5. The 10 m case lies inside that range (calculated). "
            "A physical measurement check of the full-wave or layered-medium sky-side effective area "
            "A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required "
            "before reopening DEC-008 or replacing the 30 m^2 placeholder. "
            "The numerical tolerance remains undefined."
        ),
        "Beamformer": "Core redundancy, grating onset, beams at the halo timing frequency, noiseless placement phase RMS, clock coherence limit, and correlator multiply-add rate. Placement sigmas are planning estimates.",
        "Delivery": (
            f"One P32 cluster. The {night_h} h night is the sizing duration and the deployment-time comparison window. "
            "It is not a measured traverse."
        ),
        "Relay orbit": _relay_introduction(),
        "Scaling": (
            "Linear replication of one cluster for delivered mass, landing count, and element headcount. "
            "Inter-cluster sensitivity and the compact-core correlator rate are in the Inter-cluster scaling section (calculated). "
            "Inter-cluster calibration remains unmodeled."
        ),
        "Inter-cluster scaling": _intercluster_introduction(),
    }
    for section in seen:
        body = [
            (
                row.quantity_id,
                row.item,
                row.quantity,
                row.value,
                row.unit,
                row.result_class,
                row.source_module,
                row.source_decision,
            )
            for row in quantities
            if row.section == section
        ]
        sections.append(f"## {section}\n\n{introductions[section]}\n\n{_markdown_table(headers, body)}")
    check_headers = ("Check", "Left source", "Left value", "Right source", "Right value", "Status")
    check_body = [
        (item.name, item.left_source, item.left_value, item.right_source, item.right_value, "pass" if item.passed else "fail")
        for item in checks
    ]
    sections.append(
        "## Consistency checks\n\n"
        "Each check reads two module entry points. A failed check prevents this file from being written.\n\n"
        + _markdown_table(check_headers, check_body)
    )
    night_h = pathfinder_ref.format_fixed(night_power_sizing.NIGHT_HOURS_EQUATORIAL, 0)
    preamble = [
        "# Phase-1 summary v1",
        "",
        "Deterministic ledger from `python3 -m sim.phase1_summary`. "
        "Values come from the simulation modules. They are not copied from committed result files. "
        "Classes are measured, calculated, planning estimate, or published. "
        "A row may list more than one class when both apply.",
        "",
        f"The {night_h} h figure is the published equatorial lunar-night duration used for storage sizing. "
        "DEC-010 also uses that length as the deployment-time comparison window.",
        "",
    ]
    return "\n".join(preamble) + "\n" + "\n".join(section + "\n" for section in sections)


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


def write_results(output_dir: str | Path) -> tuple[Path, Path]:
    """Run checks, then write the CSV and Markdown ledger. Nothing is written if a check fails."""
    directory = prepare_output_dir(output_dir)
    checks = run_consistency_checks()
    quantities = build_quantities()
    csv_text = render_csv(quantities, checks)
    md_text = render_markdown(quantities, checks)
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(csv_text, encoding="utf-8", newline="\n")
    md_path.write_text(md_text, encoding="utf-8", newline="\n")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.phase1_summary",
        description="Write the Phase-1 synthesis ledger from the simulation modules.",
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for phase1_summary_v1.csv and phase1_summary_v1.md. Default: results.",
    )
    return parser


def _print_failure(exc: Phase1ConsistencyError) -> None:
    lines = ["error: cross-module consistency checks failed"]
    for item in exc.checks:
        if not item.passed:
            lines.append(
                f"{item.name}: {item.left_source}={item.left_value} != {item.right_source}={item.right_value}"
            )
    print("\n".join(lines), file=sys.stderr)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 1
    try:
        csv_path, md_path = write_results(args.output_dir)
    except Phase1ConsistencyError as exc:
        _print_failure(exc)
        return 1
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
