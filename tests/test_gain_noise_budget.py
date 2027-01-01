"""Checks for the gain-solution noise budget.

The full study is executed only by the regeneration test. The other tests read
the committed CSV and the multi-band CSV from PR #34.
"""

from __future__ import annotations

import ast
import csv
import subprocess
import sys
from pathlib import Path

from sim.gain_noise_budget import DOC_NAME, MD_NAME, CSV_NAME, main
from sim.position_cal_multiband import CSV_NAME as MB_CSV_NAME

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "sim" / "gain_noise_budget.py"
RESULTS_CSV = REPO_ROOT / "results" / CSV_NAME
RESULTS_MD = REPO_ROOT / "results" / MD_NAME
DOC_PATH = REPO_ROOT / "docs" / DOC_NAME
MB_CSV = REPO_ROOT / "results" / MB_CSV_NAME

# Published PR #34 horizon ratios. The identity test fails if the replay is a
# constant, and it fails if the replay leaves the scatter of these cells.
PUBLISHED_MC = {
    ("17.000000", "1000.000000"): "2.113e1",
    ("17.000000", "10000.000000"): "2.703e0",
    ("27.315495", "1000.000000"): "2.312e0",
}
PUBLISHED_PRED = {
    ("17.000000", "1000.000000"): "2.019e1",
    ("17.000000", "10000.000000"): "2.357e0",
    ("27.315495", "1000.000000"): "2.165e0",
}


def _rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(text.splitlines()))


def _index(rows: list[dict[str, str]]) -> dict[tuple[str, str, str, str], str]:
    found: dict[tuple[str, str, str, str], str] = {}
    for row in rows:
        key = (row["record"], row["item"], row["case"], row["quantity"])
        assert key not in found
        found[key] = row["value"]
    return found


def _study() -> dict[tuple[str, str, str, str], str]:
    return _index(_rows(RESULTS_CSV.read_text(encoding="utf-8")))


def _published() -> dict[tuple[str, str, str, str], str]:
    return _index(_rows(MB_CSV.read_text(encoding="utf-8")))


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
    assert main(["--outdir", ""]) == 1


def test_identity_reproduces_pr34_within_scatter() -> None:
    study = _study()
    published = _published()
    for (mhz, hours), full in PUBLISHED_MC.items():
        pred = PUBLISHED_PRED[(mhz, hours)]
        published_case = f"f={mhz};hours={hours}"
        leak_case = f"f={mhz};hours={hours};eps=0"
        assert published[("mc", "leak_pred", published_case, "horizon_conservative")] == pred
        assert published[("mc", "leak", leak_case, "horizon_conservative")] == full
        case = f"config=P32;f={mhz};hours={hours}"
        replay = study[("identity", "replay", case, "horizon")]
        stored_pred = study[("identity", "published_pred", case, "horizon")]
        stored_full = study[("identity", "published_mc", case, "horizon")]
        assert replay == pred
        assert stored_pred == pred
        assert stored_full == full
        assert study[("identity", "replay", case, "matches_pred")] == "yes"
        std = float(study[("identity", "replay", case, "sample_std")])
        assert std > 0.0
        zed = abs(float(full) - float(replay)) / std
        assert zed <= 3.0
        assert float(replay) > 0.0
        assert replay not in {"0", "1", "1.000e0"}


def test_fisher_matches_monte_carlo_on_p32() -> None:
    study = _study()
    for mhz in ("5.000000", "17.000000", "27.315495", "50.000000"):
        case = f"config=P32;f={mhz};hours=1000.000000"
        leak = float(study[("noise", "ratio", case, "fisher_over_mc")])
        gamma = float(study[("noise", "ratio", case, "rms_gamma")])
        beta = float(study[("noise", "ratio", case, "rms_beta")])
        assert 0.75 <= leak <= 1.25
        assert 0.75 <= gamma <= 1.25
        assert 0.75 <= beta <= 1.25
        assert float(study[("noise", "mc", case, "sample_std")]) > 0.0
        assert study[("check", "fisher_mc_p32", "", "status")] == "pass"


