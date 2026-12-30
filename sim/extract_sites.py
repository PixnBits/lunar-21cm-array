"""Extract FarView candidate metrics from SLDEM2015 elevation windows.

Only the rows and columns around each site are read, using HTTP Range
requests. The cache under data/raw/ is not part of the source tree.
Outputs are deterministic: no timestamps are written.
"""

from __future__ import annotations

import argparse
import array
import csv
import hashlib
import http.client
import json
import math
import sys
import threading
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from sim.site_fom import (
    format_markdown_table,
    load_sites,
    rank_sites,
    resolve_weights,
    write_ranked_csv,
)

IMAGE_URL = (
    "https://pds-geosciences.wustl.edu/lro/"
    "lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/global/float_img/"
    "sldem2015_128_60s_60n_000_360_float.img"
)
LABEL_URL = IMAGE_URL[:-4] + ".lbl"
_PARSED_URL = urllib.parse.urlparse(IMAGE_URL)

DATASET_ID = "LRO-L-LOLA-4-GDR-V1.0"
PRODUCT_ID = "SLDEM2015_128_60S_60N_000_360_FLOAT"
PRODUCT_VERSION = "V2.0"
BODY_RADIUS_M = 1_737_400.0
BODY_RADIUS_KM = 1737.4
PIXELS_PER_DEGREE = 128.0
GRID_LINES = 15360
GRID_SAMPLES = 46080
SAMPLE_BITS = 32
SAMPLE_TYPE = "PC_REAL"
BYTES_PER_SAMPLE = SAMPLE_BITS // 8
ROW_STRIDE = GRID_SAMPLES * BYTES_PER_SAMPLE
EXPECTED_IMAGE_BYTES = GRID_LINES * ROW_STRIDE
LAT_ORIGIN_DEG = 60.0
PROJECTION = "SIMPLE CYLINDRICAL"
CENTER_LATITUDE_DEG = 0.0
CENTER_LONGITUDE_DEG = 180.0

GRID_SPACING_M = 250.0
SLOPE_BASELINE_M = 500.0
ROUGHNESS_HALF_NODES = 2
ROUGHNESS_SPAN_M = ROUGHNESS_HALF_NODES * 2 * GRID_SPACING_M
PRIMARY_RADIUS_M = 7000.0
CHECK_RADII_M = (5000.0, 10000.0)
ALL_RADII_M = (5000.0, 7000.0, 10000.0)
# One extra pixel around the bilinear neighborhood.
WINDOW_PIXEL_MARGIN = 1

# 90 deg + 23.2 deg: Shielded Zone of the Moon boundary (ITU-R RA.479-5).
SHIELD_BOUNDARY_DEG = 113.2
CHANGE4_LAT_DEG = -45.4561
CHANGE4_LON_DEG = 177.5885
CHANGE4_PUBLISHED_ELEVATION_M = -5927.0
CHANGE4_TOLERANCE_M = 100.0

SOURCE_COLUMNS = (
    "site_id",
    "source_name",
    "farview_tier",
    "lat_deg",
    "lon_deg",
    "source",
)
SITE_COLUMNS = (
    "site_id",
    "lat_deg",
    "lon_deg",
    "mean_slope_deg",
    "roughness_m",
    "rf_quiet_proxy",
    "starship_access_score",
)
FOOTPRINT_COLUMNS = ("radius_km",) + SITE_COLUMNS

RANKING_PREAMBLE = (
    "# Far-side candidate ranking (v1)\n"
    "\n"
    "Sites and coordinates are the FarView Table 2 selection in "
    "`data/candidate_sources_v1.csv` (published). "
    "`lat_deg` and `lon_deg` are published. "
    "`mean_slope_deg`, `roughness_m`, `rf_quiet_proxy`, and `fom` are calculated. "
    "`starship_access_score` is a planning estimate.\n"
    "\n"
)

_ROUGH_OFFSETS = range(-ROUGHNESS_HALF_NODES, ROUGHNESS_HALF_NODES + 1)
_SUM_U2 = sum(
    (a * GRID_SPACING_M) ** 2 for a in _ROUGH_OFFSETS for _b in _ROUGH_OFFSETS
)


class ExtractError(Exception):
    """The candidate extract cannot be completed from the inputs in hand."""


@dataclass(frozen=True)
class Candidate:
    site_id: str
    source_name: str
    farview_tier: int
    lat_deg: float
    lon_deg: float
    lat_text: str
    lon_text: str
    source: str


@dataclass(frozen=True)
class ProductLabel:
    product_id: str
    version: str
    dataset_id: str
    lines: int
    samples: int
    sample_type: str
    sample_bits: int
    scaling_factor: float
    offset_km: float
    unit: str
    minimum_km: float
    maximum_km: float
    map_resolution: float
    map_scale_km_per_pix: float
    body_radius_km: float
    projection: str
    line_projection_offset: float
    sample_projection_offset: float
    record_bytes: int
    file_records: int


