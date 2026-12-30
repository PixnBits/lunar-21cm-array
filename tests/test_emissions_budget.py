"""Hand checks and document pins for the emissions budget."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.emissions_budget import (
    A_EFF_M2,
    AREA_DIPOLE,
    AREA_PLANNING,
    BASSETT_GALAXY_K,
    BASSETT_RFI_ABOVE_DB,
    B_PS_HZ,
    CHANNEL_HZ,
    CSV_HEADERS,
    DUMP_S,
    ETA0_OHM,
    FEEDTHROUGHS,
    GLOBAL_B_HZ,
    KB_J_PER_K,
    ROLE_NEAR,
    ROLE_REFERENCE,
    ROLE_UPPER,
    SUM_COHERENT,
    SUM_INCOHERENT,
    T_INT_S,
    T_LIMIT_K,
    attenuation_db,
    bassett_ratio_db,
    coupling_role,
    criterion2_temperature_k,
    dipole_collecting_area_m2,
    distance_cases,
    emitter_counts,
    equivalent_temperature_k,
    evaluate_study,
    field_at_distance_v_per_m,
    field_v_per_m,
    format_db,
    format_fixed,
    format_sig,
    is_near_field,
    layout_counts,
    near_field_boundary_m,
    power_flux_w_m2,
    re102_bandwidth_hz,
    received_power_w,
    remaining_enclosure_db,
    render_csv,
    render_markdown,
    require_re102_flat_band,
    sky_temperature_k,
    study_frequencies_hz,
    sum_factor_db,
    summed_temperature_k,
    table_blocks,
    temperature_ratio_db,
    write_results,
)
from sim.pathfinder_ref import (
    C_M_S,
    Z_EVAL,
    observed_frequency_hz,
    radiometer_noise_mk,
    system_temperature_k,
    wavelength_m,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / "emissions_budget_v1.csv"
RESULTS_MD = REPO_ROOT / "results" / "emissions_budget_v1.md"
DOC = REPO_ROOT / "docs" / "emissions-budget-v1.md"
DECISION = REPO_ROOT / "docs" / "decision-log.md"
README = REPO_ROOT / "README.md"


def _section(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    finish = text.index(end, begin)
    return text[begin:finish]


def test_sky_temperature_at_study_frequencies() -> None:
    frequencies = study_frequencies_hz()
    assert frequencies == (5.0e6, 17.0e6, observed_frequency_hz(Z_EVAL), 50.0e6)
    assert format_fixed(frequencies[2] / 1e6, 6) == "27.315495"
    assert sky_temperature_k(50.0e6) == pytest.approx(5000.0)
    assert sky_temperature_k(5.0e6) == pytest.approx(5000.0 * 10.0**2.5)
    assert sky_temperature_k(17.0e6) == pytest.approx(5000.0 * (17.0 / 50.0) ** -2.5)
    assert sky_temperature_k(frequencies[2]) == pytest.approx(
        5000.0 * (frequencies[2] / 50.0e6) ** -2.5
    )
    for nu in frequencies:
        assert sky_temperature_k(nu) == pytest.approx(system_temperature_k(nu))


def test_wavelengths_match_the_stated_two_decimals() -> None:
    labels = [format_fixed(wavelength_m(nu), 2) for nu in study_frequencies_hz()]
    assert labels == ["59.96", "17.63", "10.98", "6.00"]
    for nu in study_frequencies_hz():
        assert wavelength_m(nu) == pytest.approx(C_M_S / nu)


def test_bassett_check_is_77_db_at_one_decimal() -> None:
    ratio = bassett_ratio_db()
    expected = 10.0 * math.log10(BASSETT_GALAXY_K * 10.0 ** (BASSETT_RFI_ABOVE_DB / 10.0) / T_LIMIT_K)
    assert ratio == pytest.approx(expected)
    assert format_fixed(ratio, 1) == "77.0"
    assert format_db(ratio) == "76.990"
    sky_ratio = temperature_ratio_db(sky_temperature_k(17.0e6), T_LIMIT_K)
    assert sky_ratio != pytest.approx(ratio)


def test_allowed_levels_use_the_stricter_criterion() -> None:
    study = evaluate_study()
    assert [point.binding for point in study.spectrum] == [
        "criterion_1",
        "criterion_2",
        "criterion_2",
        "criterion_2",
    ]
    for point in study.spectrum:
        chosen = point.chosen.temperature_k
        assert point.criterion1_k == pytest.approx(T_LIMIT_K)
        assert chosen == pytest.approx(point.tsky_k / math.sqrt(B_PS_HZ * T_INT_S))
        assert point.adopted_k == pytest.approx(min(point.criterion1_k, chosen))
        assert point.sky_ratio_db == pytest.approx(
            10.0 * math.log10(point.tsky_k / T_LIMIT_K)
        )
        assert point.chosen.array_temperature_k == pytest.approx(
            radiometer_noise_mk(point.tsky_k, study.array_n, B_PS_HZ, T_INT_S) / 1000.0
        )
    # 12 kHz over 1000 h is looser than 15 mK at every study frequency.
    for point in study.spectrum:
        channel = next(level for level in point.levels if level.integration.name == "12kHz_1000h")
        assert channel.temperature_k == pytest.approx(
            point.tsky_k / math.sqrt(CHANNEL_HZ * T_INT_S)
        )
        assert channel.temperature_k > T_LIMIT_K


def test_criterion2_matches_the_radiometer_helper() -> None:
    assert CHANNEL_HZ == pytest.approx(12_000.0)
    assert criterion2_temperature_k(5000.0, 1.0e6, 1.0e4, 1) == pytest.approx(
        5000.0 / math.sqrt(1.0e6 * 1.0e4)
    )
    assert criterion2_temperature_k(5000.0, GLOBAL_B_HZ, T_INT_S, 32) == pytest.approx(
        radiometer_noise_mk(5000.0, 32, GLOBAL_B_HZ, T_INT_S) / 1000.0
    )
    short = criterion2_temperature_k(5000.0, CHANNEL_HZ, DUMP_S, 1)
    long = criterion2_temperature_k(5000.0, CHANNEL_HZ, T_INT_S, 1)
    assert short / long == pytest.approx(math.sqrt(T_INT_S / DUMP_S))


def test_field_conversion_and_distance_scaling() -> None:
    assert field_v_per_m(0.0) == pytest.approx(1.0e-6)
    assert field_v_per_m(120.0) == pytest.approx(1.0)
    assert field_v_per_m(24.0) == pytest.approx(10.0 ** ((24.0 - 120.0) / 20.0))
    assert field_at_distance_v_per_m(2.0, 1.0) == pytest.approx(2.0)
    assert field_at_distance_v_per_m(2.0, 17.0) == pytest.approx(2.0 / 17.0)


def test_near_field_flags() -> None:
    frequencies = study_frequencies_hz()
    assert is_near_field(1.0, frequencies[0])
    assert is_near_field(1.0, frequencies[1])
    assert is_near_field(1.0, frequencies[2])
    assert not is_near_field(1.0, frequencies[3])
    for nu in frequencies:
        boundary = near_field_boundary_m(nu)
        assert boundary == pytest.approx(wavelength_m(nu) / (2.0 * math.pi))
        assert not is_near_field(boundary, nu)
        assert is_near_field(boundary * 0.5, nu)
        assert not is_near_field(17.0, nu)
        assert not is_near_field(500.0, nu)
        assert not is_near_field(1000.0, nu)


def test_re102_bandwidth_follows_table_ii() -> None:
    assert re102_bandwidth_hz(5.0e6) == pytest.approx(10.0e3)
    assert re102_bandwidth_hz(17.0e6) == pytest.approx(10.0e3)
    assert re102_bandwidth_hz(observed_frequency_hz(Z_EVAL)) == pytest.approx(10.0e3)
    assert re102_bandwidth_hz(29.9e6) == pytest.approx(10.0e3)
    assert re102_bandwidth_hz(30.0e6) == pytest.approx(100.0e3)
    assert re102_bandwidth_hz(50.0e6) == pytest.approx(100.0e3)
    assert re102_bandwidth_hz(1.0e9) == pytest.approx(100.0e3)
    require_re102_flat_band(2.0e6)
    require_re102_flat_band(100.0e6)


def test_coupling_temperature_hand_value() -> None:
    # 50 MHz, 24 dBµV/m, 17 m, A = 30 m^2, RE102 bandwidth 100 kHz, N = 1.
    field = 10.0 ** ((24.0 - 120.0) / 20.0) / 17.0
    flux = field * field / ETA0_OHM
    power = flux * A_EFF_M2
    expected = power / (KB_J_PER_K * 100.0e3)
    assert power_flux_w_m2(field) == pytest.approx(flux)
    assert received_power_w(flux, A_EFF_M2) == pytest.approx(power)
    assert equivalent_temperature_k(power, 100.0e3) == pytest.approx(expected)
    study = evaluate_study()
    row = next(
        item
        for item in study.rows
        if item.spectrum.nu_hz == 50.0e6
        and item.emitter.limit_dbuv_m == 24.0
        and item.distance.role == "core_spacing"
        and item.area_name == AREA_PLANNING
        and item.n_emitters == 1
        and item.sum_mode == SUM_INCOHERENT
    )
    assert row.t_emitter_k == pytest.approx(expected)
    assert row.a_req_adopted_db == pytest.approx(
        10.0 * math.log10(expected / row.spectrum.adopted_k)
    )
    assert row.coupling_role == ROLE_REFERENCE
    assert row.near_field is False


def test_dipole_area_and_coupling_roles() -> None:
    nu = 5.0e6
    expected = 1.64 * (C_M_S / nu) ** 2 / (4.0 * math.pi)
    assert dipole_collecting_area_m2(nu) == pytest.approx(expected)
    assert coupling_role(AREA_DIPOLE, False) == ROLE_UPPER
    assert coupling_role(AREA_PLANNING, False) == ROLE_REFERENCE
    assert coupling_role(AREA_DIPOLE, True) == ROLE_NEAR
    assert coupling_role(AREA_PLANNING, True) == ROLE_NEAR
    study = evaluate_study()
    own_dipole = next(
        row
        for row in study.rows
        if row.spectrum.nu_hz == 50.0e6
        and row.distance.role == "own_electronics"
        and row.area_name == AREA_DIPOLE
        and row.n_emitters == 1
    )
    low_dipole = next(
        row
        for row in study.rows
        if row.spectrum.nu_hz == 5.0e6
        and row.distance.role == "own_electronics"
        and row.area_name == AREA_DIPOLE
        and row.n_emitters == 1
    )
    assert own_dipole.coupling_role == ROLE_UPPER
    assert low_dipole.coupling_role == ROLE_NEAR


def test_n_summation_and_attenuation_identity() -> None:
    assert summed_temperature_k(2.0, 4, False) == pytest.approx(8.0)
    assert summed_temperature_k(2.0, 4, True) == pytest.approx(32.0)
    assert sum_factor_db(4, False) == pytest.approx(10.0 * math.log10(4.0))
    assert sum_factor_db(31, True) == pytest.approx(20.0 * math.log10(31.0))
    assert attenuation_db(1000.0, 0.015) == pytest.approx(10.0 * math.log10(1000.0 / 0.015))
    study = evaluate_study()
    assert study.emitter_counts == (1, 4, 23, 31)
    assert layout_counts() == (24, 32, 32)
    assert [item.role for item in distance_cases()] == [
        "own_electronics",
        "core_spacing",
        "halo_radius",
        "p32_max_baseline",
    ]
    assert distance_cases()[1].meters == pytest.approx(17.0)
    assert distance_cases()[2].meters == pytest.approx(500.0)
    assert distance_cases()[3].meters == pytest.approx(1000.0)
    index = {
        (
            row.spectrum.nu_hz,
            row.emitter.name,
            row.distance.role,
            row.area_name,
            row.n_emitters,
            row.sum_mode,
        ): row
        for row in study.rows
    }
    for row in study.rows:
        base = index[
            (
                row.spectrum.nu_hz,
                row.emitter.name,
                row.distance.role,
                row.area_name,
                1,
                SUM_INCOHERENT,
            )
        ]
        if row.sum_mode == SUM_INCOHERENT:
            extra = 10.0 * math.log10(row.n_emitters)
        else:
            extra = 20.0 * math.log10(row.n_emitters)
        assert row.a_req_adopted_db == pytest.approx(base.a_req_adopted_db + extra, abs=1e-6)
        assert row.a_req_adopted_db == pytest.approx(
            max(row.a_req_criterion1_db, row.a_req_by_integration_db[0]),
            abs=1e-6,
        )
        assert row.t_emitter_k == pytest.approx(
            base.t_single_k * (row.n_emitters**2 if row.sum_mode == SUM_COHERENT else row.n_emitters)
        )


def test_filter_margin_is_floored_at_zero() -> None:
    assert remaining_enclosure_db(10.0, 21.0) == 0.0
    assert remaining_enclosure_db(21.0, 21.0) == 0.0
    assert remaining_enclosure_db(22.0, 21.0) == pytest.approx(1.0)
    assert remaining_enclosure_db(-5.0, 21.0) == 0.0
    assert [item.il_10mhz_db for item in FEEDTHROUGHS] == [21.0, 34.0, 40.0, 52.0, 60.0, 74.0]
    study = evaluate_study()
    for row in study.rows:
        for loss, remain in zip((item.il_10mhz_db for item in FEEDTHROUGHS), row.remain_db):
            assert remain == pytest.approx(max(0.0, row.a_req_adopted_db - loss))
            assert remain >= 0.0


def test_stricter_limit_is_computable() -> None:
    base = evaluate_study()
    stricter = evaluate_study(1.0e-3)
    assert stricter.spectrum[0].adopted_k == pytest.approx(1.0e-3)
    assert stricter.spectrum[0].binding == "criterion_1"
    # At 50 MHz the chosen radiometer is already below 1 mK, so the row is unchanged.
    assert stricter.spectrum[3].adopted_k == pytest.approx(base.spectrum[3].adopted_k)
    delta = 10.0 * math.log10(T_LIMIT_K / 1.0e-3)
    base_row = next(
        row
        for row in base.rows
        if row.spectrum.nu_hz == 5.0e6 and row.n_emitters == 1 and row.sum_mode == SUM_INCOHERENT
    )
    strict_row = next(
        row
        for row in stricter.rows
        if row.spectrum.nu_hz == 5.0e6
        and row.emitter.name == base_row.emitter.name
        and row.distance.role == base_row.distance.role
        and row.area_name == base_row.area_name
        and row.n_emitters == 1
        and row.sum_mode == SUM_INCOHERENT
    )
    assert strict_row.t_emitter_k == pytest.approx(base_row.t_emitter_k)
    assert strict_row.a_req_adopted_db == pytest.approx(base_row.a_req_adopted_db + delta)


@pytest.mark.parametrize(
    "call",
    [
        lambda: sky_temperature_k(0.0),
        lambda: sky_temperature_k(-1.0),
        lambda: sky_temperature_k(float("nan")),
        lambda: sky_temperature_k(True),  # type: ignore[arg-type]
        lambda: field_v_per_m(float("nan")),
        lambda: field_v_per_m(True),  # type: ignore[arg-type]
        lambda: field_at_distance_v_per_m(-0.1, 1.0),
        lambda: field_at_distance_v_per_m(1.0, 0.0),
        lambda: is_near_field(0.0, 5.0e6),
        lambda: is_near_field(1.0, 0.0),
        lambda: power_flux_w_m2(-1.0),
        lambda: power_flux_w_m2(1.0, eta_ohm=0.0),
        lambda: dipole_collecting_area_m2(0.0),
        lambda: dipole_collecting_area_m2(5.0e6, directivity=0.0),
        lambda: received_power_w(-1.0, 1.0),
        lambda: received_power_w(1.0, 0.0),
        lambda: equivalent_temperature_k(-1.0, 1.0),
        lambda: equivalent_temperature_k(1.0, 0.0),
        lambda: re102_bandwidth_hz(150.0e3),
        lambda: re102_bandwidth_hz(1.0e9 + 1.0),
        lambda: require_re102_flat_band(1.0e6),
        lambda: require_re102_flat_band(101.0e6),
        lambda: sum_factor_db(0, False),
        lambda: sum_factor_db(True, False),  # type: ignore[arg-type]
        lambda: sum_factor_db(2, "yes"),  # type: ignore[arg-type]
        lambda: summed_temperature_k(0.0, 1, False),
        lambda: summed_temperature_k(1.0, 1, 1),  # type: ignore[arg-type]
        lambda: attenuation_db(0.0, 0.015),
        lambda: attenuation_db(1.0, 0.0),
        lambda: remaining_enclosure_db(float("nan"), 21.0),
        lambda: remaining_enclosure_db(10.0, float("inf")),
        lambda: bassett_ratio_db(galaxy_k=0.0),
        lambda: bassett_ratio_db(t_limit_k=-0.015),
        lambda: criterion2_temperature_k(5000.0, 0.0, 1.0, 1),
        lambda: criterion2_temperature_k(5000.0, 1.0, 1.0, 0),
        lambda: evaluate_study(0.0),
        lambda: evaluate_study(-0.015),
        lambda: coupling_role("", False),
        lambda: coupling_role(AREA_DIPOLE, 1),  # type: ignore[arg-type]
        lambda: temperature_ratio_db(-1.0, 1.0),
    ],
)
def test_invalid_inputs_raise(call) -> None:
    with pytest.raises(ValueError):
        call()


def test_cli_writes_both_files(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "sim.emissions_budget", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    csv_path = tmp_path / "emissions_budget_v1.csv"
    md_path = tmp_path / "emissions_budget_v1.md"
    assert csv_path.is_file()
    assert md_path.is_file()
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    again = subprocess.run(
        [sys.executable, "-m", "sim.emissions_budget", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert again.returncode == 0
    assert again.stdout == completed.stdout
    study = evaluate_study()
    assert csv_path.read_bytes() == render_csv(study).encode("utf-8")
    assert md_path.read_bytes() == render_markdown(study).encode("utf-8")


def test_budget_grid_shape_and_positive_adopted_requirement() -> None:
    study = evaluate_study()
    assert len(study.rows) == 4 * 3 * 4 * 2 * 4 * 2
    assert len(CSV_HEADERS) == len(render_csv(study).splitlines()[0].split(","))
    single = [
        row
        for row in study.rows
        if row.n_emitters == 1 and row.sum_mode == SUM_INCOHERENT
    ]
    assert min(row.a_req_adopted_db for row in single) > 0.0
    core = [row for row in single if row.distance.role == "core_spacing"]
    assert all(not row.near_field for row in core)
    closed = [
        row
        for row in core
        if row.remain_db[-1] == 0.0
    ]
    assert len(closed) == 1
    assert closed[0].spectrum.nu_hz == pytest.approx(50.0e6)
    assert closed[0].emitter.limit_dbuv_m == pytest.approx(24.0)
    assert closed[0].area_name == AREA_DIPOLE


def test_committed_results_match_regeneration(tmp_path: Path) -> None:
    csv_path, md_path = write_results(tmp_path)
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()
    with RESULTS_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 768
    assert rows[0]["nu_mhz"] == "5.000000"
    assert rows[0]["binding"] == "criterion_1"
    assert rows[0]["b_meas_hz"] == "10000"
    fifty = next(
        row
        for row in rows
        if row["nu_mhz"] == "50.000000"
        and row["emitter"] == "fixed_wing_external_helicopter"
        and row["distance_role"] == "own_electronics"
        and row["n_emitters"] == "1"
        and row["sum_mode"] == "incoherent"
        and row["area"] == AREA_DIPOLE
    )
    assert fifty["near_field"] == "no"
    assert fifty["b_meas_hz"] == "100000"
    assert fifty["coupling_role"] == ROLE_UPPER


def test_doc_embeds_generated_tables() -> None:
    study = evaluate_study()
    doc = DOC.read_text(encoding="utf-8")
    results = RESULTS_MD.read_text(encoding="utf-8")
    for block in table_blocks(study):
        assert block in doc
        assert block in results
    assert "not found in the sources reviewed" in doc
    assert "not found in the sources reviewed" in results
    assert "Nick" in _section(doc, "## 8. 2027 tests", "## 9. Open items")
    assert "[issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6)" in doc


def test_findings_and_dec007_pin_model_numbers() -> None:
    study = evaluate_study()
    doc = DOC.read_text(encoding="utf-8")
    findings = _section(doc, "## 7. Findings", "## 8. 2027")
    decision = DECISION.read_text(encoding="utf-8")
    decision = decision[decision.index("## DEC-007:") :]
    tokens = [
        "77.0",
        "76.990",
        format_fixed(study.spectrum[0].adopted_k * 1000.0, 3),
        format_fixed(study.spectrum[1].adopted_k * 1000.0, 3),
        format_fixed(study.spectrum[2].adopted_k * 1000.0, 3),
        format_fixed(study.spectrum[3].adopted_k * 1000.0, 3),
        "criterion_1",
        "criterion_2",
        "69.735",
        "107.182",
        "75.756",
        "1.756",
        "6.021",
        "34.344",
        "131.791",
        "59.96",
        "17.63",
        "10.98",
        "6.00",
    ]
    for token in tokens:
        assert token in findings
        assert token in decision
    assert "Accepted (2026-12-29), decision point" in decision
    assert "reversible" in decision.lower()
    assert "sim/emissions_budget.py" in decision
    for label in ("(a)", "(b)", "(c)", "(d)"):
        assert label in decision
    assert "every element" in decision
    assert "every link option" in decision
    assert "docs/emissions-budget-v1.md" in README.read_text(encoding="utf-8")
    assert "sim.emissions_budget" in README.read_text(encoding="utf-8")
