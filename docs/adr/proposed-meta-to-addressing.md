# Proposed ADR 0054. Message header: standard field roles and the To addressee list

**Status:** proposed. Docs only. Nothing is allocated or implemented until Matthew accepts this ADR. Official `spec/vectors` rows follow acceptance.

**Origin.** Matthew, December 12, 2026: directing traffic should be part of the protocol itself, as in JS8. A card can be addressed to a callsign, a group of callsigns, or a named group such as `@Everyone` or `@ScribeNet`, and each station chooses the groups it belongs to. He added that a CQ can be directed to zones, grids or just DX, and agreed that all traffic stays visible: the address only drives the "To you" mark, sorting, the "To me" filter and alerts. Later the same day he approved widening this to a **message header** with standard field roles, stored once per card, asked for packed rather than one-byte-per-character header fields, and required that every header entry be skippable by receivers that do not know it.

---

## 1. Summary

- Every card can carry one **message header**: a packed list of standard roles, stored once.
- Roles: **To, From, Date/time, Subject, Message, Location, Callsign, Priority, Reply-to**.
- **To** is a list of addressees: a callsign, an `@group`, or `CQ` with an optional target (DX, grid prefix, CQ zone, continent or US state). No To means general traffic, the same as `CQ`; `@Everyone` says general traffic outright.
- Callsigns and group names are packed in base 40, grids numerically, CQ targets and priority as enums, time as Unix minutes. Subject and Message stay `str`.
- Every entry starts with a varint tag. Tag ranges say how to skip an unknown entry, so the header can grow without breaking receivers.
- The header rides in a skippable `XOP`, so receivers built before this ADR skip the whole header and show the card as today.
- Templates and forms place text boxes bound to a role. The template editor gets a **Standard fields** palette. Custom fields stay free-form labelled data.
- Built-in forms (`spec/forms/forms-v1.json`) get their fields tagged with roles.
- The header is ordinary card content, so `SIG`, `HASH` and the message ID (§28.2) cover it.
- Receivers always show all traffic. To decides which cards are marked "To you".

## 2. Carriage

`META` `kv` values can only be a `str` or an `s` integer (§2), so packed binary does not fit in a `META` key. A new record opcode would stop an old v1 reader's parse of that `r` chunk (§19 step 10). The skippable `XOP` (`0x0E`, `u ext`, `bytes`; §19 step 13) avoids both.

**Proposed: `XOP` extension 72, `HDR`.** Extension ids 64–71 are assigned in `spec/registry.md`; 73 and 74 are candidates in draft ADRs 0027 and 0022. The body is a sequence of entries to its end. No capability bit is needed, because an unknown `XOP` is skipped by length. A card carries at most one `HDR`.

## 3. Entry framing and tag ranges

Each entry is `u tag`, then its body. The tag range decides the body:

| Tags | Range | Body |
|---:|---|---|
| 0–7 | core fixed-size, 0-byte body | none |
| 8–15 | core fixed-size, 1-byte body | 1 byte |
| 16–23 | core fixed-size, 2-byte body | 2 bytes |
| 24–31 | core fixed-size, 4-byte body | 4 bytes |
| 32–63 | core length-prefixed | `u len`, `len` bytes |
| 64–127 | registry extensions | `u len`, `len` bytes |
| 128 and up | private/experimental | `u len`, `len` bytes |

A reader that does not know a tag skips the body as the range says, keeps the raw entry, and may show it as raw data. It never rejects the card. Later assignments in a fixed-size range must keep that range's body size.

### Proposed core tags

| Tag | Entry | Body |
|---:|---|---|
| 0 | CQ, no target (To list) | none |
| 8 | Priority | 1-byte enum |
| 9 | CQ target enum (To list): DX, zone, continent, state | 1 byte |
| 16 | CQ grid, 2 or 4 characters (To list) | 2 bytes |
| 17 | Location grid, 4 characters | 2 bytes |
| 24 | CQ grid, 6 characters (To list) | 4 bytes |
| 25 | Location grid, 6 characters | 4 bytes |
| 32 | To list | `u count`, then `count` To entries |
| 33 | From (sending station callsign) | `u nchars`, base-40 |
| 34 | Callsign, when different from From | `u nchars`, base-40 |
| 35 | Date/time | `s`, Unix minutes, UTC (as `META CREATED`) |
| 36 | Subject | `str` |
| 37 | Message | `str`; written only when the text is not already carried by the drawing, a template field or a form field |
| 38 | Location lat/lon | `s lat·1e5`, `s lon·1e5` (as `GEO`) |
| 39 | To callsign (To list) | `u nchars`, base-40 |
| 40 | To group (To list) | `u nchars`, base-40 |
| 41 | To group, UTF-8 fallback (To list) | UTF-8 bytes |

