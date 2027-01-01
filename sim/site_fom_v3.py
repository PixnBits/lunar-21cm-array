"""Terrain-access site FoM v3 (DEC-012).

DEC-012 accepts Variant A (terrain-only access) as the ranking of record.
Variant B stays computable as a sensitivity case. This module scores a
500 m disk of SLDEM2015 at 512 px/deg. The scored patch is the best 500 m
disk whose center lies inside 1 km of the published coordinate. That radius
is the DEC-005 maximum baseline (calculated). DEC-005 places the P32 halo
on a 500 m ring (planning estimate). Variant A uses that terrain score
alone. Variant B uses 0.5 * latitude proxy + 0.5 * the same terrain score
(assumption). The centred 500 m disk is kept for comparison. A 5 km search
is reported as a diagnostic and is not ranked. A magnetic sample from the
public JAXA/PDS grid MA_GDOP_001 is reported and is not scored at magnetic
weight 0.

The latitude proxy stays computable and reproduces DEC-003. The rendered
study records Variant A as the ranking of record and Variant B as a
sensitivity case.

The default command reads the derived tables and does not use the network.
`--rebuild` reads `data/raw/` and range-fetches any missing SLDEM2015
windows. It compares those windows and labels with the extraction manifest
and stops if a SHA-256 differs, unless `--accept-new-data` is set. It
refuses to invent an elevation or a field value.

Threshold labels:
- Disk radius 500 m: assumption. Not a published Starship ellipse.
- Footprint search radius 1 km: the DEC-005 maximum baseline (calculated).
  Lattice spacing 250 m: assumption.
- Diagnostic search radius 5 km and its lattice spacing 500 m: assumptions.
  The diagnostic is not a ranking.
- Slope limit 5 deg: assumption, used by both variants. 10 deg is an
  assumption used only in the sweep. 15 deg is a planning estimate
  (Le Conte et al. 2023, arXiv:2307.11616, rover incline), not a Starship
  landing specification. Fractions at these three limits are reported and
  are not part of the access score.
- Roughness limit 20 m: planning estimate (same paper, under 20 m on a
  200 m scale). It is applied to the 1000 m disk diameter. That scale
  mismatch is an assumption. The limit is not retuned.
- Equal weight on the slope term and the roughness term: assumption.
- Variant B split 0.5 / 0.5: assumption.
- Magnetic anchor: grid-maximum total intensity, calculated, not a
  hazard threshold. Magnetic weight is 0 in both reported variants.
"""

from __future__ import annotations

import argparse
import array
import csv
import hashlib
import http.client
import json
import math
import os
import sys
import tempfile
import urllib.parse
import urllib.request
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from typing import Mapping, Sequence, TextIO

from sim.adopted_ranking import adopted_weights
from sim.extract_sites import (
    BODY_RADIUS_M,
    CHANGE4_LAT_DEG,
    CHANGE4_LON_DEG,
    CHANGE4_PUBLISHED_ELEVATION_M,
    CHANGE4_TOLERANCE_M,
    _as_float,
    _as_int,
    _objects_by_name,
    parse_pds3_pairs,
    pearson_correlation,
    theta_sub_earth_deg,
)
from sim.rf_options import SATURATION_THETA_DEG, _screen_keeps, load_magnetic_flags
from sim.site_fom import Site, anchor_score, load_sites

# SLDEM2015 512 px/deg tiles. Public PDS (Washington University).
SLDEM_TILE_DIR = (
    "https://pds-geosciences.wustl.edu/lro/"
    "lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/tiles/float_img/"
)
# The 7 km slope and roughness criteria come from the global 128 px/deg
# product already recorded in extraction_manifest_v1.json. This module
# does not recompute them.
SLDEM128_LABEL_URL = (
    "https://pds-geosciences.wustl.edu/lro/"
    "lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/global/float_img/"
    "sldem2015_128_60s_60n_000_360_float.lbl"
)
SLDEM_DATASET_ID = "LRO-L-LOLA-4-GDR-V1.0"
SLDEM_VERSION = "V2.0"
PIXELS_PER_DEGREE = 512.0
TILE_LINES = 15360
TILE_SAMPLES = 23040
TILE_RECORD_BYTES = TILE_SAMPLES * 4
TILE_IMAGE_BYTES = TILE_LINES * TILE_RECORD_BYTES
BODY_RADIUS_KM = 1737.4

# JAXA/PDS SELENE LMAG grid option. 30 km altitude, 1 deg spacing.
MAG_DIR = (
    "https://data.darts.isas.jaxa.jp/pub/pds3/"
    "sln-l-lmag-5-ma-grid-option-v1.0/"
)
MAG_DAT_URL = MAG_DIR + "data/MA_GDOP_001.dat"
MAG_LBL_URL = MAG_DIR + "data/MA_GDOP_001.lbl"
MAG_PDF_URL = MAG_DIR + "document/LMAG_Format_en_V01.pdf"
MAG_DAT_SHA256 = "f7be611d77e96afb5a6ec9e6631f8fe2824fcc96984c7b32dd9de0378e63852d"
MAG_LBL_SHA256 = "cc6486a15a6ebbc5b53f614c9b08f7cd774282a1513539e602c137612a169483"
MAG_PDF_SHA256 = "4941770ee1eb070ab2e445905d4395605acf5fbb76ac0e3a3597cb876c1f9393"
MAG_ALTITUDE_KM = 30.0
MAG_F_MAX_NT = 24.42
MAG_F_MAX_LAT = -20.0
MAG_F_MAX_LON = -123.5
MAG_F_MIN_NT = 0.0
MAG_F_MIN_LAT = 11.0
MAG_F_MIN_LON = -8.5
MAG_RECORD_COUNT = 64440
MAG_LAT0 = -89.0
MAG_LON0 = -179.5
MAG_DLAT = 1.0
MAG_DLON = 1.0
MAG_N_LAT = 179
MAG_N_LON = 360
# |hypot(X,Y,Z) - F| stays inside this band because F is stored at 0.01 nT.
MAG_HYPOT_TOL_NT = 0.051
MAG_SIGMA_UNESTIMATED = 999.0

# Chang'e-4 landing site, used only as a geolocation check on the 512 tile.
CHANGE4_TILE_ID = "sldem2015_512_60s_30s_135_180_float"
CHANGE4_WINDOW_SHA256 = (
    "3d9818ff1a7382eafff805a5949b72877ee9e9287a7cffd19f7e39fa9bcd77d8"
)
CHANGE4_LABEL_SHA256 = (
    "4e8b47f0cd771cb61578600d2354dcf1f379a1d7a2d4e4bc4d7b0eb17cb17e60"
)

# Access definition. See the module docstring for the labels.
DISK_RADIUS_M = 500.0  # assumption; scored disk
# DEC-005 maximum baseline (calculated). The P32 halo ring is 500 m (planning estimate).
FOOTPRINT_RADIUS_M = 1000.0
FOOTPRINT_LATTICE_SPACING_M = 250.0  # assumption
DIAGNOSTIC_SEARCH_RADIUS_M = 5000.0  # assumption; reported, not ranked
DIAGNOSTIC_LATTICE_SPACING_M = 500.0  # assumption
COVER_RADIUS_M = DIAGNOSTIC_SEARCH_RADIUS_M + DISK_RADIUS_M  # calculated
SLOPE_LIMIT_DEG = 5.0  # assumption; used by both variants
SLOPE_LIMITS_DEG: tuple[float, ...] = (5.0, 10.0, 15.0)
# 5 deg and 10 deg are assumptions. 15 deg is the Le Conte planning estimate.
LE_CONTE_SLOPE_LIMIT_DEG = 15.0
ROUGHNESS_LIMIT_M = 20.0  # planning estimate
BLEND_LATITUDE_WEIGHT = 0.5  # assumption
BLEND_TERRAIN_WEIGHT = 0.5  # assumption
MIN_DISK_PIXELS = 3
RETRIEVAL_DATE = "2026-12-31"

# Sensitivity knots. The baseline access weight is the DEC-003 value,
# inserted separately so it is the same float as adopted_weights().
_ACCESS_KNOTS: tuple[float, ...] = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
_MAG_KNOTS: tuple[float, ...] = (0.0, 0.05, 0.1, 0.15, 0.2)

def _patch_field_names(prefix: str, *, with_scores: bool) -> tuple[str, ...]:
    names = (
        f"{prefix}_offset_m",
        f"{prefix}_bearing_deg",
        f"{prefix}_east_m",
        f"{prefix}_north_m",
        f"{prefix}_pixel_count",
        f"{prefix}_mean_slope_deg",
        f"{prefix}_roughness_m",
        f"{prefix}_frac_le_5",
        f"{prefix}_frac_le_10",
        f"{prefix}_frac_le_15",
        f"{prefix}_access_5",
        f"{prefix}_access_10",
        f"{prefix}_access_15",
    )
    if with_scores:
        names = names + (
            f"{prefix}_slope_score",
            f"{prefix}_frac_score",
            f"{prefix}_rough_score",
        )
    return names


ACCESS_COLUMNS: tuple[str, ...] = (
    "site_id",
    "disk_radius_m",
    "footprint_radius_m",
    "footprint_lattice_spacing_m",
    "diagnostic_search_radius_m",
    "diagnostic_lattice_spacing_m",
    "slope_baseline_ns_m",
    "slope_baseline_ew_m",
    *_patch_field_names("centred", with_scores=True),
    *_patch_field_names("foot5", with_scores=True),
    *_patch_field_names("foot10", with_scores=False),
    *_patch_field_names("foot15", with_scores=False),
    *_patch_field_names("diag5", with_scores=False),
    "terrain_access_score",
    "tile_id",
    "row_start",
    "row_end",
    "col_start",
    "col_end",
    "window_bytes",
    "window_sha256",
)

MAG_COLUMNS: tuple[str, ...] = (
    "site_id",
    "b_nt",
    "b_nearest_nt",
    "nearest_lat_deg",
    "nearest_lon_deg",
    "b_sigma_nt",
    "sample_method",
)

RESULT_COLUMNS: tuple[str, ...] = (
    "site_id",
    "variant_a_rank",
    "variant_a_fom",
    "variant_a_delta_rank",
    "variant_b_rank",
    "variant_b_fom",
    "variant_b_delta_rank",
    "old_rank",
    "old_fom",
    "centred_rank",
    "centred_fom",
    "lat_deg",
    "lon_deg",
    "theta_deg",
    "mean_slope_deg",
    "roughness_m",
    "starship_access_score",
    "terrain_access_score",
    "variant_b_access_score",
    "centred_access_score",
    "diag5_access_score",
    "foot_offset_m",
    "foot_bearing_deg",
    "foot_east_m",
    "foot_north_m",
    "diag5_offset_m",
    "diag5_bearing_deg",
    "diag5_east_m",
    "diag5_north_m",
    "centred_frac_le_5",
    "centred_frac_le_10",
    "centred_frac_le_15",
    "foot_frac_le_5",
    "foot_frac_le_10",
    "foot_frac_le_15",
    "diag5_frac_le_5",
    "diag5_frac_le_10",
    "diag5_frac_le_15",
    "magnetic_flag",
    "b_nt",
    "magnetic_score",
)

SENSITIVITY_COLUMNS: tuple[str, ...] = (
    "variant",
    "slope_limit_deg",
    "access_weight",
    "magnetic_weight",
    "slope_weight",
    "roughness_weight",
    "is_baseline",
    "spearman_vs_variant",
    "rank1",
    "rank2",
    "rank3",
)

STABILITY_COLUMNS: tuple[str, ...] = (
    "variant",
    "site_id",
    "variant_rank",
    "latitude_proxy_rank",
    "delta_rank",
    "rank1_count",
    "top3_count",
    "min_rank",
    "max_rank",
    "scenario_count",
)

_ALLOWED_HOSTS = frozenset(
    {"pds-geosciences.wustl.edu", "data.darts.isas.jaxa.jp"}
)


class SiteFomV3Error(Exception):
    """The v3 study cannot be completed from the inputs in hand."""


@dataclass(frozen=True)
class TileGeometry:
    """Pixel-registered simple-cylindrical tile. Row increases south."""

    tile_id: str
    ppd: float
    radius_m: float
    center_lat_deg: float
    center_lon_deg: float
    line_offset: float
    sample_offset: float
    lines: int
    samples: int
    minimum_km: float
    maximum_km: float
    map_scale_km: float
    minimum_lat_deg: float
    maximum_lat_deg: float
    westernmost_deg: float
    easternmost_deg: float

    def continuous_index(self, lat_deg: float, lon_deg: float) -> tuple[float, float]:
        row = self.line_offset - (lat_deg - self.center_lat_deg) * self.ppd
        col = self.sample_offset + (lon_deg - self.center_lon_deg) * self.ppd
        return row, col

    def pixel_center(self, row: int, col: int) -> tuple[float, float]:
        lat = self.center_lat_deg + (self.line_offset - row) / self.ppd
        lon = self.center_lon_deg + (col - self.sample_offset) / self.ppd
        return lat, lon


@dataclass(frozen=True)
class DiskMetrics:
    pixel_count: int
    mean_slope_deg: float
    roughness_m: float
    frac_le_5: float
    frac_le_10: float
    frac_le_15: float
    frac_le_limit: float
    slope_score: float
    frac_score: float
    rough_score: float
    access_score: float


@dataclass(frozen=True)
class PatchScore:
    """One 500 m disk. Access values are rounded to 6 decimals."""

    offset_m: float
    bearing_deg: float
    east_m: float
    north_m: float
    pixel_count: int
    mean_slope_deg: float
    roughness_m: float
    frac_le_5: float
    frac_le_10: float
    frac_le_15: float
    access_5: float
    access_10: float
    access_15: float
    slope_score_5: float
    frac_score_5: float
    rough_score_5: float

    def access_at(self, slope_limit_deg: float) -> float:
        if math.isclose(slope_limit_deg, 5.0, abs_tol=1e-9):
            return self.access_5
        if math.isclose(slope_limit_deg, 10.0, abs_tol=1e-9):
            return self.access_10
        if math.isclose(slope_limit_deg, 15.0, abs_tol=1e-9):
            return self.access_15
        raise SiteFomV3Error(f"no stored access at {slope_limit_deg} deg")


@dataclass(frozen=True)
class ScenarioWeights:
    access: float
    magnetic: float
    slope: float
    roughness: float
    is_baseline: bool

    def as_map(self) -> dict[str, float]:
        return {
            "mean_slope_deg": self.slope,
            "roughness_m": self.roughness,
            "access": self.access,
            "magnetic": self.magnetic,
        }


@dataclass(frozen=True)
class SiteRecord:
    site: Site
    theta_deg: float
    kept: bool
    centred: PatchScore
    foot5: PatchScore
    foot10: PatchScore
    foot15: PatchScore
    diag5: PatchScore
    terrain_access_score: float
    magnetic_flag: str
    b_nt: float
    b_nearest_nt: float
    nearest_lat_deg: float
    nearest_lon_deg: float
    b_sigma_nt: float

    def variant_b_access(self, terrain_access: float | None = None) -> float:
        """0.5 * latitude proxy + 0.5 * terrain access (assumption).

        The default terrain value is the shared 1 km patch. Latitude does not
        depend on the patch, so the same patch maximises both variants.
        """
        terrain = self.terrain_access_score if terrain_access is None else terrain_access
        return (
            BLEND_LATITUDE_WEIGHT * self.site.starship_access_score
            + BLEND_TERRAIN_WEIGHT * terrain
        )


@dataclass(frozen=True)
class Ranked:
    rank: int
    site_id: str
    fom: float


@dataclass(frozen=True)
class Stability:
    variant: str
    site_id: str
    variant_rank: int
    latitude_proxy_rank: int
    delta_rank: int
    rank1_count: int
    top3_count: int
    min_rank: int
    max_rank: int
    scenario_count: int


@dataclass(frozen=True)
class ScenarioResult:
    weights: ScenarioWeights
    access_kind: str
    slope_limit_deg: float | None
    spearman_vs_baseline: float
    order: tuple[str, ...]
    is_baseline: bool


@dataclass(frozen=True)
class Study:
    records: tuple[SiteRecord, ...]
    variant_a: tuple[Ranked, ...]
    variant_b: tuple[Ranked, ...]
    latitude_proxy: tuple[Ranked, ...]
    centred: tuple[Ranked, ...]
    variant_a_10: tuple[Ranked, ...]
    variant_a_15: tuple[Ranked, ...]
    variant_b_10: tuple[Ranked, ...]
    variant_b_15: tuple[Ranked, ...]
    scenarios: tuple[ScenarioResult, ...]
    stability: tuple[Stability, ...]
    f_max_nt: float
    spearman_a_vs_latitude: float
    spearman_b_vs_latitude: float
    spearman_a_vs_b: float
    spearman_a_vs_centred: float
    spearman_b_vs_centred: float
    spearman_a10_vs_a: float
    spearman_a15_vs_a: float
    spearman_b10_vs_b: float
    spearman_b15_vs_b: float
    pearson_access_vs_latitude: float
    pearson_access_vs_slope: float
    pearson_slope_vs_roughness: float


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def equator_m_per_px(radius_m: float = BODY_RADIUS_M, ppd: float = PIXELS_PER_DEGREE) -> float:
    """Ground spacing of one pixel at the equator (calculated)."""
    return radius_m * math.pi / (180.0 * ppd)


def ns_baseline_m(radius_m: float = BODY_RADIUS_M, ppd: float = PIXELS_PER_DEGREE) -> float:
    """North-south length of a ±1 pixel central difference (calculated)."""
    return 2.0 * equator_m_per_px(radius_m, ppd)


def ew_baseline_m(lat_deg: float, radius_m: float = BODY_RADIUS_M, ppd: float = PIXELS_PER_DEGREE) -> float:
    cos_lat = math.cos(math.radians(lat_deg))
    if cos_lat <= 1e-12:
        raise SiteFomV3Error("east-west baseline is undefined at the pole")
    return ns_baseline_m(radius_m, ppd) * cos_lat


def clamp01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def _round_float(value: float, digits: int) -> float:
    return float(f"{value:.{digits}f}")


def lon_to_pm180(lon_deg: float) -> float:
    """Longitude in [-180, 180). 180 maps to -180. No site in this set is at 180."""
    return (lon_deg + 180.0) % 360.0 - 180.0


def wrap_deg(delta: float) -> float:
    return (delta + 180.0) % 360.0 - 180.0


def local_en_m(
    lat0_deg: float,
    lon0_deg: float,
    lat_deg: float,
    lon_deg: float,
    radius_m: float,
) -> tuple[float, float]:
    """East and north offsets in meters. East uses cos(lat0)."""
    north = radius_m * math.radians(lat_deg - lat0_deg)
    cos_lat = math.cos(math.radians(lat0_deg))
    if abs(cos_lat) < 1e-12:
        raise SiteFomV3Error("local easting is undefined at the pole")
    east = radius_m * cos_lat * math.radians(wrap_deg(lon_deg - lon0_deg))
    return east, north