@dataclass(frozen=True)
class ElevationWindow:
    """Rectangular float32 window, values in kilometers relative to 1737.4 km."""

    row0: int
    row1: int
    col0: int
    col1: int
    values_km: array.array

    @property
    def n_rows(self) -> int:
        return self.row1 - self.row0 + 1

    @property
    def n_cols(self) -> int:
        return self.col1 - self.col0 + 1

    def _km(self, row: int, col: int) -> float:
        if not (self.row0 <= row <= self.row1 and self.col0 <= col <= self.col1):
            raise ExtractError(
                f"elevation sample row {row} col {col} is outside the fetched window"
            )
        index = (row - self.row0) * self.n_cols + (col - self.col0)
        return float(self.values_km[index])

    def sample_m(self, lat_deg: float, lon_deg: float) -> float:
        """Bilinear elevation in meters between pixel centers."""
        rf, cf = continuous_pixel_index(lat_deg, lon_deg)
        row0 = math.floor(rf)
        col0 = math.floor(cf)
        ty = rf - row0
        tx = cf - col0
        z00 = self._km(row0, col0)
        z10 = self._km(row0, col0 + 1)
        z01 = self._km(row0 + 1, col0)
        z11 = self._km(row0 + 1, col0 + 1)
        z_km = (
            z00 * (1.0 - tx) * (1.0 - ty)
            + z10 * tx * (1.0 - ty)
            + z01 * (1.0 - tx) * ty
            + z11 * tx * ty
        )
        if not math.isfinite(z_km):
            raise ExtractError("interpolated elevation is non-finite")
        return z_km * 1000.0


def pixel_center(
    row: int,
    col: int,
    *,
    pixels_per_degree: float = PIXELS_PER_DEGREE,
    lat_origin_deg: float = LAT_ORIGIN_DEG,
) -> tuple[float, float]:
    """Latitude and longitude of a pixel center. Indexes are 0-based."""
    lat = lat_origin_deg - (row + 0.5) / pixels_per_degree
    lon = (col + 0.5) / pixels_per_degree
    return lat, lon


def continuous_pixel_index(lat_deg: float, lon_deg: float) -> tuple[float, float]:
    """Continuous 0-based row and column of a geographic point."""
    lon = lon_deg % 360.0
    row = (LAT_ORIGIN_DEG - lat_deg) * PIXELS_PER_DEGREE - 0.5
    col = lon * PIXELS_PER_DEGREE - 0.5
    return row, col


def node_latlon(
    lat0_deg: float,
    lon0_deg: float,
    i: int,
    j: int,
    *,
    spacing_m: float = GRID_SPACING_M,
    radius_m: float = BODY_RADIUS_M,
) -> tuple[float, float]:
    """Geographic position of east-north node (i, j).

    x = i * spacing is east, y = j * spacing is north, both in meters.
    """
    x_m = i * spacing_m
    y_m = j * spacing_m
    lat = lat0_deg + math.degrees(y_m / radius_m)
    cos_lat = math.cos(math.radians(lat0_deg))
    if abs(cos_lat) < 1e-12:
        raise ExtractError("local easting is undefined at the pole")
    lon = lon0_deg + math.degrees(x_m / (radius_m * cos_lat))
    return lat, lon


def footprint_nodes(radius_m: float, *, spacing_m: float = GRID_SPACING_M) -> list[tuple[int, int]]:
    """Integer nodes (i, j) with hypot(i, j) * spacing <= radius."""
    if radius_m <= 0.0:
        raise ExtractError("footprint radius must be positive")
    limit = int(math.floor(radius_m / spacing_m)) + 1
    nodes: list[tuple[int, int]] = []
    limit_sq = (radius_m + 1e-6) ** 2
    for i in range(-limit, limit + 1):
        x_m = i * spacing_m
        for j in range(-limit, limit + 1):
            y_m = j * spacing_m
            if x_m * x_m + y_m * y_m <= limit_sq:
                nodes.append((i, j))
    if not nodes:
        raise ExtractError("footprint contains no nodes")
    return nodes


def slope_deg_at(i: int, j: int, elevation_m: Mapping[tuple[int, int], float]) -> float:
    """Central-difference slope over a 500 m baseline, in degrees."""
    gx = (elevation_m[(i + 1, j)] - elevation_m[(i - 1, j)]) / SLOPE_BASELINE_M
    gy = (elevation_m[(i, j + 1)] - elevation_m[(i, j - 1)]) / SLOPE_BASELINE_M
    return math.degrees(math.atan(math.hypot(gx, gy)))


def roughness_m_at(i: int, j: int, elevation_m: Mapping[tuple[int, int], float]) -> float:
    """RMS residual from a least-squares plane on the centered 5 by 5 window.

    The window spans 1000 m. RMS divides by all 25 residuals.
    """
    samples: list[tuple[float, float, float]] = []
    for a in _ROUGH_OFFSETS:
        for b in _ROUGH_OFFSETS:
            samples.append((a * GRID_SPACING_M, b * GRID_SPACING_M, elevation_m[(i + a, j + b)]))
    count = len(samples)
    mean_z = sum(z for _u, _v, z in samples) / count
    sum_uz = sum(u * z for u, _v, z in samples)
    sum_vz = sum(v * z for _u, v, z in samples)
    tilt_u = sum_uz / _SUM_U2
    tilt_v = sum_vz / _SUM_U2
    residual_sq = 0.0
    for u, v, z in samples:
        residual = z - (mean_z + tilt_u * u + tilt_v * v)
        residual_sq += residual * residual
    return math.sqrt(residual_sq / count)


def mean_slope_and_roughness(
    nodes: Sequence[tuple[int, int]],
    elevation_m: Mapping[tuple[int, int], float],
) -> tuple[float, float]:
    if not nodes:
        raise ExtractError("footprint contains no nodes")
    slope_sum = 0.0
    rough_sum = 0.0
    for i, j in nodes:
        slope_sum += slope_deg_at(i, j, elevation_m)
        rough_sum += roughness_m_at(i, j, elevation_m)
    count = len(nodes)
    return slope_sum / count, rough_sum / count


