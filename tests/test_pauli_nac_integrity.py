"""Offline checks for Pauli NAC pin verification, safe writes, and local spiceinit.

These tests do not open /mnt/common, the ASP environment, or the network.
"""

from __future__ import annotations

import importlib.util
import io
import json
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
    with pytest.raises(integrity.IntegrityError, match="does not replace this pin"):
        integrity.verify_pins([lola], accept_new_data=True)
    lola_ok = integrity.Pin("lola_rdr_csv", target, digest, str(target))
    integrity.verify_pins([lola_ok], accept_new_data=False)
    raw = next(pin for pin in pins if pin.kind.startswith("raw "))
    with pytest.raises(integrity.IntegrityError, match="SHA-256"):
        integrity.verify_pins([raw], accept_new_data=False)
    integrity.verify_pins([raw], accept_new_data=True)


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


def test_preserved_spice_keeps_the_record_and_rejects_a_change() -> None:
    kernel = {
        "name": "naif0012.tls",
        "source_url": None,
        "sha256": "old",
        "bytes": 1,
        "sha256_class": "published",
        "provenance": "keep",
    }
    existing = {"spice": {"local_kernels": [kernel]}}
    with pytest.raises(integrity.IntegrityError, match="does not replace a SPICE kernel"):
        integrity.preserved_spice(existing, {"naif0012.tls": ("a" * 64, 5)})
    with pytest.raises(integrity.IntegrityError, match="does not replace a SPICE kernel"):
        integrity.preserved_spice(existing, {"naif0012.tls": ("old", 9)})
    assert existing["spice"]["local_kernels"][0] == kernel
    copied = integrity.preserved_spice(existing, {"naif0012.tls": ("old", 1)})
    assert copied["local_kernels"][0] == kernel
    assert copied["local_kernels"][0] is not kernel
    assert copied["local_kernels"][0]["sha256_class"] == "published"
    assert copied["local_kernels"][0]["provenance"] == "keep"
    with pytest.raises(integrity.IntegrityError, match="not hashed"):
        integrity.preserved_spice(existing, {})
    assert existing["spice"]["local_kernels"][0]["sha256"] == "old"
    assert existing["spice"]["local_kernels"][0]["bytes"] == 1


def _allowlisted_isis(source: Path) -> None:
    (source / "base" / "kernels" / "lsk").mkdir(parents=True)
    (source / "base" / "kernels" / "lsk" / "naif.tls").write_bytes(b"ls")
    for name in ("calibration", "translations"):
        directory = source / "lro" / name
        directory.mkdir(parents=True)
        (directory / "keep.txt").write_bytes(b"keep")
    kernels = source / "lro" / "kernels"
    for name in ("fk", "iak", "ik", "sclk", "ck", "pck", "spk", "tspk"):
        (kernels / name).mkdir(parents=True)
    (kernels / "fk" / "frames.tf").write_bytes(b"fk")


def test_isisdata_overlay_names_only_the_pinned_files(tmp_path: Path) -> None:
    source = tmp_path / "isis"
    _allowlisted_isis(source)
    (source / "lro" / "notes").mkdir()
    (source / "lro" / "notes" / "keep.txt").write_bytes(b"note")
    ck = source / "lro" / "kernels" / "ck"
    (ck / "pinned.bc").write_bytes(b"ck")
    (ck / "unpinned.bc").write_bytes(b"other")
    kernels = (
        integrity.KernelSpec("pinned.bc", "ck", ck / "pinned.bc"),
        integrity.KernelSpec("frames.tf", "fk", source / "lro" / "kernels" / "fk" / "frames.tf"),
    )
    dest = tmp_path / "overlay"
    dest.mkdir()
    integrity.write_isisdata_overlay(dest, source, kernels)
    assert (dest / "base").is_symlink()
    assert (dest / "lro" / "calibration").is_symlink()
    assert (dest / "lro" / "translations").is_symlink()
    assert not (dest / "lro" / "notes").exists()
    assert (dest / "lro" / "kernels" / "fk").is_symlink()
    assert (dest / "lro" / "kernels" / "iak").is_symlink()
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


SHAPE_KERNEL = "ldem_128ppd_Mar2011_clon180_radius_pad.cub"


