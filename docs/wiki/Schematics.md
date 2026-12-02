# Schematics

Part of the [[Home|SCRIBE 1.0 draft]]. [[Libraries]] [[Opcodes]] [[Samples-Gallery]]

## 16. Schematics (SCHEM op, library 9)

A schematic is sent as a **circuit description**, not as drawing ops: placed parts from a
standard symbol library, then *either* a netlist (the receiver draws orthogonal wires) *or*
the sender's explicit wires, or both. The receiver expands it into ordinary SCRIBE drawing ops,
so a schematic composes with titles, notes, templates and pages like any other content.
Reference code: `scribe/schematic/` (registered on import, like maps). Full payload grammar,
design notes and measurements: `scribe/schematic/SCHEM_SPEC.md`.

| item | value |
|---|---|
| opcode | `0x6A SCHEM`, length-prefixed (`0x6A  u len  body`); a decoder without it skips it by length |
| capability | bit 4096 `schematic`, **not** must-understand: a receiver without it renders everything else, overlays *This receiver does not support schematic content ... Upgrade recommended*, and draws a labelled placeholder box where the schematic would go (§16.6) |
| library | 9 `schematic-std` v1, in library set 1; hash = SHA-256 over every type's name, pins and both bodies as encoded ops |
| symbol grid | 8 symbol units = 1 schematic grid step = 1 pin pitch; `step` canvas units per grid step; two-terminal parts are horizontal with pins at (−32, 0) and (32, 0) |
| styles | flag bit 0 selects IEC 60617 bodies (zig-zag ↔ box resistor, distinctive ↔ rectangular gates, ...). Type index, pins and connectivity are **identical** in both styles |

### 16.1 Payload

```
s ox  s oy          origin (canvas units), SHOULD be the top-left of the drawing
u step              canvas units per grid step
b flags             0 IEC | 1 RKM values (4k7) | 2 hop crossings | 3 hide refdes
                    | 4 hide values | 5 extension list | 6 nets | 7 wires
u w   u h           extent in grid steps (the placeholder box of a receiver without SCHEM; 0 = unknown)
[ext]               u n, n x (u tag  u len  body); unknown tags are skipped by length
                      tag 1 u tsize   tag 2 symbol definition (16.4)
u nparts, n x part:
  u type            library 9 index (0-127 one byte); 1024+ = defined in this payload (tag 2)
  b o               bits 0-1 rotation (x 90 deg clockwise), 2 mirror (x -> -x, before rotation),
                    3-4 value kind (0 none 1 number 2 text 3 number + text),
                    5 explicit refdes number, 6 labels on the other side, 7 param follows
  s dx  s dy        grid position, delta from the previous part
  [u param]         gate inputs, switch positions, header pins, IC box geometry, port direction
  [pin names]       generic IC only: one per pin, u k (k > 0 standard pin-name table) or 0 + str
  [value]           number: u (zz(m) << 5 | e + 15) meaning m x 10^e; text: u k (k > 0 part
                    table entry k-1, e.g. 2N2222A, T37-2, 6C4) or 0 + str
  [u ref << 3 | unit]  explicit refdes number and unit letter (U1A = 1, 1)
nets  (bit 6):  u n, n x ( u (k << 1 | named) [str]  u pin0  (k-1) x u (gap - 1) )
wires (bit 7):  u n, n x ( u (nseg << 2 | from_pin << 1 | vertical_first)
                           from_pin ? u pin : s dx s dy (from the previous wire end)
                           nseg x s length   (grid steps, alternating H and V) )
                nseg = 0: free polyline  u k, k x (s dx s dy)
```

Pins are numbered globally, part by part, in each type's pin order (table 16.5). Refdes are
implicit: parts with a prefix are numbered 1, 2, ... per prefix in part order unless bit 5 gives
a number (later parts continue from it). Values carry no unit; the type implies it.

### 16.2 Connectivity (normative)

