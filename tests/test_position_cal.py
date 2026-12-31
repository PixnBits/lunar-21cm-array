"""Checks for joint position solving and spectrally smooth gains."""

from __future__ import annotations

import ast
import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.beamformer_cal import RESULT_CALCULATED, RESULT_PLANNING, RESULT_PUBLISHED, clock_frequencies_hz
from sim.cal_smoothing import METHOD_NONE, SHELL_HALVES, SKY_EPSILONS, WINDOW_BH, WINDOW_MIXED, _allowance_key
from sim.foreground_wedge import BUDGET_B1, BUDGET_B5, BUDGET_H1, BUDGET_H5, SIGMA_GRID, _mhz, _num
from sim.position_cal import (
    ALL_SIGMAS,
    CSV_NAME,
    DOC_NAME,
    MC_SIGMAS,
    MD_NAME,
    MODES,
    _budget_from_ratios,
    degeneracy_probe,
    main,
    recovery_probe,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "sim" / "position_cal.py"
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / DOC_NAME
WEDGE_CSV = REPO_ROOT / "results" / "foreground_wedge_v1.csv"
SMOOTH_CSV = REPO_ROOT / "results" / "cal_smoothing_v1.csv"
IDENTITY_BUDGETS = (BUDGET_H1, BUDGET_H5, BUDGET_B1, BUDGET_B5)
RUN_TIMEOUT_S = 400


def _rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(text.splitlines()))


def _index(rows: list[dict[str, str]]) -> dict[tuple[str, str, str, str], str]:
    return {(row["record"], row["item"], row["case"], row["quantity"]): row["value"] for row in rows}


def _fields(case: str) -> dict[str, str]:
    return dict(piece.split("=", 1) for piece in case.split(";"))


def _run(out: Path) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        [sys.executable, "-m", "sim.position_cal", "--output-dir", str(out), "--write-doc"],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=RUN_TIMEOUT_S,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"CLI failed with code {completed.returncode}\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return completed


@pytest.fixture(scope="module")
def regenerated(tmp_path_factory):
    """Two CLI evaluations. The bytes must match each other and the committed files."""

    out_a = tmp_path_factory.mktemp("position_cal_a")
    out_b = tmp_path_factory.mktemp("position_cal_b")
    snapshot = DOC_PATH.read_bytes()
    first = _run(out_a)
    doc_first = DOC_PATH.read_bytes()
    second = _run(out_b)
    doc_second = DOC_PATH.read_bytes()
    return {
        "first": first,
        "second": second,
        "out_a": out_a,
        "out_b": out_b,
        "doc_before": snapshot,
        "doc_first": doc_first,
        "doc_second": doc_second,
    }


def test_probes_match_the_nullspace_and_a_second_call() -> None:
    """Independent recomputes, not two renders of one object."""

    perfect = recovery_probe(1.0e-4, 0.0, 50.0e6, 0)
    repeat = recovery_probe(1.0e-4, 0.0, 50.0e6, 0)
    assert perfect == repeat
    assert perfect < 1.0e-8
    biased = recovery_probe(1.0e-4, 1.0e-2, 17.0e6, 0)
    assert biased > perfect
    assert biased > 1.0e-3
    deg = degeneracy_probe(50.0e6)
    assert deg["sky_nullity"] == 3
    assert deg["red_nullity"] == 9
    assert deg["joint_rank"] == 163
    assert deg["gain_rank"] == 94
    assert deg["translation"] < 1.0e-9
    assert deg["rotation_abs"] > 1.0e-6
    assert deg["rotation_red"] < 1.0e-8
    assert deg["cholesky_pos_diff"] < 1.0e-8


