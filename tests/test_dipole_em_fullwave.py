"""Physics checks for the full-wave dipole. The full study runs once, via the CLI."""

from __future__ import annotations

import csv
import cmath
import subprocess
import sys
from pathlib import Path

import pytest

from sim.dipole_em_fullwave import (
    EPS0,
    HEIGHT_BASELINE_M,
    LENGTH_M,
    RADIUS_M,
    TEXTBOOK_R_OHM,
    TEXTBOOK_X_OHM,
    baseline_stack,
    bessel_j0_j2,
    csqrt_down,
    current_symmetry,
    first_resonance,
    free_space,
    fresnel,
    gauss_legendre,
    half_space,
    halfwave_hz,
    induced_emf_impedance,
    pec_image_ex,
    solve_drive,
    stack_response,
    two_layer,
)
from sim.dipole_regolith import (
    EPS_FARSIDE,
    TAN_D_BASELINE,
    WIRE_RADIUS_M,
    study_frequencies_hz,
)
from sim.pathfinder_ref import C_M_S

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / "dipole_em_fullwave_v1.csv"
RESULTS_MD = REPO_ROOT / "results" / "dipole_em_fullwave_v1.md"
DOC = REPO_ROOT / "docs" / "dipole-em-fullwave-v1.md"
README = REPO_ROOT / "README.md"


def test_bessel_known_values_and_hankel_switch() -> None:
    j0, j2 = bessel_j0_j2(1.0 + 0.0j)
    assert j0.real == pytest.approx(0.7651976865579666, abs=1e-12)
    assert j2.real == pytest.approx(0.1149034849319005, abs=1e-12)
    z = 15.0 + 0.0j
    y = z * z
    term = 1.0 + 0.0j
    series0 = term
    for k in range(1, 80):
        term *= -y / (4.0 * k * k)
        series0 += term
    term = 0.5 * z
    series1 = term
    for k in range(1, 80):
        term *= -y / (4.0 * k * (k + 1.0))
        series1 += term
    series2 = (2.0 * series1 / z) - series0
    got0, got2 = bessel_j0_j2(z)
    assert got0 == pytest.approx(series0, abs=1e-8)
    assert got2 == pytest.approx(series2, abs=1e-8)


def test_gauss_legendre_moments() -> None:
    total = 0.0
    second = 0.0
    for node, weight in gauss_legendre(8):
        total += weight
        second += weight * node * node
    assert total == pytest.approx(2.0, abs=1e-12)
    assert second == pytest.approx(2.0 / 3.0, abs=1e-12)


def test_free_space_halfwave_benchmark_and_mesh() -> None:
    reaction = induced_emf_impedance(25)
    assert reaction.real == pytest.approx(TEXTBOOK_R_OHM, abs=0.5)
    assert reaction.imag == pytest.approx(TEXTBOOK_X_OHM, abs=0.8)
    drives = {
        n_seg: solve_drive(halfwave_hz(), free_space(), n_seg=n_seg, with_pattern=True)
        for n_seg in (15, 25, 35)
    }
    driven = drives[25].z_in
    assert 70.0 < driven.real < 90.0
    assert 30.0 < driven.imag < 55.0
    delta = drives[35].z_in - drives[25].z_in
    assert abs(delta.real) < 1.5
    assert abs(delta.imag) < 1.5
    for drive in drives.values():
        assert drive.pattern.symmetry < 1e-9
        assert drive.pattern.power_ratio == pytest.approx(1.0, abs=0.01)
        assert drive.pattern.f_sky == pytest.approx(0.5, abs=0.01)
        assert drive.z_in.real > 0.0
    found, z_res = first_resonance(free_space(), steps=6)
    length_over_lambda = found * LENGTH_M / C_M_S
    assert 0.475 <= length_over_lambda <= 0.490
    assert abs(z_res.imag) < 5.0


