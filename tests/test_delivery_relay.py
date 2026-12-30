"""Cargo mass, placement geometry, and far-side relay checks for DEC-010."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.halo_link import FIBER_KG_PER_KM, fiber_mass_kg, radial_length_km
from sim.night_power_sizing import NIGHT_HOURS_EQUATORIAL
from sim.pathfinder_ref import (
    correlator_mbit_s,
    format_fixed,
    gb_per_24h,
    grid_coordinates,
    halo_coordinates,
    li_ion_mass_kg,
)
from sim.delivery_relay import (
    CSV_NAME,
    MD_NAME,
    NOT_FOUND,
    apply_margin,
    battery_mass_kg,
    build_traverse,
    burst_mbit_s,
    cargo_fraction,
    check_dec005_battery,
    cluster_mass_kg,
    contact_gap_h,
    duty_multiplier,
    evaluate_study,
    implied_speed_m_s,
    landing_count,
    main,
    placement_stop_hours,
    prepare_output_dir,
    reference_subtotal_kg,
    render_csv,
    render_markdown,
    traverse_hours,
    volume_24h_gb,
    volume_gb,
    write_results,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC = REPO_ROOT / "docs" / "delivery-relay-v1.md"
DECISION = REPO_ROOT / "docs" / "decision-log.md"
README = REPO_ROOT / "README.md"


@pytest.fixture(scope="module")
def study():
    return evaluate_study()


def test_battery_reproduces_dec005(study) -> None:
    low, high = check_dec005_battery()
    assert low == li_ion_mass_kg(40.0) == battery_mass_kg(40.0)
    assert high == li_ion_mass_kg(350.0) == battery_mass_kg(350.0)
    assert format_fixed(low, 1) == "133.1"
    assert format_fixed(high, 1) == "1164.5"
    assert study.battery_low_kg == low
    assert study.battery_high_kg == high
    assert format_fixed(study.antenna_kg, 1) == "60.8"
    assert study.antenna_kg == pytest.approx(32 * 1.9)
    assert study.fiber_km == radial_length_km(8, 500.0)
    assert study.fiber_kg == fiber_mass_kg(8, 500.0, FIBER_KG_PER_KM)
    assert format_fixed(study.fiber_km, 3) == "4.000"
    assert format_fixed(study.fiber_kg, 1) == "16.0"


def test_mass_rollup_fractions_and_scaling(study) -> None:
    expected = {}
    for name, power in (("low", 40.0), ("high", 350.0)):
        for allowance in (0.0, 500.0):
            subtotal = reference_subtotal_kg(li_ion_mass_kg(power), allowance)
            margin, total = apply_margin(subtotal)
            expected[(name, allowance)] = (subtotal, margin, total)
    assert expected[("low", 0.0)][2] == pytest.approx(755.8592481203008)
    pinned = {
        ("low", 0.0): ("629.8827", "125.9765", "755.8592"),
        ("low", 500.0): ("1129.8827", "225.9765", "1355.8592"),
        ("high", 0.0): ("1661.2737", "332.2547", "1993.5284"),
        ("high", 500.0): ("2161.2737", "432.2547", "2593.5284"),
    }
    for case in study.cases:
        subtotal, margin, total = expected[(case.battery_name, case.allowance_kg)]
        assert case.subtotal_kg == pytest.approx(subtotal)
        assert case.margin_kg == pytest.approx(margin)
        assert case.total_kg == pytest.approx(total)
        assert (
            format_fixed(case.subtotal_kg, 4),
            format_fixed(case.margin_kg, 4),
            format_fixed(case.total_kg, 4),
        ) == pinned[(case.battery_name, case.allowance_kg)]
        assert format_fixed(case.subtotal_kg + case.margin_kg, 4) == format_fixed(case.total_kg, 4)
    fractions = {
        (row.battery_name, row.allowance_kg, row.capacity_t): row for row in study.fractions
    }
    assert format_fixed(fractions[("low", 0.0, 100.0)].fraction, 6) == "0.007559"
    assert format_fixed(fractions[("high", 500.0, 100.0)].fraction, 6) == "0.025935"
    assert format_fixed(fractions[("low", 0.0, 12.0)].fraction, 6) == "0.062988"
    assert format_fixed(fractions[("high", 0.0, 15.0)].fraction, 6) == "0.132902"
    assert fractions[("high", 500.0, 10.0)].landings == 1
    for row in study.fractions:
        assert row.fraction == pytest.approx(cargo_fraction(expected[(row.battery_name, row.allowance_kg)][2], row.capacity_t))
        assert row.landings == landing_count(expected[(row.battery_name, row.allowance_kg)][2], row.capacity_t)
    landings = {
        (row.n_clusters, row.battery_name, row.allowance_kg, row.deployer_mode): row.landings_100t
        for row in study.scales
    }
    assert landings[(10, "low", 0.0, "per_cluster")] == 1
    assert landings[(100, "low", 0.0, "per_cluster")] == 1
    assert landings[(100, "low", 500.0, "per_cluster")] == 2
    assert landings[(100, "low", 500.0, "shared")] == 1
    assert landings[(100, "high", 0.0, "per_cluster")] == 2
    assert landings[(100, "high", 0.0, "shared")] == 2
    assert landings[(100, "high", 500.0, "per_cluster")] == 3
    assert landings[(100, "high", 500.0, "shared")] == 3
    for row in study.scales:
        _sub, _deployer, _margin, total = cluster_mass_kg(
            row.n_clusters,
            li_ion_mass_kg(40.0 if row.battery_name == "low" else 350.0),
            row.allowance_kg,
            row.deployer_mode,
        )
        assert row.total_kg == pytest.approx(total)
        assert row.landings_100t == landing_count(total, 100.0)
        assert row.fraction_100t == pytest.approx(cargo_fraction(total, 100.0))
        if row.deployer_mode == "per_cluster":
            assert row.deployer_kg == pytest.approx(420.0 * row.n_clusters)
        else:
            assert row.deployer_kg == pytest.approx(420.0)


def test_traverse_geometry_is_exact() -> None:
    geometry = build_traverse()
    core = grid_coordinates(6, 4, 17.0)
    halo = halo_coordinates(8, 500.0)
    assert len(core) == 24
    assert len(halo) == 8
    assert geometry.start_corner_xy == (-42.5, -25.5)
    assert geometry.end_corner_xy == (-42.5, 25.5)
    assert geometry.transit_halo_index == 3
    assert format_fixed(geometry.serpentine_m, 3) == "391.000"
    assert format_fixed(geometry.corner_m, 6) == "49.563091"
    assert geometry.corner_m == pytest.approx(math.hypot(42.5, 25.5))
    assert format_fixed(geometry.core_round_trip_m, 6) == "490.126182"
    assert geometry.core_round_trip_m == pytest.approx(2.0 * geometry.corner_m + geometry.serpentine_m)
    assert format_fixed(geometry.core_return_along_rows_m, 6) == "881.126182"
    assert format_fixed(geometry.chord_m, 6) == "382.683432"
    assert geometry.chord_m == pytest.approx(2.0 * 500.0 * math.sin(math.pi / 8.0))
    assert format_fixed(geometry.halo_open_m, 6) == "3678.784027"
    assert geometry.halo_open_m == pytest.approx(1000.0 + 7.0 * geometry.chord_m)
    assert format_fixed(geometry.halo_closed_m, 6) == "4061.467459"
    assert geometry.halo_closed_m == pytest.approx(1000.0 + 8.0 * geometry.chord_m)
    assert format_fixed(geometry.halo_radial_m, 3) == "8000.000"
    assert geometry.halo_radial_m == 8000.0
    assert format_fixed(geometry.transit_m, 6) == "452.076585"
    assert format_fixed(geometry.baseline_m, 6) == "5073.063379"
    assert geometry.baseline_m == pytest.approx(
        geometry.core_round_trip_m + 2.0 * geometry.transit_m + geometry.halo_open_m
    )


def test_lunar_day_timing(study) -> None:
    assert NIGHT_HOURS_EQUATORIAL == 354.0
    assert placement_stop_hours() == 32.0
    assert format_fixed(implied_speed_m_s(5.0, 7.0), 8) == "0.01190476"
    assert format_fixed(implied_speed_m_s(5.0, 3.0), 8) == "0.02777778"
    assert format_fixed(implied_speed_m_s(5.0, 4.0), 8) == "0.02083333"
    baseline = [row for row in study.timing if row.path == "baseline"]
    assert [format_fixed(row.speed_m_s, 8) for row in baseline] == [
        "0.05000000",
        "0.10000000",
        "0.25000000",
        "0.01190476",
    ]
    pinned = {
        "0.05000000": ("28.1837", "0.079615", "60.1837", "0.170010"),
        "0.10000000": ("14.0918", "0.039807", "46.0918", "0.130203"),
        "0.25000000": ("5.6367", "0.015923", "37.6367", "0.106318"),
        "0.01190476": ("118.3715", "0.334383", "150.3715", "0.424778"),
    }
    for row in baseline:
        key = format_fixed(row.speed_m_s, 8)
        assert row.hours == pytest.approx(traverse_hours(row.distance_m, row.speed_m_s))
        assert row.hours == pytest.approx(study.traverse.baseline_m / row.speed_m_s / 3600.0)
        assert row.stop_hours == 32.0
        assert row.total_hours == pytest.approx(row.hours + 32.0)
        assert row.lunar_fraction == pytest.approx(row.hours / 354.0)
        assert row.total_lunar_fraction == pytest.approx(row.total_hours / 354.0)
        assert (
            format_fixed(row.hours, 4),
            format_fixed(row.lunar_fraction, 6),
            format_fixed(row.total_hours, 4),
            format_fixed(row.total_lunar_fraction, 6),
        ) == pinned[key]
        assert row.total_hours < 354.0
    other = [row for row in study.timing if row.path != "baseline"]
    assert other
    assert all(row.stop_hours == 0.0 for row in other)


def test_relay_burst_and_buffer(study) -> None:
    rate = correlator_mbit_s(32)
    assert study.rate_mbit_s == rate
    assert format_fixed(rate, 3) == "7.936"
    assert study.volume_24h_gb == gb_per_24h(32) == volume_24h_gb()
    assert format_fixed(study.volume_24h_gb, 4) == "85.7088"
    assert format_fixed(study.volume_night_gb, 4) == "1264.2048"
    assert study.volume_night_gb == pytest.approx(volume_gb(rate, 354.0))
    assert format_fixed(study.night_days, 2) == "14.75"
    assert format_fixed(354.0 / 24.0, 2) == "14.75"
    bursts = {format_fixed(row.duty, 2): row for row in study.bursts}
    assert format_fixed(bursts["0.05"].burst_mbit_s, 6) == "158.720000"
    assert format_fixed(bursts["0.05"].multiplier, 6) == "20.000000"
    assert format_fixed(bursts["0.15"].multiplier, 6) == "6.666667"
    assert format_fixed(bursts["0.15"].burst_mbit_s, 6) == "52.906667"
    assert format_fixed(bursts["0.85"].burst_mbit_s, 6) == "9.336471"
    assert format_fixed(bursts["1.00"].burst_mbit_s, 6) == "7.936000"
    assert bursts["0.05"].burst_mbit_s == pytest.approx(burst_mbit_s(rate, 0.05))
    assert bursts["0.15"].multiplier == pytest.approx(duty_multiplier(0.15))
    assert format_fixed(bursts["0.05"].ratio_farside, 6) == "19.840000"
    assert format_fixed(bursts["0.05"].ratio_dex, 6) == "3.691163"
    buffers = {row.outage_h: row.volume_gb for row in study.buffers}
    assert format_fixed(buffers[2.0], 4) == "7.1424"
    assert format_fixed(buffers[12.0], 4) == "42.8544"
    assert format_fixed(buffers[24.0], 4) == "85.7088"
    assert format_fixed(buffers[354.0], 4) == "1264.2048"
    gaps = {(row.period_h, format_fixed(row.duty, 2)): row for row in study.gaps}
    assert format_fixed(gaps[(10.0, "0.05")].gap_h, 4) == "9.5000"
    assert gaps[(10.0, "0.05")].gap_h == pytest.approx(contact_gap_h(10.0, 0.05))
    assert format_fixed(gaps[(10.0, "0.05")].buffer_gb, 4) == "33.9264"
    assert format_fixed(gaps[(24.0, "0.85")].gap_h, 4) == "3.6000"
    assert format_fixed(gaps[(24.0, "1.00")].gap_h, 4) == "0.0000"
    assert gaps[(24.0, "0.80")].buffer_gb == pytest.approx(volume_gb(rate, contact_gap_h(24.0, 0.80)))


def test_invalid_inputs(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        traverse_hours(100.0, 0.0)
    with pytest.raises(ValueError):
        traverse_hours(100.0, -0.05)
    with pytest.raises(ValueError):
        traverse_hours(-1.0, 0.05)
    with pytest.raises(ValueError):
        traverse_hours(100.0, True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        implied_speed_m_s(5.0, 0.0)
    with pytest.raises(ValueError):
        implied_speed_m_s(0.0, 7.0)
    with pytest.raises(ValueError):
        burst_mbit_s(7.936, 0.0)
    with pytest.raises(ValueError):
        burst_mbit_s(7.936, 1.01)
    with pytest.raises(ValueError):
        burst_mbit_s(7.936, -0.1)
    with pytest.raises(ValueError):
        duty_multiplier(0.0)
    assert burst_mbit_s(7.936, 1.0) == pytest.approx(7.936)
    with pytest.raises(ValueError):
        cargo_fraction(100.0, 0.0)
    with pytest.raises(ValueError):
        cargo_fraction(100.0, -10.0)
    with pytest.raises(ValueError):
        cargo_fraction(-1.0, 10.0)
    with pytest.raises(ValueError):
        reference_subtotal_kg(10.0, -500.0)
    with pytest.raises(ValueError):
        apply_margin(-1.0)
    with pytest.raises(ValueError):
        cluster_mass_kg(0, 10.0, 0.0, "per_cluster")
    with pytest.raises(ValueError):
        cluster_mass_kg(True, 10.0, 0.0, "per_cluster")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        cluster_mass_kg(1, 10.0, 0.0, "both")
    with pytest.raises(ValueError):
        contact_gap_h(0.0, 0.5)
    with pytest.raises(ValueError):
        contact_gap_h(10.0, 1.5)
    with pytest.raises(ValueError):
        volume_gb(0.0, 1.0)
    with pytest.raises(ValueError):
        volume_gb(1.0, -1.0)
    with pytest.raises(ValueError):
        battery_mass_kg(0.0)
    with pytest.raises(ValueError):
        battery_mass_kg(-40.0)
    with pytest.raises(ValueError):
        prepare_output_dir("")
    with pytest.raises(ValueError):
        prepare_output_dir("   ")
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError):
        prepare_output_dir(blocked)
    assert landing_count(0.0, 100.0) == 0
    assert landing_count(100000.0, 100.0) == 1
    assert landing_count(100000.1, 100.0) == 2


def test_cli_rejects_a_file_and_empty_directory(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--output-dir", ""]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert captured.out == ""
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    rejected = subprocess.run(
        [sys.executable, "-m", "sim.delivery_relay", "--output-dir", str(blocked)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1
    assert rejected.stderr.startswith("error:")
    assert rejected.stdout == ""


def test_cli_and_committed_results_are_byte_identical(tmp_path: Path, study) -> None:
    first = render_csv(study)
    second = render_csv(study)
    assert first == second
    assert render_markdown(study) == render_markdown(study)
    assert b"\r" not in first.encode("utf-8")
    csv_path, md_path = write_results(tmp_path, study)
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()
    assert csv_path.read_bytes() == first.encode("utf-8")
    completed = subprocess.run(
        [sys.executable, "-m", "sim.delivery_relay", "--output-dir", str(tmp_path / "cli")],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert completed.stderr == ""
    cli_csv = tmp_path / "cli" / CSV_NAME
    cli_md = tmp_path / "cli" / MD_NAME
    assert completed.stdout == f"{cli_csv}\n{cli_md}\n"
    assert cli_csv.read_bytes() == RESULTS_CSV.read_bytes()
    assert cli_md.read_bytes() == RESULTS_MD.read_bytes()
    again = subprocess.run(
        [sys.executable, "-m", "sim.delivery_relay", "--output-dir", str(tmp_path / "cli")],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert again.returncode == 0
    assert cli_csv.read_bytes() == RESULTS_CSV.read_bytes()
    assert b"\r" not in cli_csv.read_bytes()
    assert b"\r" not in cli_md.read_bytes()
    with RESULTS_CSV.open(newline="", encoding="utf-8") as handle:
        table = list(csv.DictReader(handle))
    assert table
    assert set(table[0]) >= {"record", "item", "quantity", "value", "result_class"}
    assert all(row["result_class"] for row in table)
    classes = {row["result_class"] for row in table}
    assert classes <= {"calculated", "planning estimate", "published"}
    low = next(row for row in table if row["item"] == "battery_low_dec005")
    high = next(row for row in table if row["item"] == "battery_high_dec005")
    assert low["value"] == "133.1"
    assert high["value"] == "1164.5"
    allowance = next(
        row for row in table if row["item"] == "allowance" and row["case"] == "allowance_kg=500"
    )
    assert allowance["result_class"] == "planning estimate"
    assert allowance["value"] == "500.0000"
    rover = next(row for row in table if row["item"] == "rover_reference")
    assert rover["result_class"] == "published"
    assert rover["value"] == "420.0"
    missing = [row for row in table if row["value"] == NOT_FOUND]
    assert {row["item"] for row in missing} >= {
        "relay_terminal",
        "core_wiring",
        "solar_power_electronics_thermal",
        "optical_terminal",
        "crane_reach",
        "hopper_landing_accuracy",
        "rover_placement_accuracy",
        "farside_site_contact_duty",
    }
    baseline = next(
        row
        for row in table
        if row["record"] == "geometry" and row["item"] == "baseline_m"
    )
    assert baseline["value"] == "5073.063379"
    burst = next(
        row
        for row in table
        if row["record"] == "relay" and row["item"] == "burst" and row["case"] == "duty=0.05"
    )
    assert burst["value"] == "158.720000"


def test_docs_pin_the_decision() -> None:
    doc = DOC.read_text(encoding="utf-8")
    decision = DECISION.read_text(encoding="utf-8")
    readme = README.read_text(encoding="utf-8")
    results = RESULTS_MD.read_text(encoding="utf-8")
    assert "## DEC-010:" in decision
    body = decision[decision.index("## DEC-010:") :]
    assert "Accepted (2026-12-30), decision point" in body
    link = "[issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13)"
    assert link in body
    assert link in doc
    assert "ISSUE_LINK_PLACEHOLDER" not in decision
    assert "ISSUE_LINK_PLACEHOLDER" not in doc
    assert "reversible" in body.lower()
    assert "sim/delivery_relay.py" in body
    for label in ("(a)", "(b)", "(c)", "(d)"):
        assert label in body
        assert label in doc
    assert "not found in the sources reviewed" in doc
    assert "not found in the sources reviewed" in results
    assert "python3 -m sim.delivery_relay" in doc
    assert "docs/delivery-relay-v1.md" in readme
    assert "python3 -m sim.delivery_relay" in readme
    assert "GDAL and rasterio; hardware trades; web interfaces." in readme
    for token in (
        "133.1",
        "1164.5",
        "60.8",
        "16.0",
        "755.8592",
        "2593.5284",
        "391.000",
        "49.563091",
        "490.126182",
        "382.683432",
        "3678.784027",
        "4061.467459",
        "8000.000",
        "452.076585",
        "5073.063379",
        "7.936",
        "85.7088",
        "1264.2048",
        "6.666667",
        "158.720000",
        "7.1424",
        "42.8544",
        "0.01190476",
        "60.1837",
        "RA.479-5",
        "DEC-007",
        "DEC-009",
        "planning estimate",
        "published",
        "calculated",
    ):
        assert token in doc
        assert token in results
    for line in results.splitlines():
        if line.startswith("|"):
            assert line in doc
    assert "Starship lunar cargo performance is not demonstrated" in doc
    assert "Nick" in body