def tile_id_for(lat_deg: float, lon_deg: float) -> str:
    """Tile name. Lat -30 and lon 180 belong to the southern and eastern tiles."""
    lon = lon_deg % 360.0
    if lat_deg <= -30.0:
        lat_band = "60s_30s"
    elif lat_deg <= 0.0:
        lat_band = "30s_00s"
    elif lat_deg <= 30.0:
        lat_band = "00n_30n"
    elif lat_deg <= 60.0:
        lat_band = "30n_60n"
    else:
        raise SiteFomV3Error(f"latitude {lat_deg} is outside the ±60 deg SLDEM2015 tiles")
    if 90.0 < lon <= 135.0:
        lon_band = "090_135"
    elif 135.0 < lon <= 180.0:
        lon_band = "135_180"
    elif 180.0 < lon <= 225.0:
        lon_band = "180_225"
    else:
        raise SiteFomV3Error(f"longitude {lon_deg} is outside the tiles prepared for these sites")
    return f"sldem2015_512_{lat_band}_{lon_band}_float"


def tile_label_url(tile_id: str) -> str:
    return SLDEM_TILE_DIR + tile_id + ".lbl"


def tile_image_url(tile_id: str) -> str:
    return SLDEM_TILE_DIR + tile_id + ".img"


def _expected_bands(tile_id: str) -> tuple[float, float, float, float]:
    """Return min lat, max lat, west lon, east lon implied by the file name."""
    body = tile_id.removeprefix("sldem2015_512_").removesuffix("_float")
    parts = body.split("_")
    if len(parts) != 4:
        raise SiteFomV3Error(f"unrecognized tile id {tile_id}")
    lat_band = f"{parts[0]}_{parts[1]}"
    west = float(parts[2])
    east = float(parts[3])
    bands = {
        "60s_30s": (-60.0, -30.0),
        "30s_00s": (-30.0, 0.0),
        "00n_30n": (0.0, 30.0),
        "30n_60n": (30.0, 60.0),
    }
    if lat_band not in bands:
        raise SiteFomV3Error(f"unrecognized latitude band in {tile_id}")
    south, north = bands[lat_band]
    return south, north, west, east


def screen_keeps(theta_deg: float, threshold_deg: float = SATURATION_THETA_DEG) -> bool:
    """Same rule as sim.rf_options._screen_keeps."""
    return _screen_keeps(theta_deg, threshold_deg)


def baseline_weight_values() -> ScenarioWeights:
    """DEC-003 weights. Magnetic weight is 0. Access weight is 0.20/0.60."""
    adopted = adopted_weights()
    return ScenarioWeights(
        access=adopted["starship_access_score"],
        magnetic=0.0,
        slope=adopted["mean_slope_deg"],
        roughness=adopted["roughness_m"],
        is_baseline=True,
    )


def scenario_weights(access_w: float, mag_w: float) -> ScenarioWeights:
    """Renormalize. Remaining weight splits slope:roughness as in DEC-003."""
    if access_w < 0.0 or mag_w < 0.0 or access_w + mag_w >= 1.0:
        raise SiteFomV3Error("access and magnetic weights must be non-negative and sum to less than 1")
    base = baseline_weight_values()
    # Compare against the DEC-003 floats, not against a freshly computed 1/3.
    is_base = access_w == base.access and mag_w == 0.0
    if is_base:
        return base
    remain = 1.0 - access_w - mag_w
    share = base.slope + base.roughness
    return ScenarioWeights(
        access=access_w,
        magnetic=mag_w,
        slope=remain * (base.slope / share),
        roughness=remain * (base.roughness / share),
        is_baseline=False,
    )


def sensitivity_grid() -> tuple[ScenarioWeights, ...]:
    base = baseline_weight_values()
    access_values = (0.0, 0.1, 0.2, 0.3, base.access, 0.4, 0.5)
    grid: list[ScenarioWeights] = []
    for access_w in access_values:
        for mag_w in _MAG_KNOTS:
            grid.append(scenario_weights(access_w, mag_w))
    return tuple(grid)


def component_scores(
    mean_slope_deg: float,
    frac_le_limit: float,
    roughness_m: float,
    slope_limit_deg: float = SLOPE_LIMIT_DEG,
) -> tuple[float, float, float, float]:
    """Return slope score, reported fraction, roughness score, and access.

    Access is the mean of the slope score and the roughness score (assumption).
    The fraction is returned for the tables and is not in that mean. The
    default slope limit is the 5 deg assumption used by both variants. Pass
    15 for the Le Conte planning estimate.
    """
    if slope_limit_deg <= 0.0:
        raise SiteFomV3Error("slope limit must be positive")
    if not 0.0 <= frac_le_limit <= 1.0:
        raise SiteFomV3Error("fraction of slopes under the limit must be in [0, 1]")
    if mean_slope_deg < 0.0 or roughness_m < 0.0:
        raise SiteFomV3Error("mean slope and roughness must be >= 0")
    slope_score = clamp01((slope_limit_deg - mean_slope_deg) / slope_limit_deg)
    rough_score = clamp01((ROUGHNESS_LIMIT_M - roughness_m) / ROUGHNESS_LIMIT_M)
    access = (slope_score + rough_score) / 2.0
    return slope_score, frac_le_limit, rough_score, access


def rounded_access(
    mean_slope_deg: float,
    frac_le_limit: float,
    roughness_m: float,
    slope_limit_deg: float = SLOPE_LIMIT_DEG,
) -> tuple[float, float, float, float]:
    """Round the scored components to 6 decimals, then round their mean."""
    slope_score, frac_score, rough_score, _full = component_scores(
        mean_slope_deg, frac_le_limit, roughness_m, slope_limit_deg
    )
    slope_r = _round_float(slope_score, 6)
    frac_r = _round_float(frac_score, 6)
    rough_r = _round_float(rough_score, 6)
    access_r = _round_float((slope_r + rough_r) / 2.0, 6)
    return slope_r, frac_r, rough_r, access_r


def plane_rms_m(points: Sequence[tuple[float, float, float]]) -> float:
    """RMS residual from a least-squares plane, divided by N (not N-3)."""
    count = len(points)
    if count < MIN_DISK_PIXELS:
        raise SiteFomV3Error(f"a plane fit needs at least {MIN_DISK_PIXELS} points")
    mean_e = sum(e for e, _n, _z in points) / count
    mean_n = sum(n for _e, n, _z in points) / count
    mean_z = sum(z for _e, _n, z in points) / count
    see = sen = snn = sez = snz = 0.0
    for east, north, elev in points:
        de = east - mean_e
        dn = north - mean_n
        dz = elev - mean_z
        see += de * de
        sen += de * dn
        snn += dn * dn
        sez += de * dz
        snz += dn * dz
    det = see * snn - sen * sen
    if abs(det) < 1e-6:
        raise SiteFomV3Error("in-disk pixels are collinear; the plane fit is undefined")
    tilt_e = (sez * snn - sen * snz) / det
    tilt_n = (see * snz - sen * sez) / det
    residual_sq = 0.0
    for east, north, elev in points:
        predicted = mean_z + tilt_e * (east - mean_e) + tilt_n * (north - mean_n)
        residual = elev - predicted
        residual_sq += residual * residual
    return math.sqrt(residual_sq / count)


def slope_deg_at(
    row: int,
    col: int,
    elev_m: Mapping[tuple[int, int], float],
    lat_deg: float,
    *,
    radius_m: float = BODY_RADIUS_M,
    ppd: float = PIXELS_PER_DEGREE,
) -> float:
    """Central-difference slope. North is the preceding row. Baseline is two pixels."""
    try:
        z_east = elev_m[(row, col + 1)]
        z_west = elev_m[(row, col - 1)]
        z_north = elev_m[(row - 1, col)]
        z_south = elev_m[(row + 1, col)]
    except KeyError as exc:
        raise SiteFomV3Error(f"slope stencil at row {row} col {col} is outside the window") from exc
    ns_m = ns_baseline_m(radius_m, ppd)
    ew_m = ew_baseline_m(lat_deg, radius_m, ppd)
    gx = (z_east - z_west) / ew_m
    gy = (z_north - z_south) / ns_m
    return math.degrees(math.atan(math.hypot(gx, gy)))


def pixels_in_disk(
    geo: TileGeometry,
    lat0_deg: float,
    lon0_deg: float,
    radius_m: float,
) -> list[tuple[int, int, float, float]]:
    """Pixel centers with east^2 + north^2 <= radius^2. Raises if the search clips the disk."""
    if radius_m <= 0.0:
        raise SiteFomV3Error("disk radius must be positive")
    meters_per_px = geo.radius_m * math.radians(1.0 / geo.ppd)
    cos_lat = math.cos(math.radians(lat0_deg))
    if cos_lat <= 1e-12:
        raise SiteFomV3Error("disk search is undefined at the pole")
    pad = 4
    n_pix = int(math.ceil(radius_m / meters_per_px)) + pad
    e_pix = int(math.ceil(radius_m / (meters_per_px * cos_lat))) + pad
    row_f, col_f = geo.continuous_index(lat0_deg, lon0_deg)
    row_c = int(math.floor(row_f))
    col_c = int(math.floor(col_f))
    found: list[tuple[int, int, float, float]] = []
    limit_sq = radius_m * radius_m
    for row in range(row_c - n_pix, row_c + n_pix + 1):
        for col in range(col_c - e_pix, col_c + e_pix + 1):
            lat, lon = geo.pixel_center(row, col)
            east, north = local_en_m(lat0_deg, lon0_deg, lat, lon, geo.radius_m)
            if east * east + north * north <= limit_sq:
                on_edge = (
                    row in (row_c - n_pix, row_c + n_pix)
                    or col in (col_c - e_pix, col_c + e_pix)
                )
                if on_edge:
                    raise SiteFomV3Error(
                        "disk search box is tight; widen it rather than drop a pixel"
                    )
                found.append((row, col, east, north))
    if len(found) < MIN_DISK_PIXELS:
        raise SiteFomV3Error(
            f"disk of {radius_m:.0f} m contains {len(found)} pixels; "
            f"need at least {MIN_DISK_PIXELS}"
        )
    return found


def disk_metrics(
    geo: TileGeometry,
    lat0_deg: float,
    lon0_deg: float,
    radius_m: float,
    elev_m: Mapping[tuple[int, int], float],
    slope_limit_deg: float = SLOPE_LIMIT_DEG,
) -> DiskMetrics:
    pixels = pixels_in_disk(geo, lat0_deg, lon0_deg, radius_m)
    slopes: list[float] = []
    samples: list[tuple[float, float, float]] = []
    for row, col, east, north in pixels:
        lat, _lon = geo.pixel_center(row, col)
        if (row, col) not in elev_m:
            raise SiteFomV3Error(f"elevation at row {row} col {col} was not loaded")
        slopes.append(slope_deg_at(row, col, elev_m, lat, radius_m=geo.radius_m, ppd=geo.ppd))
        samples.append((east, north, elev_m[(row, col)]))
    count = len(slopes)
    mean_slope = sum(slopes) / count
    frac5 = sum(1.0 for slope in slopes if slope <= 5.0) / count
    frac10 = sum(1.0 for slope in slopes if slope <= 10.0) / count
    frac15 = sum(1.0 for slope in slopes if slope <= LE_CONTE_SLOPE_LIMIT_DEG) / count
    frac = sum(1.0 for slope in slopes if slope <= slope_limit_deg) / count
    roughness = plane_rms_m(samples)
    slope_score, frac_score, rough_score, access = component_scores(
        mean_slope, frac, roughness, slope_limit_deg
    )
    return DiskMetrics(
        pixel_count=count,
        mean_slope_deg=mean_slope,
        roughness_m=roughness,
        frac_le_5=frac5,
        frac_le_10=frac10,
        frac_le_15=frac15,
        frac_le_limit=frac,
        slope_score=slope_score,
        frac_score=frac_score,
        rough_score=rough_score,
        access_score=access,
    )


def bearing_deg(east_m: float, north_m: float) -> float:
    """Degrees clockwise from north. The published coordinate has bearing 0."""
    if east_m == 0.0 and north_m == 0.0:
        return 0.0
    return math.degrees(math.atan2(east_m, north_m)) % 360.0


def lattice_offsets(search_radius_m: float, spacing_m: float) -> tuple[tuple[float, float], ...]:
    """Square lattice in local east, north. The origin is first.

    A center is kept when its offset is at most the search radius. Order is
    the tie break: smaller offset, then smaller bearing, then smaller east,
    then smaller north.
    """
    if spacing_m <= 0.0 or search_radius_m < 0.0:
        raise SiteFomV3Error("lattice spacing must be positive and the search radius must be >= 0")
    steps = int(math.floor(search_radius_m / spacing_m + 1e-9))
    limit_sq = search_radius_m * search_radius_m
    found: list[tuple[float, float]] = []
    for east_i in range(-steps, steps + 1):
        for north_i in range(-steps, steps + 1):
            east = east_i * spacing_m
            north = north_i * spacing_m
            if east * east + north * north <= limit_sq + 1e-6:
                found.append((east, north))
    found.sort(key=lambda en: (math.hypot(en[0], en[1]), bearing_deg(en[0], en[1]), en[0], en[1]))
    if not found or found[0] != (0.0, 0.0):
        raise SiteFomV3Error("the published coordinate is not on the patch lattice")
    return tuple(found)


def offset_latlon(
    lat0_deg: float,
    lon0_deg: float,
    east_m: float,
    north_m: float,
    radius_m: float,
) -> tuple[float, float]:
    """Inverse of local_en_m for an offset measured at lat0."""
    cos_lat = math.cos(math.radians(lat0_deg))
    if cos_lat <= 1e-12:
        raise SiteFomV3Error("patch offset is undefined at the pole")
    lat = lat0_deg + math.degrees(north_m / radius_m)
    lon = lon0_deg + math.degrees(east_m / (radius_m * cos_lat))
    return lat, lon


def patch_score_from_metrics(east_m: float, north_m: float, metrics: DiskMetrics) -> PatchScore:
    access5 = rounded_access(metrics.mean_slope_deg, metrics.frac_le_5, metrics.roughness_m, 5.0)
    access10 = rounded_access(metrics.mean_slope_deg, metrics.frac_le_10, metrics.roughness_m, 10.0)
    access15 = rounded_access(
        metrics.mean_slope_deg, metrics.frac_le_15, metrics.roughness_m, LE_CONTE_SLOPE_LIMIT_DEG
    )
    return PatchScore(
        offset_m=math.hypot(east_m, north_m),
        bearing_deg=bearing_deg(east_m, north_m),
        east_m=east_m,
        north_m=north_m,
        pixel_count=metrics.pixel_count,
        mean_slope_deg=metrics.mean_slope_deg,
        roughness_m=metrics.roughness_m,
        frac_le_5=metrics.frac_le_5,
        frac_le_10=metrics.frac_le_10,
        frac_le_15=metrics.frac_le_15,
        access_5=access5[3],
        access_10=access10[3],
        access_15=access15[3],
        slope_score_5=access5[0],
        frac_score_5=access5[1],
        rough_score_5=access5[2],
    )


def search_patches(
    geo: TileGeometry,
    lat0_deg: float,
    lon0_deg: float,
    elev_m: Mapping[tuple[int, int], float],
    *,
    disk_radius_m: float = DISK_RADIUS_M,
    search_radius_m: float = FOOTPRINT_RADIUS_M,
    spacing_m: float = FOOTPRINT_LATTICE_SPACING_M,
) -> dict[float, PatchScore]:
    """Best disk at each slope limit. The published coordinate is a candidate.

    Ties break by the lattice order in lattice_offsets. The slope limit
    changes which patch wins. The winning access does not use the fraction.
    Fractions at 5, 10, and 15 deg are stored on every returned patch.
    """
    patches: list[PatchScore] = []
    for east, north in lattice_offsets(search_radius_m, spacing_m):
        lat, lon = offset_latlon(lat0_deg, lon0_deg, east, north, geo.radius_m)
        metrics = disk_metrics(geo, lat, lon, disk_radius_m, elev_m, SLOPE_LIMIT_DEG)
        patches.append(patch_score_from_metrics(east, north, metrics))
    winners: dict[float, PatchScore] = {}
    for limit in SLOPE_LIMITS_DEG:
        winner = patches[0]
        best_access = winner.access_at(limit)
        for patch in patches[1:]:
            access = patch.access_at(limit)
            if access > best_access:
                winner = patch
                best_access = access
        winners[limit] = winner
    return winners


def window_bounds(
    pixels: Sequence[tuple[int, int, float, float]],
    *,
    lines: int,
    samples: int,
) -> tuple[int, int, int, int]:
    """Inclusive bounds covering the pixels and a one-pixel slope stencil."""
    rows = [row for row, _col, _e, _n in pixels]
    cols = [col for _row, col, _e, _n in pixels]
    row0 = min(rows) - 1
    row1 = max(rows) + 1
    col0 = min(cols) - 1
    col1 = max(cols) + 1
    if row0 < 0 or col0 < 0 or row1 >= lines or col1 >= samples:
        raise SiteFomV3Error(
            f"window rows {row0}-{row1} cols {col0}-{col1} leaves the tile"
        )
    return row0, row1, col0, col1


def magnetic_score(b_nt: float, f_max_nt: float = MAG_F_MAX_NT) -> float:
    """clamp((F_max - F) / F_max, 0, 1). Higher is a weaker field."""
    return anchor_score(b_nt, f_max_nt, 0.0)


def fom_value(
    *,
    mean_slope_deg: float,
    roughness_m: float,
    access: float,
    b_nt: float,
    weights: ScenarioWeights,
    f_max_nt: float = MAG_F_MAX_NT,
) -> float:
    slope = anchor_score(mean_slope_deg, 5.0, 0.0)
    rough = anchor_score(roughness_m, 6.0, 0.0)
    access_score = anchor_score(access, 0.0, 1.0)
    mag = magnetic_score(b_nt, f_max_nt)
    return (
        weights.slope * slope
        + weights.roughness * rough
        + weights.access * access_score
        + weights.magnetic * mag
    )


def _rank(scored: Sequence[tuple[float, str]]) -> tuple[Ranked, ...]:
    ordered = sorted(scored, key=lambda item: (-item[0], item[1]))
    return tuple(
        Ranked(rank=rank, site_id=site_id, fom=fom)
        for rank, (fom, site_id) in enumerate(ordered, start=1)
    )


