"""Tests for deterministic site Figure-of-Merit ranking."""

from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sim.site_fom import (
    DEFAULT_WEIGHTS,
    INPUT_COLUMNS,
    SCORED_CRITERIA,
    Site,
    SiteFomError,
    load_sites,
    load_weight_overrides_json,
    main,
    rank_sites,
    resolve_weights,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_CSV = REPO_ROOT / "data" / "sample_sites_placeholder.csv"

DEFAULT_FIXTURE_ORDER = [
    "PLACEHOLDER_SITE_A",
    "PLACEHOLDER_SITE_B",
    "PLACEHOLDER_SITE_C",
    "PLACEHOLDER_SITE_D",
    "PLACEHOLDER_SITE_E",
]


def _write_csv(path: Path, rows: list[dict[str, object]]) -> Path:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(INPUT_COLUMNS))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def _row(
    site_id: str,
    *,
    lat: float = 0.0,
    lon: float = 0.0,
    slope: float = 1.0,
    roughness: float = 0.1,
    rf: float = 0.5,
    starship: float = 0.5,
) -> dict[str, object]:
    return {
        "site_id": site_id,
        "lat_deg": lat,
        "lon_deg": lon,
        "mean_slope_deg": slope,
        "roughness_m": roughness,
        "rf_quiet_proxy": rf,
        "starship_access_score": starship,
    }


def _ids(ranked) -> list[str]:
    return [item.site.site_id for item in ranked]


