**English** | [Українська](README.ua.md)

# FieldFlash

**A pocket-sized field programmer for drones and UGVs, built on the STM32F405.**
It flashes and configures vehicles without a laptop, without a phone and without any radio — using only the unit's own verified, digitally signed firmware.

This repository holds the complete product design: the printed circuit board in **Altium Designer** (schematic, layout, 3D model, manufacturing files), the embedded firmware in C, and a Python tool that prepares and signs firmware profiles. The core of the project is the hardware design in Altium — from requirements and component libraries to Gerber files and a 3D render of the finished device. The same board is also kept as a KiCad project, so anyone can open and build it without a paid licence.

> **Design principle:** the device must be easy to assemble and every component must be easy to buy in Ukraine. See [Designed to be built in Ukraine](#designed-to-be-built-in-ukraine).

---

## Contents

- [Why](#why)
- [How it is used](#how-it-is-used)
- [What it flashes](#what-it-flashes)
- [How the device is built](#how-the-device-is-built)
- [Key decisions and why](#key-decisions-and-why)
- [Designed to be built in Ukraine](#designed-to-be-built-in-ukraine)
- [Altium design workflow](#altium-design-workflow)
- [Repository structure](#repository-structure)
- [Status](#status)
- [Security](#security)
- [License](#license)

---

## Why

**Goal:** in one minute, restore any supported drone or UGV to the unit's reference firmware and settings — wearing gloves, in freezing weather, without a laptop.

Today this takes a laptop, or a phone with an app and firmware downloaded from the internet. A laptop is bulky and drains fast in the cold, the phone is needed for other tasks, and Wi-Fi/Bluetooth adapters emit RF and widen the attack surface. On top of that, every operator can flash "their own" version — and the fleet stops being uniform.

FieldFlash is a tool **for a unit**, not for a single pilot: an administrator prepares and signs a set of profiles, and the device in the field flashes only those and keeps a log.

| | Laptop / phone | FieldFlash |
| --- | --- | --- |
| What you carry | laptop or phone + cables | one pocket device |
| Radio (Wi-Fi/BT) | often yes | none |
| Firmware source | internet, any version | only the unit's signed profiles |
| Operation in gloves | hard | rotary encoder with push button |
| Flashing log | no | yes |

## How it is used

```
1. Switch on  →  2. Plug in the cable  →  3. Pick a profile  →  4. Press the button
                        │                       ▲                      │
                        ▼                       │                      ▼
              detect board and vehicle ──► only compatible     verify signature → flash
                        type                profiles shown     → verify written image
                                                               → write parameters
                                                               → log entry → "DONE"
```

The device detects the connected board and shows **only compatible** profiles. The board alone does not say what vehicle it is in — the same flight controller can fly a multicopter or a fixed-wing — so for ArduPilot the device also reads the vehicle type over MAVLink before flashing and offers only profiles for that type. If the board has no firmware to ask, the operator confirms the vehicle type on the screen. Betaflight and INAV profiles are matched by board.

**How profiles get into the device.** When connected to a PC, FieldFlash appears as a USB drive with an `INBOX` folder. The administrator copies a signed `.pkg` package there. After safe removal, the device verifies the signature, format and compatibility, and only then moves the package into internal working storage. The result of the check is written to `REPORT.TXT` on the same drive. The simplicity of a USB stick is kept, but an unverified file never reaches the working storage.

## What it flashes

| Target | Firmware | Interface | Image size (estimate) |
| --- | --- | --- | --- |
| Multicopters (quad to octo) | ArduCopter | USB, ArduPilot bootloader protocol, `.apj` | ~0.8–1 MB and more |
| Fixed-wing | ArduPlane | USB, same | ~1–2 MB |
| UGVs on ArduPilot | ArduRover | USB, same | ~1–2 MB |
| FPV drones | Betaflight / INAV | USB DFU | ~0.4–0.5 MB |
| ESCs | Bluejay / AM32 | through the flight controller (passthrough) over USB; signal wire, half-duplex, as a fallback | small |
| Receivers | ExpressLRS | UART | small |
| Any STM32 | — | SWD | — |
| Parameters | `.param` | MAVLink after flashing | a few KB |

A full ArduPilot flash takes roughly 15–60 s (limited by the target's own flash memory); parameters take seconds. Closed vendor firmware is not supported.

**ESCs need the drone's battery.** FieldFlash powers only the flight controller over USB. ESCs are powered from the drone's main battery, so it must be connected while ESC firmware is flashed — both through the flight controller (passthrough) and over the direct signal wire. The device reminds the operator on the screen before an ESC flash.

## How the device is built

```mermaid
flowchart LR
    PC["Admin PC<br/>USB-C"] -->|USB OTG FS<br/>INBOX drive| MCU
    PC -->|VBUS 5 V| CHG
    BAT["LiPo 1S<br/>500–1000 mAh"] <--> CHG["TP4056 charger<br/>+ load sharing"]
    CHG -->|VSYS 3.0–5 V| LDO["ME6211<br/>3.3 V LDO"]
    PWR["Power switch"] -.->|CE| LDO
    LDO -->|3.3 V| MCU["STM32F405RGT6<br/>LQFP64"]
    CHG -->|VSYS| BOOST["MT3608 boost<br/>5 V, on demand"]
    MCU -.->|EN| BOOST
    BOOST -->|5 V| SW["Current-limited<br/>power switch"]
    SW -->|VBUS| TUSB["USB-A port<br/>to drone"]
    MCU -->|USB OTG HS<br/>embedded FS PHY| TUSB
    MCU -->|SPI1| FLASH["SPI NOR flash<br/>32–64 MB"]
    MCU -->|I2C1| OLED["0.96-inch OLED module"]
    ENC["Rotary encoder<br/>with button"] -->|TIM2| MCU
    MCU -->|UART · SWD · NRST · ESC| JST["JST-SH 8-pin<br/>to drone"]
```

| Block | Component | Role |
| --- | --- | --- |
| Microcontroller | STM32F405RGT6, LQFP64 | two USB controllers: one as a device for the PC, one as a host for the drone; 192 KB RAM |
| Storage | W25Q256 (32 MB) by default, W25Q512 (64 MB) on the same SOIC-16 footprint | FAT drive (~4 MB) for `INBOX` + LittleFS for verified profiles; about 30 profiles in 32 MB, about 65 in 64 MB (estimate) |
| Power | LiPo 1S 500–1000 mAh, TP4056, MT3608, ME6211, slide switch | USB charging (also while switched off), 5 V for the target only while flashing, 3.3 V for logic; the switch turns the device fully off |
| Clock | 32.768 kHz crystal, always-on backup LDO for the RTC | real time in the flashing log, kept while the device is off |
| User interface | 0.96" OLED module (I2C, 4 pins), rotary encoder with button, LED | works in gloves, readable outdoors |
| Connectors | USB-C (PC), USB-A receptacle (drone), JST-SH 8-pin | USB flashing with the operator's usual cable, UART, SWD, ESC |

Board size is about 45×75 mm; the enclosure is about 50×82×20 mm, with a pocket for a battery of up to 34×50×6 mm under the board.

The full microcontroller and connector pinout is in [docs/pinout.md](docs/pinout.md).

## Key decisions and why

| Decision | Why |
| --- | --- |
| No laptop, no phone, no radio | the phone is needed for other tasks in the field; wireless adapters emit RF; smaller attack surface |
| STM32F405RGT6 in LQFP64 | two USB controllers (to the PC and to the drone); the same F4 family used in many flight controllers; LQFP is easier to solder and inspect than QFN |
| On-board SPI flash instead of microSD | smaller; a card cannot be lost or swapped |
| Loading "like a USB stick" via `INBOX` | familiar to the administrator, yet only verified files reach working storage |
| Discrete charger + boost + LDO instead of a power-bank IC | no light-load auto-shutdown; 5 V boost runs only while flashing; all parts sold in Ukraine; estimated ~7 mAh per flash → 50–60 flashes per charge |
| Encoder + OLED | operation in gloves without a touchscreen |
| 4-layer, 1.6 mm board | parts and signals outside, solid ground and 3.3 V planes inside: every signal has a short return path |
| Parts available in Ukraine, hand-solderable packages | the goal is two sources reachable from Ukraine for every part (open items are listed in `docs/parts.md`); 0603 passives (1206 where voltage derating or current needs it) and leaded ICs allow hand assembly |

More detail with calculations is in [docs/decisions.md](docs/decisions.md); numeric requirements are in [docs/requirements.md](docs/requirements.md).

## Designed to be built in Ukraine

**Goal:** anyone with an ordinary soldering iron must be able to assemble FieldFlash from parts that can be bought in Ukraine today — without waiting for a foreign distributor and without special equipment.

A field tool is only useful if it can be built, repaired and replicated where it is used. The first component selection was based on prices from a large Chinese distributor, which turned out not to accept orders from Ukraine; one part was also not sold in Ukraine at all. The component list was therefore reviewed against what Ukrainian shops actually stock, and several parts were changed.

### What was changed and why

| Before | After | Why |
| --- | --- | --- |
| IP5306 power-bank IC | TP4056 charger + MT3608 boost + ME6211 LDO + AO3401 / SS34 load sharing | the IP5306 switches its output off at light load, and the I2C variant that fixes this is not sold in Ukraine; the new parts are sold by several Ukrainian sellers and are easy to solder |
| W25Q512 flash only (64 MB) | SOIC-16 footprint for W25Q256 (32 MB) or W25Q512 (64 MB) | the W25Q256 is cheaper and easier to find in Ukraine; the same footprint takes either chip, so capacity is chosen at purchase time without changing the board |
| 0402 passives considered for size | 0603 passives | can be soldered and reworked with an ordinary iron |
| any package | leaded packages only: SOIC, SOP, SOT, LQFP | pins are visible, so every joint can be inspected and fixed by hand; QFN, WSON or BGA only when there is no leaded alternative |
| USB-C or other port to the drone | through-hole USB-A receptacle | soldered with any iron and mechanically strong; operators already carry USB-A to USB-C and USB-A to micro-USB cables; a host port needs no USB-C CC logic |
| bare OLED panel on a flex cable | ready-made 0.96" OLED module (I2C, 4 pins) | sold in almost every Ukrainian electronics shop; the panel, its booster capacitors and pull-ups are already on the module; only four pins to solder |

### Rules every component follows

1. **Two sources in Ukraine.** Each part is available from at least two sellers reachable from Ukraine — a Ukrainian shop or marketplace, or an EU distributor that ships to Ukraine.
2. **Drop-in alternatives.** Where possible a part has a replacement with the same footprint, so a shortage never forces a board redesign.
3. **Genuine parts.** The microcontroller and memory are bought only from sellers that guarantee original components.
4. **Hand assembly.** Packages and spacing allow assembly with a soldering iron; machine assembly is an option, not a requirement.
5. **Few unique parts.** The same capacitor and resistor values are reused everywhere, so there are fewer items to buy and stock.

The full list of sourcing requirements is in [docs/requirements.md](docs/requirements.md#sourcing); the power-chain change with calculations is in [docs/decisions.md](docs/decisions.md).

## Altium design workflow

The hardware is designed in Altium Designer following one method: **goal → numeric requirements → functional blocks → component selection checked by calculation → schematic → board → manufacturing files.**

### 1. Component libraries — `hardware/altium/libraries/`

Each component gets a schematic symbol (`.SchLib`), a footprint (`.PcbLib`) and a 3D model (STEP). Footprints are built from the land patterns recommended in the manufacturers' datasheets rather than taken on trust from the internet; STM32 pin assignments are checked against STM32CubeMX.

### 2. Schematic — `hardware/altium/*.SchDoc`

A hierarchical schematic, one sheet per functional block:

| Sheet | Contents |
| --- | --- |
| `00_Top` | top level: connections between blocks |
| `01_MCU` | STM32F405, 8 MHz and 32.768 kHz crystals, power decoupling, VCAP, VBAT, BOOT0 with recovery button, BOOT1 pull-down, battery voltage divider, own SWD |
| `02_Power` | LiPo, TP4056 charger with charge status and a charge temperature window (NTC), load sharing, power switch, MT3608 5 V boost, ME6211 3.3 V LDO, always-on RTC backup LDO, PC detection on VBUS, test pads |
| `03_USB_PC` | USB-C to the PC, 5.1 kΩ resistors on CC1 and CC2, ESD protection, TVS and series resistor against surges on VBUS |
| `04_Target` | USB-A host port to the drone, current-limited 5 V switch, JST-SH connector, series resistors and TVS |
| `05_Storage` | SPI NOR flash (W25Q256 / W25Q512) |
| `06_UI` | OLED module header, encoder with button |

### 3. Board rules

Before routing, design rules are set so that DRC catches errors automatically:

- USB differential pairs — routed as pairs, short, without vias, over the solid inner ground. The link is USB 2.0 Full Speed (12 Mbit/s), so traces of a few centimetres are electrically short and an exact 90 Ω is not required;
- 5 V power traces to the drone — at least 0.8 mm wide;
- clearances and minimum sizes — matched to the PCB manufacturer's capabilities;
- layer stack: 4 layers (signals, ground, 3.3 V, signals), FR-4, 1.6 mm.

### 4. Placement and routing — `hardware/kicad/FieldFlash.kicad_pcb`

Routing goes from the most critical nets to the least critical:

1. **USB** — short, length-matched pairs with no vias and ground pour on both sides, ESD protection next to the connector.
2. **Crystal** — right next to PH0/PH1, solid ground underneath.
3. **MCU power** — 100 nF next to every VDD pin (no further than 2–3 mm; power enters the capacitor pad first), VDDA through a ferrite bead, 2.2 µF on VCAP1/VCAP2.
4. **SPI to flash** — short.
5. **Power circuits** — compact MT3608 switching loop (input capacitor, inductor, diode, output capacitor close together), wide 5 V traces.
6. All other signals.

The first inner layer is a solid ground plane without tracks; every ground pad has a via to it close by.

### 5. Checks and manufacturing files — `hardware/outputs/`

After a clean DRC/ERC, a single script, `hardware/outputs/build.py`, generates everything needed for manufacturing and review:

- Gerber and drill files;
- bill of materials (BOM) and pick-and-place file for automated assembly;
- schematic and board drawings as PDF;
- STEP model of the board for enclosure design;
- 3D renders of the board.

### 6. Enclosure — `hardware/mechanical/`

The board's STEP model from `hardware/outputs/` is imported into FreeCAD / Fusion 360, where the enclosure (PETG or TPU) is designed around it, with a window for the OLED and an opening for the encoder.

## Repository structure

```
fieldflash-stm32/
├── README.md                 this file (README.ua.md — in Ukrainian)
├── LICENSE                   MIT license (code and documentation)
├── docs/                     project documentation
│   ├── requirements.md       numeric requirements
│   ├── decisions.md          key decisions and calculations
│   ├── pinout.md             STM32 and drone connector pinout
│   ├── footprints.md         footprint status of every part
│   ├── package-format.md     layout of the signed .pkg and time files
│   ├── parts.md              where to buy each part in Ukraine (two sources)
│   ├── routing.md            PCB routing: widths, USB pairs, known compromises
│   └── images/               renders, schematic and board screenshots
├── hardware/                 hardware
│   ├── LICENSE               CERN-OHL-P-2.0 license (hardware)
│   ├── altium/               Altium Designer project
│   │   └── libraries/        symbols, footprints, 3D models
│   ├── kicad/                the same board in KiCad
│   ├── outputs/              Gerber, BOM, PDF, STEP, renders
│   └── mechanical/           enclosure
├── firmware/                 STM32 firmware in C
│   ├── core/                 hardware-independent logic
│   ├── platform/             STM32-specific code (HAL, USB, SPI, display)
│   ├── tests/                host tests for core/
│   └── cubemx/               STM32CubeMX project (pinout, clocks)
└── tools/                    Python tool
    ├── fieldflash_pkg/       building and signing .pkg packages
    └── tests/                tests and signed reference files
```

Every document has a Ukrainian version next to it, with the `.ua.md` suffix. Every main folder has its own `README.md` (and `README.ua.md`) explaining what it contains and how to work with it. The English version is the primary one.

## Status

- [x] Concept, requirements, architecture and component selection
- [x] Pinout verified in STM32CubeMX ([`firmware/cubemx/FieldFlash.ioc`](firmware/cubemx/FieldFlash.ioc))
- [ ] Component libraries in Altium
- [x] Schematic — in KiCad: all six sheets (`01_MCU` … `06_UI`) drawn and ERC-checked (0 violations)
- [x] Board placement and routing — in KiCad, on four layers (DRC: 0 errors, 0 warnings)
- [x] Manufacturing files and 3D render ([`hardware/outputs/`](hardware/outputs/)); the board has not been manufactured or measured yet
- [ ] Enclosure
- [ ] Firmware: SWD, menu, USB DFU, ArduPilot protocol, MAVLink
- [x] Python tool for `.pkg` packages ([`tools/`](tools/), format in [docs/package-format.md](docs/package-format.md)); not tried with real firmware releases yet

## Security

- The device flashes only **own or permitted** firmware carrying the unit's digital signature. The private key is held only by the administrator; the device contains only the public key.
- Old profiles cannot be replayed: every package carries a version number, and the device rejects a package older than the highest version it has accepted for that profile. A new device, or one whose profiles were all erased, has nothing to compare with. To roll back on purpose, the administrator signs the older firmware again as a new version.
- No radio modules — the device cannot be detected or attacked over the air.
- After the programmer itself is flashed, flash read-out protection is enabled (RDP level 1). Updates are made only by the administrator; a BOOT0 button allows recovery after a failed update. A later bootloader will accept only signed updates. See [docs/decisions.md](docs/decisions.md#protecting-the-programmer-and-updating-its-firmware).
- If the device may be lost or captured, the menu item "Erase all profiles" wipes the profiles, the log and the `INBOX` drive. Profiles will later be encrypted with a per-device key, so erasing the key makes them unreadable at once.
- The project is not intended to, and does not help, bypass read-out protection or signature checks of third-party firmware.

## License

© 2026 Andrii Leonchyk.

| Part | License | File |
| --- | --- | --- |
| Hardware: schematic, board, libraries, manufacturing files, enclosure (`hardware/`) | CERN Open Hardware Licence v2 — Permissive (CERN-OHL-P-2.0) | [hardware/LICENSE](hardware/LICENSE) |
| Firmware, Python tool, documentation (everything else) | MIT | [LICENSE](LICENSE) |

Both licenses allow free use, modification and manufacturing of the device, including commercially, provided the attribution is kept.
