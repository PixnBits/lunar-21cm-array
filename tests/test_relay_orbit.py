"""Far-side relay contact, blackout, buffer, and burst checks."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.delivery_relay import GB_BYTES, burst_mbit_s, correlator_rate_mbit_s, volume_gb
from sim.halo_link import LUNAR_RADIUS_KM
from sim.pathfinder_ref import format_fixed
from sim.relay_orbit import (
    COARSE_STEP_S,
    CRITICAL_INCLINATION_RAD,
    ELFO_ECCENTRICITY,
    EQUATORIAL_SITE_ID,
    MEAN_EARTH_MOON_KM,
    CSV_NAME,
    MD_NAME,
    axial_elevation_deg,
    contact_duration,
    elevation_deg,
    evaluate_study,
    gamma_max_rad,
    horizon_gamma_error,
    kepler_max_residual,
    kepler_position,
    l2_axis_elevation_error,
    render_csv,
    render_markdown,
    rotate_z,
    segment_sphere_margin_km,
    semi_major_from_period_h,
    spherical_cap_errors,
    time_grid,
    write_results,
    _build_polar_trajectory,
    _contact_all_masks,
    _contact_polar_masks,
    _los_series,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / "relay-orbit-v1.md"


@pytest.fixture(scope="module")
def study():
    result = evaluate_study()
    assert result.sane
    return result


def test_kepler_residual_is_below_the_tolerance() -> None:
    assert kepler_max_residual() < 1.0e-12


def test_l2_axis_and_earth_occultation(study) -> None:
    assert l2_axis_elevation_error(study.l2_km) < 1.0e-6
    blocked = segment_sphere_margin_km(
        (-study.l2_km, 0.0, 0.0),
        (MEAN_EARTH_MOON_KM, 0.0, 0.0),
    )
    clear = segment_sphere_margin_km(
        (-study.l2_km, 20000.0, 0.0),
        (MEAN_EARTH_MOON_KM, 0.0, 0.0),
    )
    assert blocked < 0.0
    assert clear > 0.0
    assert format_fixed(blocked, 4) == "-1738.0000"
    site = next(item for item in study.sites if item.site_id == EQUATORIAL_SITE_ID)
    numeric = elevation_deg(site.moon_xyz, (-study.l2_km, 0.0, 0.0))
    closed = axial_elevation_deg(site.lat_deg, site.lon_deg, study.l2_km)
    assert abs(numeric - closed) < 1.0e-6


def test_apoapsis_hemisphere() -> None:
    semi_major = semi_major_from_period_h(12.0)
    south = kepler_position(
        semi_major,
        ELFO_ECCENTRICITY,
        CRITICAL_INCLINATION_RAD,
        math.radians(90.0),
        0.0,
        math.pi,
    )
    north = kepler_position(
        semi_major,
        ELFO_ECCENTRICITY,
        CRITICAL_INCLINATION_RAD,
        math.radians(270.0),
        0.0,
        math.pi,
    )
    assert south[2] < 0.0
    assert north[2] > 0.0


def test_sites_and_scope(study) -> None:
    assert [site.site_id for site in study.sites] == [
        "ISAEV",
        "MARE_MOSCOVIENSE",
        "TSIOLKOVSKY",
        EQUATORIAL_SITE_ID,
    ]
    assert study.sites[0].lat_deg == -17.5
    assert study.sites[0].lon_deg == 147.9
    assert study.sites[1].lat_deg == 27.7
    assert study.sites[1].lon_deg == 151.6
    assert study.sites[2].lat_deg == -22.3
    assert study.sites[2].lon_deg == 128.8
    assert study.sites[3].reference
    rows = render_csv(study)
    assert "adopted" in rows
    assert "open" in rows
    table = list(csv.DictReader(rows.splitlines()))
    dec = next(row for row in table if row["item"] == "dec010")
    issue = next(row for row in table if row["item"] == "issue_13")
    assert dec["value"] == "adopted"
    assert issue["value"] == "open"


def test_delivery_relay_identities(study) -> None:
    rate = correlator_rate_mbit_s()
    assert format_fixed(rate, 6) == "7.936000"
    assert format_fixed(study.rate_mbit_s, 6) == "7.936000"
    assert format_fixed(burst_mbit_s(rate, 0.85), 6) == "9.336471"
    assert format_fixed(burst_mbit_s(rate, 0.05), 6) == "158.720000"
    assert GB_BYTES == 1.0e9
    assert LUNAR_RADIUS_KM == 1738.0
    for row in study.coverage:
        assert row.burst_mbit_s == burst_mbit_s(rate, row.duty)
        assert row.buffer_gap_gb == pytest.approx(volume_gb(rate, row.blackout_h))
        assert 0.0 <= row.duty <= 1.0
        assert row.joint_duty <= row.duty + 1.0e-12


def test_monotonicity_and_spherical_cap(study) -> None:
    duties: dict[tuple[str, str, float], float] = {}
    for row in study.coverage:
        duties[(row.site_id, row.orbit_id, row.mask_deg)] = row.duty
    masks = (5.0, 10.0, 20.0)
    orbits = []
    for row in study.coverage:
        if row.orbit_id not in orbits:
            orbits.append(row.orbit_id)
    for site in study.sites:
        for orbit_id in orbits:
            values = [duties[(site.site_id, orbit_id, mask)] for mask in masks]
            assert values[0] + 1.0e-9 >= values[1] >= values[2] - 1.0e-9
    for altitude in (100.0, 500.0):
        tag = format_fixed(altitude, 0)
        for site in study.sites:
            for mask in masks:
                values = [
                    duties[(site.site_id, f"polar{tag}_n{count}", mask)]
                    for count in (1, 2, 3)
                ]
                assert values[2] + 1.0e-9 >= values[1] >= values[0] - 1.0e-9
    worst, passed, _rows = spherical_cap_errors()
    assert passed
    assert worst <= 1.0e-4
    assert horizon_gamma_error() < 1.0e-12
    radius = LUNAR_RADIUS_KM + 100.0
    assert gamma_max_rad(0.0, LUNAR_RADIUS_KM, radius) == pytest.approx(
        math.acos(LUNAR_RADIUS_KM / radius)
    )


def test_polar_central_angle_matches_the_grid() -> None:
    duration = 6.0 * 3600.0
    times = time_grid(duration, COARSE_STEP_S)
    trajectory = _build_polar_trajectory(times, 100.0, 0.3)
    site_xyz = rotate_z((LUNAR_RADIUS_KM, 0.0, 0.0), 0.4)

    def site_fn(_instant: float, fixed: tuple[float, float, float] = site_xyz) -> tuple[float, float, float]:
        return fixed

    grid_sites = tuple(site_xyz for _ in times)
    _verticals, slants, elevations = _los_series(trajectory.positions, grid_sites)
    grid = _contact_all_masks(
        trajectory,
        times,
        elevations,
        slants,
        0.0,
        site_fn,
        (10.0,),
    )[10.0]
    polar = _contact_polar_masks(trajectory, times, 0.0, site_xyz, (10.0,))[10.0]
    assert abs(contact_duration(grid) - contact_duration(polar)) < 0.05


def test_generated_tables_are_in_the_report() -> None:
    report = DOC_PATH.read_text(encoding="utf-8")
    assert "DEC-010 remains the adopted decision" in report
    assert "Issue #13 remains open" in report
    blocks: list[str] = []
    current: list[str] = []
    for line in RESULTS_MD.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            current.append(line)
        elif current:
            blocks.append("\n".join(current))
            current = []
    if current:
        blocks.append("\n".join(current))
    assert len(blocks) >= 8
    for block in blocks:
        assert block in report


def test_cli_matches_the_written_results(tmp_path: Path, study) -> None:
    text = render_csv(study)
    assert text.encode("utf-8") == RESULTS_CSV.read_bytes()
    assert render_markdown(study).encode("utf-8") == RESULTS_MD.read_bytes()
    assert b"\r" not in RESULTS_CSV.read_bytes()
    completed = subprocess.run(
        [sys.executable, "-m", "sim.relay_orbit", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert completed.stderr == ""
    csv_path = tmp_path / CSV_NAME
    md_path = tmp_path / MD_NAME
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()


def test_write_results_rejects_a_file(tmp_path: Path) -> None:
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError):
        write_results(blocked, study=None)
