"""
Independent read-back verification of a finished super image.

This module deliberately does NOT reuse the writer. It has its own minimal
sparse decoder for the output, re-reads it the way a phone would (geometry ->
metadata slots -> extents) using the same validation rules as AOSP liblp
reader.cpp, and compares every byte of every partition against the source
image. Source images are read with sparse.ImageSource; that decoder is checked
byte-for-byte against Google's lpmake in CI (tests/compare_lpmake.py).
"""
from __future__ import annotations

import bisect
import hashlib
import os
import struct
from dataclasses import dataclass, field
from typing import Callable

from . import lp
from .sparse import ImageSource

_SPARSE_MAGIC = 0xED26FF3A


class VerifyError(Exception):
    pass


class _OutputReader:
    """Minimal, separate expanded-view reader for the output file."""

    def __init__(self, path: str):
        self.path = path
        self.fh = open(path, "rb")
        head = self.fh.read(28)
        self.sparse = len(head) >= 4 and struct.unpack_from("<I", head)[0] == _SPARSE_MAGIC
        if not self.sparse:
            self.size = os.path.getsize(path)
            return
        magic, major, minor, fhs, chs, bs, tblks, tchunks, _ = struct.unpack("<IHHHHIIII", head)
        if major != 1 or fhs < 28 or chs < 12:
            raise VerifyError("Output sparse header is invalid.")
        self.bs = bs
        self.size = tblks * bs
        self.chunks = []   # (start_byte, length, type, file_off, fill)
        pos = fhs
        out = 0
        fsize = os.path.getsize(path)
        for _ in range(tchunks):
            self.fh.seek(pos)
            ch = self.fh.read(12)
            if len(ch) != 12:
                raise VerifyError("Output sparse file is truncated.")
            ctype, _r, csz, tsz = struct.unpack("<HHII", ch)
            body = pos + chs
            if ctype == 0xCAC1:
                if tsz - chs != csz * bs or body + csz * bs > fsize:
                    raise VerifyError("Output sparse raw chunk is invalid.")
                self.chunks.append((out, csz * bs, "raw", body, None))
                out += csz * bs
            elif ctype == 0xCAC2:
                self.fh.seek(body)
                fill = self.fh.read(4)
                self.chunks.append((out, csz * bs, "fill", body, fill))
                out += csz * bs
            elif ctype == 0xCAC3:
                self.chunks.append((out, csz * bs, "skip", body, None))
                out += csz * bs
            elif ctype == 0xCAC4:
                pass
            else:
                raise VerifyError(f"Output has unknown sparse chunk type 0x{ctype:04X}.")
            pos = body + (tsz - chs)
        if out != self.size:
            raise VerifyError("Output sparse chunks do not cover the whole image.")
        if pos != fsize:
            raise VerifyError("Output sparse file has unexpected trailing data.")
        self.starts = [c[0] for c in self.chunks]

    def close(self):
        self.fh.close()

    def is_dont_care(self, offset: int, n: int) -> bool:
        if not self.sparse:
            return False
        i = bisect.bisect_right(self.starts, offset) - 1
        start, length, kind, _o, _f = self.chunks[i]
        return kind == "skip" and offset + n <= start + length

    def read(self, offset: int, n: int) -> bytes:
        if offset + n > self.size:
            raise VerifyError("Read beyond the end of the output image.")
        if not self.sparse:
            self.fh.seek(offset)
            d = self.fh.read(n)
            if len(d) != n:
                raise VerifyError("Output image is truncated.")
            return d
        res = bytearray()
        i = bisect.bisect_right(self.starts, offset) - 1
        while n:
            start, length, kind, foff, fill = self.chunks[i]
            inner = offset - start
            take = min(n, length - inner)
            if kind == "raw":
                self.fh.seek(foff + inner)
                res += self.fh.read(take)
            elif kind == "fill":
                rot = inner % 4
                pat = fill[rot:] + fill[:rot]
                res += (pat * (take // 4 + 1))[:take]
            else:
                # DONT_CARE: the flash tool leaves this region untouched on the phone.
                res += bytes(take)
            offset += take
            n -= take
            i += 1
        return bytes(res)


@dataclass
class VerifyReport:
    ok: bool = False
    output_sha256: str = ""
    output_size: int = 0
    expanded_size: int = 0
    sparse: bool = False
    partitions_checked: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def verify_super(out_path: str, expected: lp.Metadata, images: dict[str, ImageSource],
                 progress: Callable[[int, int], None] | None = None,
                 cancelled: Callable[[], bool] | None = None) -> VerifyReport:
    rep = VerifyReport()
    r = _OutputReader(out_path)
    try:
        rep.sparse = r.sparse
        rep.expanded_size = r.size
        if r.size != expected.total_super_size():
            raise VerifyError(f"Output size {r.size} does not match the super size "
                              f"{expected.total_super_size()}.")
        # 1. reserved area must be zero
        if r.read(0, lp.PARTITION_RESERVED_BYTES) != bytes(lp.PARTITION_RESERVED_BYTES):
            raise VerifyError("The first 4096 bytes are not zero.")
        # 2. geometry primary and backup, both valid and identical
        g1 = r.read(lp.PARTITION_RESERVED_BYTES, lp.GEOMETRY_SIZE)
        g2 = r.read(lp.PARTITION_RESERVED_BYTES + lp.GEOMETRY_SIZE, lp.GEOMETRY_SIZE)
        geo = lp.parse_geometry(g1)
        lp.parse_geometry(g2)
        if g1 != g2:
            raise VerifyError("Primary and backup geometry differ.")
        if g1 != expected.geometry.serialize():
            raise VerifyError("Geometry does not match the planned layout.")
        # 3. every metadata copy (primary + backup for each slot) valid and identical
        want = expected.serialize()
        for slot in range(geo.metadata_slot_count):
            for kind, off in (("primary", lp.primary_metadata_offset(geo, slot)),
                              ("backup", lp.backup_metadata_offset(geo, slot))):
                blob = r.read(off, geo.metadata_max_size)
                md = lp.parse_metadata(geo, blob)
                if blob[:len(want)] != want:
                    raise VerifyError(f"Metadata slot {slot} ({kind}) does not match the planned layout.")
                if any(blob[len(want):]):
                    raise VerifyError(f"Metadata slot {slot} ({kind}) has unexpected trailing bytes.")
        md = lp.parse_metadata(geo, r.read(lp.primary_metadata_offset(geo, 0), geo.metadata_max_size))
        rep.notes.append(f"Metadata: {len(md.partitions)} partitions, {len(md.groups)} groups, "
                         f"{geo.metadata_slot_count} slots, header v1.{md.minor_version}"
                         + (", Virtual A/B" if md.header_flags & lp.HEADER_FLAG_VIRTUAL_AB_DEVICE else ""))
        # 4. extents inside the device and non-overlapping
        sup = md.super_device
        spans = []
        for e in md.extents:
            if e.target_type == lp.TARGET_TYPE_LINEAR:
                if e.target_data < sup.first_logical_sector or \
                        e.target_data + e.num_sectors > sup.size // lp.SECTOR_SIZE:
                    raise VerifyError("An extent lies outside the super partition.")
                spans.append((e.target_data, e.target_data + e.num_sectors))
        spans.sort()
        for a, b in zip(spans, spans[1:]):
            if a[1] > b[0]:
                raise VerifyError("Two partitions overlap inside super.")
        # 5. every byte of every partition image
        total = sum(src.size for src in images.values())
        done = 0
        piece = 4 << 20
        for p in md.partitions:
            src = images.get(p.name)
            if src is None:
                continue
            exts = md.partition_extents(p)
            if md.partition_size(p) < src.size:
                raise VerifyError(f"{p.name}: partition is smaller than its image.")
            h_src = hashlib.sha256()
            h_out = hashlib.sha256()
            img_off = 0
            src.open()
            try:
                for e in exts:
                    ext_bytes = e.num_sectors * lp.SECTOR_SIZE
                    dev_off = e.target_data * lp.SECTOR_SIZE
                    inner = 0
                    while inner < ext_bytes and img_off < src.size:
                        if cancelled and cancelled():
                            raise VerifyError("Verification cancelled.")
                        n = min(piece, ext_bytes - inner, src.size - img_off)
                        a = src.read_at(img_off, n)
                        if r.is_dont_care(dev_off + inner, n) and any(a):
                            raise VerifyError(f"{p.name}: data missing in output at image offset {img_off}.")
                        b = r.read(dev_off + inner, n)
                        if a != b:
                            first = next(i for i in range(n) if a[i] != b[i])
                            raise VerifyError(f"{p.name}: content differs at image offset {img_off + first}.")
                        h_src.update(a)
                        h_out.update(b)
                        inner += n
                        img_off += n
                        done += n
                        if progress:
                            progress(done, total)
                    if img_off >= src.size:
                        break
            finally:
                src.close()
            if img_off != src.size:
                raise VerifyError(f"{p.name}: only {img_off} of {src.size} image bytes are inside super.")
            if h_src.digest() != h_out.digest():
                raise VerifyError(f"{p.name}: checksum mismatch.")
            rep.partitions_checked.append(p.name)
    finally:
        r.close()
    # 6. fingerprint of the final file
    h = hashlib.sha256()
    with open(out_path, "rb") as f:
        while True:
            d = f.read(8 << 20)
            if not d:
                break
            h.update(d)
    rep.output_sha256 = h.hexdigest()
    rep.output_size = os.path.getsize(out_path)
    rep.ok = True
    return rep
