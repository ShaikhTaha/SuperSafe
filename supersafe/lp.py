"""
Android logical-partition (liblp) metadata: structures, serializer, parser and builder.

A faithful Python port of AOSP platform/system/core/fs_mgr/liblp
(metadata_format.h, builder.cpp, writer.cpp, reader.cpp, utility.cpp) and the
host behaviour of platform/system/extras/partition_tools/lpmake.cc.

Every structure is little-endian and packed, exactly as in metadata_format.h.
"""
from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass, field

# ---------------------------------------------------------------- constants
GEOMETRY_MAGIC = 0x616C4467
GEOMETRY_SIZE = 4096
HEADER_MAGIC = 0x414C5030
MAJOR_VERSION = 10
MINOR_VERSION_MIN = 0
MINOR_VERSION_MAX = 2
VERSION_FOR_UPDATED_ATTR = 1
VERSION_FOR_EXPANDED_HEADER = 2

ATTR_NONE = 0x0
ATTR_READONLY = 1 << 0
ATTR_SLOT_SUFFIXED = 1 << 1
ATTR_UPDATED = 1 << 2
ATTR_DISABLED = 1 << 3
ATTR_MASK_V0 = ATTR_READONLY | ATTR_SLOT_SUFFIXED
ATTR_MASK_V1 = ATTR_UPDATED | ATTR_DISABLED
ATTR_MASK = ATTR_MASK_V0 | ATTR_MASK_V1

HEADER_FLAG_VIRTUAL_AB_DEVICE = 0x1
HEADER_FLAG_OVERLAYS_ACTIVE = 0x2

GROUP_SLOT_SUFFIXED = 1 << 0
BLOCK_DEVICE_SLOT_SUFFIXED = 1 << 0

TARGET_TYPE_LINEAR = 0
TARGET_TYPE_ZERO = 1

SECTOR_SIZE = 512
PARTITION_RESERVED_BYTES = 4096
DEFAULT_PARTITION_ALIGNMENT = 1024 * 1024
DEFAULT_BLOCK_SIZE = 4096
DEFAULT_GROUP = "default"
NAME_LEN = 36

# struct layouts (little endian, packed)
_GEOMETRY = struct.Struct("<II32sIII")                 # 52
_TABLE_DESC = struct.Struct("<III")                    # 12
_HEADER_V1_0 = struct.Struct("<IHHI32sI32s" + "III" * 4)  # 128
_HEADER_V1_2_TAIL = struct.Struct("<I124s")            # +128 = 256
_PARTITION = struct.Struct("<36sIIII")                 # 52
_EXTENT = struct.Struct("<QIQI")                       # 24
_GROUP = struct.Struct("<36sIQ")                       # 48
_BLOCK_DEVICE = struct.Struct("<QIIQ36sI")             # 64

GEOMETRY_STRUCT_SIZE = _GEOMETRY.size
HEADER_V1_0_SIZE = _HEADER_V1_0.size
HEADER_V1_2_SIZE = _HEADER_V1_0.size + _HEADER_V1_2_TAIL.size
assert (GEOMETRY_STRUCT_SIZE, HEADER_V1_0_SIZE, HEADER_V1_2_SIZE) == (52, 128, 256)
assert (_PARTITION.size, _EXTENT.size, _GROUP.size, _BLOCK_DEVICE.size) == (52, 24, 48, 64)

U32_MAX = 0xFFFFFFFF
U64_MAX = 0xFFFFFFFFFFFFFFFF


class LpError(Exception):
    """Raised for any metadata error. The message mirrors liblp's wording."""


def align_to(base: int, alignment: int) -> int:
    """utility.h AlignTo (overflow checked against uint64)."""
    if not alignment:
        return base
    rem = base % alignment
    if rem == 0:
        return base
    out = base + (alignment - rem)
    if out > U64_MAX:
        raise LpError("integer overflow while aligning")
    return out


