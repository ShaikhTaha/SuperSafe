"""
Firmware folder discovery and parsing (OPPO / realme / OnePlus "super_def" layouts).

Nothing in here writes to the firmware folder.
"""
from __future__ import annotations

import glob
import json
import os
import re
import struct
from dataclasses import dataclass, field

from . import dump, lp
from .sparse import ImageSource, SparseError


class FirmwareError(Exception):
    pass


class DumpFolder(FirmwareError):
    """The folder is a phone backup (or holds a ready super.img), not official firmware."""

    def __init__(self, findings: list[tuple[str, str, dict]]):
        super().__init__("This folder is a phone backup, not official firmware.")
        self.findings = findings


def to_int(value, what: str) -> int:
    """Accept ints and numeric strings ("123", "0x7B"). Reject anything else."""
    if isinstance(value, bool):
        raise FirmwareError(f"{what}: expected a number, got {value!r}")
    if isinstance(value, int):
        if value < 0:
            raise FirmwareError(f"{what}: negative value {value}")
        return value
    if isinstance(value, str):
        s = value.strip()
        try:
            v = int(s, 0) if s.lower().startswith("0x") else int(s, 10)
        except ValueError:
            raise FirmwareError(f"{what}: not a number: {value!r}") from None
        if v < 0:
            raise FirmwareError(f"{what}: negative value {v}")
        return v
    raise FirmwareError(f"{what}: expected a number, got {value!r}")


def _opt_int(d: dict, key: str, what: str, default=None):
    if key not in d or d[key] in (None, ""):
        return default
    return to_int(d[key], what)


# ---------------------------------------------------------------- data model
@dataclass
class PartDef:
    name: str
    group_name: str
    size: int                 # bytes declared in the JSON (0 = empty slot)
    path: str                 # as written in the JSON ('' if none)
    attributes: int = lp.ATTR_READONLY
    resolved: str | None = None   # absolute path to the image file, if found


@dataclass
class GroupDef:
    name: str
    maximum_size: int


