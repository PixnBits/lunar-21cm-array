"""Checks for the shared-position multi-band solver and the diffuse sky."""

from __future__ import annotations

import ast
import csv
import math
import subprocess
import sys
from pathlib import Path

from sim.beamformer_cal import clock_frequencies_hz
from sim.foreground_wedge import _mhz, _num
from sim.pathfinder_ref import ABSORPTION_MK, D2S_MK2, GLOBAL_NU_MHZ, format_sci
from sim.position_cal import _crlb_hours, _gauge_rms, _joint_solve
from sim.position_cal_multiband import (
    CSV_NAME,
    DOC_NAME,
    EPSILONS,
    HI_WIDTH_MHZ,
    MD_NAME,
    SIGMAS,
    STOP_STEP_M,
    SkyParams,
    _dec011_status,
    _legacy_coupling_off_inputs,
    _tau_ff,
    diffuse_components,
    legacy_joint_crlb_1h,
    legacy_per_band_crlb_1h,
    main,
    shared_probe,
    solve_shared,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "sim" / "position_cal_multiband.py"
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / DOC_NAME

LEGACY_PER_1000 = {
    "5.000000": "1.179e-5",
    "17.000000": "3.620e-6",
    "27.315495": "2.127e-6",
    "50.000000": "2.194e-6",
}
FINE_EPSILONS = (0.0, 1.0e-8, 2.0e-8, 5.0e-8, 1.0e-7, 2.0e-7, 5.0e-7, 1.0e-6, 2.0e-6, 5.0e-6, 1.0e-5)


def _rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(text.splitlines()))


def _index(rows: list[dict[str, str]]) -> dict[tuple[str, str, str, str], str]:
    found: dict[tuple[str, str, str, str], str] = {}
    for row in rows:
        key = (row["record"], row["item"], row["case"], row["quantity"])
        assert key not in found
        found[key] = row["value"]
    return found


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


def test_free_free_falls_with_frequency() -> None:
    tau_5 = _tau_ff(5.0e6, 3.0e6)
    tau_50 = _tau_ff(50.0e6, 3.0e6)
    assert math.isclose(tau_5, (5.0 / 3.0) ** (-2.1), rel_tol=0.0, abs_tol=1.0e-12)
    assert tau_50 < tau_5
    assert 0.30 < tau_5 < 0.40


def test_diffuse_grid_is_positive_and_in_range() -> None:
    comps = diffuse_components(0.0, SkyParams())
    n_pix = sum(1 for comp in comps if not comp.point)
    assert 80 <= n_pix <= 150
    assert all(comp.weight > 0.0 for comp in comps)
    assert len(comps) == n_pix + 4


def test_constants_match_the_pathfinder_and_the_fine_grid() -> None:
    assert EPSILONS == FINE_EPSILONS
    assert SIGMAS[0] == 1.0e-6
    assert 0.05 in SIGMAS
    assert 0.20 in SIGMAS
    assert D2S_MK2 == 0.44
    assert GLOBAL_NU_MHZ == 16.3
    assert ABSORPTION_MK == 40.2
    assert HI_WIDTH_MHZ == 4.0


def test_legacy_crlb_matches_pr29() -> None:
    joint = legacy_joint_crlb_1h()
    assert format_sci(_crlb_hours(joint, 1000.0)) == "1.348e-6"
    assert format_sci(_crlb_hours(joint, 10000.0)) == "4.263e-7"
    for frequency in clock_frequencies_hz():
        text = format_sci(_crlb_hours(legacy_per_band_crlb_1h(frequency), 1000.0))
        assert text == LEGACY_PER_1000[_mhz(frequency)]


def _translation_offsets(pos, other) -> list[tuple[float, float, float]]:
    """Position difference after the common translation is removed."""

    n_ant = len(pos)
    means = tuple(sum(pos[ant][axis] - other[ant][axis] for ant in range(n_ant)) / n_ant for axis in range(3))
    return [tuple(pos[ant][axis] - other[ant][axis] - means[axis] for axis in range(3)) for ant in range(n_ant)]