def rank_records(
    records: Sequence[SiteRecord],
    weights: ScenarioWeights,
    *,
    access_attr: str,
    f_max_nt: float = MAG_F_MAX_NT,
) -> tuple[Ranked, ...]:
    scored: list[tuple[float, str]] = []
    for rec in records:
        if not rec.kept:
            continue
        if access_attr == "A":
            access = rec.terrain_access_score
        elif access_attr == "B":
            access = rec.variant_b_access()
        elif access_attr == "latitude":
            access = rec.site.starship_access_score
        elif access_attr == "centred":
            access = rec.centred.access_5
        elif access_attr == "centred10":
            access = rec.centred.access_10
        elif access_attr == "centred15":
            access = rec.centred.access_15
        elif access_attr == "A10":
            access = rec.foot10.access_10
        elif access_attr == "A15":
            access = rec.foot15.access_15
        elif access_attr == "B10":
            access = rec.variant_b_access(rec.foot10.access_10)
        elif access_attr == "B15":
            access = rec.variant_b_access(rec.foot15.access_15)
        else:
            raise SiteFomV3Error(f"unknown access kind {access_attr}")
        fom = fom_value(
            mean_slope_deg=rec.site.mean_slope_deg,
            roughness_m=rec.site.roughness_m,
            access=access,
            b_nt=rec.b_nt,
            weights=weights,
            f_max_nt=f_max_nt,
        )
        scored.append((fom, rec.site.site_id))
    if not scored:
        raise SiteFomV3Error("RF screen left no sites")
    return _rank(scored)


def spearman_ranks(left: Sequence[Ranked], right: Sequence[Ranked]) -> float:
    """Pearson correlation of assigned ranks. Ties break by site_id before this call."""
    right_rank = {item.site_id: item.rank for item in right}
    xs: list[float] = []
    ys: list[float] = []
    for item in left:
        if item.site_id not in right_rank:
            raise SiteFomV3Error(f"{item.site_id} is missing from the comparison ranking")
        xs.append(float(item.rank))
        ys.append(float(right_rank[item.site_id]))
    if len(xs) != len(right):
        raise SiteFomV3Error("rankings do not contain the same sites")
    return pearson_correlation(xs, ys)


def _patch_from_row(row: Mapping[str, str], prefix: str, *, with_scores: bool) -> PatchScore:
    def num(name: str) -> float:
        return float(row[f"{prefix}_{name}"])

    if with_scores:
        slope_score = num("slope_score")
        frac_score = num("frac_score")
        rough_score = num("rough_score")
    else:
        slope_score = float("nan")
        frac_score = float("nan")
        rough_score = float("nan")
    return PatchScore(
        offset_m=num("offset_m"),
        bearing_deg=num("bearing_deg"),
        east_m=num("east_m"),
        north_m=num("north_m"),
        pixel_count=int(row[f"{prefix}_pixel_count"]),
        mean_slope_deg=num("mean_slope_deg"),
        roughness_m=num("roughness_m"),
        frac_le_5=num("frac_le_5"),
        frac_le_10=num("frac_le_10"),
        frac_le_15=num("frac_le_15"),
        access_5=num("access_5"),
        access_10=num("access_10"),
        access_15=num("access_15"),
        slope_score_5=slope_score,
        frac_score_5=frac_score,
        rough_score_5=rough_score,
    )


def _records_from_rows(
    sites: Sequence[Site],
    access_rows: Mapping[str, Mapping[str, str]],
    mag_rows: Mapping[str, Mapping[str, str]],
    flags: Mapping[str, Mapping[str, str]],
) -> tuple[SiteRecord, ...]:
    records: list[SiteRecord] = []
    for site in sites:
        if site.site_id not in access_rows or site.site_id not in mag_rows:
            raise SiteFomV3Error(f"{site.site_id} is missing an access or magnetic row")
        access = access_rows[site.site_id]
        mag = mag_rows[site.site_id]
        theta = theta_sub_earth_deg(site.lat_deg, site.lon_deg)
        expected_tile = tile_id_for(site.lat_deg, site.lon_deg)
        if access["tile_id"] != expected_tile:
            raise SiteFomV3Error(
                f"{site.site_id} tile is {access['tile_id']}; expected {expected_tile}"
            )
        records.append(
            SiteRecord(
                site=site,
                theta_deg=theta,
                kept=screen_keeps(theta),
                centred=_patch_from_row(access, "centred", with_scores=True),
                foot5=_patch_from_row(access, "foot5", with_scores=True),
                foot10=_patch_from_row(access, "foot10", with_scores=False),
                foot15=_patch_from_row(access, "foot15", with_scores=False),
                diag5=_patch_from_row(access, "diag5", with_scores=False),
                terrain_access_score=float(access["terrain_access_score"]),
                magnetic_flag=flags[site.site_id]["magnetic_flag"],
                b_nt=float(mag["b_nt"]),
                b_nearest_nt=float(mag["b_nearest_nt"]),
                nearest_lat_deg=float(mag["nearest_lat_deg"]),
                nearest_lon_deg=float(mag["nearest_lon_deg"]),
                b_sigma_nt=float(mag["b_sigma_nt"]),
            )
        )
    return tuple(records)


def _scenario(
    records: Sequence[SiteRecord],
    weights: ScenarioWeights,
    reference: Sequence[Ranked],
    *,
    access_attr: str,
    variant: str,
    slope_limit_deg: float | None,
    is_baseline: bool,
    f_max_nt: float,
) -> ScenarioResult:
    order = rank_records(records, weights, access_attr=access_attr, f_max_nt=f_max_nt)
    return ScenarioResult(
        weights=weights,
        access_kind=variant,
        slope_limit_deg=slope_limit_deg,
        spearman_vs_baseline=spearman_ranks(order, reference),
        order=tuple(item.site_id for item in order),
        is_baseline=is_baseline,
    )


def _stability_rows_for(
    variant: str,
    ranking: Sequence[Ranked],
    latitude: Sequence[Ranked],
    rank_hits: Mapping[str, Sequence[int]],
) -> list[Stability]:
    lat_rank = {item.site_id: item for item in latitude}
    own_rank = {item.site_id: item for item in ranking}
    rows: list[Stability] = []
    for site_id, ranks in rank_hits.items():
        rows.append(
            Stability(
                variant=variant,
                site_id=site_id,
                variant_rank=own_rank[site_id].rank,
                latitude_proxy_rank=lat_rank[site_id].rank,
                delta_rank=own_rank[site_id].rank - lat_rank[site_id].rank,
                rank1_count=sum(1 for rank in ranks if rank == 1),
                top3_count=sum(1 for rank in ranks if rank <= 3),
                min_rank=min(ranks),
                max_rank=max(ranks),
                scenario_count=len(ranks),
            )
        )
    rows.sort(key=lambda item: (item.variant_rank, item.site_id))
    return rows


def build_study(records: Sequence[SiteRecord], *, f_max_nt: float = MAG_F_MAX_NT) -> Study:
    if abs(f_max_nt - MAG_F_MAX_NT) > 1e-9:
        raise SiteFomV3Error(f"magnetic anchor is {f_max_nt}; expected {MAG_F_MAX_NT}")
    base = baseline_weight_values()
    variant_a = rank_records(records, base, access_attr="A", f_max_nt=f_max_nt)
    variant_b = rank_records(records, base, access_attr="B", f_max_nt=f_max_nt)
    latitude = rank_records(records, base, access_attr="latitude", f_max_nt=f_max_nt)
    centred = rank_records(records, base, access_attr="centred", f_max_nt=f_max_nt)
    variant_a_10 = rank_records(records, base, access_attr="A10", f_max_nt=f_max_nt)
    variant_a_15 = rank_records(records, base, access_attr="A15", f_max_nt=f_max_nt)
    variant_b_10 = rank_records(records, base, access_attr="B10", f_max_nt=f_max_nt)
    variant_b_15 = rank_records(records, base, access_attr="B15", f_max_nt=f_max_nt)
    scenarios: list[ScenarioResult] = []
    hits_a: dict[str, list[int]] = {item.site_id: [] for item in variant_a}
    hits_b: dict[str, list[int]] = {item.site_id: [] for item in variant_b}
    for weights in sensitivity_grid():
        for variant, attr, reference, hits in (
            ("A", "A", variant_a, hits_a),
            ("B", "B", variant_b, hits_b),
        ):
            scenario = _scenario(
                records,
                weights,
                reference,
                access_attr=attr,
                variant=variant,
                slope_limit_deg=SLOPE_LIMIT_DEG,
                is_baseline=weights.is_baseline,
                f_max_nt=f_max_nt,
            )
            scenarios.append(scenario)
            for index, site_id in enumerate(scenario.order, start=1):
                hits[site_id].append(index)
    # Threshold, centred, and latitude rows are outside the weight-grid counts.
    for access_attr, variant, limit, reference in (
        ("A10", "A", 10.0, variant_a),
        ("A15", "A", LE_CONTE_SLOPE_LIMIT_DEG, variant_a),
        ("B10", "B", 10.0, variant_b),
        ("B15", "B", LE_CONTE_SLOPE_LIMIT_DEG, variant_b),
        ("centred", "centred", SLOPE_LIMIT_DEG, variant_a),
        ("centred10", "centred", 10.0, variant_a),
        ("centred15", "centred", LE_CONTE_SLOPE_LIMIT_DEG, variant_a),
        ("latitude", "v2", None, variant_a),
    ):
        scenarios.append(
            _scenario(
                records,
                base,
                reference,
                access_attr=access_attr,
                variant=variant,
                slope_limit_deg=limit,
                is_baseline=False,
                f_max_nt=f_max_nt,
            )
        )
    stability = _stability_rows_for("A", variant_a, latitude, hits_a)
    stability.extend(_stability_rows_for("B", variant_b, latitude, hits_b))
    kept = [rec for rec in records if rec.kept]
    pearson_lat = pearson_correlation(
        [rec.terrain_access_score for rec in kept],
        [rec.site.starship_access_score for rec in kept],
    )
    pearson_slope = pearson_correlation(
        [rec.terrain_access_score for rec in kept],
        [rec.site.mean_slope_deg for rec in kept],
    )
    pearson_sr = pearson_correlation(
        [rec.site.mean_slope_deg for rec in kept],
        [rec.site.roughness_m for rec in kept],
    )
    return Study(
        records=tuple(records),
        variant_a=variant_a,
        variant_b=variant_b,
        latitude_proxy=latitude,
        centred=centred,
        variant_a_10=variant_a_10,
        variant_a_15=variant_a_15,
        variant_b_10=variant_b_10,
        variant_b_15=variant_b_15,
        scenarios=tuple(scenarios),
        stability=tuple(stability),
        f_max_nt=f_max_nt,
        spearman_a_vs_latitude=spearman_ranks(variant_a, latitude),
        spearman_b_vs_latitude=spearman_ranks(variant_b, latitude),
        spearman_a_vs_b=spearman_ranks(variant_a, variant_b),
        spearman_a_vs_centred=spearman_ranks(variant_a, centred),
        spearman_b_vs_centred=spearman_ranks(variant_b, centred),
        spearman_a10_vs_a=spearman_ranks(variant_a_10, variant_a),
        spearman_a15_vs_a=spearman_ranks(variant_a_15, variant_a),
        spearman_b10_vs_b=spearman_ranks(variant_b_10, variant_b),
        spearman_b15_vs_b=spearman_ranks(variant_b_15, variant_b),
        pearson_access_vs_latitude=pearson_lat,
        pearson_access_vs_slope=pearson_slope,
        pearson_slope_vs_roughness=pearson_sr,
    )


def _fmt(value: float, digits: int) -> str:
    return f"{value:.{digits}f}"


def _fmt_g(value: float) -> str:
    return format(value, ".10g")


def _csv_text(columns: Sequence[str], rows: Sequence[Mapping[str, object]]) -> str:
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: row[key] for key in columns})
    return buffer.getvalue()


