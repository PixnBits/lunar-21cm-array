"""Offline checks for the Pauli LROC NAC stereo DEM pilot.

The renderer reads committed tables only. These tests do not open the DEM,
the network, or the ASP environment.
"""

from __future__ import annotations

import ast
import csv
import http.client
import io
import json
import os
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path

import pytest

import sim.pauli_nac_pilot as pilot

ROOT = pilot.repo_root()
NEW_OUTPUTS = {
    pilot.RESULTS_CSV_REL.as_posix(),
    pilot.RESULTS_MD_REL.as_posix(),
    pilot.DOC_REL.as_posix(),
}
PIPELINE = ROOT / "scripts" / "pauli_nac_stereo_pipeline.sh"
ALIGNED_DEM = (
    "/mnt/common/projects/lunar-21cm-array-data/pauli-nac/run1/dem_aligned/pauli_nac_3m_aligned-DEM.tif"
)
DEM_SHA256 = "be9b67d5ca50f70ec161973745868853b9195166161c8d3fef6291c4f796efc8"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
RASTER_SUFFIXES = {".tif", ".tiff", ".cub", ".img"}


def _forbid_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("network used")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(urllib.request, "build_opener", boom)
    monkeypatch.setattr(http.client, "HTTPSConnection", boom)
    monkeypatch.setattr(http.client, "HTTPConnection", boom)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def _pilot_index() -> dict[tuple[str, str, str], dict[str, str]]:
    indexed: dict[tuple[str, str, str], dict[str, str]] = {}
    for row in _read_csv(ROOT / pilot.PILOT_REL):
        indexed[(row["section"], row["disk_id"], row["quantity"])] = row
    return indexed


def _one(rows: list[dict[str, str]], site_id: str) -> dict[str, str]:
    found = [row for row in rows if row["site_id"] == site_id]
    assert len(found) == 1
    return found[0]


def _record_hashes(root: Path) -> dict[str, bytes]:
    recorded: dict[str, bytes] = {}
    for folder in ("data", "docs", "results"):
        for path in (root / folder).rglob("*"):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(root).as_posix()
            if relative in NEW_OUTPUTS or path.suffix.lower() not in {".csv", ".md", ".json"}:
                continue
            recorded[relative] = path.read_bytes()
    recorded["pyproject.toml"] = (root / "pyproject.toml").read_bytes()
    recorded["docs/decision-log.md"] = (root / "docs" / "decision-log.md").read_bytes()
    return recorded


