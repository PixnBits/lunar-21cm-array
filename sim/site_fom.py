"""Far-side site Figure-of-Merit (FoM) ranking.

Default criterion weights are planning estimates (science-first):
    rf_quiet_proxy         0.40  (higher is quieter / better)
    mean_slope_deg         0.25  (lower is better)
    roughness_m            0.15  (lower is better)
    starship_access_score  0.20  (higher is better)

Weights are normalized to sum to 1.00 (calculated) before scoring.
Min-max normalization is across the supplied candidate set (calculated).
Optional fixed anchors score each criterion on a preset worst-to-best
interval. That score does not depend on the other candidates. The default
is min-max.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence, TextIO

# Default site-FoM weights. Planning estimates (science-first); not measured.
# Sum is 1.00 before floating-point residual; always re-normalized (calculated).
DEFAULT_WEIGHTS: dict[str, float] = {
    "rf_quiet_proxy": 0.40,
    "mean_slope_deg": 0.25,
    "roughness_m": 0.15,
    "starship_access_score": 0.20,
}

SCORED_CRITERIA: tuple[str, ...] = (
    "rf_quiet_proxy",
    "mean_slope_deg",
    "roughness_m",
    "starship_access_score",
)

HIGHER_IS_BETTER: frozenset[str] = frozenset(
    {"rf_quiet_proxy", "starship_access_score"}
)
LOWER_IS_BETTER: frozenset[str] = frozenset({"mean_slope_deg", "roughness_m"})
if HIGHER_IS_BETTER | LOWER_IS_BETTER != frozenset(SCORED_CRITERIA):
    raise RuntimeError("scored criteria must partition into higher/lower-is-better")

# Fixed-scoring anchors, worst then best. Planning estimates. Unused by the
# default min-max path. Roughness worst is one wavelength at 50 MHz rounded
# to 0.1 m (calculated: 299792458 / 5e7 = 5.9958 m).
DEFAULT_ANCHORS: dict[str, tuple[float, float]] = {
    "mean_slope_deg": (5.0, 0.0),
    "roughness_m": (6.0, 0.0),
    "rf_quiet_proxy": (0.0, 1.0),
    "starship_access_score": (0.0, 1.0),
}

INPUT_COLUMNS: tuple[str, ...] = (
    "site_id",
    "lat_deg",
    "lon_deg",
    "mean_slope_deg",
    "roughness_m",
    "rf_quiet_proxy",
    "starship_access_score",
)

NUMERIC_COLUMNS: tuple[str, ...] = tuple(c for c in INPUT_COLUMNS if c != "site_id")

_UNIT_INTERVAL = frozenset({"rf_quiet_proxy", "starship_access_score"})
_NON_NEGATIVE = frozenset({"mean_slope_deg", "roughness_m"})

_CLI_WEIGHT_FLAGS: tuple[tuple[str, str], ...] = (
    ("--weight-rf-quiet-proxy", "rf_quiet_proxy"),
    ("--weight-mean-slope-deg", "mean_slope_deg"),
    ("--weight-roughness-m", "roughness_m"),
    ("--weight-starship-access-score", "starship_access_score"),
)


class SiteFomError(Exception):
    """Invalid input or weights for site FoM ranking."""


@dataclass(frozen=True)
class Site:
    site_id: str
    lat_deg: float
    lon_deg: float
    mean_slope_deg: float
    roughness_m: float
    rf_quiet_proxy: float
    starship_access_score: float

    def value(self, criterion: str) -> float:
        return float(getattr(self, criterion))


@dataclass(frozen=True)
class RankedSite:
    rank: int
    fom: float
    site: Site
    normalized: dict[str, float]


def _parse_finite_float(raw: str, *, field: str, row_n: int) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise SiteFomError(
            f"row {row_n}: {field} is not a number: {raw!r}"
        ) from exc
    if not math.isfinite(value):
        raise SiteFomError(f"row {row_n}: {field} must be finite")
    return value


def _validate_numeric(field: str, value: float, row_n: int) -> None:
    if field == "lat_deg" and not -90.0 <= value <= 90.0:
        raise SiteFomError(f"row {row_n}: lat_deg must be in [-90, 90]")
    if field in _UNIT_INTERVAL and not 0.0 <= value <= 1.0:
        raise SiteFomError(f"row {row_n}: {field} must be in [0, 1]")
    if field in _NON_NEGATIVE and value < 0.0:
        raise SiteFomError(f"row {row_n}: {field} must be >= 0")


def _row_is_empty(row: Mapping[str | None, str | None]) -> bool:
    return all(v is None or str(v).strip() == "" for v in row.values())


def load_sites(path: str | Path) -> list[Site]:
    csv_path = Path(path)
    if not csv_path.is_file():
        raise SiteFomError(f"input CSV not found: {csv_path}")

    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise SiteFomError("input CSV has no header row")
        headers = [(name.strip() if name else "") for name in reader.fieldnames]
        missing = [col for col in INPUT_COLUMNS if col not in headers]
        if missing:
            raise SiteFomError(
                "input CSV missing required columns: " + ", ".join(missing)
            )

        sites: list[Site] = []
        seen_ids: dict[str, int] = {}
        for data_i, raw_row in enumerate(reader, start=2):
            row = {
                (k.strip() if k else k): (v.strip() if isinstance(v, str) else v)
                for k, v in raw_row.items()
            }
            if _row_is_empty(row):
                continue
            site_id = row.get("site_id") or ""
            if not site_id:
                raise SiteFomError(f"row {data_i}: site_id is empty")
            if site_id in seen_ids:
                raise SiteFomError(f"row {data_i}: duplicate site_id {site_id!r}")
            seen_ids[site_id] = data_i

            values: dict[str, float] = {}
            for field in NUMERIC_COLUMNS:
                raw = row.get(field)
                if raw is None or raw == "":
                    raise SiteFomError(f"row {data_i}: {field} is missing")
                values[field] = _parse_finite_float(
                    raw, field=field, row_n=data_i
                )
                _validate_numeric(field, values[field], data_i)

            sites.append(
                Site(
                    site_id=site_id,
                    lat_deg=values["lat_deg"],
                    lon_deg=values["lon_deg"],
                    mean_slope_deg=values["mean_slope_deg"],
                    roughness_m=values["roughness_m"],
                    rf_quiet_proxy=values["rf_quiet_proxy"],
                    starship_access_score=values["starship_access_score"],
                )
            )

    if not sites:
        raise SiteFomError("input CSV contains no data rows")
    return sites


def _as_weight_value(key: str, raw: object) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise SiteFomError(f"weight {key} must be a finite number")
    value = float(raw)
    if not math.isfinite(value):
        raise SiteFomError(f"weight {key} must be a finite number")
    if value < 0.0:
        raise SiteFomError(f"weight {key} must be >= 0")
    return value


def load_weight_overrides_json(path: str | Path) -> dict[str, float]:
    json_path = Path(path)
    if not json_path.is_file():
        raise SiteFomError(f"weights JSON not found: {json_path}")
    try:
        raw = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SiteFomError(f"weights JSON is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise SiteFomError(
            "weights JSON must be an object of criterion names to numbers"
        )
    unknown = sorted(str(k) for k in raw if k not in SCORED_CRITERIA)
    if unknown:
        raise SiteFomError("unknown weight keys: " + ", ".join(unknown))
    return {str(k): _as_weight_value(str(k), v) for k, v in raw.items()}


def _as_anchor_endpoint(key: str, raw: object, which: str) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise SiteFomError(f"anchor {key} {which} must be a finite number")
    value = float(raw)
    if not math.isfinite(value):
        raise SiteFomError(f"anchor {key} {which} must be a finite number")
    return value


def _parse_anchor_pair(key: str, raw: object) -> tuple[float, float]:
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        raise SiteFomError(f"anchor {key} must be [worst, best]")
    worst = _as_anchor_endpoint(key, raw[0], "worst")
    best = _as_anchor_endpoint(key, raw[1], "best")
    if worst == best:
        raise SiteFomError(f"anchor {key} worst and best must differ")
    return worst, best


def resolve_anchors(
    overrides: Mapping[str, Sequence[float]] | None = None,
) -> dict[str, tuple[float, float]]:
    """Return worst/best anchors. Omitted keys keep DEFAULT_ANCHORS."""
    resolved = {key: pair for key, pair in DEFAULT_ANCHORS.items()}
    if overrides:
        unknown = sorted(str(key) for key in overrides if key not in SCORED_CRITERIA)
        if unknown:
            raise SiteFomError("unknown anchor keys: " + ", ".join(unknown))
        for key, raw in overrides.items():
            resolved[str(key)] = _parse_anchor_pair(str(key), raw)
    return resolved


def load_anchors_json(path: str | Path) -> dict[str, tuple[float, float]]:
    json_path = Path(path)
    if not json_path.is_file():
        raise SiteFomError(f"anchors JSON not found: {json_path}")
    try:
        raw = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SiteFomError(f"anchors JSON is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise SiteFomError(
            "anchors JSON must be an object of criterion names to [worst, best]"
        )
    unknown = sorted(str(key) for key in raw if key not in SCORED_CRITERIA)
    if unknown:
        raise SiteFomError("unknown anchor keys: " + ", ".join(unknown))
    return {str(key): _parse_anchor_pair(str(key), value) for key, value in raw.items()}


def anchor_score(value: float, worst: float, best: float) -> float:
    """clamp((value - worst) / (best - worst), 0, 1)."""
    if not math.isfinite(value) or not math.isfinite(worst) or not math.isfinite(best):
        raise SiteFomError("anchor score inputs must be finite")
    if worst == best:
        raise SiteFomError("anchor worst and best must differ")
    score = (value - worst) / (best - worst)
    if score < 0.0:
        return 0.0
    if score > 1.0:
        return 1.0
    return score


def normalize_weights(weights: Mapping[str, float]) -> dict[str, float]:
    unknown = sorted(k for k in weights if k not in SCORED_CRITERIA)
    if unknown:
        raise SiteFomError("unknown weight keys: " + ", ".join(unknown))
    missing = [k for k in SCORED_CRITERIA if k not in weights]
    if missing:
        raise SiteFomError("missing weight keys: " + ", ".join(missing))
    cleaned: dict[str, float] = {}
    for key in SCORED_CRITERIA:
        cleaned[key] = _as_weight_value(key, weights[key])
    total = sum(cleaned.values())
    if total <= 0.0:
        raise SiteFomError("weights must sum to a positive number before normalization")
    return {key: cleaned[key] / total for key in SCORED_CRITERIA}


def resolve_weights(
    json_overrides: Mapping[str, float] | None = None,
    cli_overrides: Mapping[str, float] | None = None,
) -> dict[str, float]:
    merged = dict(DEFAULT_WEIGHTS)
    if json_overrides:
        unknown = sorted(k for k in json_overrides if k not in SCORED_CRITERIA)
        if unknown:
            raise SiteFomError("unknown weight keys: " + ", ".join(unknown))
        merged.update({k: _as_weight_value(k, v) for k, v in json_overrides.items()})
    if cli_overrides:
        unknown = sorted(k for k in cli_overrides if k not in SCORED_CRITERIA)
        if unknown:
            raise SiteFomError("unknown weight keys: " + ", ".join(unknown))
        merged.update({k: _as_weight_value(k, v) for k, v in cli_overrides.items()})
    return normalize_weights(merged)


def _normalize_column(values: Sequence[float], *, higher_is_better: bool) -> list[float]:
    lo = min(values)
    hi = max(values)
    if hi == lo:
        return [1.0] * len(values)
    span = hi - lo
    if higher_is_better:
        return [(value - lo) / span for value in values]
    return [(hi - value) / span for value in values]


def rank_sites(
    sites: Sequence[Site],
    weights: Mapping[str, float] | None = None,
    anchors: Mapping[str, Sequence[float]] | None = None,
) -> list[RankedSite]:
    """Rank sites. anchors=None keeps min-max scoring. A mapping selects fixed anchors."""
    if not sites:
        raise SiteFomError("no sites to rank")
    merged = dict(DEFAULT_WEIGHTS)
    if weights is not None:
        unknown = sorted(k for k in weights if k not in SCORED_CRITERIA)
        if unknown:
            raise SiteFomError("unknown weight keys: " + ", ".join(unknown))
        merged.update({k: _as_weight_value(k, v) for k, v in weights.items()})
    resolved = normalize_weights(merged)

    columns = {
        criterion: [site.value(criterion) for site in sites]
        for criterion in SCORED_CRITERIA
    }
    if anchors is None:
        normalized_cols = {
            criterion: _normalize_column(
                columns[criterion],
                higher_is_better=criterion not in LOWER_IS_BETTER,
            )
            for criterion in SCORED_CRITERIA
        }
    else:
        resolved_anchors = resolve_anchors(anchors)
        normalized_cols = {
            criterion: [
                anchor_score(value, *resolved_anchors[criterion])
                for value in columns[criterion]
            ]
            for criterion in SCORED_CRITERIA
        }

    scored: list[tuple[float, str, Site, dict[str, float]]] = []
    for index, site in enumerate(sites):
        component = {
            criterion: normalized_cols[criterion][index]
            for criterion in SCORED_CRITERIA
        }
        fom = sum(resolved[criterion] * component[criterion] for criterion in SCORED_CRITERIA)
        scored.append((fom, site.site_id, site, component))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [
        RankedSite(rank=rank, fom=fom, site=site, normalized=component)
        for rank, (fom, _site_id, site, component) in enumerate(scored, start=1)
    ]


def _fmt_float(value: float, digits: int) -> str:
    return f"{value:.{digits}f}"


def _fmt_anchor_endpoint(value: float) -> str:
    rounded = round(value)
    if math.isclose(value, rounded, rel_tol=0.0, abs_tol=1e-9):
        return str(int(rounded))
    return f"{value:.4f}"


def format_markdown_table(
    ranked: Sequence[RankedSite],
    weights: Mapping[str, float],
    anchors: Mapping[str, Sequence[float]] | None = None,
) -> str:
    resolved = resolve_weights(cli_overrides=dict(weights))

    weight_bits = ", ".join(
        f"{key}={resolved[key]:.6f}" for key in SCORED_CRITERIA
    )
    header_line = (
        "Normalized weights (calculated; defaults are planning estimates): "
        + weight_bits
    )

    headers = [
        "rank",
        "site_id",
        "fom",
        "lat_deg",
        "lon_deg",
        "mean_slope_deg",
        "roughness_m",
        "rf_quiet_proxy",
        "starship_access_score",
    ]
    rows: list[list[str]] = []
    for item in ranked:
        site = item.site
        rows.append(
            [
                str(item.rank),
                site.site_id,
                _fmt_float(item.fom, 6),
                _fmt_float(site.lat_deg, 4),
                _fmt_float(site.lon_deg, 4),
                _fmt_float(site.mean_slope_deg, 4),
                _fmt_float(site.roughness_m, 4),
                _fmt_float(site.rf_quiet_proxy, 4),
                _fmt_float(site.starship_access_score, 4),
            ]
        )

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def fmt(cells: Sequence[str]) -> str:
        return "| " + " | ".join(c.ljust(widths[i]) for i, c in enumerate(cells)) + " |"

    lines = [
        header_line,
        "",
        fmt(headers),
        "| " + " | ".join("-" * widths[i] for i in range(len(headers))) + " |",
    ]
    lines.extend(fmt(row) for row in rows)
    text = "\n".join(lines) + "\n"
    if anchors is None:
        return text
    resolved_anchors = resolve_anchors(anchors)
    bits = ", ".join(
        f"{key}={_fmt_anchor_endpoint(resolved_anchors[key][0])} to "
        f"{_fmt_anchor_endpoint(resolved_anchors[key][1])}"
        for key in SCORED_CRITERIA
    )
    return (
        "Fixed anchors (worst to best; planning estimates unless overridden): "
        + bits
        + "\n\n"
        + text
    )


def write_ranked_csv(path: str | Path, ranked: Sequence[RankedSite]) -> None:
    csv_path = Path(path)
    try:
        handle = csv_path.open("w", newline="", encoding="utf-8")
    except OSError as exc:
        raise SiteFomError(f"cannot write output CSV: {exc}") from exc
    with handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "rank",
                "site_id",
                "fom",
                "lat_deg",
                "lon_deg",
                "mean_slope_deg",
                "roughness_m",
                "rf_quiet_proxy",
                "starship_access_score",
            ]
        )
        for item in ranked:
            site = item.site
            writer.writerow(
                [
                    item.rank,
                    site.site_id,
                    format(item.fom, ".10g"),
                    format(site.lat_deg, ".10g"),
                    format(site.lon_deg, ".10g"),
                    format(site.mean_slope_deg, ".10g"),
                    format(site.roughness_m, ".10g"),
                    format(site.rf_quiet_proxy, ".10g"),
                    format(site.starship_access_score, ".10g"),
                ]
            )


def _parse_weight_flag(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"weight must be a finite number, got {raw!r}"
        ) from exc
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError("weight must be a finite number")
    if value < 0.0:
        raise argparse.ArgumentTypeError("weight must be >= 0")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.site_fom",
        description=(
            "Rank candidate lunar sites by a weighted Figure-of-Merit. "
            "Default weights are planning estimates (science-first) and are "
            "normalized to sum 1.00 (calculated) before scoring."
        ),
    )
    parser.add_argument(
        "--input",
        required=True,
        help="CSV of candidate sites (required columns documented in README.md).",
    )
    parser.add_argument(
        "--output-csv",
        default=None,
        help="Optional path to write the ranked table as CSV.",
    )
    parser.add_argument(
        "--weights-json",
        default=None,
        help=(
            "Optional JSON object of criterion weight overrides. "
            "Unspecified keys keep defaults. CLI weight flags override this file."
        ),
    )
    for flag, key in _CLI_WEIGHT_FLAGS:
        parser.add_argument(
            flag,
            default=None,
            type=_parse_weight_flag,
            metavar="W",
            help=f"Override planning-estimate weight for {key} (>= 0).",
        )
    parser.add_argument(
        "--scoring",
        choices=("minmax", "fixed"),
        default="minmax",
        help=(
            "minmax normalizes across the supplied set (default). "
            "fixed scores each criterion with worst/best anchors."
        ),
    )
    parser.add_argument(
        "--anchors-json",
        default=None,
        help=(
            "JSON object of criterion names to [worst, best]. "
            "Used only with --scoring fixed. Omitted keys keep the planning-estimate anchors."
        ),
    )
    return parser


def _cli_overrides_from_args(args: argparse.Namespace) -> dict[str, float]:
    dest_to_key = {
        flag.lstrip("-").replace("-", "_"): key for flag, key in _CLI_WEIGHT_FLAGS
    }
    overrides: dict[str, float] = {}
    for dest, key in dest_to_key.items():
        value = getattr(args, dest)
        if value is not None:
            overrides[key] = value
    return overrides


def run_ranking(
    input_csv: str | Path,
    *,
    weights_json: str | Path | None = None,
    cli_overrides: Mapping[str, float] | None = None,
    output_csv: str | Path | None = None,
    stdout: TextIO = sys.stdout,
    scoring: str = "minmax",
    anchors_json: str | Path | None = None,
) -> list[RankedSite]:
    if scoring not in ("minmax", "fixed"):
        raise SiteFomError("scoring must be minmax or fixed")
    if scoring == "minmax" and anchors_json is not None:
        raise SiteFomError("anchors JSON is used only with --scoring fixed")
    sites = load_sites(input_csv)
    json_overrides = (
        load_weight_overrides_json(weights_json) if weights_json is not None else None
    )
    weights = resolve_weights(json_overrides=json_overrides, cli_overrides=cli_overrides)
    anchors = None
    if scoring == "fixed":
        loaded = load_anchors_json(anchors_json) if anchors_json is not None else {}
        anchors = resolve_anchors(loaded)
    ranked = rank_sites(sites, weights, anchors)
    stdout.write(format_markdown_table(ranked, weights, anchors))
    if output_csv is not None:
        write_ranked_csv(output_csv, ranked)
    return ranked


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        run_ranking(
            args.input,
            weights_json=args.weights_json,
            cli_overrides=_cli_overrides_from_args(args) or None,
            output_csv=args.output_csv,
            scoring=args.scoring,
            anchors_json=args.anchors_json,
        )
    except SiteFomError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
