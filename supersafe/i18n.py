"""User-facing text in English and Hinglish."""
from __future__ import annotations

LANG = {"code": "en"}

M: dict[str, tuple[str, str]] = {
    # ---- findings
    "variant_warning_multiple_block_devices": (
        "This layout spans several block devices (retrofit phone). That kind of super is not supported.",
        "Ye layout multiple block devices use karta hai (retrofit phone). Aisa super supported nahi hai."),
    "variant_warning_super_meta_guessed": (
        "The factory partition table was found by file name only ({file}). Make sure it belongs to this region.",
        "Factory partition table sirf file name se mila ({file}). Confirm karo ki ye isi region ka hai."),
    "factory_ok_exact": (
        "Factory partition table found and valid. Google lpmake would build exactly the same table.",
        "Factory partition table mila aur sahi hai. Google lpmake bhi bilkul same table banata."),
    "factory_ok_semantic": (
        "Factory partition table found and valid. It will be used as-is (it matches the JSON).",
        "Factory partition table mila aur sahi hai. Wahi use hoga (JSON se match karta hai)."),
    # ---- phone backups (readback dumps)
    "dump_folder": (
        "This folder is a BACKUP of one specific phone (readback dump), not official firmware. "
        "It has no super_def recipe, so SuperSafe will not build from it.",
        "Ye folder ek specific phone ka BACKUP (readback dump) hai, official firmware nahi. "
        "Isme super_def recipe nahi hai, isliye SuperSafe isse build nahi karega."),
    "dump_identity": (
        "It contains that phone's identity/calibration partitions ({files}). NEVER flash these onto another "
        "phone: it copies the IMEI (illegal) and can kill network and calibration.",
        "Isme us phone ki identity/calibration partitions hain ({files}). Inko KABHI dusre phone par flash mat "
        "karo: IMEI copy ho jata hai (illegal) aur network/calibration kharab ho sakta hai."),
    "identity_in_firmware": (
        "This firmware folder also contains identity/calibration partitions with real data ({files}). They "
        "belong to one phone. Never flash them onto a customer's phone (IMEI/network damage).",
        "Is firmware folder me identity/calibration partitions bhi hain, real data ke saath ({files}). Ye ek hi "
        "phone ke hain. Customer ke phone par kabhi flash mat karo (IMEI/network kharab hoga)."),
    "super_snapshot": (
        "Its {file} was read from a phone in the middle of an OTA update (snapshot 'cow' partitions). "
        "The data is incomplete: flashing it can leave a phone unbootable.",
        "Iska {file} OTA update ke beech me phone se nikala gaya tha (snapshot 'cow' partitions). "
        "Data adhoora hai: flash karne par phone boot nahi hoga."),
    "super_fs_overflow": (
        "In its {file}, the filesystem is bigger than its partition ({parts}). The data is incomplete: "
        "do not flash this file.",
        "Iske {file} me filesystem partition se bada hai ({parts}). Data adhoora hai: ye file flash mat karo."),
    "super_device_written": (
        "Its {file} partition table was rewritten by a phone, not made by the factory build. "
        "Prefer official firmware.",
        "Iske {file} ka partition table phone ne dobara likha hai, factory build ka nahi hai. "
        "Official firmware use karo."),
    "super_present_ok": (
        "Its {file} looks consistent ({n} partitions), but it is still a copy from another phone.",
        "Iska {file} theek dikhta hai ({n} partitions), lekin ye phir bhi dusre phone ki copy hai."),
    "super_unreadable": (
        "{file} could not be read as a super image: {err}",
        "{file} super image ki tarah padh nahi paye: {err}"),
    "need_official": (
        "Use the official firmware package (with META\\super_def*.json and IMAGES) to build a clean super.img.",
        "Saaf super.img banane ke liye official firmware package use karo (META\\super_def*.json aur IMAGES wala)."),
    "dump_status": ("Not official firmware. Nothing to build.", "Official firmware nahi hai. Build karne ko kuch nahi."),
    "factory_bad": (
        "The factory partition table file is damaged: {err}. Re-download or re-extract the firmware.",
        "Factory partition table file kharab hai: {err}. Firmware dobara download/extract karo."),
    "factory_mismatch": (
        "The JSON and the factory partition table disagree: {err}. They are from different firmware or region.",
        "JSON aur factory partition table match nahi karte: {err}. Dono alag firmware/region ke hain."),
    "factory_missing": (
        "No factory partition table (super_meta) found. The table will be rebuilt with Google's lpmake rules "
        "({slots} metadata slots, Virtual A/B {vab}). This works on most phones, but is less certain.",
        "Factory partition table (super_meta) nahi mila. Table Google lpmake ke rules se banega "
        "({slots} metadata slots, Virtual A/B {vab}). Zyada tar phones pe chalta hai, par thoda kam certain hai."),
    "layout_error": (
        "The layout cannot be built: {err}",
        "Layout ban nahi sakta: {err}"),
    "image_missing": (
        "{part}: image file is missing ({path}). The phone would not boot without it.",
        "{part}: image file nahi mili ({path}). Iske bina phone boot nahi hoga."),
    "image_no_path": (
        "{part}: the JSON gives no image file for a partition of {size}. The phone would not boot.",
        "{part}: JSON me {size} ke partition ki image file nahi di gayi. Phone boot nahi hoga."),
    "image_for_empty": (
        "{part}: an image is given but the partition size is 0.",
        "{part}: image di gayi hai par partition size 0 hai."),
    "image_damaged": (
        "{part}: image file is damaged: {err}",
        "{part}: image file kharab hai: {err}"),
    "image_unaligned": (
        "{part}: image size {size} is not a multiple of {bs}. The file is damaged or incomplete.",
        "{part}: image size {size}, {bs} ka multiple nahi hai. File kharab ya adhoori hai."),
    "image_too_big": (
        "{part}: image ({size}) is bigger than its partition ({psize}).",
        "{part}: image ({size}) apne partition ({psize}) se badi hai."),
    "image_smaller": (
        "{part}: image ({size}) is smaller than its partition ({psize}). This is normal.",
        "{part}: image ({size}) partition ({psize}) se chhoti hai. Ye normal hai."),
    "image_size0_from_file": (
        "{part}: the JSON size is 0, so the image size ({size}) is used.",
        "{part}: JSON me size 0 hai, isliye image ka size ({size}) use hoga."),
    "fs_truncated": (
        "{part}: the {fs} filesystem needs {need} but the file has only {have}. The download is incomplete.",
        "{part}: {fs} filesystem ko {need} chahiye par file me sirf {have} hai. Download adhoora hai."),
    "fs_unknown": (
        "{part}: no known filesystem (erofs/ext4/f2fs) at the start of the image.",
        "{part}: image ke start me koi known filesystem (erofs/ext4/f2fs) nahi mila."),
    "fs_empty": (
        "{part}: the image starts with zeros only (empty image).",
        "{part}: image sirf zeros se shuru hoti hai (khaali image)."),
    "name_mismatch": (
        "{part}: the image file name '{file}' does not look like this partition.",
        "{part}: image file ka naam '{file}' is partition jaisa nahi lagta."),
    "image_shared": (
        "{file} is used for more than one partition: {parts}.",
        "{file} ek se zyada partitions ke liye use ho rahi hai: {parts}."),
    "scatter_too_small": (
        "The super partition on the phone is {phys} (scatter) but this layout needs {need}. Wrong firmware for this phone.",
        "Phone ka super partition {phys} hai (scatter) par is layout ko {need} chahiye. Ye firmware is phone ka nahi."),
    "scatter_differs": (
        "Scatter says super is {phys}; the layout uses {need}.",
        "Scatter ke hisaab se super {phys} hai; layout {need} use karta hai."),
    "scatter_ok": (
        "Super size matches the scatter / partition table ({phys}).",
        "Super size scatter / partition table se match karta hai ({phys})."),
    "scatter_none": (
        "No scatter or rawprogram file found, so the super size could not be cross-checked.",
        "Scatter ya rawprogram file nahi mili, isliye super size cross-check nahi hua."),
    "no_space": (
        "Not enough free disk space: need about {need}, free {free}.",
        "Disk me jagah kam hai: lagbhag {need} chahiye, khaali {free} hai."),
    "output_exists": (
        "{file} already exists. It will be kept as {backup}.",
        "{file} pehle se hai. Usse {backup} naam se rakh diya jayega."),
    "region_info": (
        "Region / NV: {label}. It must match the phone's original region.",
        "Region / NV: {label}. Ye phone ke original region se match hona chahiye."),
    "summary": (
        "{n} partitions with images, total {size}. Super size {super}.",
        "{n} partitions images ke saath, total {size}. Super size {super}."),
    # ---- UI
    "app_title": ("SuperSafe - super.img builder", "SuperSafe - super.img builder"),
    "step1": ("1. Firmware folder", "1. Firmware folder"),
    "step2": ("2. Region (NV)", "2. Region (NV)"),
    "step3": ("3. Safety checks", "3. Safety checks"),
    "step4": ("4. Build and verify", "4. Build aur verify"),
    "browse": ("Select folder...", "Folder chuno..."),
    "folder_hint": ("Select the extracted firmware folder (it contains META and IMAGES).",
                    "Extract kiya hua firmware folder chuno (jisme META aur IMAGES ho)."),
    "region_hint": ("Pick the region of the phone you are repairing. Check the box/sticker or the old firmware "
                    "version. A wrong region can stop the phone from booting.",
                    "Jo phone repair kar rahe ho uska region chuno. Box/sticker ya purana firmware version dekho. "
                    "Galat region se phone boot nahi hoga."),
    "check_btn": ("Run safety checks", "Safety checks chalao"),
    "build_btn": ("Build super.img", "super.img banao"),
    "cancel_btn": ("Cancel", "Cancel"),
    "open_folder": ("Open output folder", "Output folder kholo"),
    "sparse_opt": ("Sparse output (smaller, works with SP Flash / UMT / fastboot)",
                   "Sparse output (chhoti file, SP Flash / UMT / fastboot ke saath chalti hai)"),
    "ack_warnings": ("I have read the warnings above", "Maine upar ki warnings padh li hain"),
    "lang_btn": ("Hinglish", "English"),
    "blocked": ("Building is blocked until the red problems are fixed.",
                "Jab tak red problems fix nahi hote, build nahi hoga."),
    "ready": ("All checks passed. Ready to build.", "Saare checks pass. Build ke liye ready."),
    "ready_warn": ("Ready to build after you confirm the warnings.", "Warnings confirm karne ke baad build ready."),
    "building": ("Building super.img...", "super.img ban raha hai..."),
    "verifying": ("Verifying every byte...", "Har byte verify ho raha hai..."),
    "done_ok": ("SAFE TO FLASH - super.img was built and verified.",
                "FLASH KE LIYE SAFE - super.img bana aur verify hua."),
    "done_fail": ("DO NOT FLASH - {err}", "FLASH MAT KARO - {err}"),
    "cancelled": ("Cancelled. No file was written.", "Cancel ho gaya. Koi file nahi likhi gayi."),
    "out_label": ("Output:", "Output:"),
    "scan_fail": ("Cannot read this firmware: {err}", "Ye firmware padh nahi paye: {err}"),
    "report_saved": ("Report saved: {file}", "Report save hui: {file}"),
    "flash_hint": ("Next: load the scatter in your flash tool. super.img is in the same folder, so it is picked up "
                   "automatically.",
                   "Aage: flash tool me scatter load karo. super.img usi folder me hai, isliye apne aap load ho jayega."),
}


def t(key: str, **kw) -> str:
    en, hi = M.get(key, (key, key))
    s = hi if LANG["code"] == "hi" else en
    try:
        return s.format(**kw)
    except (KeyError, IndexError):
        return s


def human(n: int | None) -> str:
    if n is None:
        return "?"
    for unit, div in (("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10)):
        if n >= div:
            return f"{n / div:.2f} {unit}"
    return f"{n} B"
