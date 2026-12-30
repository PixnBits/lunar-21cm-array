"""Adopted DEC-003 ranking: reproduction, option (c) agreement, and the screen."""

from __future__ import annotations

import csv
from pathlib import Path

from sim.adopted_ranking import main, write_adopted_ranking
from sim.extract_sites import rf_quiet_proxy_from_theta, starship_access_score, theta_sub_earth_deg

REPO_ROOT = Path(__file__).resolve().parents[1]
SITES_CSV = REPO_ROOT / "data" / "candidate_sites_v1.csv"
FLAGS_CSV = REPO_ROOT / "data" / "magnetic_flags_v2.csv"
OPTIONS_CSV = REPO_ROOT / "results" / "rf_options_v2.csv"
ADOPTED_CSV = REPO_ROOT / "results" / "ranking_adopted.csv"
ADOPTED_MD = REPO_ROOT / "results" / "ranking_adopted.md"


def _write_pair(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def test_committed_adopted_ranking_matches_regeneration(tmp_path: Path) -> None:
    csv_path = tmp_path / "ranking_adopted.csv"
    md_path = tmp_path / "ranking_adopted.md"
    write_adopted_ranking(
        sites_path=SITES_CSV,
        flags_path=FLAGS_CSV,
        output_csv=csv_path,
        output_md=md_path,
    )
    assert csv_path.read_text(encoding="utf-8") == ADOPTED_CSV.read_text(encoding="utf-8")
    assert md_path.read_text(encoding="utf-8") == ADOPTED_MD.read_text(encoding="utf-8")
    text = md_path.read_text(encoding="utf-8")
    assert "Screened out: none." in text
    assert "one third of the weight" in text
    assert "not_identified does not establish a weak field" in text


def test_ranks_and_fom_match_option_c_and_flags() -> None:
    with ADOPTED_CSV.open(newline="", encoding="utf-8") as handle:
        adopted = list(csv.DictReader(handle))
    with OPTIONS_CSV.open(newline="", encoding="utf-8") as handle:
        options = {row["site_id"]: row for row in csv.DictReader(handle)}
    with FLAGS_CSV.open(newline="", encoding="utf-8") as handle:
        flags = {row["site_id"]: row["magnetic_flag"] for row in csv.DictReader(handle)}
    assert len(adopted) == 13
    assert [row["site_id"] for row in adopted] == [
        row["site_id"]
        for row in sorted(options.values(), key=lambda item: int(item["screened_rank"]))
    ]
    for row in adopted:
        source = options[row["site_id"]]
        assert row["rank"] == source["screened_rank"]
        assert row["fom"] == source["screened_fom"]
        assert row["magnetic_flag"] == flags[row["site_id"]]


def test_a_site_below_115_deg_is_excluded_and_reported(tmp_path: Path) -> None:
    outside_theta = theta_sub_earth_deg(0.0, 100.0)
    assert outside_theta < 115.0
    site_fields = [
        "site_id",
        "lat_deg",
        "lon_deg",
        "mean_slope_deg",
        "roughness_m",
        "rf_quiet_proxy",
        "starship_access_score",
    ]
    sites = [
        {
            "site_id": "KEPT",
            "lat_deg": "0",
            "lon_deg": "180",
            "mean_slope_deg": "1",
            "roughness_m": "1",
            "rf_quiet_proxy": f"{rf_quiet_proxy_from_theta(theta_sub_earth_deg(0.0, 180.0)):.4f}",
            "starship_access_score": f"{starship_access_score(0.0):.4f}",
        },
        {
            "site_id": "OUTSIDE",
            "lat_deg": "0",
            "lon_deg": "100",
            "mean_slope_deg": "1",
            "roughness_m": "1",
            "rf_quiet_proxy": f"{rf_quiet_proxy_from_theta(outside_theta):.4f}",
            "starship_access_score": f"{starship_access_score(0.0):.4f}",
        },
    ]
    flag_rows = [
        {
            "site_id": site_id,
            "magnetic_flag": "not_identified",
            "note": "Not named in the reviewed passages.",
            "source": "synthetic",
        }
        for site_id in ("KEPT", "OUTSIDE")
    ]
    sites_path = tmp_path / "sites.csv"
    flags_path = tmp_path / "flags.csv"
    _write_pair(sites_path, sites, site_fields)
    _write_pair(
        flags_path,
        flag_rows,
        ["site_id", "magnetic_flag", "note", "source"],
    )
    out_csv = tmp_path / "adopted.csv"
    out_md = tmp_path / "adopted.md"
    write_adopted_ranking(
        sites_path=sites_path,
        flags_path=flags_path,
        output_csv=out_csv,
        output_md=out_md,
    )
    with out_csv.open(newline="", encoding="utf-8") as handle:
        ranked_ids = [row["site_id"] for row in csv.DictReader(handle)]
    assert ranked_ids == ["KEPT"]
    text = out_md.read_text(encoding="utf-8")
    assert "OUTSIDE" in text.split("Screened out:", 1)[1]
    assert "Screened out: none." not in text


def test_invalid_input_exits_nonzero(tmp_path: Path, capsys) -> None:
    code = main(
        [
            "--sites",
            str(tmp_path / "missing.csv"),
            "--flags",
            str(FLAGS_CSV),
            "--output-csv",
            str(tmp_path / "out.csv"),
            "--output-md",
            str(tmp_path / "out.md"),
        ]
    )
    assert code == 1
    assert "not found" in capsys.readouterr().err
