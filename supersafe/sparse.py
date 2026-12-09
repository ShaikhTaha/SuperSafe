"""
Android sparse image format (AOSP platform/system/core/libsparse).

* SparseReader / open_image: stream the *expanded* contents of an image file,
  whether it is raw or sparse, with strict structural validation.
* SparseWriter: emits chunks the way libsparse's sparse_file_write() does
  (adjacent-block merging, 64 MiB chunk split, DONT_CARE for holes).
"""
from __future__ import annotations

import os
import struct
import zlib
from typing import BinaryIO, Iterator

SPARSE_MAGIC = 0xED26FF3A
CHUNK_RAW = 0xCAC1
CHUNK_FILL = 0xCAC2
CHUNK_DONT_CARE = 0xCAC3
CHUNK_CRC32 = 0xCAC4
_HDR = struct.Struct("<IHHHHIIII")     # 28
_CHUNK = struct.Struct("<HHII")        # 12
SPARSE_HEADER_LEN = _HDR.size
CHUNK_HEADER_LEN = _CHUNK.size
MAX_BACKED_BLOCK_SIZE = 64 << 20       # sparse.cpp MAX_BACKED_BLOCK_SIZE


class SparseError(Exception):
    pass


def is_sparse_file(path: str) -> bool:
    try:
        with open(path, "rb") as f:
            head = f.read(4)
    except OSError:
        return False
    return len(head) == 4 and struct.unpack("<I", head)[0] == SPARSE_MAGIC


