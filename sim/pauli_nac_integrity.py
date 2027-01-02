"""Pin checks, safe writes, and the local spiceinit configuration.

The pipeline and the metric extractor call this module. Paths that the
tools may open are hardcoded here. A path stored in the manifest is
compared with that constant and is never opened.

SHA-256 values live in data/pauli_nac_manifest_v1.json. This module does
not carry a second copy of those hashes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence, TextIO

DATA_ROOT = Path("/mnt/common/projects/lunar-21cm-array-data")
ISISDATA = DATA_ROOT / "isisdata"
RAW_DIR = DATA_ROOT / "pauli-nac" / "raw"
LOLA_CSV = DATA_ROOT / "pauli-nac" / "lola" / "pauli_lola_rdr.csv"
RUN_DIR = DATA_ROOT / "pauli-nac" / "run1"
COARSE_DEM = ISISDATA / "base" / "dems" / "ldem_128ppd_Mar2011_clon180_radius_pad.cub"
ALIGNED_DEM = RUN_DIR / "dem_aligned" / "pauli_nac_3m_aligned-DEM.tif"
ALIGNED_IE = RUN_DIR / "dem_aligned" / "pauli_nac_3m_aligned-IntersectionErr.tif"
RAW_DEM = RUN_DIR / "dem_raw" / "pauli_nac_3m_raw-DEM.tif"
RAW_DRG = RUN_DIR / "dem_raw" / "pauli_nac_3m_raw-DRG.tif"
KAGUYA_REL = Path("results/kaguya_tc_comparison_v1.csv")
LABEL_PREFIX_BYTES = 8192
MANIFEST_SCHEMA = "pauli_nac_manifest_v1"
USGS_KERNEL_URL = "https://asc-isisdata.s3.us-west-2.amazonaws.com/usgs_data/lro/kernels"

# spiceinit.xml group "User Override of System Kernels", then the shape model.
# Repeated files for one parameter stay in the order recorded by run 1.
SPICEINIT_PARAMETER_ORDER = (
    "ls",
    "pck",
    "tspk",
    "ik",
    "sclk",
    "ck",
    "fk",
    "spk",
    "iak",
)


class IntegrityError(RuntimeError):
    """A pin, a path, or a write destination is not safe to use."""


@dataclass(frozen=True)
class KernelSpec:
    """One local file passed to spiceinit. `parameter` is the ISIS name."""

    name: str
    parameter: str
    path: Path


@dataclass(frozen=True)
class Pin:
    """A hardcoded file and the hash recorded for it. `recorded_sha` None means the entry is absent."""

    kind: str
    path: Path
    recorded_sha: str | None
    recorded_path: str | None = None


KERNELS: tuple[KernelSpec, ...] = (
    KernelSpec("naif0012.tls", "ls", ISISDATA / "base/kernels/lsk/naif0012.tls"),
    KernelSpec("pck00009.tpc", "pck", ISISDATA / "base/kernels/pck/pck00009.tpc"),
    KernelSpec("moon_080317.tf", "pck", ISISDATA / "lro/kernels/pck/moon_080317.tf"),
    KernelSpec("moon_assoc_me.tf", "pck", ISISDATA / "lro/kernels/pck/moon_assoc_me.tf"),
    KernelSpec(
        "moon_pa_de421_1900-2050.bpc",
        "tspk",
        ISISDATA / "lro/kernels/tspk/moon_pa_de421_1900-2050.bpc",
    ),
    KernelSpec("de421.bsp", "tspk", ISISDATA / "lro/kernels/tspk/de421.bsp"),
    KernelSpec("lro_lroc_v20.ti", "ik", ISISDATA / "lro/kernels/ik/lro_lroc_v20.ti"),
    KernelSpec(
        "lro_clkcor_2026307_v00.tsc",
        "sclk",
        ISISDATA / "lro/kernels/sclk/lro_clkcor_2026307_v00.tsc",
    ),
    KernelSpec(
        "soc31_2023055_2023056_v01.bc",
        "ck",
        ISISDATA / "lro/kernels/ck/soc31_2023055_2023056_v01.bc",
    ),
    KernelSpec(
        "moc42r_2023031_2023060_v01.bc",
        "ck",
        ISISDATA / "lro/kernels/ck/moc42r_2023031_2023060_v01.bc",
    ),
    KernelSpec(
        "lro_frames_2014049_v01.tf",
        "fk",
        ISISDATA / "lro/kernels/fk/lro_frames_2014049_v01.tf",
    ),
    KernelSpec(
        "fdf29r_2023032_2023060_v01.bsp",
        "spk",
        ISISDATA / "lro/kernels/spk/fdf29r_2023032_2023060_v01.bsp",
    ),
    KernelSpec(
        "lro_instrumentAddendum_v05.ti",
        "iak",
        ISISDATA / "lro/kernels/iak/lro_instrumentAddendum_v05.ti",
    ),
    KernelSpec("ldem_128ppd_Mar2011_clon180_radius_pad.cub", "model", COARSE_DEM),
)

EDR_IDS = (
    "M1431899466LE",
    "M1431899466RE",
    "M1431913497LE",
    "M1431913497RE",
)

OUTPUT_PATHS = {
    "aligned_dem": ALIGNED_DEM,
    "aligned_intersection_err": ALIGNED_IE,
    "raw_dem": RAW_DEM,
    "raw_drg": RAW_DRG,
}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def manifest_path(root: Path | None = None) -> Path:
    return (repo_root() if root is None else root) / "data" / "pauli_nac_manifest_v1.json"


def assert_no_symlink(path: Path) -> None:
    """Reject `path` and every existing ancestor that is a symlink, including a dangling link."""
    current = path
    while True:
        if current.is_symlink():
            raise IntegrityError(f"refusing symlink: {current}")
        parent = current.parent
        if parent == current:
            return
        current = parent


def sha256_file(path: Path) -> str:
    """Hash a regular file. A symlink is refused before it is opened."""
    assert_no_symlink(path)
    if not path.exists() or not path.is_file():
        raise IntegrityError(f"missing regular file: {path}")
    digest = hashlib.sha256()
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise IntegrityError(f"refusing read of {path}: {exc}") from exc
    try:
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            while True:
                blob = handle.read(1 << 20)
                if not blob:
                    break
                digest.update(blob)
    finally:
        if fd >= 0:
            os.close(fd)
    return digest.hexdigest()


def file_size(path: Path) -> int:
    assert_no_symlink(path)
    if not path.is_file():
        raise IntegrityError(f"missing regular file: {path}")
    return path.stat().st_size


def read_prefix(path: Path, limit: int = LABEL_PREFIX_BYTES) -> bytes:
    """Read at most `limit` bytes. The file is not loaded past that prefix."""
    if limit < 0:
        raise IntegrityError("negative prefix")
    assert_no_symlink(path)
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise IntegrityError(f"refusing read of {path}: {exc}") from exc
    try:
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            return handle.read(limit)
    finally:
        if fd >= 0:
            os.close(fd)


def hash_change_accepted(kind: str, *, accept_new_data: bool) -> bool:
    """Return whether --accept-new-data may record a new hash for this pin.

    The flag covers raw NAC images and derived stereo outputs only. Every
    other pin stays fixed, including SPICE kernels and the local shape model,
    the LOLA CSV, the coarse DEM, and the Kaguya comparison.
    """
    if not accept_new_data:
        return False
    return kind.startswith("raw ") or kind.startswith("output ")


def require_pin(kind: str, got: str, recorded: str | None, *, accept_new_data: bool) -> None:
    """Fail when the manifest hash is missing or different.

    --accept-new-data is not a blanket waiver. hash_change_accepted decides
    which kinds the flag may record. Callers that must fail closed on a
    missing entry reject that case before calling this function.
    """
    if recorded == got:
        return
    if hash_change_accepted(kind, accept_new_data=accept_new_data):
        return
    waivable = kind.startswith("raw ") or kind.startswith("output ")
    if recorded is None:
        if waivable:
            raise IntegrityError(
                f"{kind} has no SHA-256 in the manifest; pass --accept-new-data to record it"
            )
        raise IntegrityError(f"{kind} has no SHA-256 in the manifest")
    if waivable:
        advice = "Pass --accept-new-data to record the new hash"
    else:
        advice = "--accept-new-data does not replace this pin"
    raise IntegrityError(f"{kind} SHA-256 is {got}; manifest has {recorded}. {advice}")


def write_bytes_atomic(path: Path, blob: bytes) -> None:
    """Write an exclusive temp file in the destination directory and rename it.

    Symlinked destinations, symlinked directories, and symlinked ancestors are
    refused, including dangling links. An existing regular file keeps its mode.
    The temp file is removed if the write does not finish.
    """
    assert_no_symlink(path)
    directory = path.parent
    assert_no_symlink(directory)
    if directory.is_symlink():
        raise IntegrityError(f"refusing symlinked directory: {directory}")
    if not directory.exists():
        directory.mkdir(parents=True)
    if directory.is_symlink() or not directory.is_dir():
        raise IntegrityError(f"refusing write outside a real directory: {directory}")
    if path.is_symlink():
        raise IntegrityError(f"refusing symlinked path: {path}")
    mode: int | None = None
    if path.exists():
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise IntegrityError(f"refusing to replace non-regular file: {path}")
        mode = stat.S_IMODE(info.st_mode)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=directory)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(blob)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(tmp_path, mode)
        if path.is_symlink():
            raise IntegrityError(f"refusing symlinked path: {path}")
        os.replace(tmp_path, path)
    except Exception:
        if fd >= 0:
            os.close(fd)
        if tmp_path.is_symlink() or tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _sha_field(entry: Mapping[str, object] | None) -> str | None:
    if not isinstance(entry, dict):
        return None
    value = entry.get("sha256")
    if not isinstance(value, str) or not value:
        return None
    return value


def _path_field(entry: Mapping[str, object] | None) -> str | None:
    if not isinstance(entry, dict):
        return None
    value = entry.get("path")
    if not isinstance(value, str) or not value:
        return None
    return value


def input_pins(manifest: Mapping[str, object], paths: Mapping[str, Path] | None = None) -> list[Pin]:
    """Pins for the four EDRs, the LOLA CSV, and the coarse DEM.

    `paths` overrides the hardcoded locations in tests. The manifest's own
    path strings are not opened.
    """
    table = dict(paths) if paths is not None else {product_id: RAW_DIR / f"{product_id}.IMG" for product_id in EDR_IDS}
    if paths is None:
        table["lola_rdr_csv"] = LOLA_CSV
        table["coarse_dem"] = COARSE_DEM
    inputs = manifest.get("inputs")
    if not isinstance(inputs, dict):
        raise IntegrityError("inputs entry is missing")
    edrs = inputs.get("raw_edrs")
    if not isinstance(edrs, list):
        raise IntegrityError("inputs.raw_edrs entry is missing")
    by_product: dict[str, Mapping[str, object]] = {}
    for item in edrs:
        if isinstance(item, dict) and isinstance(item.get("product_id"), str):
            product_id = str(item["product_id"])
            if product_id in by_product:
                raise IntegrityError(f"duplicate raw EDR entry {product_id}")
            by_product[product_id] = item
    pins: list[Pin] = []
    for product_id in EDR_IDS:
        path = table.get(product_id)
        if path is None:
            raise IntegrityError(f"no hardcoded path for raw {product_id}")
        entry = by_product.get(product_id)
        pins.append(Pin(f"raw {product_id}", path, _sha_field(entry), _path_field(entry)))
    for key in ("lola_rdr_csv", "coarse_dem"):
        path = table.get(key)
        if path is None:
            raise IntegrityError(f"no hardcoded path for {key}")
        entry = inputs.get(key)
        entry_map = entry if isinstance(entry, dict) else None
        pins.append(Pin(key, path, _sha_field(entry_map), _path_field(entry_map)))
    return pins


def spice_pins(manifest: Mapping[str, object], kernels: Sequence[KernelSpec] | None = None) -> list[Pin]:
    """Pins for the local SPICE files. Missing or extra names fail closed.

    The kernel list is read when the function runs, so a test can replace
    KERNELS before the verifier opens a path.
    """
    if kernels is None:
        kernels = KERNELS
    spice = manifest.get("spice")
    if not isinstance(spice, dict):
        raise IntegrityError("spice entry is missing")
    listed = spice.get("local_kernels")
    if not isinstance(listed, list):
        raise IntegrityError("spice.local_kernels entry is missing")
    by_name: dict[str, Mapping[str, object]] = {}
    for item in listed:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise IntegrityError("spice kernel entry is missing a name")
        name = str(item["name"])
        if name in by_name:
            raise IntegrityError(f"duplicate spice kernel {name}")
        by_name[name] = item
    expected = {spec.name for spec in kernels}
    if set(by_name) != expected:
        missing = sorted(expected - set(by_name))
        extra = sorted(set(by_name) - expected)
        raise IntegrityError(f"spice kernel set mismatch missing={missing} extra={extra}")
    pins: list[Pin] = []
    for spec in kernels:
        entry = by_name[spec.name]
        pins.append(Pin(f"spice {spec.name}", spec.path, _sha_field(entry), _path_field(entry)))
    return pins


def output_pins(manifest: Mapping[str, object], paths: Mapping[str, Path] | None = None) -> list[Pin]:
    table = dict(paths) if paths is not None else dict(OUTPUT_PATHS)
    outputs = manifest.get("outputs")
    if not isinstance(outputs, dict):
        raise IntegrityError("outputs entry is missing")
    pins: list[Pin] = []
    for key, path in table.items():
        entry = outputs.get(key)
        entry_map = entry if isinstance(entry, dict) else None
        pins.append(Pin(f"output {key}", path, _sha_field(entry_map), _path_field(entry_map)))
    return pins


def kaguya_pin(manifest: Mapping[str, object], root: Path) -> Pin:
    """The in-repo Kaguya comparison table. The recorded source must be that relative path."""
    section = manifest.get("kaguya_comparison")
    if not isinstance(section, dict):
        raise IntegrityError("kaguya_comparison entry is missing")
    source = section.get("source")
    if source != KAGUYA_REL.as_posix():
        raise IntegrityError(
            f"kaguya comparison source is {source!r}; expected {KAGUYA_REL.as_posix()}"
        )
    return Pin("kaguya comparison", root / KAGUYA_REL, _sha_field(section), None)


def verify_pins(pins: Sequence[Pin], *, accept_new_data: bool) -> None:
    """Hash each hardcoded file and compare it with the manifest.

    A missing file, a symlink, a missing manifest entry, or a manifest path
    that disagrees with the hardcoded path fails even when --accept-new-data
    is set. The flag may accept a different hash only for a raw NAC image or
    a derived stereo output. SPICE kernels, including the shape model, the
    LOLA CSV, the coarse DEM, and the Kaguya comparison stay pinned.
    """
    hashed: dict[Path, str] = {}
    for pin in pins:
        if pin.recorded_sha is None:
            raise IntegrityError(f"{pin.kind} has no SHA-256 in the manifest")
        if pin.recorded_path is not None and pin.recorded_path != str(pin.path):
            raise IntegrityError(
                f"{pin.kind} manifest path {pin.recorded_path} does not match the pinned path {pin.path}"
            )
        assert_no_symlink(pin.path)
        if not pin.path.is_file():
            raise IntegrityError(f"{pin.kind} is missing: {pin.path}")
        digest = hashed.get(pin.path)
        if digest is None:
            digest = sha256_file(pin.path)
            hashed[pin.path] = digest
        require_pin(pin.kind, digest, pin.recorded_sha, accept_new_data=accept_new_data)


def load_manifest(path: Path) -> dict[str, object]:
    assert_no_symlink(path)
    if not path.is_file():
        raise IntegrityError(f"manifest is missing: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise IntegrityError(f"manifest is not valid JSON: {path}") from exc
    if not isinstance(payload, dict):
        raise IntegrityError("manifest is not an object")
    if payload.get("schema") != MANIFEST_SCHEMA:
        raise IntegrityError("manifest schema is not pauli_nac_manifest_v1")
    return payload


def verify_manifest(
    path: Path,
    *,
    accept_new_data: bool,
    include_outputs: bool = False,
    include_kaguya: bool = False,
    root: Path | None = None,
) -> dict[str, object]:
    manifest = load_manifest(path)
    study_root = repo_root() if root is None else root
    pins = input_pins(manifest) + spice_pins(manifest)
    if include_kaguya:
        pins.append(kaguya_pin(manifest, study_root))
    if include_outputs:
        pins.extend(output_pins(manifest))
    verify_pins(pins, accept_new_data=accept_new_data)
    return manifest


def spiceinit_options(
    kernels: Sequence[KernelSpec] = KERNELS,
    shape_model: Path = COARSE_DEM,
) -> str:
    """spiceinit arguments: web=no, explicit kernels, and a local shape model.

    ISIS reads a repeated filename parameter as a list inside parentheses.
    Single quotes keep that list intact when lronac2mosaic runs spiceinit
    through a shell. Parameter order follows spiceinit.xml.
    """
    grouped: dict[str, list[str]] = {name: [] for name in SPICEINIT_PARAMETER_ORDER}
    for spec in kernels:
        if spec.parameter == "model":
            continue
        if spec.parameter not in grouped:
            raise IntegrityError(f"unknown spiceinit parameter {spec.parameter}")
        grouped[spec.parameter].append(str(spec.path))
    tokens = ["web=no"]
    for parameter in SPICEINIT_PARAMETER_ORDER:
        files = grouped[parameter]
        if not files:
            raise IntegrityError(f"spiceinit parameter {parameter} has no pinned file")
        if len(files) == 1:
            tokens.append(f"{parameter}={files[0]}")
        else:
            tokens.append(f"{parameter}='({','.join(files)})'")
    if shape_model != COARSE_DEM and kernels is KERNELS:
        raise IntegrityError("the pinned shape model is the coarse DEM")
    tokens.append("shape=user")
    tokens.append(f"model={shape_model}")
    text = " ".join(tokens)
    if "web=yes" in text or "web=no" not in text:
        raise IntegrityError("spiceinit options do not force web=no")
    return text


# ISIS loadSystemDb reads kernels.????.db from every kernel directory that
# exists. These four directories hold pinned files and no database. The
# object names are the ones KernelDb expects.
OVERLAY_DB_OBJECTS = {
    "pck": "TargetAttitudeShape",
    "tspk": "TargetPosition",
    "ck": "InstrumentPointing",
    "spk": "InstrumentPosition",
}

# Entries the temporary ISISDATA root may link. The ISIS 10.0.0 library does
# not reference about.xml, so lro/about.xml, the kerneldbgen print.prt, and
# testData are omitted. kernels-untrusted-* is not on this list.
OVERLAY_ROOT_DIRS = ("base", "lro")
OVERLAY_LRO_DIRS = ("calibration", "kernels", "translations")
OVERLAY_KERNEL_LINK_DIRS = ("fk", "iak", "ik", "sclk")


def _path_is_untrusted(path: Path) -> bool:
    for part in path.parts:
        if part == "quarantine" or "untrusted" in part:
            return True
    return False


def _require_trusted_directory(path: Path) -> None:
    """Refuse a missing directory, a symlink, or a resolved quarantine or untrusted path."""
    if path.is_symlink():
        raise IntegrityError(f"refusing symlink: {path}")
    assert_no_symlink(path)
    if not path.is_dir():
        raise IntegrityError(f"overlay entry is missing: {path}")
    resolved = path.resolve()
    if _path_is_untrusted(resolved):
        raise IntegrityError(f"refusing untrusted path: {resolved}")


def _require_trusted_file(path: Path) -> None:
    if path.is_symlink():
        raise IntegrityError(f"refusing symlink: {path}")
    assert_no_symlink(path)
    if not path.is_file():
        raise IntegrityError(f"missing kernel {path}")
    resolved = path.resolve()
    if _path_is_untrusted(resolved):
        raise IntegrityError(f"refusing untrusted path: {resolved}")


def overlay_db_text(object_name: str, files: Sequence[tuple[str, str]]) -> str:
    """PVL kernel database that names only the given mission-relative files."""
    lines = [f"Object = {object_name}", "  Group = Selection"]
    for mission, relative in files:
        lines.append(f'    File = ("{mission}", "{relative}")')
    lines.extend(["  EndGroup", "EndObject", ""])
    return "\n".join(lines)


def write_isisdata_overlay(
    dest: Path,
    source: Path = ISISDATA,
    kernels: Sequence[KernelSpec] = KERNELS,
) -> None:
    """Build a temporary ISISDATA root. The installed tree is not modified.

    Only the allowlisted directories are linked. ck, pck, spk, and tspk are
    real directories of symlinks to the pinned files plus a kernels.0001.db
    that names only those files. A symlink, or a path that resolves into a
    quarantine or untrusted directory, is rejected before any link is made.
    """
    assert_no_symlink(dest)
    _require_trusted_directory(source)
    if dest.exists():
        if not dest.is_dir():
            raise IntegrityError(f"overlay destination is not a directory: {dest}")
        if any(dest.iterdir()):
            raise IntegrityError(f"overlay destination is not empty: {dest}")
    else:
        dest.mkdir()
    try:
        dest.resolve().relative_to(source.resolve())
    except ValueError:
        pass
    else:
        raise IntegrityError("overlay destination must be outside the ISIS data root")
    by_kind: dict[str, list[tuple[str, str, Path]]] = {kind: [] for kind in OVERLAY_DB_OBJECTS}
    for spec in kernels:
        if spec.parameter == "model":
            continue
        try:
            relative = spec.path.relative_to(source)
        except ValueError as exc:
            raise IntegrityError(f"{spec.name} is outside the ISIS data root") from exc
        parts = relative.parts
        if len(parts) == 4 and parts[0] == "lro" and parts[1] == "kernels" and parts[2] in by_kind:
            mission_relative = Path(*parts[1:]).as_posix()
            by_kind[parts[2]].append((parts[0], mission_relative, spec.path))
    for files in by_kind.values():
        for _mission, _relative, path in files:
            _require_trusted_file(path)
    lro_source = source / "lro"
    kernels_source = lro_source / "kernels"
    for name in OVERLAY_ROOT_DIRS:
        if name == "lro":
            continue
        _require_trusted_directory(source / name)
    _require_trusted_directory(lro_source)
    for name in OVERLAY_LRO_DIRS:
        if name == "kernels":
            continue
        _require_trusted_directory(lro_source / name)
    _require_trusted_directory(kernels_source)
    for name in (*OVERLAY_KERNEL_LINK_DIRS, *OVERLAY_DB_OBJECTS):
        _require_trusted_directory(kernels_source / name)
    for name in OVERLAY_ROOT_DIRS:
        if name == "lro":
            continue
        entry = source / name
        (dest / name).symlink_to(entry, target_is_directory=True)
    lro_dest = dest / "lro"
    lro_dest.mkdir()
    for name in OVERLAY_LRO_DIRS:
        if name == "kernels":
            continue
        entry = lro_source / name
        (lro_dest / name).symlink_to(entry, target_is_directory=True)
    kernels_dest = lro_dest / "kernels"
    kernels_dest.mkdir()
    for name in OVERLAY_KERNEL_LINK_DIRS:
        entry = kernels_source / name
        (kernels_dest / name).symlink_to(entry, target_is_directory=True)
    for kind, object_name in OVERLAY_DB_OBJECTS.items():
        files = by_kind[kind]
        if not files:
            continue
        kind_dest = kernels_dest / kind
        kind_dest.mkdir()
        for _mission, _relative, path in files:
            link = kind_dest / path.name
            link.symlink_to(path)
        text = overlay_db_text(object_name, [(mission, relative) for mission, relative, _path in files])
        write_bytes_atomic(kind_dest / "kernels.0001.db", text.encode("utf-8"))


def preserved_spice(
    existing: Mapping[str, object],
    digests: Mapping[str, tuple[str, int]],
) -> dict[str, object]:
    """Copy the pinned SPICE section exactly.

    Recorded hashes, sizes, and every other field stay as they are.
    --accept-new-data does not rewrite them. A different hash or size raises
    before the caller writes.
    """
    spice = existing.get("spice")
    if not isinstance(spice, dict):
        raise IntegrityError("spice entry is missing")
    copied = json.loads(json.dumps(spice))
    kernels = copied.get("local_kernels")
    if not isinstance(kernels, list):
        raise IntegrityError("spice.local_kernels entry is missing")
    seen: set[str] = set()
    for item in kernels:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise IntegrityError("spice kernel entry is missing a name")
        name = str(item["name"])
        if name not in digests:
            raise IntegrityError(f"spice kernel {name} was not hashed")
        seen.add(name)
        digest, size = digests[name]
        if item.get("sha256") != digest or item.get("bytes") != size:
            raise IntegrityError(
                f"spice kernel {name} SHA-256 or size does not match the manifest. "
                "--accept-new-data does not replace a SPICE kernel"
            )
    if seen != set(digests):
        raise IntegrityError("spice digest set does not match local_kernels")
    return copied


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check Pauli NAC inputs and SPICE kernels against the manifest. Does not run stereo."
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Hash the hardcoded inputs and SPICE kernels. Read-only. Does not start the pipeline.",
    )
    parser.add_argument(
        "--print-spiceinit-options",
        action="store_true",
        help="Print the pinned spiceinit argument string.",
    )
    parser.add_argument(
        "--accept-new-data",
        action="store_true",
        help=(
            "With --verify, accept a different SHA-256 for a raw NAC image only. "
            "SPICE kernels, including the shape model, the LOLA CSV, and the coarse DEM stay pinned. "
            "A missing file or manifest entry still fails."
        ),
    )
    parser.add_argument(
        "--write-isisdata-overlay",
        type=Path,
        help="Write a temporary ISISDATA root into this empty directory. Does not modify the installed tree.",
    )
    return parser


def main(argv: Sequence[str] | None = None, stdout: TextIO | None = None, stderr: TextIO | None = None) -> int:
    if stdout is None:
        stdout = sys.stdout
    if stderr is None:
        stderr = sys.stderr
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if args.accept_new_data and not args.verify:
        print(
            "--accept-new-data does not start the pipeline and does not verify on its own.",
            file=stderr,
        )
        return 2
    if (
        not args.verify
        and not args.print_spiceinit_options
        and args.write_isisdata_overlay is None
    ):
        print(
            "pass --verify, --print-spiceinit-options, --write-isisdata-overlay, or a combination",
            file=stderr,
        )
        return 2
    try:
        if args.verify:
            verify_manifest(manifest_path(), accept_new_data=args.accept_new_data)
            print("verified inputs and SPICE kernels against the manifest", file=stdout)
        if args.print_spiceinit_options:
            print(spiceinit_options(), file=stdout)
        if args.write_isisdata_overlay is not None:
            write_isisdata_overlay(args.write_isisdata_overlay)
            print(f"wrote ISIS data overlay {args.write_isisdata_overlay}", file=stdout)
    except IntegrityError as exc:
        print(f"error: {exc}", file=stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
