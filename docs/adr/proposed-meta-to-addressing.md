# Proposed ADR 0054. META TO: addressing cards to callsigns, groups and CQ targets

**Status:** proposed. Docs only. Nothing is allocated or implemented until Matthew accepts this ADR. Official `spec/vectors` rows follow acceptance.

**Origin.** Matthew, December 12, 2026: directing traffic should be part of the protocol itself, as in JS8. A card can be addressed to a callsign, a group of callsigns, or a named group such as `@Everyone` or `@ScribeNet`, and each station chooses the groups it belongs to. He added that a CQ can be directed to zones, grids or just DX, and agreed that all traffic stays visible: the address only drives the "To you" mark, sorting, the "To me" filter and alerts.

---

## 1. Summary

- `META` (record `A0`, §12) gets one new optional string key, **`TO`**: a list of addressees.
- Each entry is a callsign, an `@group`, or `CQ` with an optional target (DX, grid prefix, CQ zone, continent or US state).
- No `TO` means general traffic, the same as `CQ`. `@Everyone` says general traffic outright.
- `TO` is ordinary card content, so it is covered by `SIG`, `HASH` and the message ID (§28.2) like every other byte.
- Receivers always show all traffic. `TO` decides which cards are marked "To you".
- Old receivers skip the unknown key (§2 `kv`), so existing cards and readers are unaffected.

## 2. Encoding

`kv` keys are `(index << 1) | is_string` (§12). `META` indexes 0–9 are `TITLE` … `KEYWORDS` (keys 1, 3, 4, 7, 9, 11, 13, 14, 17, 19). **`TO` takes the next core index, 10, as a string: key `(10 << 1) | 1` = 21 = `0x15`.** No opcode, chunk, capability bit or library is added.

The value is one `str` (tstr, §2) holding the entries separated by single spaces, in the order the author wrote them. Example, `TO` = `K2XYZ @ScribeNet CQ DX`, as the reference encoder writes it (it picks the shorter of raw UTF-8 and STX1):

```
15  29  4c 8c 7b 69 67 dc 07 3b fb cd 80 44 9b b0 07 7a f9 fe 95 7f
^   ^   K  2  X  Y  Z     @  S  c  r  i  b  e  N  e  t     C  Q     D  X
key tstr header (20 << 1 | 1 = STX1 coded, 20 bytes; raw would be 23)
```

Added to an existing `META` record this costs 22 bytes (1 key byte + 21). In a card with no `META` record, a new `META` holding only `TO` adds the `A0` opcode, the kv count and the pair: 1 + 1 + 22 = 24 bytes in the `r` chunk. If that also needs a new `r` chunk, add its type, length and CRC-16 (4 bytes).

Rules:

1. A card carries at most one `TO` key. If a reader finds more than one, in one `META` record or across several, it uses the first in stream order and ignores the rest.
2. An empty `TO` is treated as absent (general traffic).
3. Entries are compared case-insensitively. Callsigns are stored upper case. Group names keep the author's capitals for display.
4. An entry a reader cannot parse is kept and shown as written, and never matches "To you". It is not an error.

## 3. Entry grammar

Tokens are split on spaces. A `CQ` token takes the next token as its target only if that token is a valid target.

| Entry | Form | Matches when |
|---|---|---|
| Callsign | `[A-Z0-9/]`, e.g. `K2XYZ`, `W1AW/4` | equals my callsign (portable prefixes and suffixes ignored on both sides) |
| Group | `@` + 1–24 of letters, digits, `-`, `_`, e.g. `@Everyone`, `@ScribeNet`, `@ARES-TN` | I joined that group (`@Everyone` is general traffic, never a match) |
| CQ | `CQ` | always |
| CQ DX | `CQ DX` | my country differs from the sender's country |
| CQ grid | `CQ` + 2, 4 or 6 Maidenhead characters, e.g. `CQ FM`, `CQ FM18`, `CQ FM18ab` | my grid starts with it |
| CQ zone | `CQ Z1` … `CQ Z40` | equals my CQ zone |
| CQ continent | `CQ` + `NA SA EU AF AS OC AN` | equals my continent |
| CQ state | `CQ` + USPS two-letter state or DC code, e.g. `CQ TN` | equals my state |

A 2-character grid prefix uses field letters A–R only, which separates it from `DX` and from most state codes. A bare `CQ` takes no target; several targets are several entries (`CQ DX CQ EU`).

## 4. Integrity

`SIG` signs every stream byte before the `r` chunk that holds it, and `HASH` (scope 0) covers the same prefix (§12, §21). The message ID (§28.2) hashes every chunk. So:

- A writer that signs a card MUST place the `META` record holding `TO` before the `SIG` record. The same applies to `HASH`.
- Changing `TO` after signing breaks the signature, and changing it at all changes the message ID.

