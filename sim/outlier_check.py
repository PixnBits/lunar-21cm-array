"""Diagnostic for the Unnamed Small Crater terrain outlier.

The published coordinate is held fixed. A 1 km lattice search asks whether a
flatter 7 km or 3 km footprint sits nearby, and four alternate coordinates
are scored at the 7 km footprint only. Windows are cached under data/raw/.
"""

from __future__ import annotations

import argparse
import array
import csv
import math
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from sim.extract_sites import (
    GRID_SPACING_M,
    ROUGHNESS_HALF_NODES,
    ExtractError,
    ensure_label,
    footprint_nodes,
    load_window,
    mean_slope_and_roughness,
    node_latlon,
    roughness_m_at,
    sample_nodes_m,
    slope_deg_at,
    window_bounds_for_nodes,
)

PUBLISHED_LAT_DEG = 23.5
PUBLISHED_LON_DEG = 181.1
PUBLISHED_SITE_ID = "UNNAMED_SMALL_CRATER"
SEARCH_RADIUS_M = 30_000.0
NEAR_RADIUS_M = 5_000.0
LATTICE_M = 1_000.0
FOOTPRINT_RADII_M = (7_000.0, 3_000.0)
SAMPLE_RADIUS_M = SEARCH_RADIUS_M + 7_000.0 + 1_000.0
ANNULUS_BINS_M = (
    ("0-3", 0.0, 3_000.0),
    ("3-7", 3_000.0, 7_000.0),
    ("7-12", 7_000.0, 12_000.0),
    ("12-20", 12_000.0, 20_000.0),
)
ALTERNATIVES = (
    ("latitude_sign_flip", -23.5, 181.1, "unnamed_alt_lat_sign"),
    ("mirror_across_180", 23.5, 178.9, "unnamed_alt_mirror_180"),
    ("latitude_sign_and_mirror", -23.5, 178.9, "unnamed_alt_both"),
    ("longitude_offset_180", 23.5, 1.1, "unnamed_alt_lon_180"),
)

_CSV_FIELDS = (
    "record",
    "name",
    "radius_km",
    "i",
    "j",
    "offset_km",
    "bearing_deg",
    "lat_deg",
    "lon_deg",
    "mean_slope_deg",
    "roughness_m",
    "elevation_m",
    "n_centers",
    "n_nodes",
    "median_slope_deg",
)


class OutlierError(Exception):
    """The outlier diagnostic cannot be completed."""


@dataclass(frozen=True)
class Hit:
    i: int
    j: int
    offset_m: float
    bearing_deg: float | None
    lat_deg: float
    lon_deg: float
    mean_slope_deg: float
    roughness_m: float


@dataclass(frozen=True)
class RadiusResult:
    radius_m: float
    n_nodes: int
    n_centers: int
    origin_slope_deg: float
    origin_roughness_m: float
    median_slope_deg: float
    best_5km: Hit
    best_30km: Hit


@dataclass(frozen=True)
class Annulus:
    label: str
    inner_m: float
    outer_m: float
    mean_m: float
    n_nodes: int


@dataclass(frozen=True)
class AlternativeResult:
    name: str
    lat_deg: float
    lon_deg: float
    mean_slope_deg: float
    roughness_m: float


@dataclass(frozen=True)
class OutlierReport:
    lat_deg: float
    lon_deg: float
    radii: tuple[RadiusResult, ...]
    center_elevation_m: float
    footprint_min_m: float
    footprint_max_m: float
    annuli: tuple[Annulus, ...]
    alternatives: tuple[AlternativeResult, ...]
    row0: int
    row1: int
    col0: int
    col1: int
    window_sha256: str


def bearing_clockwise_from_north_deg(east_m: float, north_m: float) -> float | None:
    """Degrees clockwise from north. None at the origin, where bearing is undefined."""
    if east_m == 0.0 and north_m == 0.0:
        return None
    return math.degrees(math.atan2(east_m, north_m)) % 360.0


