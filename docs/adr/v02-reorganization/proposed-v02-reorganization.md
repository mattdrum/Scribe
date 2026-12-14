# ADR (draft): SCRIBE 0.2, the breaking reorganization

- **Status:** proposed (draft for Matthew's review; not merged). Number to be assigned at merge; 0018 is the next free one after the pending 0015 to 0017 drafts.
- **Spec:** SPEC section 3 (stream and chunk framing), 3.1 (grammar version), 3.5, 15 (waypoints), 16 (schematics), appendix-opcodes.
- **Relates:** ADR 0010 (alpha compatibility freeze), ADR 0013 (starter pack), ADR 0053; pending ADR 0015, 0016, 0017; the log ADR 0014 draft; PRs 159 to 162 (CDIV, styles, effects, log records, label box, FLAG, outline fonts).
- **Freeze rule ("v1.0 forever"):** pre-1.0 versions (the 0.1 alpha and 0.2) may still break; whatever ships as 1.0 is frozen at 1.0, forever. 0.2 is an ordinary pre-1.0 change. It does **not** override ADR 0010 or the 1.0 lock: ADR 0010 already separates the alpha compatibility freeze from the 1.0 architectural freeze, and its alpha promise is "wherever that is practical", with a reason, vectors and release notes for a breaking change. 0.2 gives that reason (a clean opcode map, header and framing savings, new ops) and lands before 1.0. The V1 architecture (chunks, ops, libraries, capabilities) stays; only numbers and framing change.
- **Draft ROADMAP wording (replaces "Alpha permanently locks the approved V1 wire formats"):** "Pre-1.0 versions (0.1 alpha, 0.2) may still change the wire format, with an ADR, vectors and a release-notes line. Whatever ships as 1.0 is frozen at 1.0, forever."

## Context

Nobody uses SCRIBE yet. The alpha grammar has things we would not choose again: three ops (the 3D family, links, images, waypoints) sit in the wrong families; the "skippable" rule (`code u len body`) is a special case for the registered ops instead of a whole block of the opcode space; a 3-byte stream header, an `H` chunk and a pass byte that cost bytes on every card; no way to address the new 7,401-symbol catalog in one byte; and no way to draw an instrument (a dial, an S-meter, a voltmeter face) or tie one to a schematic test point.

The efficiency study measured what each idea saves on the 189 hand-made real cards. The numbers below come from `scripts/size_study.py` and are rebuilt by running it.

Two facts shape the design:

1. **Renumbering opcodes saves zero bytes** (measured: 177,262 B before and after). It is done only for logic, headroom and one clean rule. Matthew chose a **full re-sort** of all opcodes into a clean logical order by family (Q1, decided).
2. **The 1,281 slot budgets are payload-only.** They compare complete TPLREF payloads (ext 67) with an independent alpha cost oracle. Opcodes, symbol ids and chunk framing are not in those payloads.

The never-restrict rule still holds: every optimization below has a general form that stays available, and none limits what a card can contain.

## Decision

**D1. Grammar version 2.** The first stream byte carries the grammar version in bits 0 to 2 (value 2) and flags (D4, D18). 0.2 apps read 0.2 only. An alpha (0.1) card is rejected with a plain message: **"old format (0.1)"**. The 8-byte file magic is unchanged.

**D2. Opcode map (full re-sort by family, decided Q1).** All opcodes are laid out by family in drawing-pipeline order; families start on a multiple of 8 and spare codes sit at the end of each block. Of the 149 alpha codes, 74 keep their number (16 of them private use) and 75 move. The fixed area is 0x00 to 0xAF (fixed grammar); the skippable block is 0xB0 to 0xDF; fused shortcuts 0xE0 to 0xEF; private 0xF0 to 0xFF.

| range | family | contents |
|---|---|---|
| 00 to 05 | control and structure | NOP, END, REQLIB, LAYER, XOP, XOPM (06 reserved: CDIV; 07 and 08 free) |
| 10 to 1D | drawing state | FILL, STROKE, WIDTH, CAPJOIN, DASH, DASHOFF, MARKERS, FONT, TSIZE, TALIGN, TCOLOR, SHIFT, ALPHA, **PINSIZE 1D** (1E reserved TFX) |
| 20 to 27 | paint | COLOR, COLORA, LINGRAD, RADGRAD, HATCH, PATTERN (26 reserved TEXTURE; **27 reserved CONIC**) |
| 30 to 3B | shapes and clipping | MOVE ... CLIPRECT |
| 40 to 4F | paths | P_MOVE ... P_CLOSE |
| 50 to 57 | path end, transforms and groups | P_END, PUSH, POP, TRANSLATE, SCALE, ROTATE, MATRIX, REPEAT |
| 58 to 5B | symbols and classes | SYMDEF, USE, CLASS, USEG |
| 60 to 63 | text and tables | TEXT, FIELD, TEXTPATH, TABLE |
| 68 to 6A | images, links and codes | IMAGE, LINK, QR |
| 70 to 73 | maps and geo | MAPVIEW, GEOPATH, GEOMARK, GROUNDTRACK |
| 78 to 85 | animation, 3D and charts | OBJ, OBJ_END, TIMELINE, TRACK, nine M3_*, CHART |
| 88 to 97 | audio | TEMPO ... CHIRP, **TUNE 0x95**, **TUNEX 0x96** (tunes decision, Dec 7; 0x97 free) |
| 98 to A2 | records | META ... SIG (A3 to AF free) |
| B0 to BF | skippable: map drawing | MOPT ... MLAYER (unchanged from alpha) |
| C0 to C3 | skippable: map records | WPT, ROUTE, GTRACK, AREA |
| C8 to CB | skippable: schematic and instruments | SCHEM, ANCHOR, LEAD, GAUGE |
| D0 to D1 | skippable: media, labels and tunes | FLAG, LBOX (native, decided Q6); **D2 released** back to skippable growth (was TUNE reservation) |
| D3 to D7 | skippable | reserved: DIAGRAM, CHARTX, PRIM, MATH, ALT |
| D8 to DD | skippable: records and data | reserved: LOGREC, LOGBATCH, **PFX**, **M3PAINT**, **M3_USE3D 0xDC**, **M3_PRIM 0xDD** (DE to DF free growth) |
| E0 to EB | fused | 12 fused shortcuts (EC to EF spare) |
| F0 to FF | private use | unchanged |

New ops: CLASS, USEG, PINSIZE (map pin size), ANCHOR, LEAD, GAUGE, FLAG, LBOX. Reservations added after the first draft (textures ADR draft): **CONIC 0x27** (fixed grammar, so below 0xB0), **PFX 0xDA** and **M3PAINT 0xDB** (skippable). Full table with headroom and the alpha-to-0.2 cross-reference: `v02-01-numbering-plan.md`, `data/opcode-map-0.2.csv`, `data/opcode-crossref-alpha-to-0.2.csv`.

**3D decisions (PM, Dec 7 2026).** 3D object library = **library 15**, tunes keep **library 14**. The two new 3D ops are **0xDC M3_USE3D** (library reference) and **0xDD M3_PRIM** (native primitive), both skippable; 0x86/0x87 stay free for the 3D family. The textured/plain/override mode lives only in M3PAINT (0xDB). A receiver that knows M3PAINT but not the optional glow flags list ignores trailing bytes inside `len`. M3_PRIM uses the textures record's lathe/extrude canonical face order (textures ADR draft §8.4), and face-group ids 16 to 26 (top, bottom, side, surface, tire, hub, spokes, cap_top, cap_bottom, slope, back). The primitive segment rule is integer-only (threshold table in `v02-01-numbering-plan.md`). The compact mesh encoding stays a study until a decoder exists. Lite uses the text fallback for 3D library entries; the 8-entry subset is optional.

**D3. One skippable block, 0xB0 to 0xDF.** Every op in that block is `code u len body`. A decoder that does not know a code in the block skips it by its length, in every grammar version. Codes outside the block that a decoder does not know make the stream invalid, as in v1. All later additions go into the block's free slots, so the "!" special case in the registry goes away. The 12 draft codes from pending ADRs (CDIV, SSTYLE, LSTYLE, TFX, TEXTURE, LOGREC, LOGBATCH, DIAGRAM, CHARTX, PRIM, MATH, ALT) become reservations at the codes shown in the plan; those ADRs are rebased onto them before merge. ADR v02-12 assigns SSTYLE and LSTYLE to 0xDE and 0xDF. Registered ops in the block receive the pen, so `P` fields in them are deltas and move the pen like core ops (WPT and the others can use this later for a further saving, not counted here).

**D4. Framing diet.**
- Byte 0 = `grammar (bits 0 to 2) | MSG (0x08, D18) | NOCRC (0x10) | LIBSET (0x20) | CANVAS (0x40) | LITE (0x80)` (LITE: see D14). Then `u caps`. File/stream auto-detection: file form = the exact 8-byte magic `89 53 43 52 42 0D 0A 1A` (replaces the alpha sentence "a version byte is always < 0x80"). Then `u caps`. The libset is sent only when it is not the default (flag LIBSET). The minimal header is 2 bytes instead of 3.
- CANVAS puts `u W, u H, u bg, u npal` in the header, immediately followed by `npal` top-level wire ops encoded with a fresh pen. This replaces the alpha `H` chunk. The first `D` is an ordinary drawing chunk with its own fresh pen. A palette-only canvas needs no drawing chunk.
- A pass-0 drawing chunk is letter `D` with no pass byte. Pass 1 and up use a new letter `L` with the pass byte. (Critical, upper case, as `D`.)
- NOCRC omits the stream header CRC and all chunk CRCs. **Default: CRC stays on.** NOCRC is for carriers that already protect integrity (QUILL objects). Q3.
- Message ID: domain tag `SCRIBE-ID2`; the preimage is the header bytes after `caps` excluding the header CRC, then every chunk as `type u len payload`, as today. All message ids change; a reference to an alpha id is dangling by design.

**D5. Fused ops (recommend 12, not 16).** Twelve one-byte shortcuts, E0 to EB, each a fixed run of at most 3 base ops. A fused op is only a shorter spelling; the encoder may always write the plain ops and the decoder expands. The set: COLOR+COLOR, TCOLOR+TEXT, FILL+STROKE, FONT+TSIZE, TALIGN+TCOLOR+TEXT, WIDTH+FONT+TSIZE, FILL+STROKE+RECT, WIDTH+TSIZE, P_MOVE+P_LINE, COLOR+COLOR+COLOR, MOVE+LINE, FILL+STROKE+WIDTH. Four codes (EC to EF) stay spare. This **deviates from the "16 pairs" in the request** on purpose: the unconstrained top 16 includes several long project-specific macros (5 to 13 base ops) that fit the corpus, not the format. Limited to 3 base ops, 12 give median 15 B after compression, 16 give 16 B. Extra codes buy almost nothing. Matthew's call (Q5).

**D6. Symbol ids by class (the CLASS mechanism).** `CLASS u page` sets a page; `USE` then takes a local offset: global id = 128 x page + offset. Page 0 is today's flat meaning. `USEG` has USE's operands but always reads a global id (user symbols and one-off symbols from another class). The page resets to 0 at the start of every chunk and every nested op body, and is not saved by PUSH/POP. Class ids are the first page of each catalog window: equip 1, safety 7, map 12, naut 17, test 21, ems 25, way 29, wx 33, astro 37, ham 40, avia 43, tech 46, care 49, rc 51, logo 53, elec 55. Pages 57 to 127 are free (9,088 ids). All 950 Tier A symbols have local ids below 128, so they cost 1 byte in class mode. Choosing a class is optional, a CLASS costs 2 bytes, and the sender picks switches with a small dynamic program only when they pay. Global reach is inherent, so class mode cannot restrict anything. User symbols stay 0 to 127. Ids from 16384 are never assigned (a conformance test for an unknown symbol uses one; the alpha id 199 in `library_mismatch.sbrd`, which no library defined, becomes 16583). WPT and MLEGEND symbol operands stay an index into the waypoint table (49 entries, library-10 order kept; extended by append), because the library-10 symbols are now spread over classes. The 89 legacy symbol ids and 145 legacy schematic types have fixed new places (`data/use-legacy-remap-0.2.json`).

**D7. SCHEM v2 part packing.** Header flags become a ULEB (WIRES, NETS, RKM, HOP, COMPACT, NOEXT, EXT, then IEC, NOREF, NOVAL). Each part starts with one head byte: bit 7 NIB (placement as two signed nibbles in one byte), bits 6 to 5 orientation (rot 0, rot 1, rot 0 flipped, rot 1 flipped), bits 4 to 0 the hot-type index; 31 = ESC, which is followed by today's long form (`u type, b o, s dx, s dy`). The 31 hot types are the most frequent in the corpus (92% of parts); a packed part is 3 bytes (2 with NIB) against 4 today; an ESC part costs 1 more. Types are numbered by a new wire index: hot 0 to 30, then the next 97 by corpus use then library order (1 byte when escaped), then the rest of the 145 library types, then the 662 new catalog types (tier A, B, C order). 217 wire indices (807 to 1023) stay free; 1024 and up remain payload-defined custom symbols. Extent (`u w, u h`) stays by default; NOEXT omits it when every reader supports schematics. Netlist mode and the router are unchanged.

**D8. Compression on by default, with a dictionary choice.** Default encoder mode `robust`: per chunk, the smaller of raw and zstd, which a receiver without any dictionary can read. A trained dictionary ("library 4 v2", 4 KB, trained on 0.2-encoded cards) is used when the receiver is known to hold it (REQLIB or the capability exchange). The alpha standard dictionary was trained on alpha opcodes and must be retired. Numbers (189 real cards, median saving per card against the alpha raw encoding): 0.2 + robust 48 B (14.3%); 0.2 + old standard dictionary 61 B (16.1%); 0.2 + new 4 KB trained dictionary 78 B (22.9%, leave-groups-out cross-validation); 8 KB 89 B (24.1%); 2 KB 77 B (20.6%). The alpha figures were 24 B, 40 B and 56 B. Caveat: the corpus is project-authored, not captured from users, so retrain at the freeze on a larger set. Q4.

**D9. GAUGE (0xCB), ANCHOR (0xC9), LEAD (0xCA).** Specified in `02-gauge-and-diagnosis.md`: twelve styles, 7 to 17 bytes, zones and a target marker; instruments and probe leads bound to schematic pins and nets; one capability bit, 2^23 `instruments`, ignorable. ANCHOR and LEAD never change the parse-level pen: the sender always writes the position it drew, and the receiver may snap to the resolved anchor when it can. A receiver without the op draws nothing for it, so a numeric TEXT companion is recommended.

**D10. Logo retirement.** Class `logo` (page 53) ids are append-only and never reused. A retired logo is marked in the library table and the signed manifest (revocation list); a receiver with the update draws the symbol's `text_fallback` in the symbol box, in the current font and colour, forever. The same rule applies to any symbol removed on request. See `03-logo-retirement-and-open-items.md`.

**D11. Open items settled here.** FLAG kind 10 = historic political flags (revisioned, name and years as text fallback). Waypoint 529 keeps id 529 (index 17, global 3202), is renamed first-aid plus, and is redrawn; SPEC 15.4 wording changes. The look is Q9.

**D12. One-time migration (decided Q2, as changed by Matthew).** The conversion from alpha (0.1) to 0.2 runs **once**. Old alpha files are obsolete afterwards: no user-facing converter, no app support for alpha, no long-term compatibility promise. The migration is a single pass over every card in the repo (samples, conformance, goldens, templates, starter pack, wiki images) plus any cards Matthew supplies. The converter is kept only as an archived migration tool (`tools/migrate-0.1-to-0.2/`, marked one-time and unsupported). The 74 policy cases get their defaults applied in that single pass (`05-migration-plan.md`, `data/migration-74.csv`). Fix-ups in the pass: F-chunk template CRCs recomputed for the 0.2 template, reply parent ids rewritten to the parent's 0.2 message id, signed cards re-signed with the public demo key. Generated samples, vectors and budgets are rebuilt from their scripts; deliberately broken decoder-test fixtures (conformance/invalid, truncated, fuzz regressions) are rebuilt natively for 0.2, not converted. Verification: `VERIFY-REPORT.md`.

### Decision list: PM decisions of Dec 7, 2026 (all settled)

| # | decision | outcome |
|---|---|---|
| 1 | Map pin size (PINSIZE 0x1D) | **Decided:** default 8 canvas units; label offset 5 × size / 8; scoped by PUSH/POP (`pinsize/07-map-pin-size.md`) |
| 2 | 12 decoder-test fixtures that cannot be converted | **Decided:** rebuild natively for 0.2 in their test scripts |
| 3 | Whole-stream compression | **Decided:** no (adds at most 1.5 %, loses per-chunk isolation) |
| 4 | Raw deflate | **Decided:** `cmode` 3, per chunk, Lite only |
| 5 | Lite flag | **Decided:** header byte 0 bit 7 (0x80); SPEC line reworded to "file form = exact 8-byte magic" |
| 6 | Lite content | **Decided:** as drafted in `v02-08-lite-profile.md` (excludes 3D/animation, audio, gradients/textures, images, stream symbol definitions) |
| 7 | Lite symbol library | **Decided:** the ~32-symbol Lite library |
| 8 | Dictionary | **Decided:** 4 KB, retrained at the freeze |
| 9 | Banned sample strings | **Decided:** scrub from repo content in the migration pass; Matthew's private cards untouched (his call) |
| 10 | No-growth regression test | **Decided:** add it |
| 11 | Sequencing | **Decided:** this ADR first, then rebase the rest |

**D13. PINSIZE (0x1D).** A drawing-state op `PINSIZE u size` sets the map pin size in canvas units for GEOMARK, scoped by PUSH/POP. 0 means the default, **8 canvas units** (today's look). Label offset = 5 × size / 8 (at 8 this is today's +5). Cost 2 B, 0 B when the default is wanted. PINSIZE does not change MWPT's own size field. Spec and vectors: `pinsize/07-map-pin-size.md`, `pinsize/pinsize_vectors.json`.

**D14. Full and Lite profiles.** Full is 0.2 as specified here. Lite is a strict subset for ESP32-class receivers: Lite ⊂ Full, and a Lite card is an ordinary 0.2 card. **LITE flag = header byte 0 bit 7 (0x80)**, zero extra bytes, meaning "Lite-only content". File/stream detection uses the exact 8-byte magic. Lite excludes 3D and animation, audio, gradients/textures (flat-colour fallback = first stop), images and stream symbol definitions; 352 of 484 cards are Lite-compatible as they are. Lite library: about 32 symbols (waypoint pins, Tower, Yagi, Dipole, Radio, Globe, Tree, … and the 31 hot SCHEM types). 3D library entries show their text fallback on Lite; the 8-entry subset is optional. **Compression:** raw deflate `cmode` 3 per chunk, Lite only, only when it saves; no zstd required on Lite; no whole-stream mode. Details: `v02-08-lite-profile.md`.

**D15. Tunes and 3D slots.** Tunes: plain audio ops **0x95 TUNE** (`u id`) and **0x96 TUNEX** (`u len ...`), tunes library = **library 14**; 0xD2 released. 3D (PM): 3D object library = **library 15**; **0xDC M3_USE3D** (library reference, `u len, u entry_id, [u nparams, params...]`) and **0xDD M3_PRIM** (native primitive), both skippable. The textured/plain/override mode lives only in **M3PAINT 0xDB**. A receiver that knows M3PAINT but not the optional glow flags list ignores trailing bytes inside `len`. M3_PRIM canonical face order adopts the textures record's lathe/extrude rules; face-group ids 16 to 26 (top, bottom, side, surface, tire, hub, spokes, cap_top, cap_bottom, slope, back). The primitive segment rule is integer-only (threshold table in `v02-01-numbering-plan.md`). The compact mesh encoding stays a study until a decoder exists.

**D16. No-growth regression test.** A size ledger of exact sizes for shipped cards plus 12 frozen canary cards re-encoded by the current encoder; growth fails CI unless the PR attributes it (`history/SIZE-HISTORY.md`, `history/proposed-no-growth/`).

**D17. Sequencing.** This ADR lands first; PRs 159 to 162 and ADRs 0015 to 0017, and the tunes, textures and 3D drafts, are rebased onto the new map afterwards. Nothing is merged without Matthew's OK. Update Dec 13, 2026: Matthew approved starting the one-time conversion now (phase 1: backup, this update and the plan in `docs/roadmap/0.2-conversion-plan.md`).


## Update, Dec 13, 2026: header roles in the core, plus textures and 3D folded in

Matthew approved doing the one-time 0.2 conversion now, before more content is made, and widened 0.2 to include four more items. Old receivers do not matter (nobody uses SCRIBE yet), so nothing here needs to be skippable for their sake.

**Symbol library expansion: not finished.** The 7,401-symbol catalog v2 is still a proposal ("nothing on the wire"). It lists 6,688 entries, and 234 of them exist today. It was supposed to come before 0.2, but 0.2 does not need to wait for it: D6 already gives every catalog class its id page. Symbols drawn later fill ids that are already reserved, so adding them never renumbers anything or forces a second conversion.

**D18. Message header in the core (replaces the skippable XOP 72 in ADR 0054 draft, PR #240).**

*Where it sits.* Byte 0 changes slightly. The grammar version uses bits 0 to 2 (value 2; eight versions is plenty before and after 1.0). Bit 3 is a new flag, **MSG** (0x08): the card carries a message header. The other bits stay as in D4: NOCRC 0x10, LIBSET 0x20, CANVAS 0x40, LITE 0x80. The stream header becomes:

```
byte0  u caps  [libset if LIBSET]  [u W, u H, u bg, u npal, palette ops (npal ops) if CANVAS]  [u hlen, entries (hlen bytes) if MSG]  [crc16 if (MSG or CANVAS) and not NOCRC]
```

- With MSG clear, the sender omits both hlen and the entries. The 1,281 budgets are untouched either way, because they measure TPLREF payloads only.
- Decided Dec 13: the canvas header carries the CRC too (2 B, same as alpha's H chunk CRC). When MSG or CANVAS is set and NOCRC is clear, one CRC-16 covers byte 0 through the last header byte, including any palette and message entries. With both flags clear or with NOCRC set, the sender omits the CRC.
- On a CRC mismatch, the receiver keeps the canvas and continues decoding chunks. With MSG set it drops the entries and warns `message header damaged`. A canvas-only header warns `stream header damaged`. Message ID admission fails with the same text.
- The message ID preimage (D4) already starts at the bytes after caps, so it covers the message header. The header CRC is left out of the preimage, just as chunk CRCs are. SIG and HASH cover every stream byte before their record, so they sign the header too, and no placement rule is needed any more.
- Lite cards may carry the header.

*Entry framing.* Each entry is `u tag` followed by its body. The tag range sets the body's size, so a reader skips tags it doesn't know and keeps them as raw data. This lets the header grow between 0.2 and 1.0 without breaking anything:

| tags | body |
|---:|---|
| 0–7 | none |
| 8–15 | 1 byte |
| 16–23 | 2 bytes |
| 24–31 | 4 bytes |
| 32–47 | base-40 text: `u nchars` then 2 × ceil(nchars / 3) bytes (no length byte needed: the size follows from nchars) |
| 48–63 | core, `u len` then bytes |
| 64–127 | registry, `u len` then bytes |
| 128+ | private or experimental, `u len` then bytes |

*Core tags (0.2).* Base-40 packing, grid packing, the canonical forms and the To matching rules are as in ADR 0054 draft sections 4 to 6. The changes from 0054 are: no XOP wrapper; no To-list wrapper (tag 32 in 0054), because To entries can now simply repeat and their order is the list order; a size-implied base-40 range, which saves the length byte on every callsign; and a 1-byte @EVERYONE.

| tag | role | body | bytes incl. tag |
|---:|---|---|---:|
| 0 | To: CQ, no target | none | 1 |
| 1 | To: @EVERYONE (general traffic, never "To you") | none | 1 |
| 8 | Priority: 0 routine, 1 welfare, 2 priority, 3 emergency | 1 byte | 2 |
| 9 | To: CQ target (enum below) | 1 byte | 2 |
| 16 | To: CQ grid, 2 or 4 characters | 2 bytes | 3 |
| 17 | Location: grid, 4 characters | 2 bytes | 3 |
| 24 | To: CQ grid, 6 characters | 4 bytes | 5 |
| 25 | Location: grid, 6 characters | 4 bytes | 5 |
| 26 | Date/time: Unix minutes, UTC, unsigned | 4 bytes | 5 |
| 32 | To: callsign | base-40 | `K2XYZ` 6, `W1AW/P` 6, `VE3/K2XYZ` 8 |
| 33 | To: @group (1–12 of A–Z 0–9 -, stored without @) | base-40 | `SCRIBENET` 8, `ARES-TN` 8 |
| 34 | From (sending station) | base-40 | `K2XYZ` 6 |
| 35 | Callsign, when not the same as From | base-40 | 6 typical |
| 48 | Subject | UTF-8 | 2 + text (`Net check-in` 14) |
| 49 | Message (only when the drawing, a template field or a form field does not already carry the text) | UTF-8 | 2 + text |
| 50 | Location: lat/lon, `s lat·1e5, s lon·1e5` | core | about 10 |
| 51 | To: @group, UTF-8 fallback (longer than 12 characters, or characters outside base 40) | UTF-8 | 2 + text |

For the examples below, hlen takes 1 byte. A card with MSG alone adds 2 more bytes for the CRC unless NOCRC is set. A card with CANVAS already carries that CRC when enabled.
- To `K2XYZ` only: 6 + 3 = **9 B** (0054 in XOP form: 13 B).
- To `K2XYZ @SCRIBENET CQ DX`: 16 + 3 = **19 B** (0054: 24 B).
- A typical reply (To, From, Date/time): 17 + 3 = **20 B**. The converter counts the META bytes this replaces, so the real net change gets measured rather than guessed.

Every role appears at most once, except the To entries. Reply-to stays the REF reply entry (§28.3–28.4).

*CQ target enum (1 byte):* 0 DX; 1–40 CQ zones; 41–47 continents NA, SA, EU, AF, **AS = Asia**, OC, AN; 48–98 US states and DC in USPS order; **99 US-AS American Samoa**, 100 US-GU, 101 US-MP, 102 US-PR, 103 US-VI; 104–255 reserved. `CQ AS` always means Asia, and American Samoa is written `CQ US-AS`. Input may also give the other territories without the `US-` prefix, because PR, VI, GU and MP don't collide with anything.

**D19. Receivers, META and DX (decided Dec 12–13, 2026).**
- Receive shows all traffic in time order. "To you" only marks a card, drives the To me filter and raises alerts. It **never re-sorts** anything (this replaces 0054 §10 item 3).
- **META AUTHOR is dropped from new cards.** The header From is the originator for message-ID scope (§28.2) and for the "who may correct" rule. If there is no From, the transport-reported sender is used, as today. META TITLE and META CREATED are dropped the same way, in favour of Subject and Date/time. The other META keys stay (DESC, LICENSE, LANG, SOFTWARE, SERIAL, URL, KEYWORDS). The converter moves AUTHOR, TITLE and CREATED into the header, and its "same fields" check compares across that mapping.
- **DX** uses a pinned, dated copy of AD1C's `cty.dat` country file, bundled with every receiver as library data. Its release date and SHA-256 go in the library manifest, and it changes only with a library revision. `CQ DX` matches when my country is not the sender's country. If either country is unknown, it does not match.

**D20. Textures and fill patterns.** The textures draft is now part of 0.2: [`v02-09-textures-and-fill-patterns.md`](v02-09-textures-and-fill-patterns.md). Already fixed by this plan: CONIC 0x27, PFX 0xDA, M3PAINT 0xDB, face-group ids 16–26, and Lite drawing the 3D text fallback. It builds on ADR 0017's `TEXTURE` 0x26 registry (PRs #49 and #52, still open), so 0.2 takes in TEXTURE and its 100 core ids as well. Its remaining choices are listed under open decisions below.

**D21. Procedural 3D operations (needs its own ADR, outline only).** The alpha already has M3_LATHE, M3_EXTRUDE, M3_MESH, M3_WIRE, M3_PLACE, M3_REPEAT, M3_CAMERA, M3_LIGHT and M3_DRAW (0x7C–0x84 in 0.2), and the plan adds M3_PRIM 0xDD, M3_USE3D 0xDC and M3PAINT 0xDB. The ADR has to settle:
1. Which ops are missing: sweep along a path is the obvious one, perhaps loft as well. Slots: 0x86 and 0x87 are the last free codes in the 3D family, and the skippable block has room.
2. Exact integer tessellation for every op (Q15 sine table, segment-count threshold table, rounding), so that Python and Rust produce identical triangles and identical pixels.
3. Units and precision of 3D coordinates, and how they relate to CDIV and the canvas.
4. Face order and face groups for each op, so M3PAINT plans and library defaults can point at faces (the M3_PRIM rules in D15 extend to sweep).
5. Booleans (CSG): yes or no.
6. Limits: triangles per object and per card, nesting depth for repeat and place.
7. Shading model and painter's-sort tie-break (the textures draft §8.8 has one).
8. Lite behaviour (static frame or text fallback).
9. Vectors: one per op, and one cross-implementation pixel test per op.

**D22. 3D object library id layout (library 15, agreed spec).**
- 65,536 ids in **64 blocks of 1,024**. As a varint, ids 0–127 cost 1 byte, ids up to 16,383 cost 2 bytes, and higher ids cost 3 bytes.
- The **most-used items get the lowest ids**. Block 0 (0–1,023) holds the most-used objects across all categories, in order of use, so the top 128 are 1-byte references. Blocks 1–61 hold category blocks for everything else. **Block 62 (63,488–64,511) is local-only and experimental**: it is never sent as a standard reference, and a receiver that doesn't have the object shows the text fallback. **Block 63 (64,512–65,535) is reserved.**
- Ids are permanent. A replaced or improved item **keeps its id and is marked deprecated** (it is still drawn), and its successor gets a new id. Ids are never reused.
- **Levels per id:** L0 frozen procedural build steps, at most 300 B. L1 GLB, at most 2k triangles and 50 KB. L2 GLB, at most 10k triangles and 300 KB. L3 GLB, at most 30k triangles and 2 MB. All levels share footprint, orientation and up to 8 named colour groups.
- **Everything ships fully bundled** in every receiver, with no downloads. A card sends only M3_USE3D (id plus parameters, 4–7 B).

### 0.2 decisions U1 to U17 (all decided by the PM on Dec 13, 2026, each as recommended)

| # | question | decision |
|---|---|---|
| U1 | Should the message header carry its own 2-byte check value when CRC is on? | **Decided:** **Yes.** A misrouted or mislabelled card is worse than 2 bytes. |
| U2 | Besides AUTHOR, should META TITLE and CREATED also go, now that Subject and Date/time exist? | **Decided:** **Yes.** One home per fact. The converter moves them. |
| U3 | When a card's GRID or GEO record is the card's own location, should it become the header Location? | **Decided:** **Yes**, for card-level location only. Map and waypoint data stay as they are. |
| U4 | Which cty.dat release to pin, and can it be bundled? | **Decided: bundle it.** AD1C's country files are published under an MIT-style permission notice (country-files.com/copyright, checked Dec 13, 2026): use, copy, modify and redistribute are allowed if the copyright and permission notice ship with every copy. So the apps bundle `cty.dat` with that notice in the third-party licenses (About, not on cards). Pin the newest release on the day the apps slice starts (newest on Dec 13, 2026: CTY-3639, VER20261130, Nov 30, 2026) and record its date and SHA-256 in the library manifest. Fallback if the terms ever change: our own prefix table built from the ITU allocations. |
| U5 | Bring ADR 0017's TEXTURE (#49/#52) into 0.2? | **Decided:** **Yes.** The textures draft depends on it, and adding it later would be another breaking change. |
| U6 | Free hatch angle: new HATCH styles 7/8, or only through PFX rotation? | **Decided:** **Styles 7/8.** They're cheaper (8–9 B against 12–13 B), and that's fine before 1.0. |
| U7 | Pattern transform per paint slot (PFX with an object-anchor flag), or per shape? | **Decided:** **Per paint slot.** Shapes that share it cost 0 extra bytes. |
| U8 | Geometric tilings as TEXTURE presets in a new family T? | **Decided:** **Yes.** One registry, 5 B each. |
| U9 | Texture library size: 51 one-byte slugs now (all of the 1-byte ids that are left), more later at 2 bytes? | **Decided:** **Accept 51 now.** |
| U10 | Move section-steel (88) into the core tier? | **Decided:** **Yes.** |
| U11 | A name like "galvanized" in a 3D default: texture or colour? | **Decided:** Look it up as a **texture first, then as a colour**. |
| U12 | Procedural 3D: add sweep (and loft)? Which slots? | **Decided:** Add **sweep at 0x86** (fixed grammar, part of the 3D family). Leave loft out until a real card needs it. |
| U13 | Procedural 3D: booleans (CSG)? | **Decided:** **No.** Exact integer CSG is hard to make identical everywhere. Use place, repeat and the library instead. |
| U14 | 3D library: does the card ever choose L0–L3? | **Decided:** **No.** The receiver picks the level. L0 is the normative render used for vectors and the converter's pixel checks, and L1–L3 are display upgrades. |
| U15 | 3D library: are ids assigned by use now, at the 0.2 freeze, replacing the batch category ranges (ham-radio 0–127, components 128–255)? | **Decided:** **Yes, assign at the 0.2 freeze.** Nothing has shipped, so nothing has to be deprecated yet. |
| U16 | Signed cards: demo-key re-signing is already decided. What about Matthew's own signed cards? | **Decided:** **He re-signs them on his own machine** with a script from the converter slice. Private keys never leave it. |
| U17 | PR #240 once this lands? | **Decided:** **Close it as superseded** by D18 and keep its tables as the reference. |

## Consequences

- Median card is 23 B (7.0%) smaller uncompressed with the CRC kept, 26 B (7.9%) with NOCRC; with default compression 20 B (5.1%) and 23 B (6.5%). Schematics gain most (median 10%). Totals and per-type tables: `v02-04-size-study.md`.
- **Budgets:** the 1,281 slot budgets stay green without re-baselining: unmodified `check_slot_budgets.py` passes 1281/1281 with the alpha tables and with the 0.2 tables patched in (`scripts/budget_check_v02.py`). What changes is the template CRC value, never its size.
- Every file, vector, conformance golden and the starter pack are regenerated; all message ids and signatures change.
- No alpha reader in the apps: 0.2 apps reject alpha cards with "old format (0.1)".
- A new sender-side dynamic program (CLASS) and a fusion pass exist; both are optional encodings.
- The registry loses the "!" special case; new ops cost no design work beyond picking a free slot in 0xB0 to 0xDF.

## Alternatives considered

- **Keep 133 codes and move only the 16 misfiled ones.** The first draft; superseded by Matthew's choice of the full re-sort (Q1). Both save zero bytes; the full re-sort gives every family a contiguous block with headroom.
- **16 fused pairs.** Rejected for the overfit reason above; kept as a question.
- **Class selection through REQLIB.** Rejected: REQLIB only declares libraries; it cannot express a base for ids.
- **Make ANCHOR move the pen to a resolved point.** Rejected: parsing would then depend on a render-time lookup and absolute positions would depend on layout.
- **CRC off by default.** Rejected: 3 bytes per card is not worth losing damage detection on lossy carriers.
- **Version byte 1 reused with flags.** Rejected: 0.2 streams must be unmistakably not v1.
