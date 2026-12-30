"""Geometry, beam, redundancy, and clock checks for the P32 calibration study."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.halo_link import (
    ALLAN_DEVIATION,
    coherence_sigma_phi_deg,
    coherence_tau_limit_s,
    phase_drift_deg,
)
from sim.pathfinder_ref import (
    C_M_S,
    DUMP_S,
    NCHAN,
    N_POL_PRODUCTS,
    RF_BAND_HZ,
    SPACING_M,
    correlator_mbit_s,
    format_fixed,
    redundancy_margin,
    unique_baseline_count,
    voltage_element_mbit_s,
)
from sim.beamformer_cal import (
    CSV_NAME,
    MD_NAME,
    N_REALIZATIONS,
    POSITION_SIGMA_M,
    SNR_VALUES,
    SKY_SOURCES,
    add_noise,
    architecture_metrics,
    averaged_phasor,
    beam_cases,
    build_core_system,
    build_geometry,
    clock_rows,
    compute_summary,
    degeneracy_report,
    evaluate_psf_row,
    evaluate_study,
    gaussian_taper,
    grating_onset_hz,
    grating_rows,
    halo_tie_in,
    main,
    make_rng,
    noiseless_recovery,
    phase_error_scale_deg,
    position_rows,
    prepare_output_dir,
    psf_value,
    recovery_rms,
    render_csv,
    render_markdown,
    sky_visibility,
    snr_rows,
    solve_gains,
    solve_halo_gain,
    study_frequencies_hz,
    synthesize_visibilities,
    validate_sources,
    write_results,
    _draw_gains,
    _null_table,
    _outside_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC = REPO_ROOT / "docs" / "beamformer-cal-v1.md"
DECISION = REPO_ROOT / "docs" / "decision-log.md"
README = REPO_ROOT / "README.md"


@pytest.fixture(scope="module")
def geometry():
    return build_geometry()


@pytest.fixture(scope="module")
def core_system():
    return build_core_system()


@pytest.fixture(scope="module")
def recovery(core_system):
    return snr_rows(core_system), position_rows(core_system)


def test_geometry_counts_and_redundancy(geometry) -> None:
    assert geometry.n_core == 24
    assert geometry.n_halo == 8
    assert geometry.n_total == 32
    assert (geometry.n_core_baselines, geometry.n_core_halo, geometry.n_halo_halo) == (276, 192, 28)
    assert geometry.n_total_baselines == 32 * 31 // 2 == 496
    assert geometry.n_core_baselines + geometry.n_core_halo + geometry.n_halo_halo == 496
    assert geometry.n_unique_core == unique_baseline_count(core_system_coords(geometry))
    assert geometry.n_unique_core == 38
    assert geometry.margin == 214
    assert geometry.margin == redundancy_margin(24, 38)
    assert geometry.margin == 276 - (24 + 38)
    assert geometry.redundancy_min == 1
    assert geometry.redundancy_max == 20
    assert sum(group.count for group in geometry.groups) == 276
    assert abs(geometry.redundancy_mean - 276 / 38) < 1e-12
    assert geometry.core_extent_x_m == 85.0
    assert geometry.core_extent_y_m == 51.0
    assert abs(geometry.b_max_core_m - math.hypot(85.0, 51.0)) < 1e-9
    assert geometry.b_max_full_m == 1000.0
    assert geometry.n_unique_core_halo == 96
    assert geometry.core_halo_min == geometry.core_halo_max == 2
    assert geometry.core_halo_singletons == 0
    assert geometry.n_unique_halo_halo == 16
    assert geometry.halo_halo_singletons == 4
    assert geometry.halo_halo_pairs == 12
    assert geometry.core_halo_overlap == 0
    assert geometry.halo_halo_overlap == 0
    assert format_fixed(geometry.redundancy_mean, 6) == "7.263158"


def core_system_coords(geometry):
    from sim.pathfinder_ref import grid_coordinates

    return grid_coordinates(6, 4, SPACING_M)


def test_groups_identify_b_with_minus_b(geometry) -> None:
    seen = set()
    for group in geometry.groups:
        assert group.count >= 1
        assert group.dx_m > -1e-9 or abs(group.dx_m) <= 1e-9
        if abs(group.dx_m) <= 1e-6:
            assert group.dy_m >= -1e-9
        key = (round(group.dx_m / 1e-6), round(group.dy_m / 1e-6))
        assert key not in seen
        seen.add(key)
        assert abs(math.hypot(group.dx_m, group.dy_m) - group.length_m) < 1e-9


def test_grating_onset_and_visibility() -> None:
    onset = grating_onset_hz()
    assert onset == C_M_S / SPACING_M
    assert format_fixed(onset / 1e6, 6) == "17.634850"
    rows = {round(row.frequency_hz / 1e6, 6): row for row in grating_rows()}
    assert rows[17.0].inside is False
    assert rows[17.0].lambda_over_s > 1.0
    assert rows[30.0].inside is True
    assert rows[30.0].lambda_over_s < 1.0
    assert rows[5.0].inside is False
    assert rows[50.0].inside is True


def test_psf_is_one_at_zenith_and_matches_the_cosine_sum(geometry, core_system) -> None:
    cases = beam_cases(geometry, core_system)
    wavelength = C_M_S / 50.0e6
    for case in cases:
        assert abs(psf_value(case, 0.0, 0.0, wavelength) - 1.0) < 1e-9
    natural = next(case for case in cases if case.subset == "core" and case.weighting == "natural")
    from sim.beamformer_cal import cosine_psf

    for ell, em in ((0.0, 0.0), (0.2, -0.1), (0.5, 0.25)):
        assert abs(cosine_psf(ell, em, wavelength, natural.terms) - psf_value(natural, ell, em, wavelength)) < 1e-8


def test_core_fwhm_shrinks_with_frequency_and_scales_with_wavelength(geometry, core_system) -> None:
    case = next(
        item for item in beam_cases(geometry, core_system) if item.subset == "core" and item.weighting == "natural"
    )
    rows = [evaluate_psf_row(case, frequency) for frequency in study_frequencies_hz()]
    for earlier, later in zip(rows, rows[1:]):
        assert later.fwhm_l_deg < earlier.fwhm_l_deg
        assert later.fwhm_m_deg < earlier.fwhm_m_deg
        assert abs(earlier.l_half * earlier.frequency_hz - later.l_half * later.frequency_hz) / (
            earlier.l_half * earlier.frequency_hz
        ) < 1e-6
    # Wide beams: degrees track lambda only approximately, through arcsin.
    ratio_l = rows[0].l_half / rows[-1].l_half
    ratio_f = rows[-1].frequency_hz / rows[0].frequency_hz
    assert abs(ratio_l - ratio_f) / ratio_f < 1e-6
    degree_ratio = rows[0].fwhm_l_deg / rows[-1].fwhm_l_deg
    assert degree_ratio > ratio_f


def test_full_array_is_narrower_and_core_grating_is_unit(geometry, core_system) -> None:
    cases = {(item.subset, item.weighting): item for item in beam_cases(geometry, core_system)}
    frequency = 10.0e6
    for weighting in ("natural", "uniform"):
        core = evaluate_psf_row(cases[("core", weighting)], frequency)
        full = evaluate_psf_row(cases[("full", weighting)], frequency)
        assert full.fwhm_l_deg < core.fwhm_l_deg
        assert full.fwhm_m_deg < core.fwhm_m_deg
        assert _peak_is_outside_main(cases[("core", weighting)], core)
        assert _peak_is_outside_main(cases[("full", weighting)], full)
        assert abs(20.0 * math.log10(core.sidelobe_abs) - core.sidelobe_db) < 1e-9
    high = 50.0e6
    ratio = (C_M_S / high) / SPACING_M
    for weighting in ("natural", "uniform"):
        core = evaluate_psf_row(cases[("core", weighting)], high)
        assert core.sidelobe_abs == pytest.approx(1.0, abs=1e-9)
        assert abs(core.sidelobe_db) < 1e-6
        order_l = core.sidelobe_l / ratio
        order_m = core.sidelobe_m / ratio
        assert order_l == pytest.approx(round(order_l), abs=1e-6)
        assert order_m == pytest.approx(round(order_m), abs=1e-6)
        assert round(order_l) == 2 and round(order_m) == 2
        assert _peak_is_outside_main(cases[("core", weighting)], core)


def _peak_is_outside_main(case, row) -> bool:
    wavelength = C_M_S / row.frequency_hz
    step = wavelength / (128.0 * case.b_max_m)

    def eval_psf(ell: float, em: float) -> float:
        return psf_value(case, ell, em, wavelength)

    nulls = _null_table(eval_psf, step)
    assert abs(psf_value(case, row.sidelobe_l, row.sidelobe_m, wavelength)) == pytest.approx(row.sidelobe_abs)
    return _outside_main(nulls, row.sidelobe_l, row.sidelobe_m)


def test_degeneracy_rank_and_gauge(core_system) -> None:
    amplitude, phase = degeneracy_report(core_system)
    assert amplitude.n_unknowns == 62
    assert phase.n_unknowns == 62
    assert amplitude.n_equations == 276
    assert phase.n_equations == 276
    assert amplitude.rank == 61 and amplitude.nullity == 1
    assert phase.rank == 59 and phase.nullity == 3
    assert amplitude.residual == 0.0
    assert phase.residual == 0.0
    assert amplitude.independent and phase.independent
    rng = make_rng("gauge")
    eta, phi, gains = _draw_gains(rng, len(core_system.coords))
    visibilities = synthesize_visibilities(
        core_system, core_system.coords, gains, C_M_S / 17.0e6, None, None
    )
    eta_hat, phi_hat = solve_gains(core_system, visibilities)
    base = recovery_rms(eta_hat, phi_hat, eta, phi, core_system.coords)
    shifted_eta = [value + 0.37 for value in eta_hat]
    shifted_phi = [
        phi_hat[index] + 0.2 + 0.01 * core_system.coords[index][0] - 0.02 * core_system.coords[index][1]
        for index in range(len(phi_hat))
    ]
    moved = recovery_rms(shifted_eta, shifted_phi, eta, phi, core_system.coords)
    assert moved[0] == pytest.approx(base[0], abs=1e-9)
    assert moved[1] == pytest.approx(base[1], abs=1e-9)


def test_noiseless_recovery_and_snr_trend(core_system, recovery) -> None:
    exact = noiseless_recovery(core_system)
    assert exact.rms_amp_db < 1e-9
    assert exact.rms_phase_deg < 1e-9
    snr, _position = recovery
    assert [row.snr for row in snr] == list(SNR_VALUES)
    assert len(snr) == 6
    for earlier, later in zip(snr, snr[1:]):
        assert later.snr > earlier.snr
        assert later.rms_amp_db < earlier.rms_amp_db
        assert later.rms_phase_deg < earlier.rms_phase_deg
    assert snr[0].rms_amp_db > 0.1
    assert snr[-1].rms_phase_deg < snr[0].rms_phase_deg / 100.0


def test_position_error_grows_and_is_worse_at_50_mhz(recovery) -> None:
    _snr, rows = recovery
    assert len(rows) == 2 * 2 * len(POSITION_SIGMA_M)
    by_key = {(row.frequency_hz, row.snr, row.sigma_m): row for row in rows}
    for frequency in (17.0e6, 50.0e6):
        for snr in (None, 30.0):
            series = [by_key[(frequency, snr, sigma)] for sigma in POSITION_SIGMA_M]
            for earlier, later in zip(series, series[1:]):
                assert later.rms_phase_deg > earlier.rms_phase_deg
            assert series[0].sigma_m == 0.0
            assert series[0].nonredundancy_deg == 0.0
            assert series[0].rms_phase_deg < 1e-9 if snr is None else series[0].rms_phase_deg > 0.0
    for sigma in POSITION_SIGMA_M:
        if sigma == 0.0:
            continue
        for snr in (None, 30.0):
            low = by_key[(17.0e6, snr, sigma)]
            high = by_key[(50.0e6, snr, sigma)]
            assert high.rms_phase_deg > low.rms_phase_deg
            assert high.phase_scale_deg > low.phase_scale_deg
            assert high.nonredundancy_deg > low.nonredundancy_deg


def test_halo_tie_in_and_clock_coherence(core_system) -> None:
    tie = halo_tie_in(core_system)
    assert tie.max_fractional_amp < 1e-12
    assert tie.max_phase_error_deg < 1e-9
    rows = clock_rows()
    by_key = {(round(row.frequency_hz), round(row.tau_s, 3)): row for row in rows}
    dump = by_key[(round(50.0e6), 60.0)]
    assert format_fixed(dump.end_phase_deg, 4) == "10.8000"
    assert format_fixed(dump.residual_phase_deg, 4) == "5.4000"
    assert dump.coherence == pytest.approx(abs(averaged_phasor(math.radians(dump.end_phase_deg))))
    assert dump.recovered_amp_ratio == pytest.approx(dump.coherence, abs=1e-9)
    assert dump.recovered_phase_deg == pytest.approx(dump.residual_phase_deg, abs=1e-6)
    assert format_fixed(phase_drift_deg(DUMP_S, 50.0e6, ALLAN_DEVIATION), 4) == "10.8000"
    assert format_fixed(coherence_sigma_phi_deg(), 4) == "11.5171"
    assert format_fixed(coherence_tau_limit_s(), 3) == "63.984"
    for frequency in (5.0e6, 17.0e6, 50.0e6):
        series = [row for row in rows if row.frequency_hz == frequency]
        assert [row.tau_s for row in series] == sorted(row.tau_s for row in series)
        for earlier, later in zip(series, series[1:]):
            assert later.coherence < earlier.coherence
            assert later.end_phase_deg > earlier.end_phase_deg
            assert later.coherence_loss > earlier.coherence_loss


def test_compute_rates(geometry) -> None:
    summary = compute_summary(geometry)
    assert summary.n_baselines == 496
    assert summary.correlator_mbit_s == pytest.approx(7.936)
    assert format_fixed(summary.correlator_mbit_s, 3) == "7.936"
    assert summary.correlator_mbit_s == correlator_mbit_s(32)
    assert summary.voltage_element_mbit_s == voltage_element_mbit_s()
    assert format_fixed(summary.voltage_element_mbit_s, 3) == "720.000"
    assert summary.cmac_per_s == 496 * NCHAN * N_POL_PRODUCTS * (RF_BAND_HZ / NCHAN)
    assert summary.cmac_per_s == 89280000000.0
    metrics = {item.code: item for item in architecture_metrics(geometry)}
    assert metrics["a"].n_real_unknowns == 140
    assert metrics["a"].n_real_degeneracies == 4
    assert metrics["a"].n_complex_measurements == 468
    assert metrics["b"].n_real_unknowns == 64
    assert metrics["b"].n_real_degeneracies == 1
    assert metrics["b"].n_complex_measurements == 496
    assert metrics["c"].n_real_unknowns == 124
    assert metrics["c"].n_complex_measurements == 276
    assert metrics["d"].n_real_unknowns == metrics["a"].n_real_unknowns


def test_taper_definition_and_invalid_inputs(core_system, tmp_path: Path) -> None:
    assert gaussian_taper(0.0, 100.0) == 1.0
    assert gaussian_taper(50.0, 100.0) == pytest.approx(math.exp(-0.5))
    with pytest.raises(ValueError):
        gaussian_taper(-1.0, 100.0)
    with pytest.raises(ValueError):
        validate_sources(((0.0, 0.0, 1.0), (0.2, 0.2, 1.0)))
    with pytest.raises(ValueError):
        validate_sources(((0.9, 0.9, 1.0), (0.1, 0.1, 1.0)))
    with pytest.raises(ValueError):
        sky_visibility(0.0, 0.0, 0.0)
    with pytest.raises(ValueError):
        add_noise(1.0 + 0.0j, 0.0, make_rng("noise-invalid"))
    with pytest.raises(ValueError):
        phase_error_scale_deg(-0.1, 1.0)
    with pytest.raises(ValueError):
        solve_gains(core_system, [0.0j] * len(core_system.equations))
    with pytest.raises(ValueError):
        solve_halo_gain([1.0 + 0.0j], [1.0 + 0.0j], [0.0j])
    with pytest.raises(ValueError):
        prepare_output_dir("")
    with pytest.raises(ValueError):
        prepare_output_dir("   ")
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError):
        prepare_output_dir(blocked)
    assert all(source[0] ** 2 + source[1] ** 2 < 1.0 for source in SKY_SOURCES)
    assert all(not (source[0] == 0.0 and source[1] == 0.0) for source in SKY_SOURCES)
    assert N_REALIZATIONS == 16


def test_cli_rejects_a_file_and_empty_directory(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--output-dir", ""]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert captured.out == ""
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    rejected = subprocess.run(
        [sys.executable, "-m", "sim.beamformer_cal", "--output-dir", str(blocked)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1
    assert rejected.stderr.startswith("error:")
    assert rejected.stdout == ""


def test_cli_and_committed_results_are_byte_identical(tmp_path: Path) -> None:
    study = evaluate_study()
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
        [sys.executable, "-m", "sim.beamformer_cal", "--output-dir", str(tmp_path / "cli")],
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
        [sys.executable, "-m", "sim.beamformer_cal", "--output-dir", str(tmp_path / "cli")],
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
    assert set(table[0]) >= {"record", "quantity", "value", "result_class"}
    assert all(row["result_class"] for row in table)
    geometry = next(row for row in table if row["record"] == "geometry" and row["quantity"] == "redundancy_margin")
    assert geometry["value"] == "214"
    onset = next(row for row in table if row["record"] == "grating" and row["quantity"] == "onset_mhz")
    assert onset["value"] == "17.634850"
    rate = next(row for row in table if row["record"] == "compute" and row["quantity"] == "correlator_mbit_s")
    assert rate["value"] == "7.936"


def test_docs_pin_the_decision() -> None:
    doc = DOC.read_text(encoding="utf-8")
    decision = DECISION.read_text(encoding="utf-8")
    assert "## DEC-009:" in decision
    body = decision[decision.index("## DEC-009:") :]
    assert "Accepted (2026-12-29), decision point" in body
    link = "[issue #11](https://github.com/PixnBits/lunar-21cm-array/issues/11)"
    assert link in body
    assert link in doc
    assert "ISSUE_LINK_PLACEHOLDER" not in decision
    assert "ISSUE_LINK_PLACEHOLDER" not in doc
    assert "reversible" in body.lower()
    for label in ("(a)", "(b)", "(c)", "(d)"):
        assert label in body
        assert label in doc
    assert "not found in the sources reviewed" in doc
    assert "Nick" in doc
    assert "python3 -m sim.beamformer_cal" in doc
    readme = README.read_text(encoding="utf-8")
    assert "docs/beamformer-cal-v1.md" in readme
    assert "python3 -m sim.beamformer_cal" in readme
    assert "GDAL and rasterio; hardware trades; web interfaces." in readme
    assert "beam-former implementation" not in readme
