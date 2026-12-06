# SCRIBE v1 baseline style library: QSO/QSL card style catalog

**Status:** research brief for Matthew. Not an ADR and not frozen. It is the coverage checklist the style generator and the curation gallery should be built against.
**Written:** 2026-12-05 (America/New_York). **Inputs:** ADR 0013 at `origin/main` (§3 types/slots, §5 templates, §6 catalog, §7 styles/themes/switches), plus the web sources in §6 (convention and rule claims carry an `[S#]` tag that points to that list).
**Fictional data only.** Example calls are placeholders in the style of the ADR (K4XYZ, N0CALL, 595#007); no real station or operator is used.

**Ratification (2026-12-05).** Matthew ratified QSL decisions 1–6 as recommended: (1) the P0 gaps (G1–G5, G13, G16, G17, G19) and the G23 alias fix go into an ADR 0013 addendum before any ids are assigned; (2) RSV/RST as its **own type** (type 60); (3) address by reference, on-air only as an opt-in; (4) QSL ids appended from 26; (5) all 8 Tier C styles kept; (6) SSTV audio is parked as a later non-core idea, and v1 SSTV styles are picture layouts only. Note: G16 reserves slots 223–230 for `art1`–`art8`; the template catalog's slots start at 231.

## 0. Findings in five lines

1. The ADR 0013 QSL set (25 styles) covers the classic data card, photo/map/logo heroes, DX, SWL, FT8, holiday and a few retro looks. It is missing: a **bureau-conformant data side**, **DXpedition**, **special-event**, **award/net/contest certificates**, **mobile/maritime/aero**, **CW/digital-voice/mesh/repeater**, **art-region cards**, **SSTV picture-QSLs**, and several **activation** variants (P2P, S2S, n-fer, lighthouse, castle, bunker, hunter).
2. This catalog lists **130 styles: 52 existing and 78 new** (QSL set: 25 existing + 42 new). Everything that is new fits inside 1-byte ids (1–127) of its own set, so id order is cosmetic until a set passes 127 (§4).
3. **SSTV is a render target, not a new wire format.** SCRIBE keeps the card as template + fields (tens of bytes) and a style renders it at an SSTV frame (320×240 / 320×256 / 640×496). Building SSTV *audio* is a separate operator-confirmed feature (§3).
4. Real conventions that most affect layout: the 140×90 mm card, **their callsign top-right of the data side**, **≥1 cm clear at the bottom edge**, "via manager" top-left, **printed (not handwritten) call and island name**, **never an all-numeric ambiguous date**, **UTC with a label**, a **two-way** indication, and for SSTV the **RSV 595** report (§1.2–1.3, §3).
5. ADR 0013 needs an addendum before freeze: **23 gaps** (§5), including one inconsistency inside the ADR itself (alias table vs style numbers, G23). The blocking ones are `address`, an `rsv` report type, `sstv_mode`, a multi-op list, a location-name slot (`ref_name`), enum additions (QSL route/OQRS, genref programs), the art-region/slot addendum already proposed, non-default frame sizes, a date-format value that spells the month, and the alias-table fix.

---

## 1. Taxonomy of style families

Families are a planning grid, not wire fields. A style still belongs to exactly one style set (QSL, LOG, CQ, QSO, PORTABLE, CONTEST, SAT, EVENT, NET), per ADR 0013 §7.1. Several families span sets because the *template* decides the fields and the *set* is shared by templates with compatible fields.

| fam | family | what it is | real-world examples | sets used |
|:-:|---|---|---|---|
| A | Confirmation data cards | Data-forward cards that follow the paper conventions | classic card, minimal card, bureau data side, thank-you card, fixed-grid "TO RADIO" table, logbook/typewriter looks [S2][S3][S4][S19] | QSL, LOG, QSO |
| B | Picture-forward personal cards | The picture side: photo, map, art, flag, crest, scenic, shack | photo cards, map cards, cartoon/emblem cards, flag cards [S4][S5][S6] | QSL |
| C | Era and novelty | Old-style and themed looks | 1920s ornate, 1950s retro, 1960s–70s geometric, ticket, telegram [S18] | QSL |
| D | DX and expedition | Entity, zones, QSL route, multi-op, sponsors | DX card, DXpedition card, QSL-route info card [S16] | QSL, LOG |
| E | Program activations | Reference-driven cards | POTA, SOTA, WWFF, IOTA, lighthouse (ILLW/ARLHS), castle (WCA), bunker (WWBOTA), hunter/chaser, county, rover [S14][S9][S10] | PORTABLE, LOG |
| F | Contest and Field Day | Exchange cards and certificates | contest, Field Day, WFD, Sweepstakes, CQ WW, VHF grid, QSO party, sprint, certificates [S15] | CONTEST, LOG |
| G | Satellite, EME, special propagation | Sat name, up/down bands, both grids, EME reports | satellite, VUCC-ready, footprint, EME, ISS/ARISS contact [S8][S20] | SAT, LOG |
| H | Digital modes and networks | Mode-specific cards | FT8/FT4, generic digital, CW, DMR/D-STAR/Fusion/EchoLink, Meshtastic, repeater, QRP | QSL, LOG |
| I | Listener (SWL) | One-way reports and the reply | SWL card, formal reception report, reply to a listener [S19] | QSL, LOG |
| J | Events, clubs, awards, greetings | Cards that are about an occasion or a body | special-event/1x1, club, hamfest badge, award/net/event/contest certificate, holiday [S15] | QSL, EVENT, NET, PORTABLE, CONTEST |
| K | Mobile, maritime, aeronautical | Platform cards | mobile, /MM, /AM, rover [S18] | QSL |
| L | Online-confirmation analogs | The look of electronic QSL services | eQSL picture + banner, LoTW/QRZ-style record view [S11][S21] | QSL |
| M | SSTV picture-reply | Frame-size, RSV-report image cards | SSTV CQ, first reply, "about me", 73, contest exchange, ISS reception [S13] | QSL, CQ, QSO, CONTEST, SAT |
| N | Utility / slow path | Compact and fallback | compact-text, kv, label strip | all sets |

### 1.1 Content floor: what a confirmation must carry

This is the minimum a style for a *QSO confirmation* must be able to place. A style that omits one of these must say so in its `places` list so the gate can flag it.

| item | convention | ADR 0013 slot | source |
|---|---|---|---|
| Own callsign, printed (not handwritten) | every program; IOTA and DARC explicitly reject handwritten | `call`(1) | [S9][S3] |
| Worked callsign | **top-right of the back/data side**; the VERON guide repeats it on the back top-right of single-sided cards | `their_call`(12) | [S2][S3] |
| Date | spell the month or use ISO; never `3/2/13`; ARRL DXCC record sheets use dd/mm/yyyy | `date`(5) | [S4][S7] |
| Time, UTC | label it (`Z`/`UTC`); never local time | `utc`(6) | [S4] |
| Band or frequency | either is accepted; WAZ says band or frequency | `band`(7), `freq`(11) | [S4][S8] |
| Mode (digital: the specific mode) | WAZ digital needs the specific mode; SSTV awards need `SSTV` | `mode`(8) | [S8][S13] |
| Signal report | RS (phone), RST (CW), SNR (FT8), RSV (SSTV) | `rst_s`(9) `rst_r`(10), `snr_s/r`(102/103), RSV (gap G2) | [S2][S13] |
| Two-way indication | WAS requires it; paper cards print "2-WAY" or "confirming QSO"; SWL cards are marked SWL | gap G6 | [S8][S4] |
| PSE QSL / TNX QSL | cross out the one that does not apply | `qsl_req`(44) | [S2] |
| Own name, address, locator | VERON: name, town, address, QTH locator; K3SWZ: call, address, name, county | `name`(2), `qth`(3), `grid`(4), `address` (gap G1) | [S2][S4] |
| QSL manager | under or beside the callsign; bureau cards: "via" + manager call top-left on the back | `qsl_via_call`(111), `qsl_route`(112) | [S1][S3] |
| Signature | required only for some awards (DLD). A SCRIBE card has no hand signature; the ADR 0004 signature is the nearest analogue | — | [S3] |

### 1.2 Physical and bureau conventions styles should honour (print export)

These are not on the wire. They decide whether a style is *print-compatible*. The gate in §5 (G20) turns them into style metadata.

- **Size.** IARU Region 2 optimum is 5½ × 3½ in (140 × 90 mm); the ARRL range is 70–110 mm high and 120–160 mm wide [S1]. VERON says 9 × 14 cm and warns off-size cards cause bureau mishandling [S2]. SCRIBE's landscape page is 640 × 408 px (ratio 1.569), which matches 5.5 × 3.5 in (1.571) within 0.2%. So `L` styles export to a bureau-size print with no resample distortion.
- **Safe area.** Print shops want ⅛ in bleed plus ⅛ in safe margin: nothing important within ¼ in of the edge [S12]. At 640 × 408 px that is **≈ 29 px** on every side.
- **Bottom clear zone.** The paper guidance leaves **≥ 1 cm free at the bottom** for sorting codes [S3]. At 408 px for 90 mm that is **≈ 45 px**. `bureau-std-L` and `bureau-log-L` reserve it.
- **Their call top-right; "via manager" top-left of the back** [S2][S3]. Both ARRL's FAQ and the guides ask for this because cards are sorted by the first full callsign and by the manager's call when a manager is named [S1].
- **Heavier paper:** 170–220 g/m² [S3]. Not a style concern; mention in the export dialog.
- **Bureau sorting rule that affects content:** US-to-US cards cannot go through the bureau unless one station was DX [S1]. The data side therefore must show where the station was (state, county, country, DXCC).
- **Date rule:** a spelled month or ISO beats any all-numeric form. K3SWZ shows real expedition cards whose `2020-03-01` and `04/07/2018` dates are ambiguous [S4]; ARLHS says the same [S10].

### 1.3 Award and program requirements: what must appear

| program | what a confirmation must show or allow | source |
|---|---|---|
| General (IARU / ARRL / VERON / K3SWZ) | call (both), date, UTC, band or frequency, mode, report; PSE/TNX; address; call of worked station top-right of back; 140 × 90 mm | [S1][S2][S4] |
| **DXCC** | ARRL credits **LoTW and original paper cards only** (not eQSL, QRZ, altered or SWL cards in field checking) | [S7] |
| **WAS** | applicant's call, band, mode, date and time, **and that the QSO was two-way**; originals only, no photocopies; no repeaters; land-based stations only (no ships or aircraft) | [S8] |
| **WAZ** | both calls, date, time (UTC preferred), band or frequency, mode, **QTH of the worked station (country, state, city)**; CQ zone optional; digital cards must name the specific mode; ineligible: cross-band, cross-mode, aeronautical and maritime mobile, floating ice, ships in port | [S8] |
| **VUCC** | grid locators; the applicant may pencil a grid onto the address side if the card lacks it; **satellite:** the word SAT or the satellite name, both 4-digit grids, uplink/downlink bands, normal QSO data, RS/RST (EME reports accepted); multiple QSOs per card are fine, with sender initials if typed | [S8] |
| **IOTA** | callsign used on air **printed**, **island name printed** (the IOTA reference alone is not enough), name must match the IOTA directory; handwritten island names are rejected; activators may use computer labels | [S9] |
| **ARLHS (lighthouses)** | official ARLHS name and **ARLHS number** (numbers from other programmes are not accepted); QSOs from several lighthouses go on separate listings | [S10] |
| **WWFF** | awards are computed from the WWFF log database, **not** from QSLs, LoTW or eQSL | [S14] |
| **POTA** | no QSL requirement; credit comes from the uploaded log; cards are a courtesy | [S14] |
| **SOTA** | "QSL cards are not required" | [S14] |
| SSTV awards (IVCA DXAA, Danish DX SSTV) | QSL list with call, time, date, band, **mode (SSTV)**, country; a picture QSL is not equal in value to a real card | [S13] |
| eQSL eAwards | only QSOs with Authenticity-Guaranteed partners count | [S11] |

### 1.4 What a SCRIBE card cannot claim

No source above accepts a SCRIBE card as an award confirmation. DXCC credit comes from LoTW and original paper cards [S7], WAS wants originals [S8], and eQSL's own white paper notes that even printed eQSLs are contested by award managers [S11]. So:

- Styles must **not** use wording such as "confirmed for DXCC". Use "QSL" or "TNX QSO".
- Where a program takes only log uploads (POTA, WWFF, SOTA [S14]) a SCRIBE card is a courtesy and a data hand-off. Its value is that the receiver gets structured fields, not an image.
- `qsl_route`(112) already lets the card say "also via LoTW / bureau / direct" so the card can point to a valid confirmation.

### 1.5 Out of scope or rare (not in the v1 baseline)

| item | reason |
|---|---|
| CB / GMRS / FRS handle cards | exist (Wikipedia mentions CB QSL cards with handles [S5]) but are not amateur QSL cards; `classic-L` with a handle in `name` is enough |
| Broadcast reception reports and station verification cards | a different system (reports to broadcasters), not QSO confirmation [S19] |
| Fold-over multi-panel cards, die-cut and lenticular novelty cards | paper-manufacturing formats; no value on a screen or radio link. `postcard-L` plus a `face` switch (G18) covers two-sided intent |
| 9:16 phone "story" format | possible later; would need a new frame size |
| Silent-key / memorial cards | tasteful and real (ADIF carries `SILENT_KEY` [S17]) but not a QSO style; `tnx-L` or `crest-P` can serve |
| MARS-style cards | I could not find an authoritative design standard. Treat as `club-L` with an organisation seal in the `hero` region and `member_no` |
| ATV (amateur television) picture cards | closely related to SSTV (the handbook says SSTV's video-quality scale is the ATV scale [S13]); reuse `sstv-qsl` with a P-scale report if wanted |
| Fill-in-the-blanks paper blanks | a digital card is already filled in; a "print blank" export belongs to the editor, not the style library |


## 2. Catalog table

One row per style. **130 rows = 52 existing + 78 new.** "Exists" means the style is already in ADR 0013 §7.1; new rows get an id in §4.

**Legend**

- **cat id** is a catalog key for this brief only, not a wire id. `-N` marks a new style.
- **orient:** `L` = landscape 640×408 (≈ 5.5×3.5 in); `P` = portrait 408×640; `Sq` = square; `F43` = 320×240 (4:3 SSTV); `F54` = 320×256 (Martin/Scottie/PD90 frame); `FPD` = 640×496 (PD120/PD180); `strip` = proposed label strip. Non-default frames need gap **G17**.
- **fields:** slot names are the ADR 0013 §3.2 names with ids in parentheses (e.g. `their_call(12)`). `CORE` = call(1), their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10). **`⚠Gn`** marks a field the registry does not have yet; see §5 for the proposed slot.
- **art regions** use the proposed addendum names: `hero`, `corner`, `sidebar`, `background`, `sticker` (×n = several), plus dynamic regions that already exist (`map`, `logo`, `qr`, `equip`). In parentheses: empty behaviour. `collapse` = layout reflows; `orn` = theme ornament fills it; `seal`/`crest`/`profile` = fixed vector art. `Std` = raster art, Standard profile only (Core shows a placeholder plus ALT).
- **compact / slow-path:** `is compact` = this is the set's slow-path style; `switch` = the existing switches (density, map off, region off, art collapse) already give a slow-path version, so no twin style is needed; `own` = a separate small style is needed.
- **tier:** A/B/C priority for 1-byte ids and for gallery curation (§4).

| cat id | name | set | fam | orient | archetype | required (R) / optional (o) fields → ADR 0013 slots | art regions | compact / slow-path | status | tier |
|---|---|---|:-:|---|---|---|---|---|---|---|
| QSL-01 | classic-L | QSL | A | L | header / body / footer | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: freq(11), name, qth, grid(4), qsl_req(44), greeting(22) | logo(dyn), map(dyn) | switch (map off = alias 4) | exists – alias 1; keep | — |
| QSL-02 | classic-P | QSL | A | P | header / body / footer | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: as classic-L | logo(dyn), map(dyn) | switch | exists – alias 2 | — |
| QSL-03 | minimal-L | QSL | A | L | hero call + one QSO line | R: call, their_call, date, utc, band, mode, rst_s; o: qsl_req | none | is compact | exists – alias 5; global fallback style | — |
| QSL-04 | minimal-P | QSL | A | P | hero call + one QSO line | as minimal-L | none | is compact | exists – alias 6 | — |
| QSL-05 | dx-L | QSL | D | L | header + badge + body | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: dxcc_n(54), cq_zone(56), itu_zone(57), qsl_via_call(111), qsl_route(112) | logo(dyn), map(dyn) | switch | exists – alias 14 | — |
| QSL-06 | dx-P | QSL | D | P | header + badge + body | as dx-L | logo(dyn), map(dyn) | switch | exists – alias 15 | — |
| QSL-07 | holiday-L | QSL | J | L | greeting-forward (seasonal) | R: call, greeting2(177), message2(176); o: QSO core, name | ornament(theme) | switch | exists – alias 19, default theme 8 | — |
| QSL-08 | holiday-P | QSL | J | P | greeting-forward (seasonal) | as holiday-L | ornament(theme) | switch | exists – alias 20 | — |
| QSL-09 | ft8-L | QSL | H | L | header + digital panel | R: call, their_call(12), date(5), utc(6), band(7), mode(8), snr_s(102), snr_r(103); o: ft_slot(104), freq(11), grid, their_grid(13) | none | switch | exists – alias 23 | — |
| QSL-10 | ft8-P | QSL | H | P | header + digital panel | as ft8-L | none | switch | exists – alias 24 | — |
| QSL-11 | swl-L | QSL | I | L | listener report | R: call, heard(47), their_call, date, utc, band, mode; o: sinpo(120), rx_equip(119), freq | none | switch | exists – alias 21 | — |
| QSL-12 | swl-P | QSL | I | P | listener report | as swl-L | none | switch | exists – alias 22 | — |
| QSL-13 | postcard-L | QSL | A | L | postcard (message half + address half + stamp box) | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: address(⚠G1), greeting | hero(orn) | switch (hero collapse) | exists – Best home for the paper address side | — |
| QSL-14 | ticket-L | QSL | C | L | ticket / stub | R: call, their_call, date, utc, band, mode; o: rst, event | sticker(collapse) | switch | exists | — |
| QSL-15 | badge-P | QSL | J | P | badge / lanyard card | R: call, name, qth, grid; o: club, qsl_req | corner(collapse) | own (it is small) | exists | — |
| QSL-16 | photo-L | QSL | B | L | photo region + data | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: photo(172) | hero(collapse) | switch (hero collapse) | exists – ≈ eQSL style 1 (4:3 picture + data) | — |
| QSL-17 | logo-hero-L | QSL | B | L | logo hero | R: call, their_call, date, utc, band, mode, rst; o: logo(171) | hero(orn) | switch | exists | — |
| QSL-18 | big-call-L | QSL | B | L | callsign typography hero | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10) | none | is compact-ish | exists | — |
| QSL-19 | map-hero-L | QSL | B | L | map hero | R: CORE, grid, their_grid; o: latlon(50) | map(dyn full-bleed) | switch (map off) | exists | — |
| QSL-20 | retro-QSL-L | QSL | C | L | retro (1950s) | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10) | hero(orn) | switch | exists | — |
| QSL-21 | vintage-P | QSL | C | P | vintage / ornamental | R: CORE | hero(orn) | switch | exists | — |
| QSL-22 | split-L | QSL | B | L | split (art/data) | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: photo/logo | sidebar(collapse) | switch | exists | — |
| QSL-23 | compact-text | QSL | N | L | text lines (slow HF; no map/QR) | R: call, their_call, date, utc, band, mode, rst | none | is compact | exists – the QSL set's mandatory slow-path style | — |
| QSL-24 | square | QSL | B | Sq | square (social share) | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10) | hero(orn) | switch | exists | — |
| QSL-25 | kv | QSL | N | L | label/value fallback | any slots | none | is compact | exists – fallback target | — |
| LOG-01 | classic-log-L | LOG | A | L | table (multi-QSO) | R: call, qsos(34)/log_rows(96) | none | switch (density) | exists – alias 3 | — |
| LOG-02 | dx-log-L | LOG | D | L | table + dx badge | R: call, qsos; o: dxcc_n, zones | none | switch | exists – alias 16 | — |
| LOG-03 | pota-log-L | LOG | E | L | table + park badge | R: call, park(62), log_rows | none | switch | exists – alias 11 | — |
| LOG-04 | log-P | LOG | A | P | table | R: call, qsos | none | switch | exists | — |
| LOG-05 | log-compact | LOG | N | L | table (compact) | R: call, qsos | none | is compact | exists | — |
| LOG-06 | contest-log-L | LOG | F | L | table + score | R: call, log_rows, claimed_score(94) | none | switch | exists | — |
| LOG-07 | sat-log-L | LOG | G | L | table + sat columns | R: call, sat_name(178), log_rows | none | switch | exists | — |
| PORT-01 | pota-L | PORTABLE | E | L | park badge + data | R: call, park(62), QSO core; o: park2-8, their_park(74), p2p(78) | map(dyn), sticker(collapse) | switch | exists – alias 9 | — |
| PORT-02 | pota-P | PORTABLE | E | P | park badge + data | as pota-L | map(dyn) | switch | exists – alias 10 | — |
| PORT-03 | sota-L | PORTABLE | E | L | summit badge + data | R: call, summit(70), QSO core; o: elev_m(43), sota_pts(42), their_summit(75) | map(dyn) | switch | exists – alias 12 | — |
| PORT-04 | sota-P | PORTABLE | E | P | summit badge + data | as sota-L | map(dyn) | switch | exists – alias 13 | — |
| PORT-05 | wwff-L | PORTABLE | E | L | reference badge + data | R: call, wwff(71), QSO core; o: their_ref(76) | map(dyn) | switch | exists | — |
| PORT-06 | iota-L | PORTABLE | E | L | island badge + data | R: call, iota(72), dxcc_n(54), QSO core, ref_name(⚠G5) | map(dyn) | switch | exists – IOTA needs the island NAME printed, not only the ref | — |
| PORT-07 | summit-profile-L | PORTABLE | E | L | elevation profile hero | R: call, summit, elev_m, QSO core | hero(profile, dyn) | switch | exists | — |
| PORT-08 | trail-map-L | PORTABLE | E | L | trail map hero | R: call, ref, latlon | map(dyn) | switch | exists | — |
| CON-01 | contest-L | CONTEST | F | L | exchange table | R: call, contest_id(92), exch_s2(90), exch_r2(91), serial | none | switch | exists – alias 7 | — |
| CON-02 | contest-P | CONTEST | F | P | exchange table | as contest-L | none | switch | exists – alias 8 | — |
| CON-03 | fd-L | CONTEST | F | L | Field Day exchange | R: call, fd_s(86), fd_r(87); o: section_s(82) | hero(collapse) | switch | exists | — |
| CON-04 | ss-L | CONTEST | F | L | Sweepstakes exchange | R: call, ss_s(84), ss_r(85) | none | switch | exists | — |
| CON-05 | certificate-L | CONTEST | F | L | certificate | R: call, contest_id, claimed_score(94), category(93); o: multipliers(95) | corner(seal) | switch | exists | — |
| CON-06 | compact | CONTEST | N | L | text lines | R: call, contest_id, exch | none | is compact | exists | — |
| SAT-01 | sat-L | SAT | G | L | satellite panel | R: call, sat_name(178), sat_mode(36), uplink(37), downlink(38), QSO core | map(dyn) | switch | exists – alias 17 | — |
| SAT-02 | sat-P | SAT | G | P | satellite panel | as sat-L | map(dyn) | switch | exists – alias 18 | — |
| EVT-01 | eyeball-L | EVENT | J | L | meeting card | R: event(24), venue(25), their_call; o: photo | hero(collapse) | switch | exists | — |
| EVT-02 | eyeball-P | EVENT | J | P | meeting card | as eyeball-L | hero(collapse) | switch | exists | — |
| EVT-03 | event-L | EVENT | J | L | event announcement | R: event_name(184), venue, date; o: logo | hero(orn) | switch | exists | — |
| QSO-01 | report-card | QSO | A | L | signal report card | R: call, their_call, rst_s, freq; o: note | none | is compact | exists | — |
| QSL-N01 | bureau-std-L | QSL | A | L | data side per IARU/ARRL bureau conventions: their_call top-right, 'via' mgr top-left, QSO row, 2-WAY + PSE/TNX boxes, ≥1 cm (45 px) clear at bottom, no art in clear zone | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10), freq(11), address(⚠G1), qsl_req(44), two_way(⚠G6); o: qsl_via_call(111), qsl_route(112), grid, cq_zone, itu_zone, state/county | corner(collapse) | own = this is the strict one | **new** – Checklist-driven; passes the bureau gate (sec 2 notes) | A |
| QSL-N02 | tnx-L | QSL | A | L | thank-you / no-report (template 31) | R: call, their_call, message(23)/message2(176); o: date, qsl_req | hero(orn) | switch | **new** | B |
| QSL-N03 | jarl-grid-L | QSL | A | L | fixed-grid 'TO RADIO' table (DATE/UTC/MHz/MODE/RST/QSL) – common in JA/Asia-Pacific | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10), freq; o: qsl_req, name, qth, grid | none | switch | **new** – Uses existing to_radio block; cite JARL card guide | B |
| QSL-N04 | logbook-L | QSL | C | L | ledger page, ruled lines (named in ADR 0013 §1) | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: name, qth, note(175) | none | switch | **new** | C |
| QSL-N05 | typewriter-L | QSL | C | L | monospace typed record | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10) | none | is compact-ish | **new** | C |
| QSL-N06 | photo-banner-L | QSL | B | L | full-bleed photo + QSO banner strip (≈ eQSL style 2/3) | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10); o: photo(172) or art1 | background(orn), corner(collapse) | switch (bg collapse → ornament) | **new** – scrim uses theme role 'shade' | A |
| QSL-N07 | photo-polaroid-L | QSL | B | L | framed photo with caption + data | R: CORE; o: photo, note | hero(orn) | switch | **new** | B |
| QSL-N08 | photo-trio-L | QSL | B | L | three art tiles (station / antenna / QTH) | R: CORE; o: rig, antenna, qth | hero(collapse), sticker×2(collapse) | switch | **new** – needs ≥3 art slots (⚠G16) | B |
| QSL-N09 | shack-L | QSL | B | L | equipment block hero (rig/antenna/power) | R: CORE, rig(98), antenna(99), power(97); o: equip(dyn) | hero(orn) | switch | **new** – equip block exists | B |
| QSL-N10 | qth-scenic-L | QSL | B | L | scenic art hero + coordinates | R: CORE, qth, grid; o: latlon(50) | hero(orn), background(orn) | switch | **new** | B |
| QSL-N11 | map-greatcircle-L | QSL | B | L | two-station path map, distance + bearing | R: CORE, grid, their_grid(13), distance_km(197), bearing(198) | map(dyn) | switch (map off) | **new** – VHF/DX favourite | B |
| QSL-N12 | map-locator-L | QSL | B | L | Maidenhead locator map with highlighted grid squares | R: CORE, grid, their_grid; o: grid8(49) | map(dyn) | switch | **new** – VUCC audience | B |
| QSL-N13 | flag-L | QSL | B | L | flag hero (country/state/territory) | R: CORE, country(61) or state(52); o: dxcc_n | hero(orn) | switch | **new** – flags in first-library plan | B |
| QSL-N14 | art-hero-L | QSL | B | L | illustration / cartoon / emblem hero | R: CORE; o: art1 | hero(orn) | switch | **new** – K3SWZ: cartoons/emblems are common optional art | A |
| QSL-N15 | art-corner-L | QSL | B | L | data card with corner emblem | R: CORE | corner(collapse) | switch | **new** | B |
| QSL-N16 | art-side-P | QSL | B | P | tall sidebar art + data | R: CORE | sidebar(collapse) | switch | **new** | B |
| QSL-N17 | art-bg-L | QSL | B | L | full-bleed background art, data on panel | R: CORE | background(orn) | switch | **new** | B |
| QSL-N18 | sticker-L | QSL | J | L | data card with award/sticker spots (WAS, DXCC, club badges) | R: CORE; o: award(190) | sticker×3(collapse) | switch | **new** | C |
| QSL-N19 | crest-P | QSL | J | P | heraldic crest / club-org seal | R: call, name, club(46); o: club_call(188), member_no(189) | hero(crest, orn) | switch | **new** | C |
| QSL-N20 | early-1920s-L | QSL | C | L | ornate lettered header, spark-era look | R: CORE | hero(orn) | switch | **new** – earliest known QSL 1916 (selectism); 1920s calls like 1ACB (hamgallery) | C |
| QSL-N21 | mid-century-L | QSL | C | L | 1960s–70s bold geometric blocks | R: CORE | hero(orn) | switch | **new** | C |
| QSL-N22 | telegram-L | QSL | C | L | telegram / radiogram novelty | R: CORE, message | none | switch | **new** – rare; optional | C |
| QSL-N23 | dxpedition-L | QSL | D | L | expedition: multi-op list, team logo + sponsor strip, QSL-info block (bureau/direct/OQRS/LoTW), dates, entity/IOTA/zones | R: call, their_call(12), date(5), utc(6), band(7), mode(8), rst_s(9), rst_r(10), operators(⚠G4), date_end(107), dxcc_n(54), iota(72), cq_zone, itu_zone, qsl_route(112), qsl_via_call(111); o: url2(174)/qr(173) for OQRS, ref_name(⚠G5), grid | hero(logo), sticker×4(collapse) | own (sponsor strip off, no QR) | **new** – Club Log OQRS + 603T page show the info block | A |
| QSL-N24 | qsl-route-L | QSL | D | L | how-to-QSL info card (bureau / direct + SASE-IRC-$ / OQRS / LoTW / manager address) | R: call, qsl_route(112), qsl_via_call(111); o: address(⚠G1), url2, note, qr | sticker(collapse) | switch | **new** | B |
| QSL-N25 | digital-L | QSL | H | L | generic digital (PSK, RTTY, JS8, Olivia, MFSK…) mode-tinted panel | R: CORE; o: snr_s/r(102/103), freq, grid | none | switch | **new** – covers modes ft8-L does not name | A |
| QSL-N26 | cw-L | QSL | H | L | CW: RST/RST-T, key, member numbers | R: CORE; o: member_no(189/115), wpm(⚠G12), key(⚠G12) | none | switch | **new** – SKCC/FISTS/NAQCC no. | B |
| QSL-N27 | dv-L | QSL | H | L | digital voice network (DMR/D-STAR/Fusion/EchoLink/AllStar) | R: call, their_call, date, utc, mode, dmr_id/talkgroup/colour_code/reflector(⚠G11); o: repeater(194) | none | switch | **new** – new slots needed | B |
| QSL-N28 | mesh-L | QSL | H | L | Meshtastic/LoRa node card (template 38) | R: call, node id, snr(20), hops, date, utc | none | switch | **new** | C |
| QSL-N29 | repeater-L | QSL | H | L | repeater / local FM | R: call, their_call, date, utc, repeater(194), freq(11), tone_hz(195); o: freq_r(108) | none | switch | **new** – template 37 | B |
| QSL-N30 | event-qsl-L | QSL | J | L | special-event / 1x1 confirmation card with event name and certificate offer | R: call (1x1), their_call, date, utc, band, mode, event_name(184); o: date_end(107), award(190), qsl_req | hero(orn), sticker(collapse) | switch | **new** – 1x1 + 'own call at least hourly' means the operator call may also be needed | A |
| QSL-N31 | club-L | QSL | J | L | club station card (logo, club call, members, meeting info) | R: call, club(46), club_call(188); o: member_no, operators(⚠G4) | hero(logo) | switch | **new** – template 34 | B |
| QSL-N32 | award-cert-L | QSL | J | L | award certificate with seal (template 33) | R: call, name, award(190); o: qso_count(116), member_no, cert_no(⚠G9) | corner(seal) | switch | **new** | B |
| QSL-N33 | award-cert-P | QSL | J | P | award certificate, portrait | as award-cert-L | corner(seal), hero(orn) | switch | **new** | C |
| QSL-N34 | mobile-L | QSL | K | L | vehicle/mobile (county/state/route) | R: CORE, latlon(50), county(53), state(52); o: course(164), speed(165), station_kind(⚠G8) | hero(orn) | switch | **new** – template 36 | B |
| QSL-N35 | maritime-L | QSL | K | L | maritime mobile: vessel, position | R: CORE, platform_name(⚠G8), latlon; o: course, speed | hero(orn) | switch | **new** – /MM contacts are ineligible for WAS/WAZ | B |
| QSL-N36 | aero-L | QSL | K | L | aeronautical mobile | R: CORE, platform_name(⚠G8), altitude(166), latlon | hero(orn) | switch | **new** – /AM ineligible for WAS/WAZ | C |
| QSL-N37 | swl-report-L | QSL | I | L | formal listener report: DX station + station it worked, SINPO/SIO, receiver | R: call(or swl_id ⚠G10), heard(47), heard_working(⚠G10), date, utc, band, mode; o: sinpo(120), rx_equip(119), freq, qsl_req | none | switch | **new** – ham.SE answers: also list the station DX was working | B |
| QSL-N38 | swl-reply-L | QSL | I | L | reply from a station to a listener's report | R: call, their_call(listener), date, utc, band, mode; o: heard_working, message | none | switch | **new** – JARL describes the SWL-reply card separately | B |
| QSL-N39 | confirm-record-L | QSL | L | L | logbook-confirmation record (LoTW/QRZ-like): QSO row + station-location block (grid, DXCC, zones, state/county, IOTA) | R: CORE, grid, dxcc_n, cq_zone, itu_zone; o: state, county, iota | none | is compact-ish | **new** – no art; trust/records look | B |
| QSL-N40 | qrp-L | QSL | H | L | QRP/low-power card: power, rig, miles-per-watt, club numbers | R: CORE, power(97); o: qrp(101), rig, antenna, distance_km, member_no | corner(collapse) | switch | **new** – judgment: common niche; no authoritative source fetched | C |
| QSL-N41 | label-strip | QSL | N | strip | QSO label strip to stick on a card (IOTA 'computer label') | R: CORE, ref_name(⚠G5) | none | is compact | **new** – needs a strip frame size (⚠G17); defer to v1.x if not wanted | C |
| QSL-N42 | sstv-qsl | QSL | M | F54 | SSTV picture-QSL (confirming image) | R: call, their_call, date, utc, band, freq, mode, sstv_mode(⚠G3), rsv_s/rsv_r(⚠G2); o: qsl_req, grid, name | background(photo, Std) | switch (photo off) | **new** – see sec 3 | A |
| CQ-N01 | cq-sstv | CQ | M | F54 | SSTV CQ picture: CQ at the bottom, QSY note if on calling freq | R: call, freq or band, mode, sstv_mode(⚠G3); o: note (QSY kHz), grid | background(photo, Std) | switch | **new** – SSTV handbook: put CQ at the bottom | A |
| QSO-N01 | reply-sstv | QSO | M | F54 | SSTV first reply: 'THEIRCALL de MYCALL' + RSV | R: call, their_call, rsv_s(⚠G2), sstv_mode(⚠G3); o: name, qth | background(photo, Std) | switch | **new** – MMSSTV 'first response' templates | A |
| QSO-N02 | about-sstv | QSO | M | F54 | SSTV second image: 'about me' (photo + name/QTH/grid/rig) | R: call, name, qth, grid; o: rig, antenna, power | hero(photo, Std) | switch | **new** – MMSSTV 'second response' | B |
| QSO-N03 | tnx73-sstv | QSO | M | F54 | SSTV closing: TNX QSO / 73 / QSL route | R: call, their_call, message2; o: qsl_req, qsl_route | background(photo, Std) | switch | **new** – MMSSTV '73' templates | B |
| CON-N01 | contest-sstv | CONTEST | M | F54 | SSTV contest exchange: RSV + serial (e.g. 595#007) | R: call, their_call, rsv_s(⚠G2), serial_s(80)/serial_r(81), contest_id(92) | none | is compact | **new** – handbook lists SSTV contests with RSV+number from 001 | C |
| SAT-N01 | sstv-receipt | SAT | M | FPD | ISS/ARISS reception card (PD120 640x496): timestamp, mode, call, grid, event (template 233) | R: call, grid, date, utc, sstv_mode(⚠G3), sat_name(178); o: event_name(184), their image as raster(Std) | hero(photo, Std) | switch | **new** – ARISS: submitted images must be unedited; this card must not edit them | B |
| LOG-N01 | bureau-log-L | LOG | A | L | batch card to one station: 8–10 QSO rows, bureau-conformant | R: call, their_call, qsos2/log_rows(96), address(⚠G1), qsl_req | none | switch | **new** – one card, many QSOs; GOTA of VUCC: sender initials if typed | A |
| LOG-N02 | digital-log-L | LOG | H | L | table with SNR columns (FT8/FT4/JS8) | R: call, log_rows (snr cols), mode | none | switch | **new** | B |
| LOG-N03 | swl-log-L | LOG | I | L | listener log table | R: call(or swl_id), log_rows (heard cols) | none | switch | **new** | C |
| PORT-N01 | p2p-L | PORTABLE | E | L | park-to-park: both references prominent | R: call, park(62), their_park(74), p2p(78), QSO core | map(dyn) | switch | **new** | A |
| PORT-N02 | s2s-L | PORTABLE | E | L | summit-to-summit | R: call, summit(70), their_summit(75), QSO core | map(dyn) | switch | **new** | B |
| PORT-N03 | nfer-L | PORTABLE | E | L | n-fer: list of parks (up to 8) | R: call, park(62), park2-8(63-69), QSO core | map(dyn) | switch | **new** | B |
| PORT-N04 | portable-photo-L | PORTABLE | E | L | activation photo (park/summit/island) + ref badge | R: call, ref (park/summit/wwff/iota), QSO core; o: photo | hero(orn) | switch | **new** | A |
| PORT-N05 | lighthouse-L | PORTABLE | E | L | lighthouse/lightship (ILLW, ARLHS): name + number | R: call, other_ref(73), ref_name(⚠G5), QSO core | hero(orn) | switch | **new** – ARLHS needs official name + ARLHS no. (⚠G14) | B |
| PORT-N06 | castle-L | PORTABLE | E | L | castle/fortress (WCA) | R: call, other_ref(73), ref_name, QSO core | hero(orn) | switch | **new** | C |
| PORT-N07 | bunker-L | PORTABLE | E | L | bunker (WWBOTA) | R: call, other_ref(73), ref_name, QSO core | hero(orn) | switch | **new** | C |
| PORT-N08 | hunter-L | PORTABLE | E | L | hunter/chaser card (template 71) | R: call, their_ref(76), qso_count(116), QSO core | corner(collapse) | switch | **new** | B |
| PORT-N09 | county-L | PORTABLE | E | L | county hunter / rover county | R: call, county(53), state(52), latlon, QSO core | map(dyn) | switch | **new** | C |
| PORT-N10 | rover-L | PORTABLE | E | L | VHF rover grid activation (template 73) | R: call, grid, grid8, grid_square_count(196), QSO core | map(dyn) | switch | **new** | C |
| PORT-N11 | activation-cert-L | PORTABLE | J | L | activator/hunter participation certificate | R: call, name, ref, activation_qsos(77) | corner(seal) | switch | **new** – POTA/WWFF awards come from their own databases, not cards | C |
| CON-N02 | cqww-L | CONTEST | F | L | zone exchange (59 05) | R: call, cqww_s(88), cqww_r(89), cq_zone | none | switch | **new** | B |
| CON-N03 | vhf-grid-L | CONTEST | F | L | VHF grid contest with distance | R: call, grid, their_grid, distance_km(197), QSO core | map(dyn) | switch | **new** | B |
| CON-N04 | qso-party-L | CONTEST | F | L | state/county QSO party | R: call, county(53), state(52), serial | none | switch | **new** | C |
| CON-N05 | sprint-L | CONTEST | F | L | name/state sprint (NAQP-style) | R: call, name, state(52) | none | is compact | **new** | C |
| CON-N06 | wfd-L | CONTEST | F | L | Winter Field Day exchange (H/I/O/M) | R: call, fd_s, fd_r | hero(collapse) | switch | **new** | C |
| CON-N07 | fd-photo-L | CONTEST | F | L | Field Day site photo + class/section | R: call, fd_s, section_s(82); o: club, operators | hero(collapse) | switch | **new** | C |
| CON-N08 | contest-cert-P | CONTEST | F | P | contest certificate with rank | R: call, contest_id, claimed_score, category, rank(⚠G9); o: operators | corner(seal) | switch | **new** – CQ WW certificates are 9x12 in; rank scope needed | B |
| SAT-N02 | sat-vucc-L | SAT | G | L | VUCC-ready satellite card | R: call, their_call, sat_name or the word SAT, grid, their_grid(13), uplink/downlink bands, date, utc, rst; o: initials | none | switch | **new** – W1LE list (AMSAT-BB) | A |
| SAT-N03 | sat-footprint-L | SAT | G | L | footprint + track map | R: call, sat_name, grid, their_grid | map(dyn) | switch | **new** | B |
| SAT-N04 | eme-L | SAT | G | L | EME: moon art, O / TMO reports, array info | R: call, their_call, band, mode, eme_rpt(⚠G7), grid; o: antenna, power | hero(orn) | switch | **new** | C |
| SAT-N05 | iss-L | SAT | G | L | ISS / ARISS voice or school contact | R: call, their_call (e.g. NA1SS / RS0ISS), sat_name, date, utc, freq | hero(orn) | switch | **new** | B |
| EVT-N01 | special-event-L | EVENT | J | L | station-side special-event card (1x1 call, dates, offer) | R: event_name(184), call, date, date_end(107); o: qsl_req, award | hero(orn), sticker(collapse) | switch | **new** – template 183 | A |
| EVT-N02 | special-event-P | EVENT | J | P | as above, portrait | as special-event-L | hero(orn) | switch | **new** | B |
| EVT-N03 | hamfest-badge-P | EVENT | J | P | hamfest badge / admission | R: event_name, name, call; o: club | corner(collapse) | own | **new** | C |
| EVT-N04 | event-cert-L | EVENT | J | L | participation certificate | R: event_name, name, call, date | corner(seal) | switch | **new** | C |
| NET-N01 | net-cert-L | NET | J | L | net participation certificate | R: net_name(125), call, name, qni(129), date; o: net_control | corner(seal) | switch | **new** – template 105 data | C |

### 2.1 Counts

- Rows: **130** (52 existing, **78 new**).
- QSL style set: 25 existing + **42 new** = 67. New rows in other sets: CONTEST 8, CQ 1, EVENT 4, LOG 3, NET 1, PORTABLE 11, QSL 42, QSO 3, SAT 5.
- Existing rows from other sets are listed only where they already cover a QSO-card family; NET, WX, STATUS, FORM, EMCOMM, STATION and the non-QSO PORTABLE/EVENT styles (alert-P, spot-compact, summary-L, checkpoint-compact) are out of this catalog's scope.
- Tiers: **A** = commonest, must exist at v1; **B** = common; **C** = niche, still useful. `D/E/F…` in the family column are taxonomy letters from sec 1.

## 3. SSTV: how SCRIBE should represent an SSTV-style QSL

**Position:** an SSTV QSL is a **render of a SCRIBE card at an SSTV frame**, with SSTV conventions in the layout. The card on the wire stays template + fields. Generating SSTV *audio* is a different feature (§3.6).

### 3.1 Frames and modes (what the styles must target)

| mode | frame (px) | aspect | transmit time | notes | source |
|---|---|---|---|---|---|
| Robot 36 Color | nominal 320×240 | 4:3 | 36 s | used for space downlinks; ARISS Series 34 (Oct 2026) and RS-38S use it | [S13] |
| Robot 72 | 320×240 | 4:3 | 72 s | | [S13] |
| Martin M1 / M2 | 320×256 incl. a 16-line header | 5:4 | 114.3 s / ≈58 s | popular in Europe | [S13] |
| Scottie S1 / S2 / DX | 320×256 incl. a 16-line header | 5:4 | 109.6 s / 71.1 s / 268.9 s | most common in the US | [S13] |
| PD50 / PD90 | 320×256 | 5:4 | ≈50 s / 90 s | | [S13] |
| PD120 | 640×496 | 1.29 | 126.1 s | ISS since 2016 (ARISS) | [S13] |
| PD160 | 512×400 | 1.28 | 160.9 s | | [S13] |
| PD180 / PD240 | 640×496 | 1.29 | 187.1 s / 248 s | PD180 was the ISS mode until 2016 | [S13] |

Some tables list the Robot modes with 256 luma pixels per line; 320 is the usual display width. The handbook states that most modes carry 240 lines shown at 4:3, so "320 columns" is theoretical: fast modes cannot transfer fine horizontal detail (its resolution chart compares Martin M2, Robot 36, Martin M1 and others) [S13]. This drives the legibility rules below.

**Design frame.** Lay every SSTV style out in a **320×240 safe box** (4:3). Frame values: `F43` 320×240; `F54` 320×256 (treat the top 16 lines as non-critical: several decoders and the handbook describe them as a header band, **verify with QSSTV and MMSSTV before freeze**); `FPD` 640×496 (vectors scale 2×, raster art stays raster). One layout, three frames, selected by a `frame` switch (gap G17).

### 3.2 SSTV QSL conventions found in the sources

- **CQ image:** the CQ text goes at the **bottom** so a late listener sees what is happening; on a calling frequency add **QSY** and the new frequency [S13].
- **Reply image:** send in the **same mode** as the CQ; text `OK1AAA de OK2BBB` plus the **RSV** report [S13].
- **RSV = Readability (1–5), Strength (1–9), Video (1–5);** `RSV 595` is the "excellent" report. Extras go after it: `QRM`, `QRN`, `SLANT` [S13].
- Two operating styles: **all-SSTV QSOs** (Europe) or **SSTV as an add-on to a voice QSO** (North America); the second means the picture is often a business card or "about me" image [S13].
- **Template sets in practice (MMSSTV):** 1 test/CQ/contest, 2 first response (+ DX templates with larger fonts), 3 second response ("tells more about myself"), 4 "73"; mosaics, seasonal, and received-picture-embedded templates exist [S13].
- **Macro fields (QSSTV):** my call, QTH, locator, name; their call, **RSV (free text allowed, e.g. `595#007` for contests)**, their operator name; three free comment lines; time and date [S13].
- **Contests:** SSTV contests exchange **RSV plus a number starting at 001**; Russian contests add the zone [S13].
- **Time stamps:** ARISS award images need **UTC date/time, SSTV mode, callsign and grid locator** embedded; images must be the **unedited decoded** picture; resolution check is 640×496 for PD120/PD180 [S13].
- **Awards and value:** SSTV awards (IVCA DXAA, Danish DX SSTV) want call, time, date, band, mode `SSTV`, country; the handbook says a picture QSL is not the same value as a real QSL card [S13].

### 3.3 Mapping to ADR 0013

| SSTV content | slot | status |
|---|---|---|
| my call / their call | `call`(1), `their_call`(12) | exists |
| name, QTH, grid | `name`(2), `qth`(3), `grid`(4) | exists |
| date, UTC | `date`(5), `utc`(6) | exists |
| band, frequency | `band`(7), `freq`(11) | exists |
| mode `SSTV` | `mode`(8): `SSTV` is already in the starter-pack mode enum | exists |
| **SSTV sub-mode** (Robot 36, Martin M1, Scottie S1, PD120, …) | `sstv_mode` | **gap G3** (ADIF has `SSTV` as a bare mode with no sub-mode list, so there is nothing to inherit [S17]) |
| **RSV report** (e.g. 595; free text allowed for contest `595#007`) | `rsv_s`, `rsv_r` | **gap G2.** A plain `rst` value 595 would encode identically to RST 595 but means R5 S9 V5. Needs its own type or a slot-level display and validation rule |
| contest number | `serial_s`(80), `serial_r`(81) | exists |
| picture-reply (the user's photo/camera image) | `photo`(172) / `art1` | exists as `image`; raster is **Standard** profile |
| comments (QSY, QRM, SLANT) | `note`(175) | exists |
| QSL route, TNX/PSE | `qsl_req`(44), `qsl_route`(112) | exists (enum additions G13) |
| ISS event name, satellite | `event_name`(184), `sat_name`(178) | exists |

Byte cost of the SSTV additions (keys for slots ≥ 32 are 2 B): `sstv_mode` ≈ 3 B, each RSV ≈ 4 B. Against the ADR's 37 B default QSL payload that is about +7 to +11 B. Not material.

### 3.4 Styles to ship (all in the catalog table, family M)

| style | set | frame | role |
|---|---|---|---|
| `sstv-qsl` | QSL | F54 (also F43/FPD by switch) | the confirming picture: both calls, date, UTC, band/freq, mode + sub-mode, RSV both ways, TNX, route |
| `cq-sstv` | CQ | F54 | CQ with the call large, CQ at the bottom, QSY note |
| `reply-sstv` | QSO | F54 | `THEIR de MY` + RSV + name/QTH |
| `about-sstv` | QSO | F54 | second picture: photo hero + name, QTH, grid, rig |
| `tnx73-sstv` | QSO | F54 | closing picture: TNX QSO, 73, QSL route |
| `contest-sstv` | CONTEST | F54 | RSV + serial (e.g. `595#007`) |
| `sstv-receipt` | SAT | FPD | ISS/ARISS reception card (template 233): timestamp, mode, call, grid, event |

DX-size lettering (the MMSSTV "larger font" templates) is the `density = 2` switch on the same layouts; no separate style.

### 3.5 Layout rules for the quality gate (SSTV styles)

These are **engineering recommendations** drawn from the sources' remarks, not published standards. They must be confirmed by the round trip test below before freeze.

1. **Critical content inside the 320×240 box;** nothing critical in the top 16 lines on `F54`.
2. **Large type:** cap height ≥ 16 px at 240 lines (≈ 6.7% of the height), stroke ≥ 2 px; the callsign at least double that. (MMSSTV DX templates use larger fonts for weak links [S13].)
3. **Luma contrast first:** text/background luma contrast ≥ 4.5:1 (same WCAG AA bar as the ADR gate), measured on luma alone, because fast modes subsample chroma. No thin coloured lines; no fine patterns; no gradients behind text.
4. **Scrim under photo text:** text over a photo sits on a solid or semi-solid panel using theme role `shade`, never straight on the photo.
5. **Theme:** add an `sstv-hicon` theme (≤ 4 flat colours, strong luma steps) and make `high-contrast`(4) and `mono`(10) valid defaults.
6. **Round trip test (no TX):** render → encode to an audio *file* with an open-source encoder (pySSTV is one candidate; not verified here) → decode with QSSTV or slowrx → check the callsign and RSV read back (OCR or visual check). Do it for Robot 36, Martin M1, Scottie S1 and PD120.
7. **Core profile:** vector layout and text render in Core. Photo regions are raster, hence Standard; Core shows the placeholder plus ALT text (decision 4).

### 3.6 Transmit is a separate, operator-confirmed feature

- Rendering a card to a PNG at the frame size and handing it to the operator's own SSTV program (QSSTV, MMSSTV) is risk-free and needs no new code beyond the frame sizes.
- Generating SSTV **audio** inside SCRIBE should be its own ADR: operator-confirmed only, never auto-transmitted, station-ID and licensing rules apply, consistent with ADR 0013 §9 for OTA requests. **This catalog and the style library do not include any transmit path.**
- **ARISS images must not be edited** to earn an official certificate [S13]. `sstv-receipt` is therefore a *separate* card that references the received image; SCRIBE must never composite text onto an image the operator will submit to ARISS.
- Airtime context only: Robot 36 36 s, Scottie S1 ≈110 s, Martin M1 ≈114 s, PD120 ≈126 s [S13], against ADR 0013's measured 4.14 s for a 236 B by-reference card on Rattlegram FM. These are different channels, so this is not a like-for-like comparison.


## 4. Recommended v1 id allocation

**Key fact:** ids 1–127 cost 1 B and ids ≥ 128 cost 2 B (ADR 0013 §7.1). Each style set has its own space. With 67 QSL styles after this catalog, **everything fits in 1 byte**, so id *order* does not change a single byte on air until a set passes 127. The priority list below matters for three things: the order the gallery shows candidates, which styles keep a 1-byte id if the generator's curated picks push a set past 127, and which ids are the "famous" low numbers in docs.

**Rules**

1. **Legacy pins.** The 26 legacy aliases (ADR §5.3) freeze the (template, style) pairs they name. Only QSL ids **1–8** (classic, minimal, dx, holiday, L and P) are unambiguously pinned today. QSL 9–12 (ft8, swl), PORTABLE 1–4 (pota, sota) and LOG 3 (pota-log) are pinned **only once the alias table is corrected**: it currently says `ft8-landscape` = style 1, `swl-landscape` = style 1, `sota-landscape` = style 1 and `pota-log-landscape` = style 1, while §7.1 numbers them 9, 11, 3 and 3. That is gap **G23**; the recommendation is to correct the alias table to the §7.1 numbers, which makes 1–12 all fixed.
2. **Recommended: append-only.** Keep ADR ids 13–25 as written and give new styles ids from 26 up, tier A first, then B, then C. Moving 13–25 gains nothing while the set is below 127 and breaks every doc, vector and gallery that already uses them. (If Matthew prefers a pure commonness order for 13–25, the data are in the tier column; ids are not alias-pinned and the freeze has not happened.)
3. **Reserve the tail.** Keep **120–127** unassigned in every set that approaches the limit, so a post-v1 style that earns a 1-byte id has one. An unassigned id on air is just an "unknown style" and falls back per ADR §5.2.
4. **Approval first.** Per Matthew's rule no id is assigned until he approves the look in the gallery. The tables below are the proposed *order*, not an assignment.
5. **Same style, one id.** Orientation twins (L and P) share a name stem, not an id; only styles that are actually distinct get distinct ids.
6. **Commonness order used for tiers:** (1) programmes most operators use: data card, photo card, FT8/digital, POTA, contest/Field Day, DX, special event; (2) common archetypes of the picture side; (3) niche, era and rare.


### 4.1 QSL set, ids 26 and up (ids 1–25 are the existing styles)

| id | name | tier | why this position |
|---:|---|:-:|---|
| 26 | bureau-std-L | A | the one card every award checker and bureau expects; carries the paper rules |
| 27 | photo-banner-L | A | the dominant modern look (photo + QSO banner, eQSL style 2/3) |
| 28 | art-hero-L | A | the default vehicle for cartoon/emblem/clip-art cards and the first art-region style |
| 29 | dxpedition-L | A | expeditions drive most QSL volume; needs the QSL-info block |
| 30 | digital-L | A | FT8-era operators send most QSOs in modes ft8-L does not name |
| 31 | event-qsl-L | A | special-event and 1x1 stations are common and certificate-driven |
| 32 | sstv-qsl | A | Matthew's explicit requirement; SSTV picture-reply |
| 33 | tnx-L | B | thank-you / no-report card (template 31) |
| 34 | jarl-grid-L | B | the standard fixed-grid layout in JA and parts of Asia-Pacific |
| 35 | photo-polaroid-L | B | common photo variant |
| 36 | photo-trio-L | B | common station/antenna/QTH tile card |
| 37 | shack-L | B | equipment-forward card |
| 38 | qth-scenic-L | B | scenic QTH card |
| 39 | map-greatcircle-L | B | VHF/DX path card |
| 40 | map-locator-L | B | grid-chaser card |
| 41 | flag-L | B | flag hero for DX and state cards |
| 42 | art-corner-L | B | art-region archetype: corner |
| 43 | art-side-P | B | art-region archetype: sidebar (portrait) |
| 44 | art-bg-L | B | art-region archetype: background |
| 45 | qsl-route-L | B | QSL-info card for managers and expeditions |
| 46 | cw-L | B | CW operators and member-number clubs |
| 47 | dv-L | B | digital-voice network operators |
| 48 | repeater-L | B | local FM / repeater QSOs (template 37) |
| 49 | club-L | B | club station card (template 34) |
| 50 | award-cert-L | B | certificate with seal (template 33) |
| 51 | mobile-L | B | mobile card (template 36) |
| 52 | maritime-L | B | /MM card |
| 53 | swl-report-L | B | formal listener report |
| 54 | swl-reply-L | B | reply to a listener |
| 55 | confirm-record-L | B | LoTW/QRZ-style record look |
| 56 | logbook-L | C | ledger look named in ADR 0013 §1 |
| 57 | typewriter-L | C | era look |
| 58 | sticker-L | C | award sticker spots |
| 59 | crest-P | C | club/org crest |
| 60 | early-1920s-L | C | era look: spark-era |
| 61 | mid-century-L | C | era look: 1960s-70s |
| 62 | telegram-L | C | novelty, candidate to drop |
| 63 | mesh-L | C | template 38; small audience |
| 64 | award-cert-P | C | portrait certificate |
| 65 | aero-L | C | /AM card, rare |
| 66 | qrp-L | C | low-power niche (judgment) |
| 67 | label-strip | C | needs a strip frame; candidate to defer |

QSL set after this catalog: ids 1–67 (1 B each). Free 1-byte ids: **60**; recommended reserve: **120–127** for post-v1 additions that deserve 1 B, leaving **52** spare below the reserve for curated variants (second takes on these archetypes, portrait twins). If the generator's curated picks exceed that, the overflow takes 2-byte ids, and tier C and variants are what should go there.

### 4.2 Other sets (append after the existing ADR ids)

| set | existing ids (ADR §7.1) | new styles, in order |
|---|---|---|
| LOG | 1–7 | 8 bureau-log-L; 9 digital-log-L; 10 swl-log-L |
| CQ | 1–4 | 5 cq-sstv |
| QSO | 1–4 | 5 reply-sstv; 6 about-sstv; 7 tnx73-sstv |
| PORTABLE | 1–11 | 12 p2p-L; 13 portable-photo-L; 14 s2s-L; 15 nfer-L; 16 lighthouse-L; 17 hunter-L; 18 castle-L; 19 bunker-L; 20 county-L; 21 rover-L; 22 activation-cert-L |
| CONTEST | 1–6 | 7 cqww-L; 8 vhf-grid-L; 9 contest-cert-P; 10 contest-sstv; 11 qso-party-L; 12 sprint-L; 13 wfd-L; 14 fd-photo-L |
| SAT | 1–3 | 4 sat-vucc-L; 5 sstv-receipt; 6 sat-footprint-L; 7 iss-L; 8 eme-L |
| EVENT | 1–4 | 5 special-event-L; 6 special-event-P; 7 hamfest-badge-P; 8 event-cert-L |
| NET | 1–4 | 5 net-cert-L |

## 5. Gaps in ADR 0013 that need an addendum

Priority: **P0** = blocks a Tier A style or a hard rule, fix before freeze; **P1** = needed for a common style; **P2** = nice to have or can wait for v1.x (but slot ids and enum values are append-only, so decide now what you want reserved).

All new slots below sit in the **200–511** range (ADR §3.2), so each costs a **2-byte key** plus its value. The registry has no free id in 49–199 (199 is the only reserved one). Slot ids here are **provisional**.

### 5.1 New slots, types and enums

| gap | pri | what is missing | proposal (provisional) | styles that need it |
|---|:-:|---|---|---|
| **G1** | P0 | **Mailing address.** No slot; `qth`(3) is a short string. Paper cards carry name, street, town, postal code, country; ADIF has `MY_STREET`, `MY_CITY`, `MY_POSTAL_CODE`, `EMAIL`, `WEB` [S17] | slot 200 `address` (type `text`, multi-line) and 201 `email` (`str`). **Keep optional and off by default:** an address is the costliest field on a card (tens of bytes). Preferred route: the receiver already holds the sender's station card (template 215) or a lookup, so the style prints it from `call` | bureau-std-L, bureau-log-L, postcard-L, qsl-route-L |
| **G2** | P0 | **RSV report.** `rst` type has no R1–5 / S1–9 / V1–5 meaning, and `595` collides with RST 595 | new type 60 `rsv` (encoding as `uint`, 3 digits 111–595, free text allowed via class 3 for contest `595#007`); slots 202 `rsv_s`, 203 `rsv_r`. Alternative: reuse `rst` with a registry display/validation column, cheaper but weaker | all SSTV styles |
| **G3** | P0 | **SSTV sub-mode.** `mode` has `SSTV` but no Robot 36 / Martin / Scottie / PD list; ADIF has none either [S17] | slot 204 `sstv_mode`, enum: Robot 8, 12, 24, 36, 72; Martin M1 M2 M3 M4; Scottie S1 S2 DX; PD50 90 120 160 180 240 290; Wraase SC2-180; AVT 90; other (class 3 custom label) | all SSTV styles |
| **G4** | P0 | **Multi-operator list.** `operator`(30) is a single `str` | type 61 `calls` (u n + n × `call`) and slot 205 `operators`. Single-call case stays on `operator` | dxpedition-L, club-L, bureau-std-L (optional), contest-cert-P |
| **G5** | P0 | **Location/reference name.** IOTA requires the island *name* printed and ARLHS the official lighthouse name [S9][S10]; POTA park names are not carried | slot 206 `ref_name` (`text`). A renderer may fill it from a local table when the receiver has one, but the field must exist because the paper rule says the *sender's card* must show it | iota-L, lighthouse-L, castle-L, bunker-L, dxpedition-L, label-strip |
| **G6** | P1 | **Two-way indication.** WAS requires it [S8]; ADIF has `SWL` and `QSO_COMPLETE` [S17] | slot 207 `qso_kind` enum: 2-way (default, 0 B if omitted by convention), heard/SWL, 1-way, unconfirmed | bureau-std-L, swl styles |
| **G7** | P1 | **Propagation mode** and **EME report** | slot 208 `prop_mode` (ADIF `PROP_MODE` values: SAT, EME, MS, ES, TR, AUR, F2, ECH, …) [S17]; slot 209 `eme_rpt` enum (T, M, O, R, RST) [S20] | sat-vucc-L, eme-L, sat-footprint-L |
| **G8** | P1 | **Platform:** fixed / portable / mobile / maritime / aeronautical / rover, and vessel or aircraft name | slot 210 `station_kind` enum; slot 211 `platform_name` (`text`) | mobile-L, maritime-L, aero-L |
| **G9** | P1 | **Rank and certificate number** for contest and net certificates | slot 212 `rank` (uint), 213 `rank_scope` enum (world, continent, country, section/state, club), 214 `cert_no` (uint) | contest-cert-P, award-cert-L/P |
| **G10** | P1 | **SWL:** the station the DX was working, and SWL ids that are not valid callsigns (`DE-12345` breaks the `call` alphabet) | slot 215 `heard_working` (`call`), 216 `swl_id` (`str`). Also pin the semantics of `heard`(47) vs `their_call`(12) in the registry | swl-report-L, swl-reply-L, swl-log-L |
| **G11** | P1 | **Digital-voice network:** DMR id, talkgroup, colour code, reflector/module | slots 217 `dmr_id` (uint), 218 `talkgroup` (uint), 219 `color_code` (uint), 220 `reflector` (`str`) | dv-L |
| **G12** | P2 | CW extras | slot 221 `wpm` (uint), 222 `key_type` enum (ADIF `MORSE_KEY_TYPE`) [S17] | cw-L |
| **G13** | P0 | **QSL route enums.** `qsl_route`(112) has bureau / direct / LoTW / eQSL / QRZ / Club Log / POTA / none. `QSL_REQ` (type 11) has seven values, one of them a *specific manager call*. No OQRS, "bureau only", "direct only", "LoTW uploaded", or a postage-policy note | append to `qsl_route`: **OQRS**, bureau only, direct only (SASE / IRC / $), LoTW uploaded, QRZ.com, Club Log OQRS only. Append to `QSL_REQ`: PSE QSL via OQRS, QSL via bureau only. Expedition pages use exactly these routes [S16] | dxpedition-L, qsl-route-L, tnx73-sstv |
| **G14** | P1 | **`genref` program table** (type 24) lists WCA, ILLW, COTA, BOTA, county hunter, US islands, GMA. Missing programmes real cards carry | append: **ARLHS** (separate from ILLW: ARLHS accepts only its own numbers [S10]), DOK (DARC local club id; must be printed [S3]), WAB, RDA, JCC/JCG, USA-CA, others by registry. ADIF's generic `SIG`/`SIG_INFO` is the model [S17] | lighthouse-L, castle-L, bunker-L, county-L |
| **G15** | P2 | **Static card text per locale.** Labels ("To radio", "Rapport", "TNX", "2-WAY", "PSE QSL") are printed by the style, but real cards are bilingual or in the local language (VERON, JARL guides) [S2][S19] | a label-set per locale in the library (ADR §14.5 locale switch exists); not a slot | all |

### 5.2 Style-system changes

| gap | pri | what is missing | proposal | styles that need it |
|---|:-:|---|---|---|
| **G16** | P0 | **Art regions** (the pending addendum). Needs more than the five named kinds: several instances of one kind (sponsors, three-photo tile), a thin **`strip`** kind (flag or sponsor row), circle/rounded/roundel clips | named regions `hero`, `corner`, `sidebar`, `background`, `sticker`, **`strip`**; region ids allow ×n; clip shapes: rect, rounded, circle, roundel; **eight generic art slots** `art1`–`art8` (slots 223–230, `image` type, 2 B key + 2–9 B value); empty behaviour per region as already proposed. Raster = Standard; vector (library symbol, SYMDEF, hash) = Core. A received card never shows "your art here" | photo-trio-L, dxpedition-L, sticker-L, all art-* styles, SSTV photo regions |
| **G17** | P0 | **Non-default frame sizes.** ADR §7.1 fixes page size to L 640×408 or P 408×640. SSTV needs 320×240, 320×256, 640×496; the label strip needs a short wide page | add a **frame registry** (id → w×h) and let a style declare allowed frames; a **`frame`** switch picks one. Layouts scale in vector; raster regions scale as raster. Initial frames: 1 = 320×240, 2 = 320×256, 3 = 640×496, 4 = label strip 640×160 (proposed) | all SSTV styles, label-strip |
| **G18** | P1 | **Two-sided cards** (picture side vs data side). ADR has one page per style | a **`face`** switch (key 13): 0 = data face (always the default and the thumbnail), 1 = picture face. Do **not** add a second page: the confirming data must always be on the face that renders by default | postcard-L, split-L, art-* |
| **G19** | P0 | **Date format.** Switch 12 offers ISO, DMY, MDY. MDY and DMY are ambiguous on paper; real guidance is to spell the month [S4][S10] | add value **4 = `DD Mon YYYY`** and make it the **default for every QSL-set style** (ISO stays available). Wire stays days-since-2020 | all |
| **G20** | P1 | **Style metadata** for the gate: `family` tag, `bureau_ok` (their call top-right, 45 px bottom clear), `print_ok` (29 px safe margin), `sstv_safe` (frames, min text size, luma contrast), `faces`, per-style `fits` list | add these fields to the style record in `styles-v1.json`; **not** on air | all |
| **G21** | P1 | **Themes** for SSTV and eras | add `sstv-hicon` (≤ 4 flat colours); the ADR's proposed 15–32 already cover seasonal, regional and night-ops looks; consider `early-radio` (sepia, ornate) and `mid-century` so the era styles have a native theme | SSTV styles, early-1920s-L, mid-century-L |
| **G23** | P0 | **ADR 0013 internal inconsistency (alias table vs style numbers).** §5.3 maps alias 11 `pota-l-multi` → LOG style **1**, 12–13 `sota-l/p` → PORTABLE styles **1–2**, 21–22 `swl-l/p` → style **1–2**, 23–24 `ft8-l/p` → style **1–2**. §7.1 numbers those styles LOG **3**, PORTABLE **3–4**, QSL **11–12** and QSL **9–10**; styles 1 and 2 in those sets are classic/pota. Both cannot be true in a shared style set | correct §5.3 to the §7.1 numbers (alias 11 → LOG 3; 12–13 → PORTABLE 3–4; 21–22 → QSL 11–12; 23–24 → QSL 9–10) **before** freeze, because the alias mapping is frozen forever. Add a unit test that every alias (template, style) resolves to a style whose name matches the alias name | aliases 11, 12, 13, 21, 22, 23, 24 |
| **G22** | P1 | **Template field lists** (templates-v1.json is still a TODO): the new styles need these fields on their templates | use the one spare QSL template id **39** for `qsl-sstv` (adds `sstv_mode`, `rsv_s/r`). Add optional fields: `qsl-dx`(32) `operators`, `date_end`, `iota`, `ref_name`, `qsl_route`; `qsl-repeater`(37) the DV slots; `qsl-mobile`(36) `station_kind`, `platform_name`; `qso-exchange`(46) and `contest-qso`(80) `rsv_s/r`, `sstv_mode`; `cq`(40) `sstv_mode`; `swl-report`(30) `heard_working`, `swl_id`; `qsl`(27) `address`, `qso_kind`. The QSL family block (27–39) has **one spare id**; anything more goes to the 240–255 spares or waits for v1.x | all |

### 5.3 Style-set changes

- **No new style set is needed.** SSTV spans CQ, QSO, QSL, CONTEST and SAT through their existing sets, because the *template* decides the fields.
- **QSL set grows from 25 to 67 styles.** Add a `fits` list to every style (ADR §7.1 already allows it) so the picker only shows styles that suit the template (a `dv-L` must not be offered for a plain `qsl-tnx`).
- **Tag every style with a family** (taxonomy sec 1) so the picker groups them. This is metadata, not wire.
- **Compact style rule stays:** each set keeps one `compact` or `kv` style; the catalog adds no per-style compact twin because `density`, `map off` and the empty-region `collapse` behaviour already give one (see the compact column).
- **Coverage gate for the generator:** every row in §2 must keep **at least one** surviving curated style, or be explicitly dropped by Matthew. The generator's 300+ candidate pool is built from these archetypes × arrangements × orientations × switches; this catalog is the checklist, not the pool.

### 5.4 Decisions for Matthew

1. Approve the **P0 gaps** (G1–G5, G13, G16, G17, G19, G23) as an ADR 0013 addendum before any ids are assigned.
2. **RSV:** new type 60 (clean) or reuse `rst` with a display rule (cheaper, weaker)? Recommendation: new type.
3. **Address:** carry it on air, or print it from the receiver's copy of the sender's station card? Recommendation: by reference, optional on air.
4. **Append-only QSL ids (26 up)** or re-rank 13–25? Recommendation: append-only.
5. Which **Tier C** rows are worth baseline ids at all (telegram-L, typewriter-L, logbook-L, label-strip, hamfest-badge-P, aero-L, bunker-L, castle-L are the candidates to drop).
6. **SSTV audio export:** park as its own future ADR (recommended), or schedule it?


## 6. Sources

Retrieved 2026-12-05 unless noted. Items marked (snippet) were seen only as search excerpts and not opened in full.

**Internal**

- ADR 0013 "Template, style and theme registry v1": `git show origin/main:docs/adr/0013-template-registry-v1.md` in `/workspace/scribe-review` (§3 slots/types, §5 templates and alias map, §6 catalog, §7 styles/themes/switches).
- `docs/review/first-library.md` (library inventory, flags and icons plan); `app/web/dictionaries/starter-pack-v1.json` (mode and QSL_REQ enums, 19 blocks including `to_radio` and `qso_table`).

**Paper QSL conventions, bureau, print**

- [S1] ARRL Outgoing QSL Service (sorting, via-manager rule, card dimensions, US-to-US rule): https://www.arrl.org/outgoing-qsl-service
- [S2] VERON afd. 41, "QSL kaart howto" (9 × 14 cm, their call top-right of the back, date and fields): https://a41.veron.nl/qsl-service/qsl-kaart-howto/
- [S3] qsl.design, "QSL cards: structure, use, design and mailing" (170–220 g/m², ≥ 1 cm bottom clearance, manager placement, DLD and DOK handwriting rules): https://qsl.design/en/magazin/qsl-cards-everything-about-structure-use-design-and-shipping/
- [S4] K3SWZ and AF3I, "DX QSL Card Basics" (minimum info, date and time formats, ambiguous expedition dates): https://www.radioclub-carc.com/wp-content/uploads/2024/09/QSLCardBasics.pdf
- [S5] Wikipedia, "QSL card" (IARU size, history, CB cards): https://en.wikipedia.org/wiki/QSL_card
- [S6] Amateur Radio Stack Exchange, "What information should be on a QSL card?": https://ham.stackexchange.com/questions/1073/what-information-should-be-on-a-qsl-card
- [S12] QSLpostcards, "QSL Card Template, Layout, and Specifications" (bleed and safe area): https://qslpostcards.com/qslcardlayout.html

**Awards and programmes**

- [S7] ARRL DXCC forms: https://www.arrl.org/dxcc-forms ; field checking: https://www.arrl.org/dxcc-field-checking-qsl-cards ; DxQSO, "How to check the DXCC credits ARRL granted you": https://dxqso.org/blog/check-your-arrl-dxcc-credits
- [S8] ARRL WAS rules: https://www.arrl.org/files/file/Awards/WAS_Rules_Nov_2022.pdf ; ARRL VUCC rules: https://www.arrl.org/files/file/Awards/VUCC_Rules.pdf ; CQ WAZ rules: https://www.k0nr.com/wordpress/wp-content/uploads/2024/02/cq_waz_rules_english.pdf ; W1LE on satellite QSLs for VUCC (AMSAT-BB, 2010): https://www.mail-archive.com/amsat-bb@amsat.org/msg09481.html
- [S9] IOTA QSL card requirements: https://iota-world.org/info/qsl_requirements-en.pdf
- [S10] ARLHS QSL procedures: https://arlhs.com/faq/qsl-procedures/
- [S14] POTA activator guide: https://docs.pota.app/docs/activator_reference/activator_guide-english.html ; SOTA General Rules v1.20: https://www.sota-dl.de/media/SOTA-General-Rules-v1.20.pdf ; WWFF global awards: https://wwff.co/awards/global-awards/ ; WWBOTA: https://wwbota.net/
- [S15] Special events and 1x1 calls (independent guide, Oct 2026): https://getontheair.app/guide/operations/special-events/ ; ARRL 1x1: https://www.arrl.org/special-event-call-signs ; ARRL Field Day rules: https://www.arrl.org/field-day-rules ; CQ WW certificate (9 × 12 in): https://cqww.com/certificate/index.htm
- [S16] Club Log OQRS: https://clublog.org/support/knowledgebase/user-guide/top-menu/oqrs/ ; example expedition QSL page (bureau / direct / OQRS / LoTW): https://dxexplorer.net/qsl/

**Electronic confirmations**

- [S11] eQSL: card sizes (320×240 style 1; 528×336 styles 2/3) https://www.jl3ayp.com/2023/03/02/post-614/ ; designer styles 3 and 4 https://www.eqsl.cc/Forums/index.cfm?page=topic&topicID=3743 ; display FAQ (up to 3 logos in style 4, AG) https://www.eqsl.cc/qslcard/FAQDisplay.cfm?Topic=1017/1000 ; printed-eQSL white paper http://www.eqsl.cc/qslcard/eqslwhitepaper.cfm
- [S21] LoTW, "Viewing confirmations": https://lotw.arrl.org/lotw-help/viewing-qsls
- [S17] ADIF 3.1.8 (fields, `SSTV` mode, `PROP_MODE`, `SIG`/`SIG_INFO`, address fields): https://adif.org/318/ADIF_318.htm

**SSTV**

- [S13] OK2MNM, *Image Communication on Short Waves* (modes, RSV, conventions, awards, contests): https://www.sstv-handbook.com/download/sstv-handbook.pdf ; mode table: http://www.g7kna.co.uk/amateur-radio/sstv/ ; N7CXI mode paper (frame sizes, VIS, times): https://codeberg.org/sjlongland/libsstvenc/raw/commit/e2f79cdcaf50c6383f754ad98e8c1fee592dc2ba/reference/n7cxi-dayton-paper.pdf ; Wikipedia: https://en.wikipedia.org/wiki/Slow-scan_television ; QSSTV macros: https://www.qsl.net/on4qz/qsstv/manual/macros.html ; WA9TT, "A Survey of MMSSTV Templates": https://www.wa9tt.com/tutorial/SSTV_template_survey.pdf ; ARISS upcoming SSTV events: https://www.ariss.org/upcoming-sstv-events.html ; ARISS SSTV award help: https://docs.google.com/document/d/1yXhBHZ1qPt_-VSSWtWf15fU8kbfBSvu7RN2Pm5P1ADI ; ARISS post, "submit original decoded images (no edits!)": https://x.com/ARISS_Intl/status/2113321880962691339

**Other**

- [S18] Hamgallery maritime and aeronautical mobile cards: http://hamgallery.com/qsl/Maritime ; Connecticut antique cards: http://hamgallery.com/qsl/country/USA/Connecticut/ ; Selectism, "The Graphic Design of Ham Radio: QSL Postcards": https://selectism.substack.com/p/the-graphic-design-of-ham-radio-qsl
- [S19] Minimal info on an SWL QSL: https://ham.stackexchange.com/questions/5104/minimal-info-on-a-swl-qsl ; JARL QSL card guide, includes SWL cards (snippet): https://www.jarl.org/Japanese/5_Nyukai/qsl_card.htm ; Wikipedia, "Reception report" (snippet): https://en.wikipedia.org/wiki/Reception_report
- [S20] EME signal reports (T M O R) (snippet): https://pa0ehg.com/procedur.htm ; EME report and QSL guide (snippet): https://qsl.net/bandasaltas/files/EME%20Reporte%20de%20Senales%20y%20QSLs.pdf

**Not verified / judgment calls (flagged in the text):** the SSTV legibility numbers in §3.5 and the 16-line header treatment on 320×256 frames; the QRP and MARS rows (no authoritative source fetched); the eQSL sizes come from a third-party summary of eQSL's own page; the Japanese card guide and EME pages were seen as excerpts only.

## 7. Matthew's Dec 5 addition: art-led families and palette policies

These thirteen rows supplement the earlier coverage table; keep every
original row. They name style families, not new template schemas or IDs.
The scope in the right-hand column is also the initial **proposed** reservation
for future variants only (per style set). Assignment and reservation both
wait for review. The normal curated first wave uses unreserved append IDs.

| Catalog key | Family | Use or existing coverage relationship | Proposed palette policy | Proposed reservable block (inclusive) |
|---|---|---|---|---|
| QSL-R2-01 | Tropical / Island | IOTA reference and island name; photo or relief silhouette | curated: lagoon, island-sunset, palm | QSL, PORTABLE 256–271 |
| QSL-R2-02 | Mountains / Summit | SOTA activation, summit label, elevation profile | curated: summit, clean | QSL, PORTABLE 272–287 |
| QSL-R2-03 | Parks / Forest | POTA activation, park name and locator | curated: forest, camp | QSL, PORTABLE 288–303 |
| QSL-R2-04 | Lighthouse / Coastal | visible lighthouse name/reference, landmark hero | curated: beacon, lagoon | QSL, PORTABLE 304–319 |
| QSL-R2-05 | Aurora / Polar | auroral/remote operation, stylized aurora band | curated: polar, observatory | QSL 320–335 |
| QSL-R2-06 | Night Sky | EME/meteor scatter, night illustration (not a propagation claim) | curated: observatory, polar | QSL 336–351 |
| QSL-R2-07 | Field Day / Tent | portable QSL or contest card, equipment and site illustration | curated: camp, forest | QSL, CONTEST 352–367 |
| QSL-R2-08 | Desert / Canyon | portable/county route or landscape artwork | curated: canyon, island-sunset | QSL, PORTABLE 368–383 |
| QSL-R2-09 | Satellite / Space | pass or satellite QSO, named satellite and optional orbital motif | curated: orbital, observatory | QSL, SAT 384–399 |
| QSL-R2-10 | Vintage QSL | heritage type and rules, not simulated damage to the text | fixed: letterpress | QSL 400–415 |
| QSL-R2-11 | Minimal / Modern | generic compact QSL, any qualified theme | any | QSL 416–431 |
| QSL-R2-12 | Circuit Board / PCB Traces | 45-degree routed copper, vias/pads, edge and mounting holes, silkscreen | curated: approved PCB starter themes | QSL 432–447 shared PCB block |
| QSL-R2-13 | Circuit Board / PCB Assembly | Trace board plus SMD, IC, crystal, connector, and RF can or SMA; keep data first | curated: approved PCB starter themes | QSL 432–447 shared PCB block |


All thirteen target WP3 curation and the coverage gate; WP1 proposes
[palette policy and reservations](../adr/0013a-template-registry-addendum.md).
Original taxonomy and 130-row count describe the source catalog; the thirteen
supplemental keys bring the QSL coverage checklist to 143 rows, without
pretending that overlapping designs have already been qualified.

**S1 review scope:** polish QSL-R2-01, 02, 10, 12 and 13 only. The remaining
eight rows keep their names, treatment sketches and provisional range
proposals as parked coverage stubs; no styles implemented or assigned.
