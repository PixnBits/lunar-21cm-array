"""Foreground-wedge identities, leakage budgets, and regeneration."""

from __future__ import annotations

import ast
import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.beamformer_cal import N_REALIZATIONS, clock_frequencies_hz
from sim.foreground_wedge import (
    ANALYTIC_E1,
    BUDGET_B1,
    BUDGET_H1,
    COMPACT,
    CSV_NAME,
    DOC_NAME,
    FULLWAVE,
    INCOHERENT,
    K_GRID,
    LINE_HORIZON,
    LINE_MODERATE,
    LINE_NONE,
    LINE_PESSIMISTIC,
    LINE_PRIMARY,
    MD_NAME,
    PLACEHOLDER,
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    VISIBILITY,
    WEDGE_LINES,
    buffer_mpc_inv,
    evaluate_study,
    full_shell_retention,
    main,
    render_csv,
    render_document,
    render_markdown,
    slope_from_delay,
    wedge_slope,
    zero_buffer_retention,
    _redshift,
)
from sim.intercluster_scaling import evaluate_study as evaluate_intercluster
from sim.pathfinder_ref import (
    H0_KM_S_MPC,
    K_PER_MPC,
    comoving_distance_mpc,
    evaluate_reference,
    observed_frequency_hz,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / DOC_NAME
README = REPO_ROOT / "README.md"
SOURCE = REPO_ROOT / "sim" / "foreground_wedge.py"
PLACEMENT_MD = REPO_ROOT / "results" / "placement_tolerance_v1.md"
PLACEMENT_DOC = REPO_ROOT / "docs" / "placement-tolerance-v1.md"


@pytest.fixture(scope="module")
def study():
    result = evaluate_study()
    assert result.sane
    return result


def _unescaped_pipes(line: str) -> int:
    count = 0
    escaped = False
    for character in line:
        if escaped:
            escaped = False
            continue
        if character == "\\":
            escaped = True
            continue
        if character == "|":
            count += 1
    return count


def test_slope_matches_published_delay_mapping() -> None:
    for frequency in clock_frequencies_hz():
        redshift = _redshift(frequency)
        distance = comoving_distance_mpc(redshift)
        for sine, baseline in ((1.0, 100.0), (0.45, 250.0)):
            direct = wedge_slope(distance, redshift, sine)
            via_delay = slope_from_delay(distance, redshift, frequency, baseline, sine)
            assert via_delay == pytest.approx(direct, rel=1.0e-12)


def test_zero_buffer_retention_formula() -> None:
    for slope in (0.0, 0.25, 1.0, 5.003747, 11.098449, 28.61512):
        assert full_shell_retention(slope, K_PER_MPC, 0.0) == pytest.approx(zero_buffer_retention(slope))
    assert full_shell_retention(11.0, 0.05, 0.06766) == 0.0


def test_retention_is_nonincreasing_in_buffer() -> None:
    buffers = (0.0, 0.01, 0.02, 0.05, buffer_mpc_inv(), 0.09, 0.12)
    for slope in (2.17, 7.68, 11.1, 28.6):
        fractions = [full_shell_retention(slope, K_PER_MPC, buffer) for buffer in buffers]
        assert all(left >= right - 1.0e-15 for left, right in zip(fractions, fractions[1:]))


def test_nowedge_matches_intercluster_and_pathfinder(study) -> None:
    _sky, reference_rows = evaluate_reference()
    p32 = next(item for item in reference_rows if item.config.name == "P32")
    assert study.d2n_ref_mk2 == p32.d2n_mk2
    assert study.p32_ratio == p32.d2n_over_d2s
    intercluster = evaluate_intercluster()
    assert intercluster.sane
    compared = 0
    for row in intercluster.rows:
        if row.row_kind not in {"snr_1", "snr_5"}:
            continue
        matches = [
            item
            for item in study.thresholds
            if item.element_baseline == row.element_baseline
            and item.t_int_h == row.t_int_h
            and item.snr_name == row.row_kind
            and item.architecture == row.architecture
            and item.line == LINE_NONE
        ]
        assert len(matches) == 1
        ours = matches[0]
        assert ours.n_clusters == row.n_clusters
        assert ours.landings_low == row.landings_low_100t
        assert ours.landings_high == row.landings_high_100t
        assert ours.d2n_over_d2s == pytest.approx(row.d2n_over_d2s, rel=1.0e-12)
        compared += 1
    assert compared == 3 * 3 * 2 * 3
    locked = {
        (PLACEHOLDER, "snr_1"): 12896,
        (PLACEHOLDER, "snr_5"): 64477,
        (FULLWAVE, "snr_1"): 69888,
        (ANALYTIC_E1, "snr_1"): 182674,
    }
    for (baseline, snr_name), expected in locked.items():
        row = next(
            item
            for item in study.thresholds
            if item.element_baseline == baseline
            and item.t_int_h == 10000.0
            and item.snr_name == snr_name
            and item.architecture == VISIBILITY
            and item.line == LINE_NONE
        )
        assert row.n_clusters == expected


def test_residual_diagnostics(study) -> None:
    by_sky = {row.sky: row for row in study.diagnostics}
    assert set(by_sky) == {"one", "four", "many"}
    one = by_sky["one"]
    four = by_sky["four"]
    many = by_sky["many"]
    assert one.n_sources == 1
    assert four.n_sources == 4
    assert many.n_sources > four.n_sources
    assert one.max_separation == 0.0
    assert (one.true_gain_span, four.true_gain_span, many.true_gain_span) == (0.0, 0.0, 0.0)
    assert one.unwrap_max_abs < 1.0e-8
    assert four.unwrap_max_abs < 1.0e-8
    assert many.unwrap_max_abs < 1.0e-8
    assert one.highbin_fraction < 1.0e-4
    assert four.highbin_fraction > 100.0 * one.highbin_fraction
    assert 0.5 <= four.sigma_square_index <= 2.0
    assert 0.5 <= four.ratio_n41 / four.ratio_n21 <= 2.0
    assert one.ratio_horizon_shell < four.ratio_horizon_shell < many.ratio_horizon_shell

    def rank(budget) -> float:
        if budget.status == "below":
            return 0.0
        if budget.status == "above":
            return math.inf
        assert budget.sigma_m is not None
        return budget.sigma_m

    for frequency in clock_frequencies_hz():
        one_budget = next(
            item
            for item in study.control_budgets
            if item.frequency_hz == frequency and item.budget == "one_chromatic_horizon_snr1"
        )
        many_budget = next(
            item
            for item in study.control_budgets
            if item.frequency_hz == frequency and item.budget == "many_chromatic_horizon_snr1"
        )
        four_budget = next(
            item
            for item in study.budgets
            if item.frequency_hz == frequency and item.budget == BUDGET_H1
        )
        assert rank(one_budget) >= rank(four_budget) >= rank(many_budget)
    text = render_markdown(study)
    assert "l = 0.3" in text
    assert "l^2 + m^2 <= 0.36" in text
    assert "arXiv:1603.00607" in text
    assert "arXiv:1610.02689" in text
    names = {item.name for item in study.checks}
    assert {"diagnostic_smooth_control", "diagnostic_sigma_square", "diagnostic_convergence", "diagnostic_control_order"} <= names
    assert all(item.passed for item in study.checks if item.name.startswith("diagnostic_"))


def test_chromatic_ratio_is_nondecreasing(study) -> None:
    by_frequency: dict[float, list] = {}
    for row in study.chromatic:
        by_frequency.setdefault(row.frequency_hz, []).append(row)
    assert set(by_frequency) == set(clock_frequencies_hz())
    for series in by_frequency.values():
        series.sort(key=lambda item: item.sigma_m)
        assert len(series) >= 2
        assert series[0].n_real == N_REALIZATIONS
        horizon = [item.ratio_horizon_shell for item in series]
        buffered = [item.ratio_buffer_shell for item in series]
        assert all(right >= left for left, right in zip(horizon, horizon[1:]))
        assert all(right >= left for left, right in zip(buffered, buffered[1:]))
        assert horizon[0] < horizon[-1]


def test_visibility_horizon_keeps_core_modes(study) -> None:
    nominal = observed_frequency_hz(51.0)
    for line in (LINE_PRIMARY, LINE_HORIZON):
        row = next(
            item
            for item in study.retention
            if math.isclose(item.frequency_hz, nominal, abs_tol=1.0)
            and item.line == line
            and math.isclose(item.k_mpc, K_PER_MPC)
        )
        assert row.f_core == pytest.approx(1.0)
    moderate = next(
        item
        for item in study.retention
        if math.isclose(item.frequency_hz, nominal, abs_tol=1.0)
        and item.line == LINE_MODERATE
        and math.isclose(item.k_mpc, K_PER_MPC)
    )
    pessimistic = next(
        item
        for item in study.retention
        if math.isclose(item.frequency_hz, nominal, abs_tol=1.0)
        and item.line == LINE_PESSIMISTIC
        and math.isclose(item.k_mpc, K_PER_MPC)
    )
    assert moderate.f_core == pessimistic.f_core
    assert moderate.f_core < 1.0
    assert {item.line for item in study.retention} == set(WEDGE_LINES)
    assert set(item.k_mpc for item in study.retention) == set(K_GRID)


def test_buffer_uses_hubble_h() -> None:
    assert buffer_mpc_inv() == pytest.approx(0.1 * H0_KM_S_MPC / 100.0)


def test_cli_regeneration_is_byte_identical(study, tmp_path: Path) -> None:
    assert render_csv(study).encode("utf-8") == RESULTS_CSV.read_bytes()
    assert render_markdown(study).encode("utf-8") == RESULTS_MD.read_bytes()
    assert b"\r" not in RESULTS_CSV.read_bytes()
    completed = subprocess.run(
        [sys.executable, "-m", "sim.foreground_wedge", "--output-dir", str(tmp_path)],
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
    failed = [row for row in table if row["record"] == "check" and row["quantity"] == "status" and row["value"] != "pass"]
    assert failed == []
    horizon = [
        row
        for row in table
        if row["record"] == "budget" and row["item"] == BUDGET_H1 and row["quantity"] == "sigma_m"
    ]
    buffered = [
        row
        for row in table
        if row["record"] == "budget" and row["item"] == BUDGET_B1 and row["quantity"] == "sigma_m"
    ]
    assert len(horizon) == 4
    assert len(buffered) == 4


def test_placement_header_cell_count() -> None:
    for path in (PLACEMENT_MD, PLACEMENT_DOC):
        lines = path.read_text(encoding="utf-8").splitlines()
        indexes = [index for index, line in enumerate(lines) if r"Mean \|m\|^2" in line]
        assert len(indexes) == 1
        header = lines[indexes[0]]
        data = lines[indexes[0] + 2]
        assert data.startswith("| 5.000000 |")
        assert _unescaped_pipes(header) == _unescaped_pipes(data)
        assert "Mean |m|^2" not in header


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
        "closes no issue",
        "not found in the sources reviewed",
        "arXiv:1005.4071",
        "arXiv:1202.3830",
        "arXiv:1204.4749",
        "arXiv:1310.7031",
        "arXiv:1603.00607",
        "arXiv:1610.02689",
        "arXiv:1809.09728",
        "arXiv:2404.03840",
        "arXiv:2504.03418",
        "ApJ, 776, 6",
        "python3 -m sim.foreground_wedge",
        "H0",
    ):
        assert needle in report
    readme = README.read_text(encoding="utf-8")
    assert readme.count("(docs/foreground-wedge-v1.md)") == 1
    assert readme.count("`python3 -m sim.foreground_wedge`") == 1


def test_empty_output_dir_is_rejected() -> None:
    assert main(["--output-dir", " "]) == 1


def test_incoherent_is_not_rescaled(study) -> None:
    incoherent = [
        row
        for row in study.thresholds
        if row.architecture == INCOHERENT
    ]
    assert incoherent
    assert {row.line for row in incoherent} == {LINE_NONE}
    assert COMPACT in {row.architecture for row in study.thresholds}
