"""
Turn a firmware variant into an exact super layout plus safety findings.

Severity:
  BLOCK   - building is refused
  CONFIRM - building is allowed only after the user explicitly confirms
  INFO    - shown for information
"""
from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass, field

from . import lp
from .firmware import Firmware, Variant, probe_fs, FirmwareError
from .i18n import fix, human, t
from .sparse import ImageSource, SparseError

BLOCK, CONFIRM, INFO = "BLOCK", "CONFIRM", "INFO"


@dataclass
class Finding:
    level: str
    code: str
    params: dict = field(default_factory=dict)

    @property
    def text(self) -> str:
        return t(self.code, **self.params)

    @property
    def fix_text(self) -> str | None:
        return fix(self.code, **self.params) if self.level != INFO else None


@dataclass
class Plan:
    firmware: Firmware
    variant: Variant
    out_path: str
    sparse: bool
    metadata: lp.Metadata | None = None
    images: dict[str, ImageSource] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    layout_source: str = ""          # "factory" or "rebuilt"
    lpmake_args: list[str] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return any(f.level == BLOCK for f in self.findings)

    @property
    def needs_confirm(self) -> bool:
        return any(f.level == CONFIRM for f in self.findings)

    def add(self, level: str, code: str, **params) -> None:
        self.findings.append(Finding(level, code, params))


def _base(name: str) -> str:
    return name[:-2] if lp.slot_suffix(name) else name


def default_output(fw: Firmware) -> str:
    folder = fw.images_dir or fw.root
    name = os.path.basename(fw.scatter_super_file) if fw.scatter_super_file else "super.img"
    if not name.lower().endswith(".img"):
        name = "super.img"
    return os.path.join(folder, name)


def backup_name(path: str) -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return f"{path}.backup-{stamp}"


def build_from_json(v: Variant, metadata_size: int, slots: int, vab: bool,
                    sizes: dict[str, int]) -> tuple[lp.Metadata, list[str]]:
    """Exactly what `lpmake --device ...` does with these arguments."""
    dev = lp.BlockDeviceInfo(v.super_name, v.device_size, v.alignment, v.alignment_offset, v.block_size)
    b = lp.MetadataBuilder([dev], v.super_name, metadata_size, slots)
    args = ["--metadata-size", str(metadata_size), "--metadata-slots", str(slots),
            "--device", f"{v.super_name}:{v.device_size}:{v.alignment}:{v.alignment_offset}",
            "--super-name", v.super_name, "--block-size", str(v.block_size)]
    if vab:
        b.set_virtual_ab()
        args.append("--virtual-ab")
    for g in v.groups:
        if g.name == lp.DEFAULT_GROUP:
            continue
        b.add_group(g.name, g.maximum_size)
        args += ["--group", f"{g.name}:{g.maximum_size}"]
    for p in v.partitions:
        part = b.add_partition(p.name, p.group_name, p.attributes)
        size = sizes.get(p.name, p.size)
        b.resize_partition(part, size)
        attr = "readonly" if p.attributes & lp.ATTR_READONLY else "none"
        args += ["--partition", f"{p.name}:{attr}:{size}:{p.group_name}"]
        if p.resolved:
            args += ["--image", f"{p.name}={p.resolved}"]
    return b.export(), args


def _compare(factory: lp.Metadata, rebuilt: lp.Metadata) -> str | None:
    """Return a description of the first semantic difference, or None."""
    if factory.total_super_size() != rebuilt.total_super_size():
        return f"super size {factory.total_super_size()} vs {rebuilt.total_super_size()}"
    fg = {g.name: g.maximum_size for g in factory.groups}
    rg = {g.name: g.maximum_size for g in rebuilt.groups}
    for name, size in rg.items():
        if name not in fg:
            return f"group {name} is not in the factory table"
        if fg[name] != size:
            return f"group {name} maximum size {fg[name]} vs {size}"
    fp = {p.name: (factory.partition_size(p), factory.group_name_of(p)) for p in factory.partitions}
    rp = {p.name: (rebuilt.partition_size(p), rebuilt.group_name_of(p)) for p in rebuilt.partitions}
    for name in fp.keys() | rp.keys():
        if name not in fp:
            return f"partition {name} is not in the factory table"
        if name not in rp:
            return f"partition {name} is only in the factory table"
        if fp[name] != rp[name]:
            return (f"partition {name}: factory {human(fp[name][0])} in {fp[name][1]}, "
                    f"JSON {human(rp[name][0])} in {rp[name][1]}")
    return None


