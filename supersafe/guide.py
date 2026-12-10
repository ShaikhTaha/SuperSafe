"""In-app Guide: beginner-friendly help, in English and Hinglish.

Each topic is (key, (English title, Hinglish title), (English body, Hinglish body)).
Body lines starting with "# " are headings, "- " are bullets, "! " are warnings.
"""
from __future__ import annotations

from . import __version__

DEVELOPER = "Taha Shaikh"
REPO_URL = "https://github.com/ShaikhTaha/SuperSafe"

TOPICS: list[tuple[str, tuple[str, str], tuple[str, str]]] = [
    # ------------------------------------------------------------------ 1
    ("what", ("What is SuperSafe?", "SuperSafe kya hai?"), (
f"""# What this app does
SuperSafe makes one file, super.img, for OPPO, realme and OnePlus phones.

Newer firmware from these brands often comes WITHOUT a ready super.img. Instead, it gives you many
small pieces (system.img, vendor.img, product.img, my_*.img ...) and a "recipe" file that says how
to join them. Flash tools need ONE joined file. SuperSafe joins the pieces exactly the way the phone
expects, then checks every single byte, so the file is safe to flash.

# Who it is for
- Mobile repair technicians who flash firmware on customers' phones.
- Anyone who gets the "super.img missing" problem with official OPPO / realme firmware.

# Why "Safe"
A wrong super.img can leave a phone stuck on the logo (bootloop) or dead. So SuperSafe:
- checks the firmware BEFORE building and refuses to build if something is wrong,
- re-reads the finished file and compares it byte by byte with the original pieces,
- shows "SAFE TO FLASH" only when every check has passed.

# Cost
SuperSafe is 100% free. No login, no credits, no internet needed.

Developed by {DEVELOPER}.""",
f"""# Ye app kya karta hai
SuperSafe OPPO, realme aur OnePlus phones ke liye ek file banata hai: super.img.

In brands ka naya firmware aksar ready super.img ke BINA aata hai. Usme bahut saare chhote tukde hote
hain (system.img, vendor.img, product.img, my_*.img ...) aur ek "recipe" file hoti hai jo batati hai
ki inhe kaise jodna hai. Flash tool ko EK judi hui file chahiye. SuperSafe tukdon ko bilkul waise
jodta hai jaise phone expect karta hai, phir har ek byte check karta hai, taaki file flash ke liye
safe ho.

# Kiske liye hai
- Mobile repair technicians jo customers ke phone me firmware flash karte hain.
- Jinko official OPPO / realme firmware me "super.img missing" problem aati hai.

# "Safe" kyun
Galat super.img se phone logo par atak sakta hai (bootloop) ya dead ho sakta hai. Isliye SuperSafe:
- build se PEHLE firmware check karta hai, aur kuch galat ho to build nahi karta,
- bani hui file ko dobara padh kar original tukdon se byte-by-byte match karta hai,
- "FLASH KE LIYE SAFE" tabhi dikhata hai jab saare checks pass ho jayein.

# Kharcha
SuperSafe 100% free hai. Na login, na credits, na internet.

Developed by {DEVELOPER}.""")),

    # ------------------------------------------------------------------ 2
    ("quick", ("Quick start (5 steps)", "Jaldi shuru karo (5 steps)"), (
"""# The short version
- 1. Extract the official firmware into a new, empty folder (use 7-Zip).
- 2. In SuperSafe, click "Select folder..." and choose the folder that contains META and IMAGES.
- 3. Pick the region (NV) of the phone you are repairing.
- 4. Read the safety checks. Fix anything red. Read anything orange and tick "I have read the warnings".
- 5. Click "Build super.img" and wait for the green "SAFE TO FLASH" message.

Then load the scatter file in your flash tool. The new super.img is already in the IMAGES folder,
next to the scatter, so the flash tool finds it by itself.

! Never flash if you see "DO NOT FLASH" or if the build did not finish.

Each step is explained in detail in the topics on the left.""",
"""# Chhota version
- 1. Official firmware ko ek naye, khaali folder me extract karo (7-Zip se).
- 2. SuperSafe me "Folder chuno..." dabao aur wo folder chuno jisme META aur IMAGES hain.
- 3. Jo phone repair kar rahe ho uska region (NV) chuno.
- 4. Safety checks padho. Red ko fix karo. Orange padho aur "Maine upar ki warnings padh li hain" tick karo.
- 5. "super.img banao" dabao aur green "FLASH KE LIYE SAFE" message ka wait karo.

Phir apne flash tool me scatter file load karo. Naya super.img pehle se IMAGES folder me, scatter ke
paas hai, isliye flash tool use khud dhoondh leta hai.

! "FLASH MAT KARO" dikhe ya build poora na ho, to kabhi flash mat karo.

Har step ki detail left side ke topics me hai.""")),

    # ------------------------------------------------------------------ 3
    ("before", ("Before you start", "Shuru karne se pehle"), (
"""# What you need
- A Windows PC (Windows 10 or 11). No installation and no admin rights needed: just run SuperSafe.exe.
- The OFFICIAL firmware for the exact model of the phone.
- 7-Zip (free) to extract the firmware.
- Free disk space: roughly the size of all the .img files together (often 5 to 12 GB).

# Getting the right firmware
- Check the exact model number: Settings > About phone, or the sticker on the box (for example CPH2477).
- Download firmware for exactly that model. A firmware for a "similar" model is NOT okay.
- If the download comes in parts (.zip.001, .zip.002 ...), put all parts in one folder and extract the first one.
- If your firmware is a single encrypted .ofp file, first extract it with an OFP extractor. SuperSafe needs
  the extracted folder, not the .ofp file.

# What a correct folder looks like
| YourFirmware\\
|    META\\      <- contains super_def.<number>.json (the "recipe")
|    IMAGES\\    <- contains system.img, vendor.img, super_meta.<number>.raw ...
|    MT6xxx_Android_scatter.txt  or  rawprogram*.xml   (often present)

! Always extract into a NEW, EMPTY folder. Mixing files from two downloads is the most common cause of trouble.""",
"""# Kya chahiye
- Windows PC (Windows 10 ya 11). Install ya admin rights ki zaroorat nahi: bas SuperSafe.exe chalao.
- Phone ke exact model ka OFFICIAL firmware.
- Firmware extract karne ke liye 7-Zip (free).
- Disk me khaali jagah: lagbhag saari .img files ke total jitni (aksar 5 se 12 GB).

# Sahi firmware kaise lein
- Exact model number dekho: Settings > About phone, ya box ka sticker (jaise CPH2477).
- Bilkul usi model ka firmware download karo. "Milta-julta" model ka firmware NAHI chalega.
- Download parts me ho (.zip.001, .zip.002 ...) to saare parts ek folder me rakho aur pehla part extract karo.
- Firmware ek encrypted .ofp file ho to pehle use OFP extractor se extract karo. SuperSafe ko extract kiya
  hua folder chahiye, .ofp file nahi.

# Sahi folder kaisa dikhta hai
| YourFirmware\\
|    META\\      <- isme super_def.<number>.json hai ("recipe")
|    IMAGES\\    <- isme system.img, vendor.img, super_meta.<number>.raw ...
|    MT6xxx_Android_scatter.txt  ya  rawprogram*.xml   (aksar hota hai)

! Hamesha NAYE, KHAALI folder me extract karo. Do downloads ki files mix karna problem ki sabse badi wajah hai.""")),

    # ------------------------------------------------------------------ 4
    ("step1", ("Step 1: Firmware folder", "Step 1: Firmware folder"), (
"""# What you do
Click "Select folder..." and choose the extracted firmware folder (the one that contains META and IMAGES).
You can also pick the META or IMAGES folder itself; SuperSafe looks around for the rest.

# What happens behind the scenes
- SuperSafe looks for the recipe files: META\\super_def.<NV>.json. There is usually one per region.
- It reads each recipe: the list of partitions (system, vendor, product, my_* ...), their sizes, their
  groups, and which .img file belongs to which partition.
- It looks for the factory partition table: IMAGES\\super_meta.<NV>.raw. This is the exact table the
  phone maker built. SuperSafe prefers it because it is the most reliable source.
- It looks for a scatter file (MediaTek) or rawprogram*.xml (Qualcomm) to learn how big the super
  partition is on the real phone, so it can cross-check the size later.
- It checks whether the folder is actually a phone BACKUP (readback dump) instead of official firmware.
  Backups are refused (see "Phone backups and IMEI").

Nothing in your folder is changed. SuperSafe only reads at this point.

# Where the result goes
super.img is saved in the IMAGES folder (or with the name your scatter file expects). You can see the
exact path next to "Output:" in step 3.""",
"""# Aapko kya karna hai
"Folder chuno..." dabao aur extract kiya hua firmware folder chuno (jisme META aur IMAGES hain).
META ya IMAGES folder bhi chun sakte ho; baaki cheezein SuperSafe khud dhoondh leta hai.

# Peeche kya hota hai
- SuperSafe recipe files dhoondhta hai: META\\super_def.<NV>.json. Aam taur par har region ki ek hoti hai.
- Har recipe padhta hai: partitions ki list (system, vendor, product, my_* ...), unke size, groups, aur
  kaunsi .img file kis partition ki hai.
- Factory partition table dhoondhta hai: IMAGES\\super_meta.<NV>.raw. Ye wahi exact table hai jo phone
  company ne banayi thi. SuperSafe ise prefer karta hai kyunki ye sabse bharosemand source hai.
- Scatter file (MediaTek) ya rawprogram*.xml (Qualcomm) dhoondhta hai taaki pata chale asli phone me
  super partition kitna bada hai, aur baad me size cross-check ho sake.
- Check karta hai ki folder kahin phone ka BACKUP (readback dump) to nahi hai. Backup se build nahi hota
  (dekho "Phone backup aur IMEI").

Aapke folder me kuch bhi change nahi hota. Is waqt SuperSafe sirf padhta hai.

# Result kahan jayega
super.img IMAGES folder me save hota hai (ya us naam se jo scatter file expect karti hai). Exact path
step 3 me "Output:" ke saamne dikhta hai.""")),

    # ------------------------------------------------------------------ 5
    ("step2", ("Step 2: Region (NV)", "Step 2: Region (NV)"), (
"""# What is a region / NV ID?
One firmware package often supports several countries. Each country version is called a region, and
each region has a number called the NV ID (for example 00011011). Each region can have different
partitions and sizes, so each needs its own super.img.

# How to choose
- The table shows every region found: NV ID, region name, model, and whether the factory table was found.
- Pick the region the phone ORIGINALLY came with. Check the box/sticker, or the old firmware version
  (Settings > About phone > Version; the letters like IN, EX, EEA, ID hint at the region).
- "Factory table: found" is the best case. "not found" still works but is a little less certain.

! A wrong region is a common cause of bootloops. If you are not sure, ask or check before building.

# What happens behind the scenes
When you click a region, SuperSafe immediately prepares a "plan" for it: the exact layout of the
super.img, and a list of safety checks (step 3). Nothing is written yet.""",
"""# Region / NV ID kya hai?
Ek firmware package aksar kai deshon ke liye hota hai. Har desh ka version ek region kehlata hai, aur har
region ka ek number hota hai jise NV ID kehte hain (jaise 00011011). Har region ke partitions aur sizes
alag ho sakte hain, isliye har region ka apna super.img chahiye.

# Kaise chunein
- Table me har region dikhta hai: NV ID, region ka naam, model, aur factory table mila ya nahi.
- Wo region chuno jisme phone ORIGINALLY aaya tha. Box/sticker dekho, ya purana firmware version
  (Settings > About phone > Version; IN, EX, EEA, ID jaise letters region batate hain).
- "Factory table: found" sabse best hai. "not found" bhi chalta hai par thoda kam certain hai.

! Galat region bootloop ki aam wajah hai. Doubt ho to build se pehle confirm karo.

# Peeche kya hota hai
Region par click karte hi SuperSafe uska "plan" bana leta hai: super.img ka exact layout, aur safety
checks ki list (step 3). Abhi kuch likha nahi jata.""")),

    # ------------------------------------------------------------------ 6
    ("step3", ("Step 3: Safety checks", "Step 3: Safety checks"), (
"""# The three colours
- RED (X) = BLOCKED. Building is not allowed. Something would damage the phone. A "How to fix" line tells
  you exactly what to do.
- ORANGE (!) = WARNING. Building is allowed after you read it and tick "I have read the warnings above".
- GREEN (tick) = fine, just information.

Nothing can override a red problem. This is on purpose.

# What is checked, in simple words
- Factory partition table is valid: its built-in checksums (SHA-256) match, so it is not damaged.
- Recipe and factory table agree: catches files mixed from different regions or downloads.
- Every partition has its .img file: a missing piece means the phone will not boot.
- Each image is complete: SuperSafe reads the filesystem header (erofs / ext4 / f2fs) inside the image to
  learn how big it SHOULD be, and compares with the real file size. This catches half-downloaded files.
- Each image fits in its partition and its size is a multiple of 4096 bytes (the same rules Google uses).
- Partition groups and the total stay within the super size.
- Super size matches the phone's scatter / rawprogram: catches firmware for a different model.
- Enough free disk space for the output.
- Identity partitions with real data (MediaTek: nvram, nvdata, nvcfg, proinfo, protect1/2, otp; Qualcomm:
  modemst1/2, fsg, fsc): you get a reminder to untick them in the flash tool.

# The sparse option
"Sparse output" is ticked by default. A sparse file skips empty space, so it is much smaller and faster
to copy. SP Flash Tool, UMT and fastboot all understand it. Untick it only if your tool needs a raw
(full-size) image.""",
"""# Teen rang
- RED (X) = BLOCKED. Build allowed nahi. Kuch aisa hai jo phone kharab karega. "Kaise theek karein" line
  batati hai ki exact kya karna hai.
- ORANGE (!) = WARNING. Padh kar "Maine upar ki warnings padh li hain" tick karne ke baad build hota hai.
- GREEN (tick) = sab theek, sirf jaankari.

Red problem ko koi bhi override nahi kar sakta. Ye jaan-boojh kar hai.

# Kya check hota hai, aasan bhasha me
- Factory partition table sahi hai: uske andar ke checksums (SHA-256) match karte hain, yaani kharab nahi hai.
- Recipe aur factory table match karte hain: alag region/download ki mixed files pakad leta hai.
- Har partition ki .img file hai: ek tukda bhi missing ho to phone boot nahi hoga.
- Har image poori hai: SuperSafe image ke andar filesystem header (erofs / ext4 / f2fs) padh kar jaanta hai
  ki file kitni badi HONI chahiye, aur asli size se compare karta hai. Adhoore download pakad leta hai.
- Har image apne partition me fit hoti hai aur size 4096 bytes ka multiple hai (Google ke hi rules).
- Partition groups aur total size, super size ke andar hai.
- Super size phone ke scatter / rawprogram se match karta hai: dusre model ka firmware pakad leta hai.
- Output ke liye disk me kaafi jagah hai.
- Identity partitions real data ke saath hon (MediaTek: nvram, nvdata, nvcfg, proinfo, protect1/2, otp;
  Qualcomm: modemst1/2, fsg, fsc) to yaad dilata hai ki flash tool me unhe untick karo.

# Sparse option
"Sparse output" default me tick hai. Sparse file khaali jagah skip karti hai, isliye bahut chhoti aur
copy me fast hoti hai. SP Flash Tool, UMT aur fastboot sab ise samajhte hain. Untick tabhi karo jab
tool ko raw (full-size) image chahiye.""")),

    # ------------------------------------------------------------------ 7
    ("step4", ("Step 4: Build and verify", "Step 4: Build aur verify"), (
"""# What you do
Click "Build super.img". You will see two stages with a progress bar:
- "Building super.img..." - the file is being written.
- "Verifying every byte..." - the file is being checked.
You can click Cancel at any time. Cancelling leaves no half-written file behind.

# What happens behind the scenes, in order
- 1. SuperSafe writes to a temporary file (super.img.new), never directly over anything.
- 2. It writes the partition table (metadata) at the start of the file, in several copies, then copies
     each partition image to its exact position.
- 3. A separate checker, written independently from the writer, opens the new file and:
     - reads the geometry (the "map of the map") and checks both copies,
     - reads every copy of the partition table and validates it with the same rules Android uses at boot,
     - checks that no two partitions overlap and nothing goes outside super,
     - compares EVERY BYTE of every partition with the original .img files.
- 4. Only if all of that passes: an existing super.img is renamed to super.img.backup-<date-time>
     (never deleted), and super.img.new is renamed to super.img.
- 5. A report file is written next to it: super.img.report.txt.

# The result
- GREEN "SAFE TO FLASH": the file was built and verified. Click "Open output folder" to see it.
- RED "DO NOT FLASH": something failed. The reason is shown. Nothing was replaced.

# The report file
super.img.report.txt contains the date, firmware, region, the full layout, every safety check, the
SHA-256 fingerprint of super.img, and the equivalent Google lpmake command. Keep it: it is proof of what
you flashed.""",
"""# Aapko kya karna hai
"super.img banao" dabao. Progress bar ke saath do stages dikhenge:
- "super.img ban raha hai..." - file likhi ja rahi hai.
- "Har byte verify ho raha hai..." - file check ho rahi hai.
Kabhi bhi Cancel daba sakte ho. Cancel karne se koi adhoori file nahi bachti.

# Peeche kya hota hai, kram se
- 1. SuperSafe ek temporary file (super.img.new) me likhta hai, kisi file ke upar seedha nahi.
- 2. File ke shuru me partition table (metadata) kai copies me likhta hai, phir har partition image ko
     uski exact jagah par copy karta hai.
- 3. Ek alag checker, jo writer se alag likha gaya hai, nayi file kholta hai aur:
     - geometry ("map ka map") padhta hai aur dono copies check karta hai,
     - partition table ki har copy padh kar unhi rules se check karta hai jo Android boot ke waqt use karta hai,
     - check karta hai ki koi do partitions overlap na karein aur kuch bhi super ke bahar na jaye,
     - har partition ka HAR BYTE original .img files se compare karta hai.
- 4. Ye sab pass ho tabhi: purana super.img, super.img.backup-<date-time> naam se rakh diya jata hai
     (delete nahi hota), aur super.img.new ka naam super.img ho jata hai.
- 5. Saath me ek report file banti hai: super.img.report.txt.

# Result
- GREEN "FLASH KE LIYE SAFE": file bani aur verify hui. "Output folder kholo" dabao.
- RED "FLASH MAT KARO": kuch fail hua. Wajah dikhai jati hai. Kuch replace nahi hua.

# Report file
super.img.report.txt me date, firmware, region, poora layout, har safety check, super.img ka SHA-256
fingerprint, aur barabar ka Google lpmake command hota hai. Ise sambhal kar rakho: ye saboot hai ki aapne
kya flash kiya.""")),

    # ------------------------------------------------------------------ 8
    ("flash", ("Flashing the result", "Result flash karna"), (
"""# MediaTek phones (SP Flash Tool / UMT and similar)
- Open your flash tool and load the scatter file from the firmware folder.
- super.img is in the same IMAGES folder with the name the scatter expects, so it is picked up automatically.
- UNTICK identity partitions before flashing a customer's phone: nvram, nvdata, nvcfg, proinfo,
  protect1, protect2, persist, otp. These hold the phone's own IMEI and calibration.
- Use the normal download / firmware-upgrade mode your tool recommends.

# Qualcomm phones
- Use your usual tool with the firmware's rawprogram / patch files. Point the super entry to the new super.img.

# fastboot (unlocked bootloader)
- The sparse super.img can be flashed with: fastboot flash super super.img

! SuperSafe builds and verifies the file. It does not flash the phone. The flashing itself is your
  responsibility: always use firmware for the exact model and region.""",
"""# MediaTek phones (SP Flash Tool / UMT jaise tools)
- Flash tool kholo aur firmware folder se scatter file load karo.
- super.img usi IMAGES folder me us naam se hai jo scatter expect karta hai, isliye apne aap load ho jata hai.
- Customer ka phone flash karne se pehle identity partitions UNTICK karo: nvram, nvdata, nvcfg, proinfo,
  protect1, protect2, persist, otp. Inme phone ka apna IMEI aur calibration hota hai.
- Tool jo download / firmware-upgrade mode recommend kare wahi use karo.

# Qualcomm phones
- Apna usual tool firmware ki rawprogram / patch files ke saath use karo. Super entry ko naye super.img par point karo.

# fastboot (unlocked bootloader)
- Sparse super.img aise flash ho sakta hai: fastboot flash super super.img

! SuperSafe file banata aur verify karta hai. Phone flash nahi karta. Flash karna aapki zimmedari hai:
  hamesha exact model aur region ka firmware use karo.""")),

    # ------------------------------------------------------------------ 9
    ("behind", ("How it works inside (simple)", "Andar kaise kaam karta hai (aasan)"), (
"""# What is the "super" partition?
Since Android 10, phones keep system, vendor, product and other parts inside ONE big partition called
"super". Think of super as a big cupboard, and each part (system, vendor ...) as a shelf inside it.
Google calls this "dynamic partitions".

# The partition table (metadata)
At the start of the cupboard there is a label list: "system starts here and is this big, vendor starts
there ...". This list is the metadata. If it is wrong by even one number, the phone cannot find its
shelves and will not boot. That is why SuperSafe is so strict.
- The metadata is stored several times (slots, plus a backup copy) so the phone survives a damaged copy.
- Before the metadata there is the "geometry": a small header that says where the metadata is and how big
  it is. Think of it as the map of the map. It is also stored twice.

# Groups
Shelves are arranged in groups (for example a group for slot A). Each group has a maximum size. All
groups together must fit inside super.

# Where the layout comes from
- Best: the factory partition table (super_meta.<NV>.raw). This is the exact table the phone maker
  built. SuperSafe copies it as-is and only fills in the shelves.
- If there is none: SuperSafe rebuilds the table from the recipe JSON using the same rules as Google's own
  tool, lpmake. This works on most phones but is less certain, so you get an orange warning.

# Sparse vs raw
A raw super.img is as big as the whole super partition (often 8 to 12 GB), mostly empty space. A sparse
image stores only the real data plus notes like "skip 500 MB of zeros here". The phone gets exactly the
same result either way.

# SHA-256 (the fingerprint)
SHA-256 is a fingerprint of a file. If even one byte changes, the fingerprint changes completely.
Android uses it to protect the metadata; SuperSafe checks it, and also prints the fingerprint of your
super.img in the report.

# Byte-by-byte verification
After building, SuperSafe reads the new file back and compares every byte of every partition with the
original .img files. It does this with a separate checker, so a bug in the writer cannot hide itself.

# Built from Google's own design
SuperSafe's code follows Android's open-source code (AOSP): liblp (partition table), libsparse (sparse
format) and lpmake (Google's super.img builder). It uses no third-party or cracked tools. Every update is
automatically compared byte-for-byte with Google's lpmake.""",
"""# "Super" partition kya hai?
Android 10 se phone system, vendor, product aur baaki parts ko EK bade partition me rakhte hain jise
"super" kehte hain. Super ko ek badi almari samjho, aur har part (system, vendor ...) ko uske andar ek
shelf. Google ise "dynamic partitions" kehta hai.

# Partition table (metadata)
Almari ke shuru me ek label list hoti hai: "system yahan se shuru hota hai aur itna bada hai, vendor wahan
se ...". Ye list metadata hai. Ek number bhi galat ho to phone apni shelves dhoondh nahi pata aur boot nahi
hota. Isliye SuperSafe itna strict hai.
- Metadata kai baar store hota hai (slots, aur ek backup copy) taaki ek copy kharab ho to bhi phone chal jaye.
- Metadata se pehle "geometry" hoti hai: ek chhota header jo batata hai metadata kahan hai aur kitna bada
  hai. Ise map ka map samjho. Ye bhi do baar store hoti hai.

# Groups
Shelves groups me hoti hain (jaise slot A ka ek group). Har group ka ek maximum size hota hai. Saare groups
milkar super ke andar fit hone chahiye.

# Layout kahan se aata hai
- Best: factory partition table (super_meta.<NV>.raw). Ye wahi exact table hai jo phone company ne banayi.
  SuperSafe ise waise ka waisa use karta hai aur sirf shelves bharta hai.
- Agar ye na ho: SuperSafe recipe JSON se table dobara banata hai, Google ke apne tool lpmake ke hi rules se.
  Zyada tar phones par chalta hai par thoda kam certain hai, isliye orange warning aati hai.

# Sparse vs raw
Raw super.img poore super partition jitna bada hota hai (aksar 8 se 12 GB), zyada tar khaali jagah. Sparse
image sirf asli data rakhti hai aur note likhti hai jaise "yahan 500 MB zeros skip karo". Phone ke andar
dono ka result bilkul same hota hai.

# SHA-256 (fingerprint)
SHA-256 file ka fingerprint hai. Ek byte bhi badle to fingerprint poora badal jata hai. Android ise metadata
ki hifazat ke liye use karta hai; SuperSafe ise check karta hai, aur report me aapke super.img ka fingerprint
bhi likhta hai.

# Byte-by-byte verification
Build ke baad SuperSafe nayi file dobara padhta hai aur har partition ka har byte original .img files se
compare karta hai. Ye kaam ek alag checker karta hai, taaki writer ki koi galti chhup na sake.

# Google ke design par bana
SuperSafe ka code Android ke open-source code (AOSP) ko follow karta hai: liblp (partition table),
libsparse (sparse format) aur lpmake (Google ka super.img builder). Koi third-party ya cracked tool use
nahi hota. Har update automatically Google ke lpmake se byte-by-byte compare hota hai.""")),

    # ------------------------------------------------------------------ 10
    ("backup", ("Phone backups and IMEI", "Phone backup aur IMEI"), (
"""# What is a readback dump?
A readback dump is a BACKUP read out of one specific phone. It is not official firmware. It contains
that one phone's private partitions: nvram, nvdata, proinfo, persist and similar.

# Why SuperSafe refuses to build from it
- There is no recipe (super_def) in a backup, so the exact layout cannot be confirmed.
- A super.img read from a phone may be incomplete, for example if it was read in the middle of an OTA
  update (you may see "-cow" snapshot partitions). Flashing it can leave a phone unbootable.

! NEVER flash one phone's nvram / nvdata / proinfo / persist onto another phone. It copies the IMEI,
  which is illegal, and it can kill network and calibration.

# What SuperSafe does with a backup folder
It shows what it found in red and orange, explains why, and tells you to use official firmware instead.
If the folder has an existing super.img, it also checks whether that file is incomplete.""",
"""# Readback dump kya hai?
Readback dump ek specific phone se nikala gaya BACKUP hai. Ye official firmware nahi hai. Isme us ek phone
ki private partitions hoti hain: nvram, nvdata, proinfo, persist jaisi.

# SuperSafe isse build kyun nahi karta
- Backup me recipe (super_def) nahi hoti, isliye exact layout confirm nahi ho sakta.
- Phone se nikala super.img adhoora ho sakta hai, jaise agar OTA update ke beech me nikala gaya ho ("-cow"
  snapshot partitions dikh sakti hain). Use flash karne se phone boot nahi hoga.

! Ek phone ki nvram / nvdata / proinfo / persist KABHI dusre phone par flash mat karo. Isse IMEI copy hota
  hai, jo illegal hai, aur network aur calibration kharab ho sakte hain.

# Backup folder ke saath SuperSafe kya karta hai
Jo mila use red aur orange me dikhata hai, wajah batata hai, aur official firmware use karne ko kehta hai.
Folder me pehle se super.img ho to ye bhi check karta hai ki wo adhoora to nahi.""")),

    # ------------------------------------------------------------------ 11
    ("problems", ("Common problems", "Aam problems"), (
"""# "No super_def*.json file was found"
You selected the wrong folder, or this firmware is not extracted yet. Select the folder that has META
and IMAGES. If you only have a .ofp file, extract it first.

# Red: image file is missing
The firmware was not fully extracted, or it came in parts. Extract again with 7-Zip into an empty folder.
For split downloads, keep all parts together and extract the first part.

# Red: filesystem needs more than the file has / image is damaged
The download stopped early or the disk got full while extracting. Free some space and download again.

# Red: JSON and factory table disagree
Files from two different firmware versions or regions are mixed. Extract ONE package into a new folder.

# Red: super size is bigger than the scatter allows
This firmware is for another model or variant. Check the exact model number and download the right one.

# Orange: no factory partition table
The build is still possible. Test the result on one phone before using it on customers' phones.

# "super.img is in use by another program"
A flash tool (or another program) still has the old super.img open. Close the flash tool, then click Build
again. Nothing was changed.

# Not enough disk space
Empty the Recycle Bin, delete old firmware, or move the firmware to a drive with more space.

# The phone still does not boot after flashing
- Check the region (step 2). A wrong region is the most common reason.
- Make sure you flashed every partition the scatter lists, not only super.
- Try a factory reset from recovery after flashing a different region or version.""",
"""# "No super_def*.json file was found"
Galat folder chuna hai, ya firmware abhi extract nahi hua. Wo folder chuno jisme META aur IMAGES hain.
Sirf .ofp file hai to pehle use extract karo.

# Red: image file missing hai
Firmware poora extract nahi hua, ya parts me aaya tha. 7-Zip se khaali folder me dobara extract karo.
Parts wale download me saare parts saath rakho aur pehla part extract karo.

# Red: filesystem ko file se zyada chahiye / image kharab hai
Download beech me ruk gaya ya extract karte waqt disk full ho gayi. Jagah khaali karo aur dobara download karo.

# Red: JSON aur factory table match nahi karte
Do alag firmware versions ya regions ki files mix hain. EK package naye folder me extract karo.

# Red: super size scatter se bada hai
Ye firmware kisi aur model/variant ka hai. Exact model number check karo aur sahi firmware lo.

# Orange: factory partition table nahi mila
Build phir bhi ho sakta hai. Customers ke phone se pehle ek phone par test karo.

# "super.img kisi aur program me khula hai"
Flash tool (ya koi aur program) ne purana super.img khol rakha hai. Flash tool band karo, phir dobara Build
dabao. Kuch bhi change nahi hua.

# Disk me jagah kam hai
Recycle Bin khaali karo, purane firmware delete karo, ya firmware zyada jagah wali drive par rakho.

# Flash ke baad bhi phone boot nahi hota
- Region check karo (step 2). Galat region sabse aam wajah hai.
- Confirm karo ki scatter ki saari partitions flash ki hain, sirf super nahi.
- Alag region ya version flash karne ke baad recovery se factory reset try karo.""")),

    # ------------------------------------------------------------------ 12
    ("words", ("Glossary (word meanings)", "Shabd aur unke matlab"), (
"""- Firmware: the complete software of a phone, as released by the maker.
- super.img: one file that contains system, vendor, product and other partitions joined together.
- Partition: a fixed section of the phone's storage with one job (system, vendor, boot ...).
- Dynamic partitions: Android 10+ design where many partitions live inside the one "super" partition.
- Metadata / partition table: the list that says where each partition starts and how big it is.
- Geometry: a small header before the metadata that says where the metadata is.
- Slot: a copy of the metadata. Phones keep several so one damaged copy is not fatal.
- super_def.<NV>.json: the recipe file in META that lists partitions, sizes and image files.
- super_meta.<NV>.raw: the factory-made partition table in IMAGES. The most reliable layout source.
- NV ID / region: the country version of the firmware (for example 00011011).
- Scatter file: MediaTek's list of partitions and sizes, used by SP Flash Tool.
- rawprogram*.xml: Qualcomm's equivalent of a scatter file.
- Sparse image: a compact image format that skips empty space.
- Raw image: a full-size image, including all empty space.
- erofs / ext4 / f2fs: filesystem types used inside partition images.
- SHA-256: a fingerprint of data. One changed byte gives a totally different fingerprint.
- lpmake: Google's official tool that builds super.img.
- AOSP: Android Open Source Project, Google's public Android source code.
- Readback dump: a backup read from one phone. Not official firmware.
- IMEI: the phone's unique identity number. Copying it to another phone is illegal.
- Bootloop: the phone restarts again and again and never reaches the home screen.
- OTA: an over-the-air (internet) software update.""",
"""- Firmware: phone ka poora software, jaise company release karti hai.
- super.img: ek file jisme system, vendor, product aur baaki partitions jud kar hote hain.
- Partition: phone ki storage ka ek fixed hissa jiska ek kaam hai (system, vendor, boot ...).
- Dynamic partitions: Android 10+ ka design jisme kai partitions ek "super" partition ke andar rehte hain.
- Metadata / partition table: list jo batati hai har partition kahan shuru hota hai aur kitna bada hai.
- Geometry: metadata se pehle chhota header jo batata hai metadata kahan hai.
- Slot: metadata ki ek copy. Phone kai copies rakhta hai taaki ek kharab copy se nuksaan na ho.
- super_def.<NV>.json: META ki recipe file jo partitions, sizes aur image files batati hai.
- super_meta.<NV>.raw: IMAGES me factory ki banayi partition table. Sabse bharosemand layout source.
- NV ID / region: firmware ka desh wala version (jaise 00011011).
- Scatter file: MediaTek ki partitions aur sizes ki list, SP Flash Tool use karta hai.
- rawprogram*.xml: Qualcomm ki scatter jaisi file.
- Sparse image: compact image format jo khaali jagah skip karta hai.
- Raw image: full-size image, khaali jagah samet.
- erofs / ext4 / f2fs: partition images ke andar ke filesystem types.
- SHA-256: data ka fingerprint. Ek byte badle to fingerprint poora alag ho jata hai.
- lpmake: Google ka official tool jo super.img banata hai.
- AOSP: Android Open Source Project, Google ka public Android source code.
- Readback dump: ek phone se nikala gaya backup. Official firmware nahi.
- IMEI: phone ka unique identity number. Dusre phone me copy karna illegal hai.
- Bootloop: phone baar baar restart hota hai aur home screen tak nahi pahunchta.
- OTA: internet se aane wala software update.""")),

    # ------------------------------------------------------------------ 13
    ("privacy", ("Privacy and safety", "Privacy aur safety"), (
"""- Works fully offline. SuperSafe makes no internet connections and collects no data or telemetry.
- Needs no administrator rights and installs nothing.
- Never modifies your firmware files. It only reads them.
- Never overwrites an existing super.img: the old one is kept as super.img.backup-<date-time>.
- Writes to a temporary file first, and gives it the final name only after full verification.
- Never follows paths in the JSON that point outside the firmware folder.
- Open source (Apache 2.0): anyone can read the code and check what it does.""",
"""- Poori tarah offline chalta hai. SuperSafe koi internet connection nahi banata aur koi data/telemetry nahi leta.
- Admin rights nahi chahiye aur kuch install nahi karta.
- Aapki firmware files kabhi change nahi karta. Sirf padhta hai.
- Pehle se maujood super.img ke upar kabhi nahi likhta: purana super.img.backup-<date-time> naam se rakha jata hai.
- Pehle temporary file me likhta hai, aur poora verify hone ke baad hi final naam deta hai.
- JSON ke wo paths kabhi follow nahi karta jo firmware folder ke bahar jaate hain.
- Open source (Apache 2.0): koi bhi code padh kar check kar sakta hai ki ye kya karta hai.""")),

    # ------------------------------------------------------------------ 14
    ("about", ("About", "About"), (
f"""# SuperSafe v{__version__}
A free, safe, verified super.img builder for OPPO / realme / OnePlus firmware.

# Developed by {DEVELOPER}

Source code, updates and issue reports:
{REPO_URL}

License: Apache License 2.0. Contains a Python port of AOSP liblp / libsparse / lpmake (Apache 2.0).

! SuperSafe is provided free and "as is", without warranty. Always check the model and region before
  flashing a customer's phone.

If SuperSafe helped you, share it with other technicians, and report which phone models it worked on.
That helps everyone.""",
f"""# SuperSafe v{__version__}
OPPO / realme / OnePlus firmware ke liye free, safe, verified super.img builder.

# Developed by {DEVELOPER}

Source code, updates aur problem report karne ke liye:
{REPO_URL}

License: Apache License 2.0. Isme AOSP liblp / libsparse / lpmake ka Python port hai (Apache 2.0).

! SuperSafe free aur "as is" diya gaya hai, bina warranty ke. Customer ka phone flash karne se pehle
  hamesha model aur region check karo.

SuperSafe se madad mili ho to dusre technicians ke saath share karo, aur batao kaunse phone models par
chala. Isse sabki madad hoti hai.""")),
]


