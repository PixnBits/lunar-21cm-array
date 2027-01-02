"""Fetch and pin Kaguya Terrain Camera DTM tiles.

The only allowed host is data.darts.isas.jaxa.jp, over HTTPS. Labels are
capped at 65536 bytes. Each image must be exactly 12288 by 12288 big-endian
int16 samples (301989888 bytes). Bytes are streamed to an exclusive temp
file in the external cache, hashed while they are written, and published
with os.replace. A SHA-256 that is missing or different from
data/kaguya_tc_manifest_v1.json is an error unless --accept-new-data is set.

Raw tiles stay in the cache directory. This module does not write them
into the repository. A new cache directory is mode 0700, independent of
umask. An existing cache owned by another user, or writable by group or
others, is refused. This module does not chmod an existing cache. The
owner must restrict that directory to mode 0700, for example
``chmod 0700 <cache>``, without changing the files inside it. Downloaded
cache files are mode 0600. Replacing a repository output keeps that
file's permission bits.
"""

from __future__ import annotations

import array
import hashlib
import http.client
import math
import os
import stat
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, TextIO

from sim.extract_sites import ExtractError, _as_float, _as_int, _objects_by_name, parse_pds3_pairs

ALLOWED_HOST = "data.darts.isas.jaxa.jp"
USER_AGENT = "lunar-21cm-array/kaguya_tc"
DATASET_ID = "SLN-L-TC-5-DTM-MAP-V2.0"
LINES = 12288
SAMPLES = 12288
SAMPLE_BYTES = 2
IMAGE_BYTES = LINES * SAMPLES * SAMPLE_BYTES
LABEL_BYTE_CAP = 65_536
REDIRECT_BODY_CAP = 65_536
MAP_RESOLUTION = 4096.0
BODY_RADIUS_KM = 1737.4
SCALING_FACTOR = 1.0
OFFSET = 0.0
DUMMY = -9999
VALID_MINIMUM = -9989
VALID_MAXIMUM = 32766
CORNER_TOLERANCE_DEG = 5e-7
DOWNLOAD_ATTEMPTS = 3
READ_CHUNK = 1 << 20
DEFAULT_CACHE = Path("/mnt/common/projects/lunar-21cm-array-data/kaguya-tc")
CACHE_DIR_MODE = 0o700
CACHE_FILE_MODE = 0o600
# Study record, not the clock. Offline regeneration must stay byte-identical.
RETRIEVAL_DATE = "2027-01-01"

if IMAGE_BYTES != 301_989_888:
    raise RuntimeError("Kaguya image size constant does not match 12288 * 12288 * 2")


class KaguyaTcError(Exception):
    """The Kaguya TC comparison cannot be completed from the inputs in hand."""


class DownloadInterrupted(KaguyaTcError):
    """The connection closed before a full, size-checked body arrived."""


@dataclass(frozen=True)
class TcProduct:
    site_id: str
    lat_deg: float
    lon_deg: float
    product_id: str
    label_url: str
    image_url: str


# Dataset SLN-L-TC-5-DTM-MAP-V2.0. Each tile is a 3 deg simple-cylindrical map.
PRODUCTS: tuple[TcProduct, ...] = (
    TcProduct(
        "PAULI",
        -44.1,
        137.2,
        "DTM_MAP_02_S42E135S45E138SC",
        "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon135/data/DTM_MAP_02_S42E135S45E138SC.lbl",
        "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon135/data/DTM_MAP_02_S42E135S45E138SC.img",
    ),
    TcProduct(
        "MARE_MOSCOVIENSE",
        27.7,
        151.6,
        "DTM_MAP_02_N30E150N27E153SC",
        "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon150/data/DTM_MAP_02_N30E150N27E153SC.lbl",
        "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon150/data/DTM_MAP_02_N30E150N27E153SC.img",
    ),
    TcProduct(
        "ISAEV",
        -17.5,
        147.9,
        "DTM_MAP_02_S15E147S18E150SC",
        "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon147/data/DTM_MAP_02_S15E147S18E150SC.lbl",
        "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon147/data/DTM_MAP_02_S15E147S18E150SC.img",
    ),
)


@dataclass(frozen=True)
class TcLabel:
    """Validated PDS3 label for one SLN-L-TC-5 DTM-MAP tile."""

    product_id: str
    dataset_id: str
    product_version_id: str
    product_creation_time: str
    lines: int
    samples: int
    sample_type: str
    sample_bits: int
    scaling_factor: float
    offset: float
    dummy: int
    valid_minimum: int
    valid_maximum: int
    line_offset: float
    sample_offset: float
    map_resolution: float
    radius_km: float
    map_scale_km: float
    center_lat_deg: float
    center_lon_deg: float
    upper_left_lat: float
    upper_left_lon: float
    upper_right_lat: float
    upper_right_lon: float
    lower_left_lat: float
    lower_left_lon: float
    lower_right_lat: float
    lower_right_lon: float
    image_center_lat: float
    image_center_lon: float
    minimum_lat_deg: float
    maximum_lat_deg: float
    westernmost_deg: float
    easternmost_deg: float
    minimum_m: int
    maximum_m: int
    qa_percent_dummy: float
    qa_percent_good: float
    corner_abs_diff_max_deg: float


