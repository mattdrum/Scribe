# 0013. Template, style and theme registry v1

**Status:** Accepted (Matthew, 2026-12-03)
**Spec:** §31 (starter-pack reference, ext 67), §32.6 (forms, ext 68), §30 (lexicon), §3.1.1 (capability bits), new §31.10–§31.16
**Supersedes in part:** ADR 0005 (template-by-reference). Its rules stay in force: ids are never reused, the pack is versioned and append-only, and the receiver expands the reference from its own copy.
**Related:** ADR 0004 (immutable signed dictionaries), ADR 0008 (publishing vs distribution), ADR 0009 (decoder limits), ADR 0010 (alpha compatibility freeze: historical alpha bytes still decode; shipped encoder output is rebuilt under this ADR)
**Decisions:** Matthew, 3 December 2026 (America/New_York), recorded in §13

All example data in this ADR is fictional: K2XYZ, N0CALL, W1AW/9 (portable form only), Alex Rivera, Riverbend VA, FM18ab, US-0000, W4X/XX-001.

---

## 1. Context and problem

**Context.** About 90% of SCRIBE card traffic is expected to be cards made from templates. ADR 0005 makes these cheap: only an id and the field values go on air, and the receiver rebuilds the picture from its own copy of the pack. At the alpha baseline, a filled-in card averaged about **974 B** when drawn in full and about **236 B** by reference (pre-migration cost table at commit `8baf77d`). With Rattlegram FM, a 974 B card takes 16.74 s and a 236 B card takes 4.14 s.

The alpha starter pack (dictionary 7, ext 67) has 26 "templates", 14 themes, 48 typed slots and 19 blocks. Its compiled file, `starter-pack-v1.sbtp`, holds 26 × 14 = 364 baked `T` chunks (about 17.8 KB).

**Problems with the alpha model:**

1. **The template id mixes three things.** A field schema, a layout and an orientation all share one id. For example, `classic-l`, `dx-p` and `holiday-l` are the same QSL data drawn three ways. Adding layouts burns template ids and multiplies the compiled pack.
2. **Slots are not self-delimiting.** Each value is decoded by its known type, so a receiver cannot skip a slot id it does not know. Flag bits 3–7 MUST be 0 today, so there is no room to grow without a decision.
3. **No forward-compatibility rule.** There is no family, fallback or version on air. An older receiver can only fail or print `label: value`.
4. **No path for stations off the internet.** A station without internet (EmComm, field) has no way to get a newer template.

**Matthew's direction (addendum 3, §T.3.3):** "Why would we ever have optional packs of templates. Everything should be available always." That means:

- **One always-bundled library** in every app (web, viewer, desktop, Android), with **no optional packs**.
- **Define the future now:** make the v1 registry as complete as we can foresee, because fixing it before release is cheaper than patching it afterwards.

**Restructure (Matthew, this ADR).** There are three independent, composable layers:

| layer | what it is | examples | identified on air by |
|---|---|---|---|
| **TEMPLATE** | the data schema: a set of typed fields | QSL, CQ, QSO exchange, POTA activation, ICS 213, net check-in | `template_id` (always) |
| **STYLE** | the card layout: positions, blocks, map/QR/logo regions, landscape or portrait | classic-landscape, dx-portrait, holiday, ticket, logbook | `style_id`, scoped to the template's style set (optional; 0 B = default) |
| **THEME** | colors and flourish: palette, borders, ornaments, fonts, backgrounds, accent shapes | parchment, dark, nautical, park | `theme_id`, global (optional; 0 B = default) |

- Any compatible style works with any theme for a given template.
- Formal templates (ICS forms, radiogram, SKYWARN) have only a few styles.
- Personal templates (QSL, CQ, QSO, POTA and others) can have hundreds of styles. They draw on the same global themes.
- The template id plus the field values are the message. Style and theme are presentation and can always fall back without losing data.

## 2. Decision summary

1. **Field and slot registry v1.**
   - A slot-type registry: types 1–12 keep their meanings, with the keyed encodings in §3.1, and v1 adds new types from 13 upward.
   - A field (slot) registry: slot ids 1–48 stay unchanged, and v1 adds slots from 49 upward. Ranges are reserved for later.
   - ICS, radiogram and SKYWARN fields are **not duplicated**. A slot of type `form` carries an ext 68 form record body (§32.6).
2. **Self-delimiting keyed slots.**
   - Each slot is written as `key = slot_id << 2 | wire_class`, then the value. Wire class 3 is a typed escape with a length.
   - This is the same ext 67 payload, selected by **flag bit 3**. Bits 4–7 add style, switches, library version and header extensions.
   - v1 encoders MUST set bit 3. Receivers still accept historical alpha payloads (bits 3–7 = 0). Every shipped card, sample, gallery file, vector and cost table is rebuilt in the keyed form (§4.3).
3. **Template ids are field schemas, grouped by family.**
   - 1–26 are **frozen legacy aliases**. Each one names a (template, style) pair. Receivers still map historical alias bytes to the same pair; v1 encoders send those aliases in the keyed form.
   - 27–255 are append-only schema slots in the frozen §5.1 blocks (1–2 B in ULEB128).
   - 256–12287 are future schemas in **family blocks of 256**, so `family = id >> 8` and an old receiver knows the family without a table.
4. **Styles** are numbered within the template's **style set**. Templates that share a field schema share a style set. Style 0 or absent is the template default (0 B); 1–127 cost 1 B; up to 16383 cost 2 B.
5. **Themes** come from one **global registry**. Ids 1–14 are kept. Absent means the style's default theme (0 B). 1–127 cost 1 B and up to 16383 cost 2 B.
6. **Switches** are `(key, value)` varint pairs, applied at render time. Unknown switches are ignored.
7. **Fallback chain**, keeping all field data:
   - unknown style → the template's default style;
   - unknown theme → the style's default theme, then library theme 2 (modern);
   - unknown template → header fallback hint → family generic → `minimal`.
   - In every case: an extra-fields panel, a compatibility warning, and a byte-exact round trip.
8. **Versioning and hashing.**
   - A library version (u) and a per-object SHA-256 hash for every template, style and theme.
   - **GitHub (`mattdrum/Scribe`) is the master reference.** The alpha distributes its unsigned library manifest inside the app. A later app release provisions the primary and backup public keys and publishes a signed master manifest (§14.2).
9. **OTA request and reply bytes are assigned in v1** (EmComm is a primary tester).
   - **ext 69** (`library object`) is in v1 scope, not merely reserved. A release with trusted update keys can fetch a template, style, theme or slot type **separately**.
   - Required at the alpha freeze: the bytes and vectors. Later implementation includes the UI (operator-confirmed request and reply, cache, re-render).
   - Operator-confirmed only, never auto-transmitted. Hash-checked, with a project-key signature when the object comes from the master. Station ID and licensing rules apply (§9).
10. **Library composition.**
    - The compiled library stores each style once and each theme once, and composes them at render time.
    - Size grows with styles + themes, not styles × themes.
    - The forms dictionary (ext 68) ships in full beside it.
11. **Library updates** (§8.1). Alpha apps receive the template library only with an app update. A later release with pinned keys can verify a signed manifest and acquire objects online or by OTA. Pinning and rollback are defined. New slot types that need decoder code still require an app update.
12. **Keyed-encoding migration** (§4.3). Rebuilding every shipped TPLREF artifact is a required v1 step. Acceptance: inventory, regenerate, verify.
13. **Future-proofing, frozen in v1** (§14): algorithm ids on hashes and signatures; key rotation and revocation; third-party namespaces; deprecation and withdrawn states; locale switches and UTF-8; field-type semantic versions; a short capability summary so senders can avoid fallback on slow links.

---

## 3. Field (slot) and type registry v1

### 3.1 Types

A **type** fixes the encoding, validation and display. A **slot** (field) is a named, typed field with a stable id.

Types are not sent on air for v1 slots: the registry says which type each slot has. Only the 2-bit wire class travels in the key (§4).

**Wire class (wc):**

| wc | meaning |
|---:|---|
| 0 | unsigned varint `u` |
| 1 | zig-zag signed varint `s` |
| 2 | length-delimited: `u len` followed by `len` bytes |
| 3 | typed escape: `u type_id`, `u len`, then `len` bytes |

**Cost note.** Varint sizes are: below 128, 1 B; below 16,384, 2 B; below 2²¹, 3 B; below 2²⁸, 4 B. The costs in the table below are for the value only and leave out the key.

For an individually keyed `str` or `call`, class 2 carries the UTF-8 **byte count** followed by the exact UTF-8 bytes. Receivers read the historical tagged length and optional STX1 coding when bit 3 is clear. New writers set bit 3. Compact groups (§4.4) and short tags (§4.5) use tagged text inside their respective layouts.

A keyed enum with a standard value uses class 0 and exactly one unsigned index. For a custom value of `band`, `mode`, `enum`, `section` or `equip`, use class 3. Its `type_id` identifies the enum type (5, 6, 15, 26 or 32), the slot ID selects the table, and the length covers `u sem_ver = 0` followed by the raw UTF-8 label. The outer length delimits the label. This is an allowed alternative wire class for those types. Inside a length-delimited QSO row block the band and mode columns keep their positional indices. A custom column carries its other index and a byte-counted UTF-8 label.

#### Types 1–12 (existing slot types)

| type id | name | wc | encoding | value cost | example (fictional) |
|---:|---|:-:|---|---|---|
| 1 | `str` | 2 | `u byte_count` + UTF-8 bytes | len+1 | `K2XYZ` → 6 B |
| 2 | `grid` | 0 | 4-char: g (0..32399). 6-char: 32400 + g·576 + sub. **8-char (new, same type):** 18,694,800 + g6·100 + d (d 0..99) | 3 / 4 / 5 B | `FM18` 3 B, `FM18ab` 4 B, `FM18ab42` 5 B |
| 3 | `date` | 0 | days since 2020-01-01 | 2 B | 2026-11-28 → 2523 |
| 4 | `utc` | 0 | minutes since 00:00 UTC | 1–2 B | 14:32 → 872 |
| 5 | `band` | 0 | standard BANDS index, custom label uses class 3 and type 5 | 1 B | 20m |
| 6 | `mode` | 0 | standard MODES index, custom label uses class 3 and type 6 | 1 B | FT8 |
| 7 | `rst` | 0 | 599 → 599, 59 → 1059, signed dB → 2099 + dB | 2 B | 599, −12 dB → 2087 |
| 8 | `snr` | 1 | signed dB | 1 B | −15 |
| 9 | `freq` | 0 | units of 100 Hz | 3–4 B | 14.074 MHz → 140740 (3 B); 435.300 MHz → 4353000 (4 B) |
| 10 | `uint` | 0 | integer | 1–4 B | 5 |
| 11 | `qslreq` | 0 | index into QSL_REQ | 1 B | 4 = QSL via LoTW |
| 12 | `qsos` | 2 | `u n` rows × (str call, u utc, u band, u mode, u rst_s, u rst_r) | about 12 B per row | N0CALL 1432 20m SSB 59/57 |

#### Types 13–63 (new in v1)

All of these are defined now, including types no v1 template uses yet.

