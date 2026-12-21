**English** | [Українська](requirements.ua.md)

# Requirements

Method: first the goal, then numeric requirements, and only after that the schematic and code. Numbers marked "estimate" are to be confirmed by measurement.

## Goal

In one minute, restore a supported drone or UGV to the unit's reference firmware and settings — without a laptop, wearing gloves, in freezing weather, using only verified and signed firmware.

## Functional requirements

| ID | Requirement |
| --- | --- |
| F1 | Flash ArduPilot (`.apj`) over USB, Betaflight/INAV over USB DFU, ExpressLRS over UART, ESCs through the flight controller (passthrough) or over the signal wire, any STM32 over SWD |
| F2 | Write `.param` parameters over MAVLink after flashing |
| F3 | Detect the board (and, for ArduPilot, the vehicle type) automatically; show only compatible profiles in the menu |
| F4 | Verify the digital signature of every profile on import and before flashing; reject a package whose version is lower than the one already stored for that profile |
| F5 | Verify the written image after flashing |
| F6 | Log: board, version, time, result; time from an RTC that runs while the device is off and is set from the administrator's PC |
| F7 | Load profiles from a PC like a USB drive (`INBOX` folder), report in `REPORT.TXT` |
| F8 | One-handed operation in gloves: rotary encoder with push button |
| F9 | Erase all profiles, the log and the `INBOX` drive from the menu, confirmed by a long press |
| F10 | The programmer's own firmware is protected from read-out (RDP 1), can be updated only by the administrator, and can always be recovered with the BOOT0 button |

## Numeric requirements

| Parameter | Value | Source |
| --- | --- | --- |
| Time from "select profile" to "done" | ≤ 60 s for ArduPilot | goal; limited by the target's flash speed |
| Flashes per charge | ≥ 50 | estimate: ~7 mAh per flash, with the smallest (500 mAh) battery |
| Profiles stored on the device | ~30 with the W25Q256 (32 MB), ~65 with the W25Q512 (64 MB); from ~13 (all ArduPilot on H7) to ~50 (all Betaflight) in 32 MB | estimate: see the memory map in [decisions.md](decisions.md) |
| Drain when switched off | ~55 µA | estimate: RTC backup LDO, RTC, charger leakage, battery divider, boost feedback divider; a 500 mAh charge lasts about a year in storage |
| Board size | ~45×75 mm | |
| Battery pocket | up to 34×50×6 mm | fits cells from ~500 mAh (502535 class) to ~1000 mAh (603450 class) |
| Enclosure size | ~50×82×19 mm | estimate: stack-up in [decisions.md](decisions.md) |
| Radio modules | none | security requirement |
| Operating temperature | to be defined | open question |

## Constraints

- Only own or permitted firmware; closed vendor firmware is not supported.
- No Wi-Fi, Bluetooth or any other radio.

## Target platforms

No public data ranks the flight controllers, ESCs and receivers used in the field, so the design does not depend on specific models. It depends only on how each category is flashed, and those methods are standard across vendors. The hardware already provides every interface below; field feedback can change only the order in which the firmware supports them.

Assumptions (December 2026, to be confirmed with operators and technicians):

- STM32F405 is the most common flight controller MCU; F722 and H743 follow. All of them run Betaflight, INAV and ArduPilot.
- BLHeli_32 is no longer developed. 32-bit ESCs move to the open-source AM32; BLHeli_S ESCs move to Bluejay.
- Receivers are mostly ExpressLRS, connected to the flight controller over UART (CRSF).

| Priority | Target | Method | Interface on FieldFlash |
| --- | --- | --- | --- |
| 1 | FPV flight controllers on Betaflight / INAV (STM32 F4/F7/H7) | USB DFU, the STM32 built-in bootloader; the same on every vendor's board | USB host |
| 2 | Fixed-wing, UGVs and multirotors on ArduPilot | ArduPilot bootloader over USB; the same on every ArduPilot board | USB host |
| 3 | ESCs on Bluejay / AM32 | Passthrough through the flight controller over USB; the direct signal wire is the fallback | USB host, ESC pin of the JST-SH connector |
| 4 | ExpressLRS receivers | UART, or passthrough through the flight controller | UART on the JST-SH connector |
| 5 | Any STM32 | SWD | SWD on the JST-SH connector |

To check before the firmware work: some new Betaflight boards use Artery AT32 MCUs instead of STM32. Their DFU bootloader must be checked against the AT32 documentation.

## Sourcing

The device must be buildable from parts that can be bought from Ukraine without special arrangements.

| ID | Requirement |
| --- | --- |
| S1 | Every part has at least two sources reachable from Ukraine: a Ukrainian distributor or shop, or a distributor in the EU that ships to Ukraine |
| S2 | Where possible, a part has a drop-in alternative with the same footprint, so a shortage does not force a board change |
| S3 | Microcontrollers and memory are bought only from sellers that guarantee genuine parts |
| S4 | Packages are hand-solderable: passives 0603 (1206 where voltage derating or current needs it), ICs in SOIC, SOT, SOP or LQFP; QFN, WSON and BGA only when there is no alternative |
| S5 | A single order of parts stays within the duty-free parcel limit where practical (currently €150 per parcel) |

Notes:

- LCSC states that it does not accept orders from Ukraine, so its prices are used only as a reference.
- JLCPCB boards are delivered to Ukraine through forwarding services; assembled boards may not be accepted, so the design must also allow hand assembly.
- TME (Poland) accepts orders from Ukraine but warns of delays. As of December 2026 it does not list the W25Q256, and the STM32F405RGT6 is listed as hard to obtain with no stock. TME is therefore a secondary source; Ukrainian shops and marketplaces come first.

## Open questions

- [x] Target platforms: support by flashing method, in the priority order of [Target platforms](#target-platforms); confirm the order with operators and technicians
- [x] Connector for the USB host port to the drone: through-hole USB-A receptacle (see [decisions.md](decisions.md))
- [x] Power IC: IP5306 replaced by TP4056 + MT3608 + ME6211 (see [decisions.md](decisions.md))
- [x] Charging below 0 °C: NTC on the TP4056 TEMP pin, window ≈ +1…4 °C to 43…45 °C (see [decisions.md](decisions.md))
- [x] Flash capacity: start with the W25Q256 (32 MB); the W25Q512 (64 MB) fits the same footprint when more profiles are needed (see [decisions.md](decisions.md))
- [ ] A second EU source for the STM32F405 and the W25Q256 (TME does not stock them)
- [x] VBUS switch with current limiting and reverse-current blocking (SY6280AAC, 0.51–0.85 A); ESD protection for the JST-SH lines (USBLC6-2SC6 and 100 Ω series resistors) — see [decisions.md](decisions.md)
- [ ] Second Ukrainian source for the 4.7 µH 5020 inductor (L1); check generic 16-pin USB-C receptacles against the HRO TYPE-C-31-M-12 drawing
- [ ] USB attach with ~55 µF on VBUS: test on the prototype with several laptops and chargers (see [decisions.md](decisions.md))
- [ ] Operating temperature range
- [ ] Confirm the numeric requirements by measurement
