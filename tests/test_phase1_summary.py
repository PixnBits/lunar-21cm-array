"""Phase-1 synthesis ledger: consistency, CLI, and the funding brief."""

from __future__ import annotations

import ast
import csv
import dataclasses
import subprocess
import sys
from pathlib import Path

import pytest

from sim import (
    beamformer_cal,
    cal_smoothing,
    delivery_relay,
    dipole_em_fullwave,
    foreground_wedge,
    intercluster_scaling,
    night_power_sizing,
    placement_tolerance,
)
from sim.emissions_budget import format_mk
from sim.intercluster_scaling import ANALYTIC_E1, COMPACT, FULLWAVE, INCOHERENT, PLACEHOLDER, VISIBILITY
from sim.pathfinder_ref import Z_EVAL, format_fixed, format_sci, observed_frequency_hz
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


def _one(rows: list[dict[str, str]], **wanted: str) -> dict[str, str]:
    prefix = wanted.pop("case_prefix", None)
    matches = [row for row in rows if all(row.get(key) == value for key, value in wanted.items())]
    if prefix is not None:
        matches = [row for row in matches if row["case"].startswith(prefix)]
    assert len(matches) == 1, (wanted, prefix, len(matches))
    return matches[0]


def _mhz(frequency_hz: float) -> str:
    return format_fixed(frequency_hz / 1.0e6, 6)


def _freq_token(frequency_hz: float) -> str:
    return _mhz(frequency_hz).replace(".", "p")


def _half_token(half: float) -> str:
    return foreground_wedge._num(half).replace(".", "p")


def _window_token(window: str) -> str:
    if window == cal_smoothing.WINDOW_BH:
        return "bh"
    if window == cal_smoothing.WINDOW_MIXED:
        return "mx"
    raise AssertionError(window)


def _clocks() -> tuple[float, ...]:
    return tuple(beamformer_cal.clock_frequencies_hz())


def _rollup_ids() -> list[str]:
    expected: list[str] = ["pt_spacing_limit_m", "pt_re_place_m"]
    for frequency in _clocks():
        for _budget, token in (
            (placement_tolerance.BUDGET_SNR, "snr"),
            (placement_tolerance.BUDGET_L1, "l1"),
            (placement_tolerance.BUDGET_L5, "l5"),
        ):
            expected.append(f"pt_{token}_{_freq_token(frequency)}")
    for line in foreground_wedge.WEDGE_LINES:
        expected.append(f"wdg_fcore_{line}")
    chromatic = (
        (foreground_wedge.BUDGET_H1, "h1"),
        (foreground_wedge.BUDGET_H5, "h5"),
        (foreground_wedge.BUDGET_B1, "b1"),
        (foreground_wedge.BUDGET_B5, "b5"),
    )
    for frequency in _clocks():
        for _budget, token in chromatic:
            expected.append(f"wdg_nominal_{token}_{_freq_token(frequency)}")
    baselines = (PLACEHOLDER, FULLWAVE, ANALYTIC_E1)
    for baseline in baselines:
        for hours in intercluster_scaling.INTEGRATION_H:
            for kind, _limit in intercluster_scaling.THRESHOLDS:
                stem = f"wdg_hz_{baseline}_{int(hours)}_{kind}"
                expected.extend((f"{stem}_nc", f"{stem}_land_low", f"{stem}_land_high", f"{stem}_f"))
    expected.extend(("cs_shell_half", "cs_shell_mid", "cs_shell_wide", "cs_window_bh", "cs_window_mixed"))
    expected.extend(("cs_mixed_bh_weight", "cs_mixed_rect_weight", "cs_bias_limit", "cs_power_limit"))
    expected.extend(("cs_hera_low", "cs_hera_mid", "cs_hera_high", "cs_dec009_low", "cs_dec009_high"))
    expected.extend(("cs_dex_horizontal", "cs_dex_planarity"))
    for frequency in _clocks():
        for _budget, token in chromatic:
            expected.append(f"cs_head_{token}_{_freq_token(frequency)}")
    for frequency in _clocks():
        expected.append(f"cs_ratio_h1_{_freq_token(frequency)}")
    for frequency in _clocks():
        for token in ("real", "h5", "b1", "b5"):
            expected.append(f"cs_ach_{token}_{_freq_token(frequency)}")
    expected.extend(
        (
            "cs_span_cost_min",
            "cs_span_cost_max",
            "cs_span_snr1_min",
            "cs_span_snr1_max",
            "cs_span_raw_min",
            "cs_span_raw_max",
            "cs_span_all_min",
            "cs_span_all_max",
            "cs_span_h1_ratio_min",
            "cs_span_h1_ratio_max",
        )
    )
    for frequency in _clocks():
        for _budget, token in chromatic:
            for half in cal_smoothing.SHELL_HALVES:
                for window in cal_smoothing.SENSITIVITY_WINDOWS:
                    expected.append(
                        f"cs_grid_{token}_{_freq_token(frequency)}_{_half_token(half)}_{_window_token(window)}"
                    )
    return expected


def _case_parts(case: str) -> dict[str, str]:
    return dict(piece.split("=", 1) for piece in case.split(";") if piece)


def _hz_for_mhz(mhz: str) -> float:
    found = [frequency for frequency in _clocks() if _mhz(frequency) == mhz]
    assert len(found) == 1
    return found[0]