def _md_table(columns: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    header = "| " + " | ".join(columns) + " |"
    rule = "| " + " | ".join("---" for _ in columns) + " |"
    body = ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join([header, rule, *body])


def result_rows(study: Study) -> list[dict[str, str]]:
    by_id = {rec.site.site_id: rec for rec in study.records}
    old = {item.site_id: item for item in study.latitude_proxy}
    centred = {item.site_id: item for item in study.centred}
    variant_a = {item.site_id: item for item in study.variant_a}
    variant_b = {item.site_id: item for item in study.variant_b}
    rows: list[dict[str, str]] = []
    for site_id in sorted(by_id):
        rec = by_id[site_id]
        previous = old[site_id]
        centred_item = centred[site_id]
        item_a = variant_a[site_id]
        item_b = variant_b[site_id]
        mag = _round_float(magnetic_score(rec.b_nt, study.f_max_nt), 6)
        rows.append(
            {
                "site_id": site_id,
                "variant_a_rank": str(item_a.rank),
                "variant_a_fom": _fmt(item_a.fom, 6),
                "variant_a_delta_rank": str(item_a.rank - previous.rank),
                "variant_b_rank": str(item_b.rank),
                "variant_b_fom": _fmt(item_b.fom, 6),
                "variant_b_delta_rank": str(item_b.rank - previous.rank),
                "old_rank": str(previous.rank),
                "old_fom": _fmt(previous.fom, 6),
                "centred_rank": str(centred_item.rank),
                "centred_fom": _fmt(centred_item.fom, 6),
                "lat_deg": _fmt_g(rec.site.lat_deg),
                "lon_deg": _fmt_g(rec.site.lon_deg),
                "theta_deg": _fmt(rec.theta_deg, 6),
                "mean_slope_deg": _fmt(rec.site.mean_slope_deg, 4),
                "roughness_m": _fmt(rec.site.roughness_m, 4),
                "starship_access_score": _fmt(rec.site.starship_access_score, 4),
                "terrain_access_score": _fmt(rec.terrain_access_score, 6),
                "variant_b_access_score": _fmt(rec.variant_b_access(), 6),
                "centred_access_score": _fmt(rec.centred.access_5, 6),
                "diag5_access_score": _fmt(rec.diag5.access_5, 6),
                "foot_offset_m": _fmt(rec.foot5.offset_m, 2),
                "foot_bearing_deg": _fmt(rec.foot5.bearing_deg, 2),
                "foot_east_m": _fmt(rec.foot5.east_m, 2),
                "foot_north_m": _fmt(rec.foot5.north_m, 2),
                "diag5_offset_m": _fmt(rec.diag5.offset_m, 2),
                "diag5_bearing_deg": _fmt(rec.diag5.bearing_deg, 2),
                "diag5_east_m": _fmt(rec.diag5.east_m, 2),
                "diag5_north_m": _fmt(rec.diag5.north_m, 2),
                "centred_frac_le_5": _fmt(rec.centred.frac_le_5, 6),
                "centred_frac_le_10": _fmt(rec.centred.frac_le_10, 6),
                "centred_frac_le_15": _fmt(rec.centred.frac_le_15, 6),
                "foot_frac_le_5": _fmt(rec.foot5.frac_le_5, 6),
                "foot_frac_le_10": _fmt(rec.foot5.frac_le_10, 6),
                "foot_frac_le_15": _fmt(rec.foot5.frac_le_15, 6),
                "diag5_frac_le_5": _fmt(rec.diag5.frac_le_5, 6),
                "diag5_frac_le_10": _fmt(rec.diag5.frac_le_10, 6),
                "diag5_frac_le_15": _fmt(rec.diag5.frac_le_15, 6),
                "magnetic_flag": rec.magnetic_flag,
                "b_nt": _fmt(rec.b_nt, 4),
                "magnetic_score": _fmt(mag, 6),
            }
        )
    return rows


def sensitivity_rows(study: Study) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for scenario in study.scenarios:
        weights = scenario.weights
        order = scenario.order
        limit = "" if scenario.slope_limit_deg is None else _fmt(scenario.slope_limit_deg, 1)
        rows.append(
            {
                "variant": scenario.access_kind,
                "slope_limit_deg": limit,
                "access_weight": _fmt(weights.access, 6),
                "magnetic_weight": _fmt(weights.magnetic, 6),
                "slope_weight": _fmt(weights.slope, 6),
                "roughness_weight": _fmt(weights.roughness, 6),
                "is_baseline": "1" if scenario.is_baseline else "0",
                "spearman_vs_variant": _fmt(scenario.spearman_vs_baseline, 6),
                "rank1": order[0],
                "rank2": order[1],
                "rank3": order[2],
            }
        )
    return rows


def stability_rows(study: Study) -> list[dict[str, str]]:
    return [
        {
            "variant": item.variant,
            "site_id": item.site_id,
            "variant_rank": str(item.variant_rank),
            "latitude_proxy_rank": str(item.latitude_proxy_rank),
            "delta_rank": str(item.delta_rank),
            "rank1_count": str(item.rank1_count),
            "top3_count": str(item.top3_count),
            "min_rank": str(item.min_rank),
            "max_rank": str(item.max_rank),
            "scenario_count": str(item.scenario_count),
        }
        for item in study.stability
    ]


def _weights_sentence(weights: ScenarioWeights) -> str:
    return (
        f"mean_slope_deg={weights.slope:.4f}, roughness_m={weights.roughness:.4f}, "
        f"access={weights.access:.4f}, magnetic={weights.magnetic:.4f}"
    )


def population_spread(values: Sequence[float]) -> tuple[float, float, float, float]:
    """Return min, max, range, and population standard deviation."""
    count = len(values)
    if count == 0:
        raise SiteFomV3Error("a spread needs at least one value")
    low = min(values)
    high = max(values)
    mean = sum(values) / count
    variance = sum((value - mean) ** 2 for value in values) / count
    return low, high, high - low, math.sqrt(variance)


def _spread_clause(label: str, values: Sequence[float]) -> str:
    low, high, span, std = population_spread(values)
    return (
        f"{label} is {low:.6f} to {high:.6f}, range {span:.6f}, "
        f"population standard deviation {std:.6f} (N={len(values)}, calculated)"
    )


def _rank_change_text(reference: Sequence[Ranked], other: Sequence[Ranked]) -> str:
    ref = {item.site_id: item.rank for item in reference}
    changes: list[str] = []
    for item in other:
        delta = item.rank - ref[item.site_id]
        if delta:
            changes.append(f"{item.site_id} {delta:+d}")
    return ", ".join(changes) if changes else "none"


def _frac_clause(label: str, values: Sequence[float]) -> str:
    if values and all(abs(value - 1.0) <= 1e-9 for value in values):
        return f"{label} is 1 at every site (calculated)"
    low = min(values)
    high = max(values)
    return f"{label} is {low:.6f} to {high:.6f} (calculated)"


def _order_text(ranked: Sequence[Ranked]) -> str:
    return ", ".join(f"{item.site_id} {item.fom:.6f}" for item in ranked)


def _top_text(ranked: Sequence[Ranked], count: int = 5) -> str:
    return ", ".join(f"{item.site_id} {item.fom:.6f}" for item in list(ranked)[:count])


def _variant_rank_table(study: Study, ranking: Sequence[Ranked]) -> str:
    by_id = {rec.site.site_id: rec for rec in study.records}
    old = {item.site_id: item for item in study.latitude_proxy}
    centred = {item.site_id: item for item in study.centred}
    rows = []
    for item in ranking:
        rec = by_id[item.site_id]
        previous = old[item.site_id]
        centred_item = centred[item.site_id]
        rows.append(
            [
                item.rank,
                item.site_id,
                f"{item.fom:.6f}",
                previous.rank,
                f"{previous.fom:.6f}",
                centred_item.rank,
                f"{centred_item.fom:.6f}",
                f"{rec.foot5.offset_m:.2f}",
                f"{rec.foot5.bearing_deg:.2f}",
                f"{rec.diag5.offset_m:.2f}",
                f"{rec.diag5.bearing_deg:.2f}",
            ]
        )
    return _md_table(
        [
            "rank",
            "site_id",
            "fom",
            "old_rank",
            "old_fom",
            "centred_rank",
            "centred_fom",
            "foot_offset_m",
            "foot_bearing_deg",
            "diag5_offset_m",
            "diag5_bearing_deg",
        ],
        rows,
    )


def _weight_spearman_span(study: Study, variant: str) -> tuple[float, float, int]:
    values = [
        item.spearman_vs_baseline
        for item in study.scenarios
        if item.access_kind == variant and item.slope_limit_deg == SLOPE_LIMIT_DEG
    ]
    if not values:
        raise SiteFomV3Error(f"variant {variant} has no weight scenarios")
    return min(values), max(values), len(values)


def render_results_md(study: Study) -> str:
    weights = baseline_weight_values()
    screened = [rec.site.site_id for rec in study.records if not rec.kept]
    screened_text = "none" if not screened else ", ".join(screened)
    kept = [rec for rec in study.records if rec.kept]
    pixel_m = f"{equator_m_per_px():.4f}"
    preamble = (
        "# Site ranking v3 (DEC-012)\n"
        "\n"
        "DEC-012 is Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31. "
        "Variant A is the ranking of record and supersedes the DEC-003 ranking. "
        "Variant B is a sensitivity case. "
        "The centred disk and the 5 km diagnostic stay comparison columns. "
        "The access term measures whether the ~60 m pixels "
        f"(one pixel {pixel_m} m at the equator, calculated) inside the disk are tilted and planar. "
        "It does not certify a boulder-free landing. "
        "Higher-resolution local DEMs (LROC NAC stereo or equivalent) are the natural next product "
        "for the top-ranked sites Pauli, Mare Moscoviense, and Isaev. "
        "A site is kept when theta + 1e-6 deg >= 115 (calculated). "
        "Slope and roughness are the 7 km SLDEM2015 values in "
        "`data/candidate_sites_v1.csv` (calculated). "
        "Both variants use the same 1 km best patch. The patch is chosen by the terrain "
        "access score because the latitude proxy does not change across the lattice. "
        "The 1 km radius is the DEC-005 maximum baseline (calculated). "
        "The disk radius is 500 m (assumption) and the lattice spacing is 250 m (assumption). "
        "`centred_fom` is the 500 m disk on the published coordinate. "
        "`old_fom` is the latitude proxy with nothing else changed. "
        "The 5 km search is a diagnostic column and is not a rank. "
        f"Weights are {_weights_sentence(weights)} (calculated). "
        "The magnetic sample is reported and has weight 0. "
        f"Screened out: {screened_text}.\n"
        "\n"
        "FoM values are calculated. `variant_a_delta_rank` is variant A rank minus the "
        "latitude-proxy rank. `variant_b_delta_rank` is variant B rank minus that same rank. "
        "Variant B access = 0.5 * latitude proxy + 0.5 * terrain access of the shared patch "
        "(the 0.5 split is an assumption). "
        "`b_nt` is the bilinear total intensity at 30 km (calculated from the JAXA grid). "
        "`magnetic_score` is clamp((24.42 - b_nt) / 24.42, 0, 1) (calculated) and is not "
        "in either FoM.\n"
        "\n"
        f"Top 5, variant A (calculated): {_top_text(study.variant_a)}. "
        f"Top 5, variant B (calculated): {_top_text(study.variant_b)}.\n"
        "\n"
        f"{_spread_clause('Shared 1 km terrain access', [rec.terrain_access_score for rec in kept])}. "
        f"{_spread_clause('Variant B access input', [rec.variant_b_access() for rec in kept])}. "
        f"{_spread_clause('Centred terrain access', [rec.centred.access_5 for rec in kept])}. "
        f"{_spread_clause('5 km diagnostic terrain access', [rec.diag5.access_5 for rec in kept])}.\n"
        "\n"
        "## Variant A\n"
        "\n"
        "Terrain-only access on the shared 1 km patch. Sorted by variant A rank.\n"
        "\n"
        f"{_variant_rank_table(study, study.variant_a)}\n"
        "\n"
        "## Variant B\n"
        "\n"
        "Half the latitude proxy and half the same patch's terrain access. "
        "Sorted by variant B rank. Offsets match variant A because the patch is shared.\n"
        "\n"
        f"{_variant_rank_table(study, study.variant_b)}\n"
        "\n"
        "The column dump below is sorted by `site_id`.\n"
        "\n"
    )
    table = _md_table(
        RESULT_COLUMNS, [[row[col] for col in RESULT_COLUMNS] for row in result_rows(study)]
    )
    tail = (
        "\n\n"
        f"Spearman correlation of variant A with the latitude proxy is "
        f"{study.spearman_a_vs_latitude:.6f} (calculated). "
        f"Spearman correlation of variant B with the latitude proxy is "
        f"{study.spearman_b_vs_latitude:.6f} (calculated). "
        f"Spearman correlation of variant A with variant B is "
        f"{study.spearman_a_vs_b:.6f} (calculated). "
        f"Spearman correlation of variant A with the centred ranking is "
        f"{study.spearman_a_vs_centred:.6f} (calculated). "
        f"Spearman correlation of variant B with the centred ranking is "
        f"{study.spearman_b_vs_centred:.6f} (calculated). "
        f"Pearson correlation of the shared 1 km terrain access with the latitude proxy is "
        f"{study.pearson_access_vs_latitude:.6f} (calculated). "
        f"Pearson correlation of that access score with the 7 km mean slope is "
        f"{study.pearson_access_vs_slope:.6f} (calculated).\n"
    )
    return preamble + table + tail


def render_doc(study: Study, manifest: Mapping[str, object]) -> str:
    weights = baseline_weight_values()
    eq_m = equator_m_per_px()
    ns_m = ns_baseline_m()
    b_values = [rec.b_nt for rec in study.records if rec.kept]
    b_min = min(b_values)
    b_max = max(b_values)
    cyclotron_max = _cyclotron_hz(MAG_F_MAX_NT)
    cyclotron_site = _cyclotron_hz(b_max)
    map_scale = manifest.get("label_map_scale_km")
    map_scale_text = (
        f" The tile label MAP_SCALE used here is {map_scale} km/pix (published on the label)."
        if isinstance(map_scale, str)
        else ""
    )
    kept = [rec for rec in study.records if rec.kept]
    steep = max(kept, key=lambda rec: rec.site.mean_slope_deg)
    foot_count = len(lattice_offsets(FOOTPRINT_RADIUS_M, FOOTPRINT_LATTICE_SPACING_M))
    diag_count = len(lattice_offsets(DIAGNOSTIC_SEARCH_RADIUS_M, DIAGNOSTIC_LATTICE_SPACING_M))
    spearman_a_lo, spearman_a_hi, n_a = _weight_spearman_span(study, "A")
    spearman_b_lo, spearman_b_hi, n_b = _weight_spearman_span(study, "B")
    stability_a = [item for item in study.stability if item.variant == "A"]
    stability_b = [item for item in study.stability if item.variant == "B"]
    rank1_a = ", ".join(
        f"{item.site_id} {item.rank1_count}/{item.scenario_count}"
        for item in stability_a
        if item.rank1_count
    ) or "none"
    rank1_b = ", ".join(
        f"{item.site_id} {item.rank1_count}/{item.scenario_count}"
        for item in stability_b
        if item.rank1_count
    ) or "none"
    frac_rows = []
    for rec in sorted(kept, key=lambda item: item.site.site_id):
        frac_rows.append(
            [
                rec.site.site_id,
                f"{rec.centred.frac_le_5:.6f}",
                f"{rec.centred.frac_le_10:.6f}",
                f"{rec.centred.frac_le_15:.6f}",
                f"{rec.foot5.frac_le_5:.6f}",
                f"{rec.foot5.frac_le_10:.6f}",
                f"{rec.foot5.frac_le_15:.6f}",
                f"{rec.diag5.frac_le_5:.6f}",
                f"{rec.diag5.frac_le_10:.6f}",
                f"{rec.diag5.frac_le_15:.6f}",
            ]
        )
    moved_10 = [
        rec.site.site_id
        for rec in kept
        if abs(rec.foot10.offset_m - rec.foot5.offset_m) > 0.01
        or abs(rec.foot10.bearing_deg - rec.foot5.bearing_deg) > 0.01
    ]
    moved_15 = [
        rec.site.site_id
        for rec in kept
        if abs(rec.foot15.offset_m - rec.foot5.offset_m) > 0.01
        or abs(rec.foot15.bearing_deg - rec.foot5.bearing_deg) > 0.01
    ]
    moved_10_text = ", ".join(moved_10) if moved_10 else "none"
    moved_15_text = ", ".join(moved_15) if moved_15 else "none"
    diag_below = [
        rec.site.site_id
        for rec in sorted(kept, key=lambda item: item.site.site_id)
        if rec.diag5.access_5 + 1e-9 < rec.terrain_access_score
    ]
    if diag_below:
        if len(diag_below) == 1:
            names = diag_below[0]
        elif len(diag_below) == 2:
            names = f"{diag_below[0]} and {diag_below[1]}"
        else:
            names = ", ".join(diag_below[:-1]) + ", and " + diag_below[-1]
        diag_below_text = (
            " The 250 m lattice is not a subset of the 500 m lattice, so a "
            "diagnostic score can fall below the 1 km score. That happens for "
            + names
            + " (calculated)."
        )
    else:
        diag_below_text = (
            " The 250 m lattice is not a subset of the 500 m lattice, so a "
            "diagnostic score can fall below the 1 km score. On these sites it "
            "does not (calculated)."
        )
    foot_frac_span = max(rec.foot5.frac_le_5 for rec in kept) - min(rec.foot5.frac_le_5 for rec in kept)
    frac_note = (
        f" On the shared 1 km patch the fraction at or below 5 deg spans {foot_frac_span:.6f} "
        "(calculated). "
    )
    if foot_frac_span < 0.05:
        frac_note += "That span is under 0.05, so the fraction would not separate these patches. "
    frac_note += "It is reported and is not in the access score."
    parts = [
        "# Site ranking v3",
        "",
        "DEC-012 is Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31. "
        "Variant A is the ranking of record and supersedes the DEC-003 ranking in "
        "`results/ranking_adopted.md`. Variant B is a sensitivity case. "
        "The centred disk and the 5 km diagnostic stay published comparison columns, "
        "not ranking variants. "
        f"The access term measures whether the ~60 m pixels (one pixel {eq_m:.4f} m at the equator, "
        "calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. "
        "Higher-resolution local DEMs (LROC NAC stereo or equivalent) are the natural next product "
        "for the top-ranked sites Pauli, Mare Moscoviense, and Isaev. "
        "The model is `sim/site_fom_v3.py`. Tables are `results/site_fom_v3.md`, "
        "`results/site_fom_v3.csv`, and `results/site_fom_v3_sensitivity.csv`.",
        "",
        "## Slope and roughness",
        "",
        "The slope and roughness that enter the FoM are the 7 km values already "
        "stored in `data/candidate_sites_v1.csv`. They were calculated from "
        "SLDEM2015 global 128 px/deg windows (PDS product "
        "SLDEM2015_128_60S_60N_000_360_FLOAT, dataset LRO-L-LOLA-4-GDR-V1.0), "
        "not from placeholders. The product label, the per-site window SHA-256 "
        "values, and the Chang'e-4 check are in `data/extraction_manifest_v1.json`. "
        f"Label URL: `{SLDEM128_LABEL_URL}`. "
        "This study does not recompute those two columns. "
        f"Their Pearson correlation on the 13 kept sites is "
        f"{study.pearson_slope_vs_roughness:.6f} (calculated).",
        "",
        "Those 7 km terms stay in the FoM beside the 500 m access term. Terrain "
        "therefore enters at two scales. That two-scale count is a disclosed "
        "property of this score.",
        "",
        "## Access score",
        "",
        "Variant A drops the latitude proxy and is the ranking of record. "
        "Variant B keeps half of that proxy and is a sensitivity case. "
        "The proxy remains computable and reproduces "
        "`results/ranking_adopted.csv`. No illumination or delta-v term is included.",
        "",
        "The terrain score is calculated from SLDEM2015 tiles at 512 px/deg "
        "(dataset LRO-L-LOLA-4-GDR-V1.0, the same PDS release as the global "
        "product). Tiles are 30 deg in latitude by 45 deg in longitude. "
        "A site at latitude -30 is assigned to the southern tile, and a site at "
        "longitude 180 is assigned to the eastern tile. None of the 13 sites "
        "falls on those edges. The global mosaic is not downloaded. Each window "
        f"covers a radius of {COVER_RADIUS_M:.0f} m (calculated: the "
        f"{DIAGNOSTIC_SEARCH_RADIUS_M:.0f} m diagnostic search plus the "
        f"{DISK_RADIUS_M:.0f} m disk) and a one-pixel slope stencil. "
        "That cover is inside the existing 7 km array-site window. "
        "Byte ranges and SHA-256 values are in `data/extraction_manifest_v3.json`.",
        "",
        f"One pixel is {eq_m:.4f} m at the equator (calculated from a radius of "
        f"1737.4 km and 512 px/deg).{map_scale_text} "
        f"The slope baseline is two native pixels, {ns_m:.4f} m north-south "
        "(calculated). The east-west baseline is that length times cos(latitude) "
        "of the pixel. That baseline is shorter than the 500 m disk radius, so "
        "the slope is a gradient from neighbouring pixels. "
        f"The scored disk has radius {DISK_RADIUS_M:.0f} m (assumption). "
        "It is not a published Starship ellipse. A public Starship lunar "
        "landing-slope specification was not found, and none is invented here. "
        "A 100 m disk is smaller than this slope baseline and is not used.",
        "",
        "DEC-005 adopts P32: a 24-element 6 by 4 wired core at 17 m, plus 8 "
        "wireless halo elements on a 500 m ring (planning estimate). The maximum "
        "baseline is 1000 m (calculated). The scored search uses that 1000 m "
        "radius. Patch centers lie inside it. A 500 m disk centered on that "
        "boundary extends to 1500 m from the published coordinate (calculated). "
        f"The lattice spacing is {FOOTPRINT_LATTICE_SPACING_M:.0f} m (assumption), "
        "a square grid in local east and north. "
        f"There are {foot_count} centers (calculated), including the origin. "
        "The centred disk, on the published coordinate, is kept for comparison "
        "and is always a candidate. "
        f"A {DIAGNOSTIC_SEARCH_RADIUS_M:.0f} m search on a "
        f"{DIAGNOSTIC_LATTICE_SPACING_M:.0f} m lattice "
        f"({diag_count} centers, calculated) is reported as a diagnostic. "
        "Both the 5 km radius and that 500 m spacing are assumptions. "
        "The diagnostic does not rank either variant."
        + diag_below_text,
        "",
        "A pixel enters a disk when its center satisfies "
        "east^2 + north^2 <= radius^2 in the local frame (calculated test). "
        "The shared patch is the lattice center inside 1 km with the highest "
        "rounded terrain access. Variant A and variant B both use that patch. "
        "The latitude proxy is constant across the lattice, so maximising the "
        "blend would select the same center. Ties break by smaller offset, then "
        "smaller bearing, then smaller east, then smaller north. Bearing is "
        "degrees clockwise from north and is 0 at the published coordinate. "
        "Slope at a pixel is the central difference over the two-pixel baseline. "
        "Roughness is the RMS residual from a least-squares plane through the "
        "in-disk pixel elevations, divided by the pixel count N (calculated; "
        "the same N convention as the 7 km roughness).",
        "",
        "Two scored components, equally weighted (assumption):",
        "",
        f"- Slope score = clamp(({SLOPE_LIMIT_DEG:.0f} - mean slope) / "
        f"{SLOPE_LIMIT_DEG:.0f}, 0, 1). "
        f"The {SLOPE_LIMIT_DEG:.0f} deg limit is an assumption. It is not the "
        "DEC-003 anchor on the 7 km mean slope, and it is not a Starship "
        "specification. The sweep also scores 10 deg (assumption) and 15 deg.",
        "- Roughness score = clamp((20 - RMS) / 20, 0, 1). "
        "The 20 m limit is a planning estimate from Le Conte et al. 2023 "
        "(arXiv:2307.11616), low roughness described as under 20 m on a 200 m "
        "scale. The scored disk diameter is 1000 m (calculated from the 500 m "
        "assumption), so this is not that 200 m window. Applying the 20 m limit "
        "to the 1000 m disk is an assumption. The limit is not retuned.",
        "",
        "The fraction of the disk at or below 5 deg (assumption), 10 deg "
        "(assumption), and 15 deg is reported and is not in the access score. "
        "The 15 deg figure is the same paper's rover incline (planning estimate), "
        "not a Starship specification. "
        "Terrain access is the mean of the slope score and the roughness score "
        "after each is rounded to 6 decimals (calculated). "
        "Fixed anchors for the FoM remain 0 to 1 (planning estimate, DEC-003). "
        f"Both variants use the 1 km patch at {SLOPE_LIMIT_DEG:.0f} deg. "
        "The centred 500 m score uses the same limit and does not move the center."
        + frac_note,
        "",
        "## What the access score cannot measure",
        "",
        "SLDEM2015 at 512 px/deg does not resolve meter-scale boulders, crater "
        "rims narrower than a pixel, or a landing-leg footprint. The slope "
        f"baseline is {ns_m:.1f} m north-south at the equator (calculated). "
        "The score can measure whether the pixels inside the 500 m disk are "
        "tilted and whether those pixels depart from a plane. It cannot measure "
        "illumination, Earth-return delta-v, or a vehicle landing limit.",
        "",
        "## Magnetic column",
        "",
        "The field is sampled from JAXA/PDS product MA_GDOP_001 "
        "(dataset SLN-L-LMAG-5-MA-GRID-OPTION-V1.0). The label says the grid "
        "is the magnetic-field anomaly at 30 km altitude, with total intensity F, "
        "and that the SVM method of Tsunakawa et al. 2014 (Icarus 228, 35-53) "
        "was used. The format note `LMAG_Format_en_V01.pdf` states that X, Y, Z, "
        "and F are in nT. "
        f"URLs and SHA-256 values are in the v3 manifest. Retrieved {RETRIEVAL_DATE}.",
        "",
        "The grid is 1 deg in latitude and 1 deg in longitude (published spacing "
        "of the file: latitude -89 to 89 on integers, longitude -179.5 to 179.5 "
        "on half-integers; 64440 rows, calculated as 179 x 360). "
        f"One degree of latitude is {BODY_RADIUS_KM * math.pi / 180.0:.3f} km "
        "(calculated). The sample footprint is that cell, which is larger than "
        "the 7 km array and the 500 m disk. "
        f"On this file, F runs from {MAG_F_MIN_NT:.2f} nT at "
        f"({MAG_F_MIN_LAT:.1f} N, {MAG_F_MIN_LON:.1f} E) to {MAG_F_MAX_NT:.2f} nT at "
        f"({MAG_F_MAX_LAT:.1f} N, {MAG_F_MAX_LON:.1f} E) (calculated). "
        "Every row has standard error 999.00 and n = 999. The label says 999.00 "
        "means the error could not be estimated. Those rows are kept. "
        "`b_sigma_nt` is the nearest-cell value and is not a measured uncertainty.",
        "",
        "Site longitude is converted to [-180, 180) before sampling. "
        "`b_nt` is bilinear in F. `b_nearest_nt` is the nearest cell; a tie "
        "takes the lower latitude, then the lower longitude. "
        f"Among the 13 sites, bilinear F is {b_min:.4f} to {b_max:.4f} nT (calculated). "
        "The qualitative flags in `data/magnetic_flags_v2.csv` stay in the table. "
        "`not_identified` does not mean a weak field, and the 1 deg cell is not "
        "the footprint those flags describe.",
        "",
        "Both variants give the field weight 0. It is a reported column. "
        "The electron cyclotron frequency is "
        f"{cyclotron_max:.1f} Hz at the grid maximum {MAG_F_MAX_NT:.2f} nT and "
        f"{cyclotron_site:.1f} Hz at the strongest site sample (calculated from "
        "e / (2 pi m_e)). Both lie far below the 5-50 MHz band, so this crustal "
        "field does not move the 21 cm channel. Charging, dust levitation, and "
        "swirls are surface-operations concerns. FarView section 3.2 says a site "
        "should ideally be free of magnetic anomalies (published; "
        "`docs/site-ranking-v2.md`). That preference is not used as a screen: "
        "this map's cell is larger than the array, and no cutoff on this product "
        "is adopted. Each variant's sensitivity sweep varies the magnetic weight "
        "from 0 to 0.2. The score in that sweep is clamp((24.42 - F) / 24.42, 0, 1) "
        "(calculated). 24.42 nT is the maximum of this grid, not a hazard limit "
        "and not the 8 nT figure cited for a different map in the v2 note.",
        "",
        "This product is not the Tsunakawa et al. 2015 0.2 deg surface map and "
        "not the Ravat et al. 2020 model. Those were not used. No field value "
        "was synthesized.",
        "",
        "## Weights and screen",
        "",
        "The RF screen is unchanged: theta + 1e-6 deg >= 115. All 13 candidates "
        "pass (calculated). The RF weight is 0. "
        f"Both variants use {_weights_sentence(weights)} "
        "(calculated; the same 0.25/0.60, 0.15/0.60, and 0.20/0.60 split as "
        "DEC-003, with magnetic weight 0). The access weight multiplies terrain "
        "access in variant A and the 0.5/0.5 blend in variant B. Fixed anchors, "
        "worst to best, remain mean slope 5 deg to 0, roughness 6 m to 0, and "
        "access 0 to 1 (planning estimates, DEC-003).",
        "",
        "## Variant A and variant B",
        "",
        "Ranks use the rounded access values in `data/site_access_v3.csv` "
        "and the rounded field values in `data/magnetic_samples_v3.csv`. "
        "The two full rankings below use the DEC-003 weights and magnetic weight 0. "
        "Variant A is the ranking of record. Variant B is a sensitivity case. "
        "Each table is sorted so that ranking can be read.",
        "",
        f"Top 5, variant A (calculated): {_top_text(study.variant_a)}.",
        "",
        f"Variant A order (calculated): {_order_text(study.variant_a)}.",
        "",
        "Variant A rank minus latitude-proxy rank (calculated): "
        f"{_rank_change_text(study.latitude_proxy, study.variant_a)}.",
        "",
        _variant_rank_table(study, study.variant_a),
        "",
        f"Top 5, variant B (calculated): {_top_text(study.variant_b)}.",
        "",
        f"Variant B order (calculated): {_order_text(study.variant_b)}.",
        "",
        "Variant B rank minus latitude-proxy rank (calculated): "
        f"{_rank_change_text(study.latitude_proxy, study.variant_b)}.",
        "",
        _variant_rank_table(study, study.variant_b),
        "",
        "Foot offsets and bearings are the shared 1 km patch. Diagnostic offsets "
        "are the separate 5 km search. Both are calculated. "
        + _spread_clause(
            "Shared 1 km terrain access", [rec.terrain_access_score for rec in kept]
        )
        + ". "
        + _spread_clause(
            "Variant B access input", [rec.variant_b_access() for rec in kept]
        )
        + ". "
        + _spread_clause("Centred terrain access", [rec.centred.access_5 for rec in kept])
        + ". "
        + _spread_clause(
            "5 km diagnostic terrain access", [rec.diag5.access_5 for rec in kept]
        )
        + ". "
        + _frac_clause(
            "Centred fraction at or below 5 deg", [rec.centred.frac_le_5 for rec in kept]
        )
        + ". "
        + _frac_clause(
            "1 km-patch fraction at or below 5 deg", [rec.foot5.frac_le_5 for rec in kept]
        )
        + ". "
        + f"Centred mean slopes are {min(rec.centred.mean_slope_deg for rec in kept):.3f} to "
        f"{max(rec.centred.mean_slope_deg for rec in kept):.3f} deg (calculated). "
        + f"1 km-patch mean slopes are {min(rec.foot5.mean_slope_deg for rec in kept):.3f} to "
        f"{max(rec.foot5.mean_slope_deg for rec in kept):.3f} deg (calculated). "
        + f"{steep.site.site_id} has a 7 km mean slope of {steep.site.mean_slope_deg:.4f} deg "
        f"and a centred 500 m mean slope of {steep.centred.mean_slope_deg:.3f} deg (calculated). "
        "The landing-disk score does not reproduce the 7 km slope.",
        "",
        "Fraction of each disk at or below 5, 10, and 15 deg (calculated). "
        "The 5 deg and 10 deg thresholds are assumptions. "
        "The 15 deg threshold is the Le Conte planning estimate. "
        "These fractions are not in the access score. Rows are sorted by site_id.",
        "",
        _md_table(
            [
                "site_id",
                "centred_le_5",
                "centred_le_10",
                "centred_le_15",
                "foot_le_5",
                "foot_le_10",
                "foot_le_15",
                "diag5_le_5",
                "diag5_le_10",
                "diag5_le_15",
            ],
            frac_rows,
        ),
        "",
        "The full column set is in `results/site_fom_v3.md`.",
        "",
        f"Spearman correlation of variant A with the latitude proxy is "
        f"{study.spearman_a_vs_latitude:.6f} (calculated). "
        f"Spearman correlation of variant B with the latitude proxy is "
        f"{study.spearman_b_vs_latitude:.6f} (calculated). "
        f"Spearman correlation of variant A with variant B is "
        f"{study.spearman_a_vs_b:.6f} (calculated). "
        f"Spearman correlation of variant A with the centred ranking is "
        f"{study.spearman_a_vs_centred:.6f} (calculated). "
        f"Spearman correlation of variant B with the centred ranking is "
        f"{study.spearman_b_vs_centred:.6f} (calculated). "
        f"Pearson correlation of the shared 1 km terrain access with the latitude proxy is "
        f"{study.pearson_access_vs_latitude:.6f} (calculated). "
        f"Pearson correlation of that access score with the 7 km mean slope is "
        f"{study.pearson_access_vs_slope:.6f} (calculated).",
        "",
        "Latitude-only, with nothing else changed, is DEC-003. "
        f"Order (calculated): {_order_text(study.latitude_proxy)}. "
        "The gap from that order to variant B is the terrain contribution while "
        "latitude stays in the score. The gap from variant B to variant A is the "
        "removal of latitude. "
        "Calling the ranker with `starship_access_score` and magnetic weight 0 "
        "reproduces `results/ranking_adopted.csv` to the printed 6 decimals.",
        "",
        "## Slope-limit sweep",
        "",
        "The sweep re-scores the slope term at 5, 10, and 15 deg and re-finds the "
        "1 km patch at each limit. Roughness stays at 20 m. The fraction stays "
        "out of the score. Latitude does not depend on the patch, so variant B "
        "uses the same moved patch as variant A. The centred disk is re-scored "
        "without moving. "
        "Rank changes of variant A from 5 deg to 10 deg (10 deg rank minus 5 deg "
        f"rank, calculated): {_rank_change_text(study.variant_a, study.variant_a_10)}. "
        "The same comparison at 15 deg (calculated): "
        f"{_rank_change_text(study.variant_a, study.variant_a_15)}. "
        "Rank changes of variant B from 5 deg to 10 deg (calculated): "
        f"{_rank_change_text(study.variant_b, study.variant_b_10)}. "
        "The same comparison at 15 deg (calculated): "
        f"{_rank_change_text(study.variant_b, study.variant_b_15)}. "
        f"Spearman correlation of the 10 deg ranking with the 5 deg ranking is "
        f"{study.spearman_a10_vs_a:.6f} for variant A and "
        f"{study.spearman_b10_vs_b:.6f} for variant B (calculated). "
        f"At 15 deg it is {study.spearman_a15_vs_a:.6f} for variant A and "
        f"{study.spearman_b15_vs_b:.6f} for variant B (calculated). "
        f"Sites whose 10 deg patch is not the 5 deg patch: {moved_10_text}. "
        f"Sites whose 15 deg patch is not the 5 deg patch: {moved_15_text}.",
        "",
        "## Sensitivity",
        "",
        "Each variant has its own weight sweep on the shared 5 deg patch. "
        "The access weight is set to 0, 0.1, 0.2, 0.3, the DEC-003 access weight, "
        "0.4, and 0.5, and the magnetic weight to 0, 0.05, 0.1, 0.15, and 0.2 "
        "(planning-estimate knots). The remaining weight is split between slope "
        "and roughness in the DEC-003 ratio. "
        f"Variant A has {n_a} weight scenarios and variant B has {n_b} "
        "(calculated). Rank counts use only those rows, separately. "
        "The threshold, centred, and latitude rows are extra and are not in the "
        "rank counts. Centred rows and the v2 row report Spearman correlation "
        "with variant A because centred uses the terrain-only formula. "
        f"Spearman correlation of variant B with the latitude proxy, "
        f"{study.spearman_b_vs_latitude:.6f}, is the matching figure for variant B "
        "(calculated). "
        f"Spearman correlation of the variant A weight scenarios with variant A "
        f"ranges from {spearman_a_lo:.6f} to {spearman_a_hi:.6f} (calculated). "
        f"For variant B the range is {spearman_b_lo:.6f} to {spearman_b_hi:.6f} "
        "(calculated). "
        "Spearman correlation is the Pearson correlation of the assigned ranks "
        "(calculated). Ties in the FoM break by site_id.",
        "",
        f"Sites that hold rank 1 in at least one variant A weight scenario: {rank1_a}.",
        "",
        f"Sites that hold rank 1 in at least one variant B weight scenario: {rank1_b}.",
        "",
        "### Variant A weight stability",
        "",
        _md_table(
            STABILITY_COLUMNS,
            [
                [row[col] for col in STABILITY_COLUMNS]
                for row in stability_rows(study)
                if row["variant"] == "A"
            ],
        ),
        "",
        "### Variant B weight stability",
        "",
        _md_table(
            STABILITY_COLUMNS,
            [
                [row[col] for col in STABILITY_COLUMNS]
                for row in stability_rows(study)
                if row["variant"] == "B"
            ],
        ),
        "",
        "The scenario table is `results/site_fom_v3_sensitivity.csv`. "
        "`is_baseline` marks the DEC-003 access weight and magnetic weight 0 "
        "at slope limit 5 deg. Each variant has one such row. "
        "That row has Spearman correlation 1 with its own variant (calculated). "
        "The variant A baseline is the ranking of record. "
        "The variant B baseline is the sensitivity case.",
        "",
        "## Sources",
        "",
        "- SLDEM2015 tiles and the global 128 px/deg product, PDS dataset "
        "LRO-L-LOLA-4-GDR-V1.0, NASA/PDS Geosciences Node. "
        f"Tile directory `{SLDEM_TILE_DIR}`.",
        "- SELENE LMAG grid option MA_GDOP_001, JAXA/PDS dataset "
        "SLN-L-LMAG-5-MA-GRID-OPTION-V1.0. "
        f"Data `{MAG_DAT_URL}`. Label `{MAG_LBL_URL}`. "
        f"Unit note `{MAG_PDF_URL}`.",
        "- Le Conte et al. 2023, arXiv:2307.11616, for the 15 deg rover sentence "
        "and the under-20 m roughness sentence. Those two figures are planning "
        "estimates here and are not a Starship specification. The 5 deg and "
        "10 deg slope limits are assumptions and are not taken from that paper. "
        "The 20 m limit is applied to a 1000 m disk; that scale mismatch is an assumption.",
        "- DEC-005, for the P32 halo on a 500 m ring (planning estimate) and the "
        "1000 m maximum baseline (calculated).",
        "- Tsunakawa et al. 2014, Icarus 228, 35-53, as cited on the JAXA label "
        "for the SVM method. The DOI was not re-fetched for this note.",
        "- Qualitative flags and the FarView section 3.2 wording: "
        "`docs/site-ranking-v2.md` and `data/magnetic_flags_v2.csv`.",
        "",
        "## Regeneration",
        "",
        "From the repository root, with the derived tables present:",
        "",
        "```bash",
        "python3 -m sim.site_fom_v3",
        "```",
        "",
        "To rebuild the derived tables from `data/raw/` (range requests when a "
        "window is missing):",
        "",
        "```bash",
        "python3 -m sim.site_fom_v3 --rebuild",
        "```",
        "",
        "The default command does not use the network. Outputs have no timestamps.",
        "",
    ]
    return "\n".join(parts)



def _cyclotron_hz(b_nt: float) -> float:
    """Electron cyclotron frequency. e and m_e are the SI defined values."""
    tesla = b_nt * 1e-9
    return 1.602176634e-19 * tesla / (2.0 * math.pi * 9.1093837015e-31)


def _sha256(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise SiteFomV3Error(f"missing {path.name}; run python3 -m sim.site_fom_v3 --rebuild")
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise SiteFomV3Error(f"{path.name} has no header")
        return [
            {(key or "").strip(): (value.strip() if isinstance(value, str) else "") for key, value in row.items()}
            for row in reader
            if any((value or "").strip() for value in row.values())
        ]


def _load_manifest(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise SiteFomV3Error(f"missing {path.name}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SiteFomV3Error(f"{path.name} is not valid JSON") from exc
    if not isinstance(raw, dict):
        raise SiteFomV3Error(f"{path.name} must be an object")
    return raw


def _decode_le_f32(blob: bytes) -> array.array:
    if len(blob) % 4 != 0:
        raise SiteFomV3Error("elevation window byte count is not a multiple of 4")
    values = array.array("f")
    values.frombytes(blob)
    if sys.byteorder != "little":
        values.byteswap()
    return values


def _require_https(url: str) -> urllib.parse.SplitResult:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in _ALLOWED_HOSTS:
        raise SiteFomV3Error(f"refusing URL outside the public PDS/JAXA hosts: {url}")
    return parsed


# A redirect body is discarded. Cap that read so a redirect cannot stream an
# unbounded payload before the next request.
REDIRECT_BODY_CAP = 65_536


class _CappedRedirectBody:
    """Expose a redirect body whose unbounded read stops at the cap."""

    def __init__(self, raw: object, limit: int) -> None:
        self._raw = raw
        self._limit = limit

    def read(self, amt: int | None = -1) -> bytes:
        if amt is None or amt < 0:
            request = self._limit + 1
        else:
            request = amt
        reader = getattr(self._raw, "read")
        blob = reader(request)
        if isinstance(blob, bytearray):
            blob = bytes(blob)
        if not isinstance(blob, bytes):
            raise SiteFomV3Error("redirect body is not bytes")
        if len(blob) > self._limit:
            raise SiteFomV3Error(f"redirect body exceeds {self._limit} bytes")
        return blob

    def close(self) -> None:
        raw = self._raw
        self._raw = None
        if raw is None:
            return
        close = getattr(raw, "close", None)
        if close is not None:
            close()

    def __getattr__(self, name: str) -> object:
        if self._raw is None:
            raise SiteFomV3Error("redirect body is closed")
        return getattr(self._raw, name)


class _AllowlistedRedirect(urllib.request.HTTPRedirectHandler):
    """Apply the HTTPS host allowlist to every redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        absolute = urllib.parse.urljoin(req.full_url, newurl)
        _require_https(absolute)
        return super().redirect_request(req, fp, code, msg, headers, absolute)

    def http_error_302(self, req, fp, code, msg, headers):
        capped = _CappedRedirectBody(fp, REDIRECT_BODY_CAP)
        try:
            return super().http_error_302(req, capped, code, msg, headers)
        finally:
            capped.close()

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


# Largest full object is MA_GDOP_001.dat at 6,186,240 bytes. The format PDF
# is 387,347 bytes and the tile labels are smaller. A full-tile image is never
# a full download; range reads are capped at the requested length instead.
MAX_FULL_DOWNLOAD_BYTES = 8_000_000


def _read_capped(response: object, limit: int) -> bytes:
    """Read at most ``limit`` bytes. One extra byte detects an overlong body."""
    if limit < 0:
        raise SiteFomV3Error("negative response limit")
    reader = getattr(response, "read")
    blob = reader(limit + 1)
    if isinstance(blob, bytearray):
        blob = bytes(blob)
    if not isinstance(blob, bytes):
        raise SiteFomV3Error("response body is not bytes")
    if len(blob) > limit:
        raise SiteFomV3Error(f"response exceeds {limit} bytes")
    return blob


def fetch_full(url: str) -> bytes:
    _require_https(url)
    request = urllib.request.Request(url, headers={"User-Agent": "lunar-21cm-array/site_fom_v3"})
    opener = urllib.request.build_opener(_AllowlistedRedirect)
    try:
        with opener.open(request, timeout=120) as response:
            status = getattr(response, "status", 200)
            body = _read_capped(response, MAX_FULL_DOWNLOAD_BYTES)
    except SiteFomV3Error:
        raise
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SiteFomV3Error(f"download failed for {url}: {exc}") from exc
    if status != 200:
        raise SiteFomV3Error(f"{url} returned HTTP {status}")
    if not body:
        raise SiteFomV3Error(f"{url} returned an empty body")
    return body


def _accept_range_body(
    body: bytes,
    status: int,
    content_range: str | None,
    start: int,
    end: int,
    expected_total: int,
    path: str,
) -> bytes:
    header = f"bytes={start}-{end}"
    if status != 206:
        raise SiteFomV3Error(f"range {header} for {path} returned HTTP {status}; expected 206")
    expected_header = f"bytes {start}-{end}/{expected_total}"
    if content_range is None or content_range.strip() != expected_header:
        raise SiteFomV3Error(
            f"Content-Range is {content_range!r}; expected {expected_header}"
        )
    expected_len = end - start + 1
    if len(body) != expected_len:
        raise SiteFomV3Error(f"range {header} returned {len(body)} bytes; expected {expected_len}")
    return body


def _read_range_response(response: object, start: int, end: int) -> tuple[int, str | None, bytes]:
    """Status first, then at most the requested length plus one byte."""
    status = int(getattr(response, "status"))
    getheader = getattr(response, "getheader")
    content_range = getheader("Content-Range")
    expected_len = end - start + 1
    body = _read_capped(response, expected_len)
    return status, content_range, body


def fetch_byte_range(url: str, start: int, end: int, expected_total: int) -> bytes:
    parsed = _require_https(url)
    if start < 0 or end < start:
        raise SiteFomV3Error(f"invalid byte range {start}-{end}")
    header = f"bytes={start}-{end}"
    last_error: Exception | None = None
    for _attempt in range(3):
        conn = http.client.HTTPSConnection(parsed.hostname, timeout=120)
        try:
            conn.request(
                "GET",
                parsed.path,
                headers={
                    "User-Agent": "lunar-21cm-array/site_fom_v3",
                    "Range": header,
                    "Connection": "close",
                },
            )
            response = conn.getresponse()
            status, content_range, body = _read_range_response(response, start, end)
        except SiteFomV3Error:
            raise
        except (http.client.HTTPException, TimeoutError, OSError) as exc:
            last_error = exc
            continue
        finally:
            conn.close()
        return _accept_range_body(body, status, content_range, start, end, expected_total, parsed.path)
    raise SiteFomV3Error(f"range request failed for {header}: {last_error}")


def fetch_byte_ranges(
    url: str,
    ranges: Sequence[tuple[int, int]],
    expected_total: int,
) -> list[bytes]:
    """Fetch many ranges. One connection serves a chunk. Each response must be HTTP 206."""
    parsed = _require_https(url)
    bodies: list[bytes] = []
    chunk = 40
    for offset in range(0, len(ranges), chunk):
        bodies.extend(_fetch_range_chunk(url, parsed, ranges[offset : offset + chunk], expected_total))
    return bodies


def _fetch_range_chunk(
    url: str,
    parsed: urllib.parse.SplitResult,
    ranges: Sequence[tuple[int, int]],
    expected_total: int,
) -> list[bytes]:
    last_error: Exception | None = None
    for _attempt in range(3):
        conn = http.client.HTTPSConnection(parsed.hostname, timeout=120)
        try:
            bodies: list[bytes] = []
            for start, end in ranges:
                if start < 0 or end < start:
                    raise SiteFomV3Error(f"invalid byte range {start}-{end}")
                conn.request(
                    "GET",
                    parsed.path,
                    headers={
                        "User-Agent": "lunar-21cm-array/site_fom_v3",
                        "Range": f"bytes={start}-{end}",
                        "Connection": "keep-alive",
                    },
                )
                response = conn.getresponse()
                status, content_range, body = _read_range_response(response, start, end)
                bodies.append(
                    _accept_range_body(
                        body,
                        status,
                        content_range,
                        start,
                        end,
                        expected_total,
                        parsed.path,
                    )
                )
            return bodies
        except (SiteFomV3Error, http.client.HTTPException, TimeoutError, OSError) as exc:
            last_error = exc
        finally:
            conn.close()
    if isinstance(last_error, SiteFomV3Error):
        raise last_error
    return [fetch_byte_range(url, start, end, expected_total) for start, end in ranges]


def _label_value(table: Mapping[str, str], key: str) -> str:
    if key not in table:
        raise SiteFomV3Error(f"PDS label is missing {key}")
    return table[key]


def parse_tile_label(text: str, tile_id: str) -> TileGeometry:
    top, objects = _objects_by_name(parse_pds3_pairs(text))
    image = objects.get("IMAGE")
    container = objects.get("UNCOMPRESSED_FILE")
    projection = objects.get("IMAGE_MAP_PROJECTION")
    if image is None or container is None or projection is None:
        raise SiteFomV3Error(f"{tile_id} label is missing IMAGE, UNCOMPRESSED_FILE, or projection")
    product_id = _label_value(top, "PRODUCT_ID")
    expected_id = tile_id.upper()
    if product_id != expected_id:
        raise SiteFomV3Error(f"{tile_id} PRODUCT_ID is {product_id!r}; expected {expected_id!r}")
    if _label_value(top, "DATA_SET_ID") != SLDEM_DATASET_ID:
        raise SiteFomV3Error(f"{tile_id} DATA_SET_ID is not {SLDEM_DATASET_ID}")
    if _label_value(top, "PRODUCT_VERSION_ID") != SLDEM_VERSION:
        raise SiteFomV3Error(f"{tile_id} PRODUCT_VERSION_ID is not {SLDEM_VERSION}")
    lines = _as_int(_label_value(image, "LINES"), key="LINES")
    samples = _as_int(_label_value(image, "LINE_SAMPLES"), key="LINE_SAMPLES")
    sample_type = _label_value(image, "SAMPLE_TYPE")
    sample_bits = _as_int(_label_value(image, "SAMPLE_BITS"), key="SAMPLE_BITS")
    record_bytes = _as_int(_label_value(container, "RECORD_BYTES"), key="RECORD_BYTES")
    file_records = _as_int(_label_value(container, "FILE_RECORDS"), key="FILE_RECORDS")
    if (lines, samples, sample_type, sample_bits, record_bytes, file_records) != (
        TILE_LINES,
        TILE_SAMPLES,
        "PC_REAL",
        32,
        TILE_RECORD_BYTES,
        TILE_LINES,
    ):
        raise SiteFomV3Error(f"{tile_id} image shape does not match the 512 px/deg tile")
    if lines * record_bytes != TILE_IMAGE_BYTES:
        raise SiteFomV3Error(f"{tile_id} byte count is not {TILE_IMAGE_BYTES}")
    ppd = _as_float(_label_value(projection, "MAP_RESOLUTION"), key="MAP_RESOLUTION")
    radius_km = _as_float(_label_value(projection, "A_AXIS_RADIUS"), key="A_AXIS_RADIUS")
    map_scale = _as_float(_label_value(projection, "MAP_SCALE"), key="MAP_SCALE")
    center_lat = _as_float(_label_value(projection, "CENTER_LATITUDE"), key="CENTER_LATITUDE")
    center_lon = _as_float(_label_value(projection, "CENTER_LONGITUDE"), key="CENTER_LONGITUDE")
    line_offset = _as_float(_label_value(projection, "LINE_PROJECTION_OFFSET"), key="LINE_PROJECTION_OFFSET")
    sample_offset = _as_float(
        _label_value(projection, "SAMPLE_PROJECTION_OFFSET"),
        key="SAMPLE_PROJECTION_OFFSET",
    )
    min_lat = _as_float(_label_value(projection, "MINIMUM_LATITUDE"), key="MINIMUM_LATITUDE")
    max_lat = _as_float(_label_value(projection, "MAXIMUM_LATITUDE"), key="MAXIMUM_LATITUDE")
    west = _as_float(_label_value(projection, "WESTERNMOST_LONGITUDE"), key="WESTERNMOST_LONGITUDE")
    east = _as_float(_label_value(projection, "EASTERNMOST_LONGITUDE"), key="EASTERNMOST_LONGITUDE")
    minimum_km = _as_float(_label_value(image, "MINIMUM"), key="MINIMUM")
    maximum_km = _as_float(_label_value(image, "MAXIMUM"), key="MAXIMUM")
    if _label_value(image, "UNIT") != "KILOMETER":
        raise SiteFomV3Error(f"{tile_id} elevation unit is not KILOMETER")
    if not math.isclose(ppd, PIXELS_PER_DEGREE, rel_tol=0.0, abs_tol=1e-9):
        raise SiteFomV3Error(f"{tile_id} MAP_RESOLUTION is {ppd}")
    if not math.isclose(radius_km, BODY_RADIUS_KM, rel_tol=0.0, abs_tol=1e-6):
        raise SiteFomV3Error(f"{tile_id} A_AXIS_RADIUS is {radius_km}")
    if not math.isclose(center_lat, 0.0, abs_tol=1e-9) or not math.isclose(center_lon, 180.0, abs_tol=1e-9):
        raise SiteFomV3Error(f"{tile_id} projection center is not (0, 180)")
    expected_line = max_lat * PIXELS_PER_DEGREE - 0.5
    expected_sample = (180.0 - west) * PIXELS_PER_DEGREE - 0.5
    if not math.isclose(line_offset, expected_line, rel_tol=0.0, abs_tol=1e-6):
        raise SiteFomV3Error(f"{tile_id} LINE_PROJECTION_OFFSET is {line_offset}; expected {expected_line}")
    if not math.isclose(sample_offset, expected_sample, rel_tol=0.0, abs_tol=1e-6):
        raise SiteFomV3Error(
            f"{tile_id} SAMPLE_PROJECTION_OFFSET is {sample_offset}; expected {expected_sample}"
        )
    south, north, file_west, file_east = _expected_bands(tile_id)
    for name, got, expect in (
        ("MINIMUM_LATITUDE", min_lat, south),
        ("MAXIMUM_LATITUDE", max_lat, north),
        ("WESTERNMOST_LONGITUDE", west, file_west),
        ("EASTERNMOST_LONGITUDE", east, file_east),
    ):
        if not math.isclose(got, expect, rel_tol=0.0, abs_tol=1e-6):
            raise SiteFomV3Error(f"{tile_id} {name} is {got}; expected {expect}")
    geometric = radius_km * math.pi / (180.0 * PIXELS_PER_DEGREE)
    if abs(map_scale - geometric) > 1e-6:
        raise SiteFomV3Error(f"{tile_id} MAP_SCALE {map_scale} disagrees with the radius and resolution")
    if not minimum_km < maximum_km:
        raise SiteFomV3Error(f"{tile_id} MINIMUM must be below MAXIMUM")
    return TileGeometry(
        tile_id=tile_id,
        ppd=ppd,
        radius_m=radius_km * 1000.0,
        center_lat_deg=center_lat,
        center_lon_deg=center_lon,
        line_offset=line_offset,
        sample_offset=sample_offset,
        lines=lines,
        samples=samples,
        minimum_km=minimum_km,
        maximum_km=maximum_km,
        map_scale_km=map_scale,
        minimum_lat_deg=min_lat,
        maximum_lat_deg=max_lat,
        westernmost_deg=west,
        easternmost_deg=east,
    )


def _require_real_cache_dir(cache: Path) -> None:
    """Reject a symlinked data directory or cache directory, including dangling links."""
    data_dir = cache.parent
    if data_dir.is_symlink():
        raise SiteFomV3Error(f"refusing symlinked data directory: {data_dir}")
    if cache.is_symlink():
        raise SiteFomV3Error(f"refusing symlinked cache directory: {cache}")
    if data_dir.exists() and not data_dir.is_dir():
        raise SiteFomV3Error(f"data path is not a directory: {data_dir}")
    if cache.exists() and not cache.is_dir():
        raise SiteFomV3Error(f"cache path is not a directory: {cache}")


def _read_regular_cache(path: Path) -> bytes | None:
    """Return a real cache file. A symlink, including a dangling one, is refused."""
    if path.is_symlink():
        raise SiteFomV3Error(f"refusing symlinked cache file: {path.name}")
    if not path.exists():
        return None
    if not path.is_file():
        raise SiteFomV3Error(f"cache path is not a file: {path.name}")
    return path.read_bytes()


def _atomic_write_bytes(path: Path, blob: bytes) -> None:
    """Write an exclusive temp file in the same directory and rename it into place."""
    if path.is_symlink():
        raise SiteFomV3Error(f"refusing symlinked cache file: {path.name}")
    directory = path.parent
    if directory.is_symlink() or not directory.is_dir():
        raise SiteFomV3Error(f"refusing cache write outside a real directory: {directory}")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=directory)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(blob)
            handle.flush()
            os.fsync(handle.fileno())
        if path.is_symlink():
            raise SiteFomV3Error(f"refusing symlinked cache file: {path.name}")
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.is_symlink() or tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _mkdir_real_cache(cache: Path) -> None:
    _require_real_cache_dir(cache)
    if not cache.exists():
        cache.mkdir(parents=True, exist_ok=True)
    if cache.is_symlink() or not cache.is_dir():
        raise SiteFomV3Error(f"refusing symlinked cache directory: {cache}")


def _commit_cache_files(cache: Path, pending: Mapping[Path, bytes]) -> None:
    if not pending:
        return
    _mkdir_real_cache(cache)
    for path, blob in pending.items():
        if path.parent != cache:
            raise SiteFomV3Error(f"refusing cache write outside data/raw: {path.name}")
        _atomic_write_bytes(path, blob)


def _cached_or_download(path: Path, url: str, stderr: TextIO, label: str) -> tuple[bytes, bool]:
    """Return bytes and whether they still need a cache write. Nothing is written here."""
    existing = _read_regular_cache(path)
    if existing is not None:
        return existing, False
    print(f"fetch {label}", file=stderr)
    return fetch_full(url), True


@dataclass(frozen=True)
class _SldemPins:
    labels: dict[str, str]
    windows: dict[str, str]
    change4: str | None


def _sldem_pins(manifest: dict[str, object] | None) -> _SldemPins:
    labels: dict[str, str] = {}
    windows: dict[str, str] = {}
    change4: str | None = None
    if manifest is None:
        return _SldemPins(labels, windows, change4)
    tiles = manifest.get("tiles")
    if isinstance(tiles, list):
        for entry in tiles:
            if isinstance(entry, dict) and entry.get("tile_id") and entry.get("label_sha256"):
                labels[str(entry["tile_id"])] = str(entry["label_sha256"])
    sites = manifest.get("sites")
    if isinstance(sites, list):
        for entry in sites:
            if isinstance(entry, dict) and entry.get("site_id") and entry.get("sha256"):
                windows[str(entry["site_id"])] = str(entry["sha256"])
    block = manifest.get("change4")
    if isinstance(block, dict) and block.get("sha256"):
        change4 = str(block["sha256"])
    return _SldemPins(labels, windows, change4)


def _require_manifest_hash(
    kind: str,
    got: str,
    recorded: str | None,
    *,
    accept_new_data: bool,
) -> None:
    if recorded == got:
        return
    if accept_new_data:
        return
    if recorded is None:
        raise SiteFomV3Error(
            f"{kind} has no SHA-256 in the extraction manifest; "
            "pass --accept-new-data to record it"
        )
    raise SiteFomV3Error(
        f"{kind} SHA-256 is {got}; extraction manifest has {recorded}. "
        "Pass --accept-new-data to record the new hash"
    )


def _require_change4_label(tile_id: str, digest: str) -> None:
    if tile_id == CHANGE4_TILE_ID and digest != CHANGE4_LABEL_SHA256:
        raise SiteFomV3Error(f"{tile_id} label SHA-256 is {digest}; expected the checked label")


def _load_cached_label(cache: Path, tile_id: str, stderr: TextIO) -> tuple[str, str]:
    path = cache / f"{tile_id}.lbl"
    blob, _needs_write = _cached_or_download(path, tile_label_url(tile_id), stderr, f"label {tile_id}")
    # Hash the raw bytes. A decode round-trip would hide a CRLF label.
    digest = _sha256(blob)
    _require_change4_label(tile_id, digest)
    text = blob.decode("utf-8", errors="replace")
    return text, digest


def _row_byte_range(row: int, col0: int, col1: int) -> tuple[int, int]:
    start = row * TILE_RECORD_BYTES + col0 * 4
    end = row * TILE_RECORD_BYTES + (col1 + 1) * 4 - 1
    return start, end


def _window_cache_path(cache: Path, tile_id: str, row0: int, row1: int, col0: int, col1: int) -> Path:
    return cache / f"{tile_id}_r{row0}_{row1}_c{col0}_{col1}.bin"


def _window_bytes(
    cache: Path,
    tile_id: str,
    row0: int,
    row1: int,
    col0: int,
    col1: int,
    *,
    stderr: TextIO,
) -> tuple[bytes, list[dict[str, int]], bool]:
    """Return the raw window, its byte ranges, and whether a cache write is still required."""
    n_cols = col1 - col0 + 1
    cache_path = _window_cache_path(cache, tile_id, row0, row1, col0, col1)
    expected_bytes = (row1 - row0 + 1) * n_cols * 4
    spans = [_row_byte_range(row, col0, col1) for row in range(row0, row1 + 1)]
    ranges = [
        {"row": row, "start": start, "end": end}
        for row, (start, end) in zip(range(row0, row1 + 1), spans)
    ]
    cached = _read_regular_cache(cache_path)
    if cached is not None and len(cached) == expected_bytes:
        return cached, ranges, False
    print(f"fetch window {tile_id} rows {row0}-{row1} cols {col0}-{col1}", file=stderr)
    pieces = fetch_byte_ranges(tile_image_url(tile_id), spans, TILE_IMAGE_BYTES)
    blob = b"".join(pieces)
    if len(blob) != expected_bytes:
        raise SiteFomV3Error(
            f"window {cache_path.name} has {len(blob)} bytes; expected {expected_bytes}"
        )
    return blob, ranges, True


def _elevations_from_window(
    blob: bytes,
    row0: int,
    row1: int,
    col0: int,
    col1: int,
    cache_name: str,
) -> dict[tuple[int, int], float]:
    n_cols = col1 - col0 + 1
    expected_bytes = (row1 - row0 + 1) * n_cols * 4
    if len(blob) != expected_bytes:
        raise SiteFomV3Error(f"window {cache_name} has {len(blob)} bytes; expected {expected_bytes}")
    values = _decode_le_f32(blob)
    elev: dict[tuple[int, int], float] = {}
    index = 0
    for row in range(row0, row1 + 1):
        for col in range(col0, col1 + 1):
            sample_km = float(values[index])
            index += 1
            elev[(row, col)] = sample_km * 1000.0
    return elev


def load_window(
    cache: Path,
    tile_id: str,
    row0: int,
    row1: int,
    col0: int,
    col1: int,
    *,
    stderr: TextIO,
) -> tuple[dict[tuple[int, int], float], bytes, list[dict[str, int]]]:
    """Return elevations in meters, the raw window, and inclusive byte ranges.

    This does not write the cache. The caller stores the bytes only after the hash gate.
    """
    blob, ranges, _needs_write = _window_bytes(
        cache, tile_id, row0, row1, col0, col1, stderr=stderr
    )
    cache_name = _window_cache_path(cache, tile_id, row0, row1, col0, col1).name
    return _elevations_from_window(blob, row0, row1, col0, col1, cache_name), blob, ranges


def _change4_bounds(geo: TileGeometry) -> tuple[int, int, int, int]:
    row_f, col_f = geo.continuous_index(CHANGE4_LAT_DEG, CHANGE4_LON_DEG)
    row0 = math.floor(row_f) - 1
    col0 = math.floor(col_f) - 1
    return row0, row0 + 3, col0, col0 + 3


def _validate_km(elev_m: Mapping[tuple[int, int], float], geo: TileGeometry) -> None:
    for elev in elev_m.values():
        sample_km = elev / 1000.0
        if not math.isfinite(sample_km) or sample_km < geo.minimum_km or sample_km > geo.maximum_km:
            raise SiteFomV3Error(
                "elevation sample is non-finite or outside the label range "
                f"[{geo.minimum_km}, {geo.maximum_km}] km"
            )


def bilinear_km(
    values_km: Mapping[tuple[int, int], float],
    row_f: float,
    col_f: float,
) -> float:
    row0 = math.floor(row_f)
    col0 = math.floor(col_f)
    ty = row_f - row0
    tx = col_f - col0
    try:
        z00 = values_km[(row0, col0)]
        z10 = values_km[(row0, col0 + 1)]
        z01 = values_km[(row0 + 1, col0)]
        z11 = values_km[(row0 + 1, col0 + 1)]
    except KeyError as exc:
        raise SiteFomV3Error("bilinear stencil is outside the window") from exc
    return (
        z00 * (1.0 - tx) * (1.0 - ty)
        + z10 * tx * (1.0 - ty)
        + z01 * (1.0 - tx) * ty
        + z11 * tx * ty
    )


def change4_check(
    cache: Path,
    geo: TileGeometry,
    stderr: TextIO,
    *,
    blob: bytes | None = None,
    ranges: list[dict[str, int]] | None = None,
) -> dict[str, object]:
    if geo.tile_id != CHANGE4_TILE_ID:
        raise SiteFomV3Error("Chang'e-4 check requires the 60S-30S / 135-180 tile")
    row_f, col_f = geo.continuous_index(CHANGE4_LAT_DEG, CHANGE4_LON_DEG)
    row0, row1, col0, col1 = _change4_bounds(geo)
    if blob is None:
        elev_m, blob, ranges = load_window(cache, geo.tile_id, row0, row1, col0, col1, stderr=stderr)
    else:
        if ranges is None:
            raise SiteFomV3Error("Chang'e-4 check needs the window byte ranges with the verified bytes")
        cache_name = _window_cache_path(cache, geo.tile_id, row0, row1, col0, col1).name
        elev_m = _elevations_from_window(blob, row0, row1, col0, col1, cache_name)
    digest = _sha256(blob)
    if digest != CHANGE4_WINDOW_SHA256:
        raise SiteFomV3Error(f"Chang'e-4 window SHA-256 is {digest}; expected the checked window")
    km_map = {key: value / 1000.0 for key, value in elev_m.items()}
    elev = bilinear_km(km_map, row_f, col_f) * 1000.0
    delta = elev - CHANGE4_PUBLISHED_ELEVATION_M
    if abs(delta) > CHANGE4_TOLERANCE_M:
        raise SiteFomV3Error(
            f"Chang'e-4 elevation is {elev:.2f} m; published "
            f"{CHANGE4_PUBLISHED_ELEVATION_M:.0f} m; tolerance {CHANGE4_TOLERANCE_M:.0f} m"
        )
    return {
        "lat_deg": f"{CHANGE4_LAT_DEG:.4f}",
        "lon_deg": f"{CHANGE4_LON_DEG:.4f}",
        "tile_id": geo.tile_id,
        "continuous_row": f"{row_f:.4f}",
        "continuous_col": f"{col_f:.3f}",
        "row_start": row0,
        "row_end": row1,
        "col_start": col0,
        "col_end": col1,
        "elevation_m": f"{elev:.4f}",
        "published_elevation_m": f"{CHANGE4_PUBLISHED_ELEVATION_M:.1f}",
        "delta_m": f"{delta:.4f}",
        "tolerance_m": f"{CHANGE4_TOLERANCE_M:.1f}",
        "sha256": digest,
        "window_bytes": len(blob),
        "byte_ranges": ranges,
        "within_tolerance": True,
    }


@dataclass(frozen=True)
class MagneticGrid:
    total_nt: tuple[tuple[float, ...], ...]
    sigma_nt: tuple[tuple[float, ...], ...]
    max_abs_hypot_gap_nt: float


def load_magnetic_grid(path: Path, blob: bytes | None = None) -> MagneticGrid:
    if blob is None:
        blob = path.read_bytes()
    if _sha256(blob) != MAG_DAT_SHA256:
        raise SiteFomV3Error("MA_GDOP_001.dat SHA-256 does not match the checked product")
    text = blob.replace(b"\r\n", b"\n").decode("ascii")
    total = [[math.nan for _ in range(MAG_N_LON)] for _ in range(MAG_N_LAT)]
    sigma = [[math.nan for _ in range(MAG_N_LON)] for _ in range(MAG_N_LAT)]
    filled = 0
    max_gap = 0.0
    f_max = (-1.0, 0.0, 0.0)
    f_min = (1e9, 0.0, 0.0)
    for line in text.split("\n"):
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 11:
            raise SiteFomV3Error("MA_GDOP_001.dat row does not have 11 columns")
        lat, lon, comp_x, comp_y, comp_z, total_f, _sx, _sy, _sz, sig_f, count = (
            float(part) for part in parts
        )
        if count != MAG_SIGMA_UNESTIMATED or sig_f != MAG_SIGMA_UNESTIMATED:
            raise SiteFomV3Error("expected every magnetic row to have n = 999 and sigF = 999")
        lat_i = int(round(lat - MAG_LAT0))
        lon_i = int(round(lon - MAG_LON0))
        if not (0 <= lat_i < MAG_N_LAT and 0 <= lon_i < MAG_N_LON):
            raise SiteFomV3Error(f"magnetic cell ({lat}, {lon}) is outside the stated grid")
        if math.isfinite(total[lat_i][lon_i]):
            raise SiteFomV3Error(f"duplicate magnetic cell ({lat}, {lon})")
        gap = abs(math.hypot(comp_x, comp_y, comp_z) - total_f)
        if gap > max_gap:
            max_gap = gap
        if gap > MAG_HYPOT_TOL_NT:
            raise SiteFomV3Error(f"hypot(X,Y,Z) disagrees with F by {gap:.3f} nT at ({lat}, {lon})")
        total[lat_i][lon_i] = total_f
        sigma[lat_i][lon_i] = sig_f
        filled += 1
        if total_f > f_max[0]:
            f_max = (total_f, lat, lon)
        if total_f < f_min[0]:
            f_min = (total_f, lat, lon)
    if filled != MAG_RECORD_COUNT:
        raise SiteFomV3Error(f"magnetic grid has {filled} cells; expected {MAG_RECORD_COUNT}")
    if f_max[0] != MAG_F_MAX_NT or f_max[1] != MAG_F_MAX_LAT or f_max[2] != MAG_F_MAX_LON:
        raise SiteFomV3Error(f"magnetic maximum is {f_max}; expected 24.42 nT at (-20, -123.5)")
    if f_min[0] != MAG_F_MIN_NT or f_min[1] != MAG_F_MIN_LAT or f_min[2] != MAG_F_MIN_LON:
        raise SiteFomV3Error(f"magnetic minimum is {f_min}; expected 0 nT at (11, -8.5)")
    return MagneticGrid(
        total_nt=tuple(tuple(row) for row in total),
        sigma_nt=tuple(tuple(row) for row in sigma),
        max_abs_hypot_gap_nt=max_gap,
    )


def sample_bilinear_f(grid: MagneticGrid, lat_deg: float, lon_deg: float) -> float:
    lon_pm = lon_to_pm180(lon_deg)
    if not -89.0 <= lat_deg <= 89.0:
        raise SiteFomV3Error("magnetic latitude is outside [-89, 89]")
    lat_pos = lat_deg - MAG_LAT0
    j0 = int(math.floor(lat_pos + 1e-12))
    fy = lat_pos - j0
    if j0 == MAG_N_LAT - 1:
        fy = 0.0
        j1 = j0
    else:
        j1 = j0 + 1
    lon_pos = (lon_pm - MAG_LON0) % 360.0
    i0 = int(math.floor(lon_pos + 1e-12)) % MAG_N_LON
    fx = lon_pos - math.floor(lon_pos)
    i1 = (i0 + 1) % MAG_N_LON
    v00 = grid.total_nt[j0][i0]
    v10 = grid.total_nt[j0][i1]
    v01 = grid.total_nt[j1][i0]
    v11 = grid.total_nt[j1][i1]
    return (v00 * (1.0 - fx) + v10 * fx) * (1.0 - fy) + (v01 * (1.0 - fx) + v11 * fx) * fy


def nearest_magnetic_cell(grid: MagneticGrid, lat_deg: float, lon_deg: float) -> tuple[float, float, float, float]:
    """Return F, sigma, latitude, longitude. Ties take the lower latitude, then lower longitude."""
    lon_pm = lon_to_pm180(lon_deg)
    lat_nodes = {int(math.floor(lat_deg)), int(math.ceil(lat_deg))}
    lon_base = math.floor(lon_pm + 0.5) - 0.5  # nearest or lower of the two half-integers
    # Candidates: the half-integers on either side of lon_pm, plus exact hits.
    left = math.floor(lon_pm - 0.5) + 0.5
    right = left + 1.0
    best: tuple[float, float, float, float, float] | None = None
    for lat_n in lat_nodes:
        if not -89.0 <= lat_n <= 89.0:
            continue
        for lon_n in (left, right):
            lon_wrapped = ((lon_n + 180.0) % 360.0) - 180.0
            dlat = abs(lat_deg - lat_n)
            dlon = abs(wrap_deg(lon_pm - lon_wrapped))
            dist = dlat * dlat + dlon * dlon
            lat_i = int(round(lat_n - MAG_LAT0))
            lon_i = int(round(lon_wrapped - MAG_LON0)) % MAG_N_LON
            key = (dist, lat_n, lon_wrapped)
            if best is None or key < (best[0], best[1], best[2]):
                best = (dist, lat_n, lon_wrapped, grid.total_nt[lat_i][lon_i], grid.sigma_nt[lat_i][lon_i])
    if best is None:
        raise SiteFomV3Error("no magnetic cell is near the site")
    _dist, lat_n, lon_n, total_f, sig_f = best
    return total_f, sig_f, lat_n, lon_n


def _format_patch(prefix: str, patch: PatchScore, *, with_scores: bool) -> dict[str, str]:
    row = {
        f"{prefix}_offset_m": _fmt(patch.offset_m, 2),
        f"{prefix}_bearing_deg": _fmt(patch.bearing_deg, 2),
        f"{prefix}_east_m": _fmt(patch.east_m, 2),
        f"{prefix}_north_m": _fmt(patch.north_m, 2),
        f"{prefix}_pixel_count": str(patch.pixel_count),
        f"{prefix}_mean_slope_deg": _fmt(patch.mean_slope_deg, 6),
        f"{prefix}_roughness_m": _fmt(patch.roughness_m, 6),
        f"{prefix}_frac_le_5": _fmt(patch.frac_le_5, 6),
        f"{prefix}_frac_le_10": _fmt(patch.frac_le_10, 6),
        f"{prefix}_frac_le_15": _fmt(patch.frac_le_15, 6),
        f"{prefix}_access_5": _fmt(patch.access_5, 6),
        f"{prefix}_access_10": _fmt(patch.access_10, 6),
        f"{prefix}_access_15": _fmt(patch.access_15, 6),
    }
    if with_scores:
        row[f"{prefix}_slope_score"] = _fmt(patch.slope_score_5, 6)
        row[f"{prefix}_frac_score"] = _fmt(patch.frac_score_5, 6)
        row[f"{prefix}_rough_score"] = _fmt(patch.rough_score_5, 6)
    return row


def _access_row(
    site: Site,
    geo: TileGeometry,
    elev_m: Mapping[tuple[int, int], float],
    *,
    row0: int,
    row1: int,
    col0: int,
    col1: int,
    window: bytes,
) -> dict[str, object]:
    centred_metrics = disk_metrics(geo, site.lat_deg, site.lon_deg, DISK_RADIUS_M, elev_m)
    centred = patch_score_from_metrics(0.0, 0.0, centred_metrics)
    foot = search_patches(
        geo,
        site.lat_deg,
        site.lon_deg,
        elev_m,
        search_radius_m=FOOTPRINT_RADIUS_M,
        spacing_m=FOOTPRINT_LATTICE_SPACING_M,
    )
    diagnostic = search_patches(
        geo,
        site.lat_deg,
        site.lon_deg,
        elev_m,
        search_radius_m=DIAGNOSTIC_SEARCH_RADIUS_M,
        spacing_m=DIAGNOSTIC_LATTICE_SPACING_M,
    )
    foot5 = foot[SLOPE_LIMIT_DEG]
    foot10 = foot[10.0]
    foot15 = foot[LE_CONTE_SLOPE_LIMIT_DEG]
    diag5 = diagnostic[SLOPE_LIMIT_DEG]
    if foot5.access_5 + 1e-9 < centred.access_5:
        raise SiteFomV3Error(f"{site.site_id} 1 km patch scores below the centred disk")
    if foot5.offset_m > FOOTPRINT_RADIUS_M + 1e-6:
        raise SiteFomV3Error(f"{site.site_id} 1 km patch is outside the footprint radius")
    if diag5.access_5 + 1e-9 < centred.access_5:
        raise SiteFomV3Error(f"{site.site_id} 5 km diagnostic scores below the centred disk")
    if diag5.offset_m > DIAGNOSTIC_SEARCH_RADIUS_M + 1e-6:
        raise SiteFomV3Error(f"{site.site_id} 5 km diagnostic is outside its search radius")
    row: dict[str, object] = {
        "site_id": site.site_id,
        "disk_radius_m": _fmt(DISK_RADIUS_M, 1),
        "footprint_radius_m": _fmt(FOOTPRINT_RADIUS_M, 1),
        "footprint_lattice_spacing_m": _fmt(FOOTPRINT_LATTICE_SPACING_M, 1),
        "diagnostic_search_radius_m": _fmt(DIAGNOSTIC_SEARCH_RADIUS_M, 1),
        "diagnostic_lattice_spacing_m": _fmt(DIAGNOSTIC_LATTICE_SPACING_M, 1),
        "slope_baseline_ns_m": _fmt(ns_baseline_m(geo.radius_m, geo.ppd), 4),
        "slope_baseline_ew_m": _fmt(ew_baseline_m(site.lat_deg, geo.radius_m, geo.ppd), 4),
        "terrain_access_score": _fmt(foot5.access_5, 6),
        "tile_id": geo.tile_id,
        "row_start": str(row0),
        "row_end": str(row1),
        "col_start": str(col0),
        "col_end": str(col1),
        "window_bytes": str(len(window)),
        "window_sha256": _sha256(window),
    }
    row.update(_format_patch("centred", centred, with_scores=True))
    row.update(_format_patch("foot5", foot5, with_scores=True))
    row.update(_format_patch("foot10", foot10, with_scores=False))
    row.update(_format_patch("foot15", foot15, with_scores=False))
    row.update(_format_patch("diag5", diag5, with_scores=False))
    return row


def _magnetic_row(site: Site, grid: MagneticGrid) -> dict[str, object]:
    bilinear = sample_bilinear_f(grid, site.lat_deg, site.lon_deg)
    nearest_f, sigma, lat_n, lon_n = nearest_magnetic_cell(grid, site.lat_deg, site.lon_deg)
    return {
        "site_id": site.site_id,
        "b_nt": _fmt(bilinear, 4),
        "b_nearest_nt": _fmt(nearest_f, 2),
        "nearest_lat_deg": _fmt(lat_n, 1),
        "nearest_lon_deg": _fmt(lon_n, 1),
        "b_sigma_nt": _fmt(sigma, 2),
        "sample_method": "bilinear_f",
    }


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_bytes(path, text.encode("utf-8"))


def _stage_cache(pending: dict[Path, bytes], path: Path, blob: bytes, needs_write: bool) -> None:
    if not needs_write:
        return
    previous = pending.get(path)
    if previous is not None and previous != blob:
        raise SiteFomV3Error(f"two different payloads for {path.name}")
    pending[path] = blob


def rebuild(root: Path, stderr: TextIO, *, accept_new_data: bool = False) -> None:
    cache = root / "data" / "raw"
    _require_real_cache_dir(cache)
    manifest_path = root / "data" / "extraction_manifest_v3.json"
    if manifest_path.is_symlink():
        raise SiteFomV3Error("refusing symlinked extraction manifest")
    if manifest_path.is_file():
        pins = _sldem_pins(_load_manifest(manifest_path))
    elif accept_new_data:
        pins = _sldem_pins(None)
    else:
        raise SiteFomV3Error(
            "missing extraction_manifest_v3.json; pass --accept-new-data to record SLDEM hashes"
        )
    sites = load_sites(root / "data" / "candidate_sites_v1.csv")
    dat_path = cache / "MA_GDOP_001.dat"
    lbl_path = cache / "MA_GDOP_001.lbl"
    pdf_path = cache / "LMAG_Format_en_V01.pdf"
    jaxa: list[tuple[Path, bytes, bool]] = []
    for path, url, digest in (
        (dat_path, MAG_DAT_URL, MAG_DAT_SHA256),
        (lbl_path, MAG_LBL_URL, MAG_LBL_SHA256),
        (pdf_path, MAG_PDF_URL, MAG_PDF_SHA256),
    ):
        blob, needs_write = _cached_or_download(path, url, stderr, path.name)
        got = _sha256(blob)
        if got != digest:
            raise SiteFomV3Error(f"{path.name} SHA-256 is {got}; expected {digest}")
        jaxa.append((path, blob, needs_write))
    needed: list[str] = []
    for site in sites:
        tile_id = tile_id_for(site.lat_deg, site.lon_deg)
        if tile_id not in needed:
            needed.append(tile_id)
    # The Chang'e-4 tile is one of the site tiles; still name it explicitly.
    if CHANGE4_TILE_ID not in needed:
        needed.append(CHANGE4_TILE_ID)
    labels: list[tuple[str, Path, bytes, bool]] = []
    for tile_id in needed:
        path = cache / f"{tile_id}.lbl"
        blob, needs_write = _cached_or_download(
            path, tile_label_url(tile_id), stderr, f"label {tile_id}"
        )
        labels.append((tile_id, path, blob, needs_write))
    geometries: dict[str, TileGeometry] = {}
    for tile_id, _path, blob, _needs_write in labels:
        geometries[tile_id] = parse_tile_label(blob.decode("utf-8", errors="replace"), tile_id)
    change4_geo = geometries[CHANGE4_TILE_ID]
    change4_rows = _change4_bounds(change4_geo)
    change4_path = _window_cache_path(cache, CHANGE4_TILE_ID, *change4_rows)
    change4_blob, change4_ranges, change4_new = _window_bytes(
        cache,
        CHANGE4_TILE_ID,
        change4_rows[0],
        change4_rows[1],
        change4_rows[2],
        change4_rows[3],
        stderr=stderr,
    )
    site_windows: list[tuple[str, Path, bytes, list[dict[str, int]], bool]] = []
    for site in sites:
        tile_id = tile_id_for(site.lat_deg, site.lon_deg)
        geo = geometries[tile_id]
        pixels = pixels_in_disk(geo, site.lat_deg, site.lon_deg, COVER_RADIUS_M)
        bounds = window_bounds(pixels, lines=geo.lines, samples=geo.samples)
        path = _window_cache_path(cache, tile_id, *bounds)
        blob, ranges, needs_write = _window_bytes(cache, tile_id, *bounds, stderr=stderr)
        site_windows.append((site.site_id, path, blob, ranges, needs_write))
    for tile_id, _path, blob, _needs_write in labels:
        _require_manifest_hash(
            f"{tile_id} label",
            _sha256(blob),
            pins.labels.get(tile_id),
            accept_new_data=accept_new_data,
        )
    for site_id, _path, blob, _ranges, _needs_write in site_windows:
        _require_manifest_hash(
            f"{site_id} window",
            _sha256(blob),
            pins.windows.get(site_id),
            accept_new_data=accept_new_data,
        )
    _require_manifest_hash(
        "Chang'e-4 window",
        _sha256(change4_blob),
        pins.change4,
        accept_new_data=accept_new_data,
    )
    for tile_id, _path, blob, _needs_write in labels:
        _require_change4_label(tile_id, _sha256(blob))
    change4_digest = _sha256(change4_blob)
    if change4_digest != CHANGE4_WINDOW_SHA256:
        raise SiteFomV3Error(
            f"Chang'e-4 window SHA-256 is {change4_digest}; expected the checked window"
        )
    pending: dict[Path, bytes] = {}
    for path, blob, needs_write in jaxa:
        _stage_cache(pending, path, blob, needs_write)
    for _tile_id, path, blob, needs_write in labels:
        _stage_cache(pending, path, blob, needs_write)
    _stage_cache(pending, change4_path, change4_blob, change4_new)
    for _site_id, path, blob, _ranges, needs_write in site_windows:
        _stage_cache(pending, path, blob, needs_write)
    _commit_cache_files(cache, pending)
    dat_blob = next(blob for path, blob, _needs_write in jaxa if path == dat_path)
    grid = load_magnetic_grid(dat_path, dat_blob)
    label_sha = {tile_id: _sha256(blob) for tile_id, _path, blob, _needs_write in labels}
    change4 = change4_check(
        cache,
        geometries[CHANGE4_TILE_ID],
        stderr,
        blob=change4_blob,
        ranges=change4_ranges,
    )
    stored_windows = {
        site_id: (blob, ranges) for site_id, _path, blob, ranges, _needs_write in site_windows
    }
    access_rows: list[dict[str, object]] = []
    mag_rows: list[dict[str, object]] = []
    site_manifest: list[dict[str, object]] = []
    for site in sites:
        tile_id = tile_id_for(site.lat_deg, site.lon_deg)
        geo = geometries[tile_id]
        pixels = pixels_in_disk(geo, site.lat_deg, site.lon_deg, COVER_RADIUS_M)
        row0, row1, col0, col1 = window_bounds(pixels, lines=geo.lines, samples=geo.samples)
        blob, ranges = stored_windows[site.site_id]
        cache_name = _window_cache_path(cache, tile_id, row0, row1, col0, col1).name
        elev_m = _elevations_from_window(blob, row0, row1, col0, col1, cache_name)
        _validate_km(elev_m, geo)
        access = _access_row(
            site, geo, elev_m, row0=row0, row1=row1, col0=col0, col1=col1, window=blob
        )
        if access["window_sha256"] != _sha256(blob):
            raise SiteFomV3Error(f"{site.site_id} access checksum does not match the window bytes")
        access_rows.append(access)
        mag_rows.append(_magnetic_row(site, grid))
        site_manifest.append(
            {
                "site_id": site.site_id,
                "lat_deg": _fmt_g(site.lat_deg),
                "lon_deg": _fmt_g(site.lon_deg),
                "tile_id": tile_id,
                "image_url": tile_image_url(tile_id),
                "row_start": row0,
                "row_end": row1,
                "col_start": col0,
                "col_end": col1,
                "byte_ranges": ranges,
                "window_bytes": len(blob),
                "sha256": _sha256(blob),
                "centred_access_5": access["centred_access_5"],
                "foot5_offset_m": access["foot5_offset_m"],
                "foot5_bearing_deg": access["foot5_bearing_deg"],
                "foot5_east_m": access["foot5_east_m"],
                "foot5_north_m": access["foot5_north_m"],
                "diag5_offset_m": access["diag5_offset_m"],
                "diag5_bearing_deg": access["diag5_bearing_deg"],
                "terrain_access_score": access["terrain_access_score"],
            }
        )
    tiles_manifest = []
    for tile_id in needed:
        geo = geometries[tile_id]
        tiles_manifest.append(
            {
                "tile_id": tile_id,
                "label_url": tile_label_url(tile_id),
                "image_url": tile_image_url(tile_id),
                "label_sha256": label_sha[tile_id],
                "image_bytes": TILE_IMAGE_BYTES,
                "lines": geo.lines,
                "samples": geo.samples,
                "map_scale_km": f"{geo.map_scale_km:.10f}",
                "line_projection_offset": f"{geo.line_offset:.1f}",
                "sample_projection_offset": f"{geo.sample_offset:.1f}",
                "minimum_km": f"{geo.minimum_km:.3f}",
                "maximum_km": f"{geo.maximum_km:.3f}",
                "crop": (
                    "rows and columns covering a 5.5 km radius "
                    "(5 km diagnostic search plus a 500 m disk) plus a one-pixel slope stencil"
                ),
            }
        )
    manifest: dict[str, object] = {
        "retrieval_date": RETRIEVAL_DATE,
        "dataset_id": SLDEM_DATASET_ID,
        "pixels_per_degree": 512,
        "body_radius_km": BODY_RADIUS_KM,
        "equator_m_per_px": f"{equator_m_per_px():.4f}",
        "ns_baseline_m": f"{ns_baseline_m():.4f}",
        "label_map_scale_km": tiles_manifest[0]["map_scale_km"],
        "image_bytes_per_tile": TILE_IMAGE_BYTES,
        "registration": "pixel",
        "access_definition": {
            "disk_radius_m": DISK_RADIUS_M,
            "disk_radius_label": "assumption",
            "footprint_radius_m": FOOTPRINT_RADIUS_M,
            "footprint_radius_label": "DEC-005 maximum baseline, calculated",
            "footprint_lattice_spacing_m": FOOTPRINT_LATTICE_SPACING_M,
            "footprint_lattice_spacing_label": "assumption",
            "footprint_lattice_count": len(
                lattice_offsets(FOOTPRINT_RADIUS_M, FOOTPRINT_LATTICE_SPACING_M)
            ),
            "diagnostic_search_radius_m": DIAGNOSTIC_SEARCH_RADIUS_M,
            "diagnostic_search_radius_label": "assumption; reported, not ranked",
            "diagnostic_lattice_spacing_m": DIAGNOSTIC_LATTICE_SPACING_M,
            "diagnostic_lattice_spacing_label": "assumption",
            "diagnostic_lattice_count": len(
                lattice_offsets(DIAGNOSTIC_SEARCH_RADIUS_M, DIAGNOSTIC_LATTICE_SPACING_M)
            ),
            "cover_radius_m": COVER_RADIUS_M,
            "cover_note": "diagnostic search plus disk; inside the existing 7 km array-site window",
            "variants": "A terrain-only and B 0.5 latitude plus 0.5 terrain; neither is selected",
            "shared_patch": "both variants use the 1 km patch chosen by terrain access",
            "centred_role": "comparison; the published coordinate is always a candidate",
            "tie_break": "higher rounded terrain access, then smaller offset, then smaller bearing, then smaller east, then smaller north",
            "slope_limit_deg": SLOPE_LIMIT_DEG,
            "slope_limit_label": "assumption",
            "slope_limits_deg": list(SLOPE_LIMITS_DEG),
            "slope_limit_10_label": "assumption",
            "slope_limit_15_label": "planning estimate",
            "slope_limit_15_note": "Le Conte et al. 2023 arXiv:2307.11616 rover incline; not a Starship specification",
            "fraction_in_score": False,
            "roughness_limit_m": ROUGHNESS_LIMIT_M,
            "roughness_limit_label": "planning estimate",
            "roughness_limit_note": "Le Conte et al. 2023 arXiv:2307.11616, under 20 m on a 200 m scale; applied to a 1000 m disk as an assumption",
            "slope_baseline_ns_m": f"{ns_baseline_m():.4f}",
            "slope_baseline_note": "two native pixels; shorter than the 500 m disk radius",
            "component_weights": "equal mean of slope score and roughness score",
            "component_weights_label": "assumption",
            "two_scale_terrain": "7 km slope and roughness remain in the FoM beside the 500 m access term",
            "latitude_choice": "open sub-decision; variant A drops the proxy and variant B keeps half of it",
            "variant_b": "0.5 * latitude proxy + 0.5 * shared 1 km terrain access",
            "variant_b_label": "assumption",
        },
        "sldem2015_128_label_url": SLDEM128_LABEL_URL,
        "sldem2015_128_note": "7 km slope and roughness are the v1 windows, not recomputed here",
        "magnetic": {
            "product_id": "MA_GDOP_001",
            "dataset_id": "SLN-L-LMAG-5-MA-GRID-OPTION-V1.0",
            "altitude_km": MAG_ALTITUDE_KM,
            "data_url": MAG_DAT_URL,
            "label_url": MAG_LBL_URL,
            "format_pdf_url": MAG_PDF_URL,
            "data_sha256": MAG_DAT_SHA256,
            "label_sha256": MAG_LBL_SHA256,
            "format_pdf_sha256": MAG_PDF_SHA256,
            "data_bytes": len(dat_blob),
            "records": MAG_RECORD_COUNT,
            "f_max_nt": f"{MAG_F_MAX_NT:.2f}",
            "f_max_lat_deg": MAG_F_MAX_LAT,
            "f_max_lon_deg": MAG_F_MAX_LON,
            "f_min_nt": f"{MAG_F_MIN_NT:.2f}",
            "f_min_lat_deg": MAG_F_MIN_LAT,
            "f_min_lon_deg": MAG_F_MIN_LON,
            "max_abs_hypot_gap_nt": f"{grid.max_abs_hypot_gap_nt:.4f}",
            "sigma_note": "999.00 on every row means the error was not estimated; n is 999 on every row",
            "sample": "bilinear total intensity F; nearest cell reported separately",
            "baseline_weight": 0,
        },
        "change4": change4,
        "tiles": tiles_manifest,
        "sites": site_manifest,
    }
    _write(root / "data" / "site_access_v3.csv", _csv_text(ACCESS_COLUMNS, access_rows))
    _write(root / "data" / "magnetic_samples_v3.csv", _csv_text(MAG_COLUMNS, mag_rows))
    _write(root / "data" / "extraction_manifest_v3.json", json.dumps(manifest, indent=2) + "\n")
    write_outputs(root, stderr)


def _index_rows(rows: Sequence[Mapping[str, str]], path_name: str) -> dict[str, Mapping[str, str]]:
    indexed: dict[str, Mapping[str, str]] = {}
    for row in rows:
        site_id = row.get("site_id", "")
        if not site_id:
            raise SiteFomV3Error(f"{path_name} has an empty site_id")
        if site_id in indexed:
            raise SiteFomV3Error(f"{path_name} repeats {site_id}")
        indexed[site_id] = row
    return indexed


def load_study(root: Path) -> tuple[Study, dict[str, object]]:
    manifest = _load_manifest(root / "data" / "extraction_manifest_v3.json")
    magnetic = manifest.get("magnetic")
    if not isinstance(magnetic, dict) or str(magnetic.get("f_max_nt")) != f"{MAG_F_MAX_NT:.2f}":
        raise SiteFomV3Error("manifest magnetic anchor is not 24.42 nT")
    if magnetic.get("data_sha256") != MAG_DAT_SHA256 or magnetic.get("label_sha256") != MAG_LBL_SHA256:
        raise SiteFomV3Error("manifest magnetic checksum does not match the checked product")
    sites = load_sites(root / "data" / "candidate_sites_v1.csv")
    flags = load_magnetic_flags(root / "data" / "magnetic_flags_v2.csv", [site.site_id for site in sites])
    access = _index_rows(_read_csv(root / "data" / "site_access_v3.csv"), "site_access_v3.csv")
    mag = _index_rows(_read_csv(root / "data" / "magnetic_samples_v3.csv"), "magnetic_samples_v3.csv")
    manifest_sites = manifest.get("sites")
    if not isinstance(manifest_sites, list):
        raise SiteFomV3Error("manifest is missing sites")
    manifest_sha = {}
    for entry in manifest_sites:
        if not isinstance(entry, dict) or "site_id" not in entry or "sha256" not in entry:
            raise SiteFomV3Error("manifest site entry is incomplete")
        manifest_sha[str(entry["site_id"])] = str(entry["sha256"])
    for site in sites:
        row = access[site.site_id]
        if row.get("window_sha256") != manifest_sha.get(site.site_id):
            raise SiteFomV3Error(f"{site.site_id} access checksum does not match the manifest")
        if mag[site.site_id].get("sample_method") != "bilinear_f":
            raise SiteFomV3Error(f"{site.site_id} magnetic sample method is not bilinear_f")
        definition = manifest.get("access_definition")
        if not isinstance(definition, dict):
            raise SiteFomV3Error("manifest is missing the access definition")
        if definition.get("disk_radius_m") != DISK_RADIUS_M:
            raise SiteFomV3Error("manifest disk radius is not 500 m")
        if definition.get("footprint_radius_m") != FOOTPRINT_RADIUS_M:
            raise SiteFomV3Error("manifest footprint radius is not 1000 m")
        if definition.get("footprint_lattice_spacing_m") != FOOTPRINT_LATTICE_SPACING_M:
            raise SiteFomV3Error("manifest footprint lattice spacing is not 250 m")
        if definition.get("diagnostic_search_radius_m") != DIAGNOSTIC_SEARCH_RADIUS_M:
            raise SiteFomV3Error("manifest diagnostic search radius is not 5000 m")
        if definition.get("slope_limit_deg") != SLOPE_LIMIT_DEG:
            raise SiteFomV3Error("manifest slope limit is not 5 deg")
        if definition.get("fraction_in_score") is not False:
            raise SiteFomV3Error("manifest still scores the slope fraction")
        slope_score = float(row["foot5_slope_score"])
        rough_score = float(row["foot5_rough_score"])
        access_score = float(row["terrain_access_score"])
        recomputed = _round_float((slope_score + rough_score) / 2.0, 6)
        if abs(recomputed - access_score) > 5e-7:
            raise SiteFomV3Error(f"{site.site_id} terrain access is not the mean of slope and roughness")
        if abs(float(row["foot5_access_5"]) - access_score) > 5e-7:
            raise SiteFomV3Error(f"{site.site_id} terrain access does not match foot5_access_5")
        centred_mean = _round_float(
            (float(row["centred_slope_score"]) + float(row["centred_rough_score"])) / 2.0,
            6,
        )
        if abs(centred_mean - float(row["centred_access_5"])) > 5e-7:
            raise SiteFomV3Error(f"{site.site_id} centred access is not the mean of slope and roughness")
        if float(row["foot5_access_5"]) + 5e-7 < float(row["centred_access_5"]):
            raise SiteFomV3Error(f"{site.site_id} 1 km patch scores below the centred disk")
        if float(row["foot5_offset_m"]) > FOOTPRINT_RADIUS_M + 1e-6:
            raise SiteFomV3Error(f"{site.site_id} 1 km patch is outside the footprint radius")
        if float(row["diag5_offset_m"]) > DIAGNOSTIC_SEARCH_RADIUS_M + 1e-6:
            raise SiteFomV3Error(f"{site.site_id} 5 km diagnostic is outside its search radius")
    records = _records_from_rows(sites, access, mag, flags)
    return build_study(records), manifest


def write_outputs(root: Path, _stderr: TextIO | None = None) -> Study:
    study, manifest = load_study(root)
    _write(root / "results" / "site_fom_v3.csv", _csv_text(RESULT_COLUMNS, result_rows(study)))
    _write(root / "results" / "site_fom_v3.md", render_results_md(study))
    _write(
        root / "results" / "site_fom_v3_sensitivity.csv",
        _csv_text(SENSITIVITY_COLUMNS, sensitivity_rows(study)),
    )
    _write(root / "docs" / "site-ranking-v3.md", render_doc(study, manifest))
    return study


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Terrain-access site FoM (DEC-012, Variant A ranking of record).")
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Read data/raw and range-fetch missing SLDEM2015 windows, then rewrite the tables.",
    )
    parser.add_argument(
        "--accept-new-data",
        action="store_true",
        help="With --rebuild, record SLDEM window and label SHA-256 values that differ from the manifest.",
    )
    return parser


def main(argv: Sequence[str] | None = None, stderr: TextIO | None = None) -> int:
    if stderr is None:
        stderr = sys.stderr
    args = build_parser().parse_args(argv)
    root = repo_root()
    try:
        if args.accept_new_data and not args.rebuild:
            raise SiteFomV3Error("--accept-new-data requires --rebuild")
        if args.rebuild:
            rebuild(root, stderr, accept_new_data=args.accept_new_data)
        else:
            write_outputs(root, stderr)
    except SiteFomV3Error as exc:
        print(f"error: {exc}", file=stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