def blocks(body: str) -> list[tuple[str, str]]:
    """Split a body into (kind, text) blocks; wrapped lines are joined into one paragraph.

    kinds: h (heading), bullet, sub (nested bullet), warn, code ("| " lines), text, blank
    """
    out: list[tuple[str, str]] = []
    for raw in body.split("\n"):
        line = raw.strip()
        if not line:
            out.append(("blank", ""))
        elif raw.startswith("| "):
            out.append(("code", raw[2:]))
        elif line.startswith("# "):
            out.append(("h", line[2:]))
        elif line.startswith("! "):
            out.append(("warn", line[2:]))
        elif line.startswith("- "):
            out.append(("sub" if raw.startswith(" ") else "bullet", line[2:]))
        elif out and (out[-1][0] == "text" or
                      (raw.startswith(" ") and out[-1][0] in ("bullet", "sub", "warn"))):
            out[-1] = (out[-1][0], out[-1][1] + " " + line)
        else:
            out.append(("text", line))
    return out


def topic(key: str, lang: str) -> tuple[str, str]:
    """Return (title, body) of a topic in the given language ('en' or 'hi')."""
    i = 1 if lang == "hi" else 0
    for k, titles, bodies in TOPICS:
        if k == key:
            return titles[i], bodies[i]
    raise KeyError(key)