def test_rollup_quantities_match_the_study_ledgers() -> None:
    qty = _quantities()
    ordered = [
        row["quantity_id"]
        for row in _read_csv(SUMMARY_CSV)
        if row["record"] == "quantity" and row["quantity_id"].startswith(("pt_", "wdg_", "cs_"))
    ]
    expected = _rollup_ids()
    assert ordered == expected
    placement = _read_csv(RESULTS / "placement_tolerance_v1.csv")
    wedge = _read_csv(RESULTS / "foreground_wedge_v1.csv")
    calibration = _read_csv(RESULTS / "cal_smoothing_v1.csv")
    assert qty["pt_spacing_limit_m"]["value"] == foreground_wedge._num(
        placement_tolerance.SPACING_KEEP_FRACTION * placement_tolerance.SPACING_M
    )
    assert qty["pt_spacing_limit_m"]["result_class"] == "planning estimate"
    assert qty["pt_spacing_limit_m"]["source_decision"] == "DEC-010"
    replace = _one(wedge, record="anchor", item="re_place", quantity="sigma_m")["value"]
    assert replace == _one(calibration, record="anchor", item="re_place", quantity="sigma_m")["value"]
    assert qty["pt_re_place_m"]["value"] == replace
    assert qty["pt_re_place_m"]["result_class"] == "calculated"
    assert qty["pt_re_place_m"]["source_decision"] == "DEC-010"
    for frequency in _clocks():
        mhz = _mhz(frequency)
        for budget, token in (
            (placement_tolerance.BUDGET_SNR, "snr"),
            (placement_tolerance.BUDGET_L1, "l1"),
            (placement_tolerance.BUDGET_L5, "l5"),
        ):
            source = _one(
                placement,
                record="budget",
                item=budget,
                quantity="sigma_m",
                case=f"f={mhz};budget={budget}",
            )
            row = qty[f"pt_{token}_{_freq_token(frequency)}"]
            assert row["value"] == source["value"]
            assert row["section"] == "Placement tolerance"
            assert row["result_class"] == "calculated"
            assert row["source_module"] == "sim.placement_tolerance"
            assert row["source_decision"] == "DEC-009"
            if budget == placement_tolerance.BUDGET_SNR:
                assert "not the chromatic specification" not in row["item"]
            else:
                assert "not the chromatic specification" in row["item"]
    z_mhz = _mhz(observed_frequency_hz(Z_EVAL))
    k_text = foreground_wedge._num(foreground_wedge.K_PER_MPC)
    for line in foreground_wedge.WEDGE_LINES:
        source = _one(
            wedge,
            record="retention",
            item=line,
            quantity="f_core",
            case=f"f={z_mhz};line={line};k={k_text}",
        )
        row = qty[f"wdg_fcore_{line}"]
        assert row["value"] == source["value"]
        assert row["section"] == "Foreground wedge"
        assert row["source_module"] == "sim.foreground_wedge"
        assert row["source_decision"] == "DEC-009"
    chromatic = (
        (foreground_wedge.BUDGET_H1, "h1"),
        (foreground_wedge.BUDGET_H5, "h5"),
        (foreground_wedge.BUDGET_B1, "b1"),
        (foreground_wedge.BUDGET_B5, "b5"),
    )
    for frequency in _clocks():
        mhz = _mhz(frequency)
        for budget, token in chromatic:
            source = _one(
                wedge,
                record="budget",
                item=budget,
                quantity="sigma_m",
                case=f"f={mhz};budget={budget}",
            )
            row = qty[f"wdg_nominal_{token}_{_freq_token(frequency)}"]
            assert row["value"] == source["value"]
            assert "PR #24 nominal" in row["item"]
            assert "not the headline" in row["item"]
            assert row["quantity"] == "PR #24 nominal allowance"
            assert row["source_module"] == "sim.foreground_wedge"
            assert row["source_decision"] == "DEC-009"
    for baseline in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1):
        for hours in intercluster_scaling.INTEGRATION_H:
            for kind, _limit in intercluster_scaling.THRESHOLDS:
                case = (
                    f"baseline={baseline};t={format_fixed(hours, 0)};snr={kind};"
                    f"arch={COMPACT};line={foreground_wedge.LINE_HORIZON}"
                )
                stem = f"wdg_hz_{baseline}_{int(hours)}_{kind}"
                clusters = _one(wedge, record="threshold", item=COMPACT, case=case, quantity="n_clusters")
                low = _one(wedge, record="threshold", item=COMPACT, case=case, quantity="landings_low")
                high = _one(wedge, record="threshold", item=COMPACT, case=case, quantity="landings_high")
                sampled = _one(wedge, record="threshold", item=COMPACT, case=case, quantity="f_sampled")
                assert qty[f"{stem}_nc"]["value"] == clusters["value"]
                assert qty[f"{stem}_land_low"]["value"] == low["value"]
                assert qty[f"{stem}_land_high"]["value"] == high["value"]
                assert qty[f"{stem}_f"]["value"] == sampled["value"]
                decision = "DEC-005" if baseline == PLACEHOLDER else "DEC-008"
                assert qty[f"{stem}_nc"]["source_decision"] == decision
                assert qty[f"{stem}_f"]["source_decision"] == decision
                assert qty[f"{stem}_land_low"]["source_decision"] == "DEC-010"
                assert qty[f"{stem}_land_high"]["source_decision"] == "DEC-010"
                assert qty[f"{stem}_nc"]["source_module"] == "sim.foreground_wedge"
    for quantity_id, value, result_class in (
        ("cs_shell_half", cal_smoothing.SHELL_HALF, "planning estimate"),
        ("cs_shell_mid", cal_smoothing.SHELL_HALF_MID, "planning estimate"),
        ("cs_shell_wide", cal_smoothing.SHELL_HALF_WIDE, "planning estimate"),
        ("cs_mixed_bh_weight", cal_smoothing.MIXED_BH_WEIGHT, "planning estimate"),
        ("cs_mixed_rect_weight", cal_smoothing.MIXED_RECT_WEIGHT, "planning estimate"),
        ("cs_bias_limit", cal_smoothing.BIAS_LIMIT, "planning estimate"),
        ("cs_power_limit", cal_smoothing.POWER_LIMIT, "planning estimate"),
        ("cs_hera_low", cal_smoothing.HERA_LOW_M, "published"),
        ("cs_hera_mid", cal_smoothing.HERA_MID_M, "published"),
        ("cs_hera_high", cal_smoothing.HERA_HIGH_M, "published"),
        ("cs_dec009_low", cal_smoothing.DEC009_LOW_M, "planning estimate"),
        ("cs_dec009_high", cal_smoothing.DEC009_HIGH_M, "planning estimate"),
    ):
        assert qty[quantity_id]["value"] == foreground_wedge._num(value)
        assert qty[quantity_id]["result_class"] == result_class
        assert qty[quantity_id]["source_module"] == "sim.cal_smoothing"
    assert qty["cs_window_bh"]["value"] == cal_smoothing.WINDOW_BH
    assert qty["cs_window_mixed"]["value"] == cal_smoothing.WINDOW_MIXED
    for item, quantity_id in (("dex_horizontal", "cs_dex_horizontal"), ("dex_planarity", "cs_dex_planarity")):
        source = _one(placement, record="anchor", item=item, quantity="accuracy_m")
        row = qty[quantity_id]
        assert row["value"] == foreground_wedge._num(float(source["value"]))
        assert row["result_class"] == "published"
        assert row["source_module"] == "sim.placement_tolerance"
    labels = {
        foreground_wedge.BUDGET_H1: "horizon SNR = 1",
        foreground_wedge.BUDGET_H5: "horizon SNR = 5",
        foreground_wedge.BUDGET_B1: "buffer SNR = 1",
        foreground_wedge.BUDGET_B5: "buffer SNR = 5",
    }
    unsmoothed: list[tuple[float, float, str, str, str, str]] = []
    for frequency in _clocks():
        mhz = _mhz(frequency)
        for budget, token in chromatic:
            case = f"f={mhz};method={cal_smoothing.METHOD_NONE};budget={budget}"
            source = _one(calibration, record="headline", item=cal_smoothing.METHOD_NONE, case=case, quantity="sigma_m")
            half = _one(calibration, record="headline", item=cal_smoothing.METHOD_NONE, case=case, quantity="half_width")
            window = _one(calibration, record="headline", item=cal_smoothing.METHOD_NONE, case=case, quantity="window")
            row = qty[f"cs_head_{token}_{_freq_token(frequency)}"]
            assert row["value"] == source["value"]
            assert "headline" in row["item"]
            assert half["value"] in row["item"]
            assert window["value"] in row["item"]
            assert row["source_module"] == "sim.cal_smoothing"
            unsmoothed.append((float(source["value"]), frequency, budget, cal_smoothing.METHOD_NONE, "unsmoothed conservative", source["value"]))
            if budget == foreground_wedge.BUDGET_H1:
                ratio = _one(
                    calibration,
                    record="headline",
                    item=cal_smoothing.METHOD_NONE,
                    case=case,
                    quantity="ratio_to_pr24",
                )
                ratio_row = qty[f"cs_ratio_h1_{_freq_token(frequency)}"]
                assert ratio_row["value"] == ratio["value"]
                assert ratio_row["quantity"] == "ratio to PR #24 nominal"
    costs_kinds = (
        ("best_realistic", foreground_wedge.BUDGET_H1, "real"),
        ("best_horizon_snr5", foreground_wedge.BUDGET_H5, "h5"),
        ("best_buffer_snr1", foreground_wedge.BUDGET_B1, "b1"),
        ("best_buffer_snr5", foreground_wedge.BUDGET_B5, "b5"),
    )
    costs: list[tuple[float, float, str, str, str, str]] = []
    for frequency in _clocks():
        mhz = _mhz(frequency)
        for kind, budget, token in costs_kinds:
            source = _one(
                calibration,
                record="achieve",
                item=kind,
                quantity="sigma_m",
                case_prefix=f"f={mhz};kind={kind};",
            )
            method = _case_parts(source["case"])["method"]
            row = qty[f"cs_ach_{token}_{_freq_token(frequency)}"]
            assert row["value"] == source["value"]
            assert method in row["item"]
            assert row["source_module"] == "sim.cal_smoothing"
            assert row["source_decision"] == "DEC-009"
            costs.append((float(source["value"]), frequency, budget, method, "cost-limited", source["value"]))
    for frequency in _clocks():
        mhz = _mhz(frequency)
        for budget, token in chromatic:
            for half in cal_smoothing.SHELL_HALVES:
                for window in cal_smoothing.SENSITIVITY_WINDOWS:
                    case = (
                        f"f={mhz};method={cal_smoothing.METHOD_NONE};budget={budget};"
                        f"half={foreground_wedge._num(half)};window={window}"
                    )
                    source = _one(
                        calibration,
                        record="grid_budget",
                        item=cal_smoothing.METHOD_NONE,
                        case=case,
                        quantity="sigma_m",
                    )
                    row = qty[f"cs_grid_{token}_{_freq_token(frequency)}_{_half_token(half)}_{_window_token(window)}"]
                    assert row["value"] == source["value"]
                    nominal = half == cal_smoothing.SHELL_HALF and window == cal_smoothing.WINDOW_BH
                    if nominal:
                        assert "PR #24 nominal shell" in row["item"]
                        assert "not the headline" in row["item"]
                    else:
                        assert "sensitivity grid point" in row["item"]
                        assert "not the headline" not in row["item"]
    snr1 = [item for item in costs if item[2] in (foreground_wedge.BUDGET_H1, foreground_wedge.BUDGET_B1)]
    ratios = []
    for frequency in _clocks():
        mhz = _mhz(frequency)
        case = f"f={mhz};method={cal_smoothing.METHOD_NONE};budget={foreground_wedge.BUDGET_H1}"
        source = _one(calibration, record="headline", item=cal_smoothing.METHOD_NONE, case=case, quantity="ratio_to_pr24")
        ratios.append((float(source["value"]), frequency, source["value"], mhz))

    def endpoint(items: list[tuple[float, float, str, str, str, str]], choose_max: bool) -> tuple[float, float, str, str, str, str]:
        return (max if choose_max else min)(items, key=lambda item: (item[0], item[1], item[2], item[3], item[4]))

    spans = {
        "cs_span_cost_min": endpoint(costs, False),
        "cs_span_cost_max": endpoint(costs, True),
        "cs_span_snr1_min": endpoint(snr1, False),
        "cs_span_snr1_max": endpoint(snr1, True),
        "cs_span_raw_min": endpoint(unsmoothed, False),
        "cs_span_raw_max": endpoint(unsmoothed, True),
        "cs_span_all_min": endpoint(costs + unsmoothed, False),
        "cs_span_all_max": endpoint(costs + unsmoothed, True),
    }
    for quantity_id, item in spans.items():
        row = qty[quantity_id]
        assert row["value"] == item[5]
        assert f"{_mhz(item[1])} MHz" in row["item"]
        assert item[3] in row["item"]
        assert item[4] in row["item"]
        assert labels[item[2]] in row["item"]
    ratio_lo = min(ratios, key=lambda item: (item[0], item[1]))
    ratio_hi = max(ratios, key=lambda item: (item[0], item[1]))
    assert qty["cs_span_h1_ratio_min"]["value"] == ratio_lo[2]
    assert qty["cs_span_h1_ratio_max"]["value"] == ratio_hi[2]
    assert f"{ratio_lo[3]} MHz" in qty["cs_span_h1_ratio_min"]["item"]
    assert f"{ratio_hi[3]} MHz" in qty["cs_span_h1_ratio_max"]["item"]
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    source = MODULE.read_text(encoding="utf-8")
    for name in ("placement_tolerance", "foreground_wedge", "cal_smoothing", "position_cal"):
        assert source.count(f"{name}.evaluate_study") == 1
        assert f"{name}_v1" not in source
    assert "intercluster_scaling_v1" not in source
    assert "The nominal smoothed 17 MHz allowance is not the headline." in ledger
    assert "depended strongly on the shell edge and window" in ledger
    for banned in ("0.003268", "3.268e-3", "1e-7 to 1.7e-5"):
        assert banned not in ledger