def total_metadata_size(metadata_max_size: int, slots: int) -> int:
    """utility.cpp GetTotalMetadataSize."""
    return PARTITION_RESERVED_BYTES + (GEOMETRY_SIZE + metadata_max_size * slots) * 2


def primary_metadata_offset(geo: "Geometry", slot: int) -> int:
    return PARTITION_RESERVED_BYTES + GEOMETRY_SIZE * 2 + geo.metadata_max_size * slot


def backup_metadata_offset(geo: "Geometry", slot: int) -> int:
    start = PARTITION_RESERVED_BYTES + GEOMETRY_SIZE * 2 + geo.metadata_max_size * geo.metadata_slot_count
    return start + geo.metadata_max_size * slot


def _name_bytes(name: str) -> bytes:
    raw = name.encode("ascii")
    if len(raw) > NAME_LEN:
        raise LpError(f"Name is too long (max {NAME_LEN}): {name}")
    return raw.ljust(NAME_LEN, b"\0")


def _name_str(raw: bytes) -> str:
    return raw.split(b"\0", 1)[0].decode("ascii", "replace")


def slot_suffix(name: str) -> str:
    """utility.cpp GetPartitionSlotSuffix."""
    if len(name) <= 2:
        return ""
    s = name[-2:]
    return s if s in ("_a", "_b") else ""


# ---------------------------------------------------------------- structures
@dataclass
class Geometry:
    metadata_max_size: int
    metadata_slot_count: int
    logical_block_size: int

    def serialize(self) -> bytes:
        """writer.cpp SerializeGeometry: checksum over the 52-byte struct, padded to 4096."""
        raw = _GEOMETRY.pack(GEOMETRY_MAGIC, GEOMETRY_STRUCT_SIZE, b"\0" * 32,
                             self.metadata_max_size, self.metadata_slot_count,
                             self.logical_block_size)
        digest = hashlib.sha256(raw).digest()
        raw = _GEOMETRY.pack(GEOMETRY_MAGIC, GEOMETRY_STRUCT_SIZE, digest,
                             self.metadata_max_size, self.metadata_slot_count,
                             self.logical_block_size)
        return raw.ljust(GEOMETRY_SIZE, b"\0")


@dataclass
class Extent:
    num_sectors: int
    target_type: int
    target_data: int      # LINEAR: physical sector on the block device
    target_source: int    # LINEAR: block device index


@dataclass
class PartitionEntry:
    name: str
    attributes: int
    first_extent_index: int
    num_extents: int
    group_index: int


@dataclass
class GroupEntry:
    name: str
    flags: int
    maximum_size: int


@dataclass
class BlockDevice:
    first_logical_sector: int
    alignment: int
    alignment_offset: int
    size: int
    partition_name: str
    flags: int = 0