def _run_cli(args: list[str], *, cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "sim.site_fom", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def _markdown_site_order(text: str) -> list[str]:
    ids: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if not cells or not cells[0].isdigit():
            continue
        ids.append(cells[1])
    return ids


def test_default_weights_match_locked_planning_estimates() -> None:
    assert DEFAULT_WEIGHTS == {
        "rf_quiet_proxy": 0.40,
        "mean_slope_deg": 0.25,
        "roughness_m": 0.15,
        "starship_access_score": 0.20,
    }
    assert math.isclose(sum(DEFAULT_WEIGHTS.values()), 1.00, rel_tol=0.0, abs_tol=1e-12)


def test_fixture_default_ranking_order() -> None:
    ranked = rank_sites(load_sites(FIXTURE_CSV))
    assert _ids(ranked) == DEFAULT_FIXTURE_ORDER
    assert [item.rank for item in ranked] == [1, 2, 3, 4, 5]
    assert ranked[0].fom == pytest.approx(0.9714285714)
    assert ranked[0].fom > ranked[1].fom > ranked[2].fom > ranked[3].fom > ranked[4].fom


def test_single_criterion_starship_matches_raw_sort() -> None:
    sites = load_sites(FIXTURE_CSV)
    weights = {key: 0.0 for key in SCORED_CRITERIA}
    weights["starship_access_score"] = 1.0
    ranked = rank_sites(sites, weights)
    expected = sorted(sites, key=lambda site: (-site.starship_access_score, site.site_id))
    assert _ids(ranked) == [site.site_id for site in expected]


def test_single_criterion_slope_matches_raw_sort() -> None:
    sites = load_sites(FIXTURE_CSV)
    weights = {key: 0.0 for key in SCORED_CRITERIA}
    weights["mean_slope_deg"] = 1.0
    ranked = rank_sites(sites, weights)
    expected = sorted(sites, key=lambda site: (site.mean_slope_deg, site.site_id))
    assert _ids(ranked) == [site.site_id for site in expected]


def test_overridden_weights_change_order() -> None:
    sites = load_sites(FIXTURE_CSV)
    default_ids = _ids(rank_sites(sites))
    starship_only = {key: 0.0 for key in SCORED_CRITERIA}
    starship_only["starship_access_score"] = 1.0
    overridden = _ids(rank_sites(sites, starship_only))
    assert overridden != default_ids
    assert overridden[0] == "PLACEHOLDER_SITE_B"


def test_weights_are_normalized_before_scoring() -> None:
    sites = load_sites(FIXTURE_CSV)
    doubled = {key: value * 2.0 for key, value in DEFAULT_WEIGHTS.items()}
    left = rank_sites(sites, DEFAULT_WEIGHTS)
    right = rank_sites(sites, doubled)
    assert _ids(left) == _ids(right)
    for a, b in zip(left, right):
        assert a.fom == pytest.approx(b.fom)


def test_resolve_weights_cli_overrides_json() -> None:
    json_overrides = {
        "rf_quiet_proxy": 0.0,
        "mean_slope_deg": 0.0,
        "roughness_m": 0.0,
        "starship_access_score": 1.0,
    }
    cli_overrides = {"rf_quiet_proxy": 1.0, "starship_access_score": 0.0}
    weights = resolve_weights(json_overrides=json_overrides, cli_overrides=cli_overrides)
    assert weights["rf_quiet_proxy"] == pytest.approx(1.0)
    assert weights["starship_access_score"] == pytest.approx(0.0)


def test_negative_weight_rejected() -> None:
    with pytest.raises(SiteFomError, match=">= 0"):
        resolve_weights(cli_overrides={"rf_quiet_proxy": -0.1})


def test_zero_sum_weights_rejected() -> None:
    zeros = {key: 0.0 for key in SCORED_CRITERIA}
    with pytest.raises(SiteFomError, match="positive"):
        resolve_weights(cli_overrides=zeros)


def test_unknown_weight_key_rejected() -> None:
    with pytest.raises(SiteFomError, match="unknown weight keys"):
        rank_sites(load_sites(FIXTURE_CSV), {"not_a_criterion": 1.0})


def test_non_finite_weight_rejected() -> None:
    with pytest.raises(SiteFomError, match="finite"):
        resolve_weights(cli_overrides={"rf_quiet_proxy": math.nan})
    with pytest.raises(SiteFomError, match="finite"):
        resolve_weights(cli_overrides={"mean_slope_deg": math.inf})


def test_load_weights_json(tmp_path: Path) -> None:
    path = tmp_path / "weights.json"
    path.write_text(json.dumps({"starship_access_score": 1.0}), encoding="utf-8")
    loaded = load_weight_overrides_json(path)
    assert loaded == {"starship_access_score": 1.0}

    starship_only = {key: 0.0 for key in SCORED_CRITERIA}
    starship_only["starship_access_score"] = 1.0
    path.write_text(json.dumps(starship_only), encoding="utf-8")
    loaded = load_weight_overrides_json(path)
    ranked = rank_sites(load_sites(FIXTURE_CSV), resolve_weights(json_overrides=loaded))
    assert ranked[0].site.site_id == "PLACEHOLDER_SITE_B"


def test_weights_json_unknown_key(tmp_path: Path) -> None:
    path = tmp_path / "weights.json"
    path.write_text(json.dumps({"rf_quiet_proxy": 0.4, "extra": 0.1}), encoding="utf-8")
    with pytest.raises(SiteFomError, match="unknown weight keys"):
        load_weight_overrides_json(path)


def test_weights_json_invalid_payload(tmp_path: Path) -> None:
    path = tmp_path / "weights.json"
    path.write_text("[0.4, 0.25]", encoding="utf-8")
    with pytest.raises(SiteFomError, match="object"):
        load_weight_overrides_json(path)
    path.write_text("{", encoding="utf-8")
    with pytest.raises(SiteFomError, match="not valid JSON"):
        load_weight_overrides_json(path)


def test_missing_input_file() -> None:
    with pytest.raises(SiteFomError, match="not found"):
        load_sites(REPO_ROOT / "data" / "does_not_exist.csv")


def test_missing_column(tmp_path: Path) -> None:
    path = tmp_path / "sites.csv"
    path.write_text("site_id,lat_deg\nA,0\n", encoding="utf-8")
    with pytest.raises(SiteFomError, match="missing required columns"):
        load_sites(path)


def test_empty_csv(tmp_path: Path) -> None:
    path = tmp_path / "sites.csv"
    path.write_text(",".join(INPUT_COLUMNS) + "\n", encoding="utf-8")
    with pytest.raises(SiteFomError, match="no data rows"):
        load_sites(path)


def test_invalid_numeric(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "sites.csv", [_row("A", slope="steep")])  # type: ignore[arg-type]
    with pytest.raises(SiteFomError, match="not a number"):
        load_sites(path)


def test_non_finite_metric(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "sites.csv", [_row("A", slope="nan")])
    with pytest.raises(SiteFomError, match="finite"):
        load_sites(path)


def test_rf_quiet_out_of_range(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "sites.csv", [_row("A", rf=1.2)])
    with pytest.raises(SiteFomError, match="rf_quiet_proxy"):
        load_sites(path)


def test_negative_roughness(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "sites.csv", [_row("A", roughness=-0.01)])
    with pytest.raises(SiteFomError, match="roughness_m"):
        load_sites(path)


def test_latitude_out_of_range(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "sites.csv", [_row("A", lat=-91.0)])
    with pytest.raises(SiteFomError, match="lat_deg"):
        load_sites(path)


def test_empty_and_duplicate_site_id(tmp_path: Path) -> None:
    blank = _row("A")
    blank["site_id"] = "  "
    path = _write_csv(tmp_path / "blank.csv", [blank])
    with pytest.raises(SiteFomError, match="site_id is empty"):
        load_sites(path)

    path = _write_csv(tmp_path / "dup.csv", [_row("A"), _row("A", slope=2.0)])
    with pytest.raises(SiteFomError, match="duplicate site_id"):
        load_sites(path)


def test_unit_interval_boundaries_accepted(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "sites.csv",
        [_row("LO", rf=0.0, starship=0.0), _row("HI", rf=1.0, starship=1.0)],
    )
    sites = load_sites(path)
    assert [site.site_id for site in sites] == ["LO", "HI"]


def test_constant_criterion_normalizes_to_one(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "sites.csv",
        [_row("B", slope=4.0, rf=0.2), _row("A", slope=4.0, rf=0.8)],
    )
    ranked = rank_sites(load_sites(path))
    assert ranked[0].normalized["mean_slope_deg"] == 1.0
    assert ranked[1].normalized["mean_slope_deg"] == 1.0
    assert ranked[0].site.site_id == "A"


def test_tie_break_by_site_id(tmp_path: Path) -> None:
    identical = dict(slope=3.0, roughness=0.4, rf=0.5, starship=0.5)
    path = _write_csv(
        tmp_path / "sites.csv",
        [_row("SITE_Z", **identical), _row("SITE_M", **identical), _row("SITE_A", **identical)],
    )
    ranked = rank_sites(load_sites(path))
    assert _ids(ranked) == ["SITE_A", "SITE_M", "SITE_Z"]
    assert ranked[0].fom == ranked[1].fom == ranked[2].fom


def test_cli_fixture_markdown_order() -> None:
    result = _run_cli(["--input", str(FIXTURE_CSV.relative_to(REPO_ROOT))])
    assert result.returncode == 0, result.stderr
    assert _markdown_site_order(result.stdout) == DEFAULT_FIXTURE_ORDER
    assert "PLACEHOLDER_SITE_A" in result.stdout
    assert "Normalized weights" in result.stdout


def test_cli_output_csv(tmp_path: Path) -> None:
    out = tmp_path / "ranked.csv"
    result = _run_cli(
        [
            "--input",
            str(FIXTURE_CSV),
            "--output-csv",
            str(out),
        ]
    )
    assert result.returncode == 0, result.stderr
    assert out.is_file()
    with out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["site_id"] for row in rows] == DEFAULT_FIXTURE_ORDER
    assert rows[0]["rank"] == "1"