def require_https(url: str) -> urllib.parse.SplitResult:
    """Accept only HTTPS on the JAXA DARTS host, with no userinfo and no odd port."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.username or parsed.password:
        raise KaguyaTcError(f"refusing URL outside {ALLOWED_HOST}: {url}")
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        raise KaguyaTcError(f"refusing URL outside {ALLOWED_HOST}: {url}")
    if parsed.port not in (None, 443):
        raise KaguyaTcError(f"refusing URL outside {ALLOWED_HOST}: {url}")
    return parsed


class _CappedRedirectBody:
    """Stop an unbounded read of a redirect body at the cap."""

    def __init__(self, raw: object, limit: int) -> None:
        self._raw = raw
        self._limit = limit

    def read(self, amt: int | None = -1) -> bytes:
        if amt is None or amt < 0:
            request = self._limit + 1
        else:
            request = amt
        reader = getattr(self._raw, "read")
        blob = reader(request)
        if isinstance(blob, bytearray):
            blob = bytes(blob)
        if not isinstance(blob, bytes):
            raise KaguyaTcError("redirect body is not bytes")
        if len(blob) > self._limit:
            raise KaguyaTcError(f"redirect body exceeds {self._limit} bytes")
        return blob

    def close(self) -> None:
        raw = self._raw
        self._raw = None
        if raw is None:
            return
        close = getattr(raw, "close", None)
        if close is not None:
            close()

    def __getattr__(self, name: str) -> object:
        if self._raw is None:
            raise KaguyaTcError("redirect body is closed")
        return getattr(self._raw, name)


class AllowlistedRedirect(urllib.request.HTTPRedirectHandler):
    """Apply the HTTPS host allowlist to every redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        absolute = urllib.parse.urljoin(req.full_url, newurl)
        require_https(absolute)
        return super().redirect_request(req, fp, code, msg, headers, absolute)

    def http_error_302(self, req, fp, code, msg, headers):
        capped = _CappedRedirectBody(fp, REDIRECT_BODY_CAP)
        try:
            return super().http_error_302(req, capped, code, msg, headers)
        finally:
            capped.close()

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def sha256_file(path: Path) -> str:
    """Hash a regular file. A symlink is refused before it is opened."""
    if path.is_symlink():
        raise KaguyaTcError(f"refusing symlinked cache file: {path}")
    require_private_cache(path.parent)
    hasher = hashlib.sha256()
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise KaguyaTcError(f"refusing cache read of {path.name}: {exc}") from exc
    try:
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            while True:
                blob = handle.read(READ_CHUNK)
                if not blob:
                    break
                hasher.update(blob)
    finally:
        if fd >= 0:
            os.close(fd)
    return hasher.hexdigest()


def require_pin(kind: str, got: str, recorded: str | None, *, accept_new_data: bool) -> None:
    """Fail when the manifest hash is missing or different, unless the flag is set."""
    if recorded == got:
        return
    if accept_new_data:
        return
    if recorded is None:
        raise KaguyaTcError(
            f"{kind} has no SHA-256 in the manifest; pass --accept-new-data to record it"
        )
    raise KaguyaTcError(
        f"{kind} SHA-256 is {got}; manifest has {recorded}. "
        "Pass --accept-new-data to record the new hash"
    )


def _absolute_cache(path: Path) -> Path:
    """Absolute path without resolving symlinks."""
    if path.is_absolute():
        return path
    return Path.cwd() / path


def _reject_cache_symlinks(cache: Path) -> None:
    """Reject a symlink in ``cache`` or any existing ancestor, including a dangling one.

    Walks from the root with lstat. An intermediate symlink is not followed,
    so a link two or more levels above the cache cannot redirect storage.
    """
    absolute = _absolute_cache(cache)
    anchor = absolute.anchor or "/"
    current = Path(anchor)
    for part in absolute.parts:
        if part == anchor or part in ("", "."):
            continue
        if part == "..":
            if current != Path(anchor):
                current = current.parent
            continue
        nxt = current / part
        try:
            info = os.lstat(nxt)
        except FileNotFoundError:
            return
        if stat.S_ISLNK(info.st_mode):
            dangling = False
            try:
                os.stat(nxt)
            except FileNotFoundError:
                dangling = True
            note = " It is a dangling symlink." if dangling else ""
            if nxt == absolute:
                kind = "symlinked cache directory"
            elif nxt == absolute.parent:
                kind = "symlinked cache parent"
            else:
                kind = "symlinked cache ancestor"
            raise KaguyaTcError(f"refusing {kind}: {nxt}.{note}")
        if not stat.S_ISDIR(info.st_mode) and nxt != absolute:
            raise KaguyaTcError(f"cache ancestor is not a directory: {nxt}")
        current = nxt


def _open_dir_nofollow(path: Path) -> int:
    """Open a directory. The last component is not followed if it is a symlink."""
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        return os.open(path, flags)
    except OSError as exc:
        raise KaguyaTcError(f"refusing cache directory {path}: {exc}") from exc