def lattice_centers(
    search_radius_m: float,
    lattice_m: float,
    spacing_m: float,
) -> list[tuple[int, int]]:
    """Node indexes on a square lattice inside the search radius, origin included."""
    if lattice_m <= 0.0 or spacing_m <= 0.0 or search_radius_m < 0.0:
        raise OutlierError("search radius and spacings must be positive")
    step_f = lattice_m / spacing_m
    step = int(round(step_f))
    if step < 1 or abs(step * spacing_m - lattice_m) > 1e-6:
        raise OutlierError("lattice spacing must be a multiple of the grid spacing")
    limit = int(math.floor((search_radius_m + 1e-9) / lattice_m))
    radius_sq = search_radius_m * search_radius_m
    centers: list[tuple[int, int]] = []
    for ki in range(-limit, limit + 1):
        i = ki * step
        east = i * spacing_m
        for kj in range(-limit, limit + 1):
            j = kj * step
            north = j * spacing_m
            if east * east + north * north <= radius_sq + 1e-6:
                centers.append((i, j))
    if not centers:
        raise OutlierError("search lattice is empty")
    return centers


def search_mean_slopes(
    slope_at: Mapping[tuple[int, int], float],
    footprint: Sequence[tuple[int, int]],
    centers: Sequence[tuple[int, int]],
) -> list[float]:
    """Mean of precomputed node slopes for each center. Slope is not recomputed."""
    if not footprint:
        raise OutlierError("footprint contains no nodes")
    if not slope_at:
        raise OutlierError("slope grid is empty")
    i_min = min(i for i, _j in slope_at)
    i_max = max(i for i, _j in slope_at)
    j_min = min(j for _i, j in slope_at)
    j_max = max(j for _i, j in slope_at)
    width = j_max - j_min + 1
    height = i_max - i_min + 1
    grid = array.array("d", [math.nan]) * (width * height)
    for (i, j), value in slope_at.items():
        grid[(i - i_min) * width + (j - j_min)] = value
    count = len(footprint)
    means: list[float] = []
    limit = len(grid)
    for ci, cj in centers:
        base = (ci - i_min) * width + (cj - j_min)
        total = 0.0
        for di, dj in footprint:
            index = base + di * width + dj
            if index < 0 or index >= limit:
                raise OutlierError(
                    f"footprint node ({ci + di}, {cj + dj}) is outside the slope grid"
                )
            value = grid[index]
            if math.isnan(value):
                raise OutlierError(
                    f"slope was not precomputed at node ({ci + di}, {cj + dj})"
                )
            total += value
        means.append(total / count)
    return means


def pick_best(
    centers: Sequence[tuple[int, int]],
    means: Sequence[float],
    *,
    spacing_m: float,
    max_offset_m: float,
) -> tuple[int, int, float, float]:
    """Return (i, j, offset_m, mean_slope). Ties break by offset, then i, then j."""
    if len(centers) != len(means):
        raise OutlierError("center and slope lists have different lengths")
    best: tuple[tuple[float, float, int, int], int, int, float, float] | None = None
    for (i, j), mean in zip(centers, means):
        offset = math.hypot(i * spacing_m, j * spacing_m)
        if offset > max_offset_m + 1e-6:
            continue
        key = (mean, offset, i, j)
        if best is None or key < best[0]:
            best = (key, i, j, offset, mean)
    if best is None:
        raise OutlierError("no lattice center inside the offset limit")
    _key, i, j, offset, mean = best
    return i, j, offset, mean


def annulus_means(
    elevation_m: Mapping[tuple[int, int], float],
    bins: Sequence[tuple[str, float, float]],
    *,
    spacing_m: float,
) -> list[Annulus]:
    """Mean elevation in [0, outer] for the first bin and (inner, outer] after that."""
    grouped: list[list[float]] = [[] for _ in bins]
    for (i, j), height in elevation_m.items():
        dist = math.hypot(i * spacing_m, j * spacing_m)
        for index, (_label, inner, outer) in enumerate(bins):
            if index == 0:
                keep = dist <= outer + 1e-6
            else:
                keep = inner + 1e-6 < dist <= outer + 1e-6
            if keep:
                grouped[index].append(height)
                break
    annuli: list[Annulus] = []
    for (label, inner, outer), samples in zip(bins, grouped):
        if not samples:
            raise OutlierError(f"annulus {label} contains no nodes")
        annuli.append(
            Annulus(
                label=label,
                inner_m=inner,
                outer_m=outer,
                mean_m=sum(samples) / len(samples),
                n_nodes=len(samples),
            )
        )
    return annuli


