"""Physics checks for the full-wave dipole. The full study runs once, via the CLI."""

from __future__ import annotations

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
