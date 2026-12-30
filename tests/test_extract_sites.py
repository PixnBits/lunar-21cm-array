"""Offline tests for SLDEM2015 site extraction and the committed v1 outputs."""

from __future__ import annotations

import array
import csv
import json
import math
from pathlib import Path

import pytest

from sim.extract_sites import (
    BODY_RADIUS_KM,
    CHANGE4_LAT_DEG,
    CHANGE4_LON_DEG,
    CHANGE4_PUBLISHED_ELEVATION_M,
    CHANGE4_TOLERANCE_M,
    ElevationWindow,
    ExtractError,
    IMAGE_URL,
    PRODUCT_ID,
    PRODUCT_VERSION,
    SHIELD_BOUNDARY_DEG,
    confirm_label,
    continuous_pixel_index,
    great_circle_distance_km,
    mean_slope_and_roughness,
    pearson_correlation,
    pixel_center,
    rf_quiet_proxy_from_theta,
    roughness_m_at,
    slope_deg_at,
    starship_access_score,
    theta_sub_earth_deg,
    validate_elevations_km,
    write_ranking_files,
)
from sim.site_fom import DEFAULT_WEIGHTS

REPO_ROOT = Path(__file__).resolve().parents[1]
SITES_CSV = REPO_ROOT / "data" / "candidate_sites_v1.csv"
SOURCES_CSV = REPO_ROOT / "data" / "candidate_sources_v1.csv"
MANIFEST_PATH = REPO_ROOT / "data" / "extraction_manifest_v1.json"
FOOTPRINT_CSV = REPO_ROOT / "data" / "footprint_check_v1.csv"
RANKING_MD = REPO_ROOT / "results" / "ranking_v1.md"
RANKING_CSV = REPO_ROOT / "results" / "ranking_v1.csv"

PUBLISHED = (
    ("PAULI", "Pauli", "1", "-44.1", "137.2"),
    ("ISAEV", "Isaev", "1", "-17.5", "147.9"),
    ("CROCCO", "Crocco", "1", "-46.9", "150.3"),
    ("KOHLSCHUTTER", "Kohlschütter", "1", "13.8", "153.8"),
    ("VAN_DE_GRAAFF", "van de Graaff", "1", "-25.3", "173.6"),
    ("LACUS_LUXURIAE", "Lacus Luxuriae", "1", "19.1", "175.3"),
    ("VON_KARMAN", "Von Kármán", "1", "-45.9", "177.53"),
    ("UNNAMED_SMALL_CRATER", "Unnamed Small Crater", "1", "23.5", "181.1"),
    ("TSIOLKOVSKY", "Tsiolkovsky", "2", "-22.3", "128.8"),
    ("MARE_MOSCOVIENSE", "Mare Muscoviense", "2", "27.7", "151.6"),
    ("THOMSON_MARE_INGENII", "Thomson/Mare Ingenii", "2", "-33.2", "167.4"),
    ("LEIBNITZ", "Leibnitz", "2", "-35.8", "179.1"),
    ("SOUTHERN_APOLLO", "Southern Apollo", "2", "-41.7", "204.0"),
)

# Reviewed SLDEM2015 extract at the 7 km footprint, four-decimal text.
TERRAIN = {
    "PAULI": ("0.3575", "1.2469"),
    "ISAEV": ("0.6279", "1.6527"),
    "CROCCO": ("1.4603", "4.3642"),
    "KOHLSCHUTTER": ("1.4426", "3.6181"),
    "VAN_DE_GRAAFF": ("0.8258", "2.3614"),
    "LACUS_LUXURIAE": ("0.9152", "3.2528"),
    "VON_KARMAN": ("0.6754", "2.5412"),
    "UNNAMED_SMALL_CRATER": ("8.3103", "9.7795"),
    "TSIOLKOVSKY": ("0.4580", "1.8316"),
    "MARE_MOSCOVIENSE": ("0.3528", "1.4373"),
    "THOMSON_MARE_INGENII": ("0.4344", "1.6279"),
    "LEIBNITZ": ("0.4636", "1.7539"),
    "SOUTHERN_APOLLO": ("1.1640", "4.3631"),
}


def _plane(i: int, j: int) -> float:
    return 3.0 * (i * 250.0) - 4.0 * (j * 250.0)