def relief_statement(center_m: float, annuli: Sequence[tuple[str, float]]) -> str:
    """One sentence from inequalities between the center and the annulus means."""
    below = [name for name, mean in annuli if center_m < mean]
    above = [name for name, mean in annuli if center_m > mean]
    equal = [name for name, mean in annuli if center_m == mean]
    if len(below) == len(annuli) and annuli:
        return (
            "The center is lower than the mean elevation of every annulus, "
            "which supports a depression at the published coordinate."
        )
    if len(above) == len(annuli) and annuli:
        return (
            "The center is higher than the mean elevation of every annulus, "
            "which supports a local rise at the published coordinate."
        )
    bits: list[str] = []
    if below:
        bits.append("lower than " + ", ".join(below))
    if above:
        bits.append("higher than " + ", ".join(above))
    if equal:
        bits.append("equal to " + ", ".join(equal))
    joined = " and ".join(bits) if bits else "uncompared"
    return (
        "The center is "
        + joined
        + ", so the annulus means do not show a single bowl or a single rise."
    )


def monotonic_annulus_statement(means: Sequence[float]) -> str:
    """Say whether successive annulus means rise or fall. Means are inner to outer."""
    if len(means) < 2:
        return "Fewer than two annulus means are available."
    if all(means[index] < means[index + 1] for index in range(len(means) - 1)):
        return (
            "Each annulus mean is higher than the annulus inside it, "
            "which supports a depression that rises outward through these bins."
        )
    if all(means[index] > means[index + 1] for index in range(len(means) - 1)):
        return (
            "Each annulus mean is lower than the annulus inside it, "
            "which supports a rise that falls outward through these bins."
        )
    return "Successive annulus means do not rise or fall together."


def inner_outer_statement(
    inner_label: str,
    inner_mean: float,
    outer_label: str,
    outer_mean: float,
) -> str:
    if inner_mean < outer_mean:
        return (
            f"The {inner_label} km mean elevation is lower than the {outer_label} km mean, "
            f"which supports a broad low in the {inner_label} km annulus relative to "
            f"the {outer_label} km annulus."
        )
    if inner_mean > outer_mean:
        return (
            f"The {inner_label} km mean elevation is higher than the {outer_label} km mean, "
            f"so the {inner_label} km annulus is not a broad low relative to "
            f"the {outer_label} km annulus."
        )
    return (
        f"The {inner_label} km mean elevation equals the {outer_label} km mean (calculated)."
    )


def _precompute_slopes(
    elevation_m: Mapping[tuple[int, int], float],
) -> dict[tuple[int, int], float]:
    present = set(elevation_m)
    slopes: dict[tuple[int, int], float] = {}
    for i, j in present:
        if (
            (i + 1, j) in present
            and (i - 1, j) in present
            and (i, j + 1) in present
            and (i, j - 1) in present
        ):
            slopes[(i, j)] = slope_deg_at(i, j, elevation_m)
    if not slopes:
        raise OutlierError("no node has the four neighbors required for slope")
    return slopes


def _mean_roughness(
    center_i: int,
    center_j: int,
    footprint: Sequence[tuple[int, int]],
    elevation_m: Mapping[tuple[int, int], float],
) -> float:
    total = 0.0
    for di, dj in footprint:
        total += roughness_m_at(center_i + di, center_j + dj, elevation_m)
    return total / len(footprint)