Reply-to is not stored in the header: it is the existing `REF` entry with relation 0 (reply), §28.3–§28.4.

A card has at most one entry per role. If a reader finds a role more than once, it uses the first.

**Old cards.** `META AUTHOR`, `META CREATED`, `META TITLE`, `GRID` and `GEO` keep their meaning. When a card has no `HDR` entry for From, Date/time, Subject or Location, readers take it from those records. New writers put these roles in `HDR`; whether they also repeat From in `META AUTHOR`, which §28.2 uses as the originator, is open question 3.

## 4. Packing

**Base 40.** The alphabet is `A–Z` (0–25), `0–9` (26–35), space (36), `/` (37), `-` (38), and one spare symbol (39), kept for later use. Three characters make one 16-bit big-endian number, `c0·1600 + c1·40 + c2` (40³ = 64,000 < 65,536). The last group is padded with spaces. The `u nchars` before the packed groups gives the length. The §33 FM preamble uses Rattlegram base 37 (`A–Z`, `0–9`, space; at most 9 characters, no suffix). It has no `/` or `-`, so it cannot carry `W1AW/P`, `VE3/K2XYZ` or hyphenated group names. Base 40 is used instead.

**Grids** use the `GRID` record's mixed-radix packing (§12, `A2`). A 2- or 4-character grid fits in 2 bytes (32,400 values); a 6-character grid needs 25 bits (18,662,400 values), so 4 bytes. "3 bytes plus a flag" cannot hold 25 bits.

**CQ target enum (1 byte):** 0 DX; 1–40 CQ zones 1–40; 41–47 continents NA, SA, EU, AF, AS, OC, AN; 48–98 US states and DC in USPS alphabetical order; 99–255 reserved.

**Priority enum (1 byte):** 0 routine, 1 welfare, 2 priority, 3 emergency; 4–255 reserved. Readers treat a reserved value as "no priority" and keep it.

## 5. To entries

| Entry | Form | Matches "To you" when |
|---|---|---|
| Callsign | e.g. `K2XYZ`, `W1AW/4`, `VE3/K2XYZ` | equals my callsign (portable prefixes and suffixes ignored on both sides) |
| Group | 1–12 of `A–Z`, `0–9`, `-`, stored without `@`, e.g. `EVERYONE`, `SCRIBENET`, `ARES-TN` (shown as `@EVERYONE`, `@SCRIBENET`, `@ARES-TN`) | I joined that group (`EVERYONE` is general traffic, never a match) |
| CQ | `CQ` | no: general traffic |
| CQ DX | `CQ DX` | my country differs from the sender's country |
| CQ grid | `CQ` + 2, 4 or 6 Maidenhead characters, e.g. `CQ FM`, `CQ FM18`, `CQ FM18ab` | my grid starts with it |
| CQ zone | `CQ Z1` … `CQ Z40` | equals my CQ zone |
| CQ continent | `CQ` + `NA SA EU AF AS OC AN` | equals my continent |
| CQ state | `CQ` + USPS two-letter state or DC code, e.g. `CQ TN` | equals my state |

The `@` is display-only: encoders strip it on entry and receivers show it in front of a group name. Because each To entry has its own tag, a group and a callsign can never be confused. A group name longer than 12 characters, or with characters outside the base-40 alphabet, is sent as the UTF-8 fallback entry (tag 41). An empty To list counts as absent.

### Example bytes

To = `K2XYZ @SCRIBENET CQ DX`:

```
20  13  03  27 05 05 42 f7 9a 0c  28 07 09 70 e1 32 2c 51 f3  09 00
^   ^   ^   ^                    ^                          ^
|   |   |   To callsign K2XYZ    To group SCRIBENET         CQ target DX
|   |   count 3
|   length 18
To list (tag 32)
```

The whole `XOP` is `0e 48 15` (opcode, extension 72, length 21) followed by these 21 bytes: 24 bytes. A 6-character callsign takes 4 packed bytes, as expected; with tag, length and character count the entry is 7 bytes, still close to the 7 bytes the text form cost.

## 6. Canonical formats

Encoders normalize on entry. Receivers compare case-insensitively and never reject a card for a non-canonical value.

| Value | Canonical form |
|---|---|
| Callsign | Upper case; slashes kept, so prefixes and suffixes stay: `W1AW/P`, `VE3/K2XYZ` |
| Maidenhead grid | `AA00aa00`: field letters upper case, subsquare letters lower case, e.g. `FM18ab` (display only; stored packed) |
| Group | Upper case `A–Z`, `0–9` and `-`, at most 12 characters, stored without the `@`, e.g. `SCRIBENET` |
| CQ and CQ targets | Upper case (display only; stored as enums or packed grids) |
| Date/time | UTC. Unix minutes, which is UTC by definition. Header displays add `Z` |
| Lat/lon | Decimal degrees, 5 decimal places (about 1.1 m), stored in 1e-5 degrees |
| Priority | One of routine, welfare, priority, emergency (the ARRL radiogram precedence levels without the TEST variants) |

## 7. Integrity

`SIG` signs every stream byte before the `r` chunk that holds it, and `HASH` (scope 0) covers the same prefix (§12, §21). The message ID (§28.2) hashes every chunk. A writer that signs a card MUST place the `HDR` and the `REF` chunk before the `SIG` record. Changing any header value after signing breaks the signature, and changing it at all changes the message ID.

## 8. Templates, forms and custom fields

1. A template or custom form can bind a text box to a role. The bound box shows the header value; the value is not stored again in the box. How a binding is written inside a template definition is settled with the template work and adds no bytes to cards.
2. The template editor gets a **Standard fields** palette listing the nine roles.
3. Custom fields stay free-form labelled data, unchanged.
4. Built-in forms get a `role` tag on matching fields in `forms-v1.json`. This is dictionary metadata read by the apps; form records on the air keep their bytes. Proposed tags:

| Form | Field | Role |
|---|---|---|
| ICS 213 | `to` | To |
| ICS 213 | `from` | From |
| ICS 213 | `subject` | Subject |
| ICS 213 | `date`, `time` | Date/time |
| ICS 213 | `message` | Message |
| ARRL Radiogram | `sent_to` | To |
| ARRL Radiogram | `station` (station of origin) | From |
| ARRL Radiogram | `precedence` | Priority |
| ARRL Radiogram | `text` | Message |
| SKYWARN | `call` | Callsign |
| SKYWARN | `latlon` | Location |
| SKYWARN | `date`, `time` | Date/time |
| ICS 309 | `operator_call` | Callsign |

**Conflict found:** `op_to` is not an addressee. In `forms-v1.json` it is "Operational Period: To", type `datetime`, on ICS 214, 205, 205A, 206 and 309, so it gets no role. The radiogram `to` field is the addressee's name, not a station, so it gets no role either. The ICS 309 `to_call` column is per log row, not per card.

## 9. Send and Reply

- **Send** writes the header from the card's role-bound boxes and tagged form fields, normalized as in §6. If no To is given, no To list is written and the card is general traffic.
- **Reply** makes a new card with a REF reply entry (§28.4) pointing at the original. It sets To to the original's From, From to my station, puts `Re: ` in front of the Subject unless it already starts with `Re:`, and copies Location. Reply-to is the REF entry itself.

## 10. Receiver behaviour

