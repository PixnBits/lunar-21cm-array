"""Kaguya TC 7.40 m/px terrain-access comparison for the top three Variant A sites.

The access term matches sim/site_fom_v3.py: a 500 m disk (assumption), a
1000 m search (DEC-005 maximum baseline, calculated), and a 250 m lattice
(assumption, 49 centers). Slope is a two-pixel central difference. Roughness
is the plane-fit RMS divided by N. Terrain access is the mean of the slope
score and the roughness score after each is rounded to 6 decimals.

Kaguya samples are gaps when they equal DUMMY or fall outside the label's
valid range. A slope sample additionally needs four valid cardinal neighbours.
The DEC-012 Variant A ranking of record is not modified.

`--fetch` reads JAXA tiles into the external cache and writes the access
table. `--write-doc` regenerates the comparison from committed tables and
does not use the network or the cache.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from array import array
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
from io import StringIO
from pathlib import Path
from typing import Mapping, Sequence, TextIO

from sim.kaguya_tc_fetch import (
    ALLOWED_HOST,
    BODY_RADIUS_KM,
    DATASET_ID,
    DEFAULT_CACHE,
    DUMMY,
    IMAGE_BYTES,
    MAP_RESOLUTION,
    OFFSET,
    PRODUCTS,
    RETRIEVAL_DATE,
    SAMPLE_BYTES,
    SCALING_FACTOR,
    TcLabel,
    TcProduct,
    VALID_MAXIMUM,
    VALID_MINIMUM,
    KaguyaTcError,
    cache_image,
    cache_label,
    count_window_samples,
    decode_msb_i16,
    ensure_cache_dir,
    extract_window_bytes,
    parse_tc_label,
    require_private_cache,
    pixel_latlon,
    sha256_bytes,
    write_bytes_atomic,
)
from sim.site_fom_v3 import (
    DISK_RADIUS_M,
    FOOTPRINT_LATTICE_SPACING_M,
    FOOTPRINT_RADIUS_M,
    LE_CONTE_SLOPE_LIMIT_DEG,
    MIN_DISK_PIXELS,
    ROUGHNESS_LIMIT_M,
    SLOPE_LIMIT_DEG,
    SLOPE_LIMITS_DEG,
    SiteFomV3Error,
    TileGeometry,
    bearing_deg,
    equator_m_per_px,
    ew_baseline_m,
    lattice_offsets,
    ns_baseline_m,
    offset_latlon,
    pixels_in_disk,
    plane_rms_m,
    rounded_access,
    window_bounds,
)

COVER_RADIUS_M = FOOTPRINT_RADIUS_M + DISK_RADIUS_M
LATTICE_COUNT = 49
ACCESS_REL = Path("data/kaguya_tc_access_v1.csv")
MANIFEST_REL = Path("data/kaguya_tc_manifest_v1.json")
SLDEM_ACCESS_REL = Path("data/site_access_v3.csv")
FOM_REL = Path("results/site_fom_v3.csv")
COMPARISON_CSV_REL = Path("results/kaguya_tc_comparison_v1.csv")
COMPARISON_MD_REL = Path("results/kaguya_tc_comparison_v1.md")
DOC_REL = Path("docs/kaguya-tc-comparison-v1.md")
RANKING_NOTE = "DEC-012 Variant A ranking of record is unchanged."


class UnscorableDisk(Exception):
    """A disk lacks enough valid samples for a slope and a plane."""


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _fmt(value: float, digits: int) -> str:
    return f"{value:.{digits}f}"


def _en_key(east_m: float, north_m: float) -> tuple[str, str]:
    return (_fmt(east_m, 2), _fmt(north_m, 2))


def percentile_type7(values: Sequence[float], q: float) -> float:
    """Hyndman-Fan type 7. h = (n - 1) q, linear between adjacent order statistics."""
    if not 0.0 <= q <= 1.0:
        raise KaguyaTcError("percentile q is outside [0, 1]")
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        raise KaguyaTcError("percentile of an empty sample")
    if count == 1:
        return ordered[0]
    position = (count - 1) * q
    low = math.floor(position)
    high = math.ceil(position)
    if ordered[low] == ordered[high]:
        return ordered[low]
    weight = position - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def slope_deg_from_neighbours(
    z_east: float,
    z_west: float,
    z_north: float,
    z_south: float,
    lat_deg: float,
    *,
    radius_m: float,
    ppd: float,
) -> float:
    """Same expression as site_fom_v3.slope_deg_at. North is the preceding row."""
    ns_m = ns_baseline_m(radius_m, ppd)
    ew_m = ew_baseline_m(lat_deg, radius_m, ppd)
    gx = (z_east - z_west) / ew_m
    gy = (z_north - z_south) / ns_m
    return math.degrees(math.atan(math.hypot(gx, gy)))


def sub_fmt(left: str, right: str, digits: int) -> str:
    """left - right, rounded half-even to ``digits`` decimal places."""
    delta = Decimal(left) - Decimal(right)
    quant = Decimal(1).scaleb(-digits)
    rounded = delta.quantize(quant, rounding=ROUND_HALF_EVEN)
    return f"{rounded:.{digits}f}"


def hypot_fmt(east_m: str, north_m: str, digits: int = 2) -> str:
    return _fmt(math.hypot(float(Decimal(east_m)), float(Decimal(north_m))), digits)


def best_disk_shift(
    kaguya_east: str,
    kaguya_north: str,
    sldem_east: str,
    sldem_north: str,
) -> tuple[str, str, str]:
    """Kaguya best-disk center minus the SLDEM best-disk center, in meters."""
    east = sub_fmt(kaguya_east, sldem_east, 2)
    north = sub_fmt(kaguya_north, sldem_north, 2)
    return east, north, hypot_fmt(east, north, 2)


def rounded_pair_mean(slope_score: str, rough_score: str) -> str:
    return _fmt((float(slope_score) + float(rough_score)) / 2.0, 6)


def _disk_column_names(prefix: str) -> tuple[str, ...]:
    return (
        f"{prefix}_east_m",
        f"{prefix}_north_m",
        f"{prefix}_offset_m",
        f"{prefix}_bearing_deg",
        f"{prefix}_pixel_count",
        f"{prefix}_valid_elev_count",
        f"{prefix}_gap_count",
        f"{prefix}_dummy_count",
        f"{prefix}_gap_fraction",
        f"{prefix}_valid_slope_count",
        f"{prefix}_mean_slope_deg",
        f"{prefix}_slope_p50_deg",
        f"{prefix}_slope_p90_deg",
        f"{prefix}_slope_p95_deg",
        f"{prefix}_slope_p99_deg",
        f"{prefix}_slope_max_deg",
        f"{prefix}_frac_le_5",
        f"{prefix}_frac_le_10",
        f"{prefix}_frac_le_15",
        f"{prefix}_roughness_m",
        f"{prefix}_slope_score_5",
        f"{prefix}_slope_score_10",
        f"{prefix}_slope_score_15",
        f"{prefix}_rough_score",
        f"{prefix}_access_5",
        f"{prefix}_access_10",
        f"{prefix}_access_15",
    )


ACCESS_COLUMNS: tuple[str, ...] = (
    "site_id",
    "lat_deg",
    "lon_deg",
    "product_id",
    "label_sha256",
    "image_sha256",
    "disk_radius_m",
    "search_radius_m",
    "lattice_spacing_m",
    "lattice_count",
    "lattice_scored_count",
    "equator_m_per_px",
    "slope_baseline_ns_m",
    "slope_baseline_ew_m",
    "row_start",
    "row_end",
    "col_start",
    "col_end",
    "window_pixel_count",
    "window_valid_count",
    "window_gap_count",
    "window_dummy_count",
    "window_gap_fraction",
    "window_bytes",
    "window_sha256",
    *_disk_column_names("centred"),
    *_disk_column_names("best"),
    *_disk_column_names("at_sldem"),
)

COMPARISON_EXTRA: tuple[str, ...] = (
    "variant_a_rank",
    "variant_a_fom",
    "sldem_slope_baseline_ns_m",
    "sldem_slope_baseline_ew_m",
    "sldem_centred_mean_slope_deg",
    "sldem_centred_roughness_m",
    "sldem_centred_access_5",
    "sldem_best_east_m",
    "sldem_best_north_m",
    "sldem_best_offset_m",
    "sldem_best_mean_slope_deg",
    "sldem_best_roughness_m",
    "sldem_best_access_5",
    "delta_best_mean_slope_deg",
    "delta_best_roughness_m",
    "delta_best_terrain_access",
    "best_shift_east_m",
    "best_shift_north_m",
    "best_shift_distance_m",
    "delta_same_center_mean_slope_deg",
    "delta_same_center_roughness_m",
    "delta_same_center_terrain_access",
    "delta_centred_mean_slope_deg",
    "delta_centred_roughness_m",
    "delta_centred_terrain_access",
)

COMPARISON_COLUMNS: tuple[str, ...] = ACCESS_COLUMNS + COMPARISON_EXTRA


@dataclass
class Grid:
    row0: int
    row1: int
    col0: int
    col1: int
    ncols: int
    dn: array
    valid: bytearray
    elev: array
    slope_ok: bytearray
    slope: array
    dummy: int

    def index(self, row: int, col: int) -> int:
        if row < self.row0 or row > self.row1 or col < self.col0 or col > self.col1:
            raise KaguyaTcError(f"sample row {row} col {col} is outside the extracted window")
        return (row - self.row0) * self.ncols + (col - self.col0)


@dataclass(frozen=True)
class DiskReport:
    east_m: float
    north_m: float
    offset_m: float
    bearing_deg: float
    pixel_count: int
    valid_elev_count: int
    gap_count: int
    dummy_count: int
    gap_fraction: float
    valid_slope_count: int
    mean_slope_deg: float
    slope_p50_deg: float
    slope_p90_deg: float
    slope_p95_deg: float
    slope_p99_deg: float
    slope_max_deg: float
    frac_le_5: float
    frac_le_10: float
    frac_le_15: float
    roughness_m: float
    slope_score_5: float
    slope_score_10: float
    slope_score_15: float
    rough_score: float
    access_5: float
    access_10: float
    access_15: float

    def fields(self, prefix: str) -> dict[str, str]:
        return {
            f"{prefix}_east_m": _fmt(self.east_m, 2),
            f"{prefix}_north_m": _fmt(self.north_m, 2),
            f"{prefix}_offset_m": _fmt(self.offset_m, 2),
            f"{prefix}_bearing_deg": _fmt(self.bearing_deg, 2),
            f"{prefix}_pixel_count": str(self.pixel_count),
            f"{prefix}_valid_elev_count": str(self.valid_elev_count),
            f"{prefix}_gap_count": str(self.gap_count),
            f"{prefix}_dummy_count": str(self.dummy_count),
            f"{prefix}_gap_fraction": _fmt(self.gap_fraction, 6),
            f"{prefix}_valid_slope_count": str(self.valid_slope_count),
            f"{prefix}_mean_slope_deg": _fmt(self.mean_slope_deg, 6),
            f"{prefix}_slope_p50_deg": _fmt(self.slope_p50_deg, 6),
            f"{prefix}_slope_p90_deg": _fmt(self.slope_p90_deg, 6),
            f"{prefix}_slope_p95_deg": _fmt(self.slope_p95_deg, 6),
            f"{prefix}_slope_p99_deg": _fmt(self.slope_p99_deg, 6),
            f"{prefix}_slope_max_deg": _fmt(self.slope_max_deg, 6),
            f"{prefix}_frac_le_5": _fmt(self.frac_le_5, 6),
            f"{prefix}_frac_le_10": _fmt(self.frac_le_10, 6),
            f"{prefix}_frac_le_15": _fmt(self.frac_le_15, 6),
            f"{prefix}_roughness_m": _fmt(self.roughness_m, 6),
            f"{prefix}_slope_score_5": _fmt(self.slope_score_5, 6),
            f"{prefix}_slope_score_10": _fmt(self.slope_score_10, 6),
            f"{prefix}_slope_score_15": _fmt(self.slope_score_15, 6),
            f"{prefix}_rough_score": _fmt(self.rough_score, 6),
            f"{prefix}_access_5": _fmt(self.access_5, 6),
            f"{prefix}_access_10": _fmt(self.access_10, 6),
            f"{prefix}_access_15": _fmt(self.access_15, 6),
        }


def tile_geometry(label: TcLabel) -> TileGeometry:
    return TileGeometry(
        tile_id=label.product_id,
        ppd=label.map_resolution,
        radius_m=label.radius_km * 1000.0,
        center_lat_deg=label.center_lat_deg,
        center_lon_deg=label.center_lon_deg,
        line_offset=label.line_offset,
        sample_offset=label.sample_offset,
        lines=label.lines,
        samples=label.samples,
        minimum_km=label.minimum_m / 1000.0,
        maximum_km=label.maximum_m / 1000.0,
        map_scale_km=label.map_scale_km,
        minimum_lat_deg=label.minimum_lat_deg,
        maximum_lat_deg=label.maximum_lat_deg,
        westernmost_deg=label.westernmost_deg,
        easternmost_deg=label.easternmost_deg,
    )


def cover_bounds(geo: TileGeometry, lat_deg: float, lon_deg: float) -> tuple[int, int, int, int]:
    """Rectangle covering the 1500 m radius and every scored disk, plus one stencil pixel."""
    min_row = 10**12
    max_row = -1
    min_col = 10**12
    max_col = -1

    def take(found: Sequence[tuple[int, int, float, float]]) -> None:
        nonlocal min_row, max_row, min_col, max_col
        for row, col, _east, _north in found:
            if row < min_row:
                min_row = row
            if row > max_row:
                max_row = row
            if col < min_col:
                min_col = col
            if col > max_col:
                max_col = col

    try:
        take(pixels_in_disk(geo, lat_deg, lon_deg, COVER_RADIUS_M))
        for east, north in lattice_offsets(FOOTPRINT_RADIUS_M, FOOTPRINT_LATTICE_SPACING_M):
            center_lat, center_lon = offset_latlon(lat_deg, lon_deg, east, north, geo.radius_m)
            take(pixels_in_disk(geo, center_lat, center_lon, DISK_RADIUS_M))
    except SiteFomV3Error as exc:
        raise KaguyaTcError(str(exc)) from exc
    if max_row < 0:
        raise KaguyaTcError("cover window is empty")
    try:
        return window_bounds(
            [(min_row, min_col, 0.0, 0.0), (max_row, max_col, 0.0, 0.0)],
            lines=geo.lines,
            samples=geo.samples,
        )
    except SiteFomV3Error as exc:
        raise KaguyaTcError(str(exc)) from exc


def prepare_grid(blob: bytes, label: TcLabel, row0: int, row1: int, col0: int, col1: int) -> Grid:
    dn = decode_msb_i16(blob)
    ncols = col1 - col0 + 1
    nrows = row1 - row0 + 1
    if len(dn) != nrows * ncols:
        raise KaguyaTcError("window sample count does not match its bounds")
    valid = bytearray(len(dn))
    elev = array("d", [0.0]) * len(dn)
    slope_ok = bytearray(len(dn))
    slope = array("d", [0.0]) * len(dn)
    radius_m = label.radius_km * 1000.0
    scale = label.scaling_factor
    offset = label.offset
    for index, sample in enumerate(dn):
        if sample == label.dummy or sample < label.valid_minimum or sample > label.valid_maximum:
            continue
        valid[index] = 1
        elev[index] = sample * scale + offset
    grid = Grid(
        row0=row0,
        row1=row1,
        col0=col0,
        col1=col1,
        ncols=ncols,
        dn=dn,
        valid=valid,
        elev=elev,
        slope_ok=slope_ok,
        slope=slope,
        dummy=label.dummy,
    )
    for row in range(row0, row1 + 1):
        for col in range(col0, col1 + 1):
            center = grid.index(row, col)
            if not valid[center]:
                continue
            neighbours: list[int] = []
            inside = True
            for nrow, ncol in ((row, col + 1), (row, col - 1), (row - 1, col), (row + 1, col)):
                if nrow < row0 or nrow > row1 or ncol < col0 or ncol > col1:
                    inside = False
                    break
                neighbour = grid.index(nrow, ncol)
                if not valid[neighbour]:
                    inside = False
                    break
                neighbours.append(neighbour)
            if not inside:
                continue
            east_i, west_i, north_i, south_i = neighbours
            lat, _lon = pixel_latlon(label, row, col)
            slope_ok[center] = 1
            slope[center] = slope_deg_from_neighbours(
                elev[east_i],
                elev[west_i],
                elev[north_i],
                elev[south_i],
                lat,
                radius_m=radius_m,
                ppd=label.map_resolution,
            )
    return grid


def compute_disk(
    grid: Grid,
    geo: TileGeometry,
    lat_deg: float,
    lon_deg: float,
    east_m: float,
    north_m: float,
    disk_radius_m: float,
) -> DiskReport:
    try:
        center_lat, center_lon = offset_latlon(lat_deg, lon_deg, east_m, north_m, geo.radius_m)
        pixels = pixels_in_disk(geo, center_lat, center_lon, disk_radius_m)
    except SiteFomV3Error as exc:
        raise KaguyaTcError(str(exc)) from exc
    slopes: list[float] = []
    samples: list[tuple[float, float, float]] = []
    gap_count = 0
    dummy_count = 0
    valid_elev = 0
    for row, col, east, north in pixels:
        index = grid.index(row, col)
        if not grid.valid[index]:
            gap_count += 1
            if grid.dn[index] == grid.dummy:
                dummy_count += 1
            continue
        valid_elev += 1
        samples.append((east, north, grid.elev[index]))
        if grid.slope_ok[index]:
            slopes.append(grid.slope[index])
            continue
        # A missing slope at an in-window pixel is a gap in the stencil.
        # A neighbour outside the window means the crop is short.
        grid.index(row, col + 1)
        grid.index(row, col - 1)
        grid.index(row - 1, col)
        grid.index(row + 1, col)
    pixel_count = len(pixels)
    if gap_count + valid_elev != pixel_count:
        raise KaguyaTcError("disk gap count does not partition the disk")
    if not slopes or valid_elev < MIN_DISK_PIXELS:
        raise UnscorableDisk(
            f"disk at ({east_m:.2f}, {north_m:.2f}) m has {valid_elev} valid elevations "
            f"and {len(slopes)} valid slopes"
        )
    try:
        roughness = plane_rms_m(samples)
    except SiteFomV3Error as exc:
        raise UnscorableDisk(str(exc)) from exc
    count = len(slopes)
    mean_slope = sum(slopes) / count
    frac5 = sum(1.0 for slope in slopes if slope <= 5.0) / count
    frac10 = sum(1.0 for slope in slopes if slope <= 10.0) / count
    frac15 = sum(1.0 for slope in slopes if slope <= LE_CONTE_SLOPE_LIMIT_DEG) / count
    try:
        score5 = rounded_access(mean_slope, frac5, roughness, 5.0)
        score10 = rounded_access(mean_slope, frac10, roughness, 10.0)
        score15 = rounded_access(mean_slope, frac15, roughness, LE_CONTE_SLOPE_LIMIT_DEG)
    except SiteFomV3Error as exc:
        raise KaguyaTcError(str(exc)) from exc
    if score5[2] != score10[2] or score5[2] != score15[2]:
        raise KaguyaTcError("roughness score depends on the slope limit")
    return DiskReport(
        east_m=east_m,
        north_m=north_m,
        offset_m=math.hypot(east_m, north_m),
        bearing_deg=bearing_deg(east_m, north_m),
        pixel_count=pixel_count,
        valid_elev_count=valid_elev,
        gap_count=gap_count,
        dummy_count=dummy_count,
        gap_fraction=gap_count / pixel_count,
        valid_slope_count=count,
        mean_slope_deg=mean_slope,
        slope_p50_deg=percentile_type7(slopes, 0.50),
        slope_p90_deg=percentile_type7(slopes, 0.90),
        slope_p95_deg=percentile_type7(slopes, 0.95),
        slope_p99_deg=percentile_type7(slopes, 0.99),
        slope_max_deg=max(slopes),
        frac_le_5=frac5,
        frac_le_10=frac10,
        frac_le_15=frac15,
        roughness_m=roughness,
        slope_score_5=score5[0],
        slope_score_10=score10[0],
        slope_score_15=score15[0],
        rough_score=score5[2],
        access_5=score5[3],
        access_10=score10[3],
        access_15=score15[3],
    )


def score_lattice(
    grid: Grid,
    geo: TileGeometry,
    lat_deg: float,
    lon_deg: float,
    *,
    disk_radius_m: float = DISK_RADIUS_M,
    search_radius_m: float = FOOTPRINT_RADIUS_M,
    spacing_m: float = FOOTPRINT_LATTICE_SPACING_M,
) -> tuple[dict[tuple[str, str], DiskReport | None], list[tuple[str, str]]]:
    """Score every lattice center. None marks a disk that cannot be scored."""
    found: dict[tuple[str, str], DiskReport | None] = {}
    order: list[tuple[str, str]] = []
    try:
        offsets = lattice_offsets(search_radius_m, spacing_m)
    except SiteFomV3Error as exc:
        raise KaguyaTcError(str(exc)) from exc
    for east, north in offsets:
        key = _en_key(east, north)
        order.append(key)
        try:
            found[key] = compute_disk(grid, geo, lat_deg, lon_deg, east, north, disk_radius_m)
        except UnscorableDisk:
            found[key] = None
    return found, order


def choose_best(
    found: Mapping[tuple[str, str], DiskReport | None],
    order: Sequence[tuple[str, str]],
) -> DiskReport:
    """Highest rounded 5 deg access. Ties keep the earlier lattice center."""
    best: DiskReport | None = None
    for key in order:
        report = found[key]
        if report is None:
            continue
        if best is None or report.access_5 > best.access_5:
            best = report
    if best is None:
        raise KaguyaTcError("no scorable 500 m disk lies inside the 1 km lattice")
    return best


def _csv_text(columns: Sequence[str], rows: Sequence[Mapping[str, str]]) -> str:
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: row[key] for key in columns})
    return buffer.getvalue()


def _read_csv(path: Path) -> list[dict[str, str]]:
    if path.is_symlink():
        raise KaguyaTcError(f"refusing symlinked table: {path}")
    if not path.is_file():
        raise KaguyaTcError(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise KaguyaTcError(f"{path.name} has no header")
        rows = []
        for raw in reader:
            row = {
                (key or "").strip(): (value.strip() if isinstance(value, str) else "")
                for key, value in raw.items()
            }
            if any(row.values()):
                rows.append(row)
        return rows


def _load_json(path: Path) -> dict[str, object]:
    if path.is_symlink():
        raise KaguyaTcError(f"refusing symlinked manifest: {path}")
    if not path.is_file():
        raise KaguyaTcError(f"missing {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise KaguyaTcError(f"{path.name} is not valid JSON") from exc
    if not isinstance(raw, dict):
        raise KaguyaTcError(f"{path.name} must be an object")
    return raw


def _index(rows: Sequence[Mapping[str, str]], name: str) -> dict[str, Mapping[str, str]]:
    indexed: dict[str, Mapping[str, str]] = {}
    for row in rows:
        site_id = row.get("site_id", "")
        if not site_id:
            raise KaguyaTcError(f"{name} has an empty site_id")
        if site_id in indexed:
            raise KaguyaTcError(f"{name} repeats {site_id}")
        indexed[site_id] = row
    return indexed


def _sha_ok(value: str) -> bool:
    return len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _pins(manifest: Mapping[str, object] | None) -> dict[str, tuple[str | None, str | None]]:
    pins: dict[str, tuple[str | None, str | None]] = {}
    if manifest is None:
        return pins
    tiles = manifest.get("tiles")
    if not isinstance(tiles, list):
        return pins
    for entry in tiles:
        if not isinstance(entry, dict) or "product_id" not in entry:
            continue
        label = entry.get("label_sha256")
        image = entry.get("image_sha256")
        pins[str(entry["product_id"])] = (
            str(label) if isinstance(label, str) else None,
            str(image) if isinstance(image, str) else None,
        )
    return pins


def _sldem_centers(root: Path) -> dict[str, tuple[str, str]]:
    rows = _index(_read_csv(root / SLDEM_ACCESS_REL), SLDEM_ACCESS_REL.name)
    centers: dict[str, tuple[str, str]] = {}
    for product in PRODUCTS:
        row = rows.get(product.site_id)
        if row is None:
            raise KaguyaTcError(f"site_access_v3.csv is missing {product.site_id}")
        centers[product.site_id] = (row["foot5_east_m"], row["foot5_north_m"])
    return centers


def _baseline_strings(lat_deg: float, radius_m: float) -> tuple[str, str, str]:
    equator = _fmt(equator_m_per_px(radius_m, MAP_RESOLUTION), 6)
    ns_m = _fmt(ns_baseline_m(radius_m, MAP_RESOLUTION), 6)
    ew_m = _fmt(ew_baseline_m(lat_deg, radius_m, MAP_RESOLUTION), 6)
    return equator, ns_m, ew_m


def _access_row(
    product: TcProduct,
    label: TcLabel,
    *,
    label_sha: str,
    image_sha: str,
    bounds: tuple[int, int, int, int],
    window_blob: bytes,
    window_counts: tuple[int, int, int, int],
    centred: DiskReport,
    best: DiskReport,
    at_sldem: DiskReport,
    scored_count: int,
) -> dict[str, str]:
    row0, row1, col0, col1 = bounds
    total, valid, gap, dummy_count = window_counts
    radius_m = label.radius_km * 1000.0
    equator, ns_m, ew_m = _baseline_strings(product.lat_deg, radius_m)
    if best.access_5 < centred.access_5:
        raise KaguyaTcError(f"{product.site_id} best disk scores below the centred disk")
    if best.offset_m > FOOTPRINT_RADIUS_M + 1e-6:
        raise KaguyaTcError(f"{product.site_id} best disk is outside the 1 km search")
    row: dict[str, str] = {
        "site_id": product.site_id,
        "lat_deg": _fmt(product.lat_deg, 1),
        "lon_deg": _fmt(product.lon_deg, 1),
        "product_id": product.product_id,
        "label_sha256": label_sha,
        "image_sha256": image_sha,
        "disk_radius_m": _fmt(DISK_RADIUS_M, 1),
        "search_radius_m": _fmt(FOOTPRINT_RADIUS_M, 1),
        "lattice_spacing_m": _fmt(FOOTPRINT_LATTICE_SPACING_M, 1),
        "lattice_count": str(LATTICE_COUNT),
        "lattice_scored_count": str(scored_count),
        "equator_m_per_px": equator,
        "slope_baseline_ns_m": ns_m,
        "slope_baseline_ew_m": ew_m,
        "row_start": str(row0),
        "row_end": str(row1),
        "col_start": str(col0),
        "col_end": str(col1),
        "window_pixel_count": str(total),
        "window_valid_count": str(valid),
        "window_gap_count": str(gap),
        "window_dummy_count": str(dummy_count),
        "window_gap_fraction": _fmt(gap / total, 6),
        "window_bytes": str(len(window_blob)),
        "window_sha256": sha256_bytes(window_blob),
    }
    row.update(centred.fields("centred"))
    row.update(best.fields("best"))
    row.update(at_sldem.fields("at_sldem"))
    if rounded_pair_mean(row["centred_slope_score_5"], row["centred_rough_score"]) != row["centred_access_5"]:
        raise KaguyaTcError(f"{product.site_id} centred access is not the rounded mean of its scores")
    if rounded_pair_mean(row["best_slope_score_5"], row["best_rough_score"]) != row["best_access_5"]:
        raise KaguyaTcError(f"{product.site_id} best access is not the rounded mean of its scores")
    return row


def _manifest(
    tile_entries: Sequence[Mapping[str, object]],
    site_entries: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    offsets = lattice_offsets(FOOTPRINT_RADIUS_M, FOOTPRINT_LATTICE_SPACING_M)
    if len(offsets) != LATTICE_COUNT or offsets[0] != (0.0, 0.0):
        raise KaguyaTcError("the 1 km lattice is not the 49-center grid with the origin first")
    radius_m = BODY_RADIUS_KM * 1000.0
    return {
        "manifest_version": 1,
        "retrieval_date": RETRIEVAL_DATE,
        "dataset_id": DATASET_ID,
        "host": ALLOWED_HOST,
        "dec012_ranking_modified": False,
        "ranking_note": RANKING_NOTE,
        "pixels_per_degree": 4096,
        "lines": 12288,
        "samples": 12288,
        "sample_type": "MSB_INTEGER",
        "sample_bits": 16,
        "image_bytes": IMAGE_BYTES,
        "body_radius_km": BODY_RADIUS_KM,
        "equator_m_per_px": _fmt(equator_m_per_px(radius_m, MAP_RESOLUTION), 6),
        "ns_baseline_m": _fmt(ns_baseline_m(radius_m, MAP_RESOLUTION), 6),
        "scaling_factor": SCALING_FACTOR,
        "offset": OFFSET,
        "dummy": DUMMY,
        "valid_minimum": VALID_MINIMUM,
        "valid_maximum": VALID_MAXIMUM,
        "registration": {
            "row": "line - 1",
            "col": "sample - 1",
            "lat_deg": "(LINE_PROJECTION_OFFSET - row) / 4096",
            "lon_deg": "(col - SAMPLE_PROJECTION_OFFSET) / 4096",
            "corner_tolerance_deg": CORNER_TOLERANCE_DEG_TEXT,
        },
        "window_layout": (
            "row-major MSB int16, rows row_start..row_end and columns col_start..col_end "
            "inclusive, no header. The rectangle covers every pixel center within 1500 m "
            "of the site and every pixel center in a scored 500 m disk, plus one slope-stencil pixel."
        ),
        "gap_rule": (
            "A sample is a gap when it equals DUMMY or lies outside [VALID_MINIMUM, VALID_MAXIMUM]. "
            "Slope uses a pixel only when that pixel and its four cardinal neighbours are valid. "
            "Roughness uses every valid in-disk elevation. Slope fractions use the valid-slope count."
        ),
        "percentile": "Hyndman-Fan type 7, h = (n - 1) q, on the valid-slope sample",
        "access_definition": {
            "disk_radius_m": DISK_RADIUS_M,
            "disk_radius_label": "assumption",
            "search_radius_m": FOOTPRINT_RADIUS_M,
            "search_radius_label": "DEC-005 maximum baseline, calculated",
            "lattice_spacing_m": FOOTPRINT_LATTICE_SPACING_M,
            "lattice_spacing_label": "assumption",
            "lattice_count": LATTICE_COUNT,
            "cover_radius_m": COVER_RADIUS_M,
            "tie_break": (
                "higher rounded 5 deg terrain access, then smaller offset, then smaller bearing, "
                "then smaller east, then smaller north"
            ),
            "slope_limit_deg": SLOPE_LIMIT_DEG,
            "slope_limit_label": "assumption",
            "slope_limit_10_deg": 10.0,
            "slope_limit_10_label": "assumption",
            "slope_limit_15_deg": LE_CONTE_SLOPE_LIMIT_DEG,
            "slope_limit_15_label": "planning estimate",
            "roughness_limit_m": ROUGHNESS_LIMIT_M,
            "roughness_limit_label": "planning estimate",
            "roughness_note": (
                "Le Conte et al. 2023 arXiv:2307.11616, under 20 m on a 200 m scale, "
                "applied to the 1000 m disk diameter as an assumption"
            ),
            "component_weights": "mean of rounded slope score and rounded roughness score",
            "component_weights_label": "assumption",
            "plane_rms": "sqrt(sum of squared residuals / N), same N convention as site_fom_v3",
        },
        "tiles": list(tile_entries),
        "sites": list(site_entries),
    }


CORNER_TOLERANCE_DEG_TEXT = "5e-7"


def _label_entry(product: TcProduct, label: TcLabel, label_sha: str, image_sha: str) -> dict[str, object]:
    return {
        "site_id": product.site_id,
        "product_id": label.product_id,
        "label_url": product.label_url,
        "image_url": product.image_url,
        "label_sha256": label_sha,
        "image_sha256": image_sha,
        "image_bytes": IMAGE_BYTES,
        "product_version_id": label.product_version_id,
        "product_creation_time": label.product_creation_time,
        "line_projection_offset": _fmt(label.line_offset, 6),
        "sample_projection_offset": _fmt(label.sample_offset, 6),
        "map_scale_km": format(label.map_scale_km, ".16g"),
        "upper_left_lat_deg": _fmt(label.upper_left_lat, 6),
        "upper_left_lon_deg": _fmt(label.upper_left_lon, 6),
        "lower_right_lat_deg": _fmt(label.lower_right_lat, 6),
        "lower_right_lon_deg": _fmt(label.lower_right_lon, 6),
        "corner_abs_diff_max_deg": _fmt(label.corner_abs_diff_max_deg, 12),
        "minimum_m": label.minimum_m,
        "maximum_m": label.maximum_m,
        "qa_percent_dummy_pixel": _fmt(label.qa_percent_dummy, 6),
        "qa_percent_good_pixel": _fmt(label.qa_percent_good, 6),
    }


def _site_entry(row: Mapping[str, str]) -> dict[str, object]:
    return {
        "site_id": row["site_id"],
        "product_id": row["product_id"],
        "window_sha256": row["window_sha256"],
        "window_bytes": int(row["window_bytes"]),
        "window_gap_count": int(row["window_gap_count"]),
        "window_dummy_count": int(row["window_dummy_count"]),
        "row_start": int(row["row_start"]),
        "row_end": int(row["row_end"]),
        "col_start": int(row["col_start"]),
        "col_end": int(row["col_end"]),
        "centred_access_5": row["centred_access_5"],
        "best_east_m": row["best_east_m"],
        "best_north_m": row["best_north_m"],
        "best_access_5": row["best_access_5"],
        "at_sldem_east_m": row["at_sldem_east_m"],
        "at_sldem_north_m": row["at_sldem_north_m"],
        "at_sldem_access_5": row["at_sldem_access_5"],
        "lattice_scored_count": int(row["lattice_scored_count"]),
    }


def fetch_study(root: Path, cache: Path, stderr: TextIO, *, accept_new_data: bool) -> None:
    """Download or reuse pinned tiles, then write the access table and render."""
    ensure_cache_dir(cache, root)
    manifest_path = root / MANIFEST_REL
    if manifest_path.is_symlink():
        raise KaguyaTcError(f"refusing symlinked manifest: {manifest_path}")
    existing: dict[str, object] | None
    if manifest_path.is_file():
        existing = _load_json(manifest_path)
    elif accept_new_data:
        existing = None
    else:
        raise KaguyaTcError(
            "missing data/kaguya_tc_manifest_v1.json; pass --accept-new-data to record tile hashes"
        )
    pins = _pins(existing)
    centers = _sldem_centers(root)
    if len(lattice_offsets(FOOTPRINT_RADIUS_M, FOOTPRINT_LATTICE_SPACING_M)) != LATTICE_COUNT:
        raise KaguyaTcError("lattice center count is not 49")
    access_rows: list[dict[str, str]] = []
    tile_entries: list[dict[str, object]] = []
    for product in PRODUCTS:
        label_pin, image_pin = pins.get(product.product_id, (None, None))
        label_path = cache / f"{product.product_id}.lbl"
        image_path = cache / f"{product.product_id}.img"
        print(f"tile {product.site_id} {product.product_id}", file=stderr)
        label_sha = cache_label(
            product.label_url,
            label_path,
            recorded_sha=label_pin,
            accept_new_data=accept_new_data,
            stderr=stderr,
        )
        if label_path.is_symlink():
            raise KaguyaTcError(f"refusing symlinked cache file: {label_path}")
        require_private_cache(cache)
        label = parse_tc_label(label_path.read_text(encoding="utf-8"), product.product_id)
        image_sha = cache_image(
            product.image_url,
            image_path,
            recorded_sha=image_pin,
            accept_new_data=accept_new_data,
            stderr=stderr,
        )
        geo = tile_geometry(label)
        row_f, col_f = geo.continuous_index(product.lat_deg, product.lon_deg)
        if not (0.0 <= row_f < geo.lines and 0.0 <= col_f < geo.samples):
            raise KaguyaTcError(f"{product.site_id} is outside {product.product_id}")
        bounds = cover_bounds(geo, product.lat_deg, product.lon_deg)
        blob = extract_window_bytes(
            image_path,
            row0=bounds[0],
            row1=bounds[1],
            col0=bounds[2],
            col1=bounds[3],
            samples=label.samples,
        )
        counts = count_window_samples(
            blob,
            dummy=label.dummy,
            valid_minimum=label.valid_minimum,
            valid_maximum=label.valid_maximum,
        )
        grid = prepare_grid(blob, label, *bounds)
        found, order = score_lattice(grid, geo, product.lat_deg, product.lon_deg)
        centred = found[("0.00", "0.00")]
        if centred is None:
            raise KaguyaTcError(f"{product.site_id} centred disk is not scorable")
        best = choose_best(found, order)
        sldem_east, sldem_north = centers[product.site_id]
        sldem_key = (_fmt(float(sldem_east), 2), _fmt(float(sldem_north), 2))
        if sldem_key not in found:
            raise KaguyaTcError(
                f"{product.site_id} SLDEM center {sldem_key[0]}, {sldem_key[1]} is not on the lattice"
            )
        at_sldem = found[sldem_key]
        if at_sldem is None:
            raise KaguyaTcError(f"{product.site_id} disk at the SLDEM center is not scorable")
        scored = sum(1 for report in found.values() if report is not None)
        access_rows.append(
            _access_row(
                product,
                label,
                label_sha=label_sha,
                image_sha=image_sha,
                bounds=bounds,
                window_blob=blob,
                window_counts=counts,
                centred=centred,
                best=best,
                at_sldem=at_sldem,
                scored_count=scored,
            )
        )
        tile_entries.append(_label_entry(product, label, label_sha, image_sha))
        print(
            f"  {product.site_id} best {access_rows[-1]['best_east_m']}, "
            f"{access_rows[-1]['best_north_m']} access {access_rows[-1]['best_access_5']}",
            file=stderr,
        )
    manifest = _manifest(tile_entries, [_site_entry(row) for row in access_rows])
    write_bytes_atomic(root / ACCESS_REL, _csv_text(ACCESS_COLUMNS, access_rows).encode("utf-8"))
    write_bytes_atomic(root / MANIFEST_REL, (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    write_comparison(root)


def _require(row: Mapping[str, str], key: str, name: str) -> str:
    if key not in row or row[key] == "":
        raise KaguyaTcError(f"{name} is missing {key}")
    return row[key]


def _micro_units(text: str) -> int:
    """Integer number of 1e-6 units in a fixed 6-decimal string."""
    negative = text.startswith("-")
    body = text[1:] if negative else text
    whole, sep, frac = body.partition(".")
    if sep != "." or not whole.isdigit() or len(frac) != 6 or not frac.isdigit():
        raise KaguyaTcError(f"value is not a 6-decimal string: {text}")
    value = int(whole) * 1_000_000 + int(frac)
    return -value if negative else value


def _expect_score_within_one_ulp(stored: str, recomputed: float, what: str) -> None:
    """Accept the stored score or the neighbour one published decimal unit away.

    The mean slope and the RMS in the table are already rounded to 6 decimals.
    The published score was rounded from the full-precision inputs. A half-unit
    input error is 5e-7. Divided by the 5 deg limit that moves a slope score by
    at most 1e-7, and a roughness score by at most 2.5e-8. Either shift can
    cross one 6-decimal rounding boundary and cannot cross two.
    """
    expected = _fmt(recomputed, 6)
    delta = abs(_micro_units(stored) - _micro_units(expected))
    if delta > 1:
        raise KaguyaTcError(
            f"{what} is {stored}; the score from the stored mean and roughness is {expected}"
        )


def _check_disk_strings(row: Mapping[str, str], prefix: str, site_id: str) -> None:
    pixel_count = int(_require(row, f"{prefix}_pixel_count", site_id))
    valid = int(row[f"{prefix}_valid_elev_count"])
    gap = int(row[f"{prefix}_gap_count"])
    dummy = int(row[f"{prefix}_dummy_count"])
    slopes = int(row[f"{prefix}_valid_slope_count"])
    if valid + gap != pixel_count:
        raise KaguyaTcError(f"{site_id} {prefix} gap count does not partition the disk")
    if dummy > gap or slopes > valid:
        raise KaguyaTcError(f"{site_id} {prefix} dummy or slope count is inconsistent")
    if slopes < 1 or valid < MIN_DISK_PIXELS:
        raise KaguyaTcError(f"{site_id} {prefix} disk is not scorable")
    fraction = float(row[f"{prefix}_gap_fraction"])
    if abs(fraction - gap / pixel_count) > 5e-7:
        raise KaguyaTcError(f"{site_id} {prefix} gap fraction does not match the counts")
    try:
        mean_slope = float(row[f"{prefix}_mean_slope_deg"])
        roughness = float(row[f"{prefix}_roughness_m"])
    except ValueError as exc:
        raise KaguyaTcError(f"{site_id} {prefix} mean slope or roughness is not a number") from exc
    rough_score: float | None = None
    for limit in SLOPE_LIMITS_DEG:
        try:
            # The fraction is not an input to the slope or roughness score.
            slope_r, _frac_r, rough_r, _access_r = rounded_access(mean_slope, 0.0, roughness, limit)
        except SiteFomV3Error as exc:
            raise KaguyaTcError(f"{site_id} {prefix} {exc}") from exc
        suffix = str(int(limit))
        _expect_score_within_one_ulp(
            row[f"{prefix}_slope_score_{suffix}"],
            slope_r,
            f"{site_id} {prefix} slope score at {suffix} deg",
        )
        if rough_score is None:
            rough_score = rough_r
        elif _fmt(rough_score, 6) != _fmt(rough_r, 6):
            raise KaguyaTcError(f"{site_id} {prefix} roughness score depends on the slope limit")
    if rough_score is None:
        raise KaguyaTcError(f"{site_id} {prefix} roughness score was not recomputed")
    _expect_score_within_one_ulp(
        row[f"{prefix}_rough_score"],
        rough_score,
        f"{site_id} {prefix} roughness score",
    )
    access = rounded_pair_mean(row[f"{prefix}_slope_score_5"], row[f"{prefix}_rough_score"])
    if access != row[f"{prefix}_access_5"]:
        raise KaguyaTcError(f"{site_id} {prefix} access is not the mean of the rounded scores")
    for limit in ("5", "10", "15"):
        if not 0.0 <= float(row[f"{prefix}_frac_le_{limit}"]) <= 1.0:
            raise KaguyaTcError(f"{site_id} {prefix} fraction at {limit} deg is outside [0, 1]")
        if not 0.0 <= float(row[f"{prefix}_slope_score_{limit}"]) <= 1.0:
            raise KaguyaTcError(f"{site_id} {prefix} slope score at {limit} deg is outside [0, 1]")
    if not 0.0 <= float(row[f"{prefix}_rough_score"]) <= 1.0:
        raise KaguyaTcError(f"{site_id} {prefix} roughness score is outside [0, 1]")
    if float(row[f"{prefix}_offset_m"]) < 0.0:
        raise KaguyaTcError(f"{site_id} {prefix} offset is negative")


def _comparison_row(
    access: Mapping[str, str],
    sldem: Mapping[str, str],
    fom: Mapping[str, str],
) -> dict[str, str]:
    shift_east, shift_north, shift_distance = best_disk_shift(
        access["best_east_m"],
        access["best_north_m"],
        sldem["foot5_east_m"],
        sldem["foot5_north_m"],
    )
    extra = {
        "variant_a_rank": fom["variant_a_rank"],
        "variant_a_fom": fom["variant_a_fom"],
        "sldem_slope_baseline_ns_m": sldem["slope_baseline_ns_m"],
        "sldem_slope_baseline_ew_m": sldem["slope_baseline_ew_m"],
        "sldem_centred_mean_slope_deg": sldem["centred_mean_slope_deg"],
        "sldem_centred_roughness_m": sldem["centred_roughness_m"],
        "sldem_centred_access_5": sldem["centred_access_5"],
        "sldem_best_east_m": sldem["foot5_east_m"],
        "sldem_best_north_m": sldem["foot5_north_m"],
        "sldem_best_offset_m": sldem["foot5_offset_m"],
        "sldem_best_mean_slope_deg": sldem["foot5_mean_slope_deg"],
        "sldem_best_roughness_m": sldem["foot5_roughness_m"],
        "sldem_best_access_5": sldem["terrain_access_score"],
        "delta_best_mean_slope_deg": sub_fmt(access["best_mean_slope_deg"], sldem["foot5_mean_slope_deg"], 6),
        "delta_best_roughness_m": sub_fmt(access["best_roughness_m"], sldem["foot5_roughness_m"], 6),
        "delta_best_terrain_access": sub_fmt(access["best_access_5"], sldem["terrain_access_score"], 6),
        "best_shift_east_m": shift_east,
        "best_shift_north_m": shift_north,
        "best_shift_distance_m": shift_distance,
        "delta_same_center_mean_slope_deg": sub_fmt(
            access["at_sldem_mean_slope_deg"], sldem["foot5_mean_slope_deg"], 6
        ),
        "delta_same_center_roughness_m": sub_fmt(
            access["at_sldem_roughness_m"], sldem["foot5_roughness_m"], 6
        ),
        "delta_same_center_terrain_access": sub_fmt(
            access["at_sldem_access_5"], sldem["terrain_access_score"], 6
        ),
        "delta_centred_mean_slope_deg": sub_fmt(
            access["centred_mean_slope_deg"], sldem["centred_mean_slope_deg"], 6
        ),
        "delta_centred_roughness_m": sub_fmt(
            access["centred_roughness_m"], sldem["centred_roughness_m"], 6
        ),
        "delta_centred_terrain_access": sub_fmt(
            access["centred_access_5"], sldem["centred_access_5"], 6
        ),
    }
    if sldem["foot5_access_5"] != sldem["terrain_access_score"]:
        raise KaguyaTcError(f"{access['site_id']} SLDEM terrain access does not match foot5_access_5")
    if fom["terrain_access_score"] != sldem["terrain_access_score"]:
        raise KaguyaTcError(f"{access['site_id']} site_fom_v3 terrain access does not match site_access_v3")
    row = {key: access[key] for key in ACCESS_COLUMNS}
    row.update(extra)
    return row


def _validate_bundle(root: Path) -> tuple[list[dict[str, str]], dict[str, object]]:
    manifest = _load_json(root / MANIFEST_REL)
    if manifest.get("dec012_ranking_modified") is not False:
        raise KaguyaTcError("manifest says the DEC-012 ranking was modified")
    if manifest.get("ranking_note") != RANKING_NOTE:
        raise KaguyaTcError("manifest ranking note is missing")
    if manifest.get("dataset_id") != DATASET_ID:
        raise KaguyaTcError("manifest dataset id is not the TC DTM map")
    if int(manifest.get("image_bytes", -1)) != IMAGE_BYTES:
        raise KaguyaTcError("manifest image size is not 301989888")
    if manifest.get("equator_m_per_px") != _fmt(equator_m_per_px(BODY_RADIUS_KM * 1000.0, MAP_RESOLUTION), 6):
        raise KaguyaTcError("manifest equator scale is not the 4096 px/deg value")
    if manifest.get("ns_baseline_m") != _fmt(ns_baseline_m(BODY_RADIUS_KM * 1000.0, MAP_RESOLUTION), 6):
        raise KaguyaTcError("manifest north-south baseline is not the 4096 px/deg value")
    access = _index(_read_csv(root / ACCESS_REL), ACCESS_REL.name)
    sldem = _index(_read_csv(root / SLDEM_ACCESS_REL), SLDEM_ACCESS_REL.name)
    fom = _index(_read_csv(root / FOM_REL), FOM_REL.name)
    ranked = sorted(fom.values(), key=lambda row: int(row["variant_a_rank"]))
    top3 = [row["site_id"] for row in ranked[:3]]
    if top3 != [product.site_id for product in PRODUCTS]:
        raise KaguyaTcError(f"Variant A top three are {top3}")
    manifest_sites = manifest.get("sites")
    manifest_tiles = manifest.get("tiles")
    if not isinstance(manifest_sites, list) or not isinstance(manifest_tiles, list):
        raise KaguyaTcError("manifest is missing tiles or sites")
    by_site = {}
    for entry in manifest_sites:
        if isinstance(entry, dict) and "site_id" in entry:
            by_site[str(entry["site_id"])] = entry
    by_tile = {}
    for entry in manifest_tiles:
        if isinstance(entry, dict) and "product_id" in entry:
            by_tile[str(entry["product_id"])] = entry
    rows: list[dict[str, str]] = []
    radius_m = BODY_RADIUS_KM * 1000.0
    for product in PRODUCTS:
        row = access.get(product.site_id)
        if row is None:
            raise KaguyaTcError(f"access table is missing {product.site_id}")
        if abs(float(row["lat_deg"]) - product.lat_deg) > 1e-9 or abs(float(row["lon_deg"]) - product.lon_deg) > 1e-9:
            raise KaguyaTcError(f"{product.site_id} coordinates do not match the study sites")
        if abs(float(fom[product.site_id]["lat_deg"]) - product.lat_deg) > 1e-9:
            raise KaguyaTcError(f"{product.site_id} latitude does not match site_fom_v3.csv")
        if abs(float(fom[product.site_id]["lon_deg"]) - product.lon_deg) > 1e-9:
            raise KaguyaTcError(f"{product.site_id} longitude does not match site_fom_v3.csv")
        equator, ns_m, ew_m = _baseline_strings(product.lat_deg, radius_m)
        if (row["equator_m_per_px"], row["slope_baseline_ns_m"], row["slope_baseline_ew_m"]) != (
            equator,
            ns_m,
            ew_m,
        ):
            raise KaguyaTcError(f"{product.site_id} baseline strings do not match the radius and resolution")
        if row["lattice_count"] != str(LATTICE_COUNT):
            raise KaguyaTcError(f"{product.site_id} lattice count is not 49")
        if int(row["lattice_scored_count"]) < 1 or int(row["lattice_scored_count"]) > LATTICE_COUNT:
            raise KaguyaTcError(f"{product.site_id} scored-lattice count is outside 1..49")
        if not _sha_ok(row["label_sha256"]) or not _sha_ok(row["image_sha256"]) or not _sha_ok(row["window_sha256"]):
            raise KaguyaTcError(f"{product.site_id} SHA-256 is not 64 lowercase hex characters")
        entry = by_site.get(product.site_id)
        tile = by_tile.get(product.product_id)
        if not isinstance(entry, dict) or not isinstance(tile, dict):
            raise KaguyaTcError(f"manifest is missing {product.site_id}")
        if str(entry.get("window_sha256")) != row["window_sha256"]:
            raise KaguyaTcError(f"{product.site_id} window SHA-256 does not match the manifest")
        if str(tile.get("label_sha256")) != row["label_sha256"] or str(tile.get("image_sha256")) != row["image_sha256"]:
            raise KaguyaTcError(f"{product.site_id} tile SHA-256 does not match the manifest")
        for key in ("best_east_m", "best_north_m", "best_access_5", "centred_access_5", "at_sldem_east_m", "at_sldem_north_m"):
            if str(entry.get(key)) != row[key]:
                raise KaguyaTcError(f"{product.site_id} manifest {key} does not match the access table")
        for prefix in ("centred", "best", "at_sldem"):
            _check_disk_strings(row, prefix, product.site_id)
        if float(row["best_access_5"]) + 1e-9 < float(row["centred_access_5"]):
            raise KaguyaTcError(f"{product.site_id} best access is below the centred access")
        if float(row["best_offset_m"]) > FOOTPRINT_RADIUS_M + 1e-6:
            raise KaguyaTcError(f"{product.site_id} best disk is outside 1 km")
        sldem_row = sldem[product.site_id]
        if (_fmt(float(sldem_row["foot5_east_m"]), 2), _fmt(float(sldem_row["foot5_north_m"]), 2)) != (
            row["at_sldem_east_m"],
            row["at_sldem_north_m"],
        ):
            raise KaguyaTcError(f"{product.site_id} at-SLDEM center does not match site_access_v3.csv")
        window_pixels = (int(row["row_end"]) - int(row["row_start"]) + 1) * (
            int(row["col_end"]) - int(row["col_start"]) + 1
        )
        if int(row["window_bytes"]) != window_pixels * SAMPLE_BYTES:
            raise KaguyaTcError(f"{product.site_id} window byte count does not match its bounds")
        if int(row["window_pixel_count"]) != window_pixels:
            raise KaguyaTcError(f"{product.site_id} window pixel count does not match its bounds")
        if int(row["window_valid_count"]) + int(row["window_gap_count"]) != window_pixels:
            raise KaguyaTcError(f"{product.site_id} window gap count does not partition the window")
        rows.append(_comparison_row(row, sldem_row, fom[product.site_id]))
    return rows, manifest


def _md_table(columns: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    header = "| " + " | ".join(columns) + " |"
    rule = "| " + " | ".join("---" for _ in columns) + " |"
    body = ["| " + " | ".join(cells) + " |" for cells in rows]
    return "\n".join([header, rule, *body])


def _scale_table(rows: Sequence[Mapping[str, str]]) -> str:
    body = [
        [
            row["site_id"],
            row["lat_deg"],
            row["lon_deg"],
            row["slope_baseline_ew_m"],
            row["sldem_slope_baseline_ew_m"],
            row["window_gap_count"],
            row["window_gap_fraction"],
            row["window_pixel_count"],
        ]
        for row in rows
    ]
    return _md_table(
        [
            "site_id",
            "lat_deg",
            "lon_deg",
            "kaguya_ew_baseline_m",
            "sldem_ew_baseline_m",
            "window_gap_count",
            "window_gap_fraction",
            "window_pixels",
        ],
        body,
    )


def _disk_table(rows: Sequence[Mapping[str, str]], prefix: str, title_east: str) -> str:
    body = [
        [
            row["site_id"],
            row[f"{prefix}_east_m"],
            row[f"{prefix}_north_m"],
            row[f"{prefix}_offset_m"],
            row[f"{prefix}_pixel_count"],
            row[f"{prefix}_gap_count"],
            row[f"{prefix}_gap_fraction"],
            row[f"{prefix}_valid_slope_count"],
            row[f"{prefix}_mean_slope_deg"],
            row[f"{prefix}_roughness_m"],
            row[f"{prefix}_access_5"],
            row[f"{prefix}_access_10"],
            row[f"{prefix}_access_15"],
        ]
        for row in rows
    ]
    return _md_table(
        [
            "site_id",
            title_east,
            "north_m",
            "offset_m",
            "pixels",
            "gaps",
            "gap_fraction",
            "valid_slopes",
            "mean_slope_deg",
            "roughness_m",
            "access_5",
            "access_10",
            "access_15",
        ],
        body,
    )


def _distribution_table(rows: Sequence[Mapping[str, str]]) -> str:
    body: list[list[str]] = []
    for row in rows:
        for prefix, name in (("centred", "centred"), ("best", "best"), ("at_sldem", "at_sldem")):
            body.append(
                [
                    row["site_id"],
                    name,
                    row[f"{prefix}_slope_p50_deg"],
                    row[f"{prefix}_slope_p90_deg"],
                    row[f"{prefix}_slope_p95_deg"],
                    row[f"{prefix}_slope_p99_deg"],
                    row[f"{prefix}_slope_max_deg"],
                    row[f"{prefix}_frac_le_5"],
                    row[f"{prefix}_frac_le_10"],
                    row[f"{prefix}_frac_le_15"],
                ]
            )
    return _md_table(
        ["site_id", "disk", "p50_deg", "p90_deg", "p95_deg", "p99_deg", "max_deg", "frac_le_5", "frac_le_10", "frac_le_15"],
        body,
    )


def _five_deg_sentence(rows: Sequence[Mapping[str, str]]) -> str:
    means = [
        float(row[f"{prefix}_mean_slope_deg"])
        for row in rows
        for prefix in ("centred", "best", "at_sldem")
    ]
    if means and all(value >= SLOPE_LIMIT_DEG for value in means):
        return (
            "Every 5 deg slope score in this comparison is 0.000000 (calculated). "
            "Every reported mean slope is at least the 5 deg assumption, so the slope term is clamped to 0 "
            "and the 5 deg terrain access equals half of the roughness score (calculated). "
            "The zero 5 deg slope score, and so the lower Kaguya access, is largely an effect of the finer baseline (calculated)."
        )
    return (
        "A 5 deg slope score of 0 means the mean slope is at least 5 deg (calculated from the clamp)."
    )


def _local_gap_sentence(rows: Sequence[Mapping[str, str]]) -> str:
    bits = [
        (
            f"{row['site_id']} {row['window_gap_count']} of {row['window_pixel_count']} "
            f"(fraction {row['window_gap_fraction']})"
        )
        for row in rows
    ]
    return (
        "Extracted-window gap counts are "
        + "; ".join(bits)
        + " (calculated). A zero local fraction leaves the published full-tile QA percentage unchanged."
    )


def _meter_step_sentence(rows: Sequence[Mapping[str, str]]) -> str:
    """Note medians that equal a 2 m north-south step on the Kaguya baseline."""
    ns = ns_baseline_m(BODY_RADIUS_KM * 1000.0, MAP_RESOLUTION)
    step = _fmt(math.degrees(math.atan(2.0 / ns)), 6)
    medians = [
        row[f"{prefix}_slope_p50_deg"]
        for row in rows
        for prefix in ("centred", "best", "at_sldem")
    ]
    hits = sum(1 for value in medians if value == step)
    return (
        f"The central-difference slope of a 2 m north-south elevation change and a 0 m east-west change "
        f"is {step} deg on the {rows[0]['slope_baseline_ns_m']} m baseline (calculated). "
        f"{hits} of the {len(medians)} reported medians equal that value (calculated). "
        "Elevations in this product are integer meters (published, SCALING_FACTOR 1 and OFFSET 0)."
    )


def _delta_table(rows: Sequence[Mapping[str, str]]) -> str:
    body = [
        [
            row["site_id"],
            row["sldem_best_east_m"],
            row["sldem_best_north_m"],
            row["best_east_m"],
            row["best_north_m"],
            row["best_shift_east_m"],
            row["best_shift_north_m"],
            row["best_shift_distance_m"],
            row["delta_best_mean_slope_deg"],
            row["delta_best_roughness_m"],
            row["delta_best_terrain_access"],
            row["delta_same_center_mean_slope_deg"],
            row["delta_same_center_roughness_m"],
            row["delta_same_center_terrain_access"],
            row["delta_centred_mean_slope_deg"],
            row["delta_centred_roughness_m"],
            row["delta_centred_terrain_access"],
        ]
        for row in rows
    ]
    return _md_table(
        [
            "site_id",
            "sldem_east_m",
            "sldem_north_m",
            "kaguya_east_m",
            "kaguya_north_m",
            "shift_east_m",
            "shift_north_m",
            "shift_distance_m",
            "delta_best_slope_deg",
            "delta_best_rough_m",
            "delta_best_access",
            "delta_same_center_slope_deg",
            "delta_same_center_rough_m",
            "delta_same_center_access",
            "delta_centred_slope_deg",
            "delta_centred_rough_m",
            "delta_centred_access",
        ],
        body,
    )


def _tile_sentences(manifest: Mapping[str, object]) -> list[str]:
    tiles = manifest.get("tiles")
    if not isinstance(tiles, list):
        raise KaguyaTcError("manifest is missing tiles")
    sentences: list[str] = []
    for entry in tiles:
        if not isinstance(entry, dict):
            raise KaguyaTcError("manifest tile entry is not an object")
        sentences.append(
            f"{entry['site_id']} uses {entry['product_id']} "
            f"(published product; label {entry['label_url']}; image {entry['image_url']}). "
            f"Label SHA-256 is {entry['label_sha256']} and image SHA-256 is {entry['image_sha256']} (calculated). "
            f"The label records PRODUCT_CREATION_TIME {entry['product_creation_time']} (published), "
            f"tile elevation minimum {entry['minimum_m']} m and maximum {entry['maximum_m']} m (published), "
            f"and QA_PERCENT_DUMMY_PIXEL {entry['qa_percent_dummy_pixel']} "
            f"with QA_PERCENT_GOOD_PIXEL {entry['qa_percent_good_pixel']} (published, full tile). "
            f"The largest absolute residual between the registration formula and the label "
            f"UPPER_LEFT, UPPER_RIGHT, LOWER_LEFT, LOWER_RIGHT, and IMAGE_CENTER coordinates is "
            f"{entry['corner_abs_diff_max_deg']} deg (calculated). "
            f"LINE_PROJECTION_OFFSET is {entry['line_projection_offset']} and "
            f"SAMPLE_PROJECTION_OFFSET is {entry['sample_projection_offset']} (published)."
        )
    return sentences


def _site_sentences(rows: Sequence[Mapping[str, str]]) -> list[str]:
    sentences = []
    for row in rows:
        sentences.append(
            f"For {row['site_id']}, the centred 500 m disk contains {row['centred_pixel_count']} pixels (calculated), "
            f"of which {row['centred_gap_count']} are gaps (calculated, gap fraction {row['centred_gap_fraction']}) "
            f"and {row['centred_dummy_count']} equal DUMMY (calculated). "
            f"{row['centred_valid_slope_count']} pixels have a valid slope stencil (calculated). "
            f"Mean slope is {row['centred_mean_slope_deg']} deg (calculated), "
            f"RMS roughness is {row['centred_roughness_m']} m (calculated), "
            f"and terrain access is {row['centred_access_5']} at the 5 deg assumption, "
            f"{row['centred_access_10']} at the 10 deg assumption, "
            f"and {row['centred_access_15']} at the 15 deg planning estimate (calculated)."
        )
        sentences.append(
            f"The Kaguya-selected disk for {row['site_id']} is centered "
            f"{row['best_east_m']} m east and {row['best_north_m']} m north of the published coordinate "
            f"(calculated; offset {row['best_offset_m']} m, bearing {row['best_bearing_deg']} deg). "
            f"It contains {row['best_pixel_count']} pixels, {row['best_gap_count']} gaps, "
            f"and {row['best_valid_slope_count']} valid slopes (calculated). "
            f"Mean slope is {row['best_mean_slope_deg']} deg and RMS roughness is {row['best_roughness_m']} m (calculated). "
            f"Terrain access is {row['best_access_5']} (calculated, 5 deg assumption). "
            f"The SLDEM2015 v3 selected center is {row['sldem_best_east_m']} m east and "
            f"{row['sldem_best_north_m']} m north (calculated, data/site_access_v3.csv). "
            f"The best-disk shift is {row['best_shift_east_m']} m east and {row['best_shift_north_m']} m north, "
            f"{row['best_shift_distance_m']} m apart (calculated, Kaguya minus SLDEM). "
            f"At the two selected centers, Kaguya minus SLDEM is {row['delta_best_mean_slope_deg']} deg in mean slope, "
            f"{row['delta_best_roughness_m']} m in roughness, and {row['delta_best_terrain_access']} in terrain access (calculated)."
        )
        sentences.append(
            f"At the SLDEM2015 v3 center, the Kaguya disk for {row['site_id']} has mean slope "
            f"{row['at_sldem_mean_slope_deg']} deg, roughness {row['at_sldem_roughness_m']} m, "
            f"and terrain access {row['at_sldem_access_5']} (calculated). "
            f"Kaguya minus SLDEM at that shared center is {row['delta_same_center_mean_slope_deg']} deg, "
            f"{row['delta_same_center_roughness_m']} m, and {row['delta_same_center_terrain_access']} in access (calculated). "
            f"The centred-disk differences are {row['delta_centred_mean_slope_deg']} deg, "
            f"{row['delta_centred_roughness_m']} m, and {row['delta_centred_terrain_access']} in access (calculated). "
            f"The centred disk has gap fraction {row['centred_gap_fraction']}, the selected disk "
            f"{row['best_gap_fraction']}, and the shared-center disk {row['at_sldem_gap_fraction']} (calculated). "
            f"The extracted window has {row['window_gap_count']} gap samples out of {row['window_pixel_count']} "
            f"(calculated, gap fraction {row['window_gap_fraction']}), of which {row['window_dummy_count']} equal DUMMY (calculated)."
        )
    return sentences


def render_doc(rows: Sequence[Mapping[str, str]], manifest: Mapping[str, object]) -> str:
    rank_bits = ", ".join(
        f"{row['site_id']} rank {row['variant_a_rank']} FoM {row['variant_a_fom']}" for row in rows
    )
    return _render_doc_clean(
        rows,
        manifest,
        rank_bits,
        rows[0]["slope_baseline_ns_m"],
        rows[0]["sldem_slope_baseline_ns_m"],
        rows[0]["equator_m_per_px"],
    )


def _render_doc_clean(
    rows: Sequence[Mapping[str, str]],
    manifest: Mapping[str, object],
    rank_bits: str,
    ns: str,
    sldem_ns: str,
    equator: str,
) -> str:
    parts = [
        "# Kaguya TC terrain-access comparison v1",
        "",
        (
            "This comparison scores PAULI, MARE_MOSCOVIENSE, and ISAEV on Kaguya Terrain Camera "
            f"DTM tiles (published dataset {DATASET_ID}, host {ALLOWED_HOST}). "
            "The three sites are the top of the DEC-012 Variant A ranking of record. "
            f"{RANKING_NOTE} "
            f"The recorded Variant A results remain {rank_bits} (calculated, results/site_fom_v3.csv). "
            "This file does not rewrite that ranking, data/site_access_v3.csv, results/site_fom_v3.csv, "
            "or docs/decision-log.md."
        ),
        "",
        "## Product and registration",
        "",
        (
            f"Each tile is a simple-cylindrical map of 12288 by 12288 samples at 4096 px/deg (published). "
            f"A_AXIS_RADIUS is {BODY_RADIUS_KM} km (published). "
            "SAMPLE_TYPE is MSB_INTEGER, SAMPLE_BITS is 16, SCALING_FACTOR is 1, and OFFSET is 0 (published). "
            f"DUMMY is {DUMMY}, VALID_MINIMUM is {VALID_MINIMUM}, and VALID_MAXIMUM is {VALID_MAXIMUM} (published). "
            f"The image object is {IMAGE_BYTES} bytes (calculated from 12288 x 12288 x 2; "
            "a download is kept only when the measured length equals that count). "
            "The 0-indexed registration is lat = (LINE_PROJECTION_OFFSET - row) / 4096 and "
            "lon = (col - SAMPLE_PROJECTION_OFFSET) / 4096, with row = line - 1 and col = sample - 1. "
            f"Corner and image-center coordinates must agree to within {CORNER_TOLERANCE_DEG_TEXT} deg (calculated tolerance)."
        ),
        "",
        "\n\n".join(_tile_sentences(manifest)),
        "",
        "## Ground scale and the slope baseline",
        "",
        (
            f"One pixel is {equator} m at the equator: published (MAP_SCALE; equals the value calculated from {BODY_RADIUS_KM} km and 4096 px/deg). "
            f"The north-south central-difference baseline is {ns} m (calculated, two native pixels). "
            f"The SLDEM2015 v3 north-south baseline at 512 px/deg is {sldem_ns} m (calculated, data/site_access_v3.csv). "
            "The resolution ratio 4096/512 is 8 (calculated). "
            "Before either baseline is rounded for display, the Kaguya north-south baseline is one eighth of the 512 px/deg baseline (calculated). "
            "The east-west baseline is the north-south baseline times cos(latitude) of the pixel (calculated). "
            "A slope over this shorter baseline responds to shorter topographic wavelengths than the 512 px/deg slope. "
            "The two mean slopes are different measurements even at the same disk center."
        ),
        "",
        (
            "Coordinates in the table are published. East-west baselines are calculated. "
            "Window gap counts and gap fractions are calculated from the extracted rectangle."
        ),
        "",
        _scale_table(rows),
        "",
        "## Access definition",
        "",
        (
            f"The scored disk has radius {_fmt(DISK_RADIUS_M, 0)} m (assumption). "
            f"Centers lie inside {_fmt(FOOTPRINT_RADIUS_M, 0)} m of the published coordinate "
            "(calculated, the DEC-005 maximum baseline) on a square lattice of spacing "
            f"{_fmt(FOOTPRINT_LATTICE_SPACING_M, 0)} m (assumption). "
            f"The lattice has {LATTICE_COUNT} centers, including the origin (calculated). "
            f"The extracted window covers radius {_fmt(COVER_RADIUS_M, 0)} m, the search plus the disk (calculated), "
            "together with every scored disk and one extra pixel for the slope stencil (calculated). "
            "Ties break by higher rounded terrain access at the 5 deg limit, then smaller offset, "
            "then smaller bearing, then smaller east, then smaller north. Bearing is degrees clockwise from north."
        ),
        "",
        (
            "Slope score = clamp((limit - mean slope) / limit, 0, 1). "
            "The 5 deg limit is an assumption and is the limit inside terrain access. "
            "The 10 deg limit is an assumption and is reported only. "
            "The 15 deg limit is a planning estimate (Le Conte et al. 2023, arXiv:2307.11616, rover incline) and is reported only. "
            "Roughness score = clamp((20 - RMS) / 20, 0, 1). The 20 m limit is a planning estimate from the same paper, "
            "described there for a 200 m scale and applied here to the 1000 m disk diameter (assumption). "
            "Terrain access is the mean of the slope score and the roughness score after each is rounded to 6 decimals (calculated). "
            "The plane RMS divides by N, the same convention as sim/site_fom_v3.py (calculated). "
            "Slope fractions do not enter the access score. "
            f"{_five_deg_sentence(rows)}"
        ),
        "",
        "## Gaps",
        "",
        (
            "A stored sample is a gap when it equals DUMMY or lies outside the published valid range. "
            "DUMMY is outside that range on this product, so every dummy sample is a gap. "
            "The slope at a pixel is computed only when that pixel and its four cardinal neighbours are valid. "
            "Roughness uses every valid elevation whose pixel center lies in the disk, including a valid pixel "
            "whose stencil is incomplete. "
            "The label QA percentages describe the full 3 deg tile (published). "
            "The window and disk counts below are calculated on the extracted samples and can differ from the tile percentage. "
            f"{_local_gap_sentence(rows)}"
        ),
        "",
        "\n\n".join(_site_sentences(rows)),
        "",
        "## Centred disk",
        "",
        (
            "Every number in this table is calculated. Access at 5 deg uses an assumption, "
            "access at 10 deg uses an assumption, and access at 15 deg uses a planning estimate."
        ),
        "",
        _disk_table(rows, "centred", "east_m"),
        "",
        "## Kaguya-selected disk",
        "",
        (
            "The selected center maximises rounded terrain access at the 5 deg assumption inside the 1 km lattice. "
            "Every number in this table is calculated."
        ),
        "",
        _disk_table(rows, "best", "east_m"),
        "",
        "## Disk at the SLDEM2015 v3 center",
        "",
        (
            "This disk uses the Kaguya elevations at the SLDEM2015 v3 selected center from data/site_access_v3.csv. "
            "Every number in this table is calculated."
        ),
        "",
        _disk_table(rows, "at_sldem", "east_m"),
        "",
        "## Slope distribution",
        "",
        (
            "Percentiles are Hyndman-Fan type 7 on the valid-slope sample, with h = (n - 1) q (calculated). "
            "Fractions use that same valid-slope count as the denominator (calculated). "
            f"{_meter_step_sentence(rows)} "
            "Every number in this table is calculated."
        ),
        "",
        _distribution_table(rows),
        "",
        "## Comparison with SLDEM2015 v3",
        "",
        (
            "Deltas are Kaguya minus SLDEM2015 v3 (calculated). "
            "The best-disk shift is the Kaguya selected center minus the SLDEM selected center (calculated). "
            "The same-center deltas evaluate both products at the SLDEM center, so the shift is separated from the product difference. "
            "The centred deltas compare the two disks on the published coordinate. "
            f"SLDEM slopes use a north-south baseline of {sldem_ns} m (calculated). "
            f"Kaguya slopes use {ns} m (calculated). "
            "A positive slope delta means the Kaguya mean is steeper on its own baseline. "
            "Variant A figures of merit are left as recorded. "
            f"{RANKING_NOTE}"
        ),
        "",
        "Every number in this table is calculated.",
        "",
        _delta_table(rows),
        "",
        "## What this comparison does not change",
        "",
        (
            f"{RANKING_NOTE} "
            "Variant A remains the ranking of record: "
            f"{rank_bits} (calculated, results/site_fom_v3.csv). "
            "The Kaguya access term is a second measurement of terrain inside the same 500 m disk definition. "
            "It is kept beside the SLDEM2015 v3 access term. "
            f"The {ns} m baseline does not resolve a boulder, a landing leg, or the 17 m core spacing "
            "(planning estimate, DEC-005). "
            "Where the gap fraction is nonzero, the mean slope and the plane omit those samples."
        ),
        "",
        "## Reproduction",
        "",
        (
            "Offline regeneration reads data/kaguya_tc_access_v1.csv, data/kaguya_tc_manifest_v1.json, "
            "data/site_access_v3.csv, and results/site_fom_v3.csv. "
            "It does not open the network or the tile cache. "
            "The command is `python3 -m sim.kaguya_tc_comparison --write-doc`. "
            f"Tiles retrieved on {manifest.get('retrieval_date')} remain in the external cache "
            f"(recorded retrieval date; default cache {DEFAULT_CACHE}). "
            "A fresh extraction uses `--fetch --accept-new-data` and refuses a cache directory inside this repository."
        ),
        "",
    ]
    return "\n".join(parts)


def render_results(rows: Sequence[Mapping[str, str]]) -> str:
    rank_bits = ", ".join(f"{row['site_id']} {row['variant_a_fom']}" for row in rows)
    ns = rows[0]["slope_baseline_ns_m"]
    sldem_ns = rows[0]["sldem_slope_baseline_ns_m"]
    parts = [
        "# Kaguya TC comparison v1",
        "",
        (
            f"{RANKING_NOTE} "
            f"Variant A figures of merit remain {rank_bits} (calculated, results/site_fom_v3.csv). "
            f"Kaguya north-south slope baseline is {ns} m (calculated). "
            f"SLDEM2015 v3 north-south slope baseline is {sldem_ns} m (calculated). "
            "The resolution ratio 4096/512 is 8 (calculated). "
            "Deltas below are Kaguya minus SLDEM (calculated). "
            "The full numeric table is results/kaguya_tc_comparison_v1.csv. "
            "The narrative is docs/kaguya-tc-comparison-v1.md."
        ),
        "",
        "Coordinates are published. The other numbers in this table are calculated.",
        "",
        _scale_table(rows),
        "",
        "Every number in this table is calculated. The 5 deg access limit is an assumption. The 15 deg limit is a planning estimate. "
        + _five_deg_sentence(rows),
        "",
        _disk_table(rows, "centred", "east_m"),
        "",
        "Every number in this table is calculated.",
        "",
        _disk_table(rows, "best", "east_m"),
        "",
        "Every number in this table is calculated.",
        "",
        _disk_table(rows, "at_sldem", "east_m"),
        "",
        (
            "Percentiles are Hyndman-Fan type 7 (calculated). "
            f"{_meter_step_sentence(rows)} "
            "Every number in this table is calculated."
        ),
        "",
        _distribution_table(rows),
        "",
        "Every number in this table is calculated. Shift is Kaguya best center minus SLDEM best center.",
        "",
        _delta_table(rows),
        "",
        f"{RANKING_NOTE}",
        "",
    ]
    return "\n".join(parts)


def comparison_texts(root: Path) -> dict[str, str]:
    """Build the three offline outputs. No network and no tile cache."""
    rows, manifest = _validate_bundle(root)
    return {
        COMPARISON_CSV_REL.as_posix(): _csv_text(COMPARISON_COLUMNS, rows),
        COMPARISON_MD_REL.as_posix(): render_results(rows),
        DOC_REL.as_posix(): render_doc(rows, manifest),
    }


def write_comparison(root: Path) -> None:
    for relative, text in comparison_texts(root).items():
        write_bytes_atomic(root / relative, text.encode("utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Kaguya TC terrain-access comparison. The DEC-012 Variant A ranking is not modified."
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Download or verify JAXA tiles in the external cache, then write the access table and the comparison.",
    )
    parser.add_argument(
        "--accept-new-data",
        action="store_true",
        help="With --fetch, record tile SHA-256 values that are missing or different.",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=None,
        help=f"External tile cache. Default {DEFAULT_CACHE}. Requires --fetch.",
    )
    parser.add_argument(
        "--write-doc",
        action="store_true",
        help="Regenerate the comparison from committed tables. No network and no tile cache.",
    )
    return parser


def main(argv: Sequence[str] | None = None, stderr: TextIO | None = None, root: Path | None = None) -> int:
    if stderr is None:
        stderr = sys.stderr
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    study_root = repo_root() if root is None else root
    try:
        if args.accept_new_data and not args.fetch:
            raise KaguyaTcError("--accept-new-data requires --fetch")
        if args.cache_dir is not None and not args.fetch:
            raise KaguyaTcError("--cache-dir requires --fetch")
        if args.fetch:
            cache = args.cache_dir if args.cache_dir is not None else DEFAULT_CACHE
            fetch_study(study_root, cache, stderr, accept_new_data=args.accept_new_data)
        else:
            write_comparison(study_root)
    except KaguyaTcError as exc:
        print(f"error: {exc}", file=stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