def test_baseline_regolith_is_passive_and_differs_from_free_space() -> None:
    frequency = 15.0e6
    ground = solve_drive(frequency, baseline_stack(), with_pattern=True)
    vacuum = solve_drive(frequency, free_space(), with_pattern=False)
    assert ground.z_in.real == pytest.approx(118.9174, abs=0.05)
    assert ground.z_in.imag == pytest.approx(174.0988, abs=0.05)
    assert ground.z_in.real > 0.0
    assert 0.0 < ground.pattern.f_sky < 1.0
    assert ground.pattern.symmetry < 1e-6
    assert abs(ground.z_in - vacuum.z_in) > 5.0
    transparent = half_space(1.0, 0.0, HEIGHT_BASELINE_M, "eps1")
    same = solve_drive(frequency, transparent, with_pattern=False)
    assert same.z_in == pytest.approx(vacuum.z_in, abs=1e-8)


def test_fresnel_limits_and_layer_identities() -> None:
    k0 = 1.0 + 0.0j
    eps0 = EPS0 + 0.0j
    kz0 = cmath.sqrt(k0 * k0)
    # Large permittivity, normal incidence: both tangential coefficients approach -1.
    eps_big = EPS0 * 1.0e8
    kz_big = cmath.sqrt(k0 * k0 * 1.0e8)
    r_perp, r_para = fresnel(kz0, kz_big, eps0, eps_big)
    assert r_perp == pytest.approx(-1.0 + 0.0j, abs=1e-3)
    assert r_para == pytest.approx(-1.0 + 0.0j, abs=1e-3)

    # eps_r = 3, normal incidence. |1 + R_parallel| is the FARSIDE 73% factor.
    eps1 = EPS0 * 3.0
    k1 = k0 * cmath.sqrt(3.0)
    _perp, para = fresnel(kz0, k1, eps0, eps1)
    assert abs(1.0 + para) == pytest.approx(0.732, abs=0.002)

    # Identical bedrock reproduces the half-space coefficient at a propagating k_rho.
    k_rho = 0.3 + 0.0j
    half = stack_response(k_rho, k0, k1, k1, eps0, eps1, eps1, 4.0, "half")
    same = stack_response(k_rho, k0, k1, k1, eps0, eps1, eps1, 4.0, "two")
    assert same[0] == pytest.approx(half[0], abs=1e-12)
    assert same[1] == pytest.approx(half[1], abs=1e-12)

    # d -> 0 is the single interface from free space into the bedrock, at the same k_rho.
    eps2 = EPS0 * 7.5
    k2 = k0 * cmath.sqrt(7.5)
    direct = fresnel(
        csqrt_down(k0 * k0 - k_rho * k_rho),
        csqrt_down(k2 * k2 - k_rho * k_rho),
        eps0,
        eps2,
    )
    vanished = stack_response(k_rho, k0, k1, k2, eps0, eps1, eps2, 0.0, "two")
    assert vanished[0] == pytest.approx(direct[0], abs=1e-12)
    assert vanished[1] == pytest.approx(direct[1], abs=1e-12)

    # A very lossy layer damps the bedrock echo.
    k1_lossy = k0 * cmath.sqrt(3.0 * (1.0 - 1.0j))
    deep = stack_response(k_rho, k0, k1_lossy, k2, eps0, eps1, eps2, 1.0e4, "two")
    lossy_half = stack_response(k_rho, k0, k1_lossy, k1_lossy, eps0, eps1, eps1, 0.0, "half")
    assert deep[0] == pytest.approx(lossy_half[0], abs=1e-8)
    assert deep[1] == pytest.approx(lossy_half[1], abs=1e-8)

    # Vacuum stack reflects nothing.
    clear = stack_response(k_rho, k0, k0, k0, eps0, eps0, eps0, 1.0, "two")
    assert clear[0] == pytest.approx(0.0j, abs=1e-12)
    assert clear[1] == pytest.approx(0.0j, abs=1e-12)


