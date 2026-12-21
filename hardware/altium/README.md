**English** | [Українська](README.ua.md)

# Altium Designer project

## Project files

The files below make up the Altium project as it is laid out in this folder; they are added as each design stage is completed (see [Status](../../README.md#status)).

| File | What it is |
| --- | --- |
| `FieldFlash.PrjPcb` | project file: ties together all schematic sheets, the board and settings |
| `00_Top.SchDoc` … `06_UI.SchDoc` | hierarchical schematic sheets, one per functional block |
| `FieldFlash.PcbDoc` | printed circuit board: layer stack, rules, placement, routing |
| `FieldFlash.OutJob` | output set: Gerber, drill, BOM, PDF, STEP, 3D |
| `libraries/` | `FieldFlash.SchLib`, `FieldFlash.PcbLib` and component STEP models |

## Schematic sheets

| Sheet | Block |
| --- | --- |
| `00_Top` | top level, connections between blocks |
| `01_MCU` | STM32F405, 8 MHz and 32.768 kHz crystals, decoupling, VCAP, VBAT, BOOT0 with recovery button, BOOT1 pull-down, battery sensing, SWD |
| `02_Power` | LiPo, TP4056 with charge status and NTC, load sharing, power switch, MT3608 boost, ME6211 LDO, RTC backup LDO, VBUS sensing, test pads |
| `03_USB_PC` | USB-C to the PC, CC 5.1 kΩ resistors, ESD, VBUS TVS and series resistor |
| `04_Target` | USB-A host port to the drone, 5 V switch, JST-SH, line protection |
| `05_Storage` | SPI NOR flash, SOIC-16 (W25Q256 / W25Q512) |
| `06_UI` | OLED module header, encoder with button |

## How to open

Open `FieldFlash.PrjPcb` in Altium Designer. The libraries are linked to the project by relative paths, so they do not need to be installed separately.

## What is not stored in git

Altium's temporary folders (`History/`, `Project Logs for …`, `__Previews/`) and the generated `Project Outputs for …` are in `.gitignore`. Final manufacturing files go into [`../outputs/`](../outputs/).
