"""Kaguya TC fetch hardening, synthetic access math, and offline regeneration.

The tests do not download the 288 MiB tiles. The offline tests read the
committed access table and manifest produced by one extraction.
"""

from __future__ import annotations

import hashlib
import http.client
import io
import math
import os
import stat
import sys
import urllib.request
from array import array
from pathlib import Path

import pytest

from sim import kaguya_tc_comparison as comparison
from sim import kaguya_tc_fetch as fetch
from sim.kaguya_tc_comparison import (
    best_disk_shift,
    choose_best,
    compute_disk,
    percentile_type7,
    prepare_grid,
    rounded_pair_mean,
    score_lattice,
    sub_fmt,
    tile_geometry,
)
from sim.kaguya_tc_fetch import (
    ALLOWED_HOST,
    BODY_RADIUS_KM,
    DATASET_ID,
    DUMMY,
    IMAGE_BYTES,
    LABEL_BYTE_CAP,
    MAP_RESOLUTION,
    REDIRECT_BODY_CAP,
    VALID_MAXIMUM,
    VALID_MINIMUM,
    AllowlistedRedirect,
    KaguyaTcError,
    TcLabel,
    cache_image,
    cache_label,
    cache_remote_file,
    count_window_samples,
    decode_msb_i16,
    ensure_cache_dir,
    extract_window_bytes,
    parse_tc_label,
    pixel_latlon,
    require_https,
    require_pin,
    sha256_file,
    stream_response_to_temp,
    write_bytes_atomic,
)
from sim.site_fom_v3 import (
    SiteFomV3Error,
    ew_baseline_m,
    ns_baseline_m,
    pixels_in_disk,
    plane_rms_m,
    rounded_access,
    slope_deg_at,
)

ROOT = comparison.repo_root()
RADIUS_M = BODY_RADIUS_KM * 1000.0
NEW_OUTPUTS = {
    "results/kaguya_tc_comparison_v1.csv",
    "results/kaguya_tc_comparison_v1.md",
    "docs/kaguya-tc-comparison-v1.md",
}


def _sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _mkdir_private(path: Path) -> None:
    """Create a cache directory the permission checks will accept."""
    path.mkdir(mode=0o700)
    os.chmod(path, 0o700)


def _msb(values: list[int]) -> bytes:
    raw = array("h", values)
    if sys.byteorder == "little":
        raw.byteswap()
    return raw.tobytes()


def _mare_label() -> str:
    """Published MARE_MOSCOVIENSE tile label, including the spaced ^IMAGE pointer."""
    return """PDS_VERSION_ID = PDS3
RECORD_TYPE = UNDEFINED
^IMAGE = ("DTM_MAP_02_N30E150N27E153SC.img", 1 <BYTES>)
DATA_SET_ID = "SLN-L-TC-5-DTM-MAP-V2.0"
PRODUCT_ID = "DTM_MAP_02_N30E150N27E153SC"
PRODUCT_CREATION_TIME = 2009-10-29T03:28:23
PRODUCT_VERSION_ID = "02"
UPPER_LEFT_LATITUDE = 30.000000 <deg>
UPPER_LEFT_LONGITUDE = 150.000000 <deg>
UPPER_RIGHT_LATITUDE = 30.000000 <deg>
UPPER_RIGHT_LONGITUDE = 152.999756 <deg>
LOWER_LEFT_LATITUDE = 27.000244 <deg>
LOWER_LEFT_LONGITUDE = 150.000000 <deg>
LOWER_RIGHT_LATITUDE = 27.000244 <deg>
LOWER_RIGHT_LONGITUDE = 152.999756 <deg>
IMAGE_CENTER_LATITUDE = 28.500122 <deg>
IMAGE_CENTER_LONGITUDE = 151.499878 <deg>
OBJECT = IMAGE_MAP_PROJECTION
  ^DATA_SET_MAP_PROJECTION = "DSMAP.CAT"
  MAP_PROJECTION_TYPE = "SIMPLE CYLINDRICAL"
  COORDINATE_SYSTEM_NAME = "PLANETOCENTRIC"
  A_AXIS_RADIUS = 1737.400 <km>
  B_AXIS_RADIUS = 1737.400 <km>
  C_AXIS_RADIUS = 1737.400 <km>
  POSITIVE_LONGITUDE_DIRECTION = "EAST"
  CENTER_LATITUDE = 0.000000 <deg>
  CENTER_LONGITUDE = 0.000000 <deg>
  LINE_FIRST_PIXEL = 1
  LINE_LAST_PIXEL = 12288
  SAMPLE_FIRST_PIXEL = 1
  SAMPLE_LAST_PIXEL = 12288
  MAP_PROJECTION_ROTATION = 0.0 <deg>
  MAP_RESOLUTION = 4096.000000 <pixel/deg>
  MAP_SCALE = 0.0074031617246699 <km/pixel>
  MAXIMUM_LATITUDE = 30.000000 <deg>
  MINIMUM_LATITUDE = 27.000244 <deg>
  EASTERNMOST_LONGITUDE = 152.999756 <deg>
  WESTERNMOST_LONGITUDE = 150.000000 <deg>
  LINE_PROJECTION_OFFSET = 122880.000000
  SAMPLE_PROJECTION_OFFSET = -614400.000000
END_OBJECT = IMAGE_MAP_PROJECTION
OBJECT = PROCESSING_PARAMETERS
  MOSAIC_PRIORITY = ("DATE_NEW","N/A")
END_OBJECT = PROCESSING_PARAMETERS
OBJECT = IMAGE
  BANDS = 1
  LINES = 12288
  LINE_SAMPLES = 12288
  SAMPLE_TYPE = MSB_INTEGER
  SAMPLE_BITS = 16
  IMAGE_VALUE_TYPE = "ELEVATION"
  SAMPLE_BIT_MASK = 2#1111111111111111#
  OFFSET = 0.000000
  SCALING_FACTOR = 1.000000
  VALID_MINIMUM = -9989
  VALID_MAXIMUM = 32766
  DUMMY = -9999
  MINIMUM = -5645
  MAXIMUM = 778
  UNIT = "METER"
END_OBJECT = IMAGE
OBJECT = QUALITY_INFO
  QA_PERCENT_GOOD_PIXEL = 99.604176
  QA_PERCENT_DUMMY_PIXEL = 0.395824
END_OBJECT = QUALITY_INFO
END
"""


