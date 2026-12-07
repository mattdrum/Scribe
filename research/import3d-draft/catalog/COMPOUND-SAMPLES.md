# Compound samples for the 3D object library design record

For the executor working in `/workspace/scribe-02/import3d/`: this file lists showcase compounds. The catalog rows carry the same data (`compound` field, `placements` in `catalog.json`).

## Showcase: `led-flasher-board` (components, num_id 181, priority 1)

A simple LED-flasher built from library parts placed on a `pcb`. Only placement data; no mesh of its own. Coordinates are on the board's top face in model units (board 1000 x 600, origin at the board centre, y up). Rotation is degrees about y.

| # | part | params | label | position [x, z] | rot y |
|---:|---|---|---|---|---:|
| 1 | `ic-dip` | pins=8 | U1 555 timer | [0, 0] | 0 |
| 2 | `led-5mm` | - | D1 red | [330, -120] | 0 |
| 3 | `led-5mm` | - | D2 green | [330, 120] | 0 |
| 4 | `resistor-axial` | bands=4, value=1k | R1 | [-250, -140] | 0 |
| 5 | `resistor-axial` | bands=4, value=470k | R2 | [-250, 0] | 0 |
| 6 | `resistor-axial` | bands=4, value=330 | R3 | [170, -120] | 90 |
| 7 | `resistor-axial` | bands=4, value=330 | R4 | [170, 120] | 90 |
| 8 | `capacitor-electrolytic-radial` | value=1uF | C1 | [-250, 170] | 0 |
| 9 | `capacitor-ceramic-disc` | value=10nF | C2 | [-100, 200] | 0 |
| 10 | `battery-coin` | - | BT1 | [-400, 180] | 0 |
| 11 | `switch-slide` | - | SW1 | [-400, -180] | 0 |

Board: `pcb` (shared part), params w=1000, d=600, holes=4.
Parts list: pcb + ic-dip(8) + led-5mm x2 + resistor-axial x4 + capacitor-electrolytic-radial + capacitor-ceramic-disc + battery-coin + switch-slide.
Steward: the parts (`pcb` included) and `led-flasher-board` are all in batch 4; the placement JSON for `led-flasher-board` is written after its parts exist. No mesh for the board assembly.

## Other compound examples in the catalog
| entry | compound |
|---|---|
| car-sedan | body + wheel x4 (native wheel primitive) + windows; Steward models body |
| ambulance | body + cab + light-bar + wheel x4 (native) + windows |
| tree-oak | trunk (shared) + canopy-round (shared) |
| lattice-tower-guyed | tower-section xN (shared) + guy-wire set + anchors |
| christmas-tree | tree-evergreen + ornament-ball xN + star-topper |
| repeater-site | lattice-tower + repeater-hut + fence + solar-panel + terrain-tile-flat (placement JSON only) |

Native primitives planned for the receiver: sphere, torus, box, cylinder, cone, capsule, wedge, pyramid, wheel.