def _hit(
    i: int,
    j: int,
    offset_m: float,
    mean_slope: float,
    roughness: float,
    *,
    lat0: float,
    lon0: float,
    spacing_m: float,
) -> Hit:
    lat, lon = node_latlon(lat0, lon0, i, j, spacing_m=spacing_m)
    return Hit(
        i=i,
        j=j,
        offset_m=offset_m,
        bearing_deg=bearing_clockwise_from_north_deg(i * spacing_m, j * spacing_m),
        lat_deg=lat,
        lon_deg=lon,
        mean_slope_deg=mean_slope,
        roughness_m=roughness,
    )


def _radius_result(
    radius_m: float,
    elevation_m: Mapping[tuple[int, int], float],
    slope_at: Mapping[tuple[int, int], float],
    centers: Sequence[tuple[int, int]],
    *,
    lat0: float,
    lon0: float,
    spacing_m: float,
) -> RadiusResult:
    footprint = footprint_nodes(radius_m, spacing_m=spacing_m)
    origin_slope, origin_rough = mean_slope_and_roughness(footprint, elevation_m)
    means = search_mean_slopes(slope_at, footprint, centers)
    origin_index = centers.index((0, 0))
    if not math.isclose(means[origin_index], origin_slope, rel_tol=0.0, abs_tol=1e-9):
        raise OutlierError(
            "precomputed mean slope at the origin disagrees with mean_slope_and_roughness"
        )
    best_i, best_j, best_offset, best_mean = pick_best(
        centers, means, spacing_m=spacing_m, max_offset_m=SEARCH_RADIUS_M
    )
    near_i, near_j, near_offset, near_mean = pick_best(
        centers, means, spacing_m=spacing_m, max_offset_m=NEAR_RADIUS_M
    )
    return RadiusResult(
        radius_m=radius_m,
        n_nodes=len(footprint),
        n_centers=len(centers),
        origin_slope_deg=origin_slope,
        origin_roughness_m=origin_rough,
        median_slope_deg=float(statistics.median(means)),
        best_5km=_hit(
            near_i,
            near_j,
            near_offset,
            near_mean,
            _mean_roughness(near_i, near_j, footprint, elevation_m),
            lat0=lat0,
            lon0=lon0,
            spacing_m=spacing_m,
        ),
        best_30km=_hit(
            best_i,
            best_j,
            best_offset,
            best_mean,
            _mean_roughness(best_i, best_j, footprint, elevation_m),
            lat0=lat0,
            lon0=lon0,
            spacing_m=spacing_m,
        ),
    )


def _metrics_at(
    lat_deg: float,
    lon_deg: float,
    radius_m: float,
    cache_dir: Path,
    label,
    tag: str,
) -> tuple[float, float]:
    footprint = footprint_nodes(radius_m)
    sample: set[tuple[int, int]] = set()
    for i, j in footprint:
        for a in range(-ROUGHNESS_HALF_NODES, ROUGHNESS_HALF_NODES + 1):
            for b in range(-ROUGHNESS_HALF_NODES, ROUGHNESS_HALF_NODES + 1):
                sample.add((i + a, j + b))
    sample_list = sorted(sample)
    row0, row1, col0, col1 = window_bounds_for_nodes(lat_deg, lon_deg, sample_list)
    window, _digest, _nbytes = load_window(cache_dir, tag, row0, row1, col0, col1, label)
    elevation = sample_nodes_m(window, lat_deg, lon_deg, sample_list)
    return mean_slope_and_roughness(footprint, elevation)


def _require_csv_match(origin_slope: float, origin_rough: float, sites_csv: Path) -> None:
    if not sites_csv.is_file():
        raise OutlierError(f"candidate CSV not found: {sites_csv}")
    with sites_csv.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    match = [row for row in rows if row.get("site_id") == PUBLISHED_SITE_ID]
    if len(match) != 1:
        raise OutlierError(f"{PUBLISHED_SITE_ID} is missing from {sites_csv.name}")
    row = match[0]
    slope_text = f"{origin_slope:.4f}"
    rough_text = f"{origin_rough:.4f}"
    if slope_text != row["mean_slope_deg"] or rough_text != row["roughness_m"]:
        raise OutlierError(
            f"7 km metrics at the published coordinate are {slope_text} deg and "
            f"{rough_text} m; {sites_csv.name} has {row['mean_slope_deg']} deg and "
            f"{row['roughness_m']} m"
        )


