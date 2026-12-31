"""Placement-tolerance identities, budgets, and regeneration."""

from __future__ import annotations

import ast
import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.beamformer_cal import (
    N_REALIZATIONS,
    POSITION_FREQUENCIES_HZ,
    POSITION_SIGMA_M,
    _mean_recovery,
    build_core_system,
)
from sim.pathfinder_ref import format_fixed
from sim.placement_tolerance import (
    BUDGET_L1,
    BUDGET_L5,
    BUDGET_SNR,
    CSV_NAME,
    DOC_NAME,
    MD_NAME,
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    evaluate_study,
    main,
    render_csv,
    render_document,
    render_markdown,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / DOC_NAME
README = REPO_ROOT / "README.md"
SOURCE = REPO_ROOT / "sim" / "placement_tolerance.py"

PHASE_ANCHORS = {
    (50.0e6, 0.05): "0.702684",
    (50.0e6, 0.20): "2.009451",
    (50.0e6, 1.0): "8.552867",
}


@pytest.fixture(scope="module")
def study():
    result = evaluate_study()
    assert result.sane
    return result


def _unknown(study, frequency_hz: float, sigma_m: float):
    matches = [
        row
        for row in study.unknown
        if row.frequency_hz == frequency_hz and math.isclose(row.sigma_m, sigma_m, abs_tol=1.0e-12)
    ]
    assert len(matches) == 1
    return matches[0]


def _budget(study, frequency_hz: float, budget: str):
    matches = [
        row for row in study.budgets if row.frequency_hz == frequency_hz and row.budget == budget
    ]
    assert len(matches) == 1
    return matches[0]


def test_two_evaluations_are_identical(study) -> None:
    again = evaluate_study()
    assert again.sane
    assert render_csv(again) == render_csv(study)
    assert render_markdown(again) == render_markdown(study)
    assert b"\r" not in render_csv(study).encode("utf-8")
    assert b"\r" not in render_markdown(study).encode("utf-8")


def test_cli_regeneration_is_byte_identical(study, tmp_path: Path) -> None:
    assert render_csv(study).encode("utf-8") == RESULTS_CSV.read_bytes()
    assert render_markdown(study).encode("utf-8") == RESULTS_MD.read_bytes()
    completed = subprocess.run(
        [sys.executable, "-m", "sim.placement_tolerance", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert completed.stderr == ""
    csv_path = tmp_path / CSV_NAME
    md_path = tmp_path / MD_NAME
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()
    table = list(csv.DictReader(RESULTS_CSV.read_text(encoding="utf-8").splitlines()))
    assert table
    assert set(table[0]) == {
        "record",
        "item",
        "case",
        "quantity",
        "value",
        "unit",
        "result_class",
    }
    allowed = {RESULT_CALCULATED, RESULT_PLANNING, RESULT_PUBLISHED}
    assert {row["result_class"] for row in table} <= allowed
    failed = [row for row in table if row["record"] == "check" and row["value"] != "pass"]
    assert failed == []


def test_cli_rejects_a_bad_output_dir(tmp_path: Path) -> None:
    assert main(["--output-dir", ""]) == 1
    assert main(["--output-dir", "   "]) == 1
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("x", encoding="utf-8")
    assert main(["--output-dir", str(blocked)]) == 1
    rejected = subprocess.run(
        [sys.executable, "-m", "sim.placement_tolerance", "--output-dir", str(blocked)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1
    assert rejected.stdout == ""


def test_section7_identity(study) -> None:
    system = build_core_system()
    for frequency in POSITION_FREQUENCIES_HZ:
        for sigma in POSITION_SIGMA_M:
            reference = _mean_recovery(system, frequency, None, sigma, N_REALIZATIONS)
            row = _unknown(study, frequency, sigma)
            assert row.rms_phase_deg == reference.rms_phase_deg
            assert row.rms_amp_db == reference.rms_amp_db
            assert row.nonredundancy_deg == reference.nonredundancy_deg
    for (frequency, sigma), text in PHASE_ANCHORS.items():
        assert format_fixed(_unknown(study, frequency, sigma).rms_phase_deg, 6) == text
    assert format_fixed(study.clock_residual_50_deg, 4) == "5.4000"


def test_phase_monotonicity(study) -> None:
    for frequency in study.frequencies_hz:
        series = sorted(
            (row for row in study.unknown if row.frequency_hz == frequency),
            key=lambda row: row.sigma_m,
        )
        phases = [row.rms_phase_deg for row in series]
        assert phases == sorted(phases)
        assert series[0].sigma_m == 0.0
        assert series[0].groups_split == 0
        assert series[0].n_true_keys == 38
    for sigma in (0.005, 0.05, 0.20, 1.0):
        phases = [_unknown(study, frequency, sigma).rms_phase_deg for frequency in study.frequencies_hz]
        assert phases == sorted(phases)
        assert phases[0] < phases[-1]


def test_known_correction_is_numerical(study) -> None:
    assert study.known
    for row in study.known:
        unknown = _unknown(study, row.frequency_hz, row.sigma_m)
        assert unknown.rms_phase_deg > 0.0
        assert row.rms_phase_deg / unknown.rms_phase_deg < 1.0e-6
        assert row.y_near_zero == 0


def test_mixed_residual_follows_the_unknown_piece(study) -> None:
    zeros = [row for row in study.mixed if row.sky == "multi" and row.sigma_u_m == 0.0]
    assert zeros
    assert all(row.rms_phase_deg < 1.0e-8 for row in zeros)
    grouped: dict[tuple[float, float], list[float]] = {}
    for row in study.mixed:
        if row.sky == "single" and row.sigma_u_m > 0.0:
            grouped.setdefault((row.frequency_hz, row.sigma_u_m), []).append(row.rms_phase_deg)
    assert grouped
    for phases in grouped.values():
        assert max(phases) - min(phases) < 1.0e-6


def test_allowable_sigma_meets_each_budget(study) -> None:
    sensitivity = []
    leakage = []
    for frequency in study.frequencies_hz:
        sens = _budget(study, frequency, BUDGET_SNR)
        leak1 = _budget(study, frequency, BUDGET_L1)
        leak5 = _budget(study, frequency, BUDGET_L5)
        for row in (sens, leak1, leak5):
            assert row.status == "inside"
            assert row.sigma_m is not None
            assert row.lo_metric is not None and row.hi_metric is not None
            assert row.lo_sigma_m is not None and row.hi_sigma_m is not None
            assert row.lo_metric <= row.target <= row.hi_metric
            assert min(row.lo_sigma_m, row.hi_sigma_m) <= row.sigma_m <= max(row.lo_sigma_m, row.hi_sigma_m)
            assert row.sigma_over_lambda is not None and row.sigma_over_lambda > 0.0
        assert leak5.sigma_m < leak1.sigma_m < sens.sigma_m
        sensitivity.append(sens.sigma_m)
        leakage.append(leak1.sigma_m)
    assert sensitivity == sorted(sensitivity, reverse=True)
    assert sensitivity[0] > sensitivity[-1]
    assert leakage == sorted(leakage)
    assert leakage[0] < leakage[-1]
    low = _unknown(study, study.frequencies_hz[0], 1.0)
    high = _unknown(study, study.frequencies_hz[-1], 1.0)
    assert -1.0e-3 < low.snr_loss < 0.0
    assert 0.0 < high.snr_loss < 0.10


def test_summary_classes(study) -> None:
    classes = {row.mode: row.classification for row in study.summary}
    assert classes == {
        "unknown core horizontal offset": "survey-and-model",
        "known core horizontal offset": "survey-and-model",
        "height and planarity": "survey-and-model",
        "dipole orientation": "tolerate / must correct",
        "halo radial": "survey-and-model",
        "halo azimuthal": "survey-and-model",
    }
    by_alpha = {row.alpha_deg: row.classification for row in study.orientation}
    assert by_alpha[0.5] == "tolerate"
    assert by_alpha[2.0] == "tolerate"
    assert by_alpha[5.0] == "must correct"
    assert by_alpha[10.0] == "must correct"


def test_module_imports_only_stdlib_and_sim() -> None:
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    banned = {"subprocess", "random", "urllib", "socket", "requests", "numpy"}
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".", 1)[0])
    assert roots <= (set(sys.stdlib_module_names) | {"sim"})
    assert roots.isdisjoint(banned)


def test_document_and_readme(study) -> None:
    report = DOC_PATH.read_text(encoding="utf-8")
    assert report.encode("utf-8") == render_document(study).encode("utf-8")
    assert "\r" not in report
    for needle in (
        "changes no decision",
        "Issue #11 and issue #13 remain open",
        "not found in the sources reviewed",
        "first-order",
        "arXiv:1001.5268",
        "arXiv:2003.08399",
        "arXiv:1809.09728",
        "arXiv:2404.03840",
        "arXiv:2504.03418",
        "arXiv:2305.08593",
        "python3 -m sim.placement_tolerance",
        "0.702684",
    ):
        assert needle in report
    readme = README.read_text(encoding="utf-8")
    assert readme.count("(docs/placement-tolerance-v1.md)") == 1
    assert readme.count("`python3 -m sim.placement_tolerance`") == 1
    assert "leaves issues #11 and #13 open" in readme