@dataclass
class Metadata:
    geometry: Geometry
    minor_version: int = MINOR_VERSION_MIN
    header_flags: int = 0
    partitions: list[PartitionEntry] = field(default_factory=list)
    extents: list[Extent] = field(default_factory=list)
    groups: list[GroupEntry] = field(default_factory=list)
    block_devices: list[BlockDevice] = field(default_factory=list)

    # -------------------------------------------------------------- helpers
    @property
    def header_size(self) -> int:
        return HEADER_V1_2_SIZE if self.minor_version >= VERSION_FOR_EXPANDED_HEADER else HEADER_V1_0_SIZE

    @property
    def super_device(self) -> BlockDevice:
        return self.block_devices[0]

    def partition_extents(self, p: PartitionEntry) -> list[Extent]:
        return self.extents[p.first_extent_index:p.first_extent_index + p.num_extents]

    def partition_size(self, p: PartitionEntry) -> int:
        return sum(e.num_sectors for e in self.partition_extents(p)) * SECTOR_SIZE

    def group_name_of(self, p: PartitionEntry) -> str:
        return self.groups[p.group_index].name

    def find_partition(self, name: str) -> PartitionEntry | None:
        for p in self.partitions:
            if p.name == name:
                return p
        return None

    def total_super_size(self) -> int:
        return sum(b.size for b in self.block_devices)

    # -------------------------------------------------------------- serialize
    def serialize(self) -> bytes:
        """writer.cpp SerializeMetadata: header followed by the four tables."""
        parts = b"".join(_PARTITION.pack(_name_bytes(p.name), p.attributes, p.first_extent_index,
                                         p.num_extents, p.group_index) for p in self.partitions)
        exts = b"".join(_EXTENT.pack(e.num_sectors, e.target_type, e.target_data, e.target_source)
                        for e in self.extents)
        grps = b"".join(_GROUP.pack(_name_bytes(g.name), g.flags, g.maximum_size) for g in self.groups)
        devs = b"".join(_BLOCK_DEVICE.pack(b.first_logical_sector, b.alignment, b.alignment_offset,
                                           b.size, _name_bytes(b.partition_name), b.flags)
                        for b in self.block_devices)
        p_off = 0
        e_off = p_off + len(parts)
        g_off = e_off + len(exts)
        b_off = g_off + len(grps)
        tables = parts + exts + grps + devs
        tables_checksum = hashlib.sha256(tables).digest()

        def header(checksum: bytes) -> bytes:
            h = _HEADER_V1_0.pack(
                HEADER_MAGIC, MAJOR_VERSION, self.minor_version, self.header_size, checksum,
                len(tables), tables_checksum,
                p_off, len(self.partitions), _PARTITION.size,
                e_off, len(self.extents), _EXTENT.size,
                g_off, len(self.groups), _GROUP.size,
                b_off, len(self.block_devices), _BLOCK_DEVICE.size)
            if self.header_size == HEADER_V1_2_SIZE:
                h += _HEADER_V1_2_TAIL.pack(self.header_flags, b"\0" * 124)
            return h

        hdr = header(b"\0" * 32)
        hdr = header(hashlib.sha256(hdr).digest())
        return hdr + tables

    def validate_for_write(self) -> None:
        """writer.cpp ValidateAndSerializeMetadata (host part) + images.cpp checks."""
        geo = self.geometry
        blob = self.serialize()
        if len(blob) > geo.metadata_max_size:
            raise LpError(f"Logical partition metadata is too large. {len(blob)} > {geo.metadata_max_size}")
        reserved = PARTITION_RESERVED_BYTES + (GEOMETRY_SIZE + geo.metadata_max_size * geo.metadata_slot_count) * 2
        if not self.block_devices:
            raise LpError("Logical partition metadata does not have a super block device.")
        sup = self.super_device
        if reserved > sup.first_logical_sector * SECTOR_SIZE:
            raise LpError("Not enough space to store all logical partition metadata slots.")
        for b in self.block_devices:
            if (b.first_logical_sector + 1) * SECTOR_SIZE > b.size:
                raise LpError(f"Block device {b.partition_name} has invalid first sector "
                              f"{b.first_logical_sector} for size {b.size}")
        for p in self.partitions:
            if p.first_extent_index + p.num_extents > len(self.extents):
                raise LpError("Partition references invalid extent.")
        last_sector = sup.size // SECTOR_SIZE
        for e in self.extents:
            if e.target_type == TARGET_TYPE_LINEAR:
                if e.target_source >= len(self.block_devices):
                    raise LpError("Extent references unknown block device.")
                dev = self.block_devices[e.target_source]
                dev_last = dev.size // SECTOR_SIZE
                # liblp checks against the super device; we check against the owning device,
                # which is identical for single-device images and stricter otherwise.
                if e.target_data < dev.first_logical_sector or e.target_data + e.num_sectors > dev_last:
                    raise LpError("Extent table entry is out of bounds.")
        _ = last_sector