def test_matched_layer_impedance_matches_half_space() -> None:
    frequency = 20.0e6
    half = half_space(EPS_FARSIDE, TAN_D_BASELINE, HEIGHT_BASELINE_M, "half")
    layer = two_layer(
        5.0,
        EPS_FARSIDE,
        "matched",
        tan_d2=TAN_D_BASELINE,
    )
    z_half = solve_drive(frequency, half, with_pattern=False).z_in
    z_layer = solve_drive(frequency, layer, with_pattern=False).z_in
    assert z_layer == pytest.approx(z_half, abs=1e-4)
    assert z_half.real > 0.0


def test_pec_image_and_current_symmetry_helper() -> None:
    for rho in (0.0, 0.2, 1.0):
        spectral, exact = pec_image_ex(rho, 0.2, 15.0e6)
        assert abs(spectral - exact) / abs(exact) < 2.0e-3
    assert current_symmetry((1.0 + 0.2j, 0.5, 1.0 + 0.2j)) == 0.0
    mismatch = current_symmetry((1.0 + 0.0j, 0.0j))
    assert mismatch == pytest.approx(1.0)


def test_constants_match_the_analytic_model() -> None:
    assert RADIUS_M == WIRE_RADIUS_M
    assert study_frequencies_hz()[0] == 5.0e6
    assert study_frequencies_hz()[-1] == 50.0e6
    assert len(study_frequencies_hz()) == 7
    assert TEXTBOOK_R_OHM == 73.1
    assert TEXTBOOK_X_OHM == 42.5
    assert baseline_stack().eps_r == EPS_FARSIDE
    assert baseline_stack().tan_d == TAN_D_BASELINE
    assert baseline_stack().height_m == HEIGHT_BASELINE_M


def test_report_states_the_placeholder_and_the_baseline_rms() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "not replaced" in text
    assert "DEC-008" in text
    assert "Nick" in text
    assert "33.2323" in text
    assert "2.8556" in text
    assert "11.040" in text
    readme = README.read_text(encoding="utf-8")
    assert "docs/dipole-em-fullwave-v1.md" in readme
    assert "python3 -m sim.dipole_em_fullwave" in readme
    generated = RESULTS_MD.read_text(encoding="utf-8")
    assert "33.2323" in generated
    assert "not replaced" in generated