def _sha_values(node: object) -> list[str]:
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "sha256":
                found.append(str(value))
            else:
                found.extend(_sha_values(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_sha_values(item))
    return found


def test_offline_regeneration_is_byte_identical(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _forbid_network(monkeypatch)
    before = _record_hashes(ROOT)
    first = pilot.pilot_texts(ROOT)
    second = pilot.pilot_texts(ROOT)
    assert first == second
    assert set(first) == NEW_OUTPUTS
    renderer = (ROOT / "sim" / "pauli_nac_pilot.py").read_text(encoding="utf-8")
    assert "/mnt/common" not in renderer
    for text in first.values():
        assert text.endswith("\n")
        assert "\r" not in text

    isolated = tmp_path / "repo"
    for relative in (pilot.PILOT_REL, pilot.MANIFEST_REL, pilot.ACCESS_REL, pilot.FOM_REL):
        destination = isolated / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, destination)
    assert pilot.pilot_texts(isolated) == first

    err = io.StringIO()
    assert pilot.main(["--write-doc"], stderr=err, root=ROOT) == 0
    assert pilot.main(["--write-doc"], stderr=err, root=ROOT) == 0
    assert err.getvalue() == ""
    for relative, text in first.items():
        assert (ROOT / relative).read_bytes() == text.encode("utf-8")
    assert _record_hashes(ROOT) == before

    doc = first[pilot.DOC_REL.as_posix()]
    for phrase in (
        pilot.RANKING_NOTE,
        "3,144",
        "2,633",
        "2.09 m",
        "1.58 m",
        "20.19 m",
        "100.00%",
        "99.59%",
        "99.83%",
        "1.30 m",
        "24.2 s",
        "17.7 s",
        "superseded",
        "not the runtime of the corrected DEM",
        "6.958905",
        "3.393049",
        "0.415174",
        "14.806323",
        "ray-intersection discrepancy",
        "in-sample",
        "inverse transform",
        "1461.0 m",
        "1.31 m",
        "2.31 m",
        "cannot resolve individual 0.5–2.0 m landing-leg boulders",
        "NASA Ames Stereo Pipeline 3.8.0",
        "2026.12.07",
        "3.12.2",
        "3.13.18",
        DEM_SHA256,
        "-500.00 m east and 250.00 m north",
        "decameter-to-sub-decameter",
        "M1431899466LE",
        "M1431913497RE",
    ):
        assert phrase in doc
    assert "results/site_fom_v3.csv" in doc
    assert "stereo vertical uncertainty" not in doc
    assert first[pilot.RESULTS_MD_REL.as_posix()].count(pilot.RANKING_NOTE) >= 2
    assert "99.59%" in first[pilot.RESULTS_MD_REL.as_posix()]
    assert "not the runtime of the corrected DEM" in first[pilot.RESULTS_MD_REL.as_posix()]


def test_manifest_schema_versions_and_untracked_rasters() -> None:
    manifest = json.loads((ROOT / pilot.MANIFEST_REL).read_text(encoding="utf-8"))
    assert manifest["schema"] == "pauli_nac_manifest_v1"
    assert manifest["dec012_ranking_modified"] is False
    assert manifest["ranking_note"] == pilot.RANKING_NOTE
    assert manifest["external_run_dir"] == "/mnt/common/projects/lunar-21cm-array-data/pauli-nac/run1"
    software = manifest["software"]
    assert software["asp"]["version"] == "3.8.0"
    assert software["asp"]["build_id"] == "25b02489d"
    assert software["asp"]["build_date"] == "2026-12-19"
    assert software["asp"]["vision_workbench"] == "3.8.0"
    assert software["isis"]["version"] == "2026.12.07"
    assert software["isis"]["build"] == "ngt3.8.0_linux_64_1"
    assert software["gdal"] == "3.12.2"
    assert software["python"] == "3.13.18"
    aligned = manifest["outputs"]["aligned_dem"]
    assert aligned["path"] == ALIGNED_DEM
    assert aligned["sha256"] == DEM_SHA256
    hashes = _sha_values(manifest)
    assert len(hashes) == 10
    assert all(SHA256_RE.fullmatch(value) for value in hashes)
    assert {
        "6f76a7d645e3620583222c7ed8850750007a2b8ef5a184ad002197c0af4158b2",
        "f9cdf047cee32a56f6d63f133556abdf34a12d8c1245e9094758fcab15089891",
        "744f3825bcf46b9aadafe43028fddde0cfcf706c8065c14d96bf6bd6f1379b62",
        "d1164b5b55dc55bd847edf993db96693e1e3ab329095e0d30f8adb8521aa5f1d",
        DEM_SHA256,
    }.issubset(hashes)
    assert manifest["inputs"]["lola_rdr_csv"]["source_table_name"].startswith("LolaRDR_")
    assert "total_runtime_s" not in manifest
    original = manifest["original_run"]
    assert original["total_runtime_s"] == 1008
    assert original["total_runtime_class"] == "measured"
    assert "superseded" in original["note"]
    assert [(stage["stage"], stage["seconds"], stage["note"]) for stage in original["stages"]] == [
        (1, 610, ""),
        (2, 61, ""),
        (3, 54, ""),
        (4, 238, ""),
        (5, 13, ""),
        (6, 16, "superseded"),
        (7, 16, "superseded"),
    ]
    corrected = manifest["corrected_alignment"]
    assert [stage["seconds_1dp"] for stage in corrected["stages"]] == ["24.2", "17.7"]
    for stage in corrected["stages"]:
        assert stage["value_class"] == "calculated"
        assert stage["timestamp_class"] == "measured"
        assert pilot.duration_seconds(stage["birth"], stage["end"]) == stage["seconds"]

    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    for name in tracked.split(b"\0"):
        if not name:
            continue
        assert Path(name.decode()).suffix.lower() not in RASTER_SUFFIXES
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or not path.is_file():
            continue
        assert path.suffix.lower() not in RASTER_SUFFIXES


def test_metrics_stay_consistent_with_the_v3_pauli_tables() -> None:
    index = _pilot_index()
    access = _one(_read_csv(ROOT / pilot.ACCESS_REL), "PAULI")
    fom = _one(_read_csv(ROOT / pilot.FOM_REL), "PAULI")

    def value(section: str, disk_id: str, quantity: str) -> str:
        return index[(section, disk_id, quantity)]["value"]

    assert fom["variant_a_rank"] == "1"
    assert access["terrain_access_score"] == access["foot5_access_5"] == fom["terrain_access_score"]
    assert (value("disk", "sldem_best", "east_m"), value("disk", "sldem_best", "north_m")) == (
        access["foot5_east_m"],
        access["foot5_north_m"],
    )
    assert (value("disk", "centred", "east_m"), value("disk", "centred", "north_m")) == ("0.00", "0.00")
    assert (value("disk", "kaguya_best", "east_m"), value("disk", "kaguya_best", "north_m")) == ("750.00", "250.00")
    assert (value("disk", "nac_best", "east_m"), value("disk", "nac_best", "north_m")) == ("-500.00", "250.00")
    for disk_id in pilot.DISK_ORDER:
        assert value("disk", disk_id, "access_5") == pilot.rounded_pair_mean(
            value("disk", disk_id, "slope_score_5"),
            value("disk", disk_id, "rough_score"),
        )
    for region in ("overall", "r500", "r1000", "r1500", "r2000"):
        posted = int(value("coverage", region, "posted_pixel_count"))
        off = int(value("coverage", region, "off_raster_grid_count"))
        valid = int(value("coverage", region, "valid_count"))
        assert value("coverage", region, "posted_fraction") == f"{valid / posted:.8f}"
        assert int(value("coverage", region, "full_area_count")) == posted + off
        assert value("coverage", region, "full_area_fraction") == f"{valid / (posted + off):.8f}"
    assert value("coverage", "r1500", "full_area_fraction") == "0.99592538"
    assert value("raster", "", "east_edge_center_m") == "1461.0"
    assert value("kaguya", "kaguya_best", "mean_slope_deg") == "6.958905"
    assert value("kaguya", "kaguya_best", "roughness_m") == "3.393049"
    assert value("kaguya", "kaguya_best", "access_5") == "0.415174"
    assert value("kaguya", "kaguya_best", "slope_baseline_ns_m") == "14.806323"
    assert value("pc_align", "", "n_overlap") == "2633"
    assert value("pc_align", "", "pre_p50_m") == "2.08519"
    assert value("pc_align", "", "post_p50_m") == "1.57916"
    assert value("pc_align", "", "ned_magnitude_m") == "20.191676"
    assert value("bundle_adjust", "", "triangulated_control_points") == "3144"
    assert value("bundle_adjust", "", "final_outlier_observations_removed") == "0"
    assert value("intersection_error", "r1500", "mean_m") == "1.301538"
    assert value("intersection_error", "r1500", "p50_m") == "1.314453"
    assert value("intersection_error", "r1500", "p99_m") == "2.305664"

    rendered = pilot.pilot_texts(ROOT)[pilot.RESULTS_CSV_REL.as_posix()]
    rows = list(csv.DictReader(io.StringIO(rendered)))
    derived = {(row["section"], row["disk_id"], row["quantity"]): row["value"] for row in rows}
    assert derived[("sldem", "", "equator_m_per_px")] == "59.2253"
    assert derived[("sldem", "", "terrain_access_score")] == access["terrain_access_score"]
    assert derived[("fom", "", "variant_a_rank")] == "1"
    assert derived[("fom", "", "variant_a_fom")] == fom["variant_a_fom"]
    assert derived[("comparison", "centred", "delta_mean_slope_deg")] == pilot.sub_fmt(
        value("disk", "centred", "mean_slope_deg"), access["centred_mean_slope_deg"], 6
    )
    assert derived[("comparison", "sldem_best", "delta_roughness_m")] == pilot.sub_fmt(
        value("disk", "sldem_best", "roughness_m"), access["foot5_roughness_m"], 6
    )
    assert derived[("comparison", "nac_best", "shift_east_m")] == "-250.00"
    assert derived[("comparison", "nac_best", "shift_north_m")] == "-500.00"
    assert derived[("comparison", "nac_best", "shift_distance_m")] == "559.02"
    assert derived[("comparison", "kaguya_best", "delta_mean_slope_deg")] == pilot.sub_fmt(
        value("disk", "kaguya_best", "mean_slope_deg"), value("kaguya", "kaguya_best", "mean_slope_deg"), 6
    )
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "dependencies = []" in pyproject


def test_pipeline_script_pins_reference_before_source() -> None:
    script = PIPELINE.read_text(encoding="utf-8")
    assert os.access(PIPELINE, os.X_OK)
    for needle in (
        "NASA Ames Stereo Pipeline 3.8.0",
        "Build ID 25b02489d",
        "Build date 2026-12-19",
        "Vision Workbench 3.8.0",
        "ISIS 2026.12.07 (ngt3.8.0_linux_64_1)",
        "GDAL 3.12.2",
        "Python 3.13.18",
        'lronac2mosaic.py --spiceinit-options="web=yes" -t 16',
        "bundle_adjust",
        "--datum D_MOON",
        "parallel_stereo",
        "--stereo-algorithm asp_mgm",
        "--alignment-method none",
        "pc_align",
        "--max-displacement 100",
        "--save-inv-transformed-reference-points",
        "pauli_lola_rdr.csv",
    ):
        assert needle in script
    export_at = script.index("export MAMBA_ROOT_PREFIX=/mnt/common/projects/lunar-21cm-array-data/asp-env/root")
    assert export_at < script.index('"$ASP_MAMBA" run')
    assert 'cd "$WORK"' in script
    mapproject = script[script.index("asp mapproject") : script.index("asp parallel_stereo")]
    assert mapproject.count('"$LEFT"') == 1
    assert mapproject.count('"$RIGHT"') == 1
    assert "--threads 16" in mapproject
    assert '"$LEFT" "$LEFT"' not in script
    pc_align = script[script.index("asp pc_align") :]
    assert pc_align.index('"$WORK/stereo/run-PC.tif"') < pc_align.index('"$LOLA"')
    assert script.index("pauli_lola_rdr.csv") < script.index("asp pc_align")


def test_renderer_and_tests_stay_on_the_stdlib() -> None:
    for relative in ("sim/pauli_nac_pilot.py", "tests/test_pauli_nac_pilot.py"):
        tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
        modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".", 1)[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".", 1)[0])
        assert modules.isdisjoint({"numpy", "osgeo"})