def require_private_cache(cache: Path) -> None:
    """Reject a cache this user does not own, or one group or others can write.

    Called on every read or write of the cache, not only when the directory
    is created. An existing directory is not chmod'd. The owner must restrict
    it to mode 0700, for example ``chmod 0700 <cache>``, without changing the
    files inside it.
    """
    _reject_cache_symlinks(cache)
    fd = _open_dir_nofollow(cache)
    try:
        info = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISDIR(info.st_mode):
        raise KaguyaTcError(f"cache path is not a directory: {cache}")
    uid = os.geteuid()
    if info.st_uid != uid:
        raise KaguyaTcError(
            f"refusing cache directory {cache}: owner uid {info.st_uid} is not "
            f"the current user {uid}. Use a directory you own and restrict it to "
            f"mode 0700 (chmod 0700 {cache}). This program will not change "
            "ownership or permissions on an existing cache."
        )
    mode = stat.S_IMODE(info.st_mode)
    if mode & 0o022:
        raise KaguyaTcError(
            f"refusing cache directory {cache}: mode {mode:04o} is writable by "
            "group or others. The owner must restrict an existing cache to mode "
            f"0700 without changing the files inside it: chmod 0700 {cache}. "
            "This program will not change permissions on an existing cache."
        )


def _mkdir_private(path: Path) -> None:
    """Create ``path`` as mode 0700. mkdir is masked by umask; chmod is not.

    Only a directory this function just created is chmod'd.
    """
    path.mkdir(mode=CACHE_DIR_MODE)
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise KaguyaTcError(f"refusing symlinked cache directory: {path}")
    os.chmod(path, CACHE_DIR_MODE)
    info = os.lstat(path)
    mode = stat.S_IMODE(info.st_mode)
    if mode != CACHE_DIR_MODE or stat.S_ISLNK(info.st_mode):
        raise KaguyaTcError(
            f"could not create cache directory {path} with mode 0700 (got {mode:04o})"
        )


def assert_external_cache(cache: Path, root: Path) -> None:
    """The tile cache must be a real directory outside the repository."""
    _reject_cache_symlinks(cache)
    parent = cache.parent
    try:
        parent_info = os.lstat(parent)
    except FileNotFoundError as exc:
        raise KaguyaTcError(f"cache parent is not a directory: {parent}") from exc
    if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(parent_info.st_mode):
        raise KaguyaTcError(f"cache parent is not a directory: {parent}")
    # Symlink components were already rejected, so resolve only normalizes.
    resolved_cache = cache.resolve()
    resolved_root = root.resolve()
    if resolved_cache == resolved_root or resolved_root in resolved_cache.parents:
        raise KaguyaTcError("refusing to store Kaguya tiles inside the repository")


def ensure_cache_dir(cache: Path, root: Path) -> None:
    """Create the cache as mode 0700, or reject an existing unsafe directory."""
    assert_external_cache(cache, root)
    try:
        os.lstat(cache)
    except FileNotFoundError:
        _mkdir_private(cache)
    require_private_cache(cache)


def write_bytes_atomic(path: Path, blob: bytes) -> None:
    """Write an exclusive temp file in the destination directory and rename it.

    Replacing an existing regular file keeps that file's permission bits.
    A new file is mode 0600. Cache downloads do not use this function.
    """
    if path.is_symlink():
        raise KaguyaTcError(f"refusing symlinked path: {path}")
    directory = path.parent
    if directory.is_symlink():
        raise KaguyaTcError(f"refusing symlinked directory: {directory}")
    if not directory.exists():
        directory.mkdir(parents=True)
    if directory.is_symlink() or not directory.is_dir():
        raise KaguyaTcError(f"refusing write outside a real directory: {directory}")
    prior_mode: int | None = None
    try:
        existing = os.lstat(path)
    except FileNotFoundError:
        existing = None
    if existing is not None:
        if stat.S_ISLNK(existing.st_mode):
            raise KaguyaTcError(f"refusing symlinked path: {path}")
        if stat.S_ISREG(existing.st_mode):
            prior_mode = stat.S_IMODE(existing.st_mode)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=directory)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(blob)
            handle.flush()
            os.fsync(handle.fileno())
        if path.is_symlink():
            raise KaguyaTcError(f"refusing symlinked path: {path}")
        os.chmod(tmp_path, CACHE_FILE_MODE if prior_mode is None else prior_mode)
        os.replace(tmp_path, path)
    except Exception:
        if fd >= 0:
            os.close(fd)
        if tmp_path.is_symlink() or tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _content_length(response: object) -> int | None:
    raw = None
    getter = getattr(response, "getheader", None)
    if getter is not None:
        raw = getter("Content-Length")
    if raw is None:
        headers = getattr(response, "headers", None)
        if headers is not None:
            raw = headers.get("Content-Length")
    if raw is None or raw == "":
        return None
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise KaguyaTcError(f"Content-Length is not an integer: {raw!r}") from exc
    if value < 0:
        raise KaguyaTcError("Content-Length is negative")
    return value


