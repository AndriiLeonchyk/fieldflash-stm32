# STM32 firmware

Language: C. Target microcontroller: STM32F405RGT6.

## Structure

| Folder | Contents | Hardware-dependent |
| --- | --- | --- |
| [`core/`](core/) | flashing protocols (ArduPilot bootloader, DFU, SWD, ESC, MAVLink), profiles, signature verification, log, flashing state machine | no |
| [`platform/`](platform/) | STM32 initialization, USB device and USB host, SPI flash, display, encoder, power | yes |
| [`tests/`](tests/) | host tests for `core/` on a PC | no |

**Why this split.** The logic in `core/` knows nothing about STM32 registers and talks to the hardware through small interfaces. That makes it testable on a PC — fast and without a board — while `platform/` stays a thin layer that is easy to port to another microcontroller.

## Storage

- ~4 MB of flash — a FAT drive for USB: the `INBOX` folder and the `REPORT.TXT` file. It only has to hold one package (up to ~2 MB) while it is being checked.
- The rest — LittleFS for verified profiles, the log and the highest accepted version of each profile (rollback protection).

## Power behaviour

- After a few minutes without input: screen off, MCU in Stop mode; the encoder (turn or press) wakes it through EXTI.
- Low battery: a warning on the screen, no new flash is started, then sleep. The slide switch turns the device fully off.
- The 5 V boost and the VBUS switch are enabled only while a target is being flashed.

## Updating the programmer itself

1. First time — ST-Link through the SWD pads on the board.
2. After that — the STM32 built-in USB DFU (menu item "Update firmware").
3. After flashing, read-out protection RDP level 1 is enabled.