def test_per_band_mode_matches_recovery_probe() -> None:
    """One uncoupled legacy band through solve_shared matches _joint_solve.

    The published identity RMS rows stay the legacy solver. The comparison is
    the solved positions after the shared translation is removed.
    """

    idx = _index(_rows(RESULTS_CSV.read_text(encoding="utf-8")))
    for frequency in clock_frequencies_hz():
        case = _legacy_coupling_off_inputs(1.0e-4, 0.0, frequency, 0)
        assert case["band"]["weights"] is None
        legacy, _legacy_gain, _cap = _joint_solve(
            case["start"],
            case["comps"],
            case["obs_ln"],
            case["obs_ph"],
            case["pack"],
            case["cache"],
            case["eq_i"],
            case["eq_j"],
            case["n_ant"],
            case["sigma"],
            None,
            epsilon=case["epsilon"],
        )
        shared, _shared_gains, _info = solve_shared(
            case["start"],
            [case["band"]],
            case["eq_i"],
            case["eq_j"],
            case["n_ant"],
            STOP_STEP_M,
        )
        offsets = _translation_offsets(shared, legacy)
        rms = math.sqrt(sum(x * x + y * y + z * z for x, y, z in offsets) / len(offsets))
        worst = max(abs(component) for row in offsets for component in row)
        mhz = _mhz(frequency)
        # 1e-9 m at 50 MHz allows the disclosed legacy iteration-cap residual.
        # That cap leaves about 2.0e-10 m residual to truth. Tester measured
        # about 5.3e-10 m between the solvers. The shared solver reaches about
        # 3.5e-14 m from truth.
        tol = 1.0e-9 if mhz == "50.000000" else 1.0e-12
        legacy_truth = _gauge_rms(legacy, case["truth"])
        shared_truth = _gauge_rms(shared, case["truth"])
        detail = (
            f"{mhz} MHz gauge RMS {rms:.6e} m, max component {worst:.6e} m, "
            f"legacy to truth {legacy_truth:.6e} m, shared to truth {shared_truth:.6e} m"
        )
        assert rms <= tol, detail
        assert worst <= tol, detail
        assert idx[("identity", "per_band", f"f={mhz}", "position_rms_m")] == format_sci(legacy_truth)
        assert idx[("identity", "difference", f"f={mhz}", "m")] == "0"


def test_shared_solver_reaches_the_floor_at_small_sigma() -> None:
    first = shared_probe(1.0e-6, 0.0, 0)
    second = shared_probe(1.0e-6, 0.0, 0)
    assert first["converged"] is True
    assert first["decreased"] is True or first["step_m"] < 1.0e-12
    assert first["rms"] < 1.0e-9
    assert second["rms"] == first["rms"]
    assert second["iterations"] == first["iterations"]