def test_baseline_is_computable_without_a_mitigation() -> None:
    study = _study()
    case = "config=P32;f=17.000000;hours=1000.000000"
    assert study[("verdict", "fisher", case, "horizon_meets")] == "does not meet"
    assert study[("verdict", "mc", case, "horizon_meets")] == "does not meet"
    horizon = float(study[("noise", "fisher", case, "horizon")])
    assert horizon > 1.0
    assert study[("anchor", "array", "P32", "n_ant")] == "24"
    assert study[("anchor", "array", "P32", "n_baselines")] == "276"
    assert study[("anchor", "array", "P32", "redundancy_margin")] == "214"
    assert study[("anchor", "d2s", "", "mK2")] == "0.440000"


def test_mitigation_sweep_keeps_the_baseline_and_moves() -> None:
    study = _study()
    rows = _rows(RESULTS_CSV.read_text(encoding="utf-8"))
    kappas = [row["value"] for row in rows if row["record"] == "anchor" and row["item"] == "kappa"]
    assert "0" in kappas
    values = sorted(float(item) for item in kappas)
    assert values[0] == 0.0
    assert values[1] <= 1.0e-4
    assert values[-1] >= 1.0e4
    base = "config=P32;f=17.000000;hours=1000.000000"
    assert study[("prior", "variance", base + ";k=0", "horizon")] == study[("noise", "fisher", base, "horizon")]
    previous = None
    for kappa in values:
        tag = "k=0" if kappa == 0.0 else f"k={_sci(kappa)}"
        rms = float(study[("prior", "variance", f"{base};{tag}", "rms_gamma")])
        if previous is not None:
            assert rms <= previous * (1.0 + 1.0e-8)
        previous = rms
    assert previous < float(study[("prior", "variance", base + ";k=0", "rms_gamma")])
    for mhz in ("5.000000", "17.000000", "27.315495", "50.000000"):
        case = f"config=P32;f={mhz};scale=10.000000"
        assert study[("flux", "uniform", case, "rms_gamma_ratio")] == "1.000e0"
    assert study[("flux", "points", base + ";points=10.000000", "horizon")]
    assert study[("share", "fisher", base + ";share=1.000e0", "horizon")]
    assert study[("stability", "fisher", "config=P32;f=17.000000", "t_req_h")]
    assert study[("check", "uniform_flux_null", "", "status")] == "pass"
    assert study[("check", "prior_monotone", "", "status")] == "pass"
    assert study[("check", "identity_replay", "", "status")] == "pass"


def _sci(kappa: float) -> str:
    from sim.pathfinder_ref import format_sci

    return format_sci(kappa)


def test_documents_label_planning_estimates_and_leave_decisions() -> None:
    md = RESULTS_MD.read_text(encoding="utf-8")
    doc = DOC_PATH.read_text(encoding="utf-8")
    for text in (md, doc):
        assert "planning estimate" in text
        assert "calculated" in text
        assert "D2s" in text
    assert "DEC-011 remains accepted" in md
    assert "This note does not change that status" in md
    assert "changes no decision" in doc
    embedded = doc.split("## Results", 1)[1]
    assert "Fisher horizon" in embedded
    assert "What closes" in embedded


def test_regeneration_matches_committed_bytes(tmp_path: Path) -> None:
    doc_before = DOC_PATH.read_bytes()
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "sim.gain_noise_budget", "--output-dir", str(tmp_path), "--write-doc"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert completed.returncode == 0, completed.stderr
        assert (tmp_path / CSV_NAME).read_bytes() == RESULTS_CSV.read_bytes()
        assert (tmp_path / MD_NAME).read_bytes() == RESULTS_MD.read_bytes()
        assert DOC_PATH.read_bytes() == doc_before
    finally:
        if DOC_PATH.read_bytes() != doc_before:
            DOC_PATH.write_bytes(doc_before)
