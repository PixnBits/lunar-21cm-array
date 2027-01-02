"""Offline renderer for the Pauli LROC NAC stereo DEM pilot.

Reads the committed pilot table, the manifest, data/site_access_v3.csv, and
results/site_fom_v3.csv. Writes the results table and the pilot note. It does
not open the network or any path outside this repository. The DEM stays in
the external run directory named in the manifest.

DEC-012 Variant A remains the ranking of record. This module does not edit
that ranking, docs/decision-log.md, or results/site_fom_v3.*.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from decimal import Decimal, ROUND_HALF_EVEN
from io import StringIO
from pathlib import Path
from typing import Mapping, Sequence, TextIO

from sim.pauli_nac_integrity import write_bytes_atomic
from sim.site_fom_v3 import SiteFomV3Error, rounded_access

PILOT_REL = Path("data/pauli_nac_pilot_v1.csv")
MANIFEST_REL = Path("data/pauli_nac_manifest_v1.json")
ACCESS_REL = Path("data/site_access_v3.csv")
FOM_REL = Path("results/site_fom_v3.csv")
RESULTS_CSV_REL = Path("results/pauli_nac_pilot_v1.csv")
RESULTS_MD_REL = Path("results/pauli_nac_pilot_v1.md")
DOC_REL = Path("docs/pauli-nac-pilot-v1.md")

RANKING_NOTE = "DEC-012 Variant A ranking of record is unchanged."
RESULTS_FIELDS = (
    "section",
    "disk_id",
    "quantity",
    "value",
    "unit",
    "value_class",
    "source",
)
DISK_ORDER = ("centred", "nac_best", "sldem_best", "kaguya_best")
DISK_TITLE = {
    "centred": "The centred disk",
    "nac_best": "The NAC-selected disk",
    "sldem_best": "The disk at the SLDEM2015 v3 selected centre",
    "kaguya_best": "The disk at the Kaguya TC v1 selected centre",
}
KAGUYA_SOURCE = "results/kaguya_tc_comparison_v1.csv"
USGS_KERNEL_PREFIX = "https://asc-isisdata.s3.us-west-2.amazonaws.com/usgs_data/lro/kernels"
REFETCHED_KERNELS = {
    "moon_080317.tf": f"{USGS_KERNEL_PREFIX}/pck/moon_080317.tf",
    "moon_assoc_me.tf": f"{USGS_KERNEL_PREFIX}/pck/moon_assoc_me.tf",
    "moon_pa_de421_1900-2050.bpc": f"{USGS_KERNEL_PREFIX}/tspk/moon_pa_de421_1900-2050.bpc",
    "de421.bsp": f"{USGS_KERNEL_PREFIX}/tspk/de421.bsp",
    "soc31_2023055_2023056_v01.bc": f"{USGS_KERNEL_PREFIX}/ck/soc31_2023055_2023056_v01.bc",
    "moc42r_2023031_2023060_v01.bc": f"{USGS_KERNEL_PREFIX}/ck/moc42r_2023031_2023060_v01.bc",
    "fdf29r_2023032_2023060_v01.bsp": f"{USGS_KERNEL_PREFIX}/spk/fdf29r_2023032_2023060_v01.bsp",
}
SINGLE_PART_ETAG = (
    "moon_080317.tf",
    "moon_assoc_me.tf",
    "moon_pa_de421_1900-2050.bpc",
    "soc31_2023055_2023056_v01.bc",
    "fdf29r_2023032_2023060_v01.bsp",
)
MULTIPART_ETAG = ("de421.bsp", "moc42r_2023031_2023060_v01.bc")
CUBE_KERNELS_GROUP = (
    "moon_pa_de421_1900-2050.bpc",
    "de421.bsp",
    "soc31_2023055_2023056_v01.bc",
    "moc42r_2023031_2023060_v01.bc",
    "lro_frames_2014049_v01.tf",
    "fdf29r_2023032_2023060_v01.bsp",
    "ldem_128ppd_Mar2011_clon180_radius_pad.cub",
)
CUBE_SPICEINIT_HISTORY = ("pck00009.tpc", "moon_080317.tf", "moon_assoc_me.tf")
LOG_AND_PRINT_ONLY = (
    "naif0012.tls",
    "lro_lroc_v20.ti",
    "lro_clkcor_2026307_v00.tsc",
    "lro_instrumentAddendum_v05.ti",
)


class PauliNacError(RuntimeError):
    """The committed pilot tables are missing or inconsistent."""


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def sub_fmt(left: str, right: str, digits: int) -> str:
    """left - right, rounded half-even."""
    delta = Decimal(left) - Decimal(right)
    quant = Decimal(1).scaleb(-digits)
    rounded = delta.quantize(quant, rounding=ROUND_HALF_EVEN)
    return f"{rounded:.{digits}f}"


def hypot_fmt(east_m: str, north_m: str, digits: int = 2) -> str:
    return f"{math.hypot(float(Decimal(east_m)), float(Decimal(north_m))):.{digits}f}"


def rounded_pair_mean(slope_score: str, rough_score: str) -> str:
    """Mean of two 6-decimal scores, formatted as in sim/site_fom_v3._round_float."""
    return f"{(float(slope_score) + float(rough_score)) / 2.0:.6f}"


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def _load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _index_pilot(rows: Sequence[Mapping[str, str]]) -> dict[tuple[str, str, str], Mapping[str, str]]:
    indexed: dict[tuple[str, str, str], Mapping[str, str]] = {}
    for row in rows:
        indexed[(row["section"], row["disk_id"], row["quantity"])] = row
    return indexed


def _val(index: Mapping[tuple[str, str, str], Mapping[str, str]], section: str, disk_id: str, quantity: str) -> str:
    try:
        return index[(section, disk_id, quantity)]["value"]
    except KeyError as exc:
        raise PauliNacError(f"missing pilot value {section}/{disk_id}/{quantity}") from exc


def _one(rows: Sequence[Mapping[str, str]], site_id: str, label: str) -> Mapping[str, str]:
    found = [row for row in rows if row["site_id"] == site_id]
    if len(found) != 1:
        raise PauliNacError(f"{label} has {len(found)} rows for {site_id}")
    return found[0]


def _commas(token: str) -> str:
    return f"{int(token):,}"


def _pct2(fraction: str) -> str:
    return f"{100.0 * float(fraction):.2f}"


def _m2(token: str) -> str:
    return f"{float(token):.2f}"


def _csv_text(rows: Sequence[Mapping[str, str]]) -> str:
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=RESULTS_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({field: row[field] for field in RESULTS_FIELDS})
    return buffer.getvalue()


def _md_table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in body:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _stamp_ns(stamp: str) -> int:
    _date, clock, _zone = stamp.split()
    hours, minutes, seconds = clock.split(":")
    whole, frac = seconds.split(".")
    frac = (frac + "000000000")[:9]
    return ((int(hours) * 60 + int(minutes)) * 60 + int(whole)) * 1_000_000_000 + int(frac)


def duration_seconds(start: str, end: str) -> str:
    delta = _stamp_ns(end) - _stamp_ns(start)
    seconds, nanos = divmod(delta, 1_000_000_000)
    return f"{seconds}.{nanos:09d}"


def one_decimal(seconds: str) -> str:
    return str(Decimal(seconds).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN))


def _check_full_area(index: Mapping[tuple[str, str, str], Mapping[str, str]]) -> None:
    for region in ("overall", "r500", "r1000", "r1500", "r2000"):
        posted = int(_val(index, "coverage", region, "posted_pixel_count"))
        off = int(_val(index, "coverage", region, "off_raster_grid_count"))
        valid = int(_val(index, "coverage", region, "valid_count"))
        full = int(_val(index, "coverage", region, "full_area_count"))
        if full != posted + off:
            raise PauliNacError(f"{region} full-area count is not posted plus off-raster")
        if _val(index, "coverage", region, "posted_fraction") != f"{valid / posted:.8f}":
            raise PauliNacError(f"{region} posted fraction does not match the counts")
        if _val(index, "coverage", region, "full_area_fraction") != f"{valid / full:.8f}":
            raise PauliNacError(f"{region} full-area fraction does not match the counts")


def _check_runs(manifest: Mapping[str, object]) -> None:
    if "total_runtime_s" in manifest or "stage_runtimes_s" in manifest:
        raise PauliNacError("manifest still presents one runtime for the corrected DEM")
    original = manifest.get("original_run")
    corrected = manifest.get("corrected_alignment")
    if not isinstance(original, dict) or not isinstance(corrected, dict):
        raise PauliNacError("manifest is missing the original run or the corrected alignment")
    if original.get("total_runtime_s") != 1008 or original.get("total_runtime_class") != "measured":
        raise PauliNacError("original run total is not the measured 1008 s")
    note = str(original.get("note", ""))
    if "superseded" not in note or "not the runtime of the corrected DEM" not in note:
        raise PauliNacError("original run note does not mark stages 6-7 as superseded")
    stages = original.get("stages")
    expected = [(1, 610, ""), (2, 61, ""), (3, 54, ""), (4, 238, ""), (5, 13, ""), (6, 16, "superseded"), (7, 16, "superseded")]
    if not isinstance(stages, list):
        raise PauliNacError("original run stages are missing")
    found = [(stage.get("stage"), stage.get("seconds"), stage.get("note")) for stage in stages if isinstance(stage, dict)]
    if found != expected:
        raise PauliNacError(f"original run stages {found} differ from the driver log")
    corrected_note = str(corrected.get("note", ""))
    if "not the runtime of this product" not in corrected_note:
        raise PauliNacError("corrected alignment note still treats 1008 s as its runtime")
    corrected_stages = corrected.get("stages")
    if not isinstance(corrected_stages, list) or len(corrected_stages) != 2:
        raise PauliNacError("corrected alignment stages are missing")
    for stage, stage_number in zip(corrected_stages, (6, 7)):
        if not isinstance(stage, dict) or stage.get("stage") != stage_number:
            raise PauliNacError("corrected alignment stage order differs")
        seconds = duration_seconds(str(stage["birth"]), str(stage["end"]))
        if stage.get("seconds") != seconds or stage.get("value_class") != "calculated":
            raise PauliNacError(f"stage {stage_number} duration is not the timestamp difference")
        if stage.get("seconds_1dp") != one_decimal(seconds) or stage.get("timestamp_class") != "measured":
            raise PauliNacError(f"stage {stage_number} timestamp label differs")
    if int(original.get("mosaic_interest_point_fallbacks", 0)) != 2:
        raise PauliNacError("mosaic interest-point fallback count is not 2")
    if int(original.get("gdalio_invalid_latitude_count", 0)) < 1 or int(original.get("gdalio_reprojection_failed_count", 0)) < 1:
        raise PauliNacError("GdalIO message counts are missing")
    if int(original.get("spiceinit_web_yes_count", 0)) < 1:
        raise PauliNacError("spiceinit web=yes count is missing")
    block = original.get("superseded_pc_align")
    if not isinstance(block, dict):
        raise PauliNacError("original run does not record why stages 6-7 were superseded")
    expected_align = {
        "reference": "LOLA CSV",
        "source": "stereo point cloud",
        "max_displacement_m": "500",
        "translation_m": "1223.278",
        "maximum_displacement_m": "2067.5172",
        "maximum_displacement_1dp_m": "2067.5",
        "median_before_m": "63.8665",
        "median_after_m": "78.6238",
        "median_before_2dp_m": "63.87",
        "median_after_2dp_m": "78.62",
        "sampled_source_points": 100000,
        "value_class": "measured",
        "log_lines": "6184-6243",
    }
    for key, value in expected_align.items():
        if block.get(key) != value:
            raise PauliNacError(f"superseded pc_align {key} is {block.get(key)!r}")


def _score_text(value: float) -> str:
    return f"{value:.6f}"


def _rounded(label: str, mean_slope: str, roughness: str, limit: float) -> tuple[float, float, float, float]:
    try:
        return rounded_access(float(mean_slope), 0.0, float(roughness), limit)
    except SiteFomV3Error as exc:
        raise PauliNacError(f"{label} score recompute failed: {exc}") from exc


def _expect_scores(
    label: str,
    mean_slope: str,
    roughness: str,
    limit: float,
    slope_score: str,
    rough_score: str,
    access: str,
) -> None:
    """Recompute slope, roughness, and access with sim.site_fom_v3.rounded_access."""
    slope_r, _frac, rough_r, access_r = _rounded(label, mean_slope, roughness, limit)
    if _score_text(slope_r) != slope_score or _score_text(rough_r) != rough_score or _score_text(access_r) != access:
        raise PauliNacError(
            f"{label} scores at {limit:g} deg do not match rounded_access "
            f"from mean slope {mean_slope} and roughness {roughness}"
        )


def _check_disk_scores(index: Mapping[tuple[str, str, str], Mapping[str, str]], disk_id: str) -> None:
    mean_slope = _val(index, "disk", disk_id, "mean_slope_deg")
    roughness = _val(index, "disk", disk_id, "roughness_m")
    rough_score = _val(index, "disk", disk_id, "rough_score")
    for limit, slope_key, access_key in (
        (5.0, "slope_score_5", "access_5"),
        (10.0, "slope_score_10", "access_10"),
        (15.0, "slope_score_15", "access_15"),
    ):
        _expect_scores(
            f"disk {disk_id}",
            mean_slope,
            roughness,
            limit,
            _val(index, "disk", disk_id, slope_key),
            rough_score,
            _val(index, "disk", disk_id, access_key),
        )


def _check_kaguya_scores(index: Mapping[tuple[str, str, str], Mapping[str, str]]) -> None:
    _expect_scores(
        "kaguya kaguya_best",
        _val(index, "kaguya", "kaguya_best", "mean_slope_deg"),
        _val(index, "kaguya", "kaguya_best", "roughness_m"),
        5.0,
        _val(index, "kaguya", "kaguya_best", "slope_score_5"),
        _val(index, "kaguya", "kaguya_best", "rough_score"),
        _val(index, "kaguya", "kaguya_best", "access_5"),
    )


def _check_sldem_scores(access: Mapping[str, str]) -> None:
    for prefix in ("centred", "foot5"):
        mean_slope = access[f"{prefix}_mean_slope_deg"]
        roughness = access[f"{prefix}_roughness_m"]
        rough_score = access[f"{prefix}_rough_score"]
        _expect_scores(
            f"sldem {prefix}",
            mean_slope,
            roughness,
            5.0,
            access[f"{prefix}_slope_score"],
            rough_score,
            access[f"{prefix}_access_5"],
        )
        for limit, access_key in ((10.0, f"{prefix}_access_10"), (15.0, f"{prefix}_access_15")):
            _slope_r, _frac, rough_r, access_r = _rounded(f"sldem {prefix}", mean_slope, roughness, limit)
            if _score_text(rough_r) != rough_score or _score_text(access_r) != access[access_key]:
                raise PauliNacError(
                    f"sldem {prefix} access at {limit:g} deg does not match rounded_access "
                    f"from mean slope {mean_slope} and roughness {roughness}"
                )


def _kernel_index(spice: Mapping[str, object]) -> dict[str, Mapping[str, object]]:
    kernels = spice.get("local_kernels")
    if not isinstance(kernels, list):
        raise PauliNacError("spice.local_kernels is missing")
    by_name: dict[str, Mapping[str, object]] = {}
    for item in kernels:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise PauliNacError("spice kernel entry is missing a name")
        name = str(item["name"])
        if name in by_name:
            raise PauliNacError(f"duplicate spice kernel {name}")
        by_name[name] = item
    return by_name


def _check_spice(manifest: Mapping[str, object]) -> None:
    spice = manifest.get("spice")
    if not isinstance(spice, dict):
        raise PauliNacError("manifest is missing the SPICE section")
    invocation = spice.get("original_invocation")
    local = spice.get("local_configuration")
    if not isinstance(invocation, dict) or not isinstance(local, dict):
        raise PauliNacError("SPICE invocation record is incomplete")
    if invocation.get("web") != "yes" or invocation.get("shape") != "SYSTEM":
        raise PauliNacError("original spiceinit invocation is not web=yes and SHAPE=SYSTEM")
    if invocation.get("invocation_count") != 4 or invocation.get("value_class") != "measured":
        raise PauliNacError("original spiceinit count is not the measured 4")
    note = str(invocation.get("note", ""))
    if "not hashes" not in note:
        raise PauliNacError("SPICE note does not say the web-service bytes were not hashed")
    if local.get("web") != "no" or local.get("shape") != "user":
        raise PauliNacError("local spiceinit configuration is not web=no and shape=user")
    if spice.get("cube_kernels_group") != list(CUBE_KERNELS_GROUP):
        raise PauliNacError("cube Kernels group names differ from the retained labels")
    if spice.get("cube_spiceinit_history") != list(CUBE_SPICEINIT_HISTORY):
        raise PauliNacError("cube spiceinit history names differ")
    if spice.get("log_and_print_only") != list(LOG_AND_PRINT_ONLY):
        raise PauliNacError("log-only kernel names differ")
    by_name = _kernel_index(spice)
    expected = set(CUBE_KERNELS_GROUP) | set(CUBE_SPICEINIT_HISTORY) | set(LOG_AND_PRINT_ONLY)
    if set(by_name) != expected or len(by_name) != 14:
        raise PauliNacError("SPICE pin does not list the 14 recorded kernels")
    inputs = manifest.get("inputs")
    if not isinstance(inputs, dict) or not isinstance(inputs.get("coarse_dem"), dict):
        raise PauliNacError("coarse DEM entry is missing")
    coarse = inputs["coarse_dem"]
    assert isinstance(coarse, dict)
    for name, item in by_name.items():
        if item.get("sha256_class") != "calculated":
            raise PauliNacError(f"{name} SHA-256 is not labelled calculated")
        digest = item.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64:
            raise PauliNacError(f"{name} SHA-256 is missing")
    shape = by_name["ldem_128ppd_Mar2011_clon180_radius_pad.cub"]
    if shape.get("sha256") != coarse.get("sha256"):
        raise PauliNacError("shape model hash does not match the coarse DEM")
    for name, url in REFETCHED_KERNELS.items():
        if by_name[name].get("source_url") != url:
            raise PauliNacError(f"{name} source URL differs from the USGS ISIS archive")
    for name in expected - set(REFETCHED_KERNELS):
        if by_name[name].get("source_url") is not None:
            raise PauliNacError(f"{name} has a retrieval URL; none was recorded for that copy")
    for name in SINGLE_PART_ETAG:
        if by_name[name].get("etag_note") != "single_part_etag_matched_md5":
            raise PauliNacError(f"{name} ETag note is not the single-part MD5 match")
    for name in MULTIPART_ETAG:
        if by_name[name].get("etag_note") != "multipart_etag_is_not_md5":
            raise PauliNacError(f"{name} ETag note does not say the multipart ETag is not an MD5")
    note = spice.get("naif_pds_note")
    if not isinstance(note, str) or "does not independently confirm" not in note:
        raise PauliNacError("NAIF PDS provenance note is missing")
    if "checksum.tab" not in note:
        raise PauliNacError("NAIF PDS provenance note is missing the checksum table")
    for name, item in by_name.items():
        provenance = item.get("provenance")
        if not isinstance(provenance, str) or "does not independently confirm" not in provenance:
            raise PauliNacError(f"{name} provenance does not record the NAIF PDS comparison")


def _check_kaguya_citation(root: Path, manifest: Mapping[str, object]) -> None:
    section = manifest.get("kaguya_comparison")
    if not isinstance(section, dict):
        raise PauliNacError("kaguya comparison is missing")
    if section.get("source") != KAGUYA_SOURCE:
        raise PauliNacError("Kaguya comparison source is not the in-repo CSV")
    if section.get("sha256_class") != "calculated":
        raise PauliNacError("Kaguya comparison SHA-256 is not labelled calculated")
    path = root / KAGUYA_SOURCE
    if path.is_symlink() or not path.is_file():
        raise PauliNacError("in-repo Kaguya comparison CSV is missing")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != section.get("sha256"):
        raise PauliNacError("Kaguya comparison SHA-256 is not the calculated hash of the in-repo CSV")


def _load(root: Path) -> tuple[dict[tuple[str, str, str], Mapping[str, str]], dict[str, object], Mapping[str, str], Mapping[str, str]]:
    pilot_path = root / PILOT_REL
    manifest_path = root / MANIFEST_REL
    access_path = root / ACCESS_REL
    fom_path = root / FOM_REL
    for path in (pilot_path, manifest_path, access_path, fom_path):
        if not path.is_file():
            raise PauliNacError(f"missing {path.relative_to(root).as_posix()}")
    index = _index_pilot(_read_csv(pilot_path))
    manifest = _load_json(manifest_path)
    access = _one(_read_csv(access_path), "PAULI", "data/site_access_v3.csv")
    fom = _one(_read_csv(fom_path), "PAULI", "results/site_fom_v3.csv")
    if manifest.get("schema") != "pauli_nac_manifest_v1":
        raise PauliNacError("manifest schema is not pauli_nac_manifest_v1")
    if manifest.get("dec012_ranking_modified") is not False:
        raise PauliNacError("manifest does not keep DEC-012 unchanged")
    if manifest.get("ranking_note") != RANKING_NOTE:
        raise PauliNacError("manifest ranking note differs")
    if _val(index, "disk", "sldem_best", "east_m") != access["foot5_east_m"]:
        raise PauliNacError("NAC table SLDEM centre east does not match site_access foot5")
    if _val(index, "disk", "sldem_best", "north_m") != access["foot5_north_m"]:
        raise PauliNacError("NAC table SLDEM centre north does not match site_access foot5")
    if access["terrain_access_score"] != access["foot5_access_5"] or access["terrain_access_score"] != fom["terrain_access_score"]:
        raise PauliNacError("Pauli terrain access is not consistent across the v3 tables")
    if fom["variant_a_rank"] != "1":
        raise PauliNacError("Pauli is not variant A rank 1 in results/site_fom_v3.csv")
    for disk_id in DISK_ORDER:
        _check_disk_scores(index, disk_id)
    _check_kaguya_scores(index)
    _check_sldem_scores(access)
    if (_val(index, "disk", "kaguya_best", "east_m"), _val(index, "disk", "kaguya_best", "north_m")) != ("750.00", "250.00"):
        raise PauliNacError("Kaguya comparison centre is not +750 m east and +250 m north")
    if (_val(index, "disk", "centred", "east_m"), _val(index, "disk", "centred", "north_m")) != ("0.00", "0.00"):
        raise PauliNacError("centred disk is not at the origin")
    _check_full_area(index)
    _check_runs(manifest)
    _check_spice(manifest)
    _check_kaguya_citation(root, manifest)
    if (_val(index, "kaguya", "kaguya_best", "east_m"), _val(index, "kaguya", "kaguya_best", "north_m")) != ("750.00", "250.00"):
        raise PauliNacError("Kaguya snapshot centre is not +750 m east and +250 m north")
    return index, manifest, access, fom


def _row(section: str, disk_id: str, quantity: str, value: str, unit: str, value_class: str, source: str) -> dict[str, str]:
    return {
        "section": section,
        "disk_id": disk_id,
        "quantity": quantity,
        "value": value,
        "unit": unit,
        "value_class": value_class,
        "source": source,
    }


def _result_rows(
    index: Mapping[tuple[str, str, str], Mapping[str, str]],
    access: Mapping[str, str],
    fom: Mapping[str, str],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for (section, disk_id, quantity), source_row in index.items():
        rows.append(
            _row(section, disk_id, quantity, source_row["value"], source_row["unit"], source_row["value_class"], PILOT_REL.as_posix())
        )
    copies = (
        ("sldem", "centred", "mean_slope_deg", access["centred_mean_slope_deg"], "deg"),
        ("sldem", "centred", "roughness_m", access["centred_roughness_m"], "m"),
        ("sldem", "centred", "access_5", access["centred_access_5"], "1"),
        ("sldem", "centred", "pixel_count", access["centred_pixel_count"], "pixel"),
        ("sldem", "sldem_best", "mean_slope_deg", access["foot5_mean_slope_deg"], "deg"),
        ("sldem", "sldem_best", "roughness_m", access["foot5_roughness_m"], "m"),
        ("sldem", "sldem_best", "access_5", access["foot5_access_5"], "1"),
        ("sldem", "sldem_best", "pixel_count", access["foot5_pixel_count"], "pixel"),
        ("sldem", "sldem_best", "east_m", access["foot5_east_m"], "m"),
        ("sldem", "sldem_best", "north_m", access["foot5_north_m"], "m"),
        ("sldem", "", "terrain_access_score", access["terrain_access_score"], "1"),
        ("sldem", "", "slope_baseline_ns_m", access["slope_baseline_ns_m"], "m"),
        ("sldem", "", "slope_baseline_ew_m", access["slope_baseline_ew_m"], "m"),
        ("sldem", "", "tile_id", access["tile_id"], "1"),
        ("sldem", "", "equator_m_per_px", f"{(Decimal(access['slope_baseline_ns_m']) / 2):.4f}", "m"),
    )
    for section, disk_id, quantity, value, unit in copies:
        rows.append(_row(section, disk_id, quantity, value, unit, "calculated", ACCESS_REL.as_posix()))
    rows.append(_row("fom", "", "variant_a_rank", fom["variant_a_rank"], "1", "calculated", FOM_REL.as_posix()))
    rows.append(_row("fom", "", "variant_a_fom", fom["variant_a_fom"], "1", "calculated", FOM_REL.as_posix()))
    rows.append(_row("fom", "", "lat_deg", fom["lat_deg"], "deg", "published", FOM_REL.as_posix()))
    rows.append(_row("fom", "", "lon_deg", fom["lon_deg"], "deg", "published", FOM_REL.as_posix()))
    for disk_id, sldem_disk, slope_key, rough_key, access_key in (
        ("centred", "centred", "centred_mean_slope_deg", "centred_roughness_m", "centred_access_5"),
        ("sldem_best", "sldem_best", "foot5_mean_slope_deg", "foot5_roughness_m", "foot5_access_5"),
    ):
        rows.append(
            _row(
                "comparison",
                disk_id,
                "delta_mean_slope_deg",
                sub_fmt(_val(index, "disk", disk_id, "mean_slope_deg"), access[slope_key], 6),
                "deg",
                "calculated",
                "nac_minus_sldem",
            )
        )
        rows.append(
            _row(
                "comparison",
                disk_id,
                "delta_roughness_m",
                sub_fmt(_val(index, "disk", disk_id, "roughness_m"), access[rough_key], 6),
                "m",
                "calculated",
                "nac_minus_sldem",
            )
        )
        rows.append(
            _row(
                "comparison",
                disk_id,
                "delta_access_5",
                sub_fmt(_val(index, "disk", disk_id, "access_5"), access[access_key], 6),
                "1",
                "calculated",
                "nac_minus_sldem",
            )
        )
    shift_east = sub_fmt(_val(index, "disk", "nac_best", "east_m"), access["foot5_east_m"], 2)
    shift_north = sub_fmt(_val(index, "disk", "nac_best", "north_m"), access["foot5_north_m"], 2)
    rows.append(_row("comparison", "nac_best", "shift_east_m", shift_east, "m", "calculated", "nac_best_minus_sldem_best"))
    rows.append(_row("comparison", "nac_best", "shift_north_m", shift_north, "m", "calculated", "nac_best_minus_sldem_best"))
    rows.append(
        _row(
            "comparison",
            "nac_best",
            "shift_distance_m",
            hypot_fmt(shift_east, shift_north, 2),
            "m",
            "calculated",
            "nac_best_minus_sldem_best",
        )
    )
    for quantity, unit in (("mean_slope_deg", "deg"), ("roughness_m", "m"), ("access_5", "1")):
        rows.append(
            _row(
                "comparison",
                "kaguya_best",
                f"delta_{quantity}",
                sub_fmt(
                    _val(index, "disk", "kaguya_best", quantity),
                    _val(index, "kaguya", "kaguya_best", quantity),
                    6,
                ),
                unit,
                "calculated",
                "nac_minus_kaguya",
            )
        )
    return rows


def _lookup(rows: Sequence[Mapping[str, str]], section: str, disk_id: str, quantity: str) -> str:
    for row in rows:
        if row["section"] == section and row["disk_id"] == disk_id and row["quantity"] == quantity:
            return row["value"]
    raise PauliNacError(f"missing derived value {section}/{disk_id}/{quantity}")


def _disk_table(index: Mapping[tuple[str, str, str], Mapping[str, str]]) -> str:
    headers = (
        "disk",
        "east_m",
        "north_m",
        "mean_slope_deg",
        "p50_deg",
        "p90_deg",
        "p95_deg",
        "p99_deg",
        "max_deg",
        "frac_le_5",
        "frac_le_10",
        "frac_le_15",
        "roughness_m",
        "access_5",
        "access_10",
        "access_15",
    )
    body = []
    for disk_id in DISK_ORDER:
        body.append(
            (
                disk_id,
                _val(index, "disk", disk_id, "east_m"),
                _val(index, "disk", disk_id, "north_m"),
                _val(index, "disk", disk_id, "mean_slope_deg"),
                _val(index, "disk", disk_id, "slope_p50_deg"),
                _val(index, "disk", disk_id, "slope_p90_deg"),
                _val(index, "disk", disk_id, "slope_p95_deg"),
                _val(index, "disk", disk_id, "slope_p99_deg"),
                _val(index, "disk", disk_id, "slope_max_deg"),
                _val(index, "disk", disk_id, "frac_le_5"),
                _val(index, "disk", disk_id, "frac_le_10"),
                _val(index, "disk", disk_id, "frac_le_15"),
                _val(index, "disk", disk_id, "roughness_m"),
                _val(index, "disk", disk_id, "access_5"),
                _val(index, "disk", disk_id, "access_10"),
                _val(index, "disk", disk_id, "access_15"),
            )
        )
    return _md_table(headers, body)


def _highpass_table(index: Mapping[tuple[str, str, str], Mapping[str, str]]) -> str:
    headers = ("disk", "count", "rms_m", "p99_abs_m", "max_abs_m", "frac_gt_0_5_m", "frac_gt_1_0_m")
    body = []
    for disk_id in DISK_ORDER:
        body.append(
            (
                disk_id,
                _val(index, "disk", disk_id, "hp_count"),
                _val(index, "disk", disk_id, "hp_rms_m"),
                _val(index, "disk", disk_id, "hp_p99_abs_m"),
                _val(index, "disk", disk_id, "hp_max_abs_m"),
                _val(index, "disk", disk_id, "hp_frac_gt_0_5"),
                _val(index, "disk", disk_id, "hp_frac_gt_1_0"),
            )
        )
    return _md_table(headers, body)


def _disk_paragraph(index: Mapping[tuple[str, str, str], Mapping[str, str]], disk_id: str) -> str:
    def value(quantity: str) -> str:
        return _val(index, "disk", disk_id, quantity)

    posted = int(value("pixel_count"))
    valid_elev = int(value("valid_elev_count"))
    valid_slope = int(value("valid_slope_count"))
    if posted == valid_elev == valid_slope:
        coverage = (
            f"All {_commas(value('pixel_count'))} posted centres have a valid elevation and a valid slope (calculated)."
        )
    else:
        coverage = (
            f"Of {_commas(value('pixel_count'))} posted centres, {_commas(value('valid_elev_count'))} have a valid elevation "
            f"and {_commas(value('valid_slope_count'))} have a valid slope (calculated)."
        )
    return (
        f"{DISK_TITLE[disk_id]} is {value('east_m')} m east and {value('north_m')} m north of the published coordinate "
        f"(offset {value('offset_m')} m, bearing {value('bearing_deg')} deg, calculated). {coverage} "
        f"Mean slope is {value('mean_slope_deg')} deg and the median is {value('slope_p50_deg')} deg (calculated). "
        f"Plane-fit RMS roughness is {value('roughness_m')} m (calculated). "
        f"Terrain access is {value('access_5')} at the 5 deg assumption, {value('access_10')} at the 10 deg assumption, "
        f"and {value('access_15')} at the 15 deg planning estimate (calculated)."
    )


def _file_rows(records: Sequence[Mapping[str, object]], name_key: str) -> str:
    body = []
    for record in records:
        name = str(record.get(name_key, Path(str(record["path"])).name))
        body.append((name, str(record["bytes"]), str(record["sha256"])))
    return _md_table(("file", "bytes", "sha256"), body)


def render_results(
    index: Mapping[tuple[str, str, str], Mapping[str, str]],
    rows: Sequence[Mapping[str, str]],
    fom: Mapping[str, str],
    manifest: Mapping[str, object],
) -> str:
    centred_delta = _lookup(rows, "comparison", "centred", "delta_mean_slope_deg")
    best_delta = _lookup(rows, "comparison", "sldem_best", "delta_mean_slope_deg")
    parts = [
        "# Pauli NAC stereo pilot v1",
        "",
        (
            f"{RANKING_NOTE} Variant A rank {fom['variant_a_rank']} is PAULI with FoM {fom['variant_a_fom']} "
            "(calculated, results/site_fom_v3.csv). "
            f"Full-area coverage, counting off-raster grid locations as uncovered, is "
            f"{_pct2(_val(index, 'coverage', 'r500', 'full_area_fraction'))}% inside 500 m and "
            f"{_pct2(_val(index, 'coverage', 'r1000', 'full_area_fraction'))}% inside 1,000 m (calculated). "
            f"Inside 1,500 m it is {_pct2(_val(index, 'coverage', 'r1500', 'full_area_fraction'))}% (calculated). "
            f"Posted-pixel coverage inside 1,500 m is {_pct2(_val(index, 'coverage', 'r1500', 'posted_fraction'))}% (calculated). "
            f"The NAC-selected 500 m disk is {_val(index, 'disk', 'nac_best', 'east_m')} m east and "
            f"{_val(index, 'disk', 'nac_best', 'north_m')} m north (calculated). "
            f"NAC minus SLDEM mean slope is {centred_delta} deg at the centre and {best_delta} deg at the SLDEM centre "
            "(calculated). The full numeric table is results/pauli_nac_pilot_v1.csv. "
            "The narrative is docs/pauli-nac-pilot-v1.md."
        ),
        "",
        _disk_table(index),
        "",
        "Every number in this table is calculated from the aligned DEM at the measured 3.0 m/px posting.",
        "",
        _highpass_table(index),
        "",
        (
            "Every number in this table is calculated. The residual is the center elevation minus the mean of the "
            "3 by 3 window, a 9 m high-pass (calculated) on the measured 3.0 m posting."
        ),
        "",
        _runtime_sentence(manifest),
        "",
        RANKING_NOTE,
        "",
    ]
    return "\n".join(parts)


def _kaguya_paragraph(
    index: Mapping[tuple[str, str, str], Mapping[str, str]],
    manifest: Mapping[str, object],
    rows: Sequence[Mapping[str, str]],
) -> str:
    source = manifest["kaguya_comparison"]
    assert isinstance(source, dict)
    ns = _val(index, "kaguya", "kaguya_best", "slope_baseline_ns_m")
    nac_baseline = _val(index, "definition", "", "slope_baseline_m")
    return (
        "The Kaguya figures are a historical snapshot from the separate Kaguya TC study, read from "
        f"{source['source']}. The SHA-256 of that file is {source['sha256']} (calculated). "
        f"The product is {_val(index, 'kaguya', 'kaguya_best', 'product_id')} (published). "
        f"At { _val(index, 'kaguya', 'kaguya_best', 'east_m') } m east and "
        f"{_val(index, 'kaguya', 'kaguya_best', 'north_m')} m north, Kaguya records mean slope "
        f"{_val(index, 'kaguya', 'kaguya_best', 'mean_slope_deg')} deg, RMS roughness "
        f"{_val(index, 'kaguya', 'kaguya_best', 'roughness_m')} m, and terrain access "
        f"{_val(index, 'kaguya', 'kaguya_best', 'access_5')} on "
        f"{_commas(_val(index, 'kaguya', 'kaguya_best', 'pixel_count'))} pixels (calculated). "
        f"Its 5 deg slope score there is {_val(index, 'kaguya', 'kaguya_best', 'slope_score_5')} "
        f"and its roughness score is {_val(index, 'kaguya', 'kaguya_best', 'rough_score')} (calculated). "
        "The mean slope is above the 5 deg assumption, so the slope score is zero and terrain access is half "
        "the roughness score after 6-decimal rounding (calculated). "
        f"NAC at the same centre has mean slope {_val(index, 'disk', 'kaguya_best', 'mean_slope_deg')} deg, "
        f"RMS roughness {_val(index, 'disk', 'kaguya_best', 'roughness_m')} m, and terrain access "
        f"{_val(index, 'disk', 'kaguya_best', 'access_5')} (calculated). "
        f"NAC minus Kaguya is {_lookup(rows, 'comparison', 'kaguya_best', 'delta_mean_slope_deg')} deg in mean slope, "
        f"{_lookup(rows, 'comparison', 'kaguya_best', 'delta_roughness_m')} m in roughness, and "
        f"{_lookup(rows, 'comparison', 'kaguya_best', 'delta_access_5')} in 5 deg terrain access (calculated). "
        f"The NAC slope baseline is {nac_baseline} m on both stereographic axes (calculated). "
        f"The Kaguya north-south baseline is {ns} m and the east-west baseline is "
        f"{_val(index, 'kaguya', 'kaguya_best', 'slope_baseline_ew_m')} m (calculated). "
        f"At one decimal place the NAC baseline is {one_decimal(nac_baseline)} m and the Kaguya north-south baseline "
        f"is {one_decimal(ns)} m (calculated). "
        f"The Kaguya equatorial pixel is {_val(index, 'kaguya', 'kaguya_best', 'equator_m_per_px')} m (calculated), "
        f"against the measured NAC posting of {_val(index, 'definition', '', 'posting_m')} m."
    )


def _log_caveat(manifest: Mapping[str, object]) -> str:
    original = manifest["original_run"]
    assert isinstance(original, dict)
    return (
        f"The original driver log records {original['gdalio_invalid_latitude_count']} PROJ invalid-latitude messages "
        f"and {original['gdalio_reprojection_failed_count']} GdalIO reprojection-failed messages (measured). "
        "Stages 3 and 4 still recorded completion times, so those messages did not stop the run (measured). "
        "Mosaicking the first observation, M1431899466 LE with RE, found no matching interest points and defaulted "
        "to a large search range, then completed (measured). "
        f"The log records {original['mosaic_interest_point_fallbacks']} such fallbacks, one for each observation, "
        "including M1431913497 (measured). "
        f"spiceinit was invoked with web=yes {original['spiceinit_web_yes_count']} times (measured). "
        "Those calls used the ISIS SPICE web service. A future run of this script passes the pinned local kernels with web=no."
    )


def _superseded_reason(manifest: Mapping[str, object]) -> str:
    original = manifest["original_run"]
    assert isinstance(original, dict)
    block = original["superseded_pc_align"]
    assert isinstance(block, dict)
    return (
        f"The first pc_align used the {block['reference']} as the reference and the {block['source']} as the source "
        f"with max-displacement {block['max_displacement_m']} m (measured). "
        f"It produced a {block['translation_m']} m translation and a maximum displacement of "
        f"{block['maximum_displacement_m']} m, {block['maximum_displacement_1dp_m']} m at one decimal place (measured). "
        "That maximum exceeded max-displacement (measured). "
        f"The median error over {int(block['sampled_source_points']):,} sampled source points worsened from "
        f"{block['median_before_m']} m to {block['median_after_m']} m, "
        f"{block['median_before_2dp_m']} m to {block['median_after_2dp_m']} m at two decimal places (measured)."
    )


def _runtime_sentence(manifest: Mapping[str, object]) -> str:
    original = manifest["original_run"]
    corrected = manifest["corrected_alignment"]
    assert isinstance(original, dict) and isinstance(corrected, dict)
    stages = original["stages"]
    assert isinstance(stages, list)
    stage_bits = []
    for stage in stages:
        assert isinstance(stage, dict)
        stage_bits.append(f"stage {stage['stage']} {stage['seconds']} s")
    corrected_stages = corrected["stages"]
    assert isinstance(corrected_stages, list)
    by_stage = {int(stage["stage"]): stage for stage in corrected_stages if isinstance(stage, dict)}
    align = by_stage[6]
    dem = by_stage[7]
    return (
        "The original driver records "
        + ", ".join(stage_bits)
        + f", total {original['total_runtime_s']} s (measured). Stages 6 and 7 of that run were superseded. "
        + _superseded_reason(manifest)
        + " "
        f"The corrected pc_align log birth is {align['birth']} and its last modification is {align['end']} (measured). "
        f"The difference is {align['seconds']} s, {align['seconds_1dp']} s at one decimal place (calculated). "
        f"The corrected point2dem log birth is {dem['birth']} and the intersection-error file's last modification is "
        f"{dem['end']} (measured). The difference is {dem['seconds']} s, {dem['seconds_1dp']} s at one decimal place "
        "(calculated). The original 1008 s total is not the runtime of the corrected DEM."
    )


def render_doc(
    index: Mapping[tuple[str, str, str], Mapping[str, str]],
    manifest: Mapping[str, object],
    access: Mapping[str, str],
    fom: Mapping[str, str],
    rows: Sequence[Mapping[str, str]],
) -> str:
    software = manifest["software"]
    assert isinstance(software, dict)
    asp = software["asp"]
    isis = software["isis"]
    assert isinstance(asp, dict) and isinstance(isis, dict)
    outputs = manifest["outputs"]
    inputs = manifest["inputs"]
    assert isinstance(outputs, dict) and isinstance(inputs, dict)
    aligned = outputs["aligned_dem"]
    assert isinstance(aligned, dict)
    edrs = inputs["raw_edrs"]
    lola = inputs["lola_rdr_csv"]
    coarse = inputs["coarse_dem"]
    assert isinstance(edrs, list) and isinstance(lola, dict) and isinstance(coarse, dict)
    equator = f"{(Decimal(access['slope_baseline_ns_m']) / 2):.4f}"
    ie_mean = _val(index, "intersection_error", "r1500", "mean_m")
    ie_p50 = _val(index, "intersection_error", "r1500", "p50_m")
    ie_p99 = _val(index, "intersection_error", "r1500", "p99_m")
    pre_p50 = _val(index, "pc_align", "", "pre_p50_m")
    post_p50 = _val(index, "pc_align", "", "post_p50_m")
    magnitude = _val(index, "pc_align", "", "ned_magnitude_m")
    output_records = (
        outputs["aligned_dem"],
        outputs["aligned_intersection_err"],
        outputs["raw_dem"],
        outputs["raw_drg"],
    )
    edr_body = []
    for record in edrs:
        assert isinstance(record, dict)
        edr_body.append(
            (
                str(record["product_id"]),
                str(record["frame_id"]),
                str(record["orbit_number"]),
                str(record["start_time"]),
                str(record["bytes"]),
            )
        )
    parts = [
        "# Pauli LROC NAC stereo DEM pilot v1",
        "",
        (
            "This note records a LROC NAC stereo DEM of Pauli at the measured 3.0 m/px posting. Pauli is the rank 1 site of the DEC-012 Variant A "
            f"ranking of record (calculated, results/site_fom_v3.csv). {RANKING_NOTE} Variant A rank {fom['variant_a_rank']} remains PAULI with FoM "
            f"{fom['variant_a_fom']} (calculated, results/site_fom_v3.csv). The aligned DEM is stored outside this "
            f"repository at {aligned['path']} (measured path). Its SHA-256 is {aligned['sha256']} (calculated) and "
            f"its size is {_commas(str(aligned['bytes']))} bytes (measured)."
        ),
        "",
        "## Pipeline and pinned software",
        "",
        (
            f"The stereo run used NASA Ames Stereo Pipeline {asp['version']} "
            f"(Build ID {asp['build_id']}, build date {asp['build_date']}, "
            f"Vision Workbench {asp['vision_workbench']}, build {asp['vision_workbench_build_id']}; measured, "
            f"point2dem --version). ISIS is the conda package {isis['version']} ({isis['build']}; measured). "
            f"The ISIS version file in that environment reads {isis['isis_version_txt']} with release date "
            f"{isis['isis_release_date']} (measured). GDAL is {software['gdal']} and Python is {software['python']} "
            f"(measured). Numpy {software['numpy']} computed the percentiles in the ASP environment (measured). "
            "The reproducible commands are scripts/pauli_nac_stereo_pipeline.sh. They run in the isolated micromamba "
            "environment asp and read ISISDATA from the external isisdata directory."
        ),
        "",
        (
            "Stage 1 of the original run mosaicked M1431899466LE with M1431899466RE, and M1431913497LE with "
            "M1431913497RE, using "
            'lronac2mosaic.py --spiceinit-options="web=yes" -t 16 (measured). '
            "The script now passes web=no and the pinned local kernels. "
            "Stage 2 is bundle_adjust --datum D_MOON --threads 16. "
            "Stage 3 mapprojects each cube once, after the coarse DEM, at 1.0 m/px with 16 threads, into a "
            "stereographic window of plus or minus 2,500 m about the published coordinate, using "
            "ldem_128ppd_Mar2011_clon180_radius_pad.cub as the prior. "
            "Stage 4 is parallel_stereo with asp_mgm, alignment-method none, 8 processes, 2 threads per process, "
            "and 16 threads for the single-process stages. Stage 5 grids the unaligned point cloud at 3.0 m/px "
            "with an intersection-error image and an orthoimage. Stage 6 runs pc_align with max-displacement 100 m. "
            "The dense stereo point cloud is the reference and the sparse LOLA RDR CSV is the source. "
            "Stage 7 grids the transformed reference cloud at 3.0 m/px with an intersection-error image. "
            "The 1.0 m map scale, the plus or minus 2,500 m window, the thread counts, the 3.0 m posting, "
            "and the 100 m displacement are the parameters of the commands that produced these products (measured)."
        ),
        "",
        _runtime_sentence(manifest),
        "",
        (
            "Stages 1 through 5 of the corrected DEM are that original driver run (measured). "
            "Stages 6 and 7 were rerun. "
            + _superseded_reason(manifest)
            + " Their durations are the differences of the measured file timestamps above, "
            "not a second copy of the superseded 16 s and 16 s stages."
        ),
        "",
        *_spice_paragraphs(manifest),
        "",
        "## Stereo pair",
        "",
        (
            "The pair is one left/right observation on orbit "
            f"{edr_body[0][2]} and one left/right observation on orbit {edr_body[2][2]} "
            "(published, EDR labels). Dataset LRO-L-LROC-2-EDR-V1.0, product version v1.8, crosstrack summing 1 "
            "(published). Each EDR is 264,467,400 bytes, equal to RECORD_BYTES times FILE_RECORDS (calculated from "
            "the label; measured file length matches). Archive URLs are the LROC PDS paths under volume LROLRC_0054C, "
            "ESM5, day 2023055. The manifest records those URLs, the redirect targets, and the SHA-256 of each file."
        ),
        "",
        _md_table(("product_id", "frame", "orbit", "start_time", "bytes"), edr_body),
        "",
        "Orbit, frame, start time, and byte count in this table are published in the EDR label or measured on the local file.",
        "",
        (
            f"The LOLA source is an Orbital Data Explorer RDR CSV with { _commas(str(lola['row_count'])) } rows "
            f"(measured) and SHA-256 {lola['sha256']} (calculated). "
            f"{str(lola['ode_query_note']).rstrip('.')} (measured, LOLA label). "
            f"Longitude in the file runs from {lola['longitude_min_deg']} deg to {lola['longitude_max_deg']} deg, and "
            f"latitude runs from {lola['latitude_min_deg']} deg to {lola['latitude_max_deg']} deg (measured). "
            f"The mapproject prior {coarse['name']} is { _commas(str(coarse['bytes'])) } bytes with SHA-256 "
            f"{coarse['sha256']} (measured size, calculated hash)."
        ),
        "",
        "## DEM grid",
        "",
        (
            f"The aligned raster is {_val(index, 'raster', '', 'width_px')} by {_val(index, 'raster', '', 'height_px')} "
            f"pixels (measured). The upper-left corner is {_val(index, 'raster', '', 'origin_x_m')} m east and "
            f"{_val(index, 'raster', '', 'origin_y_m')} m north, and the posting is "
            f"{_val(index, 'raster', '', 'posting_x_m')} m in east and {_val(index, 'raster', '', 'posting_y_m')} m in "
            f"row (measured). Nodata is {_val(index, 'raster', '', 'nodata')} (measured). The projection is "
            f"stereographic about latitude {_val(index, 'raster', '', 'proj_lat0_deg')} deg and longitude "
            f"{_val(index, 'raster', '', 'proj_lon0_deg')} deg on a sphere of radius "
            f"{_val(index, 'raster', '', 'proj_radius_m')} m (measured). Pixel centres are the samples used below. "
            "East and north are the stereographic axes, so the slope baseline is the same in both directions."
        ),
        "",
        _file_rows(output_records, "role"),
        "",
        "Byte counts in this table are measured. SHA-256 values are calculated. The files are not in the git tree.",
        "",
        "## Coverage, adjustment, alignment, and intersection error",
        "",
        (
            "Full-area coverage counts every off-raster grid location as uncovered. "
            "It is the valid-elevation count divided by the posted-pixel count plus the off-raster count (calculated). "
            f"Inside 500 m it is {_commas(_val(index, 'coverage', 'r500', 'valid_count'))} of "
            f"{_commas(_val(index, 'coverage', 'r500', 'full_area_count'))}, "
            f"{_pct2(_val(index, 'coverage', 'r500', 'full_area_fraction'))}% (calculated). "
            f"Inside 1,000 m it is {_commas(_val(index, 'coverage', 'r1000', 'valid_count'))} of "
            f"{_commas(_val(index, 'coverage', 'r1000', 'full_area_count'))}. "
            f"The fraction {_val(index, 'coverage', 'r1000', 'full_area_fraction')} is "
            f"{_pct2(_val(index, 'coverage', 'r1000', 'full_area_fraction'))}% at two decimal places (calculated). "
            f"Inside 1,500 m it is {_commas(_val(index, 'coverage', 'r1500', 'valid_count'))} of "
            f"{_commas(_val(index, 'coverage', 'r1500', 'full_area_count'))}, "
            f"{_pct2(_val(index, 'coverage', 'r1500', 'full_area_fraction'))}% (calculated). "
            f"Inside 2,000 m it is {_commas(_val(index, 'coverage', 'r2000', 'valid_count'))} of "
            f"{_commas(_val(index, 'coverage', 'r2000', 'full_area_count'))}, "
            f"{_pct2(_val(index, 'coverage', 'r2000', 'full_area_fraction'))}% (calculated). "
            f"Over the whole raster it is {_commas(_val(index, 'coverage', 'overall', 'valid_count'))} of "
            f"{_commas(_val(index, 'coverage', 'overall', 'full_area_count'))}, "
            f"{_pct2(_val(index, 'coverage', 'overall', 'full_area_fraction'))}% (calculated). "
            "These full-area percentages are the coverage figures for the pilot."
        ),
        "",
        (
            "Posted-pixel coverage uses only pixels whose centres lie on the raster. "
            f"Inside 500 m the off-raster count is {_commas(_val(index, 'coverage', 'r500', 'off_raster_grid_count'))}, "
            f"and inside 1,000 m it is {_commas(_val(index, 'coverage', 'r1000', 'off_raster_grid_count'))}, "
            "so posted-pixel coverage matches the full-area figures there (calculated). "
            f"Inside 1,500 m posted-pixel coverage is {_commas(_val(index, 'coverage', 'r1500', 'valid_count'))} of "
            f"{_commas(_val(index, 'coverage', 'r1500', 'posted_pixel_count'))}, "
            f"{_pct2(_val(index, 'coverage', 'r1500', 'posted_fraction'))}% (calculated). "
            f"Inside 2,000 m it is {_pct2(_val(index, 'coverage', 'r2000', 'posted_fraction'))}% (calculated). "
            f"The off-raster counts are {_commas(_val(index, 'coverage', 'r1500', 'off_raster_grid_count'))} "
            f"inside 1,500 m and {_commas(_val(index, 'coverage', 'r2000', 'off_raster_grid_count'))} inside 2,000 m (calculated). "
            f"The easternmost pixel centre is {_val(index, 'raster', '', 'east_edge_center_m')} m (calculated), "
            "so the eastern part of the 1,500 m circle lies outside the raster (calculated). "
            "The mapproject window was plus or minus 2,500 m (measured command). "
            "That crop covers at least 1,500 m around the site centre (calculated)."
        ),
        "",
        (
            f"Bundle adjustment triangulated {_commas(_val(index, 'bundle_adjust', '', 'triangulated_control_points'))} "
            "control points (measured). The final outlier pass removed "
            f"{_val(index, 'bundle_adjust', '', 'final_outlier_observations_removed')} observations with reprojection "
            f"error above 5 px and demoted {_val(index, 'bundle_adjust', '', 'final_points_demoted')} points (measured). "
            f"An earlier pass removed {_val(index, 'bundle_adjust', '', 'first_pass_observations_removed')} observations "
            f"and demoted {_val(index, 'bundle_adjust', '', 'first_pass_points_demoted')} points (measured). "
            f"Each camera then has {_commas(_val(index, 'bundle_adjust', '', 'final_observation_count_left'))} "
            "observations in the final residual table (measured)."
        ),
        "",
        (
            f"pc_align kept {_commas(_val(index, 'pc_align', '', 'n_overlap'))} overlapping LOLA points (measured) "
            f"out of {_commas(str(lola['row_count']))} CSV rows (measured). "
            f"Before alignment the 16th, 50th, and 84th percentiles of the smallest errors are "
            f"{_val(index, 'pc_align', '', 'pre_p16_m')} m, {pre_p50} m, and {_val(index, 'pc_align', '', 'pre_p84_m')} m "
            "(measured). After alignment they are "
            f"{_val(index, 'pc_align', '', 'post_p16_m')} m, {post_p50} m, and {_val(index, 'pc_align', '', 'post_p84_m')} m "
            "(measured). The means of the smallest 25%, 50%, 75%, and 100% are "
            f"{_val(index, 'pc_align', '', 'pre_mean_smallest_25_m')} m, "
            f"{_val(index, 'pc_align', '', 'pre_mean_smallest_50_m')} m, "
            f"{_val(index, 'pc_align', '', 'pre_mean_smallest_75_m')} m, and "
            f"{_val(index, 'pc_align', '', 'pre_mean_smallest_100_m')} m before alignment, and "
            f"{_val(index, 'pc_align', '', 'post_mean_smallest_25_m')} m, "
            f"{_val(index, 'pc_align', '', 'post_mean_smallest_50_m')} m, "
            f"{_val(index, 'pc_align', '', 'post_mean_smallest_75_m')} m, and "
            f"{_val(index, 'pc_align', '', 'post_mean_smallest_100_m')} m after alignment (measured). "
            f"At two decimal places the medians move from {_m2(pre_p50)} m to {_m2(post_p50)} m (calculated from the "
            "measured log values). The North-East-Down translation is "
            f"{_val(index, 'pc_align', '', 'ned_north_m')} m, {_val(index, 'pc_align', '', 'ned_east_m')} m, "
            f"{_val(index, 'pc_align', '', 'ned_down_m')} m, with magnitude {magnitude} m (measured). "
            f"That magnitude is {_m2(magnitude)} m at two decimal places (calculated)."
        ),
        "",
        (
            f"Over all valid pixels the intersection-error mean is {_val(index, 'intersection_error', 'all', 'mean_m')} m, "
            f"the median is {_val(index, 'intersection_error', 'all', 'p50_m')} m, and the 99th percentile is "
            f"{_val(index, 'intersection_error', 'all', 'p99_m')} m, on "
            f"{_commas(_val(index, 'intersection_error', 'all', 'count'))} pixels (calculated, Hyndman-Fan type 7). "
            f"Inside 1,500 m the mean is {ie_mean} m, the median is {ie_p50} m, the 90th percentile is "
            f"{_val(index, 'intersection_error', 'r1500', 'p90_m')} m, the 95th is "
            f"{_val(index, 'intersection_error', 'r1500', 'p95_m')} m, the 99th is {ie_p99} m, and the maximum is "
            f"{_val(index, 'intersection_error', 'r1500', 'max_m')} m (calculated). "
            f"At two decimal places the 1,500 m mean, median, and 99th percentile are {_m2(ie_mean)} m, {_m2(ie_p50)} m, "
            f"and {_m2(ie_p99)} m (calculated). Inside 500 m the mean is "
            f"{_val(index, 'intersection_error', 'r500', 'mean_m')} m, the median is "
            f"{_val(index, 'intersection_error', 'r500', 'p50_m')} m, and the 99th percentile is "
            f"{_val(index, 'intersection_error', 'r500', 'p99_m')} m (calculated)."
        ),
        "",
        "## Slope and planarity",
        "",
        (
            "The scored disk has radius 500 m (assumption). Centres lie inside 1,000 m of the published coordinate "
            "(calculated, the DEC-005 maximum baseline) on a square lattice of spacing 250 m (assumption). "
            f"The lattice has {_val(index, 'definition', '', 'lattice_count')} centres, including the origin (calculated). "
            "The NAC-selected centre maximises terrain access at the 5 deg limit. Ties keep the earlier lattice centre: "
            "smaller offset, then smaller bearing, then smaller east, then smaller north. Bearing is degrees clockwise "
            "from north. Slope is a central difference over two postings. On this stereographic grid that baseline is "
            f"{_val(index, 'definition', '', 'slope_baseline_m')} m east and the same distance north (calculated). "
            "The SLDEM2015 v3 north-south baseline in data/site_access_v3.csv is "
            f"{access['slope_baseline_ns_m']} m, and the east-west baseline at Pauli is {access['slope_baseline_ew_m']} m "
            f"(calculated). Half of the north-south baseline is {equator} m at the equator (calculated), the 512 px/deg "
            f"posting of tile {access['tile_id']}."
        ),
        "",
        (
            "Slope score = clamp((limit - mean slope) / limit, 0, 1). The 5 deg limit is an assumption and is the "
            "limit inside terrain access. The 10 deg limit is an assumption and is reported only. The 15 deg limit is "
            "a planning estimate (Le Conte et al. 2023, arXiv:2307.11616, rover incline) and is reported only. "
            "Roughness score = clamp((20 - RMS) / 20, 0, 1). The 20 m limit is a planning estimate from the same paper, "
            "described there for a 200 m scale and applied here to the 1,000 m disk diameter (assumption). "
            "Terrain access is the mean of the slope score and the roughness score after each is rounded to 6 decimals "
            "(calculated). The plane RMS divides by N, the same convention as sim/site_fom_v3.py (calculated). "
            "Slope fractions do not enter the access score. The 3x3 high-pass residual is the center elevation minus "
            "the mean of the 3 by 3 window, including the center (calculated). The window is "
            f"{_val(index, 'definition', '', 'highpass_window_m')} m (calculated) on a "
            f"{_val(index, 'definition', '', 'posting_m')} m grid (measured)."
        ),
        "",
        _disk_paragraph(index, "centred"),
        "",
        _disk_paragraph(index, "nac_best"),
        "",
        _disk_paragraph(index, "sldem_best"),
        "",
        _disk_paragraph(index, "kaguya_best"),
        "",
        _disk_table(index),
        "",
        "Every number in this table is calculated. Percentiles are Hyndman-Fan type 7.",
        "",
        (
            f"At the same centre, SLDEM2015 v3 records mean slope {access['centred_mean_slope_deg']} deg, "
            f"RMS roughness {access['centred_roughness_m']} m, and terrain access {access['centred_access_5']} "
            f"on {access['centred_pixel_count']} pixels (calculated, data/site_access_v3.csv). "
            f"NAC minus SLDEM at that centre is {_lookup(rows, 'comparison', 'centred', 'delta_mean_slope_deg')} deg "
            f"in mean slope, {_lookup(rows, 'comparison', 'centred', 'delta_roughness_m')} m in roughness, and "
            f"{_lookup(rows, 'comparison', 'centred', 'delta_access_5')} in 5 deg terrain access (calculated)."
        ),
        "",
        (
            f"At the SLDEM-selected centre, {access['foot5_east_m']} m east and {access['foot5_north_m']} m north, "
            f"SLDEM2015 v3 records mean slope {access['foot5_mean_slope_deg']} deg, RMS roughness "
            f"{access['foot5_roughness_m']} m, and terrain access {access['foot5_access_5']} "
            f"on {access['foot5_pixel_count']} pixels (calculated, data/site_access_v3.csv). "
            "That access is the Variant A terrain term. "
            f"NAC minus SLDEM at that centre is {_lookup(rows, 'comparison', 'sldem_best', 'delta_mean_slope_deg')} deg "
            f"in mean slope, {_lookup(rows, 'comparison', 'sldem_best', 'delta_roughness_m')} m in roughness, and "
            f"{_lookup(rows, 'comparison', 'sldem_best', 'delta_access_5')} in 5 deg terrain access (calculated). "
            f"The NAC-selected centre lies {_lookup(rows, 'comparison', 'nac_best', 'shift_east_m')} m east and "
            f"{_lookup(rows, 'comparison', 'nac_best', 'shift_north_m')} m north of the SLDEM-selected centre, "
            f"{_lookup(rows, 'comparison', 'nac_best', 'shift_distance_m')} m apart (calculated). "
            "data/site_access_v3.csv does not score the NAC-selected centre or the Kaguya-selected centre, so those "
            "two NAC disks are reported without an SLDEM twin."
        ),
        "",
        _kaguya_paragraph(index, manifest, rows),
        "",
        (
            f"{RANKING_NOTE} The NAC access term is a second measurement inside the same 500 m disk definition. "
            f"It stays beside the SLDEM2015 v3 access term. Variant A remains rank {fom['variant_a_rank']} PAULI, "
            f"FoM {fom['variant_a_fom']} (calculated, results/site_fom_v3.csv). This pilot does not rewrite "
            "results/site_fom_v3.csv, data/site_access_v3.csv, or docs/decision-log.md."
        ),
        "",
        "## Boulder-scale roughness and the resolution limit",
        "",
        (
            "The 3x3 residual is a high-pass of the posted elevations. It is a decameter-to-sub-decameter "
            "micro-topography proxy: the window is 9 m (calculated) and the posting is 3.0 m (measured). "
            f"On the centred disk the RMS is {_val(index, 'disk', 'centred', 'hp_rms_m')} m, the 99th percentile of "
            f"the absolute residual is {_val(index, 'disk', 'centred', 'hp_p99_abs_m')} m, the maximum absolute residual "
            f"is {_val(index, 'disk', 'centred', 'hp_max_abs_m')} m, the fraction above 0.5 m is "
            f"{_val(index, 'disk', 'centred', 'hp_frac_gt_0_5')}, and the fraction above 1.0 m is "
            f"{_val(index, 'disk', 'centred', 'hp_frac_gt_1_0')} (calculated). "
            f"On the NAC-selected disk the RMS is {_val(index, 'disk', 'nac_best', 'hp_rms_m')} m, the 99th percentile "
            f"of the absolute residual is {_val(index, 'disk', 'nac_best', 'hp_p99_abs_m')} m, the maximum absolute "
            f"residual is {_val(index, 'disk', 'nac_best', 'hp_max_abs_m')} m, the fraction above 0.5 m is "
            f"{_val(index, 'disk', 'nac_best', 'hp_frac_gt_0_5')}, and the fraction above 1.0 m is "
            f"{_val(index, 'disk', 'nac_best', 'hp_frac_gt_1_0')} (calculated)."
        ),
        "",
        _highpass_table(index),
        "",
        "Every number in this table is calculated.",
        "",
        (
            f"A 3.0 m/px stereo DEM (measured posting) with an intersection-error mean of {ie_mean} m inside 1,500 m "
            f"({_m2(ie_mean)} m at two decimal places, calculated) cannot resolve individual 0.5–2.0 m landing-leg "
            "boulders (planning estimate). The high-pass residuals above are smoothness of the 9 m window (calculated). "
            "Intersection error is a ray-intersection discrepancy, not a direct measure of vertical accuracy. "
            "Meter-scale boulder certification requires NAC "
            "orthoimage shadow and albedo boulder counts at the camera ground sample distance, about 0.5–1.0 m/px "
            "(planning estimate) for a NAC digital raster graph, or a higher-resolution stereo or shape-from-shading "
            "model. Published NAC "
            "sampling is 0.5 m/px from a 50 km altitude (Robinson et al. 2010, Space Sci. Rev. 150, 81–124). "
            "The stage-5 orthoimage from this pilot is posted at 3.0 m/px on the DEM grid (measured)."
        ),
        "",
        "## Caveats",
        "",
        (
            f"The pilot uses one stereo pair, orbits {edr_body[0][2]} and {edr_body[2][2]} (published). "
            f"The DEM posting is {_val(index, 'definition', '', 'posting_m')} m (measured) against the published "
            "0.5 m/px NAC sampling from a 50 km altitude. LOLA control inside the match radius is "
            f"{_commas(_val(index, 'pc_align', '', 'n_overlap'))} shots out of {_commas(str(lola['row_count']))} "
            "quality-flag-0 rows (measured), sparse relative to the 3 m grid. The 1,500 m disk has "
            f"{_commas(_val(index, 'coverage', 'r1500', 'off_raster_grid_count'))} unposted grid locations on the "
            "eastern side of the raster (calculated). This pilot has no thermal model and no shadowing model. "
            f"{RANKING_NOTE}"
        ),
        "",
        (
            f"The mean LOLA residual over all {_commas(_val(index, 'pc_align', '', 'n_overlap'))} points increased from "
            f"{_val(index, 'pc_align', '', 'pre_mean_smallest_100_m')} m to "
            f"{_val(index, 'pc_align', '', 'post_mean_smallest_100_m')} m after alignment, while the median decreased from "
            f"{_val(index, 'pc_align', '', 'pre_p50_m')} m to {_val(index, 'pc_align', '', 'post_p50_m')} m (measured). "
            "These LOLA residuals are in-sample. They are not an independent validation. "
            "The North-East-Down translation is the translation reported for the LOLA source. "
            "The stereo reference received the inverse transform (measured)."
        ),
        "",
        (
            "Intersection error is a ray-intersection discrepancy, not a direct measure of vertical accuracy."
        ),
        "",
        _log_caveat(manifest),
        "",
        "## Regeneration",
        "",
        (
            "Offline regeneration reads data/pauli_nac_pilot_v1.csv, data/pauli_nac_manifest_v1.json, "
            "data/site_access_v3.csv, and results/site_fom_v3.csv. It does not open the network or the external DEM. "
            "The command is `python3 -m sim.pauli_nac_pilot --write-doc`. "
            "A fresh measurement from the GeoTIFFs uses the ASP environment and "
            "`python3 scripts/extract_pauli_nac_metrics.py`. That helper is not part of the offline regeneration. "
            "--accept-new-data records a new SHA-256 only for a raw NAC image or for a derived stereo product "
            "(the aligned DEM, the intersection-error image, the unaligned DEM, and the orthoimage). "
            "Those derived hashes can change when the raw images are reprocessed, and only the flag records the new values. "
            "Without the flag they stay strict. "
            "The flag does not waive a SPICE kernel, including the coarse DEM used as the shape model, the LOLA CSV, "
            "or the Kaguya comparison. The extractor copies the recorded SPICE kernel hashes and sizes unchanged, "
            "and it writes nothing if one of those pins differs. The standalone verifier and the pipeline use the same rule."
        ),
        "",
    ]
    return "\n".join(parts)


def pilot_texts(root: Path) -> dict[str, str]:
    """Build the three offline outputs. No network and no external DEM."""
    index, manifest, access, fom = _load(root)
    rows = _result_rows(index, access, fom)
    return {
        RESULTS_CSV_REL.as_posix(): _csv_text(rows),
        RESULTS_MD_REL.as_posix(): render_results(index, rows, fom, manifest),
        DOC_REL.as_posix(): render_doc(index, manifest, access, fom, rows),
    }


def _spice_paragraphs(manifest: Mapping[str, object]) -> list[str]:
    spice = manifest["spice"]
    assert isinstance(spice, dict)
    invocation = spice["original_invocation"]
    local = spice["local_configuration"]
    assert isinstance(invocation, dict) and isinstance(local, dict)
    by_name = _kernel_index(spice)
    cube = ", ".join(str(name) for name in spice["cube_kernels_group"])
    history = ", ".join(str(name) for name in spice["cube_spiceinit_history"])
    log_only = ", ".join(str(name) for name in spice["log_and_print_only"])
    single = ", ".join(SINGLE_PART_ETAG[:-1]) + ", and " + SINGLE_PART_ETAG[-1]
    multipart = " and ".join(MULTIPART_ETAG)
    original = (
        f"Run 1 invoked spiceinit with web={invocation['web']} and SHAPE={invocation['shape']}, "
        f"{invocation['invocation_count']} times (measured, {invocation['log']}). "
        f"The ISIS session log is {invocation['print_log']} (measured). "
        f"That session records the spiceserver URL {invocation['spiceserver_url']} (measured). "
        f"The retained mosaic cube labels name these kernels in the final Kernels group: {cube} (measured). "
        f"The spiceinit history on those cubes also names {history} (measured). "
        "Those three are not in the final Kernels group. "
        f"Four kernels are named only in the original run log and in print.prt: {log_only} (measured). "
        "These names are what run 1 recorded. The SHA-256 values pinned below were calculated later on the local files. "
        "They are not hashes of the bytes the web service returned."
    )
    future = (
        f"A future run of scripts/pauli_nac_stereo_pipeline.sh calls spiceinit with web={local['web']} and "
        f"shape={local['shape']}, and passes the pinned local files, including the coarse DEM as the shape model "
        "(planning configuration). ISIS is not given a web fallback. "
        "ISIS scans every existing kernel directory for a kernels.????.db file before it applies those arguments. "
        "The installed lro/kernels/ck, pck, spk, and tspk directories contain the pinned files and no such database (measured). "
        "A direct spiceinit against that data root stopped on lro/kernels/tspk (measured). "
        "A future run therefore builds a temporary data root outside the work directory (planning configuration). "
        "That root links only an allowlist: base and lro; under lro, calibration, kernels, and translations; "
        "under kernels, fk, iak, ik, and sclk. "
        "It replaces ck, pck, spk, and tspk with the pinned files and a database that names only those files. "
        "Any other name, including a kernels-untrusted directory, is left out. "
        "An allowlisted entry that is a symlink, or that resolves into an untrusted or quarantine path, is rejected. "
        "The ISIS 10.0.0 library in this environment does not reference about.xml (measured). "
        "The overlay omits lro/about.xml, the lro/print.prt kerneldbgen log, and testData. "
        "The installed ISIS data is not modified. "
        "An earlier offline scratch check, lronac2isis then spiceinit on one EDR and with no network namespace, "
        "completed without modifying the run 1 products. "
        "That check used a temporary root that linked the installed tree and replaced the same four directories. "
        "The cube Kernels group records the pinned local paths and the coarse DEM as the shape model (measured). "
        "The DEM products already on disk were produced by the web=yes run. "
        "Every pinned SHA-256 is calculated. USGS/S3 publishes no SHA-256 checksum file for the seven kernels "
        "re-fetched on 2027-01-01. Those seven were retrieved over HTTPS with certificate verification from the "
        "USGS ISIS data archive. "
        f"For {single}, the S3 ETag matched the MD5 of a single-part object. "
        f"{multipart} are multipart uploads, so the ETag is not an MD5. "
        "The other kernels were installed earlier from the USGS ISIS data archive. No retrieval URL is recorded for those copies."
    )
    url_lines = ["Re-fetched kernel URLs. Each SHA-256 below is calculated."]
    for name, url in REFETCHED_KERNELS.items():
        url_lines.append(f"{url} {by_name[name]['sha256']} (calculated)")
    pds_note = spice.get("naif_pds_note")
    if not isinstance(pds_note, str) or "does not independently confirm" not in pds_note:
        raise PauliNacError("NAIF PDS provenance note is missing")
    return [original, "", future, "", pds_note, "", "\n".join(url_lines)]


def write_pilot(root: Path) -> None:
    for relative, text in pilot_texts(root).items():
        write_bytes_atomic(root / relative, text.encode("utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render the Pauli NAC stereo pilot from committed tables. DEC-012 Variant A is unchanged."
    )
    parser.add_argument(
        "--write-doc",
        action="store_true",
        help="Regenerate the pilot note from committed tables. No network and no external DEM.",
    )
    return parser


def main(argv: Sequence[str] | None = None, stderr: TextIO | None = None, root: Path | None = None) -> int:
    if stderr is None:
        stderr = sys.stderr
    build_parser().parse_args(list(argv) if argv is not None else None)
    study_root = repo_root() if root is None else root
    try:
        write_pilot(study_root)
    except PauliNacError as exc:
        print(f"error: {exc}", file=stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