def test_cli_regeneration_is_byte_identical(regenerated) -> None:
    first = regenerated["first"]
    second = regenerated["second"]
    out_a = regenerated["out_a"]
    out_b = regenerated["out_b"]
    assert first.stderr == ""
    assert second.stderr == ""
    csv_a = out_a / CSV_NAME
    md_a = out_a / MD_NAME
    csv_b = out_b / CSV_NAME
    md_b = out_b / MD_NAME
    assert first.stdout == f"{csv_a}\n{md_a}\n"
    assert second.stdout == f"{csv_b}\n{md_b}\n"
    assert csv_a.read_bytes() == csv_b.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_a.read_bytes() == md_b.read_bytes() == RESULTS_MD.read_bytes()
    assert regenerated["doc_first"] == regenerated["doc_second"] == regenerated["doc_before"]
    assert DOC_PATH.read_bytes() == regenerated["doc_before"]
    assert b"\r" not in RESULTS_CSV.read_bytes()
    table = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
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
    assert "measured" not in {row["result_class"] for row in table}
    failed = [
        row
        for row in table
        if row["record"] == "check" and row["quantity"] == "status" and row["value"] != "pass"
    ]
    assert failed == []
    names = {row["item"] for row in table if row["record"] == "check" and row["quantity"] == "status"}
    for name in (
        "nullspace_sky",
        "nullspace_redundant",
        "joint_rank",
        "gain_rank",
        "translation",
        "rotation",
        "cholesky_gauge",
        "joint_beats_initial",
        "crlb_scales",
        "identity_pin",
        "joint_crlb_tighter",
        "joint_crlb_scales",
        "joint_crlb_flags",
    ):
        assert name in names
    assert any(row["record"] == "recovery" and "grid=pr24" in row["case"] for row in table)
    assert any(row["record"] == "recovery" and "grid=deploy" in row["case"] for row in table)


def test_unsmoothed_matches_prior_studies(regenerated) -> None:
    del regenerated
    ours = _index(_rows(RESULTS_CSV.read_text(encoding="utf-8")))
    wedge = _index(_rows(WEDGE_CSV.read_text(encoding="utf-8")))
    smooth = _index(_rows(SMOOTH_CSV.read_text(encoding="utf-8")))
    compared = 0
    for key, value in wedge.items():
        record, item, _case, _quantity = key
        if record == "chromatic":
            assert ours[key] == value
            compared += 1
        elif record == "budget" and item in IDENTITY_BUDGETS:
            assert ours[key] == value
            compared += 1
    assert compared > 200
    headline = 0
    for key, value in smooth.items():
        record, item, _case, _quantity = key
        if record in {"headline", "grid_budget"} and item == METHOD_NONE:
            assert ours[key] == value, key
            headline += 1
    assert headline > 0
    assert ours[("chromatic", "horizon_shell", "f=5.000000;sigma=1.000e-10", "ratio")] == "4.709e-5"
    assert ours[("budget", BUDGET_H1, "f=5.000000;budget=chromatic_horizon_snr1", "sigma_m")] == "1.496e-8"
    assert ours[("budget", BUDGET_H1, "f=17.000000;budget=chromatic_horizon_snr1", "sigma_m")] == "3.795e-7"
    assert ours[("budget", BUDGET_H1, "f=27.315495;budget=chromatic_horizon_snr1", "sigma_m")] == "1.587e-6"
    assert ours[("budget", BUDGET_H1, "f=50.000000;budget=chromatic_horizon_snr1", "sigma_m")] == "6.599e-7"


def test_headline_is_the_six_point_minimum(regenerated) -> None:
    del regenerated
    table = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    cells: dict[tuple[str, str, str], list[tuple[str, str]]] = {}
    headlines: dict[tuple[str, str, str], tuple[str, str]] = {}
    for row in table:
        if row["item"] != METHOD_NONE:
            continue
        fields = _fields(row["case"])
        if row["record"] == "grid_budget" and row["quantity"] in {"status", "sigma_m"}:
            key = (fields["f"], fields["budget"], f"{fields['half']}|{fields['window']}")
            cells.setdefault(key, ["", ""])
            slot = 0 if row["quantity"] == "status" else 1
            cells[key][slot] = row["value"]
        elif row["record"] == "headline" and row["quantity"] in {"status", "sigma_m"}:
            key = (fields["f"], fields["budget"], "")
            headlines.setdefault(key, ["", ""])
            slot = 0 if row["quantity"] == "status" else 1
            headlines[key][slot] = row["value"]
    assert headlines
    for (mhz, budget, _unused), (status, sigma) in headlines.items():
        group = []
        for half in SHELL_HALVES:
            for window in (WINDOW_BH, WINDOW_MIXED):
                cell_status, cell_sigma = cells[(mhz, budget, f"{_num(half)}|{window}")]
                group.append((cell_status, cell_sigma))
        winner = min(
            range(len(group)),
            key=lambda index: (_allowance_key(_view(group[index][0], group[index][1])), index),
        )
        assert (status, sigma) == group[winner]