def _label_at(line_offset: float, sample_offset: float) -> TcLabel:
    return TcLabel(
        product_id="SYN",
        dataset_id=DATASET_ID,
        product_version_id="02",
        product_creation_time="2009-10-29T03:28:23",
        lines=12288,
        samples=12288,
        sample_type="MSB_INTEGER",
        sample_bits=16,
        scaling_factor=1.0,
        offset=0.0,
        dummy=DUMMY,
        valid_minimum=VALID_MINIMUM,
        valid_maximum=VALID_MAXIMUM,
        line_offset=line_offset,
        sample_offset=sample_offset,
        map_resolution=MAP_RESOLUTION,
        radius_km=BODY_RADIUS_KM,
        map_scale_km=BODY_RADIUS_KM * math.pi / (180.0 * MAP_RESOLUTION),
        center_lat_deg=0.0,
        center_lon_deg=0.0,
        upper_left_lat=0.0,
        upper_left_lon=0.0,
        upper_right_lat=0.0,
        upper_right_lon=0.0,
        lower_left_lat=0.0,
        lower_left_lon=0.0,
        lower_right_lat=0.0,
        lower_right_lon=0.0,
        image_center_lat=0.0,
        image_center_lon=0.0,
        minimum_lat_deg=0.0,
        maximum_lat_deg=0.0,
        westernmost_deg=0.0,
        easternmost_deg=0.0,
        minimum_m=-5000,
        maximum_m=5000,
        qa_percent_dummy=0.0,
        qa_percent_good=100.0,
        corner_abs_diff_max_deg=0.0,
    )


def _window(values_at, row0: int, row1: int, col0: int, col1: int) -> bytes:
    values: list[int] = []
    for row in range(row0, row1 + 1):
        for col in range(col0, col1 + 1):
            values.append(values_at(row, col))
    return _msb(values)


class _Body:
    def __init__(self, blob: bytes) -> None:
        self.blob = blob
        self.requested: int | None = None
        self.reads = 0

    def read(self, n: int = -1) -> bytes:
        self.reads += 1
        self.requested = n
        if n is None or n < 0:
            data = self.blob
            self.blob = b""
            return data
        data = self.blob[:n]
        self.blob = self.blob[n:]
        return data

    def close(self) -> None:
        return None