def test_artifacts_cover_the_gates_and_the_sources() -> None:
    csv_text = RESULTS_CSV.read_text(encoding="utf-8")
    md_text = RESULTS_MD.read_text(encoding="utf-8")
    doc_text = DOC_PATH.read_text(encoding="utf-8")
    rows = _rows(csv_text)
    idx = _index(rows)
    assert list(rows[0]) == [
        "record",
        "item",
        "case",
        "quantity",
        "value",
        "unit",
        "result_class",
    ]
    classes = {row["result_class"] for row in rows}
    assert classes <= {"calculated", "planning estimate", "published"}
    records = {row["record"] for row in rows}
    for name in ("anchor", "identity", "crlb", "recovery", "leak", "mc", "sensitivity", "verdict", "gate4", "five_mhz"):
        assert name in records
    assert idx[("identity", "legacy_joint_crlb", "hours=1000.000000", "position_rms_m")] == "1.348e-6"
    assert idx[("identity", "legacy_joint_crlb", "hours=10000.000000", "position_rms_m")] == "4.263e-7"
    for mhz, text in LEGACY_PER_1000.items():
        assert idx[("identity", "legacy_per_band_crlb", f"f={mhz};hours=1000.000000", "position_rms_m")] == text
    n_pix = int(idx[("anchor", "pixels", "diffuse", "count")])
    assert 80 <= n_pix <= 150
    assert idx[("anchor", "tau", "5mhz_pole", "1")] == format_sci(_tau_ff(5.0e6, 3.0e6))
    assert float(idx[("anchor", "transmission", "5mhz_pole", "1")]) < 1.0
    opening = [line for line in md_text.split("## Headline", 1)[0].splitlines() if line.strip()]
    assert opening[0].startswith("# ")
    assert opening[1].startswith("DEC-011 is accepted")
    assert opening[2].startswith("Question:")
    assert opening[3].startswith("5 MHz ")
    assert "## 5 MHz" in md_text
    assert "## 5 MHz" in doc_text
    assert "3 of 4" not in md_text
    assert "3 of 4" not in doc_text
    status_tokens = (
        "DEC-011 is accepted (reversible decision-point baseline; reliance gated)",
        "by N Oliver on 2026-12-31",
        "demonstrated shared-position multi-band solver",
        "realistic sky model with re-run epsilon sweeps and leakage budgets",
        "5 MHz treated as a special case",
        "The DEC-010 placement tolerance is not relaxed",
        "gate 1 is demonstrated",
        "MC/CRLB",
        "gate 2 has a first realisation with documented limitations",
        "gate 3 (5 MHz) is not met (calculated)",
        "Issue #28 remains open",
        "PixnBits/lunar-21cm-array#28",
    )
    for text in (md_text, doc_text):
        for token in status_tokens:
            assert token in text
        assert "stays proposed" not in text
        assert text.count("DEC-011 is accepted") == 1
    for token in (
        "Cane 1979",
        "Guzmán",
        "Dowell",
        "Cong",
        "Pritchard",
        "pathfinder_ref",
        "DEC-011",
        "issue #28",
        "changes no decision",
        "closes no issue",
        "planning estimate",
        "2.1",
        "2.54",
        "2.7",
        "HEALPix",
        "Gate 4",
        "1.053e-7",
    ):
        assert token in doc_text
    for epsilon in FINE_EPSILONS:
        case = f"sigma=0.050000;eps={_num(epsilon)}"
        assert ("recovery", "shared", case, "position_rms_m") in idx
    for sigma in SIGMAS:
        case = f"sigma={_num(sigma)};eps=0"
        assert idx[("recovery", "shared", case, "converged")] == "yes"
    allowance = idx[("five_mhz", "allowance", "", "m")]
    assert allowance == "1.053e-7"
    grid_ok = True
    for hours in (1000.0, 10000.0):
        hour_case = f"hours={_num(hours)}"
        for quantity in ("mc_rms_m", "crlb_m"):
            if float(idx[("five_mhz", "position", hour_case, quantity)]) > float(allowance):
                grid_ok = False
        ratio = float(idx[("gate4", "position", hour_case, "ratio")])
        assert math.isfinite(ratio)
        assert idx[("gate4", "position", hour_case, "trigger")] == ("fires" if ratio > 3.0 else "does not fire")
        assert idx[("gate4", "position", hour_case, "above_2")] == ("yes" if ratio > 2.0 else "no")
    assert idx[("five_mhz", "grid", "", "status")] == ("meets" if grid_ok else "does not meet")
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for hours in (1000.0, 10000.0):
            case = f"f={mhz};hours={_num(hours)}"
            allow_f = float(idx[("verdict", "position", case, "allowance_m")])
            pos = float(idx[("verdict", "position", case, "mc_rms_m")])
            leak = float(idx[("verdict", "mc_leak", case, "horizon_conservative")])
            assert idx[("verdict", "position", case, "mc_meets")] == ("meets" if pos <= allow_f else "does not meet")
            assert idx[("verdict", "mc_leak", case, "horizon_meets")] == ("meets" if leak <= 1.0 else "does not meet")
            assert math.isfinite(float(idx[("verdict", "position", case, "ratio")]))
    for name, klass in (
        ("baseline", "planning estimate"),
        ("beta_2.1", "published"),
        ("beta_2.54", "published"),
        ("beta_2.7", "published"),
        ("turn_1mhz", "planning estimate"),
        ("turn_6mhz", "planning estimate"),
        ("contrast_0.5", "planning estimate"),
        ("contrast_1.5", "planning estimate"),
        ("gamma_0", "planning estimate"),
        ("gamma_m0.2", "planning estimate"),
    ):
        assert idx[("sensitivity", name, "class", "text")] == klass
        assert float(idx[("sensitivity", name, "joint", "position_rms_1000h_m")]) > 0.0
    embedded = doc_text.split("## Results", 1)[1]
    assert "## 5 MHz" in embedded
    assert "Shared-position multi-band calibration (v1)" not in embedded
    assert "DEC-011 is accepted" not in embedded
    assert "DEC-011 is accepted" in doc_text.split("## Results", 1)[0]
    ratio_1000 = idx[("gate4", "position", "hours=1000.000000", "ratio")]
    ratio_10000 = idx[("gate4", "position", "hours=10000.000000", "ratio")]
    for text in (md_text, doc_text):
        assert f"MC/CRLB {ratio_1000} at 1000 h and {ratio_10000} at 10000 h, calculated" in text
        assert "1000 h and 10000 h are planning estimates" in text


def test_dec011_status_uses_study_ratios_and_not_proposed() -> None:
    text = _dec011_status(
        {
            ("gate4", "position", "hours=1000.000000", "ratio"): "8.593e-1",
            ("gate4", "position", "hours=10000.000000", "ratio"): "9.469e-1",
        }
    )
    assert "DEC-011 stays proposed" not in text
    assert "stays proposed" not in text
    assert "8.593e-1" in text
    assert "9.469e-1" in text
    assert "The DEC-010 placement tolerance is not relaxed." in text
    assert "gate 3 (5 MHz) is not met (calculated)." in text
    assert "https://github.com/PixnBits/lunar-21cm-array/issues/28" in text


def test_regeneration_matches_committed_bytes(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "sim.position_cal_multiband", "--output-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=420,
    )
    assert completed.returncode == 0, completed.stderr
    assert (tmp_path / CSV_NAME).read_bytes() == RESULTS_CSV.read_bytes()
    assert (tmp_path / MD_NAME).read_bytes() == RESULTS_MD.read_bytes()
