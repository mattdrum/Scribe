# Proposed ADR — FLAG: a parametric flag command keyed by a namespace and a code

**Status:** proposed for implementation, with the encoding and table rules below **decided by Matthew** on 7 Dec 2026 (America/New_York). He first approved a parametric `FLAG` command keyed by country code, with a text fallback, covering state flags and other commonly recognized flags. He then chose the add-on slot (`XOP` extension 71) and confirmed the table rules in §13. **Nothing here is on the wire yet.** Official `spec/vectors` rows, the encoder and decoder, and the library table wait on acceptance of this ADR as a whole. The decided ids (`XOP` 71, library 13 and advisory bit 2^22) are recorded in the spec registries and as reference-code constants; nothing emits or interprets `FLAG` yet.

**Origin.** Matthew, reviewing the symbol catalog: national flags should not be hundreds of frozen `USE` ids. He then added state flags and other commonly recognized flags, with a kind/namespace byte plus a code.

**Sample data** in the vectors and examples is only W1AW, K2XYZ, Newington CT and FN31pr.

---

## 1. Summary

- A placed flag is `FLAG` at point `P`, at a size, with a **kind** (which table) and a **code** (which flag in that table).
- The receiver draws a **simplified, frozen design** from a versioned flag library. A receiver that does not know that kind or code draws the code as **text in a box** of the same size. The card is never rejected.
- A country's flag may change after V1 is frozen. The rule is: **artwork for an issued (kind, code, revision) never changes**. A new design is a new revision. Old cards keep the old drawing.
- The op is a skippable `XOP` so a decoder that does not implement `FLAG` at all skips it by length and continues. That is the same pattern as LBOX (extension 70). Matthew chose this add-on slot rather than a new core opcode.

**Decided assignments** (Matthew, 7 Dec 2026). The capability bit 2^22 was decided later the same day.