def test_rollup_checks_pass_and_name_distinct_sources() -> None:
    qty = _quantities()
    checks = {row["quantity_id"]: row for row in _checks()}
    names = {
        "spacing_placement_vs_pathfinder",
        "spacing_placement_vs_beamformer",
        "shell_half_cal_vs_wedge",
        "n_chan_cal_vs_wedge",
        "scale_lo_cal_vs_wedge",
        "scale_hi_cal_vs_wedge",
        "budget_h1_name_cal_vs_wedge",
        "budget_h5_name_cal_vs_wedge",
        "budget_b1_name_cal_vs_wedge",
        "budget_b5_name_cal_vs_wedge",
        "k_per_mpc_wedge_vs_pathfinder",
        "d2s_wedge_vs_pathfinder",
        "n_real_placement_vs_beamformer",
        "n_real_wedge_vs_beamformer",
        "n_real_cal_vs_wedge",
        "clock_frequencies_emissions_vs_beamformer",
        "hera_low_cal_vs_wedge",
        "hera_mid_cal_vs_wedge",
        "hera_high_cal_vs_wedge",
        "dec009_low_cal_vs_wedge",
        "dec009_high_cal_vs_wedge",
        "pt_spacing_limit_vs_pathfinder",
        "pt_frequencies_vs_clock",
        "wdg_replace_vs_placement",
        "wdg_dex_horizontal_vs_placement",
        "wdg_dex_planarity_vs_placement",
        "wdg_signal_vs_placement",
        "wdg_sensitivity_vs_placement",
        "wdg_none_visibility_vs_intercluster",
        "wdg_none_compact_vs_intercluster",
        "wdg_none_incoherent_vs_intercluster",
        "wdg_p32_ratio_vs_pathfinder",
        "wdg_core_baselines_vs_beamformer",
        "wdg_groups_vs_beamformer",
        "wdg_frequencies_vs_clock",
        "wdg_compact_horizon_exceeds_intercluster",
        "cs_replace_vs_placement",
        "cs_dex_horizontal_vs_placement",
        "cs_sensitivity_50_vs_placement",
        "cs_n_core_vs_beamformer",
        "cs_nominal_unsmoothed_vs_wedge",
        "cs_shell_identity_vs_nominal",
        "cs_headline_is_grid_minimum",
        "cs_achieve_matches_headline",
        "cs_allowance_below_reference",
        "pc_hours_vs_thermal",
        "pc_meets_flags",
        "pc_joint_crlb_tighter",
        "pc_per_band_crlb_scales",
        "pc_joint_crlb_scales",
    }
    for frequency in _clocks():
        token = _freq_token(frequency)
        names.add(f"pc_pr25_{token}_vs_headline")
        names.add(f"pc_crlb1000_{token}_vs_verdict")
    for sigma in (0.05, 0.20, 1.0):
        names.add(f"pt_phase_rms_{format_fixed(sigma, 2).replace('.', 'p')}_vs_beamformer")
    for frequency in _clocks():
        names.add(f"cs_h1_nominal_{_freq_token(frequency)}_vs_wedge")
    assert names <= set(checks)
    n_freq = len(_clocks())
    n_budget = 4
    n_methods = 1 + len(cal_smoothing.DELAY_FACTORS) + len(cal_smoothing.POLY_ORDERS) + 1
    n_horizon = len((PLACEHOLDER, FULLWAVE, ANALYTIC_E1)) * len(intercluster_scaling.INTEGRATION_H) * len(intercluster_scaling.THRESHOLDS)
    assert checks["cs_nominal_unsmoothed_vs_wedge"]["value"] == str(n_freq * n_budget)
    assert checks["cs_shell_identity_vs_nominal"]["value"] == str(n_freq * n_budget)
    assert checks["cs_headline_is_grid_minimum"]["value"] == str(n_methods * n_freq * n_budget)
    assert checks["cs_achieve_matches_headline"]["value"] == str(n_freq * n_budget)
    assert checks["wdg_compact_horizon_exceeds_intercluster"]["value"] == str(n_horizon)
    below = checks["cs_allowance_below_reference"]
    assert float(below["value"]) < float(below["source_module"])
    for sigma in (0.05, 0.20, 1.0):
        token = format_fixed(sigma, 2).replace(".", "p")
        assert checks[f"pt_phase_rms_{token}_vs_beamformer"]["value"] == qty[f"bf_phase_rms_{token}_deg"]["value"]
    for name in names:
        row = checks[name]
        assert row["check_status"] == "pass"
        assert row["item"] != row["quantity"]
        assert row["value"] != "" and row["source_module"] != ""
        if name != "cs_allowance_below_reference":
            assert row["value"] == row["source_module"]


