"""Offline tests for the Unnamed Small Crater lattice search."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from sim.outlier_check import (
    ALTERNATIVES,
    PUBLISHED_LAT_DEG,
    PUBLISHED_LON_DEG,
    annulus_means,
    bearing_clockwise_from_north_deg,
    inner_outer_statement,
    lattice_centers,
    monotonic_annulus_statement,
    pick_best,
    relief_statement,
    search_mean_slopes,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SITES_CSV = REPO_ROOT / "data" / "candidate_sites_v1.csv"
OUTLIER_CSV = REPO_ROOT / "results" / "outlier_check_v2.csv"


def _slope_field(limit: int, planted: tuple[int, int]) -> dict[tuple[int, int], float]:
    pi, pj = planted
    return {
        (i, j): 0.0 if (i, j) == (pi, pj) else 3.0
        for i in range(-limit, limit + 1)
        for j in range(-limit, limit + 1)
    }


def test_bearing_is_clockwise_from_north_and_undefined_at_origin() -> None:
    assert bearing_clockwise_from_north_deg(0.0, 0.0) is None
    assert bearing_clockwise_from_north_deg(0.0, 100.0) == pytest.approx(0.0)
    assert bearing_clockwise_from_north_deg(100.0, 0.0) == pytest.approx(90.0)
    assert bearing_clockwise_from_north_deg(0.0, -100.0) == pytest.approx(180.0)
    assert bearing_clockwise_from_north_deg(-100.0, 0.0) == pytest.approx(270.0)


def test_synthetic_search_finds_the_planted_center() -> None:
    spacing = 250.0
    slope = _slope_field(40, (24, 0))
    footprint = [(0, 0)]
    centers = lattice_centers(8_000.0, spacing, spacing)
    means = search_mean_slopes(slope, footprint, centers)
    far_i, far_j, far_offset, far_mean = pick_best(
        centers, means, spacing_m=spacing, max_offset_m=8_000.0
    )
    near_i, near_j, near_offset, near_mean = pick_best(
        centers, means, spacing_m=spacing, max_offset_m=5_000.0
    )
    assert (far_i, far_j) == (24, 0)
    assert far_offset == pytest.approx(6_000.0)
    assert far_mean == pytest.approx(0.0)
    assert (near_i, near_j) == (0, 0)
    assert near_offset == pytest.approx(0.0)
    assert near_mean == pytest.approx(3.0)
    assert float(__import__("statistics").median(means)) == pytest.approx(3.0)
    assert (0, 0) in centers


def test_one_kilometer_lattice_steps_by_four_nodes() -> None:
    centers = lattice_centers(5_000.0, 1_000.0, 250.0)
    assert (0, 0) in centers
    assert (4, 0) in centers
    assert (8, 0) in centers
    assert (20, 0) in centers
    assert (24, 0) not in centers
    assert all(i % 4 == 0 and j % 4 == 0 for i, j in centers)


def test_relief_statements_follow_the_inequalities() -> None:
    bowl = (("0-3", 1.0), ("3-7", 2.0), ("7-12", 3.0), ("12-20", 4.0))
    assert "depression" in relief_statement(0.0, bowl)
    assert "local rise" in relief_statement(5.0, bowl)
    mixed = relief_statement(2.5, bowl)
    assert "single bowl" in mixed
    assert "lower than 7-12, 12-20" in mixed
    assert "rises outward" in monotonic_annulus_statement([1.0, 2.0, 3.0])
    assert "do not rise or fall" in monotonic_annulus_statement([1.0, 3.0, 2.0])
    low_disk = inner_outer_statement("0-3", 1.0, "12-20", 4.0)
    high_disk = inner_outer_statement("0-3", 4.0, "12-20", 1.0)
    assert "broad low" in low_disk
    assert "not a broad low" in high_disk


def test_annulus_edges_are_assigned_once() -> None:
    spacing = 1_000.0
    elevation = {
        (0, 0): 10.0,
        (3, 0): 30.0,
        (4, 0): 40.0,
        (5, 0): 50.0,
    }
    bins = (("0-3", 0.0, 3_000.0), ("3-5", 3_000.0, 5_000.0))
    annuli = annulus_means(elevation, bins, spacing_m=spacing)
    assert annuli[0].n_nodes == 2
    assert annuli[0].mean_m == pytest.approx(20.0)
    assert annuli[1].n_nodes == 2
    assert annuli[1].mean_m == pytest.approx(45.0)


def test_alternatives_are_the_four_coordinate_edits() -> None:
    assert [(name, lat, lon) for name, lat, lon, _tag in ALTERNATIVES] == [
        ("latitude_sign_flip", -PUBLISHED_LAT_DEG, PUBLISHED_LON_DEG),
        ("mirror_across_180", PUBLISHED_LAT_DEG, 178.9),
        ("latitude_sign_and_mirror", -PUBLISHED_LAT_DEG, 178.9),
        ("longitude_offset_180", PUBLISHED_LAT_DEG, 1.1),
    ]


def test_committed_outlier_csv_keeps_the_published_coordinate() -> None:
    with SITES_CSV.open(newline="", encoding="utf-8") as handle:
        sites = {row["site_id"]: row for row in csv.DictReader(handle)}
    published = sites["UNNAMED_SMALL_CRATER"]
    with OUTLIER_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    origin = next(
        row for row in rows if row["record"] == "published" and row["radius_km"] == "7"
    )
    assert origin["lat_deg"].startswith("23.5")
    assert origin["lon_deg"].startswith("181.1")
    assert origin["mean_slope_deg"] == published["mean_slope_deg"]
    assert origin["roughness_m"] == published["roughness_m"]
    names = {row["name"] for row in rows if row["record"] == "alternative"}
    assert names == {name for name, _lat, _lon, _tag in ALTERNATIVES}

    def slope(record: str, radius: str) -> float:
        return float(
            next(row["mean_slope_deg"] for row in rows if row["record"] == record and row["radius_km"] == radius)
        )

    for radius in ("7", "3"):
        assert slope("best_within_30km", radius) <= slope("best_within_5km", radius)
        assert slope("best_within_5km", radius) <= slope("published", radius)