def test_tilted_plane_has_expected_slope_and_zero_roughness() -> None:
    elevation = {
        (i, j): _plane(i, j)
        for i in range(-4, 5)
        for j in range(-4, 5)
    }
    expected = math.degrees(math.atan(5.0))
    assert slope_deg_at(0, 0, elevation) == pytest.approx(expected)
    assert roughness_m_at(0, 0, elevation) == pytest.approx(0.0, abs=1e-9)
    mean_slope, mean_rough = mean_slope_and_roughness([(0, 0), (1, -1), (2, 2)], elevation)
    assert mean_slope == pytest.approx(expected)
    assert mean_rough == pytest.approx(0.0, abs=1e-6)


def test_index_product_residual_has_rms_two() -> None:
    elevation = {
        (a, b): float(a * b)
        for a in range(-2, 3)
        for b in range(-2, 3)
    }
    assert roughness_m_at(0, 0, elevation) == pytest.approx(2.0)


def test_pixel_center_round_trips_and_change4_lies_in_its_window() -> None:
    lat, lon = pixel_center(0, 0)
    assert lat == pytest.approx(60.0 - 0.5 / 128.0)
    assert lon == pytest.approx(0.5 / 128.0)
    row, col = continuous_pixel_index(lat, lon)
    assert row == pytest.approx(0.0)
    assert col == pytest.approx(0.0)

    lat, lon = pixel_center(13497, 22730)
    row, col = continuous_pixel_index(lat, lon)
    assert row == pytest.approx(13497.0)
    assert col == pytest.approx(22730.0)

    wrapped_row, wrapped_col = continuous_pixel_index(0.0, 360.0)
    base_row, base_col = continuous_pixel_index(0.0, 0.0)
    assert wrapped_row == pytest.approx(base_row)
    assert wrapped_col == pytest.approx(base_col)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    change4 = manifest["change4"]
    row_f, col_f = continuous_pixel_index(CHANGE4_LAT_DEG, CHANGE4_LON_DEG)
    assert change4["row_start"] <= math.floor(row_f) <= change4["row_end"] - 1
    assert change4["col_start"] <= math.floor(col_f) <= change4["col_end"] - 1


def test_bilinear_center_midpoint_and_plane() -> None:
    values = array.array("f", [0.0] * 9)
    samples = {
        (10, 20): 1.0,
        (10, 21): 3.0,
        (10, 22): 1.0,
        (11, 20): 5.0,
        (11, 21): 9.0,
        (11, 22): 1.0,
        (12, 20): 1.0,
        (12, 21): 1.0,
        (12, 22): 1.0,
    }
    for (row, col), km in samples.items():
        values[(row - 10) * 3 + (col - 20)] = km
    window = ElevationWindow(10, 12, 20, 22, values)

    lat, lon = pixel_center(10, 20)
    assert window.sample_m(lat, lon) == pytest.approx(1000.0)

    _lat, lon_20 = pixel_center(10, 20)
    lat_10, lon_21 = pixel_center(10, 21)
    assert window.sample_m(lat_10, 0.5 * (lon_20 + lon_21)) == pytest.approx(2000.0)

    def z_km(row_f: float, col_f: float) -> float:
        return 0.25 * row_f + 0.5 * col_f

    span = array.array("f", [0.0] * 16)
    for row in range(100, 104):
        for col in range(200, 204):
            span[(row - 100) * 4 + (col - 200)] = z_km(row, col)
    plane = ElevationWindow(100, 103, 200, 203, span)
    row_f, col_f = 100.25, 200.5
    lat = 60.0 - (row_f + 0.5) / 128.0
    lon = (col_f + 0.5) / 128.0
    assert plane.sample_m(lat, lon) == pytest.approx(z_km(row_f, col_f) * 1000.0)

    with pytest.raises(ExtractError):
        window.sample_m(*pixel_center(0, 0))


def test_elevation_range_check_rejects_nonfinite_and_out_of_range() -> None:
    validate_elevations_km(
        array.array("f", [0.0, -1.5, 2.0]),
        minimum_km=-8.717,
        maximum_km=10.778,
    )
    with pytest.raises(ExtractError):
        validate_elevations_km(
            array.array("f", [float("nan")]),
            minimum_km=-8.717,
            maximum_km=10.778,
        )
    with pytest.raises(ExtractError):
        validate_elevations_km(
            array.array("f", [11.0]),
            minimum_km=-8.717,
            maximum_km=10.778,
        )


