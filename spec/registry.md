# SCRIBE registry (1.0 draft)

Assignments live here until a separate registry exists. Local and experimental ranges need no entry; third-party ranges need a row (see "Authority and reserved namespaces"). See section 24 of the core specification.

The unsigned alpha inventory in [manifest-v1.json](library/manifest-v1.json) has SHA-256 `185966957f21f81fd4234c5cefb66a91ea8a8ac93786162fc10e60ef5b91dfbe`. It indexes the baseline bundled files and canonical object bodies. The alpha accepts this inventory only as part of the installed app release. An app update supplies any library changes.

The ext 67 template namespace defaults to pack 1. Its registry is dictionary 7. A REQLIB for library 1 selects Hershey fonts.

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
| 13 | flags (parametric `FLAG`, `XOP` 71) | 1 | no. Decided 7 Dec 2026; library table not built yet. [ADR](../docs/adr/proposed-flag-command.md) |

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
| 524288 | library object (ext 69) | no (advisory, omitted by default) |
| 2^20 | label box (`LBOX`, `XOP` 70) | no (advisory, omitted by default) |
| 2^22 | flags (`XOP` 71) | no (advisory, omitted by default). Decided 7 Dec 2026; not implemented yet |

Class by position (SPEC §3.1.1): bits 0–13 as in this table; **bits 14–29 (16384 to 2^29) are ignorable** even when unassigned: a receiver that does not know one notes it and never rejects. Bits 30–62 are must-understand when unknown. Bit 63 and up are reserved. A feature that a v1 decoder can skip by length takes the next free bit from 14 upward; bits are never reused. *Advisory* bits (8192, 16384, 32768, 65536, 131072, 262144, 524288) name content that announces itself, and an encoder SHOULD leave them unset.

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

## Animation TRACK properties

These are property bytes of opcode 0x83. Every property uses the counted §5 key grammar.

| ID | Property | Value |
|---:|---|---|
| 0–8 | tx, ty, rotation, scale, opacity, visible, rx, ry, rz | Existing §5 units |
| 9 | Dash phase (live) / colour reservation (ADR 0053) | 1/8 unit for dash-phase; ADR 0053 colour keys stay a static fallback in this alpha |
| 10 | Progressive path reveal | 0–255 inclusive, fraction of stroked path length in units of 1/255 |
| 11 | Morph | 256 = one `MORPH` target step |
| 12–13 | scale_x, scale_y | 1/256, default 256 |
| 14–15 | skew_x, skew_y | 1/1024 turn |
| 16 | stroke_width | half grid units |
| 17–18 | fill_morph, stroke_morph | 256 = one `PMORPH` target step |
| 19–255 | Unassigned | Silently skip the counted keys |

The alpha uses the static drawing for 9 and 10. [Decision and fallback](../docs/adr/0053-animation-color-and-path-reveal.md)

## Authority and reserved namespaces

No decoder behaviour depends on these ranges; they say who may use an id without asking, so that
experiments and outside projects do not collide with each other or with the core. Rationale: ADR 0008.
The ranges are unchanged from the first alpha draft.

| space | range | class | how to get one |
|---|---|---|---|
| ext id | 1-63 | core editors | specification change |
| ext id | 64-4095 | assigned | add a row to the table below (owner, semantics, test vector) |
| ext id | **4096-16383** | **local / experimental** | none. One station, club or event; payload SHOULD carry the owner's callsign; MUST NOT be sent to receivers that were not told about it |
| ext id | **16384-65535** | **third party** | add a row naming the project, a contact and a link to its payload description. Semantics are the project's; the registry only prevents collisions |
| ext id | 65536 and up | reserved | not usable until a later version assigns a class |
| dictionary id | 0-7 assigned, 8-63 reserved | core | specification change |
| dictionary id | **64-1023** | **third party** | add a row to "Dictionary ids" below with the project, file and manifest URL |
| dictionary id | **1024 and up** | **local / experimental** | none. File-local or operator-local; never listed in the official manifest |

Capability bits are not reserved for third parties. A third-party extension is an `x` chunk or `XOP`
that every decoder already skips by length (SPEC §3.1.1); it does not need a bit.

### Publishing authority vs distribution authority

The alpha template library (including starter dictionary 7) uses the installed app bundle exclusively. Its unsigned inventory authorizes only the bundled objects. External installation and provisional caching require a later release with pinned update keys. This release policy takes precedence over the general distribution rules below.

**This registry is the source of truth.** What an extension id, a dictionary id and version, a library,
a template pack or a manifest *is* is decided only by the specification, this registry (with
`spec/dictionaries/manifest.json`) and the publishers named in its rows. That is *publishing
authority*.

*Distribution* is a separate question: any channel may carry the bytes of a canonical resource. HTTPS
is the normal path; a file, Winlink, PARTS over RF or a neighbour's reply are equally acceptable
carriers. Distribution over the air is a secondary, **non-authoritative contingency**, and a station
MUST be able to use it to retrieve a missing canonical resource when it has no other path.

- **Identity survives the channel.** A resource whose size and SHA-256 match an entry of a manifest
  the station already trusts (bundled, cached, or verified against a trusted Ed25519 key) is that
  canonical resource, whichever channel delivered it (SPEC §32.3.1).
- **Receipt alone confers no authority.** A message or file that *names* an id, version, pack or
  originator makes a claim the receiver may use to look something up; it never *defines* anything. A
  receiver MUST NOT add an id to its registry, replace a cached canonical version, or treat a name as
  canonical because a message says so.
