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

- ~8 MB of flash — a FAT drive for USB: the `INBOX` folder and the `REPORT.TXT` file.
- The rest — LittleFS for verified profiles and the log.

## Updating the programmer itself

1. First time — ST-Link through the SWD pads on the board.
2. After that — the STM32 built-in USB DFU (menu item "Update firmware").
3. After flashing, read-out protection RDP level 1 is enabled.
