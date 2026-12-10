# SuperSafe: a safe, verified super.img builder (free)

SuperSafe builds the `super.img` that newer OPPO / realme / OnePlus firmware leaves out (the
"super.img missing" problem). It is free, open source and works offline. It refuses to build
anything that could damage a customer's phone.

**Developed by Taha Shaikh.**

A full beginner guide (what it does, every step, and what happens behind the scenes, in English and
Hinglish) is built into the app: click **? Guide / Help** at the top right.

![SuperSafe main window: all safety checks passed, ready to build](docs/images/checks.png)

## Download

Download **SuperSafe.exe** from the [latest release](https://github.com/ShaikhTaha/SuperSafe/releases/latest).
Nothing to install, no admin rights needed, works offline.

### "Windows protected your PC" warning

It is common to see this blue warning the first time you run SuperSafe. Windows SmartScreen shows it for
new apps that are not code-signed. It does not mean the file is harmful: SuperSafe is open source and
the EXE is built by GitHub Actions from the public code.

To run it:

1. Click **More info** (the small link under the message).

   ![Windows protected your PC: click More info](docs/images/warning-1.png)

2. Click **Run anyway**.

   ![After More info: click Run anyway](docs/images/warning-2.png)

You only need to do this once for each new version.

To check the download, compare its SHA-256 with the one shown on the release page. In PowerShell:
`Get-FileHash SuperSafe.exe`

## Screenshots

*Made with a small demo firmware.*

| All checks passed, ready to build | Built and verified: SAFE TO FLASH |
|---|---|
| ![Safety checks passed](docs/images/checks.png) | ![SAFE TO FLASH after byte-by-byte verification](docs/images/safe-to-flash.png) |
| **Broken firmware is blocked, with a "How to fix" line** | **Built-in beginner guide (English and Hinglish)** |
| ![Red problems block the build](docs/images/blocked.png) | ![In-app guide](docs/images/guide.png) |

## How to use

1. Extract the firmware. You need the folder that contains `META` and `IMAGES`.
2. Open `SuperSafe.exe` and click **Select folder...**.
3. Pick the **region (NV)** of the phone you are repairing (for example `IN` for India).
4. Read the safety checks:
   - red ✖ = blocked; fix the problem first
   - orange ⚠ = read it and tick "I have read the warnings"
   - green ✔ = fine
5. Click **Build super.img**. The tool builds the file, then **re-reads and verifies every byte**.
   The file is safe to flash only when you see **SAFE TO FLASH**.
6. Load the scatter file in your flash tool. `super.img` is saved in the `IMAGES` folder, next to
   the scatter, so the flash tool picks it up automatically.

Click **Hinglish** (top right) to switch language.

## Beta: tested phones

SuperSafe is in **beta**. Please report every phone you try, good or bad. It takes 2 minutes:
**[Report a test result](https://github.com/ShaikhTaha/SuperSafe/issues/new?template=1-tested.yml)** ·
**[Report a problem](https://github.com/ShaikhTaha/SuperSafe/issues/new?template=2-problem.yml)**
(needs a free GitHub account). Never post IMEI numbers or customer details.

| Model | Firmware | Region | Chipset | Flash tool | Result | Reported by |
|---|---|---|---|---|---|---|
| *No reports yet. Be the first!* | | | | | | |

## What it checks before building

| Check | Why |
|---|---|
| Factory partition table (`super_meta.<nv>.raw`) valid (SHA-256) | Uses the phone maker's exact layout |
| JSON agrees with the factory table | Catches mixed regions or firmware |
| Every partition has its image file | A missing image means the phone will not boot |
| Images are complete (filesystem size vs file size, sparse structure) | Catches broken or partial downloads |
| Image fits its partition, 4096-byte aligned | The same rules Google's lpmake enforces |
| Group and super size limits | The same rules Google's lpmake enforces |
| Super size vs scatter / rawprogram | Catches firmware for a different model |
| Free disk space, existing `super.img` | An existing file is kept as a backup, never overwritten |
| Phone backups (readback dumps) | A folder holding one phone's `nvram`, `nvdata`, `proinfo` and similar files is flagged. Flashing those onto another phone copies its IMEI (illegal) and can kill the network |
| An existing `super.img` taken from a phone | Blocked if it was read in the middle of an OTA update (snapshot `-cow` partitions) or if a filesystem is bigger than its partition, because the data is incomplete |

## What it checks after building

The verifier has its own independent reader, separate from the writer. It checks:

- the geometry, both copies, with SHA-256 checksums
- every metadata copy (all slots, primary and backup), with the same validation rules Android uses at boot
- no partitions overlap and every extent stays inside super
- every byte of every partition image, compared against the source files

It also writes `super.img.report.txt`, which contains the layout, all checks, the SHA-256 of the
output, and the equivalent Google `lpmake` command.

## Safety by design

- It never modifies the firmware folder's files. The output is written to a temporary file and
  renamed only after it has been fully written and verified.
- It never follows JSON paths that point outside the firmware folder.
- It makes no network connections and collects no telemetry. It does not need administrator rights.

## Command line

```
SuperSafe.exe <firmware folder> --check              (checks only)
SuperSafe.exe <firmware folder> --nv 00011011        (build)
              [--out FILE] [--raw] [--yes] [--hinglish]
```
`--yes` confirms orange warnings. Nothing can override a red blocker.

## Building from source

```
python -m venv .venv
.venv\Scripts\pip install pyinstaller
.venv\Scripts\python -m PyInstaller --onefile --windowed --name SuperSafe run_supersafe.py
python tests\test_all.py
```

## License

Apache License 2.0. Contains a Python port of AOSP liblp / libsparse / lpmake (Apache 2.0); see NOTICE.