def _view(status: str, sigma_text: str):
    from sim.cal_smoothing import BudgetView

    sigma = None if sigma_text == status else float(sigma_text)
    return BudgetView(
        sky="four",
        frequency_hz=0.0,
        method=METHOD_NONE,
        budget="",
        target=1.0,
        status=status,
        sigma_m=sigma,
        sigma_over_lambda=None,
        lo_sigma_m=None,
        hi_sigma_m=None,
        monotonic=True,
        note="",
    )


def test_joint_residual_scales_with_epsilon_and_time(regenerated) -> None:
    del regenerated
    idx = _index(_rows(RESULTS_CSV.read_text(encoding="utf-8")))
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for sigma in ALL_SIGMAS:
            joint = float(
                idx[("recovery", "joint", _case(frequency, sigma, 0.0, "joint"), "position_rms_m")]
            )
            initial = float(
                idx[("recovery", METHOD_NONE, _case(frequency, sigma, 0.0, METHOD_NONE), "position_rms_m")]
            )
            assert joint < initial
        biased = float(
            idx[("recovery", "joint", _case(frequency, 0.05, 1.0e-2, "joint"), "position_rms_m")]
        )
        clean = float(
            idx[("recovery", "joint", _case(frequency, 0.05, 0.0, "joint"), "position_rms_m")]
        )
        assert biased > clean
        base = float(idx[("thermal", "crlb", f"f={mhz};sigma={_num(0.05)};hours={_num(1.0)}", "position_rms_m")])
        previous = None
        for hours in (1.0, 10.0, 100.0, 1000.0, 10000.0):
            got = float(idx[("thermal", "crlb", f"f={mhz};sigma={_num(0.05)};hours={_num(hours)}", "position_rms_m")])
            expect = base / math.sqrt(hours)
            assert abs(got - expect) <= 2.0e-3 * expect
            mc = float(idx[("thermal", "mc", f"f={mhz};sigma={_num(0.05)};hours={_num(hours)}", "position_rms_m")])
            if previous is not None:
                assert mc < previous
            previous = mc
        mc_short = float(idx[("thermal", "mc", f"f={mhz};sigma={_num(1.0e-6)};hours={_num(1.0)}", "position_rms_m")])
        mc_long = float(idx[("thermal", "mc", f"f={mhz};sigma={_num(1.0e-6)};hours={_num(10000.0)}", "position_rms_m")])
        assert mc_short / mc_long > 20.0
    assert set(MC_SIGMAS) == {1.0e-6, 0.05}
    assert METHOD_NONE in MODES


def _case(frequency: float, sigma: float, epsilon: float, mode: str) -> str:
    from sim.position_cal import _grid_name

    return (
        f"grid={_grid_name(sigma)};f={_mhz(frequency)};sigma={_num(sigma)};"
        f"eps={_num(epsilon)};mode={mode}"
    )


def test_diffuse_allowance_keeps_deployment_sigmas(regenerated) -> None:
    del regenerated
    table = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    series: dict[tuple, dict[tuple, list]] = {}
    stored: dict[tuple, tuple[str, str]] = {}
    for row in table:
        if row["record"] == "leak" and row["quantity"] in {"horizon_shell", "buffer_shell"}:
            fields = _fields(row["case"])
            key = (fields["f"], fields["mode"], fields["eps"], fields["half"], fields["window"])
            bucket = series.setdefault(key, {})
            pair = bucket.setdefault(fields["sigma"], [0.0, 0.0])
            slot = 0 if row["quantity"] == "horizon_shell" else 1
            pair[slot] = float(row["value"])
        elif row["record"] == "allowance" and row["quantity"] in {"status", "sigma_m"}:
            fields = _fields(row["case"])
            key = (fields["f"], fields["mode"], fields["eps"], fields["budget"])
            pair = stored.setdefault(key, ["", ""])
            slot = 0 if row["quantity"] == "status" else 1
            pair[slot] = row["value"]
    assert stored
    specs = (
        (BUDGET_H1, 1.0, True),
        (BUDGET_H5, 0.2, True),
        (BUDGET_B1, 1.0, False),
        (BUDGET_B5, 0.2, False),
    )
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for mode in MODES:
            for epsilon in SKY_EPSILONS:
                group = []
                for name, target, horizon in specs:
                    cell_group = []
                    for half in SHELL_HALVES:
                        for window in (WINDOW_BH, WINDOW_MIXED):
                            samples = series[(mhz, mode, _num(epsilon), _num(half), window)]
                            points = [
                                (float(sigma), pair[0] if horizon else pair[1])
                                for sigma, pair in samples.items()
                            ]
                            assert len(points) == len(ALL_SIGMAS)
                            assert any(sigma > 1.0e-5 for sigma, _ratio in points)
                            view = _budget_from_ratios(frequency, mode, name, target, points)
                            text = view.status if view.sigma_m is None else _num(view.sigma_m)
                            cell_group.append((view, text))
                    winner = min(range(len(cell_group)), key=lambda index: (_allowance_key(cell_group[index][0]), index))
                    group.append((name, cell_group[winner]))
                for name, (view, text) in group:
                    status, sigma = stored[(mhz, mode, _num(epsilon), name)]
                    assert status == view.status
                    assert sigma == text