def _status(response: object) -> int:
    status = getattr(response, "status", None)
    if status is None:
        getcode = getattr(response, "getcode", None)
        status = getcode() if getcode is not None else None
    if status is None:
        raise KaguyaTcError("response has no HTTP status")
    return int(status)


def _read_some(response: object, count: int) -> bytes:
    if count < 0:
        raise KaguyaTcError("negative read")
    try:
        blob = getattr(response, "read")(count)
    except (TimeoutError, OSError, http.client.HTTPException) as exc:
        raise DownloadInterrupted(f"read failed: {exc}") from exc
    if blob is None:
        return b""
    if isinstance(blob, bytearray):
        blob = bytes(blob)
    if not isinstance(blob, bytes):
        raise KaguyaTcError("response body is not bytes")
    if len(blob) > count:
        raise KaguyaTcError("response read exceeded the requested byte count")
    return blob


def stream_response_to_temp(
    response: object,
    directory: Path,
    *,
    prefix: str,
    maximum: int,
    exact: int | None,
    require_length: bool,
) -> tuple[Path, str, int]:
    """Stream a response to an exclusive temp file. Return path, sha256, and size.

    ``maximum`` is a hard cap. ``exact``, when set, is the only accepted size.
    The caller publishes the temp file with os.replace after the hash pin.
    """
    if maximum < 0 or (exact is not None and exact < 0):
        raise KaguyaTcError("negative response limit")
    if exact is not None and exact > maximum:
        raise KaguyaTcError("exact size exceeds the byte cap")
    require_private_cache(directory)
    status = _status(response)
    if status in (500, 502, 503, 504):
        raise DownloadInterrupted(f"HTTP {status}")
    if status != 200:
        raise KaguyaTcError(f"download returned HTTP {status}")
    length = _content_length(response)
    if require_length:
        if length is None:
            raise KaguyaTcError("image response is missing Content-Length")
        if exact is None or length != exact:
            raise KaguyaTcError(f"Content-Length is {length}; expected {exact}")
    elif length is not None and length > maximum:
        raise KaguyaTcError(f"Content-Length {length} exceeds {maximum} bytes")
    fd, tmp_name = tempfile.mkstemp(prefix=prefix, suffix=".tmp", dir=directory)
    tmp_path = Path(tmp_name)
    hasher = hashlib.sha256()
    total = 0
    try:
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            target = length
            while True:
                if target is not None and total >= target:
                    break
                if target is not None:
                    want = min(READ_CHUNK, target - total)
                else:
                    want = min(READ_CHUNK, maximum - total + 1)
                if want <= 0:
                    break
                blob = _read_some(response, want)
                if not blob:
                    break
                if total + len(blob) > maximum:
                    raise KaguyaTcError(f"response exceeds {maximum} bytes")
                hasher.update(blob)
                handle.write(blob)
                total += len(blob)
            handle.flush()
            os.fsync(handle.fileno())
        if exact is not None and total != exact:
            raise DownloadInterrupted(f"response is {total} bytes; expected {exact}")
        if target is not None and total != target:
            raise DownloadInterrupted(f"response is {total} bytes; Content-Length is {target}")
        if total <= 0:
            raise KaguyaTcError("response body is empty")
        return tmp_path, hasher.hexdigest(), total
    except Exception:
        if fd >= 0:
            os.close(fd)
        if tmp_path.is_symlink() or tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _publish_temp(tmp_path: Path, dest: Path) -> None:
    if dest.is_symlink():
        raise KaguyaTcError(f"refusing symlinked cache file: {dest}")
    if dest.exists() and not dest.is_file():
        raise KaguyaTcError(f"cache path is not a file: {dest}")
    # A downloaded cache file stays mode 0600 even when umask is 0.
    os.chmod(tmp_path, CACHE_FILE_MODE)
    os.replace(tmp_path, dest)


def cache_remote_file(
    url: str,
    dest: Path,
    *,
    kind: str,
    maximum: int,
    exact: int | None,
    require_length: bool,
    recorded_sha: str | None,
    accept_new_data: bool,
    stderr: TextIO,
    timeout: float = 300.0,
) -> str:
    """Return the SHA-256 of ``dest``, downloading into the cache when needed.

    An existing regular file is hashed and pinned. It is not overwritten.
    A new download is published only after the size check and the hash pin.
    """
    require_https(url)
    cache = dest.parent
    if dest.is_symlink():
        raise KaguyaTcError(f"refusing symlinked cache file: {dest}")
    require_private_cache(cache)
    if dest.parent != cache:
        raise KaguyaTcError(f"refusing cache write outside the cache directory: {dest}")
    if dest.exists():
        if not dest.is_file():
            raise KaguyaTcError(f"cache path is not a file: {dest}")
        size = dest.stat().st_size
        if exact is not None and size != exact:
            raise KaguyaTcError(f"{dest.name} is {size} bytes; expected {exact}")
        if size > maximum or size <= 0:
            raise KaguyaTcError(f"{dest.name} is {size} bytes; cap is {maximum}")
        digest = sha256_file(dest)
        require_pin(kind, digest, recorded_sha, accept_new_data=accept_new_data)
        return digest
    if recorded_sha is None and not accept_new_data:
        raise KaguyaTcError(
            f"{kind} has no SHA-256 in the manifest; pass --accept-new-data to record it"
        )
    last: Exception | None = None
    tmp_path: Path | None = None
    digest = ""
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        print(f"fetch {kind} attempt {attempt} {url}", file=stderr)
        request = urllib.request.Request(
            url,
            headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"},
        )
        try:
            with urllib.request.build_opener(AllowlistedRedirect).open(request, timeout=timeout) as response:
                tmp_path, digest, _size = stream_response_to_temp(
                    response,
                    cache,
                    prefix=f".{dest.name}.",
                    maximum=maximum,
                    exact=exact,
                    require_length=require_length,
                )
            break
        except DownloadInterrupted as exc:
            last = exc
            tmp_path = None
            print(f"retry {kind}: {exc}", file=stderr)
            continue
        except KaguyaTcError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
            last = exc
            tmp_path = None
            print(f"retry {kind}: {exc}", file=stderr)
            continue
    else:
        raise KaguyaTcError(f"download failed for {url}: {last}")
    assert tmp_path is not None
    try:
        require_pin(kind, digest, recorded_sha, accept_new_data=accept_new_data)
        _publish_temp(tmp_path, dest)
    except Exception:
        if tmp_path.is_symlink() or tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    confirmed = sha256_file(dest)
    if confirmed != digest:
        raise KaguyaTcError(f"{dest.name} SHA-256 changed after publish")
    return confirmed