def test_shell_half_mismatch_aborts_without_writes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cal_smoothing, "SHELL_HALF", 0.04)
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
    assert "shell_half_cal_vs_wedge" in captured.err
    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert list(out.iterdir()) == [sentinel]


_LEAD_RISK = "Chromatic leakage from an unknown core position is the lead program risk."
_STALE_UNMODELED = (
    "Foreground wedge and horizon-limit loss, mutual coupling, topography, "
    "and inter-cluster backhaul mass remain unmodeled."
)


def test_program_records_calibration_as_the_lead_risk() -> None:
    document = DOC.read_text(encoding="utf-8")
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    assert ledger in document
    executive = document.split("## 2.")[0]
    risk = document.split("## 6.")[1].split("## 7.")[0]
    roadmap = document.split("## 7.")[1].split("## 8.")[0]
    assert _LEAD_RISK in executive
    assert risk.index(_LEAD_RISK) < risk.index("Power-spectrum detection")
    assert _STALE_UNMODELED not in document
    assert "Inter-cluster calibration remains unmodeled." in document
    assert "mutual coupling" in document.lower()
    assert "topography" in document.lower()
    assert "backhaul" in document.lower()
    stale = (
        "An in-solve position-calibration study is in progress as the mitigation under evaluation, "
        "and no result from that study is claimed."
    )
    consequence = (
        "calibration must determine the actual antenna positions, "
        "or a stronger calibration constraint is required"
    )
    accepted = "DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated."
    gated = (
        "The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated "
        "and the sky-model sensitivity is re-quantified."
    )
    assert stale not in document
    assert "DEC-011 is proposed and awaiting N Oliver's acceptance." not in document
    assert accepted in executive
    assert accepted in risk
    assert gated in executive
    assert gated in risk
    assert consequence in executive
    assert consequence in risk
    assert "six-point" not in executive
    assert "six-point" not in risk
    assert "The nominal smoothed 17 MHz allowance is not the headline." in document
    assert "depended strongly on the shell edge and window" in document
    assert "A measured core position that replaces the calculated allowance would reopen DEC-009." not in document
    assert "A reported result from the in-solve position-calibration study reopens DEC-009." not in document
    assert "not a demonstrated solver result" in executive
    assert "decade-spaced" in executive
    assert "5 MHz does not close" in executive
    assert "5 MHz does not close" in risk
    qty = _quantities()
    assert qty["pc_joint_crlb_1000"]["value"] in executive
    assert qty["pc_joint_crlb_10000"]["value"] in executive
    assert qty["pc_joint_crlb_1000"]["value"] in risk
    assert qty["pc_rms020_5p000000"]["value"] in executive
    assert qty["pc_rms020_50p000000"]["value"] in executive
    for banned in ("0.003268", "3.268e-3", "1e-7 to 1.7e-5"):
        assert banned not in document
        assert banned not in ledger
    for quantity_id in (
        "cs_span_snr1_min",
        "cs_span_snr1_max",
        "cs_span_cost_min",
        "cs_span_raw_min",
        "cs_hera_low",
    ):
        assert qty[quantity_id]["value"] in executive
    for quantity_id in ("cs_span_h1_ratio_min", "cs_span_h1_ratio_max", "cs_span_raw_max"):
        assert qty[quantity_id]["value"] not in executive
    below_floor = float(qty["cs_span_cost_min"]["value"]) < 1.0e-7 or float(qty["cs_span_raw_min"]["value"]) < 1.0e-7
    assert ("below 1e-7 m" in executive) is below_floor
    assert "rectangular" in qty["cs_window_mixed"]["item"]
    calibration = ledger.split("## Calibration smoothing\n\n", 1)[1]
    introduction, _table = calibration.split("\n\n", 1)
    assert _LEAD_RISK not in introduction
    assert "The nominal smoothed 17 MHz allowance is not the headline." in introduction
    assert "depended strongly on the shell edge and window" in introduction
    assert "shown to two decimal places" in introduction
    for quantity_id in ("cs_span_h1_ratio_min", "cs_span_h1_ratio_max"):
        value = qty[quantity_id]["value"]
        frequency = qty[quantity_id]["item"].rsplit(" at ", 1)[1]
        assert f"{format_fixed(float(value), 2)}x" in introduction
        assert value not in introduction
        assert frequency in introduction
        assert value in _table
    for quantity_id in ("cs_span_snr1_min", "cs_span_cost_min", "cs_span_raw_min"):
        assert qty[quantity_id]["value"] not in introduction
    assert "SNR = 1 (planning estimate)" in roadmap
    assert "SNR = 5 (planning estimate)" in roadmap
    assert "1000 h (planning estimate, published)" in roadmap
    assert "At 1000 h and SNR = 1 the compact-core" not in roadmap
    assert "at 1000 h and SNR = 1," not in roadmap
    horizon = qty[f"wdg_hz_{PLACEHOLDER}_1000_snr_1_nc"]["value"]
    assert horizon in roadmap
    assert "Issues #4, #6, #8, #10, #11, and #13: open." in document
    assert "The DEC-005 30 m^2 placeholder is unchanged" in document
    assert "DEC-008 and issue #10 remain open pending Package 3 measurement" in document
    assert "not found / not yet costed" in document
    assert "Dark Ages power-spectrum detection is out of scope" in document


