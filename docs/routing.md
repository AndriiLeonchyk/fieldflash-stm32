**English** | [Українська](routing.ua.md)

# PCB routing

First pass, December 2026. Every net is connected. DRC reports no errors, no unconnected items and no differences from the schematic; 154 silkscreen warnings remain. The board has not been manufactured or measured yet.

The tracks were laid by a script written for this board, not by hand. The boost converter, the crystals and the paths of both USB pairs were set by coordinates; the script found the paths of the other nets. Review the board in KiCad before ordering.

| Top | Bottom (seen through the board) |
| --- | --- |
| ![Top copper](images/pcb-top.png) | ![Bottom copper](images/pcb-bottom.png) |

Orange: power. Light blue: USB. Red: signals. Grey: ground tracks. Green: ground pour.

## Track widths

| Nets | Width | Exceptions |
| --- | --- | --- |
| VSYS, VBAT, 5V_BOOST, TGT_VBUS | 0.8 mm | 0.6 mm at the MT3608 input and between paired vias; 0.3 mm in short sections next to small pads |
| MT3608 switch node | 1.0 mm | — |
| 3.3 V, VDDA, both VBUS nets | 0.5 mm | 0.25 mm next to small pads |
| USB pairs | 0.2 mm, 0.2 mm gap | — |
| Signals | 0.2 mm | — |

VSYS changes layers through two vias side by side.

## USB pairs

| Pair | D+ | D− | Vias |
| --- | --- | --- | --- |
| To the PC | 50.2 mm | 46.2 mm | 0 |
| To the drone | 48.6 mm | 46.3 mm | 0 |

The lengths include the links between the double USB-C contacts and through the ESD arrays.

## Known compromises

- **Ground under the MCU.** Signals cross on the bottom layer there. Ground copper covers only about 9 % of the bottom and 15 % of the top under the MCU body. The drone USB pair has no ground on the opposite layer for about half of its length (longest stretch 13 mm), the PC pair for up to 20 of 50 mm, and most of the SPI lines run without it too. There is no room for ground vias right at MCU pins 12, 18 and 63. At 12 Mbit/s USB should work (estimate); check USB, SPI and ADC noise on the prototype. Four layers with a solid inner ground would remove this problem.
- **Tracks under the battery.** The bottom has power and signal tracks and vias where the LiPo lies. Put an insulating sheet (for example Kapton) over the whole battery pocket; solder mask alone is not enough.
- **USB track width.** 0.2 mm instead of 0.3 mm: a wider PC pair does not fit without vias. Neither width gives 90 Ω on this board.
- **32 kHz crystal.** OSC32_OUT has two vias and a short section on the bottom, because only one track fits between the 8 MHz crystal and the MCU pins.
- **BOOT0 (57 mm), NRST (61 mm) and the encoder button (50 mm)** take detours. BOOT0 has a 10 kΩ pull-down.
- **SPI to the flash:** 17 to 36 mm with two vias per line. Start at a low clock and raise it on the prototype.

## Before ordering boards

- Clean up the silkscreen.
- Check the footprints against the parts actually bought, first of all those marked `check` in [footprints.md](footprints.md) (U1, D2, D3, L1, SW1), and the J1 polarity against the battery cable.
- Check in the USB-A and encoder drawings whether their metal bodies touch the board: tracks and vias run under both.
- Look at the board in the 3D viewer.
- Generate Gerber files and check them in a separate viewer.