def cache_label(
    url: str,
    dest: Path,
    *,
    recorded_sha: str | None,
    accept_new_data: bool,
    stderr: TextIO,
) -> str:
    return cache_remote_file(
        url,
        dest,
        kind=dest.name,
        maximum=LABEL_BYTE_CAP,
        exact=None,
        require_length=False,
        recorded_sha=recorded_sha,
        accept_new_data=accept_new_data,
        stderr=stderr,
    )


def cache_image(
    url: str,
    dest: Path,
    *,
    recorded_sha: str | None,
    accept_new_data: bool,
    stderr: TextIO,
) -> str:
    return cache_remote_file(
        url,
        dest,
        kind=dest.name,
        maximum=IMAGE_BYTES,
        exact=IMAGE_BYTES,
        require_length=True,
        recorded_sha=recorded_sha,
        accept_new_data=accept_new_data,
        stderr=stderr,
        timeout=1800.0,
    )


def _without_pointers(text: str) -> str:
    """Drop single-line ^POINTER statements.

    The TC label's ^IMAGE value is ("filename", 1 <BYTES>). The shared PDS3
    pair parser does not accept a parenthesized value that contains spaces.
    Pointers are not used; the image URL is fixed in PRODUCTS.
    """
    kept: list[str] = []
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("^"):
            continue
        kept.append(line)
    return "".join(kept)


def _need(table: Mapping[str, str], key: str) -> str:
    if key not in table:
        raise KaguyaTcError(f"PDS label is missing {key}")
    return table[key]


def _close(name: str, got: float, expect: float, tol: float) -> None:
    if abs(got - expect) > tol:
        raise KaguyaTcError(f"{name} is {got}; expected {expect}")


def pixel_latlon(label: TcLabel, row: int, col: int) -> tuple[float, float]:
    """0-indexed registration. row = line - 1 and col = sample - 1.

    lat = (LINE_PROJECTION_OFFSET - row) / 4096
    lon = (col - SAMPLE_PROJECTION_OFFSET) / 4096
    """
    if row < 0 or col < 0 or row >= label.lines or col >= label.samples:
        raise KaguyaTcError(f"pixel row {row} col {col} is outside the tile")
    lat = (label.line_offset - row) / MAP_RESOLUTION
    lon = (col - label.sample_offset) / MAP_RESOLUTION
    return lat, lon


def _check_corners(label_fields: Mapping[str, float], line_offset: float, sample_offset: float) -> float:
    """Return the largest absolute corner residual in degrees."""

    def lat(row: float) -> float:
        return (line_offset - row) / MAP_RESOLUTION

    def lon(col: float) -> float:
        return (col - sample_offset) / MAP_RESOLUTION

    last = LINES - 1
    mid = (LINES - 1) / 2.0
    checks = (
        ("UPPER_LEFT_LATITUDE", lat(0), label_fields["upper_left_lat"]),
        ("UPPER_LEFT_LONGITUDE", lon(0), label_fields["upper_left_lon"]),
        ("UPPER_RIGHT_LATITUDE", lat(0), label_fields["upper_right_lat"]),
        ("UPPER_RIGHT_LONGITUDE", lon(last), label_fields["upper_right_lon"]),
        ("LOWER_LEFT_LATITUDE", lat(last), label_fields["lower_left_lat"]),
        ("LOWER_LEFT_LONGITUDE", lon(0), label_fields["lower_left_lon"]),
        ("LOWER_RIGHT_LATITUDE", lat(last), label_fields["lower_right_lat"]),
        ("LOWER_RIGHT_LONGITUDE", lon(last), label_fields["lower_right_lon"]),
        ("IMAGE_CENTER_LATITUDE", lat(mid), label_fields["image_center_lat"]),
        ("IMAGE_CENTER_LONGITUDE", lon(mid), label_fields["image_center_lon"]),
    )
    worst = 0.0
    for name, got, expect in checks:
        delta = abs(got - expect)
        if delta > worst:
            worst = delta
        if delta > CORNER_TOLERANCE_DEG:
            raise KaguyaTcError(
                f"{name} residual is {delta:.3e} deg (calculated {got}, label {expect})"
            )
    return worst


