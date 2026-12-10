"""End-to-end and unit tests. Run:  python -m pytest -q tests   (or python tests/test_all.py)"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import make_fixture as fx  # noqa: E402
from supersafe import engine, firmware, lp, planner  # noqa: E402
from supersafe.sparse import ImageSource  # noqa: E402
from supersafe.verify import verify_super  # noqa: E402


def expand(path: str) -> bytes:
    with ImageSource(path) as s:
        return s.read_at(0, s.size)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ss_test_")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def plan(self, **kw):
        fw = firmware.scan(self.dir)
        v = next(x for x in fw.variants if x.nv_id == kw.pop("nv", "00011011"))
        return planner.make_plan(fw, v, **kw)

    def levels(self, plan):
        return {(f.level, f.code) for f in plan.findings}


class TestLpFormat(Base):
    def test_struct_sizes_and_first_sector(self):
        b = lp.MetadataBuilder([lp.BlockDeviceInfo("super", 4 << 30)], "super", 65536, 3)
        md = b.export()
        # 4096 + (4096 + 65536*3)*2 = 405504 -> aligned to 1 MiB -> sector 2048
        self.assertEqual(md.super_device.first_logical_sector, 2048)
        blob = md.serialize()
        self.assertEqual(len(blob), 128 + 48 + 64)    # header v1.0 + default group + 1 device
        md2 = lp.parse_metadata(md.geometry, blob)
        self.assertEqual(md2.serialize(), blob)

    def test_allocation_matches_lpmake_rules(self):
        b = lp.MetadataBuilder([lp.BlockDeviceInfo("super", 64 << 20)], "super", 65536, 2)
        b.add_group("main", 60 << 20)
        a = b.add_partition("system", "main", lp.ATTR_READONLY)
        b.resize_partition(a, 5000)               # -> 8192 (block aligned)
        c = b.add_partition("vendor", "main", lp.ATTR_READONLY)
        b.resize_partition(c, 4096)
        md = b.export()
        e0, e1 = md.extents
        self.assertEqual((e0.target_data, e0.num_sectors), (2048, 16))
        # next partition starts at the next 1 MiB boundary after system's end
        self.assertEqual((e1.target_data, e1.num_sectors), (4096, 8))

    def test_group_limit_enforced(self):
        b = lp.MetadataBuilder([lp.BlockDeviceInfo("super", 64 << 20)], "super", 65536, 2)
        b.add_group("main", 1 << 20)
        p = b.add_partition("system", "main", 1)
        with self.assertRaises(lp.LpError):
            b.resize_partition(p, 2 << 20)

    def test_device_full(self):
        b = lp.MetadataBuilder([lp.BlockDeviceInfo("super", 8 << 20)], "super", 65536, 2)
        p = b.add_partition("system", "default", 1)
        with self.assertRaises(lp.LpError):
            b.resize_partition(p, 8 << 20)

    def test_checksum_tamper_detected(self):
        b = lp.MetadataBuilder([lp.BlockDeviceInfo("super", 64 << 20)], "super", 65536, 2)
        md = b.export()
        blob = bytearray(md.serialize())
        blob[-1] ^= 1
        with self.assertRaises(lp.LpError):
            lp.parse_metadata(md.geometry, bytes(blob))
        g = bytearray(md.geometry.serialize())
        g[44] ^= 1
        with self.assertRaises(lp.LpError):
            lp.parse_geometry(bytes(g))

    def test_virtual_ab_header(self):
        b = lp.MetadataBuilder([lp.BlockDeviceInfo("super", 64 << 20)], "super", 65536, 3)
        b.set_virtual_ab()
        md = b.export()
        blob = md.serialize()
        self.assertEqual(struct.unpack_from("<HHI", blob, 4), (10, 2, 256))
        self.assertEqual(lp.parse_metadata(md.geometry, blob).header_flags, 1)


class TestEndToEnd(Base):
    def build(self, sparse=True, **fixture):
        fx.make(self.dir, **fixture)
        p = self.plan(sparse=sparse)
        return p

    def test_factory_exact_and_build_sparse(self):
        p = self.build()
        lv = self.levels(p)
        self.assertIn(("INFO", "factory_ok_exact"), lv, p.findings)
        self.assertFalse(p.blocked, [f.text for f in p.findings])
        self.assertFalse(p.needs_confirm, [f.text for f in p.findings if f.level == "CONFIRM"])
        r = engine.run(p, confirmed=False)
        self.assertTrue(r.ok, r.message)
        self.assertTrue(os.path.isfile(r.report_path))
        data = expand(r.out_path)
        self.assertEqual(len(data), 256 << 20)
        # every partition content sits where the metadata says
        md = lp.parse_metadata_blob(data[4096:8192] + data[12288:12288 + 65536])
        for part in md.partitions:
            if not part.num_extents:
                continue
            base = part.name[:-2]
            img = expand(os.path.join(self.dir, "IMAGES", base + ".img"))
            e = md.partition_extents(part)[0]
            off = e.target_data * 512
            self.assertEqual(data[off:off + len(img)], img, part.name)

    def test_raw_equals_expanded_sparse(self):
        fx.make(self.dir)
        p1 = self.plan(sparse=True, out_path=os.path.join(self.dir, "s.img"))
        p2 = self.plan(sparse=False, out_path=os.path.join(self.dir, "r.img"))
        self.assertTrue(engine.run(p1, False).ok)
        self.assertTrue(engine.run(p2, False).ok)
        with open(os.path.join(self.dir, "r.img"), "rb") as f:
            raw = f.read()
        self.assertEqual(hashlib.sha256(raw).digest(), hashlib.sha256(expand(os.path.join(self.dir, "s.img"))).digest())

    def test_sparse_chunk_rules(self):
        """Merged runs, 64 MiB split, DONT_CARE gaps, header counts consistent."""
        fx.make(self.dir, sizes={"system": 90, "vendor": 4}, sparse_images=())
        p = self.plan()
        r = engine.run(p, False)
        self.assertTrue(r.ok, r.message)
        with open(r.out_path, "rb") as f:
            hdr = f.read(28)
            magic, maj, mi, fh, ch, bs, tb, tc, ck = struct.unpack("<IHHHHIIII", hdr)
            self.assertEqual((magic, maj, mi, fh, ch, bs, ck), (0xED26FF3A, 1, 0, 28, 12, 4096, 0))
            n = 0
            blocks = 0
            prev = None
            while True:
                c = f.read(12)
                if not c:
                    break
                t, _, csz, tsz = struct.unpack("<HHII", c)
                if t != 0xCAC3:  # libsparse splits data/fill at 64 MiB, never DONT_CARE
                    self.assertLessEqual(csz, (64 << 20) // 4096)
                if t == 0xCAC1:
                    f.seek(tsz - 12, 1)
                elif t == 0xCAC2:
                    fill = f.read(4)
                    if prev and prev[0] == 0xCAC2 and prev[2] == fill and prev[1] < 16384:
                        self.fail("adjacent fill chunks with the same value were not merged")
                    prev = (t, csz, fill)
                    n += 1
                    blocks += csz
                    continue
                prev = (t, csz, None)
                n += 1
                blocks += csz
            self.assertEqual(n, tc)
            self.assertEqual(blocks, tb)

    def test_numbers_as_ints(self):
        fx.make(self.dir, as_strings=False)
        p = self.plan()
        self.assertFalse(p.blocked, [f.text for f in p.findings])

    def test_no_factory_requires_confirm(self):
        fx.make(self.dir, factory=False)
        p = self.plan()
        self.assertIn(("CONFIRM", "factory_missing"), self.levels(p))
        self.assertFalse(engine.run(p, confirmed=False).ok)
        r = engine.run(p, confirmed=True)
        self.assertTrue(r.ok, r.message)

    def test_missing_image_blocks(self):
        fx.make(self.dir)
        os.remove(os.path.join(self.dir, "IMAGES", "product.img"))
        p = self.plan()
        self.assertIn(("BLOCK", "image_missing"), self.levels(p))
        self.assertFalse(engine.run(p, True).ok)

    def test_truncated_raw_image_blocks(self):
        fx.make(self.dir)
        path = os.path.join(self.dir, "IMAGES", "system.img")
        with open(path, "r+b") as f:
            f.truncate(os.path.getsize(path) - 8192)
        p = self.plan()
        self.assertIn(("BLOCK", "fs_truncated"), self.levels(p))

    def test_truncated_sparse_image_blocks(self):
        fx.make(self.dir)
        path = os.path.join(self.dir, "IMAGES", "vendor.img")
        with open(path, "r+b") as f:
            f.truncate(os.path.getsize(path) - 5000)
        p = self.plan()
        self.assertIn(("BLOCK", "image_damaged"), self.levels(p))

    def test_unaligned_image_blocks(self):
        fx.make(self.dir)
        path = os.path.join(self.dir, "IMAGES", "odm.img")
        with open(path, "ab") as f:
            f.write(b"x" * 100)
        p = self.plan()
        self.assertTrue(p.blocked)

    def test_image_bigger_than_partition_blocks(self):
        fx.make(self.dir)
        with open(os.path.join(self.dir, "IMAGES", "odm.img"), "ab") as f:
            f.write(bytes(4096 * 3))
        p = self.plan()
        self.assertIn(("BLOCK", "image_too_big"), self.levels(p))

    def test_corrupt_factory_table_blocks(self):
        fx.make(self.dir)
        path = os.path.join(self.dir, "IMAGES", "super_meta.00011011.raw")
        with open(path, "r+b") as f:
            f.seek(4096 + 200)
            f.write(b"\xff")
        p = self.plan()
        self.assertIn(("BLOCK", "factory_bad"), self.levels(p))

    def test_json_factory_mismatch_blocks(self):
        fx.make(self.dir)
        jp = os.path.join(self.dir, "META", "super_def.00011011.json")
        with open(jp) as f:
            d = json.load(f)
        d["partitions"][0]["size"] = str(int(d["partitions"][0]["size"]) + 4096 * 256)
        with open(jp, "w") as f:
            json.dump(d, f)
        p = self.plan()
        self.assertIn(("BLOCK", "factory_mismatch"), self.levels(p))

    def test_scatter_too_small_blocks(self):
        fx.make(self.dir, scatter_size=128 << 20)
        p = self.plan()
        self.assertIn(("BLOCK", "scatter_too_small"), self.levels(p))

    def test_path_escape_ignored(self):
        fx.make(self.dir)
        jp = os.path.join(self.dir, "META", "super_def.00011011.json")
        with open(jp) as f:
            d = json.load(f)
        d["partitions"][0]["path"] = "../../Windows/system.ini"
        with open(jp, "w") as f:
            json.dump(d, f)
        p = self.plan()
        self.assertIn(("BLOCK", "image_missing"), self.levels(p))

    def test_existing_output_is_backed_up(self):
        fx.make(self.dir)
        out = os.path.join(self.dir, "IMAGES", "super.img")
        with open(out, "wb") as f:
            f.write(b"old")
        p = self.plan()
        r = engine.run(p, False)
        self.assertTrue(r.ok, r.message)
        with open(r.backup_path, "rb") as f:
            self.assertEqual(f.read(), b"old")

    def test_cancel_leaves_nothing(self):
        fx.make(self.dir)
        p = self.plan()
        r = engine.run(p, False, cancelled=lambda: True)
        self.assertTrue(r.cancelled)
        self.assertFalse(os.path.exists(p.out_path))
        self.assertFalse([f for f in os.listdir(os.path.join(self.dir, "IMAGES")) if "partial" in f or f.endswith(".new")])

    @unittest.skipUnless(sys.platform == "win32", "Windows refuses to rename an open file")
    def test_output_locked_by_flash_tool(self):
        fx.make(self.dir)
        self.assertTrue(engine.run(self.plan(), False).ok)
        p = self.plan()
        with open(p.out_path, "rb") as held:          # e.g. SP Flash Tool still has it open
            r = engine.run(p, False)
            self.assertFalse(r.ok)
            self.assertIn("in use", r.message)
            leftovers = [f for f in os.listdir(os.path.dirname(p.out_path))
                         if f.endswith((".new", ".partial")) or ".backup-" in f]
            self.assertEqual(leftovers, [])
            self.assertTrue(held.read(4))
        self.assertTrue(engine.run(self.plan(), False).ok)   # works again once it is closed

    def test_verifier_catches_corruption(self):
        fx.make(self.dir, sparse_images=())
        p = self.plan(sparse=False)
        r = engine.run(p, False)
        self.assertTrue(r.ok)
        md = p.metadata
        part = md.find_partition("vendor_a")
        off = md.partition_extents(part)[0].target_data * 512 + 4096 * 10 + 7
        with open(r.out_path, "r+b") as f:
            f.seek(off)
            b = f.read(1)
            f.seek(off)
            f.write(bytes([b[0] ^ 0xFF]))
        with self.assertRaises(Exception):
            verify_super(r.out_path, md, p.images)
        # metadata corruption
        r2 = engine.run(self.plan(sparse=False), False)
        with open(r2.out_path, "r+b") as f:
            f.seek(4096 + 8192 + 65536 * 2 + 50)   # slot 2 primary
            f.write(b"\x00\x01")
        with self.assertRaises(Exception):
            verify_super(r2.out_path, md, p.images)

    def test_two_variants_and_region_info(self):
        fx.make(self.dir)
        fw = firmware.scan(self.dir)
        self.assertEqual(sorted(v.nv_id for v in fw.variants), ["00011010", "00011011"])
        v = next(v for v in fw.variants if v.nv_id == "00011011")
        self.assertEqual((v.model, v.region, v.nv_text), ("CPH2477", "IN", "IN"))
        self.assertEqual(fw.scatter_super_size, 256 << 20)


class TestDumpDetection(Base):
    """Phone backups (readback dumps) must be recognised and explained, never built from."""

    def super_img(self, parts, cow=False):
        """Write IMAGES-less folder super.img with the given {name: image bytes}."""
        from supersafe.writer import write_super
        b = lp.MetadataBuilder([lp.BlockDeviceInfo("super", 64 << 20)], "super", 65536, 2)
        b.add_group("main_a", 60 << 20)
        if cow:
            b.add_group("cow", 0)
        imgs = {}
        for name, data in parts.items():
            f = os.path.join(self.dir, "src_" + name + ".img")
            with open(f, "wb") as fh:
                fh.write(data)
            imgs[name] = ImageSource(f)
            b.resize_partition(b.add_partition(name, "cow" if name.endswith("-cow") else "main_a",
                                               lp.ATTR_READONLY), len(data))
        write_super(b.export(), imgs, os.path.join(self.dir, "super.img"), sparse=False)
        for name in parts:
            os.remove(os.path.join(self.dir, "src_" + name + ".img"))

    def identity(self, *names, zero=False):
        for n in names:
            with open(os.path.join(self.dir, n), "wb") as f:
                f.write(bytes(4096) if zero else os.urandom(4096))

    def codes(self):
        with self.assertRaises(firmware.DumpFolder) as cm:
            firmware.scan(self.dir)
        return [(lvl, code) for lvl, code, _ in cm.exception.findings]

    def test_readback_with_snapshot_super(self):
        self.identity("nvram.bin", "proinfo.bin", "nvdata.img")
        self.super_img({"system_a": fx.erofs_image(256, 1), "system_a-cow": os.urandom(8192)}, cow=True)
        c = self.codes()
        self.assertIn(("BLOCK", "dump_folder"), c)
        self.assertIn(("BLOCK", "dump_identity"), c)
        self.assertIn(("BLOCK", "super_snapshot"), c)

    def test_super_with_filesystem_bigger_than_partition(self):
        self.super_img({"system_a": fx.erofs_image(256, 1, fs_blocks=300), "vendor_a": fx.erofs_image(64, 2)})
        c = self.codes()
        self.assertIn(("BLOCK", "super_fs_overflow"), c)
        self.assertNotIn(("BLOCK", "dump_identity"), c)

    def test_clean_super_is_reported_not_built(self):
        self.super_img({"system_a": fx.erofs_image(256, 1), "odm_a": fx.ext4_image(64, 2)})
        self.assertIn(("INFO", "super_present_ok"), self.codes())

    def test_empty_or_single_identity_file_is_not_a_dump(self):
        self.identity("nvram.bin", "proinfo.bin", zero=True)
        self.identity("nvdata.img")
        with self.assertRaises(firmware.FirmwareError) as cm:
            firmware.scan(self.dir)
        self.assertNotIsInstance(cm.exception, firmware.DumpFolder)

    def test_identity_files_inside_official_firmware_need_confirmation(self):
        fx.make(self.dir)
        self.identity("nvram.bin", "proinfo.bin")
        p = self.plan()
        self.assertIn(("CONFIRM", "identity_in_firmware"), self.levels(p))
        self.assertTrue(p.needs_confirm)
        self.assertFalse(p.blocked)


class TestFixTexts(unittest.TestCase):
    def test_every_red_and_orange_finding_has_a_fix_in_both_languages(self):
        import glob, re
        from supersafe import i18n
        src = "".join(open(f, encoding="utf-8").read()
                      for f in glob.glob(os.path.join(os.path.dirname(HERE), "supersafe", "*.py")))
        codes = set(re.findall(r'\((?:BLOCK|CONFIRM), "([a-z0-9_]+)"', src))
        codes |= {"variant_warning_multiple_block_devices", "variant_warning_super_meta_guessed"}
        self.assertGreater(len(codes), 20)
        for c in sorted(codes):
            self.assertIn(c, i18n.FIX, c)
            en, hi = i18n.FIX[c]
            self.assertTrue(en.strip() and hi.strip(), c)


if __name__ == "__main__":
    unittest.main(verbosity=2)
