#!/usr/bin/env python3
"""Measure the Pauli NAC 3.0 m/px pilot from the external ASP run.

Run with the isolated ASP env, which provides osgeo.gdal and numpy:

    micromamba run -n asp python3 scripts/extract_pauli_nac_metrics.py

Writes data/pauli_nac_pilot_v1.csv and data/pauli_nac_manifest_v1.json.
Does not rerun stereo and does not write a raster into the repository.

Inputs, SPICE kernels, existing outputs, and the in-repo Kaguya table are
compared with the manifest before any measurement and again before any write.
--accept-new-data records a new SHA-256 only for a raw NAC image or a derived
stereo product. SPICE kernel hashes and sizes, including the shape model, are
copied unchanged. A kernel, LOLA CSV, coarse DEM, or Kaguya mismatch aborts
before either file is written. A missing file or manifest entry still aborts.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_EVEN
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sim.pauli_nac_integrity import (  # noqa: E402
    IntegrityError,
    KAGUYA_REL,
    KERNELS,
    LABEL_PREFIX_BYTES,
    assert_no_symlink,
    file_size,
    preserved_spice,
    read_prefix,
    require_pin,
    sha256_file as pinned_sha256,
    verify_manifest,
    write_bytes_atomic,
)

np = None
gdal = None
DATA_ROOT = Path("/mnt/common/projects/lunar-21cm-array-data")
RAW_DIR = DATA_ROOT / "pauli-nac" / "raw"
LOLA_CSV = DATA_ROOT / "pauli-nac" / "lola" / "pauli_lola_rdr.csv"
LOLA_LBL = DATA_ROOT / "pauli-nac" / "lola" / "pauli_lola_rdr.lbl"
RUN = DATA_ROOT / "pauli-nac" / "run1"
COARSE_DEM = (
    DATA_ROOT / "isisdata" / "base" / "dems" / "ldem_128ppd_Mar2011_clon180_radius_pad.cub"
)
ASP_PREFIX = DATA_ROOT / "asp-env" / "root" / "envs" / "asp"
ALIGNED_DEM = RUN / "dem_aligned" / "pauli_nac_3m_aligned-DEM.tif"
ALIGNED_IE = RUN / "dem_aligned" / "pauli_nac_3m_aligned-IntersectionErr.tif"
RAW_DEM = RUN / "dem_raw" / "pauli_nac_3m_raw-DEM.tif"
RAW_DRG = RUN / "dem_raw" / "pauli_nac_3m_raw-DRG.tif"

DISK_RADIUS_M = 500.0
SEARCH_RADIUS_M = 1000.0
LATTICE_SPACING_M = 250.0
ROUGHNESS_LIMIT_M = 20.0
KAGUYA_BEST_EAST_M = 750.0
KAGUYA_BEST_NORTH_M = 250.0
POSTING_M = 3.0
ORIGINAL_RUN_LOG = Path("/tmp/pauli-nac-run.log")
STAGE_NAMES = {
    1: "lronac2mosaic",
    2: "bundle_adjust",
    3: "mapproject",
    4: "parallel_stereo",
    5: "point2dem_unaligned",
    6: "pc_align",
    7: "point2dem_aligned",
}

PDS_URLS = {
    "M1431899466LE": (
        "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-2-EDR-V1.0/"
        "LROLRC_0054C/DATA/ESM5/2023055/NAC/M1431899466LE.IMG"
    ),
    "M1431899466RE": (
        "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-2-EDR-V1.0/"
        "LROLRC_0054C/DATA/ESM5/2023055/NAC/M1431899466RE.IMG"
    ),
    "M1431913497LE": (
        "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-2-EDR-V1.0/"
        "LROLRC_0054C/DATA/ESM5/2023055/NAC/M1431913497LE.IMG"
    ),
    "M1431913497RE": (
        "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-2-EDR-V1.0/"
        "LROLRC_0054C/DATA/ESM5/2023055/NAC/M1431913497RE.IMG"
    ),
}
RESOLVED_PDS_URLS = {
    product_id: (
        "https://pds.mcp.nasa.gov/data/store/img/lunar_reconnaissance_orbiter/"
        "pds4/lroc/lro-l-lroc-2-edr/LROLRC_0054C/DATA/ESM5/2023055/NAC/"
        f"{product_id}.IMG"
    )
    for product_id in PDS_URLS
}

CSV_FIELDS = ("section", "disk_id", "quantity", "value", "unit", "value_class", "note")


class ExtractError(RuntimeError):
    pass


def _require_science():
    """Import numpy and GDAL. Offline tests of the label reader do not call this."""
    global np, gdal
    if np is not None and gdal is not None:
        return
    import numpy as numpy_mod
    from osgeo import gdal as gdal_mod

    gdal_mod.UseExceptions()
    np = numpy_mod
    gdal = gdal_mod


def sha256_file(path: Path) -> str:
    try:
        return pinned_sha256(path)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc


def f6(value: float) -> str:
    return f"{value:.6f}"


def f2(value: float) -> str:
    return f"{value:.2f}"


def clamp01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def bearing_deg(east_m: float, north_m: float) -> float:
    if east_m == 0.0 and north_m == 0.0:
        return 0.0
    return math.degrees(math.atan2(east_m, north_m)) % 360.0


def lattice_offsets(search_radius_m: float, spacing_m: float) -> list[tuple[float, float]]:
    steps = int(math.floor(search_radius_m / spacing_m + 1e-9))
    found: list[tuple[float, float]] = []
    limit_sq = search_radius_m * search_radius_m
    for east_i in range(-steps, steps + 1):
        for north_i in range(-steps, steps + 1):
            east = east_i * spacing_m
            north = north_i * spacing_m
            if east * east + north * north <= limit_sq + 1e-6:
                found.append((east, north))
    found.sort(key=lambda en: (math.hypot(en[0], en[1]), bearing_deg(en[0], en[1]), en[0], en[1]))
    if not found or found[0] != (0.0, 0.0):
        raise ExtractError("the published coordinate is not on the patch lattice")
    return found


def percentile_type7(values: np.ndarray, quantiles: tuple[float, ...]) -> list[float]:
    if values.size == 0:
        raise ExtractError("percentile of an empty sample")
    try:
        result = np.percentile(values, [100.0 * q for q in quantiles], method="linear")
    except TypeError:
        result = np.percentile(values, [100.0 * q for q in quantiles], interpolation="linear")
    return [float(item) for item in np.atleast_1d(result)]


def check_versions() -> dict[str, str]:
    _require_science()
    banner = subprocess.check_output(["point2dem", "--version"], text=True, stderr=subprocess.STDOUT)
    required = (
        "NASA Ames Stereo Pipeline 3.8.0",
        "Build ID: 25b02489d",
        "Build date: 2026-12-19",
        "NASA Vision Workbench 3.8.0",
        "GDAL 3.12.2",
    )
    for needle in required:
        if needle not in banner:
            raise ExtractError(f"point2dem --version is missing {needle}")
    meta = ASP_PREFIX / "conda-meta" / "isis-2026.12.07-ngt3.8.0_linux_64_1.json"
    if not meta.is_file():
        raise ExtractError(f"missing ISIS conda package metadata {meta}")
    isis_txt = (ASP_PREFIX / "isis_version.txt").read_text(encoding="utf-8")
    isis_lines = [line.split("#", 1)[0].strip() for line in isis_txt.splitlines() if line.strip()]
    if len(isis_lines) < 2:
        raise ExtractError("isis_version.txt does not contain a version and a date")
    python = sys.version.split()[0]
    gdal_version = gdal.__version__
    if python != "3.13.18":
        raise ExtractError(f"Python {python} does not match the pin 3.13.18")
    if gdal_version != "3.12.2":
        raise ExtractError(f"GDAL {gdal_version} does not match the pin 3.12.2")
    vw_build = ""
    match = re.search(r"NASA Vision Workbench 3\.8\.0\s+Build ID:\s*([0-9a-f]+)", banner)
    if match:
        vw_build = match.group(1)
    return {
        "python": python,
        "gdal": gdal_version,
        "numpy": np.__version__,
        "isis_version_txt": isis_lines[0],
        "isis_release_date": isis_lines[1],
        "vision_workbench_build_id": vw_build,
    }


def parse_simple_label(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == "END":
            break
        if not stripped or stripped.startswith("/*") or stripped.startswith("OBJECT") or stripped.startswith("END_OBJECT"):
            continue
        if line[:1] in " \t" or "=" not in line:
            continue
        key, raw = line.split("=", 1)
        values[key.strip()] = raw.strip().strip('"')
    return values


def read_edr_label(path: Path) -> dict[str, str]:
    try:
        blob = read_prefix(path, LABEL_PREFIX_BYTES)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc
    if len(blob) > LABEL_PREFIX_BYTES:
        raise ExtractError(f"label read of {path.name} exceeded {LABEL_PREFIX_BYTES} bytes")
    text = blob.decode("ascii", errors="replace")
    end = re.search(r"(?m)^END\s*$", text)
    if end:
        text = text[: end.end()]
    label = parse_simple_label(text)
    product_id = label.get("PRODUCT_ID", "")
    if product_id != path.stem:
        raise ExtractError(f"{path.name} PRODUCT_ID is {product_id}")
    return label


def load_raster(path: Path) -> tuple[np.ndarray, dict[str, float | int | str]]:
    _require_science()
    dataset = gdal.Open(str(path))
    if dataset is None:
        raise ExtractError(f"GDAL could not open {path}")
    band = dataset.GetRasterBand(1)
    array = band.ReadAsArray().astype(np.float64)
    nodata = band.GetNoDataValue()
    if nodata is None:
        raise ExtractError(f"{path} has no nodata value")
    transform = dataset.GetGeoTransform()
    projection = dataset.GetProjection()
    info = {
        "width": int(dataset.RasterXSize),
        "height": int(dataset.RasterYSize),
        "origin_x": float(transform[0]),
        "posting_x": float(transform[1]),
        "origin_y": float(transform[3]),
        "posting_y": float(transform[5]),
        "nodata": float(nodata),
        "projection": projection,
    }
    return array, info


def projection_parameters(wkt: str) -> dict[str, float]:
    def parameter(name: str) -> float:
        match = re.search(rf'PARAMETER\["{name}",\s*([-+0-9.eE]+)\]', wkt)
        if not match:
            raise ExtractError(f"projection is missing {name}")
        return float(match.group(1))

    radius = re.search(r'SPHEROID\["MOON",\s*([-+0-9.eE]+)\s*,', wkt)
    if not radius:
        raise ExtractError("projection is missing the MOON spheroid radius")
    return {
        "lat0_deg": parameter("latitude_of_origin"),
        "lon0_deg": parameter("central_meridian"),
        "radius_m": float(radius.group(1)),
    }


def pixel_centers(info: dict[str, float | int | str]) -> tuple[np.ndarray, np.ndarray]:
    width = int(info["width"])
    height = int(info["height"])
    x = float(info["origin_x"]) + (np.arange(width, dtype=np.float64) + 0.5) * float(info["posting_x"])
    y = float(info["origin_y"]) + (np.arange(height, dtype=np.float64) + 0.5) * float(info["posting_y"])
    return x, y


def valid_mask(array: np.ndarray, nodata: float) -> np.ndarray:
    return np.isfinite(array) & (array != nodata)


def off_raster_count(x_centers: np.ndarray, y_centers: np.ndarray, radius_m: float, height: int, width: int) -> int:
    step = float(x_centers[1] - x_centers[0])
    x0 = float(x_centers[0])
    y0 = float(y_centers[0])
    k_min = int(math.ceil((-radius_m - x0) / step))
    k_max = int(math.floor((radius_m - x0) / step))
    j_lo = int(math.ceil((y0 - radius_m) / step))
    j_hi = int(math.floor((y0 + radius_m) / step))
    xs = x0 + np.arange(k_min, k_max + 1, dtype=np.float64) * step
    ys = y0 - np.arange(j_lo, j_hi + 1, dtype=np.float64) * step
    xx, yy = np.meshgrid(xs, ys)
    inside = xx * xx + yy * yy <= radius_m * radius_m + 1e-6
    cols = np.rint((xs - x0) / step).astype(np.int64)
    rows = np.rint((y0 - ys) / step).astype(np.int64)
    cc, rr = np.meshgrid(cols, rows)
    in_raster = (rr >= 0) & (rr < height) & (cc >= 0) & (cc < width) & inside
    return int(inside.sum() - in_raster.sum())


def slope_and_highpass(
    elev: np.ndarray, valid: np.ndarray, baseline_m: float
) -> tuple[np.ndarray, np.ndarray]:
    center_valid = (
        valid[1:-1, 1:-1]
        & valid[1:-1, 2:]
        & valid[1:-1, :-2]
        & valid[:-2, 1:-1]
        & valid[2:, 1:-1]
    )
    gx = (elev[1:-1, 2:] - elev[1:-1, :-2]) / baseline_m
    gy = (elev[:-2, 1:-1] - elev[2:, 1:-1]) / baseline_m
    slope = np.full(elev.shape, np.nan, dtype=np.float64)
    slope[1:-1, 1:-1] = np.where(center_valid, np.degrees(np.arctan(np.hypot(gx, gy))), np.nan)

    windows = np.lib.stride_tricks.sliding_window_view(np.where(valid, elev, np.nan), (3, 3))
    count = np.sum(np.isfinite(windows), axis=(-1, -2))
    mean = np.nansum(windows, axis=(-1, -2)) / 9.0
    residual = np.full(elev.shape, np.nan, dtype=np.float64)
    residual[1:-1, 1:-1] = np.where(count == 9, elev[1:-1, 1:-1] - mean, np.nan)
    return slope, residual


def plane_rms(east: np.ndarray, north: np.ndarray, elev: np.ndarray) -> float:
    count = int(east.size)
    if count < 3:
        raise ExtractError("a plane fit needs at least 3 points")
    de = east - float(east.mean())
    dn = north - float(north.mean())
    dz = elev - float(elev.mean())
    see = float(np.dot(de, de))
    sen = float(np.dot(de, dn))
    snn = float(np.dot(dn, dn))
    sez = float(np.dot(de, dz))
    snz = float(np.dot(dn, dz))
    det = see * snn - sen * sen
    if abs(det) < 1e-6:
        raise ExtractError("in-disk pixels are collinear")
    tilt_e = (sez * snn - sen * snz) / det
    tilt_n = (see * snz - sen * sez) / det
    residual = dz - (tilt_e * de + tilt_n * dn)
    return math.sqrt(float(np.dot(residual, residual)) / count)


def disk_record(
    east_m: float,
    north_m: float,
    xx: np.ndarray,
    yy: np.ndarray,
    elev: np.ndarray,
    valid: np.ndarray,
    slope: np.ndarray,
    residual: np.ndarray,
) -> dict[str, str | int]:
    inside = (xx - east_m) ** 2 + (yy - north_m) ** 2 <= DISK_RADIUS_M * DISK_RADIUS_M + 1e-6
    elev_sel = inside & valid
    slope_sel = inside & np.isfinite(slope)
    resid_sel = inside & np.isfinite(residual)
    elev_count = int(elev_sel.sum())
    slope_count = int(slope_sel.sum())
    resid_count = int(resid_sel.sum())
    if elev_count < 3 or slope_count < 3 or resid_count < 3:
        raise ExtractError(f"disk at ({east_m}, {north_m}) is missing samples")
    slopes = slope[slope_sel]
    elevs = elev[elev_sel]
    resids = residual[resid_sel]
    abs_resids = np.abs(resids)
    mean_slope = float(slopes.mean())
    p50, p90, p95, p99 = percentile_type7(slopes, (0.50, 0.90, 0.95, 0.99))
    roughness = plane_rms(xx[elev_sel], yy[elev_sel], elevs)
    frac5 = float(np.mean(slopes <= 5.0))
    frac10 = float(np.mean(slopes <= 10.0))
    frac15 = float(np.mean(slopes <= 15.0))
    rough_score_s = f6(clamp01((ROUGHNESS_LIMIT_M - roughness) / ROUGHNESS_LIMIT_M))
    scores: dict[int, tuple[str, str]] = {}
    for limit in (5, 10, 15):
        slope_score_s = f6(clamp01((limit - mean_slope) / limit))
        access_s = f6((float(slope_score_s) + float(rough_score_s)) / 2.0)
        scores[limit] = (slope_score_s, access_s)
    hp_p99 = percentile_type7(abs_resids, (0.99,))[0]
    offset = math.hypot(east_m, north_m)
    return {
        "east_m": f2(east_m),
        "north_m": f2(north_m),
        "offset_m": f2(offset),
        "bearing_deg": f2(bearing_deg(east_m, north_m)),
        "pixel_count": str(int(inside.sum())),
        "valid_elev_count": str(elev_count),
        "valid_slope_count": str(slope_count),
        "mean_slope_deg": f6(mean_slope),
        "slope_p50_deg": f6(p50),
        "slope_p90_deg": f6(p90),
        "slope_p95_deg": f6(p95),
        "slope_p99_deg": f6(p99),
        "slope_max_deg": f6(float(slopes.max())),
        "frac_le_5": f6(frac5),
        "frac_le_10": f6(frac10),
        "frac_le_15": f6(frac15),
        "roughness_m": f6(roughness),
        "slope_score_5": scores[5][0],
        "slope_score_10": scores[10][0],
        "slope_score_15": scores[15][0],
        "rough_score": rough_score_s,
        "access_5": scores[5][1],
        "access_10": scores[10][1],
        "access_15": scores[15][1],
        "hp_count": str(resid_count),
        "hp_rms_m": f6(math.sqrt(float(np.mean(resids * resids)))),
        "hp_p99_abs_m": f6(hp_p99),
        "hp_max_abs_m": f6(float(abs_resids.max())),
        "hp_frac_gt_0_5": f6(float(np.mean(abs_resids > 0.5))),
        "hp_frac_gt_1_0": f6(float(np.mean(abs_resids > 1.0))),
    }


def choose_best(records: list[dict[str, str | int]]) -> dict[str, str | int]:
    """Highest rounded 5 deg access. Ties keep the earlier lattice center."""
    winner = records[0]
    best_access = float(str(winner["access_5"]))
    for record in records[1:]:
        access = float(str(record["access_5"]))
        if access > best_access:
            winner = record
            best_access = access
    return winner


def sldem_best_center() -> tuple[float, float]:
    path = ROOT / "data" / "site_access_v3.csv"
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if row["site_id"] == "PAULI":
                return float(row["foot5_east_m"]), float(row["foot5_north_m"])
    raise ExtractError("PAULI is missing from data/site_access_v3.csv")


def distribution(values: np.ndarray) -> dict[str, str]:
    if values.size == 0:
        raise ExtractError("intersection-error sample is empty")
    p50, p90, p95, p99 = percentile_type7(values, (0.50, 0.90, 0.95, 0.99))
    return {
        "count": str(int(values.size)),
        "mean_m": f6(float(values.mean())),
        "p50_m": f6(p50),
        "p90_m": f6(p90),
        "p95_m": f6(p95),
        "p99_m": f6(p99),
        "max_m": f6(float(values.max())),
    }


def parse_pc_align(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    counts = re.findall(r"Number of errors: (\d+)", text)
    if not counts or any(item != counts[0] for item in counts):
        raise ExtractError(f"{path.name} does not have one repeated error count")
    percentiles = re.findall(
        r"(Input|Output): error percentile of smallest errors \(meters\): "
        r"16%: ([0-9.]+), 50%: ([0-9.]+), 84%: ([0-9.]+)",
        text,
    )
    means = re.findall(
        r"(Input|Output): mean of smallest errors \(meters\): "
        r"25%: ([0-9.]+), 50%: ([0-9.]+), 75%: ([0-9.]+), 100%: ([0-9.]+)",
        text,
    )
    ned = re.search(
        r"Translation vector \(North-East-Down, meters\): Vector3\(([-+0-9.eE]+),([-+0-9.eE]+),([-+0-9.eE]+)\)",
        text,
    )
    magnitude = re.search(r"Translation vector magnitude \(meters\): ([0-9.]+)", text)
    if len(percentiles) != 2 or len(means) != 2 or ned is None or magnitude is None:
        raise ExtractError(f"{path.name} is missing the alignment summary")
    by_name = {item[0]: item[1:] for item in percentiles}
    mean_by_name = {item[0]: item[1:] for item in means}
    return {
        "n_overlap": counts[0],
        "pre_p16_m": by_name["Input"][0],
        "pre_p50_m": by_name["Input"][1],
        "pre_p84_m": by_name["Input"][2],
        "pre_mean_smallest_25_m": mean_by_name["Input"][0],
        "pre_mean_smallest_50_m": mean_by_name["Input"][1],
        "pre_mean_smallest_75_m": mean_by_name["Input"][2],
        "pre_mean_smallest_100_m": mean_by_name["Input"][3],
        "post_p16_m": by_name["Output"][0],
        "post_p50_m": by_name["Output"][1],
        "post_p84_m": by_name["Output"][2],
        "post_mean_smallest_25_m": mean_by_name["Output"][0],
        "post_mean_smallest_50_m": mean_by_name["Output"][1],
        "post_mean_smallest_75_m": mean_by_name["Output"][2],
        "post_mean_smallest_100_m": mean_by_name["Output"][3],
        "ned_north_m": ned.group(1),
        "ned_east_m": ned.group(2),
        "ned_down_m": ned.group(3),
        "ned_magnitude_m": magnitude.group(1),
    }


def parse_bundle_adjust(log_path: Path, stats_path: Path) -> dict[str, str]:
    text = log_path.read_text(encoding="utf-8", errors="replace")
    triangulated = re.findall(r"Number of triangulated control points: (\d+)", text)
    passes = re.findall(
        r"Removed (\d+) outlier observations out of (\d+) by reprojection error "
        r"\(3D point kept when >= 2 observations survived\); demoted (\d+) point",
        text,
    )
    if not triangulated or len(passes) < 1:
        raise ExtractError("bundle_adjust log is missing the control-point summary")
    stats = stats_path.read_text(encoding="utf-8")
    counts = re.findall(r",\s*(\d+)\s*$", stats, flags=re.M)
    if len(counts) != 2:
        raise ExtractError("final residual stats do not list two cameras")
    return {
        "triangulated_control_points": triangulated[0],
        "final_outlier_observations_removed": passes[-1][0],
        "final_points_demoted": passes[-1][2],
        "first_pass_observations_removed": passes[0][0],
        "first_pass_points_demoted": passes[0][2],
        "final_observation_count_left": counts[0],
        "final_observation_count_right": counts[1],
    }


def lola_table() -> dict[str, object]:
    try:
        assert_no_symlink(LOLA_CSV)
        assert_no_symlink(LOLA_LBL)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc
    label_text = LOLA_LBL.read_text(encoding="utf-8", errors="replace")
    label = parse_simple_label(label_text)
    table_match = re.search(r'\("([^"]+\.csv)"', label_text)
    table_name = table_match.group(1) if table_match else ""
    token_match = re.search(r"LolaRDR_(.+?)_\d{8}T", table_name)
    query_token = token_match.group(1) if token_match else table_name
    longitudes: list[float] = []
    latitudes: list[float] = []
    with LOLA_CSV.open(newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if len(header) < 2:
            raise ExtractError("LOLA CSV header is short")
        for row in reader:
            if not row or not row[0].strip():
                continue
            longitudes.append(float(row[0]))
            latitudes.append(float(row[1]))
    if not longitudes:
        raise ExtractError("LOLA CSV has no data rows")
    label_rows = int(float(label.get("ROWS", "0"))) if label.get("ROWS", "").replace(".", "", 1).isdigit() else None
    # The label has more than one ROWS keyword. The TABLE object says 6425.
    table_rows = re.findall(r"ROWS\s*=\s*(\d+)", label_text)
    published_rows = int(table_rows[-1]) if table_rows else 0
    if published_rows != len(longitudes):
        raise ExtractError(
            f"LOLA label rows {published_rows} do not match the CSV row count {len(longitudes)}"
        )
    created = label.get("PRODUCT_CREATION_TIME", "")
    software = label.get("SOFTWARE_NAME", "ORBITAL DATA EXPLORER")
    note = (
        f"PDS Geosciences Node Orbital Data Explorer LOLA RDR topography CSV "
        f"({software}). The label names the source table {table_name} and records "
        f"PRODUCT_CREATION_TIME {created}. The label limits the points to shot quality flag 0. "
        f"The source-table filename contains the token {query_token}, the ODE query box as the tool recorded it."
    )
    return {
        "path": str(LOLA_CSV),
        "bytes": LOLA_CSV.stat().st_size,
        "sha256": sha256_file(LOLA_CSV),
        "row_count": len(longitudes),
        "label_path": str(LOLA_LBL),
        "label_table_rows": published_rows,
        "product_creation_time": created,
        "source_table_name": table_name,
        "ode_query_note": note,
        "longitude_min_deg": f"{min(longitudes):.7f}",
        "longitude_max_deg": f"{max(longitudes):.7f}",
        "latitude_min_deg": f"{min(latitudes):.7f}",
        "latitude_max_deg": f"{max(latitudes):.7f}",
        "shot_quality_flag": "0",
        "unused_label_rows_field": label_rows,
    }


def file_record(path: Path, **extra: object) -> dict[str, object]:
    try:
        size = file_size(path)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc
    record: dict[str, object] = {
        "path": str(path),
        "bytes": size,
        "sha256": sha256_file(path),
    }
    record.update(extra)
    return record


def add_rows(
    rows: list[dict[str, str]],
    section: str,
    disk_id: str,
    pairs: list[tuple[str, str, str, str, str]],
) -> None:
    for quantity, value, unit, value_class, note in pairs:
        rows.append(
            {
                "section": section,
                "disk_id": disk_id,
                "quantity": quantity,
                "value": value,
                "unit": unit,
                "value_class": value_class,
                "note": note,
            }
        )


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    try:
        write_bytes_atomic(path, buffer.getvalue().encode("utf-8"))
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc


def write_json(path: Path, payload: dict[str, object]) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    try:
        write_bytes_atomic(path, text.encode("utf-8"))
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc


def _log_lines(path: Path) -> list[str]:
    lines = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.split("\r")[-1].strip()
        if line:
            lines.append(line)
    return lines


def _count_contains(lines: list[str], needle: str) -> int:
    return sum(1 for line in lines if needle in line)


def stat_stamp(path: Path, spec: str) -> str:
    """Filesystem timestamp from `stat`. spec is %w (birth) or %y (mtime)."""
    result = subprocess.run(
        ["stat", "-c", spec, str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    stamp = result.stdout.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+ [+-]\d{4}", stamp):
        raise ExtractError(f"unexpected stat {spec} for {path}: {stamp}")
    return stamp


def _stamp_ns(stamp: str) -> int:
    _date, clock, _zone = stamp.split()
    hours, minutes, seconds = clock.split(":")
    whole, frac = seconds.split(".")
    frac = (frac + "000000000")[:9]
    return ((int(hours) * 60 + int(minutes)) * 60 + int(whole)) * 1_000_000_000 + int(frac)


def duration_seconds(start: str, end: str) -> str:
    delta = _stamp_ns(end) - _stamp_ns(start)
    if delta <= 0:
        raise ExtractError(f"non-positive duration from {start} to {end}")
    seconds, nanos = divmod(delta, 1_000_000_000)
    return f"{seconds}.{nanos:09d}"


def one_decimal(seconds: str) -> str:
    return str(Decimal(seconds).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN))


def original_run(path: Path) -> dict[str, object]:
    lines = _log_lines(path)
    found: dict[int, int] = {}
    total: list[int] = []
    for line in lines:
        stage_match = re.fullmatch(r"STAGE([1-7])_SEC=(\d+)", line)
        if stage_match:
            found[int(stage_match.group(1))] = int(stage_match.group(2))
        total_match = re.fullmatch(r"TOTAL_SEC=(\d+)", line)
        if total_match:
            total.append(int(total_match.group(1)))
    if sorted(found) != [1, 2, 3, 4, 5, 6, 7] or len(total) != 1:
        raise ExtractError(f"original run log is missing stage times: {found} total={total}")
    expected = {1: 610, 2: 61, 3: 54, 4: 238, 5: 13, 6: 16, 7: 16}
    if found != expected or total[0] != 1008:
        raise ExtractError(f"original run log times {found} total {total} differ from the recorded driver")
    interest = _count_contains(lines, "Failed to find any matching interest points, defaulting to large search range.")
    if interest != 2:
        raise ExtractError(f"expected 2 mosaic interest-point fallbacks, found {interest}")
    if "Loading images left=" not in "\n".join(lines) or "M1431899466LE" not in "\n".join(lines):
        raise ExtractError("original run log does not name the first mosaic observation")
    stages = []
    for stage in range(1, 8):
        note = "superseded" if stage in (6, 7) else ""
        stages.append(
            {
                "stage": stage,
                "name": STAGE_NAMES[stage],
                "seconds": found[stage],
                "value_class": "measured",
                "note": note,
            }
        )
    return {
        "source": str(path),
        "value_class": "measured",
        "note": (
            "Integer seconds printed by the 2027-01-01 driver. Stages 6 and 7 of this run "
            "were superseded by the corrected alignment. This total is not the runtime of the corrected DEM."
        ),
        "stages": stages,
        "total_runtime_s": total[0],
        "total_runtime_class": "measured",
        "mosaic_interest_point_fallbacks": interest,
        "gdalio_invalid_latitude_count": _count_contains(lines, "PROJ: eqc: Invalid latitude"),
        "gdalio_reprojection_failed_count": _count_contains(lines, "Reprojection failed"),
        "spiceinit_web_yes_count": _count_contains(lines, "spiceinit web=yes"),
    }


def corrected_alignment(run: Path) -> dict[str, object]:
    align_logs = sorted((run / "align").glob("run-log-pc_align-*.txt"))
    dem_logs = sorted((run / "dem_aligned").glob("pauli_nac_3m_aligned-log-point2dem-*.txt"))
    if len(align_logs) != 1 or len(dem_logs) != 1:
        raise ExtractError(f"expected one corrected pc_align log and one point2dem log, found {align_logs} {dem_logs}")
    align_log = align_logs[0]
    dem_log = dem_logs[0]
    align_text = "\n".join(_log_lines(align_log))
    if "run-PC.tif" not in align_text or "pauli_lola_rdr.csv" not in align_text:
        raise ExtractError("corrected pc_align log does not name the stereo cloud and the LOLA CSV")
    if align_text.find("run-PC.tif") > align_text.find("pauli_lola_rdr.csv"):
        raise ExtractError("corrected pc_align log does not list the stereo cloud before the LOLA CSV")
    if "run-trans_reference.tif" not in align_text or "run-inverse-transform.txt" not in align_text:
        raise ExtractError("corrected pc_align log does not write the inverse-transformed reference")
    ie_path = run / "dem_aligned" / "pauli_nac_3m_aligned-IntersectionErr.tif"
    align_birth = stat_stamp(align_log, "%w")
    align_end = stat_stamp(align_log, "%y")
    dem_birth = stat_stamp(dem_log, "%w")
    ie_end = stat_stamp(ie_path, "%y")
    align_seconds = duration_seconds(align_birth, align_end)
    dem_seconds = duration_seconds(dem_birth, ie_end)
    return {
        "note": (
            "Stages 1-5 of the corrected DEM are the original driver run. Stages 6 and 7 were rerun. "
            "Durations below are calculated from measured file timestamps. "
            "The original 1008 s total is not the runtime of this product."
        ),
        "stages": [
            {
                "stage": 6,
                "name": "pc_align",
                "birth": align_birth,
                "birth_role": "pc_align log birth",
                "end": align_end,
                "end_role": "pc_align log last modification",
                "seconds": align_seconds,
                "seconds_1dp": one_decimal(align_seconds),
                "value_class": "calculated",
                "timestamp_class": "measured",
            },
            {
                "stage": 7,
                "name": "point2dem_aligned",
                "birth": dem_birth,
                "birth_role": "point2dem log birth",
                "end": ie_end,
                "end_role": "intersection-error file last modification",
                "seconds": dem_seconds,
                "seconds_1dp": one_decimal(dem_seconds),
                "value_class": "calculated",
                "timestamp_class": "measured",
            },
        ],
    }


def kaguya_rows() -> list[tuple[str, str, str, str, str]]:
    """Copy the Pauli best-disk row from the in-repo Kaguya comparison table. Read only."""
    path = ROOT / KAGUYA_REL
    try:
        assert_no_symlink(path)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    found = [row for row in rows if row["site_id"] == "PAULI"]
    if len(found) != 1:
        raise ExtractError(f"Kaguya comparison has {len(found)} PAULI rows")
    row = found[0]
    if (row["best_east_m"], row["best_north_m"]) != ("750.00", "250.00"):
        raise ExtractError("Kaguya Pauli best disk is not +750 m east and +250 m north")
    note = f"historical snapshot; read-only {KAGUYA_REL.as_posix()}"
    copied = (
        ("east_m", row["best_east_m"], "m"),
        ("north_m", row["best_north_m"], "m"),
        ("mean_slope_deg", row["best_mean_slope_deg"], "deg"),
        ("roughness_m", row["best_roughness_m"], "m"),
        ("access_5", row["best_access_5"], "1"),
        ("slope_score_5", row["best_slope_score_5"], "1"),
        ("rough_score", row["best_rough_score"], "1"),
        ("pixel_count", row["best_pixel_count"], "pixel"),
        ("slope_baseline_ns_m", row["slope_baseline_ns_m"], "m"),
        ("slope_baseline_ew_m", row["slope_baseline_ew_m"], "m"),
        ("equator_m_per_px", row["equator_m_per_px"], "m"),
        ("product_id", row["product_id"], "1"),
    )
    return [(quantity, value, unit, "calculated" if quantity != "product_id" else "published", note) for quantity, value, unit in copied]


def commit_checked_manifest(
    existing: dict[str, object],
    manifest: dict[str, object],
    *,
    accept_new_data: bool,
    digests: dict[str, tuple[str, int]],
    edrs: list[dict[str, object]],
    lola: dict[str, object],
    coarse: dict[str, object],
    outputs: dict[str, dict[str, object]],
    kaguya_comparison: dict[str, object],
    rows: list[dict[str, str]],
    csv_path: Path,
    json_path: Path,
) -> None:
    """Check every pin, then write the CSV and the manifest.

    SPICE records are copied exactly. A kernel mismatch, with or without
    --accept-new-data, raises before either path is opened for writing.
    """
    try:
        spice = preserved_spice(existing, digests)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc
    old_kernels = existing.get("spice")
    listed = old_kernels.get("local_kernels") if isinstance(old_kernels, dict) else None
    for spec in KERNELS:
        old_entry = None
        if isinstance(listed, list):
            for item in listed:
                if isinstance(item, dict) and item.get("name") == spec.name:
                    old_entry = item
                    break
        _pin_record(
            f"spice {spec.name}",
            {"path": str(spec.path), "sha256": digests[spec.name][0]},
            old_entry,
            accept_new_data=False,
        )
    old_inputs = existing.get("inputs")
    old_outputs = existing.get("outputs")
    if not isinstance(old_inputs, dict) or not isinstance(old_outputs, dict):
        raise ExtractError("manifest inputs or outputs are missing")
    _pin_record("lola_rdr_csv", lola, old_inputs.get("lola_rdr_csv"), accept_new_data=False)
    _pin_record("coarse_dem", coarse, old_inputs.get("coarse_dem"), accept_new_data=False)
    _pin_record(
        "kaguya comparison",
        kaguya_comparison,
        existing.get("kaguya_comparison"),
        accept_new_data=False,
    )
    old_edrs = {
        item.get("product_id"): item
        for item in old_inputs.get("raw_edrs", [])
        if isinstance(item, dict)
    }
    for record in edrs:
        _pin_record(
            f"raw {record['product_id']}",
            record,
            old_edrs.get(record["product_id"]),
            accept_new_data=accept_new_data,
        )
    for key, record in outputs.items():
        _pin_record(f"output {key}", record, old_outputs.get(key), accept_new_data=accept_new_data)
    inputs = manifest.get("inputs")
    if not isinstance(inputs, dict):
        raise ExtractError("manifest inputs are missing")
    inputs["coarse_dem"] = coarse
    manifest["outputs"] = outputs
    manifest["spice"] = spice
    manifest["kaguya_comparison"] = kaguya_comparison
    write_csv(csv_path, rows)
    write_json(json_path, manifest)


def _pin_record(kind: str, new: dict[str, object], old: object, *, accept_new_data: bool) -> None:
    recorded = None
    if isinstance(old, dict):
        value = old.get("sha256")
        if isinstance(value, str) and value:
            recorded = value
        old_path = old.get("path")
        new_path = new.get("path")
        if isinstance(old_path, str) and old_path != new_path:
            raise ExtractError(f"{kind} path {new_path} does not match the manifest path {old_path}")
    if recorded is None:
        raise ExtractError(f"{kind} has no SHA-256 in the manifest")
    try:
        require_pin(kind, str(new["sha256"]), recorded, accept_new_data=accept_new_data)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc


def _kernel_digests() -> dict[str, tuple[str, int]]:
    found: dict[str, tuple[str, int]] = {}
    for spec in KERNELS:
        try:
            size = file_size(spec.path)
        except IntegrityError as exc:
            raise ExtractError(str(exc)) from exc
        found[spec.name] = (sha256_file(spec.path), size)
    return found


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Measure the Pauli NAC pilot. Compare hashes with the manifest before writing."
    )
    parser.add_argument(
        "--accept-new-data",
        action="store_true",
        help=(
            "Record a different SHA-256 for a raw NAC image and for derived stereo outputs. "
            "SPICE kernel records, including the shape model, are never rewritten. "
            "A kernel, LOLA CSV, coarse DEM, or Kaguya comparison mismatch still fails. "
            "A missing file or manifest entry still fails."
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    json_path = ROOT / "data" / "pauli_nac_manifest_v1.json"
    csv_path = ROOT / "data" / "pauli_nac_pilot_v1.csv"
    try:
        existing = verify_manifest(
            json_path,
            accept_new_data=args.accept_new_data,
            include_outputs=True,
            include_kaguya=True,
            root=ROOT,
        )
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc
    _require_science()
    versions = check_versions()
    elev, info = load_raster(ALIGNED_DEM)
    ie, ie_info = load_raster(ALIGNED_IE)
    if (info["width"], info["height"], info["origin_x"], info["posting_x"], info["origin_y"], info["posting_y"]) != (
        ie_info["width"],
        ie_info["height"],
        ie_info["origin_x"],
        ie_info["posting_x"],
        ie_info["origin_y"],
        ie_info["posting_y"],
    ):
        raise ExtractError("DEM and intersection-error grids differ")
    if float(info["posting_x"]) != POSTING_M or float(info["posting_y"]) != -POSTING_M:
        raise ExtractError(f"posting is {info['posting_x']}, {info['posting_y']}")
    proj = projection_parameters(str(info["projection"]))
    if proj["lat0_deg"] != -44.1 or proj["lon0_deg"] != 137.2 or proj["radius_m"] != 1_737_400.0:
        raise ExtractError(f"unexpected projection parameters {proj}")
    valid = valid_mask(elev, float(info["nodata"]))
    ie_valid = valid_mask(ie, float(ie_info["nodata"]))
    x_centers, y_centers = pixel_centers(info)
    xx, yy = np.meshgrid(x_centers, y_centers)
    radius_sq = xx * xx + yy * yy
    baseline_m = 2.0 * POSTING_M
    slope, residual = slope_and_highpass(elev, valid, baseline_m)

    rows: list[dict[str, str]] = []
    add_rows(
        rows,
        "definition",
        "",
        [
            ("disk_radius_m", "500", "m", "assumption", "scored disk; not a published Starship ellipse"),
            ("search_radius_m", "1000", "m", "calculated", "DEC-005 maximum baseline"),
            ("lattice_spacing_m", "250", "m", "assumption", "square lattice"),
            ("lattice_count", str(len(lattice_offsets(SEARCH_RADIUS_M, LATTICE_SPACING_M))), "1", "calculated", "centers inside 1 km"),
            ("slope_limit_deg_5", "5", "deg", "assumption", "limit inside terrain access"),
            ("slope_limit_deg_10", "10", "deg", "assumption", "reported only"),
            ("slope_limit_deg_15", "15", "deg", "planning estimate", "Le Conte et al. 2023, arXiv:2307.11616, rover incline"),
            ("roughness_limit_m", "20", "m", "planning estimate", "same paper, 200 m scale, applied to the 1000 m disk diameter"),
            ("posting_m", "3.0", "m", "measured", "aligned DEM geotransform"),
            ("slope_baseline_m", "6.0", "m", "calculated", "two postings, equal east and north on the stereographic grid"),
            ("highpass_window_px", "3", "pixel", "calculated", "3x3 neighborhood including the center"),
            ("highpass_window_m", "9.0", "m", "calculated", "3 postings of 3.0 m"),
            ("highpass_definition", "center_minus_3x3_mean", "1", "calculated", "residual is the center minus the mean of the 3x3 window"),
        ],
    )
    add_rows(
        rows,
        "raster",
        "",
        [
            ("width_px", str(info["width"]), "pixel", "measured", ""),
            ("height_px", str(info["height"]), "pixel", "measured", ""),
            ("origin_x_m", f6(float(info["origin_x"])), "m", "measured", "upper-left corner of the upper-left pixel"),
            ("origin_y_m", f6(float(info["origin_y"])), "m", "measured", "upper-left corner of the upper-left pixel"),
            ("posting_x_m", f6(float(info["posting_x"])), "m", "measured", ""),
            ("posting_y_m", f6(float(info["posting_y"])), "m", "measured", "negative because row increases south"),
            ("nodata", f6(float(info["nodata"])), "m", "measured", ""),
            ("proj_lat0_deg", f6(proj["lat0_deg"]), "deg", "measured", "latitude of origin"),
            ("proj_lon0_deg", f6(proj["lon0_deg"]), "deg", "measured", "central meridian"),
            ("proj_radius_m", f"{proj['radius_m']:.1f}", "m", "measured", "MOON spheroid"),
            (
                "east_edge_center_m",
                f"{float(info['origin_x']) + (int(info['width']) - 0.5) * float(info['posting_x']):.1f}",
                "m",
                "calculated",
                "easting of the easternmost pixel centre",
            ),
            ("ie_valid_equals_dem_valid", "1" if bool(np.array_equal(valid, ie_valid)) else "0", "1", "calculated", ""),
        ],
    )

    coverage_specs = (("overall", None), ("r500", 500.0), ("r1000", 1000.0), ("r1500", 1500.0), ("r2000", 2000.0))
    for disk_id, radius in coverage_specs:
        if radius is None:
            posted = np.ones(valid.shape, dtype=bool)
            outside = 0
        else:
            posted = radius_sq <= radius * radius + 1e-6
            outside = off_raster_count(x_centers, y_centers, radius, int(info["height"]), int(info["width"]))
        posted_count = int(posted.sum())
        valid_count = int((posted & valid).sum())
        fraction = valid_count / posted_count
        full_count = posted_count + outside
        full_fraction = valid_count / full_count
        add_rows(
            rows,
            "coverage",
            disk_id,
            [
                ("posted_pixel_count", str(posted_count), "pixel", "measured", "DEM pixels whose centers lie in the region"),
                ("valid_count", str(valid_count), "pixel", "measured", ""),
                ("posted_fraction", f"{fraction:.8f}", "1", "calculated", "valid_count / posted_pixel_count"),
                ("off_raster_grid_count", str(outside), "pixel", "calculated", "same 3 m phase, inside the radius, outside the raster"),
                (
                    "full_area_count",
                    str(full_count),
                    "pixel",
                    "calculated",
                    "posted_pixel_count + off_raster_grid_count; off-raster locations count as uncovered",
                ),
                (
                    "full_area_fraction",
                    f"{full_fraction:.8f}",
                    "1",
                    "calculated",
                    "valid_count / (posted_pixel_count + off_raster_grid_count)",
                ),
            ],
        )

    ie_specs = (("all", None), ("r1500", 1500.0), ("r500", 500.0))
    for disk_id, radius in ie_specs:
        mask = ie_valid if radius is None else ie_valid & (radius_sq <= radius * radius + 1e-6)
        stats = distribution(ie[mask])
        add_rows(
            rows,
            "intersection_error",
            disk_id,
            [(key, value, "m" if key != "count" else "1", "calculated", "ASP intersection error") for key, value in stats.items()],
        )

    sldem_east, sldem_north = sldem_best_center()
    by_center: dict[tuple[float, float], dict[str, str | int]] = {}
    lattice_records: list[dict[str, str | int]] = []
    for east, north in lattice_offsets(SEARCH_RADIUS_M, LATTICE_SPACING_M):
        record = disk_record(east, north, xx, yy, elev, valid, slope, residual)
        by_center[(east, north)] = record
        lattice_records.append(record)
    best = choose_best(lattice_records)
    ordered = (
        ("centred", by_center[(0.0, 0.0)]),
        ("nac_best", best),
        ("sldem_best", by_center[(sldem_east, sldem_north)]),
        ("kaguya_best", by_center[(KAGUYA_BEST_EAST_M, KAGUYA_BEST_NORTH_M)]),
    )
    quantity_units = {
        "east_m": "m",
        "north_m": "m",
        "offset_m": "m",
        "bearing_deg": "deg",
        "pixel_count": "pixel",
        "valid_elev_count": "pixel",
        "valid_slope_count": "pixel",
        "mean_slope_deg": "deg",
        "slope_p50_deg": "deg",
        "slope_p90_deg": "deg",
        "slope_p95_deg": "deg",
        "slope_p99_deg": "deg",
        "slope_max_deg": "deg",
        "frac_le_5": "1",
        "frac_le_10": "1",
        "frac_le_15": "1",
        "roughness_m": "m",
        "slope_score_5": "1",
        "slope_score_10": "1",
        "slope_score_15": "1",
        "rough_score": "1",
        "access_5": "1",
        "access_10": "1",
        "access_15": "1",
        "hp_count": "pixel",
        "hp_rms_m": "m",
        "hp_p99_abs_m": "m",
        "hp_max_abs_m": "m",
        "hp_frac_gt_0_5": "1",
        "hp_frac_gt_1_0": "1",
    }
    for disk_id, record in ordered:
        add_rows(
            rows,
            "disk",
            disk_id,
            [
                (quantity, str(record[quantity]), unit, "calculated", "")
                for quantity, unit in quantity_units.items()
            ],
        )

    logs = sorted((RUN / "align").glob("run-log-pc_align-*.txt"))
    if len(logs) != 1:
        raise ExtractError(f"expected one pc_align log, found {len(logs)}")
    align = parse_pc_align(logs[0])
    add_rows(
        rows,
        "pc_align",
        "",
        [
            (key, value, "m" if key != "n_overlap" else "1", "measured", "pc_align log")
            for key, value in align.items()
        ],
    )
    ba_logs = sorted((RUN / "ba").glob("run-log-bundle_adjust-*.txt"))
    if len(ba_logs) != 1:
        raise ExtractError(f"expected one bundle_adjust log, found {len(ba_logs)}")
    bundle = parse_bundle_adjust(ba_logs[0], RUN / "ba" / "run-final_residuals_stats.txt")
    add_rows(
        rows,
        "bundle_adjust",
        "",
        [(key, value, "1", "measured", "bundle_adjust log or final residual stats") for key, value in bundle.items()],
    )
    add_rows(rows, "kaguya", "kaguya_best", kaguya_rows())

    edrs = []
    for product_id in sorted(PDS_URLS):
        path = RAW_DIR / f"{product_id}.IMG"
        label = read_edr_label(path)
        record_bytes = int(label["RECORD_BYTES"])
        file_records = int(label["FILE_RECORDS"])
        expected = record_bytes * file_records
        if path.stat().st_size != expected:
            raise ExtractError(f"{product_id} bytes {path.stat().st_size} do not match the label {expected}")
        edrs.append(
            file_record(
                path,
                product_id=product_id,
                pds_url=PDS_URLS[product_id],
                resolved_pds_url=RESOLVED_PDS_URLS[product_id],
                data_set_id=label.get("DATA_SET_ID", ""),
                start_time=label.get("START_TIME", ""),
                stop_time=label.get("STOP_TIME", ""),
                orbit_number=int(label["ORBIT_NUMBER"]),
                frame_id=label.get("FRAME_ID", ""),
                product_version_id=label.get("PRODUCT_VERSION_ID", ""),
                crosstrack_summing=int(label["CROSSTRACK_SUMMING"]),
                label_bytes=expected,
            )
        )

    lola = lola_table()
    # Drop the internal check field from the manifest.
    lola.pop("unused_label_rows_field", None)
    driver = original_run(ORIGINAL_RUN_LOG)
    preserved_run = existing.get("original_run")
    if not isinstance(preserved_run, dict) or not isinstance(preserved_run.get("superseded_pc_align"), dict):
        raise ExtractError("manifest is missing original_run.superseded_pc_align")
    driver["superseded_pc_align"] = json.loads(json.dumps(preserved_run["superseded_pc_align"]))
    alignment = corrected_alignment(RUN)
    digests = _kernel_digests()
    kaguya_path = ROOT / KAGUYA_REL
    try:
        kaguya_bytes = file_size(kaguya_path)
    except IntegrityError as exc:
        raise ExtractError(str(exc)) from exc
    kaguya_comparison = {
        "source": KAGUYA_REL.as_posix(),
        "site_id": "PAULI",
        "role": "historical snapshot from the separate Kaguya TC study",
        "value_class": "calculated",
        "bytes": kaguya_bytes,
        "sha256": sha256_file(kaguya_path),
        "sha256_class": "calculated",
    }
    coarse = file_record(COARSE_DEM, role="mapproject prior", name=COARSE_DEM.name)
    outputs = {
        "aligned_dem": file_record(ALIGNED_DEM, role="LOLA-aligned 3.0 m/px DEM"),
        "aligned_intersection_err": file_record(ALIGNED_IE, role="LOLA-aligned intersection error"),
        "raw_dem": file_record(RAW_DEM, role="unaligned 3.0 m/px DEM"),
        "raw_drg": file_record(RAW_DRG, role="unaligned 3.0 m/px orthoimage"),
    }
    manifest: dict[str, object] = {
        "schema": "pauli_nac_manifest_v1",
        "site_id": "PAULI",
        "dec012_ranking_modified": False,
        "ranking_note": "DEC-012 Variant A ranking of record is unchanged.",
        "software": {
            "asp": {
                "name": "NASA Ames Stereo Pipeline",
                "version": "3.8.0",
                "build_id": "25b02489d",
                "build_date": "2026-12-19",
                "vision_workbench": "3.8.0",
                "vision_workbench_build_id": versions["vision_workbench_build_id"],
            },
            "isis": {
                "version": "2026.12.07",
                "build": "ngt3.8.0_linux_64_1",
                "isis_version_txt": versions["isis_version_txt"],
                "isis_release_date": versions["isis_release_date"],
            },
            "gdal": versions["gdal"],
            "python": versions["python"],
            "numpy": versions["numpy"],
        },
        "inputs": {
            "raw_edrs": edrs,
            "lola_rdr_csv": lola,
            "coarse_dem": None,
        },
        "outputs": {},
        "original_run": driver,
        "corrected_alignment": alignment,
        "external_run_dir": str(RUN),
    }
    commit_checked_manifest(
        existing,
        manifest,
        accept_new_data=args.accept_new_data,
        digests=digests,
        edrs=edrs,
        lola=lola,
        coarse=coarse,
        outputs=outputs,
        kaguya_comparison=kaguya_comparison,
        rows=rows,
        csv_path=csv_path,
        json_path=json_path,
    )
    print(f"wrote {csv_path}")
    print(f"wrote {json_path}")
    print(f"nac_best {best['east_m']} {best['north_m']} access_5 {best['access_5']} slope {best['mean_slope_deg']} rough {best['roughness_m']}")
    for disk_id, record in ordered:
        print(
            f"{disk_id} slope {record['mean_slope_deg']} p50 {record['slope_p50_deg']} "
            f"rough {record['roughness_m']} access5 {record['access_5']} hp_rms {record['hp_rms_m']}"
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ExtractError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
