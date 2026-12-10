"""Build + verify + report, used by both the GUI and the command line."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Callable

from . import __version__
from .i18n import human, t
from .planner import Plan, backup_name, BLOCK
from .verify import VerifyError, VerifyReport, verify_super
from .writer import Cancelled, WriteError, write_super


@dataclass
class Result:
    ok: bool
    message: str
    out_path: str = ""
    report_path: str = ""
    backup_path: str = ""
    verify: VerifyReport | None = None
    cancelled: bool = False


def run(plan: Plan, confirmed: bool,
        on_stage: Callable[[str], None] | None = None,
        on_progress: Callable[[int, int], None] | None = None,
        cancelled: Callable[[], bool] | None = None) -> Result:
    if plan.blocked:
        return Result(False, "Blocked by safety checks.")
    if plan.needs_confirm and not confirmed:
        return Result(False, "Warnings were not confirmed.")
    if plan.metadata is None:
        return Result(False, "No layout.")
    out = plan.out_path
    backup = ""
    started = time.time()
    try:
        if on_stage:
            on_stage("build")
        write_super(plan.metadata, plan.images, out + ".new", plan.sparse, on_progress, cancelled)
        if on_stage:
            on_stage("verify")
        rep = verify_super(out + ".new", plan.metadata, plan.images, on_progress, cancelled)
    except Cancelled:
        _rm(out + ".new")
        return Result(False, "cancelled", cancelled=True)
    except (WriteError, VerifyError, OSError, Exception) as e:  # noqa: BLE001 - report everything
        _rm(out + ".new")
        if cancelled and cancelled():
            return Result(False, "cancelled", cancelled=True)
        return Result(False, f"{type(e).__name__}: {e}")
    # only now touch the existing file
    try:
        if os.path.exists(out):
            backup = backup_name(out)
            os.replace(out, backup)
        try:
            os.replace(out + ".new", out)
        except OSError:
            if backup:
                os.replace(backup, out)      # put the old file back
            raise
    except OSError as e:
        _rm(out + ".new")
        if isinstance(e, PermissionError):
            return Result(False, t("output_in_use", file=os.path.basename(out)))
        return Result(False, f"{type(e).__name__}: {e}")
    try:
        report = _write_report(plan, rep, out, backup, time.time() - started)
    except OSError:
        report = ""                           # super.img is verified and in place; the report is extra
    return Result(True, "ok", out_path=out, report_path=report, backup_path=backup, verify=rep)


def _rm(p: str) -> None:
    try:
        if os.path.exists(p):
            os.remove(p)
    except OSError:
        pass


def _write_report(plan: Plan, rep: VerifyReport, out: str, backup: str, secs: float) -> str:
    v = plan.variant
    md = plan.metadata
    lines = [
        f"SuperSafe {__version__} - build report",
        f"Date:            {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Firmware folder: {plan.firmware.root}",
        f"Layout file:     {v.json_path}",
        f"Region / NV:     {v.label}",
        f"Layout source:   {'factory partition table (' + str(v.super_meta_path) + ')' if plan.layout_source == 'factory' else 'rebuilt with Google lpmake rules'}",
        f"Output:          {out}",
        f"Output format:   {'sparse' if rep.sparse else 'raw'}",
        f"Output size:     {human(rep.output_size)} (expanded {human(rep.expanded_size)})",
        f"Output SHA-256:  {rep.output_sha256}",
        f"Backup of old:   {backup or '-'}",
        f"Time:            {secs:.0f} s",
        "",
        "VERIFIED: geometry, every metadata copy, and every byte of every partition image.",
        *rep.notes,
        "",
        f"Geometry: metadata max size {md.geometry.metadata_max_size}, slots {md.geometry.metadata_slot_count}, "
        f"block size {md.geometry.logical_block_size}",
        f"Super device: {md.super_device.partition_name} size {md.super_device.size} "
        f"first sector {md.super_device.first_logical_sector} alignment {md.super_device.alignment}",
        "",
        "Groups:",
        *[f"  {g.name:<32} max {g.maximum_size}" for g in md.groups],
        "",
        "Partitions:",
    ]
    for p in md.partitions:
        exts = md.partition_extents(p)
        where = ", ".join(f"@{e.target_data}+{e.num_sectors}" for e in exts) or "(empty)"
        src = plan.images.get(p.name)
        line = f"  {p.name:<28} {md.partition_size(p):>14}  {md.group_name_of(p):<28} {where}"
        if src:
            line += f"  <- {os.path.basename(src.path)}"
        lines.append(line)
    lines += ["", "Safety checks:"]
    for f in plan.findings:
        lines.append(f"  [{f.level}] {f.text}")
        if f.fix_text:
            lines.append(f"            {t('fix_label')} {f.fix_text}")
    if plan.lpmake_args:
        quoted = " ".join(f'"{a}"' if " " in a else a for a in plan.lpmake_args)
        tail = " --sparse" if plan.sparse else ""
        lines += ["", "Equivalent Google lpmake command (for reference):",
                  f'  lpmake {quoted}{tail} --output "{out}"']
    path = out + ".report.txt"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


__all__ = ["run", "Result", "BLOCK"]