def great_circle_distance_km(
    lat1_deg: float,
    lon1_deg: float,
    lat2_deg: float,
    lon2_deg: float,
    *,
    body_radius_km: float = BODY_RADIUS_KM,
) -> float:
    phi1 = math.radians(lat1_deg)
    phi2 = math.radians(lat2_deg)
    dphi = phi2 - phi1
    dlon = (lon2_deg - lon1_deg + 180.0) % 360.0 - 180.0
    dlambda = math.radians(dlon)
    hav = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    hav = min(1.0, max(0.0, hav))
    return 2.0 * math.asin(math.sqrt(hav)) * body_radius_km


def theta_sub_earth_deg(lat_deg: float, lon_deg: float) -> float:
    """Great-circle angle from the mean sub-Earth point (0 N, 0 E)."""
    arg = math.cos(math.radians(lat_deg)) * math.cos(math.radians(lon_deg))
    arg = min(1.0, max(-1.0, arg))
    return math.degrees(math.acos(arg))


def rf_quiet_proxy_from_theta(theta_deg: float) -> float:
    span = 180.0 - SHIELD_BOUNDARY_DEG
    raw = (theta_deg - SHIELD_BOUNDARY_DEG) / span
    return min(1.0, max(0.0, raw))


def starship_access_score(lat_deg: float) -> float:
    """Planning estimate. This is not a SpaceX landing specification."""
    return 1.0 - abs(lat_deg) / 90.0


def require_in_shielded_zone(site_id: str, theta_deg: float) -> None:
    if theta_deg <= SHIELD_BOUNDARY_DEG:
        raise ExtractError(
            f"{site_id}: theta_deg={theta_deg:.4f} is outside the "
            f"Shielded Zone of the Moon (boundary {SHIELD_BOUNDARY_DEG} deg)"
        )


def pearson_correlation(xs: Sequence[float], ys: Sequence[float]) -> float:
    if len(xs) != len(ys) or len(xs) < 2:
        raise ExtractError("Pearson correlation needs at least two paired values")
    count = len(xs)
    mean_x = sum(xs) / count
    mean_y = sum(ys) / count
    sxx = sum((x - mean_x) ** 2 for x in xs)
    syy = sum((y - mean_y) ** 2 for y in ys)
    if sxx == 0.0 or syy == 0.0:
        raise ExtractError("Pearson correlation is undefined for zero variance")
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy)


def _skip_ws_and_comments(text: str, index: int) -> int:
    n = len(text)
    while index < n:
        if text[index].isspace():
            index += 1
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            if end < 0:
                raise ExtractError("PDS label: unterminated comment")
            index = end + 2
            continue
        break
    return index


def _skip_unit(text: str, index: int) -> int:
    peeked = _skip_ws_and_comments(text, index)
    if peeked < len(text) and text[peeked] == "<":
        end = text.find(">", peeked + 1)
        if end < 0:
            raise ExtractError("PDS label: unterminated unit")
        return end + 1
    return index


def parse_pds3_pairs(text: str) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    index = 0
    n = len(text)
    while True:
        index = _skip_ws_and_comments(text, index)
        if index >= n:
            break
        start = index
        if text[index] == "^":
            index += 1
        while index < n and (text[index].isalnum() or text[index] == "_"):
            index += 1
        if index == start or (text[start] == "^" and index == start + 1):
            snippet = text[start:start + 40].replace("\n", " ")
            raise ExtractError(f"PDS label: expected a keyword near {snippet!r}")
        key = text[start:index]
        after_key = _skip_ws_and_comments(text, index)
        if key == "END" and (after_key >= n or text[after_key] != "="):
            break
        if after_key >= n or text[after_key] != "=":
            raise ExtractError(f"PDS label: expected '=' after {key}")
        index = _skip_ws_and_comments(text, after_key + 1)
        if index >= n:
            raise ExtractError(f"PDS label: missing value for {key}")
        if text[index] in "\"'":
            quote = text[index]
            end = text.find(quote, index + 1)
            if end < 0:
                raise ExtractError(f"PDS label: unterminated string for {key}")
            value = text[index + 1:end].strip()
            index = end + 1
        elif text[index] == "{":
            end = text.find("}", index + 1)
            if end < 0:
                raise ExtractError(f"PDS label: unterminated set for {key}")
            value = text[index:end + 1].strip()
            index = end + 1
        else:
            end = index
            while end < n and not text[end].isspace():
                end += 1
            value = text[index:end].strip()
            index = end
        index = _skip_unit(text, index)
        pairs.append((key, value))
    return pairs


def _objects_by_name(
    pairs: Sequence[tuple[str, str]],
) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    top: dict[str, str] = {}
    stack: list[tuple[str, dict[str, str]]] = []
    finished: dict[str, dict[str, str]] = {}
    for key, value in pairs:
        if key == "OBJECT":
            stack.append((value, {}))
            continue
        if key == "END_OBJECT":
            if not stack:
                raise ExtractError("PDS label: END_OBJECT without OBJECT")
            name, body = stack.pop()
            if value != name:
                raise ExtractError(f"PDS label: END_OBJECT {value} does not close {name}")
            finished[name] = body
            continue
        if stack:
            stack[-1][1][key] = value
        else:
            top[key] = value
    if stack:
        raise ExtractError("PDS label: unclosed OBJECT")
    return top, finished