def build_report(cache_dir: Path, sites_csv: Path) -> OutlierReport:
    label, _label_sha = ensure_label(cache_dir)
    sample_nodes = footprint_nodes(SAMPLE_RADIUS_M)
    print(
        f"sampling {len(sample_nodes)} nodes on the {SAMPLE_RADIUS_M / 1000:.0f} km disk",
        file=sys.stderr,
    )
    row0, row1, col0, col1 = window_bounds_for_nodes(
        PUBLISHED_LAT_DEG, PUBLISHED_LON_DEG, sample_nodes
    )
    window, digest, _nbytes = load_window(
        cache_dir,
        "unnamed_outlier_grid",
        row0,
        row1,
        col0,
        col1,
        label,
    )
    elevation = sample_nodes_m(window, PUBLISHED_LAT_DEG, PUBLISHED_LON_DEG, sample_nodes)
    slopes = _precompute_slopes(elevation)
    centers = lattice_centers(SEARCH_RADIUS_M, LATTICE_M, GRID_SPACING_M)
    print(f"searching {len(centers)} lattice centers", file=sys.stderr)
    radii = tuple(
        _radius_result(
            radius_m,
            elevation,
            slopes,
            centers,
            lat0=PUBLISHED_LAT_DEG,
            lon0=PUBLISHED_LON_DEG,
            spacing_m=GRID_SPACING_M,
        )
        for radius_m in FOOTPRINT_RADII_M
    )
    primary = next(item for item in radii if item.radius_m == 7_000.0)
    _require_csv_match(primary.origin_slope_deg, primary.origin_roughness_m, sites_csv)
    footprint_7 = footprint_nodes(7_000.0)
    heights = [elevation[node] for node in footprint_7]
    annuli = tuple(annulus_means(elevation, ANNULUS_BINS_M, spacing_m=GRID_SPACING_M))
    alternatives: list[AlternativeResult] = []
    for name, lat, lon, tag in ALTERNATIVES:
        print(f"sampling alternative {name}", file=sys.stderr)
        slope, rough = _metrics_at(lat, lon, 7_000.0, cache_dir, label, tag)
        alternatives.append(
            AlternativeResult(
                name=name,
                lat_deg=lat,
                lon_deg=lon,
                mean_slope_deg=slope,
                roughness_m=rough,
            )
        )
    return OutlierReport(
        lat_deg=PUBLISHED_LAT_DEG,
        lon_deg=PUBLISHED_LON_DEG,
        radii=radii,
        center_elevation_m=elevation[(0, 0)],
        footprint_min_m=min(heights),
        footprint_max_m=max(heights),
        annuli=annuli,
        alternatives=tuple(alternatives),
        row0=row0,
        row1=row1,
        col0=col0,
        col1=col1,
        window_sha256=digest,
    )


def _fmt(value: float | None, digits: int) -> str:
    if value is None:
        return ""
    return f"{value:.{digits}f}"


def _row(**kwargs: object) -> dict[str, str]:
    base = {key: "" for key in _CSV_FIELDS}
    for key, value in kwargs.items():
        base[key] = "" if value is None else str(value)
    return base


