"""Offline tests for the committed weight and footprint sensitivity."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from sim.sensitivity import SCENARIO_NAMES, spearman_rank_correlation, write_sensitivity
from sim.site_fom import DEFAULT_WEIGHTS

REPO_ROOT = Path(__file__).resolve().parents[1]
SITES_CSV = REPO_ROOT / "data" / "candidate_sites_v1.csv"
SOURCES_CSV = REPO_ROOT / "data" / "candidate_sources_v1.csv"
FOOTPRINT_CSV = REPO_ROOT / "data" / "footprint_check_v1.csv"
SENSITIVITY_CSV = REPO_ROOT / "results" / "sensitivity_v1.csv"
SENSITIVITY_MD = REPO_ROOT / "results" / "sensitivity_v1.md"


def test_default_weights_are_unchanged() -> None:
    assert DEFAULT_WEIGHTS == {
        "rf_quiet_proxy": 0.40,
        "mean_slope_deg": 0.25,
        "roughness_m": 0.15,
        "starship_access_score": 0.20,
    }


def test_spearman_uses_order_on_the_common_sites() -> None:
    baseline = {"a": 1, "b": 2, "c": 3}
    same_order = {"a": 10, "b": 20, "c": 30}
    reversed_order = {"a": 3, "b": 2, "c": 1}
    shorter = {"a": 2, "c": 8}
    assert spearman_rank_correlation(baseline, same_order) == pytest.approx(1.0)
    assert spearman_rank_correlation(baseline, reversed_order) == pytest.approx(-1.0)
    assert spearman_rank_correlation(baseline, shorter) == pytest.approx(1.0)


def test_scenario_list_is_the_locked_suite() -> None:
    assert SCENARIO_NAMES == (
        "baseline",
        "rf_quiet_proxy_plus_0.10",
        "rf_quiet_proxy_minus_0.10",
        "mean_slope_deg_plus_0.10",
        "mean_slope_deg_minus_0.10",
        "roughness_m_plus_0.10",
        "roughness_m_minus_0.10",
        "starship_access_score_plus_0.10",
        "starship_access_score_minus_0.10",
        "equal_weights",
        "rf_quiet_proxy_zero",
        "mean_slope_deg_zero",
        "roughness_m_zero",
        "starship_access_score_zero",
        "inverted_access",
        "first_tier_only",
        "footprint_radius_5km",
        "footprint_radius_10km",
        "exclude_terrain_outlier",
    )


def test_committed_sensitivity_matches_regeneration(tmp_path: Path) -> None:
    csv_path = tmp_path / "sensitivity.csv"
    markdown = tmp_path / "sensitivity.md"
    write_sensitivity(
        sites_path=SITES_CSV,
        sources_path=SOURCES_CSV,
        footprint_path=FOOTPRINT_CSV,
        output_csv=csv_path,
        output_md=markdown,
    )
    assert csv_path.read_text(encoding="utf-8") == SENSITIVITY_CSV.read_text(encoding="utf-8")
    assert markdown.read_text(encoding="utf-8") == SENSITIVITY_MD.read_text(encoding="utf-8")
    text = markdown.read_text(encoding="utf-8")
    for name in SCENARIO_NAMES:
        assert f"### {name}" in text


def test_exclude_terrain_outlier_drops_unnamed_and_moves_kohlschutter() -> None:
    with SENSITIVITY_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    baseline = [row for row in rows if row["scenario"] == "baseline"]
    outlier = [row for row in rows if row["scenario"] == "exclude_terrain_outlier"]
    assert [row["site_id"] for row in baseline].count("UNNAMED_SMALL_CRATER") == 1
    assert len(baseline) == 13
    assert len(outlier) == 12
    assert "UNNAMED_SMALL_CRATER" not in {row["site_id"] for row in outlier}
    assert [row["site_id"] for row in outlier[:3]] == [
        "LACUS_LUXURIAE",
        "ISAEV",
        "MARE_MOSCOVIENSE",
    ]
    assert next(row["rank"] for row in baseline if row["site_id"] == "KOHLSCHUTTER") == "3"
    assert next(row["rank"] for row in outlier if row["site_id"] == "KOHLSCHUTTER") == "7"