def parse_tc_label(text: str, expected_product_id: str) -> TcLabel:
    """Parse one TC DTM label and reject a product that is not this map grid."""
    try:
        pairs = parse_pds3_pairs(_without_pointers(text))
        top, objects = _objects_by_name(pairs)
    except ExtractError as exc:
        raise KaguyaTcError(f"PDS label: {exc}") from exc
    image = objects.get("IMAGE")
    projection = objects.get("IMAGE_MAP_PROJECTION")
    quality = objects.get("QUALITY_INFO")
    if image is None or projection is None or quality is None:
        raise KaguyaTcError("PDS label is missing IMAGE, IMAGE_MAP_PROJECTION, or QUALITY_INFO")
    if _need(top, "PDS_VERSION_ID") != "PDS3":
        raise KaguyaTcError("PDS label PDS_VERSION_ID is not PDS3")
    product_id = _need(top, "PRODUCT_ID")
    if product_id != expected_product_id:
        raise KaguyaTcError(f"PRODUCT_ID is {product_id!r}; expected {expected_product_id!r}")
    dataset = _need(top, "DATA_SET_ID")
    if dataset != DATASET_ID:
        raise KaguyaTcError(f"DATA_SET_ID is {dataset!r}; expected {DATASET_ID!r}")
    try:
        lines = _as_int(_need(image, "LINES"), key="LINES")
        samples = _as_int(_need(image, "LINE_SAMPLES"), key="LINE_SAMPLES")
        sample_bits = _as_int(_need(image, "SAMPLE_BITS"), key="SAMPLE_BITS")
        bands = _as_int(_need(image, "BANDS"), key="BANDS")
        dummy = _as_int(_need(image, "DUMMY"), key="DUMMY")
        valid_min = _as_int(_need(image, "VALID_MINIMUM"), key="VALID_MINIMUM")
        valid_max = _as_int(_need(image, "VALID_MAXIMUM"), key="VALID_MAXIMUM")
        minimum_m = _as_int(_need(image, "MINIMUM"), key="MINIMUM")
        maximum_m = _as_int(_need(image, "MAXIMUM"), key="MAXIMUM")
        scaling = _as_float(_need(image, "SCALING_FACTOR"), key="SCALING_FACTOR")
        offset = _as_float(_need(image, "OFFSET"), key="OFFSET")
        radius = _as_float(_need(projection, "A_AXIS_RADIUS"), key="A_AXIS_RADIUS")
        b_axis = _as_float(_need(projection, "B_AXIS_RADIUS"), key="B_AXIS_RADIUS")
        c_axis = _as_float(_need(projection, "C_AXIS_RADIUS"), key="C_AXIS_RADIUS")
        resolution = _as_float(_need(projection, "MAP_RESOLUTION"), key="MAP_RESOLUTION")
        map_scale = _as_float(_need(projection, "MAP_SCALE"), key="MAP_SCALE")
        center_lat = _as_float(_need(projection, "CENTER_LATITUDE"), key="CENTER_LATITUDE")
        center_lon = _as_float(_need(projection, "CENTER_LONGITUDE"), key="CENTER_LONGITUDE")
        line_offset = _as_float(_need(projection, "LINE_PROJECTION_OFFSET"), key="LINE_PROJECTION_OFFSET")
        sample_offset = _as_float(
            _need(projection, "SAMPLE_PROJECTION_OFFSET"),
            key="SAMPLE_PROJECTION_OFFSET",
        )
        rotation = _as_float(_need(projection, "MAP_PROJECTION_ROTATION"), key="MAP_PROJECTION_ROTATION")
        line_first = _as_int(_need(projection, "LINE_FIRST_PIXEL"), key="LINE_FIRST_PIXEL")
        line_last = _as_int(_need(projection, "LINE_LAST_PIXEL"), key="LINE_LAST_PIXEL")
        sample_first = _as_int(_need(projection, "SAMPLE_FIRST_PIXEL"), key="SAMPLE_FIRST_PIXEL")
        sample_last = _as_int(_need(projection, "SAMPLE_LAST_PIXEL"), key="SAMPLE_LAST_PIXEL")
        upper_left_lat = _as_float(_need(top, "UPPER_LEFT_LATITUDE"), key="UPPER_LEFT_LATITUDE")
        upper_left_lon = _as_float(_need(top, "UPPER_LEFT_LONGITUDE"), key="UPPER_LEFT_LONGITUDE")
        upper_right_lat = _as_float(_need(top, "UPPER_RIGHT_LATITUDE"), key="UPPER_RIGHT_LATITUDE")
        upper_right_lon = _as_float(_need(top, "UPPER_RIGHT_LONGITUDE"), key="UPPER_RIGHT_LONGITUDE")
        lower_left_lat = _as_float(_need(top, "LOWER_LEFT_LATITUDE"), key="LOWER_LEFT_LATITUDE")
        lower_left_lon = _as_float(_need(top, "LOWER_LEFT_LONGITUDE"), key="LOWER_LEFT_LONGITUDE")
        lower_right_lat = _as_float(_need(top, "LOWER_RIGHT_LATITUDE"), key="LOWER_RIGHT_LATITUDE")
        lower_right_lon = _as_float(_need(top, "LOWER_RIGHT_LONGITUDE"), key="LOWER_RIGHT_LONGITUDE")
        image_center_lat = _as_float(_need(top, "IMAGE_CENTER_LATITUDE"), key="IMAGE_CENTER_LATITUDE")
        image_center_lon = _as_float(_need(top, "IMAGE_CENTER_LONGITUDE"), key="IMAGE_CENTER_LONGITUDE")
        min_lat = _as_float(_need(projection, "MINIMUM_LATITUDE"), key="MINIMUM_LATITUDE")
        max_lat = _as_float(_need(projection, "MAXIMUM_LATITUDE"), key="MAXIMUM_LATITUDE")
        west = _as_float(_need(projection, "WESTERNMOST_LONGITUDE"), key="WESTERNMOST_LONGITUDE")
        east = _as_float(_need(projection, "EASTERNMOST_LONGITUDE"), key="EASTERNMOST_LONGITUDE")
        qa_dummy = _as_float(_need(quality, "QA_PERCENT_DUMMY_PIXEL"), key="QA_PERCENT_DUMMY_PIXEL")
        qa_good = _as_float(_need(quality, "QA_PERCENT_GOOD_PIXEL"), key="QA_PERCENT_GOOD_PIXEL")
    except ExtractError as exc:
        raise KaguyaTcError(str(exc)) from exc
    if _need(projection, "MAP_PROJECTION_TYPE") != "SIMPLE CYLINDRICAL":
        raise KaguyaTcError("MAP_PROJECTION_TYPE is not SIMPLE CYLINDRICAL")
    if _need(projection, "POSITIVE_LONGITUDE_DIRECTION") != "EAST":
        raise KaguyaTcError("POSITIVE_LONGITUDE_DIRECTION is not EAST")
    if _need(projection, "COORDINATE_SYSTEM_NAME") != "PLANETOCENTRIC":
        raise KaguyaTcError("COORDINATE_SYSTEM_NAME is not PLANETOCENTRIC")
    if _need(image, "SAMPLE_TYPE") != "MSB_INTEGER":
        raise KaguyaTcError("SAMPLE_TYPE is not MSB_INTEGER")
    if _need(image, "UNIT") != "METER":
        raise KaguyaTcError("elevation UNIT is not METER")
    if _need(image, "IMAGE_VALUE_TYPE") != "ELEVATION":
        raise KaguyaTcError("IMAGE_VALUE_TYPE is not ELEVATION")
    if (lines, samples, sample_bits, bands) != (LINES, SAMPLES, 16, 1):
        raise KaguyaTcError("image shape is not 12288 by 12288 by 16-bit, one band")
    if lines * samples * (sample_bits // 8) != IMAGE_BYTES:
        raise KaguyaTcError(f"image byte count is not {IMAGE_BYTES}")
    if (line_first, sample_first, line_last, sample_last) != (1, 1, LINES, SAMPLES):
        raise KaguyaTcError("LINE/SAMPLE first or last pixel is not the 1..12288 grid")
    if (dummy, valid_min, valid_max) != (DUMMY, VALID_MINIMUM, VALID_MAXIMUM):
        raise KaguyaTcError(
            f"DUMMY/VALID range is {dummy}, {valid_min}, {valid_max}; "
            f"expected {DUMMY}, {VALID_MINIMUM}, {VALID_MAXIMUM}"
        )
    if scaling != SCALING_FACTOR or offset != OFFSET:
        raise KaguyaTcError(f"SCALING_FACTOR {scaling} or OFFSET {offset} is not 1 and 0")
    _close("A_AXIS_RADIUS", radius, BODY_RADIUS_KM, 1e-6)
    _close("B_AXIS_RADIUS", b_axis, BODY_RADIUS_KM, 1e-6)
    _close("C_AXIS_RADIUS", c_axis, BODY_RADIUS_KM, 1e-6)
    _close("MAP_RESOLUTION", resolution, MAP_RESOLUTION, 1e-6)
    _close("CENTER_LATITUDE", center_lat, 0.0, 1e-9)
    _close("CENTER_LONGITUDE", center_lon, 0.0, 1e-9)
    _close("MAP_PROJECTION_ROTATION", rotation, 0.0, 1e-9)
    equator_km = BODY_RADIUS_KM * math.pi / (180.0 * MAP_RESOLUTION)
    if abs(map_scale - equator_km) > 1e-9:
        raise KaguyaTcError(f"MAP_SCALE {map_scale} disagrees with the radius and resolution")
    corners = {
        "upper_left_lat": upper_left_lat,
        "upper_left_lon": upper_left_lon,
        "upper_right_lat": upper_right_lat,
        "upper_right_lon": upper_right_lon,
        "lower_left_lat": lower_left_lat,
        "lower_left_lon": lower_left_lon,
        "lower_right_lat": lower_right_lat,
        "lower_right_lon": lower_right_lon,
        "image_center_lat": image_center_lat,
        "image_center_lon": image_center_lon,
    }
    residual = _check_corners(corners, line_offset, sample_offset)
    _close("MAXIMUM_LATITUDE", max_lat, upper_left_lat, CORNER_TOLERANCE_DEG)
    _close("MINIMUM_LATITUDE", min_lat, lower_left_lat, CORNER_TOLERANCE_DEG)
    _close("WESTERNMOST_LONGITUDE", west, upper_left_lon, CORNER_TOLERANCE_DEG)
    _close("EASTERNMOST_LONGITUDE", east, upper_right_lon, CORNER_TOLERANCE_DEG)
    if not minimum_m < maximum_m:
        raise KaguyaTcError("label MINIMUM must be below MAXIMUM")
    creation = top.get("PRODUCT_CREATION_TIME", "")
    return TcLabel(
        product_id=product_id,
        dataset_id=dataset,
        product_version_id=_need(top, "PRODUCT_VERSION_ID"),
        product_creation_time=creation,
        lines=lines,
        samples=samples,
        sample_type="MSB_INTEGER",
        sample_bits=sample_bits,
        scaling_factor=scaling,
        offset=offset,
        dummy=dummy,
        valid_minimum=valid_min,
        valid_maximum=valid_max,
        line_offset=line_offset,
        sample_offset=sample_offset,
        map_resolution=resolution,
        radius_km=radius,
        map_scale_km=map_scale,
        center_lat_deg=center_lat,
        center_lon_deg=center_lon,
        upper_left_lat=upper_left_lat,
        upper_left_lon=upper_left_lon,
        upper_right_lat=upper_right_lat,
        upper_right_lon=upper_right_lon,
        lower_left_lat=lower_left_lat,
        lower_left_lon=lower_left_lon,
        lower_right_lat=lower_right_lat,
        lower_right_lon=lower_right_lon,
        image_center_lat=image_center_lat,
        image_center_lon=image_center_lon,
        minimum_lat_deg=min_lat,
        maximum_lat_deg=max_lat,
        westernmost_deg=west,
        easternmost_deg=east,
        minimum_m=minimum_m,
        maximum_m=maximum_m,
        qa_percent_dummy=qa_dummy,
        qa_percent_good=qa_good,
        corner_abs_diff_max_deg=residual,
    )


def extract_window_bytes(
    path: Path,
    *,
    row0: int,
    row1: int,
    col0: int,
    col1: int,
    samples: int = SAMPLES,
) -> bytes:
    """Copy a rectangular MSB int16 window. The file is not fully loaded."""
    if path.is_symlink():
        raise KaguyaTcError(f"refusing symlinked cache file: {path}")
    require_private_cache(path.parent)
    if row0 < 0 or col0 < 0 or row1 < row0 or col1 < col0 or row1 >= LINES or col1 >= samples:
        raise KaguyaTcError(f"window rows {row0}-{row1} cols {col0}-{col1} leaves the tile")
    size = path.stat().st_size
    if size != IMAGE_BYTES:
        raise KaguyaTcError(f"{path.name} is {size} bytes; expected {IMAGE_BYTES}")
    nrows = row1 - row0 + 1
    ncols = col1 - col0 + 1
    out = bytearray(nrows * ncols * SAMPLE_BYTES)
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags)
    try:
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            for index, row in enumerate(range(row0, row1 + 1)):
                handle.seek((row * samples + col0) * SAMPLE_BYTES)
                blob = handle.read(ncols * SAMPLE_BYTES)
                if len(blob) != ncols * SAMPLE_BYTES:
                    raise KaguyaTcError(f"short read in {path.name} at row {row}")
                start = index * ncols * SAMPLE_BYTES
                out[start : start + ncols * SAMPLE_BYTES] = blob
    finally:
        if fd >= 0:
            os.close(fd)
    return bytes(out)


def decode_msb_i16(blob: bytes) -> array.array:
    """Decode a big-endian signed int16 raster to a native array."""
    if len(blob) % SAMPLE_BYTES != 0:
        raise KaguyaTcError("window byte count is not a multiple of 2")
    values = array.array("h")
    values.frombytes(blob)
    if sys.byteorder == "little":
        values.byteswap()
    return values


def count_window_samples(blob: bytes, *, dummy: int, valid_minimum: int, valid_maximum: int) -> tuple[int, int, int, int]:
    """Return total, valid, gap, and dummy counts for a raw MSB int16 window."""
    values = decode_msb_i16(blob)
    total = len(values)
    valid = 0
    gap = 0
    dummy_count = 0
    for sample in values:
        if sample == dummy or sample < valid_minimum or sample > valid_maximum:
            gap += 1
            if sample == dummy:
                dummy_count += 1
        else:
            valid += 1
    if valid + gap != total:
        raise KaguyaTcError("window gap count does not partition the samples")
    return total, valid, gap, dummy_count
