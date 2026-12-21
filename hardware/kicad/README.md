**English** | [Українська](README.ua.md)

# KiCad project

The same FieldFlash board, kept as a KiCad project alongside the Altium one.

**Why two tools.** Altium Designer is the main design tool of this project. KiCad is free and open source, so anyone can open, change and manufacture the board without a licence — which matters for a device that must be easy to build and repair in Ukraine (see [Designed to be built in Ukraine](../../README.md#designed-to-be-built-in-ukraine)).

## Project files

Added as each design stage is completed:

| File | What it is |
| --- | --- |
| `FieldFlash.kicad_pro` | project file |
| `FieldFlash.kicad_sch` and sheet files | hierarchical schematic with the same sheets as the Altium project (`00_Top` … `06_UI`); the root file `FieldFlash.kicad_sch` plays the role of `00_Top`, each block is its own file, for example `02_Power.kicad_sch` |
| `FieldFlash.kicad_pcb` | printed circuit board |
| `libraries/`, `sym-lib-table` | project symbols (`FieldFlash.kicad_sym`: SY6280AAC and the 16-pin W25Q256JV, which are not in the KiCad library), footprints (`.pretty/`) and 3D models |

## Schematic progress

| Sheet | State |
| --- | --- |
| `FieldFlash.kicad_sch` (`00_Top`) | links `01_MCU`, `02_Power`, `03_USB_PC`, `04_Target` and `05_Storage`; other sheets are added as they are drawn |
| `01_MCU.kicad_sch` | done: STM32F405RGT6, 8 MHz and 32.768 kHz crystals, decoupling, VDDA ferrite filter, VCAP, BOOT0 with recovery button, BOOT1 pull-down, NRST capacitor, 5-pin SWD header, battery divider, charger status resistors, status LED; lines to the target port are hierarchical labels; OLED and encoder lines still end in local net labels until `06_UI` is drawn |
| `02_Power.kicad_sch` | done: charger with NTC, load sharing, 3.3 V and RTC LDOs, 5 V boost, VBUS sensing, test pads |
| `03_USB_PC.kicad_sch` | done: USB-C receptacle, CC resistors, USBLC6-2SC6 |
| `04_Target.kicad_sch` | done: SY6280AAC current-limited 5 V switch with port voltage sensing, USB-A receptacle, JST-SH 8-pin connector, 100 Ω series resistors, USBLC6-2SC6 ESD protection, VTref divider |
| `05_Storage.kicad_sch` | done: W25Q256JVFIQ in SOIC-16, 100 nF, pull-ups on /CS and on /WP, /HOLD and /RESET |
| `06_UI` | to do |

Expected ERC result until those sheets are drawn: 5 `isolated_pin_label` warnings for the local net labels on `01_MCU` that wait for `06_UI` (OLED, encoder). Any other message is a real problem.

## Keeping the two projects in step

- The schematic sheets, net names and reference designators are the same in both tools, so the two BOMs can be compared line by line.
- Footprints are built from the same datasheet land patterns in both libraries.
- A change is made in one tool and repeated in the other before the next release of manufacturing files.

## What is not stored in git

KiCad backups (`*-backups/`), local history (`.history/`), lock files (`*.lck`), the footprint cache and per-user view settings (`*.kicad_prl`) are in `.gitignore`.
