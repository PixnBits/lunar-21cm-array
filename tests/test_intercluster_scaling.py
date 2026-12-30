"""Inter-cluster power-spectrum scaling identities and regeneration."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.delivery_relay import (
    STARSHIP_CAPACITY_T,
    cluster_mass_kg,
    landing_count,
    mass_cases,
    scale_rows,
    check_dec005_battery,
)
from sim.dipole_em_fullwave import HEIGHT_BASELINE_M
from sim.intercluster_scaling import (
    ANALYTIC_E1,
    ARCHITECTURES,
    COMPACT,
    CSV_NAME,
    DOC_NAME,
    FULLWAVE,
    INCOHERENT,
    MD_NAME,
    PLACEHOLDER,
    VISIBILITY,
    evaluate_study,
    main,
    render_csv,
    render_funding_report,
    render_markdown,
    write_results,
)
from sim.pathfinder_ref import (
    A_EFF_M2,
    B_PS_HZ,
    D2S_MK2,
    K_PER_MPC,
    SPACING_M,
    T_INT_S,
    evaluate_reference,
    format_fixed,
    format_sci,
    power_spectrum_noise_mk2,
    shared_evaluation,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / DOC_NAME
README = REPO_ROOT / "README.md"
SOURCE = REPO_ROOT / "sim" / "intercluster_scaling.py"

LOW_MASS = {
    1: 755.8592481203008,
    10: 7558.592481203007,
    100: 75585.92481203008,
}
HIGH_MASS = {
    1: 2593.5284210526315,
    10: 25935.284210526315,
    100: 259352.84210526317,
}
LOW_LANDINGS = {1: 1, 10: 1, 100: 1}
HIGH_LANDINGS = {1: 1, 10: 1, 100: 3}


@pytest.fixture(scope="module")
def study():
    result = evaluate_study()
    assert result.sane
    return result


def _grid(study, architecture: str, baseline: str, hours: float, count: int):
    return next(
        row
        for row in study.rows
        if row.architecture == architecture
        and row.element_baseline == baseline
        and row.t_int_h == hours
        and row.row_kind == "grid"
        and row.n_clusters == count
    )


def _threshold(study, architecture: str, baseline: str, hours: float, kind: str):
    return next(
        row
        for row in study.rows
        if row.architecture == architecture
        and row.element_baseline == baseline
        and row.t_int_h == hours
        and row.row_kind == kind
    )


def test_source_uses_one_cached_drive_and_not_a_sweep() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    assert "baseline_resonance" not in text
    imported = text.split("from sim.dipole_em_fullwave import", 1)[1].split(")", 1)[0]
    assert "evaluate_study" not in imported
    assert "baseline_point" in imported
    assert "_metrics" in imported


def test_nc1_matches_pathfinder_for_every_architecture(study) -> None:
    _sky, rows = evaluate_reference()
    p32 = next(row for row in rows if row.config.name == "P32")
    assert p32.d2n_mk2 == 56739.733520176276
    assert p32.d2n_over_d2s == 128953.93981858244
    assert format_sci(p32.d2n_over_d2s) == "1.290e5"
    assert p32.n_core == 24
    assert p32.n_total == 32
    matched = []
    for architecture in ARCHITECTURES:
        row = _grid(study, architecture, PLACEHOLDER, 1000.0, 1)
        matched.append(row)
        assert row.d2n_mk2 == p32.d2n_mk2
        assert row.d2n_over_d2s == p32.d2n_over_d2s
        assert row.snr == D2S_MK2 / p32.d2n_mk2
        assert row.n_elements == 32
        assert row.core_noise_count == 24
        assert row.t_int_s == T_INT_S
    assert len(matched) == 3
    assert _grid(study, INCOHERENT, FULLWAVE, 1000.0, 1).d2n_over_d2s == 698873.7858814354
    assert _grid(study, INCOHERENT, ANALYTIC_E1, 1000.0, 1).d2n_over_d2s == 1826732.020884905


def test_element_inputs_match_the_cached_helpers(study) -> None:
    by_name = {item.name: item for item in study.baselines}
    placeholder = by_name[PLACEHOLDER]
    fullwave = by_name[FULLWAVE]
    analytic = by_name[ANALYTIC_E1]
    assert placeholder.a_eff_m2 == A_EFF_M2 == 30.0
    assert placeholder.tsys_k == 22665.866089554682
    assert placeholder.t_antenna_k is None
    assert placeholder.t_receiver_k is None
    assert format_fixed(placeholder.ds_mjy, 4) == "11.0397"
    assert fullwave.a_eff_m2 == 10.730944229524313
    assert fullwave.t_antenna_k == 3708.1854642715493
    assert fullwave.t_receiver_k == 20697.549946310082
    assert fullwave.tsys_k == fullwave.t_antenna_k + fullwave.t_receiver_k
    assert fullwave.tsys_k == 24405.73541058163
    assert fullwave.height_m == HEIGHT_BASELINE_M == 0.05
    assert format_fixed(fullwave.ds_mjy, 4) == "33.2323"
    assert analytic.a_eff_m2 == 5.07381975409725
    assert analytic.t_antenna_k == 3741.915910083012
    assert analytic.t_receiver_k == 18756.542790612053
    assert analytic.tsys_k == 22498.458700695064
    assert analytic.height_m == 0.0
    assert format_fixed(analytic.ds_mjy, 4) == "64.7924"
    assert placeholder.ds_mjy < fullwave.ds_mjy < analytic.ds_mjy
    assert placeholder.noise_factor < fullwave.noise_factor < analytic.noise_factor


def test_mass_and_landings_match_delivery_relay(study) -> None:
    battery_low, battery_high = check_dec005_battery()
    cases = {(item.battery_name, item.allowance_kg): item for item in mass_cases()}
    scales = {
        (item.n_clusters, item.battery_name, item.allowance_kg, item.deployer_mode): item
        for item in scale_rows()
    }
    seen = set()
    for row in study.rows:
        if row.n_clusters not in LOW_MASS:
            continue
        seen.add(row.n_clusters)
        assert row.mass_low_kg == LOW_MASS[row.n_clusters]
        assert row.mass_high_kg == HIGH_MASS[row.n_clusters]
        assert row.landings_low_100t == LOW_LANDINGS[row.n_clusters]
        assert row.landings_high_100t == HIGH_LANDINGS[row.n_clusters]
        assert row.mass_low_kg == cluster_mass_kg(row.n_clusters, battery_low, 0.0, "per_cluster")[3]
        assert row.mass_high_kg == cluster_mass_kg(
            row.n_clusters, battery_high, 500.0, "per_cluster"
        )[3]
        assert row.landings_low_100t == landing_count(row.mass_low_kg, STARSHIP_CAPACITY_T)
        assert row.landings_high_100t == landing_count(row.mass_high_kg, STARSHIP_CAPACITY_T)
        if row.n_clusters == 1:
            assert row.mass_low_kg == cases[("low", 0.0)].total_kg
            assert row.mass_high_kg == cases[("high", 500.0)].total_kg
        else:
            low = scales[(row.n_clusters, "low", 0.0, "per_cluster")]
            high = scales[(row.n_clusters, "high", 500.0, "per_cluster")]
            assert row.mass_low_kg == low.total_kg
            assert row.landings_low_100t == low.landings_100t
            assert row.mass_high_kg == high.total_kg
            assert row.landings_high_100t == high.landings_100t
    assert seen == {1, 10, 100}


def test_thresholds_meet_the_limit_and_the_previous_integer_does_not(study) -> None:
    sky = shared_evaluation()
    baselines = {item.name: item for item in study.baselines}
    ones = {
        (row.architecture, row.element_baseline, row.t_int_h): row
        for row in study.rows
        if row.row_kind == "grid" and row.n_clusters == 1
    }
    checked = 0
    for row in study.rows:
        if row.row_kind not in {"snr_1", "snr_5"}:
            continue
        checked += 1
        limit = 1.0 if row.row_kind == "snr_1" else 0.2
        assert row.d2n_over_d2s <= limit
        assert row.snr >= (1.0 if row.row_kind == "snr_1" else 5.0)
        assert row.n_clusters > 1
        one = ones[(row.architecture, row.element_baseline, row.t_int_h)]
        if row.architecture == INCOHERENT:
            previous = one.d2n_mk2 / math.sqrt(row.n_clusters - 1)
        elif row.architecture == VISIBILITY:
            previous = one.d2n_mk2 / (row.n_clusters - 1)
        else:
            baseline = baselines[row.element_baseline]
            previous = power_spectrum_noise_mk2(
                baseline.tsys_k,
                B_PS_HZ,
                row.t_int_s,
                baseline.a_eff_m2,
                24 * (row.n_clusters - 1),
                SPACING_M,
                sky.wavelength_m,
                sky.dc_mpc,
                sky.ddc_mpc,
                K_PER_MPC,
            )
        assert previous / D2S_MK2 > limit
    assert checked == 3 * 3 * 3 * 2
    assert _threshold(study, INCOHERENT, PLACEHOLDER, 1000.0, "snr_1").n_clusters == 16629118595
    assert _threshold(study, VISIBILITY, PLACEHOLDER, 1000.0, "snr_1").n_clusters == 128954
    assert _threshold(study, COMPACT, PLACEHOLDER, 1000.0, "snr_1").n_clusters == 128954
    assert _threshold(study, INCOHERENT, PLACEHOLDER, 1000.0, "snr_5").n_clusters == 415727964869
    assert _threshold(study, VISIBILITY, PLACEHOLDER, 1000.0, "snr_5").n_clusters == 644770
    assert _threshold(study, COMPACT, PLACEHOLDER, 1000.0, "snr_5").n_clusters == 644770


def test_ratios_decrease_with_cluster_count_and_integration_time(study) -> None:
    for architecture in ARCHITECTURES:
        for baseline in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1):
            for hours in (1000.0, 5000.0, 10000.0):
                ordered = [
                    _grid(study, architecture, baseline, hours, count) for count in (1, 10, 100, 1000)
                ]
                for left, right in zip(ordered, ordered[1:]):
                    assert right.d2n_over_d2s < left.d2n_over_d2s
            for count in (1, 10, 100, 1000):
                timed = [
                    _grid(study, architecture, baseline, hours, count)
                    for hours in (1000.0, 5000.0, 10000.0)
                ]
                for left, right in zip(timed, timed[1:]):
                    assert right.d2n_over_d2s < left.d2n_over_d2s
            for kind in ("snr_1", "snr_5"):
                counts = [
                    _threshold(study, architecture, baseline, hours, kind).n_clusters
                    for hours in (1000.0, 5000.0, 10000.0)
                ]
                assert counts[0] > counts[1] > counts[2]


def test_architectures_share_linear_ratios_and_differ_in_baselines(study) -> None:
    for baseline in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1):
        for hours in (1000.0, 5000.0, 10000.0):
            for count in (1, 10, 100, 1000):
                incoherent = _grid(study, INCOHERENT, baseline, hours, count)
                visibility = _grid(study, VISIBILITY, baseline, hours, count)
                compact = _grid(study, COMPACT, baseline, hours, count)
                assert incoherent.local_baselines == count * 496
                assert visibility.local_baselines == count * 496
                assert visibility.redundant_copies == count
                assert incoherent.redundant_copies is None
                assert compact.full_baselines == (32 * count) * (32 * count - 1) // 2
                assert compact.local_baselines is None
                assert incoherent.core_noise_count == 24
                assert compact.core_noise_count == 24 * count
                assert math.isclose(
                    visibility.d2n_over_d2s,
                    compact.d2n_over_d2s,
                    rel_tol=1.0e-12,
                    abs_tol=0.0,
                )
                if count == 1:
                    assert incoherent.d2n_mk2 == visibility.d2n_mk2 == compact.d2n_mk2
                    assert incoherent.local_baselines == compact.full_baselines == 496
                else:
                    assert incoherent.d2n_over_d2s > visibility.d2n_over_d2s
                    assert compact.full_baselines != incoherent.local_baselines
                    assert compact.correlator_mbit_s > incoherent.correlator_mbit_s
                assert incoherent.correlator_load_relative == float(count)
                assert visibility.correlator_mbit_s == incoherent.correlator_mbit_s
            for kind in ("snr_1", "snr_5"):
                visibility = _threshold(study, VISIBILITY, baseline, hours, kind)
                compact = _threshold(study, COMPACT, baseline, hours, kind)
                incoherent = _threshold(study, INCOHERENT, baseline, hours, kind)
                assert visibility.n_clusters == compact.n_clusters
                assert incoherent.n_clusters > visibility.n_clusters


def test_element_baseline_order_follows_tsys_and_area(study) -> None:
    for architecture in ARCHITECTURES:
        for hours in (1000.0, 5000.0, 10000.0):
            for count in (1, 10, 100, 1000):
                placeholder = _grid(study, architecture, PLACEHOLDER, hours, count)
                fullwave = _grid(study, architecture, FULLWAVE, hours, count)
                analytic = _grid(study, architecture, ANALYTIC_E1, hours, count)
                assert placeholder.d2n_over_d2s < fullwave.d2n_over_d2s < analytic.d2n_over_d2s
    text = render_markdown(study)
    assert "T_sys^2 / A_eff^1.5" in text or "T_sys^2/A_eff^1.5" in text
    assert "11.0397" in text
    assert "33.2323" in text
    assert "64.7924" in text


def test_checks_are_printed_and_pass(study) -> None:
    assert [item.name for item in study.checks] == [
        "p32_identity",
        "mass_landing_identity",
        "monotone_nc",
        "monotone_tint",
        "threshold_inequality",
        "architecture_distinction",
        "baseline_ordering",
    ]
    document = render_markdown(study)
    for item in study.checks:
        assert item.passed
        assert f"| {item.name} | pass |" in document


def test_cli_regeneration_is_byte_identical(tmp_path: Path, study) -> None:
    assert render_csv(study).encode("utf-8") == RESULTS_CSV.read_bytes()
    assert render_markdown(study).encode("utf-8") == RESULTS_MD.read_bytes()
    assert b"\r" not in RESULTS_CSV.read_bytes()
    assert b"\r" not in RESULTS_MD.read_bytes()
    first = tmp_path / "first"
    completed = subprocess.run(
        [sys.executable, "-m", "sim.intercluster_scaling", "--output-dir", str(first)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert completed.stderr == ""
    csv_path = first / CSV_NAME
    md_path = first / MD_NAME
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()
    second = tmp_path / "second"
    again = subprocess.run(
        [sys.executable, "-m", "sim.intercluster_scaling", "--output-dir", str(second)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert again.returncode == 0
    assert (second / CSV_NAME).read_bytes() == csv_path.read_bytes()
    assert (second / MD_NAME).read_bytes() == md_path.read_bytes()
    table = list(csv.DictReader(RESULTS_CSV.read_text(encoding="utf-8").splitlines()))
    assert len(table) == len(study.rows)
    assert table[0]["architecture"] == INCOHERENT
    assert float(table[0]["d2n_over_d2s"]) == study.rows[0].d2n_over_d2s


def test_cli_rejects_a_bad_output_dir(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--output-dir", ""]) == 1
    assert main(["--output-dir", "   "]) == 1
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    assert main(["--output-dir", str(blocked)]) == 1
    rejected = subprocess.run(
        [sys.executable, "-m", "sim.intercluster_scaling", "--output-dir", str(blocked)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1
    assert rejected.stdout == ""


def test_funding_report_embeds_the_result_tables_and_states_scope(study) -> None:
    report = DOC_PATH.read_text(encoding="utf-8")
    assert report.encode("utf-8") == render_funding_report(study).encode("utf-8")
    assert b"\r" not in report.encode("utf-8")
    blocks: list[str] = []
    current: list[str] = []
    for line in RESULTS_MD.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            current.append(line)
        elif current:
            blocks.append("\n".join(current))
            current = []
    if current:
        blocks.append("\n".join(current))
    assert len(blocks) >= 8
    for block in blocks:
        assert block in report
    assert "does not change any adopted decision" in report
    assert "DEC-005" in report
    assert "DEC-008" in report
    assert "DEC-010" in report
    assert "Issue #4" in report
    assert "Issue #10" in report
    assert "Package 3" in report
    assert "Issue #13" in report
    assert "sim/pathfinder_ref.py" in report
    assert "sim/delivery_relay.py" in report
    assert "sim/dipole_em_fullwave.py" in report
    assert "sim/dipole_regolith.py" in report
    assert "docs/sources.md" in report
    assert "Foreground wedge" in report
    assert "horizon-limit" in report
    assert "mutual coupling" in report
    assert "backhaul" in report
    assert "16629118595" in report
    assert "128954" in report
    readme = README.read_text(encoding="utf-8")
    assert "docs/intercluster-scaling-v1.md" in readme
    assert "python3 -m sim.intercluster_scaling" in readme


def test_write_results_matches_the_study_render(tmp_path: Path, study) -> None:
    csv_path, md_path = write_results(tmp_path, study)
    assert csv_path.read_bytes() == render_csv(study).encode("utf-8")
    assert md_path.read_bytes() == render_markdown(study).encode("utf-8")