1. Receive shows every card it hears. The header never hides a card.
2. A card is marked **To you** if its To lists my callsign, a group I joined, or a CQ whose target matches me. General traffic (no To, plain `CQ`, or only `EVERYONE`, shown `@EVERYONE`) is not marked.
3. "To you" drives sorting (marked cards first), the one-tap "To me" filter, and alerts.
4. **DX** compares countries by callsign prefix. The sender's country comes from the header From, then `META AUTHOR`, otherwise from the callsign the transport reports. If either country is unknown, `CQ DX` does not match. The prefix table ships with every receiver.
5. My callsign, grid, CQ zone, continent, state and joined groups are set under My station. Zone, continent and state can be filled in from the grid and edited.
6. A receiver built before this ADR skips `XOP` 72 by length and shows the card as it shows any card today.
7. The header also lets a receiver list, sort and search cards by From, Subject, Date/time or Priority without reading the drawing.

## 11. Byte cost and budgets

Per entry, including tag:

| Entry | Bytes |
|---|---:|
| To callsign `K2XYZ` | 7 |
| To callsign `W1AW/P` | 7 |
| To callsign `VE3/K2XYZ` | 9 |
| To group `SCRIBENET` | 9 |
| To group `ARES-TN` | 9 |
| CQ, no target | 1 |
| CQ DX, CQ zone, CQ continent, CQ state | 2 |
| CQ grid, 2 or 4 characters | 3 |
| CQ grid, 6 characters | 5 |
| To list wrapper (`K2XYZ SCRIBENET CQ DX`) | 3 + entries = 21 |
| From `K2XYZ` | 7 |
| Date/time | 5 |
| Subject `Net check-in` | 11 |
| Location grid, 4 / 6 characters | 3 / 5 |
| Location lat/lon (typical) | 9 |
| Priority | 2 |

Plus 3 bytes for the `XOP` opcode, extension id and length. For comparison, the earlier text form cost 7 bytes for `TO` = `K2XYZ` inside `META`, so packing mainly saves on lists and on grids and targets.

When no header is written, no byte changes, so every existing card keeps its exact bytes and the 1,281 slot budgets are unaffected.

## 12. Test-vector plan (vectors written after acceptance)

1. To = `K2XYZ`: exact `XOP` 72 bytes.
2. To = `K2XYZ SCRIBENET CQ DX CQ FM18`: several entries of each kind.
3. To = `EVERYONE`, and Priority = 3.
4. Full header: every core tag, plus a REF reply entry, signed; one changed header byte fails verification.
5. Unknown tags in each range (fixed-size, core length-prefixed, registry, private): skipped, kept as raw, later entries read.
6. Group fallback: 13-character or non-ASCII group name as tag 41.
7. Card with no header: bytes identical to today's card.
8. Old-reader check: `XOP` 72 skipped, card renders as before.
9. Normalization: `w1aw/p` → `W1AW/P`, `ve3/k2xyz` → `VE3/K2XYZ`, `@scribenet` → `SCRIBENET`, `cq dx` → `CQ DX`; reserved enum values.
10. Matching table: callsign with suffix, joined and unjoined group, mixed-case group, `CQ`, `CQ DX` same and different country, unknown country, grid prefixes of 2, 4 and 6, `CQ Z4`, `CQ EU`, `CQ TN`.
11. Send from ICS 213 and radiogram tagged fields; ICS 214 `op_to` ignored. Reply swaps To/From, adds `Re: ` once, keeps Location.

## 13. Draft release-notes line

> Proposed: cards can carry a packed message header (`XOP` 72) with standard roles (To, From, Date/time, Subject, Message, Location, Callsign, Priority, Reply-to), stored once and shown by template boxes bound to a role. To lists callsigns, @groups or CQ targets (DX, grid, zone, continent, state). Receivers still show all traffic and mark matching cards "To you" for sorting, the "To me" filter and alerts. Older receivers skip the header. [ADR 0054 draft]

## 14. Deferred to the next version

- Carrying To in the QUILL frame header so a station can tell a card is not for it before it finishes decoding. Recorded in `docs/roadmap/NEXT-VERSION-CHECKPOINT.md`.

## 15. Open questions

1. `CQ AS` can mean Asia or American Samoa. Proposal: `AS` always means Asia, and American Samoa is written `CQ US-AS`. OK?
2. For DX, should the country table be a pinned copy of a public prefix list (such as the AD1C `cty.dat` data), and which version?
3. Should a new card also write From into `META AUTHOR`, so old receivers and the §28.2 originator still see it, at about 7 extra bytes? Proposal: yes, keep writing `META AUTHOR`.
