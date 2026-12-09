"""
Write a super image: port of liblp images.cpp ImageBuilder (+ libsparse output).

The output is produced in a temporary file next to the target and is only
renamed into place after it has been completely written and flushed.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable

from . import lp
from .sparse import ImageSource, SparseWriter

PIECE = 4 << 20  # read granularity (multiple of every sane block size)


class WriteError(Exception):
    pass


class Cancelled(Exception):
    pass


@dataclass
class Segment:
    block: int            # output block index
    nblocks: int
    source_id: int        # partition index (one "fd" per partition, as libsparse)
    src: ImageSource
    src_offset: int       # byte offset inside the expanded image


def check_image_builder(md: lp.Metadata, block_size: int) -> None:
    """ImageBuilder constructor checks + CheckExtentOrdering."""
    total = md.total_super_size()
    if block_size % lp.SECTOR_SIZE:
        raise WriteError(f"Block size must be a multiple of the sector size, {lp.SECTOR_SIZE}")
    if total % block_size:
        raise WriteError(f"Device size must be a multiple of the block size, {block_size}")
    if md.geometry.metadata_max_size % block_size:
        raise WriteError(f"Metadata max size must be a multiple of the block size, {block_size}")
    if lp.GEOMETRY_SIZE % block_size or lp.PARTITION_RESERVED_BYTES % block_size:
        raise WriteError(f"Geometry/reserved size is not a multiple of the block size, {block_size}")
    if total // block_size >= 0xFFFFFFFF:
        raise WriteError("Block device is too large to encode with libsparse.")
    if len(md.block_devices) != 1:
        raise WriteError("Super images that span several block devices (retrofit devices) "
                         "are not supported.")
    last = [0] * len(md.block_devices)
    for e in md.extents:
        if e.target_type != lp.TARGET_TYPE_LINEAR:
            raise WriteError("Extents must all be type linear.")
        if e.target_data <= last[e.target_source]:
            raise WriteError("Extents must appear in increasing order.")
        if (e.num_sectors * lp.SECTOR_SIZE) % block_size:
            raise WriteError("Extents must be aligned to the block size.")
        last[e.target_source] = e.target_data


def plan_segments(md: lp.Metadata, images: dict[str, ImageSource], block_size: int) -> list[Segment]:
    """Map every image byte to output blocks (images.cpp AddPartitionImage)."""
    segs: list[Segment] = []
    names = {p.name for p in md.partitions}
    unknown = [n for n in images if n not in names]
    if unknown:
        raise WriteError("Partition image was specified but no partition was found: " + ", ".join(unknown))
    for pidx, p in enumerate(md.partitions):
        src = images.get(p.name)
        if src is None:
            continue
        if p.num_extents == 0:
            raise WriteError(f"Partition size is zero: {p.name}")
        exts = md.partition_extents(p)
        if any(e.target_type != lp.TARGET_TYPE_LINEAR for e in exts):
            raise WriteError(f"Partition should only have linear extents: {p.name}")
        psize = md.partition_size(p)
        if src.size > psize:
            raise WriteError(f"Image for partition '{p.name}' is greater than its size "
                             f"({src.size}, expected {psize})")
        if src.size % block_size:
            # AOSP lpmake fails here with "read failed" (it reads whole blocks only).
            raise WriteError(f"Image for partition '{p.name}' is {src.size} bytes, which is not a "
                             f"multiple of {block_size}. The image file is damaged or incomplete.")
        remaining = src.size // block_size
        off = 0
        for e in exts:
            if not remaining:
                break
            if (e.target_data * lp.SECTOR_SIZE) % block_size:
                raise WriteError(f"sector {e.target_data} is not aligned to block size {block_size}")
            ext_blocks = (e.num_sectors * lp.SECTOR_SIZE) // block_size
            n = min(ext_blocks, remaining)
            segs.append(Segment(e.target_data * lp.SECTOR_SIZE // block_size, n, pidx, src, off))
            off += n * block_size
            remaining -= n
        if remaining:
            raise WriteError("image is larger than extent table")
    segs.sort(key=lambda s: s.block)
    for a, b in zip(segs, segs[1:]):
        if a.block + a.nblocks > b.block:
            raise WriteError("Partition extents overlap; refusing to write.")
    return segs


def metadata_region(md: lp.Metadata) -> bytes:
    """Geometry x2 + metadata (padded) x slots x2, exactly as ImageBuilder::Build."""
    geo_blob = md.geometry.serialize()
    meta_blob = md.serialize()
    if len(meta_blob) > md.geometry.metadata_max_size:
        raise WriteError(f"Logical partition metadata is too large. {len(meta_blob)} > "
                         f"{md.geometry.metadata_max_size}")
    meta_blob = meta_blob.ljust(md.geometry.metadata_max_size, b"\0")
    return geo_blob + geo_blob + meta_blob * (md.geometry.metadata_slot_count * 2)


def write_super(md: lp.Metadata, images: dict[str, ImageSource], out_path: str, sparse: bool,
                progress: Callable[[int, int], None] | None = None,
                cancelled: Callable[[], bool] | None = None) -> None:
    """Build the super image at out_path (atomically)."""
    md.validate_for_write()
    bs = md.geometry.logical_block_size
    check_image_builder(md, bs)
    segs = plan_segments(md, images, bs)
    total_work = sum(s.nblocks for s in segs) * bs
    done = 0

    tmp_path = out_path + ".partial"
    if os.path.exists(tmp_path):
        os.remove(tmp_path)
    opened = []
    ok = False
    try:
        for src in {id(s.src): s.src for s in segs}.values():
            src.open()
            opened.append(src)
        with open(tmp_path, "wb") as fh:
            w = SparseWriter(fh, bs, md.total_super_size(), sparse)
            # 1) reserved zero block, 2) geometry + all metadata copies
            w.add_fill(0, lp.PARTITION_RESERVED_BYTES // bs, b"\0\0\0\0")
            w.add_data(lp.PARTITION_RESERVED_BYTES // bs, metadata_region(md))
            # 3) partition contents, block by block (fill detection per block)
            fill_cmp_len = bs
            for s in segs:
                pos = 0
                total = s.nblocks * bs
                while pos < total:
                    if cancelled and cancelled():
                        raise Cancelled()
                    n = min(PIECE, total - pos)
                    data = s.src.read_at(s.src_offset + pos, n)
                    blk0 = s.block + pos // bs
                    _emit_piece(w, data, blk0, bs, fill_cmp_len, s.source_id, s.src_offset + pos)
                    pos += n
                    done += n
                    if progress:
                        progress(done, total_work)
            w.finish()
            fh.flush()
            os.fsync(fh.fileno())
        ok = True
    finally:
        for src in opened:
            src.close()
        if not ok and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    os.replace(tmp_path, out_path)


def _emit_piece(w: SparseWriter, data: bytes, blk0: int, bs: int, _cmp: int,
                source_id: int, src_off: int) -> None:
    """Classify each block as FILL (all identical uint32) or DATA, grouping runs."""
    nblk = len(data) // bs
    mv = memoryview(data)
    run_start = 0
    run_kind = None   # ("fd",) or ("fill", value)
    for i in range(nblk):
        b = mv[i * bs:(i + 1) * bs]
        first = b[:4]
        kind = ("fd",)
        if b[4:8] == first and b[bs - 4:] == first:
            fb = bytes(first)
            if b == fb * (bs // 4):
                kind = ("fill", fb)
        if kind != run_kind:
            if run_kind is not None:
                _push(w, run_kind, mv, run_start, i, blk0, bs, source_id, src_off)
            run_kind = kind
            run_start = i
    if run_kind is not None:
        _push(w, run_kind, mv, run_start, nblk, blk0, bs, source_id, src_off)


def _push(w, kind, mv, i0, i1, blk0, bs, source_id, src_off):
    if kind[0] == "fill":
        # libsparse adds fill blocks one by one and merges equal neighbours
        w.add_fill(blk0 + i0, i1 - i0, kind[1])
    else:
        w.add_fd(blk0 + i0, bytes(mv[i0 * bs:i1 * bs]), source_id, src_off + i0 * bs)
