"""Hand checks for the analytic dipole-on-regolith model."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.dipole_regolith import (
    CSV_HEADERS,
    EPS_FARSIDE,
    FRONT_50_DIRECT,
    FRONT_50_TUNED,
    FRONT_HIGH_Z,
    WIRE_RADIUS_M,
    build_row,
    ci,
    csv_cells,
    dipole_impedance,
    effective_permittivity,
    evaluate_study,
    ideal_halfwave_hz,
    mismatch_efficiency,
    p32_element_count,
    power_attenuation_length_m,
    regolith_density_g_cm3,
    regolith_eps_real,
    regolith_loss_tangent,
    render_csv,
    render_markdown,
    require_option,
    resonance_hz,
    si,
    sinusoidal_directivity,
    sky_fraction,
    wavelength_eff_m,
    write_results,
)
from sim.pathfinder_ref import (
    A_EFF_M2,
    B_PS_HZ,
    C_M_S,
    T_INT_S,
    Z_EVAL,
    format_fixed,
    observed_frequency_hz,
    point_source_rms_mjy,
    system_temperature_k,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / "dipole_regolith_v1.csv"
RESULTS_MD = REPO_ROOT / "results" / "dipole_regolith_v1.md"
DOC = REPO_ROOT / "docs" / "dipole-regolith-v1.md"
DECISION = REPO_ROOT / "docs" / "decision-log.md"
README = REPO_ROOT / "README.md"


def _section(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    finish = text.index(end, begin)
    return text[begin:finish]


def test_si_ci_known_values() -> None:
    assert si(1.0) == pytest.approx(0.946083070367183, abs=1e-12)
    assert ci(1.0) == pytest.approx(0.33740392290096813, abs=1e-12)
    assert si(math.pi) == pytest.approx(1.8519370519824662, abs=1e-12)
    assert ci(math.pi) == pytest.approx(0.07366791204642556, abs=1e-12)
    assert si(20.0) == pytest.approx(1.54824170104344, abs=1e-8)
    assert ci(20.0) == pytest.approx(0.04441982084535, abs=1e-8)
    assert si(30.0) == pytest.approx(1.56675654003035, abs=1e-8)
    assert ci(30.0) == pytest.approx(-0.03303241728207, abs=1e-8)
    assert si(-1.0) == pytest.approx(-si(1.0))
    assert si(0.0) == 0.0


def test_free_space_half_wave_impedance() -> None:
    # L = lambda/2 at lambda = 10 m.
    impedance = dipole_impedance(C_M_S / 10.0, 5.0, WIRE_RADIUS_M, 1.0)
    assert abs(impedance.r_ohm - 73.1) < 0.1
    assert abs(impedance.x_ohm - 42.5) < 0.1
    assert impedance.x_ohm > 0.0
    assert impedance.sin_half == pytest.approx(1.0)


def test_short_dipole_limit() -> None:
    wavelength = 300.0
    length = 0.01 * wavelength
    impedance = dipole_impedance(C_M_S / wavelength, length, 1.0e-4, 1.0)
    expected = 20.0 * math.pi**2 * (length / wavelength) ** 2
    assert abs(impedance.r_ohm - expected) / expected < 1.0e-3
    assert impedance.x_ohm < 0.0


def test_eps_eff_limits_and_monotonic_wavelength() -> None:
    assert effective_permittivity(1.0, "surface") == 1.0
    assert effective_permittivity(1.0, "elevated") == 1.0
    assert effective_permittivity(3.0, "surface") == pytest.approx(2.0)
    assert effective_permittivity(3.0, "elevated") == 1.0
    lengths = [wavelength_eff_m(frequency, 1.2) for frequency in (5.0e6, 10.0e6, 50.0e6)]
    assert lengths[0] > lengths[1] > lengths[2]
    assert wavelength_eff_m(10.0e6, 1.0) == pytest.approx(C_M_S / 10.0e6)


def test_itu_surface_density_and_permittivity() -> None:
    density = regolith_density_g_cm3(0.0)
    assert abs(density - 1.1014) < 1.0e-4
    assert abs(regolith_eps_real(density) - 2.050) < 1.0e-3
    assert format_fixed(density, 4) == "1.1014"
    deeper = regolith_density_g_cm3(1.0)
    assert deeper > density
    loss_low = regolith_loss_tangent(5.0e6, density, 19.0)
    loss_high = regolith_loss_tangent(50.0e6, density, 19.0)
    assert loss_high > loss_low


def test_sky_fraction_at_eps_r_3() -> None:
    fraction = sky_fraction(3.0)
    assert abs(fraction - 0.1614) < 1.0e-4
    assert format_fixed(fraction, 6) == "0.161390"
    assert sky_fraction(2.05) > fraction > sky_fraction(3.85)


def test_mismatch_efficiency_bounds_and_conjugate_match() -> None:
    assert mismatch_efficiency(50.0, 10.0, 50.0, -10.0) == 1.0
    assert 0.0 <= mismatch_efficiency(10.0, 100.0, 50.0, 0.0) <= 1.0
    rows = evaluate_study()
    for row in rows:
        if row.eta_m is not None:
            assert 0.0 <= row.eta_m <= 1.0
        assert row.eta_rad_upper >= row.eta_rad_lower
        assert row.a_del_eta1_upper_m2 + 1.0e-9 >= row.a_del_eta1_lower_m2
        assert row.a_del_eta1_lower_m2 + 1.0e-9 >= row.a_del_eta_rad_lower_m2


def test_placeholder_ds_at_z51_is_11_040() -> None:
    frequency = observed_frequency_hz(Z_EVAL)
    assert format_fixed(frequency / 1.0e6, 6) == "27.315495"
    rms = point_source_rms_mjy(
        system_temperature_k(frequency),
        A_EFF_M2,
        p32_element_count(),
        B_PS_HZ,
        T_INT_S,
    )
    assert format_fixed(rms, 3) == "11.040"
    assert p32_element_count() == 32


def test_resonance_lies_below_the_ideal_half_wave() -> None:
    ideal = ideal_halfwave_hz(10.0, 1.0)
    found = resonance_hz(10.0, WIRE_RADIUS_M, 1.0)
    assert 0.9 * ideal < found < ideal
    surface = resonance_hz(10.0, WIRE_RADIUS_M, (1.0 + EPS_FARSIDE) / 2.0)
    assert format_fixed(surface / 1.0e6, 6) == "10.302804"
    short = sinusoidal_directivity(0.01)
    half = sinusoidal_directivity(math.pi / 2.0)
    assert short == pytest.approx(1.5, abs=1.0e-3)
    assert half == pytest.approx(1.64, abs=0.02)


def test_resistance_independent_of_radius_and_divider_can_exceed_one() -> None:
    frequency = 5.0e6
    eps_eff = (1.0 + EPS_FARSIDE) / 2.0
    first = dipole_impedance(frequency, 10.0, 0.5e-3, eps_eff)
    second = dipole_impedance(frequency, 10.0, 2.0e-3, eps_eff)
    assert first.r_ohm == pytest.approx(second.r_ohm)
    assert first.x_ohm != pytest.approx(second.x_ohm)
    option = require_option("E3")
    row = build_row(option, FRONT_HIGH_Z, EPS_FARSIDE, 17.0e6)
    assert row.divider_power is not None
    assert row.divider_power > 1.0


def test_study_grid_order_flags_and_elevated_impedance() -> None:
    rows = evaluate_study()
    assert len(rows) == 189
    assert (rows[0].option_id, rows[0].front_end, rows[0].eps_r, rows[0].frequency_hz) == (
        "E1",
        FRONT_HIGH_Z,
        2.05,
        5.0e6,
    )
    assert (rows[-1].option_id, rows[-1].front_end, rows[-1].eps_r) == (
        "E4",
        FRONT_50_TUNED,
        3.85,
    )
    assert rows[-1].frequency_hz == pytest.approx(50.0e6)
    baseline = [row for row in rows if row.option_id == "E1" and row.eps_r == EPS_FARSIDE]
    assert baseline
    assert all(row.model_flag == "ok" for row in baseline)
    assert all(row.a_del_eta1_lower_m2 == pytest.approx(row.a_match_sky_lower_m2) for row in baseline)
    flagged = [row for row in rows if row.model_flag != "ok"]
    assert len(flagged) == 12
    assert any(
        row.option_id == "E2" and row.eps_r == 2.05 and row.frequency_hz == pytest.approx(50.0e6)
        for row in flagged
    )
    elevated_30 = [
        row
        for row in flagged
        if row.option_id == "E3" and row.frequency_hz == pytest.approx(30.0e6)
    ]
    assert len(elevated_30) == 9
    elevated_10 = [
        row
        for row in rows
        if row.option_id == "E3"
        and row.front_end == FRONT_HIGH_Z
        and row.frequency_hz == pytest.approx(10.0e6)
    ]
    assert len({(row.r_ohm, row.x_ohm) for row in elevated_10}) == 1
    text = render_csv(rows)
    assert "\r" not in text
    assert "\r" not in render_markdown(rows)
    assert len(CSV_HEADERS) == len(csv_cells(rows[0]))
    assert text.startswith(",".join(CSV_HEADERS) + "\n")


@pytest.mark.parametrize(
    "call",
    [
        lambda: dipole_impedance(-1.0, 10.0, 1.0e-3, 2.0),
        lambda: dipole_impedance(0.0, 10.0, 1.0e-3, 2.0),
        lambda: effective_permittivity(0.5, "surface"),
        lambda: dipole_impedance(1.0e6, 0.0, 1.0e-3, 1.0),
        lambda: dipole_impedance(1.0e6, -1.0, 1.0e-3, 1.0),
        lambda: dipole_impedance(1.0e6, 10.0, 0.0, 1.0),
        lambda: dipole_impedance(1.0e6, 10.0, -1.0e-3, 1.0),
        lambda: power_attenuation_length_m(1.0e6, 3.0, -0.001),
        lambda: regolith_loss_tangent(-1.0, 1.5, 0.0),
        lambda: regolith_density_g_cm3(-0.1),
        lambda: require_option("E9"),
        lambda: require_option(3),  # type: ignore[arg-type]
        lambda: build_row(require_option("E1"), FRONT_50_DIRECT, 3.0, 10.0e6),
        lambda: ci(0.0),
        lambda: ci(-1.0),
        lambda: sky_fraction(True),  # type: ignore[arg-type]
        lambda: wavelength_eff_m(1.0e6, 0.0),
    ],
)
def test_invalid_inputs_raise(call) -> None:
    with pytest.raises(ValueError):
        call()


def test_cli_writes_both_files_and_rejects_a_file_path(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "sim.dipole_regolith", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    csv_path = tmp_path / "dipole_regolith_v1.csv"
    md_path = tmp_path / "dipole_regolith_v1.md"
    assert csv_path.is_file()
    assert md_path.is_file()
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    first_csv = csv_path.read_bytes()
    first_md = md_path.read_bytes()
    again = subprocess.run(
        [sys.executable, "-m", "sim.dipole_regolith", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert again.returncode == 0
    assert again.stdout == completed.stdout
    assert csv_path.read_bytes() == first_csv
    assert md_path.read_bytes() == first_md
    assert b"\r" not in first_csv
    assert b"\r" not in first_md
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    rejected = subprocess.run(
        [sys.executable, "-m", "sim.dipole_regolith", "--output-dir", str(blocked)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode != 0
    assert rejected.stderr.startswith("error:")
    assert rejected.stdout == ""


def test_results_are_deterministic_and_match_regeneration(tmp_path: Path) -> None:
    rows = evaluate_study()
    assert render_csv(rows) == render_csv(rows)
    assert render_markdown(rows) == render_markdown(rows)
    csv_path, md_path = write_results(tmp_path)
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()
    assert csv_path.read_bytes() == render_csv(rows).encode("utf-8")
    with RESULTS_CSV.open(newline="", encoding="utf-8") as handle:
        table = list(csv.DictReader(handle))
    assert len(table) == 189
    assert table[0]["option"] == "E1"
    assert table[0]["front_end"] == "high_z"
    assert table[0]["eps_r"] == "2.05"
    assert table[0]["frequency_mhz"] == "5.000000"
    assert table[0]["result_class"] == "calculated"
    assert table[-1]["option"] == "E4"
    assert table[-1]["front_end"] == "50ohm_tuned"
    assert table[-1]["eps_r"] == "3.85"
    assert table[-1]["frequency_mhz"] == "50.000000"
    baseline = next(
        row
        for row in table
        if row["option"] == "E1" and row["eps_r"] == "3.00" and row["frequency_mhz"] == "27.315495"
    )
    assert baseline["model_flag"] == "ok"
    assert baseline["a_match_sky_lower_m2"] == "5.0738"
    assert baseline["a_del_eta1_lower_m2"] == "5.0738"
    assert baseline["ds_placeholder_mjy"] == "11.0397"
    assert baseline["f_res_mhz"] == "10.302804"
    assert baseline["f_sky_lower"] == "0.161390"


def test_docs_and_decision_pin_the_baseline() -> None:
    doc = DOC.read_text(encoding="utf-8")
    findings = _section(doc, "## 7. Findings", "## 8. 2027")
    decision = DECISION.read_text(encoding="utf-8")
    decision = decision[decision.index("## DEC-008:") :]
    tokens = [
        "10.302804",
        "14.570365",
        "20.549747",
        "70.5606",
        "18.7401",
        "5.0738",
        "2.8556",
        "1.2783",
        "0.161390",
        "11.040",
        "64.7924",
        "5.8690",
        "289.3565",
        "118.8169",
        "11.7780",
        "4.247e0",
        "1.055e1",
        "1.995e-1",
        "3.648e-2",
        "47.5815",
        "sinusoidal_model_unreliable",
        "30 m^2",
    ]
    for token in tokens:
        assert token in findings
        assert token in decision
    assert "Accepted (2026-12-29), decision point" in decision
    assert "reversible" in decision.lower() or "Reversible" in decision
    assert "sim/dipole_regolith.py" in decision
    for label in ("(a)", "(b)", "(c)", "(d)"):
        assert label in decision
        assert label in findings
    assert "[issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10)" in doc
    assert "not found in the sources reviewed" in doc
    assert "Nick" in _section(doc, "## 8. 2027", "## 9. Open items")
    readme = README.read_text(encoding="utf-8")
    assert "docs/dipole-regolith-v1.md" in readme
    assert "sim.dipole_regolith" in readme
    assert "dipole-on-regolith RF modeling" not in readme
    assert (
        "GDAL and rasterio; beam-former implementation; hardware trades; web interfaces."
        in readme
    )
