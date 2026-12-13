# Proposed ADR 0054. Message header: standard field roles and the TO addressee list

**Status:** proposed. Docs only. Nothing is allocated or implemented until Matthew accepts this ADR. Official `spec/vectors` rows follow acceptance.

**Origin.** Matthew, December 12, 2026: directing traffic should be part of the protocol itself, as in JS8. A card can be addressed to a callsign, a group of callsigns, or a named group such as `@Everyone` or `@ScribeNet`, and each station chooses the groups it belongs to. He added that a CQ can be directed to zones, grids or just DX, and agreed that all traffic stays visible: the address only drives the "To you" mark, sorting, the "To me" filter and alerts. Later the same day he approved widening this to a **message header**: the To list plus standard field roles, stored once per card.

---

## 1. Summary

- Every card can carry one **message header**: a small set of standard roles, stored once in the card's records.
- Roles: **To, From, Date/time, Subject, Message, Location, Callsign, Priority, Reply-to**.
- **To** is a list of addressees: a callsign, an `@group`, or `CQ` with an optional target (DX, grid prefix, CQ zone, continent or US state). No To means general traffic, the same as `CQ`; `@Everyone` says general traffic outright.
- Templates and forms place text boxes bound to a role. The template editor gets a **Standard fields** palette. Custom fields stay free-form labelled data.
- Built-in forms (`spec/forms/forms-v1.json`) get their fields tagged with roles.
- The header is ordinary card content, so `SIG`, `HASH` and the message ID (§28.2) cover it.
- Receivers always show all traffic. To decides which cards are marked "To you".
- Receivers built before this ADR skip unknown `META` keys (§2 `kv`), so existing cards and readers are unaffected.

## 2. Where the header lives

The header reuses existing records wherever a role already has a home, and adds `META` keys only where none exists. `META` (record `A0`, §12) `kv` keys are `(index << 1) | is_string`; indexes 0–9 are `TITLE` … `KEYWORDS` (keys 1, 3, 4, 7, 9, 11, 13, 14, 17, 19).

| Role | Stored in | Encoding |
|---|---|---|
| To | `META` **TO**, new index 10, string: key 21 = `0x15` | one `str`, entries separated by single spaces |
| From | `META AUTHOR` (existing, key 3) | `str`, the sending station |
| Date/time | `META CREATED` (existing, key 4) | `i`, Unix minutes, UTC |
| Subject | `META TITLE` (existing, key 1) | `str` |
| Message | `META` **MESSAGE**, new index 11, string: key 23 = `0x17` | `str`; written only when the message text is not already carried by the drawing, a template field or a form field |
| Location | `GRID` record (`A2`) or `GEO` record (`A1`) | existing: packed Maidenhead, or lat/lon in 1e-5 degrees |
| Callsign | `META AUTHOR`, the same value as From | `str` |
| Priority | `META` **PRIORITY**, new index 12, integer: key 24 = `0x18` | `s`: 0 routine, 1 welfare, 2 priority, 3 emergency |
| Reply-to | `REF` entry with relation 0 (reply), §28.3–§28.4 | existing |

No opcode, chunk, capability bit or library is added. A card has at most one value per role. If a reader finds a role more than once, it uses the first in stream order.

From and Callsign share `META AUTHOR`: the author is the station that sent the card, which is also the originator used by §28.2. A person's name in a form's From field stays in the form.

### TO bytes

Example, `TO` = `K2XYZ SCRIBENET CQ DX` (shown as `K2XYZ @SCRIBENET CQ DX`), as the reference encoder writes it (it picks the shorter of raw UTF-8 and STX1):

```
15  23  4c 8c 7b 72 d1 69 26 2f 32 85 5d d7 f5 c2 57 8c f0
^   ^
key tstr header (17 << 1 | 1 = STX1 coded, 17 bytes; raw would be 22)
```

Added to an existing `META` record this costs 19 bytes. In a card with no `META` record, a new `META` holding only `TO` adds the `A0` opcode, the kv count and the pair: 21 bytes in the `r` chunk, plus 4 bytes if a new `r` chunk is needed.

## 3. TO entry grammar

Tokens are split on spaces. A `CQ` token takes the next token as its target only if that token is a valid target.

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

A 2-character grid prefix uses field letters A–R only, which separates it from `DX` and from most state codes. Several targets are several entries (`CQ DX CQ EU`).

**Groups and the `@`.** The `@` is display-only: encoders strip it on entry and receivers show it in front of a group name. A stored token is read as a group when it has no `/`, is not `CQ`, and either contains `-` or contains no digit; otherwise it is a callsign. So `SCRIBENET` and `ARES-TN` are groups and `K2XYZ` is a callsign. A group name that has a digit and no hyphen (such as `NET1`) would read as a callsign, so a group name that contains a digit must also contain a hyphen. An empty `TO` counts as absent. An entry a reader cannot parse is kept and shown as written, never matches, and is not an error.

## 4. Canonical formats

Encoders normalize on entry. Receivers compare case-insensitively and never reject a card for a non-canonical value.

| Value | Canonical form |
|---|---|
| Callsign | Upper case; slashes kept, so prefixes and suffixes stay: `W1AW/P`, `VE3/K2XYZ` |
| Maidenhead grid | `AA00aa00`: field letters upper case, subsquare letters lower case, e.g. `FM18ab`. A `GRID` record stores the packed value, so this governs text forms: CQ grid targets and text fields |
| Group | Upper case `A–Z`, `0–9` and `-`, at most 12 characters, stored without the `@`, e.g. `SCRIBENET` |
| CQ and CQ targets | Upper case, except grid subsquare letters, which follow the grid rule |
| Date/time | UTC. `CREATED` is Unix minutes, which is UTC by definition. Header displays add `Z` |
| Lat/lon | Decimal degrees, 5 decimal places (about 1.1 m), matching `GEO` and form `latlon` (1e-5 degrees) |
| Priority | One of routine, welfare, priority, emergency (the ARRL radiogram precedence levels without the TEST variants) |