# ---------------------------------------------------------------- parsing
def parse_geometry(buf: bytes) -> Geometry:
    """reader.cpp ParseGeometry."""
    if len(buf) < GEOMETRY_STRUCT_SIZE:
        raise LpError("Geometry block is truncated.")
    magic, struct_size, checksum, max_size, slots, lbs = _GEOMETRY.unpack_from(buf, 0)
    if magic != GEOMETRY_MAGIC:
        raise LpError("Logical partition metadata has invalid geometry magic signature.")
    if struct_size > GEOMETRY_STRUCT_SIZE:
        raise LpError("Logical partition metadata has unrecognized fields.")
    tmp = bytearray(buf[:struct_size])
    tmp[8:40] = b"\0" * 32
    if hashlib.sha256(bytes(tmp)).digest() != checksum:
        raise LpError("Logical partition metadata has invalid geometry checksum.")
    if struct_size != GEOMETRY_STRUCT_SIZE:
        raise LpError("Logical partition metadata has invalid struct size.")
    if slots == 0:
        raise LpError("Logical partition metadata has invalid slot count.")
    if max_size % SECTOR_SIZE != 0:
        raise LpError("Metadata max size is not sector-aligned.")
    return Geometry(max_size, slots, lbs)


def parse_metadata(geo: Geometry, buf: bytes) -> Metadata:
    """reader.cpp ReadMetadataHeader + ParseMetadata, including every validation."""
    if len(buf) < HEADER_V1_0_SIZE:
        raise LpError("Metadata header is truncated.")
    fields = _HEADER_V1_0.unpack_from(buf, 0)
    (magic, major, minor, header_size, header_checksum, tables_size, tables_checksum,
     p_off, p_num, p_sz, e_off, e_num, e_sz, g_off, g_num, g_sz, b_off, b_num, b_sz) = fields
    if magic != HEADER_MAGIC:
        raise LpError("Logical partition metadata has invalid magic value.")
    if major != MAJOR_VERSION or minor > MINOR_VERSION_MAX:
        raise LpError("Logical partition metadata has incompatible version.")
    expected = HEADER_V1_2_SIZE if minor >= VERSION_FOR_EXPANDED_HEADER else HEADER_V1_0_SIZE
    if header_size != expected:
        raise LpError("Invalid partition metadata header struct size.")
    if len(buf) < header_size:
        raise LpError("Metadata header is truncated.")
    hdr = bytearray(buf[:header_size])
    hdr[12:44] = b"\0" * 32
    if hashlib.sha256(bytes(hdr)).digest() != header_checksum:
        raise LpError("Logical partition metadata has invalid checksum.")
    flags = 0
    if header_size == HEADER_V1_2_SIZE:
        flags = struct.unpack_from("<I", buf, HEADER_V1_0_SIZE)[0]

    def bounds_ok(off: int, num: int, sz: int) -> bool:
        return off <= tables_size and tables_size - off >= num * sz

    if not all(bounds_ok(*t) for t in ((p_off, p_num, p_sz), (e_off, e_num, e_sz),
                                        (g_off, g_num, g_sz), (b_off, b_num, b_sz))):
        raise LpError("Logical partition metadata has invalid table bounds.")
    if p_sz != _PARTITION.size:
        raise LpError("Logical partition metadata has invalid partition table entry size.")
    if e_sz != _EXTENT.size:
        raise LpError("Logical partition metadata has invalid extent table entry size.")
    if g_sz != _GROUP.size:
        raise LpError("Logical partition metadata has invalid group table entry size.")
    if b_sz != _BLOCK_DEVICE.size:
        # liblp does not check this one explicitly, but every real image uses 64.
        raise LpError("Logical partition metadata has invalid block device entry size.")
    if tables_size > geo.metadata_max_size:
        raise LpError("Invalid partition metadata header table size.")
    tables = buf[header_size:header_size + tables_size]
    if len(tables) != tables_size:
        raise LpError("Metadata tables are truncated.")
    if hashlib.sha256(tables).digest() != tables_checksum:
        raise LpError("Logical partition metadata has invalid table checksum.")

    valid_attrs = ATTR_MASK_V0 | (ATTR_MASK_V1 if minor >= VERSION_FOR_UPDATED_ATTR else 0)
    md = Metadata(geometry=geo, minor_version=minor, header_flags=flags)
    for i in range(p_num):
        name, attrs, first, num, gidx = _PARTITION.unpack_from(tables, p_off + i * p_sz)
        if attrs & ~valid_attrs:
            raise LpError("Logical partition has invalid attribute set.")
        if first + num > e_num:
            raise LpError("Logical partition has invalid extent list.")
        if gidx >= g_num:
            raise LpError("Logical partition has invalid group index.")
        md.partitions.append(PartitionEntry(_name_str(name), attrs, first, num, gidx))
    for i in range(e_num):
        ns, tt, td, ts = _EXTENT.unpack_from(tables, e_off + i * e_sz)
        if tt == TARGET_TYPE_LINEAR and ts >= b_num:
            raise LpError("Logical partition extent has invalid block device.")
        md.extents.append(Extent(ns, tt, td, ts))
    for i in range(g_num):
        name, gflags, maxsz = _GROUP.unpack_from(tables, g_off + i * g_sz)
        md.groups.append(GroupEntry(_name_str(name), gflags, maxsz))
    for i in range(b_num):
        fls, al, alo, size, name, bflags = _BLOCK_DEVICE.unpack_from(tables, b_off + i * b_sz)
        md.block_devices.append(BlockDevice(fls, al, alo, size, _name_str(name), bflags))
    if not md.block_devices:
        raise LpError("Metadata does not specify a super device.")
    region = total_metadata_size(geo.metadata_max_size, geo.metadata_slot_count)
    if region > md.super_device.first_logical_sector * SECTOR_SIZE:
        raise LpError("Logical partition metadata overlaps with logical partition contents.")
    return md