_MB_QUANTITIES = (
    "mb_mc_rms_1000",
    "mb_crlb_1000",
    "mb_ratio_1000",
    "mb_gate4_1000",
    "mb_mc_rms_10000",
    "mb_crlb_10000",
    "mb_ratio_10000",
    "mb_gate4_10000",
    "mb_five_status",
    "mb_five_allowance",
    "mb_five_hours_crlb",
    "mb_five_hours_mc",
    "mb_eps_5",
    "mb_pos_5_1000",
    "mb_leak_flag_5_1000",
    "mb_pos_5_10000",
    "mb_leak_flag_5_10000",
    "mb_eps_17",
    "mb_pos_17_1000",
    "mb_leak_flag_17_1000",
    "mb_pos_17_10000",
    "mb_leak_flag_17_10000",
    "mb_eps_27",
    "mb_pos_27_1000",
    "mb_leak_flag_27_1000",
    "mb_pos_27_10000",
    "mb_leak_flag_27_10000",
    "mb_eps_50",
    "mb_pos_50_1000",
    "mb_leak_flag_50_1000",
    "mb_pos_50_10000",
    "mb_leak_flag_50_10000",
    "mb_noiseless_h_17",
    "mb_mc_h_17_1000",
    "mb_pred_h_17_1000",
    "mb_leak_ratio_17_1000",
    "mb_noiseless_h_27",
    "mb_mc_h_27_1000",
    "mb_pred_h_27_1000",
    "mb_leak_ratio_27_1000",
    "mb_gate4_factor",
    "mb_pixels",
)

_MB_CHECKS = (
    "mb_ratio_1000_matches_printed_quotient",
    "mb_gate4_1000_quiet",
    "mb_rms_1000_one_number",
    "mb_ratio_10000_matches_printed_quotient",
    "mb_gate4_10000_quiet",
    "mb_rms_10000_one_number",
    "mb_five_mhz_verdict",
    "mb_five_hours_crlb_outside_grid",
    "mb_five_hours_mc_outside_grid",
    "mb_leak_ratio_17_1000_is_quotient",
    "mb_noiseless_below_mc_17",
    "mb_leak_ratio_27_1000_is_quotient",
    "mb_noiseless_below_mc_27",
    "mb_leak_ratios_near_one",
    "mb_five_epsilon_tighter",
    "mb_17_1000_not_robust",
    "mb_pixels_exceed_legacy",
    "mb_legacy_crlb_1000_vs_position",
    "mb_legacy_crlb_10000_vs_position",
    "mb_verdict_ratio_matches_gate4",
)

_MB_EQUAL_CHECKS = (
    "mb_ratio_1000_matches_printed_quotient",
    "mb_gate4_1000_quiet",
    "mb_gate4_10000_quiet",
    "mb_rms_1000_one_number",
    "mb_rms_10000_one_number",
    "mb_five_mhz_verdict",
    "mb_leak_ratio_17_1000_is_quotient",
    "mb_leak_ratio_27_1000_is_quotient",
    "mb_leak_ratios_near_one",
    "mb_17_1000_not_robust",
    "mb_legacy_crlb_1000_vs_position",
    "mb_legacy_crlb_10000_vs_position",
    "mb_verdict_ratio_matches_gate4",
)

_GN_QUANTITIES = (
    "gn_p32_17_1000_fisher_h",
    "gn_p32_17_1000_mc_h",
    "gn_p32_17_10000_fisher_h",
    "gn_p32_17_10000_mc_h",
    "gn_p32_17_1000_fisher_meets",
    "gn_p32_17_10000_fisher_meets",
    "gn_p32_17_fisher_t_req_h",
    "gn_p32_17_10000_share100_h",
    "gn_p32_17_10000_share100_meets",
    "gn_p32_17_10000_flux10_h",
    "gn_p32_17_10000_flux10_meets",
    "gn_p64_17_10000_fisher_h",
    "gn_p64_17_10000_fisher_meets",
    "gn_p32_17_checker_h",
)

_GN_CHECKS = (
    "gn_p32_17_t_req_is_horizon_times_1000h",
    "gn_p32_17_fisher_scales_as_1_over_t",
    "gn_p32_17_1000_fisher_verdict",
    "gn_p32_17_10000_fisher_verdict",
    "gn_p32_17_10000_share100_verdict",
    "gn_p32_17_10000_flux10_verdict",
    "gn_p64_17_10000_fisher_verdict",
    "gn_p32_17_10000_share_flux_p64_meet",
    "gn_p32_17_10000_fisher_misses",
    "gn_p32_17_checker_above_one",
)


def _mb_row(rows: list[dict[str, str]], **wanted: str) -> dict[str, str]:
    matches = [row for row in rows if all(row.get(key) == value for key, value in wanted.items())]
    assert len(matches) == 1
    return matches[0]


