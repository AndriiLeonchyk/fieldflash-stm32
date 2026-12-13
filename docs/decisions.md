# Key decisions

Each decision is recorded together with its reason and the rejected options — so that six months later it is clear not only "what" but also "why".

## Microcontroller: STM32F405RGT6, LQFP64

- **Need:** act as a USB device for the PC (`INBOX` drive) and as a USB host for the drone (DFU, ArduPilot bootloader) at the same time.
- **Why the F405:** it has two independent USB OTG controllers — FS (PA11/PA12) and HS with an embedded FS PHY (PB14/PB15). 192 KB of RAM is enough for USB buffers, LittleFS and cryptography. It is the same F4 family used in many flight controllers.
- **Why LQFP64 rather than QFN:** the pins are visible and can be inspected and reworked by hand.
- **Rejected:** STM32F103 (USB device only, 20 KB RAM); a separate USB host controller (an extra chip).

## Storage: W25Q512, 64 MB, SOIC-16, no microSD

- A card can be lost or swapped; on-board flash is part of the device.
- Layout: ~8 MB as a FAT drive for USB (`INBOX`, `REPORT.TXT`), the rest as LittleFS for verified profiles.
- Note: capacities above 16 MB require 4-byte addressing — handled in the driver.

## Power: LiPo 1S 500 mAh + IP5306 + 3.3 V LDO

- The IP5306 charges the battery from USB and outputs 5 V — the VBUS voltage for the drone.
- The IP5306 has no 3.3 V output, so the logic uses a separate LDO (ME6211 or AP2112K-3.3).
- **Battery life estimate:** ~7 mAh per flash → 500 / 7 ≈ 70 in theory; with a margin for cold and ageing, 50–60 flashes per charge.
- The VBUS line to the drone has a current-limited switch: a short circuit in the cable must not shut down the whole device.
- The switch must also block reverse current: a drone powered from its own battery can drive 5 V back into VBUS.

**Known risk — IP5306 light-load shutdown.** Per the datasheet, the IP5306 turns its 5 V output off when the load stays below ~45 mA for 32 s. While the operator is browsing the menu, the device may draw less than that and lose power. Options under evaluation:

| Option | Trade-off |
| --- | --- |
| IP5306 I2C variant | auto-shutdown can be disabled over I2C; one more bus device |
| A different charger / power-path IC with a 3.3 V rail | removes the problem and the 5 V → 3.3 V LDO loss; new part to qualify |
| Periodic keep-alive load | simple, but wastes battery — rejected |

## User interface: 0.96" OLED + rotary encoder with button

- A touchscreen does not work in gloves; an encoder does.
- An OLED has high contrast and is readable outdoors.

## Board: 2 layers, FR-4, 1.6 mm, ~45×75 mm

- Top layer for components and signals, bottom layer a solid ground plane.
- For USB 2.0 Full Speed (12 Mbit/s) and short traces, two layers with a solid ground plane are enough; four layers would raise the cost with no noticeable benefit.
- A true 90 Ω differential pair on 1.6 mm FR-4 with two layers needs traces of roughly 0.8–1 mm — too wide for 0.5 mm-pitch LQFP pins and USB-C pads. At 12 Mbit/s and a few centimetres of trace the line is electrically short, so the pairs are kept short, length-matched, via-free and flanked by coplanar ground instead. A 4-layer board would be required for USB High Speed.

## No radio

- The phone is needed for other tasks in the field.
- Wi-Fi/Bluetooth emit RF — the device could be detected.
- Fewer interfaces mean a smaller attack surface.