def test_confirm_label_accepts_sldem_and_rejects_a_different_product() -> None:
    label = confirm_label(_synthetic_label())
    assert label.product_id == PRODUCT_ID
    assert label.version == PRODUCT_VERSION
    assert label.lines == 15360
    assert label.samples == 46080
    assert label.map_scale_km_per_pix == pytest.approx(0.236901)
    broken = _synthetic_label().replace(PRODUCT_ID, "OTHER_PRODUCT")
    with pytest.raises(ExtractError):
        confirm_label(broken)


def test_default_weights_are_unchanged() -> None:
    assert DEFAULT_WEIGHTS == {
        "rf_quiet_proxy": 0.40,
        "mean_slope_deg": 0.25,
        "roughness_m": 0.15,
        "starship_access_score": 0.20,
    }


def test_committed_sites_match_published_coordinates_and_proxies() -> None:
    with SOURCES_CSV.open(newline="", encoding="utf-8") as handle:
        sources = list(csv.DictReader(handle))
    with SITES_CSV.open(newline="", encoding="utf-8") as handle:
        sites = list(csv.DictReader(handle))
    assert len(sources) == 13
    assert [(row["site_id"], row["lat_deg"], row["lon_deg"]) for row in sources] == [
        (site_id, lat, lon) for site_id, _name, _tier, lat, lon in PUBLISHED
    ]
    assert [(row["site_id"], row["source_name"], row["farview_tier"]) for row in sources] == [
        (site_id, name, tier) for site_id, name, tier, _lat, _lon in PUBLISHED
    ]
    assert [row["site_id"] for row in sites] == [site_id for site_id, *_rest in PUBLISHED]

    rf_values: list[float] = []
    access_values: list[float] = []
    for published, row in zip(PUBLISHED, sites):
        site_id, _name, _tier, lat_text, lon_text = published
        assert row["lat_deg"] == lat_text
        assert row["lon_deg"] == lon_text
        assert (row["mean_slope_deg"], row["roughness_m"]) == TERRAIN[site_id]
        lat = float(lat_text)
        lon = float(lon_text)
        theta = theta_sub_earth_deg(lat, lon)
        assert theta > SHIELD_BOUNDARY_DEG
        assert 90.0 < lon < 270.0
        slope = float(row["mean_slope_deg"])
        rough = float(row["roughness_m"])
        assert 0.0 < slope < 30.0
        assert 0.0 < rough < 50.0
        assert row["rf_quiet_proxy"] == f"{rf_quiet_proxy_from_theta(theta):.4f}"
        assert row["starship_access_score"] == f"{starship_access_score(lat):.4f}"
        rf_values.append(float(row["rf_quiet_proxy"]))
        access_values.append(float(row["starship_access_score"]))

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["product_id"] == PRODUCT_ID
    assert manifest["version"] == PRODUCT_VERSION
    assert manifest["url"] == IMAGE_URL
    assert manifest["image_bytes"] == 2_831_155_200
    assert manifest["map_scale_m_per_pix"] == pytest.approx(236.901)
    assert manifest["candidate_count"] == 13
    rf_corr = pearson_correlation(rf_values, access_values)
    slope_values = [float(row["mean_slope_deg"]) for row in sites]
    rough_values = [float(row["roughness_m"]) for row in sites]
    terrain_corr = pearson_correlation(slope_values, rough_values)
    assert manifest["rf_quiet_proxy_starship_access_pearson_r"] == float(f"{rf_corr:.10f}")
    assert manifest["mean_slope_roughness_pearson_r"] == float(f"{terrain_corr:.10f}")
    assert round(rf_corr, 4) == 0.6665
    assert round(terrain_corr, 4) == 0.9474