def test_cli_weights_json_and_flag_precedence(tmp_path: Path) -> None:
    weights_path = tmp_path / "weights.json"
    weights_path.write_text(
        json.dumps(
            {
                "rf_quiet_proxy": 0.0,
                "mean_slope_deg": 0.0,
                "roughness_m": 0.0,
                "starship_access_score": 1.0,
            }
        ),
        encoding="utf-8",
    )
    json_only = _run_cli(
        ["--input", str(FIXTURE_CSV), "--weights-json", str(weights_path)]
    )
    assert json_only.returncode == 0, json_only.stderr
    assert _markdown_site_order(json_only.stdout)[0] == "PLACEHOLDER_SITE_B"

    flagged = _run_cli(
        [
            "--input",
            str(FIXTURE_CSV),
            "--weights-json",
            str(weights_path),
            "--weight-mean-slope-deg",
            "1.0",
            "--weight-starship-access-score",
            "0.0",
        ]
    )
    assert flagged.returncode == 0, flagged.stderr
    assert _markdown_site_order(flagged.stdout)[0] == "PLACEHOLDER_SITE_A"
    assert _markdown_site_order(flagged.stdout)[1] == "PLACEHOLDER_SITE_C"


def test_cli_invalid_input_exits_nonzero(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text("site_id\nA\n", encoding="utf-8")
    result = _run_cli(["--input", str(path)])
    assert result.returncode == 1
    assert "error:" in result.stderr
    assert result.stdout == ""


def test_main_returns_zero_on_fixture() -> None:
    assert main(["--input", str(FIXTURE_CSV)]) == 0


def test_rank_sites_rejects_empty_list() -> None:
    with pytest.raises(SiteFomError, match="no sites to rank"):
        rank_sites([])


def test_partial_weight_override_keeps_other_defaults() -> None:
    weights = resolve_weights(cli_overrides={"rf_quiet_proxy": 0.80})
    assert math.isclose(sum(weights.values()), 1.00, rel_tol=0.0, abs_tol=1e-12)
    assert weights["rf_quiet_proxy"] > weights["mean_slope_deg"]
