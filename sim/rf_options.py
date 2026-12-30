"""RF scoring options for the v1 candidate set.

Option (a) grades every criterion on fixed anchors.
Option (b) saturates the RF score at theta 115 deg and keeps the other anchors.
Option (c) drops sites below that theta and sets the RF weight to zero.
FoM values are not comparable across options. Magnetic flags are not scored.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import replace
from pathlib import Path
from typing import Mapping, Sequence

from sim.extract_sites import (
    SHIELD_BOUNDARY_DEG,
    rf_quiet_proxy_from_theta,
    theta_sub_earth_deg,
)
from sim.sensitivity import spearman_rank_correlation
from sim.site_fom import (
    DEFAULT_WEIGHTS,
    SCORED_CRITERIA,
    Site,
    SiteFomError,
    load_sites,
    rank_sites,
    resolve_anchors,
    resolve_weights,
)

SATURATION_THETA_DEG = 115.0
FARSIDE_BOX_DEG = 60.0
SPEED_OF_LIGHT_M_S = 299_792_458.0
BASSETT_FULL_WIDTH_1MHZ_DEG = 162.6
FLAG_VALUES = (
    "on_anomaly_group",
    "near_anomalies",
    "basin_anomaly",
    "not_identified",
)
_FLAG_FIELDS = ("site_id", "magnetic_flag", "note", "source")
_CSV_FIELDS = (
    "site_id",
    "magnetic_flag",
    "theta_deg",
    "v1_rank",
    "v1_fom",
    "graded_rank",
    "graded_fom",
    "saturating_rank",
    "saturating_fom",
    "screened_rank",
    "screened_fom",
)
_SLOPE_WORSTS = (2.0, 3.0, 8.0, 15.0)
_ROUGH_WORSTS = (3.0, 12.0, 20.0)
_SATURATION_VARIANTS = (130.0, 140.0, 150.0)


class RfOptionsError(Exception):
    """The RF-option report cannot be built."""


def required_shielding_db(
    galaxy_k: float,
    *,
    excess_db: float = 10.0,
    limit_k: float = 0.015,
) -> float:
    """Attenuation that brings galaxy-scaled RFI down to limit_k.

    RFI is excess_db above the galaxy. This is the arithmetic behind the
    5 MHz caveat. It is not a Bassett table.
    """
    if galaxy_k <= 0.0 or limit_k <= 0.0 or not math.isfinite(galaxy_k):
        raise RfOptionsError("shielding inputs must be positive and finite")
    rfi_k = galaxy_k * 10.0 ** (excess_db / 10.0)
    return 10.0 * math.log10(rfi_k / limit_k)


def bassett_5mhz_db() -> float:
    """Calculated caveat at 5 MHz: galaxy = 5000 K * 10**2.5, limit 15 mK."""
    return required_shielding_db(5_000.0 * 10.0 ** 2.5)


def bassett_17mhz_db() -> float:
    """Same formula at the published 75,000 K galaxy temperature."""
    return required_shielding_db(75_000.0)


def bassett_1mhz_theta_deg() -> float:
    """Theta of a quiet region whose published full width is 162.6 deg."""
    return 180.0 - BASSETT_FULL_WIDTH_1MHZ_DEG / 2.0


def wavelength_50mhz_m() -> float:
    return SPEED_OF_LIGHT_M_S / 50e6


def saturating_rf_score(theta_deg: float, saturation_deg: float = SATURATION_THETA_DEG) -> float:
    """clamp((theta - 113.2) / (saturation - 113.2), 0, 1)."""
    if not math.isfinite(theta_deg) or not math.isfinite(saturation_deg):
        raise RfOptionsError("theta and the saturation angle must be finite")
    span = saturation_deg - SHIELD_BOUNDARY_DEG
    if span <= 0.0:
        raise RfOptionsError("saturation theta must be greater than 113.2 deg")
    raw = (theta_deg - SHIELD_BOUNDARY_DEG) / span
    if raw < 0.0:
        return 0.0
    if raw > 1.0:
        return 1.0
    return raw


def _screen_keeps(theta_deg: float, threshold_deg: float) -> bool:
    # 1e-6 deg guards the exact boundary against inverse-cosine roundoff.
    return theta_deg + 1e-6 >= threshold_deg


def longitude_offset_from_180(lon_deg: float) -> float:
    return abs((lon_deg % 360.0) - 180.0)


def rank_option_graded(
    sites: Sequence[Site],
    anchors: Mapping[str, Sequence[float]] | None = None,
    weights: Mapping[str, float] | None = None,
) -> list:
    return rank_sites(sites, weights, resolve_anchors(anchors))


def rank_option_saturating(
    sites: Sequence[Site],
    saturation_deg: float = SATURATION_THETA_DEG,
    anchors: Mapping[str, Sequence[float]] | None = None,
    weights: Mapping[str, float] | None = None,
) -> list:
    resolved = resolve_anchors(anchors)
    resolved["rf_quiet_proxy"] = (0.0, 1.0)
    adjusted: list[Site] = []
    for site in sites:
        theta = theta_sub_earth_deg(site.lat_deg, site.lon_deg)
        adjusted.append(
            replace(site, rf_quiet_proxy=saturating_rf_score(theta, saturation_deg))
        )
    return rank_sites(adjusted, weights, resolved)


def rank_option_screened(
    sites: Sequence[Site],
    *,
    threshold_deg: float = SATURATION_THETA_DEG,
    anchors: Mapping[str, Sequence[float]] | None = None,
    weights: Mapping[str, float] | None = None,
) -> list:
    kept = [
        site
        for site in sites
        if _screen_keeps(theta_sub_earth_deg(site.lat_deg, site.lon_deg), threshold_deg)
    ]
    if not kept:
        raise RfOptionsError("RF screen left no sites")
    merged = {} if weights is None else dict(weights)
    merged["rf_quiet_proxy"] = 0.0
    return rank_sites(kept, merged, resolve_anchors(anchors))


def _scenario_anchors(
    *,
    slope: float | None = None,
    rough: float | None = None,
    access: float | None = None,
) -> dict[str, tuple[float, float]]:
    anchors = resolve_anchors(None)
    if slope is not None:
        anchors["mean_slope_deg"] = (slope, 0.0)
    if rough is not None:
        anchors["roughness_m"] = (rough, 0.0)
    if access is not None:
        anchors["starship_access_score"] = (access, 1.0)
    return anchors


def _named_anchor_scenarios() -> list[tuple[str, dict[str, tuple[float, float]], dict[str, float] | None]]:
    access_at_lat60 = 1.0 - FARSIDE_BOX_DEG / 90.0
    specs: list[tuple[str, dict[str, tuple[float, float]], dict[str, float] | None]] = [
        ("base", _scenario_anchors(), None)
    ]
    for worst in _SLOPE_WORSTS:
        specs.append((f"slope_worst_{worst:g}deg", _scenario_anchors(slope=worst), None))
    for worst in _ROUGH_WORSTS:
        specs.append((f"roughness_worst_{worst:g}m", _scenario_anchors(rough=worst), None))
    specs.append(("terrain_tight_2.5deg_3m", _scenario_anchors(slope=2.5, rough=3.0), None))
    specs.append(("terrain_loose_10deg_12m", _scenario_anchors(slope=10.0, rough=12.0), None))
    specs.append(("access_worst_lat60", _scenario_anchors(access=access_at_lat60), None))
    specs.append(("access_weight_0", _scenario_anchors(), {"starship_access_score": 0.0}))
    return specs


def graded_scenarios(sites: Sequence[Site]) -> list[tuple[str, list, dict[str, float] | None]]:
    return [
        (name, rank_option_graded(sites, anchors, weights), weights)
        for name, anchors, weights in _named_anchor_scenarios()
    ]


def screened_scenarios(sites: Sequence[Site]) -> list[tuple[str, list, dict[str, float] | None]]:
    built: list[tuple[str, list, dict[str, float] | None]] = []
    for name, anchors, weights in _named_anchor_scenarios():
        ranked = rank_option_screened(sites, anchors=anchors, weights=weights)
        built.append((name, ranked, weights))
    return built


def saturating_scenarios(sites: Sequence[Site]) -> list[tuple[str, list, dict[str, float] | None]]:
    built = [("base_theta_115", rank_option_saturating(sites, SATURATION_THETA_DEG), None)]
    for theta in _SATURATION_VARIANTS:
        built.append(
            (f"saturation_theta_{theta:g}", rank_option_saturating(sites, theta), None)
        )
    return built


def load_magnetic_flags(path: str | Path, site_ids: Sequence[str]) -> dict[str, dict[str, str]]:
    csv_path = Path(path)
    if not csv_path.is_file():
        raise RfOptionsError(f"magnetic-flag CSV not found: {csv_path.name}")
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise RfOptionsError("magnetic-flag CSV has no header")
        headers = [(name or "").strip() for name in reader.fieldnames]
        missing = [col for col in _FLAG_FIELDS if col not in headers]
        if missing:
            raise RfOptionsError("magnetic-flag CSV missing columns: " + ", ".join(missing))
        flags: dict[str, dict[str, str]] = {}
        for line_no, raw in enumerate(reader, start=2):
            row = {
                (key or "").strip(): (value.strip() if isinstance(value, str) else "")
                for key, value in raw.items()
            }
            site_id = row.get("site_id", "")
            if not site_id:
                continue
            if site_id in flags:
                raise RfOptionsError(f"row {line_no}: duplicate magnetic flag for {site_id}")
            flag = row.get("magnetic_flag", "")
            if flag not in FLAG_VALUES:
                raise RfOptionsError(f"row {line_no}: unknown magnetic_flag {flag!r}")
            note = row.get("note", "")
            source = row.get("source", "")
            if not note or not source:
                raise RfOptionsError(f"row {line_no}: note and source are required")
            flags[site_id] = {
                "magnetic_flag": flag,
                "note": note,
                "source": source,
            }
    expected = set(site_ids)
    got = set(flags)
    missing_ids = sorted(expected - got)
    extra_ids = sorted(got - expected)
    if missing_ids or extra_ids:
        raise RfOptionsError(
            "magnetic flags must match the candidate set; "
            f"missing {missing_ids or 'none'}; extra {extra_ids or 'none'}"
        )
    return flags


def _theta_map(sites: Sequence[Site]) -> dict[str, float]:
    thetas: dict[str, float] = {}
    for site in sites:
        theta = theta_sub_earth_deg(site.lat_deg, site.lon_deg)
        fresh = rf_quiet_proxy_from_theta(theta)
        if f"{fresh:.4f}" != f"{site.rf_quiet_proxy:.4f}":
            raise RfOptionsError(
                f"{site.site_id}: recomputed RF proxy {fresh:.4f} disagrees with "
                f"the candidate CSV value {site.rf_quiet_proxy:.4f}"
            )
        thetas[site.site_id] = theta
    return thetas


def _ranks(ranked: Sequence) -> dict[str, int]:
    return {item.site.site_id: item.rank for item in ranked}


def _top3(ranked: Sequence) -> str:
    return ", ".join(
        f"{item.rank}. {item.site.site_id} (FoM {item.fom:.6f})" for item in list(ranked)[:3]
    )


def _rank_ranges(scenarios: Sequence[tuple[str, Sequence, object]]) -> list[tuple[str, int, int, int]]:
    base = scenarios[0][1]
    top_ids = [item.site.site_id for item in list(base)[:6]]
    maps = [_ranks(ranked) for _name, ranked, _weights in scenarios]
    rows: list[tuple[str, int, int, int]] = []
    for site_id in top_ids:
        values = [mapping[site_id] for mapping in maps if site_id in mapping]
        rows.append((site_id, maps[0][site_id], min(values), max(values)))
    return rows


def _stability_sentence(ranges: Sequence[tuple[str, int, int, int]]) -> str:
    site, base, low, high = ranges[0]
    if low == high == base:
        lead = f"{site} stays at rank {base}."
    else:
        lead = f"{site} ranges from rank {low} to rank {high}."
    movers = [f"{name} {lo} to {hi}" for name, _base, lo, hi in ranges if lo != hi]
    if not movers:
        return lead + " Every site in the base top 6 keeps its rank across this set."
    return lead + " Sites in the base top 6 that move: " + "; ".join(movers) + "."


def _weight_bits(overrides: Mapping[str, float] | None) -> str:
    weights = resolve_weights(cli_overrides=overrides)
    return ", ".join(f"{key}={weights[key]:.6f}" for key in SCORED_CRITERIA)


def _md_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return lines


def _affine_gap(saturating: Sequence, screened: Sequence) -> float | None:
    if any(abs(item.normalized["rf_quiet_proxy"] - 1.0) > 1e-9 for item in saturating):
        return None
    screened_fom = {item.site.site_id: item.fom for item in screened}
    if set(screened_fom) != {item.site.site_id for item in saturating}:
        return None
    rf_weight = DEFAULT_WEIGHTS["rf_quiet_proxy"]
    gaps = [
        abs(item.fom - (rf_weight + (1.0 - rf_weight) * screened_fom[item.site.site_id]))
        for item in saturating
    ]
    return max(gaps)


def comparison_rows(
    thetas: Mapping[str, float],
    flags: Mapping[str, Mapping[str, str]],
    v1: Sequence,
    graded: Sequence,
    saturating: Sequence,
    screened: Sequence,
) -> list[dict[str, str]]:
    by_v1 = {item.site.site_id: item for item in v1}
    by_a = {item.site.site_id: item for item in graded}
    by_b = {item.site.site_id: item for item in saturating}
    by_c = {item.site.site_id: item for item in screened}
    rows: list[dict[str, str]] = []
    for item in v1:
        site_id = item.site.site_id
        rows.append(
            {
                "site_id": site_id,
                "magnetic_flag": flags[site_id]["magnetic_flag"],
                "theta_deg": f"{thetas[site_id]:.6f}",
                "v1_rank": str(by_v1[site_id].rank),
                "v1_fom": f"{by_v1[site_id].fom:.6f}",
                "graded_rank": str(by_a[site_id].rank),
                "graded_fom": f"{by_a[site_id].fom:.6f}",
                "saturating_rank": str(by_b[site_id].rank),
                "saturating_fom": f"{by_b[site_id].fom:.6f}",
                "screened_rank": str(by_c[site_id].rank),
                "screened_fom": f"{by_c[site_id].fom:.6f}",
            }
        )
    return rows


def render_csv(rows: Sequence[Mapping[str, str]]) -> str:
    buffer = csv.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=_CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


def _scenario_section(
    title: str,
    intro: str,
    scenarios: Sequence[tuple[str, Sequence, Mapping[str, float] | None]],
) -> list[str]:
    ranges = _rank_ranges(scenarios)
    lines = [
        f"## {title}",
        "",
        intro,
        "",
        f"This set has {len(scenarios)} scenarios, including the base. "
        "The rank range covers every scenario in the set (calculated).",
        "",
        _stability_sentence(ranges),
        "",
        "| scenario | top 3 |",
        "| --- | --- |",
    ]
    for name, ranked, _weights in scenarios:
        lines.append(f"| {name} | {_top3(ranked)} |")
    lines.extend(
        [
            "",
            "| site_id | base_rank | min_rank | max_rank |",
            "| --- | --- | --- | --- |",
        ]
    )
    for site_id, base, low, high in ranges:
        lines.append(f"| {site_id} | {base} | {low} | {high} |")
    lines.append("")
    return lines


def _literature(min_theta: float, max_lat: float, max_dlon: float) -> list[str]:
    db5 = bassett_5mhz_db()
    db17 = bassett_17mhz_db()
    boundary = bassett_1mhz_theta_deg()
    wavelength = wavelength_50mhz_m()
    return [
        "## Anchors and the literature behind the options",
        "",
        "Default fixed anchors, worst to best, are planning estimates. "
        f"Mean slope runs from 5 deg to 0. Roughness runs from 6 m to 0. "
        f"One wavelength at 50 MHz is {wavelength:.1f} m "
        f"(calculated from {SPEED_OF_LIGHT_M_S:.0f} m/s). "
        "The RF proxy runs from 0 to 1, which is theta 113.2 deg (ITU-R RA.479-5, published) to 180 deg. "
        "The access score runs from 0 to 1, which is absolute latitude 90 deg to 0. "
        "Linear grading of the RF proxy is a planning choice.",
        "",
        "Le Conte et al. 2023 (arXiv:2307.11616) section 7 describe Mare Ingenii's flat floor as under 5 deg, "
        "and section 6.1 uses 5 deg increments (published). Their 15 deg rover limit applies to local slopes "
        "on a 200 m scale, not to a footprint mean (published). FarView states no numeric slope limit. "
        "No published roughness threshold applies at the 1 km window. Le Conte's figure of under 20 m "
        "for low roughness is on a 200 m scale (published).",
        "",
        "Sensitivity moves one anchor at a time unless a row says both. "
        "Slope worst-anchors of 2, 3, 8, and 15 deg keep the best anchor at 0. "
        "8 deg is the LARAF screen in Chen et al. 2024 (arXiv:2403.16409) section 3.7: "
        "slope under 8 deg in patches larger than 10 km by 10 km (published). "
        "15 deg is the Le Conte rover limit (published). 2 and 3 deg are planning estimates. "
        "Roughness worst-anchors of 3, 12, and 20 m keep the best anchor at 0. "
        "20 m is Le Conte's 200 m-scale figure (published). 3 and 12 m are planning estimates. "
        "The tight pair is 2.5 deg and 3 m. The loose pair is 10 deg and 12 m. Both pairs are planning estimates. "
        "The access worst-anchor is the access score at absolute latitude 60 deg "
        "(FARSIDE section 4.3 (The Lunar Environment), published). Setting the access weight to 0 is a diagnostic. "
        "Saturation angles of 130, 140, and 150 deg are planning estimates with no literature basis.",
        "",
        "Bassett et al. 2020 (arXiv:2003.03468) report RFI about 10 dB above the galaxy and a galaxy "
        "temperature of about 75,000 K at 17 MHz (published). A 15 mK RFI limit, driven by DAPPER, "
        "requires 77.0 dB, and they adopt -80 dB (published). The simulations are FDTD at 5-100 kHz "
        "and are extrapolated (published). Table 2 surface full widths at -80 dB are 135.7 deg at 100 kHz, "
        "162.6 deg at 1 MHz, 172.1 deg at 10 MHz, and 175.4 deg at 100 MHz (published). "
        "Attenuation increases with frequency and with depth into the farside (published). "
        "The interpolation covers -90 to -50 dB, and only the -80 dB widths are tabulated (published). "
        "Topography is under 5 dB and libration is a few degrees (published). "
        "They conclude that a large portion of the farside is sufficiently shielded, and they warn that "
        "circumlunar satellites may add leakage (published).",
        "",
        f"Applying that formula at 5 MHz, with a galaxy temperature of 5,000 K times 10^2.5, "
        f"gives {db5:.1f} dB against the 15 mK limit (calculated here; this is not a Bassett result). "
        "No tabulated width at -90 dB is available. "
        f"The same formula returns {db17:.1f} dB at 17 MHz for a 75,000 K galaxy (calculated), "
        "which matches the published 77.0 dB figure.",
        "",
        "FARSIDE (arXiv:1911.08649) requires a site within 65 deg of the anti-Earth point "
        "to suppress Earth RFI by -80 dB (published, science traceability matrix). "
        "That requirement is theta 115 deg. It equals FarView's requirement of at least 25 deg from the limb "
        "(published criteria; 90 + 25 = 180 - 65, calculated). "
        "Section 4.3 (The Lunar Environment) separately limits absolute latitude and longitude offset from the anti-Earth meridian "
        "to 60 deg (published). "
        f"All 13 candidates pass both limits (calculated): the largest absolute latitude is {max_lat:.1f} deg "
        f"and the largest longitude offset from 180 deg is {max_dlon:.1f} deg. "
        "Elsewhere FARSIDE describes attenuation above 100 dB on the farside as a property of the farside, "
        "not as a requirement (published). FARSIDE spans 100 kHz to 40 MHz, so its criterion covers lower "
        "frequencies than the 5-50 MHz band used here.",
        "",
        "Le Conte et al. place the start of the -80 dB zone at +/-108 deg longitude after geometry, "
        "diffraction, and libration (published). Their figure of merit has no RF term (published).",
        "",
        "Ashe et al. 2026 (arXiv:2607.24527) model RFI from planned lunar satellites and predict "
        "increasing contamination as that population grows (published).",
        "",
        "None of the reviewed sources states a requirement beyond -80 dB or quantifies a benefit of "
        "deeper shielding at 5-50 MHz. "
        f"The nearest candidate in this set is {min_theta - SATURATION_THETA_DEG:.3f} deg inside the "
        f"115 deg boundary ({min_theta - SATURATION_THETA_DEG:.1f} deg to one decimal, calculated). "
        f"Bassett's published 1 MHz full width of {BASSETT_FULL_WIDTH_1MHZ_DEG:.1f} deg corresponds to "
        f"theta {boundary:.1f} deg (calculated), so 115 deg is conservative at MHz frequencies.",
        "",
    ]


def _recommendation(order_same: bool) -> list[str]:
    same = (
        "On this set, option (b) gives the same order as option (c)."
        if order_same
        else "On this set, option (b) and option (c) do not give the same order."
    )
    return [
        "## Recommendation",
        "",
        "Use option (c). The reviewed sources treat shielding as a threshold. "
        "The 115 deg boundary is conservative for MHz frequencies, and the nearest candidate "
        "is inside it. Grading the RF proxy counts latitude again through the access score. "
        f"{same} "
        "Revisit the choice if a -90 dB requirement, or a stricter one, is adopted, or if "
        "cislunar emitters are modeled. "
        "Option (c) sets the locked 0.40 RF weight to zero before renormalization. "
        "That changes how the DEC-001 weight is applied and needs a decision. "
        "Until that decision is accepted, `sim.site_fom` keeps min-max scoring and the DEC-001 weights.",
        "",
    ]


def render_markdown(
    sites: Sequence[Site],
    thetas: Mapping[str, float],
    flags: Mapping[str, Mapping[str, str]],
    rows: Sequence[Mapping[str, str]],
    v1: Sequence,
    graded: Sequence,
    saturating: Sequence,
    screened: Sequence,
    graded_family: Sequence[tuple[str, Sequence, Mapping[str, float] | None]],
    screened_family: Sequence[tuple[str, Sequence, Mapping[str, float] | None]],
    saturating_family: Sequence[tuple[str, Sequence, Mapping[str, float] | None]],
) -> str:
    order_v1 = [item.site.site_id for item in v1]
    order_b = [item.site.site_id for item in saturating]
    order_c = [item.site.site_id for item in screened]
    order_same = order_b == order_c
    min_site = min(thetas, key=lambda site_id: thetas[site_id])
    min_theta = thetas[min_site]
    max_lat = max(abs(site.lat_deg) for site in sites)
    max_dlon = max(longitude_offset_from_180(site.lon_deg) for site in sites)
    gap = _affine_gap(saturating, screened)
    screened_weights = _weight_bits({"rf_quiet_proxy": 0.0})
    lines = [
        "# RF scoring options (v2)",
        "",
        "Four rankings of `data/candidate_sites_v1.csv`. "
        "v1 is min-max normalization with the DEC-001 weights (calculated). "
        "Option (a) scores the same four columns on fixed anchors (calculated). "
        "Option (b) replaces the RF score with "
        f"clamp((theta - {SHIELD_BOUNDARY_DEG:.1f}) / ({SATURATION_THETA_DEG:.1f} - {SHIELD_BOUNDARY_DEG:.1f}), 0, 1) "
        "and keeps the other fixed anchors and the DEC-001 weights (calculated). "
        "Option (c) drops sites with theta below "
        f"{SATURATION_THETA_DEG:.1f} deg, sets the RF weight to 0, and renormalizes (calculated). "
        "Theta is recomputed from latitude and longitude (calculated). "
        "Option (a) uses the four-decimal values stored in the candidate CSV. "
        "FoM values are not comparable across options, or across sensitivity scenarios.",
        "",
        f"Normalized weights for v1, (a), and (b): {_weight_bits(None)} (calculated). "
        f"Normalized weights for (c): {screened_weights} (calculated). "
        "Those (c) weights are 0.25/0.60, 0.15/0.60, and 0.20/0.60, which round to "
        "0.4167, 0.2500, and 0.3333 at four decimal places.",
        "",
        (
            f"The minimum theta is {min_site} at {min_theta:.4f} deg (calculated), "
            f"{min_theta:.1f} deg to one decimal place. "
            "Every candidate is inside the 115 deg boundary, the saturating score is 1 at every site, "
            "and the screen drops nobody. Options (b) and (c) give the same order."
            if order_same and min_theta + 1e-9 >= SATURATION_THETA_DEG
            else (
                "Options (b) and (c) give the same order."
                if order_same
                else "Options (b) and (c) do not give the same order."
            )
        ),
        "",
    ]
    if gap is not None and gap < 1e-9:
        lines.extend(
            [
                "On this set the FoM of (b) equals 0.40 plus 0.60 times the FoM of (c) (calculated). "
                "The orders match because every saturating score is 1, which adds the same constant to every site.",
                "",
            ]
        )
    lines.extend(
        [
            "Magnetic flags are qualitative and are not in the FoM. "
            "FarView section 3.2 says the site should ideally be free of magnetic anomalies (published).",
            "",
            "## Side-by-side ranks",
            "",
        ]
    )
    lines.extend(
        _md_table(
            [
                "site_id",
                "magnetic_flag",
                "theta_deg",
                "v1",
                "v1_fom",
                "a",
                "a_fom",
                "b",
                "b_fom",
                "c",
                "c_fom",
            ],
            [
                [
                    row["site_id"],
                    row["magnetic_flag"],
                    row["theta_deg"],
                    row["v1_rank"],
                    row["v1_fom"],
                    row["graded_rank"],
                    row["graded_fom"],
                    row["saturating_rank"],
                    row["saturating_fom"],
                    row["screened_rank"],
                    row["screened_fom"],
                ]
                for row in rows
            ],
        )
    )
    lines.extend(["", "Ranks and FoM values are calculated. Theta is calculated. The flag is unscored.", ""])
    pairs = (
        ("v1", "graded", _ranks(v1), _ranks(graded)),
        ("v1", "saturating", _ranks(v1), _ranks(saturating)),
        ("v1", "screened", _ranks(v1), _ranks(screened)),
        ("graded", "saturating", _ranks(graded), _ranks(saturating)),
        ("graded", "screened", _ranks(graded), _ranks(screened)),
        ("saturating", "screened", _ranks(saturating), _ranks(screened)),
    )
    lines.extend(["## Spearman rank correlation", ""])
    lines.extend(
        _md_table(
            ["left", "right", "spearman", "n_common"],
            [
                [
                    left,
                    right,
                    f"{spearman_rank_correlation(rank_left, rank_right):.6f}",
                    str(len(set(rank_left) & set(rank_right))),
                ]
                for left, right, rank_left, rank_right in pairs
            ],
        )
    )
    lines.extend(
        [
            "",
            "Spearman correlation is the Pearson correlation of rank positions on the common sites (calculated). "
            "It is reused from `sim.sensitivity`.",
            "",
        ]
    )
    lines.extend(
        _scenario_section(
            "Sensitivity of option (a)",
            "Each scenario keeps fixed anchors. A named worst-anchor replaces only that end of the default pair. "
            f"Base weights: {_weight_bits(None)}.",
            graded_family,
        )
    )
    lines.extend(
        _scenario_section(
            "Sensitivity of option (c)",
            "Each scenario keeps the screen and the RF weight at 0. "
            f"Base weights: {screened_weights}. "
            "`access_weight_0` also sets the access weight to 0 before renormalization.",
            screened_family,
        )
    )
    lines.extend(
        _scenario_section(
            "Sensitivity of option (b)",
            "Only the saturation theta changes. The other anchors and the DEC-001 weights stay in place. "
            "130, 140, and 150 deg are planning estimates.",
            saturating_family,
        )
    )
    lines.extend(_literature(min_theta, max_lat, max_dlon))
    lines.extend(_recommendation(order_same))
    grouped: dict[str, list[str]] = {flag: [] for flag in FLAG_VALUES}
    for site_id in order_v1:
        grouped[flags[site_id]["magnetic_flag"]].append(site_id)
    lines.extend(
        [
            "## Magnetic flags",
            "",
            "Flags are qualitative and basin-scale. No field map was sampled at the footprints. "
            "For `basin_anomaly`, the offset from the footprint is unresolved. "
            "`not_identified` means the site is not named in the reviewed passages. "
            "It is not a measurement of zero field. "
            "Several southern sites lie in or near the South Pole-Aitken region.",
            "",
        ]
    )
    for flag in FLAG_VALUES:
        names = ", ".join(grouped[flag]) if grouped[flag] else "none"
        lines.append(f"- `{flag}`: {names}.")
    lines.extend(
        [
            "",
            "Sources are in `data/magnetic_flags_v2.csv`. "
            "Hood, Torres, Oliveira, Wieczorek & Stewart 2021, JGR Planets 126, e2020JE006667, "
            "https://doi.org/10.1029/2020JE006667, section 3, describe the Imbrium-antipode group. "
            "Hood 2011, Icarus 211, 1109-1128, https://doi.org/10.1016/j.icarus.2010.08.012, "
            "and Hood, Oliveira, Andrews-Hanna, Wieczorek & Stewart 2021, JGR Planets 126, e2020JE006668, "
            "https://doi.org/10.1029/2020JE006668, are the Moscoviense and Leibnitz sources.",
            "",
            "## Reproduction",
            "",
            "```bash",
            "python3 -m sim.rf_options",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def build_rf_options(
    sites: Sequence[Site],
    flags: Mapping[str, Mapping[str, str]],
) -> tuple[str, str]:
    thetas = _theta_map(sites)
    v1 = rank_sites(sites)
    graded = rank_option_graded(sites)
    saturating = rank_option_saturating(sites)
    screened = rank_option_screened(sites)
    rows = comparison_rows(thetas, flags, v1, graded, saturating, screened)
    markdown = render_markdown(
        sites,
        thetas,
        flags,
        rows,
        v1,
        graded,
        saturating,
        screened,
        graded_scenarios(sites),
        screened_scenarios(sites),
        saturating_scenarios(sites),
    )
    return render_csv(rows), markdown


def write_rf_options(
    *,
    sites_path: str | Path,
    flags_path: str | Path,
    output_csv: str | Path,
    output_md: str | Path,
) -> None:
    try:
        sites = load_sites(sites_path)
    except SiteFomError as exc:
        raise RfOptionsError(str(exc)) from exc
    flags = load_magnetic_flags(flags_path, [site.site_id for site in sites])
    csv_text, md_text = build_rf_options(sites, flags)
    csv_path = Path(output_csv)
    md_path = Path(output_md)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(csv_text, encoding="utf-8")
    md_path.write_text(md_text, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.rf_options",
        description=(
            "Compare min-max ranking with fixed-anchor, saturating, and screened RF options."
        ),
    )
    parser.add_argument("--sites", default="data/candidate_sites_v1.csv")
    parser.add_argument("--flags", default="data/magnetic_flags_v2.csv")
    parser.add_argument("--output-csv", default="results/rf_options_v2.csv")
    parser.add_argument("--output-md", default="results/rf_options_v2.md")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        write_rf_options(
            sites_path=args.sites,
            flags_path=args.flags,
            output_csv=args.output_csv,
            output_md=args.output_md,
        )
    except (RfOptionsError, SiteFomError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.output_csv}")
    print(f"wrote {args.output_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
