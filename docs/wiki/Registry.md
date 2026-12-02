# Registry

Part of the [[Home|SCRIBE 1.0 draft]]. [[File-Format]] [[Security]]

## 24. Registry procedure

The registry is this repository until a separate registry exists. Allocations that this draft already uses are listed in `spec/registry.md`.

- Extension ids, library ids, and record-key indexes use the same split: 0–47 or 1–63 are for the core, the middle band is assigned, and the high band is private.
- Opcode bytes `0xE0`–`0xEF` stay reserved. Private experiments use `0xF0`–`0xFF`, which every decoder skips.
- Symbol ids 640–4095 and library ids not listed in Appendix B are assigned, not taken.
- An assignment is a change to `spec/registry.md` that names the id, the owner (a callsign or a project), the semantics, and a test vector. Private ids (extension ≥ 4096, symbol ≥ 4096, record key index ≥ 96) need no assignment. A private payload SHOULD carry the owner's callsign so two experiments do not collide in silence.

## 26. Test vectors

`spec/vectors/VECTORS.md` is normative for the bytes it lists. `spec/vectors/build_vectors.py` regenerates it from the reference encoder. A change in those bytes is a change in the grammar and has to be intentional. The vectors cover the file magic, a painted rectangle, a nibble-packed polyline, a text operator, a table, a Maidenhead grid, a dataset and a chart, a CW clip, an equipment list (§29; payload vectors in `spec/equipment/VECTORS.md`), a lexicon-coded text (§30), a form record with typed values and phrase-book text (§32.6), a skipped CRC failure, a `q` chunk that the core decoder skips, a one-part schematic, a waypoint, dictionary-free compression, an Ed25519 signature over a known demo key, the message-ID known answer (§28.2), the REF chunk in its forms (reply, annotate with a geo selector, correction of a field, several entries, a bare acknowledgement), and capability bits in the advisory and the unassigned-optional class (§3.1.1).

Assignments live here until a separate registry exists. Private ranges need no entry. See section 24 of the core specification.

## Libraries

| id | name | version | set 1 |
|---:|---|---:|---|
| 1 | hershey-fonts | 1 | yes |
| 2 | symbols | 1 | yes |
| 3 | palette | 1 | yes |
| 4 | zstd-dict | 1 | yes |
| 5 | schematic (USE ids 256–279) | 1 | yes |
| 6 | stx (core, not in a set) | 1 | no |
| 7 | gm-synth | 1 | yes |
| 8 | ne110-land | 1 | yes |
| 9 | schematic-std (type indexes 0–144) | 1 | yes |
| 10 | map-symbols (ids 512–639, 49 defined) | 1 | yes |

## Capability bits

| bit | name | must-understand |
|---:|---|---|
| 1 | text | yes |
| 2 | template | yes |
| 4 | anim | yes |
| 8 | audio | no |
| 16 | 3d | yes |
| 32 | records | no |
| 64 | geo | yes |
| 128 | raster | yes |
| 256 | interactive | no |
| 512 | pages | yes |
| 1024 | crypto | no |
| 2048 | ext | yes |
| 4096 | schematic | no |
| 8192 | dimensions | no (advisory: not set by default) |
| 16384 | refs | no (advisory: not set by default) |
| 32768 | equipment | no (advisory: not set by default) |
| 65536 | lexicon | no (advisory: not set by default) |
| 131072 | starter-pack reference | no (advisory: not set by default) |
| 262144 | forms | no (advisory: not set by default) |

Class by position (SPEC §3.1.1): bits 0–13 as in this table; **bits 14–29 (16384 to 2^29) are ignorable** even when unassigned: a receiver that does not know one notes it and never rejects. Bits 30–62 are must-understand when unknown. Bit 63 and up are reserved. A feature that a v1 decoder can skip by length takes the next free bit from 14 upward; bits are never reused. *Advisory* bits (8192, 16384, 32768, 65536, 131072, 262144) name content that announces itself, and an encoder SHOULD leave them unset.

## Chunk types

| type | name | class | semantics |
|---|---|---|---|
| `H` `S` `D` `T` `F` `A` `G` `X` | core | must-understand | SPEC §3 |
| `u` `r` `x` `q` | audio, records, extension, QR part | ancillary | SPEC §3, §10, §12, §17 |
| `p` | REF | ancillary | references to earlier messages (SPEC §28.3); capability bit 16384 (advisory) |

## PARTS packet kinds and control subtypes

| field | value | name | notes |
|---|---:|---|---|
| kind | 0, 1, 3 | SINGLE, PART, CONTROL | transport.md §2 |
| kind | 2 | RELAY | store-and-forward envelope with ttl and hops (transport.md §8). Was reserved. |
| control subtype | 0, 1 | NACK, DONE | transport.md §4 |
| control subtype | 2 | FETCH | request messages by SCRIBE ID (transport.md §8). Was unassigned. |
| control subtype | 3 | HAVE | list or Bloom summary of held IDs (transport.md §8). Was unassigned. |

## Opcode blocks

