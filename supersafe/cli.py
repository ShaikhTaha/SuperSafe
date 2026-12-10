"""Command line: supersafe <firmware folder> [--nv ID] [--out FILE] [--raw] [--yes]"""
from __future__ import annotations

import argparse
import sys

from . import __version__, engine, firmware, planner
from .i18n import LANG, fix, human, t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="supersafe", description="Safe, verified super.img builder. Developed by Taha Shaikh.")
    ap.add_argument("folder", help="extracted firmware folder (contains META and IMAGES)")
    ap.add_argument("--nv", help="NV ID / region variant to build (required if there are several)")
    ap.add_argument("--out", help="output file (default: IMAGES/super.img)")
    ap.add_argument("--raw", action="store_true", help="write a raw image instead of sparse")
    ap.add_argument("--yes", action="store_true", help="confirm warnings (never overrides red blockers)")
    ap.add_argument("--check", action="store_true", help="only run the safety checks")
    ap.add_argument("--hinglish", action="store_true")
    ap.add_argument("--version", action="version", version=f"SuperSafe {__version__} - developed by Taha Shaikh")
    a = ap.parse_args(argv)
    if a.hinglish:
        LANG["code"] = "hi"
    try:
        fw = firmware.scan(a.folder)
    except firmware.DumpFolder as e:
        for level, code, params in e.findings:
            print(f"[{level:7}] {t(code, **params)}")
            hint = fix(code, **params) if level != "INFO" else None
            if hint:
                print(f"          {t('fix_label')} {hint}")
        print("\nNOT OFFICIAL FIRMWARE - nothing was built.")
        return 2
    except firmware.FirmwareError as e:
        print("ERROR:", e)
        return 2
    if a.nv:
        vs = [v for v in fw.variants if v.nv_id == a.nv or v.nv_id.lstrip("0") == a.nv.lstrip("0")]
    else:
        vs = fw.variants if len(fw.variants) == 1 else []
    if len(vs) != 1:
        print("Choose a region with --nv:")
        for v in fw.variants:
            print(f"  {v.nv_id:<12} {v.label}")
        return 2
    plan = planner.make_plan(fw, vs[0], out_path=a.out, sparse=not a.raw)
    for f in plan.findings:
        print(f"[{f.level:7}] {f.text}")
        if f.fix_text:
            print(f"          {t('fix_label')} {f.fix_text}")
    if plan.blocked:
        print("\nBLOCKED - fix the problems above.")
        return 1
    if a.check:
        return 0
    if plan.needs_confirm and not a.yes:
        print("\nWarnings must be confirmed: re-run with --yes after reading them.")
        return 1
    last = [-1]

    def prog(d, t):
        pct = int(100 * d / t) if t else 100
        if pct != last[0]:
            last[0] = pct
            print(f"\r  {pct:3d}%  {human(d)} / {human(t)}   ", end="", flush=True)

    r = engine.run(plan, a.yes, on_stage=lambda s: print(f"\n{s}..."), on_progress=prog)
    print()
    if r.ok:
        print(f"SAFE TO FLASH: {r.out_path}\nSHA-256: {r.verify.output_sha256}\nReport: {r.report_path}")
        return 0
    print("DO NOT FLASH:", r.message)
    return 1


if __name__ == "__main__":
    sys.exit(main())