def _required(table: Mapping[str, str], key: str) -> str:
    if key not in table:
        raise ExtractError(f"PDS label: missing {key}")
    return table[key]


def _as_int(raw: str, *, key: str) -> int:
    try:
        return int(raw, 10)
    except ValueError as exc:
        raise ExtractError(f"PDS label: {key} is not an integer: {raw!r}") from exc


def _as_float(raw: str, *, key: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise ExtractError(f"PDS label: {key} is not a number: {raw!r}") from exc
    if not math.isfinite(value):
        raise ExtractError(f"PDS label: {key} must be finite")
    return value


def confirm_label(text: str) -> ProductLabel:
    """Parse the detached PDS3 label and reject a product that is not SLDEM2015."""
    top, objects = _objects_by_name(parse_pds3_pairs(text))
    image = objects.get("IMAGE")
    container = objects.get("UNCOMPRESSED_FILE")
    projection = objects.get("IMAGE_MAP_PROJECTION")
    if image is None or container is None or projection is None:
        raise ExtractError("PDS label is missing IMAGE, UNCOMPRESSED_FILE, or projection")
    label = ProductLabel(
        product_id=_required(top, "PRODUCT_ID"),
        version=_required(top, "PRODUCT_VERSION_ID"),
        dataset_id=_required(top, "DATA_SET_ID"),
        lines=_as_int(_required(image, "LINES"), key="LINES"),
        samples=_as_int(_required(image, "LINE_SAMPLES"), key="LINE_SAMPLES"),
        sample_type=_required(image, "SAMPLE_TYPE"),
        sample_bits=_as_int(_required(image, "SAMPLE_BITS"), key="SAMPLE_BITS"),
        scaling_factor=_as_float(_required(image, "SCALING_FACTOR"), key="SCALING_FACTOR"),
        offset_km=_as_float(_required(image, "OFFSET"), key="OFFSET"),
        unit=_required(image, "UNIT"),
        minimum_km=_as_float(_required(image, "MINIMUM"), key="MINIMUM"),
        maximum_km=_as_float(_required(image, "MAXIMUM"), key="MAXIMUM"),
        map_resolution=_as_float(_required(projection, "MAP_RESOLUTION"), key="MAP_RESOLUTION"),
        map_scale_km_per_pix=_as_float(_required(projection, "MAP_SCALE"), key="MAP_SCALE"),
        body_radius_km=_as_float(_required(projection, "A_AXIS_RADIUS"), key="A_AXIS_RADIUS"),
        projection=_required(projection, "MAP_PROJECTION_TYPE"),
        line_projection_offset=_as_float(
            _required(projection, "LINE_PROJECTION_OFFSET"),
            key="LINE_PROJECTION_OFFSET",
        ),
        sample_projection_offset=_as_float(
            _required(projection, "SAMPLE_PROJECTION_OFFSET"),
            key="SAMPLE_PROJECTION_OFFSET",
        ),
        record_bytes=_as_int(_required(container, "RECORD_BYTES"), key="RECORD_BYTES"),
        file_records=_as_int(_required(container, "FILE_RECORDS"), key="FILE_RECORDS"),
    )
    expected_line_offset = (LAT_ORIGIN_DEG - CENTER_LATITUDE_DEG) * PIXELS_PER_DEGREE - 0.5
    expected_sample_offset = CENTER_LONGITUDE_DEG * PIXELS_PER_DEGREE - 0.5
    exact = (
        ("PRODUCT_ID", label.product_id, PRODUCT_ID),
        ("PRODUCT_VERSION_ID", label.version, PRODUCT_VERSION),
        ("DATA_SET_ID", label.dataset_id, DATASET_ID),
        ("LINES", label.lines, GRID_LINES),
        ("LINE_SAMPLES", label.samples, GRID_SAMPLES),
        ("SAMPLE_TYPE", label.sample_type, SAMPLE_TYPE),
        ("SAMPLE_BITS", label.sample_bits, SAMPLE_BITS),
        ("UNIT", label.unit, "KILOMETER"),
        ("MAP_PROJECTION_TYPE", label.projection, PROJECTION),
        ("RECORD_BYTES", label.record_bytes, ROW_STRIDE),
        ("FILE_RECORDS", label.file_records, GRID_LINES),
    )
    for name, got, expect in exact:
        if got != expect:
            raise ExtractError(f"label {name} is {got!r}; expected {expect!r}")
    floats = (
        ("SCALING_FACTOR", label.scaling_factor, 1.0, 1e-12),
        ("OFFSET", label.offset_km, BODY_RADIUS_KM, 1e-6),
        ("MAP_RESOLUTION", label.map_resolution, PIXELS_PER_DEGREE, 1e-9),
        ("A_AXIS_RADIUS", label.body_radius_km, BODY_RADIUS_KM, 1e-6),
        ("LINE_PROJECTION_OFFSET", label.line_projection_offset, expected_line_offset, 1e-6),
        ("SAMPLE_PROJECTION_OFFSET", label.sample_projection_offset, expected_sample_offset, 1e-6),
    )
    for name, got, expect, tol in floats:
        if not math.isclose(got, expect, rel_tol=0.0, abs_tol=tol):
            raise ExtractError(f"label {name} is {got}; expected {expect}")
    if not label.minimum_km < label.maximum_km:
        raise ExtractError("label MINIMUM must be below MAXIMUM")
    if label.lines * label.record_bytes != EXPECTED_IMAGE_BYTES:
        raise ExtractError(
            f"label image size is {label.lines * label.record_bytes}; "
            f"expected {EXPECTED_IMAGE_BYTES}"
        )
    return label


def validate_elevations_km(
    values: array.array,
    *,
    minimum_km: float,
    maximum_km: float,
) -> None:
    for value in values:
        sample = float(value)
        if not math.isfinite(sample) or sample < minimum_km or sample > maximum_km:
            raise ExtractError(
                "elevation sample is non-finite or outside the label range "
                f"[{minimum_km}, {maximum_km}] km"
            )


def window_bounds_for_nodes(
    lat0_deg: float,
    lon0_deg: float,
    nodes: Sequence[tuple[int, int]],
    *,
    margin_px: int = WINDOW_PIXEL_MARGIN,
) -> tuple[int, int, int, int]:
    """Inclusive row/column bounds covering bilinear samples of the nodes."""
    if not nodes:
        raise ExtractError("cannot bound an empty node set")
    rows: list[int] = []
    cols: list[int] = []
    for i, j in nodes:
        lat, lon = node_latlon(lat0_deg, lon0_deg, i, j)
        rf, cf = continuous_pixel_index(lat, lon)
        rows.append(math.floor(rf))
        cols.append(math.floor(cf))
    row0 = min(rows) - margin_px
    row1 = max(rows) + 1 + margin_px
    col0 = min(cols) - margin_px
    col1 = max(cols) + 1 + margin_px
    if row0 < 0 or col0 < 0 or row1 >= GRID_LINES or col1 >= GRID_SAMPLES:
        raise ExtractError(
            f"requested window rows {row0}-{row1} cols {col0}-{col1} leaves the SLDEM2015 grid"
        )
    return row0, row1, col0, col1


def _decode_le_f32(blob: bytes) -> array.array:
    if len(blob) % BYTES_PER_SAMPLE != 0:
        raise ExtractError("elevation window byte count is not a multiple of 4")
    values = array.array("f")
    values.frombytes(blob)
    if sys.byteorder != "little":
        values.byteswap()
    return values


_TLS = threading.local()


def _http_connection() -> http.client.HTTPSConnection:
    conn = getattr(_TLS, "conn", None)
    if conn is None:
        if _PARSED_URL.hostname is None:
            raise ExtractError("product URL has no host")
        conn = http.client.HTTPSConnection(_PARSED_URL.hostname, timeout=120)
        _TLS.conn = conn
    return conn


def _reset_connection() -> None:
    conn = getattr(_TLS, "conn", None)
    if conn is not None:
        conn.close()
    _TLS.conn = None


def fetch_byte_range(start: int, end: int) -> tuple[bytes, int]:
    """Fetch inclusive bytes. Require HTTP 206 and return (body, total_size)."""
    if start < 0 or end < start:
        raise ExtractError(f"invalid byte range {start}-{end}")
    header = f"bytes={start}-{end}"
    last_error: Exception | None = None
    for _attempt in range(3):
        try:
            conn = _http_connection()
            conn.request(
                "GET",
                _PARSED_URL.path,
                headers={
                    "User-Agent": "lunar-21cm-array/extract_sites",
                    "Range": header,
                    "Connection": "keep-alive",
                },
            )
            response = conn.getresponse()
            body = response.read()
            status = response.status
            content_range = response.getheader("Content-Range")
        except (http.client.HTTPException, TimeoutError, OSError) as exc:
            last_error = exc
            _reset_connection()
            continue
        if status != 206:
            raise ExtractError(
                f"range request {header} returned HTTP {status}; expected 206"
            )
        if content_range is None or "/" not in content_range:
            raise ExtractError("range response is missing Content-Range")
        total_text = content_range.rsplit("/", 1)[-1]
        try:
            total = int(total_text)
        except ValueError as exc:
            raise ExtractError(f"unreadable Content-Range total: {content_range}") from exc
        expected = end - start + 1
        if len(body) != expected:
            raise ExtractError(
                f"range {header} returned {len(body)} bytes; expected {expected}"
            )
        if total != EXPECTED_IMAGE_BYTES:
            raise ExtractError(
                f"remote image size is {total} bytes; expected {EXPECTED_IMAGE_BYTES}"
            )
        return body, total
    raise ExtractError(f"range request failed for {header}: {last_error}")


def fetch_window_bytes(row0: int, row1: int, col0: int, col1: int) -> bytes:
    """Column slices for each row, concatenated in row order."""
    n_rows = row1 - row0 + 1
    n_cols = col1 - col0 + 1
    width = n_cols * BYTES_PER_SAMPLE
    pieces: dict[int, bytes] = {}

    def one_row(row: int) -> tuple[int, bytes]:
        start = row * ROW_STRIDE + col0 * BYTES_PER_SAMPLE
        end = start + width - 1
        body, _total = fetch_byte_range(start, end)
        return row, body

    workers = 4 if n_rows > 1 else 1
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one_row, row) for row in range(row0, row1 + 1)]
        for future in as_completed(futures):
            row, body = future.result()
            pieces[row] = body
    if len(pieces) != n_rows:
        raise ExtractError("window fetch did not return every row")
    return b"".join(pieces[row] for row in range(row0, row1 + 1))


