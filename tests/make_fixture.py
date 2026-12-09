"""Generate synthetic OPPO-style firmware folders for testing (no real firmware needed)."""
from __future__ import annotations

import json
import os
import random
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from supersafe import lp  # noqa: E402

BS = 4096


def erofs_image(nblocks: int, seed: int, fs_blocks: int | None = None) -> bytes:
    """Fake erofs: valid superblock magic + block count, random-ish data, zero runs, fill runs."""
    rnd = random.Random(seed)
    buf = bytearray(nblocks * BS)
    sb = bytearray(1024)
    struct.pack_into("<I", sb, 0, 0xE0F5E1E2)
    sb[12] = 12  # blkszbits
    struct.pack_into("<I", sb, 36, fs_blocks if fs_blocks is not None else nblocks)
    buf[1024:2048] = sb
    for i in range(1, nblocks):
        r = rnd.random()
        if r < 0.25:
            continue                                  # zero block -> FILL 0
        if r < 0.35:
            buf[i * BS:(i + 1) * BS] = bytes([0xAB, 0xCD, 0xEF, 0x01]) * (BS // 4)   # fill pattern
            continue
        buf[i * BS:(i + 1) * BS] = rnd.randbytes(BS)
    return bytes(buf)


def ext4_image(nblocks: int, seed: int) -> bytes:
    rnd = random.Random(seed)
    buf = bytearray(rnd.randbytes(nblocks * BS))
    sb = bytearray(1024)
    struct.pack_into("<I", sb, 4, nblocks)      # blocks_count_lo (4K blocks)
    struct.pack_into("<I", sb, 24, 2)           # log_block_size -> 4096
    struct.pack_into("<H", sb, 0x38, 0xEF53)
    buf[1024:2048] = sb
    return bytes(buf)


def to_sparse(raw: bytes) -> bytes:
    """Independent simple sparse encoder (one chunk per run)."""
    out = bytearray()
    chunks = []
    n = len(raw) // BS
    i = 0
    while i < n:
        blk = raw[i * BS:(i + 1) * BS]
        if blk == bytes(BS):
            j = i
            while j < n and raw[j * BS:(j + 1) * BS] == bytes(BS):
                j += 1
            chunks.append(struct.pack("<HHII", 0xCAC3, 0, j - i, 12))
        else:
            j = i
            while j < n and raw[j * BS:(j + 1) * BS] != bytes(BS):
                j += 1
            data = raw[i * BS:j * BS]
            chunks.append(struct.pack("<HHII", 0xCAC1, 0, j - i, 12 + len(data)) + data)
        i = j
    out += struct.pack("<IHHHHIIII", 0xED26FF3A, 1, 0, 28, 12, BS, n, len(chunks), 0)
    for c in chunks:
        out += c
    return bytes(out)


def make(root: str, *, nv="00011011", region="IN", model="CPH2477", factory=True, sparse_images=("vendor",),
         super_size=256 << 20, slots=3, vab=True, sizes=None, scatter_size=None, extra_variant=True,
         as_strings=True) -> dict:
    os.makedirs(os.path.join(root, "IMAGES"), exist_ok=True)
    os.makedirs(os.path.join(root, "META"), exist_ok=True)
    sizes = sizes or {"system": 40, "vendor": 25, "product": 18, "odm": 3, "my_product": 9}
    parts = []
    groups = [{"name": "default"}, {"name": "main_a", "maximum_size": super_size - (4 << 20)},
              {"name": "main_b", "maximum_size": super_size - (4 << 20)}]
    seed = 1
    for name, mb in sizes.items():
        nblocks = mb * 256
        img = ext4_image(nblocks, seed) if name == "odm" else erofs_image(nblocks, seed)
        seed += 1
        fn = f"{name}.img"
        data = to_sparse(img) if name in sparse_images else img
        with open(os.path.join(root, "IMAGES", fn), "wb") as f:
            f.write(data)
        parts.append({"name": f"{name}_a", "group_name": "main_a", "size": len(img), "path": f"IMAGES/{fn}"})
    for name in sizes:
        parts.append({"name": f"{name}_b", "group_name": "main_b", "size": 0})

    def S(x):
        return str(x) if as_strings else x

    for p in parts:
        p["size"] = S(p["size"])
    for g in groups:
        if "maximum_size" in g:
            g["maximum_size"] = S(g["maximum_size"])
    sd = {
        "super_meta": {"path": f"IMAGES/super_meta.{nv}.raw", "size": S(65536)},
        "nv_id": nv, "nv_text": region,
        "block_devices": [{"name": "super", "size": S(super_size), "block_size": S(4096),
                           "alignment": S(1 << 20)}],
        "groups": groups, "partitions": parts,
    }
    with open(os.path.join(root, "META", f"super_def.{nv}.json"), "w") as f:
        json.dump(sd, f, indent=2)
    with open(os.path.join(root, "version_info.txt"), "w") as f:
        json.dump([{"nv_id": nv, "product_model": model, "product_name": model + region,
                    "market_name": "OPPO A17", "version_name": "CPH2477_11_A.20"}], f)
    if extra_variant:
        sd2 = json.loads(json.dumps(sd))
        sd2["nv_id"] = "00011010"
        sd2["nv_text"] = "TW"
        sd2["super_meta"]["path"] = "IMAGES/super_meta.00011010.raw"
        with open(os.path.join(root, "META", "super_def.00011010.json"), "w") as f:
            json.dump(sd2, f, indent=2)
    if factory:
        dev = lp.BlockDeviceInfo("super", super_size, 1 << 20, 0, 4096)
        b = lp.MetadataBuilder([dev], "super", 65536, slots)
        if vab:
            b.set_virtual_ab()
        for g in groups:
            if g["name"] != "default":
                b.add_group(g["name"], int(g["maximum_size"]))
        for p in parts:
            pp = b.add_partition(p["name"], p["group_name"], lp.ATTR_READONLY)
            b.resize_partition(pp, int(p["size"]))
        md = b.export()
        blob = md.geometry.serialize() + md.serialize()
        with open(os.path.join(root, "IMAGES", f"super_meta.{nv}.raw"), "wb") as f:
            f.write(blob)
    scatter = scatter_size if scatter_size is not None else super_size
    with open(os.path.join(root, "IMAGES", "MT6765_Android_scatter.txt"), "w") as f:
        f.write("- partition_index: SYS40\n  partition_name: super\n  file_name: super.img\n"
                f"  is_download: true\n  partition_size: 0x{scatter:x}\n")
    return sd


if __name__ == "__main__":
    make(sys.argv[1])
    print("fixture written to", sys.argv[1])