def make_plan(fw: Firmware, v: Variant, out_path: str | None = None, sparse: bool = True) -> Plan:
    plan = Plan(firmware=fw, variant=v, out_path=out_path or default_output(fw), sparse=sparse)
    plan.add(INFO, "region_info", label=v.label)
    if fw.identity_files:
        plan.add(CONFIRM, "identity_in_firmware", files=", ".join(fw.identity_files))
    for w in v.parse_warnings:
        lvl = BLOCK if w == "multiple_block_devices" else CONFIRM
        plan.add(lvl, f"variant_warning_{w}", file=os.path.basename(v.super_meta_path or ""))

    # ---- open every image and check it
    sizes: dict[str, int] = {}
    images: dict[str, ImageSource] = {}
    used_by: dict[str, list[str]] = {}
    for p in v.partitions:
        if not p.path:
            continue
        if not p.resolved:
            if p.size > 0:
                plan.add(BLOCK, "image_missing", part=p.name, path=p.path)
            continue
        try:
            src = ImageSource(p.resolved)
        except (SparseError, OSError) as e:
            plan.add(BLOCK, "image_damaged", part=p.name, err=str(e))
            continue
        images[p.name] = src
        used_by.setdefault(os.path.normcase(p.resolved), []).append(p.name)
        if p.size == 0:
            sizes[p.name] = src.size
            plan.add(CONFIRM, "image_size0_from_file", part=p.name, size=human(src.size))
        stem = os.path.basename(p.resolved).lower()
        if not stem.startswith(_base(p.name).lower()):
            plan.add(CONFIRM, "name_mismatch", part=p.name, file=os.path.basename(p.resolved))
        try:
            fs = probe_fs(src)
        except (SparseError, OSError) as e:
            plan.add(BLOCK, "image_damaged", part=p.name, err=str(e))
            continue
        if fs.fs_size is not None and fs.fs_size > src.size:
            plan.add(BLOCK, "fs_truncated", part=p.name, fs=fs.kind, need=human(fs.fs_size), have=human(src.size))
        elif fs.kind == "unknown":
            plan.add(CONFIRM, "fs_unknown", part=p.name)
        elif fs.kind == "empty":
            plan.add(CONFIRM, "fs_empty", part=p.name)
    for f, parts in used_by.items():
        if len(parts) > 1:
            plan.add(CONFIRM, "image_shared", file=os.path.basename(f), parts=", ".join(parts))

    # ---- layout: factory table first, otherwise rebuild with lpmake rules
    factory = None
    if v.super_meta_path:
        try:
            with open(v.super_meta_path, "rb") as fh:
                blob = fh.read(64 << 20)
            factory = lp.parse_metadata_blob(blob)
            factory.validate_for_write()
        except (lp.LpError, OSError) as e:
            plan.add(BLOCK, "factory_bad", err=str(e))
            factory = None
            v_bad = True
        else:
            v_bad = False
    else:
        v_bad = False

    if factory is not None:
        geo = factory.geometry
        vab = bool(factory.header_flags & lp.HEADER_FLAG_VIRTUAL_AB_DEVICE)
        try:
            rebuilt, args = build_from_json(v, geo.metadata_max_size, geo.metadata_slot_count, vab, sizes)
        except lp.LpError as e:
            plan.add(BLOCK, "factory_mismatch", err=str(e))
        else:
            plan.lpmake_args = args
            if rebuilt.serialize() == factory.serialize() and rebuilt.geometry == factory.geometry:
                plan.add(INFO, "factory_ok_exact")
            else:
                diff = _compare(factory, rebuilt)
                if diff:
                    plan.add(BLOCK, "factory_mismatch", err=diff)
                else:
                    plan.add(INFO, "factory_ok_semantic")
        plan.metadata = factory
        plan.layout_source = "factory"
    elif not v_bad:
        ab = any(lp.slot_suffix(g.name) for g in v.groups)
        slots = v.metadata_slots or (3 if ab else 2)
        vab = v.virtual_ab if v.virtual_ab is not None else ab
        msize = v.metadata_size or 65536
        try:
            plan.metadata, plan.lpmake_args = build_from_json(v, msize, slots, vab, sizes)
            plan.layout_source = "rebuilt"
            plan.add(CONFIRM, "factory_missing", slots=slots, vab="ON" if vab else "OFF")
        except lp.LpError as e:
            plan.add(BLOCK, "layout_error", err=str(e))

    # ---- per-partition checks against the final layout
    md = plan.metadata
    if md is not None:
        bs = md.geometry.logical_block_size
        for p in md.partitions:
            psize = md.partition_size(p)
            src = images.get(p.name)
            jp = next((x for x in v.partitions if x.name == p.name), None)
            if src is None:
                if psize > 0 and not any(f.params.get("part") == p.name for f in plan.findings
                                         if f.code in ("image_missing", "image_damaged")):
                    plan.add(BLOCK, "image_no_path", part=p.name, size=human(psize))
                continue
            if psize == 0:
                plan.add(BLOCK, "image_for_empty", part=p.name)
            elif src.size % bs:
                plan.add(BLOCK, "image_unaligned", part=p.name, size=src.size, bs=bs)
            elif src.size > psize:
                plan.add(BLOCK, "image_too_big", part=p.name, size=human(src.size), psize=human(psize))
            elif psize - src.size >= bs and jp is not None:
                plan.add(INFO, "image_smaller", part=p.name, size=human(src.size), psize=human(psize))
        plan.images = {n: s for n, s in images.items() if md.find_partition(n)}

        # ---- scatter cross-check
        need = md.total_super_size()
        if fw.scatter_super_size:
            if need > fw.scatter_super_size:
                plan.add(BLOCK, "scatter_too_small", phys=human(fw.scatter_super_size), need=human(need))
            elif need != fw.scatter_super_size:
                plan.add(CONFIRM, "scatter_differs", phys=human(fw.scatter_super_size), need=human(need))
            else:
                plan.add(INFO, "scatter_ok", phys=human(need))
        else:
            plan.add(INFO, "scatter_none")

        # ---- disk space
        est = (sum(s.size for s in plan.images.values()) + (8 << 20)) if sparse else need
        try:
            free = shutil.disk_usage(os.path.dirname(plan.out_path) or ".").free
            if free < est + (256 << 20):
                plan.add(BLOCK, "no_space", need=human(est), free=human(free))
        except OSError:
            pass
        if os.path.exists(plan.out_path):
            plan.add(INFO, "output_exists", file=os.path.basename(plan.out_path),
                     backup=os.path.basename(backup_name(plan.out_path)))
        plan.add(INFO, "summary", n=len(plan.images), size=human(sum(s.size for s in plan.images.values())),
                 super=human(need))
    return plan


def finding_counts(plan: Plan) -> dict[str, int]:
    out = {BLOCK: 0, CONFIRM: 0, INFO: 0}
    for f in plan.findings:
        out[f.level] += 1
    return out


__all__ = ["Plan", "Finding", "make_plan", "BLOCK", "CONFIRM", "INFO", "FirmwareError", "default_output",
           "backup_name", "build_from_json"]
