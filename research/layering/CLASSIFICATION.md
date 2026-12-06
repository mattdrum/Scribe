# Phase 1c classification

Read-only inventory pinned to [main 8f76abf](https://github.com/mattdrum/Scribe/tree/8f76abfec1c27b409e74d3259644c4fde3b1384c). L0 = container/dispatch/identity, L1 = intrinsic drawing and presentation, L2 = semantic data and domain-specific lowering, L3 = resource tables and registries. A primary classification does not move bytes or prove a Core viewer can understand every payload.

## All assigned opcodes

Read the assigned codes in [Appendix A](../../spec/appendix-opcodes.md) (133 native + 16 private; `E0–EF` reserved at baseline). Numeric sets below cover all 149, with no overlap: L0 22, L1 63, L2 63, L3 1. Hex ranges inclusive.

| Opcode(s) | Primary | Mixed responsibility and proposed boundary |
|---|---|---|
| 00 NOP, 01 END | L0 | Scope framing/list control, not art. |
| 03 REQLIB | L3 | H embeds resource declaration among L1 ops; validate identity then resolve resource without writing its meaning twice. |
| 04 LAYER | L1 | Pass/display flags, name; not semantic L2 layer. |
| 0E XOP, 0F XOPM | L0 | Length dispatch; registered extension decides L2/L3 role. Unsupported mandatory behavior blocks dependent state. |
| 10–1C drawing state; 20–25 palette/paint | L1 | FONT, palette and style IDs can bind L3; bounded pattern body is L1. |
| 30–3B primitives and clip; 40–50 paths | L1 | Preserve actual primitives and scope/state, not redundant flattened drawings. |
| 60 TEXT, 61 FIELD, 62 TABLE, 63 TEXTPATH, 64 QR | L1 | FIELD/TABLE ref cells bind to L2 template semantics; fonts may need L3 metrics. QR contains payload text; if no safe QR renderer, show inert data. |
| 65 CHART, 66 MAPVIEW, 67 GEOPATH, 68 GEOMARK, 69 GROUNDTRACK, 6A SCHEM | L2 | Legacy draw ops combine L2 projection/interpretation with placement; lower locally to L1; DATASET, ORBIT, topology and SCHEM pins must be understood before canonical drawing. |
| 70–75 scopes/transforms; 78–7A SYMDEF/USE/REPEAT | L1 | User symbols are L1 bodies; standard symbol IDs L3. Declarative and bounded. |
| 80–83 OBJ/OBJ_END/TIMELINE/TRACK | L2 | Animation is Standard, but OBJ scope affects static L1; specify t=0 and transform rules. |
| 90–9C audio | L2 | TEMPO, TPQ, PROGRAM, NOTES, CW, TONE, CHIRP, WAIT, START, START_KEY, VOLUME, PATDEF, PLAY. Core can summarize without synthesizing; L3 GM/Morse tables. |
| A0–A8 META/GEO/GRID/APRS/VCARD/QSO/SCHED/DATASET/ORBIT | L2 | Preserve data and its unit/time semantics, L1 presentation is derived. |
| A9 HASH, AA SIG | L0 | Ancillary r carries integrity data, never verified by presence alone. |
| AB–AE WPT/ROUTE/GTRACK/AREA | L2 | Coordinate semantics, precision, refs and topology; no guessed geometry. |
| B0–BF map draw ops | L2 | MOPT, MWPT/MROUTE/MTRACK/MAREA, MRINGS/MLINE/MRAY/MGRID/MSCALE/MNORTH/MLEGEND/MCOORD/MTEXT/MDECL/MLAYER. Lower to L1 only with projection/model understood. |
| C0–C8 3D | L2 | Lower meshes/path/lighting locally. Current capability is mandatory; a true Core-only model needs independent fallback for unsupported 3D. |
| D0 LINK, D1 IMAGE | L2 candidate | LINK's L1 rectangle + L2 action stays inert in Core. IMAGE's rectangle plus L2 bytes becomes checked Core codec or summary only; current raster capability is mandatory. |
| F0–FF private | L0 carrier | Length-skip, preserve raw; no universal display contract. `E0–EF` behavior studied, not implemented in production. |

## Chunks, records and extensions

All chunk envelopes are L0. [SPEC §3](../../spec/scribe-1.0.md#3-stream-and-chunks) and `format.CHUNK_TYPES` account for 12 default types plus QR `q`.

| Chunk | Body layer / overlap |
|---|---|
| H | L1 canvas/palette with L3 REQLIB. |
| D | L1 drawing scopes and some legacy embedded L2 operations. |
| S | L1 local symbols, distinct from L3 built-ins. |
| T, F | L2 template+fields with L1 program inside T; legacy fields may require context. |
| A | L2 timing/tracks to L1 snapshot. |
| G | L1 page/frame/title. |
| X, x | L0 must-understand/optional dispatch with semantics by registered ext ID. |
| u | L2 audio; metadata-only Core option. |
| r | L2 typed records except L0 HASH/SIG. Legacy kv type bit does not give Core units/complete types. |
| p | L0 typed references and L2 relations/selectors (reply, quote, annotate, supersede, ack, forward, root). Capability or digest reference is not proof of authority. |
| q | L0 QR part control in its profile, not semantically read by generic Core. |

| Carried records | Core projection, with limits |
|---|---|
| META, VCARD | L2 identifier/text/value list; links inert. |
| GEO, GRID, WPT | L2 position, time, labels, numeric quantities. Glyph asset absence does not erase coordinates. |
| APRS | L2 typed values, paths and legacy wx units. Do not infer units from field width. |
| QSO, SCHED | L2 callsign/ID, time/duration, frequency/mode/fields; named time and enum conversions. |
| DATASET | L2 labeled typed series/table; no graph engine required for values. |
| ORBIT | L2 element table; not a prediction without pinned model and inputs. |
| ROUTE, GTRACK, AREA | L2 typed positions/time/references, topology/precision need schema. |
| HASH, SIG | L0 check/scope/status; unverified bytes never elevate a correction. |

| Extension in [registry](../../spec/registry.md) | Layer and fallback |
|---|---|
| 64 dimension annotations | L2 semantics lowered to L1; no fabricated dimension without source model. |
| 65 equipment | L2 objects plus L3 type/schema; raw codes instead of guessed names. |
| 66 lexicon | L2 authored text and L3 dictionary. Some encoded values cannot be recovered without dictionary; use independent fallback/notice. STX1 is distinct immutable core grammar. |
| 67 TPLREF | L2 typed slots + L3 template/style/theme; keyed framing helps skip, legacy opaque/unkeyed needs schema; no wire duplicate of expansion. |
| 68 forms | L2 field values and L3 schema/enums; number unnamed fields, not false labels. |
| 69 library objects | L3 resource distribution inside L0 envelope; ADR 0013 approved scope, lifecycle/registry implementation not established in baseline. |
| Other/private and draft 0014–0017 | No allocations in this test. Logbook/math/diagram/CHARTX/ALT semantic payloads normally L2; styling, resource and CDIV boundaries need explicit L1/L3/L0 treatment. CDIV cannot be an optional annotation. |

## L3: published table families, not a freeze manifest

- [Libraries 1–10](../../spec/appendix-libraries.md): Hershey glyphs/metrics (1), general symbols (2), palette (3), zstd dictionary (4), schematic symbols (5), STX1 model (6, immutable Core grammar), GM synth map (7), Natural Earth outline (8), schematic index/geometry/pins (9), map/APRS/GPX symbols (10). Hash semantic pin identities, metrics/dictionary bits separately from substitutable cosmetic assets; a palette used for meaning isn't fully cosmetic. STX1 and zstd are decoder dependencies before L2 fallback.
- [Dictionaries 0–7 and extension/key registries](../../spec/registry.md): equipment, terms, names, places, forms, weather, phrases, starter. L3 includes manifest/pack/template/schema/field/slot/type IDs, style/theme/block switches, compact/short-tag tables, and named regional resources. Input generators, alpha budget JSON and fixture files are not interchangeable wire registries.
- Embedded registries also need a manifest decision: MODE/QSO and GEO/APRS/vCard/schedule/dataset field keys; Maidenhead radix, tstr/states, tags/types/units/date/enum rules; chart colors, geo projections/datum/models and magnetic tables; time/program/waveform/Morse; REF relations/selectors and media/action codes. Freeze grammar constants in the spec and version semantic resources by immutable full hash. Current table-family inventory is not an exhaustive digest list of each generated file.

[QUILL PAYLOAD](https://github.com/mattdrum/Scribe/blob/9275dab/quill/PAYLOAD.md) carries opaque bytes: it may reassemble, validate, retry and deduplicate using transfer context; it must not consult SCRIBE identity, schema, capability or trust to interpret payloads. Complete validated bytes cross the adapter boundary; partial data is not SCRIBE-ID1. QR/PARTS/FM provide separate adapter context, not intrinsic Core draw semantics.

**Verdict:** coverage pass for published assignments; strict single-layer implementation fails without dispatch/lowering exceptions. Missing registered semantics are not inferable from a field ID, and object framing only guarantees a skip boundary. Core profiles need explicit supported/fallback behavior for fields, legacy mandatory capabilities, compressed resources and mixed draw/domain states.