Two pins are connected if they share a net, touch (same grid point), or are joined by wires
(a wire end on a pin or on another wire's segment joins it; a plain crossing does not). Ground,
rail and net-label parts with the same type/value form one global net (all `ground` symbols
are one net, every `+12V` rail is one net, labels join by text). Junction dots are drawn
where three or more wire arms and pins meet. With bit 2, non-connecting crossings are drawn
with a hop.

### 16.3 Autorouting (informative)

When a net has no explicit wires, the receiver draws orthogonal wires itself. Only the
connectivity is normative; two receivers may draw different (equally correct) wires. The
reference router is deterministic grid A* on the schematic grid: part bodies are obstacles,
bends and crossings cost extra, wires leave pins along the pin direction, nets are routed
shortest first, and rail/label clusters connect each pin to its nearest rail symbol.
Senders that need an exact appearance send wires (bit 7); hybrid streams send wires for the
nets that matter and a netlist for the rest (nets already joined by wires are not routed).

### 16.4 Extensibility

* Library 9 is append-only within a version; new symbols get new type indices. A receiver
  with an older library meets an unknown index. The sender **should** include a tag-2
  definition for every type above the oldest library version it targets; without one the
  receiver cannot number pins, notes the SCHEM op as incomplete and draws nothing for it.
* Tag 2 also defines **user symbols** (type 1024+): `u type, str name, str refdes prefix,
  b label side (0 n 1 e 2 s 3 w), s x0 y0 x1 y1 body box, u npins, npins x (str name,
  s gx, s gy, b dir 0 L 1 R 2 U 3 D), u len, SCRIBE drawing ops` (len 0 = draw a labelled box).
* Unknown extension tags are skipped by length.

### 16.6 Receivers without SCHEM (normative)

Capability bit 4096 is ignorable and the `0x6A` op is length-prefixed, so any receiver can
step over it. Following the library/dictionary mismatch policy (§3.1), such a receiver

1. renders everything else in the stream,
2. overlays the notice *This receiver does not support schematic content: it is skipped or
   drawn as a placeholder. Upgrade recommended.*, and
3. if it can read the payload header (`ox oy step flags`, then the extent `w h`), draws a dashed
   box of `w × step` by `h × step` canvas units at `(ox, oy)`, dashed, labelled on three lines
   "SCHEMATIC", "needs SCRIBE schematic support", "upgrade this receiver"; otherwise it draws nothing there.

A receiver that has SCHEM but a library 9 older than the sender's follows §16.4 for the unknown
types and draws the labelled placeholder for the parts it cannot number.

### 16.5 Library 9 symbols (schematic-std v1)

145 types; first 24 in library-5 order. Categories: passive 20, rf 12, transistor 11, diode 10,
connector 10, tube 8, logic 8, power 7, antenna 7, audio 7, source 6, switch 6, magnetic 6,
annotation 6, meter 4, analog 3, protection 3, indicator 3, relay 3, block 2, ic 2, misc 1.
45 types have a distinct IEC 60617 body. The catalog is in `samples/schematic/catalog_ieee.png`
and `catalog_iec_variants.png`.

Type indices 0-127 cost one byte in a part record. The two most common non-electrical marks,
`test_point` (73) and `no_connect` (64), sit in that range; rarely used `tube_rect_fw` (128) and
`nmos_dualgate` (129) were moved out of it before library 9 was frozen.

| type | name | category | refdes | pins (in index order) | IEC body |
|---|---|---|---|---|---|
| 0 | resistor | passive | R | 1 2 | IEC |
| 1 | capacitor | passive | C | 1 2 |  |
| 2 | capacitor_pol | passive | C | + - | IEC |
| 3 | inductor | passive | L | 1 2 |  |
| 4 | diode | diode | D | A K | IEC |
| 5 | led | diode | D | A K | IEC |
| 6 | npn | transistor | Q | B C E | IEC |
| 7 | pnp | transistor | Q | B C E | IEC |
| 8 | ground | power | - | 1 |  |
| 9 | antenna | antenna | ANT | 1 |  |
| 10 | battery | source | BT | + - |  |
| 11 | switch | switch | SW | 1 2 |  |
| 12 | opamp | analog | U | - + OUT | IEC |
| 13 | crystal | passive | Y | 1 2 |  |
| 14 | transformer | magnetic | T | P1 P2 S1 S2 |  |
| 15 | fuse | protection | F | 1 2 | IEC |
| 16 | speaker | audio | LS | 1 2 |  |
| 17 | coax | connector | J | C S |  |
| 18 | lamp | indicator | DS | 1 2 |  |
| 19 | potentiometer | passive | RV | 1 2 W | IEC |
| 20 | varcap | passive | C | 1 2 |  |
| 21 | junction | annotation | - | 1 |  |
| 22 | mic | audio | MK | 1 2 |  |
| 23 | rx_tx | block | U | ANT |  |
| 24 | resistor_var | passive | R | 1 2 | IEC |
| 25 | trimpot | passive | RV | 1 2 W | IEC |
| 26 | thermistor | passive | TH | 1 2 | IEC |
| 27 | ldr | passive | R | 1 2 | IEC |
| 28 | cap_trim | passive | C | 1 2 |  |
| 29 | cap_feedthru | passive | C | 1 2 G |  |
| 30 | inductor_iron | passive | L | 1 2 |  |
| 31 | inductor_ferrite | passive | L | 1 2 |  |
| 32 | inductor_tapped | passive | L | 1 2 T |  |
| 33 | inductor_var | passive | L | 1 2 |  |
| 34 | inductor_toroid | passive | L | 1 2 |  |
| 35 | transformer_air | magnetic | T | P1 P2 S1 S2 |  |
| 36 | transformer_ferrite | magnetic | T | P1 P2 S1 S2 |  |
| 37 | transformer_ct | magnetic | T | P1 P2 S1 CT S2 |  |
| 38 | transformer_multi | magnetic | T | P1 P2 S1 S2 S3 S4 |  |
| 39 | balun | magnetic | T | P1 P2 S1 S2 |  |
| 40 | ferrite_bead | passive | FB | 1 2 |  |
| 41 | resonator | passive | Y | 1 2 G |  |
| 42 | breaker | protection | CB | 1 2 |  |
| 43 | switch_spdt | switch | SW | C A B |  |
| 44 | switch_dpdt | switch | SW | 1C 1A 1B 2C 2A 2B |  |
| 45 | push_no | switch | SW | 1 2 |  |
| 46 | push_nc | switch | SW | 1 2 |  |
| 47 | switch_rotary | switch | SW | C 1 2 3 4 |  |
| 48 | relay_coil | relay | K | A1 A2 | IEC |
| 49 | relay_spst | relay | K | A1 A2 COM NO | IEC |
| 50 | relay_spdt | relay | K | A1 A2 COM NC NO | IEC |
| 51 | zener | diode | D | A K | IEC |
| 52 | schottky | diode | D | A K | IEC |
| 53 | photodiode | diode | D | A K | IEC |
| 54 | varactor | diode | D | A K | IEC |
| 55 | tvs | diode | D | 1 2 | IEC |
| 56 | bridge | diode | D | AC1 AC2 - + | IEC |
| 57 | scr | diode | Q | A K G | IEC |
| 58 | njfet | transistor | Q | D S G | IEC |
| 59 | pjfet | transistor | Q | D S G | IEC |
| 60 | nmos | transistor | Q | D S G | IEC |
| 61 | pmos | transistor | Q | D S G | IEC |
| 62 | nmos_depl | transistor | Q | D S G | IEC |
| 63 | pmos_depl | transistor | Q | D S G | IEC |
| 64 | no_connect | annotation | - | 1 |  |
| 65 | nmos_power | transistor | Q | D S G | IEC |
| 66 | tube_diode | tube | V | P K |  |
| 67 | triode | tube | V | P G K |  |
| 68 | tetrode | tube | V | P G1 G2 K |  |
| 69 | pentode | tube | V | P G3 G2 G1 K |  |
| 70 | beam_tetrode | tube | V | P G2 G1 K |  |
| 71 | heater | tube | V | H1 H2 |  |
| 72 | triode_dh | tube | V | P G F1 F2 |  |
| 73 | test_point | annotation | TP | 1 |  |
| 74 | neon | indicator | DS | 1 2 |  |
| 75 | comparator | analog | U | - + OUT | IEC |
| 76 | opamp_pwr | analog | U | - + OUT V+ V- | IEC |
| 77 | gate_and | logic | U | I1 I2 O | IEC |
| 78 | gate_nand | logic | U | I1 I2 O | IEC |
| 79 | gate_or | logic | U | I1 I2 O | IEC |
| 80 | gate_nor | logic | U | I1 I2 O | IEC |
| 81 | gate_xor | logic | U | I1 I2 O | IEC |
| 82 | gate_xnor | logic | U | I1 I2 O | IEC |
| 83 | gate_not | logic | U | I O | IEC |
| 84 | gate_buf | logic | U | I O | IEC |
| 85 | ic | ic | U | 1 2 3 4 5 6 7 8 |  |
| 86 | reg_fixed | power | U | IN OUT GND |  |
| 87 | reg_adj | power | U | IN OUT ADJ |  |
| 88 | vsrc_dc | source | V | + - | IEC |
| 89 | vsrc_ac | source | V | 1 2 |  |
| 90 | isrc | source | I | + - | IEC |
| 91 | battery_multi | source | BT | + - |  |
| 92 | ground_chassis | power | - | 1 |  |
| 93 | ground_signal | power | - | 1 | IEC |
| 94 | rail_up | power | - | 1 |  |
| 95 | rail_down | power | - | 1 |  |
| 96 | net_label | annotation | - | 1 |  |
| 97 | port | annotation | - | 1 |  |
| 98 | offpage | annotation | - | 1 |  |
| 99 | meter_v | meter | M | 1 2 |  |
| 100 | meter_a | meter | M | 1 2 |  |
| 101 | meter_ma | meter | M | 1 2 |  |
| 102 | meter | meter | M | 1 2 |  |
| 103 | headphones | audio | J | 1 2 |  |
| 104 | key | audio | S | 1 2 |  |
| 105 | paddle | audio | S | DIT DAH COM |  |
| 106 | motor | misc | M | 1 2 |  |
| 107 | buzzer | audio | BZ | + - |  |
| 108 | antenna_dipole | antenna | ANT | 1 2 |  |
| 109 | antenna_loop | antenna | ANT | 1 2 |  |
| 110 | antenna_yagi | antenna | ANT | 1 |  |
| 111 | antenna_vertical | antenna | ANT | 1 |  |
| 112 | antenna_gp | antenna | ANT | 1 |  |
| 113 | antenna_loopstick | antenna | L | 1 2 |  |
| 114 | coax_cable | connector | W | 1 2 S |  |
| 115 | conn_bnc | connector | J | C S |  |
| 116 | conn_so239 | connector | J | C S |  |
| 117 | conn_sma | connector | J | C S |  |
| 118 | jack_mono | connector | J | T S |  |
| 119 | jack_stereo | connector | J | T R S |  |
| 120 | header | connector | J | 1 2 |  |
| 121 | terminal | connector | TB | 1 |  |
| 122 | rf_amp | rf | U | IN OUT |  |
| 123 | mixer | rf | U | RF IF LO |  |
| 124 | oscillator | rf | U | OUT |  |
| 125 | filter_lp | rf | FL | IN OUT |  |
| 126 | filter_hp | rf | FL | IN OUT |  |
| 127 | filter_bp | rf | FL | IN OUT |  |
| 128 | tube_rect_fw | tube | V | P1 P2 F1 F2 |  |
| 129 | nmos_dualgate | transistor | Q | D S G1 G2 | IEC |
| 130 | block | block | U | IN OUT |  |
| 131 | dummy_load | rf | R | 1 |  |
| 132 | filter_bs | rf | FL | IN OUT |  |
| 133 | attenuator | rf | AT | IN OUT |  |
| 134 | coupler | rf | DC | IN OUT REF FWD |  |
| 135 | circulator | rf | U | 1 2 3 |  |
| 136 | spark_gap | protection | E | 1 2 |  |
| 137 | optocoupler | ic | U | A K C E |  |
| 138 | lamp_incand | indicator | DS | 1 2 |  |
| 139 | triac | diode | Q | MT1 MT2 G |  |
| 140 | phototransistor | transistor | Q | C E | IEC |
| 141 | dc_jack | connector | J | + - |  |
| 142 | crystal_filter | rf | FL | IN OUT |  |
| 143 | vsrc_pulse | source | V | 1 2 |  |
| 144 | earphone | audio | J | 1 2 |  |

145 types. Pins are listed in index order. `IEC` means the type has a distinct IEC 60617 body; connectivity does not change. A type index below 128 is one varint byte.

| idx | name | category | refdes | pins | IEC |
|---:|---|---|---|---|---|
| 0 | resistor | passive | R | 1 2 | yes |
| 1 | capacitor | passive | C | 1 2 |  |
| 2 | capacitor_pol | passive | C | + - | yes |
| 3 | inductor | passive | L | 1 2 |  |
| 4 | diode | diode | D | A K | yes |
| 5 | led | diode | D | A K | yes |
| 6 | npn | transistor | Q | B C E | yes |
| 7 | pnp | transistor | Q | B C E | yes |
| 8 | ground | power | — | 1 |  |
| 9 | antenna | antenna | ANT | 1 |  |
| 10 | battery | source | BT | + - |  |
| 11 | switch | switch | SW | 1 2 |  |
| 12 | opamp | analog | U | - + OUT | yes |
| 13 | crystal | passive | Y | 1 2 |  |
| 14 | transformer | magnetic | T | P1 P2 S1 S2 |  |
| 15 | fuse | protection | F | 1 2 | yes |
| 16 | speaker | audio | LS | 1 2 |  |
| 17 | coax | connector | J | C S |  |
| 18 | lamp | indicator | DS | 1 2 |  |
| 19 | potentiometer | passive | RV | 1 2 W | yes |
| 20 | varcap | passive | C | 1 2 |  |
| 21 | junction | annotation | — | 1 |  |
| 22 | mic | audio | MK | 1 2 |  |
| 23 | rx_tx | block | U | ANT |  |
| 24 | resistor_var | passive | R | 1 2 | yes |
| 25 | trimpot | passive | RV | 1 2 W | yes |
| 26 | thermistor | passive | TH | 1 2 | yes |
| 27 | ldr | passive | R | 1 2 | yes |
| 28 | cap_trim | passive | C | 1 2 |  |
| 29 | cap_feedthru | passive | C | 1 2 G |  |
| 30 | inductor_iron | passive | L | 1 2 |  |
| 31 | inductor_ferrite | passive | L | 1 2 |  |
| 32 | inductor_tapped | passive | L | 1 2 T |  |
| 33 | inductor_var | passive | L | 1 2 |  |
| 34 | inductor_toroid | passive | L | 1 2 |  |
| 35 | transformer_air | magnetic | T | P1 P2 S1 S2 |  |
| 36 | transformer_ferrite | magnetic | T | P1 P2 S1 S2 |  |
| 37 | transformer_ct | magnetic | T | P1 P2 S1 CT S2 |  |
| 38 | transformer_multi | magnetic | T | P1 P2 S1 S2 S3 S4 |  |
| 39 | balun | magnetic | T | P1 P2 S1 S2 |  |
| 40 | ferrite_bead | passive | FB | 1 2 |  |
| 41 | resonator | passive | Y | 1 2 G |  |
| 42 | breaker | protection | CB | 1 2 |  |
| 43 | switch_spdt | switch | SW | C A B |  |
| 44 | switch_dpdt | switch | SW | 1C 1A 1B 2C 2A 2B |  |
| 45 | push_no | switch | SW | 1 2 |  |
| 46 | push_nc | switch | SW | 1 2 |  |
| 47 | switch_rotary | switch | SW | C 1 2 3 4 |  |
| 48 | relay_coil | relay | K | A1 A2 | yes |
| 49 | relay_spst | relay | K | A1 A2 COM NO | yes |
| 50 | relay_spdt | relay | K | A1 A2 COM NC NO | yes |
| 51 | zener | diode | D | A K | yes |
| 52 | schottky | diode | D | A K | yes |
| 53 | photodiode | diode | D | A K | yes |
| 54 | varactor | diode | D | A K | yes |
| 55 | tvs | diode | D | 1 2 | yes |
| 56 | bridge | diode | D | AC1 AC2 - + | yes |
| 57 | scr | diode | Q | A K G | yes |
| 58 | njfet | transistor | Q | D S G | yes |
| 59 | pjfet | transistor | Q | D S G | yes |
| 60 | nmos | transistor | Q | D S G | yes |
| 61 | pmos | transistor | Q | D S G | yes |
| 62 | nmos_depl | transistor | Q | D S G | yes |
| 63 | pmos_depl | transistor | Q | D S G | yes |
| 64 | no_connect | annotation | — | 1 |  |
| 65 | nmos_power | transistor | Q | D S G | yes |
| 66 | tube_diode | tube | V | P K |  |
| 67 | triode | tube | V | P G K |  |
| 68 | tetrode | tube | V | P G1 G2 K |  |
| 69 | pentode | tube | V | P G3 G2 G1 K |  |
| 70 | beam_tetrode | tube | V | P G2 G1 K |  |
| 71 | heater | tube | V | H1 H2 |  |
| 72 | triode_dh | tube | V | P G F1 F2 |  |
| 73 | test_point | annotation | TP | 1 |  |
| 74 | neon | indicator | DS | 1 2 |  |
| 75 | comparator | analog | U | - + OUT | yes |
| 76 | opamp_pwr | analog | U | - + OUT V+ V- | yes |
| 77 | gate_and | logic | U | I1 I2 O | yes |
| 78 | gate_nand | logic | U | I1 I2 O | yes |
| 79 | gate_or | logic | U | I1 I2 O | yes |
| 80 | gate_nor | logic | U | I1 I2 O | yes |
| 81 | gate_xor | logic | U | I1 I2 O | yes |
| 82 | gate_xnor | logic | U | I1 I2 O | yes |
| 83 | gate_not | logic | U | I O | yes |
| 84 | gate_buf | logic | U | I O | yes |
| 85 | ic | ic | U | 1 2 3 4 5 6 7 8 |  |
| 86 | reg_fixed | power | U | IN OUT GND |  |
| 87 | reg_adj | power | U | IN OUT ADJ |  |
| 88 | vsrc_dc | source | V | + - | yes |
| 89 | vsrc_ac | source | V | 1 2 |  |
| 90 | isrc | source | I | + - | yes |
| 91 | battery_multi | source | BT | + - |  |
| 92 | ground_chassis | power | — | 1 |  |
| 93 | ground_signal | power | — | 1 | yes |
| 94 | rail_up | power | — | 1 |  |
| 95 | rail_down | power | — | 1 |  |
| 96 | net_label | annotation | — | 1 |  |
| 97 | port | annotation | — | 1 |  |
| 98 | offpage | annotation | — | 1 |  |
| 99 | meter_v | meter | M | 1 2 |  |
| 100 | meter_a | meter | M | 1 2 |  |
| 101 | meter_ma | meter | M | 1 2 |  |
| 102 | meter | meter | M | 1 2 |  |
| 103 | headphones | audio | J | 1 2 |  |
| 104 | key | audio | S | 1 2 |  |
| 105 | paddle | audio | S | DIT DAH COM |  |
| 106 | motor | misc | M | 1 2 |  |
| 107 | buzzer | audio | BZ | + - |  |
| 108 | antenna_dipole | antenna | ANT | 1 2 |  |
| 109 | antenna_loop | antenna | ANT | 1 2 |  |
| 110 | antenna_yagi | antenna | ANT | 1 |  |
| 111 | antenna_vertical | antenna | ANT | 1 |  |
| 112 | antenna_gp | antenna | ANT | 1 |  |
| 113 | antenna_loopstick | antenna | L | 1 2 |  |
| 114 | coax_cable | connector | W | 1 2 S |  |
| 115 | conn_bnc | connector | J | C S |  |
| 116 | conn_so239 | connector | J | C S |  |
| 117 | conn_sma | connector | J | C S |  |
| 118 | jack_mono | connector | J | T S |  |
| 119 | jack_stereo | connector | J | T R S |  |
| 120 | header | connector | J | 1 2 |  |
| 121 | terminal | connector | TB | 1 |  |
| 122 | rf_amp | rf | U | IN OUT |  |
| 123 | mixer | rf | U | RF IF LO |  |
| 124 | oscillator | rf | U | OUT |  |
| 125 | filter_lp | rf | FL | IN OUT |  |
| 126 | filter_hp | rf | FL | IN OUT |  |
| 127 | filter_bp | rf | FL | IN OUT |  |
| 128 | tube_rect_fw | tube | V | P1 P2 F1 F2 |  |
| 129 | nmos_dualgate | transistor | Q | D S G1 G2 | yes |
| 130 | block | block | U | IN OUT |  |
| 131 | dummy_load | rf | R | 1 |  |
| 132 | filter_bs | rf | FL | IN OUT |  |
| 133 | attenuator | rf | AT | IN OUT |  |
| 134 | coupler | rf | DC | IN OUT REF FWD |  |
| 135 | circulator | rf | U | 1 2 3 |  |
| 136 | spark_gap | protection | E | 1 2 |  |
| 137 | optocoupler | ic | U | A K C E |  |
| 138 | lamp_incand | indicator | DS | 1 2 |  |
| 139 | triac | diode | Q | MT1 MT2 G |  |
| 140 | phototransistor | transistor | Q | C E | yes |
| 141 | dc_jack | connector | J | + - |  |
| 142 | crystal_filter | rf | FL | IN OUT |  |
| 143 | vsrc_pulse | source | V | 1 2 |  |
| 144 | earphone | audio | J | 1 2 |  |