def test_joint_multiband_crlb_is_tighter_and_scales(regenerated) -> None:
    """The shared-position bound is a CRLB, compared at printed precision."""

    del regenerated
    idx = _index(_rows(RESULTS_CSV.read_text(encoding="utf-8")))
    allowances = {}
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        allowances[mhz] = idx[("verdict", "joint", f"f={mhz}", "pr25_poly1_h1_m")]
    hours = ("1000.000000", "10000.000000")
    joints = []
    for hour in hours:
        joint_text = idx[("joint_crlb", "shared", f"hours={hour}", "position_rms_m")]
        joint = float(joint_text)
        joints.append(joint)
        per_values = []
        for mhz, allowance in allowances.items():
            case = f"f={mhz};hours={hour}"
            per_text = idx[("joint_crlb", "per_band", case, "position_rms_m")]
            shared_text = idx[("joint_crlb", "shared", case, "position_rms_m")]
            allow_text = idx[("joint_crlb", "shared", case, "allowance_m")]
            per_values.append(float(per_text))
            assert shared_text == joint_text
            assert allow_text == allowance
            for kind, value in (("per_band", per_text), ("shared", shared_text)):
                flag = idx[("joint_crlb", kind, case, "meets_pr25")]
                expect = "meets" if float(value) <= float(allow_text) else "does not meet"
                assert flag == expect
            if hour == "1000.000000":
                assert per_text == idx[("verdict", "crlb", f"f={mhz}", "rms_1000h_m")]
        assert joint <= min(per_values)
    expect = joints[0] / math.sqrt(10.0)
    assert abs(joints[1] - expect) <= 2.0e-3 * expect
    document = DOC_PATH.read_text(encoding="utf-8")
    markdown = RESULTS_MD.read_text(encoding="utf-8")
    for phrase in (
        "decade-spaced",
        "iteration-cap residual",
        "not a stopping-tolerance residual",
        "not a demonstrated solver result",
    ):
        assert phrase in markdown
        assert phrase in document
    assert "understates the precision" in document
    assert "changes no decision" in document
    assert "closes no issue" in document


def test_document_tables_match_markdown(regenerated) -> None:
    del regenerated
    markdown = RESULTS_MD.read_text(encoding="utf-8")
    document = DOC_PATH.read_text(encoding="utf-8")
    table_lines = [line for line in markdown.splitlines() if line.startswith("|")]
    assert table_lines
    for line in table_lines:
        assert line in document
    assert "# Joint position solving and spectrally smooth gains (v1)" in document
    assert "## DEC-009 follow-up note" in document
    assert "changes no decision" in document
    assert "closes no issue" in document
    assert "not found in the sources reviewed" in document
    assert "arXiv:1811.01378" in document
    assert "Thyagarajan et al. 2013" in document
    assert "arXiv:1809.09728" in document
    assert "arXiv:1603.00607" in document
    assert "Barry, Hazelton, Sullivan, Morales, and Pober 2016" in document
    assert "Barry, Hazelton, Sullivan, and Morales 2016" not in document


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


def test_empty_output_dir_is_rejected() -> None:
    assert main(["--output-dir", " "]) == 1