| Item | Value | Status |
|---|---|---|
| Encoding | `XOP` (`0x0E`), extension id **71** | Decided. 64–69 are assigned; 70 is the provisional LBOX id. Every v1 decoder already skips unknown `XOP`s by length (§19, step 13) |
| Flag library | **13**, `flags` v1, not in libset 1 | Decided. 1–10 are on main. Library numbering settled by the PM on 7 Dec 2026: **11** outline fonts (#161), **12** stickers (ADR 0017), 13 flags (this ADR), 14 tunes, 15 3D object library, **16** math (ADR 0017). No two libraries share a number |
| `size` | The hoist (height when the flag hangs to the right). Width follows the table aspect | Decided |
| Anchor | Geometric centre, like `USE` | Decided |
| Kind 4 | Held for other countries' ISO 3166-2 subdivisions; not assigned in v1 | Decided |
| Companion `TEXT` for old receivers | Optional in the editor, **off by default** | Decided |
| Red Cross / Red Crescent / Red Crystal, and the Olympic flag and rings | Excluded, and not reserved for later inclusion | Decided |
| Capability bit | **2^22** (4,194,304), ignorable, advisory, unset by default | Decided (Matthew, 7 Dec 2026) |

---

## 2. Opcode choice

Free slots on `origin/main` (`spec/appendix-opcodes.md`) in the symbol block `0x70–0x7F` include `0x76`, `0x77` and `0x7B–0x7F`. `0x78–0x7A` are `SYMDEF`, `USE` and `REPEAT`. `0x6A` is already `SCHEM`. Proposed drafts have already spoken for some other free slots: `0x05` CDIV, `0x06` SSTYLE, `0x07` LSTYLE, `0x1E` TFX, `0x26` TEXTURE, `0x6B–0x6F` CHARTX / PRIM / MATH / DIAGRAM / ALT (ADR 0017). LBOX uses `XOP` extension 70, not a core opcode. Extension 69 is the library-object bit (524,288).

A new **unprefixed** core opcode such as `0x7B` would sit nicely next to `USE`, but a decoder that does not know `0x7B` cannot know it is length-prefixed, and would lose sync. Map and schematic ops can use a `!` body only because those opcodes are already in the v1 grammar. `FLAG` is not.

**Decision (Matthew, 7 Dec 2026):** encode `FLAG` as an ignorable `XOP`, extension id **71**:

```
FLAG  =  0x0E, uleb(71), uleb(len), payload[len]
payload  =  P, size:u, kind:u8, code:u16be, [revision:u8]
```

`P` is the usual pair of signed zigzag varints. `size` is the hoist (the short side, the flag's height when hanging from the left) in grid units. The fly (width) comes from the aspect ratio in the flag table. `kind` selects the namespace. `code` is always two bytes, big-endian, so every kind has a fixed layout. `revision` is omitted in v1 encodings and defaults to 1; a later library version may send it when a second design exists for the same kind and code. Unknown trailing bytes in a longer `len` are ignored.

`ROTATE`, `TRANSLATE`, `SCALE`, `PUSH` and `POP` apply as they do to `USE`. The default orientation is hoist on the left, fly to the right. The default anchor is the geometric centre, like most general symbols, so a flag can replace a `USE` in a layout without a new placement convention.

---

## 3. Kinds and codes

Kind values 0–9 are assigned in this ADR. Kinds 10–127 are reserved for later append-only namespaces (for example other countries' subdivisions). Kinds 128–255 are not assigned. A kind, once used, is never reused for a different namespace.

### 3.1 Kind 0 — National flags (ISO 3166-1 alpha-2)

| Field | Value |
|---|---|
| Code | Two ASCII letters, packed as the two bytes of `code` (`55 53` is `US`) |
| Count | The officially assigned ISO 3166-1 alpha-2 codes (249 as of this writing). User-assigned and otherwise reserved ISO codes are not in v1 |
| Source | [ISO 3166-1](https://www.iso.org/iso-3166-country-codes.html) |
| DXCC | A side table maps ISO codes to ARRL DXCC entity numbers where the mapping is one-to-one. It does not replace kind 1 |
| Fallback text | The two letters, for example `US` |

Letters are stored and matched in uppercase. A lowercase pair is accepted and folded to uppercase.

### 3.2 Kind 1 — DXCC entity number

| Field | Value |
|---|---|
| Code | Unsigned 16-bit entity number, big-endian (`01 23` is DXCC 291, the United States) |
| Count | The ARRL DXCC list frozen with the library, including deleted entities so a historic QSL still resolves (about 340 current, plus deleted) |
| Source | [ARRL DXCC list](https://www.arrl.org/dxcc-list) |
| When to use | Entities that have no ISO 3166-1 code, deleted entities, or a sender who already thinks in DXCC numbers. Where a current entity has an ISO code, kind 0 and kind 1 draw the same frozen design |
| Fallback text | `DXCC 291` (the letters `DXCC`, a space, and the decimal number, no leading zeros) |

### 3.3 Kind 2 — United States subdivisions (ISO 3166-2:US)

| Field | Value |
|---|---|
| Code | Two ASCII letters of the subdivision, without the `US-` prefix (`43 54` is Connecticut, `US-CT`) |
| Count | 50 states, the District of Columbia, and the six ISO 3166-2:US territories (AS, GU, MP, PR, UM, VI): **57** |
| Source | [ISO 3166-2:US](https://www.iso.org/obp/ui/#iso:code:3166:US) |
| Fallback text | `US-CT` |

### 3.4 Kind 3 — Canadian provinces and territories (ISO 3166-2:CA)

| Field | Value |
|---|---|
| Code | Two ASCII letters, without the `CA-` prefix (`4F 4E` is Ontario, `CA-ON`) |
| Count | 10 provinces and 3 territories: **13** |
| Source | [ISO 3166-2:CA](https://www.iso.org/obp/ui/#iso:code:3166:CA) |
| Fallback text | `CA-ON` |

### 3.5 Other countries' subdivisions

**Decided: reserved for a later library version.** Kind **4** is held for ISO 3166-2 outside the United States and Canada. v1 does not assign English counties, Australian states, Japanese prefectures, or any other subdivision set. The length prefix on the `XOP` is what lets kind 4 later use a longer code (country plus subdivision) without moving kinds 0–3. A v1 receiver that sees kind 4 draws the text fallback.

### 3.6 Kind 5 — International organizations

| Code | Flag | Notes |
|---:|---|---|
| 1 | United Nations | UN flag guidelines permit informational depiction; this is a simplified field, not a claim of affiliation |
| 2 | European Union | |
| 3 | NATO | |
| 4 | African Union | |
| 5 | ASEAN | |
| 6 | Arab League | |
| 7 | Organization of American States | |
| 8 | Caribbean Community (CARICOM) | |
| 9 | Pacific Islands Forum | |
| 10 | Council of Europe | |

Count in v1: **10**. Source: each organization's published flag description, redrawn as a simplified SCRIBE design. Fallback text: a short official abbreviation (`UN`, `EU`, `NATO`, `AU`, `ASEAN`, `AL`, `OAS`, `CARICOM`, `PIF`, `COE`).

**Excluded, and not reserved for later inclusion in this table:**

- The Red Cross, Red Crescent and Red Crystal emblems, and flags that are those emblems. Their use is restricted by the Geneva Conventions (in particular Geneva Convention I, Articles 38, 44 and 53) and by implementing statutes such as 18 U.S.C. §§ 706 and 706a. They are not to be added to this library.
- The Olympic flag and the Olympic rings, which are protected as IOC trademarks. They are not to be added to this library.

The Swiss national flag (kind 0, `CH`) is a different design (a white cross on red) and remains an ordinary national flag. Map waypoint 529 (`red_cross`) is a first-aid map mark already issued in library 10; this ADR does not add, rename or remove it.

### 3.7 Kind 6 — Maritime signal flags (International Code of Signals)

| Field | Value |
|---|---|
| Code | `0–25` letters A–Z, `26–35` numerals 0–9, `36–38` first, second and third substitutes, `39` answering pennant |
| Count | **40** |
| Source | IMO International Code of Signals (ICS) |
| Fallback text | `ICS A`, `ICS 0`, `ICS 1ST`, `ICS ANS` |

This is the maritime ICS alphabet, not the Incident Command System. The letter, numeral, substitute and answering set is included in full, as a closed set, in v1. Individual ICS meanings (A = diver down, Q = quarantine, and so on) are not encoded separately; the flag is the letter. Kind 7 and kind 9 may also depict a widely recognized status that happens to look like an ICS flag; those are different (kind, code) rows with their own fallback text.

### 3.8 Kind 7 — Racing and status flags

| Code | Flag | Fallback text |
|---:|---|---|
| 1 | Checkered | `CHK` |
| 2 | Green | `GRN` |
| 3 | Yellow | `YEL` |
| 4 | Red | `RED` |
| 5 | White | `WHT` |
| 6 | Black | `BLK` |
| 7 | Blue | `BLU` |
| 8 | Orange | `ORG` |

Count in v1: **8**. These are generic racing and event-status flags, not national art, and not the NWS storm set. A thin contrasting outline is part of the frozen design for the white flag so it remains visible on light paper. Fallback uses a three-letter tag rather than a colour name alone, so a monochrome receiver still has distinct text.

### 3.9 Kind 8 — Weather and storm warning flags (NWS / U.S. Coast Guard)

| Code | Flag | Fallback text |
|---:|---|---|
| 1 | Small craft advisory (one red pennant) | `SCA` |
| 2 | Gale warning (two red pennants) | `GALE` |
| 3 | Storm warning (square red flag with a black square) | `STORM` |
| 4 | Hurricane warning (two storm flags) | `HURR` |

Count in v1: **4**. Source: the U.S. National Weather Service and U.S. Coast Guard coastal warning display, as published for small-craft, gale, storm and hurricane warnings. Aspect ratios follow those references (pennants are longer than they are high). Night-signal lights are out of scope.

### 3.10 Kind 9 — Common symbolic flags

| Code | Flag | Fallback text |
|---:|---|---|
| 1 | White flag (truce / surrender) | `WHITE` |
| 2 | Jolly Roger (skull and crossbones) | `ROGER` |
| 3 | Quarantine (plain yellow) | `QNT` |
| 4 | Distress (orange field with a black square) | `DSTR` |

Count in v1: **4**. The white flag in this kind is the truce flag; kind 7 code 5 is the racing white flag. They may share geometry. The quarantine flag here is the plain yellow field historically used as a quarantine signal; ICS letter Q is kind 6 code 16 and remains the letter flag. The distress flag is the widely used orange flag with a black square, not an organization emblem.

No other symbolic flags are assigned in v1. Kinds 10–127 remain a blank reserve for later namespaces; they are not a list of planned designs.

---

## 4. How the receiver draws the flag

Library **13**, `flags` v1, is a receiver-side table. Each row is `(kind, code, revision)` → a name, an aspect ratio, a short fallback string, a source citation, a licence line, and a compact list of fill and stroke ops on a unit hoist. Designs are simplified for a 13–26 px hoist: stripes, cantons and simple charges, not seals, coats of arms or official emblems that are too fine or legally restricted. The United States flag, for example, may use a solid blue canton rather than fifty individually placed stars at legend size.

The library is hashed like the others (first 4 bytes of SHA-256 over the canonical bytes). It is **not** in libset 1. A sender that must pin a table includes `REQLIB` for library 13 and that version's hash. A receiver with a mismatch draws with the local table if the (kind, code, revision) exists, and otherwise uses the text fallback, plus the usual library-mismatch notice. It never rejects.

**When a country's flag changes.** V1 is forever, so issued artwork cannot be silently replaced.

1. The design bound to `(kind, code, revision 1)` is immutable. Later library versions may only **append** rows.
2. A new official design for the same ISO code is added as revision 2 of that kind and code. New cards that want the new flag send the optional `revision` byte. Old cards omit it, default to revision 1, and keep the original drawing on every receiver.
3. A receiver that knows `FLAG` but not that revision draws the **text fallback**, not the old flag. Showing the old design would misidentify the new flag. Authors who want a visual stand-in can also place a kind-0 revision-1 flag themselves.
4. ISO code `US` in revision 1 therefore always means the simplified United States flag frozen with v1 of the library, even if a later United States flag is adopted.

The same rule applies to a state flag, an organization flag, or any other row.

---

## 5. Fallback

A `FLAG`-aware receiver draws the text fallback, in the current font and `TCOLOR`, centred in a rectangle of the requested hoist and the table aspect (or 3:2 if the aspect is unknown), with a hairline stroke in the current stroke colour, when any of these is true:

- the kind is unknown
- the code is unknown in that kind
- the revision is unknown
- library 13 is not installed

The fallback string is defined per kind in §3 (ISO letters, `US-CT`, `DXCC 291`, `ICS A`, and the short tags above). The op never fails the card.

A receiver that does **not** implement `FLAG` at all skips the `XOP` by length and draws nothing at that point. That is the same class of behaviour as skipping any other unknown extension, and it is weaker than an unknown `USE` id, which already draws a placeholder box because the decoder knows `USE`. The default encoder does not set capability bit 2^22, so there is no notice unless the sender opts in with `doc.advisory_caps`. An editor may optionally also emit a `TEXT` of the fallback string for old receivers; that is off by default to save airtime (see §9).

---

## 6. Byte costs

Measured as a lone `XOP` in an otherwise empty drawing, with `P` at the origin or at modest coordinates, `size` 16, and no revision byte. `P` at (0, 0) is two 1-byte zigzag zeros. `size` 16 is one byte. `kind` is one byte and `code` is two bytes. The payload is therefore 6 bytes and the wrapper is 3 bytes (`0x0E`, `uleb(71)`, `uleb(6)`).

| Case | Bytes | Hex (payload after `0E 47 06`) |
|---|---:|---|
| Kind 0, `US`, at (0, 0), size 16 | **9** | `00 00 10 00 55 53` |
| Kind 0, `US`, at (20, 30), size 16 | **9** | `28 3C 10 00 55 53` |
| Kind 2, Connecticut `CT`, at (0, 0), size 16 | **9** | `00 00 10 02 43 54` |
| Kind 1, DXCC 291, at (0, 0), size 16 | **9** | `00 00 10 01 01 23` |
| Kind 6, ICS letter A, code 0 | **9** | `00 00 10 06 00 00` |
| Kind 7, checkered, code 1 | **9** | `00 00 10 07 00 01` |
| Kind 8, gale warning, code 2 | **9** | `00 00 10 08 00 02` |
| Kind 9, white flag, code 1 | **9** | `00 00 10 09 00 01` |
| Same as the first row, with revision 1 sent explicitly | **10** | payload length 7, trailing `01` |
| `USE` of a library 2 symbol at (0, 0), scale 16, for comparison | 6 | already on the wire |
| `TEXT` of the two letters `US` at the origin, for comparison | 7–8 | already on the wire |

A typical QSL that places a United States flag and a Connecticut flag (W1AW, Newington CT, FN31pr) spends 18 bytes on the two `FLAG`s. The same two flags as frozen `USE` symbols would have been 12 bytes, but only after spending two permanent ids, and that approach does not scale to 249 national flags plus 57 state flags.

Setting capability bit 2^22 grows the stream `caps` varint, as every advisory bit at or above 16,384 does. The default encoder leaves the bit unset.

---

## 7. Capability bit

Decided bit **2^22** (4,194,304), name `flags`, class **ignorable, advisory**, **unset by default**, the same pattern as bits 8,192–524,288 and the provisional LBOX (2^20) and outline-font (2^21) bits. A pre-§3.1.1 decoder treats an unknown set bit as must-understand, so the default encoder must not set it. A sender may set it when they want upgraded receivers to mention that flag content was present.

---

## 8. Test vectors

These are worked encodings for the proposal, not official `spec/vectors` entries. Official vectors are added only if this ADR is accepted. The stations named are W1AW and K2XYZ, both at Newington CT, grid FN31pr.

| Name | What it proves | Bytes |
|---|---|---|
| `flag_us_origin` | Kind 0, `US`, (0, 0), size 16 | `0E 47 06 00 00 10 00 55 53` |
| `flag_us_offset` | Kind 0, `US`, (20, 30), size 16 | `0E 47 06 28 3C 10 00 55 53` |
| `flag_us_ct` | Kind 2, Connecticut, for a Newington CT QSL | `0E 47 06 00 00 10 02 43 54` |
| `flag_dxcc_291` | Kind 1, DXCC 291, same design as `US` | `0E 47 06 00 00 10 01 01 23` |
| `flag_ics_a` | Kind 6, letter A | `0E 47 06 00 00 10 06 00 00` |
| `flag_checkered` | Kind 7, checkered | `0E 47 06 00 00 10 07 00 01` |
| `flag_gale` | Kind 8, gale warning | `0E 47 06 00 00 10 08 00 02` |
| `flag_white` | Kind 9, white flag | `0E 47 06 00 00 10 09 00 01` |
| `flag_unknown_code` | Kind 0, `ZZ` (not an assigned ISO code): `FLAG`-aware receiver draws the box `ZZ`; card is not rejected | `0E 47 06 00 00 10 00 5A 5A` |
| `flag_unknown_kind` | Kind 250, code 1: text fallback, card is not rejected | `0E 47 06 00 00 10 FA 00 01` |
| `flag_skip` | A decoder that does not implement extension 71 skips the 9-byte `XOP` and leaves the rest of the drawing unchanged | same as `flag_us_origin` in a short card that also draws a `RECT` |

Worked notes for the skip test: a card whose drawing is `FLAG US` at the origin plus a 10 by 10 `RECT` at (20, 30) must, when extension 71 is unknown, decode as only that `RECT`. The two paths (a stream with the `XOP` stripped, and a decoder that skips unknown `XOP`s) compare equal.

A companion JSON file, [`flag-command-vectors.json`](flag-command-vectors.json), repeats these encodings for later fixture work. It is not a `spec/vectors` input and does not affect budgets.

When implementation is approved, the conformance set should also cover: lowercase `us` folded to `US`; a missing library 13; a `REQLIB` hash mismatch; an explicit revision 1 identical to an omitted revision; an unknown revision 2 drawn as text; `ROTATE` 90 degrees with the hoist still the size axis; and a size of 0 treated as a no-draw, not a reject.

---

## 9. Why flags are the revisioned exception

Matthew's library rule is: *the library should contain symbols that are nearly universal or don't really change; that makes it ok to be permanent.* Standard schematic symbols, weather and astronomy signs, map conventions and basic pictograms belong in the permanent `USE` tables under that rule. National and state flags do not: official designs change, and there are hundreds of them.

Flags are therefore **not** issued as permanent `USE` ids. They live in this command's versioned flag table instead. That table is the exception that makes a changeable design safe in V1: each issued `(kind, code, revision)` is immutable, a new official design is a new revision, and an old card keeps the old drawing. A receiver that does not know a revision draws the text fallback, never a silently updated flag. Organization flags that are allowed in kind 5 follow the same rule; emblems that cannot legally be drawn are excluded rather than revised.

---

## 10. Alternatives considered

1. **One frozen `USE` id per flag, in library 2 or a new library.** Rejected for national and state flags. Library 2 has 112 free ids; 249 ISO codes plus 57 U.S. subdivisions already overflow it, and the table would still grow. Each id is permanent in V1. Matthew rejected this direction and approved a parametric command.
2. **ISO only, no DXCC kind.** Workable for current countries, but a poor fit for deleted DXCC entities and for senders who already have a DXCC number from a log. A side mapping plus kind 1 costs nothing when unused.
3. **DXCC only.** Poor fit for state flags, organization flags, maritime letters and status flags, and it would force every national flag through a ham-specific numbering.
4. **A `FLAG` core opcode at `0x7B` with a `!` body, next to `USE`.** Two bytes cheaper than `XOP` on every flag (8 B instead of 9 B at the origin). Matthew rejected this for v1 and chose the add-on slot, because an old decoder cannot skip an opcode it has never seen. A core-version-2 length-prefixed range could still carry this same payload later.
5. **Sending the flag as an inline drawing, or as a `SYMDEF` in the card.** Works today, and costs far more than 9 B, with no shared design across receivers.
6. **Allowing a later library version to replace the artwork for `(kind, code)` in place.** Rejected: two receivers with v1 and v2 would then draw different flags for the same old card.

---

## 11. Editor

A Flag tool sits with the other placement tools, not inside the stroke panel and not as a `USE` library page. The author picks a namespace (the kinds in §3), then a flag, by name or code, with search (for example `US`, `United States`, `CT`, `Connecticut`, `checkered`). Placement is one-shot, like other symbols. The options bar shows the kind, the code, and the current size. Escape returns to Select.

---

## 12. Release-notes line

Proposed for `RELEASE_NOTES_DRAFT.md`, under "Proposed for review", and not to be read as a shipped feature until this ADR is accepted and implemented:

> A parametric `FLAG` command (`XOP` extension 71) places a national, state, maritime, status, weather or symbolic flag by namespace and code in 9 bytes, with a text-in-a-box fallback when the receiver does not know the code. Artwork is frozen per (kind, code, revision) so a later change of a country's flag does not rewrite old cards.

---

## 13. Decisions recorded

Recorded on 7 Dec 2026 (America/New_York). These choices are decided. They still do not allocate official `spec/vectors` or start an implementation until this ADR is accepted as a whole.

1. **Encoding is the add-on slot: `XOP` extension 71.** A core opcode such as `0x7B` would desynchronize today's receivers. Reconsider a core opcode only if a later core-version-2 skip rule exists.
2. **Library id 13**, `flags` v1, not in libset 1. If the sticker or outline-font drafts land on 13 first, revise this ADR before merge.
3. **`size` is the hoist.** Width follows the table aspect.
4. **The anchor is the geometric centre**, to match `USE`.
5. **Kind 4 is held** for other countries' ISO 3166-2 subdivisions and is not assigned in v1.
6. **A companion `TEXT` stand-in for old receivers is optional and off by default.** Authors who want letters on a decoder that skips the `XOP` can turn it on in the editor.
7. **Red Cross, Red Crescent and Red Crystal emblems, and the Olympic flag and rings, are excluded** and are not reserved for later inclusion.

8. **Advisory capability bit 2^22** (4,194,304), `flags`, ignorable, advisory, unset by default, following the same pattern as LBOX (2^20) and outline fonts (2^21). Decided by Matthew, 7 Dec 2026.

---

## History

- 2026-12-07 — Drafted for review after Matthew approved a parametric `FLAG` command with a text fallback, then asked that state flags and other commonly recognized flags share the same kind-and-code form.
- 2026-12-07 — Matthew chose the add-on slot (`XOP` 71) and confirmed library 13, hoist size, centre anchor, kind 4 held, optional `TEXT` stand-in off by default, and the Red Cross and Olympic exclusions. Recorded why flags are the revisioned exception to the permanent-library rule.
- 2026-12-07 — Matthew decided yes on the advisory capability bit 2^22. `XOP` 71, library 13 and bit 2^22 are recorded as decided in the ADR, the spec registries and the reference code. The encoder and decoder are not implemented yet.
