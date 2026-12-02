#!/usr/bin/env python3
"""Verify VitaPluginHub VPK structure, safe paths and PARAM.SFO identity."""

from __future__ import annotations

import argparse
import json
import os
import stat
import struct
import sys
import zipfile
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Dict

SFO_HEADER = struct.Struct("<4sIIII")
SFO_ENTRY = struct.Struct("<HHIII")
SFO_MAGIC = b"\x00PSF"
SFO_VERSION = 0x00000101
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
REQUIRED_FILES = {
    "sce_sys/param.sfo",
    "sce_sys/icon0.png",
    "eboot.bin",
    "plugins.json",
    "cacert.pem",
}
MAX_VPK_ENTRIES = 64
MAX_VPK_EXPANDED_BYTES = 64 * 1024 * 1024
MAX_VPK_ENTRY_BYTES = 32 * 1024 * 1024
MAX_VPK_COMPRESSION_RATIO = 200
MAX_VPK_ARCHIVE_BYTES = 128 * 1024 * 1024


class VpkError(ValueError):
    """The VPK is malformed or its package identity is not as expected."""


def parse_sfo(data: bytes) -> Dict[str, str]:
    if len(data) < SFO_HEADER.size:
        raise VpkError("PARAM.SFO is shorter than its header")
    magic, version, key_table, data_table, count = SFO_HEADER.unpack_from(data)
    if magic != SFO_MAGIC or version != SFO_VERSION:
        raise VpkError("PARAM.SFO magic or version is invalid")
    entries_end = SFO_HEADER.size + count * SFO_ENTRY.size
    if entries_end > len(data) or key_table < entries_end or data_table < key_table or data_table > len(data):
        raise VpkError("PARAM.SFO table offsets are outside the file")

    values: Dict[str, str] = {}
    for index in range(count):
        offset = SFO_HEADER.size + index * SFO_ENTRY.size
        key_offset, fmt, length, max_length, value_offset = SFO_ENTRY.unpack_from(data, offset)
        key_start = key_table + key_offset
        if key_start >= data_table:
            raise VpkError("PARAM.SFO key offset is outside the key table")
        key_end = data.find(b"\0", key_start, data_table)
        if key_end < 0:
            raise VpkError("PARAM.SFO key is not NUL terminated")
        try:
            key = data[key_start:key_end].decode("ascii")
        except UnicodeDecodeError as exc:
            raise VpkError("PARAM.SFO key is not ASCII") from exc
        value_start = data_table + value_offset
        if length > max_length or value_start + length > len(data):
            raise VpkError("PARAM.SFO value is outside the data table")
        raw = data[value_start:value_start + length]
        if fmt == 0x0204:
            try:
                value = raw.split(b"\0", 1)[0].decode("utf-8")
            except UnicodeDecodeError as exc:
                raise VpkError("PARAM.SFO value is not UTF-8 for %s" % key) from exc
        elif fmt == 0x0404 and length == 4:
            value = struct.unpack("<I", raw)[0]
        else:
            raise VpkError("unsupported PARAM.SFO value format for %s: 0x%04x" % (key, fmt))
        if key in values:
            raise VpkError("duplicate PARAM.SFO key: %s" % key)
        values[key] = value
    return values


def _reject_symlink_path(path: Path) -> None:
    absolute = Path(os.path.abspath(os.fspath(path)))
    current = Path(absolute.anchor)
    for component in absolute.parts[1:]:
        current = current / component
        if current.is_symlink():
            raise VpkError("VPK path contains a symbolic link: %s" % current)


def _validate_png_header(icon: bytes) -> None:
    if len(icon) < 33 or not icon.startswith(PNG_MAGIC):
        raise VpkError("sce_sys/icon0.png is not a valid PNG IHDR")
    if struct.unpack(">I", icon[8:12])[0] != 13 or icon[12:16] != b"IHDR":
        raise VpkError("sce_sys/icon0.png has an invalid PNG IHDR")
    ihdr = icon[12:29]
    expected_crc = struct.unpack(">I", icon[29:33])[0]
    import zlib
    if zlib.crc32(ihdr) & 0xFFFFFFFF != expected_crc:
        raise VpkError("sce_sys/icon0.png has an invalid IHDR CRC")
    width, height = struct.unpack(">II", icon[16:24])
    bit_depth, color_type, compression, filter_method, interlace = icon[24:29]
    valid_depths = {
        0: {1, 2, 4, 8, 16},
        2: {8, 16},
        3: {1, 2, 4, 8},
        4: {8, 16},
        6: {8, 16},
    }
    if width == 0 or height == 0 or width > 0x7FFFFFFF or height > 0x7FFFFFFF:
        raise VpkError("sce_sys/icon0.png has invalid dimensions")
    if color_type not in valid_depths or bit_depth not in valid_depths[color_type]:
        raise VpkError("sce_sys/icon0.png has invalid bit-depth/color-type")
    if compression != 0 or filter_method != 0 or interlace not in (0, 1):
        raise VpkError("sce_sys/icon0.png has invalid compression/filter/interlace")


