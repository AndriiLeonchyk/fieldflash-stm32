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
| Profiles stored on the device | 30–60 | estimate: 64 MB flash, images up to 2 MB |
| Board size | ~45×75 mm | |
| Enclosure size | ~50×82×16 mm | |
| Radio modules | none | security requirement |
| Operating temperature | to be defined | open question |

## Constraints

- Only own or permitted firmware; closed vendor firmware is not supported.
- No Wi-Fi, Bluetooth or any other radio.

## Open questions

- [ ] First 2–3 target platforms: which flight controllers, ESCs and receivers are most common in the field
- [ ] Connector type for the USB host port to the drone (USB-C receptacle + cable, or other)
- [ ] Power IC: IP5306 light-load shutdown (see [decisions.md](decisions.md))
- [ ] VBUS switch with current limiting and reverse-current blocking; TVS array for the JST-SH lines
- [ ] Operating temperature range
- [ ] Confirm the numeric requirements by measurement
