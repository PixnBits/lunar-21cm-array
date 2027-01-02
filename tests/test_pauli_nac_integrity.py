"""Offline checks for Pauli NAC pin verification, safe writes, and local spiceinit.

These tests do not open /mnt/common, the ASP environment, or the network.
"""

from __future__ import annotations

import importlib.util
import os
import stat
import subprocess
from pathlib import Path

import pytest

import sim.pauli_nac_integrity as integrity

ROOT = integrity.repo_root()
PIPELINE = ROOT / "scripts" / "pauli_nac_stereo_pipeline.sh"


def _extractor():
    path = ROOT / "scripts" / "extract_pauli_nac_metrics.py"
    spec = importlib.util.spec_from_file_location("extract_pauli_nac_metrics", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _manifest(tmp: Path, sha: str, path: Path) -> dict[str, object]:
    return {
        "inputs": {
            "raw_edrs": [
                {"product_id": product_id, "path": str(tmp / f"{product_id}.IMG"), "sha256": "a" * 64}
                for product_id in integrity.EDR_IDS
            ],
            "lola_rdr_csv": {"path": str(path), "sha256": sha},
            "coarse_dem": {"path": str(tmp / "coarse.cub"), "sha256": "b" * 64},
        }
    }


def _write(path: Path, blob: bytes) -> None:
    path.write_bytes(blob)


def test_hash_mismatch_requires_the_explicit_flag(tmp_path: Path) -> None:
    target = tmp_path / "lola.csv"
    _write(target, b"lola-bytes")
    digest = integrity.sha256_file(target)
    other = tmp_path / "coarse.cub"
    _write(other, b"dem")
    for product_id in integrity.EDR_IDS:
        _write(tmp_path / f"{product_id}.IMG", b"edr")
    paths = {product_id: tmp_path / f"{product_id}.IMG" for product_id in integrity.EDR_IDS}
    paths["lola_rdr_csv"] = target
    paths["coarse_dem"] = other
    manifest = _manifest(tmp_path, "c" * 64, target)
    pins = integrity.input_pins(manifest, paths)
    lola = next(pin for pin in pins if pin.kind == "lola_rdr_csv")
    with pytest.raises(integrity.IntegrityError, match="SHA-256"):
        integrity.verify_pins([lola], accept_new_data=False)
    lola_ok = integrity.Pin("lola_rdr_csv", target, digest, str(target))
    integrity.verify_pins([lola_ok], accept_new_data=False)
    integrity.verify_pins([lola], accept_new_data=True)


def test_accept_new_data_does_not_waive_a_missing_entry_file_or_path(tmp_path: Path) -> None:
    target = tmp_path / "lola.csv"
    _write(target, b"lola-bytes")
    missing_entry = integrity.Pin("lola_rdr_csv", target, None, str(target))
    with pytest.raises(integrity.IntegrityError, match="no SHA-256"):
        integrity.verify_pins([missing_entry], accept_new_data=True)
    absent = tmp_path / "absent.csv"
    missing_file = integrity.Pin("lola_rdr_csv", absent, "d" * 64, str(absent))
    with pytest.raises(integrity.IntegrityError, match="missing"):
        integrity.verify_pins([missing_file], accept_new_data=True)
    wrong_path = integrity.Pin("lola_rdr_csv", target, integrity.sha256_file(target), str(tmp_path / "other.csv"))
    with pytest.raises(integrity.IntegrityError, match="does not match"):
        integrity.verify_pins([wrong_path], accept_new_data=True)


def test_cli_accept_new_data_alone_does_not_verify(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_args: object, **_kwargs: object) -> dict[str, object]:
        raise AssertionError("verify called")

    monkeypatch.setattr(integrity, "verify_manifest", boom)
    err = __import__("io").StringIO()
    assert integrity.main(["--accept-new-data"], stderr=err) == 2
    assert "does not start" in err.getvalue()
    assert integrity.main([], stderr=err) == 2


def test_cli_verify_passes_the_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake(_path: Path, **kwargs: object) -> dict[str, object]:
        seen.update(kwargs)
        return {}

    monkeypatch.setattr(integrity, "verify_manifest", fake)
    assert integrity.main(["--verify", "--accept-new-data"]) == 0
    assert seen["accept_new_data"] is True


def test_spiceinit_options_pin_local_kernels_and_disable_web() -> None:
    text = integrity.spiceinit_options()
    assert text.startswith("web=no ")
    assert "web=yes" not in text
    assert "shape=user" in text
    assert f"model={integrity.COARSE_DEM}" in text
    grouped: dict[str, list[str]] = {name: [] for name in integrity.SPICEINIT_PARAMETER_ORDER}
    for spec in integrity.KERNELS:
        assert str(spec.path) in text
        if spec.parameter != "model":
            grouped[spec.parameter].append(str(spec.path))
    for parameter, files in grouped.items():
        if len(files) == 1:
            assert f"{parameter}={files[0]}" in text
        else:
            assert f"{parameter}='({','.join(files)})'" in text
    assert text.index(" pck=") < text.index(" tspk=") < text.index(" ck=") < text.index(" shape=user")


def test_spice_section_of_the_committed_manifest_matches_the_pin() -> None:
    manifest = integrity.load_manifest(integrity.manifest_path(ROOT))
    pins = integrity.spice_pins(manifest)
    assert len(pins) == 14
    by_kind = {pin.kind: pin for pin in pins}
    assert by_kind["spice moc42r_2023031_2023060_v01.bc"].recorded_sha == (
        "b0f927c45312ea1b1fa88f3510aff5aff6055c826cb426bc579103da2421ea2d"
    )
    assert by_kind["spice de421.bsp"].recorded_sha == (
        "b3a482f7edf3ff695aabe0dfad82d23ebbc3decd94b391a44901dddbc8ea3d5d"
    )
    shape = by_kind["spice ldem_128ppd_Mar2011_clon180_radius_pad.cub"]
    assert shape.path == integrity.COARSE_DEM
    assert shape.recorded_sha == manifest["inputs"]["coarse_dem"]["sha256"]  # type: ignore[index]


def test_safe_write_rejects_symlinks_and_preserves_mode(tmp_path: Path) -> None:
    destination = tmp_path / "note.txt"
    destination.write_bytes(b"original")
    os.chmod(destination, 0o640)
    integrity.write_bytes_atomic(destination, b"updated")
    assert destination.read_bytes() == b"updated"
    assert stat.S_IMODE(destination.stat().st_mode) == 0o640

    secret = tmp_path / "secret.txt"
    secret.write_bytes(b"secret")
    linked = tmp_path / "linked.txt"
    linked.symlink_to(secret)
    with pytest.raises(integrity.IntegrityError, match="symlink"):
        integrity.write_bytes_atomic(linked, b"zzz")
    assert secret.read_bytes() == b"secret"

    dangling = tmp_path / "dangling.txt"
    dangling.symlink_to(tmp_path / "missing.txt")
    with pytest.raises(integrity.IntegrityError, match="symlink"):
        integrity.write_bytes_atomic(dangling, b"zzz")
    assert not (tmp_path / "missing.txt").exists()

    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real)
    with pytest.raises(integrity.IntegrityError, match="symlink"):
        integrity.write_bytes_atomic(alias / "file.txt", b"nope")
    assert list(real.iterdir()) == []