class ImageSource:
    """Expanded view of an image file (raw or sparse), read sequentially."""

    def __init__(self, path: str):
        self.path = path
        self.sparse = is_sparse_file(path)
        if self.sparse:
            self._info = _read_sparse_layout(path)
            self.size = self._info["total_blks"] * self._info["blk_sz"]
            self.block_size = self._info["blk_sz"]
        else:
            self.size = os.path.getsize(path)
            self.block_size = None

    # ---------------------------------------------------------- random access
    def open(self) -> "ImageSource":
        self._fh = open(self.path, "rb")
        if self.sparse:
            starts = []
            pos = 0
            for c in self._info["chunks"]:
                starts.append(pos)
                pos += c[1] * self._info["blk_sz"]
            self._starts = starts
        return self

    def close(self) -> None:
        fh = getattr(self, "_fh", None)
        if fh:
            fh.close()
            self._fh = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()

    def read_at(self, offset: int, n: int) -> bytes:
        """Read n expanded bytes at offset (must lie inside the image)."""
        if offset < 0 or offset + n > self.size:
            raise SparseError(f"{os.path.basename(self.path)}: read beyond end of image")
        fh = self._fh
        if not self.sparse:
            fh.seek(offset)
            data = fh.read(n)
            if len(data) != n:
                raise SparseError(f"{os.path.basename(self.path)}: file ended early")
            return data
        import bisect
        bs = self._info["blk_sz"]
        chunks = self._info["chunks"]
        out = bytearray()
        i = bisect.bisect_right(self._starts, offset) - 1
        while n:
            ctype, nblocks, data_off, fill = chunks[i]
            cstart = self._starts[i]
            inner = offset - cstart
            take = min(n, nblocks * bs - inner)
            if ctype == CHUNK_RAW:
                fh.seek(data_off + inner)
                d = fh.read(take)
                if len(d) != take:
                    raise SparseError(f"{os.path.basename(self.path)}: sparse data truncated")
                out += d
            elif ctype == CHUNK_FILL:
                rot = inner % 4
                pat = (fill[rot:] + fill[:rot])
                out += (pat * (take // 4 + 1))[:take]
            else:
                out += bytes(take)
            offset += take
            n -= take
            i += 1
        return bytes(out)

    def iter_chunks(self, piece: int = 1 << 20) -> Iterator[bytes]:
        """Yield the expanded bytes in order (each yield <= piece bytes)."""
        if not self.sparse:
            with open(self.path, "rb") as f:
                remaining = self.size
                while remaining:
                    data = f.read(min(piece, remaining))
                    if not data:
                        raise SparseError(f"{os.path.basename(self.path)}: file ended early")
                    remaining -= len(data)
                    yield data
            return
        info = self._info
        bs = info["blk_sz"]
        with open(self.path, "rb") as f:
            for (ctype, nblocks, data_off, fill) in info["chunks"]:
                length = nblocks * bs
                if ctype == CHUNK_RAW:
                    f.seek(data_off)
                    remaining = length
                    while remaining:
                        data = f.read(min(piece, remaining))
                        if not data:
                            raise SparseError(f"{os.path.basename(self.path)}: sparse data truncated")
                        remaining -= len(data)
                        yield data
                elif ctype == CHUNK_FILL:
                    pat = fill * (piece // 4)
                    remaining = length
                    while remaining:
                        n = min(piece, remaining)
                        yield pat[:n]
                        remaining -= n
                else:  # DONT_CARE expands to zeros
                    zero = bytes(min(piece, length))
                    remaining = length
                    while remaining:
                        n = min(piece, remaining)
                        yield zero[:n]
                        remaining -= n


def _read_sparse_layout(path: str) -> dict:
    """Parse and validate the whole chunk table (no data copied)."""
    fsize = os.path.getsize(path)
    name = os.path.basename(path)
    with open(path, "rb") as f:
        hdr = f.read(SPARSE_HEADER_LEN)
        if len(hdr) < SPARSE_HEADER_LEN:
            raise SparseError(f"{name}: sparse header truncated")
        (magic, major, minor, file_hdr_sz, chunk_hdr_sz, blk_sz, total_blks,
         total_chunks, _cksum) = _HDR.unpack(hdr)
        if magic != SPARSE_MAGIC:
            raise SparseError(f"{name}: not a sparse image")
        if major != 1:
            raise SparseError(f"{name}: unsupported sparse major version {major}")
        if file_hdr_sz < SPARSE_HEADER_LEN or chunk_hdr_sz < CHUNK_HEADER_LEN:
            raise SparseError(f"{name}: invalid sparse header sizes")
        if blk_sz == 0 or blk_sz % 4:
            raise SparseError(f"{name}: invalid sparse block size {blk_sz}")
        pos = file_hdr_sz
        chunks = []
        blocks_seen = 0
        crc = 0
        crc_checked = False
        for i in range(total_chunks):
            f.seek(pos)
            ch = f.read(CHUNK_HEADER_LEN)
            if len(ch) < CHUNK_HEADER_LEN:
                raise SparseError(f"{name}: file is truncated (chunk {i + 1} of {total_chunks} missing)")
            ctype, _r, chunk_sz, total_sz = _CHUNK.unpack(ch)
            data_off = pos + chunk_hdr_sz
            data_len = total_sz - chunk_hdr_sz
            if total_sz < chunk_hdr_sz:
                raise SparseError(f"{name}: corrupt chunk {i + 1}")
            if ctype == CHUNK_RAW:
                if data_len != chunk_sz * blk_sz:
                    raise SparseError(f"{name}: corrupt raw chunk {i + 1}")
                if data_off + data_len > fsize:
                    raise SparseError(f"{name}: file is truncated (download incomplete?)")
                chunks.append((CHUNK_RAW, chunk_sz, data_off, None))
                blocks_seen += chunk_sz
            elif ctype == CHUNK_FILL:
                if data_len != 4:
                    raise SparseError(f"{name}: corrupt fill chunk {i + 1}")
                f.seek(data_off)
                fill = f.read(4)
                if len(fill) != 4:
                    raise SparseError(f"{name}: file is truncated")
                chunks.append((CHUNK_FILL, chunk_sz, data_off, fill))
                blocks_seen += chunk_sz
            elif ctype == CHUNK_DONT_CARE:
                if data_len != 0:
                    raise SparseError(f"{name}: corrupt don't-care chunk {i + 1}")
                chunks.append((CHUNK_DONT_CARE, chunk_sz, data_off, None))
                blocks_seen += chunk_sz
            elif ctype == CHUNK_CRC32:
                if data_len != 4:
                    raise SparseError(f"{name}: corrupt crc chunk {i + 1}")
                crc_checked = True
            else:
                raise SparseError(f"{name}: unknown chunk type 0x{ctype:04X}")
            pos = data_off + data_len
            if blocks_seen > total_blks:
                raise SparseError(f"{name}: chunks describe more blocks than the header")
        if blocks_seen != total_blks:
            raise SparseError(f"{name}: chunks cover {blocks_seen} blocks but header says {total_blks} "
                              "(file truncated or corrupt)")
    _ = (crc, crc_checked, zlib)
    return {"blk_sz": blk_sz, "total_blks": total_blks, "chunks": chunks}


# ---------------------------------------------------------------- writer
class SparseWriter:
    """Streams libsparse-identical output.

    Feed runs in strictly increasing block order with add_fill/add_data.
    Merging rules match backed_block.cpp merge_bb():
      FILL merges with an adjacent FILL of the same value;
      FD   merges with an adjacent FD block from the same source at the next offset;
      DATA never merges.
    Runs are split at 64 MiB (sparse_file_write -> backed_block_split).
    """

    def __init__(self, out: BinaryIO, block_size: int, total_len: int, sparse: bool):
        if total_len % block_size:
            raise SparseError("Device size must be a multiple of the block size")
        self.out = out
        self.bs = block_size
        self.total_blocks = total_len // block_size
        self.sparse = sparse
        self.max_blocks = (MAX_BACKED_BLOCK_SIZE // block_size)
        self.cur_block = 0          # next block index that has been emitted (output pointer)
        self.chunks = 0
        self.pending = None         # [kind, start_block, nblocks, key, payload(bytearray)|fill]
        self.bytes_written = 0
        if sparse:
            self.out.write(_HDR.pack(SPARSE_MAGIC, 1, 0, SPARSE_HEADER_LEN, CHUNK_HEADER_LEN,
                                     block_size, self.total_blocks, 0, 0))

    # kind: "fill" (key=fill bytes), "fd" (key=(source_id, next_offset)), "data"
    def add_fill(self, block: int, nblocks: int, fill4: bytes) -> None:
        p = self.pending
        if p and p[0] == "fill" and p[3] == fill4 and p[1] + p[2] == block:
            p[2] += nblocks
        else:
            self._flush()
            self.pending = ["fill", block, nblocks, fill4, None]
        self._split_full()

    def add_fd(self, block: int, data: bytes, source_id: int, offset: int) -> None:
        nblocks = len(data) // self.bs
        p = self.pending
        if p and p[0] == "fd" and p[3] == (source_id, offset) and p[1] + p[2] == block:
            p[2] += nblocks
            p[4] += data
            p[3] = (source_id, offset + len(data))
        else:
            self._flush()
            self.pending = ["fd", block, nblocks, (source_id, offset + len(data)), bytearray(data)]
        self._split_full()

    def add_data(self, block: int, data: bytes) -> None:
        self._flush()
        self.pending = ["data", block, len(data) // self.bs, None, bytearray(data)]
        self._split_full()
        self._flush()

    def _split_full(self) -> None:
        p = self.pending
        while p and p[2] > self.max_blocks:
            # emit the first 64 MiB piece, keep the remainder pending (backed_block_split)
            head_n = self.max_blocks
            if p[0] == "fill":
                self._emit("fill", p[1], head_n, p[3], None)
            else:
                cut = head_n * self.bs
                self._emit(p[0], p[1], head_n, None, bytes(p[4][:cut]))
                del p[4][:cut]
            p[1] += head_n
            p[2] -= head_n
        if p and p[0] == "fill" and p[2] == self.max_blocks:
            pass  # kept pending: it may still be extended? No - libsparse splits only >max.

    def _flush(self) -> None:
        p = self.pending
        if not p:
            return
        self.pending = None
        self._emit(p[0], p[1], p[2], p[3] if p[0] == "fill" else None,
                   bytes(p[4]) if p[0] != "fill" else None)

    def _emit(self, kind: str, block: int, nblocks: int, fill4, data) -> None:
        if block < self.cur_block:
            raise SparseError("internal error: blocks out of order")
        if block > self.cur_block:
            self._skip(block - self.cur_block)
        if self.sparse:
            if kind == "fill":
                self.out.write(_CHUNK.pack(CHUNK_FILL, 0, nblocks, CHUNK_HEADER_LEN + 4))
                self.out.write(fill4)
            else:
                self.out.write(_CHUNK.pack(CHUNK_RAW, 0, nblocks, CHUNK_HEADER_LEN + len(data)))
                self.out.write(data)
            self.chunks += 1
        else:
            if kind == "fill":
                buf = fill4 * (min(nblocks * self.bs, 1 << 20) // 4)
                remaining = nblocks * self.bs
                while remaining:
                    n = min(len(buf), remaining)
                    self.out.write(buf[:n])
                    remaining -= n
            else:
                self.out.write(data)
        self.cur_block = block + nblocks

    def _skip(self, nblocks: int) -> None:
        if self.sparse:
            self.out.write(_CHUNK.pack(CHUNK_DONT_CARE, 0, nblocks, CHUNK_HEADER_LEN))
            self.chunks += 1
        else:
            self.out.seek(nblocks * self.bs, os.SEEK_CUR)
        self.cur_block += nblocks

    def finish(self) -> None:
        self._flush()
        if self.cur_block < self.total_blocks:
            if self.sparse:
                self._skip(self.total_blocks - self.cur_block)
            else:
                self.cur_block = self.total_blocks
        if self.sparse:
            end = self.out.tell()
            self.out.seek(0)
            self.out.write(_HDR.pack(SPARSE_MAGIC, 1, 0, SPARSE_HEADER_LEN, CHUNK_HEADER_LEN,
                                     self.bs, self.total_blocks, self.chunks, 0))
            self.out.seek(end)
        else:
            self.out.truncate(self.total_blocks * self.bs)
