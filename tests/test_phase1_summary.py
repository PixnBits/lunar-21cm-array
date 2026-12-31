"""Phase-1 synthesis ledger: consistency, CLI, and the funding brief."""

from __future__ import annotations

import ast
import csv
import dataclasses
import subprocess
import sys
from pathlib import Path

import pytest

from sim import delivery_relay, dipole_em_fullwave, night_power_sizing
from sim.emissions_budget import format_mk
from sim.intercluster_scaling import ANALYTIC_E1, COMPACT, FULLWAVE, INCOHERENT, PLACEHOLDER, VISIBILITY
from sim.pathfinder_ref import format_fixed
from sim.phase1_summary import (
    CSV_NAME,
    MD_NAME,
    _ALLOWED_CLASSES,
    _IC_BASELINES,
    _IC_CORR_COUNTS,
    _IC_HOURS,
    _IC_SNRS,
    _IC_THRESHOLD_METRICS,
    _RELAY_JOINT_CASES,
    _RELAY_LEDGER_ORBITS,
    _RELAY_SANITY_NAMES,
    _RELAY_TOP_IDS,
    _burst_matches,
    clear_cache,
    main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS = REPO_ROOT / "results"
SUMMARY_CSV = RESULTS / CSV_NAME
SUMMARY_MD = RESULTS / MD_NAME
DOC = REPO_ROOT / "docs" / "phase1-program-v1.md"
README = REPO_ROOT / "README.md"
MODULE = REPO_ROOT / "sim" / "phase1_summary.py"
ISSUES = (4, 6, 8, 10, 11, 13)
DECISIONS = tuple(f"DEC-{number:03d}" for number in range(1, 11))


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _quantities(rows: list[dict[str, str]] | None = None) -> dict[str, dict[str, str]]:
    source = rows if rows is not None else _read_csv(SUMMARY_CSV)
    quantities = [row for row in source if row["record"] == "quantity"]
    return {row["quantity_id"]: row for row in quantities}


def _checks(rows: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    source = rows if rows is not None else _read_csv(SUMMARY_CSV)
    return [row for row in source if row["record"] == "check"]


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


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "sim.phase1_summary", *args],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def test_module_is_stdlib_and_does_not_spawn_or_use_the_network() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert imported <= {"__future__", "argparse", "csv", "io", "math", "sys", "dataclasses", "pathlib", "typing", "sim"}
    assert {"subprocess", "socket", "urllib", "requests"} & imported == set()


def test_committed_checks_compare_distinct_sources_and_pass() -> None:
    checks = _checks()
    assert len(checks) >= 40
    names = [row["quantity_id"] for row in checks]
    assert len(names) == len(set(names))
    required = {
        "p32_count_delivery_vs_pathfinder",
        "spacing_pathfinder_vs_emissions",
        "spacing_extent_vs_pathfinder",
        "halo_radius_pathfinder_vs_delivery",
        "night_hours_night_power_vs_pathfinder",
        "night_hours_snapshot_default_vs_night_power",
        "correlator_pathfinder_vs_delivery",
        "battery_mass_low_night_power_vs_pathfinder",
        "clock_drift_halo_vs_beamformer_row",
        "placeholder_rms_dipole_vs_pathfinder",
        "volume_night_mixed_sources_vs_delivery",
        "ranking_has_five_sites",
        "scale_100_high_vs_cluster_mass",
    }
    assert required <= set(names)
    for row in checks:
        assert row["check_status"] == "pass"
        assert row["item"] != row["quantity"]
        assert row["value"] != "" and row["source_module"] != ""


def test_element_count_mismatch_aborts_without_writes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(delivery_relay, "N_ELEMENTS", 31)
    out = tmp_path / "blocked"
    clear_cache()
    try:
        code = main(["--output-dir", str(out)])
    finally:
        clear_cache()
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.startswith("error:")
    assert "p32_count_delivery_vs_pathfinder" in captured.err
    assert not out.exists()


def test_night_hours_mismatch_aborts_without_writes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(night_power_sizing, "NIGHT_HOURS_EQUATORIAL", 300.0)
    out = tmp_path / "blocked"
    out.mkdir()
    sentinel = out / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    clear_cache()
    try:
        code = main(["--output-dir", str(out)])
    finally:
        clear_cache()
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert "night_hours_night_power_vs_pathfinder" in captured.err
    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert list(out.iterdir()) == [sentinel]


def test_cli_rejects_invalid_output_arguments(tmp_path: Path) -> None:
    empty = _run_cli(["--output-dir", ""])
    assert empty.returncode == 1
    assert empty.stdout == ""
    assert empty.stderr.startswith("error:")
    blank = _run_cli(["--output-dir", "   "])
    assert blank.returncode == 1
    assert blank.stdout == ""
    assert blank.stderr.startswith("error:")
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    filed = _run_cli(["--output-dir", str(blocked)])
    assert filed.returncode == 1
    assert filed.stdout == ""
    assert filed.stderr.startswith("error:")
    assert blocked.read_text(encoding="utf-8") == "x"
    unknown = _run_cli(["--not-a-flag"])
    assert unknown.returncode == 2
    assert unknown.stdout == ""
    missing = _run_cli(["--output-dir"])
    assert missing.returncode == 2
    assert missing.stdout == ""


def test_cli_regenerates_committed_files_byte_for_byte(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    completed = _run_cli(["--output-dir", str(first)])
    assert completed.returncode == 0
    assert completed.stderr == ""
    csv_path = first / CSV_NAME
    md_path = first / MD_NAME
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    assert set(path.name for path in first.iterdir()) == {CSV_NAME, MD_NAME}
    assert b"\r" not in csv_path.read_bytes()
    assert b"\r" not in md_path.read_bytes()
    assert csv_path.read_bytes() == SUMMARY_CSV.read_bytes()
    assert md_path.read_bytes() == SUMMARY_MD.read_bytes()
    again = _run_cli(["--output-dir", str(second)])
    assert again.returncode == 0
    assert (second / CSV_NAME).read_bytes() == csv_path.read_bytes()
    assert (second / MD_NAME).read_bytes() == md_path.read_bytes()


def test_quantities_agree_with_committed_results() -> None:
    qty = _quantities()
    allowed = set(_ALLOWED_CLASSES)
    for row in qty.values():
        parts = [part.strip() for part in row["result_class"].split(",")]
        assert parts and set(parts) <= allowed
        assert row["unit"] and row["source_module"] and row["source_decision"]
    ranking = _read_csv(RESULTS / "ranking_adopted.csv")
    sources = {row["site_id"]: row["source_name"] for row in _read_csv(REPO_ROOT / "data" / "candidate_sources_v1.csv")}
    for index, row in enumerate(ranking[:5], start=1):
        assert qty[f"site_rank_{index}_id"]["value"] == row["site_id"]
        assert qty[f"site_rank_{index}_fom"]["value"] == row["fom"]
        assert qty[f"site_rank_{index}_name"]["value"] == sources[row["site_id"]]
    pathfinder = next(row for row in _read_csv(RESULTS / "pathfinder_ref_v1.csv") if row["config"] == "P32")
    assert qty["p32_n_core"]["value"] == pathfinder["n_core"]
    assert qty["p32_n_halo"]["value"] == pathfinder["n_halo"]
    assert qty["p32_n_baselines"]["value"] == pathfinder["n_baselines"]
    assert qty["p32_resolution_deg"]["value"] == pathfinder["theta_full_deg"]
    assert qty["p32_area_m2"]["value"] == pathfinder["a_coll_full_m2"]
    assert qty["p32_rms_mjy"]["value"] == pathfinder["ds_mjy"]
    assert qty["p32_d2n_over_d2s"]["value"] == pathfinder["d2n_over_d2s"]
    assert qty["p32_correlator_mbit_s"]["value"] == pathfinder["rate_mbit_s"]
    assert qty["p32_power_low_w"]["value"] == pathfinder["power_total_low_w"]
    assert qty["p32_power_high_w"]["value"] == pathfinder["power_total_high_w"]
    assert qty["p32_mass_low_kg"]["value"] == pathfinder["mass_total_low_kg"]
    assert qty["p32_mass_high_kg"]["value"] == pathfinder["mass_total_high_kg"]
    assert qty["del_gb_24h"]["value"] == pathfinder["gb_per_24h"]
    dipole = _read_csv(RESULTS / "dipole_regolith_v1.csv")
    baseline = [
        row
        for row in dipole
        if row["option"] == "E1" and row["front_end"] == "high_z" and row["eps_r"] == "3.00"
    ]
    assert qty["dipole_f_res_mhz"]["value"] == baseline[0]["f_res_mhz"]
    at_30 = next(row for row in baseline if row["frequency_mhz"] == "30.000000")
    at_z = next(row for row in baseline if row["frequency_mhz"] == "27.315495")
    assert qty["dipole_area_30mhz_m2"]["value"] == at_30["a_match_sky_lower_m2"]
    assert at_30["a_match_sky_lower_m2"] == at_30["a_del_eta1_lower_m2"]
    assert qty["dipole_rms_analytic_mjy"]["value"] == at_z["ds_highz_eta1_lower_mjy"]
    assert qty["dipole_rms_placeholder_mjy"]["value"] == format_fixed(float(at_z["ds_placeholder_mjy"]), 3)
    sky = [row for row in baseline if row["sky_noise_dominated"] == "yes"]
    receiver = [row for row in baseline if row["sky_noise_dominated"] == "no"]
    assert qty["dipole_crossover_sky_mhz"]["value"] == sky[-1]["frequency_mhz"]
    assert qty["dipole_crossover_rx_mhz"]["value"] == receiver[0]["frequency_mhz"]
    emissions = _read_csv(RESULTS / "emissions_budget_v1.csv")
    seen: set[str] = set()
    for row in emissions:
        if row["nu_mhz"] in seen:
            continue
        seen.add(row["nu_mhz"])
        qid = "emissions_t_adopted_" + row["nu_mhz"].replace(".", "p")
        assert qty[qid]["value"] == format_mk(float(row["adopted_k"]))
    beam = _read_csv(RESULTS / "beamformer_cal_v1.csv")

    def beam_value(**wanted: str) -> str:
        matches = [row for row in beam if all(row.get(key) == value for key, value in wanted.items())]
        assert len(matches) == 1
        return matches[0]["value"]

    assert qty["bf_core_baselines"]["value"] == beam_value(record="geometry", quantity="n_core_baselines")
    assert qty["bf_core_groups"]["value"] == beam_value(record="geometry", quantity="n_unique_core")
    assert qty["bf_margin"]["value"] == beam_value(record="geometry", quantity="redundancy_margin")
    assert qty["bf_grating_mhz"]["value"] == beam_value(record="grating", quantity="onset_mhz")
    assert qty["bf_cmac_per_s"]["value"] == beam_value(record="compute", quantity="cmac_per_s")
    assert qty["bf_coherence_s"]["value"] == beam_value(record="compute", quantity="tau_limit_s")
    for subset in ("core", "full"):
        for weighting in ("natural", "uniform"):
            prefix = f"bf_{subset}_{weighting}"
            common = {"record": "psf", "frequency_mhz": "50.000000", "subset": subset, "weighting": weighting}
            assert qty[f"{prefix}_fwhm_l_deg"]["value"] == beam_value(quantity="fwhm_l_deg", **common)
            assert qty[f"{prefix}_fwhm_m_deg"]["value"] == beam_value(quantity="fwhm_m_deg", **common)
            assert qty[f"{prefix}_sidelobe_db"]["value"] == beam_value(quantity="sidelobe_db", **common)
    for sigma, token in (("0.0500", "0p05"), ("0.2000", "0p20"), ("1.0000", "1p00")):
        assert qty[f"bf_phase_rms_{token}_deg"]["value"] == beam_value(
            record="position", frequency_mhz="50.000000", snr="inf", sigma_m=sigma, quantity="rms_phase_deg"
        )
    delivery = _read_csv(RESULTS / "delivery_relay_v1.csv")

    def delivery_value(record: str, item: str, case: str) -> str:
        matches = [row for row in delivery if row["record"] == record and row["item"] == item and row["case"] == case]
        assert len(matches) == 1
        return matches[0]["value"]

    assert qty["del_mass_low_kg"]["value"] == delivery_value("mass", "total", "battery=low;allowance_kg=0")
    assert qty["del_mass_high_kg"]["value"] == delivery_value("mass", "total", "battery=high;allowance_kg=500")
    assert qty["del_traverse_m"]["value"] == delivery_value("geometry", "baseline_m", "")
    assert qty["del_traverse_h"]["value"] == delivery_value("timing", "traverse", "path=baseline;speed=0.05")
    assert qty["del_total_h"]["value"] == delivery_value("timing", "with_stops", "path=baseline;speed=0.05")
    assert qty["del_gb_night"]["value"] == delivery_value("relay", "volume_night", "hours=354")
    assert qty["del_burst_published_mbit_s"]["value"] == delivery_value("relay", "burst", "duty=0.85")
    assert qty["del_burst_low_duty_mbit_s"]["value"] == delivery_value("relay", "burst", "duty=0.05")
    assert qty["halo_raw_mbit_s"]["value"] in (RESULTS / "halo_link_v1.md").read_text(encoding="utf-8")
    assert qty["halo_reverse_mbit_s"]["value"] in (RESULTS / "halo_link_v1.md").read_text(encoding="utf-8")
    assert qty["scale_10_low_elements"]["value"] == "320"
    assert qty["scale_100_high_elements"]["value"] == "3200"
    assert qty["scale_100_high_landings"]["value"] == "3"
    assert qty["scale_1_low_landings"]["value"] == "1"
    assert qty["night_hours"]["value"] == "354"
    assert qty["li_ion_kg_per_w"]["result_class"] == "calculated"
    assert qty["mmrtg_crossover_w"]["result_class"] == "calculated"


def test_program_document_embeds_the_ledger_and_indexes_decisions() -> None:
    document = DOC.read_text(encoding="utf-8")
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    blocks = _table_blocks(ledger)
    assert blocks
    for block in blocks:
        assert block in document
    for decision in DECISIONS:
        assert decision in document
    for number in ISSUES:
        assert f"https://github.com/PixnBits/lunar-21cm-array/issues/{number}" in document
    assert "not found / not yet costed" in document
    assert "Nick" in document
    assert "Dark Ages power-spectrum detection is out of scope" in document
    assert "inter-cluster" in document.lower() or "Inter-cluster" in document
    readme = README.read_text(encoding="utf-8")
    assert "docs/phase1-program-v1.md" in readme
    assert "python3 -m sim.phase1_summary" in readme
    assert "GDAL and rasterio; hardware trades; web interfaces." in readme
    assert "dipole-on-regolith RF modeling" not in readme


_FW_CHECKS = {
    "fw_length_vs_e1",
    "fw_radius_vs_dipole",
    "fw_eps_vs_dipole",
    "fw_tand_vs_dipole",
    "fw_aeff_vs_pathfinder",
    "fw_c_vs_pathfinder",
    "fw_halfwave_vs_pathfinder_c",
    "fw_halfwave_vs_dipole_ideal",
    "fw_z51_hz_vs_pathfinder",
    "fw_element_count_vs_pathfinder",
    "fw_tmoon_vs_dipole",
    "fw_receiver_r_vs_dipole",
    "fw_receiver_x_vs_dipole",
    "fw_e1_area_30_vs_dipole",
    "fw_e1_rms_z51_vs_dipole",
    "fw_placeholder_rms_vs_pathfinder",
    "fw_z51_15_passive",
    "fw_z51_25_passive",
    "fw_z51_35_passive",
    "fw_two_layer_frequency_vs_pathfinder",
    "fw_two_layer_frequency_pair",
}

_REQUIREMENT = (
    "A physical measurement check of the full-wave or layered-medium sky-side "
    "effective area A_eff(f) (Package 3, impedance and beam measurement on regolith "
    "simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder."
)


def _fullwave_row(rows: list[dict[str, str]], **wanted: str) -> dict[str, str]:
    matches = [row for row in rows if all(row.get(key) == value for key, value in wanted.items())]
    assert len(matches) == 1
    return matches[0]


def test_package1_quantities_match_the_fullwave_ledger() -> None:
    qty = _quantities()
    rows = _read_csv(RESULTS / "dipole_em_fullwave_v1.csv")
    at_z = _fullwave_row(rows, record="spectrum", case="half_eps3.00", n_seg="25", frequency_mhz="27.315495")
    at_30 = _fullwave_row(rows, record="spectrum", case="half_eps3.00", n_seg="25", frequency_mhz="30.000000")
    fine = _fullwave_row(rows, record="convergence", case="half_eps3.00", n_seg="35", frequency_mhz="27.315495")
    two_min = _fullwave_row(rows, record="spectrum", case="two_d5_eps7.5", n_seg="25", frequency_mhz="27.315495")
    two_max = _fullwave_row(rows, record="spectrum", case="two_d3_eps7.5", n_seg="25", frequency_mhz="27.315495")
    assert qty["fw_f_res_mhz"]["value"] == at_z["f_res_mhz"]
    assert qty["fw_f_res_mhz"]["section"] == "Package 1"
    assert qty["fw_f_res_mhz"]["result_class"] == "calculated"
    assert qty["fw_f_res_mhz"]["source_module"] == "sim.dipole_em_fullwave"
    assert qty["fw_area_30mhz_m2"]["value"] == at_30["a_eff_sky_m2"]
    assert qty["fw_rms_z51_n25_mjy"]["value"] == at_z["ds_fullwave_mjy"]
    assert qty["fw_rms_z51_n35_mjy"]["value"] == fine["ds_fullwave_mjy"]
    assert qty["fw_two_rms_min_mjy"]["value"] == two_min["ds_fullwave_mjy"]
    assert "two_d5_eps7.5" in qty["fw_two_rms_min_mjy"]["item"]
    assert "3, 5, and 10 m" in qty["fw_two_rms_min_mjy"]["item"]
    assert qty["fw_two_rms_max_mjy"]["value"] == two_max["ds_fullwave_mjy"]
    assert "two_d3_eps7.5" in qty["fw_two_rms_max_mjy"]["item"]
    assert float(qty["fw_rms_z51_n35_mjy"]["value"]) - float(qty["fw_rms_z51_n25_mjy"]["value"]) == pytest.approx(0.4006, abs=5e-5)


def test_package1_checks_pass_and_the_brief_keeps_dec008_open() -> None:
    checks = {row["quantity_id"]: row for row in _checks()}
    assert _FW_CHECKS <= set(checks)
    for name in _FW_CHECKS:
        row = checks[name]
        assert row["check_status"] == "pass"
        assert row["item"] != row["quantity"]
    document = DOC.read_text(encoding="utf-8")
    assert "Computational Package 1 is complete" in document
    assert "Packages 2-6 remain gated on Nick's explicit hardware go" in document
    assert "DEC-008 and issue #10 remain open pending Package 3 measurement" in document
    assert "The DEC-005 30 m^2 placeholder is unchanged" in document
    assert document.count(_REQUIREMENT) >= 2
    assert "cannot be stated as converged" in document


_RELAY_METRICS = (
    ("duty", "duty"),
    ("blackout_h", "blackout_h"),
    ("peak_gb", "buffer_peak_gb"),
    ("burst_mbit_s", "burst_mbit_s"),
)


def _relay_quantity_ids() -> list[str]:
    ids = ["relay_mask_deg"]
    for site_id in _RELAY_TOP_IDS:
        token = site_id.lower()
        for _orbit_id, orbit_token in _RELAY_LEDGER_ORBITS:
            for metric, _column in _RELAY_METRICS:
                ids.append(f"relay_{token}_{orbit_token}_{metric}")
    for site_id, _orbit_id, orbit_token in _RELAY_JOINT_CASES:
        ids.append(f"relay_{site_id.lower()}_{orbit_token}_joint_duty")
    return ids


def _relay_check_names() -> set[str]:
    names = {
        "relay_gb_bytes_vs_delivery",
        "relay_gb_bytes_vs_volume_formula",
        "relay_night_hours_vs_delivery",
        "relay_baseline_mask_deg",
        "relay_rate_vs_delivery",
        "relay_coverage_has_positive_duty",
        "relay_burst_identity_vs_delivery",
        "relay_gap_buffer_vs_volume_gb",
        "relay_burst_tsiolkovsky_north_vs_delivery",
        "relay_gap_tsiolkovsky_south_vs_volume",
        "relay_adopted_site_count",
        "relay_top3_ids_vs_ranking",
        "relay_top3_ids_are_dec003",
        "relay_sanity_count",
        "relay_sanity_names",
        "relay_sanity_passed",
    }
    for site_id in _RELAY_TOP_IDS:
        token = site_id.lower()
        names.add(f"relay_lat_{token}_vs_ranking")
        names.add(f"relay_lon_{token}_vs_ranking")
    return names


def _relay_coverage_value(rows: list[dict[str, str]], site_id: str, orbit_id: str, quantity: str) -> str:
    case = f"orbit={orbit_id};mask_deg=10"
    matches = [
        row
        for row in rows
        if row["record"] == "coverage"
        and row["item"] == site_id
        and row["case"] == case
        and row["quantity"] == quantity
    ]
    assert len(matches) == 1
    return matches[0]["value"]


def test_relay_quantities_match_the_relay_ledger() -> None:
    qty = _quantities()
    relay_rows = _read_csv(RESULTS / "relay_orbit_v1.csv")
    expected = _relay_quantity_ids()
    assert [row["quantity_id"] for row in qty.values() if row["quantity_id"].startswith("relay_")] == expected
    mask = qty["relay_mask_deg"]
    assert mask["section"] == "Relay orbit"
    assert mask["value"] == "10"
    assert mask["result_class"] == "planning estimate"
    assert mask["source_module"] == "sim.relay_orbit"
    assert mask["source_decision"] == "DEC-010"
    peak_differs = False
    for site_id in _RELAY_TOP_IDS:
        token = site_id.lower()
        for orbit_id, orbit_token in _RELAY_LEDGER_ORBITS:
            for metric, column in _RELAY_METRICS:
                row = qty[f"relay_{token}_{orbit_token}_{metric}"]
                assert row["section"] == "Relay orbit"
                assert row["result_class"] == "calculated"
                assert row["source_module"] == "sim.relay_orbit"
                assert row["source_decision"] == "DEC-010"
                assert row["value"] == _relay_coverage_value(relay_rows, site_id, orbit_id, column)
                if metric == "peak_gb":
                    gap = _relay_coverage_value(relay_rows, site_id, orbit_id, "buffer_gap_gb")
                    assert row["quantity"] == "peak running-balance buffer"
                    if row["value"] != gap:
                        peak_differs = True
    assert peak_differs
    for site_id, orbit_id, orbit_token in _RELAY_JOINT_CASES:
        row = qty[f"relay_{site_id.lower()}_{orbit_token}_joint_duty"]
        assert row["quantity"] == "joint Earth/site duty"
        assert row["result_class"] == "calculated"
        assert row["value"] == _relay_coverage_value(relay_rows, site_id, orbit_id, "joint_duty")
    assert "Mare Moscoviense" in qty["relay_mare_moscoviense_halo_n_duty"]["item"]
    source = MODULE.read_text(encoding="utf-8")
    assert source.count("relay_orbit.evaluate_study") == 1
    assert "relay_orbit_v1" not in source


def test_relay_checks_pass_and_name_distinct_sources() -> None:
    checks = {row["quantity_id"]: row for row in _checks()}
    expected = _relay_check_names()
    assert expected <= set(checks)
    assert len(_RELAY_SANITY_NAMES) == 7
    names = checks["relay_sanity_names"]
    assert names["value"] == ",".join(_RELAY_SANITY_NAMES)
    assert names["source_module"] == ",".join(_RELAY_SANITY_NAMES)
    assert checks["relay_sanity_passed"]["value"] == "7"
    assert checks["relay_burst_identity_vs_delivery"]["value"] == checks["relay_burst_identity_vs_delivery"]["source_module"]
    assert int(checks["relay_burst_identity_vs_delivery"]["value"]) > 1
    assert checks["relay_rate_vs_delivery"]["value"] == "7.936000"
    assert checks["relay_night_hours_vs_delivery"]["value"] == "354"
    assert checks["relay_gb_bytes_vs_delivery"]["value"] == "1000000000"
    assert checks["relay_top3_ids_are_dec003"]["value"] == ",".join(_RELAY_TOP_IDS)
    for name in expected:
        row = checks[name]
        assert row["check_status"] == "pass"
        assert row["item"] != row["quantity"]
        assert row["value"] != "" and row["source_module"] != ""


def test_relay_burst_match_handles_zero_duty() -> None:
    rate = delivery_relay.correlator_rate_mbit_s()
    assert _burst_matches(rate, 0.0, None)
    assert not _burst_matches(rate, 0.0, 1.0)
    assert not _burst_matches(rate, 1.5, None)
    expected = delivery_relay.burst_mbit_s(rate, 0.5)
    assert _burst_matches(rate, 0.5, expected)
    assert not _burst_matches(rate, 0.5, None)
    assert not _burst_matches(rate, 0.5, expected + 1.0)
    with pytest.raises(ValueError):
        delivery_relay.burst_mbit_s(rate, 0.0)


def test_relay_gb_bytes_mismatch_aborts_without_writes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(delivery_relay, "GB_BYTES", 1.0e6)
    out = tmp_path / "blocked"
    out.mkdir()
    sentinel = out / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    clear_cache()
    try:
        code = main(["--output-dir", str(out)])
    finally:
        clear_cache()
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.startswith("error:")
    assert "relay_gb_bytes_vs_delivery" in captured.err
    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert list(out.iterdir()) == [sentinel]


def test_program_embeds_summary_and_keeps_relay_decision_open() -> None:
    document = DOC.read_text(encoding="utf-8")
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    assert ledger in document
    assert "Contact duty for a far-side equatorial site was not found" not in document
    assert "Far-side equatorial contact duty was not found" not in document
    assert "relay-orbit-v1.md" in document
    assert "PR #19" in document
    assert "No published contact duty" in document or "No published far-side" in document
    assert "measured contact remain open" in document
    assert "RF link margin" in document
    assert "crater-rim" in document.lower() or "Crater-rim" in document
    assert "DEC-010 is unchanged" in document
    assert "Issue #13 remains open" in document
    assert "Issues #4, #6, #8, #10, #11, and #13: open." in document
    assert "One Starship-class landing, a utility rover, and a high-duty store-and-forward relay" in document
    assert "The DEC-005 30 m^2 placeholder is unchanged" in document
    assert "DEC-008 and issue #10 remain open pending Package 3 measurement" in document
    assert "peak running-balance buffer" in ledger
    assert "joint Earth/site duty" in ledger


def _ic_quantity_ids() -> list[str]:
    ids: list[str] = []
    for token in ("lin", "inc"):
        for baseline in _IC_BASELINES:
            for hours in _IC_HOURS:
                for kind in _IC_SNRS:
                    for metric, _label in _IC_THRESHOLD_METRICS:
                        ids.append(f"ic_{token}_{baseline}_{int(hours)}_{kind}_{metric}")
    for count in _IC_CORR_COUNTS:
        ids.append(f"ic_compact_corr_{count}")
    ids.append(f"ic_penalty_{FULLWAVE}")
    ids.append(f"ic_penalty_{ANALYTIC_E1}")
    return ids


def _ic_csv_row(
    rows: list[dict[str, str]],
    architecture: str,
    baseline: str,
    hours: float,
    kind: str,
    n_clusters: int | None = None,
) -> dict[str, str]:
    matches = [
        row
        for row in rows
        if row["architecture"] == architecture
        and row["element_baseline"] == baseline
        and float(row["t_int_h"]) == hours
        and row["row_kind"] == kind
        and (n_clusters is None or int(row["n_clusters"]) == n_clusters)
    ]
    assert len(matches) == 1
    return matches[0]


_IC_CHECK_NAMES = {
    "ic_p32_ratio_vs_pathfinder",
    "ic_frequency_vs_pathfinder",
    "ic_mass_low_vs_delivery",
    "ic_mass_high_vs_delivery",
    "ic_landings_low_vs_delivery",
    "ic_landings_high_vs_delivery",
    "ic_threshold_mass_low_vs_delivery",
    "ic_threshold_landings_low_vs_delivery",
    "ic_fw_aeff_vs_fullwave",
    "ic_fw_tsys_vs_fullwave",
    "ic_e1_aeff_vs_dipole",
    "ic_e1_tsys_vs_dipole",
    "ic_rate_p32_vs_pathfinder",
    "ic_compact_rate_10_vs_pathfinder",
    "ic_compact_rate_100_vs_pathfinder",
    "ic_compact_rate_1000_vs_pathfinder",
    "ic_visibility_thresholds_vs_compact",
    "ic_incoherent_nc_exceeds_linear",
}


def test_intercluster_quantities_match_the_scaling_ledger() -> None:
    qty = _quantities()
    scaling = _read_csv(RESULTS / "intercluster_scaling_v1.csv")
    expected = _ic_quantity_ids()
    assert [row["quantity_id"] for row in qty.values() if row["quantity_id"].startswith("ic_")] == expected
    assert len(expected) == 149
    for token, architecture in (("lin", VISIBILITY), ("inc", INCOHERENT)):
        for baseline in _IC_BASELINES:
            for hours in _IC_HOURS:
                for kind in _IC_SNRS:
                    source = _ic_csv_row(scaling, architecture, baseline, hours, kind)
                    if token == "lin":
                        compact = _ic_csv_row(scaling, COMPACT, baseline, hours, kind)
                        assert source["n_clusters"] == compact["n_clusters"]
                        assert source["n_elements"] == compact["n_elements"]
                        assert source["landings_low_100t"] == compact["landings_low_100t"]
                        assert source["landings_high_100t"] == compact["landings_high_100t"]
                    values = {
                        "nc": source["n_clusters"],
                        "elements": source["n_elements"],
                        "land_low": source["landings_low_100t"],
                        "land_high": source["landings_high_100t"],
                    }
                    for metric, _label in _IC_THRESHOLD_METRICS:
                        row = qty[f"ic_{token}_{baseline}_{int(hours)}_{kind}_{metric}"]
                        assert row["section"] == "Inter-cluster scaling"
                        assert row["result_class"] == "calculated"
                        assert row["source_module"] == "sim.intercluster_scaling"
                        assert row["unit"] == "count"
                        assert row["value"] == values[metric]
                        assert row["value"].isdigit()
                        assert "e" not in row["value"].lower()
                        if metric in ("land_low", "land_high"):
                            assert row["source_decision"] == "DEC-010"
                        elif baseline == PLACEHOLDER:
                            assert row["source_decision"] == "DEC-005"
                        else:
                            assert row["source_decision"] == "DEC-008"
    for count in _IC_CORR_COUNTS:
        source = _ic_csv_row(scaling, COMPACT, PLACEHOLDER, 1000.0, "grid", count)
        row = qty[f"ic_compact_corr_{count}"]
        assert row["value"] == format_fixed(float(source["correlator_mbit_s"]), 6)
        assert row["unit"] == "Mbit/s"
        assert row["result_class"] == "calculated"
        assert row["source_decision"] == "DEC-005"
        assert "e" not in row["value"].lower()
        other = _ic_csv_row(scaling, COMPACT, ANALYTIC_E1, 1000.0, "grid", count)
        assert source["correlator_mbit_s"] == other["correlator_mbit_s"]
    reference = _ic_csv_row(scaling, VISIBILITY, PLACEHOLDER, 1000.0, "snr_1")
    for baseline, expected_text in ((FULLWAVE, "5.42"), (ANALYTIC_E1, "14.17")):
        other = _ic_csv_row(scaling, VISIBILITY, baseline, 1000.0, "snr_1")
        row = qty[f"ic_penalty_{baseline}"]
        ratio = int(other["n_clusters"]) / int(reference["n_clusters"])
        assert row["value"] == format_fixed(ratio, 2) == expected_text
        assert row["quantity"] == "cluster-count penalty"
        assert row["result_class"] == "calculated"
        assert row["source_decision"] == "DEC-008"
    source = MODULE.read_text(encoding="utf-8")
    assert source.count("intercluster_scaling.evaluate_study") == 1
    assert "intercluster_scaling_v1" not in source
    assert "foreground wedge" in SUMMARY_MD.read_text(encoding="utf-8").lower()


def test_intercluster_checks_pass_and_name_distinct_sources() -> None:
    checks = {row["quantity_id"]: row for row in _checks()}
    ic_names = {name for name in checks if name.startswith("ic_")}
    assert ic_names == _IC_CHECK_NAMES
    ratio = checks["ic_p32_ratio_vs_pathfinder"]
    assert ratio["value"] == ratio["source_module"] == format_fixed(128953.93981858244, 6)
    assert ratio["item"] != ratio["quantity"]
    assert checks["ic_mass_low_vs_delivery"]["value"] == format_fixed(755.8592481203008, 6)
    assert checks["ic_mass_high_vs_delivery"]["value"] == format_fixed(2593.5284210526315, 6)
    assert checks["ic_landings_low_vs_delivery"]["value"] == "1"
    assert checks["ic_landings_high_vs_delivery"]["value"] == "1"
    assert checks["ic_rate_p32_vs_pathfinder"]["value"] == "7.936000"
    assert checks["ic_rate_p32_vs_pathfinder"]["quantity"] == "sim.pathfinder_ref.correlator_mbit_s(32)"
    assert int(checks["ic_incoherent_nc_exceeds_linear"]["value"]) == 18
    assert checks["ic_visibility_thresholds_vs_compact"]["value"] == checks["ic_visibility_thresholds_vs_compact"]["source_module"]
    assert ":" in checks["ic_visibility_thresholds_vs_compact"]["value"]
    for name in _IC_CHECK_NAMES:
        row = checks[name]
        assert row["check_status"] == "pass"
        assert row["item"] != row["quantity"]
        assert row["value"] != "" and row["source_module"] != ""


def test_intercluster_area_mismatch_aborts_without_writes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    original = dipole_em_fullwave.baseline_point

    def shifted(frequency_hz: float, n_seg: int = dipole_em_fullwave.N_BASELINE):
        point = original(frequency_hz, n_seg)
        return dataclasses.replace(point, a_eff_sky_m2=point.a_eff_sky_m2 + 1.0)

    monkeypatch.setattr(dipole_em_fullwave, "baseline_point", shifted)
    out = tmp_path / "blocked"
    out.mkdir()
    sentinel = out / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    clear_cache()
    try:
        code = main(["--output-dir", str(out)])
    finally:
        clear_cache()
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.startswith("error:")
    assert "ic_fw_aeff_vs_fullwave" in captured.err
    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert list(out.iterdir()) == [sentinel]


def test_program_records_intercluster_scaling_and_keeps_decisions_open() -> None:
    document = DOC.read_text(encoding="utf-8")
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    assert ledger in document
    assert "Inter-cluster performance: not modeled." not in document
    assert "intercluster-scaling-v1.md" in document
    assert "5.42x" in document
    assert "14.17x" in document
    assert "Package 3" in document
    assert "foreground wedge" in document.lower()
    assert "horizon-limit" in document.lower()
    assert "mutual coupling" in document.lower()
    assert "topography" in document.lower()
    assert "backhaul" in document.lower()
    assert "Inter-cluster calibration remains unmodeled." in document
    assert "Issues #4, #6, #8, #10, #11, and #13: open." in document
    assert "The DEC-005 30 m^2 placeholder is unchanged" in document
    assert "DEC-008 and issue #10 remain open pending Package 3 measurement" in document
    assert "One Starship-class landing, a utility rover, and a high-duty store-and-forward relay" in document