def test_multiband_ledger_rows_match_the_study_csv() -> None:
    qty = _quantities()
    rows = _read_csv(RESULTS / "position_cal_multiband_v1.csv")
    assert tuple(qty)[-len(_GN_QUANTITIES) - len(_MB_QUANTITIES) : -len(_GN_QUANTITIES)] == _MB_QUANTITIES
    assert tuple(qty)[-len(_GN_QUANTITIES) :] == _GN_QUANTITIES
    expected = {
        "mb_mc_rms_1000": _mb_row(rows, record="five_mhz", item="position", case="hours=1000.000000", quantity="mc_rms_m"),
        "mb_mc_rms_10000": _mb_row(rows, record="five_mhz", item="position", case="hours=10000.000000", quantity="mc_rms_m"),
        "mb_crlb_1000": _mb_row(rows, record="crlb", item="joint", case="hours=1000.000000", quantity="position_rms_m"),
        "mb_crlb_10000": _mb_row(rows, record="crlb", item="joint", case="hours=10000.000000", quantity="position_rms_m"),
        "mb_ratio_1000": _mb_row(rows, record="gate4", item="position", case="hours=1000.000000", quantity="ratio"),
        "mb_ratio_10000": _mb_row(rows, record="gate4", item="position", case="hours=10000.000000", quantity="ratio"),
        "mb_gate4_1000": _mb_row(rows, record="gate4", item="position", case="hours=1000.000000", quantity="trigger"),
        "mb_gate4_10000": _mb_row(rows, record="gate4", item="position", case="hours=10000.000000", quantity="trigger"),
        "mb_five_status": _mb_row(rows, record="five_mhz", item="grid", case="", quantity="status"),
        "mb_five_allowance": _mb_row(rows, record="five_mhz", item="allowance", case="", quantity="m"),
        "mb_five_hours_crlb": _mb_row(rows, record="five_mhz", item="requirement", case="crlb", quantity="t_req_h"),
        "mb_five_hours_mc": _mb_row(rows, record="five_mhz", item="requirement", case="mc", quantity="t_req_h"),
        "mb_noiseless_h_17": _mb_row(
            rows, record="leak", item="conservative", case="f=17.000000;sigma=0.050000;eps=2.000e-7", quantity="horizon_shell",
        ),
        "mb_noiseless_h_27": _mb_row(
            rows, record="leak", item="conservative", case="f=27.315495;sigma=0.050000;eps=2.000e-7", quantity="horizon_shell",
        ),
        "mb_mc_h_17_1000": _mb_row(
            rows, record="verdict", item="mc_leak", case="f=17.000000;hours=1000.000000", quantity="horizon_conservative",
        ),
        "mb_mc_h_27_1000": _mb_row(
            rows, record="verdict", item="mc_leak", case="f=27.315495;hours=1000.000000", quantity="horizon_conservative",
        ),
        "mb_pred_h_17_1000": _mb_row(
            rows, record="mc", item="leak_pred", case="f=17.000000;hours=1000.000000", quantity="horizon_conservative",
        ),
        "mb_pred_h_27_1000": _mb_row(
            rows, record="mc", item="leak_pred", case="f=27.315495;hours=1000.000000", quantity="horizon_conservative",
        ),
        "mb_leak_ratio_17_1000": _mb_row(
            rows, record="mc", item="leak_ratio", case="f=17.000000;hours=1000.000000", quantity="horizon",
        ),
        "mb_leak_ratio_27_1000": _mb_row(
            rows, record="mc", item="leak_ratio", case="f=27.315495;hours=1000.000000", quantity="horizon",
        ),
        "mb_gate4_factor": _mb_row(rows, record="anchor", item="gate4", case="", quantity="factor"),
        "mb_pixels": _mb_row(rows, record="anchor", item="pixels", case="diffuse", quantity="count"),
    }
    for quantity_id, source in expected.items():
        assert qty[quantity_id]["value"] == source["value"]
        assert qty[quantity_id]["result_class"] == source["result_class"]
    assert qty["mb_pos_17_1000"]["value"] == "meets (not robust)"
    assert qty["mb_pos_17_1000"]["result_class"] == "calculated"
    for mhz, token in (("5.000000", "5"), ("17.000000", "17"), ("27.315495", "27"), ("50.000000", "50")):
        epsilon = _mb_row(rows, record="verdict", item="epsilon", case=f"f={mhz};sigma=0.050000", quantity="tolerable")
        assert qty[f"mb_eps_{token}"]["value"] == epsilon["value"]
        for hours, hour_token in (("1000.000000", "1000"), ("10000.000000", "10000")):
            case = f"f={mhz};hours={hours}"
            leak = _mb_row(rows, record="verdict", item="mc_leak", case=case, quantity="horizon_meets")
            assert qty[f"mb_leak_flag_{token}_{hour_token}"]["value"] == leak["value"]
            if not (mhz == "17.000000" and hours == "1000.000000"):
                position = _mb_row(rows, record="verdict", item="position", case=case, quantity="mc_meets")
                assert qty[f"mb_pos_{token}_{hour_token}"]["value"] == position["value"]
    assert qty["mb_five_status"]["value"] == "does not meet"
    assert qty["mb_gate4_1000"]["value"] == "does not fire"
    assert qty["mb_gate4_10000"]["value"] == "does not fire"
    assert qty["mb_gate4_factor"]["result_class"] == "planning estimate"
    for quantity_id in _MB_QUANTITIES:
        row = qty[quantity_id]
        assert row["section"] == "Shared-position multi-band calibration"
        assert row["source_module"] == "sim.position_cal_multiband"
        assert row["source_decision"] == "DEC-011"
        assert all(part.strip() in _ALLOWED_CLASSES for part in row["result_class"].split(","))
    source = MODULE.read_text(encoding="utf-8")
    assert source.count("position_cal.evaluate_study") == 1
    assert "position_cal_v1" not in source
    assert source.count("sim.position_cal_multiband.evaluate_study is not re-run") == 1
    assert "results/position_cal_multiband_v1.csv" in source
    assert source.count("sim.gain_noise_budget.evaluate_study is not re-run") == 1
    assert "results/gain_noise_budget_v1.csv" in source


def test_multiband_checks_pass_and_tie_printed_ratios() -> None:
    checks = {row["quantity_id"]: row for row in _checks()}
    assert set(_MB_CHECKS) <= set(checks)
    for name in _MB_CHECKS:
        row = checks[name]
        assert row["check_status"] == "pass"
        assert row["item"] != row["quantity"]
        assert row["value"] != "" and row["source_module"] != ""
    for name in _MB_EQUAL_CHECKS:
        row = checks[name]
        assert row["value"] == row["source_module"]
    rows = _read_csv(RESULTS / "position_cal_multiband_v1.csv")
    for token, hours in (("1000", "1000.000000"), ("10000", "10000.000000")):
        mc = float(_mb_row(rows, record="five_mhz", item="position", case=f"hours={hours}", quantity="mc_rms_m")["value"])
        crlb = float(_mb_row(rows, record="five_mhz", item="position", case=f"hours={hours}", quantity="crlb_m")["value"])
        stored = _mb_row(rows, record="gate4", item="position", case=f"hours={hours}", quantity="ratio")["value"]
        row = checks[f"mb_ratio_{token}_matches_printed_quotient"]
        assert row["value"] == format_sci(mc / crlb)
        assert row["source_module"] == stored
        assert abs(mc / crlb - float(stored)) / float(stored) <= 2.0e-4
    assert checks["mb_17_1000_not_robust"]["value"] == "meets|does not meet|meets (not robust)"
    assert float(checks["mb_five_hours_crlb_outside_grid"]["value"]) > float(checks["mb_five_hours_crlb_outside_grid"]["source_module"])
    assert float(checks["mb_five_hours_mc_outside_grid"]["value"]) > float(checks["mb_five_hours_mc_outside_grid"]["source_module"])
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    assert "## Shared-position multi-band calibration" in ledger
    assert "Gate 1 is demonstrated" in ledger
    assert "sim.position_cal_multiband.evaluate_study is not re-run here." in ledger
    assert "not a demonstrated solver result" in ledger


