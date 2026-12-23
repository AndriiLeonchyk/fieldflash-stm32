**English** | [Українська](README.ua.md)

# Python profile tool

`fieldflash_pkg` builds and signs `.pkg` profile packages on the administrator's PC.

## What is in a `.pkg` package

| Part | What it is |
| --- | --- |
| Description | profile id, name, version number, compatible boards and vehicle type |
| Firmware | the image from an `.apj` (ArduPilot), `.hex` or `.bin` file |
| Parameters | the values from a `.param` file |
| Signature | Ed25519; covers the description and, through hashes, all the data |

The exact layout and the checks the device makes are in [docs/package-format.md](../docs/package-format.md).

## Installing

Python 3.11 or newer. In the `tools` folder (Windows PowerShell):

```powershell
python -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Using it

All commands run in the `tools` folder.

**1. Create the keys, once.** The tool asks for a password of at least 12 characters.

```powershell
python -m fieldflash_pkg keygen ..\keys
```

The `keys` folder is ignored by git, but a folder outside the repository is safer still.

| File | What to do with it |
| --- | --- |
| `admin.key` | the private key, encrypted with the password (scrypt, AES-256-GCM) and readable only by your Windows account; keep a backup of the file and the password offline, never share it |
| `admin.pub` | the public key, for checking packages |
| `public_key.h` | the same public key for the device firmware |

**2. Describe the profile** in a text file, for example `copter.toml`. File names are relative to it.

```toml
[profile]
id = "copter-7in"              # never changes between versions
name = "Copter 7 inch"         # shown in the menu, ASCII only
version = 3                    # must grow with every release
firmware_version = "4.6.0"
method = "ardupilot"           # ardupilot, dfu, swd or params
vehicle = "copter"             # copter, plane or rover

[firmware]
file = "arducopter.apj"        # the board id is taken from this file

[parameters]
file = "copter.param"
```

For Betaflight or INAV:

```toml
[profile]
id = "fpv-7in"
name = "FPV 7 inch"
version = 1
method = "dfu"

[target]
name = "SPEEDYBEEF405V3"       # the target name of the firmware
flash_kb = 1024

[firmware]
file = "betaflight.hex"        # a .bin file also needs address = 0x08000000
full_erase = true              # true also wipes the saved settings, false keeps them
```

`method = "swd"` needs `mcu_id` (the STM32 DEV_ID, for example `0x413`) in `[target]` instead of the name. `method = "params"` takes `[parameters]` without `[firmware]`.

**3. Build, check and copy** the package into the device's `INBOX` folder.

```powershell
python -m fieldflash_pkg build copter.toml -k ..\keys\admin.key
python -m fieldflash_pkg verify copter-7in-3.pkg -p ..\keys\admin.pub
```

**4. Set the clock.** Write the time file straight into `INBOX` and eject the drive at once: the clock is late by the time in between. The PC's own clock must be right.

```powershell
python -m fieldflash_pkg time -k ..\keys\admin.key -o E:\INBOX\TIME.SIG
```

## What the tool refuses

- firmware for a board id that is not in `board_ids` (when you list them yourself) or, when the image names its vehicle type, for another vehicle;
- data outside the main flash, damaged or overlapping `.hex` records;
- whole-number parameters that a 32-bit float cannot hold exactly, and repeated or malformed ones;
- unknown keys in the manifest, so a typing error is not silently ignored;
- a full erase with an image that does not start at the beginning of the flash.

It warns when `board_ids` allows the firmware on boards it was not built for, and about parameters that look like the calibration of one particular vehicle (compass offsets, accelerometer scale). The list of such parameters is not complete, so check the `.param` file yourself.

**Versions.** The device keeps the highest version it has accepted for each profile and rejects older packages, so an old signed package cannot be slipped back in. The exception is a new device or one whose profiles were all erased: it has no versions to compare with. To roll back on purpose, sign the older firmware again with a new, higher version number.

Private keys are never stored in this repository — `*.pem`, `*.key` and the `keys/` folder are in `.gitignore`, and so are `*.pkg`, `*.sig`, `*.apj` and `*.param`: they hold the unit's firmware and settings.

## Tests

```powershell
python -m unittest
```

The signed files in `tests/vectors/` use the published test key of RFC 8032. Its private half is known to everyone, so it must never get into a real device; the tool refuses to sign with it.

The tests use small artificial firmware files. The tool has not been tried with real ArduPilot or Betaflight releases yet.