## 5. Receiver behaviour

1. Receive shows every card it hears. `TO` never hides a card.
2. A card is marked **To you** if its `TO` lists my callsign, a group I joined, or a CQ whose target matches me. A card with no `TO`, with plain `CQ`, or with only `@Everyone` is general traffic and is not marked.
3. "To you" drives sorting (marked cards first), the one-tap "To me" filter, and alerts. Alerts for traffic to me or my groups are a local setting.
4. **DX** compares countries by callsign prefix. The sender's country comes from `META AUTHOR`, otherwise from the callsign the transport reports. If either country is unknown, `CQ DX` does not match. The prefix table ships with every receiver (nothing fetched over the air).
5. My callsign, grid, CQ zone, continent, state and joined groups are set under My station. Zone, continent and state can be filled in from the grid and edited.
6. A receiver built before this ADR skips key 21 by its type bit and shows the card as it shows any card today.

## 6. Sending form cards

Send fills `TO` from the form's addressee fields, keeping only values that parse as entries in §3:

| Form | Field | Use |
|---|---|---|
| ICS 213 General Message | `to` ("2. To (Name and Position)") | yes, if it parses |
| ARRL Radiogram | `sent_to` ("Sent to") | yes, if it is a callsign |
| ARRL Radiogram | `to` ("To") | the addressee's name and is usually not a callsign; used only if it parses |

The form fields themselves stay as they are. If nothing parses, no `TO` is written.

**Conflict found:** `op_to` is not an addressee. In `spec/forms/forms-v1.json` it is "Operational Period: To", type `datetime`, on ICS 214, 205, 205A, 206 and 309. Send must not read it. The ICS 309 log does have a callsign column, `to_call` ("To: Call Sign/ID"), but it is per log row, so it is not copied to the card.

## 7. Byte cost and budgets

Measured with the reference encoder (`scribe/format.py`, `Writer.str`), added to an existing `META` record. STX1 sometimes codes a list shorter than raw, so the cost depends on the exact text:

| `TO` value | Added bytes |
|---|---:|
| `K2XYZ` | 7 |
| `CQ DX` | 7 |
| `@ScribeNet` | 12 |
| `K2XYZ @ScribeNet` | 15 |
| `K2XYZ @ScribeNet CQ DX CQ FM18` | 32 |

About 7 bytes for one callsign, as estimated earlier. When `TO` is absent no byte is written, so every existing card keeps its exact bytes and the 1,281 slot budgets are unaffected.

## 8. Relation to REF (§28.4)

REF relations (reply, quote, annotate, supersede, ack, forward, root) link a card to an earlier card. `TO` says who a card is for. They are independent: a reply can carry its own `TO`, and a `TO` never replaces a REF reply entry.

## 9. Test-vector plan (vectors written after acceptance)

1. `TO` = `K2XYZ`: exact bytes, key `0x15`.
2. `TO` = `K2XYZ @ScribeNet CQ DX CQ FM18`: several entries of each kind.
3. `TO` = `@Everyone`: STX1-coded string chosen by the encoder.
4. Signed card with `TO` before `SIG`: verifies; one changed `TO` byte fails.
5. Card with no `TO`: bytes identical to today's card.
6. Old-reader check: key 21 skipped, card renders as before.
7. Matching table: callsign with `/P`, joined and unjoined group, `@everyone` lower case, `CQ`, `CQ DX` same and different country, unknown country, grid prefixes of 2, 4 and 6, `CQ Z4`, `CQ EU`, `CQ TN`, unparsable entry.
8. Duplicate `TO` keys: first used.
9. Form fill: ICS 213 `to` with a callsign, radiogram `sent_to`, ICS 214 `op_to` ignored.

## 10. Draft release-notes line

> Proposed: cards can carry an optional `META TO` list naming callsigns, `@groups` or CQ targets (DX, grid, zone, continent, state). Receivers still show all traffic and mark matching cards "To you" for sorting, the "To me" filter and alerts. Older receivers skip the new key. [ADR 0054 draft]

## 11. Deferred to the next version

- Carrying `TO` in the QUILL frame header so a station can tell a card is not for it before it finishes decoding. Recorded in `docs/roadmap/NEXT-VERSION-CHECKPOINT.md`.

## 12. Open questions

1. `CQ AS` can mean Asia or American Samoa. Proposal: `AS` always means Asia, and American Samoa is written `CQ US-AS`. OK?
2. For DX, should the country table be a pinned copy of a public prefix list (such as the AD1C `cty.dat` data), and which version?
3. Should general traffic (`CQ`, `@Everyone`, or no `TO`) also be able to alert, for example during a net? Proposal: general traffic never alerts by address; only "To you" cards do.