def _cache_path(cache_dir: Path, tag: str, row0: int, row1: int, col0: int, col1: int) -> Path:
    return cache_dir / f"sldem2015_{tag}_{row0}_{row1}_{col0}_{col1}.bin"


def load_window(
    cache_dir: Path,
    tag: str,
    row0: int,
    row1: int,
    col0: int,
    col1: int,
    label: ProductLabel,
) -> tuple[ElevationWindow, str, int]:
    """Return the window, its SHA-256, and its byte count. Download if absent."""
    path = _cache_path(cache_dir, tag, row0, row1, col0, col1)
    expected = (row1 - row0 + 1) * (col1 - col0 + 1) * BYTES_PER_SAMPLE
    if path.is_file() and path.stat().st_size == expected:
        blob = path.read_bytes()
    else:
        if path.is_file():
            path.unlink()
        print(
            f"fetching {tag} rows {row0}-{row1} cols {col0}-{col1}",
            file=sys.stderr,
        )
        blob = fetch_window_bytes(row0, row1, col0, col1)
        if len(blob) != expected:
            raise ExtractError(f"{tag} window has {len(blob)} bytes; expected {expected}")
        cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
    values = _decode_le_f32(blob)
    validate_elevations_km(
        values,
        minimum_km=label.minimum_km,
        maximum_km=label.maximum_km,
    )
    digest = hashlib.sha256(blob).hexdigest()
    window = ElevationWindow(
        row0=row0,
        row1=row1,
        col0=col0,
        col1=col1,
        values_km=values,
    )
    return window, digest, len(blob)


