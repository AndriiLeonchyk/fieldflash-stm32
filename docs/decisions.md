# Key decisions

Each decision is recorded together with its reason and the rejected options — so that six months later it is clear not only "what" but also "why".

## Microcontroller: STM32F405RGT6, LQFP64

- **Need:** act as a USB device for the PC (`INBOX` drive) and as a USB host for the drone (DFU, ArduPilot bootloader) at the same time.
- **Why the F405:** it has two independent USB OTG controllers — FS (PA11/PA12) and HS with an embedded FS PHY (PB14/PB15). 192 KB of RAM is enough for USB buffers, LittleFS and cryptography. It is the same F4 family used in many flight controllers.
- **Why LQFP64 rather than QFN:** the pins are visible and can be inspected and reworked by hand.
- **Rejected:** STM32F103 (USB device only, 20 KB RAM); a separate USB host controller (an extra chip).

## Storage: W25Q256 or W25Q512, SOIC-16 footprint, no microSD

- A card can be lost or swapped; on-board flash is part of the device.
- **Footprint first, capacity later.** The SOIC-16 (300 mil) footprint fits both the W25Q256 (32 MB) and the W25Q512 (64 MB). The W25Q256 costs two to three times less and is easier to find in Ukraine; the capacity can be chosen at purchase time without changing the board.
- Layout: ~4 MB as a FAT drive for USB (`INBOX`, `REPORT.TXT`) — it only holds one package while it is checked — and the rest as LittleFS for verified profiles.
- Note: capacities above 16 MB require 4-byte addressing — handled in the driver.

## Power: LiPo 1S 500 mAh, discrete charger + boost + LDO

```
USB 5 V ──► TP4056 charger ──► LiPo 1S
   │                              │
   └─► Schottky ─┐        AO3401 (load sharing)
                 ▼                │
               VSYS ◄─────────────┘   3.0–5 V
                 ├─► ME6211 LDO ──► 3.3 V logic (always on)
                 └─► MT3608 boost (EN from MCU) ──► 5 V ──► VBUS switch ──► drone
```

| Block | Part | Package | Role |
| --- | --- | --- | --- |
| Charger | TP4056 | SOP-8 | linear Li-ion charger, 4.2 V, current set by RPROG |
| Load sharing | AO3401 P-MOSFET + SS34 Schottky | SOT-23, SMA | USB powers the system while the battery charges; the battery takes over when USB is unplugged |
| 3.3 V rail | ME6211C33 | SOT-23-5 | LDO for the MCU, flash, OLED |
| 5 V rail | MT3608 + inductor + SS34 | SOT-23-6 | boost converter for the drone's VBUS, enabled by the MCU only while flashing |

**Why this replaced the IP5306.** The IP5306 turns its 5 V output off when the load stays below ~45 mA for 32 s, so the device could lose power while the operator browses the menu. The I2C variant that can disable this was not found in Ukrainian shops, and holding the load above the threshold wastes the battery. The discrete chain has no auto-shutdown and every part in it is sold in Ukraine by several sellers (December 2026: TP4056 ~12–15 UAH, MT3608 ~4–24 UAH, ME6211 ~7.5–10.5 UAH, AO3401 ~1–15 UAH, SS34 ~2–5 UAH).

**Side benefits.**

- The 5 V boost runs only while a target is being flashed; in the menu the device draws only the 3.3 V logic. The IP5306 kept its 5 V boost running all the time.
- The 3.3 V LDO is fed from VSYS (3.0–5 V) rather than from 5 V, so it no longer burns a third of the energy dropping 5 V to 3.3 V.

**Calculations (from datasheets; to be confirmed by measurement).**

- **Charge current:** RPROG = 5 kΩ → 250 mA (0.5 C for 500 mAh), per the TP4056 table. Lower current is kinder to the cell in the cold.
- **5 V output:** MT3608 reference 0.6 V; R1 = 73.2 kΩ, R2 = 10 kΩ → 0.6 × (1 + 73.2 / 10) ≈ 5.0 V.
- **Boost input current:** for 5 V × 0.5 A to the drone at VBAT = 3.4 V and ~85 % efficiency, I_in ≈ 2.5 W / (3.4 V × 0.85) ≈ 0.87 A — well below the MT3608 switch limit (4 A in the Aerosemi datasheet; some revisions state 2 A).
- **3.3 V headroom:** ME6211 dropout is 110–280 mV at 100 mA depending on the datasheet revision, so the 3.3 V rail holds down to VBAT ≈ 3.45–3.6 V. Below that the firmware reports a low battery and shuts down.
- **Battery life estimate:** ~7 mAh per flash → 500 / 7 ≈ 70 in theory; with a margin for cold and ageing, 50–60 flashes per charge.

**Points to handle in the schematic.**

- A simple boost has no output disconnect: with EN low, VBAT minus a diode drop still reaches its output. The current-limited VBUS switch after the boost provides the real disconnect.
- The VBUS switch must also block reverse current: a drone powered from its own battery can drive 5 V back into VBUS.
- LiPo cells must not be charged below 0 °C. The TP4056 TEMP pin with an NTC can block charging outside a safe window — to be dimensioned.
- The cell is assumed to carry its own protection board (over-discharge, short circuit).

**Rejected options.**

| Option | Why not |
| --- | --- |
| IP5306 | light-load auto-shutdown; boost always on |
| IP5306-I2C | fixes the shutdown, but not found in Ukrainian shops |
| Power-path charger ICs (BQ24074, MCP73871) | QFN packages, higher price, availability in Ukraine unconfirmed |
| Periodic keep-alive load | wastes the battery |

## User interface: 0.96" OLED + rotary encoder with button

- A touchscreen does not work in gloves; an encoder does.
- An OLED has high contrast and is readable outdoors.

## Board: 2 layers, FR-4, 1.6 mm, ~45×75 mm

- Top layer for components and signals, bottom layer a solid ground plane.
- For USB 2.0 Full Speed (12 Mbit/s) and short traces, two layers with a solid ground plane are enough; four layers would raise the cost with no noticeable benefit.
- A true 90 Ω differential pair on 1.6 mm FR-4 with two layers needs traces of roughly 0.8–1 mm — too wide for 0.5 mm-pitch LQFP pins and USB-C pads. At 12 Mbit/s and a few centimetres of trace the line is electrically short, so the pairs are kept short, length-matched, via-free and flanked by coplanar ground instead. A 4-layer board would be required for USB High Speed.

## Sourcing and packages

- LCSC does not accept orders from Ukraine, and assembled boards from JLCPCB may not be delivered. The design therefore has to be assembled by hand or by a local manufacturer from parts available in Ukraine (see the sourcing requirements in [requirements.md](requirements.md)).
- **Passives 0603, not 0402.** 0402 would save board area, but 0603 can be soldered and reworked with an ordinary iron.
- **ICs in leaded packages** (SOIC, SOT, LQFP): pins are visible, so joints can be inspected and fixed by hand.
- **Fewer unique values.** The same 100 nF and 4.7 µF capacitors and a small set of resistor values everywhere: fewer parts to source and to stock.

## No radio

- The phone is needed for other tasks in the field.
- Wi-Fi/Bluetooth emit RF — the device could be detected.
- Fewer interfaces mean a smaller attack surface.
