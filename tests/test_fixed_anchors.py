"""Fixed-anchor scoring leaves the min-max default unchanged."""

from __future__ import annotations

import hashlib
import math
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from sim.site_fom import (
    DEFAULT_ANCHORS,
    DEFAULT_WEIGHTS,
    SCORED_CRITERIA,
    SiteFomError,
    anchor_score,
    load_sites,
    main,
    rank_sites,
    resolve_anchors,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_CSV = REPO_ROOT / "data" / "sample_sites_placeholder.csv"
CANDIDATE_CSV = REPO_ROOT / "data" / "candidate_sites_v1.csv"
DEFAULT_STDOUT_SHA256 = "d5f311542c83cf63d4082f1f7d239378189d4bbce4eade01f796816ec3c1d696"
CANDIDATE_STDOUT_SHA256 = "51a0b9e6054a94b290e7ae807db79c43f0ec201fbfb1a95743ad24d9e768d10e"


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "sim.site_fom", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_default_weights_and_anchor_endpoints() -> None:
    assert DEFAULT_WEIGHTS == {
        "rf_quiet_proxy": 0.40,
        "mean_slope_deg": 0.25,
        "roughness_m": 0.15,
        "starship_access_score": 0.20,
    }
    assert DEFAULT_ANCHORS["mean_slope_deg"] == (5.0, 0.0)
    assert DEFAULT_ANCHORS["roughness_m"] == (6.0, 0.0)
    assert DEFAULT_ANCHORS["rf_quiet_proxy"] == (0.0, 1.0)
    assert DEFAULT_ANCHORS["starship_access_score"] == (0.0, 1.0)
    assert round(299_792_458.0 / 50e6, 1) == 6.0


def test_anchor_score_maps_and_clamps() -> None:
    assert anchor_score(0.0, 5.0, 0.0) == pytest.approx(1.0)
    assert anchor_score(5.0, 5.0, 0.0) == pytest.approx(0.0)
    assert anchor_score(2.5, 5.0, 0.0) == pytest.approx(0.5)
    assert anchor_score(9.0, 5.0, 0.0) == 0.0
    assert anchor_score(-1.0, 5.0, 0.0) == 1.0
    assert anchor_score(0.0, 6.0, 0.0) == pytest.approx(1.0)
    assert anchor_score(3.0, 6.0, 0.0) == pytest.approx(0.5)
    assert anchor_score(12.0, 6.0, 0.0) == 0.0
    assert anchor_score(0.25, 0.0, 1.0) == pytest.approx(0.25)
    assert anchor_score(2.0, 0.0, 1.0) == 1.0
    assert anchor_score(-0.2, 0.0, 1.0) == 0.0


def test_invalid_anchors_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(SiteFomError, match="must differ"):
        resolve_anchors({"mean_slope_deg": (2.0, 2.0)})
    with pytest.raises(SiteFomError, match="finite"):
        resolve_anchors({"roughness_m": (math.nan, 0.0)})
    with pytest.raises(SiteFomError, match="finite"):
        resolve_anchors({"roughness_m": (1.0, math.inf)})
    with pytest.raises(SiteFomError, match="unknown anchor keys"):
        resolve_anchors({"not_a_criterion": (1.0, 0.0)})
    with pytest.raises(SiteFomError, match=r"\[worst, best\]"):
        resolve_anchors({"mean_slope_deg": (1.0,)})
    with pytest.raises(SiteFomError, match="finite"):
        resolve_anchors({"mean_slope_deg": (True, 0.0)})

    path = tmp_path / "anchors.json"
    path.write_text('{"mean_slope_deg": [1, 1]}', encoding="utf-8")
    result = _run_cli(
        ["--input", str(FIXTURE_CSV), "--scoring", "fixed", "--anchors-json", str(path)]
    )
    assert result.returncode == 1
    assert "must differ" in result.stderr


def test_fixed_scores_do_not_depend_on_the_other_sites() -> None:
    sites = load_sites(FIXTURE_CSV)
    base = sites[0]
    intruder = replace(base, site_id="INTRUDER", mean_slope_deg=50.0, roughness_m=40.0)
    alone = rank_sites([base], anchors=DEFAULT_ANCHORS)[0]
    paired = next(
        item
        for item in rank_sites([base, intruder], anchors=DEFAULT_ANCHORS)
        if item.site.site_id == base.site_id
    )
    assert alone.fom == pytest.approx(paired.fom)
    for key in SCORED_CRITERIA:
        assert alone.normalized[key] == pytest.approx(paired.normalized[key])

    # Site A is the slope minimum in both sets, so its min-max score stays 1.
    # Site B is the steep end of the pair and then sits inside the wider span.
    compared = sites[1]
    minmax_without = rank_sites(sites[:2])
    minmax_with = rank_sites([*sites[:2], intruder])
    without = next(item for item in minmax_without if item.site.site_id == compared.site_id)
    with_intruder = next(
        item for item in minmax_with if item.site.site_id == compared.site_id
    )
    assert without.normalized["mean_slope_deg"] == pytest.approx(0.0)
    assert with_intruder.normalized["mean_slope_deg"] == pytest.approx((50.0 - 8.0) / (50.0 - 2.0))


def test_default_mode_stdout_is_unchanged() -> None:
    sites = load_sites(FIXTURE_CSV)
    assert rank_sites(sites)[0].fom == rank_sites(sites, anchors=None)[0].fom
    default = _run_cli(["--input", str(FIXTURE_CSV.relative_to(REPO_ROOT))])
    explicit = _run_cli(
        ["--input", str(FIXTURE_CSV.relative_to(REPO_ROOT)), "--scoring", "minmax"]
    )
    assert default.returncode == 0
    assert explicit.stdout == default.stdout
    assert _sha(default.stdout) == DEFAULT_STDOUT_SHA256
    assert "Fixed anchors" not in default.stdout
    candidate = _run_cli(["--input", str(CANDIDATE_CSV.relative_to(REPO_ROOT))])
    assert candidate.returncode == 0
    assert _sha(candidate.stdout) == CANDIDATE_STDOUT_SHA256

    fixed = _run_cli(["--input", str(FIXTURE_CSV), "--scoring", "fixed"])
    assert fixed.returncode == 0
    assert "Fixed anchors" in fixed.stdout
    assert _sha(fixed.stdout) != DEFAULT_STDOUT_SHA256
    by_id = {item.site.site_id: item for item in rank_sites(sites, anchors=DEFAULT_ANCHORS)}
    assert by_id["PLACEHOLDER_SITE_B"].normalized["mean_slope_deg"] == 0.0
    assert by_id["PLACEHOLDER_SITE_A"].normalized["mean_slope_deg"] == pytest.approx(0.6)


def test_anchors_json_requires_fixed_scoring(tmp_path: Path) -> None:
    path = tmp_path / "anchors.json"
    path.write_text('{"mean_slope_deg": [2, 0]}', encoding="utf-8")
    rejected = _run_cli(
        ["--input", str(FIXTURE_CSV), "--anchors-json", str(path)]
    )
    assert rejected.returncode == 1
    assert "only with --scoring fixed" in rejected.stderr
    assert main(["--input", str(FIXTURE_CSV)]) == 0