def test_gain_noise_ledger_rows_match_the_study_csv() -> None:
    qty = _quantities()
    rows = _read_csv(RESULTS / "gain_noise_budget_v1.csv")
    assert tuple(qty)[-len(_GN_QUANTITIES) :] == _GN_QUANTITIES
    expected = {
        "gn_p32_17_1000_fisher_h": _mb_row(
            rows, record="noise", item="fisher", case="config=P32;f=17.000000;hours=1000.000000", quantity="horizon",
        ),
        "gn_p32_17_1000_mc_h": _mb_row(
            rows, record="noise", item="mc", case="config=P32;f=17.000000;hours=1000.000000", quantity="horizon",
        ),
        "gn_p32_17_10000_fisher_h": _mb_row(
            rows, record="noise", item="fisher", case="config=P32;f=17.000000;hours=10000.000000", quantity="horizon",
        ),
        "gn_p32_17_10000_mc_h": _mb_row(
            rows, record="noise", item="mc", case="config=P32;f=17.000000;hours=10000.000000", quantity="horizon",
        ),
        "gn_p32_17_1000_fisher_meets": _mb_row(
            rows, record="verdict", item="fisher", case="config=P32;f=17.000000;hours=1000.000000", quantity="horizon_meets",
        ),
        "gn_p32_17_10000_fisher_meets": _mb_row(
            rows, record="verdict", item="fisher", case="config=P32;f=17.000000;hours=10000.000000", quantity="horizon_meets",
        ),
        "gn_p32_17_fisher_t_req_h": _mb_row(
            rows, record="allow", item="fisher", case="config=P32;f=17.000000;hours=1000.000000", quantity="t_req_h",
        ),
        "gn_p32_17_10000_share100_h": _mb_row(
            rows, record="share", item="fisher", case="config=P32;f=17.000000;hours=10000.000000;share=1.000e2", quantity="horizon",
        ),
        "gn_p32_17_10000_share100_meets": _mb_row(
            rows, record="share", item="fisher", case="config=P32;f=17.000000;hours=10000.000000;share=1.000e2", quantity="horizon_meets",
        ),
        "gn_p32_17_10000_flux10_h": _mb_row(
            rows, record="flux", item="points", case="config=P32;f=17.000000;hours=10000.000000;points=10.000000", quantity="horizon",
        ),
        "gn_p32_17_10000_flux10_meets": _mb_row(
            rows, record="flux", item="points", case="config=P32;f=17.000000;hours=10000.000000;points=10.000000", quantity="horizon_meets",
        ),
        "gn_p64_17_10000_fisher_h": _mb_row(
            rows, record="noise", item="fisher", case="config=P64;f=17.000000;hours=10000.000000", quantity="horizon",
        ),
        "gn_p64_17_10000_fisher_meets": _mb_row(
            rows, record="verdict", item="fisher", case="config=P64;f=17.000000;hours=10000.000000", quantity="horizon_meets",
        ),
        "gn_p32_17_checker_h": _mb_row(
            rows, record="prior", item="floor", case="config=P32;f=17.000000", quantity="horizon_at_checker",
        ),
    }
    for quantity_id, source in expected.items():
        assert qty[quantity_id]["value"] == source["value"]
        assert qty[quantity_id]["result_class"] == source["result_class"]
        assert qty[quantity_id]["unit"] == source["unit"]
    assert qty["gn_p32_17_1000_fisher_h"]["value"] == "2.060e1"
    assert qty["gn_p32_17_1000_mc_h"]["value"] == "2.210e1"
    assert qty["gn_p32_17_10000_fisher_h"]["value"] == "2.060e0"
    assert qty["gn_p32_17_10000_mc_h"]["value"] == "2.079e0"
    assert qty["gn_p32_17_fisher_t_req_h"]["value"] == "2.060e4"
    assert qty["gn_p32_17_10000_share100_h"]["value"] == "8.074e-1"
    assert qty["gn_p32_17_10000_flux10_h"]["value"] == "3.354e-1"
    assert qty["gn_p64_17_10000_fisher_h"]["value"] == "6.578e-1"
    assert qty["gn_p32_17_checker_h"]["value"] == "4.114e6"
    assert qty["gn_p32_17_1000_fisher_meets"]["value"] == "does not meet"
    assert qty["gn_p32_17_10000_fisher_meets"]["value"] == "does not meet"
    assert qty["gn_p32_17_10000_share100_meets"]["value"] == "meets"
    assert qty["gn_p32_17_10000_flux10_meets"]["value"] == "meets"
    assert qty["gn_p64_17_10000_fisher_meets"]["value"] == "meets"
    for quantity_id in _GN_QUANTITIES:
        row = qty[quantity_id]
        assert row["section"] == "Gain-solution noise"
        assert row["source_module"] == "sim.gain_noise_budget"
        assert row["source_decision"] == "DEC-013"
        assert all(part.strip() in _ALLOWED_CLASSES for part in row["result_class"].split(","))
        assert "planning estimate" in row["item"] or quantity_id == "gn_p32_17_checker_h"
    source = MODULE.read_text(encoding="utf-8")
    assert "from sim.gain_noise_budget" not in source
    assert "import sim.gain_noise_budget" not in source
    assert source.count("sim.gain_noise_budget.evaluate_study is not re-run") == 1
    assert "results/gain_noise_budget_v1.csv" in source


def test_gain_noise_checks_pass_and_tie_printed_horizons() -> None:
    check_rows = _checks()
    checks = {row["quantity_id"]: row for row in check_rows}
    assert tuple(row["quantity_id"] for row in check_rows[-len(_GN_CHECKS) :]) == _GN_CHECKS
    assert set(_GN_CHECKS) <= set(checks)
    for name in _GN_CHECKS:
        row = checks[name]
        assert row["check_status"] == "pass"
        assert row["item"] != row["quantity"]
        assert row["value"] != "" and row["source_module"] != ""
    rows = _read_csv(RESULTS / "gain_noise_budget_v1.csv")
    fisher_1000 = _mb_row(
        rows, record="noise", item="fisher", case="config=P32;f=17.000000;hours=1000.000000", quantity="horizon",
    )["value"]
    fisher_10000 = _mb_row(
        rows, record="noise", item="fisher", case="config=P32;f=17.000000;hours=10000.000000", quantity="horizon",
    )["value"]
    t_req = _mb_row(
        rows, record="allow", item="fisher", case="config=P32;f=17.000000;hours=1000.000000", quantity="t_req_h",
    )["value"]
    assert checks["gn_p32_17_t_req_is_horizon_times_1000h"]["value"] == format_sci(float(fisher_1000) * 1000.0)
    assert checks["gn_p32_17_t_req_is_horizon_times_1000h"]["source_module"] == t_req
    assert checks["gn_p32_17_fisher_scales_as_1_over_t"]["value"] == format_sci(float(fisher_1000) / 10.0)
    assert checks["gn_p32_17_fisher_scales_as_1_over_t"]["source_module"] == fisher_10000
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    assert "## Gain-solution noise" in ledger
    assert "DEC-013 is Proposed" in ledger
    assert "None is the baseline." in ledger
    assert "sim.gain_noise_budget.evaluate_study is not re-run here." in ledger
    assert "The numerical allowance is not met." in ledger
    assert "5 MHz does not close." in ledger
    assert "DEC-010 is not relaxed." in ledger