def sample_nodes_m(
    window: ElevationWindow,
    lat0_deg: float,
    lon0_deg: float,
    nodes: Sequence[tuple[int, int]],
) -> dict[tuple[int, int], float]:
    sampled: dict[tuple[int, int], float] = {}
    for i, j in nodes:
        lat, lon = node_latlon(lat0_deg, lon0_deg, i, j)
        sampled[(i, j)] = window.sample_m(lat, lon)
    return sampled


def _fmt4(value: float) -> str:
    return f"{value:.4f}"


def _row_is_empty(row: Mapping[str | None, str | None]) -> bool:
    return all(value is None or str(value).strip() == "" for value in row.values())


def load_candidates(path: str | Path) -> list[Candidate]:
    csv_path = Path(path)
    if not csv_path.is_file():
        raise ExtractError(f"candidate source CSV not found: {csv_path.name}")
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ExtractError("candidate source CSV has no header row")
        headers = [(name or "").strip() for name in reader.fieldnames]
        missing = [col for col in SOURCE_COLUMNS if col not in headers]
        if missing:
            raise ExtractError("candidate source CSV missing columns: " + ", ".join(missing))
        candidates: list[Candidate] = []
        seen: set[str] = set()
        for line_no, raw in enumerate(reader, start=2):
            row = {
                (key.strip() if key else key): (value.strip() if isinstance(value, str) else value)
                for key, value in raw.items()
            }
            if _row_is_empty(row):
                continue
            site_id = row.get("site_id") or ""
            if not site_id:
                raise ExtractError(f"row {line_no}: site_id is empty")
            if site_id in seen:
                raise ExtractError(f"row {line_no}: duplicate site_id {site_id}")
            seen.add(site_id)
            source_name = row.get("source_name") or ""
            source = row.get("source") or ""
            if not source_name or not source:
                raise ExtractError(f"row {line_no}: source_name and source are required")
            try:
                tier = int(row.get("farview_tier") or "", 10)
            except ValueError as exc:
                raise ExtractError(f"row {line_no}: farview_tier is not an integer") from exc
            if tier not in (1, 2):
                raise ExtractError(f"row {line_no}: farview_tier must be 1 or 2")
            lat_text = row.get("lat_deg") or ""
            lon_text = row.get("lon_deg") or ""
            try:
                lat = float(lat_text)
                lon = float(lon_text)
            except ValueError as exc:
                raise ExtractError(f"row {line_no}: coordinates are not numbers") from exc
            if not math.isfinite(lat) or not -90.0 <= lat <= 90.0:
                raise ExtractError(f"row {line_no}: lat_deg must be in [-90, 90]")
            if not math.isfinite(lon) or not 0.0 <= lon <= 360.0:
                raise ExtractError(f"row {line_no}: lon_deg must be in [0, 360]")
            candidates.append(
                Candidate(
                    site_id=site_id,
                    source_name=source_name,
                    farview_tier=tier,
                    lat_deg=lat,
                    lon_deg=lon,
                    lat_text=lat_text,
                    lon_text=lon_text,
                    source=source,
                )
            )
    if not candidates:
        raise ExtractError("candidate source CSV contains no data rows")
    return candidates


