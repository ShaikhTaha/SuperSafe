"""
Recognise phone backups ("readback" dumps) and inspect a super.img that is already in a folder.

A readback dump is a copy of ONE phone. It carries that phone's identity and calibration
partitions (IMEI, RF calibration, ...). Flashing those onto another phone clones the IMEI
(illegal in India) and can kill the network. A super.img read back from a phone in the middle
of an OTA update is also incomplete: part of the data lives in snapshot ("cow") partitions.

Findings are returned as (level, code, params) tuples; levels match planner.BLOCK/CONFIRM/INFO.
"""
from __future__ import annotations

import os

from . import lp
from .sparse import ImageSource, SparseError

BLOCK, CONFIRM, INFO = "BLOCK", "CONFIRM", "INFO"

# Partitions that hold per-device identity / calibration data (MediaTek and Qualcomm names).
IDENTITY = ("nvram", "nvdata", "nvcfg", "proinfo", "protect1", "protect2", "otp",
            "modemst1", "modemst2", "fsg", "fsc")
_EXTS = ("", ".img", ".bin")


def _has_data(path: str, n: int = 1 << 20) -> bool:
    try:
        with open(path, "rb") as f:
            return any(f.read(n))
    except OSError:
        return False


def identity_files(dirs: list[str]) -> list[str]:
    """Names of identity partitions with real (non-zero) data. Two or more mean a phone backup."""
    found: list[str] = []
    for d in dirs:
        try:
            entries = os.listdir(d)
        except OSError:
            continue
        for e in sorted(entries):
            stem, ext = os.path.splitext(e.lower())
            if stem in IDENTITY and ext in _EXTS and e not in found:
                p = os.path.join(d, e)
                if os.path.isfile(p) and _has_data(p):
                    found.append(e)
    return found if len(found) >= 2 else []


def find_super(dirs: list[str]) -> str | None:
    for d in dirs:
        try:
            for e in os.listdir(d):
                if e.lower() == "super.img" and os.path.isfile(os.path.join(d, e)):
                    return os.path.join(d, e)
        except OSError:
            continue
    return None


class _PartView:
    """Read a logical partition of a super image through its extents (enough for probe_fs)."""

    def __init__(self, src: ImageSource, md: lp.Metadata, p: lp.PartitionEntry):
        self.src, self.size = src, md.partition_size(p)
        self.extents = [(e.target_data * 512, e.num_sectors * 512) for e in md.partition_extents(p)
                        if e.target_type == lp.TARGET_TYPE_LINEAR]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read_at(self, offset: int, n: int) -> bytes:
        out, pos = bytearray(), 0
        for phys, length in self.extents:
            if n <= 0:
                break
            if offset < pos + length:
                start = max(offset - pos, 0)
                take = min(length - start, n)
                out += self.src.read_at(phys + start, take)
                offset += take
                n -= take
            pos += length
        return bytes(out)


def inspect_super(path: str) -> list[tuple[str, str, dict]]:
    from .firmware import probe_fs          # local import: firmware imports this module
    from .writer import WriteError, check_image_builder
    name = os.path.basename(path)
    try:
        with ImageSource(path) as src:
            md = lp.parse_metadata_blob(src.read_at(0, min(src.size, 8 << 20)))
            snapshot = [p.name for p in md.partitions if p.name.endswith("-cow")]
            if snapshot or any(g.name == "cow" for g in md.groups):
                return [(BLOCK, "super_snapshot", {"file": name})]
            overflow = []
            for p in md.partitions:
                if md.partition_size(p) < 4096:
                    continue
                fs = probe_fs(_PartView(src, md, p))
                if fs.fs_size is not None and fs.fs_size > md.partition_size(p):
                    overflow.append(p.name)
            if overflow:
                return [(BLOCK, "super_fs_overflow", {"file": name, "parts": ", ".join(overflow)})]
            try:
                check_image_builder(md, md.geometry.logical_block_size)
            except WriteError:
                return [(CONFIRM, "super_device_written", {"file": name})]
            n = sum(1 for p in md.partitions if md.partition_size(p) > 0)
            return [(INFO, "super_present_ok", {"file": name, "n": n})]
    except (lp.LpError, SparseError, OSError) as e:
        return [(CONFIRM, "super_unreadable", {"file": name, "err": str(e)})]


def inspect_folder(dirs: list[str]) -> list[tuple[str, str, dict]]:
    """Findings for a folder without a super_def recipe. Empty list = nothing recognised."""
    ids = identity_files(dirs)
    sup = find_super(dirs)
    if not ids and not sup:
        return []
    out: list[tuple[str, str, dict]] = [(BLOCK, "dump_folder", {})]
    if ids:
        out.append((BLOCK, "dump_identity", {"files": ", ".join(ids)}))
    if sup:
        out += inspect_super(sup)
    out.append((INFO, "need_official", {}))
    return out
