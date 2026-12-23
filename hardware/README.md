**English** | [Українська](README.ua.md)

# Hardware

| Folder | Contents |
| --- | --- |
| [`altium/`](altium/) | Altium Designer project: schematic, board, rules, Output Job |
| [`altium/libraries/`](altium/libraries/) | project libraries: symbols, footprints, 3D models |
| [`kicad/`](kicad/) | the same board as a KiCad project, free to open and modify |
| [`outputs/`](outputs/) | generated files: Gerber, BOM, PDF, STEP, renders |
| [`mechanical/`](mechanical/) | device enclosure |

Everything in this folder is licensed under [CERN-OHL-P-2.0](LICENSE): an open hardware license created by CERN. Unlike MIT, it specifically covers schematics, boards and the manufacturing of physical devices.

Workflow: libraries → schematic → rules → placement → routing → DRC → manufacturing files → enclosure. Details are in the [Altium design workflow](../README.md#altium-design-workflow) section of the main README.