def test_change4_check_and_von_karman_distance() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    change4 = manifest["change4"]
    assert change4["lat_deg"] == CHANGE4_LAT_DEG
    assert change4["lon_deg"] == CHANGE4_LON_DEG
    assert change4["elevation_m"] == -5926.74
    assert change4["published_elevation_m"] == CHANGE4_PUBLISHED_ELEVATION_M
    assert abs(change4["elevation_m"] - CHANGE4_PUBLISHED_ELEVATION_M) <= CHANGE4_TOLERANCE_M
    assert len(change4["sha256"]) == 64
    distance_km = great_circle_distance_km(-45.9, 177.53, CHANGE4_LAT_DEG, CHANGE4_LON_DEG)
    assert distance_km == pytest.approx(13.51747, abs=1e-4)
    assert round(distance_km, 2) == 13.52
    assert manifest["sites"][0]["node_counts"] == [
        {"node_count": 1257, "radius_km": 5.0},
        {"node_count": 2453, "radius_km": 7.0},
        {"node_count": 5025, "radius_km": 10.0},
    ]
    assert all(len(site["sha256"]) == 64 for site in manifest["sites"])
    _assert_manifest_has_no_local_paths_or_timestamps(manifest)


def test_footprints_keep_site_order_and_proxies() -> None:
    with SITES_CSV.open(newline="", encoding="utf-8") as handle:
        sites = list(csv.DictReader(handle))
    with FOOTPRINT_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_radius: dict[str, list[dict[str, str]]] = {"5.0": [], "10.0": []}
    for row in rows:
        assert row["radius_km"] in by_radius
        by_radius[row["radius_km"]].append(row)
    expected_ids = [row["site_id"] for row in sites]
    for radius_rows in by_radius.values():
        assert [row["site_id"] for row in radius_rows] == expected_ids
        for site, footprint in zip(sites, radius_rows):
            assert footprint["lat_deg"] == site["lat_deg"]
            assert footprint["lon_deg"] == site["lon_deg"]
            assert footprint["rf_quiet_proxy"] == site["rf_quiet_proxy"]
            assert footprint["starship_access_score"] == site["starship_access_score"]
            assert 0.0 < float(footprint["mean_slope_deg"]) < 30.0
            assert 0.0 < float(footprint["roughness_m"]) < 50.0


def test_committed_ranking_matches_regeneration(tmp_path: Path) -> None:
    markdown = tmp_path / "ranking.md"
    csv_path = tmp_path / "ranking.csv"
    write_ranking_files(SITES_CSV, markdown, csv_path)
    assert markdown.read_text(encoding="utf-8") == RANKING_MD.read_text(encoding="utf-8")
    assert csv_path.read_bytes() == RANKING_CSV.read_bytes()


def _assert_manifest_has_no_local_paths_or_timestamps(value: object) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            lowered = key.lower()
            assert "time" not in lowered
            assert "path" not in lowered
            _assert_manifest_has_no_local_paths_or_timestamps(item)
    elif isinstance(value, list):
        for item in value:
            _assert_manifest_has_no_local_paths_or_timestamps(item)
    elif isinstance(value, str):
        assert not value.startswith("/")


def _synthetic_label() -> str:
    return """
PDS_VERSION_ID = PDS3
PRODUCT_ID = SLDEM2015_128_60S_60N_000_360_FLOAT
PRODUCT_VERSION_ID = V2.0
DATA_SET_ID = LRO-L-LOLA-4-GDR-V1.0
OBJECT = UNCOMPRESSED_FILE
RECORD_BYTES = 184320
FILE_RECORDS = 15360
END_OBJECT = UNCOMPRESSED_FILE
OBJECT = IMAGE
LINES = 15360
LINE_SAMPLES = 46080
SAMPLE_TYPE = PC_REAL
SAMPLE_BITS = 32
SCALING_FACTOR = 1.0
OFFSET = 1737.4 <KM>
UNIT = KILOMETER
MINIMUM = -8.717
MAXIMUM = 10.778
END_OBJECT = IMAGE
OBJECT = IMAGE_MAP_PROJECTION
MAP_RESOLUTION = 128.0
MAP_SCALE = 0.236901
A_AXIS_RADIUS = 1737.4
MAP_PROJECTION_TYPE = "SIMPLE CYLINDRICAL"
LINE_PROJECTION_OFFSET = 7679.5
SAMPLE_PROJECTION_OFFSET = 23039.5
END_OBJECT = IMAGE_MAP_PROJECTION
END
"""
