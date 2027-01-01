"""Offline checks for the v3 site figure of merit."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import socket
import struct
import urllib.request
from dataclasses import replace
from pathlib import Path

import pytest

import sim.site_fom_v3 as site_fom_v3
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
_DECISION_LOG_BEFORE_DEC012 = "6256a6fd6bdb71285e843e4bd93ed627620454afb67716ebd9aa7e9eca14a801"

_PROTECTED = {
    "results/ranking_adopted.csv": "907eb9b1403f4cc8c6cf41b0c86566c8d71872d58a3608f94568f78a76d609eb",
    "results/ranking_adopted.md": "3342c898f1092153ad974d2c974d60b39287f44437ded48ad7f757a558dcf4b5",
    "results/ranking_v1.md": "5eb3c85e14c2c02101b49cdc25a3c90fedaa061d6cfa1078340ee605875dd246",
    "results/sensitivity_v1.md": "ca716475ecf5403d97904586776fe660e428d9e054bc31e81d22d6e664f933cb",
    "docs/site-ranking-v2.md": "f7d22b36ccd7ad21b425af53ebadd0ab5309a03e5a858e0be97a70aae35ad865",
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
    results_md = (REPO / "results" / "site_fom_v3.md").read_text(encoding="utf-8")
    status = "Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31"
    for text in (doc, results_md):
        assert status in text
        assert "Variant A is the ranking of record" in text
        assert "Variant B is a sensitivity case" in text
        assert "does not certify a boulder-free landing" in text
        assert "Pauli, Mare Moscoviense, and Isaev" in text
        assert "proposed" not in text.lower()
        assert "not accepted" not in text.lower()
        assert "open sub-decision" not in text
        assert "does not select" not in text
        assert "remains the ranking of record" not in text
        assert "remains the accepted ranking" not in text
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
    dec012 = raw.split(marker, 1)[1]
    assert b"**Status:** Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31" in dec012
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


def _sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _forbid_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args, **_kwargs):
        raise AssertionError("test opened a socket")

    monkeypatch.setattr(socket, "socket", fail)


def _one_site_root(tmp_path: Path) -> Path:
    data = tmp_path / "data"
    data.mkdir(parents=True)
    (data / "candidate_sites_v1.csv").write_text(
        "site_id,lat_deg,lon_deg,mean_slope_deg,roughness_m,rf_quiet_proxy,starship_access_score\n"
        "PAULI,-44.1,137.2,0.3575,1.2469,0.1287,0.5100\n",
        encoding="utf-8",
    )
    return tmp_path


def _manifest_bytes(label_sha: str, window_sha: str, change4_sha: str) -> bytes:
    manifest = {
        "tiles": [{"tile_id": site_fom_v3.CHANGE4_TILE_ID, "label_sha256": label_sha}],
        "sites": [{"site_id": "PAULI", "sha256": window_sha}],
        "change4": {"sha256": change4_sha},
    }
    return (json.dumps(manifest, indent=2) + "\n").encode("utf-8")


def _plant_jaxa(cache: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    payloads = {
        "MA_GDOP_001.dat": b"dat-bytes",
        "MA_GDOP_001.lbl": b"lbl-bytes",
        "LMAG_Format_en_V01.pdf": b"pdf-bytes",
    }
    for name, blob in payloads.items():
        (cache / name).write_bytes(blob)
    monkeypatch.setattr(site_fom_v3, "MAG_DAT_SHA256", _sha(payloads["MA_GDOP_001.dat"]))
    monkeypatch.setattr(site_fom_v3, "MAG_LBL_SHA256", _sha(payloads["MA_GDOP_001.lbl"]))
    monkeypatch.setattr(site_fom_v3, "MAG_PDF_SHA256", _sha(payloads["LMAG_Format_en_V01.pdf"]))


def _patch_downloads(monkeypatch: pytest.MonkeyPatch, label: bytes, site_window: bytes, change4_window: bytes) -> None:
    site_start = site_fom_v3._row_byte_range(1, 1, 1)[0]
    change4_start = site_fom_v3._row_byte_range(2, 2, 2)[0]

    def fake_fetch(url: str) -> bytes:
        if url.endswith(".lbl") and url.startswith("https://pds-geosciences.wustl.edu/"):
            return label
        raise AssertionError(url)

    def fake_ranges(url: str, ranges, expected_total: int):
        if not url.startswith("https://pds-geosciences.wustl.edu/"):
            raise AssertionError(url)
        if expected_total != site_fom_v3.TILE_IMAGE_BYTES:
            raise AssertionError(expected_total)
        start = ranges[0][0]
        if start == site_start:
            return [site_window]
        if start == change4_start:
            return [change4_window]
        raise AssertionError(ranges)

    monkeypatch.setattr(site_fom_v3, "fetch_full", fake_fetch)
    monkeypatch.setattr(site_fom_v3, "fetch_byte_ranges", fake_ranges)


def _patch_rebuild_tail(monkeypatch: pytest.MonkeyPatch, change4_sha: str) -> None:
    def fake_parse(_text: str, tile_id: str):
        return replace(_equator_tile(), tile_id=tile_id)

    def fake_pixels(_geo, _lat, _lon, _radius):
        return [(1, 1, 0.0, 0.0)]

    def fake_bounds(_pixels, *, lines, samples):
        del lines, samples
        return (1, 1, 1, 1)

    def fake_change4_bounds(_geo):
        return (2, 2, 2, 2)

    def fake_change4(_cache, _geo, _stderr, **_ignored):
        return {"sha256": change4_sha, "within_tolerance": True}

    def fake_grid(_path, blob=None):
        return MagneticGrid(total_nt=(), sigma_nt=(), max_abs_hypot_gap_nt=0.0)

    def fake_access(site, geo, _elev, *, row0, row1, col0, col1, window):
        row = {key: "0" for key in site_fom_v3.ACCESS_COLUMNS}
        row["site_id"] = site.site_id
        row["tile_id"] = geo.tile_id
        row["row_start"] = str(row0)
        row["row_end"] = str(row1)
        row["col_start"] = str(col0)
        row["col_end"] = str(col1)
        row["window_bytes"] = str(len(window))
        row["window_sha256"] = hashlib.sha256(window).hexdigest()
        return row

    def fake_mag(site, _grid):
        return {
            "site_id": site.site_id,
            "b_nt": "0.0000",
            "b_nearest_nt": "0.00",
            "nearest_lat_deg": "0.0",
            "nearest_lon_deg": "0.0",
            "b_sigma_nt": "999.00",
            "sample_method": "bilinear_f",
        }

    monkeypatch.setattr(site_fom_v3, "parse_tile_label", fake_parse)
    monkeypatch.setattr(site_fom_v3, "pixels_in_disk", fake_pixels)
    monkeypatch.setattr(site_fom_v3, "window_bounds", fake_bounds)
    monkeypatch.setattr(site_fom_v3, "_change4_bounds", fake_change4_bounds)
    monkeypatch.setattr(site_fom_v3, "change4_check", fake_change4)
    monkeypatch.setattr(site_fom_v3, "load_magnetic_grid", fake_grid)
    monkeypatch.setattr(site_fom_v3, "_access_row", fake_access)
    monkeypatch.setattr(site_fom_v3, "_magnetic_row", fake_mag)
    monkeypatch.setattr(site_fom_v3, "write_outputs", lambda _root, _stderr=None: None)


def test_rebuild_mismatch_leaves_the_manifest_unchanged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = _one_site_root(tmp_path)
    _plant_jaxa(root / "data" / "raw", monkeypatch)
    label = b"LABEL-BYTES\n"
    site_window = b"site"
    change4_window = b"c4w!"
    monkeypatch.setattr(site_fom_v3, "CHANGE4_LABEL_SHA256", _sha(label))
    monkeypatch.setattr(site_fom_v3, "CHANGE4_WINDOW_SHA256", _sha(change4_window))
    recorded = _manifest_bytes(_sha(label), "0" * 64, _sha(change4_window))
    manifest_path = root / "data" / "extraction_manifest_v3.json"
    manifest_path.write_bytes(recorded)
    _patch_downloads(monkeypatch, label, site_window, change4_window)
    _patch_rebuild_tail(monkeypatch, _sha(change4_window))
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="PAULI window"):
        site_fom_v3.rebuild(root, io.StringIO())
    assert manifest_path.read_bytes() == recorded
    cache = root / "data" / "raw"
    tile = site_fom_v3.CHANGE4_TILE_ID
    assert not (cache / f"{tile}.lbl").exists()
    assert not (cache / f"{tile}_r1_1_c1_1.bin").exists()
    assert not (cache / f"{tile}_r2_2_c2_2.bin").exists()
    assert list(cache.glob(".*")) == []


def test_rebuild_does_not_overwrite_a_mismatched_cache_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = _one_site_root(tmp_path)
    cache = root / "data" / "raw"
    _plant_jaxa(cache, monkeypatch)
    label = b"LABEL-BYTES\n"
    site_window = b"site"
    change4_window = b"c4w!"
    tile = site_fom_v3.CHANGE4_TILE_ID
    (cache / f"{tile}.lbl").write_bytes(label)
    site_path = cache / f"{tile}_r1_1_c1_1.bin"
    site_path.write_bytes(site_window)
    (cache / f"{tile}_r2_2_c2_2.bin").write_bytes(change4_window)
    monkeypatch.setattr(site_fom_v3, "CHANGE4_LABEL_SHA256", _sha(label))
    monkeypatch.setattr(site_fom_v3, "CHANGE4_WINDOW_SHA256", _sha(change4_window))
    recorded = _manifest_bytes(_sha(label), "0" * 64, _sha(change4_window))
    manifest_path = root / "data" / "extraction_manifest_v3.json"
    manifest_path.write_bytes(recorded)

    def fail_fetch(url: str) -> bytes:
        raise AssertionError(url)

    def fail_ranges(_url, _ranges, _expected_total):
        raise AssertionError("cached window was downloaded again")

    monkeypatch.setattr(site_fom_v3, "fetch_full", fail_fetch)
    monkeypatch.setattr(site_fom_v3, "fetch_byte_ranges", fail_ranges)
    _patch_rebuild_tail(monkeypatch, _sha(change4_window))
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="PAULI window"):
        site_fom_v3.rebuild(root, io.StringIO())
    assert manifest_path.read_bytes() == recorded
    assert site_path.read_bytes() == site_window


def test_accept_new_data_writes_the_new_hashes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = _one_site_root(tmp_path)
    _plant_jaxa(root / "data" / "raw", monkeypatch)
    label = b"NEW-LABEL\n"
    # Finite elevations inside the synthetic label range, so the real validator passes.
    site_window = struct.pack("<f", 1.0)
    change4_window = struct.pack("<f", 2.0)
    monkeypatch.setattr(site_fom_v3, "CHANGE4_LABEL_SHA256", _sha(label))
    monkeypatch.setattr(site_fom_v3, "CHANGE4_WINDOW_SHA256", _sha(change4_window))
    recorded = _manifest_bytes("1" * 64, "2" * 64, "3" * 64)
    manifest_path = root / "data" / "extraction_manifest_v3.json"
    manifest_path.write_bytes(recorded)
    _patch_downloads(monkeypatch, label, site_window, change4_window)
    _patch_rebuild_tail(monkeypatch, _sha(change4_window))
    site_fom_v3.rebuild(root, io.StringIO(), accept_new_data=True)
    written = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert written["sites"][0]["sha256"] == _sha(site_window)
    assert written["sites"][0]["sha256"] != "2" * 64
    assert written["tiles"][0]["label_sha256"] == _sha(label)
    assert written["tiles"][0]["label_sha256"] != "1" * 64
    assert written["change4"]["sha256"] == _sha(change4_window)
    cache = root / "data" / "raw"
    tile = site_fom_v3.CHANGE4_TILE_ID
    assert (cache / f"{tile}.lbl").read_bytes() == label
    assert (cache / f"{tile}_r1_1_c1_1.bin").read_bytes() == site_window
    assert (cache / f"{tile}_r2_2_c2_2.bin").read_bytes() == change4_window
    assert list(cache.glob(".*")) == []


def test_accept_new_data_still_rejects_a_bad_change4_window(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = _one_site_root(tmp_path)
    _plant_jaxa(root / "data" / "raw", monkeypatch)
    label = b"LABEL-BYTES\n"
    monkeypatch.setattr(site_fom_v3, "CHANGE4_LABEL_SHA256", _sha(label))
    recorded = _manifest_bytes(_sha(label), "0" * 64, "0" * 64)
    manifest_path = root / "data" / "extraction_manifest_v3.json"
    manifest_path.write_bytes(recorded)
    _patch_downloads(monkeypatch, label, b"site", b"c4w!")
    _patch_rebuild_tail(monkeypatch, _sha(b"c4w!"))
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="checked window"):
        site_fom_v3.rebuild(root, io.StringIO(), accept_new_data=True)
    assert manifest_path.read_bytes() == recorded
    tile = site_fom_v3.CHANGE4_TILE_ID
    assert not (root / "data" / "raw" / f"{tile}_r2_2_c2_2.bin").exists()


def test_rejected_jaxa_download_is_not_cached(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = _one_site_root(tmp_path)
    recorded = _manifest_bytes("0" * 64, "0" * 64, "0" * 64)
    manifest_path = root / "data" / "extraction_manifest_v3.json"
    manifest_path.write_bytes(recorded)

    def fake_fetch(_url: str) -> bytes:
        return b"not-the-product"

    monkeypatch.setattr(site_fom_v3, "fetch_full", fake_fetch)
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="MA_GDOP_001.dat"):
        site_fom_v3.rebuild(root, io.StringIO())
    assert manifest_path.read_bytes() == recorded
    cache = root / "data" / "raw"
    assert not cache.exists() or list(cache.iterdir()) == []
    assert not (cache / "MA_GDOP_001.dat").exists()


def test_symlink_cache_directories_are_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "repo"
    root.mkdir()
    (root / "data").symlink_to(outside, target_is_directory=True)
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="symlinked data directory"):
        site_fom_v3.rebuild(root, io.StringIO())
    assert list(outside.iterdir()) == []

    root = _one_site_root(tmp_path / "repo2")
    cache_target = tmp_path / "cache-target"
    cache_target.mkdir()
    (root / "data" / "raw").symlink_to(cache_target, target_is_directory=True)
    recorded = _manifest_bytes("0" * 64, "0" * 64, "0" * 64)
    (root / "data" / "extraction_manifest_v3.json").write_bytes(recorded)
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="symlinked cache directory"):
        site_fom_v3.rebuild(root, io.StringIO())
    assert list(cache_target.iterdir()) == []


def test_symlink_cache_file_is_not_followed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = _one_site_root(tmp_path)
    cache = root / "data" / "raw"
    cache.mkdir()
    (cache / "MA_GDOP_001.lbl").write_bytes(b"lbl-bytes")
    (cache / "LMAG_Format_en_V01.pdf").write_bytes(b"pdf-bytes")
    monkeypatch.setattr(site_fom_v3, "MAG_LBL_SHA256", _sha(b"lbl-bytes"))
    monkeypatch.setattr(site_fom_v3, "MAG_PDF_SHA256", _sha(b"pdf-bytes"))
    monkeypatch.setattr(site_fom_v3, "MAG_DAT_SHA256", _sha(b"dat-bytes"))
    escaped = tmp_path / "escaped.dat"
    (cache / "MA_GDOP_001.dat").symlink_to(escaped)
    recorded = _manifest_bytes("0" * 64, "0" * 64, "0" * 64)
    manifest_path = root / "data" / "extraction_manifest_v3.json"
    manifest_path.write_bytes(recorded)
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="symlinked cache file"):
        site_fom_v3.rebuild(root, io.StringIO())
    assert not escaped.exists()
    assert manifest_path.read_bytes() == recorded


def test_atomic_cache_write_keeps_the_original_when_replace_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / "raw"
    cache.mkdir()
    path = cache / "window.bin"
    path.write_bytes(b"original")

    def fail_replace(_src, _dst):
        raise OSError("replace failed")

    monkeypatch.setattr(site_fom_v3.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        site_fom_v3._atomic_write_bytes(path, b"new-bytes")
    assert path.read_bytes() == b"original"
    assert list(cache.glob(".*")) == []


def test_derived_write_is_atomic_and_rejects_a_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    results = tmp_path / "results"
    results.mkdir()
    path = results / "site_fom_v3.csv"
    path.write_text("original\n", encoding="utf-8")

    def fail_replace(_src, _dst):
        raise OSError("replace failed")

    monkeypatch.setattr(site_fom_v3.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        site_fom_v3._write(path, "new\n")
    assert path.read_text(encoding="utf-8") == "original\n"
    assert list(results.glob(".*")) == []
    docs = tmp_path / "docs"
    docs.mkdir()
    outside = tmp_path / "outside.md"
    link = docs / "site-ranking-v3.md"
    link.symlink_to(outside)
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="symlinked cache file"):
        site_fom_v3._write(link, "nope\n")
    assert not outside.exists()
    assert path.read_text(encoding="utf-8") == "original\n"


def test_redirect_body_read_is_capped() -> None:
    handler = site_fom_v3._AllowlistedRedirect()
    opened: dict[str, str] = {}

    class Parent:
        def open(self, req, timeout=None):
            opened["url"] = req.full_url
            return "payload"

    handler.parent = Parent()
    request = urllib.request.Request("https://pds-geosciences.wustl.edu/a.lbl")
    request.timeout = 120
    headers = {"location": "https://data.darts.isas.jaxa.jp/moved.lbl"}

    class Body:
        def __init__(self, blob: bytes) -> None:
            self.blob = blob
            self.requested: int | None = None

        def read(self, n: int = -1) -> bytes:
            self.requested = n
            if n is None or n < 0:
                return self.blob
            return self.blob[:n]

        def close(self) -> None:
            return None

    short = Body(b"abc")
    assert handler.http_error_302(request, short, 302, "Found", headers) == "payload"
    assert short.requested == site_fom_v3.REDIRECT_BODY_CAP + 1
    assert opened["url"] == "https://data.darts.isas.jaxa.jp/moved.lbl"
    opened.clear()
    overlong = Body(b"x" * (site_fom_v3.REDIRECT_BODY_CAP + 1))
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="redirect body exceeds"):
        handler.http_error_302(request, overlong, 302, "Found", headers)
    assert opened == {}
    assert overlong.requested == site_fom_v3.REDIRECT_BODY_CAP + 1


def test_rebuild_reuses_verified_bytes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = _one_site_root(tmp_path)
    _plant_jaxa(root / "data" / "raw", monkeypatch)
    label = b"NEW-LABEL\n"
    site_window = struct.pack("<f", 1.0)
    change4_window = struct.pack("<f", 2.0)
    monkeypatch.setattr(site_fom_v3, "CHANGE4_LABEL_SHA256", _sha(label))
    monkeypatch.setattr(site_fom_v3, "CHANGE4_WINDOW_SHA256", _sha(change4_window))
    recorded = _manifest_bytes("1" * 64, "2" * 64, "3" * 64)
    (root / "data" / "extraction_manifest_v3.json").write_bytes(recorded)
    _patch_downloads(monkeypatch, label, site_window, change4_window)
    _patch_rebuild_tail(monkeypatch, _sha(change4_window))
    reads: list[str] = []
    real_read = Path.read_bytes

    def spy(self: Path) -> bytes:
        reads.append(self.name)
        return real_read(self)

    monkeypatch.setattr(Path, "read_bytes", spy)
    site_fom_v3.rebuild(root, io.StringIO(), accept_new_data=True)
    assert reads.count("MA_GDOP_001.dat") == 1
    tile = site_fom_v3.CHANGE4_TILE_ID
    assert f"{tile}.lbl" not in reads
    assert not any(name.endswith(".bin") for name in reads)


def test_atomic_cache_write_replaces_a_file_and_rejects_a_symlink(tmp_path: Path) -> None:
    cache = tmp_path / "raw"
    cache.mkdir()
    path = cache / "window.bin"
    site_fom_v3._atomic_write_bytes(path, b"abc")
    assert path.read_bytes() == b"abc"
    assert list(cache.glob(".*")) == []
    link = cache / "linked.bin"
    link.symlink_to(tmp_path / "outside.bin")
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="symlinked cache file"):
        site_fom_v3._atomic_write_bytes(link, b"zzz")
    assert not (tmp_path / "outside.bin").exists()
    assert path.read_bytes() == b"abc"


def test_redirects_stay_on_the_https_allowlist() -> None:
    handler = site_fom_v3._AllowlistedRedirect()
    request = urllib.request.Request("https://pds-geosciences.wustl.edu/a.lbl")
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="refusing URL"):
        handler.redirect_request(request, None, 302, "Found", {}, "http://pds-geosciences.wustl.edu/a.lbl")
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="refusing URL"):
        handler.redirect_request(request, None, 302, "Found", {}, "https://evil.example/a.lbl")
    allowed = handler.redirect_request(
        request, None, 302, "Found", {}, "https://data.darts.isas.jaxa.jp/moved.lbl"
    )
    assert allowed is not None
    assert allowed.full_url == "https://data.darts.isas.jaxa.jp/moved.lbl"
    relative = handler.redirect_request(request, None, 302, "Found", {}, "b.lbl")
    assert relative is not None
    assert relative.full_url == "https://pds-geosciences.wustl.edu/b.lbl"


def test_fetch_full_uses_the_allowlist_and_caps_the_body(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    class Response:
        status = 200

        def read(self, n: int = -1) -> bytes:
            seen["n"] = n
            return b"ok"

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    def spy_build(*handlers):
        seen["handlers"] = handlers

        class Opener:
            def open(self, _request, timeout=None):
                seen["timeout"] = timeout
                return Response()

        return Opener()

    monkeypatch.setattr(urllib.request, "build_opener", spy_build)
    assert site_fom_v3.fetch_full("https://pds-geosciences.wustl.edu/x.lbl") == b"ok"
    handlers = seen["handlers"]
    assert isinstance(handlers, tuple)
    assert any(
        handler is site_fom_v3._AllowlistedRedirect or isinstance(handler, site_fom_v3._AllowlistedRedirect)
        for handler in handlers
    )
    assert seen["n"] == site_fom_v3.MAX_FULL_DOWNLOAD_BYTES + 1
    assert seen["timeout"] == 120


def test_full_download_rejects_an_overlong_body(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(site_fom_v3, "MAX_FULL_DOWNLOAD_BYTES", 4)

    class Response:
        status = 200

        def __init__(self) -> None:
            self.amounts: list[int] = []

        def read(self, n: int = -1) -> bytes:
            self.amounts.append(n)
            if n is None or n < 0:
                return b"x" * 100
            return b"x" * n

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    response = Response()

    class Opener:
        def open(self, _request, timeout=None):
            return response

    monkeypatch.setattr(urllib.request, "build_opener", lambda *_handlers: Opener())
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="exceeds 4 bytes"):
        site_fom_v3.fetch_full("https://data.darts.isas.jaxa.jp/grid.dat")
    assert response.amounts == [5]


def test_content_range_must_match_the_requested_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    total = site_fom_v3.TILE_IMAGE_BYTES
    amounts: list[int] = []

    class Response:
        def __init__(self, status: int, body: bytes, content_range: str | None) -> None:
            self.status = status
            self._body = body
            self._range = content_range

        def read(self, n: int = -1) -> bytes:
            amounts.append(n)
            if n is None or n < 0:
                data = self._body
                self._body = b""
                return data
            data = self._body[:n]
            self._body = self._body[n:]
            return data

        def getheader(self, name: str) -> str | None:
            if name.lower() == "content-range":
                return self._range
            return None

    class Connection:
        def __init__(self, response: Response) -> None:
            self._response = response

        def request(self, _method, _path, body=None, headers=None) -> None:
            del body, headers

        def getresponse(self) -> Response:
            return self._response

        def close(self) -> None:
            return None

    def install(response: Response) -> None:
        monkeypatch.setattr(
            site_fom_v3.http.client,
            "HTTPSConnection",
            lambda *_args, **_kwargs: Connection(response),
        )

    url = "https://pds-geosciences.wustl.edu/tile.img"
    install(Response(206, b"abcd", f"bytes 0-3/{total}"))
    assert site_fom_v3.fetch_byte_range(url, 0, 3, total) == b"abcd"
    assert amounts[-1] == 5

    install(Response(206, b"abcd", f"bytes 0-9/{total}"))
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="Content-Range"):
        site_fom_v3.fetch_byte_range(url, 0, 3, total)

    install(Response(206, b"abcd", f"bytes 1-4/{total}"))
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="Content-Range"):
        site_fom_v3.fetch_byte_range(url, 0, 3, total)

    install(Response(200, b"abcd", f"bytes 0-3/{total}"))
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="HTTP 200"):
        site_fom_v3.fetch_byte_range(url, 0, 3, total)

    huge = Response(200, b"x" * 1000, None)
    install(huge)
    amounts.clear()
    with pytest.raises(site_fom_v3.SiteFomV3Error, match="exceeds 4 bytes"):
        site_fom_v3.fetch_byte_range(url, 0, 3, total)
    assert amounts == [5]
    assert len(huge._body) == 995


def test_accept_new_data_requires_rebuild() -> None:
    err = io.StringIO()
    assert site_fom_v3.main(["--accept-new-data"], stderr=err) == 1
    assert "--accept-new-data requires --rebuild" in err.getvalue()
    args = site_fom_v3.build_parser().parse_args(["--rebuild", "--accept-new-data"])
    assert args.rebuild is True
    assert args.accept_new_data is True