class _Response:
    def __init__(self, status: int, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.status = status
        self._body = _Body(body)
        self._headers = headers or {}

    def read(self, n: int = -1) -> bytes:
        return self._body.read(n)

    def getheader(self, name: str) -> str | None:
        return self._headers.get(name)

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False


class _Opener:
    def __init__(self, responses: list[_Response]) -> None:
        self.responses = list(responses)
        self.requests: list[urllib.request.Request] = []
        self.timeouts: list[float | None] = []

    def open(self, request: urllib.request.Request, timeout: float | None = None) -> _Response:
        self.requests.append(request)
        self.timeouts.append(timeout)
        if not self.responses:
            raise AssertionError("unexpected extra download")
        return self.responses.pop(0)


def _install(monkeypatch: pytest.MonkeyPatch, responses: list[_Response]) -> tuple[_Opener, dict[str, object]]:
    opener = _Opener(responses)
    seen: dict[str, object] = {}

    def build(*handlers: object) -> _Opener:
        seen["handlers"] = handlers
        return opener

    monkeypatch.setattr(urllib.request, "build_opener", build)
    return opener, seen


def _forbid_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("network used")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(urllib.request, "build_opener", boom)
    monkeypatch.setattr(http.client, "HTTPSConnection", boom)


def test_product_urls_and_image_size_are_fixed() -> None:
    by_site = {product.site_id: product for product in fetch.PRODUCTS}
    assert list(by_site) == ["PAULI", "MARE_MOSCOVIENSE", "ISAEV"]
    assert (by_site["PAULI"].lat_deg, by_site["PAULI"].lon_deg) == (-44.1, 137.2)
    assert (by_site["MARE_MOSCOVIENSE"].lat_deg, by_site["MARE_MOSCOVIENSE"].lon_deg) == (27.7, 151.6)
    assert (by_site["ISAEV"].lat_deg, by_site["ISAEV"].lon_deg) == (-17.5, 147.9)
    paul = "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon135/data/DTM_MAP_02_S42E135S45E138SC"
    mare = "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon150/data/DTM_MAP_02_N30E150N27E153SC"
    isaev = "https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon147/data/DTM_MAP_02_S15E147S18E150SC"
    assert by_site["PAULI"].label_url == paul + ".lbl"
    assert by_site["PAULI"].image_url == paul + ".img"
    assert by_site["MARE_MOSCOVIENSE"].label_url == mare + ".lbl"
    assert by_site["MARE_MOSCOVIENSE"].image_url == mare + ".img"
    assert by_site["ISAEV"].label_url == isaev + ".lbl"
    assert by_site["ISAEV"].image_url == isaev + ".img"
    assert IMAGE_BYTES == 12288 * 12288 * 2 == 301_989_888
    assert LABEL_BYTE_CAP == 65_536
    assert fetch.RETRIEVAL_DATE == "2027-01-01"


def test_https_allowlist_rejects_other_hosts_ports_and_schemes() -> None:
    ok = require_https(f"https://{ALLOWED_HOST}/pub/pds3/tile.lbl")
    assert ok.hostname == ALLOWED_HOST
    for url in (
        f"http://{ALLOWED_HOST}/tile.lbl",
        f"https://user:secret@{ALLOWED_HOST}/tile.lbl",
        f"https://{ALLOWED_HOST}:8443/tile.lbl",
        "https://pds-geosciences.wustl.edu/lro/tile.img",
        "https://evil.example/tile.lbl",
        "ftp://data.darts.isas.jaxa.jp/tile.lbl",
    ):
        with pytest.raises(KaguyaTcError, match="refusing URL"):
            require_https(url)


def test_redirects_stay_on_the_jaxa_https_host() -> None:
    handler = AllowlistedRedirect()
    request = urllib.request.Request(f"https://{ALLOWED_HOST}/a.lbl")
    for target in (
        "https://pds-geosciences.wustl.edu/a.lbl",
        f"http://{ALLOWED_HOST}/a.lbl",
        "https://evil.example/a.lbl",
        f"https://user:secret@{ALLOWED_HOST}/a.lbl",
        f"https://{ALLOWED_HOST}:8443/a.lbl",
    ):
        with pytest.raises(KaguyaTcError, match="refusing URL"):
            handler.redirect_request(request, None, 302, "Found", {}, target)
    allowed = handler.redirect_request(request, None, 302, "Found", {}, f"https://{ALLOWED_HOST}/b.lbl")
    assert allowed is not None
    assert allowed.full_url == f"https://{ALLOWED_HOST}/b.lbl"
    relative = handler.redirect_request(request, None, 302, "Found", {}, "c.lbl")
    assert relative is not None
    assert relative.full_url == f"https://{ALLOWED_HOST}/c.lbl"


def test_redirect_body_read_is_capped() -> None:
    handler = AllowlistedRedirect()
    opened: dict[str, str] = {}

    class Parent:
        def open(self, req: urllib.request.Request, timeout: float | None = None) -> str:
            del timeout
            opened["url"] = req.full_url
            return "payload"

    handler.parent = Parent()
    request = urllib.request.Request(f"https://{ALLOWED_HOST}/a.lbl")
    request.timeout = 120
    headers = {"location": f"https://{ALLOWED_HOST}/moved.lbl"}
    short = _Body(b"abc")
    assert handler.http_error_302(request, short, 302, "Found", headers) == "payload"
    assert short.requested == REDIRECT_BODY_CAP + 1
    assert opened["url"] == f"https://{ALLOWED_HOST}/moved.lbl"
    overlong = _Body(b"x" * (REDIRECT_BODY_CAP + 1))
    with pytest.raises(KaguyaTcError, match="redirect body exceeds"):
        handler.http_error_302(request, overlong, 302, "Found", headers)
    assert overlong.requested == REDIRECT_BODY_CAP + 1


def test_stream_enforces_the_byte_cap_and_exact_length(tmp_path: Path) -> None:
    over = _Response(200, b"x" * 9)
    with pytest.raises(KaguyaTcError, match="exceeds 8 bytes"):
        stream_response_to_temp(over, tmp_path, prefix=".cap.", maximum=8, exact=None, require_length=False)
    assert over._body.reads == 1
    assert list(tmp_path.iterdir()) == []

    declared = _Response(200, b"x" * 9, {"Content-Length": "9"})
    with pytest.raises(KaguyaTcError, match="Content-Length 9 exceeds 8"):
        stream_response_to_temp(declared, tmp_path, prefix=".cap.", maximum=8, exact=None, require_length=False)
    assert declared._body.reads == 0

    missing = _Response(200, b"abcd")
    with pytest.raises(KaguyaTcError, match="missing Content-Length"):
        stream_response_to_temp(missing, tmp_path, prefix=".img.", maximum=4, exact=4, require_length=True)
    assert missing._body.reads == 0

    wrong = _Response(200, b"abcde", {"Content-Length": "5"})
    with pytest.raises(KaguyaTcError, match="Content-Length is 5; expected 4"):
        stream_response_to_temp(wrong, tmp_path, prefix=".img.", maximum=4, exact=4, require_length=True)
    assert wrong._body.reads == 0

    good = _Response(200, b"abcd", {"Content-Length": "4"})
    tmp, digest, size = stream_response_to_temp(
        good, tmp_path, prefix=".img.", maximum=4, exact=4, require_length=True
    )
    assert size == 4
    assert digest == _sha(b"abcd")
    assert tmp.read_bytes() == b"abcd"
    tmp.unlink()
    assert list(tmp_path.iterdir()) == []


def test_download_retries_interruptions_and_not_hard_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "cache"
    _mkdir_private(cache)
    dest = cache / "tile.lbl"
    url = f"https://{ALLOWED_HOST}/tile.lbl"
    short = [
        _Response(200, b"ab", {"Content-Length": "4"}),
        _Response(200, b"ab", {"Content-Length": "4"}),
        _Response(200, b"ab", {"Content-Length": "4"}),
    ]
    opener, _seen = _install(monkeypatch, short)
    with pytest.raises(KaguyaTcError, match="download failed"):
        cache_remote_file(
            url,
            dest,
            kind="label",
            maximum=4,
            exact=4,
            require_length=True,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert len(opener.requests) == 3
    assert not dest.exists()
    assert list(cache.glob(".*")) == []

    missing_pin_calls: list[object] = []

    def refuse(*_args: object, **_kwargs: object) -> None:
        missing_pin_calls.append(True)
        raise AssertionError("network used")

    monkeypatch.setattr(urllib.request, "build_opener", refuse)
    with pytest.raises(KaguyaTcError, match="--accept-new-data"):
        cache_remote_file(
            url,
            dest,
            kind="label",
            maximum=4,
            exact=4,
            require_length=True,
            recorded_sha=None,
            accept_new_data=False,
            stderr=io.StringIO(),
        )
    assert missing_pin_calls == []

    once, _seen = _install(monkeypatch, [_Response(404, b"no")])
    with pytest.raises(KaguyaTcError, match="HTTP 404"):
        cache_remote_file(
            url,
            dest,
            kind="label",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert len(once.requests) == 1
    assert not dest.exists()

    capped, _seen = _install(monkeypatch, [_Response(200, b"x" * 9)])
    with pytest.raises(KaguyaTcError, match="exceeds 8 bytes"):
        cache_remote_file(
            url,
            dest,
            kind="label",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert len(capped.requests) == 1
    assert list(cache.iterdir()) == []


def test_sha256_pin_rejects_a_mismatch_and_keeps_the_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "cache"
    _mkdir_private(cache)
    dest = cache / "tile.img"
    url = f"https://{ALLOWED_HOST}/tile.img"
    body = b"abcd"
    opener, seen = _install(monkeypatch, [_Response(200, body, {"Content-Length": "4"})])
    with pytest.raises(KaguyaTcError, match="SHA-256"):
        cache_remote_file(
            url,
            dest,
            kind="image",
            maximum=4,
            exact=4,
            require_length=True,
            recorded_sha="0" * 64,
            accept_new_data=False,
            stderr=io.StringIO(),
        )
    assert len(opener.requests) == 1
    assert not dest.exists()
    assert list(cache.glob(".*")) == []
    handlers = seen["handlers"]
    assert isinstance(handlers, tuple)
    assert any(handler is AllowlistedRedirect or isinstance(handler, AllowlistedRedirect) for handler in handlers)
    assert opener.requests[0].get_header("Accept-encoding") == "identity"
    assert opener.requests[0].get_header("User-agent") == fetch.USER_AGENT

    dest.write_bytes(b"original")
    opener, _seen = _install(monkeypatch, [_Response(200, b"new!", {"Content-Length": "4"})])
    with pytest.raises(KaguyaTcError, match="SHA-256"):
        cache_remote_file(
            url,
            dest,
            kind="image",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha="0" * 64,
            accept_new_data=False,
            stderr=io.StringIO(),
        )
    assert opener.requests == []
    assert dest.read_bytes() == b"original"

    digest = cache_remote_file(
        url,
        dest,
        kind="image",
        maximum=8,
        exact=None,
        require_length=False,
        recorded_sha=_sha(b"original"),
        accept_new_data=False,
        stderr=io.StringIO(),
    )
    assert digest == _sha(b"original")
    assert opener.requests == []

    with pytest.raises(KaguyaTcError, match="SHA-256"):
        require_pin("image", "ab", "cd", accept_new_data=False)
    require_pin("image", "ab", None, accept_new_data=True)
    require_pin("image", "ab", "cd", accept_new_data=True)


def test_symlink_cache_and_targets_are_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "repo"
    root.mkdir()
    with pytest.raises(KaguyaTcError, match="inside the repository"):
        ensure_cache_dir(root / "kaguya-tc", root)
    assert not (root / "kaguya-tc").exists()

    real = tmp_path / "real"
    real.mkdir()
    parent = tmp_path / "parent-link"
    parent.symlink_to(real, target_is_directory=True)
    with pytest.raises(KaguyaTcError, match="symlinked cache parent"):
        ensure_cache_dir(parent / "kaguya", root)
    assert list(real.iterdir()) == []

    outside = tmp_path / "outside"
    outside.mkdir()
    cache_link = tmp_path / "cache-link"
    cache_link.symlink_to(outside, target_is_directory=True)
    with pytest.raises(KaguyaTcError, match="symlinked cache directory"):
        ensure_cache_dir(cache_link, root)
    assert list(outside.iterdir()) == []

    cache = tmp_path / "cache"
    _mkdir_private(cache)
    target = tmp_path / "secret"
    target.write_bytes(b"secret-bytes")
    linked = cache / "tile.img"
    linked.symlink_to(target)
    with pytest.raises(KaguyaTcError, match="symlinked cache file"):
        cache_remote_file(
            f"https://{ALLOWED_HOST}/tile.img",
            linked,
            kind="image",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert target.read_bytes() == b"secret-bytes"
    with pytest.raises(KaguyaTcError, match="symlinked cache file"):
        sha256_file(linked)


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


def test_new_cache_directory_is_0700_independent_of_umask(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    for mask, name in ((0, "open-umask"), (0o177, "masked-umask")):
        cache = tmp_path / name
        old = os.umask(mask)
        try:
            ensure_cache_dir(cache, root)
        finally:
            os.umask(old)
        assert stat.S_IMODE(os.lstat(cache).st_mode) == 0o700


@pytest.mark.parametrize(
    ("mode", "accepted"),
    [
        (0o700, True),
        (0o750, True),
        (0o755, True),
        (0o770, False),
        (0o707, False),
        (0o775, False),
        (0o777, False),
    ],
)
def test_existing_cache_mode_is_rejected_only_when_group_or_other_can_write(
    tmp_path: Path, mode: int, accepted: bool
) -> None:
    root = _repo(tmp_path)
    cache = tmp_path / f"cache-{mode:04o}"
    cache.mkdir()
    cache.chmod(mode)
    if accepted:
        ensure_cache_dir(cache, root)
    else:
        with pytest.raises(KaguyaTcError, match="chmod 0700"):
            ensure_cache_dir(cache, root)
    assert stat.S_IMODE(os.lstat(cache).st_mode) == mode


def test_existing_cache_owned_by_another_user_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _repo(tmp_path)
    cache = tmp_path / "cache"
    _mkdir_private(cache)
    real_uid = os.geteuid()
    monkeypatch.setattr(fetch.os, "geteuid", lambda: real_uid + 1)
    with pytest.raises(KaguyaTcError, match="owner uid"):
        ensure_cache_dir(cache, root)
    assert stat.S_IMODE(os.lstat(cache).st_mode) == 0o700
    dest = cache / "tile.lbl"
    _forbid_network(monkeypatch)
    with pytest.raises(KaguyaTcError, match="owner uid"):
        cache_remote_file(
            f"https://{ALLOWED_HOST}/tile.lbl",
            dest,
            kind="label",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert not dest.exists()
    assert stat.S_IMODE(os.lstat(cache).st_mode) == 0o700


def test_cache_ancestor_symlink_and_dangling_symlink_are_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_network(monkeypatch)
    root = _repo(tmp_path)
    real = tmp_path / "real"
    nested = real / "mid"
    nested.mkdir(parents=True)
    nested.chmod(0o700)
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    cache = link / "mid" / "kaguya"
    with pytest.raises(KaguyaTcError, match="symlinked cache ancestor"):
        ensure_cache_dir(cache, root)
    assert not (nested / "kaguya").exists()

    (nested / "tile.img").write_bytes(b"abcd")
    # Hash and download validate the cache directory link/mid. link is that directory's parent.
    with pytest.raises(KaguyaTcError, match="symlinked cache parent"):
        sha256_file(link / "mid" / "tile.img")
    assert (nested / "tile.img").read_bytes() == b"abcd"
    with pytest.raises(KaguyaTcError, match="symlinked cache parent"):
        cache_remote_file(
            f"https://{ALLOWED_HOST}/tile.lbl",
            link / "mid" / "tile.lbl",
            kind="label",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert not (nested / "tile.lbl").exists()

    dangling = tmp_path / "dangling"
    dangling.symlink_to(tmp_path / "missing", target_is_directory=True)
    with pytest.raises(KaguyaTcError, match="dangling symlink"):
        ensure_cache_dir(dangling / "mid" / "kaguya", root)
    with pytest.raises(KaguyaTcError, match="dangling symlink"):
        ensure_cache_dir(dangling / "kaguya", root)


def test_group_writable_cache_is_refused_on_read_and_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_network(monkeypatch)
    cache = tmp_path / "cache"
    cache.mkdir()
    cache.chmod(0o777)
    dest = cache / "tile.lbl"
    with pytest.raises(KaguyaTcError, match="chmod 0700"):
        cache_remote_file(
            f"https://{ALLOWED_HOST}/tile.lbl",
            dest,
            kind="label",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert list(cache.iterdir()) == []
    assert stat.S_IMODE(os.lstat(cache).st_mode) == 0o777
    dest.write_bytes(b"abcd")
    with pytest.raises(KaguyaTcError, match="chmod 0700"):
        sha256_file(dest)
    with pytest.raises(KaguyaTcError, match="chmod 0700"):
        extract_window_bytes(dest, row0=0, row1=0, col0=0, col1=0, samples=1)
    assert dest.read_bytes() == b"abcd"
    assert stat.S_IMODE(os.lstat(cache).st_mode) == 0o777


def test_downloaded_cache_file_is_0600_when_umask_is_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / "cache"
    _mkdir_private(cache)
    dest = cache / "tile.lbl"
    _install(monkeypatch, [_Response(200, b"abcd")])
    old = os.umask(0)
    try:
        digest = cache_remote_file(
            f"https://{ALLOWED_HOST}/tile.lbl",
            dest,
            kind="label",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    finally:
        os.umask(old)
    assert digest == _sha(b"abcd")
    assert dest.read_bytes() == b"abcd"
    assert stat.S_IMODE(os.lstat(dest).st_mode) == 0o600


def test_atomic_write_keeps_the_original_and_rejects_symlinks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = tmp_path / "out"
    directory.mkdir()
    path = directory / "table.csv"
    path.write_bytes(b"original")
    path.chmod(0o640)

    def fail_replace(_src: object, _dst: object) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(fetch.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        write_bytes_atomic(path, b"new-bytes")
    assert path.read_bytes() == b"original"
    assert stat.S_IMODE(path.stat().st_mode) == 0o640
    assert list(directory.glob(".*")) == []

    monkeypatch.undo()
    write_bytes_atomic(path, b"abc")
    assert path.read_bytes() == b"abc"
    assert stat.S_IMODE(path.stat().st_mode) == 0o640
    fresh = directory / "new.csv"
    write_bytes_atomic(fresh, b"zzz")
    assert fresh.read_bytes() == b"zzz"
    assert stat.S_IMODE(fresh.stat().st_mode) == 0o600
    assert list(directory.glob(".*")) == []

    outside = tmp_path / "outside.csv"
    link = directory / "linked.csv"
    link.symlink_to(outside)
    with pytest.raises(KaguyaTcError, match="symlinked path"):
        write_bytes_atomic(link, b"zzz")
    assert not outside.exists()

    real_docs = tmp_path / "docs-real"
    real_docs.mkdir()
    docs = tmp_path / "docs"
    docs.symlink_to(real_docs, target_is_directory=True)
    with pytest.raises(KaguyaTcError, match="symlinked directory"):
        write_bytes_atomic(docs / "note.md", b"nope")
    assert list(real_docs.iterdir()) == []


def test_publish_failure_does_not_replace_a_cache_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "cache"
    _mkdir_private(cache)
    dest = cache / "tile.lbl"
    url = f"https://{ALLOWED_HOST}/tile.lbl"
    _install(monkeypatch, [_Response(200, b"abcd")])

    def fail_replace(_src: object, _dst: object) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(fetch.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        cache_remote_file(
            url,
            dest,
            kind="label",
            maximum=8,
            exact=None,
            require_length=False,
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )
    assert not dest.exists()
    assert list(cache.glob(".*")) == []


def test_image_and_label_helpers_use_the_caps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "cache"
    _mkdir_private(cache)
    monkeypatch.setattr(fetch, "IMAGE_BYTES", 4)
    opener, _seen = _install(monkeypatch, [_Response(200, b"abcd", {"Content-Length": "4"})])
    digest = cache_image(
        f"https://{ALLOWED_HOST}/tile.img",
        cache / "tile.img",
        recorded_sha=None,
        accept_new_data=True,
        stderr=io.StringIO(),
    )
    assert digest == _sha(b"abcd")
    assert opener.timeouts == [1800.0]
    monkeypatch.setattr(fetch, "LABEL_BYTE_CAP", 4)
    _install(monkeypatch, [_Response(200, b"12345")])
    with pytest.raises(KaguyaTcError, match="exceeds 4 bytes"):
        cache_label(
            f"https://{ALLOWED_HOST}/tile.lbl",
            cache / "tile.lbl",
            recorded_sha=None,
            accept_new_data=True,
            stderr=io.StringIO(),
        )


def test_pds3_registration_matches_the_mare_label_corners() -> None:
    text = _mare_label()
    assert '^IMAGE = ("DTM_MAP_02_N30E150N27E153SC.img", 1 <BYTES>)' in text
    label = parse_tc_label(text, "DTM_MAP_02_N30E150N27E153SC")
    assert label.line_offset == 122880.0
    assert label.sample_offset == -614400.0
    assert label.corner_abs_diff_max_deg < 5e-7
    assert label.qa_percent_dummy == pytest.approx(0.395824)
    assert (label.minimum_m, label.maximum_m) == (-5645, 778)
    lat, lon = pixel_latlon(label, 0, 0)
    assert (lat, lon) == (30.0, 150.0)
    assert lat == (label.line_offset - 0) / 4096.0
    assert lon == (0 - label.sample_offset) / 4096.0
    row = 12287
    got_lat, got_lon = pixel_latlon(label, row, row)
    assert got_lat == pytest.approx((label.line_offset - row) / 4096.0)
    assert got_lon == pytest.approx((row - label.sample_offset) / 4096.0)
    assert abs(got_lat - label.lower_right_lat) < 5e-7
    assert abs(got_lon - label.lower_right_lon) < 5e-7
    equator_km = BODY_RADIUS_KM * math.pi / (180.0 * 4096.0)
    assert abs(label.map_scale_km - equator_km) < 1e-9
    with pytest.raises(KaguyaTcError, match="PRODUCT_ID"):
        parse_tc_label(text, "OTHER")
    mercator = text.replace("SIMPLE CYLINDRICAL", "MERCATOR")
    with pytest.raises(KaguyaTcError, match="SIMPLE CYLINDRICAL"):
        parse_tc_label(mercator, label.product_id)


def test_extract_window_is_row_major_msb_and_refuses_a_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(fetch, "IMAGE_BYTES", 32)
    monkeypatch.setattr(fetch, "LINES", 4)
    image = tmp_path / "tile.img"
    image.write_bytes(_msb(list(range(16))))
    window = extract_window_bytes(image, row0=1, row1=2, col0=1, col1=2, samples=4)
    assert list(decode_msb_i16(window)) == [5, 6, 9, 10]
    counts = count_window_samples(window, dummy=DUMMY, valid_minimum=VALID_MINIMUM, valid_maximum=VALID_MAXIMUM)
    assert counts == (4, 4, 0, 0)
    raw = _msb([0, -9999, 32767, -9989, 32766])
    assert count_window_samples(raw, dummy=-9999, valid_minimum=-9989, valid_maximum=32766) == (5, 3, 2, 1)
    link = tmp_path / "linked.img"
    link.symlink_to(image)
    with pytest.raises(KaguyaTcError, match="symlinked cache file"):
        extract_window_bytes(link, row0=0, row1=0, col0=0, col1=0, samples=4)


def test_slope_plane_and_percentiles_match_the_independent_formula() -> None:
    ns = ns_baseline_m(RADIUS_M, MAP_RESOLUTION)
    assert f"{ns:.6f}" == "14.806323"
    assert f"{ew_baseline_m(0.0, RADIUS_M, MAP_RESOLUTION):.6f}" == "14.806323"
    assert f"{ew_baseline_m(-44.1, RADIUS_M, MAP_RESOLUTION):.6f}" == "10.632810"
    assert f"{ew_baseline_m(27.7, RADIUS_M, MAP_RESOLUTION):.6f}" == "13.109424"
    assert f"{ew_baseline_m(-17.5, RADIUS_M, MAP_RESOLUTION):.6f}" == "14.121042"
    row0, row1, col0, col1 = 430, 570, 430, 570
    label = _label_at(500.0, 500.0)
    grid = prepare_grid(_window(lambda row, _col: row, row0, row1, col0, col1), label, row0, row1, col0, col1)
    report = compute_disk(grid, tile_geometry(label), 0.0, 0.0, 0.0, 0.0, 80.0)
    expect = math.degrees(math.atan(2.0 / ns))
    assert report.mean_slope_deg == pytest.approx(expect)
    assert report.roughness_m == 0.0
    assert report.gap_count == 0
    assert report.valid_slope_count == report.pixel_count
    assert report.slope_p50_deg == report.slope_p90_deg == report.slope_max_deg == report.mean_slope_deg
    assert report.frac_le_5 == 0.0
    assert report.frac_le_10 == 1.0
    assert report.frac_le_15 == 1.0
    assert report.slope_score_5 == 0.0
    assert report.rough_score == 1.0
    assert report.access_5 == 0.5
    assert rounded_pair_mean(f"{report.slope_score_5:.6f}", f"{report.rough_score:.6f}") == f"{report.access_5:.6f}"

    lat = -44.1
    label_ew = _label_at(500.0 + lat * MAP_RESOLUTION, 500.0)
    grid_ew = prepare_grid(
        _window(lambda _row, col: col, row0, row1, col0, col1),
        label_ew,
        row0,
        row1,
        col0,
        col1,
    )
    geo = tile_geometry(label_ew)
    ew_report = compute_disk(grid_ew, geo, lat, 0.0, 0.0, 0.0, 80.0)
    pixels = pixels_in_disk(geo, lat, 0.0, 80.0)
    slopes: list[float] = []
    samples: list[tuple[float, float, float]] = []
    for row, col, east, north in pixels:
        stencil = {
            (row, col + 1): float(col + 1),
            (row, col - 1): float(col - 1),
            (row - 1, col): float(col),
            (row + 1, col): float(col),
        }
        pixel_lat, _pixel_lon = geo.pixel_center(row, col)
        slopes.append(slope_deg_at(row, col, stencil, pixel_lat, radius_m=RADIUS_M, ppd=MAP_RESOLUTION))
        samples.append((east, north, float(col)))
    assert ew_report.mean_slope_deg == pytest.approx(sum(slopes) / len(slopes))
    assert ew_report.roughness_m == pytest.approx(plane_rms_m(samples))
    assert ew_report.roughness_m < 1e-9

    points = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (1.0, 1.0, 4.0)]
    assert plane_rms_m(points) == pytest.approx(1.0)
    with pytest.raises(SiteFomV3Error, match="collinear"):
        plane_rms_m([(0.0, 0.0, 0.0), (1.0, 0.0, 1.0), (2.0, 0.0, 2.0)])
    assert percentile_type7([0.0, 1.0, 2.0, 3.0], 0.5) == pytest.approx(1.5)
    assert percentile_type7([4.0], 0.9) == 4.0
    with pytest.raises(KaguyaTcError, match="empty"):
        percentile_type7([], 0.5)
    assert best_disk_shift("250.00", "750.00", "0.00", "0.00") == ("250.00", "750.00", "790.57")
    assert best_disk_shift("0.00", "750.00", "-250.00", "750.00") == ("250.00", "0.00", "250.00")
    assert sub_fmt("1.0000005", "1.0000000", 6) == "0.000000"


def test_gaps_tie_break_and_best_disk_shift_on_a_synthetic_grid() -> None:
    row0, row1, col0, col1 = 300, 700, 300, 700
    label = _label_at(500.0, 500.0)
    gaps = {(500, 500): -9999, (500, 501): -9990, (500, 502): 32767}

    def gappy(row: int, col: int) -> int:
        return gaps.get((row, col), 0)

    grid = prepare_grid(_window(gappy, row0, row1, col0, col1), label, row0, row1, col0, col1)
    geo = tile_geometry(label)
    report = compute_disk(grid, geo, 0.0, 0.0, 0.0, 0.0, 80.0)
    pixels = pixels_in_disk(geo, 0.0, 0.0, 80.0)
    bad = set(gaps)
    expected_slopes = 0
    for row, col, _east, _north in pixels:
        if (row, col) in bad:
            continue
        neighbours = ((row, col + 1), (row, col - 1), (row - 1, col), (row + 1, col))
        if all(point not in bad for point in neighbours):
            expected_slopes += 1
    assert report.pixel_count == len(pixels)
    assert report.gap_count == 3
    assert report.dummy_count == 1
    assert report.valid_elev_count == len(pixels) - 3
    assert report.valid_slope_count == expected_slopes
    assert report.valid_slope_count < report.valid_elev_count
    assert report.gap_fraction == pytest.approx(3 / len(pixels))
    assert report.roughness_m == 0.0
    assert report.mean_slope_deg == 0.0
    assert report.access_5 == 1.0

    flat = prepare_grid(_window(lambda _row, _col: 0, row0, row1, col0, col1), label, row0, row1, col0, col1)
    found, order = score_lattice(
        flat, geo, 0.0, 0.0, disk_radius_m=80.0, search_radius_m=1000.0, spacing_m=1000.0
    )
    assert [key for key in order] == [
        ("0.00", "0.00"),
        ("0.00", "1000.00"),
        ("1000.00", "0.00"),
        ("0.00", "-1000.00"),
        ("-1000.00", "0.00"),
    ]
    assert all(item is not None and item.access_5 == 1.0 for item in found.values())
    tied = choose_best(found, order)
    assert (tied.east_m, tied.north_m) == (0.0, 0.0)
    reversed_winner = choose_best(found, list(reversed(order)))
    assert (reversed_winner.east_m, reversed_winner.north_m) == (-1000.0, 0.0)

    def spiked(row: int, col: int) -> int:
        if 498 <= row <= 502 and 498 <= col <= 502:
            return 800
        return 0

    spiked_grid = prepare_grid(_window(spiked, row0, row1, col0, col1), label, row0, row1, col0, col1)
    spiked_found, spiked_order = score_lattice(
        spiked_grid, geo, 0.0, 0.0, disk_radius_m=80.0, search_radius_m=1000.0, spacing_m=1000.0
    )
    winner = choose_best(spiked_found, spiked_order)
    assert (winner.east_m, winner.north_m) == (0.0, 1000.0)
    origin = spiked_found[("0.00", "0.00")]
    north = spiked_found[("0.00", "1000.00")]
    assert origin is not None and north is not None
    assert origin.access_5 < north.access_5
    assert north.access_5 == 1.0

    empty = prepare_grid(_window(lambda _row, _col: -9999, row0, row1, col0, col1), label, row0, row1, col0, col1)
    empty_found, empty_order = score_lattice(
        empty, geo, 0.0, 0.0, disk_radius_m=80.0, search_radius_m=1000.0, spacing_m=1000.0
    )
    assert all(item is None for item in empty_found.values())
    with pytest.raises(KaguyaTcError, match="no scorable"):
        choose_best(empty_found, empty_order)

    short = prepare_grid(_msb([0] * 400), label, 500, 519, 500, 519)
    with pytest.raises(KaguyaTcError, match="outside the extracted window"):
        compute_disk(short, geo, 0.0, 0.0, 0.0, 0.0, 80.0)


def test_cli_rejects_accept_new_data_or_cache_dir_without_fetch() -> None:
    err = io.StringIO()
    assert comparison.main(["--accept-new-data"], stderr=err, root=ROOT) == 1
    assert "--accept-new-data requires --fetch" in err.getvalue()
    err = io.StringIO()
    assert comparison.main(["--cache-dir", "/tmp/kaguya-tc-test"], stderr=err, root=ROOT) == 1
    assert "--cache-dir requires --fetch" in err.getvalue()


def _record_hashes(root: Path) -> dict[str, bytes]:
    recorded: dict[str, bytes] = {}
    for folder in ("data", "docs", "results"):
        base = root / folder
        for path in base.rglob("*"):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(root).as_posix()
            if relative in NEW_OUTPUTS:
                continue
            if path.suffix.lower() not in {".csv", ".md", ".json"}:
                continue
            recorded[relative] = path.read_bytes()
    recorded["pyproject.toml"] = (root / "pyproject.toml").read_bytes()
    return recorded


def test_offline_regeneration_is_byte_identical_and_consistent(monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    before = _record_hashes(ROOT)
    first = comparison.comparison_texts(ROOT)
    second = comparison.comparison_texts(ROOT)
    assert first == second
    assert set(first) == NEW_OUTPUTS
    for relative, text in first.items():
        assert text.endswith("\n")
        assert "\r" not in text
        comparison.write_bytes_atomic(ROOT / relative, text.encode("utf-8"))
    err = io.StringIO()
    assert comparison.main(["--write-doc"], stderr=err, root=ROOT) == 0
    assert err.getvalue() == ""
    assert comparison.main([], stderr=err, root=ROOT) == 0
    for relative, text in first.items():
        assert (ROOT / relative).read_bytes() == text.encode("utf-8")
    after = _record_hashes(ROOT)
    assert after == before

    manifest = comparison._load_json(ROOT / comparison.MANIFEST_REL)
    assert manifest["dec012_ranking_modified"] is False
    assert manifest["ranking_note"] == comparison.RANKING_NOTE
    assert manifest["retrieval_date"] == "2027-01-01"
    assert manifest["dataset_id"] == DATASET_ID
    assert manifest["image_bytes"] == IMAGE_BYTES
    doc = first["docs/kaguya-tc-comparison-v1.md"]
    for phrase in (
        comparison.RANKING_NOTE,
        "14.806323",
        "118.4506",
        "7.403162",
        "published (MAP_SCALE; equals the value calculated from 1737.4 km and 4096 px/deg)",
        "largely an effect of the finer baseline",
        "gap",
        "assumption",
        "planning estimate",
        "calculated",
        "published",
        "DEC-012",
    ):
        assert phrase in doc
    results = first["results/kaguya_tc_comparison_v1.md"]
    assert comparison.RANKING_NOTE in results
    assert "14.806323" in results
    assert "118.4506" in results
    assert "largely an effect of the finer baseline" in results

    access = comparison._index(comparison._read_csv(ROOT / comparison.ACCESS_REL), "access")
    sldem = comparison._index(comparison._read_csv(ROOT / comparison.SLDEM_ACCESS_REL), "sldem")
    fom = comparison._index(comparison._read_csv(ROOT / comparison.FOM_REL), "fom")
    rows = comparison._read_csv(ROOT / comparison.COMPARISON_CSV_REL)
    assert [row["site_id"] for row in rows] == ["PAULI", "MARE_MOSCOVIENSE", "ISAEV"]
    assert [fom[site]["variant_a_rank"] for site in ("PAULI", "MARE_MOSCOVIENSE", "ISAEV")] == ["1", "2", "3"]
    for row in rows:
        site = row["site_id"]
        assert row["variant_a_rank"] == fom[site]["variant_a_rank"]
        assert row["variant_a_fom"] == fom[site]["variant_a_fom"]
        assert row["equator_m_per_px"] == "7.403162"
        assert row["slope_baseline_ns_m"] == "14.806323"
        assert row["sldem_slope_baseline_ns_m"] == "118.4506"
        assert row["at_sldem_east_m"] == f"{float(sldem[site]['foot5_east_m']):.2f}"
        assert row["at_sldem_north_m"] == f"{float(sldem[site]['foot5_north_m']):.2f}"
        assert row["sldem_best_access_5"] == sldem[site]["terrain_access_score"] == fom[site]["terrain_access_score"]
        assert row["sldem_best_access_5"] == sldem[site]["foot5_access_5"]
        assert access[site]["best_access_5"] == row["best_access_5"]
        assert access[site]["window_sha256"] == row["window_sha256"]
        assert row["delta_best_mean_slope_deg"] == sub_fmt(row["best_mean_slope_deg"], sldem[site]["foot5_mean_slope_deg"], 6)
        assert row["delta_best_roughness_m"] == sub_fmt(row["best_roughness_m"], sldem[site]["foot5_roughness_m"], 6)
        assert row["delta_best_terrain_access"] == sub_fmt(row["best_access_5"], sldem[site]["terrain_access_score"], 6)
        shift = best_disk_shift(
            row["best_east_m"], row["best_north_m"], sldem[site]["foot5_east_m"], sldem[site]["foot5_north_m"]
        )
        assert (row["best_shift_east_m"], row["best_shift_north_m"], row["best_shift_distance_m"]) == shift
        assert row["centred_access_5"] == rounded_pair_mean(row["centred_slope_score_5"], row["centred_rough_score"])
        assert row["best_access_5"] == rounded_pair_mean(row["best_slope_score_5"], row["best_rough_score"])
        assert row["at_sldem_access_5"] == rounded_pair_mean(row["at_sldem_slope_score_5"], row["at_sldem_rough_score"])
        assert int(row["window_gap_count"]) >= int(row["window_dummy_count"])
        assert float(row["best_access_5"]) + 1e-9 >= float(row["centred_access_5"])

    for path in ROOT.rglob("*"):
        if any(part in {".git", ".venv", "__pycache__"} for part in path.parts):
            continue
        if path.is_file() and path.suffix.lower() in {".img", ".lbl"}:
            raise AssertionError(f"raw tile inside the repository: {path}")


def test_five_deg_sentence_reads_mean_slopes_not_stored_scores() -> None:
    def row(mean: str, score: str) -> dict[str, str]:
        out: dict[str, str] = {}
        for prefix in ("centred", "best", "at_sldem"):
            out[f"{prefix}_mean_slope_deg"] = mean
            out[f"{prefix}_slope_score_5"] = score
        return out

    high = comparison._five_deg_sentence([row("6.626457", "0.500000")])
    assert "at least the 5 deg assumption" in high
    assert "finer baseline" in high
    low = comparison._five_deg_sentence([row("4.000000", "0.000000")])
    assert "at least the 5 deg assumption" not in low
    assert "finer baseline" not in low


def test_disk_checks_recompute_scores_and_reject_mutations() -> None:
    access = comparison._index(comparison._read_csv(ROOT / comparison.ACCESS_REL), "access")
    for site_id, row in access.items():
        for prefix in ("centred", "best", "at_sldem"):
            comparison._check_disk_strings(row, prefix, site_id)

    original = access["PAULI"]
    slope = dict(original)
    assert slope["centred_mean_slope_deg"] == "8.070248"
    slope["centred_mean_slope_deg"] = "8.570248"
    with pytest.raises(KaguyaTcError, match="slope score"):
        comparison._check_disk_strings(slope, "centred", "PAULI")

    rough = dict(original)
    assert rough["centred_roughness_m"] == "4.453703"
    rough["centred_roughness_m"] = "4.953703"
    with pytest.raises(KaguyaTcError, match="roughness score"):
        comparison._check_disk_strings(rough, "centred", "PAULI")

    best = dict(original)
    recomputed, _frac, _rough, _access = rounded_access(
        float(best["best_mean_slope_deg"]),
        0.0,
        float(best["best_roughness_m"]),
        10.0,
    )
    expected = f"{recomputed:.6f}"
    # Committed PAULI best 10 deg score is one published unit from the score
    # of the already rounded mean. One unit passes. Two units fail.
    assert best["best_slope_score_10"] == "0.304109"
    assert expected == "0.304110"
    best["best_slope_score_10"] = "0.304108"
    with pytest.raises(KaguyaTcError, match="slope score at 10 deg"):
        comparison._check_disk_strings(best, "best", "PAULI")

    centred = dict(original)
    assert centred["centred_rough_score"] == "0.777315"
    centred["centred_rough_score"] = "0.777317"
    with pytest.raises(KaguyaTcError, match="roughness score"):
        comparison._check_disk_strings(centred, "centred", "PAULI")


def test_fetch_refuses_a_cache_inside_the_repo_before_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "repo"
    (root / "data").mkdir(parents=True)
    with pytest.raises(KaguyaTcError, match="inside the repository"):
        comparison.fetch_study(root, root / "tiles", io.StringIO(), accept_new_data=True)
    assert not (root / "tiles").exists()