def test_cli_regenerates_results_byte_for_byte(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "sim.dipole_em_fullwave", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    csv_path = tmp_path / "dipole_em_fullwave_v1.csv"
    md_path = tmp_path / "dipole_em_fullwave_v1.md"
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    csv_bytes = csv_path.read_bytes()
    md_bytes = md_path.read_bytes()
    assert csv_bytes == RESULTS_CSV.read_bytes()
    assert md_bytes == RESULTS_MD.read_bytes()
    assert b"\r" not in csv_bytes
    assert b"\r" not in md_bytes
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    rejected = subprocess.run(
        [sys.executable, "-m", "sim.dipole_em_fullwave", "--output-dir", str(blocked)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1
    assert rejected.stderr.startswith("error:")
    assert rejected.stdout == ""


_REQUIREMENT = (
    "A physical measurement check of the full-wave or layered-medium sky-side "
    "effective area A_eff(f) (Package 3, impedance and beam measurement on regolith "
    "simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder."
)


def _csv_rows() -> list[dict[str, str]]:
    with RESULTS_CSV.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _table_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    for line in text.splitlines(keepends=True):
        if line.startswith("|"):
            current.append(line)
        elif current:
            blocks.append("".join(current))
            current = []
    if current:
        blocks.append("".join(current))
    return blocks


def test_regolith_mesh_convergence_rows() -> None:
    rows = _csv_rows()
    convergence = [row for row in rows if row["record"] == "convergence"]
    assert [(row["frequency_mhz"], row["n_seg"]) for row in convergence] == [
        ("27.315495", "15"),
        ("27.315495", "25"),
        ("27.315495", "35"),
        ("30.000000", "15"),
        ("30.000000", "25"),
        ("30.000000", "35"),
    ]
    reference = {
        "15": (2949.25, 1331.29, 10.6997, 32.4554),
        "25": (3512.89, 12.48, 10.7309, 33.2323),
        "35": (3383.98, -634.20, 10.7394, 33.6329),
    }
    at_z = {row["n_seg"]: row for row in convergence if row["frequency_mhz"] == "27.315495"}
    at_30 = {row["n_seg"]: row for row in convergence if row["frequency_mhz"] == "30.000000"}
    for mesh, (resistance, reactance, area, rms) in reference.items():
        row = at_z[mesh]
        assert float(row["r_ohm"]) == pytest.approx(resistance, abs=0.01)
        assert float(row["x_ohm"]) == pytest.approx(reactance, abs=0.01)
        assert float(row["a_eff_sky_m2"]) == pytest.approx(area, abs=5e-5)
        assert float(row["ds_fullwave_mjy"]) == pytest.approx(rms, abs=5e-5)
    spectrum = {
        row["frequency_mhz"]: row
        for row in rows
        if row["record"] == "spectrum" and row["case"] == "half_eps3.00" and row["n_seg"] == "25"
    }
    for row in convergence:
        assert row["case"] == "half_eps3.00"
        assert row["eps_r"] == "3.00"
        assert row["tan_d"] == "0.001667"
        assert row["height_m"] == "0.05"
        assert row["result_class"] == "calculated"
        assert float(row["r_ohm"]) > 0.0
        assert 0.0 < float(row["f_sky"]) < 1.0
        if row["n_seg"] != "25":
            continue
        baseline = spectrum[row["frequency_mhz"]]
        for key in ("r_ohm", "x_ohm", "f_sky", "a_eff_sky_m2", "ds_fullwave_mjy", "sky_dominated"):
            assert row[key] == baseline[key]

    def value(table: dict[str, dict[str, str]], mesh: str, key: str) -> float:
        return float(table[mesh][key])

    assert value(at_z, "15", "x_ohm") > 1000.0
    assert value(at_z, "35", "x_ohm") < -500.0
    assert abs(value(at_z, "35", "x_ohm") - value(at_z, "15", "x_ohm")) > 1000.0
    areas = [value(at_z, mesh, "a_eff_sky_m2") for mesh in ("15", "25", "35")]
    rms = [value(at_z, mesh, "ds_fullwave_mjy") for mesh in ("15", "25", "35")]
    assert max(areas) - min(areas) < 0.05
    assert (max(areas) - min(areas)) / areas[1] < 0.01
    assert max(rms) - min(rms) < 1.5
    assert (max(rms) - min(rms)) / rms[1] < 0.05
    assert abs(rms[2] - rms[1]) == pytest.approx(0.4006, abs=5e-5)
    resistances = [value(at_30, mesh, "r_ohm") for mesh in ("15", "25", "35")]
    areas_30 = [value(at_30, mesh, "a_eff_sky_m2") for mesh in ("15", "25", "35")]
    rms_30 = [value(at_30, mesh, "ds_fullwave_mjy") for mesh in ("15", "25", "35")]
    assert max(resistances) - min(resistances) > 1000.0
    assert max(areas_30) - min(areas_30) < 0.05
    assert max(rms_30) - min(rms_30) < 2.0

    validation = [row for row in rows if row["record"] == "validation"]
    assert [row["n_seg"] for row in validation] == ["15", "25", "35"]
    assert [row["r_ohm"] for row in validation] == ["78.2652", "78.6482", "78.8438"]
    assert [row["x_ohm"] for row in validation] == ["42.9107", "44.1799", "44.5698"]

    generated = RESULTS_MD.read_text(encoding="utf-8")
    document = DOC.read_text(encoding="utf-8")
    mesh_tables = [block for block in _table_blocks(generated) if block.startswith("| MHz | N |")]
    assert len(mesh_tables) == 1
    assert mesh_tables[0] in document
    assert "| 15 | 78.2652 | 42.9107 |" in generated
    assert document.count(_REQUIREMENT) >= 2
    assert document.count("The numerical tolerance remains undefined.") >= 2
    assert "cannot be stated as converged" in document
    assert "are not edited here" not in document
    assert "not edited here" not in document