- **Unknown resources** (bytes that match no trusted entry) MAY be acquired, MUST be quarantined, MAY be
  validated, and MAY be installed according to the station's local trust policy, only as
  **provisional** resources.
- **Provisional resources stay in isolated namespaces**: stored apart and keyed by their own hash; they
  never answer a lookup for a canonical id, never shadow a canonical version, are never redistributed as
  canonical, and are shown as provisional. A later trusted manifest that lists the same bytes promotes
  them by the hash match.
- Data a message carries itself (an inline user table, a private payload) is scoped to that message.
  A valid signature proves who signed the bytes, not that their content is canonical.

The alpha's reference code implements the canonical path only (bundled data, HTTPS with the manifest
checks of SPEC §32.3). RF retrieval and the quarantine store are ROADMAP step 4.

## Extension ids

Ext 68 has two record revisions. Revision 1 stays positional. Revision 2 frames each field and table cell by ID, type and byte length (§32.6.1).

1–63 reserved for the core editors. 64 is assigned (below). 65–4095 are assigned by adding a row to the table below. 4096 and up follow the reserved namespaces above.

| id | name | class | owner | semantics |
|---:|---|---|---|---|
| 64 | dimensions | ignorable (`XOP`) | SCRIBE editors | Dimension annotations for a 3D model: linear, chain, radius/diameter, angular, leader note, parameter table. Payload and measuring rules in SPEC §13.1. Capability bit 8192 (advisory). Vectors: `dims_linear`, `dims_all`. |
| 65 | equipment | ignorable (`x` chunk) | SCRIBE editors | Equipment list: codes into the versioned equipment dictionary (`spec/equipment/`), free text, an inline user table, class-typed attributes. Payload and receiver rules in SPEC §29. Capability bit 32768 (advisory). Vectors: `equipment_list`, `spec/equipment/VECTORS.md`. |
| 66 | lexicon | ignorable (`x` chunk) | SCRIBE editors | Lexicon text: literal and token segments (ham terms, names, equipment names, park references) that decode to exactly the text sent; tables in `spec/lexicon/`. Payload, receiver rules and the suggest-or-replace guidance in SPEC §30. Capability bit 65536 (advisory). Vector: `lexicon_text`. |
| 67 | starter-pack reference | ignorable (`x` chunk) | SCRIBE editors | Template-by-reference: a template id (and optional theme id, colour overrides) in the versioned starter pack (`spec/starter/`) plus typed slot values; the receiver expands it from its copy of the pack. Payload and receiver rules in SPEC §31. Capability bit 131072 (advisory). Vectors: `spec/starter/vectors.json`. |
| 68 | forms | ignorable (`x` chunk) | SCRIBE editors | Form record: a filled form as (field id, value) pairs against the forms dictionary (dictionary 4: ICS 201/205/205A/206/211/213/214/309, ARRL Radiogram, SKYWARN report); typed values only when exact, otherwise lexicon text; the receiver draws the form. Payload and receiver rules in SPEC §32.6. Capability bit 262144 (advisory). Samples: `ics213_form`, `ics205_form`, `ics214_form`, `skywarn_report`, `welfare_message`. |
| 69 | library object | ignorable (`x` chunk) | SCRIBE editors | REQUEST, REPLY, NOTHAVE, OFFER and CAPABILITY. Advisory bit 524288. [Wire grammar](library/ota-v1.md) · [Vectors](../conformance/freeze/ota.json) |
| 70 | label box (`LBOX`) | ignorable (`XOP`) | SCRIBE editors | Parametric label box drawn around label text (TEXT, FIELD, MTEXT, GEOMARK and MWPT labels): rounded, pill, circle, tag and callout labels. Advisory bit 2^20. In 0.2 the native skippable code is 0xD1. [ADR](../docs/adr/proposed-label-box.md) · Vectors: `lbox_pill`, `lbox_callout`, `lbox_malformed`. |
| 71 | flags | ignorable (`XOP`) | SCRIBE editors | Parametric flag command: a flag by namespace (kind) and code, with a text-in-a-box fallback. Advisory bit 2^22. Library 13. Decided 7 Dec 2026; encoder and decoder not implemented yet. [ADR](../docs/adr/proposed-flag-command.md) · [Vectors](../docs/adr/flag-command-vectors.json) |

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
5 weather, 6 other dictionary (§32.4); 7 and up unassigned, each framed by a ULEB128 byte count.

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

| Extended relation | Following ULEB | Disposition |
|---:|---:|---|
| 7 | 0 | Reserved for `approve` by #93. No emission. |
| 8 | 1 | Reserved for `deliver` by #93. No emission. |
| 9 | 2 | Kept for the unknown-relation test (`ref_multi`). |
| 10 | 3 | Board `hide`. Allocated December 6, 2026. Only the item author or board host may hide it. |

There is no reservation for `move`. Board membership assignment uses an ordinary `quote` of the join and a TEXT field `N S` (short board number, then never-reused join sequence). It does not allocate a new relation. Hide remains relation 10 (offset 3). [Shared board ADR](../docs/adr/proposed-shared-board.md) · [Forms and authority review #93](https://github.com/mattdrum/Scribe/pull/93)

Message IDs use the domain string `SCRIBE-ID1` and lengths 4, 5, 6, 8 (SPEC §28.2).

## Record kv indexes

Per record type: indexes 0–47 core, 48–95 registered, ≥96 private. The core indexes are the field order in `scribe.records`.
