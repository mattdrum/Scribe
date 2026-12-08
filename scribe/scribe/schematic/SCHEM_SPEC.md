# SCRIBE schematics: library 9 and the SCHEM op

Normative text: spec/scribe-1.0.md section 16 (assembled from SPEC.md). This file covers the design choices, the API and the measurements.

## Modules
| file | role |
|---|---|
| `__init__.py` | registers op 0x6A SCHEM (length-prefixed), cap bit 4096, library 9; `render_op` hook, `schem_op()` |
| `symlib.py` | 145 symbols (`@sym` registry, index = type), IEEE + IEC bodies, `library_digest()` |
| `draw.py` | symbol drawing helper (8-unit pin grid, bbox, upright text) |
| `values.py` | SI value packing (`4k7`, `100n`, `7.030M`), part-number and IC pin-name tables |
| `schem.py` | `Schematic`/`Part` model, payload encode/decode, connectivity (`nodes`), `to_netlist`, `hybrid`, user symbols (`define`) |
| `router.py` | reference orthogonal autorouter (grid A*, informative) |
| `expand.py` | payload -> SCRIBE drawing ops (bodies, labels, wires, dots, hops) |
| `svgout.py`, `spice.py` | SVG export (for the size comparison) and SPICE netlist export |
| `spice_import.py` | SPICE netlist import: `.cir`/`.net`/`.sp` -> netlist-only `Schematic` (`scribe spice2sbrd in.cir out.sbrd [--png out.png]`) |
| `examples.py` | the four demo circuits |

## Sender API
```python
from scribe.schematic.schem import Schematic, to_netlist
from scribe.schematic import schem_op
s = Schematic(origin=(0, 30), step=6)          # style="iec", rkm=True, hops=True ...
s.add("resistor", 10, 5, key="R1", value="47k")
s.add("npn", 18, 10, key="Q1", value="2N2222A")
s.add("ground", 20, 16, key="G1")
s.wire("R1.2", (18, 5), "Q1.B")                 # explicit wire (grid points or KEY.PIN)
s.net("Q1.E", "G1.1")                           # or a net (receiver routes)
b.cur.ops.append(schem_op(to_netlist(s)))       # netlist only; schem_op(s, nets=False) = wires
```

## Byte budget (payload = SCHEM body, now 2 B larger for the `u w u h` extent; stream = whole SCRIBE stream incl. title and notes, on-air form with the 3-byte header)
| circuit | parts/nets | netlist payload | wires payload | stream netlist / wires (robust) | plain SCRIBE ops | SVG+brotli | PNG 2x |
|---|---|---|---|---|---|---|---|
| qrp_tx | 31/10 | 208 | 238 | 282 / 314 | 1027 | 1328 | 18457 |
| tuner | 14/6 | 110 | 128 (hybrid 117) | 204 / 223 | 512 | 974 | 11572 |
| regen | 22/8 | 169 | 183 | 236 / 250 | 670 | 1206 | 13927 |
| opamp_filter | 18/8 | 153 | 192 | 253 / 283 | 745 | 957 | 12024 |

Per part about 5 bytes (type 1, orientation 1, position 2, value 1-2); per net about 1 byte per
pin; per wire 3-5 bytes. Explicit wires cost only 10-25 % more than a netlist because a wire
starts at a pin reference and is a run of H/V lengths. Full tables and airtime:
`samples/schematic/bench.md`.

## Design notes
* Type indices, not USE ids: SCHEM parts are expanded by the receiver, so library 9 has its
  own index space (0-127 cost one byte). Library 5 (USE 256-279) is left unchanged.
  `test_point` (73) and `no_connect` (64) were swapped into the one-byte range with
  `tube_rect_fw` (128) and `nmos_dualgate` (129) before the library was frozen.
* The payload header carries the drawing's extent `u w, u h` (grid steps, 2 bytes). A receiver
  without SCHEM (or without a needed symbol) draws a labelled placeholder box of that size
  instead of nothing. Capability bit 4096 is *not* must-understand: the rest of the picture
  renders, a notice suggests an upgrade (SPEC 16.6).
* Pins are referenced by global index, so the receiver must know each type's pin count:
  that is why unknown types need a tag-2 definition (SPEC 16.4).
* Labels: two-terminal horizontal parts put the refdes above and the value below; others
  stack text on the symbol's label side. Text is always upright regardless of rotation.
* The router is deliberately informative. Connectivity is checked in the tests: decoded
  netlist == sender wires == receiver's autorouted wires for every demo.
