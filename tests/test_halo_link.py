"""Hand checks for halo link rates, mass, geometry, timing, and fiber."""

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
    CONFIGURATIONS,
    FARSIDE_RELAY_MBIT_S,
    RF_BAND_HZ,
    W_HIGH,
    W_LOW,
    format_fixed,
    li_ion_mass_kg,
    voltage_element_mbit_s,
)
from sim.halo_link import (
    ALLAN_DEVIATION,
    BYTES_PER_GB,
    CAPTURE_DUTIES,
    COHERENCE_RETAINED,
    DELIVERY_BROADCAST,
    DELIVERY_PER_HALO_BEAM,
    DUTY_CYCLE,
    FIBER_KG_PER_KM,
    LUNAR_RADIUS_M,
    NIGHT_HOURS_EQUATORIAL,
    NU_TIMING_HZ,
    SUBBAND_HZ,
    average_return_mbit_s,
    battery_mass_kg,
    beam_rows,
    channelized_4bit_mbit_s,
    coherence_sigma_phi_rad,
    coherence_tau_limit_s,
    coherence_time_ns,
    correlation_counts,
    correlation_mbit_s,
    duty_averaged_mbit_s,
    element_stream_mbit_s,
    equal_terminal_height_m,
    evaluate_study,
    fiber_mass_kg,
    horizon_distance_m,
    noise_factor,
    phase_drift_rad,
    phase_time_offset_ns,
    radial_length_km,
    rate_rows,
    raw_voltage_mbit_s,
    relay_ratio,
    requantized_mbit_s,
    reverse_broadcast_mbit_s,
    reverse_rows,
    rf_period_ns,
    snapshot_rows,
    snapshot_volume_gb,
    subband_mbit_s,
    table_blocks,
    two_terminal_los_m,
    write_results,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / "halo_link_v1.csv"
RESULTS_MD = REPO_ROOT / "results" / "halo_link_v1.md"
DOC = REPO_ROOT / "docs" / "halo-link-v1.md"
DECISION = REPO_ROOT / "docs" / "decision-log.md"
README = REPO_ROOT / "README.md"


def _section(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    finish = text.index(end, begin)
    return text[begin:finish]


def _p32_rates():
    return {row.level: row for row in rate_rows(CONFIGURATIONS[1])}


def test_l0_is_720_and_p32_aggregate_is_5760() -> None:
    assert raw_voltage_mbit_s() == pytest.approx(720.0)
    assert raw_voltage_mbit_s() == pytest.approx(voltage_element_mbit_s())
    assert raw_voltage_mbit_s() == pytest.approx(2.0 * 45e6 * 4 * 2 / 1e6)
    p32 = _p32_rates()
    assert p32["L0"].per_element_mbit_s == pytest.approx(720.0)
    assert p32["L0"].aggregate_mbit_s == pytest.approx(5760.0)
    assert p32["L0"].peak_per_element_mbit_s == pytest.approx(720.0)


def test_each_reduction_level_rate() -> None:
    p32 = _p32_rates()
    l0 = p32["L0"].per_element_mbit_s
    assert p32["L1"].per_element_mbit_s == pytest.approx(l0 / 2.0)
    assert p32["L1"].per_element_mbit_s == pytest.approx(requantized_mbit_s())
    assert p32["L1"].aggregate_mbit_s == pytest.approx(2880.0)
    assert p32["L2"].per_element_mbit_s == pytest.approx(l0 * 10.0 / 45.0)
    assert p32["L2"].per_element_mbit_s == pytest.approx(subband_mbit_s(SUBBAND_HZ))
    assert p32["L2"].per_element_mbit_s == pytest.approx(160.0)
    assert p32["L2"].aggregate_mbit_s == pytest.approx(1280.0)
    assert p32["L3"].per_element_mbit_s == pytest.approx(l0 * DUTY_CYCLE)
    assert p32["L3"].per_element_mbit_s == pytest.approx(72.0)
    assert p32["L3"].aggregate_mbit_s == pytest.approx(576.0)
    assert p32["L3"].peak_per_element_mbit_s == pytest.approx(l0)
    assert p32["L4"].per_element_mbit_s == pytest.approx(0.384)
    assert p32["L4"].aggregate_mbit_s == pytest.approx(3.072)
    assert p32["L4h"].per_element_mbit_s == pytest.approx(0.496)
    assert p32["L4h"].aggregate_mbit_s == pytest.approx(3.520)
    assert 8.0 * p32["L4h"].per_element_mbit_s == pytest.approx(3.968)
    assert p32["L5"].per_element_mbit_s == pytest.approx(0.016)
    assert p32["L5"].aggregate_mbit_s == pytest.approx(0.128)
    assert l0 / p32["L4"].per_element_mbit_s == pytest.approx(1875.0)
    assert relay_ratio(l0) == pytest.approx(72.0)
    assert relay_ratio(p32["L4"].per_element_mbit_s) == pytest.approx(0.0384)
    assert FARSIDE_RELAY_MBIT_S == pytest.approx(10.0)


def test_p16_and_p64_stay_computable() -> None:
    p16 = {row.level: row for row in rate_rows(CONFIGURATIONS[0])}
    p64 = {row.level: row for row in rate_rows(CONFIGURATIONS[2])}
    assert p16["L0"].aggregate_mbit_s == pytest.approx(2880.0)
    assert p64["L0"].aggregate_mbit_s == pytest.approx(11520.0)
    assert p16["L4"].correlations_per_element == 12
    assert p64["L4"].correlations_per_element == 48
    assert p16["L4h"].unique_correlations == 54
    assert p64["L4h"].unique_correlations == 888


def test_reverse_broadcast_is_one_core_transmission() -> None:
    expected = {
        "P16": {"L0": 12 * 720.0, "L1": 12 * 360.0, "L2": 12 * 160.0},
        "P32": {"L0": 24 * 720.0, "L1": 24 * 360.0, "L2": 24 * 160.0},
        "P64": {"L0": 48 * 720.0, "L1": 48 * 360.0, "L2": 48 * 160.0},
    }
    for config in CONFIGURATIONS:
        rates = {row.level: row for row in rate_rows(config)}
        rows = {row.level: row for row in reverse_rows(config)}
        assert set(rows) == {"L0", "L1", "L2"}
        for level, broadcast in expected[config.name].items():
            stream = element_stream_mbit_s(level)
            row = rows[level]
            assert row.stream_mbit_s == pytest.approx(stream)
            assert row.broadcast_mbit_s == pytest.approx(broadcast)
            assert row.broadcast_mbit_s == pytest.approx(
                reverse_broadcast_mbit_s(row.n_core, stream)
            )
            assert row.broadcast_mbit_s == pytest.approx(row.n_core * stream)
            assert row.n_halo * row.broadcast_mbit_s == pytest.approx(row.n_halo * row.n_core * stream)
            assert row.n_halo > 1
            assert row.delivery == DELIVERY_BROADCAST
            assert row.broadcast_mbit_s > rates[level].aggregate_mbit_s
            assert row.broadcast_mbit_s > rates["L4"].aggregate_mbit_s
        assert rows["L2"].broadcast_mbit_s < rates["L0"].aggregate_mbit_s
    p32 = {row.level: row for row in reverse_rows(CONFIGURATIONS[1])}
    assert p32["L0"].broadcast_mbit_s == pytest.approx(17280.0)
    assert p32["L1"].broadcast_mbit_s == pytest.approx(8640.0)
    assert p32["L2"].broadcast_mbit_s == pytest.approx(3840.0)


def test_core_beam_yields_one_correlation_per_halo_element() -> None:
    raw = raw_voltage_mbit_s()
    for config in CONFIGURATIONS:
        rows = beam_rows(config)
        assert [row.beam_count for row in rows] == [1, config.n_halo]
        shared, per_halo = rows
        assert shared.label == "one shared reference"
        assert per_halo.label == "one beam per halo element"
        assert shared.delivery == DELIVERY_BROADCAST
        assert per_halo.delivery == DELIVERY_PER_HALO_BEAM
        for row in rows:
            assert row.per_beam_mbit_s == pytest.approx(raw)
            assert row.per_beam_mbit_s == pytest.approx(720.0)
            assert row.receive_per_halo_mbit_s == pytest.approx(raw)
            assert row.core_transmit_mbit_s == pytest.approx(row.beam_count * raw)
            assert row.correlations_per_halo == 1
            assert row.correlations_per_halo != config.nx * config.ny
            assert row.product_per_element_mbit_s == pytest.approx(correlation_mbit_s(1))
            assert row.product_aggregate_mbit_s == pytest.approx(correlation_mbit_s(config.n_halo))
        assert shared.core_transmit_mbit_s == pytest.approx(720.0)
        assert per_halo.core_transmit_mbit_s == pytest.approx(config.n_halo * 720.0)
    p32 = beam_rows(CONFIGURATIONS[1])
    assert p32[1].core_transmit_mbit_s == pytest.approx(5760.0)
    assert p32[0].product_aggregate_mbit_s == pytest.approx(0.128)


def test_snapshot_volume_noise_and_channelized_rate() -> None:
    assert channelized_4bit_mbit_s() == pytest.approx(raw_voltage_mbit_s())
    assert channelized_4bit_mbit_s() == pytest.approx(720.0)
    assert channelized_4bit_mbit_s() != pytest.approx(subband_mbit_s())
    assert CAPTURE_DUTIES == (1.0, 0.10, 0.01)
    assert BYTES_PER_GB == 1_000_000_000
    assert noise_factor(1.0) == pytest.approx(1.0)
    assert noise_factor(0.10) == pytest.approx(1.0 / math.sqrt(0.10))
    assert noise_factor(0.01) == pytest.approx(10.0)
    assert format_fixed(noise_factor(0.10), 6) == "3.162278"
    assert format_fixed(noise_factor(0.01), 6) == "10.000000"
    assert format_fixed(noise_factor(1.0), 6) == "1.000000"
    hours = NIGHT_HOURS_EQUATORIAL
    assert hours == 354
    for duty, volume in ((1.0, 114696.0), (0.10, 11469.6), (0.01, 1146.96)):
        expected_bytes = 720.0 * 1e6 * hours * 3600.0 * duty / 8.0
        assert snapshot_volume_gb(720.0, duty) == pytest.approx(expected_bytes / BYTES_PER_GB)
        assert snapshot_volume_gb(720.0, duty) == pytest.approx(volume)
        assert average_return_mbit_s(720.0, duty) == pytest.approx(720.0 * duty)
    for config in CONFIGURATIONS:
        rows = snapshot_rows(config)
        assert len(rows) == 6
        for row in rows:
            assert row.stored_mbit_s == pytest.approx(720.0)
            assert row.average_return_mbit_s == pytest.approx(row.stored_mbit_s * row.duty)
            assert row.average_return_aggregate_mbit_s == pytest.approx(
                row.average_return_mbit_s * config.n_halo
            )
            assert row.volume_gb == pytest.approx(snapshot_volume_gb(row.stored_mbit_s, row.duty))
            assert row.noise_factor == pytest.approx(noise_factor(row.duty))
        products = {row.product for row in rows}
        assert products == {"L0 raw 4-bit", "channelized 4-bit"}
        l0 = [row for row in rows if row.product == "L0 raw 4-bit"]
        channelized = [row for row in rows if row.product == "channelized 4-bit"]
        for left, right in zip(l0, channelized):
            assert left.duty == right.duty
            assert left.average_return_mbit_s == pytest.approx(right.average_return_mbit_s)
            assert left.volume_gb == pytest.approx(right.volume_gb)
    p32 = snapshot_rows(CONFIGURATIONS[1])
    by_duty = {row.duty: row for row in p32 if row.product == "L0 raw 4-bit"}
    assert by_duty[0.10].average_return_aggregate_mbit_s == pytest.approx(576.0)
    assert by_duty[0.01].average_return_mbit_s == pytest.approx(7.2)
    assert format_fixed(by_duty[1.0].volume_gb, 3) == "114696.000"
    assert format_fixed(by_duty[0.10].volume_gb, 3) == "11469.600"
    assert format_fixed(by_duty[0.01].volume_gb, 3) == "1146.960"


def test_correlation_counts_for_p32() -> None:
    counts = correlation_counts(24, 8)
    assert counts.per_element_core == 24
    assert counts.per_element_with_halo == 31
    assert counts.unique_halo_core == 192
    assert counts.unique_halo_halo == 28
    assert counts.unique_total == 220
    assert counts.per_element_reference == 1
    one = NCHAN_BITS()
    assert correlation_mbit_s(24) == pytest.approx(24 * one)
    assert correlation_mbit_s(31) == pytest.approx(31 * one)
    assert correlation_mbit_s(220) == pytest.approx(220 * one)
    assert correlation_mbit_s(1) == pytest.approx(one)
    assert one == pytest.approx(3750 * 64 * 4 / 60 / 1e6)


def NCHAN_BITS() -> float:
    return 3750 * 64 * 4 / 60 / 1e6


def test_battery_mass_matches_li_ion_mass_kg() -> None:
    for power in (10.0, 18.0, 87.5, 24 * W_LOW, 24 * W_HIGH, 8 * (W_LOW + 5.0)):
        assert battery_mass_kg(power) == li_ion_mass_kg(power)
        assert battery_mass_kg(power) == storage_mass_kg(
            power,
            NIGHT_HOURS_EQUATORIAL,
            LI_ION_SOA_WH_PER_KG,
            usable_fraction=LUSEE_USABLE_FRACTION,
            discharge_efficiency=LUSEE_DISCHARGE_EFFICIENCY,
        )
    study = evaluate_study()
    assert study.core.mass_low_kg == li_ion_mass_kg(24 * W_LOW)
    assert study.core.mass_high_kg == li_ion_mass_kg(24 * W_HIGH)
    assert format_fixed(study.core.mass_low_kg, 1) == "99.8"
    assert format_fixed(study.core.mass_high_kg, 1) == "873.4"
    p32_zero = next(row for row in study.power if row.config == "P32" and row.additive_w == 0.0)
    assert p32_zero.halo_low_w == pytest.approx(8 * W_LOW)
    assert p32_zero.halo_high_w == pytest.approx(8 * W_HIGH)
    assert p32_zero.mass_low_kg == li_ion_mass_kg(p32_zero.halo_low_w)
    assert study.additives_w == (0.0, 1.0, 5.0)
    # The additive is not tied to a level: one power row per layout and additive.
    assert len(study.power) == len(CONFIGURATIONS) * 3


def test_line_of_sight_heights_and_roundtrip() -> None:
    radius = LUNAR_RADIUS_M
    assert radius == pytest.approx(1738_000.0)
    for distance in (500.0, 1000.0):
        height = equal_terminal_height_m(distance)
        expected = -radius + math.sqrt(radius * radius + (distance / 2.0) ** 2)
        assert height == pytest.approx(expected)
        assert two_terminal_los_m(height) == pytest.approx(distance)
        assert horizon_distance_m(height) == pytest.approx(distance / 2.0)
    assert format_fixed(equal_terminal_height_m(500.0), 6) == "0.017980"
    assert format_fixed(equal_terminal_height_m(1000.0), 6) == "0.071922"
    expected_ranges = {
        0.1: 1179.152,
        0.3: 2042.352,
        0.5: 2636.665,
        1.0: 3728.807,
    }
    for height, distance in expected_ranges.items():
        assert two_terminal_los_m(height) == pytest.approx(distance, abs=1e-3)
        assert horizon_distance_m(height) == pytest.approx(
            math.sqrt(2.0 * radius * height + height * height)
        )


def test_phase_drift_and_coherence_jitter() -> None:
    assert rf_period_ns() == pytest.approx(20.0)
    for tau in (1.0, 60.0, 1760.0):
        expected = 2.0 * math.pi * NU_TIMING_HZ * tau * ALLAN_DEVIATION
        assert phase_drift_rad(tau) == pytest.approx(expected)
        assert phase_time_offset_ns(tau) == pytest.approx(tau * ALLAN_DEVIATION * 1e9)
    assert phase_drift_rad(1.0) * 180.0 / math.pi == pytest.approx(0.18)
    assert phase_drift_rad(60.0) * 180.0 / math.pi == pytest.approx(10.8)
    assert phase_drift_rad(1760.0) * 180.0 / math.pi == pytest.approx(316.8)
    sigma = math.sqrt(-2.0 * math.log(COHERENCE_RETAINED))
    assert coherence_sigma_phi_rad() == pytest.approx(sigma)
    assert math.degrees(coherence_sigma_phi_rad()) == pytest.approx(11.517080868812343)
    assert coherence_time_ns() == pytest.approx(sigma / (2.0 * math.pi * NU_TIMING_HZ) * 1e9)
    assert coherence_tau_limit_s() == pytest.approx(
        sigma / (2.0 * math.pi * NU_TIMING_HZ * ALLAN_DEVIATION)
    )
    assert format_fixed(coherence_tau_limit_s(), 3) == "63.984"
    assert phase_drift_rad(60.0) < coherence_sigma_phi_rad()
    assert phase_drift_rad(1760.0) > coherence_sigma_phi_rad()


def test_fiber_mass() -> None:
    assert radial_length_km(8, 500.0) == pytest.approx(4.0)
    assert fiber_mass_kg(8, 500.0) == pytest.approx(16.0)
    assert fiber_mass_kg(8, 500.0) == pytest.approx(4.0 * FIBER_KG_PER_KM)
    assert fiber_mass_kg(4, 250.0) == pytest.approx(4.0)
    assert fiber_mass_kg(16, 1000.0) == pytest.approx(64.0)
    study = evaluate_study()
    p32 = next(row for row in study.fiber if row.config == "P32")
    assert p32.length_km == pytest.approx(4.0)
    assert p32.mass_kg == pytest.approx(16.0)


@pytest.mark.parametrize(
    ("call",),
    [
        (lambda: correlation_mbit_s(-1),),
        (lambda: correlation_mbit_s(True),),  # type: ignore[arg-type]
        (lambda: correlation_counts(0, 8),),
        (lambda: correlation_counts(24, 0),),
        (lambda: correlation_counts(True, 8),),  # type: ignore[arg-type]
        (lambda: duty_averaged_mbit_s(0.0),),
        (lambda: duty_averaged_mbit_s(1.1),),
        (lambda: duty_averaged_mbit_s(-0.1),),
        (lambda: subband_mbit_s(0.0),),
        (lambda: subband_mbit_s(RF_BAND_HZ + 1.0),),
        (lambda: subband_mbit_s(float("nan")),),
        (lambda: equal_terminal_height_m(0.0),),
        (lambda: equal_terminal_height_m(-500.0),),
        (lambda: horizon_distance_m(-0.1),),
        (lambda: two_terminal_los_m(-1.0),),
        (lambda: phase_drift_rad(0.0),),
        (lambda: phase_drift_rad(-1.0),),
        (lambda: phase_drift_rad(1.0, sigma_y=-1e-11),),
        (lambda: coherence_sigma_phi_rad(0.0),),
        (lambda: coherence_sigma_phi_rad(1.1),),
        (lambda: fiber_mass_kg(0, 500.0),),
        (lambda: fiber_mass_kg(8, 0.0),),
        (lambda: fiber_mass_kg(8, 500.0, kg_per_km=0.0),),
        (lambda: fiber_mass_kg(True, 500.0),),  # type: ignore[arg-type]
        (lambda: battery_mass_kg(0.0),),
        (lambda: battery_mass_kg(-1.0),),
        (lambda: evaluate_study(-1.0),),
        (lambda: rate_rows("P32"),),  # type: ignore[arg-type]
        (lambda: element_stream_mbit_s("L3"),),
        (lambda: element_stream_mbit_s("L4"),),
        (lambda: reverse_broadcast_mbit_s(0, 720.0),),
        (lambda: reverse_broadcast_mbit_s(True, 720.0),),  # type: ignore[arg-type]
        (lambda: noise_factor(0.0),),
        (lambda: noise_factor(1.1),),
        (lambda: average_return_mbit_s(-1.0, 0.1),),
        (lambda: snapshot_volume_gb(720.0, 0.0),),
        (lambda: reverse_rows("P32"),),  # type: ignore[arg-type]
    ],
)
def test_invalid_inputs_raise(call) -> None:
    with pytest.raises(ValueError):
        call()


def test_cli_writes_both_files_and_custom_additive(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "sim.halo_link", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert (tmp_path / "halo_link_v1.csv").is_file()
    assert (tmp_path / "halo_link_v1.md").is_file()
    assert completed.stdout == (
        f"{tmp_path / 'halo_link_v1.csv'}\n{tmp_path / 'halo_link_v1.md'}\n"
    )
    custom = tmp_path / "custom"
    completed_custom = subprocess.run(
        [
            sys.executable,
            "-m",
            "sim.halo_link",
            "--output-dir",
            str(custom),
            "--additive-w",
            "2",
        ],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed_custom.returncode == 0
    text = (custom / "halo_link_v1.md").read_text(encoding="utf-8")
    assert "Tabulated additives are 0, 1, 2, and 5 W" in text
    rejected = subprocess.run(
        [sys.executable, "-m", "sim.halo_link", "--output-dir", str(tmp_path), "--additive-w", "-1"],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode != 0


def test_committed_results_match_regeneration(tmp_path: Path) -> None:
    csv_path, md_path = write_results(tmp_path)
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()
    with RESULTS_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    p32_l0 = next(row for row in rows if row["table"] == "rates" and row["config"] == "P32" and row["level"] == "L0")
    p32_l4 = next(row for row in rows if row["table"] == "rates" and row["config"] == "P32" and row["level"] == "L4")
    assert p32_l0["per_element_mbit_s"] == "720.000"
    assert p32_l0["aggregate_mbit_s"] == "5760.000"
    assert p32_l4["correlations_per_element"] == "24"
    assert p32_l4["unique_correlations"] == "192"
    l4h = next(row for row in rows if row["table"] == "rates" and row["config"] == "P32" and row["level"] == "L4h")
    assert l4h["correlations_per_element"] == "31"
    assert l4h["unique_correlations"] == "220"
    reverse = next(row for row in rows if row["table"] == "reverse" and row["config"] == "P32" and row["level"] == "L0")
    assert reverse["broadcast_mbit_s"] == "17280.000"
    assert reverse["stream_mbit_s"] == "720.000"
    assert reverse["delivery"] == "one broadcast from the core, received by each halo element"
    beam = next(row for row in rows if row["table"] == "beam" and row["config"] == "P32" and row["beam_count"] == "8")
    assert beam["core_transmit_mbit_s"] == "5760.000"
    assert beam["product_per_element_mbit_s"] == "0.016"
    assert beam["correlations_per_element"] == "1"
    snapshot = next(
        row
        for row in rows
        if row["table"] == "snapshot"
        and row["config"] == "P32"
        and row["product"] == "L0 raw 4-bit"
        and row["duty"] == "0.01"
    )
    assert snapshot["average_return_mbit_s"] == "7.200"
    assert snapshot["volume_gb"] == "1146.960"
    assert snapshot["noise_factor"] == "10.000000"
    channelized = next(
        row
        for row in rows
        if row["table"] == "snapshot"
        and row["config"] == "P32"
        and row["product"] == "channelized 4-bit"
        and row["duty"] == "1.00"
    )
    assert channelized["stored_mbit_s"] == "720.000"
    assert channelized["volume_gb"] == "114696.000"


def test_doc_embeds_generated_tables() -> None:
    study = evaluate_study()
    doc = DOC.read_text(encoding="utf-8")
    for block in table_blocks(study):
        assert block in doc
    assert "not found in the sources reviewed" in doc
    assert "not quantified" in doc
    assert "[issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6)" in doc
    assert "Nick" in _section(doc, "## 6. 2027", "## 7. Open")


def _key_figures() -> tuple[str, ...]:
    p32 = _p32_rates()
    study = evaluate_study()
    zero = next(row for row in study.power if row.config == "P32" and row.additive_w == 0.0)
    fiber = next(row for row in study.fiber if row.config == "P32")
    drifts = {format_fixed(row.tau_s, 0): row for row in study.drifts}
    return (
        format_fixed(p32["L0"].per_element_mbit_s, 3),
        format_fixed(p32["L0"].aggregate_mbit_s, 3),
        format_fixed(p32["L4"].per_element_mbit_s, 3),
        format_fixed(p32["L4"].aggregate_mbit_s, 3),
        format_fixed(p32["L4h"].per_element_mbit_s, 3),
        format_fixed(p32["L4h"].aggregate_mbit_s, 3),
        str(p32["L4h"].unique_correlations),
        format_fixed(p32["L5"].per_element_mbit_s, 3),
        "1875",
        format_fixed(zero.mass_low_kg, 1),
        format_fixed(zero.mass_high_kg, 1),
        format_fixed(study.core.mass_low_kg, 1),
        format_fixed(study.core.mass_high_kg, 1),
        format_fixed(equal_terminal_height_m(500.0), 6),
        format_fixed(equal_terminal_height_m(1000.0), 6),
        format_fixed(drifts["60"].phase_deg, 4),
        format_fixed(drifts["1760"].phase_deg, 4),
        format_fixed(study.coherence.sigma_phi_deg, 4),
        format_fixed(study.coherence.tau_limit_s, 3),
        format_fixed(fiber.mass_kg, 1),
        format_fixed(fiber.length_km, 3),
        format_fixed(relay_ratio(p32["L4"].per_element_mbit_s), 4),
        "87.5",
        "17280.000",
        "8640.000",
        "3840.000",
        "34560.000",
        "114696.000",
        "11469.600",
        "1146.960",
        "3.162278",
        "10.000000",
        "1.000000",
        "7.200",
        "one broadcast from the core",
    )


def test_findings_and_dec006_pin_model_numbers() -> None:
    doc = DOC.read_text(encoding="utf-8")
    findings = _section(doc, "## 5. Findings", "## 6. 2027")
    log = DECISION.read_text(encoding="utf-8")
    decision = log[log.index("## DEC-006:") :]
    for token in _key_figures():
        assert token in findings
        assert token in decision
    assert "[issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6)" in decision
    assert "reversible" in decision.lower() or "Reversible" in decision
    assert "sim/halo_link.py" in decision
    for label in ("(a)", "(b)", "(c)", "(d)"):
        assert label in decision
    assert "correlation performed centrally" in decision
    assert "L4 is not the baseline" in decision
    assert "Accepted (2026-12-29), decision point" in decision
    findings_text = findings.lower()
    assert "l4 is not the baseline" in findings_text
    assert "correlation performed centrally" in findings
    assert "docs/halo-link-v1.md" in README.read_text(encoding="utf-8")
    assert "sim.halo_link" in README.read_text(encoding="utf-8")
