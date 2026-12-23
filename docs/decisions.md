**English** | [Українська](decisions.ua.md)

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

**Schematic (sheet `05_Storage`).**

- Part on the sheet: Winbond W25Q256JVFIQ, 3 V, 256 Mbit, SOIC-16 300 mil (7.5 × 10.3 mm body). Pins per the Winbond datasheet (section 3.3): 1 /HOLD or /RESET (IO3), 2 VCC, 3 /RESET, 7 /CS, 8 DO, 9 /WP, 10 GND, 15 DI, 16 CLK; pins 4–6 and 11–14 are N/C. The 1.8 V W25Q256JW has the same footprint and would be destroyed at 3.3 V — the part number must end in JV (or be the older FV), never JW.
- 100 nF at VCC, next to the pin.
- /CS has a 10 kΩ pull-up to 3.3 V: the MCU pin floats while the chip resets and boots, and a floating /CS could start a command.
- /WP, /HOLD and /RESET share one 10 kΩ pull-up to 3.3 V. The firmware uses plain SPI (one data line each way), not quad mode, so IO2 and IO3 are idle. On the JVFIQ the datasheet fixes QE = 1, so pin 1 is IO3 and /HOLD is disabled; the pull-up is needed for the JVFIM variants (QE = 0, /HOLD active) and keeps pin 1 defined anyway. /RESET high means no reset; the datasheet allows pin 3 floating or tied to VCC. On the older W25Q256FV pin 3 is believed to be N/C, so the same resistor should be harmless there — not checked against the FV datasheet.
- SPI1 on PA4–PA7 at up to 42 MHz (APB2 84 MHz / 2): the JV allows 133 MHz for fast-read commands at 3.0–3.6 V and 50 MHz for plain Read Data (03h), so there is plenty of margin. Series resistors are not added; the line is a few centimetres long.
- **Sourcing (December 2026).** W25Q256JVFIQ is listed by RCS Components but out of stock. The older W25Q256FVFG (SOIC-16, same pinout and footprint) is in stock at two sellers on Prom.ua, about 250–300 UAH (a price seen on the shop pages, an estimate) — two sources. Counterfeit and relabelled flash is common on marketplaces: the first board reads the JEDEC ID and tests the full capacity before anything else. The W25Q512 in SOIC-16 (W25Q512JVFIQ) is also out of stock at RCS; only WSON and BGA versions are available to order there, so the 64 MB option depends on delivery from an EU distributor — to be confirmed before relying on it.

**Decision: start with the W25Q256 (32 MB).** It is cheaper and easier to buy in Ukraine, and it holds enough profiles for a typical unit. The W25Q512 (64 MB) goes on the same footprint when a unit needs many ArduPilot profiles for H7 boards or several versions of every profile.

**Memory map (estimate).**

```
STM32F405 internal
├── Flash 1 MB ........ the programmer's own firmware + public key
└── RAM 192 KB ........ USB buffers, signature verification

External SPI flash: W25Q256 = 32 MB (or W25Q512 = 64 MB)
├── FAT drive ~4 MB ... INBOX: one package from the PC while it is checked
├── LittleFS .......... verified profiles (the main space)
├── Log ............... ~1 MB holds about 10,000 entries
└── Reserve ~10 % ..... free blocks LittleFS needs for reliable writes
```

| Chip | Total | FAT, log, reserve | **For profiles** |
| --- | --- | --- | --- |
| W25Q256 | 32 MB | ~6 MB | **~26 MB** |
| W25Q512 | 64 MB | ~8 MB | **~56 MB** |

**Profiles that fit (estimate).** A profile is the firmware image plus parameters, manifest and signature; its size is set by the firmware.

| Firmware | Image size | Profiles in 32 MB | Profiles in 64 MB |
| --- | --- | --- | --- |
| ArduPilot on H7 boards (2 MB flash) | ~1.5–2 MB | ~13–17 | ~28–37 |
| ArduCopter on F4 boards (1 MB flash) | ~1 MB | ~26 | ~56 |
| Betaflight / INAV | ~0.5 MB | ~50 | ~110 |
| ESCs, ExpressLRS receivers | up to ~1 MB, often less | tens | tens |
| Parameters only (`.param`) | a few KB | practically unlimited | practically unlimited |

A realistic mix in 32 MB — 10 ArduPilot profiles (~15 MB) and 20 Betaflight profiles (~10 MB) — is about 30 profiles; 64 MB holds about 65.

