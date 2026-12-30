"""Adopted far-side site ranking (DEC-003).

The screen and the fixed anchors are the option (c) path in sim.rf_options.
Min-max scoring in sim.site_fom is unchanged and is not this command.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Sequence, TextIO

from sim.rf_options import (
    SATURATION_THETA_DEG,
    RfOptionsError,
    load_magnetic_flags,
    rank_option_screened,
)
from sim.extract_sites import theta_sub_earth_deg
from sim.site_fom import (
    DEFAULT_ANCHORS,
    SCORED_CRITERIA,
    Site,
    SiteFomError,
    load_sites,
    resolve_weights,
)

# Matches sim.rf_options._screen_keeps. A site at the printed boundary survives
# inverse-cosine roundoff.
_SCREEN_GUARD_DEG = 1e-6

_COLUMNS: tuple[str, ...] = (
    "rank",
    "site_id",
    "fom",
    "lat_deg",
    "lon_deg",
    "theta_deg",
    "mean_slope_deg",
    "roughness_m",
    "starship_access_score",
    "magnetic_flag",
)


class AdoptedRankingError(Exception):
    """Invalid input for the adopted ranking."""


def adopted_weights() -> dict[str, float]:
    """DEC-001 weights with the RF term set to 0, then renormalized."""
    return resolve_weights(cli_overrides={"rf_quiet_proxy": 0.0})


def screened_out(sites: Sequence[Site], kept_ids: set[str]) -> list[Site]:
    """Input sites the screen dropped, in input order."""
    return [site for site in sites if site.site_id not in kept_ids]


def _fmt(value: float) -> str:
    return format(value, ".10g")


def ranking_rows(sites: Sequence[Site], flags: dict[str, dict[str, str]]) -> tuple[list[dict[str, str]], list[Site]]:
    ranked = rank_option_screened(sites)
    kept = {item.site.site_id for item in ranked}
    rows: list[dict[str, str]] = []
    for item in ranked:
        site = item.site
        rows.append(
            {
                "rank": str(item.rank),
                "site_id": site.site_id,
                "fom": f"{item.fom:.6f}",
                "lat_deg": _fmt(site.lat_deg),
                "lon_deg": _fmt(site.lon_deg),
                "theta_deg": f"{theta_sub_earth_deg(site.lat_deg, site.lon_deg):.6f}",
                "mean_slope_deg": f"{site.mean_slope_deg:.4f}",
                "roughness_m": f"{site.roughness_m:.4f}",
                "starship_access_score": f"{site.starship_access_score:.4f}",
                "magnetic_flag": flags[site.site_id]["magnetic_flag"],
            }
        )
    return rows, screened_out(sites, kept)


def _excluded_clause(excluded: Sequence[Site]) -> str:
    if not excluded:
        return "none"
    parts = [
        f"{site.site_id} (theta {theta_sub_earth_deg(site.lat_deg, site.lon_deg):.6f} deg)"
        for site in excluded
    ]
    return "; ".join(parts)


def render_csv(rows: Sequence[dict[str, str]]) -> str:
    from io import StringIO

    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def render_markdown(rows: Sequence[dict[str, str]], excluded: Sequence[Site]) -> str:
    weights = adopted_weights()
    slope = DEFAULT_ANCHORS["mean_slope_deg"]
    rough = DEFAULT_ANCHORS["roughness_m"]
    access = DEFAULT_ANCHORS["starship_access_score"]
    weight_text = ", ".join(
        f"{key}={weights[key]:.4f}"
        for key in SCORED_CRITERIA
        if key != "rf_quiet_proxy"
    )
    header = "| " + " | ".join(_COLUMNS) + " |"
    rule = "| " + " | ".join("---" for _ in _COLUMNS) + " |"
    body = ["| " + " | ".join(row[column] for column in _COLUMNS) + " |" for row in rows]
    lines = [
        "# Adopted site ranking (DEC-003)",
        "",
        "A site is kept when theta, the great-circle angle in degrees from the mean "
        "sub-Earth point, satisfies theta + "
        f"{f'{_SCREEN_GUARD_DEG:.0e}'.replace('e-0', 'e-')} deg >= {SATURATION_THETA_DEG:g} "
        "(calculated). Slope, roughness, and the access score use fixed anchors, worst to best: "
        f"mean slope {slope[0]:g} deg to {slope[1]:g}, roughness {rough[0]:g} m to {rough[1]:g}, "
        f"access score {access[0]:g} to {access[1]:g} (planning estimates). "
        "The RF weight is 0. "
        f"The remaining weights are {weight_text} "
        "(calculated; 0.25/0.60, 0.15/0.60, and 0.20/0.60).",
        "",
        "lat_deg and lon_deg are taken from the input. "
        "theta_deg, mean_slope_deg, roughness_m, and fom are calculated. "
        "starship_access_score is a planning estimate. "
        "magnetic_flag is qualitative and is not scored.",
        "",
        "The access estimate carries one third of the weight (calculated). "
        "Magnetic flags are qualitative and unscored, and not_identified does not establish a weak field.",
        "",
        f"Screened out: {_excluded_clause(excluded)}.",
        "",
        header,
        rule,
        *body,
        "",
    ]
    return "\n".join(lines)


def write_adopted_ranking(
    *,
    sites_path: str | Path,
    flags_path: str | Path,
    output_csv: str | Path,
    output_md: str | Path,
) -> list[dict[str, str]]:
    try:
        sites = load_sites(sites_path)
        flags = load_magnetic_flags(flags_path, [site.site_id for site in sites])
        rows, excluded = ranking_rows(sites, flags)
    except (SiteFomError, RfOptionsError) as exc:
        raise AdoptedRankingError(str(exc)) from exc
    csv_path = Path(output_csv)
    md_path = Path(output_md)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(render_csv(rows), encoding="utf-8")
    md_path.write_text(render_markdown(rows, excluded), encoding="utf-8")
    return rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.adopted_ranking",
        description="Write the DEC-003 adopted site ranking.",
    )
    parser.add_argument("--sites", default="data/candidate_sites_v1.csv")
    parser.add_argument("--flags", default="data/magnetic_flags_v2.csv")
    parser.add_argument("--output-csv", default="results/ranking_adopted.csv")
    parser.add_argument("--output-md", default="results/ranking_adopted.md")
    return parser


def main(argv: Sequence[str] | None = None, stderr: TextIO | None = None) -> int:
    if stderr is None:
        stderr = sys.stderr
    args = build_parser().parse_args(argv)
    try:
        write_adopted_ranking(
            sites_path=args.sites,
            flags_path=args.flags,
            output_csv=args.output_csv,
            output_md=args.output_md,
        )
    except AdoptedRankingError as exc:
        print(f"error: {exc}", file=stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
