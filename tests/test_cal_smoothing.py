"""Checks for spectral smoothing of redundant-calibration gains."""

from __future__ import annotations

import ast
import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.beamformer_cal import (
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    clock_frequencies_hz,
)
from sim.cal_smoothing import (
    BIAS_LIMIT,
    CSV_NAME,
    DELAY_FACTORS,
    DELAY_LEAK_PIN,
    DOC_NAME,
    HEADLINE_RATIO_BOUND,
    MD_NAME,
    METHOD_NONE,
    POLY_ORDERS,
    POWER_LIMIT,
    SCALE_HI_M,
    SCALE_LO_M,
    SHELL_HALVES,
    SIGMA_CORE,
    SKY_EPSILON_REF,
    SKY_FOUR,
    SLOPE_FLOOR,
    SLOPE_HI,
    SLOPE_LO,
    WINDOW_BH,
    WINDOW_MIXED,
    _delay_method,
    _num,
    _poly_method,
    gain_recovery_probe,
    main,
)
from sim.foreground_wedge import BUDGET_B1, BUDGET_B5, BUDGET_H1, BUDGET_H5

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "sim" / "cal_smoothing.py"
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / DOC_NAME
WEDGE_CSV = REPO_ROOT / "results" / "foreground_wedge_v1.csv"
README = REPO_ROOT / "README.md"
# format_sci keeps about four significant figures. A CSV scan is looser than the raw-float check.
CSV_ORDER_TOL = 1.0e-3


def _rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(text.splitlines()))


def _index(rows: list[dict[str, str]]) -> dict[tuple[str, str, str, str], str]:
    return {(row["record"], row["item"], row["case"], row["quantity"]): row["value"] for row in rows}


