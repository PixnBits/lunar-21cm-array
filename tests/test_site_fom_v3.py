"""Offline checks for the proposed v3 site figure of merit."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import pytest

from sim.extract_sites import theta_sub_earth_deg
from sim.site_fom import Site, load_sites
from sim.site_fom_v3 import (
    CHANGE4_LAT_DEG,
    CHANGE4_LON_DEG,
    DIAGNOSTIC_LATTICE_SPACING_M,
    DIAGNOSTIC_SEARCH_RADIUS_M,
    DISK_RADIUS_M,
    FOOTPRINT_LATTICE_SPACING_M,
    FOOTPRINT_RADIUS_M,
    MAG_DAT_SHA256,
    MAG_F_MAX_NT,
    MAG_LBL_SHA256,
    RESULT_COLUMNS,
    SENSITIVITY_COLUMNS,
    SLOPE_LIMIT_DEG,
    PatchScore,
    SiteRecord,
    TileGeometry,
    _csv_text,
    baseline_weight_values,
    build_study,
    component_scores,
    disk_metrics,
    lattice_offsets,
    load_study,
    local_en_m,
    magnetic_score,
    ns_baseline_m,
    pixels_in_disk,
    plane_rms_m,
    rank_records,
    render_doc,
    render_results_md,
    result_rows,
    sample_bilinear_f,
    screen_keeps,
    search_patches,
    sensitivity_rows,
    slope_deg_at,
    tile_id_for,
    window_bounds,
    MagneticGrid,
    nearest_magnetic_cell,
)

REPO = Path(__file__).resolve().parents[1]

# SHA-256 of docs/decision-log.md before DEC-012 was appended.
_DECISION_LOG_BEFORE_DEC012 = "a77ddd3dc19ddcc63b7789234eb8a603869662df54b12bcade500b9b22847b8e"

_PROTECTED = {
    "results/ranking_adopted.csv": "907eb9b1403f4cc8c6cf41b0c86566c8d71872d58a3608f94568f78a76d609eb",
    "results/ranking_adopted.md": "3342c898f1092153ad974d2c974d60b39287f44437ded48ad7f757a558dcf4b5",
    "results/ranking_v1.md": "5eb3c85e14c2c02101b49cdc25a3c90fedaa061d6cfa1078340ee605875dd246",
    "results/sensitivity_v1.md": "ca716475ecf5403d97904586776fe660e428d9e054bc31e81d22d6e664f933cb",
    "docs/site-ranking-v2.md": "30fbc466dd8e89b963228235f7a43a834ed82bae122660f2af96c263ed2c751a",
    "docs/site-candidates-v1.md": "a1f8a499d7625a872d79e2d8e81720ba5fe322eb5f3914f731a76e8ad3904728",
    "data/candidate_sites_v1.csv": "2c452058c283275c714c14f4ddcea948c5b1aa4dd9e61e80dd6c7a83bab0fead",
}

_TILES = {
    "PAULI": "sldem2015_512_60s_30s_135_180_float",
    "ISAEV": "sldem2015_512_30s_00s_135_180_float",
    "CROCCO": "sldem2015_512_60s_30s_135_180_float",
    "KOHLSCHUTTER": "sldem2015_512_00n_30n_135_180_float",
    "VAN_DE_GRAAFF": "sldem2015_512_30s_00s_135_180_float",
    "LACUS_LUXURIAE": "sldem2015_512_00n_30n_135_180_float",
    "VON_KARMAN": "sldem2015_512_60s_30s_135_180_float",
    "UNNAMED_SMALL_CRATER": "sldem2015_512_00n_30n_180_225_float",
    "TSIOLKOVSKY": "sldem2015_512_30s_00s_090_135_float",
    "MARE_MOSCOVIENSE": "sldem2015_512_00n_30n_135_180_float",
    "THOMSON_MARE_INGENII": "sldem2015_512_60s_30s_135_180_float",
    "LEIBNITZ": "sldem2015_512_60s_30s_135_180_float",
    "SOUTHERN_APOLLO": "sldem2015_512_60s_30s_180_225_float",
}


def _equator_tile() -> TileGeometry:
    return TileGeometry(
        tile_id="synthetic",
        ppd=512.0,
        radius_m=1_737_400.0,
        center_lat_deg=0.0,
        center_lon_deg=180.0,
        line_offset=-0.5,
        sample_offset=-0.5,
        lines=15360,
        samples=23040,
        minimum_km=-10.0,
        maximum_km=10.0,
        map_scale_km=0.0592252938,
        minimum_lat_deg=-30.0,
        maximum_lat_deg=0.0,
        westernmost_deg=180.0,
        easternmost_deg=225.0,
    )


def _elevations(geo: TileGeometry, lat0: float, lon0: float, radius: float, z_of) -> dict[tuple[int, int], float]:
    pixels = pixels_in_disk(geo, lat0, lon0, radius)
    row0, row1, col0, col1 = window_bounds(pixels, lines=geo.lines, samples=geo.samples)
    elev: dict[tuple[int, int], float] = {}
    for row in range(row0, row1 + 1):
        for col in range(col0, col1 + 1):
            lat, lon = geo.pixel_center(row, col)
            elev[(row, col)] = z_of(lat, lon)
    return elev


def _patch(access: float) -> PatchScore:
    return PatchScore(
        offset_m=0.0,
        bearing_deg=0.0,
        east_m=0.0,
        north_m=0.0,
        pixel_count=200,
        mean_slope_deg=1.0,
        roughness_m=1.0,
        frac_le_5=1.0,
        frac_le_10=1.0,
        frac_le_15=1.0,
        access_5=access,
        access_10=access,
        access_15=access,
        slope_score_5=access,
        frac_score_5=access,
        rough_score_5=access,
    )


def _record(site: Site, access: float, b_nt: float = 1.0) -> SiteRecord:
    theta = theta_sub_earth_deg(site.lat_deg, site.lon_deg)
    patch = _patch(access)
    return SiteRecord(
        site=site,
        theta_deg=theta,
        kept=screen_keeps(theta),
        centred=patch,
        foot5=patch,
        foot10=patch,
        foot15=patch,
        diag5=patch,
        terrain_access_score=access,
        magnetic_flag="not_identified",
        b_nt=b_nt,
        b_nearest_nt=b_nt,
        nearest_lat_deg=0.0,
        nearest_lon_deg=0.0,
        b_sigma_nt=999.0,
    )


def test_change4_continuous_index() -> None:
    geo = TileGeometry(
        tile_id="sldem2015_512_60s_30s_135_180_float",
        ppd=512.0,
        radius_m=1_737_400.0,
        center_lat_deg=0.0,
        center_lon_deg=180.0,
        line_offset=-15360.5,
        sample_offset=23039.5,
        lines=15360,
        samples=23040,
        minimum_km=-7.91,
        maximum_km=5.679,
        map_scale_km=0.0592252938,
        minimum_lat_deg=-60.0,
        maximum_lat_deg=-30.0,
        westernmost_deg=135.0,
        easternmost_deg=180.0,
    )
    row, col = geo.continuous_index(CHANGE4_LAT_DEG, CHANGE4_LON_DEG)
    assert f"{row:.4f}" == "7913.0232"
    assert f"{col:.3f}" == "21804.812"


def test_tile_assignment_for_the_thirteen_sites() -> None:
    sites = load_sites(REPO / "data" / "candidate_sites_v1.csv")
    assert {site.site_id: tile_id_for(site.lat_deg, site.lon_deg) for site in sites} == _TILES


def test_component_scores_and_magnetic_anchor() -> None:
    slope, frac, rough, access = component_scores(0.0, 1.0, 0.0)
    assert (slope, frac, rough, access) == (1.0, 1.0, 1.0, 1.0)
    slope, frac, rough, access = component_scores(5.0, 0.0, 20.0)
    assert (slope, frac, rough, access) == (0.0, 0.0, 0.0, 0.0)
    _slope, _frac, _rough, access = component_scores(2.5, 0.5, 10.0)
    assert access == pytest.approx(0.5)
    _slope, _frac, _rough, access = component_scores(7.5, 0.5, 10.0, slope_limit_deg=15.0)
    assert access == pytest.approx(0.5)
    slope, frac, rough, access = component_scores(0.0, 0.0, 0.0)
    assert (slope, frac, rough, access) == (1.0, 0.0, 1.0, 1.0)
    assert magnetic_score(0.0) == 1.0
    assert magnetic_score(MAG_F_MAX_NT) == 0.0
    assert magnetic_score(MAG_F_MAX_NT + 5.0) == 0.0


def test_plane_rms_and_central_difference() -> None:
    assert plane_rms_m([(0.0, 0.0, 1.0), (1.0, 0.0, 4.0), (0.0, 1.0, 5.0), (2.0, 3.0, 1.0 + 3 * 2 + 4 * 3)]) == pytest.approx(0.0, abs=1e-9)
    with pytest.raises(Exception):
        plane_rms_m([(0.0, 0.0, 0.0), (1.0, 0.0, 1.0), (2.0, 0.0, 2.0)])
    ns = ns_baseline_m()
    half = math.tan(math.radians(10.0)) * ns / 2.0
    elev = {(0, 1): half, (0, -1): -half, (-1, 0): 0.0, (1, 0): 0.0}
    assert slope_deg_at(0, 0, elev, 0.0) == pytest.approx(10.0, abs=1e-9)


def test_flat_disk_and_north_ramp() -> None:
    geo = _equator_tile()
    lat0, lon0 = -0.02, 180.05
    flat = disk_metrics(geo, lat0, lon0, 100.0, _elevations(geo, lat0, lon0, 100.0, lambda _lat, _lon: 0.0))
    assert flat.pixel_count >= 3
    assert flat.mean_slope_deg == pytest.approx(0.0, abs=1e-8)
    assert flat.roughness_m == pytest.approx(0.0, abs=1e-8)
    assert flat.frac_le_limit == 1.0
    assert flat.frac_le_5 == 1.0
    assert flat.access_score == pytest.approx(1.0, abs=1e-8)

    def ramp(lat: float, _lon: float) -> float:
        return geo.radius_m * math.radians(lat - lat0) * math.tan(math.radians(10.0))

    tilted = disk_metrics(geo, lat0, lon0, 100.0, _elevations(geo, lat0, lon0, 100.0, ramp))
    assert tilted.mean_slope_deg == pytest.approx(10.0, abs=1e-6)
    assert tilted.roughness_m == pytest.approx(0.0, abs=1e-4)
    assert tilted.frac_le_5 == pytest.approx(0.0, abs=1e-8)
    assert tilted.frac_le_15 == pytest.approx(1.0, abs=1e-8)
    assert tilted.access_score == pytest.approx(0.5, abs=1e-5)
    tilted_15 = disk_metrics(
        geo, lat0, lon0, 100.0, _elevations(geo, lat0, lon0, 100.0, ramp), slope_limit_deg=15.0
    )
    assert tilted_15.access_score == pytest.approx((5.0 / 15.0 + 1.0) / 2.0, abs=1e-5)


def test_lattice_includes_the_origin_and_counts_the_footprint() -> None:
    offsets = lattice_offsets(FOOTPRINT_RADIUS_M, FOOTPRINT_LATTICE_SPACING_M)
    assert offsets[0] == (0.0, 0.0)
    assert len(offsets) == 49
    diagnostic = lattice_offsets(DIAGNOSTIC_SEARCH_RADIUS_M, DIAGNOSTIC_LATTICE_SPACING_M)
    assert diagnostic[0] == (0.0, 0.0)
    assert len(diagnostic) == 317
    assert offsets == tuple(sorted(offsets, key=lambda en: (math.hypot(en[0], en[1]), math.degrees(math.atan2(en[0], en[1])) % 360.0 if en != (0.0, 0.0) else 0.0, en[0], en[1])))


def test_best_patch_prefers_the_flat_offset() -> None:
    geo = _equator_tile()
    lat0, lon0 = -1.0, 181.0

    def z_of(lat: float, lon: float) -> float:
        east, _north = local_en_m(lat0, lon0, lat, lon, geo.radius_m)
        if east < 800.0:
            return (800.0 - east) * math.tan(math.radians(8.0))
        return 0.0

    elev = _elevations(geo, lat0, lon0, 2600.0, z_of)
    winners = search_patches(
        geo,
        lat0,
        lon0,
        elev,
        disk_radius_m=300.0,
        search_radius_m=2000.0,
        spacing_m=500.0,
    )
    best = winners[5.0]
    assert best.east_m == pytest.approx(1500.0)
    assert best.north_m == pytest.approx(0.0)
    assert best.offset_m == pytest.approx(1500.0)
    assert best.bearing_deg == pytest.approx(90.0)
    assert best.access_5 == pytest.approx(1.0)
    centred = disk_metrics(geo, lat0, lon0, 300.0, elev)
    assert centred.frac_le_5 < 1.0
    assert best.access_5 > centred.access_score


def test_baseline_weights_match_dec003() -> None:
    weights = baseline_weight_values()
    assert weights.is_baseline
    assert weights.magnetic == 0.0
    assert math.isclose(weights.slope, 0.25 / 0.60)
    assert math.isclose(weights.roughness, 0.15 / 0.60)
    assert math.isclose(weights.access, 0.20 / 0.60)
    assert math.isclose(weights.slope + weights.roughness + weights.access + weights.magnetic, 1.0)


def test_screen_drops_the_sub_earth_point() -> None:
    assert screen_keeps(115.0)
    assert not screen_keeps(114.0)
    kept = Site("KEPT", 0.0, 180.0, 1.0, 1.0, 0.5, 0.5)
    dropped = Site("DROP", 0.0, 0.0, 0.1, 0.1, 1.0, 1.0)
    ranked = rank_records([_record(kept, 0.2), _record(dropped, 1.0)], baseline_weight_values(), access_attr="A")
    assert [item.site_id for item in ranked] == ["KEPT"]


def test_latitude_proxy_matches_the_adopted_table() -> None:
    study, _manifest = load_study(REPO)
    with (REPO / "results" / "ranking_adopted.csv").open(newline="", encoding="utf-8") as handle:
        adopted = list(csv.DictReader(handle))
    got = {item.site_id: item for item in study.latitude_proxy}
    assert len(got) == len(adopted) == 13
    for row in adopted:
        item = got[row["site_id"]]
        assert item.rank == int(row["rank"])
        assert f"{item.fom:.6f}" == row["fom"]


def test_bilinear_and_nearest_cell_tie() -> None:
    total = []
    sigma = []
    for lat_i in range(179):
        lat = -89.0 + lat_i
        total.append(tuple(lat + 0.01 * (-179.5 + lon_i) for lon_i in range(360)))
        sigma.append(tuple(999.0 for _ in range(360)))
    grid = MagneticGrid(tuple(total), tuple(sigma), 0.0)
    assert sample_bilinear_f(grid, 0.0, 0.0) == pytest.approx(0.0, abs=1e-9)
    nearest_f, sig, lat_n, lon_n = nearest_magnetic_cell(grid, -17.5, 147.9)
    assert (lat_n, lon_n) == (-18.0, 147.5)
    assert sig == 999.0
    assert nearest_f == pytest.approx(-18.0 + 0.01 * 147.5)


def test_outputs_match_the_renderer_and_baseline_is_stable() -> None:
    study, manifest = load_study(REPO)
    assert (REPO / "results" / "site_fom_v3.md").read_text(encoding="utf-8") == render_results_md(study)
    assert (REPO / "docs" / "site-ranking-v3.md").read_text(encoding="utf-8") == render_doc(study, manifest)
    assert (REPO / "results" / "site_fom_v3.csv").read_text(encoding="utf-8") == _csv_text(RESULT_COLUMNS, result_rows(study))
    assert (REPO / "results" / "site_fom_v3_sensitivity.csv").read_text(encoding="utf-8") == _csv_text(
        SENSITIVITY_COLUMNS, sensitivity_rows(study)
    )
    baseline = [item for item in study.scenarios if item.is_baseline]
    assert len(baseline) == 2
    assert {item.access_kind for item in baseline} == {"A", "B"}
    assert all(item.slope_limit_deg == SLOPE_LIMIT_DEG for item in baseline)
    assert all(item.spearman_vs_baseline == pytest.approx(1.0) for item in baseline)
    for variant in ("A", "B"):
        weight_rows = [
            item
            for item in study.scenarios
            if item.access_kind == variant and item.slope_limit_deg == SLOPE_LIMIT_DEG
        ]
        assert len(weight_rows) == 35
    assert any(item.access_kind == "v2" for item in study.scenarios)
    assert any(item.access_kind == "centred" for item in study.scenarios)
    definition = manifest["access_definition"]
    assert definition["disk_radius_m"] == DISK_RADIUS_M
    assert definition["footprint_radius_m"] == FOOTPRINT_RADIUS_M
    assert definition["footprint_lattice_spacing_m"] == FOOTPRINT_LATTICE_SPACING_M
    assert definition["diagnostic_search_radius_m"] == DIAGNOSTIC_SEARCH_RADIUS_M
    assert definition["slope_limit_deg"] == SLOPE_LIMIT_DEG
    assert definition["fraction_in_score"] is False
    doc = (REPO / "docs" / "site-ranking-v3.md").read_text(encoding="utf-8")
    assert "open sub-decision" in doc
    assert "does not select" in doc
    assert "Proposed order" not in doc
    centred_fracs = [rec.centred.frac_le_5 for rec in study.records if rec.kept]
    assert centred_fracs
    assert not all(abs(value - 1.0) <= 1e-9 for value in centred_fracs)
    for rec in study.records:
        assert rec.foot5.access_5 + 1e-9 >= rec.centred.access_5
        assert rec.foot5.offset_m <= FOOTPRINT_RADIUS_M + 1e-6
        assert rec.diag5.offset_m <= DIAGNOSTIC_SEARCH_RADIUS_M + 1e-6
        blend = 0.5 * rec.site.starship_access_score + 0.5 * rec.terrain_access_score
        assert rec.variant_b_access() == pytest.approx(blend)
        scored = (rec.foot5.slope_score_5 + rec.foot5.rough_score_5) / 2.0
        assert rec.terrain_access_score == pytest.approx(round(scored, 6))
    magnetic = manifest["magnetic"]
    assert magnetic["data_sha256"] == MAG_DAT_SHA256
    assert magnetic["label_sha256"] == MAG_LBL_SHA256
    assert magnetic["f_max_nt"] == "24.42"
    change4 = manifest["change4"]
    assert change4["within_tolerance"] is True
    assert abs(float(change4["delta_m"])) <= 100.0


def test_prior_decisions_and_v1_outputs_are_unchanged() -> None:
    raw = (REPO / "docs" / "decision-log.md").read_bytes()
    marker = b"\n## DEC-012:"
    assert marker in raw
    prefix = raw.split(marker, 1)[0]
    assert hashlib.sha256(prefix).hexdigest() == _DECISION_LOG_BEFORE_DEC012
    assert b"**Status:** Proposed, awaiting N Oliver's acceptance" in raw.split(marker, 1)[1]
    for relative, digest in _PROTECTED.items():
        assert hashlib.sha256((REPO / relative).read_bytes()).hexdigest() == digest


def test_manifest_lists_only_pds_and_jaxa_urls() -> None:
    manifest = json.loads((REPO / "data" / "extraction_manifest_v3.json").read_text(encoding="utf-8"))
    blobs = json.dumps(manifest)
    assert "zenodo" not in blobs.lower()
    assert "pds-geosciences.wustl.edu" in blobs
    assert "data.darts.isas.jaxa.jp" in blobs
    for site in manifest["sites"]:
        assert site["byte_ranges"]
        assert len(site["sha256"]) == 64
