**English** | [Українська](footprints.ua.md)

# Footprints

Status of the footprint of every part in the KiCad schematic (111 symbols, December 2026). "ok" means the footprint exists in KiCad 10 and its pad names match the symbol pins. "check" means the package must still be compared with the datasheet or the drawing of the part that will be bought, before boards are ordered.

| Reference | Part | Footprint | Status | Note |
| --- | --- | --- | --- | --- |
| U6 | STM32F405RGT6 | `Package_QFP:LQFP-64_10x10mm_P0.5mm` | ok | Pad names match the symbol pins (automatic check). |
| U12 | W25Q256JVFIQ | `Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm` | ok | Pins checked against the Winbond datasheet, section 3.3. |
| U1 | TP4056 (ESOP-8) | `Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias` | check | Body 3.9 × 4.9 mm and 1.27 mm pitch match the datasheet. The exposed pad size is not given in the datasheet copy found (a clone's); the 2.41 × 3.3 mm pad is KiCad's generic one. Compare with the drawing of the part actually bought. The pad is soldered to ground, from the bottom through the vias or with hot air. |
| U2, U3 | ME6211C33M5 | `Package_TO_SOT_SMD:SOT-23-5` | ok | Pin order comes from the KiCad symbol; confirm against the datasheet of the bought part. |
| U4 | MT3608 | `Package_TO_SOT_SMD:SOT-23-6` | ok | As above. |
| U7 | SY6280AAC | `Package_TO_SOT_SMD:SOT-23-5` | ok | Project symbol; pins checked against the datasheet (see decisions.md). |
| U5, U8–U11 | USBLC6-2SC6 | `Package_TO_SOT_SMD:SOT-23-6` | ok | Five parts of one type. |
| Q1 | AO3401A | `Package_TO_SOT_SMD:SOT-23` | ok |  |
| D2, D3 | SS34 | `Diode_SMD:D_SMA` | check | The package of an SS34 depends on the maker (SMA or SMC). Ukrainian sellers list SS34 in SMA (DO-214AC) at about 1.35–5 UAH, so the footprint fits if the order says SMA explicitly; an SMC part will not fit. |
| D5 | SMAJ5.0A (TVS) | `Diode_SMD:D_SMA` | ok | Cathode (pin 1) to VBUS_RAW, anode to ground. SMA body, same footprint as the SS34. |
| L1 | 4.7 µH, 5020 class | `Inductor_SMD:L_Taiyo-Yuden_NR-50xx_HandSoldering` | check | The footprint is for the 4.9 × 4.9 mm Taiyo Yuden NR family. Not in stock in Ukraine in December 2026 (temporary, see parts.md). Check the land pattern of the inductor actually bought. |
| Y1 | 8 MHz, 3225, 12 pF | `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm_HandSoldering` | ok |  |
| Y2 | 32.768 kHz, 3215, 6 pF | `Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm` | ok | Epson FC-135R is 3.2 × 1.5 mm. |
| FB1 | BLM18PG121SN1 | `Inductor_SMD:L_0603_1608Metric` | ok |  |
| J2 | USB-C, HRO TYPE-C-31-M-12 | `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` | ok | KiCad's own footprint for this part. Generic 16-pin receptacles must be compared with the HRO drawing (open item in requirements.md). |
| J4 | USB-A, Connfly DS1095 (flat, right angle) | `Connector_USB:USB_A_Connfly_DS1095` | ok | Pads match the Connfly drawing. Molex 67643 has the same pad positions in KiCad. Check the part actually bought before ordering boards. |
| J5 | JST SM08B-SRSS-TB | `Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal` | ok |  |
| J1 | JST PH 2 pin, side entry | `Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal` | ok | Battery connector, on the bottom side; the polarity of the bought cell's plug is checked with a meter. |
| J3 | SWD, 5 pin 2.54 mm | `Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical` | ok | Changed in December 2026 from 1.27 mm: 2.54 mm headers are easy to buy and fit the Dupont cables of a ST-Link. |
| J6 | OLED header, 4 pin 2.54 mm | `Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical` | ok | Module pin order is checked before soldering. |
| SW1 | Slide switch C&K OS102011MS2Q | `Button_Switch_THT:SW_Slide_SPDT_Straight_CK_OS102011MS2Q` | check | The footprint is for this exact part. In Ukraine it is on Prom.ua at about 156–160 UAH (two sellers, estimate); RCS Components lists it and a KLS equivalent but out of stock. A cheaper generic slide switch would need its own footprint. |
| SW2 | BOOT0 button, PTS810 | `Button_Switch_SMD:SW_SPST_PTS810` | ok | Listed in Ukraine but unavailable in December 2026 (temporary, see parts.md). |
| SW3 | EC11-type encoder | `Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm` | ok | Mounting pad MP goes to ground. |
| TH1 | NTC 10k B3950 | `Connector_Wire:SolderWire-0.25sqmm_1x02_P4.2mm_D0.65mm_OD1.7mm` | ok | Soldered on wires, glued to the cell. |
| D1, D4 | LED 0603 | `LED_SMD:LED_0603_1608Metric` | ok |  |
| TP1–TP5 | test points | `TestPoint:TestPoint_Pad_D1.5mm` | ok |  |
| R, C | passives | `R_0603`, `C_0603`; `C_1206` for 22 µF (C7, C8, C26) and `R_1206` for R8 (0 Ω) and R44 (0.47 Ω) | ok | 10 µF and 22 µF ceramics lose capacitance under DC bias: choose parts rated for at least 10 V. |

## How it was checked

- Every symbol has a footprint (no empty fields in the netlist exported by `kicad-cli`).
- All 27 distinct footprints exist in the KiCad 10 libraries, and the set of pad names of each equals the set of pin numbers of its symbol (script, no differences).
- The package of a part is not proved by the pad match; the "check" rows are the ones where the real part can differ from the footprint.
