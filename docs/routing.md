**English** | [Українська](routing.ua.md)

# PCB routing

Four layers, December 2026. Every net is connected. DRC reports no errors and no warnings, and the board matches the schematic. The board has not been manufactured or measured yet.

The tracks were laid by scripts written for this board, not by hand. The boost converter, the crystals and the paths of both USB pairs were set by coordinates; the scripts found the paths of the other nets. Review the board in KiCad before ordering.

## Layers

| Layer | Purpose |
| --- | --- |
| F.Cu | parts, signals, both USB pairs, power tracks, ground pour |
| In1.Cu | solid ground, no tracks |
| In2.Cu | solid 3.3 V, no tracks |
| B.Cu | signals, some power tracks, ground pour |

The stack-up in the board file: 1.6 mm, 0.21 mm of 7628 prepreg between each outer layer and its inner plane, 35 µm outer and 15 µm inner copper. These are typical JLCPCB values; confirm them in the manufacturer's calculator before ordering.

| F.Cu | B.Cu (seen through the board) |
| --- | --- |
| ![Top copper](images/pcb-top.png) | ![Bottom copper](images/pcb-bottom.png) |

| In1.Cu, ground | In2.Cu, 3.3 V |
| --- | --- |
| ![Ground plane](images/pcb-in1-gnd.png) | ![3.3 V plane](images/pcb-in2-3v3.png) |

Orange: power. Light blue: USB. Red: signals. Grey: ground tracks. Green: copper pour.

## Track widths

| Nets | Width | Exceptions |
| --- | --- | --- |
| VSYS, VBAT, 5V_BOOST, TGT_VBUS | 0.8 mm | 0.6 mm at the MT3608 input and between paired vias; 0.3 mm in short sections next to small pads |
| MT3608 switch node | 1.0 mm | — |
| VDDA, both VBUS nets | 0.5 mm | 0.25 mm next to small pads |
| 3.3 V | inner plane | 0.25–0.5 mm from each pad to its via |
| USB pairs | 0.2 mm, 0.2 mm gap | — |
| Signals | 0.2 mm | — |

## USB pairs

| Pair | D+ | D− | Vias |
| --- | --- | --- | --- |
| To the PC | 50.2 mm | 46.2 mm | 0 |
| To the drone | 48.6 mm | 46.3 mm | 0 |

The ground plane runs under both pairs along their whole length, except for the holes of the USB-A pins. By a common approximate formula the pairs come to about 110 Ω (estimate) instead of 90 Ω; that is acceptable at 12 Mbit/s. The lengths include the links between the double USB-C contacts and through the ESD arrays.

## Known compromises

- **Tracks under the battery.** The bottom has power and signal tracks and vias where the LiPo lies. Put an insulating sheet (for example Kapton) over the whole battery pocket; solder mask alone is not enough.
- **32 kHz crystal.** OSC32_OUT has two vias and a short section on the bottom, because only one track fits between the 8 MHz crystal and the MCU pins.
- **SPI to the flash:** 14 to 27 mm, at most two vias per line. Start at a low clock and raise it on the prototype.
- **Vias close to pads.** About 40 vias sit 0.05 to 0.15 mm from a pad, because there is no room to move them. They are covered with solder mask. When soldering by hand, watch that solder does not run onto them.
- **Part references.** 50 small parts have no reference on the board, because there is no room for it. Use the assembly drawing below.

## Assembly drawing

Pin 1 is orange; for diodes and LEDs it is the cathode. J2 and SW3 have no pin 1. J1 is on the bottom.

![Assembly drawing](images/pcb-assembly.png)

## Before ordering boards

- Check the footprints against the parts actually bought, first of all those marked `check` in [footprints.md](footprints.md) (U1, D2, D3, L1, SW1), and the J1 polarity against the battery cable.
- Check the pin order of the OLED module: the board has GND, 3V3, SCL, SDA. Some modules swap the first two.
- Check in the USB-A and encoder drawings whether their metal bodies touch the board: tracks and vias run under both.
- Generate Gerber files with all four copper layers and check them in a separate viewer.