def test_safe_write_removes_the_temp_file_when_replace_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    destination = tmp_path / "note.txt"
    destination.write_bytes(b"original")

    def fail_replace(*_args: object, **_kwargs: object) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(integrity.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        integrity.write_bytes_atomic(destination, b"new")
    assert destination.read_bytes() == b"original"
    assert list(tmp_path.glob("*.tmp")) == []
    assert list(tmp_path.glob(".*")) == []


def test_read_prefix_and_edr_label_stop_at_8192_bytes(tmp_path: Path) -> None:
    payload = b"A" * 9000
    path = tmp_path / "wide.bin"
    path.write_bytes(payload)
    assert integrity.read_prefix(path) == payload[:8192]
    assert integrity.read_prefix(path, 4) == b"AAAA"

    extractor = _extractor()
    label = b"PRODUCT_ID = MTEST\n"
    blob = label + (b"B" * (8192 - len(label))) + b"\nPRODUCT_ID = OTHER\nEND\n"
    edr = tmp_path / "MTEST.IMG"
    edr.write_bytes(blob)
    parsed = extractor.read_edr_label(edr)
    assert parsed["PRODUCT_ID"] == "MTEST"
    assert len(blob) > 8192


def test_pipeline_rejects_accept_new_data_alone_and_work_symlinks(tmp_path: Path) -> None:
    result = subprocess.run(
        ["bash", str(PIPELINE), "--accept-new-data"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 2
    assert "does not start the pipeline" in result.stderr

    syntax = subprocess.run(["bash", "-n", str(PIPELINE)], capture_output=True, text=True, check=False)
    assert syntax.returncode == 0

    clean = tmp_path / "clean"
    clean.mkdir()
    ok = subprocess.run(
        ["bash", "-c", 'source "$1"; WORK="$2"; reject_work_symlinks', "bash", str(PIPELINE), str(clean)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert ok.returncode == 0, ok.stderr

    real = tmp_path / "real"
    real.mkdir()
    linked_parent = tmp_path / "linked-parent"
    linked_parent.symlink_to(real)
    ancestor = subprocess.run(
        [
            "bash",
            "-c",
            'source "$1"; WORK="$2"; reject_work_symlinks',
            "bash",
            str(PIPELINE),
            str(linked_parent / "job"),
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert ancestor.returncode != 0
    assert "symlink" in ancestor.stderr
    assert not (linked_parent / "job").exists()

    work = tmp_path / "work"
    work.mkdir()
    (work / "inside").symlink_to(tmp_path / "missing")
    inside = subprocess.run(
        ["bash", "-c", 'source "$1"; WORK="$2"; reject_work_symlinks', "bash", str(PIPELINE), str(work)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert inside.returncode != 0
    assert "symlink" in inside.stderr


def test_preserved_spice_keeps_urls_and_rejects_a_missing_digest() -> None:
    existing = {
        "spice": {
            "local_kernels": [
                {"name": "naif0012.tls", "source_url": None, "sha256": "old", "bytes": 1, "sha256_class": "published"}
            ]
        }
    }
    copied = integrity.preserved_spice(existing, {"naif0012.tls": ("a" * 64, 5)})
    kernel = copied["local_kernels"][0]
    assert kernel["sha256"] == "a" * 64
    assert kernel["bytes"] == 5
    assert kernel["sha256_class"] == "calculated"
    assert kernel["source_url"] is None
    with pytest.raises(integrity.IntegrityError, match="not hashed"):
        integrity.preserved_spice(existing, {})
    assert existing["spice"]["local_kernels"][0]["sha256"] == "old"


def test_isisdata_overlay_names_only_the_pinned_files(tmp_path: Path) -> None:
    source = tmp_path / "isis"
    (source / "base" / "kernels" / "lsk").mkdir(parents=True)
    (source / "base" / "kernels" / "lsk" / "naif.tls").write_bytes(b"ls")
    (source / "lro" / "notes").mkdir(parents=True)
    (source / "lro" / "notes" / "keep.txt").write_bytes(b"note")
    ck = source / "lro" / "kernels" / "ck"
    ck.mkdir(parents=True)
    (ck / "pinned.bc").write_bytes(b"ck")
    (ck / "unpinned.bc").write_bytes(b"other")
    (source / "lro" / "kernels" / "fk").mkdir()
    (source / "lro" / "kernels" / "fk" / "frames.tf").write_bytes(b"fk")
    kernels = (
        integrity.KernelSpec("pinned.bc", "ck", ck / "pinned.bc"),
        integrity.KernelSpec("frames.tf", "fk", source / "lro" / "kernels" / "fk" / "frames.tf"),
    )
    dest = tmp_path / "overlay"
    dest.mkdir()
    integrity.write_isisdata_overlay(dest, source, kernels)
    assert (dest / "base").is_symlink()
    assert (dest / "lro" / "notes").is_symlink()
    assert (dest / "lro" / "kernels" / "fk").is_symlink()
    pinned = dest / "lro" / "kernels" / "ck" / "pinned.bc"
    assert pinned.is_symlink()
    assert pinned.read_bytes() == b"ck"
    assert not (dest / "lro" / "kernels" / "ck" / "unpinned.bc").exists()
    database = (dest / "lro" / "kernels" / "ck" / "kernels.0001.db").read_text(encoding="utf-8")
    assert 'File = ("lro", "kernels/ck/pinned.bc")' in database
    assert "unpinned" not in database
    assert "Object = InstrumentPointing" in database
    assert not (dest / "lro" / "kernels" / "pck").exists()

    occupied = tmp_path / "occupied"
    occupied.mkdir()
    (occupied / "already").write_text("x", encoding="utf-8")
    with pytest.raises(integrity.IntegrityError, match="not empty"):
        integrity.write_isisdata_overlay(occupied, source, kernels)
    linked = tmp_path / "linked"
    linked.symlink_to(dest, target_is_directory=True)
    with pytest.raises(integrity.IntegrityError, match="symlink"):
        integrity.write_isisdata_overlay(linked, source, kernels)
    nested = source / "nested"
    nested.mkdir()
    with pytest.raises(integrity.IntegrityError, match="outside"):
        integrity.write_isisdata_overlay(nested, source, kernels)
