"""Weight and footprint sensitivity of the candidate-site ranking.

Each scenario is scored with sim.site_fom. FoM values are min-max normalized
inside that scenario, so they are not comparable across scenarios. Ranks are.
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
from dataclasses import replace
from pathlib import Path
from typing import Mapping, Sequence

from sim.extract_sites import ExtractError, pearson_correlation
from sim.site_fom import (
    DEFAULT_WEIGHTS,
    SCORED_CRITERIA,
    Site,
    SiteFomError,
    load_sites,
    rank_sites,
    resolve_weights,
)

SCENARIO_NAMES: tuple[str, ...] = (
    "baseline",
    "rf_quiet_proxy_plus_0.10",
    "rf_quiet_proxy_minus_0.10",
    "mean_slope_deg_plus_0.10",
    "mean_slope_deg_minus_0.10",
    "roughness_m_plus_0.10",
    "roughness_m_minus_0.10",
    "starship_access_score_plus_0.10",
    "starship_access_score_minus_0.10",
    "equal_weights",
    "rf_quiet_proxy_zero",
    "mean_slope_deg_zero",
    "roughness_m_zero",
    "starship_access_score_zero",
    "inverted_access",
    "first_tier_only",
    "footprint_radius_5km",
    "footprint_radius_10km",
    "exclude_terrain_outlier",
)

# Post hoc diagnostic. The site is dropped only in that scenario.
OUTLIER_SITE_ID = "UNNAMED_SMALL_CRATER"

FULL_SET_RADII = (5.0, 10.0)


class SensitivityError(Exception):
    """The sensitivity table cannot be built from the inputs in hand."""


def spearman_rank_correlation(
    rank_a: Mapping[str, int],
    rank_b: Mapping[str, int],
) -> float:
    """Pearson correlation of rank positions over the common site ids.

    Positions are recomputed on the intersection, so a shared order scores 1
    even when the two lists have different lengths.
    """
    common = sorted(set(rank_a) & set(rank_b))
    if len(common) < 2:
        raise SensitivityError("Spearman correlation needs at least two common sites")

    def positions(ranks: Mapping[str, int]) -> dict[str, int]:
        ordered = sorted(common, key=lambda site: (ranks[site], site))
        return {site: index for index, site in enumerate(ordered, start=1)}

    left = positions(rank_a)
    right = positions(rank_b)
    try:
        return pearson_correlation(
            [float(left[site]) for site in common],
            [float(right[site]) for site in common],
        )
    except ExtractError as exc:
        raise SensitivityError(str(exc)) from exc


def _fmt_stat(value: float) -> str:
    nearest = round(value)
    if math.isclose(value, nearest, rel_tol=0.0, abs_tol=1e-9):
        return str(int(nearest))
    return f"{value:.1f}"


def _load_tiers(path: Path) -> dict[str, int]:
    if not path.is_file():
        raise SensitivityError(f"candidate source CSV not found: {path.name}")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or "site_id" not in reader.fieldnames or "farview_tier" not in reader.fieldnames:
            raise SensitivityError("candidate source CSV is missing site_id or farview_tier")
        tiers: dict[str, int] = {}
        for line_no, row in enumerate(reader, start=2):
            site_id = (row.get("site_id") or "").strip()
            if not site_id:
                continue
            try:
                tier = int((row.get("farview_tier") or "").strip(), 10)
            except ValueError as exc:
                raise SensitivityError(f"row {line_no}: farview_tier is not an integer") from exc
            if site_id in tiers:
                raise SensitivityError(f"duplicate site_id in sources: {site_id}")
            tiers[site_id] = tier
    if not tiers:
        raise SensitivityError("candidate source CSV contains no data rows")
    return tiers


def _load_footprints(path: Path) -> dict[float, list[Site]]:
    if not path.is_file():
        raise SensitivityError(f"footprint CSV not found: {path.name}")
    required = (
        "radius_km",
        "site_id",
        "lat_deg",
        "lon_deg",
        "mean_slope_deg",
        "roughness_m",
        "rf_quiet_proxy",
        "starship_access_score",
    )
    grouped: dict[float, list[Site]] = {radius: [] for radius in FULL_SET_RADII}
    seen: dict[float, set[str]] = {radius: set() for radius in FULL_SET_RADII}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise SensitivityError("footprint CSV has no header row")
        headers = [(name or "").strip() for name in reader.fieldnames]
        missing = [col for col in required if col not in headers]
        if missing:
            raise SensitivityError("footprint CSV missing columns: " + ", ".join(missing))
        for line_no, raw in enumerate(reader, start=2):
            row = {key.strip(): (value.strip() if isinstance(value, str) else value) for key, value in raw.items() if key}
            try:
                radius = float(row["radius_km"])
            except (TypeError, ValueError) as exc:
                raise SensitivityError(f"row {line_no}: radius_km is not a number") from exc
            canonical = next((item for item in FULL_SET_RADII if math.isclose(item, radius, abs_tol=1e-9)), None)
            if canonical is None:
                raise SensitivityError(f"row {line_no}: unexpected radius_km {radius}")
            site_id = row["site_id"]
            if site_id in seen[canonical]:
                raise SensitivityError(f"duplicate {site_id} at radius {canonical:g} km")
            seen[canonical].add(site_id)
            try:
                site = Site(
                    site_id=site_id,
                    lat_deg=float(row["lat_deg"]),
                    lon_deg=float(row["lon_deg"]),
                    mean_slope_deg=float(row["mean_slope_deg"]),
                    roughness_m=float(row["roughness_m"]),
                    rf_quiet_proxy=float(row["rf_quiet_proxy"]),
                    starship_access_score=float(row["starship_access_score"]),
                )
            except ValueError as exc:
                raise SensitivityError(f"row {line_no}: metric is not a number") from exc
            grouped[canonical].append(site)
    return grouped


def _same_identity(left: Site, right: Site) -> bool:
    return (
        math.isclose(left.lat_deg, right.lat_deg, abs_tol=1e-6)
        and math.isclose(left.lon_deg, right.lon_deg, abs_tol=1e-6)
        and math.isclose(left.rf_quiet_proxy, right.rf_quiet_proxy, abs_tol=5e-5)
        and math.isclose(left.starship_access_score, right.starship_access_score, abs_tol=5e-5)
    )


def build_scenarios(
    sites: Sequence[Site],
    tier_by_id: Mapping[str, int],
    footprints: Mapping[float, Sequence[Site]],
) -> list[tuple[str, list[Site], dict[str, float] | None]]:
    """Return (name, sites, weight overrides) in report order.

    Weight overrides are applied to the DEC-001 defaults before renormalization.
    None means the defaults themselves.
    """
    missing_tier = [site.site_id for site in sites if site.site_id not in tier_by_id]
    if missing_tier:
        raise SensitivityError("no tier for: " + ", ".join(missing_tier))
    by_id = {site.site_id: site for site in sites}
    for radius, rows in footprints.items():
        if [site.site_id for site in rows] != [site.site_id for site in sites]:
            raise SensitivityError(
                f"footprint radius {radius:g} km site order does not match the candidate CSV"
            )
        for site in rows:
            if not _same_identity(site, by_id[site.site_id]):
                raise SensitivityError(
                    f"{site.site_id}: footprint radius {radius:g} km disagrees "
                    "with the candidate CSV on coordinates or proxies"
                )

    scenarios: list[tuple[str, list[Site], dict[str, float] | None]] = [
        ("baseline", list(sites), None)
    ]
    for key in SCORED_CRITERIA:
        scenarios.append(
            (f"{key}_plus_0.10", list(sites), {key: DEFAULT_WEIGHTS[key] + 0.10})
        )
        scenarios.append(
            (f"{key}_minus_0.10", list(sites), {key: DEFAULT_WEIGHTS[key] - 0.10})
        )
    scenarios.append(
        ("equal_weights", list(sites), {key: 0.25 for key in SCORED_CRITERIA})
    )
    for key in SCORED_CRITERIA:
        scenarios.append((f"{key}_zero", list(sites), {key: 0.0}))
    inverted = [
        replace(site, starship_access_score=1.0 - site.starship_access_score)
        for site in sites
    ]
    scenarios.append(("inverted_access", inverted, None))
    first_tier = [site for site in sites if tier_by_id[site.site_id] == 1]
    if len(first_tier) < 2:
        raise SensitivityError("first_tier_only needs at least two sites")
    scenarios.append(("first_tier_only", first_tier, None))
    scenarios.append(("footprint_radius_5km", list(footprints[5.0]), None))
    scenarios.append(("footprint_radius_10km", list(footprints[10.0]), None))
    without_outlier = [site for site in sites if site.site_id != OUTLIER_SITE_ID]
    if len(without_outlier) != len(sites) - 1 or len(without_outlier) < 2:
        raise SensitivityError(
            f"exclude_terrain_outlier requires {OUTLIER_SITE_ID} and at least two other sites"
        )
    scenarios.append(("exclude_terrain_outlier", without_outlier, None))
    names = [name for name, _sites, _overrides in scenarios]
    if tuple(names) != SCENARIO_NAMES:
        raise SensitivityError("scenario list drifted from SCENARIO_NAMES")
    return scenarios


def _outlier_sentence(sites: Sequence[Site]) -> str:
    """Post hoc note. The slope figures are calculated from the supplied sites."""
    outlier = next((site for site in sites if site.site_id == OUTLIER_SITE_ID), None)
    others = [site.mean_slope_deg for site in sites if site.site_id != OUTLIER_SITE_ID]
    if outlier is None or len(others) != len(sites) - 1:
        raise SensitivityError(f"{OUTLIER_SITE_ID} is missing from the candidate set")
    return (
        f"`exclude_terrain_outlier` drops {OUTLIER_SITE_ID} and reranks the remaining "
        "sites at the default weights (calculated). It is a post hoc diagnostic: that site's "
        f"mean slope ({outlier.mean_slope_deg:.2f} deg, calculated) is far above the other "
        f"{len(others)} (at most {max(others):.2f} deg, calculated), so min-max normalization "
        "compresses terrain differences among them. The cause of the high slope has not "
        "been investigated."
    )


def _weight_line(overrides: Mapping[str, float] | None) -> str:
    weights = resolve_weights(cli_overrides=overrides)
    bits = ", ".join(f"{key}={weights[key]:.6f}" for key in SCORED_CRITERIA)
    return f"Normalized weights (calculated): {bits}."


def render_sensitivity(
    sites: Sequence[Site],
    tier_by_id: Mapping[str, int],
    footprints: Mapping[float, Sequence[Site]],
) -> tuple[str, str]:
    """Return (csv_text, markdown_text)."""
    scenarios = build_scenarios(sites, tier_by_id, footprints)
    ranked_by_name: dict[str, list] = {}
    overrides_by_name: dict[str, dict[str, float] | None] = {}
    for name, scenario_sites, overrides in scenarios:
        ranked_by_name[name] = rank_sites(scenario_sites, overrides)
        overrides_by_name[name] = overrides

    baseline = ranked_by_name["baseline"]
    baseline_ranks = {item.site.site_id: item.rank for item in baseline}
    csv_lines = ["scenario,site_id,rank,fom"]
    for name, _sites, _overrides in scenarios:
        for item in ranked_by_name[name]:
            csv_lines.append(
                f"{name},{item.site.site_id},{item.rank},{item.fom:.6f}"
            )
    csv_text = "\n".join(csv_lines) + "\n"

    md_lines = [
        "# Weight and footprint sensitivity (v1)",
        "",
        "Each scenario is ranked with `sim.site_fom` (calculated). "
        "Default weights are the DEC-001 planning estimates. "
        "A stated +0.10 or −0.10 is applied to that default before the four weights "
        "are renormalized to sum 1 (calculated). "
        "`equal_weights` sets each weight to 0.25 before renormalization (calculated). "
        "A weight set to 0 leaves the other defaults in place before renormalization (calculated). "
        "`inverted_access` replaces `starship_access_score` with 1 minus the score (calculated) "
        "and is a planning-estimate stress test, not a SpaceX specification. "
        "`first_tier_only` ranks the First Tier sites. "
        "`footprint_radius_5km` and `footprint_radius_10km` replace slope and roughness "
        "with the calculated metrics at the 5 km and 10 km planning-estimate radii "
        "in `data/footprint_check_v1.csv`. "
        + _outlier_sentence(sites),
        "",
        "FoM values are min-max normalized inside each scenario (calculated) and are not "
        "comparable across scenarios. Spearman rank correlation is the Pearson correlation "
        "of rank positions over the sites present in both the scenario and the baseline (calculated). "
        "The rank range for a site uses every scenario that includes that site (calculated). "
        "`first_tier_only` ranks eight sites, and `exclude_terrain_outlier` ranks twelve, "
        "so those ranks are on a shorter list than the 13-site scenarios.",
        "",
        "## Scenarios",
        "",
    ]
    for name, _sites, _overrides in scenarios:
        ranked = ranked_by_name[name]
        ranks = {item.site.site_id: item.rank for item in ranked}
        rho = spearman_rank_correlation(baseline_ranks, ranks)
        common = len(set(baseline_ranks) & set(ranks))
        top = ", ".join(
            f"{item.rank}. {item.site.site_id} (FoM {item.fom:.6f})"
            for item in ranked[:3]
        )
        md_lines.extend(
            [
                f"### {name}",
                "",
                _weight_line(overrides_by_name[name]),
                "",
                f"Top 3: {top}.",
                "",
                "Spearman rank correlation with baseline: "
                f"{rho:.6f} (calculated; {common} common sites).",
                "",
            ]
        )

    md_lines.extend(
        [
            "## Rank range by site",
            "",
            "| site_id | baseline_rank | min_rank | median_rank | max_rank | n_scenarios |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    ranks_by_site: dict[str, list[int]] = {item.site.site_id: [] for item in baseline}
    for name, _sites, _overrides in scenarios:
        for item in ranked_by_name[name]:
            if item.site.site_id in ranks_by_site:
                ranks_by_site[item.site.site_id].append(item.rank)
    for item in baseline:
        values = ranks_by_site[item.site.site_id]
        md_lines.append(
            "| {site} | {base} | {low} | {mid} | {high} | {count} |".format(
                site=item.site.site_id,
                base=item.rank,
                low=min(values),
                mid=_fmt_stat(float(statistics.median(values))),
                high=max(values),
                count=len(values),
            )
        )
    md_lines.append("")
    return csv_text, "\n".join(md_lines)


def write_sensitivity(
    *,
    sites_path: str | Path,
    sources_path: str | Path,
    footprint_path: str | Path,
    output_csv: str | Path,
    output_md: str | Path,
) -> None:
    try:
        sites = load_sites(sites_path)
    except SiteFomError as exc:
        raise SensitivityError(str(exc)) from exc
    tiers = _load_tiers(Path(sources_path))
    footprints = _load_footprints(Path(footprint_path))
    csv_text, md_text = render_sensitivity(sites, tiers, footprints)
    csv_path = Path(output_csv)
    md_path = Path(output_md)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(csv_text, encoding="utf-8")
    md_path.write_text(md_text, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.sensitivity",
        description=(
            "Rank the candidate set under weight, access-score, tier, and "
            "footprint-radius scenarios."
        ),
    )
    parser.add_argument("--sites", default="data/candidate_sites_v1.csv")
    parser.add_argument("--sources", default="data/candidate_sources_v1.csv")
    parser.add_argument("--footprints", default="data/footprint_check_v1.csv")
    parser.add_argument("--output-csv", default="results/sensitivity_v1.csv")
    parser.add_argument("--output-md", default="results/sensitivity_v1.md")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        write_sensitivity(
            sites_path=args.sites,
            sources_path=args.sources,
            footprint_path=args.footprints,
            output_csv=args.output_csv,
            output_md=args.output_md,
        )
    except (SensitivityError, ExtractError, SiteFomError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.output_csv}")
    print(f"wrote {args.output_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
