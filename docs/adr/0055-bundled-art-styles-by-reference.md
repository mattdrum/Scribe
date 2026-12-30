# 0055. Bundled Art Studio style library by reference

**Status** — Proposed (awaiting Matthew's review)

**Spec** — §31, extension to the [template, style and theme registry (ADR 0013)](0013-template-registry-v1.md).

## Decision

An operator choosing a Field Day Ops CQ card sends the card stage, the style and the filled-in fields. The receiver supplies the drawing from its bundled library and places the received text in it. All 40 approved styles share this mechanism across five card stages. A receiver with an older library can still display the contact details and forward the original reference.

## Wire representation

Use an `H` chunk for the canvas and an `x` chunk with extension ID 67 (`TPLREF`). Its advisory capability is 131072. The encoder omits advisory bits by default in the measured files. With the Art Studio defaults, the payload in wire order is `flags, lib_version, template_id, style_id, [switch list], slot list`. The flags occupy one octet. IDs, version, switch count, keys and values use unsigned LEB128.

| Field | Flag bit | Encoding and byte cost for an Art Studio card |
|---|---:|---|
| Pack | 2 | Clear. The bundled pack has ID 1 and costs 0 B. |
| Library version | 6 | Set. Version 2 costs 1 B (`02`). |
| Template | — | Always present. IDs 27, 40, 46 and 51 cost 1 B. ID 215 costs 2 B (`d7 01`). |
| Style | 4 | Set. Each assigned style and orientation fits in 1 B. |
| Theme | 0 | Clear for the default palette, 0 B. |
| Role colour overrides | 1 | Clear by default, 0 B. |
| Switch list | 5 | Clear when all switches are at their defaults, 0 B. When set, send the count followed by key/value pairs. |
| Header extensions | 7 | Clear by default, 0 B. |
| Slot list | 3 | Set. Empty fields are omitted (0 B per field). The list still carries its count or selector. |

For each card, encode the plain keyed, compact grouped and eligible short-tag slot lists and use the smallest complete list. Ties prefer plain keyed, then grouped, then short, as specified in ADR 0013 §4.5.

### Presentation switches

Keys 13 and 14 come from the reserved core range 13–63 in ADR 0013 §7.3. Both default to 0. Writers omit default entries.

| Presentation | Flags byte | Switch-list bytes (hex) | Added bytes |
|---|---:|---|---:|
| Static, default palette | `58` | omitted | 0 |
| Animated (`animation`, 13 = 1) | `78` | `01 0d 01` | 3 |
| Alternate palette (`art_variant`, 14 = 1) | `78` | `01 0e 01` | 3 |
| Animated, alternate palette | `78` | `02 0d 01 0e 01` | 5 |

Adding the palette to an animated reference costs 2 B because the two switches share a count. Switch 13 selects a local asset. The transmitted reference contains no animation chunk and leaves the mandatory animation capability (mask 4) clear. A receiver without animation support, or without animation for the selected view, silently draws the static view. A receiver that does not recognize switch 14 uses the default palette.

A receiver that understands switch 14 (`art_variant = 1`) uses the default palette for the resolved static or animated view if that view has no matching alternate-palette asset. For example, a static-only receiver given July Fourth with `13=1, 14=1` displays the default-palette static view `cq-L`.

## Card stages and style allocation

The template selects the field schema from ADR 0013 §6. Each style has ten static views.

| Template ID | Schema | Style set | Landscape view | Portrait view |
|---:|---|---|---|---|
| 40 | `cq` | CQ | `cq-L` | `cq-P` |
| 46 | `qso-exchange` | QSO | `exchange-L` | `exchange-P` |
| 51 | `73-closing` | QSO | `closing-L` | `closing-P` |
| 27 | `qsl` | QSL | `qsl-L` | `qsl-P` |
| 215 | `station` | STATION | `station-L` | `station-P` |

The following allocation is frozen across all four sets. For index `k`, landscape uses `32 + 2*k` and portrait uses the next ID. IDs 1–31 are for procedural starter styles. IDs 112–127 reserve eight more one-byte pairs. IDs 128–1023 reserve two-byte Art Studio styles.

| k | Style slug | Landscape ID | Portrait ID |
|---:|---|---:|---:|
| 0 | `01` | 32 | 33 |
| 1 | `02` | 34 | 35 |
| 2 | `06` | 36 | 37 |
| 3 | `09` | 38 | 39 |
| 4 | `14` | 40 | 41 |
| 5 | `17` | 42 | 43 |
| 6 | `20` | 44 | 45 |
| 7 | `21` | 46 | 47 |
| 8 | `29` | 48 | 49 |
| 9 | `computer-terminal` | 50 | 51 |
| 10 | `classic-pc` | 52 | 53 |
| 11 | `dot-matrix` | 54 | 55 |
| 12 | `modern-sdr` | 56 | 57 |
| 13 | `vintage-pickup` | 58 | 59 |
| 14 | `classic-cruiser` | 60 | 61 |
| 15 | `island-dxpedition` | 62 | 63 |
| 16 | `pota-activation` | 64 | 65 |
| 17 | `sota-summit` | 66 | 67 |
| 18 | `boatanchor-shack` | 68 | 69 |
| 19 | `yagi-sunset` | 70 | 71 |
| 20 | `field-day-ops` | 72 | 73 |
| 21 | `eme-moonbounce` | 74 | 75 |
| 22 | `maritime-mobile` | 76 | 77 |
| 23 | `veteran-radio` | 78 | 79 |
| 24 | `sstv-testcard` | 80 | 81 |
| 25 | `sstv-smpte` | 82 | 83 |
| 26 | `sstv-world-dx` | 84 | 85 |
| 27 | `sstv-iss-ariss` | 86 | 87 |
| 28 | `sstv-reticle` | 88 | 89 |
| 29 | `sstv-station-info` | 90 | 91 |
| 30 | `christmas-shack` | 92 | 93 |
| 31 | `new-years-dx` | 94 | 95 |
| 32 | `july-fourth` | 96 | 97 |
| 33 | `thanksgiving-harvest` | 98 | 99 |
| 34 | `halloween-cw` | 100 | 101 |
| 35 | `easter-spring` | 102 | 103 |
| 36 | `memorial-day` | 104 | 105 |
| 37 | `urban-rooftop` | 106 | 107 |
| 38 | `highway-mobile` | 108 | 109 |
| 39 | `green-pcb` | 110 | 111 |

The approved returns include 400 static drawings and 39 animated drawings. Styles `01`, `21` and `dot-matrix` have only static views. Both `cq-L-animated` and `closing-L-animated` exist for `computer-terminal`. July Fourth has `cq-L-animated` and `cq-L-twilight-animated`. The twilight drawing uses landscape ID 96 with both switches set.

## Receiver fallback and forwarding

The shared vectors exercise the current Python and Rust library-v1 receivers. The two notices they report are “Shown with the default style.” and “Sent with template library v2; shown with a default layout. Update the template library to see it as designed.”

| Template(s) | What v1 displays for these references | Theme ID | Notice |
|---|---|---:|---|
| 27 (QSL) | The known schema supplies `classic-L` (alias 1) for either orientation. | 1 | Default style |
| 40 (CQ), 215 (station) | Each schema is known but has no default artwork. Draw a list of `label: value` rows. | 2 | Default style |
| 46 (exchange), 51 (closing) | Both resolve to family schema 40, which has no default artwork. Draw the field list, including `their_call`. | 2 | Library v2 / default layout |

The v1 resolver uses global `minimal-L` (alias 5) when it finds no matching schema or family and the reference has `their_call`. That condition does not occur in these ten vectors.

The proposed library-v2 receiver behavior, implemented in the core expander PR, uses the style ID to choose a fallback when the selected art is unavailable, for example in a Lite build. For QSL, even IDs use `classic-L` (alias 1) and odd IDs use `classic-P` (alias 2). For other stages, even IDs use `minimal-L` (alias 5) and odd IDs use `minimal-P` (alias 6).

Expansion and fallback are display operations. Saving or forwarding a received card preserves its original ext 67 payload byte for byte.

## Bundled assets and field maps

The asset import in PR 2 will supply the drawings and companion JSON under `spec/library/art-styles/`. The catalog and substitution rules are local metadata and cost 0 B on air.

| Companion record | Fields and meaning |
|---|---|
| `catalog-v1.json` entry | The unique lookup key is `(style_id, template_id, animated, art_variant)`. Each entry names the relative `.sbrd` asset path, its SHA-256 digest and the style's `field-map.json`. |
| Per-style `field-map.json` entry | Each asset has a list of replacements. Each replacement specifies a zero-based chunk index and op index, the expected demo text at that `TEXT` op, a slot template expression and an empty-slot omission rule. |

During expansion, verify the asset digest and match the indexed `TEXT` op and its expected string before applying a replacement to a display copy. For example, a map can replace the literal `K2XYZ` with `{call}` and omit the entire op when the field is empty. This keeps labels at their authored positions and prevents a demo value from appearing as received data.

## Measured byte costs

The TPLREF column counts the encoded payload. The reference file column counts the complete minimal `.sbrd` with file framing, `H` (640 × 408 landscape or 408 × 640 portrait) and `x(67)`. That adds 25 B in every example below. The full drawing column counts the corresponding static or animated `.sbrd` in the Art Studio `returns/` directory. The shared vectors record the source path for each measurement. [Conformance vectors](../../spec/library/art-style-vectors.json)

| Card | View | TPLREF (B) | Reference file (B) | Full drawing (B) |
|---|---|---:|---:|---:|
| Ridge Runner | `cq-L` | 23 | 48 | 2815 |
| Field Day Ops portrait | `cq-P` | 23 | 48 | 4442 |
| Field Day Ops animated | `cq-L` | 26 | 51 | 4803 |
| July Fourth twilight animated | `cq-L` | 28 | 53 | 5798 |
| Green PCB animated | `cq-L` | 26 | 51 | 2969 |
| POTA Activation | `exchange-L` | 28 | 53 | 3768 |
| SOTA Summit | `closing-P` | 40 | 65 | 4624 |
| SSTV Test Card | `qsl-L` | 37 | 62 | 535 |
| Urban Rooftop | `qsl-P` | 27 | 52 | 4262 |
| Boatanchor Shack | `station-L` | 44 | 69 | 3479 |