def _remove_tree(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
        return
    for child in path.iterdir():
        _remove_tree(child)
    path.rmdir()


def _record(path: Path, **extra: object) -> dict[str, object]:
    record: dict[str, object] = {
        "path": str(path),
        "bytes": path.stat().st_size,
        "sha256": integrity.sha256_file(path),
    }
    record.update(extra)
    return record


def _install_study(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Tiny files and a manifest. Nothing under /mnt/common is opened."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    edrs = []
    for product_id in integrity.EDR_IDS:
        path = raw_dir / f"{product_id}.IMG"
        path.write_bytes(f"edr-{product_id}".encode())
        edrs.append(_record(path, product_id=product_id))
    lola = tmp_path / "lola.csv"
    lola.write_bytes(b"lola")
    coarse = tmp_path / "coarse.cub"
    coarse.write_bytes(b"shape-model")
    naif = tmp_path / "naif0012.tls"
    naif.write_bytes(b"naif-kernel")
    kernels = (
        integrity.KernelSpec("naif0012.tls", "ls", naif),
        integrity.KernelSpec(SHAPE_KERNEL, "model", coarse),
    )
    output_paths = {}
    outputs = {}
    for key in integrity.OUTPUT_PATHS:
        path = tmp_path / f"{key}.tif"
        path.write_bytes(key.encode())
        output_paths[key] = path
        outputs[key] = _record(path, role=key)
    repo = tmp_path / "repo"
    (repo / "results").mkdir(parents=True)
    kaguya = repo / integrity.KAGUYA_REL
    kaguya.write_bytes(b"kaguya-table")
    manifest = {
        "schema": integrity.MANIFEST_SCHEMA,
        "inputs": {
            "raw_edrs": edrs,
            "lola_rdr_csv": _record(lola),
            "coarse_dem": _record(coarse, role="mapproject prior"),
        },
        "spice": {
            "local_kernels": [
                {
                    "name": spec.name,
                    "path": str(spec.path),
                    "sha256": integrity.sha256_file(spec.path),
                    "bytes": spec.path.stat().st_size,
                    "sha256_class": "calculated",
                    "provenance": f"keep-{spec.name}",
                }
                for spec in kernels
            ]
        },
        "outputs": outputs,
        "kaguya_comparison": {
            "source": integrity.KAGUYA_REL.as_posix(),
            "sha256": integrity.sha256_file(kaguya),
            "bytes": kaguya.stat().st_size,
            "sha256_class": "calculated",
        },
    }
    manifest_file = repo / "data" / "pauli_nac_manifest_v1.json"
    manifest_file.parent.mkdir(parents=True)
    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(integrity, "KERNELS", kernels)
    monkeypatch.setattr(integrity, "RAW_DIR", raw_dir)
    monkeypatch.setattr(integrity, "LOLA_CSV", lola)
    monkeypatch.setattr(integrity, "COARSE_DEM", coarse)
    monkeypatch.setattr(integrity, "OUTPUT_PATHS", output_paths)
    monkeypatch.setattr(integrity, "manifest_path", lambda root=None: manifest_file)
    return {
        "manifest": manifest,
        "manifest_file": manifest_file,
        "kernels": kernels,
        "naif": naif,
        "coarse": coarse,
        "lola": lola,
        "raw_dir": raw_dir,
        "repo": repo,
        "output_paths": output_paths,
    }


def _save_manifest(study: dict[str, object], payload: dict[str, object]) -> None:
    path = study["manifest_file"]
    assert isinstance(path, Path)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _verify_cli(*flags: str) -> tuple[int, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    code = integrity.main(["--verify", *flags], stdout=stdout, stderr=stderr)
    return code, stderr.getvalue()


def _kernel(payload: dict[str, object], name: str) -> dict[str, object]:
    spice = payload["spice"]
    assert isinstance(spice, dict)
    listed = spice["local_kernels"]
    assert isinstance(listed, list)
    for item in listed:
        assert isinstance(item, dict)
        if item["name"] == name:
            return item
    raise AssertionError(name)


def test_hash_policy_rejects_kernels_and_comparison_inputs() -> None:
    assert integrity.hash_change_accepted("raw M1431899466LE", accept_new_data=True) is True
    assert integrity.hash_change_accepted("output aligned_dem", accept_new_data=True) is True
    assert integrity.hash_change_accepted("output aligned_dem", accept_new_data=False) is False
    for kind in (
        "spice naif0012.tls",
        f"spice {SHAPE_KERNEL}",
        "lola_rdr_csv",
        "coarse_dem",
        "kaguya comparison",
    ):
        assert integrity.hash_change_accepted(kind, accept_new_data=True) is False


def test_help_limits_accept_new_data_to_raw_images_and_derived_outputs() -> None:
    verifier = " ".join(integrity.build_parser().format_help().split())
    assert "raw NAC image" in verifier
    assert "shape model" in verifier
    extractor_help = " ".join(_extractor().build_parser().format_help().split())
    assert "derived stereo outputs" in extractor_help
    assert "never rewritten" in extractor_help


def test_verifier_rejects_kernels_and_still_accepts_a_raw_image(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    study = _install_study(tmp_path, monkeypatch)
    manifest = study["manifest"]
    assert isinstance(manifest, dict)
    code, text = _verify_cli("--accept-new-data")
    assert code == 0, text
    code, text = _verify_cli()
    assert code == 0, text

    naif = study["naif"]
    assert isinstance(naif, Path)
    original_naif = naif.read_bytes()
    naif.write_bytes(b"tampered-kernel")
    try:
        code, text = _verify_cli("--accept-new-data")
        assert code == 1
        assert "naif0012.tls" in text
        assert "does not replace this pin" in text
    finally:
        naif.write_bytes(original_naif)
    code, text = _verify_cli("--accept-new-data")
    assert code == 0, text

    payload = json.loads(json.dumps(manifest))
    _kernel(payload, SHAPE_KERNEL)["sha256"] = "1" * 64
    _save_manifest(study, payload)
    code, text = _verify_cli("--accept-new-data")
    assert code == 1
    assert "ldem_" in text
    assert "does not replace this pin" in text
    _save_manifest(study, manifest)

    payload = json.loads(json.dumps(manifest))
    payload["inputs"]["lola_rdr_csv"]["sha256"] = "2" * 64
    _save_manifest(study, payload)
    code, text = _verify_cli("--accept-new-data")
    assert code == 1
    assert "lola_rdr_csv" in text
    assert "does not replace this pin" in text

    payload = json.loads(json.dumps(manifest))
    payload["inputs"]["coarse_dem"]["sha256"] = "3" * 64
    _save_manifest(study, payload)
    code, text = _verify_cli("--accept-new-data")
    assert code == 1
    assert "coarse_dem" in text
    assert "does not replace this pin" in text
    _save_manifest(study, manifest)

    repo = study["repo"]
    assert isinstance(repo, Path)
    payload = json.loads(json.dumps(manifest))
    payload["kaguya_comparison"]["sha256"] = "4" * 64
    kaguya_file = tmp_path / "kaguya.json"
    kaguya_file.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(integrity.IntegrityError, match="does not replace this pin"):
        integrity.verify_manifest(
            kaguya_file,
            accept_new_data=True,
            include_outputs=True,
            include_kaguya=True,
            root=repo,
        )

    payload = json.loads(json.dumps(manifest))
    payload["outputs"]["aligned_dem"]["sha256"] = "5" * 64
    output_file = tmp_path / "output.json"
    output_file.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(integrity.IntegrityError, match="Pass --accept-new-data"):
        integrity.verify_manifest(output_file, accept_new_data=False, include_outputs=True, root=repo)
    integrity.verify_manifest(output_file, accept_new_data=True, include_outputs=True, root=repo)

    product_id = integrity.EDR_IDS[0]
    raw_dir = study["raw_dir"]
    assert isinstance(raw_dir, Path)
    image = raw_dir / f"{product_id}.IMG"
    image.write_bytes(b"replacement-nac-image")
    code, text = _verify_cli()
    assert code == 1
    assert product_id in text
    assert "Pass --accept-new-data" in text
    code, text = _verify_cli("--accept-new-data")
    assert code == 0, text


def test_extractor_keeps_kernel_records_and_writes_nothing_on_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    study = _install_study(tmp_path, monkeypatch)
    extractor = _extractor()
    repo = study["repo"]
    kernels = study["kernels"]
    assert isinstance(repo, Path)
    assert isinstance(kernels, tuple)
    monkeypatch.setattr(extractor, "ROOT", repo)
    monkeypatch.setattr(extractor, "KERNELS", kernels)
    manifest_file = study["manifest_file"]
    assert isinstance(manifest_file, Path)
    csv_path = repo / "data" / "pauli_nac_pilot_v1.csv"
    csv_path.write_bytes(b"ORIGINAL\n")

    def fail_main(flag: bool, needle: str) -> None:
        before_manifest = manifest_file.read_bytes()
        before_csv = csv_path.read_bytes()
        args = ["--accept-new-data"] if flag else []
        with pytest.raises(extractor.ExtractError, match=needle):
            extractor.main(args)
        assert manifest_file.read_bytes() == before_manifest
        assert csv_path.read_bytes() == before_csv

    manifest = study["manifest"]
    assert isinstance(manifest, dict)
    payload = json.loads(json.dumps(manifest))
    _kernel(payload, "naif0012.tls")["sha256"] = "a" * 64
    _save_manifest(study, payload)
    fail_main(True, "does not replace this pin")
    fail_main(False, "does not replace this pin")
    assert "naif0012.tls" in manifest_file.read_text(encoding="utf-8")

    payload = json.loads(json.dumps(manifest))
    _kernel(payload, SHAPE_KERNEL)["sha256"] = "b" * 64
    _save_manifest(study, payload)
    fail_main(True, "ldem_")
    _save_manifest(study, manifest)

    product_id = integrity.EDR_IDS[0]
    raw_dir = study["raw_dir"]
    assert isinstance(raw_dir, Path)
    image = raw_dir / f"{product_id}.IMG"
    original_image = image.read_bytes()
    image.write_bytes(b"replacement-nac-image")
    try:
        fail_main(False, "Pass --accept-new-data")
    finally:
        image.write_bytes(original_image)

    digests = extractor._kernel_digests()
    spice = manifest["spice"]
    assert isinstance(spice, dict)
    lola = _record(study["lola"])  # type: ignore[arg-type]
    coarse = _record(study["coarse"], role="mapproject prior", name=SHAPE_KERNEL)  # type: ignore[arg-type]
    raw_path = raw_dir / f"{product_id}.IMG"
    raw_record = _record(raw_path, product_id=product_id)
    output_paths = study["output_paths"]
    assert isinstance(output_paths, dict)
    aligned = output_paths["aligned_dem"]
    assert isinstance(aligned, Path)
    output = _record(aligned, role="LOLA-aligned 3.0 m/px DEM")
    kaguya_path = repo / integrity.KAGUYA_REL
    kaguya = {
        "source": integrity.KAGUYA_REL.as_posix(),
        "sha256": integrity.sha256_file(kaguya_path),
        "bytes": kaguya_path.stat().st_size,
        "sha256_class": "calculated",
    }
    existing = {
        "inputs": {
            "raw_edrs": [json.loads(json.dumps(raw_record))],
            "lola_rdr_csv": json.loads(json.dumps(lola)),
            "coarse_dem": json.loads(json.dumps(coarse)),
        },
        "outputs": {"aligned_dem": json.loads(json.dumps(output))},
        "spice": json.loads(json.dumps(spice)),
        "kaguya_comparison": json.loads(json.dumps(kaguya)),
    }
    cases = {"n": 0}

    def commit(
        *,
        accept: bool,
        digest_override: dict[str, tuple[str, int]] | None = None,
        raw_sha: str | None = None,
        output_sha: str | None = None,
        lola_sha: str | None = None,
        coarse_sha: str | None = None,
        kaguya_sha: str | None = None,
    ) -> tuple[Path, Path]:
        cases["n"] += 1
        case = tmp_path / f"commit-{cases['n']}"
        case.mkdir()
        case_csv = case / "metrics.csv"
        case_json = case / "manifest.json"
        case_csv.write_bytes(b"ORIGINAL\n")
        case_json.write_bytes(b"ORIGINAL\n")
        use_digests = dict(digests)
        if digest_override:
            use_digests.update(digest_override)
        use_raw = json.loads(json.dumps(raw_record))
        if raw_sha is not None:
            use_raw["sha256"] = raw_sha
        use_lola = json.loads(json.dumps(lola))
        if lola_sha is not None:
            use_lola["sha256"] = lola_sha
        use_coarse = json.loads(json.dumps(coarse))
        if coarse_sha is not None:
            use_coarse["sha256"] = coarse_sha
        use_output = json.loads(json.dumps(output))
        if output_sha is not None:
            use_output["sha256"] = output_sha
        use_kaguya = json.loads(json.dumps(kaguya))
        if kaguya_sha is not None:
            use_kaguya["sha256"] = kaguya_sha
        proposed = {
            "schema": integrity.MANIFEST_SCHEMA,
            "inputs": {"raw_edrs": [use_raw], "lola_rdr_csv": use_lola, "coarse_dem": None},
            "outputs": {},
        }
        extractor.commit_checked_manifest(
            json.loads(json.dumps(existing)),
            proposed,
            accept_new_data=accept,
            digests=use_digests,
            edrs=[use_raw],
            lola=use_lola,
            coarse=use_coarse,
            outputs={"aligned_dem": use_output},
            kaguya_comparison=use_kaguya,
            rows=[],
            csv_path=case_csv,
            json_path=case_json,
        )
        return case_csv, case_json

    def unchanged(match: str, **kwargs: object) -> None:
        case_n = cases["n"] + 1
        with pytest.raises(extractor.ExtractError, match=match):
            commit(**kwargs)  # type: ignore[arg-type]
        case = tmp_path / f"commit-{case_n}"
        assert (case / "metrics.csv").read_bytes() == b"ORIGINAL\n"
        assert (case / "manifest.json").read_bytes() == b"ORIGINAL\n"

    naif_digest, naif_size = digests["naif0012.tls"]
    shape_digest, shape_size = digests[SHAPE_KERNEL]
    for accept in (False, True):
        unchanged(
            "does not replace a SPICE kernel",
            accept=accept,
            digest_override={"naif0012.tls": ("c" * 64, naif_size)},
        )
        unchanged(
            "does not replace a SPICE kernel",
            accept=accept,
            digest_override={"naif0012.tls": (naif_digest, naif_size + 1)},
        )
    unchanged(
        "ldem_",
        accept=True,
        digest_override={SHAPE_KERNEL: ("d" * 64, shape_size)},
    )
    unchanged("does not replace this pin", accept=True, lola_sha="e" * 64)
    unchanged("does not replace this pin", accept=True, coarse_sha="f" * 64)
    unchanged("does not replace this pin", accept=True, kaguya_sha="0" * 64)
    unchanged("Pass --accept-new-data", accept=False, raw_sha="9" * 64)
    unchanged("Pass --accept-new-data", accept=False, output_sha="8" * 64)
    unchanged(
        "does not replace a SPICE kernel",
        accept=True,
        raw_sha="9" * 64,
        digest_override={"naif0012.tls": ("c" * 64, naif_size)},
    )

    def written_spice(case_json: Path, raw_sha: str | None = None, output_sha: str | None = None) -> None:
        assert case_json.with_name("metrics.csv").read_bytes() != b"ORIGINAL\n"
        written = json.loads(case_json.read_text(encoding="utf-8"))
        assert written["spice"] == spice
        assert written["spice"]["local_kernels"][0]["sha256"] == naif_digest
        assert written["spice"]["local_kernels"][0]["bytes"] == naif_size
        assert written["spice"]["local_kernels"][0]["provenance"] == f"keep-naif0012.tls"
        assert written["spice"]["local_kernels"][0]["sha256_class"] == "calculated"
        shape = next(item for item in written["spice"]["local_kernels"] if item["name"] == SHAPE_KERNEL)
        assert shape["sha256"] == shape_digest
        assert shape["bytes"] == shape_size
        assert shape["provenance"] == f"keep-{SHAPE_KERNEL}"
        if raw_sha is not None:
            assert written["inputs"]["raw_edrs"][0]["sha256"] == raw_sha
        if output_sha is not None:
            assert written["outputs"]["aligned_dem"]["sha256"] == output_sha

    _, good_json = commit(accept=False)
    written_spice(good_json)
    _, raw_json = commit(accept=True, raw_sha="9" * 64)
    written_spice(raw_json, raw_sha="9" * 64)
    _, output_json = commit(accept=True, output_sha="8" * 64)
    written_spice(output_json, output_sha="8" * 64)


def test_overlay_skips_names_outside_the_allowlist(tmp_path: Path) -> None:
    source = tmp_path / "isis"
    _allowlisted_isis(source)
    (source / "kernels-untrusted-20270101").mkdir()
    (source / "kernels-untrusted-20270101" / "bad.bc").write_bytes(b"bad")
    (source / "surprise.txt").write_bytes(b"no")
    lro = source / "lro"
    (lro / "kernels-untrusted-20270101").mkdir()
    (lro / "about.xml").write_bytes(b"<about/>")
    (lro / "print.prt").write_bytes(b"session log")
    (lro / "testData").mkdir()
    (lro / "notes").mkdir()
    kernel_root = lro / "kernels"
    (kernel_root / "kernels-untrusted-20270101").mkdir()
    (kernel_root / "extra").mkdir()
    ck = kernel_root / "ck"
    (ck / "pinned.bc").write_bytes(b"ck")
    (ck / "unpinned.bc").write_bytes(b"other")
    dest = tmp_path / "overlay"
    dest.mkdir()
    integrity.write_isisdata_overlay(
        dest,
        source,
        (integrity.KernelSpec("pinned.bc", "ck", ck / "pinned.bc"),),
    )
    absent = (
        "kernels-untrusted-20270101",
        "surprise.txt",
        "lro/kernels-untrusted-20270101",
        "lro/about.xml",
        "lro/print.prt",
        "lro/testData",
        "lro/notes",
        "lro/kernels/kernels-untrusted-20270101",
        "lro/kernels/extra",
        "lro/kernels/ck/unpinned.bc",
    )
    for relative in absent:
        assert not (dest / relative).exists(), relative
    assert (dest / "base").is_symlink()
    assert (dest / "base").resolve() == (source / "base").resolve()
    assert not (dest / "lro").is_symlink()
    assert (dest / "lro" / "calibration").is_symlink()
    assert (dest / "lro" / "calibration").resolve() == (source / "lro" / "calibration").resolve()
    assert (dest / "lro" / "translations").is_symlink()
    assert not (dest / "lro" / "kernels").is_symlink()
    for name in ("fk", "iak", "ik", "sclk"):
        link = dest / "lro" / "kernels" / name
        assert link.is_symlink()
        assert link.resolve() == (kernel_root / name).resolve()
    pinned = dest / "lro" / "kernels" / "ck" / "pinned.bc"
    assert pinned.is_symlink()
    assert pinned.read_bytes() == b"ck"
    names = sorted(path.name for path in (dest / "lro" / "kernels" / "ck").iterdir())
    assert names == ["kernels.0001.db", "pinned.bc"]
    database = (dest / "lro" / "kernels" / "ck" / "kernels.0001.db").read_text(encoding="utf-8")
    assert "unpinned" not in database
    assert "kernels-untrusted" not in database


def test_overlay_rejects_symlinks_and_excluded_roots(tmp_path: Path) -> None:
    for name in ("base", "calibration", "fk"):
        source = tmp_path / name / "isis"
        _allowlisted_isis(source)
        trusted = tmp_path / name / "trusted"
        trusted.mkdir(parents=True)
        (trusted / "keep.txt").write_bytes(b"trusted")
        if name == "base":
            target = source / "base"
        elif name == "calibration":
            target = source / "lro" / "calibration"
        else:
            target = source / "lro" / "kernels" / "fk"
        _remove_tree(target)
        target.symlink_to(trusted, target_is_directory=True)
        dest = tmp_path / name / "overlay"
        dest.mkdir(parents=True)
        with pytest.raises(integrity.IntegrityError, match="symlink"):
            integrity.write_isisdata_overlay(dest, source, ())
        assert list(dest.iterdir()) == []

    source = tmp_path / "pinned-link" / "isis"
    _allowlisted_isis(source)
    pinned = source / "lro" / "kernels" / "ck" / "pinned.bc"
    pinned.write_bytes(b"ck")
    outside = tmp_path / "pinned-link" / "outside.bc"
    outside.write_bytes(b"elsewhere")
    pinned.unlink()
    pinned.symlink_to(outside)
    dest = tmp_path / "pinned-link" / "overlay"
    dest.mkdir(parents=True)
    with pytest.raises(integrity.IntegrityError, match="symlink"):
        integrity.write_isisdata_overlay(
            dest,
            source,
            (integrity.KernelSpec("pinned.bc", "ck", pinned),),
        )
    assert list(dest.iterdir()) == []

    for source in (tmp_path / "quarantine" / "isis", tmp_path / "kernels-untrusted-20270101"):
        source.mkdir(parents=True)
        dest = source.parent / "overlay"
        dest.mkdir()
        with pytest.raises(integrity.IntegrityError, match="untrusted"):
            integrity.write_isisdata_overlay(dest, source, ())
        assert list(dest.iterdir()) == []