**Why this is enough.** A profile is not one per drone: it is one reference configuration per type of vehicle (board + vehicle type + the unit's settings). One profile flashes every drone of that type in the unit, however many there are, so a unit with several vehicle types needs about 10–30 profiles.

**Possible gain.** ArduPilot `.apj` files already carry a compressed image. Storing profiles compressed and decompressing them while flashing could roughly double the number of profiles (estimate, to be checked on real files). This is a firmware task and does not change the board.

## Power: LiPo 1S 500–1000 mAh, discrete charger + boost + LDO

```
USB 5 V ──► TP4056 charger ──► LiPo 1S (with protection board)
   │                              │
   │                              ├─► ME6211 (always on) ──► STM32 VBAT (RTC)
   └─► Schottky ─┐        AO3401 (load sharing)
                 ▼                │
               VSYS ◄─────────────┘   3.0–5 V
                 ├─► ME6211 LDO ──► 3.3 V logic        CE ◄── power switch
                 └─► MT3608 boost (EN from MCU) ──► 5 V ──► VBUS switch ──► drone
```

| Block | Part | Package | Role |
| --- | --- | --- | --- |
| Charger | TP4056 | ESOP-8 (SOP-8 with exposed pad) | linear Li-ion charger, 4.2 V, current set by RPROG |
| Load sharing | AO3401 P-MOSFET + SS34 Schottky | SOT-23, SMA | USB powers the system while the battery charges; the battery takes over when USB is unplugged |
| 3.3 V rail | ME6211C33 | SOT-23-5 | LDO for the MCU, flash, OLED; its CE pin is the power switch |
| Power switch | small slide switch | THT or SMD | pulls the ME6211 CE pin; carries only microamps |
| RTC backup | ME6211C33, always on | SOT-23-5 | feeds the STM32 VBAT pin so the clock keeps running while the device is off |
| 5 V rail | MT3608 + inductor + SS34 | SOT-23-6 | boost converter for the drone's VBUS, enabled by the MCU only while flashing |

**Battery: a pocket, not a part number.** The enclosure has a pocket of up to 34×50×6 mm under the board, and any 1S Li-Po cell with its own protection board that fits it can be used.

- The boost draws up to ~0.9 A from the cell while flashing (see the calculations below). That is about 1.7 C for a 500 mAh cell and about 0.9 C for a 1000 mAh cell. Common pouch cells are rated around 1 C continuous (estimate; check the seller's datasheet), and in the cold the voltage sags further, so ~1000 mAh (603450 class) is preferred and ~500 mAh (502535 / 602535 class) is the minimum.
- December 2026: 500 mAh cells are sold on Prom; an exact 603450 1000 mAh cell was found only at EU distributors, so the pocket also accepts other sizes that fit, for example 603040.
- The ~250 mA charge current suits the whole range: 0.25–0.5 C.
- Battery connector: JST-PH 2.0, 2 pins. Sellers wire the polarity both ways, so it is checked with a multimeter before the first connection; the board marks + and − next to the connector.

**Enclosure height (estimate).** Walls 2 × 1.5 mm + battery 6 mm + gap 2 mm + board 1.6 mm + tallest top part ~7.1 mm (USB-A receptacle, encoder body, OLED module) ≈ 19.7 mm, so the enclosure is ~20 mm thick. The 2 mm gap holds the trimmed through-hole leads and an insulating sheet between the board and the cell. To keep the top side within 7.1 mm, the OLED module sits on a 3.5–4 mm spacer without a socket (estimate, check on the real module) and the SWD header J3 is left unfitted in a finished device. The earlier 16 mm did not fit even a 5 mm cell.

**Why this replaced the IP5306.** The IP5306 turns its 5 V output off when the load stays below ~45 mA for 32 s, so the device could lose power while the operator browses the menu. The I2C variant that can disable this was not found in Ukrainian shops, and holding the load above the threshold wastes the battery. The discrete chain has no auto-shutdown and every part in it is sold in Ukraine by several sellers (December 2026: TP4056 ~12–15 UAH, MT3608 ~4–24 UAH, ME6211 ~7.5–10.5 UAH, AO3401 ~1–15 UAH, SS34 ~2–5 UAH).

**Side benefits.**

- The 5 V boost runs only while a target is being flashed; in the menu the device draws only the 3.3 V logic. The IP5306 kept its 5 V boost running all the time.
- The 3.3 V LDO is fed from VSYS (3.0–5 V) rather than from 5 V, so it no longer burns a third of the energy dropping 5 V to 3.3 V.

**Calculations (from datasheets; to be confirmed by measurement).**

- **Charge current:** RPROG = 5.1 kΩ (the nearest E24 value to the 5 kΩ in the TP4056 table) → ≈245 mA (0.5 C for 500 mAh). The exposed pad is soldered to a ground area with thermal vias, because a linear charger turns the voltage difference into heat. Lower current is kinder to the cell in the cold.
- **5 V output:** MT3608 reference 0.6 V; R5 = 560 kΩ, R6 = 75 kΩ → 0.6 × (1 + 560 / 75) = 5.08 V, inside the USB VBUS range of 4.75–5.25 V. Both are common E24 values and must be 1 % parts: they keep the output within 4.99–5.17 V (a ±2 % reference tolerance, a figure from a secondary source still to be checked in the datasheet, widens this to 4.89–5.27 V in the worst case, 20 mV over the limit; to be measured on the first board), while 5 % parts could reach 5.55 V. The divider is high-ohm on purpose: the MT3608 has no output disconnect, so while the device is off the battery feeds 5V_BOOST through L1 and D3 and the divider draws current all the time — ~6 µA with 560k/75k instead of ~28 µA with the earlier 110k/15k. The FB input current is at most 50 nA, which shifts the output by under 1 %.
- **Boost input current:** for 5 V × 0.5 A to the drone at VBAT = 3.4 V and ~85 % efficiency, I_in ≈ 2.5 W / (3.4 V × 0.85) ≈ 0.87 A — well below the MT3608 switch limit (4 A in the Aerosemi datasheet; some revisions state 2 A).
- **Boost inductor and capacitors:** L1 = 4.7 µH, as in the MT3608 typical application (the datasheet allows 4.7–22 µH; a smaller value means a smaller part with lower DCR and higher saturation current). At VBAT = 3.4 V the duty cycle is D ≈ 1 − 3.4 / 5.4 ≈ 0.37, the ripple ΔI ≈ 3.4 × 0.37 / (4.7 µH × 1.2 MHz) ≈ 0.22 A, and the peak current ≈ 0.87 + 0.11 ≈ 1.0 A. L1 is a 5×5×2 mm shielded power inductor with Isat ≥ 2 A: Taiyo Yuden NRS5020T4R7MMGJ (2 A, 72 mΩ) or Sunlord SWPA5020S4R7MT (2.7 A, 74 mΩ). Both fit the `L_Taiyo-Yuden_NR-50xx_HandSoldering` footprint, whose pads cover either part. C7 and C8 are 22 µF 16 V X5R in 1206, for example Samsung CL31A226KOHNNNE: at 5 V an 0805 part loses much more capacitance to DC bias (estimate; check the maker's DC-bias curve).
- **3.3 V headroom:** ME6211 dropout is 110–280 mV at 100 mA depending on the datasheet revision, so the 3.3 V rail holds down to VBAT ≈ 3.45–3.6 V. Below that the firmware shows a low-battery warning, refuses to start a flash, and goes to sleep; the slide switch turns the device fully off.
- **Battery life estimate:** ~7 mAh per flash → 500 / 7 ≈ 70 in theory; with a margin for cold and ageing, 50–60 flashes per charge.

**Power switch.** A slide switch drives the CE pin of the 3.3 V LDO rather than the battery current.

- Off: the logic has no power. The MT3608 EN and VBUS switch EN lines have pull-down resistors, so the boost and the target port are off as well.
- The switch carries only microamps, so any small slide switch will do. A switch in series with the battery would have to carry the boost input current of up to ~1 A, while small slide switches are rated for 0.3–0.5 A.
- The TP4056 is connected straight to the cell, so the battery charges while the device is switched off.
- Off-state drain (estimate from datasheets): ~40 µA for the backup LDO, a few µA for the RTC, the TP4056 leakage, the battery divider and ~6 µA for the boost feedback divider (see above) — about 55 µA, or ~1.3 mAh a day. A full 500 mAh charge lasts about a year in storage, 1000 mAh about two years.
- Forgotten switch: after a few minutes without input the firmware turns the screen off and puts the MCU into Stop mode. Stop mode, unlike Standby, wakes on any external interrupt, so a turn or press of the encoder wakes the device without moving any pins. Stop-mode drain is well under 1 mA (estimate, to be measured), so a device left on lasts weeks instead of hours.
- Rejected: a soft power button with Standby mode. The STM32F405 wakes from Standby only on PA0 (WKUP), which would move the encoder, and a firmware fault could drain the battery.

**Clock for the log.** The log records the time of every flash (requirement F6), so the RTC must keep running while the device is off.

- 32.768 kHz crystal on PC14/PC15 (LSE), 3215 footprint. The F4 LSE oscillator has low drive: the crystal's critical transconductance must stay below Gm_crit_max = 0.56 µA/V (datasheet DS8626), per ST application note AN2867: gm_crit = 4·ESR·(2πf)²·(C0+CL)².
  - Current choice: Abracon ABS07-120-32.768kHz-T (Abracon datasheet: CL 6 pF, ESR 55 kΩ typical / 60 kΩ max, C0 ≤ 1.6 pF). With typical ESR and the largest C0, gm_crit ≈ 0.54 µA/V; with ESR at its maximum, ≈ 0.59 µA/V — slightly above the limit. The margin is thin, so the ABS07-120 is only the fallback.
  - Preferred: Epson FC-135R 32.7680KA, 6 pF variant (for example FC-135R 32.7680KA-E3), same 3215 package. Epson datasheet: ESR 50 kΩ max, C0 1.0 pF typical. gm_crit ≈ 0.42 µA/V with typical C0 and ≈ 0.45 µA/V with C0 = 1.3 pF (estimate of the spread), both below the limit. Distributors list it as 6 pF / 50 kΩ; RCS Components lists it without stock (order on request); DigiKey and Mouser have stock, delivery to Ukraine still to be confirmed. Whichever part is bought, the RTC start-up is checked on the prototype in the cold.
  - Checked and rejected: SJK 7L series (ESR 80 kΩ max in the 7 pF datasheet), Geyer KX-327NHT (ESR 70–80 kΩ max), ECS-.327-6-12 (90 kΩ), NDK NX3215SA and Raltron RT3215 (70 kΩ).
  - Crystals with CL 12.5 pF or ESR 70 kΩ are clearly above the limit and may not start.
  - Load capacitors: C = 2·(CL − Cstray) ≈ 2·(6 − 3) pF ≈ 5.6 pF C0G (Cstray ~3 pF is an estimate); the value is tuned on the first board by measuring the RTC drift.
- 8 MHz HSE crystal, 3225 package, CL 12 pF, with 15 pF C0G load capacitors (2·(12 − ~5) pF; estimate). The HSE oscillator has plenty of drive (Gm_crit_max 1 mA/V, datasheet Table 32), so any common 8 MHz crystal starts.
- The VBAT pin accepts at most 3.6 V, so it cannot take the cell voltage directly (up to 4.2 V). It is fed by a second, always-on ME6211 — the same part as the main LDO, so nothing new to source. The XC6206 (~1 µA quiescent current instead of ~40 µA) is a lower-drain alternative once two sources in Ukraine are confirmed; so far one Ukrainian distributor lists it.
- The time is set from the administrator's PC: the Python tool writes a signed time file into `INBOX`, and the device sets the RTC from it. Until the clock has been set, the log records an entry number instead of a time.

**Points to handle in the schematic.**

- USB-C to the PC: CC1 and CC2 each get their own 5.1 kΩ resistor to ground. Without them a USB-C charger or a C-to-C cable supplies no 5 V.
- USB-C receptacle (sheet `03_USB_PC`): 16-pin USB 2.0 type, HRO TYPE-C-31-M-12 — SMD signal pins at 0.5 mm pitch plus four through-hole shell legs that hold it against cable force. December 2026: RCS Components, from 50 pcs at ~15.6 UAH; generic "16-pin, 4 legs" receptacles on Prom (~19 UAH) look the same but must be checked against the HRO drawing before soldering. Both D+ pins (A6/B6) and both D− pins (A7/B7) are joined, so the cable works either way up; SBU1/SBU2 are left open.
- ESD: USBLC6-2SC6 (SOT-23-6) next to the receptacle, the data lines pass straight through its I/O pins; its VBUS pin clamps the supply rail too. December 2026: two sellers on Prom (~8–28 UAH). No series resistors on D+/D−: the STM32 OTG FS PHY drives the lines directly (check against ST AN4879).
- Surge protection on VBUS (sheet `03_USB_PC`, added December 2026): the TP4056 input is rated 7 V absolute maximum, while a hot-plugged cable (a few µH) rings against the ≈55 µF behind it and can overshoot well above 5 V (estimate: 6.5–8 V for a typical cable; to be measured on the prototype). A 5 V unidirectional TVS (D5, SMAJ5.0A, SMA) sits on the raw connector side, and R44, 0.47 Ω in 1206, is in series before everything else. The resistor damps the ringing (a cable of ~1–2 µH against ~10 µF has a characteristic impedance near 0.5 Ω) and limits the attach current; with the charge current plus the board itself (about 0.35 A together, estimate) it drops about 0.16 V and dissipates ~60 mW. The USBLC6 VBUS pin stays on the raw side. A TVS alone is not enough: its clamp voltage under a real surge is above 7 V. Parts: SMAJ5.0A and 1206 resistors are standard parts, sources are listed in `parts.md` (R44 was found at one seller only).
- Capacitance on VBUS at plug-in: C1 10 µF, plus C3 1 µF and C7 22 µF through D2, plus C8 22 µF through L1 and D3 while the boost is off — about 55 µF. USB 2.0 allows a device at most 10 µF at attach. Most PC ports and chargers tolerate this, but some laptops may briefly reset the port and the device may not enumerate on the first try (estimate). Decision: keep the simple circuit and test attach on the prototype with several laptops and chargers; if it fails, add a soft start (P-MOSFET with an RC on its gate, or a load switch IC) between VBUS and the rest of the board.
- The receptacle shell goes straight to GND: the device runs from its own battery and has no earth connection, so there is no ground loop to break.
- Battery voltage divider: 470 kΩ / 470 kΩ with 100 nF at PC1, so it draws ~4.5 µA all the time (4.2 V / 940 kΩ, included in the off-state budget above); 4.2 V on the cell gives 2.1 V at the pin.
  - Source resistance 235 kΩ. The datasheet table gives RAIN ≤ 50 kΩ for the shortest sampling time; its Equation 1 with 480 cycles at a 21 MHz ADC clock allows ≈ 580 kΩ, and the 100 nF capacitor supplies the sampling charge anyway.
  - Pin leakage is up to ±1 µA (datasheet maximum), which in the worst case shifts the reading by up to 0.24 V at the pin (0.47 V at the cell). Typical leakage is far lower (estimate); the reading is checked against a multimeter on the prototype and calibrated in firmware.
- Charge status: the TP4056 CHRG and STDBY outputs go to the MCU, so the screen can show "charging" / "charged". A charge LED on CHRG also works while the device is switched off.

- A simple boost has no output disconnect: with EN low, VBAT minus a diode drop still reaches its output. The current-limited VBUS switch after the boost provides the real disconnect.
- The VBUS switch must also block reverse current: a drone powered from its own battery can drive 5 V back into VBUS.
- LiPo cells must not be charged below 0 °C. The TP4056 stops charging when TEMP is below ~45 % or above ~80 % of its supply (43–45 % and 80–82 % depending on the datasheet version). Network: R11 = 5.6 kΩ from VBUS to TEMP, R12 = 120 kΩ and a 10 kΩ B3950 NTC (MF52 class) from TEMP to GND. Calculated window: charging allowed from +1…4 °C to 43…45 °C; the spread comes from the TP4056 thresholds, and the NTC tolerance adds about ±1 °C more (estimate). The NTC is a bead on leads, soldered to two pads and glued against the cell in the battery pocket, so it measures the cell rather than the board. If the NTC is missing or a lead breaks, TEMP rises to ~96 % of the supply and charging stops: the fault is safe. The network draws ~0.3 mA, only while USB is connected.
- USB power budget: a PC USB 2.0 port supplies 500 mA. While USB is connected the whole system runs from VBUS, and flashing a drone would need ~1 A (charging ~0.25 A + logic ~0.1 A + boost ~0.65 A for 0.5 A to the drone; estimate). Rule: the firmware does not start flashing a target while the PC is connected (in that mode the device works as a USB drive for profile upload). To detect the PC, VBUS goes to PA9 through R9 = 47 kΩ / R10 = 68 kΩ: 5 V → 2.96 V, 4.4 V → 2.6 V (above the 0.7 × VDD input threshold), 5.5 V → 3.25 V. PA9 is a 5 V-tolerant (FT) pin, which accepts up to VDD + 4 V, so the ~3 V from the divider is safe even when the MCU is not powered (VDD = 0).
- Measurement points: test pads TP1–TP5 on VBAT, VSYS, +3V3, 5V_BOOST and GND, and a 0 Ω 1206 resistor R8 between the battery connector and VBAT. Removing R8 and connecting an ammeter across its pads measures all battery current, to confirm the ~7 mAh per flash and the off-state drain. Check that the chosen 0 Ω part is rated for at least 2 A.
- The cell is assumed to carry its own protection board (over-discharge, short circuit).

**Rejected options.**

| Option | Why not |
| --- | --- |
| IP5306 | light-load auto-shutdown; boost always on |
| IP5306-I2C | fixes the shutdown, but not found in Ukrainian shops |
| Power-path charger ICs (BQ24074, MCP73871) | QFN packages, higher price, availability in Ukraine unconfirmed |
| Periodic keep-alive load | wastes the battery |
| Power switch in series with the battery | must carry ~1 A; small slide switches are rated 0.3–0.5 A |
| Soft power button + Standby mode | wake-up only on PA0; a firmware fault drains the battery |

## Drone port: USB-A receptacle

- A USB host port is type A by the USB standard, so the operator plugs in the same USB-A to USB-C or USB-A to micro-USB cable that already comes with every flight controller and laptop.
- A through-hole USB-A receptacle is soldered with an ordinary iron and holds up to repeated plugging in the field better than small surface-mount connectors.
- A USB-C host port would need CC pull-up resistors and a C-to-C or C-to-micro cable, and a 0.5 mm-pitch receptacle that is hard to solder by hand.
- The USB-C port stays on the PC side: it is the device port and the charging input, where USB-C is expected.
- Height: a flat right-angle receptacle (Connfly DS1095, 7.1 mm above the board, from its drawing) stands about as high as the encoder. The first footprint (Würth 614004134726) was replaced in December 2026: its drawing shows an upright part, 13.8 mm tall, with the plug standing on edge.

**Protecting the drone port** (sheet `04_Target`). The port meets unknown hardware in the field: static from gloves and cables, a shorted or damaged flight controller, a drone powered from its own battery.

- **5 V switch: Silergy SY6280AAC** (SOT-23-5) between `5V_BOOST` and the receptacle. Datasheet: 80 mΩ, current limit set by a resistor, ILIM = 6800 / RSET (±25 % at RSET = 6.8 kΩ), reverse blocking with no body diode — when it is off, the drone's own 5 V cannot flow back into the programmer. The datasheet copy found is a preliminary specification (Rev 0.3); the numbers are checked again against Silergy's final datasheet before the BOM is frozen. It is sold by several Ukrainian shops on Prom.ua (about 11–37 UAH, December 2026) and by RCS Components.
  - RSET = 10 kΩ: 0.68 A typical, 0.51–0.85 A (estimate: the datasheet gives ±25 % only at RSET = 6.8 kΩ). The drone gets the 0.5 A a USB port promises.
  - The boost input current depends on the cell voltage. At the upper limit of 0.85 A it is ≈ 5.08 V × 0.85 A / (3.4 V × 0.85) ≈ 1.5 A at 3.4 V, but ≈ 1.7 A (≈ 1.8 A peak) at 3.0 V — close to the 2 A of the inductor and of some MT3608 revisions. Rule: the firmware starts a flash only when the cell is at 3.5 V or more (battery divider on PC1). This current flows only while the drone draws close to the limit; a flight controller on USB usually draws a few hundred mA (estimate, to be measured). 1.5 A is 3C for a 500 mAh cell and 1.5C for 1000 mAh — one more reason to prefer the ~1000 mAh cell.
  - EN on PC8 with a 100 kΩ pull-down: the port stays off while the MCU starts or is unpowered. EN reads high from 2.4 V at VIN 4.2–5.5 V (datasheet), so a 3.3 V GPIO drives it.
  - The SY6280AAC has no fault output. PC9 therefore reads the port voltage through 47 kΩ / 68 kΩ (5.08 V → 3.0 V; the same divider as VBUS_SENSE, safe on the FT pin while the MCU is off). Port enabled but PC9 low means a short, current limit or overheating; the firmware turns EN off and shows the fault.
  - The switch's absolute maximum is 6 V on any pin, so the port is protected only against static and short spikes, not against a wrong high-voltage supply.
  - When the switch is off it discharges its output through about 150 Ω (datasheet, RDIS). A drone that puts its own 5 V on the USB VBUS line therefore sees a ~33 mA load while the port is off — harmless, but it goes into the prototype test plan.
- **USB data lines** to PB14/PB15: a second USBLC6-2SC6 next to the receptacle, with its VBUS pin on the port's 5 V, as on the PC side.
- **JST-SH lines** (UART, SWD, target NRST, ESC signal): 100 Ω in series on each line and three more USBLC6-2SC6 on the connector side. One part number covers both USB ports and the connector. Their VBUS pins are left open: the lines are then clamped by the internal diodes and Zener (about 7 V, estimate), and a target powered from its own battery cannot feed the programmer's 3.3 V through the diodes. PA2, PA3, PB0, PB1, PB10 and PC6 are FT pins (datasheet pin table), so they also accept the target's 3.3 V while the programmer is off. With VDD = 0 an FT pin accepts at most 4 V (VDD + 4 V), so 5 V logic targets are connected only while the programmer is on.
- **VTref** (connector pin 2) goes to PC0 through 100 kΩ / 100 kΩ: 3.3 V → 1.65 V and even a 5 V target → 2.5 V, below VDDA. PC0 is not 5 V-tolerant in analog mode, but with the programmer off the pin is clamped at about 0.5 V and at most ≈ 40 µA flows into it from a 5 V target ((5 − 0.5) V / 100 kΩ minus the current in the lower resistor), far below the 5 mA injection limit (estimate). The 50 kΩ source resistance is fine with 480-cycle sampling (see the battery divider above). VTref has no ESD diode array — all six channels of the three USBLC6 go to the signal lines; a discharge on this pin meets the 100 kΩ resistor first. Accepted for now, to be reviewed in the PCB layout.
- **Receptacles:** USB-A Connfly DS1095 footprint (through-hole, flat); the Molex 67643 footprint in KiCad has the same pad positions (its drawing has not been checked). Check the receptacle actually bought against the footprint before ordering boards. JST SH 8-pin side-entry SM08B-SRSS-TB: original JST from RCS Components, compatible parts and ready-made 8-pin cables on Prom.ua.

## User interface: 0.96" OLED module + rotary encoder with button

- A touchscreen does not work in gloves; an encoder does.
- An OLED has high contrast and is readable outdoors.
- A ready-made 4-pin I2C module (SSD1306) instead of a bare panel on a flex cable: it is sold in almost every Ukrainian electronics shop, and the booster capacitors and pull-ups are already on it. It is mounted on a 4-pin header.
- Module pin order differs between sellers (GND–VCC–SCL–SDA or VCC–GND–SCL–SDA). The footprint follows the more common GND–VCC order, and the pin order is checked before soldering.

**Schematic (sheet `06_UI`).**

- **Encoder** SW3: Alps EC11-type, 5 pins plus mounting pads, THT footprint `RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm`. A, B and the common pin C feed TIM2 on PA0 and PA1; the push button is S1/S2 on PC13. C, the button's second contact and the mounting pad (the metal bracket) go to ground.
- **Contact conditioning, on each of the three lines:** 10 kΩ pull-up to 3.3 V, 100 nF to ground (about 1 ms with the pull-up, longer than typical contact bounce — estimate; to be checked with a logic analyser) and 1 kΩ in series towards the MCU, which limits the current of a static discharge from a gloved hand. External pull-ups rather than the MCU's internal ones, because the internal ones are 30–50 kΩ and would make the time constant uncertain; the internal pull-ups of PC13, PB6 and PB7 are therefore off in `FieldFlash.ioc` (checked: CubeMX 6.19 loads and saves the file with no other changes). Nothing flows through the pull-ups while the contacts are open — assuming both contacts of the EC11 are open at a detent, to be checked against the encoder's datasheet; otherwise about 0.33 mA flows per closed line in Stop mode. The 100 nF only delays the wake-up edge by about a millisecond. The RC filter works in front of the timer's own input filter on PA0/PA1, which is much shorter (microseconds, to be checked in RM0090), so the firmware still debounces in software; EC11 contact bounce may be a few milliseconds (datasheet not checked).
- **OLED header** J6: 1×4, 2.54 mm, order GND–VCC–SCL–SDA, powered from the 3.3 V rail. 4.7 kΩ pull-ups on SCL and SDA are on the board. A typical module carries its own pull-ups (often 4.7–10 kΩ), and two in parallel are still within the I2C limits: 4.7 kΩ ∥ 4.7 kΩ ≈ 2.4 kΩ draws 1.4 mA at 3.3 V, below the 3 mA the standard allows.
- The status LED is on `01_MCU`, not on this sheet.
- The sheet is linked to `01_MCU` by labels on the root sheet (`ENC_A`, `ENC_B`, `ENC_BTN`, `OLED_SCL`, `OLED_SDA`), not by wires: the nine lines of the flash and the interface would otherwise cross the 5 V route.
- **Sourcing (December 2026).** EC11-type encoder with a 20-pulse, 20-detent shaft: RCS Components (about 54–70 UAH, 423 in stock) and several sellers on Prom.ua (about 30–105 UAH). 0.96" 128×64 I2C OLED module: several sellers on Prom.ua, about 110–160 UAH; RCS Components does not carry it. Some modules use the SSD1315 controller, which is compatible with the SSD1306 driver. Prices are estimates from the shop pages.

## Board: 4 layers, FR-4, 1.6 mm, ~45×75 mm

- Top layer for components and signals, first inner layer solid ground, second inner layer solid 3.3 V, bottom layer for the remaining signals. No tracks on the inner layers.
- **Placement (first pass, December 2026).** Board 45 × 75 mm with 2 mm corner radius, portrait, drone side up. North edge: USB-A and JST-SH 8-pin, with the 5 V boost and the port switch right below them (a short 5 V path to the connector). The OLED module stands on its 4-pin header over the MCU and the flash, so only low parts may sit under it: the 3.5–4 mm spacer gap has to hold them and the parts on the underside of the module. The encoder is on the right, for the right thumb. South edge: USB-C (and the battery plug underneath), with the charger, the 3.3 V LDOs and the slide switch next to them; the LiPo lies in a pocket under the board, so the bottom copper is ground pour with some signal and power tracks, and the battery pocket needs an insulating sheet. SWD header on the right edge, BOOT0 button near the flash. The 5 V and VSYS routes between the south and the north are the heavy ones (about 1.5–1.8 A on VSYS at a low cell voltage): they need ≥ 0.8 mm traces. A status LED sits on the right edge, clear of the OLED module. Critical parts are placed against their pins (pad-centre distances): VDD and VCAP capacitors 2.0–2.4 mm, crystals 2.5–6 mm, MT3608 input capacitor 4.8 mm, switch-node parts 3.1 mm. The boost and the port switch were then arranged as one block: the diode and the inductor sit next to the switch pin, 5 V leaves to the left, and the ground ends of the output and input capacitors are 2.7 and 4.5 mm from the MT3608 ground pin (pad centre to pad centre).
- **Net classes** (in `FieldFlash.kicad_pro`): `Power` 0.5 mm (both VBUS nets, 3.3 V, VDDA), `Power_heavy` 0.8 mm (battery plus, VBAT, VSYS, the boost switch node, 5V_BOOST, TGT_VBUS), `USB` 0.2 mm (a 0.3 mm pair to the PC does not fit without vias, see `routing.md`). At the LQFP pads the 3.3 V and VDDA tracks neck down to 0.3 mm or less. Minimum hole 0.2 mm, because the TP4056 thermal pad footprint has 0.2 mm vias. Ground and 3.3 V have their own inner layers. Everything except J1 is on top for now; if routing needs room, small 0603 parts can move to the bottom side.
- **Mechanics (December 2026).** The battery pocket is 34 × 50 mm against the west edge, from 14 to 64 mm from the north edge. The only leads left over it are those of the OLED header and of the encoder (its pins and two mounting lugs): trim them flush and cover them with the insulating sheet. The battery plug J1 is on the bottom side in the south-east corner and faces north, so the plug and wires lie in the strip beside the pocket (side-entry PH is 4.8 mm tall, JST drawing). It is inserted from below and its pins are soldered from the top. Four M2 holes (2.2 mm) sit in the corners; they exist only on the board, not in the schematic. Still to check on real parts: the OLED height, the cell, the screw bosses and the plug in a case model.
- **Why four layers.** The board was first routed on two layers. It passed DRC, but the signals under the MCU cut the ground into pieces: only about 9 % of the bottom under the MCU was ground, and the drone USB pair and most of the SPI lines ran partly without ground beneath. With a solid inner ground every signal has a short return path, and the MCU ground pins reach it about 0.5 mm from the pad. The price is a more expensive board (exact quote still to be checked). The two-layer version stays in the git history.
- A 90 Ω USB pair on this stack-up needs tracks of about 0.3 mm with a 0.2 mm gap (estimate); such a pair to the PC did not fit without vias in the earlier routing. The pairs stay at 0.2 mm, about 110 Ω (estimate). At 12 Mbit/s and a few centimetres of trace the line is electrically short, so this is acceptable. USB High Speed would need a matched pair.

## Sourcing and packages

- LCSC does not accept orders from Ukraine, and assembled boards from JLCPCB may not be delivered. The design therefore has to be assembled by hand or by a local manufacturer from parts available in Ukraine (see the sourcing requirements in [requirements.md](requirements.md)).
- **Passives 0603, not 0402.** 0402 would save board area, but 0603 can be soldered and reworked with an ordinary iron.
- **ICs in leaded packages** (SOIC, SOT, LQFP): pins are visible, so joints can be inspected and fixed by hand.
- **Fewer unique values.** The same 100 nF and 4.7 µF capacitors and a small set of resistor values everywhere: fewer parts to source and to stock.

## Protecting the programmer and updating its firmware

**The problem.** The programmer's own firmware holds the public key and the logic that decides what may be flashed. If anyone could read it or replace it, the signature check would mean nothing. The STM32 read-out protection (RDP) prevents that, but it also blocks the simple way of updating the firmware over USB. The plan below keeps the device protected and still updatable, in two stages.

**STM32F405 protection levels.**

| Level | What it does | Can it be undone |
| --- | --- | --- |
| RDP 0 | no protection: SWD and the built-in USB DFU can read and write the flash | — |
| RDP 1 | the flash cannot be read or written over SWD, the built-in DFU or from RAM; the firmware itself still runs and can write its own flash | yes, but going back to RDP 0 erases the whole internal flash first, so the firmware cannot be extracted that way |
| RDP 2 | as level 1, plus SWD and the built-in bootloader are disabled for good | no, it is permanent |

**Stage 1 (now): RDP 1, a BOOT0 button and an update procedure on the administrator's PC.**

- After the programmer is flashed, RDP 1 is enabled. The firmware and its public key cannot be read out over SWD or USB.
- With RDP 1 the built-in USB DFU cannot write the flash directly, so an update is done by the administrator on a PC with STM32CubeProgrammer:
  1. Put the device into DFU mode: the menu item "Update firmware", or hold the BOOT0 button while switching the device on.
  2. Set RDP back to level 0. The MCU erases its whole internal flash; the profiles and the log in the external SPI flash are not touched.
  3. Write the new firmware.
  4. Set RDP to level 1 again.
- **BOOT0 button.** BOOT0 keeps its 10 kΩ resistor to ground, and a small button connects it to 3.3 V. Holding it while switching on starts the STM32 built-in bootloader even when the firmware is broken, so a failed update never turns the device into a brick. The power switch acts as the reset, so no separate reset button is needed. The button sits behind a small hole in the enclosure, so it cannot be pressed by accident.
- RDP 2 is **not** used in stage 1: it is permanent, and without our own bootloader the device could never be updated or recovered again.

**Stage 2 (later): own bootloader for signed updates.**

- A small bootloader in the first flash sectors (sectors 0–1, 32 KB) starts before the main firmware.
- The administrator signs a firmware update with the same Python tool and copies it into `INBOX`, like a profile. The bootloader checks the signature and writes the new firmware itself. Firmware may write its own flash under RDP 1, so no PC tools and no erase are needed.
- An update with a bad signature is rejected; if writing is interrupted, the bootloader stays and accepts the update again.
- Only once this bootloader has been proven may RDP 2 be considered, because it would then be the only way to update the device.

**Limit to be aware of.** RDP 1 stops ordinary read-out over SWD and USB. A well-equipped laboratory can still attack STM32F4 RDP 1 with fault injection, so RDP protects the firmware against casual copying, not against a determined lab.

## A lost or captured device

**The problem.** The profiles (firmware and the unit's parameters) and the log are stored in the external SPI flash. RDP protects only the MCU's internal flash, so anyone who takes the device could desolder the SPI flash and read the unit's settings and the list of flashed vehicles.

**Stage 1 (now): "Erase all profiles" in the menu.**

- The menu item, confirmed by a long press, erases the whole external SPI flash: the profiles, the log and the `INBOX` drive.
- A full chip erase of a 32–64 MB chip takes from tens of seconds to a few minutes (per the datasheet; to be checked). The device first erases the file system headers, so the profiles disappear from the menu at once, and then erases the rest of the chip while showing progress.

**Stage 2 (later): encrypted profiles and an instant erase.**

- On first start the device creates its own random key with the STM32 hardware random number generator and keeps it in internal flash, protected by RDP 1. The key never leaves the device.
- On import, a verified profile is encrypted (AES) with this key before it is written to the external flash. A desoldered SPI chip then holds only unreadable data.
- "Erase all profiles" then only has to erase the 16 KB flash sector with the key, which takes under a second: without the key, the data in the external flash cannot be decrypted (crypto-erase). The full chip erase can follow.
- Profiles are still signed by the administrator on the PC and are not encrypted there, so no key has to be shared between the PC and the devices.

## No radio

- The phone is needed for other tasks in the field.
- Wi-Fi/Bluetooth emit RF — the device could be detected.
- Fewer interfaces mean a smaller attack surface.
