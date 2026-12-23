**English** | [Українська](README.ua.md)

# Manufacturing files

Everything here except `build.py`, `bom_parts.csv` and the READMEs is generated from the [KiCad project](../kicad/) by one script and is not edited by hand. To rebuild after a change to the schematic or the board:

```
python hardware/outputs/build.py
```

The script needs Python 3 and KiCad 10, nothing else. It first requires a clean ERC and DRC: with a single violation it stops and leaves the old files in place. It also refills the copper zones, so the files never contain stale pours. `--fast` skips the renders and leaves the old ones.

| Folder / file | What it is | For whom |
| --- | --- | --- |
| `FieldFlash_revA_gerber.zip` | the contents of `gerber/` in one archive | upload to the PCB manufacturer |
| `gerber/` | 4 copper layers, solder mask, paste, silkscreen, outline, drill files | PCB manufacturer |
| `assembly/FieldFlash_BOM.csv` | bill of materials: quantity, part to buy, notes | purchasing, assembly |
| `assembly/FieldFlash_positions.csv` | side, position and rotation of the surface-mount parts | automated assembly |
| `FieldFlash_Schematic.pdf` | schematic, 7 pages | review without KiCad |
| `FieldFlash_PCB.pdf` | board drawings at 2:1, one layer per page (list below) | review without KiCad |
| `FieldFlash.step` | 3D model of the board | enclosure design |
| `renders/` | 3D renders of the board | documentation |
| `bom_parts.csv` | input, edited by hand: which exact part to buy for each reference; the script stops if a value differs from the schematic | source for the BOM |

Pages of `FieldFlash_PCB.pdf`: 1 top copper, 2 inner ground, 3 inner 3.3 V, 4 bottom copper, 5 top solder mask, 6 bottom solder mask, 7 top silkscreen, 8 bottom silkscreen. Bottom layers are seen through the board, so their text is mirrored.

## Ordering the board

45 × 75 mm, 4 layers, FR-4, 1.6 mm, 1 oz (35 µm) outer and 0.5 oz (15 µm) inner copper, solder mask on both sides. The design does not depend on the surface finish; ENIG is flatter and makes the LQFP-64 easier to solder. Layer order: `F_Cu`, `In1_Cu` (ground), `In2_Cu` (3.3 V), `B_Cu`. The smallest holes are 0.2 mm (six, in the thermal pad of U1); all other vias are 0.3 mm or larger.

## Known limits

- KiCad has no 3D model for six parts: J2 (USB-C), J4 (USB-A), L1, SW3 (encoder), TH1 and U1. They are missing from the STEP file and the renders; the enclosure must take their dimensions from the datasheets.
- The positions file lists surface-mount parts only; the through-hole ones (J1, J3, J4, J6, SW1, SW3, TH1) are soldered by hand. A position is the origin of the KiCad footprint, which for J2 is not the exact centre of the part.
- Rotations in the positions file follow the KiCad convention. Assembly services often use a different zero angle for some packages, so check the orientation of every IC, diode and connector in the service's preview.
- Some parts had no seller with stock at the last check: Y1, Y2, L1, SW2, U12, J5 (on order only), D1, C22, C23 and several common capacitor and resistor values. The full state is in [docs/parts.md](../../docs/parts.md).
