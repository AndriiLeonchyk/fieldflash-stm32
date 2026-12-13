# Requirements

Method: first the goal, then numeric requirements, and only after that the schematic and code. Numbers marked "estimate" are to be confirmed by measurement.

## Goal

In one minute, restore a supported drone or UGV to the unit's reference firmware and settings — without a laptop, wearing gloves, in freezing weather, using only verified and signed firmware.

## Functional requirements

| ID | Requirement |
| --- | --- |
| F1 | Flash ArduPilot (`.apj`) over USB, Betaflight/INAV over USB DFU, ExpressLRS over UART, ESCs over the signal wire, any STM32 over SWD |
| F2 | Write `.param` parameters over MAVLink after flashing |
| F3 | Detect the board automatically; show only compatible profiles in the menu |
| F4 | Verify the digital signature of every profile on import and before flashing |
| F5 | Verify the written image after flashing |
| F6 | Log: board, version, time, result |
| F7 | Load profiles from a PC like a USB drive (`INBOX` folder), report in `REPORT.TXT` |
| F8 | One-handed operation in gloves: rotary encoder with push button |

## Numeric requirements

| Parameter | Value | Source |
| --- | --- | --- |
| Time from "select profile" to "done" | ≤ 60 s for ArduPilot | goal; limited by the target's flash speed |
| Flashes per charge | ≥ 50 | estimate: ~7 mAh per flash, 500 mAh battery |
| Profiles stored on the device | 15–25 (32 MB) or 30–60 (64 MB) | estimate: images up to 2 MB; flash capacity is an open question |
| Board size | ~45×75 mm | |
| Enclosure size | ~50×82×16 mm | |
| Radio modules | none | security requirement |
| Operating temperature | to be defined | open question |

## Constraints

- Only own or permitted firmware; closed vendor firmware is not supported.
- No Wi-Fi, Bluetooth or any other radio.

## Sourcing

The device must be buildable from parts that can be bought from Ukraine without special arrangements.

| ID | Requirement |
| --- | --- |
| S1 | Every part has at least two sources reachable from Ukraine: a Ukrainian distributor or shop, or a distributor in the EU that ships to Ukraine |
| S2 | Where possible, a part has a drop-in alternative with the same footprint, so a shortage does not force a board change |
| S3 | Microcontrollers and memory are bought only from sellers that guarantee genuine parts |
| S4 | Packages are hand-solderable: passives 0603, ICs in SOIC, SOT, SOP or LQFP; QFN, WSON and BGA only when there is no alternative |
| S5 | A single order of parts stays within the duty-free parcel limit where practical (currently €150 per parcel) |

Notes:

- LCSC states that it does not accept orders from Ukraine, so its prices are used only as a reference.
- JLCPCB boards are delivered to Ukraine through forwarding services; assembled boards may not be accepted, so the design must also allow hand assembly.
- TME (Poland) accepts orders from Ukraine but warns of delays. As of December 2026 it does not list the IP5306 or the W25Q256, and the STM32F405RGT6 is listed as hard to obtain with no stock. TME is therefore a secondary source; Ukrainian shops and marketplaces come first.

## Open questions

- [ ] First 2–3 target platforms: which flight controllers, ESCs and receivers are most common in the field
- [ ] Connector type for the USB host port to the drone (USB-C receptacle + cable, or other)
- [ ] Power IC: IP5306 light-load shutdown (see [decisions.md](decisions.md)). The standard IP5306 is sold in Ukraine; the IP5306-I2C variant was not found there
- [ ] Flash capacity: 32 MB or 64 MB (same SOIC-16 footprint)
- [ ] A second EU source for the STM32F405 and the W25Q256 (TME does not stock them)
- [ ] VBUS switch with current limiting and reverse-current blocking; TVS array for the JST-SH lines
- [ ] Operating temperature range
- [ ] Confirm the numeric requirements by measurement