def verify_vpk(
    path: str,
    title_id: str,
    title: str,
    app_version: str,
    *,
    max_entries: int = MAX_VPK_ENTRIES,
    max_expanded_bytes: int = MAX_VPK_EXPANDED_BYTES,
    max_entry_bytes: int = MAX_VPK_ENTRY_BYTES,
    max_compression_ratio: float = MAX_VPK_COMPRESSION_RATIO,
    max_archive_bytes: int = MAX_VPK_ARCHIVE_BYTES,
) -> Dict[str, object]:
    source = Path(path)
    _reject_symlink_path(source)
    if not source.is_file():
        raise VpkError("VPK path must be an existing regular file")
    try:
        archive_size = source.stat().st_size
    except OSError as exc:
        raise VpkError("cannot inspect VPK size: %s" % exc) from exc
    if archive_size > max_archive_bytes:
        raise VpkError("VPK exceeds the configured archive-size limit")
    try:
        archive = zipfile.ZipFile(source, "r")
    except (OSError, zipfile.BadZipFile) as exc:
        raise VpkError("cannot open VPK: %s" % exc) from exc

    with archive:
        infos = archive.infolist()
        if len(infos) > max_entries:
            raise VpkError("VPK exceeds the configured entry-count limit")

        names = [info.filename for info in infos]
        exact_names = set()
        folded_names = set()
        expanded_total = 0
        for info in infos:
            name = info.filename
            entry_path = PurePosixPath(name)
            if (
                not name
                or name.startswith("/")
                or "\\" in name
                or ":" in name
                or any(unicodedata.category(char) in {"Cc", "Cf", "Cs"} for char in name)
                or ".." in entry_path.parts
            ):
                raise VpkError("unsafe VPK path: %s" % name)
            folded = entry_path.as_posix().casefold()
            if folded in folded_names:
                raise VpkError("duplicate or case-colliding VPK paths are not allowed")
            folded_names.add(folded)
            exact_names.add(name)

            if info.flag_bits & 0x1:
                raise VpkError("encrypted VPK entries are not supported: %s" % name)
            mode = (info.external_attr >> 16) & 0xFFFF
            kind = stat.S_IFMT(mode)
            if kind not in (0, stat.S_IFREG):
                raise VpkError("special filesystem entries are not allowed: %s" % name)
            if info.file_size < 0 or info.compress_size < 0:
                raise VpkError("invalid VPK entry size: %s" % name)
            if info.file_size > max_entry_bytes:
                raise VpkError("VPK entry exceeds the configured size limit: %s" % name)
            expanded_total += info.file_size
            if expanded_total > max_expanded_bytes:
                raise VpkError("VPK exceeds the configured expanded-size limit")
            if info.file_size >= 64 * 1024 and (
                info.compress_size == 0
                or info.file_size > info.compress_size * max_compression_ratio
            ):
                raise VpkError("suspicious VPK compression ratio: %s" % name)

        if len(names) != len(exact_names):
            raise VpkError("duplicate VPK paths are not allowed")
        if exact_names != REQUIRED_FILES:
            missing = sorted(REQUIRED_FILES - exact_names)
            extra = sorted(exact_names - REQUIRED_FILES)
            raise VpkError("VPK contents mismatch (missing=%r extra=%r)" % (missing, extra))

        bad_member = archive.testzip()
        if bad_member is not None:
            raise VpkError("VPK CRC check failed for %s" % bad_member)

        sfo = parse_sfo(archive.read("sce_sys/param.sfo"))
        expected = {
            "TITLE": title,
            "TITLE_ID": title_id,
            "APP_VER": app_version,
        }
        for key, value in expected.items():
            if sfo.get(key) != value:
                raise VpkError("PARAM.SFO %s mismatch: expected %r, got %r" % (key, value, sfo.get(key)))

        icon = archive.read("sce_sys/icon0.png")
        _validate_png_header(icon)
        executable = archive.read("eboot.bin")
        if len(executable) < 64:
            raise VpkError("eboot.bin is unexpectedly small")
        catalog = json.loads(archive.read("plugins.json").decode("utf-8"))
        if not isinstance(catalog, dict):
            raise VpkError("plugins.json root must be an object")
        certificate = archive.read("cacert.pem")
        if b"-----BEGIN CERTIFICATE-----" not in certificate:
            raise VpkError("cacert.pem contains no PEM certificate")

        return {
            "entries": len(infos),
            "vpk_bytes": os.path.getsize(source),
            "eboot_bytes": len(executable),
            "title": sfo["TITLE"],
            "title_id": sfo["TITLE_ID"],
            "app_version": sfo["APP_VER"],
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vpk")
    parser.add_argument("--title-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--app-version", required=True)
    args = parser.parse_args()
    try:
        result = verify_vpk(args.vpk, args.title_id, args.title, args.app_version)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, VpkError) as exc:
        print("VPK verification: ERROR: %s" % exc, file=sys.stderr)
        return 1
    print(
        "VPK verification: OK (%d entries; %s / %s / APP_VER %s; eboot %d bytes)"
        % (result["entries"], result["title"], result["title_id"], result["app_version"], result["eboot_bytes"])
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
