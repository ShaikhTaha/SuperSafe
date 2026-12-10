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


# ---- "How to fix" for every red / orange finding: (English, Hinglish)
FIX: dict[str, tuple[str, str]] = {
    "variant_warning_multiple_block_devices": (
        "This phone does not use a single super.img. Flash the official firmware with its own flash tool as it is.",
        "Ye phone ek single super.img use nahi karta. Official firmware ko uske flash tool se waise hi flash karo."),
    "variant_warning_super_meta_guessed": (
        "Check that the NV ID in the super_meta file name matches the region you picked. If unsure, use a firmware "
        "package where every region has its own super_meta.<nv>.raw.",
        "Check karo ki super_meta file ke naam ka NV ID aapke chune hue region se match kare. Doubt ho to aisa "
        "firmware lo jisme har region ki apni super_meta.<nv>.raw ho."),
    "factory_bad": (
        "Delete the extracted folder and extract the firmware zip again (use 7-Zip). If it is still damaged, "
        "download the firmware again: the download was corrupted.",
        "Extract kiya hua folder delete karo aur zip dobara extract karo (7-Zip se). Phir bhi kharab ho to firmware "
        "dobara download karo: download corrupt hua tha."),
    "factory_mismatch": (
        "Pick the correct region (NV ID) in step 2. Never mix files from two downloads: extract ONE firmware "
        "package into a new, empty folder.",
        "Step 2 me sahi region (NV ID) chuno. Do alag downloads ki files mix mat karo: EK firmware package naye "
        "khaali folder me extract karo."),
    "factory_missing": (
        "Best: find a firmware package that includes IMAGES\\super_meta.<nv>.raw. If none exists, you may "
        "continue, but test the result on one phone before using it on customers' phones.",
        "Best: aisa firmware dhoondo jisme IMAGES\\super_meta.<nv>.raw ho. Na mile to aage badh sakte ho, par "
        "customers ke phone se pehle ek phone par test karo."),
    "layout_error": (
        "The firmware's super_def file is inconsistent. Extract or download the firmware again. Do not edit the "
        "JSON by hand.",
        "Firmware ki super_def file galat hai. Firmware dobara extract/download karo. JSON ko haath se edit mat karo."),
    "image_missing": (
        "Extract the firmware again and check that {path} exists. If the download came in parts (.zip.001, "
        ".zip.002 ...), put all parts in one folder and extract the first one.",
        "Firmware dobara extract karo aur check karo ki {path} maujood hai. Download parts me tha (.zip.001, "
        ".zip.002 ...) to saare parts ek folder me rakho aur pehla part extract karo."),
    "image_no_path": (
        "This firmware's JSON is incomplete. Download the firmware again or use a different version.",
        "Is firmware ka JSON adhoora hai. Firmware dobara download karo ya dusra version lo."),
    "image_for_empty": (
        "This firmware's JSON is inconsistent. Download the firmware again or use a different version.",
        "Is firmware ka JSON galat hai. Firmware dobara download karo ya dusra version lo."),
    "image_damaged": (
        "Extract the firmware again. If it still fails, download it again (compare the MD5/SHA if the site gives one).",
        "Firmware dobara extract karo. Phir bhi fail ho to dobara download karo (site MD5/SHA de to match karo)."),
    "image_unaligned": (
        "The file was cut short. Extract again; if it repeats, download the firmware again.",
        "File beech me kat gayi hai. Dobara extract karo; phir bhi aaye to firmware dobara download karo."),
    "image_too_big": (
        "This image is from a different firmware or model. Use the images and super_def from the SAME firmware package.",
        "Ye image kisi aur firmware/model ki hai. Images aur super_def EK HI firmware package se lo."),
    "fs_truncated": (
        "Download the firmware again: the download stopped early, or the disk got full while extracting. Make sure "
        "the drive has enough free space before extracting.",
        "Firmware dobara download karo: download beech me ruk gaya ya extract karte waqt disk full ho gayi. Extract "
        "se pehle drive me kaafi jagah rakho."),
    "fs_unknown": (
        "Make sure this is the original image for {part} (not renamed or encrypted). If the firmware is official and "
        "untouched, you can continue.",
        "Confirm karo ki ye {part} ki original image hai (rename ya encrypted nahi). Firmware official aur untouched "
        "ho to aage badh sakte ho."),
    "fs_empty": (
        "Normal for some unused partitions (for example my_company, my_carrier). If {part} should contain data, "
        "extract the firmware again.",
        "Kuch unused partitions ke liye normal hai (jaise my_company, my_carrier). Agar {part} me data hona chahiye "
        "to firmware dobara extract karo."),
    "name_mismatch": (
        "If the firmware is official and you did not rename or swap any files, you can continue. Otherwise restore "
        "the original files.",
        "Firmware official hai aur aapne koi file rename/swap nahi ki to aage badh sakte ho. Warna original files "
        "wapas rakho."),
    "image_shared": (
        "Official packages rarely do this. Extract the firmware again into an empty folder; continue only if it "
        "still appears.",
        "Official packages me aisa kam hota hai. Firmware khaali folder me dobara extract karo; phir bhi aaye tabhi "
        "aage badho."),
    "image_size0_from_file": (
        "Normal for some OPPO packages. Nothing to do unless other warnings appear.",
        "Kuch OPPO packages me normal hai. Jab tak dusri warnings na aayein, kuch karne ki zaroorat nahi."),
    "scatter_too_small": (
        "This firmware is for another model or variant. Check the exact model number (Settings > About phone, or "
        "the box sticker) and download firmware for exactly that model.",
        "Ye firmware kisi aur model/variant ka hai. Exact model number check karo (Settings > About phone ya box "
        "sticker) aur bilkul usi model ka firmware download karo."),
    "scatter_differs": (
        "Usually harmless. Make sure the firmware matches the phone's exact model number.",
        "Aam taur par koi problem nahi. Bas confirm karo ki firmware phone ke exact model number ka hai."),
    "no_space": (
        "Free at least {need} on this drive (empty the Recycle Bin, delete old firmware), or choose an output file "
        "on another drive.",
        "Is drive par kam se kam {need} khaali karo (Recycle Bin khaali karo, purane firmware delete karo), ya output "
        "file dusri drive par rakho."),
    "identity_in_firmware": (
        "Build normally, but in the flash tool UNTICK nvram, nvdata, nvcfg, proinfo, protect1, protect2, persist and "
        "otp before flashing a customer's phone.",
        "Build normal karo, par customer ka phone flash karne se pehle flash tool me nvram, nvdata, nvcfg, proinfo, "
        "protect1, protect2, persist aur otp ko UNTICK karo."),
    "dump_folder": (
        "Get the OFFICIAL firmware (its folder has META and IMAGES, or it is one .ofp file). Extract it into a new, "
        "empty folder and select that folder.",
        "OFFICIAL firmware lo (uske folder me META aur IMAGES hote hain, ya ek .ofp file hoti hai). Use naye khaali "
        "folder me extract karo aur wahi folder chuno."),
    "dump_identity": (
        "Never tick these partitions in a flash tool for another phone, and remove them before sharing this folder.",
        "Dusre phone ke liye flash tool me in partitions ko kabhi tick mat karo, aur folder share karne se pehle "
        "inhe hata do."),
    "super_snapshot": (
        "Do not flash this super.img. Build a fresh one from official firmware with SuperSafe.",
        "Ye super.img flash mat karo. Official firmware se SuperSafe me naya super.img banao."),
    "super_fs_overflow": (
        "Do not flash this super.img. Build a fresh one from official firmware with SuperSafe.",
        "Ye super.img flash mat karo. Official firmware se SuperSafe me naya super.img banao."),
    "super_device_written": (
        "Prefer building a fresh super.img from official firmware with SuperSafe.",
        "Official firmware se SuperSafe me naya super.img banana behtar hai."),
    "super_unreadable": (
        "The file is damaged or is not a super image. Use official firmware instead.",
        "File kharab hai ya super image nahi hai. Iski jagah official firmware use karo."),
}
M["fix_label"] = ("How to fix:", "Kaise theek karein:")
M["output_in_use"] = (
    "{file} is in use by another program (for example a flash tool). Close that program, then build again. "
    "Nothing was changed.",
    "{file} kisi aur program me khula hai (jaise flash tool). Wo program band karo, phir dobara build karo. "
    "Kuch bhi change nahi hua.")
M["guide_btn"] =("? Guide / Help", "? Guide / Madad")
M["guide_title"] = ("Guide", "Guide")
M["close_btn"] = ("Close", "Band karo")
M["developed_by"] = ("Developed by {name}", "Developed by {name}")
M["new_here"] = ("New here? Click for the full guide: what SuperSafe does and how",
                 "Pehli baar? Poori guide ke liye click karo: SuperSafe kya karta hai aur kaise")


def fix(code: str, **kw) -> str | None:
    pair = FIX.get(code)
    if not pair:
        return None
    s = pair[1] if LANG["code"] == "hi" else pair[0]
    try:
        return s.format(**kw)
    except (KeyError, IndexError):
        return s
