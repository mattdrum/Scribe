# 0014. Local logbook and on-air QSO records

**Status:** Proposed (draft by Sparky for Matthew's review; Codex implements after acceptance)
**Spec:** new §34 (logbook), §12 A5 QSO (retained for historical records), §5 TABLE, ADR 0013 types and slots, compact group and short tags as in PR #43
**Related:** ADR 0013 (field types, slot ids, compact presence mask, fallback), ADR 0009 (decoder limits), ADR 0010 (historical alpha bytes still decode), ADR 0004 (signed library objects)
**Depends on:** ADR 0013 compact-slot encoding as merged in PR #43. That PR's hard budget rule and per-card shortest-candidate encoder are assumed.
**Does not change:** the compiled v1 template pack, `quill/`, or any shipped card artwork.

All example data in this ADR is fictional or a famous public call: W1AW, N0CALL, K4XYZ, Alex Rivera, Riverbend VA, FN31pr, EM17, US-0000, W4X/XX-001. No personal station data is used.

---

## 1. Context and problem

**Context.** SCRIBE already has three almost-overlapping QSO representations:

- **Template cards** (ADR 0013). A QSL, POTA, contest, satellite or net card carries typed slots (`call`, `their_call`, `band`, `mode`, `freq`, `rst_s` / `rst_r`, `grid`, `park`, `summit`, and so on). Multi-QSO cards use type 12 `qsos` (alpha) or type 36 `qsos2` (v1, column mask) in slots 34 `qsos` and 96 `log_rows`. Templates 28 `qsl-log`, 62 `pota-log`, 64 `sota-log`, 81 `contest-log`, 101 `net-roster` and 232 `sat-log` already present a table of rows. The `TABLE` op (§5, opcode `0x62`) draws that table.
- **Ancillary records** (§12). An `r` chunk `A5 QSO` holds an ADIF-like kv list so a receiver can file a contact even if it never renders the picture. Its types do not match ADR 0013: `QSO_DATE` is days since 1970, `FREQ` is hertz, `RST_*` are strings, and every field carries a key.
- **Operator practice.** QSOs live in a local logbook, move in and out through ADIF (LoTW, QRZ, POTA, SOTA, Club Log and other loggers), and sometimes need to travel over the air as a single record or as a batch (a POTA activation upload, a net roster, a contest log extract).

Matthew's direction: a local log database fits SCRIBE, with QSOs in fixed, typed tables whose columns use the same field types and ids as the template registry. On air, a log record or a batch is sent positionally against a known table schema, with no per-field labels, the same way templates stay compact. A QSO card is a view of one log row: filling a card from the log is automatic, and receiving a card can drop a row into the log.

**Problems:**

1. **Three encodings, one contact.** A card, an `A5 QSO` record and an ADIF row cannot be stored, compared or re-emitted without a translation table and a risk of silent field loss.
2. **`A5 QSO` is keyed and loosely typed.** It is larger than a positional row and does not reuse ADR 0013 codecs, so a log batch cannot meet the template budget rule.
3. **No first-class batch encoding.** Alpha `qsos` rows are about 12–15 B each and cannot elide a repeated band, mode, park or date, or delta-code time. There is no schema id for "this is a POTA activation log" versus "this is a net roster."
4. **No local store.** The apps can fill and render cards but have no durable, queryable logbook, no ADIF import/export, and no confirm-and-dedupe path from a received card to a filed QSO.
5. **Perspective.** A card is written from the sender's point of view. Filing it at the receiver must swap `call` / `their_call` (and the matching "my" / "their" refs) or the log will record the wrong station.

**PR #43 direction this ADR reuses.** Under flag bit 3, a compact group (slot 0, class 2, key `02`) carries an unsigned LEB128 presence mask over stable core slot ids 2–48, then values in increasing slot-id order, with STX1 inside the group when it is shorter than UTF-8. Short tags 1–48 cover sparse cards. Encoders emit the smallest of plain keyed, grouped and short. An older keyed reader skips a group by length. **Hard rule, carried forward and extended:** no encoding in this ADR may make any template card's slots-only bytes, or any log record or batch of equivalent content, larger than the alpha bytes for that content. CI fails on any overrun.

---

## 2. Decision summary

1. **One local logbook.** Each app keeps a SQLite file whose `qso` table (and small companion tables) have fixed, typed columns. Column names and types are the ADR 0013 slot ids and types. The same `call`, `band`, `mode`, `freq`, `rst_s`, `grid`, `park` or `summit` means the same thing in the log, on a card and in ADIF.
2. **A QSO card is a view of one log row.** Choosing a template and a style renders the row. Filing a card writes (or updates) a row. Style and theme stay presentation; they are not logged.
3. **On air, records are positional against a schema id.** The schema id is the ADR 0013 template id for that kind of row (`27` qsl, `61` pota-qso, `80` contest-qso, `100` net-checkin, `230` sat-qso, and the `*-log` / roster templates for batches). A presence mask, not per-field keys, selects which columns are present. Values follow in increasing slot-id order, using the compact-group codecs from ADR 0013 §4.4.
4. **Batches add delta time and repeated-field elision.** After a shared (sticky) field set, each row sends only the columns that changed, with time as a signed delta from the previous row. This is the on-air form of a net log or a POTA activation upload.
5. **ADIF 3 is the interchange format.** Import and export use a fixed slot↔ADIF map covering LoTW, QRZ and POTA/SOTA/WWFF. Unknown ADIF tags are preserved in a side table and round-tripped.
6. **Receive path: confirm and dedupe.** A received card or batch never writes the log silently. The app shows the proposed row or rows, already swapped into the receiver's perspective, and the operator confirms. A unique key prevents duplicates; a close match offers update rather than insert.
7. **Schema versioning and fallback follow ADR 0013.** Columns are append-only and keyed by stable slot ids, not by dense positions. An older receiver files the columns it knows, keeps unknown trailing fields for a later app, shows them in an extra-fields panel, and round-trips the bytes. Historical `A5 QSO` kv records and alpha `qsos` tables still decode (ADR 0010); new encoders do not emit them.
8. **Hard byte budget.** For equivalent content, a single-row record, a `qsos`/`qsos2` table and a log batch MUST be less than or equal to the alpha TPLREF slots-only size, or the alpha type-12 row size, as applicable. The PR #43 CI gate is extended to these cases.

---

## 3. Local logbook (SQLite)

### 3.1 File

One SQLite database per app profile, default name `scribe-logbook.sqlite`, stored with the app's other local data. A `station_callsign` column on every QSO row lets one file hold more than one of the operator's identities (club call, portable prefix, multi-op). The user-facing "current station" is a setting, not a second database.

The file is not sent on the air. Only records, batches and cards defined in §4–§5 are transmitted.

### 3.2 Table `qso`

Fixed columns, one per loggable slot. Types follow ADR 0013 §3.1. Integers store the codec's decoded integer (days since 2020-01-01, minutes since 00:00 UTC, band index, grid code, frequency in 100 Hz units, RST code, and so on). Text stores canonical Unicode (callsigns uppercase A–Z 0–9 `/`). Typed refs (`potaref`, `sotaref`, `wwffref`, `iotaref`) store both the integer encoding and a generated text column for display and ADIF.

**Core columns (always present in the schema; nullable unless noted):**

| slot id | column | type | ADIF | notes |
|---:|---|---|---|---|
| 1 | `call` | `call` / str | `STATION_CALLSIGN` | this station; NOT NULL |
| 30 | `operator` | `call` / str | `OPERATOR` | if different from station |
| 12 | `their_call` | `call` / str | `CALL` | contacted station; NOT NULL |
| 5 | `date` | date | `QSO_DATE` | days since 2020-01-01 |
| 6 | `utc` | utc | `TIME_ON` | minutes since 00:00 UTC |
| 107 / 34 | `date_end` / `duration` | date / duration | `QSO_DATE_OFF` / derived `TIME_OFF` | optional end |
| 105 | `datetime` | datetime | (export as date+time+zone) | when a timezone is needed |
| 104 | `utc_s` | utc_s | `TIME_ON` to 1 s | FT8 / FT4 slot |
| 7 | `band` | band | `BAND` | |
| 8 | `mode` | mode | `MODE` / `SUBMODE` | custom label → `MODE` + `SUBMODE` as needed |
| 11 | `freq` | freq | `FREQ` (MHz, from 100 Hz units) | |
| 108 | `freq_r` | freq | `FREQ_RX` | |
| 9 | `rst_s` | rst | `RST_SENT` | |
| 10 | `rst_r` | rst | `RST_RCVD` | |
| 102 / 103 | `snr_s` / `snr_r` | snr | comment or app-defined | |
| 4 | `grid` | grid | `MY_GRIDSQUARE` | 4 / 6 / 8 character |
| 13 | `their_grid` | grid | `GRIDSQUARE` | |
| 3 | `qth` | str | `MY_CITY` / station QTH | |
| 14 | `their_name` | str | `NAME` | |
| 97 / 19 | `power` / `power_w` | power / uint | `TX_PWR` | prefer type 31 `power` |
| 62 | `park` | potaref | `MY_POTA_REF` (legacy: `MY_SIG`=`POTA`, `MY_SIG_INFO`) | |
| 74 | `their_park` | potaref | `POTA_REF` (legacy: `SIG`/`SIG_INFO`) | hunter or P2P |
| 63–69 | `park2`…`park8` | potaref | additional refs in `MY_POTA_REF` (comma-separated, POTA n-fer) | |
| 78 | `p2p` | bool | (derived from both park fields present) | |
| 70 | `summit` | sotaref | `MY_SOTA_REF` | |
| 75 | `their_summit` | sotaref | `SOTA_REF` | |
| 71 | `wwff` | wwffref | `MY_WWFF_REF` / `WWFF_REF` | |
| 72 | `iota` | iotaref | `MY_IOTA` / `IOTA` | |
| 54 / 55 | `dxcc_n` / `their_dxcc_n` | dxcc | `MY_DXCC` / `DXCC` | |
| 56 / 57 | `cq_zone` / `itu_zone` | zone | `MY_CQZ` / `MY_ITUZ` | their side: `CQZ`, `ITUZ` |
| 52 / 58 | `state` / `their_state` | place | `MY_STATE` / `STATE` | |
| 53 / 59 | `county` / `their_county` | place | `MY_CNTY` / `CNTY` | |
| 92 | `contest_id` | enum | `CONTEST_ID` | |
| 80 / 81 | `serial_s` / `serial_r` | serial | `STX` / `SRX` | |
| 90 / 91 | `exch_s2` / `exch_r2` | gen_exch | `STX_STRING` / `SRX_STRING` | also typed contest twins |
| 178 / 18 | `sat_name` / `satellite` | enum / str | `SAT_NAME` | |
| 36 | `sat_mode` | str | `SAT_MODE` | |
| 37 / 38 | `uplink` / `downlink` | freq | `FREQ` / `FREQ_RX` with `PROP_MODE=SAT` | |
| 44 / 112 | `qsl_req` / `qsl_route` | qslreq / enum | `QSL_SENT` / `QSL_RCVD` / route | |
| 175 | `note` | text | `COMMENT` | |
| 41 | `url` | url | `WEB` or comment | |

Columns for the remaining loggable slots in 1–199 are created in the same table (nullable). Slots that are presentation-only on a card (`logo`, `photo`, `qr`, `greeting`, `tagline`, `theme`) MAY be stored but are not required for ADIF and are not part of the dedupe key.

**Housekeeping columns (not slots):**

| column | meaning |
|---|---|
| `id` | local integer primary key |
| `schema_id` | template / schema id this row was last filed as |
| `schema_ver` | library / schema version |
| `qso_uid` | stable hash of the dedupe key (§3.5), unique |
| `source` | `manual`, `adif`, `card`, `batch`, `a5` |
| `source_msg_id` | SCRIBE message id when the source was a card or batch |
| `wire_blob` | exact on-air record bytes, when known (byte-exact re-emit) |
| `created_utc` / `updated_utc` | local file timestamps |
| `pending` | 1 if received and not yet confirmed |

### 3.3 Companion tables

| table | role |
|---|---|
| `qso_extra` | unknown ADIF tags and unknown future slots: `(qso_id, name, value)` so a round-trip does not drop them |
| `session` | optional grouping for an activation, contest run or net: ref, start, end, operator, schema_id. Rows point at `session_id`. |
| `adif_import` | provenance: filename, time, count, checksum |
| `schema_meta` | applied schema version, library version, file format number (starts at 1; migrations are append-only `ALTER TABLE`) |

There is no per-field key/value table for known slots. Known columns stay fixed and typed.

### 3.4 ADIF import and export

- **Version.** ADIF 3.1.0 text. File export uses `ADIF_VER`, `PROGRAMID=SCRIBE`, and a `CREATED_TIMESTAMP`.
- **Map.** §3.2 is authoritative. On import, a tag in the table fills the column; a tag not in the table goes to `qso_extra`. On export, known columns are emitted and `qso_extra` tags are appended.
- **Dates and times.** Export `QSO_DATE` as `YYYYMMDD` and `TIME_ON` as `HHMM` or `HHMMSS` when `utc_s` is present. Import accepts both. The 2020-01-01 epoch never appears in ADIF.
- **Frequency.** Export MHz with enough digits to recover the 100 Hz unit (for example `14.287`).
- **LoTW / QRZ.** `LOTW_QSL_SENT`, `LOTW_QSL_RCVD`, `LOTW_QSLRDATE`, `EQSL_*`, `QRZCOM_*` travel in `qso_extra` unless and until slots are added for them. `QSL_SENT` / `QSL_RCVD` map to `qsl_req` / `qsl_route` when the value is a standard status (`Y`, `N`, `R`, `I`).
- **POTA.** Prefer `MY_POTA_REF` / `POTA_REF`. Also accept and, when writing for older tools, optionally emit the legacy pair `MY_SIG=POTA`, `MY_SIG_INFO=<ref>` and `SIG` / `SIG_INFO`. Multiple parks are comma-separated, matching POTA n-fer practice, and fill `park` plus `park2`…`park8`.
- **SOTA / WWFF / IOTA.** `MY_SOTA_REF` / `SOTA_REF`, `MY_WWFF_REF` / `WWFF_REF`, `MY_IOTA` / `IOTA`.
- **Calls.** ADIF `CALL` is always the contacted station (`their_call`). `STATION_CALLSIGN` is this station. A file that omits `STATION_CALLSIGN` uses the import dialogue's default station.
- **Conflicts.** Import uses the same dedupe key as §3.5. Duplicates are skipped or offered as updates; they are never silently inserted a second time.

### 3.5 Dedupe and confirmation

**Dedupe key:** `station_callsign`, `their_call`, `date`, `utc` rounded to 2 minutes, `band`, `mode`. These are hashed (SHA-256, first 16 bytes) into `qso_uid`. A second row with the same key is a duplicate.

**Perspective swap** when filing a received card or record: the sender's `call` becomes `their_call`; the sender's `their_call` must equal this station (or be empty, in which case it is filled with the current station). "My" refs (`grid`, `park`, `summit`, `state`) swap with the matching `their_*` fields. If the swap cannot be made confidently (the card does not name this station and is not a log batch addressed to it), the app shows the raw fields and asks the operator to assign the sides.

**Confirm.** Inserts from a card, a batch, an `A5` record or an ADIF import of more than one row require an operator confirm. A single manual entry in the log editor does not. A duplicate offers "already logged" with a diff of fields that differ (RST, grid, park) and an Update action. Pending received rows sit in the log with `pending=1` until confirmed or dismissed.

---

## 4. On-air encoding

### 4.1 Schema id

A **table schema** is the ADR 0013 template of the same id: the declared field set and types. Schema 27 is a single QSL/QSO row; 61 a POTA QSO; 62 a POTA log batch; 80 / 81 contest; 100 / 101 net; 230 / 232 satellite; and so on. New log-only schemas, if any, are allocated in the same family ranges (ADR 0013 §5.1) and published in the library.

The schema version is the library version that defined that field set. It is omitted on the air when it is the default for the receiver's bundled library (0 B), and sent as a varint when the sender used a newer library (ADR 0013 bit 6 / `lib_version`).

### 4.2 Single record (positional, presence mask)

A single log record is a compact group against that schema: the same mask and codecs as ADR 0013 §4.4, not a list of keyed slots.

```
LOGREC  = u schema_id
          [u schema_ver]          omitted when default
          u mask                  unsigned LEB128 presence mask
          values                  present columns, increasing slot-id order
```

Mask bits denote stable slot ids, the same way the compact group does: bit `i−1` means core slot `i` for ids 2–48. Slot 1 (`call`, this station) is written immediately before the mask as a tagged string, so a reader that lacks the schema can still see who filed it. Bits for ids 49+ use a second LEB128 word when any extended slot is present (mask continuation: when the core mask has its high continuation bit, or a one-byte `ext_mask_len` then bytes). Unknown bits in a word the reader does not understand are skipped only when the following values are self-delimiting. Core slots 1–48 are always self-delimiting by registered type. Extended slots that a reader does not know MUST be sent after the compact group as ordinary keyed fields (wc 0/1/2/3), so they can be skipped by class or length and later re-emitted. This is the same split PR #43 already uses for future ids.

Encoders MUST also consider the short-tag and plain-keyed candidates (ADR 0013 §4.5) and emit the smallest complete record. Ties prefer plain keyed, then grouped, then short.

When the record is the payload of a TPLREF card, the existing ext 67 framing is used and the compact group *is* the slot list. When the record is filed without a drawing, it travels as a new `r`-chunk op **`AB LOGREC`** (ancillary): same body as `LOGREC`. Historical **`A5 QSO`** kv records still decode and file through the confirm path; new encoders MUST NOT emit `A5`.

### 4.3 Batch (delta time, repeated-field elision)

A batch is a list of rows that share a schema. It is the on-air form of templates 28, 62, 64, 81, 101 and 232, and of a standalone activation or net upload.

```
LOGBATCH = u schema_id
           [u schema_ver]
           u n                         row count, 1..4096 (ADR 0009 pre-allocation cap)
           u shared_mask               columns constant for the whole batch
           shared values
           u row_mask                  columns that may vary per row
           n × ROW
ROW      = b flags
           [s dt]                      flag bit 0: signed minutes (or seconds if bit 1)
                                       from the previous row's time (first row: absolute
                                       time is in shared or in the row)
           [present variable values]   omitted columns keep the previous row's value
                                       (elision). flag bit 2: this row has a local
                                       sub-mask (a shorter mask) because it dropped
                                       or added a variable column; otherwise row_mask
                                       applies.
           [keyed extras]              future slots, skippable
```

**Shared vs variable.** A column that has the same value in every row (typically `call`, `date`, `band`, `mode`, `freq`, `park` / `summit`, `grid`, `operator`, `contest_id`) MUST be placed in `shared_mask` when doing so does not increase the complete batch size. Time is not shared; it is delta-coded. A column that changes at least once is a row column. Encoders try the obvious split and keep the smaller batch.

**Delta time.** `dt = t_i − t_{i−1}`. QSOs a few minutes apart cost 1 B. Negative deltas are allowed (out-of-order rows). The first absolute timestamp is the shared `utc` / `datetime` if it is the batch start, otherwise the first row's time column.

**Elision.** A variable column whose value equals the previous row is omitted and recovered by the reader. RST 59 / 59 on a run of hunters is sent once and then dropped.

**Carriage.** Inside a TPLREF, slot 96 `log_rows` (type 36 `qsos2`) is extended with the same delta and elision flags. The type-36 column mask remains the row mask; a leading flags byte of 0 keeps the existing v1 layout (no deltas, no elision) so already-drafted `qsos2` vectors stay valid. A standalone batch, including one with no drawing, is a new `r`-chunk op **`AC LOGBATCH`**. The `TABLE` op continues to be the drawing of a batch: cells are field refs into the log rows.

**Limits.** `n ≤ 4096`. A receiver MAY file a batch in one transaction and MUST still present it for confirm (a summary: N rows, first and last time, shared ref, then a list).

### 4.4 Type-12 `qsos` (alpha) and type-36 `qsos2`

Alpha `qsos` rows stay decodable: `u n`, then n × (str call, u utc, u band, u mode, u rst_s, u rst_r). New encoders use `qsos2` with the §4.3 flags (or a compact `LOGBATCH`) whenever the content would have been a `qsos` table. For a 6-column row of the same values, the new form MUST be less than or equal to the alpha row (§6).

### 4.5 Forward fallback

Aligned with ADR 0013 §5.2:

- Unknown **style / theme** on a log card: default style / theme; data is kept.
- Unknown **schema id**: file as generic `qso-core` (family generic, then template 27). Known columns (by slot id) are stored; the rest go to `qso_extra` or `wire_blob`. Show an extra-fields panel and a compatibility warning. Byte-exact round trip of the received record is required.
- Unknown **slot** inside a record or batch: skip by class or length; retain in `qso_extra` / `wire_blob`.
- Older receiver, newer shared or row mask bit: same skip rule; the row still files.
- A receiver that does not implement the logbook at all still renders the card or TABLE, and may ignore `AB` / `AC` because they are ancillary `r` ops.

### 4.6 Capability and extension ids

- `AB LOGREC` and `AC LOGBATCH` are new §12 ops in the `r` chunk (ancillary, skippable by a renderer). They need a registry row; no must-understand capability bit is set by default, so older receivers draw the picture and simply do not file the machine record.
- When the same bytes also travel as a TPLREF (the usual case for a card), no new capability bit is required beyond ADR 0013.
- Suggested next extension id if a standalone (non-`r`) wrapper is preferred instead: **ext 70** (`log-batch`). The recommended carriage is the `r` ops, to stay with §12's "file even if never rendered" rule. This is an open question for Matthew (§10).

---

## 5. Cards as views

- **Log → card.** The operator picks one row (or a session) and a template compatible with the filled slots. Missing slots stay absent (the presence mask / short list already handles sparse cards). The encoder of PR #43 writes the smallest TPLREF. Map, QR and equipment regions are generated from the row the same way they are today.
- **Card → log.** A received TPLREF whose template is in a QSO, portable, contest, net, satellite or QSL family proposes one or more rows under §3.5. Multi-QSO cards and `LOGBATCH` payloads propose one row per table row.
- **Not filed by default:** CQ, event, weather, EmComm form, station-info and APRS-status templates. The operator can still "file as note" (stores `note` + source id) but these do not create a QSO row unless the operator says they are a contact.
- **The TABLE op** is the visual of a batch on a log-style card. It does not define the on-air schema; it reads cells from the record.

---

## 6. Byte-budget table

**Hard rule.** For equivalent content, complete slots-only / record / batch bytes MUST be `≤` the alpha size. Measure from the start of the payload (TPLREF flags, or the `LOGREC` / `LOGBATCH` body) through the last value, including masks, counts, flags, length prefixes and escapes. CI fails on any overrun. A saving on another case cannot offset a regression.

Varint sizes are as in ADR 0013: `< 128` → 1 B, `< 16 384` → 2 B, `< 2²¹` → 3 B. Examples use 2026-11-28 (2523 days after 2020-01-01, matching ADR 0013 §3.1), 14:32 UTC (872 min), 20 m, SSB, 14.287 MHz (142 870 × 100 Hz), RST 59 / 57, and park `US-0000`. Date 2523 and utc 872 are each 2 B; freq is 3 B; each RST is 2 B; a 4-character grid is 3 B.

### 6.1 Worked values (one station, fictional traffic)

| field | value | value bytes |
|---|---|---:|
| `call` | W1AW | 5 |
| `their_call` | N0CALL | 7 |
| `date` | 2026-11-28 | 2 |
| `utc` | 14:32 | 2 |
| `band` | 20 m | 1 |
| `mode` | SSB | 1 |
| `freq` | 14.287 MHz | 3 |
| `rst_s` / `rst_r` | 59 / 57 | 2 + 2 |
| `grid` | FN31 | 3 |
| `their_grid` | EM17 | 3 |
| `park` | US-0000 | 3 |

### 6.2 Single row and 6-column table row

| case | alpha | compact positional (this ADR) | notes |
|---|---:|---:|---|
| Type-12 `qsos` row: N0CALL, 14:32, 20 m, SSB, 59/57 | 7+2+1+1+2+2 = **15 B** (ADR 0013 quotes "about 12 B"; 15 B is the exact value-only size for this call) | same codecs, no per-row key: **15 B**; after a previous row with the same band, mode and RST: call + `dt` only, **7+1 = 8 B** | budget is against 15 B, not the rounded "about 12" |
| Same row, their_call K4XYZ | 6+2+1+1+2+2 = **14 B** | 14 B; elided repeat **6+1 = 7 B** | |
| Core QSO `LOGREC`: W1AW, N0CALL, date, utc, band, mode, freq, both RST, both grids | alpha TPLREF for the same ten values would add a 1 B slot id per field plus a count (≈ 11 B framing + 30 B values = **41 B** before the ext 67 header) | `call` 5 + mask 2 + 7+2+2+1+1+3+2+2+3+3 = **33 B** (schema_id 1 more if not already in a TPLREF) | under the alpha framing |
| Sparse: only `their_call` N0CALL + `utc` 14:32 | alpha short form 7+2 + 2 slot ids + count ≈ **12 B**; PR #43 short tags already match alpha on sparse cards | short tags or a 1 B mask + values, **≤ 12 B** | the §4.5 shortest-candidate rule applies |

The shipped single-QSO cards (for example `minimal` 77 B slots-only, `classic-l` 77 B at `8baf77d`) already have a PR #43 compact budget. Filling those cards from a log row MUST still pass that gate.

### 6.3 Twelve-QSO POTA activation batch

Shared: W1AW, 2026-11-28, 20 m, SSB, 14.247 MHz, park US-0000, grid FN31. Twelve hunters, first at 14:32, then every five minutes, RST 59 / 59 after the first, calls of the form N0CALL…K4XYZ (average 6 B of tagged call text, i.e. 7 B with a 1-byte length).

| part | bytes |
|---|---:|
| schema_id + n + shared_mask + shared values (W1AW 5, date 2, band 1, mode 1, freq 3, park 3, grid 3) | 1+1+2 + 18 = **22** |
| row_mask (their_call, utc, rst_s, rst_r) | **1–2** |
| row 1: flags + absolute or first `dt` + N0CALL + both RST | 1+1+7+2+2 ≈ **13** |
| rows 2–12: flags + `dt` (1 B) + call (≈7 B); RST elided | 11 × 9 = **99** |
| **Batch body total** | **≈ 136 B** (about 11 B per QSO) |

Twelve alpha type-12 rows alone would be 12 × 15 B = 180 B, plus a repeated band and mode on every row, and with no park on the row type at all (park would sit in other slots of a `pota-l-multi` card). The alpha `pota-l-multi` slots-only budget is **158 B** at `8baf77d` for the *gallery* card (a small table plus station and park fields, not necessarily twelve rows). The CI comparison for a batch is against the alpha encoding of the **same** rows and shared fields, not against a different gallery card. For twelve 6-column rows the alpha floor is 1 + 12 × 15 = **181 B** before other slots; this ADR's ≈136 B plus the shared park and grid still sits under that floor.

### 6.4 Net roster, 24 check-ins

Shared: net name "Riverbend Evening Net" (tagged text), date, `net_control` W1AW, `net_freq` 146.520 MHz. Rows: `netci` (call, traffic count, flags). After the first, time is `dt`.

A packed check-in of K4XYZ with no traffic is about 6 B of call plus 1 B count plus 1 B flags = 8 B, plus 1 B `dt`. Twenty-four rows ≈ 24 × 9 + shared header ≈ **230–250 B**. The same roster as twenty-four keyed slot lists would be several times that. There is no alpha net-roster card in the 26 shipped examples; the budget gate for this case is "not larger than an alpha-style positional `qsos` table of the same calls and times" (24 × (call + utc + unused band/mode/RST) would waste fields). CI should compare against a constructed alpha-style positional baseline of (call + utc) per row, which this encoding must not exceed.

### 6.5 What is not counted here

TPLREF flags, template id, style and theme follow ADR 0013 §7.4 and are the same for a card filled from a log row as for any other card. Map, QR and equipment chunks are unchanged. The hard rule for *cards* remains the published alpha slots-only size at `8baf77d`.

---

## 7. Conformance vectors

Python and Rust MUST agree byte for byte. Suggested paths: `spec/vectors/logbook/` and `conformance/valid/log_*`.

| id | what it checks |
|---|---|
| `log_rec_w1aw` | `LOGREC` for the §6.2 core QSO (W1AW / N0CALL, 2026-11-28 14:32Z, 20 m SSB, 14.287, 59/57, FN31, EM17). SHA-256 of the body is a checked-in fixture. |
| `log_rec_sparse_utc` | only `their_call` + `utc`; must meet the alpha / short-tag ceiling. |
| `log_row_qsos_alpha` | the 6-column N0CALL row, exact 15 B values, plus the compact elided follow-on row at 8 B. |
| `log_batch_pota12` | the §6.3 twelve-hunter activation, including RST elision and 5-minute `dt`. Reassembly equals twelve independent rows. |
| `log_batch_net24` | the §6.4 roster. |
| `log_unknown_slot` | a core group followed by a keyed future slot (wc 3); an older reader files the core, skips the extra, and re-emits the original bytes. |
| `log_unknown_schema` | schema id in a later family range; fallback to qso-core, extra-fields panel, byte-exact round trip. |
| `log_perspective_swap` | a card from N0CALL confirming a QSO with W1AW files at W1AW as `their_call=N0CALL`, not the other way around. |
| `log_dedupe_hit` | a second record with the same key (time within 2 minutes) is a duplicate; a differing RST offers update. |
| `log_dedupe_miss` | same call and band, 10 minutes later, is a new row. |
| `log_adif_roundtrip` | import ADIF containing the §6.1 QSO plus `LOTW_QSL_RCVD=Y` and a POTA `MY_POTA_REF`; export recovers the slots and the LoTW tag via `qso_extra`. A second fixture uses legacy `MY_SIG`/`MY_SIG_INFO`. |
| `log_card_view` | the §6.2 row rendered as template 27 (and as 61 with a park) produces a TPLREF that passes the PR #43 alpha budget gate. |
| `log_a5_historical` | a historical `A5 QSO` kv record files through the confirm path and does not change the new encoder output. |
| `log_budget_gate` | CI: every vector's equivalent-content bytes `≤` alpha; the 1,281 card cases of PR #43 stay green when filled from log rows. |

Example data in vectors is fictional or W1AW only.

---

## 8. Consequences

- Operators get a real logbook that speaks ADIF to LoTW, QRZ and POTA, and speaks SCRIBE on the air, without a second set of field names.
- Activation uploads and net rosters become short, positional bursts instead of repeated keyed rows.
- Older alpha messages and draft `A5` records keep decoding; shipped artwork and the compiled template pack are untouched.
- Receivers that do not yet implement the logbook still render cards and tables. They just do not file.
- The SQLite schema and the on-air schema stay aligned with ADR 0013, so a later slot (a new award ref, a new contest exchange) is one registry row, one `ALTER TABLE`, and a skippable keyed extra on the wire.

---

## 9. Alternatives considered

- **Keep `A5 QSO` kv as the on-air log form.** Rejected: keys on every field, mismatched types, and no way to meet the alpha budget.
- **Log only locally; never send batches.** Rejected: Matthew asked for positional on-air records and for net / POTA uploads. Cards alone cannot elide repeated fields across a roster.
- **Dense positional columns without a presence mask.** Rejected: every optional field would cost a missing-value placeholder, and sparse records would grow. The PR #43 mask is the already-accepted fix.
- **Per-field keys on log rows "for safety."** Rejected: that is what made template cards grow 8–58 B, which defeated the purpose of templates. Fallback is the mask plus skippable keyed *extras*, not keys on known columns.
- **Auto-file received cards with no confirm.** Rejected: wrong-perspective rows and spoofed cards would pollute the log. Confirm is required.
- **Physical or third-party log format (Cabrillo-only, other logger formats, …).** Those remain import/export targets later. ADIF is the v1 interchange.

---

## 10. Open questions for Matthew

**Registry check.** AB and AC already encode WPT and ROUTE in §15.3. The current decoder dispatches these opcodes through a shared table. The standalone assignment in §4 is unresolved. Before allocating a carrier, specify how it signals an optional schema version, which slot-list form follows and the boundary before keyed extras. The review vectors pin the default-version positional body and the existing card form separately.

1. **Carriage of standalone records.** Prefer new `r`-chunk ops `AB LOGREC` / `AC LOGBATCH` (recommended: ancillary, matches §12 "file even if never rendered"), a new ext 70 wrapper, or TPLREF-only (batches exist only as `log_rows` on a card)?
2. **One SQLite file per app, with `station_callsign` on every row** (recommended), or one file per station identity?
3. **Receive confirm.** Always a per-batch confirm dialogue (recommended), or an inbox of pending rows that can be accepted in bulk from a later "review received QSOs" screen?

---

## 11. Release notes line

A local SQLite logbook stores QSOs in fixed tables whose columns use the template field types and slot ids. A QSO card is a view of one log row; a received card can be filed after a confirm and a dedupe check. Single records and batches (net logs, POTA activation uploads) go on the air positionally against a known schema, with a presence mask, delta times and repeated-field elision, and are not allowed to exceed the alpha byte budget for the same content. ADIF import and export cover LoTW, QRZ and POTA.
