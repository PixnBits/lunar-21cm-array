"""Hand checks and document pins for the pathfinder reference model."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.night_power_sizing import (
    LI_ION_SOA_WH_PER_KG,
    LUSEE_DISCHARGE_EFFICIENCY,
    LUSEE_USABLE_FRACTION,
    NIGHT_HOURS_EQUATORIAL,
    storage_mass_kg,
)
from sim.pathfinder_ref import (
    A_EFF_M2,
    ABSORPTION_MK,
    B_PS_HZ,
    C_M_S,
    CONFIGURATIONS,
    D2S_MK2,
    FARSIDE_RELAY_MBIT_S,
    GLOBAL_B_HZ,
    GLOBAL_NU_MHZ,
    H0_KM_S_MPC,
    KB_J_PER_K,
    K_PER_MPC,
    NCHAN,
    NU21_MHZ,
    SPACING_M,
    T_INT_S,
    W_HIGH,
    W_LOW,
    Z_EVAL,
    Configuration,
    angular_resolution_deg,
    comoving_depth_mpc,
    comoving_distance_mpc,
    correlator_mbit_s,
    evaluate_reference,
    format_fixed,
    format_sci,
    format_watts,
    gb_per_24h,
    grid_coordinates,
    halo_coordinates,
    li_ion_mass_kg,
    max_baseline_m,
    narrowband_khz,
    observed_frequency_hz,
    omega_matter,
    perpendicular_baseline_m,
    point_source_rms_mjy,
    power_spectrum_noise_mk2,
    radiometer_noise_mk,
    redundancy_margin,
    system_temperature_k,
    table_blocks,
    unique_baseline_count,
    voltage_element_mbit_s,
    wavelength_m,
    write_results,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / "pathfinder_ref_v1.csv"
RESULTS_MD = REPO_ROOT / "results" / "pathfinder_ref_v1.md"
DOC = REPO_ROOT / "docs" / "pathfinder-reference-v1.md"
DECISION = REPO_ROOT / "docs" / "decision-log.md"


def _section(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    finish = text.index(end, begin)
    return text[begin:finish]


def test_frequency_wavelength_and_tsys_at_published_anchors() -> None:
    # nu = nu21 / (1+z), lambda = c/nu, Tsys(50 MHz) = 5000 K.
    nu_hz = observed_frequency_hz(51)
    assert nu_hz == pytest.approx(1420.405751768e6 / 52)
    assert wavelength_m(nu_hz) == pytest.approx(C_M_S / nu_hz)
    assert system_temperature_k(50e6) == pytest.approx(5000.0)
    # (16.3/50)^-2.5, evaluated independently of the helper body.
    assert system_temperature_k(16.3e6) == pytest.approx(5000.0 * (16.3 / 50.0) ** -2.5)


def test_point_source_rms_hand_value() -> None:
    # N=2, A=30, T=5000 K, B=1e6 Hz, t=3600 s.
    # 2 k T = 1.380649e-19; sqrt(N(N-1) B t) = sqrt(7.2e9).
    expected_mjy = 1.380649e-19 / (30.0 * math.sqrt(7.2e9)) * 1e29
    assert expected_mjy == pytest.approx(5423.70, abs=0.01)
    assert point_source_rms_mjy(5000.0, 30.0, 2, 1e6, 3600.0) == pytest.approx(expected_mjy)
    assert point_source_rms_mjy(5000.0, 30.0, 2, 1e6, 3600.0) == pytest.approx(
        2.0 * KB_J_PER_K * 5000.0 / (30.0 * math.sqrt(2 * 1 * 1e6 * 3600.0)) * 1e29
    )


def test_radiometer_hand_value() -> None:
    # 1000 K / sqrt(1 * 1e6 * 1e4) = 0.01 K = 10 mK.
    assert radiometer_noise_mk(1000.0, 1, 1e6, 1e4) == pytest.approx(10.0)


def test_correlator_and_volume_hand_values() -> None:
    # 45 MHz / 12 kHz = 3750. P32 has 32*31/2 = 496 baselines.
    assert (50.0 - 5.0) * 1e6 / 12e3 == 3750
    assert NCHAN == 3750
    assert 32 * 31 // 2 == 496
    bits_per_s = 496 * 3750 * 64 * 4 / 60
    assert bits_per_s == 7_936_000
    assert correlator_mbit_s(32) == pytest.approx(7.936)
    assert gb_per_24h(32) == pytest.approx(7_936_000 * 86400 / 8 / 1e9)
    assert gb_per_24h(32) == pytest.approx(85.7088)


def test_voltage_and_narrowband_hand_values() -> None:
    # 2 * 45e6 * 4 bits * 2 pol = 7.2e8 bit/s = 720 Mbit/s.
    assert voltage_element_mbit_s() == pytest.approx(720.0)
    assert voltage_element_mbit_s() == pytest.approx(2 * 45e6 * 4 * 2 / 1e6)
    assert narrowband_khz(1000.0) == pytest.approx(C_M_S / (2.0 * math.pi * 1000.0) / 1e3)
    assert narrowband_khz(1000.0) == pytest.approx(47.71345, abs=1e-4)


def test_comoving_distance_limits() -> None:
    # Omega_m = 0 makes E(z) = 1, so the midpoint integral equals z.
    exact = (C_M_S / 1000.0) / H0_KM_S_MPC * 51.0
    assert comoving_distance_mpc(51.0, omega_m=0.0) == pytest.approx(exact)
    # One midpoint at z = 0.5, Omega_m = 1: integral = 1/sqrt(3.375).
    one_step = (C_M_S / 1000.0) / H0_KM_S_MPC / math.sqrt(3.375)
    assert one_step == pytest.approx(2411.858, abs=0.001)
    assert comoving_distance_mpc(1.0, omega_m=1.0, steps=1) == pytest.approx(one_step)


def test_comoving_depth_hand_value() -> None:
    # E = 1, z = 1, B = nu => dDc = 2 c/H0.
    depth = comoving_depth_mpc(1.0, 10.0, 10.0, omega_m=0.0)
    assert depth == pytest.approx(2.0 * (C_M_S / 1000.0) / H0_KM_S_MPC)


def test_power_spectrum_and_b_perp_hand_values() -> None:
    # All scales set to 1: D2n = (2/pi) * 1e6 mK^2.
    noise = power_spectrum_noise_mk2(1, 1, 1, 1, 1, 1, 1, 1, 1, k_per_mpc=1)
    assert noise == pytest.approx(2.0 / math.pi * 1e6)
    assert perpendicular_baseline_m(0.1, 12000.0, 11.0) == pytest.approx(
        0.1 * 12000.0 * 11.0 / (2.0 * math.pi)
    )


def test_angular_resolution_is_lambda_over_b() -> None:
    assert angular_resolution_deg(10.0, 100.0) == pytest.approx(math.degrees(0.1))
    assert angular_resolution_deg(10.0, 100.0) != pytest.approx(math.degrees(math.asin(0.1)))


def test_geometry_counts_and_max_baselines() -> None:
    assert [(item.name, item.nx, item.ny, item.n_halo) for item in CONFIGURATIONS] == [
        ("P16", 4, 3, 4),
        ("P32", 6, 4, 8),
        ("P64", 8, 6, 16),
    ]
    for config in CONFIGURATIONS:
        core = grid_coordinates(config.nx, config.ny, SPACING_M)
        halo = halo_coordinates(config.n_halo, config.halo_radius_m)
        assert len(core) == config.nx * config.ny
        assert len(halo) == config.n_halo
        assert len(core) / (len(core) + len(halo)) == pytest.approx(0.75)
        assert halo[0][0] == pytest.approx(config.halo_radius_m)
        assert halo[0][1] == pytest.approx(0.0)
        assert sum(x for x, _y in core) == pytest.approx(0.0)
        assert sum(y for _x, y in core) == pytest.approx(0.0)
        assert max_baseline_m(core) == pytest.approx(
            SPACING_M * math.hypot(config.nx - 1, config.ny - 1)
        )
        assert max_baseline_m(core + halo) == pytest.approx(2.0 * config.halo_radius_m)


def test_unique_baselines_and_redundancy_margin() -> None:
    assert unique_baseline_count(grid_coordinates(4, 4, 17.0)) == 24
    assert unique_baseline_count(grid_coordinates(4, 4, 1.0)) == 24
    # Baselines 1, 1, and 2 on a three-element line. b and -b collapse.
    assert unique_baseline_count(((0.0, 0.0), (1.0, 0.0), (2.0, 0.0))) == 2
    assert redundancy_margin(16, 24) == 120 - (16 + 24)
    assert redundancy_margin(4 * 3, 17) == 66 - (12 + 17)
    for config in CONFIGURATIONS:
        core = grid_coordinates(config.nx, config.ny, SPACING_M)
        unique = ((2 * config.nx - 1) * (2 * config.ny - 1) - 1) // 2
        assert unique_baseline_count(core) == unique
        n_core = config.nx * config.ny
        assert redundancy_margin(n_core, unique) == n_core * (n_core - 1) // 2 - (n_core + unique)


def test_battery_mass_matches_night_power_sizing() -> None:
    _shared, rows = evaluate_reference()
    for row in rows:
        for power, mass in (
            (row.power_core_low_w, row.mass_core_low_kg),
            (row.power_total_low_w, row.mass_total_low_kg),
            (row.power_core_high_w, row.mass_core_high_kg),
            (row.power_total_high_w, row.mass_total_high_kg),
        ):
            assert mass == li_ion_mass_kg(power)
            assert mass == storage_mass_kg(
                power,
                NIGHT_HOURS_EQUATORIAL,
                LI_ION_SOA_WH_PER_KG,
                usable_fraction=LUSEE_USABLE_FRACTION,
                discharge_efficiency=LUSEE_DISCHARGE_EFFICIENCY,
            )


def test_reference_scalars_match_hand_literals() -> None:
    shared, rows = evaluate_reference()
    by_name = {row.config.name: row for row in rows}
    assert shared.nu_mhz == pytest.approx(27.3154952263, abs=1e-9)
    assert shared.wavelength_m == pytest.approx(10.975179308, abs=1e-8)
    assert shared.tsys_k == pytest.approx(22665.86609, rel=1e-9)
    assert shared.dc_mpc == pytest.approx(12227.08469, rel=1e-9)
    assert shared.b_perp_m == pytest.approx(2135.770956, rel=1e-9)
    assert by_name["P32"].ds_mjy == pytest.approx(11.03969959, rel=1e-9)
    assert by_name["P32"].d2n_mk2 == pytest.approx(56739.73352, rel=1e-9)
    assert by_name["P32"].d2n_over_d2s == pytest.approx(128953.93982, rel=1e-9)
    assert by_name["P32"].sigma_n_mk == pytest.approx(7.677145377, rel=1e-9)
    assert shared.sigma_1_mk == pytest.approx(43.42849245, rel=1e-9)
    assert by_name["P32"].n_baselines == 496
    assert by_name["P32"].n_unique_core == 38
    assert by_name["P32"].redundancy_margin == 214
    assert omega_matter() == pytest.approx(0.1424 / (0.6766**2))
    assert observed_frequency_hz(Z_EVAL) / 1e6 == pytest.approx(NU21_MHZ / (1.0 + Z_EVAL))
    assert B_PS_HZ == 10e6
    assert T_INT_S == 1000 * 3600
    assert A_EFF_M2 == 30.0
    assert K_PER_MPC == 0.1
    assert D2S_MK2 == 0.44
    assert GLOBAL_NU_MHZ == 16.3
    assert GLOBAL_B_HZ == 1e6
    assert ABSORPTION_MK == 40.2
    assert W_LOW == pytest.approx(1.25)
    assert W_HIGH == pytest.approx(10.9375)


def test_invalid_inputs_raise_value_error() -> None:
    with pytest.raises(ValueError):
        grid_coordinates(0, 3, 17)
    with pytest.raises(ValueError):
        grid_coordinates(True, 3, 17)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        grid_coordinates(4, -1, 17)
    with pytest.raises(ValueError):
        grid_coordinates(4, 3, 0)
    with pytest.raises(ValueError):
        halo_coordinates(0, 250)
    with pytest.raises(ValueError):
        halo_coordinates(4, -1)
    with pytest.raises(ValueError):
        Configuration("P", 4, 3, 4, float("nan"))
    with pytest.raises(ValueError):
        max_baseline_m(((0.0, 0.0),))
    with pytest.raises(ValueError):
        unique_baseline_count(((0.0, float("inf")), (1.0, 0.0)))
    with pytest.raises(ValueError):
        redundancy_margin(4, -1)
    with pytest.raises(ValueError):
        point_source_rms_mjy(5000, 30, 1, 1e6, 3600)
    with pytest.raises(ValueError):
        point_source_rms_mjy(5000, 0, 2, 1e6, 3600)
    with pytest.raises(ValueError):
        observed_frequency_hz(-1)
    with pytest.raises(ValueError):
        comoving_distance_mpc(0)
    with pytest.raises(ValueError):
        comoving_distance_mpc(1, steps=0)
    with pytest.raises(ValueError):
        power_spectrum_noise_mk2(1, 1, 1, 1, 1, 1, 1, 1, 1, k_per_mpc=0)
    with pytest.raises(ValueError):
        radiometer_noise_mk(1000, 1, 0, 10)
    with pytest.raises(ValueError):
        narrowband_khz(0)
    with pytest.raises(ValueError):
        voltage_element_mbit_s(n_bits=0)
    with pytest.raises(ValueError):
        correlator_mbit_s(1)


def test_recommendation_comparisons() -> None:
    _shared, rows = evaluate_reference()
    by_name = {row.config.name: row for row in rows}
    p16, p32, p64 = by_name["P16"], by_name["P32"], by_name["P64"]
    assert min(p16.config.nx, p16.config.ny) == 3
    assert min(p32.config.nx, p32.config.ny) >= 4
    assert min(p64.config.nx, p64.config.ny) >= 4
    assert p32.n_total < p64.n_total
    assert p32.rate_mbit_s < FARSIDE_RELAY_MBIT_S < p64.rate_mbit_s
    assert p16.rate_mbit_s < FARSIDE_RELAY_MBIT_S
    flux_ratio = p64.ds_mjy / p32.ds_mjy
    assert flux_ratio == pytest.approx(math.sqrt((32 * 31) / (64 * 63)))
    assert flux_ratio == pytest.approx(0.496016, abs=1e-6)
    assert p64.power_total_low_w / p32.power_total_low_w == pytest.approx(2.0)
    assert p64.mass_total_high_kg / p32.mass_total_high_kg == pytest.approx(2.0)
    assert p64.rate_mbit_s / p32.rate_mbit_s == pytest.approx(2016 / 496)
    assert p64.rate_mbit_s / p32.rate_mbit_s == pytest.approx(4.064516, abs=1e-6)
    for row in rows:
        assert row.d2n_over_d2s > 1e4
        assert row.b_max_core_m < _shared.b_perp_m / 10.0
    assert p32.sigma_n_mk < ABSORPTION_MK
    for row in rows:
        assert row.sigma_n_mk < ABSORPTION_MK
    assert _shared.sigma_1_mk > ABSORPTION_MK
    assert _shared.sigma_1_mk == pytest.approx(43.428, abs=0.01)
    assert W_HIGH < 250.0 / 16.0
    assert p16.power_total_high_w < 225.0
    assert p16.power_total_high_w < 250.0


def test_format_sci_significant_figures() -> None:
    assert format_sci(128953.93981858244) == "1.290e5"
    assert format_sci(999.95) == "1.000e3"
    assert format_watts(10.9375) == "10.9375"
    assert format_watts(262.5) == "262.5"
    assert format_fixed(1000.0, 3) == "1000.000"


def test_committed_results_match_regeneration(tmp_path: Path) -> None:
    csv_path, md_path = write_results(tmp_path)
    assert csv_path.read_text(encoding="utf-8") == RESULTS_CSV.read_text(encoding="utf-8")
    assert md_path.read_text(encoding="utf-8") == RESULTS_MD.read_text(encoding="utf-8")
    text = md_path.read_text(encoding="utf-8")
    assert "order-of-magnitude" in text
    assert "sizing placeholder" in text
    assert "line of sight" in text
    assert "Sky noise only" in text


def test_cli_writes_both_files(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "sim.pathfinder_ref", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert (tmp_path / "pathfinder_ref_v1.csv").is_file()
    assert (tmp_path / "pathfinder_ref_v1.md").is_file()
    assert completed.stdout == (
        f"{tmp_path / 'pathfinder_ref_v1.csv'}\n{tmp_path / 'pathfinder_ref_v1.md'}\n"
    )


def test_doc_embeds_generated_tables() -> None:
    _shared, rows = evaluate_reference()
    doc = DOC.read_text(encoding="utf-8")
    for block in table_blocks(rows):
        assert block in doc
    assert "Date: 2026-12-29" in doc or "**Date:** 2026-12-29" in doc
    assert "DEC-005 Accepted (2026-12-29), decision point" in doc


def _pinned_model_strings() -> tuple[str, ...]:
    shared, rows = evaluate_reference()
    by_name = {row.config.name: row for row in rows}
    p16, p32, p64 = by_name["P16"], by_name["P32"], by_name["P64"]
    return (
        format_fixed(shared.nu_mhz, 6),
        format_fixed(shared.wavelength_m, 4),
        format_fixed(shared.tsys_k, 1),
        format_fixed(shared.tsys_global_k, 1),
        format_fixed(shared.dc_mpc, 2),
        format_fixed(shared.ddc_mpc, 2),
        format_fixed(shared.b_perp_m, 1),
        format_fixed(shared.sigma_1_mk, 3),
        format_fixed(p32.rate_mbit_s, 3),
        format_fixed(p64.rate_mbit_s, 3),
        format_fixed(p64.ds_mjy / p32.ds_mjy, 3),
        format_fixed(p64.rate_mbit_s / p32.rate_mbit_s, 3),
        format_fixed(p64.power_total_high_w / p32.power_total_high_w, 3),
        format_sci(p16.d2n_over_d2s),
        format_sci(p32.d2n_over_d2s),
        format_sci(p64.d2n_over_d2s),
        format_watts(p32.power_core_low_w),
        format_watts(p32.power_total_low_w),
        format_watts(p32.power_core_high_w),
        format_watts(p32.power_total_high_w),
        format_fixed(p32.mass_core_low_kg, 1),
        format_fixed(p32.mass_total_low_kg, 1),
        format_fixed(p32.mass_core_high_kg, 1),
        format_fixed(p32.mass_total_high_kg, 1),
        format_watts(W_LOW),
        format_watts(W_HIGH),
        format_fixed(p32.b_max_full_m, 0),
        str(p32.redundancy_margin),
        format_fixed(p32.sigma_n_mk, 3),
    )


def test_findings_and_dec005_pin_model_numbers() -> None:
    doc = DOC.read_text(encoding="utf-8")
    findings = _section(doc, "## 4. Findings", "## 5. Earth analog")
    log = DECISION.read_text(encoding="utf-8")
    decision = log[log.index("## DEC-005:") :]
    pinned = _pinned_model_strings()
    # Shared scalars are stated in the method. Decision numbers are in both.
    method = _section(doc, "## 3. Method", "## 4. Findings")
    for token in pinned[:8]:
        assert token in method
    for token in pinned[8:]:
        assert token in findings
        assert token in decision
    with RESULTS_CSV.open(newline="", encoding="utf-8") as handle:
        csv_rows = list(csv.DictReader(handle))
    by_config = {row["config"]: row for row in csv_rows}
    assert by_config["P32"]["rate_mbit_s"] in findings
    assert by_config["P32"]["d2n_over_d2s"] in findings
    assert by_config["P32"]["voltage_element_mbit_s"] in findings
    assert by_config["P32"]["voltage_halo_mbit_s"] in findings
    assert by_config["P32"]["mass_core_low_kg"] in decision
    assert by_config["P64"]["rate_mbit_s"] in decision
    assert "1000 m" in findings
    assert "1000 m" in decision
