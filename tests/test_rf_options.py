"""RF options, renormalized weights, and unscored magnetic flags."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from sim.extract_sites import rf_quiet_proxy_from_theta, starship_access_score, theta_sub_earth_deg
from sim.rf_options import (
    FLAG_VALUES,
    RfOptionsError,
    bassett_17mhz_db,
    bassett_1mhz_theta_deg,
    bassett_5mhz_db,
    load_magnetic_flags,
    rank_option_graded,
    rank_option_saturating,
    rank_option_screened,
    saturating_rf_score,
    write_rf_options,
)
from sim.site_fom import (
    DEFAULT_WEIGHTS,
    SCORED_CRITERIA,
    Site,
    anchor_score,
    load_sites,
    resolve_anchors,
    resolve_weights,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SITES_CSV = REPO_ROOT / "data" / "candidate_sites_v1.csv"
FLAGS_CSV = REPO_ROOT / "data" / "magnetic_flags_v2.csv"
OPTIONS_CSV = REPO_ROOT / "results" / "rf_options_v2.csv"
OPTIONS_MD = REPO_ROOT / "results" / "rf_options_v2.md"

EXPECTED_FLAGS = {
    "THOMSON_MARE_INGENII": "on_anomaly_group",
    "VAN_DE_GRAAFF": "near_anomalies",
    "MARE_MOSCOVIENSE": "basin_anomaly",
    "LEIBNITZ": "basin_anomaly",
}


def _site(site_id: str, lon_deg: float, *, slope: float = 1.0) -> Site:
    theta = theta_sub_earth_deg(0.0, lon_deg)
    return Site(
        site_id=site_id,
        lat_deg=0.0,
        lon_deg=lon_deg,
        mean_slope_deg=slope,
        roughness_m=1.0,
        rf_quiet_proxy=rf_quiet_proxy_from_theta(theta),
        starship_access_score=starship_access_score(0.0),
    )


def test_shielding_arithmetic_and_saturation_clamp() -> None:
    assert bassett_17mhz_db() == pytest.approx(77.0, abs=0.05)
    assert bassett_5mhz_db() == pytest.approx(90.2, abs=0.05)
    assert bassett_1mhz_theta_deg() == pytest.approx(98.7)
    assert saturating_rf_score(113.2) == 0.0
    assert saturating_rf_score(115.0) == pytest.approx(1.0)
    assert saturating_rf_score(114.1) == pytest.approx(0.5)
    assert saturating_rf_score(100.0) == 0.0
    assert saturating_rf_score(140.0, 130.0) == 1.0
    assert saturating_rf_score(120.0, 130.0) == pytest.approx((120.0 - 113.2) / (130.0 - 113.2))
    with pytest.raises(RfOptionsError, match="greater than 113.2"):
        saturating_rf_score(120.0, 113.2)


def test_screened_weights_are_the_renormalized_defaults() -> None:
    weights = resolve_weights(cli_overrides={"rf_quiet_proxy": 0.0})
    assert weights["rf_quiet_proxy"] == 0.0
    assert weights["mean_slope_deg"] == pytest.approx(0.25 / 0.60)
    assert weights["roughness_m"] == pytest.approx(0.15 / 0.60)
    assert weights["starship_access_score"] == pytest.approx(0.20 / 0.60)
    assert round(weights["mean_slope_deg"], 4) == pytest.approx(0.4167)
    assert round(weights["roughness_m"], 4) == pytest.approx(0.2500)
    assert round(weights["starship_access_score"], 4) == pytest.approx(0.3333)


def test_each_option_on_a_boundary_site_and_an_exterior_site() -> None:
    deep = _site("DEEP", 180.0)
    mid = _site("MID", 114.0)
    outside = _site("OUTSIDE", 100.0)
    rough = _site("ROUGH", 180.0, slope=4.0)
    sites = [deep, mid, outside, rough]

    graded = rank_option_graded(sites)
    saturating = rank_option_saturating(sites)
    screened = rank_option_screened(sites)
    graded_ids = [item.site.site_id for item in graded]
    saturating_ids = [item.site.site_id for item in saturating]
    screened_ids = [item.site.site_id for item in screened]

    assert graded_ids[0] == "DEEP"
    assert "OUTSIDE" in graded_ids
    assert saturating_ids[0] == "DEEP"
    by_sat = {item.site.site_id: item for item in saturating}
    assert by_sat["MID"].normalized["rf_quiet_proxy"] == pytest.approx((114.0 - 113.2) / (115.0 - 113.2))
    assert by_sat["OUTSIDE"].normalized["rf_quiet_proxy"] == 0.0
    assert by_sat["DEEP"].normalized["rf_quiet_proxy"] == pytest.approx(1.0)
    assert "OUTSIDE" not in screened_ids
    assert "MID" not in screened_ids
    assert screened_ids == ["DEEP", "ROUGH"]

    anchors = resolve_anchors(None)
    weights = resolve_weights(cli_overrides={"rf_quiet_proxy": 0.0})
    for item in screened:
        manual = sum(
            weights[key] * anchor_score(item.site.value(key), *anchors[key])
            for key in SCORED_CRITERIA
        )
        assert item.fom == pytest.approx(manual)

    boundary = _site("EDGE", 115.0)
    kept = rank_option_screened([boundary, outside])
    assert [item.site.site_id for item in kept] == ["EDGE"]
    partial = rank_option_saturating([mid], 130.0)[0]
    assert 0.0 < partial.normalized["rf_quiet_proxy"] < 1.0


def test_screened_fom_ignores_rf_differences() -> None:
    quiet = _site("SITE_B", 180.0)
    less_quiet = _site("SITE_A", 120.0)
    ranked = rank_option_screened([quiet, less_quiet])
    assert ranked[0].fom == pytest.approx(ranked[1].fom)
    assert [item.site.site_id for item in ranked] == ["SITE_A", "SITE_B"]


def test_magnetic_flags_cover_the_candidate_set_and_do_not_change_scores(tmp_path: Path) -> None:
    sites = load_sites(SITES_CSV)
    flags = load_magnetic_flags(FLAGS_CSV, [site.site_id for site in sites])
    assert set(flags) == {site.site_id for site in sites}
    assert len(flags) == 13
    for site_id, row in flags.items():
        expected = EXPECTED_FLAGS.get(site_id, "not_identified")
        assert row["magnetic_flag"] == expected
        assert row["magnetic_flag"] in FLAG_VALUES
    blank = tmp_path / "flags.csv"
    with blank.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=("site_id", "magnetic_flag", "note", "source"),
        )
        writer.writeheader()
        for site in sites:
            writer.writerow(
                {
                    "site_id": site.site_id,
                    "magnetic_flag": "not_identified",
                    "note": "placeholder",
                    "source": "test",
                }
            )
    real_csv = tmp_path / "real.csv"
    blank_csv = tmp_path / "blanked.csv"
    write_rf_options(
        sites_path=SITES_CSV,
        flags_path=FLAGS_CSV,
        output_csv=real_csv,
        output_md=tmp_path / "real.md",
    )
    write_rf_options(
        sites_path=SITES_CSV,
        flags_path=blank,
        output_csv=blank_csv,
        output_md=tmp_path / "blank.md",
    )
    with real_csv.open(newline="", encoding="utf-8") as handle:
        real_rows = list(csv.DictReader(handle))
    with blank_csv.open(newline="", encoding="utf-8") as handle:
        blank_rows = list(csv.DictReader(handle))
    fom_fields = [name for name in real_rows[0] if name.endswith("_fom") or name.endswith("_rank")]
    for left, right in zip(real_rows, blank_rows):
        assert left["site_id"] == right["site_id"]
        for field in fom_fields:
            assert left[field] == right[field]
        assert left["magnetic_flag"] != right["magnetic_flag"] or left["site_id"] not in EXPECTED_FLAGS


def test_committed_rf_options_match_regeneration(tmp_path: Path) -> None:
    csv_path = tmp_path / "rf_options.csv"
    md_path = tmp_path / "rf_options.md"
    write_rf_options(
        sites_path=SITES_CSV,
        flags_path=FLAGS_CSV,
        output_csv=csv_path,
        output_md=md_path,
    )
    assert csv_path.read_text(encoding="utf-8") == OPTIONS_CSV.read_text(encoding="utf-8")
    assert md_path.read_text(encoding="utf-8") == OPTIONS_MD.read_text(encoding="utf-8")
    text = md_path.read_text(encoding="utf-8")
    assert "Options (b) and (c) give the same order." in text
    assert "DEC-003 adopted option (c)." in text
    assert "FoM values are not comparable" in text


def test_ranking_note_quotes_the_committed_numbers() -> None:
    note = (REPO_ROOT / "docs" / "site-ranking-v2.md").read_text(encoding="utf-8")
    with OPTIONS_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 13
    for row in rows:
        assert row["site_id"] in note
        for field in ("v1_fom", "graded_fom", "saturating_fom", "screened_fom"):
            assert row[field] in note
    for token in (
        "8.3103",
        "5.7187",
        "3.6444",
        "7.8879",
        "3.5932",
        "2.2726",
        "8.3576",
        "0.901099",
        "1.000000",
        "DEC-003 adopted option (c).",
    ):
        assert token in note


def test_default_weights_remain_the_locked_values() -> None:
    assert DEFAULT_WEIGHTS["rf_quiet_proxy"] == 0.40
    assert DEFAULT_WEIGHTS["mean_slope_deg"] == 0.25
    assert DEFAULT_WEIGHTS["roughness_m"] == 0.15
    assert DEFAULT_WEIGHTS["starship_access_score"] == 0.20