| type id | name | wc | encoding | value cost | example (fictional) |
|---:|---|:-:|---|---|---|
| 13 | `call` | 2 | as `str`, uppercase **A–Z 0–9 `/` only** (§14.5). Renders as a callsign | len+1 | `W1AW/9` 7 B |
| 14 | `text` | 2 | ext 68 text: `u v`. v = 0: one literal str. Otherwise v>>1 lexicon segments (§30.3), names upper if v&1 | ≈ 40–60% of str | `TNX FB QSO 73` → 4 B |
| 15 | `enum` | 0 | index into the slot's declared enum (registry column `enum`). custom label uses class 3 and type 15 | 1 B | precedence `P` |
| 16 | `latlon` | 2 | s lat·1e5, s lon·1e5 (same as ext 68 latlon) | 8–9 B | 37.12345, −80.40000 |
| 17 | `place` | 0 | index into dictionary 3 (states, provinces, counties, DXCC). Shown as the code | 2–3 B | `VA`, `VA-Riverbend` (fictional county) |
| 18 | `dxcc` | 0 | ARRL DXCC entity number | 1–2 B | 291 (USA) |
| 19 | `zone` | 0 | CQ zone (1–40) or ITU zone (1–90). The kind is set by the slot | 1 B | CQ 5 |
| 20 | `potaref` | 2 | u prefix (index into POTA program table; 0 = other, then str), u (number<<1 \| 5-digit) | 3–4 B | `US-0000` 3 B (str 8 B) |
| 21 | `sotaref` | 2 | u association (SOTA table), u region (base-26 pair, 2 B), u number | 4–5 B | `W4X/XX-001` 5 B (str 11 B) |
| 22 | `wwffref` | 2 | u program prefix (WWFF table), u number | 3–4 B | `KFF-0000` |
| 23 | `iotaref` | 0 | continent(0..6)·1000 + number | 2 B | `NA-000` |
| 24 | `genref` | 2 | u program (0 = other str; 1 WCA castles, 2 ILLW lighthouses, 3 COTA, 4 BOTA, 5 county hunter, 6 US islands, 7 GMA …), str ref | 3–8 B | `ILLW US-0000` |
| 25 | `serial` | 0 | contest serial number | 1–2 B | 0421 → 2 B |
| 26 | `section` | 0 | ARRL/RAC section index, custom label uses class 3 and type 26 | 1 B | `VA` |
| 27 | `ss_exch` | 2 | u serial, u prec(Q A B U M S), u check(00–99), u section | 5–6 B | `421 A 99 VA` |
| 28 | `fd_exch` | 2 | u transmitters, u class (A–F, +H for WFD I/O/M), u section | 4 B | `3A VA` |
| 29 | `cqww_exch` | 2 | u rst (rst type), u zone | 3 B | `59 05` |
| 30 | `gen_exch` | 2 | u mask, then present items: serial, rst, power, name str, state place, zone, grid | 3–12 B | `599 0012 VA` |
| 31 | `power` | 0 | watts × 10 | 1–2 B | 5 W → 50 (1 B); 1500 W → 2 B |
| 32 | `equip` | 0 | code into the equipment dictionary (ext 65 / §29). custom label uses class 3 and type 32 | 2 B | a QRP transceiver code |
| 33 | `datetime` | 0 | minutes since 2020-01-01 00:00 << 2 \| zone (0 none, 1 L, 2 Z) (ext 68) | 4 B | `2026-11-28 1432Z` |
| 34 | `duration` | 0 | minutes | 1–2 B | 90 |
| 35 | `utc_s` | 0 | seconds since 00:00 UTC (FT8 / FT4 slots) | 3 B | 14:32:15 |
| 36 | `qsos2` | 2 | u column mask (call, utc, date, band, freq, mode, rst_s, rst_r, snr_s, snr_r, exch_r, ref, grid, serial, power …), u n, rows of the present columns only | ~8–14 B per row | contest or POTA log rows |
| 37 | `netci` | 2 | call, u traffic count, b flags (traffic, mobile, portable, relay, short-time, late, emergency), [text name] | 3 + call | `N0CALL 1 T` |
| 38 | `prec` | 0 | radiogram precedence R / W / P / E, plus TEST variants (forms enum) | 1 B | `P` |
| 39 | `hx` | 0 | HX handling bitmask A–G (forms enum) | 1 B | `HXG` |
| 40 | `arl` | 0 | ARL numbered-message index (phrases dictionary) | 1 B | `ARL FIFTY` |
| 41 | `form` | 2 | **the complete ext 68 record body**, beginning with its revision byte (1 or 2), with no chunk header, ext_id or CRC. §32.6.1 defines revision 2. The outer wc 2 byte length covers the revision and all record bytes | form size + 1 | an ICS 213 with 6 fields |
| 42 | `temp` | 1 | °C × 10 | 1–2 B | −4.5 °C |
| 43 | `wind` | 2 | u speed (kt), u dir (0–359, or 360 + 16-point), [u gust] | 3–4 B | 25 kt from 270, gust 40 |
| 44 | `pressure` | 0 | hPa × 10 | 2 B | 1013.2 |
| 45 | `precip` | 0 | mm × 10 | 1–2 B | 12.7 mm |
| 46 | `wx_event` | 0 | SKYWARN event (dictionary 5) | 1 B | tornado, hail, flooding |
| 47 | `hail` | 0 | hail size (dictionary 5) | 1 B | quarter |
| 48 | `aprs_sym` | 0 | table(0 `/`, 1 `\`, 2+ overlay char) << 7 \| symbol code (0x21–0x7E) | 2 B | `/>` car |
| 49 | `course` | 0 | degrees 0–359 | 1–2 B | 270 |
| 50 | `speed` | 0 | km/h | 1 B | 72 |
| 51 | `alt` | 1 | metres | 1–2 B | 1234 m |
| 52 | `url` | 2 | u prefix (0 none, 1 `https://`, 2 `http://`, 3 `https://www.qrz.com/db/`, 4 `https://pota.app/#/park/`, 5 `https://sotl.as/summits/`, 6 project site, …), str rest | rest + 2 | `https://www.qrz.com/db/K2XYZ` → 8 B |
| 53 | `qr` | 2 | QR payload source. u kind (0 = encode the slot named next, 1 = literal str). Receiver-generated region, ~0 extra B | 2 B + | QR of the url slot |
| 54 | `image` | 2 | u kind, then u id/index for kinds 1–3 (library symbol, SYMDEF, IMAGE). Kind 4 carries b alg and a digest prefix (alg 1: first 8 SHA-256 bytes). Unknown alg: skip the bounded value, keep its bytes and render a placeholder. Wrong size for alg 1 is malformed | 2–10 B | logo = IMAGE chunk 0 |
| 55 | `bool` | 0 | 0 / 1 | 1 B | QRP yes |
| 56 | `count` | 0 | non-negative count (QNI, traffic, persons) | 1–2 B | QNI 17 |
| 57 | `percent` | 0 | 0–100 | 1 B | battery 80 |
| 58 | `volt` | 0 | volts × 10 | 1–2 B | 13.8 V |
| 59 | `bytes` | 2 | opaque bytes, shown as hex | len+1 | — |
| 60–63 | reserved core | | | | |

In §3.1, embedded `str` is the §2 tagged string except for calls and custom labels in keyed QSO rows, which use an unsigned byte count and raw UTF-8. In qsos2, mask bits follow the listed column order from bit 0. A call column is a byte-counted ASCII callsign. Unknown mask bits make the bounded slot opaque. NETCI carries a name only if bytes remain after flags. APRS overlays encode the ASCII overlay byte plus 2 as the table number. The six-character grid ordinal used in the eight-character formula excludes the offset 32400 (g6 = g·576 + sub).

**Type id ranges:**

- 1–63: core v1.
- 64–127: future core. Needs an ADR. It is sent with wc 3 until the receiver's library knows it.
- 128–191: third party, registered in `spec/registry.md`.
- 192–255: local and experimental. MUST NOT be sent to stations that were not told about it.
- 256 and up: reserved.

### 3.2 Fields (slots)

Ids 1–48 are **kept exactly**: same id, name and meaning. The keyed wire rules in §3.1 apply.

A value written in the keyed form (§4) costs **1 B of key** for slot ids 1–31 and **2 B** for 32–4095 and **3 B** for 4096–8191.

#### Existing slots 1–48

| id | name | type | id | name | type | id | name | type |
|---:|---|---|---:|---|---|---:|---|---|
| 1 | call | str | 17 | iota_ref | str | 33 | ant_text | str |
| 2 | name | str | 18 | satellite | str | 34 | qsos | qsos |
| 3 | qth | str | 19 | power_w | uint | 35 | max_el | uint |
| 4 | grid | grid | 20 | snr | snr | 36 | sat_mode | str |
| 5 | date | date | 21 | qsl_via | str | 37 | uplink | freq |
| 6 | utc | utc | 22 | greeting | str | 38 | downlink | freq |
| 7 | band | band | 23 | message | str | 39 | score | uint |
| 8 | mode | mode | 24 | event | str | 40 | qso_num | uint |
| 9 | rst_s | rst | 25 | venue | str | 41 | url | str |
| 10 | rst_r | rst | 26 | contest | str | 42 | sota_pts | uint |
| 11 | freq | freq | 27 | exch_s | str | 43 | elev_m | uint |
| 12 | their_call | str | 28 | exch_r | str | 44 | qsl_req | qslreq |
| 13 | their_grid | grid | 29 | dxcc | str | 45 | tagline | str |
| 14 | their_name | str | 30 | operator | str | 46 | club | str |
| 15 | park_ref | str | 31 | year | uint | 47 | heard | str |
| 16 | summit_ref | str | 32 | rig_text | str | 48 | pass_utc | utc |

**Typed twins.** Some old `str` slots (15, 16, 17, 27, 28, 29, 41) get **typed twins** below. Encoders SHOULD use the typed twin when the value parses exactly, and fall back to the old str slot otherwise. A receiver shows both under the same label.

#### New slots 49–199 (v1)

Example values are fictional.

| id | name | type | example | id | name | type | example |
|---:|---|---|---|---:|---|---|---|
| 49 | grid8 / my_loc_fine | grid | FM18ab42 | 125 | net_name | str | Riverbend Evening Net |
| 50 | latlon | latlon | 37.12345, −80.40000 | 126 | net_control | call | K2XYZ |
| 51 | their_latlon | latlon | | 127 | net_checkin | netci | N0CALL 1 T |
| 52 | state | place | VA | 128 | net_roster | qsos2 | rows: call, utc, traffic |
| 53 | county | place | VA-Riverbend | 129 | qni | count | 17 |
| 54 | dxcc_n | dxcc | 291 | 130 | qtc | count | 3 |
| 55 | their_dxcc_n | dxcc | | 131 | net_freq | freq | 146.520 |
| 56 | cq_zone | zone(CQ) | 5 | 132 | net_start | utc | 0100 |
| 57 | itu_zone | zone(ITU) | 8 | 133 | net_end | utc | 0130 |
| 58 | their_state | place | | 134 | net_type | enum | traffic / ragchew / training / ARES |
| 59 | their_county | place | | 135 | net_dow | enum | weekday |
| 60 | their_cq_zone | zone | | 136 | precedence | prec | P |
| 61 | country | place | | 137 | handling | hx | HXG |
| 62 | park | potaref | US-0000 | 138 | arl_text | arl | ARL FIFTY |
| 63 | park2…park8 (n-fer) | potaref ×7 (ids 63–69) | US-0001 | 139 | msg_number | uint | 42 |
| 70 | summit | sotaref | W4X/XX-001 | 140 | addressee | text | Alex Rivera, Riverbend VA |
| 71 | wwff | wwffref | KFF-0000 | 141 | form | form | ext 68 body |
| 72 | iota | iotaref | NA-000 | 142 | incident | text | Riverbend Flood Drill |
| 73 | other_ref | genref | ILLW US-0000 | 143 | ics_position | text | Comms Unit Leader |
| 74 | their_park | potaref | | 144 | tactical | str | SHELTER 2 |
| 75 | their_summit | sotaref | | 145 | persons | count | 12 |
| 76 | their_ref | genref | | 146 | triage_red/yellow/green/black (146–149) | count | 2 / 5 / 9 / 0 |
| 77 | activation_qsos | count | 14 | 150 | status | enum | open / closed / limited |
| 78 | p2p | bool | 1 | 151 | resource_need | text | water 200 L |
| 79 | hunter_count | count | | 152 | wx_event | wx_event | hail |
| 80 | serial_s | serial | 12 | 153 | hail_size | hail | quarter |
| 81 | serial_r | serial | 421 | 154 | temp_c | temp | −4.5 |
| 82 | section_s | section | VA | 155 | wind | wind | 25 kt / 270 |
| 83 | section_r | section | | 156 | pressure | pressure | 1013.2 |
| 84 | ss_s | ss_exch | 12 A 99 VA | 157 | precip_mm | precip | 12.7 |
| 85 | ss_r | ss_exch | | 158 | snow_cm | uint | |
| 86 | fd_s | fd_exch | 3A VA | 159 | visibility_m | uint | |
| 87 | fd_r | fd_exch | | 160 | damage | text | trees down on Rt 9 |
| 88 | cqww_s | cqww_exch | 59 05 | 161 | wx_time | datetime | 2026-11-28 1432Z |
| 89 | cqww_r | cqww_exch | | 162 | aprs_symbol | aprs_sym | `/>` |
| 90 | exch_s2 | gen_exch | 599 0012 | 163 | aprs_status | text | QRV 146.52 |
| 91 | exch_r2 | gen_exch | | 164 | course | course | 270 |
| 92 | contest_id | enum (contest table) | ARRL-FD | 165 | speed | speed | 72 |
| 93 | category | enum | 1-op low | 166 | altitude | alt | 1234 |
| 94 | claimed_score | uint | | 167 | battery | percent | 80 |
| 95 | multipliers | count | | 168 | supply_v | volt | 13.8 |
| 96 | log_rows | qsos2 | | 169 | beacon_s | uint | 600 |
| 97 | power | power | 5 W | 170 | path | str | WIDE1-1 |
| 98 | rig | equip | (code) | 171 | logo | image | IMAGE 0 |
| 99 | antenna | equip | (code) | 172 | photo | image | |
| 100 | antenna_height_m | uint | 10 | 173 | qr | qr | url |
| 101 | qrp | bool | | 174 | url2 | url | qrz.com/db/K2XYZ |
| 102 | snr_s | snr | −12 | 175 | note | text | free text |
| 103 | snr_r | snr | −15 | 176 | message2 | text | lexicon-coded message |
| 104 | utc_s / ft_slot | utc_s | 14:32:15 | 177 | greeting2 | text | |
| 105 | datetime | datetime | | 178 | sat_name | enum (satellite table) | |
| 106 | duration | duration | 90 | 179 | sat_pass_start/end (179–180) | utc | |
| 107 | date_end | date | | 181 | aos_az / los_az (181–182) | course | |
| 108 | freq_r | freq | | 183 | doppler_hz | s (via uint zig-zag) | |
| 109 | band_r | band | | 184 | event_name | text | Riverbend Hamfest |
| 110 | mode_r | mode | | 185 | checkpoint | str | CP 4 |
| 111 | qsl_via_call | call | | 186 | bib | uint | 1234 |
| 112 | qsl_route | enum (bureau / direct / LoTW / eQSL / QRZ / Club Log / POTA / none) | | 187 | eta | utc | |
| 113 | name_r / op_name | str | Alex | 188 | club_call | call | |
| 114 | age_or_year_lic | uint | | 189 | member_no | uint | ARRL / FISTS / SKCC no. |
| 115 | skcc / fists / naqcc no. | uint | | 190 | award | text | WAS 50/50 |
| 116 | qso_count | count | | 191 | station_desc | text | |
| 117 | worked_before | bool | | 192 | sked_time | datetime | |
| 118 | swl_report | text | | 193 | sked_freq | freq | |
| 119 | rx_equip | equip | | 194 | repeater | str | |
| 120 | sinpo | uint (5 digits) | 45444 | 195 | tone_hz | uint (×10) | 100.0 |
| 121 | heard_rst | rst | | 196 | grid_square_count | count | |
| 122 | their_power | power | | 197 | distance_km | uint | |
| 123 | their_rig | equip | | 198 | bearing | course | |
| 124 | their_ant | equip | | 199 | reserved | | |

**Slot id ranges:**

| range | use |
|---|---|
| 1–48 | alpha, frozen |
| 49–199 | v1 (this ADR) |
| 200–511 | v1.x core, added append-only by registry row and library version. Sent with wc 0/1/2 because the type is in the library that defines it |
| 512–4095 | future core. Encoders MUST use **wc 3 (typed escape)** so an older receiver still gets the type and length |
| 4096–8191 | local and experimental, wc 3 only |
| 8192 and up | reserved |

**ICS, radiogram and SKYWARN fields** are not given slot ids. Slot 141 `form` embeds the ext 68 form body, so the field ids, enums and the 612-entry NIMS RTLT list stay in dictionary 4 alone. Templates in the EmComm and weather families bind **form fields** as well as slots, using the binding name `form:<form_id>.<field_id>`. The hash-free binding is frozen to the existing core forms dictionary (4 v1). A later core version explicitly binds the full dictionary-file SHA-256 in both carriers. Reject a mismatch before selecting any labels. [Form binding and field grammar](../../spec/scribe-1.0.md#3261-revision-2-and-embedded-forms)

---

## 4. Self-delimiting payload (ext 67, flag bits 3–7)

This is a versioned successor in the **same** extension id 67. The flag bits select the new parts. The capability bit stays 131072 (advisory).

```
TPLREF = b flags
         [u pack_id]          bit2  template pack namespace (1 = master/bundled, default when omitted; ≥ 64 = namespace, §14.3)
         [u lib_version]      bit6  minimum required pack library version (§8), omitted for v1
         u template_id                (§5)
         [u style_id]         bit4  index in the template's style set; absent = default style
         [u theme_id]         bit0  global theme id; absent = the style's default theme
         [overrides]          bit1  u n, n × (b role, b r, b g, b b)   (unchanged)
         [switches]           bit5  u n, n × (u key, u value)          (§7)
         [hdr_ext]            bit7  u n, n × (u key, u len, bytes)     (§4.2)
         slots
slots (bit3 = 0, alpha)  = u n, n × (b slot_id, value-by-known-type)    unchanged, not skippable
slots (bit3 = 1, keyed)  = keyed_count n, n × (u key, value)   or short_list (§4.5)
     key = slot_id << 2 | wc
     wc 0: u value     wc 1: s value     wc 2: u len, len bytes
     wc 3: u type_id, u len, len bytes = u sem_ver + payload   (§14.6; sem_ver 0 = the v1 encoding)
```

**Encoder rules:**

- Registry-v1 encoders MUST set bit 3 on every payload they write. They MUST NOT emit the alpha (bit 3 = 0) slot form for any new or shipped card.
- They SHOULD omit default presentation options. Bit 6 MUST be clear for a card using only library-v1 objects. Otherwise set it and send the least library version containing every selected object/version, including fields, style, theme, switches and enum values. This is independent of the sender’s installed version. A reader accepts redundant explicit 1, treats zero as damaged, and applies §5.2 for a newer version. Key 6, if present, must agree with that minimum. Capability key 7 describes the station independently.
- Slot order is free. If a slot is duplicated, the last one wins (unchanged).
- A slot that repeats a typed value (for example `park2`) uses its own id.

**Receiver rules:**

1. If bits 3–7 are all 0, decode exactly as the alpha does. This keeps every alpha vector, as ADR 0010 requires.
2. If bit 3 is 1, first recognize a short-list selector (§4.5). Otherwise read the keyed count. Each ordinary field is skippable by class:
   - wc 0 and wc 1: read one varint.
   - wc 2: skip `len`.
   - wc 3: skip `len`.

   A known slot whose wc matches neither its registered class nor an allowed §3.1/§14.6 typed escape is treated as an unknown slot (display only), not as damage.
3. If bit 7 is set, unknown header keys are skipped by length.
4. A bit-3 = 0 payload with any of bits 4–7 set is damaged. Today's MUST-be-0 rule stays in force for unkeyed slots.

**Compatibility.**

- v1 encoders always use the keyed form, including when the template is a legacy alias 1–26. The option to keep sending alpha-form payloads was considered and rejected (§13 decision 1).
- v1 *receivers* still decode historical alpha payloads (bits 3–7 = 0) so stored pre-migration messages keep rendering. That satisfies ADR 0010 for bytes already sent; it is not a shipping format.
- Alpha *decoders* treat bits 3–7 as damaged. That is acceptable because this break happens before the first release, and every shipped artifact is rebuilt (§4.3).
- **Cost of keyed vs alpha:**
  - Slots 1–31: 0 B more (the 1-byte key replaces the 1-byte `b slot_id`).
  - Slots 32–48: +1 B.
  - `str` values: one byte-count prefix plus the UTF-8 bytes. The difference from alpha depends on its tagged length and STX1 savings.
  - `qsos`: +1–2 B for the length.

For slot 141 (type 41), an unknown record revision is an opaque slot. A known revision consumes its bounded slot body exactly. Preserve subsequent slots. For a wc 3 escape, the type semantic version precedes the same revision-prefixed record.

### 4.1 Unknown-slot display

For the ordinary card view, ADR 0052 controls malformed values and silently skipped fields. Known values omitted by the layout still use the extra-fields panel. The “display only” handling of unknown slots is confined to an explicitly opened source inspector, which can show their preserved bytes as follows. [Malformed-field decision](0052-malformed-card-fields.md)

- the label, if the slot is known;
- otherwise `slot #<id>` with the value decoded by its type, if the type is known (wc 3 carries it);
- otherwise the wire-class form: an integer, a signed integer, UTF-8 text if the bytes are valid UTF-8, or hex.

### 4.2 Header extension keys (bit 7)

| key | len | meaning |
|---:|---|---|
| 1 | u | **fallback template hint.** The closest template the sender knows is in library v1. SHOULD be sent with any template id ≥ 256 |
| 2 | u | **fallback style hint**, within the hint template |
| 3 | 9 | template object hash: `b alg` (1 = SHA-256, same id as HASH op 0xA9) + 8 B digest. Unknown alg is skipped by length and does not pin |
| 4 | 9 | style object hash (same form) |
| 5 | 9 | theme object hash (same form) |
| 6 | u | minimum library version needed to render as designed |
| 7 | 2–20 | **capability summary:** `u lib_version`, `u lib_caps` (§14.7). Omit for 0 B |
| 8–63 | | reserved core |
| 64–127 | | third party |
| 128+ | | local |

### 4.3 Required migration: rebuild all shipped TPLREF artifacts

Breaking the alpha encoders **must** rebuild everything we ship that carries a TPLREF payload. Leaving any sample, gallery card, vector or cost figure in the alpha slot form is a failed acceptance.

**Inventory (checked in, exhaustive).** A list of every shipped artifact that encodes or quotes a TPLREF payload, including at least:

- conformance vectors (`spec/starter/vectors.json` and any successor under `spec/library/`);
- cost tables (`spec/starter/COSTS.md` and any figure derived from them, including airtime in `web/model.js` examples);
- sample cards and gallery files (web gallery, documentation images, baked examples in the starter pack or the compiled library);
- preview and documentation payloads that embed slot bytes.

**Regenerate.** Every inventoried artifact is rewritten in the keyed form (flag bit 3 set) from the v1 reference encoder, using fictional example data only. Cost tables are recomputed from the new bytes. The compiled library is rebuilt under §7–§8 (compose at render time).

**Verify.** Rust and Python encoders produce identical bytes for every inventoried vector. A check fails the build if any inventoried file still uses the alpha slot encoding (bit 3 unset, or a slot list invalid for its bit-3 framing). Alias ids 1–26 still round-trip, but their *shipped* form is the keyed encoding (`keyed_alias_shipped`). Historical alpha decode is covered only by `alpha_alias_roundtrip`, which is a receiver test and is not a shipped sample.

**Acceptance criterion.** v1 is not accepted until inventory, regenerate and verify have all passed, and the inventory is checked in next to the vectors.

### 4.4 Compact slot group

**Hard byte budget.** Every template card with an alpha representation MUST fit within the complete alpha TPLREF payload size for the same values. The shipped examples MUST also fit their individual published alpha sizes at `8baf77d`. Measure from the flags byte through the final slot. Include keys, counts, escapes and length prefixes. CI fails on any overrun, missing template or missing budget. A saving on another card cannot offset a regression.

Under flag bit 3, the group uses slot 0, class 2 (key `02`). Its outer byte length lets an ordinary keyed reader skip it and resume at the next field. In grouped lists, slot 1 (station call) stays individually keyed. A keyed-only reader sees the ordinary fields outside a group. A compact reader needs only the frozen core layout to decode a group, even if it lacks the template. Historical alpha receivers still use the original compatibility rules in §4.

The group body starts with an unsigned LEB128 presence mask. Bit `i−1` denotes stable core slot `i`, for IDs 2 through 48. At least one bit must be present. Bit 0 and all bits above 47 must be clear. Present values follow in increasing slot-ID order. Using frozen IDs keeps the meaning independent of template or library revisions. Several shipped examples carry additional fields beyond the template's declared list.

- Unsigned and signed scalars retain their varints. Each ends at its terminating byte.
- Text uses STX1 only when its encoded body is shorter than UTF-8. A tagged length gives the stored byte count and coding bit, as in the core text codec. An individual keyed string outside the group keeps its raw UTF-8 encoding under §3.1.
- QSO slot 34 carries a byte count followed by the existing keyed row body. A custom enum, class mismatch or future slot stays individually keyed.
- Group only consecutive runs of eligible ascending fields. On an out-of-order or ineligible field, close the run and write that field individually. Select a group only if its complete keyed field is smaller than the run. Preserve the order of duplicates and prefer the ordinary encoding on a tie.

The checked-in vectors exercise Unicode, STX1, an unknown typed field followed by a known field, a duplicate, a sparse scalar and a custom enum. **Acceptance requires the hard budget check to pass for sparse cards as well as all shipped examples.** See the measurements in `spec/library/COMPACT-COSTS.md`.

### 4.5 Short tags and per-card selection

With bit 3 set, inspect the **first octet of the slot list**, after all optional header fields. An octet from `41` through `70` (hex, inclusive) selects a short list. Subtract `40` hex to obtain its field count (1–48). Read exactly that many one-byte tags and their values. The tag equals the frozen slot ID (1–48). The frozen layout is sufficient to read each field without the template. Preserve order and last-value-wins semantics.

| Short-tag type | Value after the tag |
|---|---|
| Unsigned or signed scalar | One unsigned or zigzag varint, respectively |
| String, including station call | Core tagged string, with STX1 when its body is shorter than raw UTF-8 |
| Band or mode | Unsigned index. Band 23 and mode 0 introduce a tagged string holding the custom label. These decode to the §3.1 typed escape for type 5 or 6, semantic version 0. |
| QSO table (tag 34) | Row count followed by that many rows of tagged call, UTC, band, mode, sent report and received report. The scalar and enum columns use the rules above. The count and column types delimit the table. |

All other initial octets begin a keyed count. In a TPLREF, plain and grouped writers encode counts 65–112 as two-octet ULEB128: first octet `n | 0x80`, second octet zero. All other counts use ordinary shortest ULEB128. For example, a short list of one field starts with `41`, while a keyed list of 65 starts with `c1 00`. Standalone keyed field-block vectors retain ordinary ULEB128 counts.

Short tags are a closed set. Use the short candidate only when every field has a supported tag, class and semantic version. Future slot IDs, unknown typed values and class mismatches travel with ordinary keys, including alongside compact groups. Readers then skip those fields by class or length and resume at the next field. Keyed-only readers of this unreleased draft have no deployed compatibility requirement. Alpha decoders follow the rebuild rule in §4.3.

For **each card**, writers MUST encode the plain keyed list, the canonical group candidate from §4.4 and the short list when eligible. Compare their complete byte lengths, including count framing, and emit the smallest. The header is identical for all candidates. On equal size prefer **plain keyed, then grouped, then short**. Plain fields expose each ID and class. A group keeps a length-delimited extension boundary. A short list requires the frozen tag table.

For an alpha-representable card, each distinct slot fits one tag. Its short list uses one count byte and the same scalar, tagged-text and row widths available to alpha. The unchanged header costs the same. This gives the encoder an alpha-sized candidate even for a lone high-numbered slot. The per-template CI ceilings and same-input comparisons in §4.4 also apply to sparse cards. Candidate bytes and tie cases are in `spec/library/short-tag-vectors.json`.

---

## 5. Templates = field schemas, grouped by family

A **template** declares:

- `id`, `name`, `family`;
- `fields`: slot ids and form-field bindings, each marked required or optional;
- `style_set`: the style namespace it uses;
- `default_style` and `default_theme`;
- `fallback`: a v1 template id, for templates added after v1;
- `version` and `hash`.

Templates whose field sets are compatible share a style set. A style declares the fields it lays out. Any template field the chosen style does not place goes to the extra-fields area.

### 5.1 Template id ranges

| range | use | on-air cost |
|---|---|---|
| 0 | invalid | |
| **1–26** | **legacy aliases**, frozen. Each one = (template, style), shown in §5.3 | 1 B |
| 27–255 | v1.x may append within the frozen family blocks below. Spare ids keep their block’s generic through every later assignment | 1 B to 127, then 2 B |
| 256–3071 | future schemas, **family f = id >> 8**, f = 1..11 | 2 B |
| 3072–12287 | future families 12–47 (reserved) | 2 B |
| 12288–16383 | local and experimental (family 48–63; family id taken from the hint) | 2 B |
| 16384 and up | reserved | 3 B |

**Families** (the same numbering is used for v1 blocks and future blocks):

| f | family | v1 block | future block | family generic (fallback target) |
|---:|---|---|---|---|
| 1 | QSL | 27–39 | 256–511 | 27 `qsl` |
| 2 | CQ / QSO | 40–59 | 512–767 | 40 `cq` |
| 3 | Portable (POTA/SOTA/WWFF/IOTA/other) | 60–79 | 768–1023 | 60 `activation` |
| 4 | Contest | 80–99 | 1024–1279 | 80 `contest-qso` |
| 5 | Nets | 100–119 | 1280–1535 | 100 `net-checkin` |
| 6 | EmComm / ICS | 120–159 | 1536–1791 | 120 `emcomm-message` |
| 7 | Weather | 160–179 | 1792–2047 | 160 `wx-report` |
| 8 | Events | 180–199 | 2048–2303 | 180 `event-card` |
| 9 | APRS / status | 200–214 | 2304–2559 | 200 `status` |
| 10 | Station | 215–229 | 2560–2815 | 215 `station` |
| 11 | Satellite | 230–239 | 2816–3071 | 230 `sat-qso` |
| — | global spares (open for append, frozen minimal fallback) | 240–255 | — | `minimal` |
| 0 | global minimal | — | — | 27 `qsl` with style `minimal` (the alpha `minimal-l`). For non-QSL data: a generic label/value card (style `kv`) |

### 5.2 Fallback algorithm (receiver)

The receiver **keeps all field data** at every step.

```
render(card):
  T = template_id
  if T unknown:
      T' = hdr hint(1) if present and known
           else generic of the frozen §5.1 block for 27 <= T <= 255
           else family_generic[T >> 8] if 256 <= T < 12288 and family known
           else MINIMAL                                  # 27 + style kv for non-QSL slots
      warn("library vN or newer"); fallback = true
  S = style_id in style_set(T)
  if T was replaced: use known hint style (key 2) only with the selected hint template, else its default style
  if S unknown or S does not fit T: S = default_style(T); warn
  H = theme_id; if H unknown: H = default_theme(S) or library default (2 modern); warn (quiet)
  unknown switch keys: ignore (quiet)
  place known fields; known unplaced slots and form fields -> "Extra fields" in received order
  skip bounded unknown fields silently; apply ADR 0052 at every malformed occurrence
  keep the original payload bytes; save/forward/reply re-emit them byte-for-byte
```

**Compatibility warning.** It shows in both apps, does not block, and appears once per card:

> "Sent with template library v{n}; shown with a default layout. Update the template library to see it as designed."

An unknown style or theme on its own gives a shorter note: "Shown with the default style/theme". The library-wide theme fallback, when the style's default theme is also unknown, is **theme 2, `modern`**. There is no theme named "simple" in the v1 catalog.

**Byte-exact round trip.**

- The stored message keeps the original ext 67 bytes.
- Edits made in a reply create a **new** payload. Forwarding re-sends the original.
- When an app update supplies the missing library object, the stored card can render as designed from its original bytes.

### 5.3 Mapping the 26 alpha "templates"

The alpha ids are frozen aliases. The style index in each row belongs to the shared set in §7.1. Encoders MAY keep sending alias ids, because they are the cheapest way to express those exact (template, style) pairs.

| alias | alpha name | → template | → style (in that template's set) |
|---:|---|---|---|
| 1 | classic-l | 27 qsl | 1 classic-landscape |
| 2 | classic-p | 27 qsl | 2 classic-portrait |
| 3 | classic-l-multi | 28 qsl-log (qsos table) | 1 classic-log-landscape |
| 4 | classic-l-nomap | 27 qsl | 1 classic-landscape + switch map=off (the only demotion) |
| 5 | minimal-l | 27 qsl | 3 minimal-landscape |
| 6 | minimal-p | 27 qsl | 4 minimal-portrait |
| 7 | contest-l | 80 contest-qso | 1 contest-landscape |
| 8 | contest-p | 80 contest-qso | 2 contest-portrait |
| 9 | pota-l | 61 pota-qso | 1 pota-landscape |
| 10 | pota-p | 61 pota-qso | 2 pota-portrait |
| 11 | pota-l-multi | 62 pota-log | 3 pota-log-landscape |
| 12 | sota-l | 63 sota-qso | 3 sota-landscape |
| 13 | sota-p | 63 sota-qso | 4 sota-portrait |
| 14 | dx-l | 27 qsl | 5 dx-landscape |
| 15 | dx-p | 27 qsl | 6 dx-portrait |
| 16 | dx-l-multi | 28 qsl-log | 2 dx-log-landscape |
| 17 | sat-l | 230 sat-qso | 1 sat-landscape |
| 18 | sat-p | 230 sat-qso | 2 sat-portrait |
| 19 | holiday-l | 27 qsl | 7 holiday-landscape (default theme 8 christmas) |
| 20 | holiday-p | 27 qsl | 8 holiday-portrait |
| 21 | swl-l | 30 swl-report | 11 swl-landscape |
| 22 | swl-p | 30 swl-report | 12 swl-portrait |
| 23 | ft8-l | 29 qsl-digital (snr fields, FT slot time) | 9 ft8-landscape |
| 24 | ft8-p | 29 qsl-digital | 10 ft8-portrait |
| 25 | eyeball-l | 181 eyeball | 1 eyeball-landscape |
| 26 | eyeball-p | 181 eyeball | 2 eyeball-portrait |

**How the split was decided:**

- **Different templates** (different field schemas):
  - multi cards, because a `qsos` table is required instead of a single QSO;
  - contest, because it has an exchange and serial;
  - ft8, because it has SNR fields and an FT slot time;
  - swl, because it is a reception report with no rst_r;
  - pota, sota, sat and eyeball.
- **Styles of `qsl`:** classic, minimal, dx and holiday.
- **Style sets:** `qsl`, `qsl-digital` and `swl-report` share the **QSL style set**. Each style declares its fields, so `ft8-landscape` works on `qsl` too and leaves snr in extras if the template does not have it. The `qsl-log`, `pota-log` and `contest-log` templates share the **LOG style set**.

---

## 6. v1 template catalog

No cap: this is the floor, and more templates are appended in v1.x. "Styles" lists the v1 style indices in the template's set; see §7.1 for the style catalog.

| id | template | family | key fields (beyond call / date / utc / band / mode / rst) | style set |
|---:|---|---|---|---|
| 27 | qsl | QSL | their_call, grid, their_grid, name, qth, power, rig, ant, qsl_req, greeting | QSL |
| 28 | qsl-log | QSL | qsos / qsos2 (multi-QSO), qsl_req | LOG |
| 29 | qsl-digital | QSL | snr_s, snr_r, ft_slot, freq | QSL |
| 30 | swl-report | QSL | heard, their_call, sinpo, rx_equip, freq | QSL |
| 31 | qsl-tnx | QSL | their_call, message (short thank-you, no report) | QSL |
| 32 | qsl-dx | QSL | dxcc_n, cq_zone, itu_zone, qsl_route, qsl_via_call | QSL |
| 33 | qsl-award | QSL | award, member_no, qso_count | QSL |
| 34 | qsl-club | QSL | club, club_call, member_no | QSL |
| 35 | qsl-greeting | QSL | greeting2, message2 (holiday / anniversary) | QSL |
| 36 | qsl-mobile | QSL | latlon, county, state, course | QSL |
| 37 | qsl-repeater | QSL | repeater, tone_hz, freq | QSL |
| 38 | qsl-meshtastic/lora | QSL | snr, node id (str), hops (uint) | QSL |
| 39 | (spare QSL v1) | | | |
| 40 | cq | CQ/QSO | call, grid, freq, mode, message | CQ |
| 41 | cq-dx | CQ/QSO | cq_zone, "DX only", listening freq_r | CQ |
| 42 | cq-pota | CQ/QSO | park, freq | CQ |
| 43 | cq-sota | CQ/QSO | summit, freq | CQ |
| 44 | cq-contest | CQ/QSO | contest_id, exch_s2 | CQ |
| 45 | cq-net | CQ/QSO | net_name, net_freq, net_start | CQ |
| 46 | qso-exchange | CQ/QSO | their_call, rst, name, qth, grid (ragchew opener) | QSO |
| 47 | signal-report | CQ/QSO | rst_s / snr_s, freq, note | QSO |
| 48 | sked-request | CQ/QSO | sked_time, sked_freq, mode, note | QSO |
| 49 | sked-confirm | CQ/QSO | sked_time, sked_freq | QSO |
| 50 | station-info-exchange | CQ/QSO | rig, antenna, power, antenna_height_m | QSO |
| 51 | 73-closing | CQ/QSO | message2, qsl_req | QSO |
| 52 | qrz?-reply / call-back | CQ/QSO | their_call, freq | QSO |
| 53 | qsy | CQ/QSO | freq_r, mode_r, utc | QSO |
| 54 | test / beacon | CQ/QSO | grid, power, freq, beacon_s | QSO |
| 55–59 | (spare CQ/QSO v1) | | | |
| 60 | activation | Portable | other_ref (genref), activation_qsos (family generic) | PORTABLE |
| 61 | pota-qso | Portable | park, park2–8 (n-fer), their_park, p2p | PORTABLE |
| 62 | pota-log | Portable | park, log_rows | LOG |
| 63 | sota-qso | Portable | summit, sota_pts, elev_m, their_summit (S2S) | PORTABLE |
| 64 | sota-log | Portable | summit, log_rows | LOG |
| 65 | wwff-qso | Portable | wwff, their_ref | PORTABLE |
| 66 | iota-qso | Portable | iota, dxcc_n | PORTABLE |
| 67 | lighthouse / castle / bunker (genref) | Portable | other_ref | PORTABLE |
| 68 | activation-alert (planned) | Portable | ref, date, utc, freq, mode | PORTABLE |
| 69 | activation-spot | Portable | ref, freq, mode, utc, snr | PORTABLE |
| 70 | activation-summary | Portable | ref, activation_qsos, hunter_count, duration | PORTABLE |
| 71 | hunter / chaser card | Portable | their_ref, qso_count | PORTABLE |
| 72 | county-hunter | Portable | county, state, latlon | PORTABLE |
| 73 | rover (grid activation) | Portable | grid, grid8, grid_square_count | PORTABLE |
| 74–79 | (spare portable v1) | | | |
| 80 | contest-qso | Contest | contest_id, exch_s2 / exch_r2, serial | CONTEST |
| 81 | contest-log | Contest | log_rows, claimed_score, multipliers | LOG |
| 82 | field-day | Contest | fd_s / fd_r | CONTEST |
| 83 | winter-field-day | Contest | fd_s / fd_r (H/I/O/M classes) | CONTEST |
| 84 | sweepstakes | Contest | ss_s / ss_r | CONTEST |
| 85 | cqww | Contest | cqww_s / cqww_r | CONTEST |
| 86 | serial-contest (generic) | Contest | serial_s, serial_r | CONTEST |
| 87 | state-qso-party | Contest | county, state, serial | CONTEST |
| 88 | name-state sprint (NAQP-style) | Contest | name, state | CONTEST |
| 89 | vhf-contest (grid) | Contest | grid, their_grid, distance_km | CONTEST |
| 90 | contest-score / certificate | Contest | claimed_score, category, multipliers | CONTEST |
| 91–99 | (spare contest v1) | | | |
| 100 | net-checkin | Nets | net_checkin, net_name | NET |
| 101 | net-roster | Nets | net_roster, qni, qtc | NET |
| 102 | net-preamble | Nets | net_name, net_control, net_freq, net_start, note | NET |
| 103 | net-traffic-list | Nets | qtc, rows of precedence + addressee | NET |
| 104 | net-schedule | Nets | net_name, net_dow, net_start, net_freq | NET |
| 105 | net-report (summary) | Nets | qni, qtc, duration, net_control | NET |
| 106 | net-relay | Nets | net_checkin, relay call | NET |
| 107–119 | (spare nets v1) | | | |
| 120 | emcomm-message (generic) | EmComm | form (any ext 68 form) | FORM |
| 121 | ics-213 | EmComm | form:1 | FORM |
| 122 | ics-213-reply | EmComm | form:1 (reply block) | FORM |
| 123 | ics-214 | EmComm | form:2 | FORM |
| 124 | ics-205 | EmComm | form:3 | FORM |
| 125 | ics-205a | EmComm | form:4 | FORM |
| 126 | ics-206 | EmComm | form:5 | FORM |
| 127 | ics-211 | EmComm | form:6 | FORM |
| 128 | ics-309 | EmComm | form:7 | FORM |
| 129 | ics-201 | EmComm | form:8 | FORM |
| 130 | radiogram | EmComm | form:9 | FORM |
| 131 | welfare-message | EmComm | form:9 preset (precedence W, ARL texts) | FORM |
| 132 | shelter-status | EmComm | tactical, persons, status, resource_need | EMCOMM |
| 133 | resource-request | EmComm | resource_need, incident, ics_position (future form 213RR) | EMCOMM |
| 134 | sitrep | EmComm | incident, status, damage, latlon | EMCOMM |
| 135 | triage-tally | EmComm | triage_red / yellow / green / black | EMCOMM |
| 136 | tactical-assignment | EmComm | tactical, call, ics_position, freq | EMCOMM |
| 137 | road / infrastructure status | EmComm | status, latlon, damage | EMCOMM |
| 138 | station-status (EmComm) | EmComm | battery, supply_v, status | EMCOMM |
| 139–159 | (spare EmComm v1) | | | |
| 160 | wx-report (generic) | Weather | wx_event, wx_time, latlon, note | WX |
| 161 | skywarn | Weather | form:10 | FORM |
| 162 | skywarn-compact | Weather | wx_event, hail_size, wind, latlon | WX |
| 163 | wx-observation | Weather | temp_c, wind, pressure, precip_mm | WX |
| 164 | precip-report | Weather | precip_mm, snow_cm, wx_time | WX |
| 165 | storm-damage | Weather | damage, latlon, photo | WX |
| 166 | hurricane-net report | Weather | wind, pressure, damage | WX |
| 167–179 | (spare weather v1) | | | |
| 180 | event-card | Events | event_name, venue, date | EVENT |
| 181 | eyeball | Events | event, venue, their_call | EVENT |
| 182 | hamfest | Events | event_name, venue, club | EVENT |
| 183 | special-event station | Events | event_name, date, date_end, qsl_req | EVENT |
| 184 | public-service checkpoint | Events | checkpoint, bib, utc, status | EVENT |
| 185 | participant-tracking | Events | bib, checkpoint, eta, latlon | EVENT |
| 186 | club-meeting | Events | club, venue, datetime | EVENT |
| 187–199 | (spare events v1) | | | |
| 200 | status | APRS/status | aprs_status, latlon | STATUS |
| 201 | aprs-position | APRS/status | aprs_symbol, latlon, course, speed, altitude | STATUS |
| 202 | aprs-message | APRS/status | their_call, message2 | STATUS |
| 203 | beacon-status | APRS/status | battery, supply_v, beacon_s | STATUS |
| 204 | i-am-ok / check-in status | APRS/status | status, latlon, note | STATUS |
| 205–214 | (spare APRS v1) | | | |
| 215 | station | Station | call, name, qth, grid, rig, antenna, power, logo, url2 | STATION |
| 216 | station-card (business card) | Station | call, name, club, url2, qr | STATION |
| 217 | shack / equipment list | Station | rig, antenna, equip list (ext 65) | STATION |
| 218 | operator-bio | Station | name, age_or_year_lic, note, photo | STATION |
| 219–229 | (spare station v1) | | | |
| 230 | sat-qso | Satellite | satellite / sat_name, sat_mode, uplink, downlink, max_el | SAT |
| 231 | sat-pass-plan | Satellite | sat_name, sat_pass_start / end, aos_az, los_az, max_el | SAT |
| 232 | sat-log | Satellite | log_rows, sat_name | LOG |
| 233 | iss / sstv-receipt | Satellite | sat_name, utc, photo | SAT |
| 234–239 | (spare satellite v1) | | | |

That is **about 105 v1 templates**, plus the 26 aliases.

**Implementation TODO:** freeze the exact required and optional field list per template in `spec/library/templates-v1.json`.

---

## 7. Styles, themes and switches

### 7.1 Style registry (per style set)

A **style** declares:

- `set`, `index`, `name`;
- `orientation` (L, P or square), page size (L 640×408, P 408×640);
- `fits`: the template ids it supports, or "any template in the set";
- `places`: the slot and form-field bindings, with blocks and regions;
- dynamic regions (map, QR, logo, equip) and their switch defaults;
- `default_theme`, `version`, `hash`.

Layouts paint only with **theme role slots** (palette 16–27) and template shades (28–47), so any theme applies at render time.

**Style index space per set:**

- 0 (or absent): the template's default style, 0 B.
- 1–127: 1 B.
- 128–16383: 2 B. This gives personal sets hundreds of styles.
- 12288–16383: local and experimental, requiring hash key 4 (§14.3).

**v1 style sets** (indices 1–n). L and P are separate styles.

| set | v1 styles |
|---|---|
| QSL | 1 classic-L, 2 classic-P, 3 minimal-L, 4 minimal-P, 5 dx-L, 6 dx-P, 7 holiday-L, 8 holiday-P, 9 ft8-L, 10 ft8-P, 11 swl-L, 12 swl-P, 13 postcard-L, 14 ticket-L, 15 badge-P, 16 photo-L (photo region), 17 logo-hero-L, 18 big-call-L, 19 map-hero-L, 20 retro-QSL-L, 21 vintage-P, 22 split-L, 23 compact-text (slow HF; no map / QR), 24 square, 25 kv (label/value fallback) |
| LOG | 1 classic-log-L, 2 dx-log-L, 3 pota-log-L, 4 log-P, 5 log-compact, 6 contest-log-L, 7 sat-log-L |
| CQ | 1 cq-L, 2 cq-P, 3 cq-banner, 4 cq-compact |
| QSO | 1 exchange-L, 2 exchange-P, 3 compact, 4 report-card |
| PORTABLE | 1 pota-L, 2 pota-P, 3 sota-L, 4 sota-P, 5 wwff-L, 6 iota-L, 7 summit-profile-L (elevation), 8 trail-map-L, 9 alert-P, 10 spot-compact, 11 summary-L |
| CONTEST | 1 contest-L, 2 contest-P, 3 fd-L, 4 ss-L, 5 certificate-L, 6 compact |
| NET | 1 checkin-compact, 2 roster-P, 3 preamble-P, 4 report-L |
| FORM | 1 form-official (block for block, as §32.6 draws it), 2 form-compact (filled fields only) |
| EMCOMM | 1 status-board-L, 2 compact-P |
| WX | 1 wx-L, 2 wx-compact, 3 wx-map-L |
| EVENT | 1 eyeball-L, 2 eyeball-P, 3 event-L, 4 checkpoint-compact |
| STATUS | 1 status-L, 2 position-map-L, 3 compact |
| STATION | 1 station-L, 2 business-card, 3 shack-P, 4 bio-P |
| SAT | 1 sat-L, 2 sat-P, 3 pass-plan-L |

**Rules for styles:**

- Formal templates keep only the FORM set's two styles.
- `form-official` is mandatory for every form template.
- Every set has a `compact` or `kv` style that is safe for slow paths. The picker shows its bytes and airtime per mode (`web/model.js`).

### 7.2 Theme registry (global)

**Theme ids:**

| id | use |
|---|---|
| 0 / absent | the style's default theme |
| 1–14 | alpha themes, kept: 1 parchment, 2 modern, 3 dark, 4 contrast, 5 retro, 6 tactical, 7 nautical, 8 christmas, 9 winter, 10 mono, 11 print, 12 blueprint, 13 sunset, 14 park |
| 15–127 | v1 and v1.x themes (1 B). Proposed v1 additions: 15 forest, 16 desert, 17 ocean, 18 alpine, 19 night-ops (red-on-black, dark-adapted), 20 high-vis (EmComm), 21 grayscale-eink, 22 newsprint, 23 neon, 24 pastel, 25 halloween, 26 independence, 27 spring, 28 autumn, 29 field-day, 30 club-classic, 31 sat-space, 32 weather-alert |
| 128–12287 | future core (2 B) |
| 12288–16383 | local and experimental, requiring hash key 5 (§14.3) |

A theme defines:

- the 12 roles (bg, paper, ink, muted, accent, accent2, head, headink, line, panel, hilite, shade);
- fonts and type style;
- frame and border, ornament, background, accent shape.

### 7.3 Switches (T2)

Switches are encoded as bit 5: `u n` followed by `n × (u key, u value)`. A switch costs **2 B** (3 B for values ≥ 128), plus **1 B once** for the count.

Unknown keys are ignored. Values are clamped to the range the style declares.

| key | switch | layer | values |
|---:|---|---|---|
| 1 | border | theme | 0 theme default, 1 none, 2 thin, 3 double, 4 ribbon, 5 tab, 6 bar, 7 stripe, 8 slash, 9 outline … |
| 2 | ornament | theme | 0 default, 1 none, 2 corners, 3 flourish, 4 seasonal … |
| 3 | accent shape | theme | 0 default, 1 none, 2 ribbon, 3 tab, 4 bar, 5 slash, 6 underline |
| 4 | type style | theme | 0 default, 1 serif, 2 sans, 3 mono, 4 Hershey stroke, 5 condensed |
| 5 | background | theme | 0 default, 1 plain, 2 texture, 3 gradient, 4 pattern |
| 6 | map | style | 0 style default, 1 off, 2 on, 3 inset, 4 full-bleed |
| 7 | logo region | style | 0 default, 1 off, 2 top-left, 3 top-right, 4 bottom-left, 5 bottom-right, 6 watermark |
| 8 | QR region | style | 0 default, 1 off, 2 on |
| 9 | equipment block | style | 0 default, 1 off, 2 on |
| 10 | density | style | 0 normal, 1 compact, 2 large type (accessibility) |
| 11 | unit system | render | 0 default (0 B when omitted), 1 SI, 2 US customary. Display only; wire values stay as encoded (°C, m, km/h, mm, W, hPa) |
| 12 | date format | render | 0 default (0 B when omitted), 1 ISO YYYY-MM-DD, 2 DMY, 3 MDY. Display only; wire stays days-since-2020 |
| 13–63 | reserved core | | |
| 64–127 | third party | | |
| 128+ | local | | |

The **palette override** keeps the alpha form (bit 1): the first override costs 5 B and each further one costs 4 B.

### 7.4 On-air cost: template + style + theme + switches + fields

**Example card:** a QSL from W1QTH to WA4XAB, 2026-11-28 1432Z, 20m SSB, 59/57, FN31.

| part | bytes |
|---|---:|
| flags | 1 |
| template 27 `qsl` | 1 |
| style (default) / theme (default) | 0 / 0 |
| fields: call 7, their_call 8, date 3, utc 3, band 2, mode 2, rst_s 3, rst_r 3, grid 3, slot count 1 | 35 |
| **payload, default look** | **37** |
| + style 13 postcard-L | +1 |
| + theme 7 nautical | +1 |
| + switches (map off, logo top-right) | +5 |
| + one palette override | +5 |
| **payload, fully customised** | **49** |
| same card via alias 1 (classic-l) in alpha form | 37 (no style byte) |
| x chunk header (tag + ext + len) | +3–4 |

**Future template example:** a template with id ≥ 256 plus a fallback hint adds:

- +1 B for the extra id byte;
- +1 B for the header-extension flag (the count);
- +3 B for the hint (key, len, u);

for about +5 B in total.

All of these fit in a single Rattlegram FM frame group well under the 77 B / 1.62 s step.

---

## 8. Library versioning and hashing

Every alpha app ships its complete library and unsigned inventory. References in this section to a signed master or hot-loading apply only to later app releases with pinned keys (§8.1).

- **Library** = templates, styles, themes, slot and type registry, and enum tables. A complete copy is bundled with every app, and later versions can be hot-loaded without an app upgrade (§8.1).
  - Template namespace `pack_id = 1` is the master. Stream library id 1 continues to select Hershey fonts. These registries are independent. The pack carries `lib_version` (u, starting at 1 for registry v1) and is **append-only**.
  - New ids get a new version. Nothing is ever renumbered or removed, and `tools/build_starter.py --check` is extended to cover templates, styles and themes.
  - A changed design of an existing style or theme is a **new object version**. Same id, new hash. The old version stays in the library so stored cards re-render the same way. Cards may pin it by sending hash key 4/5 (§4.2).
- The v1 baseline manifest indexes the objects actually shipped on main. Legacy aliases refer to the compiled SBTP file as one distribution asset. Independent composed styles enter the next published distribution. For baseline JSON objects, canonical bytes are UTF-8, keys sorted by Unicode scalar, no whitespace, standard JSON string escapes (non-ASCII literal), finite decimal numbers in plain notation without insignificant fractional zeroes, and zero rendered as 0. The file digest covers exact repository bytes. Each baseline template alias records its frozen family and corresponding generic fallback. The inventory checker recomputes each object and file hash. The alpha inventory derives its provenance from the installed app release. It has no detached signature or `keys` member. For the bundled enum tables the object IDs are 1 bands, 2 modes, 3 qsl_req. Their canonical definitions include the numeric id, name and ordered values.
- **Master reference.** The GitHub repository **`mattdrum/Scribe`** is the master (ADR 0008 publishing authority). The signed library manifest is published from that repo. **Matthew holds the project signing key.** Apps treat only a manifest signed by that key as master. A third-party or unsigned manifest is never master.
- **Object hash:** digest of the canonical compiled object, prefixed by an **algorithm id** (§14.1). Algorithm 1 is SHA-256 (the same id as HASH op 0xA9 / ADR 0004). Canonical means sorted-key JSON (UTF-8, no whitespace) for definitions, plus the compiled `T` bytes for styles.
  - The manifest lists `alg` and the full digest per object.
  - In header pins and OTA REQUEST/OFFER, algorithm 1 uses the first **8 B** of the SHA-256 digest after the `b alg` byte.
- **Manifest:** `spec/library/manifest-v{n}.json`. It lists every object with id, version, hash, family/set and fallback. The alpha omits the detached signature and the `keys` member. The registry records the inventory hash. A later signed master manifest requires `manifest-v{n}.json.sig` and the complete §14.2 key section.
- **Compiled library:** `library-v{n}.sbtl`, containing one record per template, style and theme (composed at render time), together with dictionary 4 (forms).
  - Size: alpha 364 baked chunks (about 17.8 KB) → roughly 26 styles + 14 themes. The estimate is under 8 KB for the alpha content; **TODO: measure and report during implementation**.
  - Dictionary id 7 remains starter. Version 1 names the published JSON/SBTP pair. The first composed distribution takes dictionary version 2 when its bytes are published. Dictionary distribution version and the template library version on a card advance independently.

### 8.1 Library updates

**Alpha policy — unsigned, app-bundled only.** The installed app release supplies the manifest and every template-library object, including starter dictionary 7 and its compiled companion. Check declared sizes and hashes against the bundled inventory. A new app release is the only way to update this library. An alpha reader MUST refuse independent manifests and objects from HTTPS, local imports, existing update caches and ext 69, even if the bytes match a bundled hash, a card pins the object, the operator confirms, or the input includes keys and a valid signature. Refusal creates no library or provisional cache entry and changes no trust or rendering state. Preserve the card, apply §5.2 for missing content and continue after the ancillary chunk.

**Later releases with pinned keys.** The following acquisition, hot-load and rollback rules apply once an app update has provisioned both trusted public keys and supports signed updates. The app selects this policy from its installed release. A received manifest or object cannot enable it.

1. **Online:** the app checks the master on `mattdrum/Scribe` (the signed manifest published from the repo). If a newer library version, or newer hashes for templates, styles or themes, is on the master, it shows a non-blocking **nag alert** ("Template library v{n} is available. Update now?"). After the operator confirms, the app fetches the objects, verifies them, and hot-loads them.
2. **Off-grid:** OTA request and reply (§9). Same verification, then the same hot-load.
3. **Verification (both paths):** For a master object, the full digest, size and scoped identity must match the trusted manifest. Apply the channel’s signature rules as well. An ext 69 reply needs the authorized signature over §9’s transcript to enter the master cache. Use the corresponding endorsed key and namespace binding for a delegated object.
4. **Unsigned or unverified objects** are cached as *unverified, local only*. They are shown with a banner and are never forwarded as authoritative library content. A bad signature is discarded.

**Hot-load.** A verified object is added to the local library immediately. It becomes available in the picker and is used to re-render stored cards that need it. The app binary does not change. Hot-load applies to templates, styles, themes, and enum tables the existing decoder already understands. New slot types or wire encodings that need decoder code still require an app update; a hot-load never changes the decoder.

**Version pinning.**

- A card may carry object hashes (header keys 3/4/5) and a minimum library version (key 6).
- When rendering a pinned card, use the exact hashed object version if it is in the local library (bundled or previously hot-loaded). If it is missing, apply the fallback in §5.2 and offer to fetch that version (from the master when online, or by OTA).
- Unpinned cards use the newest *verified* version of that id.

**Rollback.**

- The library bundled with the running app is the **floor** and cannot be removed.
- Each successfully verified hot-load is kept as a named library version (append-only).
- The operator can roll back the current library to any previously verified version, including the bundled floor. Rollback does not delete received card bytes.
- Pinned cards still resolve to their pinned hashes, because older object versions are not deleted.
- A later signed manifest may mark an object version as **deprecated** or **withdrawn** (§14.2, §14.4). The app then stops using a withdrawn object for new cards, warns (and nags if that version is current), and falls back for unpinned cards, but still uses a cached copy to render stored and pinned cards. Stored card bytes are never deleted.

**Acceptance for shipping the update implementation.** Exercise the following before enabling acquisition: the nag appears when the master is newer; a signed template, style or theme hot-loads without reinstalling the app and the stored card re-renders; an unsigned object is cached only as local and is never forwarded as authoritative; a card that pins hash key 4 still renders the old style after a newer version of that style id is hot-loaded; the operator can roll back to the bundled floor; an off-grid OTA fetch of a verified object re-renders the stored card.

---

## 9. OTA template request and reply

The [normative ext 69 revision 1 grammar](../../spec/library/ota-v1.md) freezes all five kinds, per-selector presence flags, digest lengths, signed bytes and unknown handling. An ancillary reader can skip the entire chunk. The wire and known-answer vectors are alpha requirements. Alpha readers skip the ancillary message and refuse its objects. Acquisition, caching and operator-confirmed exchanges require a later release with pinned keys (§8.1).

---

## 10. Conformance vectors

Historical vectors stay at their published paths. The freeze fixtures in `spec/library/freeze/` give literal bytes and expected interpretations for independent readers. Rust and Python must match.

| vector | proves |
|---|---|
| `alpha_alias_roundtrip` (all 26 alias ids, bits 3–7 = 0) | historical alpha bytes still decode and map to the same (template, style). Receiver-only; not a shipped sample |
| `keyed_alias_shipped` (all 26 alias ids, bit 3 set) | the shipped form of every alias is the keyed encoding; Rust and Python match |
| `keyed_slots_basic` | bit 3 keyed form for the 37 B example (§7.4) |
| `slot_type_<name>` × 59 (types 1–59) | encode and decode of every type. Edge cases: grid 4/6/8, rst dB, freq 4 B, snr negative, latlon at the dateline, potaref 5-digit, ss_exch, qsos2 mask, netci flags, wind gust, aprs_sym overlay, url prefix, image kinds, text literal and lexicon |
| `slot_typed_twin` | `park_ref` str and `park` potaref show under one label |
| `unknown_slot_skip_wc0/1/2/3` | a receiver skips unknown slots of each wire class, renders the rest, and preserves the bytes for source inspection |
| `slot_wc_mismatch` | an unsupported wire class for a known slot is skipped silently when bounded |
| `future_template_family` (id 777 → family 3) | falls back to generic 60 `activation`, keeps all fields, shows the warning |
| `future_template_hint` (id 777 + hint 61) | the hint is used in preference to the family generic |
| `future_template_unknown_family` (id 5000) | falls back to `minimal` / `kv` |
| `unknown_style` | falls back to the template's default style, with a short note |
| `unknown_theme` | falls back to the style default theme, then to theme 2 `modern` |
| `unknown_switch_ignore` | key 99 is ignored and the other switches apply |
| `unknown_header_ext_skip` | header key 50 is skipped by length |
| `bits_4_7_without_bit3` | flagged as damaged |
| `byte_exact_roundtrip` | decode → store → re-encode/forward gives identical bytes for every vector above, including unknown parts |
| `style_theme_compose` | template 27 + style 13 + theme 7 renders the same pixels as the reference raster (hash of the PNG) |
| `form_slot_ics213` | slot 141 carries an ext 68 ICS 213 body. Byte-identical to the §32.6 `ics213_form` sample fields |
| `ota_request_theme` / `ota_request_style` / `ota_request_template` | the v1 request formats |
| `ota_reply_verified` / `ota_reply_unsigned` / `ota_reply_bad_hash` / `ota_reply_bad_sig` | later keyed releases: verified, unverified local only (never forwarded as authoritative), rejected, rejected |
| `ota_nothave`, `ota_offer` | negative reply and announcement |
| [`alpha_app_bundled_only`](../../conformance/freeze/alpha-library.json) | an unsigned app bundle supplies the library. Independent manifests, hot-loaded objects, cached packs and OTA replies are refused before installation, including provisional installation. |
| `ota_ui_confirm_no_auto` | request and reply wait for the operator; a PARTS `FETCH` alone does not transmit |
| `library_manifest_append_only` | `--check` fails on a renumber, a removal or a changed hash without a version bump |
| `library_nag_when_master_newer` | when online, a newer signed manifest on `mattdrum/Scribe` produces the nag alert |
| `library_hotload_verified` | a signed template, style or theme hot-loads without an app upgrade and the stored card re-renders |
| `library_hotload_unsigned_not_authoritative` | an unsigned object is cached as local only and is not forwarded as library content |
| `library_pin_style_hash` | a card that pins hash key 4 still renders that style version after a newer version of the same id is hot-loaded |
| `library_rollback_to_floor` | the operator can roll back to the bundled library; received card bytes are kept |
| `migration_inventory_regenerate_verify` | every inventoried shipped artifact is in the keyed form; cost tables match the new bytes; no shipped file uses the alpha slot encoding |
| `hash_alg_id1` | manifest, OTA and header pins carry `b alg`; alg 1 is SHA-256 / Ed25519 (HASH 0xA9, SIG 0xAA, ADR 0004) |
| `hash_alg_unknown` | an unknown alg id does not verify; a header pin with an unknown alg is skipped by length |
| `key_rollover_signed_by_old` | a rollover manifest signed by the old primary is accepted and the new primary is trusted afterwards |
| `key_revocation_list` | a signature from a key on the master revocation list is rejected |
| `withdrawn_object_warn` | a withdrawn template leaves the picker; a stored card still renders with a warning; bytes are not deleted |
| `deprecated_object_renders` | a deprecated template still renders and may be sent; the picker marks it; its id is never reused |
| `namespace_local_only` | an unregistered third-party pack_id does not collide with a master id, is local-only, and follows the §5.2 fallback |
| `namespace_endorsed` | a club/ARES/sponsor object signed by a master-endorsed delegated key is namespace-verified, not master |
| `switch_units_date_default_0B` | omitting switches 11 and 12 adds 0 B |
| `switch_units_date_render` | unit-system and date-format switches change display only; wire values are unchanged |
| `utf8_cyrillic_roundtrip` | a Cyrillic name/text field stores and forwards valid UTF-8; missing glyphs use a fallback font, not a replacement in the stored bytes |
| `callsign_charset` | type `call` uppercases A–Z and rejects characters outside A–Z 0–9 `/` |
| `slot_semver_0_unchanged` | sem_ver 0 matches the v1 type encodings; wc 0/1/2 carry no extra byte |
| `slot_semver_unknown_skip` | an unknown sem_ver on wc 3 is skipped silently and kept for a byte-exact round trip |
| `capability_header` | header key 7 carries `lib_version` + `lib_caps` and is skipped by an older reader that does not know the key |
| `capability_beacon` | ext 69 kind 4 encodes and decodes in a few bytes |

---

## 11. Consequences

**Positive:**

- The field data is the message. Style and theme can change freely without breaking older receivers, and the data is never lost.
- Hundreds of styles and themes are possible at 0–2 B each. The library grows additively instead of multiplicatively.
- An unknown slot, template, style or switch always degrades gracefully. Round trips are byte-exact.
- The v1 registry covers QSL, contest, portable, nets, EmComm, weather, APRS, station and satellite traffic up front. ICS and radiogram reuse ext 68 with no duplication.
- The OTA wire grammar is part of v1 for off-grid and EmComm use, with operator confirmation and no auto-transmit.
- Alpha templates, styles and themes update with the app. In a later keyed release, a verified hot-load can re-render stored cards.

**Negative:**

- Alpha decoders reject the new flag bits. That is acceptable before release, provided the §4.3 migration has rebuilt every shipped artifact. Only pre-migration builds would reject v1 cards, and those builds are not a release.
- Slots 32–48 and all new slots cost +1 B of key. Future template ids cost +1 B.
- The registry is large, so the editors need pickers for typed fields. Implementation includes the editor UI, the OTA UI, and the library-update nag.
- There are two ways to *name* the alpha cards (alias or template + style). Encoders must prefer the cheaper one deterministically, so the vectors pin this. Both are sent in the keyed form.

## 12. Alternatives considered

1. **Keep one combined template id (alpha model) and add ids.** Rejected: ids and compiled size multiply (templates × themes × layouts), and there is no way to swap a layout without changing the data.
2. **New extension id for v2 instead of flag bits.** Rejected: it would duplicate ext 67 semantics and capability bits. The flag bits were reserved for exactly this.
3. **Always send the type id with every slot (full TLV).** Rejected: it costs +1–2 B per slot on every card. Using the wire class plus a typed escape only for future slots gives the same skippability for almost nothing.
4. **A global style id space** (styles not scoped to sets). Rejected: popular sets would need 2-byte ids sooner. Scoping keeps the hot styles at 1 B, and shared sets avoid duplicating layouts.
5. **Optional template packs.** Rejected by Matthew (T.3.3): the library is always bundled.
6. **Receiver fetches over the internet only.** Rejected for EmComm and field use. The wire format is assigned in v1, opt-in and operator-confirmed, alongside the GitHub master path when online.
7. **Duplicating ICS and radiogram fields as slots.** Rejected: the forms dictionary (ext 68) is already the source of truth.
8. **New templates only in an app-store release.** Rejected: Matthew requires library updates without a full software upgrade, provided the objects come from the master and verify against the project key.
9. **Keep sending alpha-form payloads until the first release.** Rejected: encoders break now, and every shipped artifact is rebuilt in the keyed form (§4.3, §13 decision 1).

## 13. Decisions (Matthew, Dec 3 2026)

Recorded 3 December 2026, America/New_York. On December 6 Matthew assigned the acquisition behavior in decisions 3, 4 and 6 to a later release with pinned keys. Alpha admission follows §8.1. The V1 formats in §§9 and 14 are frozen.

1. **Break alpha decoders now.** Yes. v1 encoders always set bit 3. This **must** trigger rebuilding every shipped card, sample, gallery file, vector and cost table in the keyed encoding. Required migration and acceptance (inventory, regenerate, verify) are in §4.3.
2. **Multi-QSO cards stay separate templates.** Yes. `qsl-log`, `pota-log`, `contest-log` and the other log templates remain their own field schemas with a required table, not an optional `qsos` field on the single-QSO template.
3. **Unsigned OTA objects, master, and key.** Yes: unsigned objects are kept as *unverified, local only* and are never forwarded as authoritative library content. GitHub (`mattdrum/Scribe`) is the **master reference**. The signed library manifest is published from that repo, and Matthew holds the project signing key. When online, apps check the master and show a nag alert if newer templates, styles or themes exist.
4. **OTA ships in v1.** Original December 3 disposition, amended by §9 for the alpha implementation schedule. EmComm will be a major tester. ext 69 is in v1 scope: required ops, vectors, UI (operator-confirmed request and reply, cache, re-render) and acceptance (§9). The no-auto-transmit rule and the station ID / licensing rules stay as drafted.
5. **Unknown-theme fallback is theme 2, `modern`.** There is no theme named "simple" in the v1 catalog (the nearest plain looks are 10 `mono` and 11 `print`). Those are not the fallback.
6. **Library updates without a full software upgrade.** Yes, as long as the templates, styles or themes come from the master and the signature verifies against the project key. The library update path is separate from the app release path: fetch from GitHub when online, OTA when off-grid, verify, then hot-load. Version pinning and rollback are in §8.1.

---

## 14. Future-proofing (v1 freeze)

These rules are **frozen in v1** so later growth does not break the wire. The algorithm ids, key-rollover format, namespace ranges, object states, locale switches, semantic-version escape and capability summary below are assigned now. A later ADR may fill in an algorithm or a capability bit; it may not reuse an id.

### 14.1 Crypto agility

Every hash and signature on the library path carries an **algorithm id** (`b alg`), the same field already used by HASH (op 0xA9) and SIG (op 0xAA) and by ADR 0004.

| alg | hashes | signatures |
|---:|---|---|
| 0 | invalid | invalid |
| **1** | **SHA-256** (v1 default) | **Ed25519** (v1 default) |
| 2–15 | reserved future core (for example SHA-384, SHA-3-256) | reserved future core (for example Ed448) |
| 16–127 | reserved | reserved |
| 128–255 | local / experimental; MUST NOT be sent to stations that were not told about it | same |

v1 writers MUST use alg 1. A verifier MUST treat an unknown alg as "not verified", not as success, and MUST skip a header pin with an unknown alg by length. Digest lengths follow the algorithm: alg 1 is 32 B full, 8 B truncated on air (header keys 3–5, OTA REQUEST/OFFER). Manifest entries store `{alg, digest}`. Key ids for alg 1 stay the first 8 B of SHA-256 of the raw public key.

### 14.2 Key rotation and revocation

The first app release that supports signed library updates ships Matthew’s primary and offline backup public keys. The backup signs only a rollover or revocation when the primary cannot.

The [manifest schema](../../spec/library/manifest-v1.schema.json) supports the unsigned alpha inventory and the signed master manifest. Select `#/$defs/appBundledAlpha` only for resources delivered with the installed alpha app. It omits `keys` entirely. Select `#/$defs/signedMaster` for master updates in a later keyed release. It requires the complete `keys` object, including for the first signed update. Its initial trust anchors are the two distinct public keys provisioned by the app release. Their lowercase-hex IDs derive from §14.1. A received manifest cannot bootstrap either anchor. The detached `manifest-vN.json.sig` is base64 of 64 Ed25519 signature octets over the exact UTF-8 manifest file, including its final newline. Verify against the previous trusted keys before decoding trust changes. Reject duplicate JSON members and key-ID collisions.

`keys.sequence` is a strictly increasing positive integer across published master manifests. Equal sequence is idempotent only for identical manifest bytes. Remember the greatest accepted sequence across app restarts and content rollback. A rollover lists each changed role exactly once with the previous and new key IDs. The previous primary authorizes ordinary updates and key changes. The previous backup may authorize a key-only recovery while the primary is lost or revoked. For recovery all non-key members and namespace endorsements must equal the last accepted manifest; new primary and backup must be distinct, unrevoked and previously unrevoked by history. Reject removals of historical revocations, reactivation of retired keys, and a changed key without its rollover. Persist keys, sequence, revocations and catalog atomically. The validated previous keys authenticate retirement; a retired key remains valid only for previously accepted historical signatures. Apply revocations before authorizing any new object. A missing `keys` section or detached signature disqualifies a manifest from master installation. The alpha inventory is valid inside its app bundle.

- **Rollover.** A key-rollover manifest (or a `keys` section of the master manifest) lists the new primary public key and is **signed by the old primary**. After it verifies, the app trusts the new primary for new signatures. If the primary is lost or revoked, the backup key may sign the rollover instead. Historical signatures from a retired-but-not-revoked key remain valid.
- **Revocation list.** The master manifest carries a list of revoked key ids (id, date, reason). Apps refresh this list when they check the master online. A signature from a revoked key is rejected. Already-cached objects that verified under that key still render stored and pinned cards, but they are not forwarded as authoritative until they are re-signed by a current key.
- **Withdrawn object flag.** Each manifest object has a state: `current`, `deprecated`, or `withdrawn` (§14.4). A withdrawn (bad or recalled) template, style or theme is pulled from the picker for new cards. Receivers **warn** when a stored or incoming card uses it, apply the §5.2 fallback for unpinned cards if a successor is named, and **do not delete** stored card bytes or cached object bytes needed to render them.

### 14.3 Third-party namespace

Clubs, ARES groups and contest sponsors can ship templates, styles and themes without colliding with the master library. The caching and endorsement rules below apply only after a keyed app release enables independent library updates. Alpha readers use §8.1 for every namespace.

- **Library / namespace id** (`pack_id`, flag bit 2). 1 is the master (omitted = 1, 0 B). 2–63 are reserved official. **64–4095** are registered namespaces, listed append-only in the master manifest (id, owner, optional call, optional endorsed key). **4096 and up** are unregistered local / experimental and SHOULD carry the owner's callsign.
- Object ids are **scoped to the namespace**. Namespace 64, style 1 is not master style 1. Third-party writers MUST NOT use master id ranges as if they were global.
- A template ID from 12288 through 16383 in any pack, or any template in pack 4096 and above, MUST carry header key 3. A style or theme ID in 12288–16383 requires key 4 or 5 respectively, in any pack. In a local pack every explicitly selected non-default style and theme MUST also carry its corresponding pin. Implicit defaults must be resolved through immutable dependencies of the pinned definition or fall back. A hash prefix resolves only when exactly one full digest matches. An absent, duplicate, unsupported, wrong-sized, ambiguous or unmatched required pin leaves the object unresolved. Preserve the card and apply §5.2 without looking up an unpinned local object by ID. This covers historical unpinned local references on receipt.
- Key cached objects by (namespace, id, hash), where id includes the object kind and the style set for styles, and hash includes the algorithm and full verified content digest. Keep multiple hashes side by side. A local hit never satisfies a master lookup, even for identical bytes. A pin selects content and does not grant publishing authority.
- **Local-only by default.** An unregistered or unsigned namespace object is cached as *unverified, local only*, like an unsigned OTA object, and is never forwarded as authoritative.
- **Endorsed delegated key.** The master manifest may endorse a signing key for a registered namespace. An object signed by that key is *namespace-verified* (shown as signed by that club, ARES group or sponsor, endorsed by SCRIBE). It is not master library content. It may be forwarded as content of that namespace.
- **Fallback.** An unknown namespace, or an unknown object in a known namespace, follows §5.2 (family generic, default style, theme 2 `modern`, extra fields, byte-exact keep).

### 14.4 Deprecation policy

Every template, style, theme, slot, type and namespace id is append-only.

| state | picker | on air | stored cards |
|---|---|---|---|
| `current` | shown | normal | render as designed |
| `deprecated` | shown, marked deprecated; successor offered if named | still valid | render as designed, forever |
| `withdrawn` | removed for new cards | warn; do not use for new sends | **render forever** from cached bytes, with a warning; never deleted; unpinned cards may fall back |

**Ids are never reused**, even after withdrawal (ADR 0005). A replacement is a new id (or a new object version of the same id, with a new hash). Old cards keep their original bytes and keep rendering.

### 14.5 Locale and scripts

- **Unit system** (switch 11) and **date format** (switch 12) are render-time only. Omitting them costs **0 B**. Wire values stay as already encoded (SI units, days since 2020-01-01, UTC times). The receiver applies the switch, or its own default if the switch is absent or unknown (unknown switches are ignored, §7.3).
- **UTF-8.** `str`, `text`, names, QTH, messages, addressee and other text fields are UTF-8. Malformed UTF-8 in a known string uses the ADR 0052 field indicator. Its original bytes remain available as hex in source inspection. v1 theme fonts, Hershey stroke and the lexicon are Latin-script plus ham abbreviations: this is a known **Cyrillic (and other non-Latin script) glyph gap**. Receivers MUST still store and forward the UTF-8, and MUST draw missing glyphs with a system fallback font. They MUST NOT replace, drop or rewrite those characters in the stored bytes.
- **Callsign charset.** Type `call` (and slot 1 / `their_call` when used as a callsign) accepts only **A–Z, 0–9 and `/`**. Encoders uppercase ASCII letters. Spaces, punctuation and non-ASCII (including lookalikes) are invalid on the wire; the display name goes in `name`.

### 14.6 Field semantics versioning

Each field type has a **semantic version** (`sem_ver`), starting at 0 for the encodings in §3.1. Meaning can evolve (for example a contest exchange layout) without burning a type id.

- `sem_ver` 0 is implicit on wc 0, 1 and 2: **0 extra bytes**, encodings unchanged.
- For types 13–59 a writer MUST use wc 3 until a reviewed conformance vector binds the exact semantic encoding and registered class for the variant being emitted. A typed-only fixture qualifies only that escape. In wc 3, use the registered value body without an enclosing wc 2 length. Unassigned semantics stay opaque. Types 15, 26 and 32 reserve wc 3 / version 0 for their existing custom UTF-8 label. Use the standard index in wc 0 only with its vector.
- A non-zero `sem_ver` MUST use wc 3: `u type_id`, `u len`, bytes = `u sem_ver` + payload. wc 3 with `sem_ver` 0 is also valid and decodes as the v1 type.
- An unknown `sem_ver` is **skippable**: the receiver skips `len` silently and keeps the bytes for a byte-exact round trip. It MUST NOT parse the payload as version 0.

### 14.7 Capability summary

A few bytes tell a correspondent which library version and library features the station has, so a sender on a slow link can choose a template the peer will render as designed and avoid fallback.

- **Header key 7** (optional, 0 B when omitted): `u lib_version`, `u lib_caps`. May ride on any card.
- **ext 69 kind 4 `CAPABILITY`** (a short standalone beacon): the same two varints. Operator-confirmed if sent on its own; nothing auto-transmits (§9).

`lib_caps` bits (not the message capability bits of §3.1.1): bit 0 keyed slots; bit 1 style/theme layers; bit 2 ext 69 OTA; bit 3 forms ext 68; bit 4 endorsed namespaces; bit 5 slot semantic versions; bits 6–63 reserved, MUST be ignored when unknown.

A sender that has a recent beacon or header from the peer SHOULD prefer a template, style and theme the peer's `lib_version` / `lib_caps` can render as designed, especially on slow paths. Key 7 and kind 4 bytes are frozen in v1; the kind 4 handler may follow the alpha; using them in the picker is SHOULD.

**Acceptance (§14).** The vectors listed in §10 for algorithm ids, unknown alg, rollover, revocation, withdrawn and deprecated states, local and endorsed namespaces, locale switches (including the 0 B default), UTF-8 Cyrillic round-trip, callsign charset, `sem_ver` 0 and unknown, capability header and capability beacon all pass. A withdrawn object never causes stored cards to be deleted.

---

**Release notes line (for the PR):** "Template library v1: templates (field schemas), styles and themes are now separate, so any style can be combined with any theme. The registry covers about 105 templates and 59 field types. Unknown templates, styles and fields fall back without losing data. All shipped cards are rebuilt in the keyed encoding. The alpha ships its library with app updates. Signed library updates require a later app release with pinned keys. OTA template exchange uses the v1 ext 69 grammar. v1 freezes crypto agility (alg ids, key rollover), third-party namespaces, deprecation, locale switches, field-type semantic versions, and a short library capability summary."

**Implementation TODO:**

- `spec/library/templates-v1.json`, `styles-v1.json`, `themes-v1.json`, `slots-v1.json`, `types-v1.json`;
- the remaining SPEC §31.10–§31.16 text;
- the vectors in §10, including OTA, hot-load, pin, rollback, nag, migration and the §14 future-proofing set;
- the §4.3 migration: inventory, regenerate and verify every shipped TPLREF artifact and cost table;
- OTA UI (operator-confirmed request and reply, cache, re-render) and the online library-update nag;
- key-rollover and revocation handling, withdrawn-object warnings, and namespace endorsement checks;
- measuring the compiled library size;
- replacing the starter-pack sample data with the fictional examples above.