def report_rows(report: OutlierReport) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for radius in report.radii:
        km = f"{radius.radius_m / 1000.0:.0f}"
        rows.append(
            _row(
                record="published",
                name=PUBLISHED_SITE_ID,
                radius_km=km,
                i=0,
                j=0,
                offset_km="0.000",
                lat_deg=f"{report.lat_deg:.5f}",
                lon_deg=f"{report.lon_deg:.5f}",
                mean_slope_deg=f"{radius.origin_slope_deg:.4f}",
                roughness_m=f"{radius.origin_roughness_m:.4f}",
                n_nodes=radius.n_nodes,
            )
        )
        for record, hit in (
            ("best_within_5km", radius.best_5km),
            ("best_within_30km", radius.best_30km),
        ):
            rows.append(
                _row(
                    record=record,
                    name=PUBLISHED_SITE_ID,
                    radius_km=km,
                    i=hit.i,
                    j=hit.j,
                    offset_km=f"{hit.offset_m / 1000.0:.3f}",
                    bearing_deg=_fmt(hit.bearing_deg, 1),
                    lat_deg=f"{hit.lat_deg:.5f}",
                    lon_deg=f"{hit.lon_deg:.5f}",
                    mean_slope_deg=f"{hit.mean_slope_deg:.4f}",
                    roughness_m=f"{hit.roughness_m:.4f}",
                    n_nodes=radius.n_nodes,
                )
            )
        rows.append(
            _row(
                record="search_median",
                name=PUBLISHED_SITE_ID,
                radius_km=km,
                n_centers=radius.n_centers,
                n_nodes=radius.n_nodes,
                median_slope_deg=f"{radius.median_slope_deg:.4f}",
            )
        )
    rows.append(
        _row(
            record="center_elevation",
            name=PUBLISHED_SITE_ID,
            radius_km="0",
            elevation_m=f"{report.center_elevation_m:.1f}",
        )
    )
    rows.append(
        _row(
            record="footprint_min",
            name=PUBLISHED_SITE_ID,
            radius_km="7",
            elevation_m=f"{report.footprint_min_m:.1f}",
        )
    )
    rows.append(
        _row(
            record="footprint_max",
            name=PUBLISHED_SITE_ID,
            radius_km="7",
            elevation_m=f"{report.footprint_max_m:.1f}",
        )
    )
    for annulus in report.annuli:
        rows.append(
            _row(
                record="annulus",
                name=annulus.label,
                elevation_m=f"{annulus.mean_m:.1f}",
                n_nodes=annulus.n_nodes,
            )
        )
    for alt in report.alternatives:
        rows.append(
            _row(
                record="alternative",
                name=alt.name,
                radius_km="7",
                lat_deg=f"{alt.lat_deg:.5f}",
                lon_deg=f"{alt.lon_deg:.5f}",
                mean_slope_deg=f"{alt.mean_slope_deg:.4f}",
                roughness_m=f"{alt.roughness_m:.4f}",
            )
        )
    return rows