def test_program_records_dec011_gates_dec012_rank_and_test_plan_go() -> None:
    document = DOC.read_text(encoding="utf-8")
    executive = document.split("## 2.")[0]
    assert "(calculated extrapolations)" in document.splitlines()[14]
    assert "(calculated extrapolations)" in executive
    section5 = document.split("## 5.")[1].split("## 6.")[0]
    risk = document.split("## 6.")[1].split("## 7.")[0]
    roadmap = document.split("## 7.")[1].split("## 8.")[0]
    asks = document.split("## 10.", 1)[1]
    for place in (executive, risk):
        assert "Gate 1 is demonstrated" in place
        assert "8.593e-1" in place
        assert "9.469e-1" in place
        assert "DEC-010 is not relaxed" in place
        assert "Issue #28 stays open" in place
        assert "5 MHz does not close" in place
    for token in (
        "0.903041",
        "0.838591",
        "0.825024",
        "Variant B is a sensitivity case",
        "Issue #30 stays open",
        "7.870e-1",
        "5.277e-2",
        "2.113e1",
        "2.312e0",
        "2.019e1",
        "2.165e0",
        "1.047e0",
        "1.068e0",
        "2.107e5",
        "1.556e5",
        "meets (not robust)",
        "3.000000",
        "does not fire",
    ):
        assert token in executive
    assert "docs/test-plans/" in section5
    assert "Each of Packages 2-6 requires N Oliver's explicit go before any hardware work." in section5
    assert "Packages 2-6 remain gated on Nick's explicit hardware go" in section5
    assert "not found / not yet costed" in section5
    assert "The funding target, the audience, and the proposal format are TBD." not in document
    assert "technical and program reviewers who need an auditable decision log and regeneration path" in asks
    assert "this brief's current structure" in asks
    assert "not found / not yet costed" in asks
    assert "LROC NAC stereo or equivalent" in document
    assert "Use existing controlled NAC DTMs if they cover the sites" in asks
    assert "Each of Packages 2-6 requires N Oliver's explicit go before any hardware work." in asks
    for token in ("12896", "69888", "182674", "203814", "1104583", "2887183"):
        assert token in roadmap
    assert "DEC-005" in roadmap
    assert "DEC-008 E1" in roadmap
    assert "No public Starship lander specification" in risk
    assert "Issue #30 stays open" in document
    assert "DEC-013" in document
    assert "https://github.com/PixnBits/lunar-21cm-array/issues/40" in document
    assert "Decision points awaiting acceptance" in document
    assert "N Oliver gave no blanket go on 2027-01-01" in section5
    assert "The numerical allowance is not met" in executive
    assert "Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance" in executive
    assert "none of cross-band slope sharing, catalogue scale, or a 64-element core is the baseline" in executive
    assert "Issue #40 stays open" in document


def test_oliver_2027_01_01_decisions_are_recorded() -> None:
    decisions = (REPO_ROOT / "docs" / "decision-log.md").read_text(encoding="utf-8")
    document = DOC.read_text(encoding="utf-8")
    plans = (REPO_ROOT / "docs" / "test-plans" / "README.md").read_text(encoding="utf-8")
    ledger = SUMMARY_MD.read_text(encoding="utf-8")
    dec011 = decisions.split("## DEC-011:", 1)[1].split("## DEC-012:", 1)[0]
    dec013 = decisions.split("## DEC-013:", 1)[1]
    assert decisions.index("## DEC-012:") < decisions.index("## DEC-013:")
    assert "**Status:** Proposed (reversible decision point) by N Oliver on 2027-01-01" in dec013
    assert "**Status:** Accepted" not in dec013
    assert "[issue #40](https://github.com/PixnBits/lunar-21cm-array/issues/40)" in dec013
    assert "Select none as the baseline." in dec013
    assert "Acceptance of this entry would not by itself relax DEC-010 or ungate DEC-011." in dec013
    assert "2.060e1" in dec013 and "2.060e0" in dec013
    assert "2.210e1" in dec013 and "2.079e0" in dec013
    assert "2.060e4" in dec013
    assert "8.074e-1" in dec013 and "3.354e-1" in dec013 and "6.578e-1" in dec013
    assert "4.114e6" in dec013
    assert "(calculated;" in dec013 or "(calculated)" in dec013 or ", calculated" in dec013
    assert "planning estimates" in dec013
    assert "**Gate 3 disposition (2027-01-01):**" in dec011
    assert "N Oliver formally accepts on 2027-01-01" in dec011
    assert "Gate 3 is met by that explicit acceptance of the shortfall." in dec011
    assert "The numerical allowance is not met." in dec011
    assert "neither is selected as the baseline." in dec011
    assert "DEC-013 is pending." in dec011
    assert "DEC-010 is not relaxed." in dec011
    assert "Issues #28 and #30 stay open." in dec011
    assert "5 MHz does not close." in dec011
    assert "1.053e-7 m, calculated" in dec011
    assert "| DEC-013 | Proposed (reversible decision point) by N Oliver on 2027-01-01 |" in document
    assert "### Decision points awaiting acceptance" in document
    assert "[issue #40](https://github.com/PixnBits/lunar-21cm-array/issues/40)" in document
    assert "The funding target remains not yet costed." in document
    assert "technical and program reviewers who need an auditable decision log and regeneration path" in document
    assert "this brief's current structure" in document
    assert "The funding target, the audience, and the proposal format are TBD." not in document
    assert "Packages 2-6 remain gated on Nick's explicit hardware go" in document
    assert "N Oliver gave no blanket go on 2027-01-01" in document
    assert "N Oliver gave no blanket go on 2027-01-01" in plans
    assert "Packages 2 and 3 are the highest priority." in document
    assert "Packages 2 and 3 are the highest priority." in plans
    assert "No package starts without that reference on file." in document
    assert "No package starts without that reference on file." in plans
    assert "N Oliver approved on 2027-01-01 high-resolution terrain models for Pauli, Mare Moscoviense, and Isaev." in document
    assert "Variant A remains the ranking of record until new DEMs are ingested and the FoM is re-run." in document
    assert "Use existing controlled NAC DTMs if they cover the sites" in document
    assert "Issue #40 stays open" in document
    assert "Issues #28 and #30 stay open" in document or "Issue #28 stays open" in document
    assert "The numerical allowance is not met" in document
    assert "5 MHz does not close" in document
    assert "DEC-013 is Proposed" in ledger
    assert "None is the baseline." in ledger
    assert "The numerical allowance is not met." in ledger
    assert "calculated" in dec013
    assert "planning estimate" in document.lower() or "planning estimates" in document