@pytest.fixture(scope="module")
def regenerated(tmp_path_factory):
    """One CLI evaluation. Content tests read the regenerated files."""

    out = tmp_path_factory.mktemp("cal_smoothing")
    snapshot = DOC_PATH.read_bytes()
    completed = subprocess.run(
        [sys.executable, "-m", "sim.cal_smoothing", "--output-dir", str(out), "--write-doc"],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=75,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"CLI failed with code {completed.returncode}\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return {"completed": completed, "out": out, "doc_before": snapshot}


def test_gain_recovery_probe_is_deterministic() -> None:
    """Independent recomputes, not two renders of one object."""

    perfect = gain_recovery_probe(0.0, 0.0)
    repeat = gain_recovery_probe(0.0, 0.0)
    assert perfect == repeat
    assert perfect[0] < 1.0e-12
    assert perfect[1] < 1.0e-12
    stressed = gain_recovery_probe(SKY_EPSILON_REF, 0.0)
    stressed_repeat = gain_recovery_probe(SKY_EPSILON_REF, 0.0)
    assert stressed == stressed_repeat
    assert stressed[0] > 1.0e-4
    assert stressed[0] > perfect[0] * 1.0e6


def test_cli_regeneration_is_byte_identical(regenerated) -> None:
    completed = regenerated["completed"]
    out = regenerated["out"]
    assert completed.stderr == ""
    csv_path = out / CSV_NAME
    md_path = out / MD_NAME
    assert completed.stdout == f"{csv_path}\n{md_path}\n"
    assert csv_path.read_bytes() == RESULTS_CSV.read_bytes()
    assert md_path.read_bytes() == RESULTS_MD.read_bytes()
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
    names = {
        row["item"]
        for row in table
        if row["record"] == "check" and row["quantity"] == "status"
    }
    for name in (
        "slope_window",
        "poly_order_monotone",
        "delay_leak_pinned",
        "delay_retained_power",
        "sky_solver_rank",
        "sky_source_epsilon",
        "unsmoothed_pr24",
    ):
        assert name in names


def test_unsmoothed_matches_foreground_wedge(regenerated) -> None:
    del regenerated
    ours = _index(_rows(RESULTS_CSV.read_text(encoding="utf-8")))
    wedge = _index(_rows(WEDGE_CSV.read_text(encoding="utf-8")))
    compared = 0
    for key, value in wedge.items():
        record, _item, _case, quantity = key
        if record in {"chromatic", "control"}:
            assert ours[key] == value
            compared += 1
        elif record == "budget" and quantity in {"status", "target", "sigma_m", "sigma_over_lambda"}:
            assert ours[key] == value
            compared += 1
    assert compared > 0
    assert ours[("chromatic", "horizon_shell", "f=5.000000;sigma=1.000e-10", "ratio")] == "4.709e-5"
    assert ours[("budget", BUDGET_H1, "f=5.000000;budget=chromatic_horizon_snr1", "sigma_m")] == "1.496e-8"
    assert ours[("budget", BUDGET_H1, "f=17.000000;budget=chromatic_horizon_snr1", "sigma_m")] == "3.795e-7"
    assert ours[("budget", BUDGET_H1, "f=27.315495;budget=chromatic_horizon_snr1", "sigma_m")] == "1.587e-6"
    assert ours[("budget", BUDGET_H1, "f=50.000000;budget=chromatic_horizon_snr1", "sigma_m")] == "6.599e-7"
    assert ours[("budget", BUDGET_H5, "f=5.000000;budget=chromatic_horizon_snr5", "sigma_m")] == "6.193e-9"
    assert ours[("budget", BUDGET_B1, "f=5.000000;budget=chromatic_buffer_snr1", "sigma_m")] == "2.108e-8"
    assert ours[("budget", BUDGET_B5, "f=5.000000;budget=chromatic_buffer_snr5", "sigma_m")] == "8.468e-9"
    assert ours[("budget", f"one_{BUDGET_H1}", "f=5.000000;budget=one_chromatic_horizon_snr1", "sigma_m")] == "9.765e-6"
    assert ours[("budget", f"one_{BUDGET_H1}", "f=50.000000;budget=one_chromatic_horizon_snr1", "sigma_m")] == "above"
    assert ours[("budget", f"many_{BUDGET_H1}", "f=5.000000;budget=many_chromatic_horizon_snr1", "sigma_m")] == "1.306e-9"
    assert ours[("budget", f"many_{BUDGET_H1}", "f=50.000000;budget=many_chromatic_horizon_snr1", "sigma_m")] == "7.468e-8"


def _series(table: list[dict[str, str]], quantity: str) -> dict[tuple[str, str], list[float]]:
    grouped: dict[tuple[str, str], list[tuple[float, float]]] = {}
    for row in table:
        if row["record"] != "leak" or row["quantity"] != quantity or not row["item"].startswith("poly:"):
            continue
        if f"sky={SKY_FOUR};" not in row["case"]:
            continue
        order = int(row["item"].split(":", 1)[1])
        case = row["case"]
        # sky=four;f=...;sigma=...;method=poly:N
        parts = dict(piece.split("=", 1) for piece in case.split(";"))
        if parts["sigma"] not in {_num(sigma) for sigma in SIGMA_CORE}:
            continue
        grouped.setdefault((parts["f"], parts["sigma"]), []).append((order, float(row["value"])))
    ordered = {}
    for key, pairs in grouped.items():
        pairs.sort(key=lambda item: item[0])
        ordered[key] = [value for _order, value in pairs]
    return ordered


def test_polynomial_leakage_is_nondecreasing(regenerated) -> None:
    del regenerated
    table = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    for quantity in ("horizon_shell", "buffer_shell"):
        series = _series(table, quantity)
        assert len(series) == len(tuple(clock_frequencies_hz())) * len(SIGMA_CORE)
        for key, values in series.items():
            assert len(values) == len(POLY_ORDERS), key
            for left, right in zip(values, values[1:]):
                assert right >= left * (1.0 - CSV_ORDER_TOL) - 1.0e-30, (quantity, key, left, right)


def test_delay_exceptions_match_pin_and_retained_power_rises(regenerated) -> None:
    del regenerated
    table = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    details = [
        row["value"]
        for row in table
        if row["record"] == "exception" and row["quantity"] == "detail"
    ]
    delay = [line for line in details if line.startswith("delay-")]
    assert tuple(delay) == DELAY_LEAK_PIN
    assert [line for line in details if line.startswith("poly-")] == []
    grouped: dict[tuple[str, str], list[tuple[float, float]]] = {}
    for row in table:
        if row["record"] != "retained" or row["quantity"] != "power":
            continue
        parts = dict(piece.split("=", 1) for piece in row["case"].split(";"))
        grouped.setdefault((parts["f"], parts["sigma"]), []).append((float(parts["factor"]), float(row["value"])))
    assert grouped
    for key, pairs in grouped.items():
        pairs.sort(key=lambda item: item[0])
        assert len(pairs) == len(DELAY_FACTORS), key
        for got, expected in zip(pairs, DELAY_FACTORS):
            assert abs(got[0] - expected) < 1.0e-9, key
        values = [power for _factor, power in pairs]
        for left, right in zip(values, values[1:]):
            assert right >= left * (1.0 - CSV_ORDER_TOL) - 1.0e-30, (key, left, right)


def test_sigma_square_scaling_and_sky_model(regenerated) -> None:
    del regenerated
    rows = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    slopes = [
        row
        for row in rows
        if row["record"] == "slope" and row["quantity"] == "loglog_slope" and f"sky={SKY_FOUR};" in row["case"]
    ]
    assert slopes
    for row in slopes:
        slope = float(row["value"])
        assert SLOPE_LO <= slope <= SLOPE_HI
    assert SCALE_LO_M == 1.0e-8
    assert SCALE_HI_M == 1.0e-6
    assert SLOPE_FLOOR == 1.0e-6
    assert BIAS_LIMIT == 0.01
    assert POWER_LIMIT == 0.20
    source = next(
        row["value"]
        for row in rows
        if row["record"] == "sky_model" and row["item"] == "source_flux" and row["quantity"] == "relative_delta"
    )
    assert float(source) > 1.0e-3
    gauge = next(
        row["value"]
        for row in rows
        if row["record"] == "sky_model" and row["item"] == "gauge" and row["quantity"] == "removed"
    )
    assert "common log-amplitude" in gauge
    assert "common phase" in gauge
    assert "planar phase gradients" in gauge
    classes = [
        row["value"]
        for row in rows
        if row["record"] == "summary"
        and row["item"] == "unknown core horizontal offset"
        and row["quantity"] == "class"
    ]
    assert classes == ["tolerate", "survey-and-model", "must correct"]


def _case_fields(case: str) -> dict[str, str]:
    return dict(part.split("=", 1) for part in case.split(";"))


def _allowance_rank(status: str, sigma_text: str) -> tuple[int, float]:
    if status == "below":
        return (-1, 0.0)
    if status == "inside":
        return (0, float(sigma_text))
    return (1, math.inf)


def test_headline_is_grid_minimum(regenerated) -> None:
    del regenerated
    rows = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    cells: dict[tuple[str, str, str], list[tuple[tuple[int, float], str, str, str]]] = {}
    headlines: dict[tuple[str, str, str], dict[str, str]] = {}
    for row in rows:
        fields = _case_fields(row["case"]) if row["case"] else {}
        if row["record"] == "grid_budget" and row["quantity"] in ("status", "sigma_m"):
            key = (fields["f"], fields["method"], fields["budget"])
            cells.setdefault(key, {})
            point = (fields["half"], fields["window"])
            cells[key].setdefault(point, {})[row["quantity"]] = row["value"]
        elif row["record"] == "headline":
            key = (fields["f"], fields["method"], fields["budget"])
            headlines.setdefault(key, {})[row["quantity"]] = row["value"]
    assert cells
    assert headlines
    order = []
    for half in SHELL_HALVES:
        half_text = _num(half)
        for window in (WINDOW_BH, WINDOW_MIXED):
            order.append((half_text, window))
    for key, points in cells.items():
        ranked = []
        for index, point in enumerate(order):
            values = points[point]
            ranked.append((_allowance_rank(values["status"], values["sigma_m"]), index, point, values))
        _rank, _point_index, point, values = min(ranked)
        headline = headlines[key]
        assert headline["status"] == values["status"], key
        assert headline["sigma_m"] == values["sigma_m"], key
        assert headline["half_width"] == point[0], key
        assert headline["window"] == point[1], key
    review = cells[("17.000000", "poly:1", BUDGET_H1)]
    assert review[(_num(0.065), WINDOW_BH)]["sigma_m"] == "4.771e-6"
    assert review[(_num(SHELL_HALVES[0]), WINDOW_MIXED)]["sigma_m"] == "6.354e-6"
    indexed = _index(rows)
    assert indexed[("check", "shell_window_review", "", "status")] == "pass"
    detail = indexed[("check", "shell_window_review", "", "detail")]
    assert "4.674e-6" in detail
    assert "6.273e-6" in detail
    document = DOC_PATH.read_text(encoding="utf-8")
    assert "4.674e-6" in document
    assert "6.273e-6" in document
    assert "4.771e-6" in document
    assert "6.354e-6" in document
    assert "Phase-1 rollup later" in document
    assert "Nominal smoothed allowances (half-width 0.05, Blackman-Harris)" in document
    assert "Nominal unsmoothed allowances (half-width 0.05, Blackman-Harris)" in document


def test_degree1_horizon_frequency_ratio(regenerated) -> None:
    del regenerated
    assert HEADLINE_RATIO_BOUND < 34.0
    rows = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    found = {}
    for row in rows:
        if row["record"] != "headline" or row["quantity"] != "sigma_m":
            continue
        fields = _case_fields(row["case"])
        if fields.get("method") == "poly:1" and fields.get("budget") == BUDGET_H1:
            found[fields["f"]] = row["value"]
    left = float(found["17.000000"])
    right = float(found["27.315495"])
    ratio = max(left, right) / min(left, right)
    assert ratio <= HEADLINE_RATIO_BOUND
    document = DOC_PATH.read_text(encoding="utf-8")
    assert _num(HEADLINE_RATIO_BOUND) in document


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


def test_document_tables_match_markdown(regenerated) -> None:
    del regenerated
    markdown = RESULTS_MD.read_text(encoding="utf-8")
    document = DOC_PATH.read_text(encoding="utf-8")
    table_lines = [line for line in markdown.splitlines() if line.startswith("|")]
    assert table_lines
    for line in table_lines:
        assert line in document
    headings = [line for line in document.splitlines() if line.startswith("# ")]
    assert headings == ["# Gain smoothing and sky-model calibration for unknown placement error (v1)"]
    assert "# Calibration smoothing and the chromatic leakage tolerance (v1)" not in document
    assert "changes no decision" in document
    assert "closes no issue" in document
    assert "not found in the sources reviewed" in document
    assert "arXiv:1811.01378" in document
    assert "arXiv:1809.09728" in document
    assert "arXiv:1603.00607" in document
    assert "arXiv:1610.02689" in document
    assert "arXiv:1910.12943" in document
    assert "10.3847/1538-4357/ab67bc" in document
    assert "arXiv:2003.08399" in document
    assert "10.1093/mnras/staa3001" in document
    assert "Barry, Hazelton, Sullivan, Morales, and Pober 2016" in document
    assert "Barry, Hazelton, Sullivan, and Morales 2016" not in document
    assert "rectangular" in document
    assert "rings" in document
    assert "zero-mean cosine" not in document
    assert "Reference satisfies allowance" in markdown
    readme = README.read_text(encoding="utf-8")
    assert readme.count("(docs/cal-smoothing-v1.md)") == 1
    assert readme.count("`python3 -m sim.cal_smoothing`") == 1


def test_empty_output_dir_is_rejected() -> None:
    assert main(["--output-dir", " "]) == 1


def test_unsmoothed_method_name_is_stable() -> None:
    assert METHOD_NONE == "unsmoothed"
    assert _delay_method(1.0) == "delay:1.000000"
    assert _poly_method(1) == "poly:1"