def parse_metadata_blob(blob: bytes) -> Metadata:
    """Parse an lpmake 'super_empty'-style blob: geometry (4096 bytes) + metadata.

    OEM 'super_meta.*.raw' files may also be the first part of a real super image
    (4096 reserved bytes, then geometry). Both layouts are accepted.
    """
    for geo_off in (0, PARTITION_RESERVED_BYTES):
        if len(blob) >= geo_off + GEOMETRY_SIZE:
            magic = struct.unpack_from("<I", blob, geo_off)[0]
            if magic == GEOMETRY_MAGIC:
                geo = parse_geometry(blob[geo_off:geo_off + GEOMETRY_SIZE])
                if geo_off == 0:
                    return parse_metadata(geo, blob[GEOMETRY_SIZE:])
                # full-image layout: primary metadata slot 0
                start = primary_metadata_offset(geo, 0)
                return parse_metadata(geo, blob[start:start + geo.metadata_max_size])
    raise LpError("No logical partition geometry found in metadata file.")


# ---------------------------------------------------------------- builder
@dataclass
class _Linear:
    num_sectors: int
    device_index: int
    physical_sector: int

    @property
    def end_sector(self) -> int:
        return self.physical_sector + self.num_sectors


@dataclass
class _Partition:
    name: str
    group_name: str
    attributes: int
    extents: list[_Linear] = field(default_factory=list)

    @property
    def size(self) -> int:
        return sum(e.num_sectors for e in self.extents) * SECTOR_SIZE

    def add_extent(self, ext: _Linear) -> None:
        """builder.cpp Partition::AddExtent (merges physically contiguous extents)."""
        if self.extents:
            prev = self.extents[-1]
            if prev.end_sector == ext.physical_sector and prev.device_index == ext.device_index:
                self.extents[-1] = _Linear(prev.num_sectors + ext.num_sectors, prev.device_index,
                                           prev.physical_sector)
                return
        self.extents.append(ext)

    def shrink_to(self, aligned_size: int) -> None:
        if aligned_size == 0:
            self.extents.clear()
            return
        to_remove = (self.size - aligned_size) // SECTOR_SIZE
        while to_remove:
            last = self.extents[-1]
            if last.num_sectors > to_remove:
                last.num_sectors -= to_remove
                break
            to_remove -= last.num_sectors
            self.extents.pop()


