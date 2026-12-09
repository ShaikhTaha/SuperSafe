"""Byte-for-byte comparison of SuperSafe against Google's official lpmake.

Runs on Linux (GitHub Actions), where Google publishes prebuilt lpmake in
https://android.googlesource.com/kernel/prebuilts/build-tools (linux-x86/bin).

    python tests/compare_lpmake.py --bin <dir with lpmake [lpdump simg2img]>

For every synthetic firmware case it builds super.img with SuperSafe and with
lpmake (same arguments, raw and --sparse) and requires identical bytes.
If lpdump / simg2img are present, it also checks that Google's own tools
accept SuperSafe's output. Exit code 0 = all identical.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import make_fixture as fx  # noqa: E402
from supersafe import engine, firmware, planner  # noqa: E402

CASES = {
    "ab_vab_factory": dict(),
    "ab_vab_all_sparse": dict(sparse_images=("system", "vendor", "product", "odm", "my_product")),
    "ab_no_vab_2slots": dict(slots=2, vab=False),
    "int_sizes_big_super": dict(as_strings=False, super_size=512 << 20),
    "no_factory_table": dict(factory=False),
    "odd_sizes": dict(sizes={"system": 33, "vendor": 7, "product": 1, "odm": 2, "my_product": 5,
                             "my_stock": 11}),
}


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tool(bindir: str, name: str) -> str | None:
    p = os.path.join(bindir, name)
    return p if os.path.isfile(p) and os.access(p, os.X_OK) else None


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def ours(fw_dir: str, out: str, sparse: bool) -> planner.Plan:
    fw = firmware.scan(fw_dir)
    v = next(x for x in fw.variants if x.nv_id == "00011011")
    plan = planner.make_plan(fw, v, out_path=out, sparse=sparse)
    if plan.blocked:
        raise SystemExit(f"plan blocked: {[f.text for f in plan.findings]}")
    res = engine.run(plan, confirmed=True)
    if not res.ok:
        raise SystemExit(f"SuperSafe build failed: {res.message}")
    return plan


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True, help="folder containing Google's lpmake")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    lpmake = tool(a.bin, "lpmake")
    if not lpmake:
        print(f"lpmake not found in {a.bin}")
        return 2
    lpdump, simg2img = tool(a.bin, "lpdump"), tool(a.bin, "simg2img")
    print(f"lpmake:   {lpmake}\nlpdump:   {lpdump or '(not found, skipped)'}\n"
          f"simg2img: {simg2img or '(not found, skipped)'}\n")

    failures = 0
    work = tempfile.mkdtemp(prefix="ss_cmp_")
    try:
        for name, kw in CASES.items():
            d = os.path.join(work, name)
            fx.make(d, **kw)
            for sparse in (False, True):
                kind = "sparse" if sparse else "raw"
                mine = os.path.join(d, f"ours_{kind}.img")
                plan = ours(d, mine, sparse)
                theirs = os.path.join(d, f"lpmake_{kind}.img")
                cmd = [lpmake, *plan.lpmake_args, *(["--sparse"] if sparse else []), "--output", theirs]
                r = run(cmd)
                if r.returncode != 0:
                    print(f"FAIL {name}/{kind}: lpmake exit {r.returncode}\n{r.stderr}")
                    failures += 1
                    continue
                h1, h2 = sha(mine), sha(theirs)
                same = h1 == h2
                print(f"{'OK  ' if same else 'FAIL'} {name:<22} {kind:<6} "
                      f"ours={h1[:16]} lpmake={h2[:16]} size={os.path.getsize(mine)}/{os.path.getsize(theirs)}")
                if not same:
                    failures += 1
                    print("     command: lpmake " + " ".join(plan.lpmake_args))
                if lpdump and not sparse:
                    r = run([lpdump, mine])
                    if r.returncode != 0:
                        print(f"FAIL {name}: lpdump rejected our image\n{r.stderr}")
                        failures += 1
                if simg2img and sparse:
                    exp = os.path.join(d, "ours_sparse_expanded.img")
                    r = run([simg2img, mine, exp])
                    if r.returncode != 0 or sha(exp) != sha(os.path.join(d, "ours_raw.img")):
                        print(f"FAIL {name}: simg2img of our sparse image != our raw image {r.stderr}")
                        failures += 1
    finally:
        if a.keep:
            print(f"kept: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)

    print(f"\n{'ALL IDENTICAL to Google lpmake' if not failures else f'{failures} FAILURE(S)'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
