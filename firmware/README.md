**English** | [Українська](README.ua.md)

# STM32 firmware

Language: C. Target microcontroller: STM32F405RGT6.

## Structure

| Folder | Contents | Hardware-dependent |
| --- | --- | --- |
| [`core/`](core/) | flashing protocols (ArduPilot bootloader, DFU, SWD, ESC, MAVLink), profiles, signature verification, log, flashing state machine | no |
| [`platform/`](platform/) | STM32 initialization, USB device and USB host, SPI flash, display, encoder, power | yes |
| [`tests/`](tests/) | host tests for `core/` on a PC | no |
| [`cubemx/`](cubemx/) | STM32CubeMX project: pinout and clocks checked by CubeMX | yes |

**Why this split.** The logic in `core/` knows nothing about STM32 registers and talks to the hardware through small interfaces. That makes it testable on a PC — fast and without a board — while `platform/` stays a thin layer that is easy to port to another microcontroller.

## Storage

- ~4 MB of flash — a FAT drive for USB: the `INBOX` folder and the `REPORT.TXT` file. It only has to hold one package (~2 MB in practice, 3 MiB at most) while it is being checked.
- The rest — LittleFS for verified profiles, the log and the highest accepted version of each profile (rollback protection).

## Power behaviour

- After a few minutes without input: screen off, MCU in Stop mode; the encoder (turn or press) wakes it through EXTI.
- Low battery: a warning on the screen, no new flash is started, then sleep. The slide switch turns the device fully off.
- The 5 V boost and the VBUS switch are enabled only while a target is being flashed.

## Updating the programmer itself

1. First time — ST-Link through the SWD pads on the board; then read-out protection RDP level 1 is enabled.
2. Stage 1 — over USB with STM32CubeProgrammer on the administrator's PC: enter DFU mode (menu item "Update firmware", or hold the BOOT0 button while switching on), set RDP to level 0 (this erases the internal flash; profiles in the external flash stay), write the new firmware, set RDP to level 1 again.
3. Stage 2 — own bootloader: a signed update is copied into `INBOX` like a profile; the bootloader checks the signature and writes the new firmware itself, with no PC tools and without lowering RDP.

Why it is done this way, and why RDP level 2 is not used yet, is explained in [docs/decisions.md](../docs/decisions.md#protecting-the-programmer-and-updating-its-firmware).

## Erasing profiles

- Menu item "Erase all profiles", confirmed by a long press: erases the external SPI flash (profiles, log, `INBOX`). The file system headers go first, so the profiles disappear at once; the rest of the chip is erased with a progress bar.
- Stage 2: profiles are encrypted with a per-device key kept in the MCU, so erasing that key makes the data unreadable in under a second.
