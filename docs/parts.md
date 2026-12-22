**English** | [Українська](parts.ua.md)

# Parts and sources

Where every part of the schematic can be bought in Ukraine (requirement S1 in [requirements.md](requirements.md): at least two sources). Checked on 21 December 2026 on [Prom.ua](https://prom.ua) (a marketplace: two different sellers count as two sources) and on [RCS Components](https://www.rcscomponents.kiev.ua) (Radiomag). Prices are per piece in UAH as listed that day, without delivery. They are snapshots and change often: treat them as estimates and re-check before ordering.

Status: **2+** = at least two sellers list the exact part; **1** = one seller or a close variant only; **open** = not found, or the listed part does not fit the footprint. RCS often lists "on order, 14–60 days": its rows count only as a second source, not as stock.

## Active parts and connectors

| Reference | Part | Sources found (UAH) | Status | Note |
| --- | --- | --- | --- | --- |
| U6 | STM32F405RGT6 | Prom: Тепла крихта 365, Allchips 457, RADIOBOX 550; RCS: 1269 on order, 21–31 days | 2+ | Requirement S3: buy only from a seller that guarantees genuine parts. The Prom prices are far below RCS and TME, and Allchips also lists a used ("б/в") unit at 330: ask the seller for the batch and the datasheet marking before buying. TME lists the part as hardly available. |
| U12 | W25Q256JVFIQ | none in stock; alternative W25Q256FVFG: Prom: імпорттайм 252, М-Сервіс 300 (a 90 UAH listing exists and looks too cheap to be genuine) | 1 | The FV is the older version of the same chip in SOIC-16. Before using it, compare its pin 3, the QE bit default and the 4-byte address commands with the JV datasheet (see decisions.md). |
| U1 | TP4056 | Prom: Collide 9, Магазин Радіодеталей 12, Printek 14.6; KLY-SHOP sells "TP4056-42-ESOP8" 48 (pack of 2); RCS: TP4056 SOP-8 | 2+ | Most listings are plain SOP-8. Our footprint has the exposed pad (ESOP-8): ask for the ESOP-8 version or check the underside of the package; see footprints.md. |
| U2, U3 | ME6211C33M5G | Prom: Epstik 7.8, ЗНАКОМО 10.5; RCS: on order, 14–28 days | 2+ | |
| U4 | MT3608 | Prom: РадіоЗнам 5, Epstik 8.3, Allchips 9.9; RCS: SOT-23-6 chip listed | 2+ | Marking varies (B628x): any maker is fine, the pinout is the same. |
| U7 | SY6280AAC | Prom: Epstik 11.3, ЗНАКОМО 16.5, RADIOBOX 20; RCS: on order, 31–60 days | 2+ | |
| U5, U8–U11 | USBLC6-2SC6 | Prom: Printek 6.2, КОНДЕНСАТОР 8.1, Філур 27.5; RCS: listed | 2+ | Five per board. |
| Q1 | AO3401A | Prom: PLUM market 0.9, Магазин Радіодеталей 3, Epstik 4.7 and more; RCS | 2+ | |
| D2, D3 | SS34 | Prom: Printek 2.25 (SMA), Філур 10.5; RCS: SMA by two makers, SMC by another | 2+ | Some sellers list SS34 in SMB or SMC: the footprint is SMA, so confirm the package before buying. |
| D5 | SMAJ5.0A | Prom: КОНДЕНСАТОР 3.4, Філур 5.5, LeChat 7.5; RCS: Littelfuse listed, Diodes on order (min 140) | 2+ | |
| FB1 | BLM18PG121SN1 | Prom: Філур 3.7 (BLM18PG121SN1D) | 1 | Find a second seller or pick an equal 0603 bead (120 Ω at 100 MHz, ≥ 0.5 A). |
| J2 | HRO TYPE-C-31-M-12 | Prom: Філур 18.3; generic 16-pin receptacles at 5–42; RCS: listed, out of stock | 2+ | Generic ones must be compared with the HRO drawing (footprints.md). |
| J4 | USB-A, right angle, THT, flat (DS1095-WNR0 or Molex 67643) | Prom: DS1095-WNR0 at Giga.LUXE, 30 pcs for 2 900; Molex 67643-0910 (20 pcs, 3 100) at Giga.LUXE and 67643-3910 (20 pcs, 3 600) at Iskra; RCS Components: DS1095-01-WNR0 on order, 16.96 without VAT, from 78 pcs, 31–60 days | 2+ | Sold only in packs. The drawing checked is DS1095-WNR0. GCT USB1125 does not fit this footprint and is marked "not recommended for new designs". |
| J5 | JST SM08B-SRSS-TB | RCS: SM08B-SRSS-TB(LF)(SN), on order 14–28 days; Prom: only BM08B (top entry) and the SM series in other pin counts | 1 | The side-entry SM08B is the footprint. The BM08B has another pin layout: do not substitute. Ready cables with an 8-pin SH plug cost about 24 (Prom). |
| J1 | JST S2B-PH-K-S | Prom: Spot 118, Houzee 121, OnWay 123 (packs of 5) | 2+ | Mounted on the bottom side. The battery comes with its own plug: match the plug and the polarity. |
| J3 | 5-pin 2.54 mm header (SWD) | Prom: pin strips 2.54 mm from 3.5 (TRACKER-PI), 18 for 1×40 (LeChat), more | 2+ | Changed in December 2026 from 1.27 mm: the common 2.54 mm strip fits ST-Link Dupont cables. Left unfitted in a finished device (too tall for the case). |
| J6 + OLED | 0.96" I2C OLED module, 4 pins | Prom: MENstudio 120, magaz_ua23 169 | 2+ | Some modules use the SSD1315 instead of the SSD1306; the driver must handle both. |
| SW3 | EC11 encoder with button | Prom: Магазин Радіодеталей 28, Колайдер 28, Printek 52; RCS: 95 | 2+ | Take the 20-pulse, 20-detent version with a shaft that fits the 20 mm footprint. |
| SW1 | slide switch, SPDT (C&K OS102011MS2Q footprint) | Prom: C&K 156–160 (December, earlier check); cheap MSK-12C02 at 5; RCS: out of stock | 1 | The MSK-12C02 is not pad-compatible. Decide: keep the C&K, or change the footprint to a cheap switch. |
| SW2 | BOOT0 button, PTS810 | Prom: two listings, both unavailable | temporary gap | Keep the design part; Omron B3S-1000P (ЗНАКОМО 63) is a different footprint, use it only if the gap lasts. |
| TH1 | NTC 10 kΩ, B3950, wire leads | Prom: Dancoshop 19 (MF52D), IT Electronics 35 | 2+ | |
| BT | LiPo 1S 500–1000 mAh with protection board | Prom: 400 mAh with PCM 84, 4000 mAh with PCM 325; none in the 500–1000 mAh range yet | open | The cell must have a protection board (decisions.md). |
| L1 | 4.7 µH, ≥ 2 A, 5020 class (NR5020) | not found in December 2026; 4.7 µH 6045 parts exist (generic ~25.5, TDK VLS6045EX-4R7M in a kit) | temporary gap | Keep the design part: Taiyo Yuden NRS5020T4R7MMGJ or Sunlord SWPA5020S4R7MT, wait for stock or order from the EU. The 6045 parts do not fit this footprint. |

## Crystals

| Reference | Part | Sources found (UAH) | Status | Note |
| --- | --- | --- | --- | --- |
| Y1 | 8 MHz, 12 pF, 3225 4-pin | none | open | Only 24–27 MHz parts in this size, an 8 MHz ceramic resonator, and 8 MHz HC-49SM (different footprint). |
| Y2 | 32.768 kHz, 6 pF, 3215 | none with 6 pF | open | Sellers list 12.5 pF parts. The STM32F4 oscillator is made for a low load capacitance: do not swap in 12.5 pF without checking AN2867 and the load capacitors. ЗНАКОМО has an ABS25 6 pF crystal (8×3.8 mm, 55) in another package. |

## Passives

Resistors 0603, capacitors 0603, with 1206 for C7, C8, C26, R8 and R44. The Prom and RCS catalogues list these in bulk, but only part of the range was checked one by one:

| Value | Result |
| --- | --- |
| 100 nF, 1 µF, 10 kΩ, 100 kΩ, 1 kΩ, 100 Ω, 5.1 kΩ, 4.7 kΩ | common values: not checked one by one |
| 0.47 Ω 1206 (R44) | Prom: BestMarketTrading 2; the others listed are leaded power resistors |
| 560 kΩ 0603 (R5) | Prom: only a 5000 pcs reel (technoWatt, 400) |
| 5.6 pF, 15 pF 0603 (C20–C23) | 5.6 pF found only in 0805 and leaded form |
| 22 µF 1206 (C7, C8, C26), 10 µF 0603 (C1, C2), 4.7 µF 0603, 120 kΩ, 75 kΩ | not found in this pass |
| LED 0603, red (D1) | Prom: several listings, all unavailable |

Capacitors of 10 µF and more lose capacity under DC bias: take parts rated at least 10 V (footprints.md).

## What this changes

1. **Open items:** Y1 and Y2 (crystals), SW1 and the battery need a decision. L1 and SW2 are only out of stock for now: the design keeps its parts and does not change for a temporary gap. J3 became a 2.54 mm header (a design choice for ST-Link cables).
2. **To check before ordering:** genuine STM32 and Winbond chips (S3), the exposed pad of the TP4056, the SS34 package, the FC-135R crystal in Europe (a distributor that ships to Ukraine).
3. A rough sum of the listed prices for the chips, connectors, OLED, encoder, switch and battery is about 1500 UAH per board at the Prom prices, without passives, the PCB and delivery (a crude estimate, not a quote).
