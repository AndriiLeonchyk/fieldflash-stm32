**English** | [Українська](package-format.ua.md)

# Package format, version 1

The contract between the [Python tool](../tools/README.md), which writes these files, and the device firmware, which reads them. The firmware part is not written yet; the rules below are what it has to do. Reference files for its tests are in [`tools/tests/vectors/`](../tools/tests/vectors/).

## Why it looks like this

- **The signature covers a small header; the header holds a hash of every data section.** The device checks about 1 KB in RAM, then reads up to 3 MB of data as a stream. It trusts nothing before the signature passes.
- **Ed25519 and SHA-512.** Ed25519 uses SHA-512 inside, so one hash function does both jobs. The C library [Monocypher](https://monocypher.org/) offers both in its optional `monocypher-ed25519` files. The signature is plain Ed25519 (RFC 8032), not Ed25519ph.
- **No JSON, HEX or compression on the device.** The tool unpacks `.apj`, `.hex` and `.param` on the PC, so the code that reads untrusted text never runs on the device.
- **The file type is inside the signed part.** A signed time file can never pass as a profile.

## File layout

All numbers are little-endian. Reserved fields are zero, and a file with anything else in them is rejected.

```
header (signed): common part | body | section table
signature: 64 bytes, over the whole header
sections: back to back, in table order, up to the end of the file
```

**Common part, 32 bytes**

| Offset | Size | Field |
| --- | --- | --- |
| 0 | 8 | magic `46 46 50 4B 47 1A 0D 0A` (`FFPKG`, 0x1A, CR, LF) |
| 8 | 2 | format version, 1 |
| 10 | 2 | file type: 1 profile, 2 time, 3 reserved for the programmer's own firmware |
| 12 | 4 | header length: 32 + body + 80 × number of sections |
| 16 | 4 | file length, at most 3 MiB |
| 20 | 2 | number of sections: 1–16 in a profile, 0 in a time file |
| 22 | 2 | reserved |
| 24 | 8 | key id: first 8 bytes of SHA-512 of the 32-byte public key |

**Profile body, 192 bytes, at offset 32.** Texts are printable ASCII, padded with zeros, with at least one zero at the end.

| Offset | Size | Field |
| --- | --- | --- |
| 32 | 32 | profile id: `a-z 0-9 - _`, starts with a letter or digit, never changes between versions |
| 64 | 32 | name shown in the menu, not blank |
| 96 | 32 | firmware version as text, may be empty |
| 128 | 4 | profile version, 1 to 99,999,999 |
| 132 | 2 | method: 0 parameters only (MAVLink), 1 ArduPilot bootloader, 2 USB DFU, 5 SWD; 3 (ESC) and 4 (ExpressLRS) are reserved |
| 134 | 2 | vehicle: 0 none, 1 copter, 2 plane, 3 rover |
| 136 | 4 | flags: bit 0 — erase the whole flash of the target first; any other bit set — reject |
| 140 | 4 | flash size of the target, KB, at most 4096; 0 if it does not apply |
| 144 | 2 | STM32 DEV_ID (12 bits), 0 if unknown |
| 146 | 2 | number of board ids, 0–8 |
| 148 | 32 | eight ArduPilot board ids, 4 bytes each; no zeros or repeats among the used ones, the unused ones are 0 |
| 180 | 32 | target name, for example a Betaflight target; no spaces at the ends |
| 212 | 12 | reserved |

**Time body, 16 bytes, at offset 32:** Unix time in seconds, UTC (8 bytes, from 1 to 0xFFFFFFFF), then 8 reserved bytes.

**Section table entry, 80 bytes.** Firmware sections come first, then at most one parameter section.

| Offset | Size | Field |
| --- | --- | --- |
| 0 | 4 | type: 1 firmware image, 2 parameters |
| 4 | 4 | offset from the start of the file |
| 8 | 4 | length: not 0, a multiple of 4 |
| 12 | 4 | load address; 0 for the ArduPilot bootloader and for parameters |
| 16 | 64 | SHA-512 of the section |

A parameter record is 20 bytes: name (16 bytes, padded with zeros, no zero when all 16 are used) and value (32-bit float). At most 4096 records, so the section length is a multiple of 20. A name is a capital letter followed by `A-Z 0-9 _`; names do not repeat; NaN and infinity are rejected.

## What each method requires

| Method | Must have | Must not have |
| --- | --- | --- |
| ArduPilot bootloader | vehicle, board id, one image; parameters are optional | load address, flash size, DEV_ID, target name, full erase |
| parameters only | vehicle, parameters; board ids are optional | firmware and everything above |
| USB DFU | flash size, target name, images; DEV_ID is optional | vehicle, board ids, parameters |
| SWD | flash size, DEV_ID, images; target name is optional | vehicle, board ids, parameters |

DFU and SWD images are aligned to 4 bytes, sorted by address, do not overlap and lie in the main flash: 0x08000000 up to the flash size. With full erase the first image must start at 0x08000000, or the target would be left without a start-up code. **Option bytes can never be in a package**: a wrong write there can lock a chip for good.

## What the device does with a file

1. Check the magic, format version, type, number of sections and lengths. The header is at most 32 + 192 + 16 × 80 = 1504 bytes.
2. Compare the key id, then verify the signature over the header.
3. Check the fields and the section table: the first section starts right after the signature, each next one right after the previous one, and the last one ends at the end of the file.
4. Read the sections and compare their SHA-512.
5. **Profile:** compare the version with the highest one ever accepted for this profile id. Higher — accept. Equal with the same header — nothing to do. Equal with a different header, or lower — reject.
6. **Time file:** reject a time that is not later than the last one accepted or is earlier than the build time of the firmware.
7. Check the signature and the sections again right before flashing.

**Erasing.** Two images may share a flash sector, so the device first erases every sector it needs, each one once, and only then writes. Without the full erase flag only the flash sectors touched by the images are erased. In Betaflight builds for the STM32F405 the sector at 0x08004000 holds the saved settings and the image leaves it out, so such a profile keeps them. A jump between firmware versions usually needs a full erase.

**Way out of a mistake.** A version number or a time that is wrong and too high blocks every correct file after it. For a version, the administrator can issue the profile under a new id. For the time, the "erase all profiles" menu item also forgets the last accepted time and the versions. The tool shows the time before signing it.

After a successful import the device deletes the file from `INBOX`, so the next `TIME.SIG` can be written under the same name.

## Known limits

- **DFU does not name the board.** The built-in STM32 bootloader reports the chip's flash layout, not the flight controller model. The target name must be compared before entering DFU, by asking the running Betaflight or INAV; when the firmware does not respond, the operator has to confirm the name on the screen.
- **Betaflight and INAV settings are not supported yet**, only the firmware. Their settings are not `.param` files.
- **ArduPilot firmware with an external flash part is rejected** for now.
- **Erasing all profiles also erases the memory of their versions.** After that, and on a new device, an old signed package is accepted.
- **A time file proves who wrote it, not when it is used.** The clock is late by the time between writing the file and reading it. A later file that was kept back can still set the clock to its own, wrong time.
- **Parameters that are not in the package keep their old values** on the vehicle: there is no "reset to defaults first" flag yet. It can be added as a new flag bit.
- **Packages are signed, not encrypted:** anyone who has the file can read the firmware and parameters.
- **One key per firmware build.** Replacing a lost or stolen key means updating every device.