def render_csv(report: OutlierReport) -> str:
    lines: list[str] = []
    writer_buffer = csv.StringIO(newline="")
    writer = csv.DictWriter(writer_buffer, fieldnames=_CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in report_rows(report):
        writer.writerow(row)
    lines.append(writer_buffer.getvalue())
    return "".join(lines)


def _alternate_sentence(published_slope: float, alternatives: Sequence[AlternativeResult]) -> str:
    lower = [
        alt.name
        for alt in alternatives
        if alt.mean_slope_deg < published_slope
    ]
    higher = [
        alt.name
        for alt in alternatives
        if alt.mean_slope_deg > published_slope
    ]
    parts = ["Every alternate in the table is calculated at a 7 km footprint."]
    if lower:
        parts.append(
            "Lower than the published footprint: " + ", ".join(lower) + "."
        )
    if higher:
        parts.append(
            "Higher than the published footprint: " + ", ".join(higher) + "."
        )
    parts.append(
        "A lower slope at an alternate coordinate does not establish a transcription error."
    )
    return " ".join(parts)


def _hit_sentence(label: str, hit: Hit, radius_km: str) -> str:
    bearing = "undefined at the origin" if hit.bearing_deg is None else f"{hit.bearing_deg:.1f} deg"
    return (
        f"The lowest {radius_km} km mean slope {label} is {hit.mean_slope_deg:.4f} deg "
        f"at offset {hit.offset_m / 1000.0:.3f} km, bearing {bearing}, "
        f"latitude {hit.lat_deg:.5f} deg, longitude {hit.lon_deg:.5f} deg "
        f"(calculated). Roughness recomputed there is {hit.roughness_m:.4f} m (calculated)."
    )


def render_markdown(report: OutlierReport) -> str:
    by_radius = {item.radius_m: item for item in report.radii}
    seven = by_radius[7_000.0]
    three = by_radius[3_000.0]
    relief = report.footprint_max_m - report.footprint_min_m
    end_to_end_deg = math.degrees(math.atan(relief / 7_000.0))
    above_floor_m = report.center_elevation_m - report.footprint_min_m
    inner_gap_m = report.annuli[0].mean_m - report.center_elevation_m
    annulus_pairs = tuple((item.label, item.mean_m) for item in report.annuli)
    lines = [
        "# Unnamed Small Crater outlier check (v2)",
        "",
        "The published coordinate is 23.5 N, 181.1 E (FarView Table 2). "
        "It is not changed. The rendered page of arXiv:2404.03840v1, page 34, "
        "lists Unnamed Small Crater at longitude 181.1, latitude 23.5, type Crater. "
        "The ScienceDirect typeset table was not checked: an automated fetch returned only front matter.",
        "",
        "Table 2 rows increase in longitude. Longitude 178.9 would still sit after "
        "Von Kármán at 177.53 and would stay consistent with that order. "
        "Longitude 1.1 would be the smallest longitude in the table, and the row is not first. "
        "A lower slope at an alternate coordinate does not establish a transcription error.",
        "",
        "The search grid is the v1 east-north grid at 250 m (planning estimate). "
        "Node slope is the v1 central difference on a 500 m baseline, precomputed once. "
        f"Centers are a 1 km lattice (planning estimate) within {SEARCH_RADIUS_M / 1000:.0f} km "
        "(planning estimate). "
        f"The lattice has {seven.n_centers} centers (calculated). "
        "The reported center is the lowest mean slope, then the smaller offset, then the smaller east index, then the smaller north index. "
        "Bearing is degrees clockwise from north and is undefined at the origin. "
        "Roughness is the v1 5 by 5 planar residual, recomputed only at the reported centers. "
        "The 3 km radius is a 6 km diameter (calculated), matching the FarView core diameter of about 6 km in section 3.2 (published).",
        "",
        f"The SLDEM2015 window is rows {report.row0}-{report.row1}, columns {report.col0}-{report.col1}. "
        f"SHA-256 `{report.window_sha256}`.",
        "",
        "## 7 km footprint",
        "",
        f"The published coordinate has mean slope {seven.origin_slope_deg:.4f} deg and "
        f"roughness {seven.origin_roughness_m:.4f} m on {seven.n_nodes} nodes (calculated). "
        "Those figures match `data/candidate_sites_v1.csv`. "
        f"The median footprint mean slope on the 30 km lattice is {seven.median_slope_deg:.4f} deg "
        f"(calculated; {seven.n_centers} centers).",
        "",
        _hit_sentence("within 5 km", seven.best_5km, "7"),
        "",
        _hit_sentence("within 30 km", seven.best_30km, "7"),
        "",
        (
            f"The published 7 km mean is {seven.median_slope_deg - seven.origin_slope_deg:.4f} deg "
            "lower than the lattice median (calculated)."
            if seven.origin_slope_deg <= seven.median_slope_deg
            else (
                f"The published 7 km mean is {seven.origin_slope_deg - seven.median_slope_deg:.4f} deg "
                "higher than the lattice median (calculated)."
            )
        ),
        "",
        "## 3 km footprint",
        "",
        f"The published coordinate has mean slope {three.origin_slope_deg:.4f} deg and "
        f"roughness {three.origin_roughness_m:.4f} m on {three.n_nodes} nodes (calculated). "
        f"The median footprint mean slope on the 30 km lattice is {three.median_slope_deg:.4f} deg "
        f"(calculated; {three.n_centers} centers).",
        "",
        _hit_sentence("within 5 km", three.best_5km, "3"),
        "",
        _hit_sentence("within 30 km", three.best_30km, "3"),
        "",
        (
            f"The 3 km mean at the published coordinate is {three.origin_slope_deg:.4f} deg, "
            f"{seven.origin_slope_deg - three.origin_slope_deg:.4f} deg below the 7 km mean "
            "(calculated)."
            if three.origin_slope_deg <= seven.origin_slope_deg
            else (
                f"The 3 km mean at the published coordinate is {three.origin_slope_deg:.4f} deg, "
                f"{three.origin_slope_deg - seven.origin_slope_deg:.4f} deg above the 7 km mean "
                "(calculated)."
            )
        ),
        "",
        "## Elevation at the published coordinate",
        "",
        f"Center elevation is {report.center_elevation_m:.1f} m (calculated). "
        f"Inside the 7 km footprint the elevation runs from {report.footprint_min_m:.1f} m to "
        f"{report.footprint_max_m:.1f} m, a relief of {relief:.1f} m (calculated). "
        f"The center is {above_floor_m:.1f} m above the footprint minimum (calculated). "
        f"A straight line from that minimum to the maximum over 7 km would slope "
        f"{end_to_end_deg:.2f} deg (calculated).",
        "",
        "| annulus_km | mean_elevation_m | n_nodes |",
        "| --- | --- | --- |",
    ]
    for annulus in report.annuli:
        lines.append(
            f"| {annulus.label} | {annulus.mean_m:.1f} | {annulus.n_nodes} |"
        )
    lines.extend(
        [
            "",
            "Annulus means are calculated. The first bin includes its outer edge. Later bins exclude the inner edge.",
            "",
            relief_statement(report.center_elevation_m, annulus_pairs),
            "",
            monotonic_annulus_statement([item.mean_m for item in report.annuli]),
            "",
            (
                f"The {report.annuli[0].label} km mean is {inner_gap_m:.1f} m above the center "
                "(calculated), so the inner disk is not a flat floor at the center elevation."
                if inner_gap_m > 1.0
                else (
                    f"The {report.annuli[0].label} km mean is within {abs(inner_gap_m):.1f} m of the center "
                    "(calculated)."
                )
            ),
            "",
            inner_outer_statement(
                report.annuli[0].label,
                report.annuli[0].mean_m,
                report.annuli[-1].label,
                report.annuli[-1].mean_m,
            ),
            "",
            "## Alternate coordinates, 7 km footprint",
            "",
            "Each alternate is the published numbers with one sign or reflection changed. "
            "The footprint is centered on that coordinate. No lattice search is run.",
            "",
            "| name | lat_deg | lon_deg | mean_slope_deg | roughness_m |",
            "| --- | --- | --- | --- | --- |",
            f"| published | {report.lat_deg:.1f} | {report.lon_deg:.1f} | {seven.origin_slope_deg:.4f} | {seven.origin_roughness_m:.4f} |",
        ]
    )
    for alt in report.alternatives:
        lines.append(
            f"| {alt.name} | {alt.lat_deg:.1f} | {alt.lon_deg:.1f} | "
            f"{alt.mean_slope_deg:.4f} | {alt.roughness_m:.4f} |"
        )
    lines.extend(
        [
            "",
            "Slopes and roughness values in this table are calculated.",
            "",
            _alternate_sentence(seven.origin_slope_deg, report.alternatives),
            "",
        ]
    )
    return "\n".join(lines)


def write_outlier_check(
    *,
    cache_dir: str | Path,
    sites_csv: str | Path,
    output_csv: str | Path,
    output_md: str | Path,
) -> OutlierReport:
    report = build_report(Path(cache_dir), Path(sites_csv))
    csv_path = Path(output_csv)
    md_path = Path(output_md)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(render_csv(report), encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.outlier_check",
        description=(
            "Search for a flatter footprint near Unnamed Small Crater and "
            "score four alternate coordinates. The published coordinate is not changed."
        ),
    )
    parser.add_argument("--cache-dir", default="data/raw")
    parser.add_argument("--sites", default="data/candidate_sites_v1.csv")
    parser.add_argument("--output-csv", default="results/outlier_check_v2.csv")
    parser.add_argument("--output-md", default="results/outlier_check_v2.md")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        write_outlier_check(
            cache_dir=args.cache_dir,
            sites_csv=args.sites,
            output_csv=args.output_csv,
            output_md=args.output_md,
        )
    except (OutlierError, ExtractError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.output_csv}")
    print(f"wrote {args.output_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