## 5. Integrity

`SIG` signs every stream byte before the `r` chunk that holds it, and `HASH` (scope 0) covers the same prefix (§12, §21). The message ID (§28.2) hashes every chunk. A writer that signs a card MUST place the header records (`META`, `GRID`, `GEO`) and the `REF` chunk before the `SIG` record. Changing any header value after signing breaks the signature, and changing it at all changes the message ID.

## 6. Templates, forms and custom fields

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

## 7. Send and Reply

- **Send** writes the header from the card's role-bound boxes and tagged form fields, normalized as in §4. If no To is given, no `TO` is written and the card is general traffic.
- **Reply** makes a new card with a REF reply entry (§28.4) pointing at the original. It sets To to the original's From, From to my station, puts `Re: ` in front of the Subject unless it already starts with `Re:`, and copies Location. Reply-to is the REF entry itself.

## 8. Receiver behaviour

1. Receive shows every card it hears. The header never hides a card.
2. A card is marked **To you** if its To lists my callsign, a group I joined, or a CQ whose target matches me. General traffic (no To, plain `CQ`, or only `EVERYONE`, shown `@EVERYONE`) is not marked.
3. "To you" drives sorting (marked cards first), the one-tap "To me" filter, and alerts.
4. **DX** compares countries by callsign prefix. The sender's country comes from `META AUTHOR`, otherwise from the callsign the transport reports. If either country is unknown, `CQ DX` does not match. The prefix table ships with every receiver.
5. My callsign, grid, CQ zone, continent, state and joined groups are set under My station. Zone, continent and state can be filled in from the grid and edited.
6. A receiver built before this ADR skips the new `META` keys by their type bit and shows the card as it shows any card today.
7. The header also lets a receiver list, sort and search cards by From, Subject, Date/time or Priority without reading the drawing.

## 9. Byte cost and budgets

Measured with the reference encoder (`scribe/format.py`), added to an existing `META` record. STX1 sometimes codes a list shorter than raw, so the cost depends on the exact text.

| Header value | Added bytes |
|---|---:|
| `TO` = `K2XYZ` | 7 |
| `TO` = `CQ DX` | 7 |
| `TO` = `SCRIBENET` (shown `@SCRIBENET`) | 8 |
| `TO` = `K2XYZ SCRIBENET` | 12 |
| `TO` = `K2XYZ SCRIBENET CQ DX CQ FM18` | 29 |
| `PRIORITY` (any level) | 2 |

From, Date/time, Subject, Location and Reply-to reuse records that cards already carry, so they add nothing when present. When no new header value is written, no byte changes, so every existing card keeps its exact bytes and the 1,281 slot budgets are unaffected.

## 10. Test-vector plan (vectors written after acceptance)

1. `TO` = `K2XYZ`: exact bytes, key `0x15`.
2. `TO` = `K2XYZ SCRIBENET CQ DX CQ FM18`: several entries of each kind.
3. `TO` = `EVERYONE`, and `PRIORITY` = 3: keys `0x15` and `0x18`.
4. Full header: AUTHOR, CREATED, TITLE, TO, MESSAGE, PRIORITY, GRID and a REF reply entry, signed; one changed header byte fails verification.
5. Card with no header additions: bytes identical to today's card.
6. Old-reader check: new keys skipped, card renders as before.
7. Normalization: `w1aw/p` → `W1AW/P`, `ve3/k2xyz` → `VE3/K2XYZ`, `fm18AB` → `FM18ab`, `@scribenet` → `SCRIBENET`, `cq dx` → `CQ DX`.
8. Matching table: callsign with suffix, joined and unjoined group, mixed-case group, `CQ`, `CQ DX` same and different country, unknown country, grid prefixes of 2, 4 and 6, `CQ Z4`, `CQ EU`, `CQ TN`, unparsable entry.
9. Duplicate role: first used.
10. Send from ICS 213 and radiogram tagged fields; ICS 214 `op_to` ignored. Reply swaps To/From, adds `Re: ` once, keeps Location.

## 11. Draft release-notes line

> Proposed: cards can carry a message header with standard roles (To, From, Date/time, Subject, Message, Location, Callsign, Priority, Reply-to), stored once and shown by template boxes bound to a role. To lists callsigns, @groups or CQ targets (DX, grid, zone, continent, state). Receivers still show all traffic and mark matching cards "To you" for sorting, the "To me" filter and alerts. Older receivers skip the new keys. [ADR 0054 draft]

## 12. Deferred to the next version

- Carrying To in the QUILL frame header so a station can tell a card is not for it before it finishes decoding. Recorded in `docs/roadmap/NEXT-VERSION-CHECKPOINT.md`.

## 13. Open questions

1. `CQ AS` can mean Asia or American Samoa. Proposal: `AS` always means Asia, and American Samoa is written `CQ US-AS`. OK?
2. For DX, should the country table be a pinned copy of a public prefix list (such as the AD1C `cty.dat` data), and which version?
3. The Message role: store it in `META MESSAGE` only when the text is not already in the card (proposed), or always copy it so the header is self-contained?