| range | use |
|---|---|
| 0x00–0x0F | control |
| 0x10–0x2F | state, palette, paints |
| 0x30–0x5F | primitives, paths, clipping |
| 0x60–0x6F | text, tables, charts, maps, QR, SCHEM (0x6A) |
| 0x70–0x7F | grouping, transforms, symbols |
| 0x80–0x8F | animation |
| 0x90–0x9F | audio |
| 0xA0–0xBF | records, including map records 0xAB–0xAE and map drawing 0xB0–0xBF |
| 0xC0–0xCF | 3D |
| 0xD0–0xDF | interactive and media |
| 0xE0–0xEF | reserved |
| 0xF0–0xFF | private |

## Extension ids

1–63 reserved for the core editors. 64 is assigned (below). 65–4095 are assigned by adding a row to the table below. ≥4096 private.

| id | name | class | owner | semantics |
|---:|---|---|---|---|
| 64 | dimensions | ignorable (`XOP`) | SCRIBE editors | Dimension annotations for a 3D model: linear, chain, radius/diameter, angular, leader note, parameter table. Payload and measuring rules in SPEC §13.1. Capability bit 8192 (advisory). Vectors: `dims_linear`, `dims_all`. |
| 65 | equipment | ignorable (`x` chunk) | SCRIBE editors | Equipment list: codes into the versioned equipment dictionary (`spec/equipment/`), free text, an inline user table, class-typed attributes. Payload and receiver rules in SPEC §29. Capability bit 32768 (advisory). Vectors: `equipment_list`, `spec/equipment/VECTORS.md`. |
| 66 | lexicon | ignorable (`x` chunk) | SCRIBE editors | Lexicon text: literal and token segments (ham terms, names, equipment names, park references) that decode to exactly the text sent; tables in `spec/lexicon/`. Payload, receiver rules and the suggest-or-replace guidance in SPEC §30. Capability bit 65536 (advisory). Vector: `lexicon_text`. |
| 67 | starter-pack reference | ignorable (`x` chunk) | SCRIBE editors | Template-by-reference: a template id (and optional theme id, colour overrides) in the versioned starter pack (`spec/starter/`) plus typed slot values; the receiver expands it from its copy of the pack. Payload and receiver rules in SPEC §31. Capability bit 131072 (advisory). Vectors: `spec/starter/vectors.json`. |
| 68 | forms | ignorable (`x` chunk) | SCRIBE editors | Form record: a filled form as (field id, value) pairs against the forms dictionary (dictionary 4: ICS 201/205/205A/206/211/213/214/309, ARRL Radiogram, SKYWARN report); typed values only when exact, otherwise lexicon text; the receiver draws the form. Payload and receiver rules in SPEC §32.6. Capability bit 262144 (advisory). Samples: `ics213_form`, `ics205_form`, `ics214_form`, `skywarn_report`, `welfare_message`. |

## Dictionary ids (SPEC §32.1)

Independent dictionaries with an append-only version each. Files, sizes and hashes of every version are in
`spec/dictionaries/manifest.json`; the update protocol is SPEC §32.3. New ids are assigned by adding a row.

| dict_id | name | file | used by |
|---:|---|---|---|
| 0 | equipment | `spec/equipment/equipment-dict-v1.json` | ext 65, lexicon subs 0–1 |
| 1 | terms | `spec/lexicon/lexicon-v1.json` | ext 66 term segments |
| 2 | names | `spec/lexicon/lexicon-v1.json` | ext 66 name segments |
| 3 | places | `spec/places/places-v1.json` | ext 66 sub 3, ext 68 `place` values |
| 4 | forms | `spec/forms/forms-v1.json` | ext 68, ext 66 sub 6 |
| 5 | weather | `spec/weather/weather-v1.json` | ext 66 sub 5, ext 68 enums |
| 6 | phrases | `spec/phrases/phrases-v1.json` | ext 66 sub 4 |
| 7 | starter | `spec/starter/starter-pack-v1.json` (+ companion `.sbtp`) | ext 67 |

Ext 66 lexicon extension subs: 0 equipment name, 1 equipment model, 2 park reference (§30.3); 3 place, 4 phrase,
5 weather, 6 other dictionary (§32.4); 7 and up unassigned.

## REF relations and selector kinds (SPEC §28.3)

| relation | name | | selector kind | name |
|---:|---|---|---:|---|
| 0 | reply | | 0 | ops |
| 1 | quote | | 1 | records |
| 2 | annotate | | 2 | bbox |
| 3 | supersede | | 3 | time |
| 4 | ack | | 4 | cell |
| 5 | forward | | 5 | rect |
| 6 | root | | 6 | fields |
| 7+ | extension (`u` follows, relation = 7 + value) | | 7+ | reserved: kept and shown as unknown |

Message IDs use the domain string `SCRIBE-ID1` and lengths 4, 5, 6, 8 (SPEC §28.2).

## Record kv indexes

Per record type: indexes 0–47 core, 48–95 registered, ≥96 private. The core indexes are the field order in `scribe.records`.