def _download_text(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "lunar-21cm-array/extract_sites"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            if response.status != 200:
                raise ExtractError(f"label request returned HTTP {response.status}")
            blob = response.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ExtractError(f"label download failed: {exc}") from exc
    dest.write_bytes(blob)


def ensure_label(cache_dir: Path) -> tuple[ProductLabel, str]:
    path = cache_dir / "sldem2015_128_60s_60n_000_360_float.lbl"
    if not path.is_file() or path.stat().st_size <= 0:
        print(f"downloading {path.name}", file=sys.stderr)
        _download_text(LABEL_URL, path)
    text = path.read_text(encoding="utf-8")
    label = confirm_label(text)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return label, digest


def _point_window_bounds(lat_deg: float, lon_deg: float) -> tuple[int, int, int, int]:
    rf, cf = continuous_pixel_index(lat_deg, lon_deg)
    row0 = math.floor(rf) - WINDOW_PIXEL_MARGIN
    row1 = math.floor(rf) + 1 + WINDOW_PIXEL_MARGIN
    col0 = math.floor(cf) - WINDOW_PIXEL_MARGIN
    col1 = math.floor(cf) + 1 + WINDOW_PIXEL_MARGIN
    if row0 < 0 or col0 < 0 or row1 >= GRID_LINES or col1 >= GRID_SAMPLES:
        raise ExtractError("Chang'e-4 sample window leaves the SLDEM2015 grid")
    return row0, row1, col0, col1


def change4_elevation_m(cache_dir: Path, label: ProductLabel) -> tuple[float, dict[str, object]]:
    row0, row1, col0, col1 = _point_window_bounds(CHANGE4_LAT_DEG, CHANGE4_LON_DEG)
    window, digest, nbytes = load_window(
        cache_dir, "change4", row0, row1, col0, col1, label
    )
    elevation_m = window.sample_m(CHANGE4_LAT_DEG, CHANGE4_LON_DEG)
    delta_m = abs(elevation_m - CHANGE4_PUBLISHED_ELEVATION_M)
    if delta_m > CHANGE4_TOLERANCE_M:
        raise ExtractError(
            "Chang'e-4 elevation check failed: "
            f"sampled {elevation_m:.3f} m, published {CHANGE4_PUBLISHED_ELEVATION_M:.1f} m, "
            f"difference {delta_m:.3f} m exceeds {CHANGE4_TOLERANCE_M:.0f} m"
        )
    record = {
        "col_end": col1,
        "col_start": col0,
        "elevation_m": float(f"{elevation_m:.3f}"),
        "lat_deg": CHANGE4_LAT_DEG,
        "lon_deg": CHANGE4_LON_DEG,
        "published_elevation_m": CHANGE4_PUBLISHED_ELEVATION_M,
        "row_end": row1,
        "row_start": row0,
        "sha256": digest,
        "tolerance_m": CHANGE4_TOLERANCE_M,
        "window_bytes": nbytes,
    }
    return elevation_m, record


def _write_csv(path: Path, header: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)


def write_ranking_files(
    sites_csv: str | Path,
    markdown_path: str | Path,
    csv_path: str | Path,
) -> None:
    sites = load_sites(sites_csv)
    weights = resolve_weights()
    ranked = rank_sites(sites, weights)
    md_path = Path(markdown_path)
    out_csv = Path(csv_path)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(
        RANKING_PREAMBLE + format_markdown_table(ranked, weights),
        encoding="utf-8",
    )
    write_ranked_csv(out_csv, ranked)


def run_extract(
    *,
    cache_dir: Path,
    sources_path: Path,
    output_path: Path,
    manifest_path: Path,
    footprint_path: Path,
    ranking_md: Path,
    ranking_csv: Path,
) -> tuple[float, float]:
    candidates = load_candidates(sources_path)
    for candidate in candidates:
        theta = theta_sub_earth_deg(candidate.lat_deg, candidate.lon_deg)
        require_in_shielded_zone(candidate.site_id, theta)
    label, label_sha = ensure_label(cache_dir)
    _elevation, change4 = change4_elevation_m(cache_dir, label)

    nodes_by_radius = {radius: footprint_nodes(radius) for radius in ALL_RADII_M}
    sample_nodes: set[tuple[int, int]] = set()
    for nodes in nodes_by_radius.values():
        for i, j in nodes:
            for a in _ROUGH_OFFSETS:
                for b in _ROUGH_OFFSETS:
                    sample_nodes.add((i + a, j + b))
    sample_list = sorted(sample_nodes)

    primary_rows: list[list[object]] = []
    check_rows: list[list[object]] = []
    manifest_sites: list[dict[str, object]] = []
    rf_values: list[float] = []
    access_values: list[float] = []
    slope_values: list[float] = []
    rough_values: list[float] = []

    for candidate in candidates:
        theta = theta_sub_earth_deg(candidate.lat_deg, candidate.lon_deg)
        row0, row1, col0, col1 = window_bounds_for_nodes(
            candidate.lat_deg,
            candidate.lon_deg,
            sample_list,
        )
        window, digest, nbytes = load_window(
            cache_dir,
            candidate.site_id.lower(),
            row0,
            row1,
            col0,
            col1,
            label,
        )
        elevation = sample_nodes_m(window, candidate.lat_deg, candidate.lon_deg, sample_list)
        rf_text = _fmt4(rf_quiet_proxy_from_theta(theta))
        access_text = _fmt4(starship_access_score(candidate.lat_deg))
        rf_values.append(float(rf_text))
        access_values.append(float(access_text))
        metrics: dict[float, tuple[str, str, int]] = {}
        for radius in ALL_RADII_M:
            slope, rough = mean_slope_and_roughness(nodes_by_radius[radius], elevation)
            slope_text = _fmt4(slope)
            rough_text = _fmt4(rough)
            if float(slope_text) < 0.0 or float(rough_text) < 0.0:
                raise ExtractError(f"{candidate.site_id}: negative terrain metric")
            metrics[radius] = (slope_text, rough_text, len(nodes_by_radius[radius]))
        slope_text, rough_text, _count = metrics[PRIMARY_RADIUS_M]
        slope_values.append(float(slope_text))
        rough_values.append(float(rough_text))
        primary_rows.append(
            [
                candidate.site_id,
                candidate.lat_text,
                candidate.lon_text,
                slope_text,
                rough_text,
                rf_text,
                access_text,
            ]
        )
        for radius in CHECK_RADII_M:
            check_slope, check_rough, _check_count = metrics[radius]
            check_rows.append(
                [
                    f"{radius / 1000.0:.1f}",
                    candidate.site_id,
                    candidate.lat_text,
                    candidate.lon_text,
                    check_slope,
                    check_rough,
                    rf_text,
                    access_text,
                ]
            )
        manifest_sites.append(
            {
                "col_end": col1,
                "col_start": col0,
                "farview_tier": candidate.farview_tier,
                "node_count": metrics[PRIMARY_RADIUS_M][2],
                "node_counts": [
                    {
                        "node_count": metrics[radius][2],
                        "radius_km": radius / 1000.0,
                    }
                    for radius in ALL_RADII_M
                ],
                "rf_quiet_proxy": float(rf_text),
                "roughness_m": float(rough_text),
                "row_end": row1,
                "row_start": row0,
                "sha256": digest,
                "site_id": candidate.site_id,
                "starship_access_score": float(access_text),
                "theta_deg": float(f"{theta:.6f}"),
                "window_bytes": nbytes,
                "mean_slope_deg": float(slope_text),
            }
        )

    rf_corr = pearson_correlation(rf_values, access_values)
    terrain_corr = pearson_correlation(slope_values, rough_values)
    _write_csv(output_path, SITE_COLUMNS, primary_rows)
    _write_csv(footprint_path, FOOTPRINT_COLUMNS, check_rows)
    manifest = {
        "body_radius_km": BODY_RADIUS_KM,
        "body_radius_m": BODY_RADIUS_M,
        "candidate_count": len(candidates),
        "change4": change4,
        "dataset_id": label.dataset_id,
        "footprint_check_radii_km": [radius / 1000.0 for radius in CHECK_RADII_M],
        "footprint_radius_km": PRIMARY_RADIUS_M / 1000.0,
        "grid_spacing_m": GRID_SPACING_M,
        "image_bytes": EXPECTED_IMAGE_BYTES,
        "label_sha256": label_sha,
        "label_url": LABEL_URL,
        "lines": label.lines,
        "map_scale_km_per_pix": label.map_scale_km_per_pix,
        "map_scale_m_per_pix": float(f"{label.map_scale_km_per_pix * 1000.0:.3f}"),
        "maximum_km": label.maximum_km,
        "mean_slope_roughness_pearson_r": float(f"{terrain_corr:.10f}"),
        "minimum_km": label.minimum_km,
        "offset_km": label.offset_km,
        "pixels_per_degree": PIXELS_PER_DEGREE,
        "product_id": label.product_id,
        "projection": "simple cylindrical",
        "registration": "pixel",
        "rf_quiet_proxy_starship_access_pearson_r": float(f"{rf_corr:.10f}"),
        "roughness_span_m": ROUGHNESS_SPAN_M,
        "roughness_window_nodes": ROUGHNESS_HALF_NODES * 2 + 1,
        "sample_bits": label.sample_bits,
        "sample_type": label.sample_type,
        "samples": label.samples,
        "scaling_factor": label.scaling_factor,
        "shield_boundary_deg": SHIELD_BOUNDARY_DEG,
        "sites": manifest_sites,
        "slope_baseline_m": SLOPE_BASELINE_M,
        "unit": label.unit,
        "url": IMAGE_URL,
        "version": label.version,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_ranking_files(output_path, ranking_md, ranking_csv)
    return rf_corr, terrain_corr


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.extract_sites",
        description=(
            "Sample SLDEM2015 around the FarView candidate set and write "
            "the default-weight ranking."
        ),
    )
    parser.add_argument("--cache-dir", default="data/raw")
    parser.add_argument("--sources", default="data/candidate_sources_v1.csv")
    parser.add_argument("--output", default="data/candidate_sites_v1.csv")
    parser.add_argument("--manifest", default="data/extraction_manifest_v1.json")
    parser.add_argument("--footprint-check", default="data/footprint_check_v1.csv")
    parser.add_argument("--ranking-md", default="results/ranking_v1.md")
    parser.add_argument("--ranking-csv", default="results/ranking_v1.csv")
    parser.add_argument(
        "--ranking-only",
        action="store_true",
        help="Rewrite the ranking from the site CSV at --output. Do not read rasters.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.ranking_only:
            write_ranking_files(args.output, args.ranking_md, args.ranking_csv)
            print(f"wrote {args.ranking_md}")
            print(f"wrote {args.ranking_csv}")
            return 0
        rf_corr, terrain_corr = run_extract(
            cache_dir=Path(args.cache_dir),
            sources_path=Path(args.sources),
            output_path=Path(args.output),
            manifest_path=Path(args.manifest),
            footprint_path=Path(args.footprint_check),
            ranking_md=Path(args.ranking_md),
            ranking_csv=Path(args.ranking_csv),
        )
    except ExtractError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.output}")
    print(f"wrote {args.manifest}")
    print(f"wrote {args.footprint_check}")
    print(f"wrote {args.ranking_md}")
    print(f"pearson(rf_quiet_proxy, starship_access_score)={rf_corr:.4f} (calculated)")
    print(f"pearson(mean_slope_deg, roughness_m)={terrain_corr:.4f} (calculated)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