@dataclass
class Variant:
    json_path: str
    nv_id: str = ""
    nv_text: str = ""
    model: str = ""
    product_name: str = ""
    market_name: str = ""
    version_name: str = ""
    region: str = ""
    super_name: str = "super"
    device_size: int = 0
    block_size: int = lp.DEFAULT_BLOCK_SIZE
    alignment: int = lp.DEFAULT_PARTITION_ALIGNMENT
    alignment_offset: int = 0
    metadata_size: int | None = None
    metadata_slots: int | None = None
    virtual_ab: bool | None = None
    groups: list[GroupDef] = field(default_factory=list)
    partitions: list[PartDef] = field(default_factory=list)
    super_meta_path: str | None = None     # factory metadata blob (resolved), if any
    super_meta_declared: str = ""
    parse_warnings: list[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        bits = [b for b in (self.nv_text or self.region, self.model, self.market_name) if b]
        nv = f"NV {self.nv_id}" if self.nv_id else os.path.basename(self.json_path)
        return f"{nv} - " + " / ".join(bits) if bits else nv


@dataclass
class Firmware:
    root: str
    images_dir: str | None
    meta_dir: str | None
    variants: list[Variant] = field(default_factory=list)
    scatter_files: list[str] = field(default_factory=list)
    scatter_super_size: int | None = None
    scatter_super_file: str | None = None
    scatter_source: str | None = None
    notes: list[str] = field(default_factory=list)
    identity_files: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- discovery
def _find_dir(parent: str, name: str) -> str | None:
    try:
        for entry in os.listdir(parent):
            if entry.lower() == name.lower() and os.path.isdir(os.path.join(parent, entry)):
                return os.path.join(parent, entry)
    except OSError:
        return None
    return None


def locate_root(path: str) -> str:
    """Accept the firmware root, its META or IMAGES folder, or a super_def json."""
    path = os.path.abspath(path)
    if os.path.isfile(path):
        path = os.path.dirname(path)
    base = os.path.basename(path).lower()
    if base in ("meta", "images"):
        return os.path.dirname(path)
    if _find_dir(path, "META") or _find_dir(path, "IMAGES"):
        return path
    return path


def scan(path: str) -> Firmware:
    root = locate_root(path)
    if not os.path.isdir(root):
        raise FirmwareError(f"Folder not found: {root}")
    fw = Firmware(root=root, images_dir=_find_dir(root, "IMAGES"), meta_dir=_find_dir(root, "META"))
    search_dirs = [d for d in (fw.meta_dir, root) if d]
    json_files: list[str] = []
    for d in search_dirs:
        for f in sorted(glob.glob(os.path.join(glob.escape(d), "*.json"))):
            if os.path.basename(f).lower().startswith("super_def") and f not in json_files:
                json_files.append(f)
    dirs = [d for d in (root, fw.images_dir) if d]
    if not json_files:
        findings = dump.inspect_folder(dirs)
        if findings:
            raise DumpFolder(findings)
        raise FirmwareError("No super_def*.json file was found. Select the extracted firmware folder "
                            "(the one that contains META and IMAGES).")
    version_info = _read_version_info(root)
    for jf in json_files:
        fw.variants.append(_parse_variant(fw, jf, version_info))
    _scan_scatter(fw)
    fw.identity_files = dump.identity_files(dirs)
    return fw


def _read_version_info(root: str) -> list[dict]:
    p = os.path.join(root, "version_info.txt")
    if not os.path.isfile(p):
        return []
    try:
        with open(p, "r", encoding="utf-8-sig", errors="replace") as f:
            data = json.load(f)
        if isinstance(data, dict):
            data = [data]
        return [d for d in data if isinstance(d, dict)]
    except (OSError, ValueError):
        return []


def _nv_from_filename(path: str) -> str:
    m = re.search(r"super_def\.([0-9A-Za-z_]+)\.json$", os.path.basename(path), re.I)
    return m.group(1) if m else ""


def _norm_nv(v) -> str:
    s = str(v).strip()
    if s.lower().startswith("nv"):
        s = s[2:]
    return s


def resolve_path(fw: Firmware, rel: str) -> str | None:
    """Resolve a JSON 'path' safely inside the firmware folder."""
    if not rel:
        return None
    rel_norm = rel.replace("\\", "/").lstrip("/")
    candidates = [os.path.join(fw.root, *rel_norm.split("/"))]
    base = rel_norm.split("/")[-1]
    if fw.images_dir:
        candidates.append(os.path.join(fw.images_dir, base))
    root_real = os.path.realpath(fw.root)
    for c in candidates:
        real = os.path.realpath(c)
        # never follow a path that escapes the firmware folder (e.g. "../../x")
        if os.path.commonpath([root_real, real]) != root_real:
            continue
        if os.path.isfile(real):
            return real
    return None


def _parse_variant(fw: Firmware, jf: str, version_info: list[dict]) -> Variant:
    v = Variant(json_path=jf)
    try:
        with open(jf, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise FirmwareError(f"{os.path.basename(jf)} is not valid JSON: {e}") from None
    if not isinstance(data, dict):
        raise FirmwareError(f"{os.path.basename(jf)}: top level is not an object")
    name = os.path.basename(jf)

    v.nv_id = _norm_nv(data.get("nv_id", "")) or _nv_from_filename(jf)
    v.nv_text = str(data.get("nv_text", "") or "").strip()

    # block device / super size
    bds = data.get("block_devices") or []
    bd = bds[0] if isinstance(bds, list) and bds and isinstance(bds[0], dict) else {}
    if isinstance(bds, list) and len(bds) > 1:
        v.parse_warnings.append("multiple_block_devices")
    sd = data.get("super_device") if isinstance(data.get("super_device"), dict) else {}
    size = _opt_int(sd, "total_size", f"{name}: super_device.total_size") or \
        _opt_int(bd, "size", f"{name}: block_devices[0].size") or \
        _opt_int(data, "super_size", f"{name}: super_size")
    if not size:
        raise FirmwareError(f"{name}: the super partition size is missing (block_devices[0].size).")
    v.device_size = size
    v.super_name = str(bd.get("name") or "super")
    v.block_size = _opt_int(bd, "block_size", f"{name}: block_size", lp.DEFAULT_BLOCK_SIZE)
    v.alignment = _opt_int(bd, "alignment", f"{name}: alignment", lp.DEFAULT_PARTITION_ALIGNMENT)
    v.alignment_offset = _opt_int(bd, "alignment_offset", f"{name}: alignment_offset", 0)

    sm = data.get("super_meta") if isinstance(data.get("super_meta"), dict) else {}
    v.metadata_size = _opt_int(sm, "metadata_size", f"{name}: super_meta.metadata_size")
    v.metadata_slots = _opt_int(sm, "metadata_slots", f"{name}: super_meta.metadata_slots")
    v.super_meta_declared = str(sm.get("path") or "")
    sm_size = _opt_int(sm, "size", f"{name}: super_meta.size")
    if v.metadata_size is None and sm_size and sm_size % 512 == 0 and 4096 <= sm_size <= (1 << 20):
        v.metadata_size = sm_size
    vab = data.get("virtual_ab", sm.get("virtual_ab") if sm else None)
    if isinstance(vab, bool):
        v.virtual_ab = vab
    elif isinstance(vab, str) and vab.lower() in ("true", "false"):
        v.virtual_ab = vab.lower() == "true"

    # groups
    for i, g in enumerate(data.get("groups") or []):
        if not isinstance(g, dict) or not g.get("name"):
            raise FirmwareError(f"{name}: group #{i + 1} has no name")
        v.groups.append(GroupDef(str(g["name"]), _opt_int(g, "maximum_size", f"{name}: group {g['name']}", 0)))

    # partitions
    parts = data.get("partitions")
    if not isinstance(parts, list) or not parts:
        raise FirmwareError(f"{name}: the partition list is missing or empty.")
    seen = set()
    for i, p in enumerate(parts):
        if not isinstance(p, dict) or not p.get("name"):
            raise FirmwareError(f"{name}: partition #{i + 1} has no name")
        pname = str(p["name"])
        if pname in seen:
            raise FirmwareError(f"{name}: partition {pname} is listed twice")
        seen.add(pname)
        attrs = lp.ATTR_READONLY
        a = p.get("attributes")
        if isinstance(a, str):
            if a.lower() == "none":
                attrs = lp.ATTR_NONE
            elif a.lower() != "readonly":
                raise FirmwareError(f"{name}: partition {pname} has unknown attributes {a!r}")
        elif isinstance(a, int) and not isinstance(a, bool):
            attrs = a
        pd = PartDef(pname, str(p.get("group_name") or lp.DEFAULT_GROUP),
                     _opt_int(p, "size", f"{name}: partition {pname} size", 0),
                     str(p.get("path") or ""), attrs)
        pd.resolved = resolve_path(fw, pd.path)
        v.partitions.append(pd)

    # factory metadata blob
    v.super_meta_path = resolve_path(fw, v.super_meta_declared)
    if not v.super_meta_path and fw.images_dir and v.nv_id:
        for cand in (f"super_meta.{v.nv_id}.raw", f"super_meta.{v.nv_id}.img"):
            c = os.path.join(fw.images_dir, cand)
            if os.path.isfile(c):
                v.super_meta_path = c
                break
    if not v.super_meta_path and fw.images_dir and len(glob.glob(os.path.join(glob.escape(fw.images_dir), "super_meta*.raw"))) == 1:
        v.super_meta_path = glob.glob(os.path.join(glob.escape(fw.images_dir), "super_meta*.raw"))[0]
        v.parse_warnings.append("super_meta_guessed")

    # version_info.txt enrichment
    for item in version_info:
        nv = _norm_nv(item.get("nv_id") or item.get("download_type") or "")
        if nv and v.nv_id and nv.lstrip("0") == v.nv_id.lstrip("0"):
            v.model = str(item.get("product_model", "") or "")
            v.product_name = str(item.get("product_name", "") or "")
            v.market_name = str(item.get("market_name", "") or "")
            v.version_name = str(item.get("version_name", "") or "")
            if v.model and v.product_name.upper().startswith(v.model.upper()):
                v.region = v.product_name[len(v.model):].strip(" _-").upper()
            break
    _region_from_manifest(fw, v)
    return v


def _region_from_manifest(fw: Firmware, v: Variant) -> None:
    if not v.nv_id:
        return
    for d in (_find_dir(fw.root, "MY_MANIFEST"), fw.root):
        if not d:
            continue
        p = os.path.join(d, f"build.{v.nv_id}.prop")
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if line.startswith("ro.oplus.image.my_region.type="):
                            r = line.split("=", 1)[1].strip()
                            if r.lower().endswith("_all"):
                                r = r[:-4]
                            if r:
                                v.region = r.upper()
                            return
            except OSError:
                return


# ---------------------------------------------------------------- scatter / rawprogram
def _scan_scatter(fw: Firmware) -> None:
    dirs = [d for d in (fw.images_dir, fw.root) if d]
    for d in dirs:
        for pat in ("*scatter*.txt", "*scatter*.xml", "rawprogram*.xml"):
            for f in sorted(glob.glob(os.path.join(glob.escape(d), pat))):
                if f not in fw.scatter_files:
                    fw.scatter_files.append(f)
    for f in fw.scatter_files:
        try:
            with open(f, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        size, fname = _super_from_scatter(text, os.path.basename(f).lower())
        if size:
            fw.scatter_super_size = size
            fw.scatter_super_file = fname
            fw.scatter_source = f
            return


def _super_from_scatter(text: str, fname: str) -> tuple[int | None, str | None]:
    if fname.startswith("rawprogram"):
        for m in re.finditer(r"<program\b[^>]*>", text, re.I):
            tag = m.group(0)
            if re.search(r'\blabel\s*=\s*"super"', tag, re.I):
                sec = re.search(r'\bSECTOR_SIZE_IN_BYTES\s*=\s*"(\d+)"', tag, re.I)
                num = re.search(r'\bnum_partition_sectors\s*=\s*"(\d+)"', tag, re.I)
                fn = re.search(r'\bfilename\s*=\s*"([^"]*)"', tag, re.I)
                if sec and num:
                    return int(sec.group(1)) * int(num.group(1)), (fn.group(1) if fn else None)
        return None, None
    # MTK scatter (txt or xml): split into partition blocks
    blocks = re.split(r"-\s*partition_index:|<partition_index\b", text)
    for b in blocks:
        name = re.search(r"partition_name\s*(?::|>)\s*([A-Za-z0-9_]+)", b)
        if not name or name.group(1).lower() != "super":
            continue
        size = re.search(r"partition_size\s*(?::|>)\s*(0x[0-9A-Fa-f]+|\d+)", b)
        fn = re.search(r"file_name\s*(?::|>)\s*([^\s<]+)", b)
        if size:
            return int(size.group(1), 0), (fn.group(1) if fn else None)
    return None, None


# ---------------------------------------------------------------- filesystem probe
@dataclass
class FsInfo:
    kind: str            # "erofs", "ext4", "f2fs", "empty", "unknown"
    fs_size: int | None  # bytes the filesystem says it needs


def probe_fs(src: ImageSource) -> FsInfo:
    """Read the superblock to detect truncated or wrong images."""
    if src.size < 4096:
        return FsInfo("unknown", None)
    with src:
        head = src.read_at(0, 4096)
    sb = head[1024:2048]
    if struct.unpack_from("<I", sb, 0)[0] == 0xE0F5E1E2:            # EROFS_SUPER_MAGIC_V1
        blkszbits = sb[12]
        blocks = struct.unpack_from("<I", sb, 36)[0]
        size = blocks << blkszbits if 9 <= blkszbits <= 16 else None
        return FsInfo("erofs", size)
    if struct.unpack_from("<H", sb, 0x38)[0] == 0xEF53:              # EXT4_SUPER_MAGIC
        lo = struct.unpack_from("<I", sb, 4)[0]
        log = struct.unpack_from("<I", sb, 24)[0]
        incompat = struct.unpack_from("<I", sb, 0x60)[0]
        hi = struct.unpack_from("<I", sb, 0x150)[0] if incompat & 0x80 else 0
        size = ((hi << 32) | lo) * (1024 << log) if log <= 6 else None
        return FsInfo("ext4", size)
    if struct.unpack_from("<I", sb, 0)[0] == 0xF2F52010:            # F2FS_SUPER_MAGIC
        return FsInfo("f2fs", None)
    if not any(head):
        return FsInfo("empty", None)
    return FsInfo("unknown", None)


def open_image(path: str) -> ImageSource:
    try:
        return ImageSource(path)
    except SparseError:
        raise
    except OSError as e:
        raise FirmwareError(f"Cannot read {os.path.basename(path)}: {e}") from None