@dataclass
class BlockDeviceInfo:
    partition_name: str
    size: int
    alignment: int = DEFAULT_PARTITION_ALIGNMENT
    alignment_offset: int = 0
    logical_block_size: int = DEFAULT_BLOCK_SIZE


class MetadataBuilder:
    """Port of liblp MetadataBuilder, host (lpmake) behaviour.

    On a host, IsABDevice() is false (no ro.boot.slot_suffix), so the
    'prioritize second half of super for _b partitions' rule never applies.
    """

    def __init__(self, devices: list[BlockDeviceInfo], super_name: str,
                 metadata_max_size: int, slot_count: int):
        if metadata_max_size < HEADER_V1_2_SIZE:
            raise LpError("Invalid metadata maximum size.")
        if slot_count == 0:
            raise LpError("Invalid metadata slot count.")
        if not devices:
            raise LpError("No block devices were specified.")
        metadata_max_size = align_to(metadata_max_size, SECTOR_SIZE)
        if metadata_max_size > U32_MAX:
            raise LpError(f"Max metadata size {metadata_max_size} is too large.")

        self.block_devices: list[BlockDevice] = []
        lbs = 0
        for d in devices:
            if d.logical_block_size == 0:
                raise LpError(f"Block device {d.partition_name} logical block size must not be zero.")
            if d.logical_block_size % SECTOR_SIZE:
                raise LpError(f"Block device {d.partition_name} logical block size must be a multiple of 512.")
            if d.size % d.logical_block_size:
                raise LpError(f"Block device {d.partition_name} size must be a multiple of its block size.")
            if d.alignment_offset % SECTOR_SIZE:
                raise LpError(f"Block device {d.partition_name} alignment offset is not sector-aligned.")
            if d.alignment % SECTOR_SIZE:
                raise LpError(f"Block device {d.partition_name} partition alignment is not sector-aligned.")
            if not lbs:
                lbs = d.logical_block_size
            if lbs != d.logical_block_size:
                raise LpError("All partitions must have the same logical block size.")
            if len(d.partition_name.encode("ascii")) > NAME_LEN:
                raise LpError(f"Partition name {d.partition_name} exceeds maximum length.")
            free_start = align_to(SECTOR_SIZE, d.alignment if d.alignment else lbs)
            out = BlockDevice(free_start // SECTOR_SIZE, d.alignment, d.alignment_offset, d.size,
                              d.partition_name, 0)
            if d.size < out.first_logical_sector * SECTOR_SIZE + lbs:
                raise LpError(f"Block device {d.partition_name} is too small to hold any logical partitions.")
            if d.partition_name == super_name:
                self.block_devices.insert(0, out)
            else:
                self.block_devices.append(out)
        if self.block_devices[0].partition_name != super_name:
            raise LpError("No super partition was specified.")
        sup = self.block_devices[0]
        reserved = total_metadata_size(metadata_max_size, slot_count)
        if sup.size < reserved:
            raise LpError("Attempting to create metadata on a block device that is too small.")
        free_start = align_to(reserved, sup.alignment if sup.alignment else lbs)
        sup.first_logical_sector = free_start // SECTOR_SIZE
        min_size = sup.first_logical_sector * SECTOR_SIZE + lbs
        if sup.size < min_size:
            raise LpError(f"Device must be at least {min_size} bytes, only has {sup.size}")

        self.geometry = Geometry(metadata_max_size, slot_count, lbs)
        self.minor_version = MINOR_VERSION_MIN
        self.header_flags = 0
        self.auto_slot_suffixing = False
        self.groups: list[tuple[str, int]] = []
        self.partitions: list[_Partition] = []
        self.add_group(DEFAULT_GROUP, 0)

    # -------------------------------------------------------------- flags
    def require_expanded_header(self) -> None:
        if self.minor_version < VERSION_FOR_EXPANDED_HEADER:
            self.minor_version = VERSION_FOR_EXPANDED_HEADER

    def set_virtual_ab(self) -> None:
        self.require_expanded_header()
        self.header_flags |= HEADER_FLAG_VIRTUAL_AB_DEVICE

    def set_auto_slot_suffixing(self) -> None:
        self.auto_slot_suffixing = True

    # -------------------------------------------------------------- groups / partitions
    def find_group(self, name: str):
        for g in self.groups:
            if g[0] == name:
                return g
        return None

    def add_group(self, name: str, maximum_size: int) -> None:
        if self.find_group(name):
            raise LpError(f"Group name {name} already exists.")
        self.groups.append((name, maximum_size))

    def find_partition(self, name: str) -> _Partition | None:
        for p in self.partitions:
            if p.name == name:
                return p
        return None

    def add_partition(self, name: str, group_name: str, attributes: int) -> _Partition:
        if not name:
            raise LpError("Partition must have a non-empty name.")
        if self.find_partition(name):
            raise LpError(f"Attempting to create duplication partition with name: {name}")
        if not self.find_group(group_name):
            raise LpError(f"Could not find partition group: {group_name}")
        p = _Partition(name, group_name, attributes)
        self.partitions.append(p)
        return p

    def _group_used(self, group_name: str) -> int:
        return sum(p.size for p in self.partitions if p.group_name == group_name)

    # -------------------------------------------------------------- allocation
    def _align_sector(self, dev: BlockDevice, sector: int) -> int:
        out = align_to(sector * SECTOR_SIZE, dev.alignment)
        out = align_to(out, SECTOR_SIZE)
        return out // SECTOR_SIZE

    def _free_regions(self) -> list[tuple[int, int, int]]:
        """builder.cpp GetFreeRegions -> list of (device_index, start, end)."""
        per_dev: list[list[tuple[int, int]]] = [[] for _ in self.block_devices]
        for p in self.partitions:
            for e in p.extents:
                per_dev[e.device_index].append((e.physical_sector, e.end_sector))
        free: list[tuple[int, int, int]] = []
        for i, dev in enumerate(self.block_devices):
            ivs = per_dev[i]
            first = dev.first_logical_sector
            last = dev.size // SECTOR_SIZE
            ivs.append((first, first))
            ivs.append((last, last))
            ivs.sort()  # Interval::operator< : by start, then end
            for k in range(1, len(ivs)):
                prev_end = ivs[k - 1][1]
                cur_start = ivs[k][0]
                aligned = self._align_sector(dev, prev_end)
                if aligned >= cur_start:
                    continue
                free.append((i, aligned, cur_start))
        return free

    def _extend_final_extent(self, p: _Partition, sectors_needed: int) -> _Linear | None:
        if not p.extents:
            return None
        last = p.extents[-1]
        dev = self.block_devices[last.device_index]
        nxt = self._align_sector(dev, last.end_sector)
        if last.end_sector == nxt:
            return None
        n = min(nxt - last.end_sector, sectors_needed)
        cand = _Linear(n, last.device_index, last.end_sector)
        # IsAnyRegionAllocated / IsAnyRegionCovered: refuse if anything overlaps.
        for q in self.partitions:
            for e in q.extents:
                if e.device_index == cand.device_index and \
                        e.physical_sector < cand.end_sector and cand.physical_sector < e.end_sector:
                    raise LpError(f"Misaligned region {cand.physical_sector}..{cand.end_sector} was "
                                  "allocated or marked allocatable.")
        for (di, s, en) in self._free_regions():
            if di == cand.device_index and cand.physical_sector < en and s < cand.end_sector:
                raise LpError(f"Misaligned region {cand.physical_sector}..{cand.end_sector} was "
                              "allocated or marked allocatable.")
        return cand

    def _grow(self, p: _Partition, aligned_size: int) -> None:
        space_needed = aligned_size - p.size
        sectors_needed = space_needed // SECTOR_SIZE
        spb = self.geometry.logical_block_size // SECTOR_SIZE
        assert sectors_needed % spb == 0
        free = self._free_regions()
        new: list[_Linear] = []
        ext = self._extend_final_extent(p, sectors_needed)
        if ext:
            sectors_needed -= ext.num_sectors
            new.append(ext)
        for (di, start, end) in free:
            if not sectors_needed:
                break
            length = end - start
            if length % spb:
                end = start + (length // spb) * spb
                length = end - start
                if not length:
                    continue
            n = min(sectors_needed, length)
            new.append(_Linear(n, di, start))
            sectors_needed -= n
        if sectors_needed:
            raise LpError(f"Not enough free space to expand partition: {p.name}")
        for e in new:
            p.add_extent(e)

    def resize_partition(self, p: _Partition, requested_size: int) -> None:
        """builder.cpp ResizePartition (no free-region hint, as lpmake uses)."""
        aligned = align_to(requested_size, self.geometry.logical_block_size)
        old = p.size
        if aligned > old:
            gname, gmax = self.find_group(p.group_name)
            if gmax > 0:
                used = self._group_used(gname)
                needed = aligned - old
                if used >= gmax or gmax - used < needed:
                    raise LpError(f"Partition {p.name} is part of group {gname} which does not have "
                                  f"enough space free ({needed} requested, {used} used out of {gmax})")
            self._grow(p, aligned)
        elif aligned < old:
            p.shrink_to(aligned)

    # -------------------------------------------------------------- export
    def export(self) -> Metadata:
        """builder.cpp Export."""
        for (gname, gmax) in self.groups:
            if gmax and self._group_used(gname) > gmax:
                raise LpError(f"Partition group {gname} exceeds maximum size "
                              f"({self._group_used(gname)} bytes used, maximum {gmax})")
        md = Metadata(geometry=Geometry(self.geometry.metadata_max_size,
                                        self.geometry.metadata_slot_count,
                                        self.geometry.logical_block_size),
                      minor_version=self.minor_version, header_flags=self.header_flags)
        for b in self.block_devices:
            md.block_devices.append(BlockDevice(b.first_logical_sector, b.alignment, b.alignment_offset,
                                                b.size, b.partition_name,
                                                b.flags | (BLOCK_DEVICE_SLOT_SUFFIXED if self.auto_slot_suffixing else 0)))
        gidx = {}
        for (gname, gmax) in self.groups:
            if len(gname.encode("ascii")) > NAME_LEN:
                raise LpError(f"Partition group name is too long: {gname}")
            flags = GROUP_SLOT_SUFFIXED if (self.auto_slot_suffixing and gname != DEFAULT_GROUP) else 0
            gidx[gname] = len(md.groups)
            md.groups.append(GroupEntry(gname, flags, gmax))
        for p in self.partitions:
            if len(p.name.encode("ascii")) > NAME_LEN:
                raise LpError(f"Partition name is too long: {p.name}")
            if p.attributes & ~ATTR_MASK:
                raise LpError(f"Partition {p.name} has unsupported attribute.")
            if p.attributes & ATTR_MASK_V1:
                md.minor_version = max(md.minor_version, VERSION_FOR_UPDATED_ATTR)
            attrs = p.attributes | (ATTR_SLOT_SUFFIXED if self.auto_slot_suffixing else 0)
            first = len(md.extents)
            for e in p.extents:
                md.extents.append(Extent(e.num_sectors, TARGET_TYPE_LINEAR, e.physical_sector, e.device_index))
            md.partitions.append(PartitionEntry(p.name, attrs, first, len(p.extents), gidx[p.group_name]))
        return md
