# SCRIBE v1 baseline template library: forms and every non-QSL template family

**Status:** research brief for Matthew. Not an ADR and not frozen. It is the coverage checklist for the template and form library, and a companion to `QSL_STYLE_CATALOG_V1.md` (same structure, same `[S#]` convention, gaps continue from G23).
**Written:** 2026-12-05 (America/New_York). **Inputs:** ADR 0013 at `origin/main` f16456f (§3 types/slots, §5 templates, §6 catalog, §7 styles), `spec/scribe-1.0.md` §28 (REF), §32.6 (forms), §33 (FM bulletin), `spec/forms/forms-v1.json` and `SOURCES.md`, the FEMA ICS form PDFs, the Winlink standard-forms pack, the FLmsg manual and the web sources in §6.
**Tags:** `[M]` = measured by me on the downloaded files or on the repository code at f16456f; `[S#]` = a source in §7. Claims I could not verify are labelled "verify".
**Ratification (2026-12-05).** Matthew ratified every decision D1–D14 as recommended, with these changes to the text below: **D1** aliases for only **5** forms (ICS 202, ICS 213RR, HICS 213, ARC Daily Shelter, Damage Survey), proposed at **150–154** instead of the ten at 150–159 shown in §2.4/§4.1 (155–159 stay spare); **D3** v1 = the 10 dictionary forms + the 10 Tier A forms (20); **D12** `drill` takes the reserved 1-byte slot **199**, and the other slots move to **231–271** (§4.3 shows the reconciliation); **D14** send is blocked on a required miss for the 20 v1 forms and only warned elsewhere. Where a table below still shows the pre-ratification value, this box wins.

**Fictional data only.** Every filled example here is invented (K4XYZ, N0CALL, "Riverbend", "Shelter 2"). Third-party forms are described by their field lists and counts, not copied.

## 0. Findings in five lines

1. **Scope:** ADR 0013 has **79 templates** in these families (66 slot-based, 13 form-class) and **46 styles**. This catalog proposes **58 new templates** (48 slot-based, plus 10 aliases for the Tier A forms), **66 new styles**, **60 forms** to add to the forms dictionary beyond the 10 it holds (10 Tier A, 16 Tier B, 34 Tier C) and sets aside **53** regional or agency forms for a local/third-party namespace.
2. **"form-official" is not official yet.** The §32.6 renderer draws labelled rows and grids from the schema. The real forms have geometry (letter portrait, **letter landscape** for 205/207/213RR/215/217A/218/220/260, **17×11** for ICS 211, multi-page ICS 201/214), **checkboxes** (15 on ICS 202, 46 on ICS 206, 20 on ICS 221 [M]), **signature blocks** (all but ICS 217A and 260 [M]), a **message-and-reply pair on one sheet** (ICS 213 blocks 7–10) and a **requester → section chief → logistics → finance** chain with a signature at each stage (ICS 213RR, 3 signature widgets [M]). The forms dictionary has no checkbox, signature or required-field model, and REF has no way to point at a form field (G24–G28).
3. **Cost, measured on the repository code:** a filled ICS 213 is **140 B** as a form record, its reply **66 B**, a radiogram **119 B**, a SKYWARN report **79 B**. The same ICS 213 as Winlink's plain-text body is **544 B** before its XML attachment. FLmsg already follows the idea (only the data travels, the template stays on each machine, a status block shows transfer size and seconds) [S9].
4. **Safety and currency items found:** there is no **drill/exercise/real** marker (Winlink's Check In has one; a drill form must never look real) (G29); the NTS **HX meanings were revised on 2025-11-16** and the dictionary stores only the code (G34); the `wind` slot stores whole knots, so **64 and 65 mph both become 56 kt** and the report cannot round-trip (G44); `netci` has **one spare flag bit** left for flags the scripts need (G39).
5. **ADR consistency:** STATION and SAT have **no compact style** (ADR §7.1 says every set has one), templates 103, 104 and 106 have **no style at all**, and the template-per-form scheme runs out of ids (21 spare EmComm ids for 60+ forms). **27 gaps (G24–G51, G45 withdrawn)**, of which **10 are P0** (§5).

---
## 1. Taxonomy of template families

Families are ADR 0013 §5.1 families. A template is a field set; a style is a layout in the family's style set. The columns count what is in scope here (PORTABLE and the QSL family are in `QSL_STYLE_CATALOG_V1.md`).

| fam | ADR family (block) | style set | what the real artifacts are | templates E / N | styles E / N |
|---|---|---|---|---|---|
| FRM | EmComm / ICS (120–131, 150–159), Weather 161 | FORM | ICS and HICS forms, radiogram, Red Cross, Winlink pack forms, SKYWARN | 13 / 10 aliases | 2 / 4 |
| NET | Nets (100–119) | NET | check-in, roster, preamble script, traffic list, schedule, net report, net log [S14] | 7 / 3 | 4 / 6 |
| EMC | EmComm non-form (132–149) | EMCOMM | status boards, resource request, shelter/hospital/utilities status, damage line, welfare, ack, availability | 7 / 11 | 2 / 11 |
| WX | Weather (160–179) | WX | spotter report, observation, precipitation (CoCoRaHS-style), flood, winter, warning relay | 6 / 6 | 3 / 7 |
| STS | APRS / status (200–214) | STATUS | position, message, object, weather, bulletin, I'm-OK, help request | 5 / 6 | 3 / 7 |
| STN | Station (215–229) | STATION | station card, business card, shack, bio, readiness card, club, repeater | 4 / 4 | 4 / 8 |
| SAT | Satellite (230–239) | SAT | pass plan, sat QSO, status report | 4 / 2 | 3 / 5 |
| EVT | Events (180–199) | EVENT | eyeball, hamfest, special event, public-service checkpoint, tracking, listings | 7 / 6 | 4 / 6 |
| CON | Contest (80–99) | CONTEST (+LOG) | exchange cards, Field Day, entry summary, scoring, certificates | 11 / 5 | 6 / 4 |
| LOG | (style set only) | LOG | multi-row tables: QSO, POTA, contest, satellite, net | (templates 28, 62, 64, 81, 232) | 7 / 5 |
| CQ | CQ / QSO (40–59) | CQ, QSO | CQ calls, exchanges, reports, skeds | 15 / 5 | 8 / 3 |

**Carried, not repeated.** The QSL catalog already added these styles outside the QSL set; ids are in §4: CQ 5 `cq-sstv`; QSO 5–7 SSTV; LOG 8–10; CONTEST 7–14 (`cqww-L`, `vhf-grid-L`, `contest-cert-P`, `contest-sstv`, `qso-party-L`, `sprint-L`, `wfd-L`, `fd-photo-L`); SAT 4–8; EVENT 5–8; NET 5 `net-cert-L`; PORTABLE 12–22. This catalog continues each numbering after them.

**Out of scope (and why).**

| item | reason |
|---|---|
| ICS 219 T-cards (10 colours), ICS 230CG, 233CG, 208HM | physical or agency-specific artefacts, not message traffic |
| ICS 225 performance rating | personnel evaluation; listed as Tier C only to be complete |
| Encrypted or credential use of forms | amateur transmissions cannot be encrypted and the content is public (47 CFR 97.113 and 97.309; see G50); a badge is not a credential (STN-N02) |
| Live-data forms (WebEOC, Veoci round trips) | needs a gateway, not a template; the Winlink pack has `Quick WEB EOC Resource Request` as a bridge [S7] |

### 1.1 How forms are exchanged today (what SCRIBE competes with and must interoperate with)

| method | what travels | where the template lives | reply | strengths | weaknesses (for a weak link) |
|---|---|---|---|---|---|
| **Winlink** forms [S7][S8] | a **plain-text body** rendered from the form (544 B for my fictional ICS 213 [M]) plus an **.xml attachment** with the field values; `Subject:` is built from the fields; the pack also has `Viewer` pages | on each PC (Standard Templates, updated from the internet; custom ones go in Global > Templates) | `ReplyTemplate:` directive (ICS 213, SHARES, ARC 213, ARC 6409-B): the reply form opens pre-filled | runs everywhere Winlink Express runs; **131 templates** in the pack [M]; Load/Save for long logs (ICS 214, 309, SITREP) | Windows-only client; the bytes are large; forms open in a browser; a message needs the right *session* (Winlink vs P2P vs radio-only) |
| **FLmsg / NBEMS** [S9] | pure ASCII data file, encapsulated like `flwrap` (integrity check), optional compression to base-64; AutoSend to fldigi or ARQ transfer; **a status block shows transfer size and seconds** | on each PC (`NBEMS.files`); "template information is not transferred, only the volatile information" | edit or reply by opening the received file | tiny transfers on HF; works with fldigi modems; forms: ICS 203/205/205A(USCG)/206/213/214/216/309, HICS 203/206/213/214, MARS ×5, IARU, Radiogram, Red Cross S&W and 5739, plaintext, CSV | desktop only; many form-specific file extensions |
| **NTS radiogram** (voice / CW / digital) [S10] | the message *read aloud or keyed in fixed order*: number, precedence, HX, station of origin, check, place, time, date; address; `BT` text `BT`; signature | in the operator's head and on the paper form (FSD-218) | a separate message; delivery reports via HXC / HXD service messages | the lowest-bandwidth path; every net operator knows it | free-form errors; check is counted by hand |
| **Paper ICS** [S2][S4] | FEMA fillable PDF or a pad; FEMA's own instructions call the ICS 213 'a three-part form, typically using carbon paper' (sender fills part 1, recipient part 2) [M] | the form itself | part 3 returned to the sender | official; legal record | no radio path of its own |
| **Voice net** [S14] | check-ins spoken: call, name, location, "traffic" | the net script | none | works with nothing | NCS writes everything down |

**What an operator needs, from these systems:** pick the right form fast (favourites), fill it with checks, see what will be sent and how long it takes, send it as a file by whatever path is up, receive and read it without the sender's tools, reply so the original is referenced, and print or export it for the record. §3 turns that into acceptance tests.

### 1.2 What the official layouts have in common [M]

Counts come from the FEMA PDFs downloaded 2026-12-05 (`pypdf` field inspection, `pdftotext` page text). "Pages with fillable fields" are the form itself; the rest are instructions. Block numbers per form are in the layout column of §2.1/§2.2 where I verified them; edition (v3 / v3.1) is recorded only for the ten dictionary forms.

| form | pages total / with fillable fields | form-page size | widgets: text / checkbox / signature |
|---|---|---|---|
| ICS 201 | 6 / 4 | letter portrait | 169 / 17 / 4 |
| ICS 202 | 3 / 1 | letter portrait | 18 / 15 / 2 |
| ICS 203 | 3 / 1 | letter portrait | 115 / 0 / 1 |
| ICS 204 | 3 / 1 | letter portrait | 76 / 0 / 1 |
| ICS 205 | 3 / 1 | letter landscape | 98 / 0 / 1 |
| ICS 205A | 2 / 1 | letter portrait | 111 / 0 / 1 |
| ICS 206 | 3 / 1 | letter portrait | 70 / 46 / 2 |
| ICS 207 | 2 / 1 | letter landscape | 40 / 0 / 1 |
| ICS 208 | 2 / 1 | letter portrait | 11 / 2 / 1 |
| ICS 209 | 23 / 4 | letter portrait | 964 / 3 / 1 |
| ICS 210 | 2 / 1 | letter portrait | 177 / 0 / 1 |
| ICS 211 | 4 / 1 | 17×11 in | 151 / 5 / 1 |
| ICS 213 | 2 / 1 | letter portrait | 13 / 0 / 2 |
| ICS 213RR | 1 / 1 | letter landscape | 76 / 5 / 3 |
| ICS 214 | 3 / 2 | letter portrait | 163 / 0 / 2 |
| ICS 215 | 3 / 1 | letter landscape | 353 / 0 / 1 |
| ICS 215A | 2 / 1 | letter portrait | 53 / 0 / 2 |
| ICS 217A | 1 / 1 | letter landscape | 202 / 0 / 0 |
| ICS 218 | 3 / 1 | letter landscape | 151 / 0 / 1 |
| ICS 220 | 4 / 2 | letter landscape | 218 / 0 / 2 |
| ICS 221 | 4 / 1 | letter portrait | 59 / 20 / 15 |
| ICS 225 | 4 / 2 | letter portrait | 18 / 83 / 2 |
| ICS 260 | 2 / 2 | letter landscape | 660 / 0 / 0 |

Consequences for styles (rules for FORM-set styles):

1. **Orientation, page size and page count are per form**, not per style. A `form-official` style needs them from the form's layout descriptor (G24).
2. **Three value kinds are missing from the forms dictionary**: checkbox, signature, and (for ICS 201 block 4, ICS 207, damage forms) a **figure** (G25, G26, G36).
3. **Repeating rows are page-limited on paper and unlimited in the dictionary**: `form-official` must paginate and repeat the header on continuation pages (the ICS 214 continuation page does this); the Winlink pack ships ICS 205 as 10-row and 20-row variants for the same reason [S7].
4. **Approval is a chain, not a field**: ICS 213 (approved by, replied by), ICS 213RR (section chief, logistics, finance), ICS 206 (prepared + approved), ICS 221 (15 signature boxes). See G26 and G28.
5. **Required vs optional is published** (ICS 213 block 1 optional; the ARRL NTS data dictionary lists required blocks [S5]; the SCC windshield survey underlines required fields [S13]) but the dictionary stores none of it (G30).
6. **Edition matters**: the forms dictionary records an edition per form; the Winlink pack carries a version file (`Standard_Forms_Version.dat` = `1.0.204.0`) and two Field Situation Report editions (23, 25) [S7]. Rule in G31.

---
## 2. Catalog

Conventions: `E` = exists in ADR 0013 f16456f, `N` = new (proposed here). **Tier A** = ship in v1 (a real operator needs it in the first drill), **B** = v1.x, **C** = later or never. Field cells list required fields (`R:`) then optional (`o:`) with slot ids from the ADR registry; `⚠name` = a slot or type that does not exist yet (provisional, see §4.3). All data are invented.

### 2.1 The ten forms already in dictionary 4

Layout facts are measured from the FEMA PDFs (§1.2) or taken from the form's own definition. "Dictionary coverage" compares `forms-v1.json` at f16456f to the official blocks.

| id | form | edition / issuer | official layout | dictionary coverage | gaps to close |
|---|---|---|---|---|---|
| 1 | **ICS 213 General Message** | FEMA v3 | 2 pp (1 form + 1 instruction), letter portrait, 10 blocks, 15 widgets (13 text, 2 signature) [M] | 15 fields, every block covered | No required flags (NTS data dictionary: blocks 2–8 required on the message, 9–10 on the reply, block 1 optional [S5]); signatures are plain text; the paper form is a **3-part carbon set** (sender fills part 1, recipient fills part 2 and returns part 3) [S4] |
| 2 | **ICS 214 Activity Log** | FEMA v3.1 | 3 pp (2 form pages: page 1 header + resources + log, page 2 continuation with repeated header; + instructions), letter portrait, 8 blocks, 165 widgets (163 text, 2 signature) [M] | 14 fields: 12 cover blocks 1–8; fields 13 `date` and 14 `station` are SCRIBE extras, not FEMA blocks | Official log column is one `Date/Time` cell, the dictionary splits it into date + time (fine, keep); no continuation-page header; extras 13–14 must not be drawn as numbered blocks in `form-official` |
| 3 | **ICS 205 Incident Radio Communications Plan** | FEMA v3.1 | 3 pp (1 form page), **letter landscape**, 6 blocks, 99 widgets (98 text, 1 signature) [M] | 10 fields; channel table has 13 columns (official has 11; the dictionary splits frequency and N/W) | Row count differs by tool: Winlink ships 10-row and 20-row variants [S7]; FLmsg's `ICS-205A` is a *USCG special plan*, **not** FEMA's 205A [S9] (interop trap) |
| 4 | **ICS 205A Communications List** | FEMA v3 | 2 pp (1 form page), letter portrait, 4 blocks, 112 widgets (111 text, 1 signature) [M] | 8 fields; contacts table (position, name, method) | None beyond signature/checkbox type |
| 5 | **ICS 206 Medical Plan** | FEMA v3 | 3 pp (1 form page), letter portrait, 8 blocks, 118 widgets (70 text, 46 checkbox, 2 signature) [M] | 13 fields; yes/no and ALS/BLS stored as enums | Official form is checkbox-heavy (G25); hospital table has air/ground travel time, trauma level, burn centre, helipad |
| 6 | **ICS 211 Incident Check-In List** | FEMA v3.1 | 4 pp (form page is **17×11 in, 1224×792 pt**), 17 blocks, 157 widgets (151 text, 5 checkbox, 1 signature) [M] | 10 fields; 18-column check-in table | Tabloid page size breaks a letter-only print path (G24); 17 numbered blocks vs 10 fields because the table columns carry blocks 7–17 |
| 7 | **ICS 309 Communications Log** | ARES/RACES (not NIMS) | Form revisions are local (SCC ARES/RACES `vLATEST`) [S13] | 11 fields; log table (time, from, from msg#, to, to msg#, message) | Winlink and FLmsg carry it as `ICS309` / `ICS-309`; Winlink `Radio Net Log` is a related multi-row log form [S7][S9] |
| 8 | **ICS 201 Incident Briefing** | FEMA v3 | 6 pp (**4 form pages**: briefing + map sketch, objectives/actions, organization, resources), letter portrait, 10 blocks, 190 widgets (169 text, 17 checkbox, 4 signature) [M] | 14 fields, blocks 1–10 covered | Block 4 *Map/Sketch* is stored as `text` (G36): it should be a drawing or map reference, which is SCRIBE's strength; resources table lacks the arrived checkbox type (G25); block 9 organisation is a chart on paper but a table in the dictionary |
| 9 | **ARRL Radiogram (NTS message)** | ARRL FSD-218 (1/04) | One page; four parts in fixed order: preamble (8 components), address, text, signature; plus operator note and handling trail [S10] | 20 fields (preamble 1–8, address 9–13, text 14, signature 15, operator note 16, received/sent trail 17–20) | Check (word-group count) must be **computed** with ARRL's rule, not typed (G30); HX meanings were **revised 2025-11-16** (HXA and HXG changed) while the dictionary stores only the code, so labels need a versioned table (G34); date and time-filed are text (`NOV 28`, `1830Z`), no typed twin; one secondary source lists a fifth precedence letter, to be verified against ARRL's current text (G34) |
| 10 | **SKYWARN Spotter Report** | NWS Spotter's Field Guide (2011) | No official paper form: the guide defines WHO / WHAT / WHEN / WHERE and per-hazard details; every Weather Forecast Office also takes reports by phone, e-mail or web form [S15] | 22 fields (who, call, event, date, time, where, latlon, zone, county, hail, wind, damage, flood depth, snow, ice, visibility, remarks, relayed to) | Missing from the guide's own list: tornado on-ground start/end, width, path length; wall-cloud rotation and duration; funnel organisation; lightning damage; flood trend (rising/steady/falling); tree and structure descriptors (G35). Units are mph/inches, the ADR weather slots are kt/mm (G44) |

**Reply/approval, how it is exchanged today, and ADR templates:**

| id | form | reply / approval sections | exchanged today | ADR templates | tier |
|---|---|---|---|---|---|
| 1 | ICS 213 | Block 8 Approved by (name, signature, position); block 9 Reply; block 10 Replied by (name, position, signature, date/time) | Winlink `ICS213` + `ICS213_SendReply` (a `ReplyTemplate:` directive pre-fills the reply) [S7]; FLmsg `.213` / HICS `.H213` [S9]; ARRL NTS ICS-213 data dictionary [S5] | 121 ics-213, 122 ics-213-reply | A |
| 2 | ICS 214 | Block 8 Prepared by (name, position, signature, date/time). No reply | Winlink `ICS214` (Load/Save keeps an open log across sessions) and `ICS214A` individual log [S7][S8]; FLmsg `.214` unit log [S9] | 123 ics-214 | A |
| 3 | ICS 205 | Block 6 Prepared by. No reply | Winlink `ICS205` (+10/20-row), FLmsg `.205` [S7][S9] | 124 ics-205 | A |
| 4 | ICS 205A | Prepared by (name, position, signature, date/time) | Winlink `ICS205A`, HICS `205A` [S7] | 125 ics-205a | A |
| 5 | ICS 206 | Prepared by + Approved by (two signatures) | Winlink `ICS206`, FLmsg `.206` / `.H206` [S7][S9] | 126 ics-206 | B |
| 6 | ICS 211 | Prepared by (name, position, signature, date/time) | No Winlink or FLmsg template found in the standard packs (listing checked [S7][S9]) | 127 ics-211 | B |
| 7 | ICS 309 | Prepared by (name, call, date/time). No reply | Winlink `ICS309`, FLmsg ICS-309 [S7][S9] | 128 ics-309 | A |
| 8 | ICS 201 | Block 6 Prepared by (name, position, signature, date/time) | Winlink `Incident Action Plan` and `SITREP` are **legacy** forms replaced by ICS 201 [S8] | 129 ics-201 | A |
| 9 | ARRL Radiogram (NTS message) | No approval block. Delivery is tracked by HXC/HXD reports (time of delivery, relay trail), which today are separate service messages (G28) | Voice/CW on the NTS nets (the format is the *transcription* order); Winlink `Radiogram` and `RRI ICS213 Radiogram`; FLmsg Radiogram form [S7][S9][S10] | 130 radiogram, 131 welfare-message | A |
| 10 | SKYWARN Spotter Report | None (a report; the NCS logs it and relays to the office) | Voice on a SKYWARN net → NCS log → phone/e-mail/web to the office; Winlink `Severe WX Report` [S7][S14][S15] | 161 skywarn, 162 skywarn-compact | A |

### 2.2 Required versus optional fields, and operator workflow, for the ten dictionary forms

Required/optional here is **my proposal**, taken from the form instructions (FEMA) [S4], the NTS data dictionary [S5] and the ARRL message instructions [S10]; the dictionary stores none of it today (G30). "Compose" lists what the generated editor must offer beyond text boxes; "reply" is what the REF chain carries.

| form | required | optional | compose (beyond text) | send | receive / view | reply / approval | export |
|---|---|---|---|---|---|---|---|
| **ICS 213** | to, from, subject, date, time, message | incident_name; approval 8; reply fields | date/time default to now (UTC and local shown); 'To' remembers recent addressees | `form-compact` is the air form (140 B filled [M]) | `form-official` with blocks 1–10 and an empty reply area | reply = ICS 213 reply (66 B [M]) with REF `reply` to block 7; approval = signed `approve` message (G26, G28) | PDF of the official sheet; copy as Winlink text |
| **ICS 214** | incident_name, op period, name, position, home agency, ≥1 log row, prepared by | resources rows, station/date extras | row grid with time default now; paste ICS 309 rows; running page count | long: preview shows **page 1 + continuation** and total frames | page-by-page viewer, header repeats | none; supersede for corrections | PDF 2+ pages; CSV of log rows |
| **ICS 205** | incident_name, op period, ≥1 channel row, prepared by | special instructions | channel row editor: function, name, RX/TX freq, tone, mode, assignment; **validates frequency against the band plan** (warn, not block) | table size drives airtime; landscape page | landscape sheet, 10/20-row variants are a view | none | landscape PDF |
| **ICS 205A** | incident_name, op period, ≥1 contact row, prepared by | — | contact rows: position, name, phone, email, radio | as above | portrait | none | PDF |
| **ICS 206** | incident_name, op period, ≥1 aid station, ≥1 hospital, procedures, prepared by, approved by | transport rows, aviation | **46 checkboxes** (G25) as checkbox groups; hospital row has lat/lon, phone, helipad, burn center | — | portrait sheet with checks drawn | approval by medical unit leader/safety officer (G26) | PDF |
| **ICS 211** | incident_name, check-in date/time, ≥1 check-in row | incident number, location, kind/type, remarks | check-in rows quickly appendable from a roster; arrival time default now | **tabloid 17×11** page | wide sheet | none | tabloid PDF; roster CSV |
| **ICS 309** (ARES/RACES, not NIMS) | incident_name, op period, net, operator name and call, ≥1 log row | page, prepared by | **auto-fill rows from the station log**; time, from, to, message | Load/Save logs like Winlink [S7] | log viewer | none | PDF; CSV |
| **ICS 201** | incident_name, date/time prepared, prepared by, situation, objectives | map/sketch (G36), actions, organization, resources | 4 form pages = 4 steps; map snapshot or sketch (figure, G36) | large: warn when over N frames | 4-page viewer | none | 4-page PDF |
| **ARRL Radiogram** | number, precedence, station of origin, check, place, time filed, date, address, text, signature | HX, phone, email, operator note, received/sent trail | **check computed** (word-group count) [S10], precedence R/W/P/EMERGENCY, HX list by dated table (G34), text in 5-word groups | 119 B [M] | official radiogram layout; NTS read-aloud order available as a view | no approval; delivery via `deliver` relation (HXC/HXD, G28) | radiogram PDF; plain text for CW/voice |
| **SKYWARN spotter report** | who, call or id, event, date, time, where (latlon or place) | per event: hail size, wind speed + basis, damage, flood depth, snow, ice, visibility, remarks | event picker shows only the fields for that hazard; units mph/in with the unit kept (G44) | 79 B [M] | spotter card | none; NCS 'relayed to' as an annotate | text for phone-in to the office |

### 2.3 Forms missing from the dictionary (60 proposed, ids 11–70)

Selected by what operators actually exchange: the Winlink pack [S7], FLmsg's list [S9], the FEMA ICS set [S2], HICS [S6], CERT [S12], Red Cross, SHARES/MARS and ARES/RACES local forms [S13]. Tier A = 10, B = 16, C = 34. Layout facts marked [M] are measured; others are from the cited source. **Carried by** says whether the form needs its own template (alias) or rides on the generic carrier (template 120). Regional/agency Winlink templates (53 of the pack's 131 entries) are not proposed here (D7).

| fid | short | form | issuer | layout facts | carried by | tier | notes |
|---|---|---|---|---|---|---|---|
| 11 | **ICS 202** | ICS 202 Incident Objectives | FEMA v3.1 | 3 pp (1 form page), 8 blocks, 35 widgets (18 text, 15 checkbox, 2 signature) [M]; Winlink `ICS202`: 34 inputs [M] | form + template 150 | A | Block 5 'Site Safety Plan required' and block 6 attachment checklist are checkboxes; approval by the Incident Commander (block 8) |
| 12 | **ICS 203** | ICS 203 Organization Assignment List | FEMA v3 | 3 pp (1 form page), 9 blocks, 116 widgets (115 text, 1 signature) [M] | form + template 151 | A | Position/name pairs by section; FLmsg and Winlink both carry it [S7][S9] |
| 13 | **ICS 204** | ICS 204 Assignment List | FEMA v3.1 | 3 pp (1 form page), 9 blocks, 77 widgets (76 text, 1 signature) [M]; Winlink `ICS204`: 78 inputs [M] | form + template 152 | A | Resources table (resource, leader, persons, contact, location), work assignments, special instructions, comms block |
| 14 | **ICS 213RR** | ICS 213RR Resource Request Message | FEMA v3 | 1 page, **letter landscape**, 19 blocks, 84 widgets (76 text, 5 checkbox, 3 signature) [M]; Winlink `ICS213RR`: 77 inputs [M] | form + template 153 (supersedes the ADR's 'future form 213RR' note on template 133) | A | **Four-stage approval chain**: requester (7) → Section Chief (9) → Logistics (14, order placed by SPUL/PROC in 16) → Finance (18); priority Urgent/Routine/Low; item table has quantity, kind, type, item, requested and estimated delivery, cost [S3] |
| 15 | **ICS 210** | ICS 210 Resource Status Change | FEMA v3 | 2 pp (1 form page), 9 blocks, 178 widgets (177 text, 1 signature) [M]; Winlink `ICS210`: 130 inputs [M] | form + template 154 | A | Table of resource, new status, from, to, time/date; status is a short enum (assigned / available / out of service) |
| 16 | **HICS 213** | HICS 213 Incident Message Form (hospital) | CA EMSA HICS | 1 page; 11 blocks: incident, to, from, subject, date, time, **priority (URGENT-HIGH / NON URGENT-MEDIUM / INFORMATIONAL-LOW)**, message with 'response required' box, approved by, reply/action taken, replied by with facility [S6] | form + template 155 | A | Same shape as ICS 213 plus priority and response-required; Winlink `HICS213`, FLmsg `.H213` [S7][S9]. Licence of the HICS artwork to be confirmed before block-for-block drawing (decision 8) |
| 17 | **ARC Daily Shelter** | American Red Cross Daily Shelter Report | American Red Cross (Winlink form) | Winlink `Daily Shelter Report`: 79 inputs (shelter, address, phone, contacts, census by day/second shift/night, ~55 numbered check/count lines, notes, approved) [M] | form + template 156 | A | Census and needs counts; 'approved/prepared' pair. Pair with template 132 shelter-status for the one-line version |
| 18 | **WL FSR** | Field Situation Report (Winlink FSR 23/25) | Winlink standard pack | Winlink `Field Situation Report 25`: 50 inputs: precedence, UDTG, to/cc, safety need, location (city, county, state, GPS, MGRS, grid), comms status lines (POTS, VoIP, cell, AM/FM, TV, water, power, internet, NOAA), message, contact [M] | form + template 157 | A | The common 'what is working here' report; pairs with new `utilities-status` template 143. Exists in 23 and 25 versions: edition policy (G31) |
| 19 | **Damage Survey** | Windshield / Initial Damage Survey | ARES/RACES, county EOCs; Winlink `Windshield Damage Survey`, `Damage Assessment` | Windshield: radio operator block (origin/destination message numbers), jurisdiction block with required fields underlined, team, date, address line items with type (res/bus/gov) and condition (affected / minor / major / destroyed) [S13]; Winlink `Damage Assessment`: 106 inputs = 15 categories × (affected, minor, major, destroyed, total, dollars) [M] | form + template 158 (and one-line template 141 damage-line) | A | Two shapes: **per-address line** and **category tally**. The per-address line is the radio-friendly one |
| 20 | **Hospital Status** | Hospital Status Report | Winlink general-medical pack; SDG ARES hospital status | Winlink `Hospital Status`: 58 inputs: reporting type and update number, facility, type, contact, comms impairment (landline, e-mail, fax, internet, cell, sat, heartbeat), utilities (a–d), evacuation (partial/total/shelter-in-place), casualties (immediate/delayed/minor/fatalities), plan activations, resource requests [M] | form + template 159 (card: template 142) | A | State list uses `states` (G41); casualty counts map to triage slots 146–149 |
| 21 | **ICS 207** | ICS 207 Incident Organization Chart | FEMA v3 | 2 pp (1 form page), **letter landscape**, 4 blocks, 41 widgets (40 text, 1 signature) [M] | form | B | A diagram: needs a `figure`/chart field (G36); position/name pairs are the data |
| 22 | **ICS 208** | ICS 208 Safety Message / Plan | FEMA v3.1 | 2 pp (1 form page), 5 blocks, 14 widgets (11 text, 2 checkbox, 1 signature) [M] | form | B | Site Safety Plan yes/no checkbox |
| 23 | **ICS 217A** | ICS 217A Communications Resource Availability Worksheet | FEMA v3 | 1 page, **letter landscape**, no numbered blocks, 202 text widgets (a grid) [M]; Winlink `ICS217A`: 188 inputs [M] | form | B | A grid worksheet; the comms-leader planning tool behind ICS 205 |
| 24 | **ICS 221** | ICS 221 Demobilization Check-Out | FEMA v3.1 | 4 pp (1 form page), 10 blocks, 94 widgets (59 text, 20 checkbox, 15 signature) [M] | form | B | Many signature blocks (unit sign-offs): needs the multi-signature model (G26) |
| 25 | **ICS 214A** | ICS 214A Individual Activity Log | Winlink standard pack (not FEMA) | Winlink `ICS214A`: 58 inputs (header, 24 time/activity rows, prepared by) [M] | form | B | Single-person log; keep as a layout of form 2 with a different title (decision: alias or separate id) |
| 26 | **HICS 214** | HICS 214 Operational Log (hospital) | CA EMSA HICS | Instruction sheet in the 2006 set [S6]; Winlink `HICS214`, FLmsg `.H214` [S7][S9] | form | B | Hospital twin of ICS 214 |
| 27 | **HICS 203** | HICS 203 Organization Assignment List | CA EMSA HICS | [S6]; Winlink `HICS203`, FLmsg `.H203` [S7][S9] | form | B | Hospital twin of ICS 203 |
| 28 | **HICS 251** | HICS 251 Facility System Status Report | CA EMSA HICS | In the EMSA instruction-sheet list [S6] | form | B | Facility systems (power, water, HVAC, comms); fits `states` (G41) |
| 29 | **HICS 254** | HICS 254 Disaster Victim / Patient Tracking Form | CA EMSA HICS | [S6]; Winlink `HICS254` and `Patient Tracking` [S7] | form | B | START category (dictionary 4 list) is already present; PII-heavy (decision 10) |
| 30 | **Hospital Beds** | Hospital Bed Report | Winlink general-medical pack | Winlink `Hospital Bed Report`: 33 inputs (facility, contact, 8 bed categories with notes, total) [M] | form | B | Bed categories are an enum list (G33) |
| 31 | **ARC Welfare Inquiry** | American Red Cross Emergency Welfare Inquiry | American Red Cross, Gold Country Region template (HTML v1.0, 2017) via FLmsg [S11] | Create / cancel case, DRO number, volunteer contact (name, city, state), caller current contact (zip, alternate phone, best time), narrative for the field team [S11] | form + template 139 | B | Strongly PII (decision 10). The Red Cross form number sometimes quoted for welfare inquiries was **not verified** here and is not used |
| 32 | **ARC 5739** | American Red Cross On-Site Detailed Damage Assessment (Street Sheet) | American Red Cross (FLmsg `Red Cross 5739`) [S9] | Header (DR number, name, state, county, city, date) then per-address lines [S9] | form | B | Same shape as the windshield line |
| 33 | **Incident Status** | Incident Status Report | Winlink general pack | Winlink `Incident Status Report`: 34 inputs: incident name, WebEOC id, incident type check list, summary, issues, EOC status (hours of operation/monitoring), declaration, injuries/fatalities, shelters, evacuations, submitted by [M] | form | B | The small-agency cousin of ICS 209 |
| 34 | **CERT 1** | CERT Form 1 Damage Assessment | FEMA CERT Basic Training / local CERT programmes | Completed per address during size-up [S12] | form | B | Same shape as the windshield line |
| 35 | **CERT 2** | CERT Form 2 Personnel Resources Sign-in | CERT [S12] | Sign-in at staging: who, arrival, assignment, special skills; sign out also required [S12] | form | B | Maps to ICS 211 shape |
| 36 | **IARU** | IARU Message Form (standard emergency message) | IARU; Winlink `IARU Message Form` and FLmsg `.i2s` [S7][S9] | Winlink: 19 inputs: sequence, priority, station, check, place, time, date, name, delivery, message, from, received/sent trail [M] | form | B | International NTS-style message; same shape as the radiogram with delivery fields |
| 37 | **ICS 209** | ICS 209 Incident Status Summary | FEMA v3 | 23 pp (the form is ~6 pages; the rest is instructions), 968 widgets (964 text, 3 checkbox, 1 signature) [M] | form (large) | C | Too large for radio; only a thin subset belongs in a baseline. A summary card (template 134 sitrep) covers radio use |
| 38 | **ICS 215** | ICS 215 Operational Planning Worksheet | FEMA v3 | 3 pp (1 form page), **landscape**, 14 blocks, 354 widgets (353 text, 1 signature) [M] | form | C | Planning grid; low radio value |
| 39 | **ICS 215A** | ICS 215A Incident Action Plan Safety Analysis | FEMA v3 | 2 pp (1 form page), 8 blocks, 55 widgets (53 text, 2 signature) [M] | form | C |  |
| 40 | **ICS 218** | ICS 218 Support Vehicle / Equipment Inventory | FEMA v3 | 3 pp (1 form page), landscape, 6 blocks, 152 widgets (151 text, 1 signature) [M] | form | C |  |
| 41 | **ICS 220** | ICS 220 Air Operations Summary | FEMA v3 | 4 pp (2 form pages), landscape, ~11 blocks, 220 widgets (218 text, 2 signature) [M] | form | C | Aviation: out of the amateur core |
| 42 | **ICS 225** | ICS 225 Incident Personnel Performance Rating | FEMA v3 | 4 pp, 16+ blocks, 103 widgets (18 text, 83 checkbox, 2 signature) [M] | form | C | Personnel evaluation, not radio traffic: defer |
| 43 | **ICS 260** | ICS 260 Resource Order | FEMA (not ICS-numbered blocks) | 2 pp, landscape, 12+ blocks, 660 widgets (660 text) [M] | form (large) | C | Dispatch order; large |
| 44 | **ICS-216** | ICS-216 Radio Requirements Worksheet | Legacy: not in FEMA's current list [S2]; offered by FLmsg `.216` [S9] | Not on the FEMA forms page checked 2026-12-05 [S2] | form | C | Legacy; keep only for FLmsg interop |
| 45 | **HICS 206** | HICS 206 Staff Medical Plan | CA EMSA HICS | [S6]; FLmsg `.H206` [S9] | form | C |  |
| 46 | **HICS 259** | HICS 259 Hospital Casualty / Fatality Report | CA EMSA HICS | [S6] | form | C | PII |
| 47 | **HICS 255** | HICS 255 Master Patient Evacuation Tracking | CA EMSA HICS | [S6] | form | C | PII |
| 48 | **ARC 6409** | American Red Cross Requisition Form (6409) | American Red Cross (Winlink) | Winlink `ARC 6409 Requisition Form` [S7] | form | C | Supply requisition |
| 49 | **ARC 6409-B** | American Red Cross Disaster Receipt (6409-B) | American Red Cross (Winlink) | Winlink `ARC 6409-B Disaster Receipt Form` + reply [S7] | form | C | Has a Winlink reply template |
| 50 | **ARC Staff Request** | American Red Cross Staff Request | American Red Cross (Winlink) | Winlink `ARC Staff Request` [S7] | form | C |  |
| 51 | **ARC 204** | American Red Cross 204 Work Assignment | American Red Cross (Winlink) | Winlink `ARC 204 Work Assignment` [S7] | form | C |  |
| 52 | **ARC 213** | American Red Cross 213 Message | American Red Cross (Winlink) | Winlink `ARC 213 Message` + SendReply [S7] | form | C | An ICS 213 clone with Red Cross branding: alias candidate |
| 53 | **ARC S&W** | Red Cross Safety & Welfare standard report | FLmsg (template `.swt`) [S9] | Standard welfare report [S9] | form | C | Overlaps `i-am-safe` template 140 |
| 54 | **CERT 3** | CERT Form 3 Assignment Tracking Log | CERT [S12] | Division supervisor's tracking log [S12] | form | C |  |
| 55 | **CERT 4** | CERT Form 4 Briefing Assignment | CERT [S12] | Division → team instructions; team logs actions and damage [S12] | form | C |  |
| 56 | **CERT 5** | CERT Form 5 Victim Treatment Area Record | CERT [S12] | Treatment-area record of victims, condition, status [S12] | form | C | PII; START categories exist |
| 57 | **CERT 7** | CERT Form 7 Equipment Inventory | CERT (based on ICS 303) [S12] | Check out / in of CERT equipment [S12] | form | C |  |
| 58 | **Casualty Rpt** | ARES casualty report | SDG ARES (Winlink `SDG ARES Casualty Report`) [S7] | Winlink template exists [S7] | form | C | Regional but widely copied |
| 59 | **Mob-Demob** | ARES mobilization / demobilization log | ARES (k7yca blank forms page) [S8] | Blank form offered next to ICS 213/214/309 [S8] | form | C |  |
| 60 | **SHARES Msg** | SHARES Message Form | SHARES (Winlink `SHARES Message Form2`) [S7] | 21 inputs: calling, operator, number, date, from/to (name, agency, city, state, tel), event, message, status, remarks + SendReply [M] | form | C | Membership-restricted service; format from the public pack |
| 61 | **SHARES SPOTREP** | SHARES SPOTREP | Winlink `SHARES Spotrep-2` [S7] | Spot report | form | C |  |
| 62 | **SHARES RFI** | SHARES Radio Interference Report | Winlink [S7] | Interference report | form | C |  |
| 63 | **MARS Daily** | MARS Daily activity report | FLmsg `.mds` [S9] | [S9] | form | C | Army MARS; I found no authoritative public layout other than the tool: treat as clean-room |
| 64 | **MARS IN/EEI** | MARS IN/EEI report | FLmsg `.mis` [S9] | [S9] | form | C |  |
| 65 | **MARS Net** | MARS net report | FLmsg `.mns` [S9] | [S9] | form | C | Also a model for the NET report |
| 66 | **MARS 16-line** | MARS Army / Navy formatted message (16-line format) | FLmsg `.nas` / `.nns` [S9]; ACP-125 voice format [S21] | 16-line basic message format: heading (≤10 lines), text (line 12), ending; precedence R/P/O [S21] | form | C | A different message grammar (DTG, FM/TO, BT) |
| 67 | **After Action** | Incident After Action Report | Winlink general pack | Winlink `Incident After Action Report` [S7] | form | C |  |
| 68 | **DYFI** | USGS Did You Feel It? (earthquake report) | USGS via Winlink `USGS DYFI` (English, Spanish) [S7] | Two-language template [S7] | form + template 171 quake-report | C |  |
| 69 | **RRI 213 Radiogram** | RRI ICS 213 Radiogram | Radio Relay International (Winlink) [S7] | Winlink `RRI ICS213 Radiogram`: ICS 213 content sent as a radiogram [S7] | form | C | Bridge between the two message families |
| 70 | **Multi-client** | Multi-client welfare work sheet | Winlink RADIOGRAM & RRI pack [S7] | One operator, many clients [S7] | form | C | Maps to a repeated `i-am-safe` |

### 2.4 Form-class templates (existing and proposed)

| template | name | status | tier | carries | styles |
|---|---|---|---|---|---|
| 120 | form | E | A | generic carrier: `form_id` + fields (slot 141) | FORM 1–6 |
| 121 | ics-213 | E | A | form 1 | FORM |
| 122 | ics-213-reply | E | A | form 1 reply fields | FORM |
| 123 | ics-214 | E | A | form 2 | FORM |
| 124 | ics-205 | E | A | form 3 | FORM |
| 125 | ics-205a | E | A | form 4 | FORM |
| 126 | ics-206 | E | B | form 5 | FORM |
| 127 | ics-211 | E | B | form 6 | FORM |
| 128 | ics-309 | E | A | form 7 | FORM |
| 129 | ics-201 | E | A | form 8 | FORM |
| 130 | radiogram | E | A | form 9 | FORM |
| 131 | welfare-message | E | A | form 9 (welfare precedence) | FORM |
| 161 | skywarn | E | A | form 10 | FORM + WX 1–3 |
| 150 | ics-202 | N | A | form 11 | FORM |
| 151 | ics-203 | N | A | form 12 | FORM |
| 152 | ics-204 | N | A | form 13 | FORM |
| 153 | ics-213rr | N | A | form 14 | FORM |
| 154 | ics-210 | N | A | form 15 | FORM |
| 155 | hics-213 | N | A | form 16 | FORM |
| 156 | arc-daily-shelter | N | A | form 17 | FORM |
| 157 | wl-fsr | N | A | form 18 | FORM |
| 158 | damage-survey | N | A | form 19 | FORM |
| 159 | hospital-status | N | A | form 20 | FORM |

**Where a form would otherwise be a template:** welfare inquiry (139) and quake report (171) are native templates that also exist as forms; the rule is that a native template is used when a one-screen card is the better output, a form when the official layout matters.

### 2.5 Contest exchanges (mapping, not templates)

Eleven contest templates exist (80–90) and five are proposed (91–95). Exchanges are data (G46): one table row per contest tells the editor which fields to show. The table is a **starting registry**; rows marked *verify* come from my reading of rules pages and should be checked against the current rules before shipping.

| contest | exchange (sent) | serial rule | ADR fields | template | note |
|---|---|---|---|---|---|
| ARRL Field Day | class (e.g. 3A) + ARRL/RAC section | none | fd_s(86), fd_r(87), section_s(82) | 82 | bonus points → template 95 |
| Winter Field Day | class (H/I/O/M) + section | none | fd_s, fd_r | 83 | |
| ARRL Sweepstakes | serial, precedence, call, check, section | serial per contact | ss_s(84), ss_r(85) | 84 | |
| CQ WW (CW/SSB) | RST + CQ zone | none | cqww_s(88), cqww_r(89) | 85 | |
| CQ WPX, Helvetia, REF and similar | RST + serial | serial per contact | serial_s/r(80/81) | 86 | generic serial |
| IARU HF Championship | RST + ITU zone or HQ society | none | exch_s2(90) with `gen_exch` bit | 91 | G47 |
| ARRL DX | RST + state/province (W/VE stations) or power (DX stations) | none | exch_s2, state, power(97) | 92 | role-dependent: *verify* |
| NAQP / name-state sprints | name + state/province/country | none | name(2), state(52), their_name(14) | 88 | |
| State QSO parties | RST/serial + county or state | serial | county(53), state(52), their_county(59) | 87 | |
| ARRL June VHF / grid contests | 4-character grid | none | grid(4), their_grid(13) | 89 | distance_km(197) computed |
| generic contest card | any | any | exch_s2/exch_r2(90/91) | 80 | |
| entry summary / Cabrillo header | category, claimed score, operators, club | n/a | claimed_score(94), category(93), operators(⚠G4) | 93 | export mapping G48 [S18] |

### 2.6 Native (slot-based) templates by family

Columns: `id`, name, status, tier, fields, styles in the family's set, art regions, note.

**Nets** (7 E / 3 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 100 | net-checkin | E | A | R: net_name(125), net_checkin(127) (call, traffic count, flags, name); o: qth(3), grid(4), their_name | NET 1, 6 | none | one voice check-in = call, name, location, 'traffic' [S14] |
| 101 | net-roster | E | A | R: net_roster(128) rows (call, utc, flags); o: qni(129), qtc(130), net_control(126) | NET 2, 9, 10 | none | roster columns need name, location, tactical (G38) |
| 102 | net-preamble | E | A | R: net_name, net_control, net_freq, net_start; o: backup_control(⚠), relay_call(⚠), net_type(134), repeater(194), tone_hz(195), note(175) | NET 3 | none | script items found in every ARES script: directed vs open, emergency/priority call, order of check-ins, backup NCS, relay [S14] |
| 103 | net-traffic-list | E | B | R: qtc(130), rows of precedence(136) + addressee(140) | NET 7 (new) | none | **no style in ADR §7.1 (G42)** |
| 104 | net-schedule | E | B | R: net_name, net_dow(135), net_start, net_freq; o: repeater, tone_hz, net_type | NET 8 (new) | logo(dyn) | **no style in ADR §7.1 (G42)** |
| 105 | net-report | E | A | R: net_name, net_control, qni(129), qtc(130), duration(106); o: net_start, net_end, net_freq, backup_control, visitors (⚠count) | NET 4 | none | after-net report e-mailed to the coordinator [S14] |
| 106 | net-relay | E | B | R: net_checkin(127), relay_call(⚠) | NET 1, 9 | none | **no style in ADR §7.1 (G42)** |
| 107 | net-checkin-full | N | A | R: call, name, date/utc (datetime 105), band(7), transport(⚠), qth/latlon(50)/grid(4), drill(⚠G29); o: service(⚠), obs_id(⚠ spotter id), note(175), phone(⚠) | NET 6 (new), 1 | none | what Winlink's Check In form carries: status (Exercise / Net / Real event), band class (VHF, 220, UHF, HF Amateur, HF SHARES), session (Telnet, Packet, ARDOP, VARA HF, VARA FM, Pactor, Mesh, Other), location with lat/lon, MGRS and grid [S7] |
| 108 | net-checkout | N | B | R: call, datetime(105), drill(⚠); o: qth, note | NET 6 (new), 1 | none | Winlink Check Out twin [S7] |
| 109 | net-announcement | N | C | R: net_name, message2(176); o: date, from (call), datetime_end(⚠) | NET 11 (new) | none | 'any announcements for the net' item in scripts [S14] |

**EmComm** (7 E / 11 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 132 | shelter-status | E | A | R: tactical(144), status(150), persons(145); o: capacity(⚠), occupancy(⚠), resource_need(151), phone(⚠), latlon(50) | EMCOMM 1–2 (+3–13 new) | logo(dyn) | one-line version of ARC Daily Shelter Report (form 17) |
| 133 | resource-request | E | A | R: resource_need(151), incident(142), ics_position(143); o: priority(⚠), eta(187), tactical, latlon | EMCOMM 12 (new), 2 | none | one line; the full request is ICS 213RR (template 153) |
| 134 | sitrep | E | A | R: incident(142), status(150), damage(160); o: latlon(50), persons, datetime(105), note | EMCOMM 8 (new), 1, 2 | none |  |
| 135 | triage-tally | E | B | R: triage_red/yellow/green/black(146–149); o: tactical, datetime | EMCOMM 9 (new), 2 | none | START counts [S3 dictionary 4]; no names |
| 136 | tactical-assignment | E | A | R: tactical(144), ics_position(143); o: call, freq(11), latlon, note | EMCOMM 10 (new), 2 | none |  |
| 137 | road / infrastructure status | E | B | R: status(150), latlon(50); o: damage(160), note, photo(172) | EMCOMM 1, 2 | hero(photo) |  |
| 138 | station-status (EmComm) | E | B | R: call, status(150); o: battery(167), supply_v(168), note | EMCOMM 3 (new), 2 | none |  |
| 139 | welfare-inquiry | N | B | R: their_name(14), qth(3) last known place; o: phone(⚠), their_call, note(175) | EMCOMM 4 (new), 2 | sticker | PII (G50); pairs with ARC Emergency Welfare Inquiry (form 31) |
| 140 | i-am-safe | N | A | R: name(2), qth(3) or state(52); o: message2(176) from Red Cross Safe and Well standard texts (dictionary 6), phone(⚠), their_name | EMCOMM 4 (new), 2 | sticker(check) | RRI 'I Am Safe' program texts [S11]; smallest welfare traffic |
| 141 | damage-line (windshield) | N | A | R: latlon(50) or qth(3), damage_level(⚠G33), structure type(⚠G33); o: photo(172), note, drill(⚠G29) | EMCOMM 7 (new), 2 | hero(photo) | one address per line: Residential / Business / Government; Affected / Minor / Major / Destroyed [S13] |
| 142 | hospital-status-card | N | B | R: tactical(144), status(150); o: capacity(⚠), occupancy(⚠), states(⚠G41) for comms, power, evacuation; persons | EMCOMM 6 (new), 2 | logo(dyn) | summary of form 20 |
| 143 | utilities-status | N | B | R: latlon or qth; states(⚠G41): landline, VoIP, cell, AM/FM, TV, water, power, internet; o: note | EMCOMM 5 (new), 2 | none | the 'comms status' block of the Winlink FSR [S7] |
| 144 | ack-receipt | N | A | R: REF rel 4 ack to parent id; o: note(175), drill(⚠) | EMCOMM 3 (new) | none | **12 bytes** [spec §28.3]; receipts for any message |
| 145 | delivery-report | N | B | R: REF rel `deliver` (⚠G28), datetime(105), method; o: relayed to (call), note | EMCOMM 13 (new) | none | HXC/HXD delivery and relay reports today travel as service messages [S10] |
| 146 | activation-notice | N | B | R: incident(142), status(150) activated/deactivated, datetime(105); o: ics_position, note, drill(⚠) | EMCOMM 2 | none | Oregon-style activate/deactivate [S7] |
| 147 | availability-response | N | B | R: call, status(150) available/ETA/not available; o: eta(187), capabilities(⚠G41), tactical | EMCOMM 11 (new), 3 | none | answer to an ARES call-out |
| 148 | sar-segment-report | N | C | R: tactical, latlon(50) or grid, status(150); o: persons, note, track (map) | EMCOMM 2 | map(dyn) |  |
| 149 | evacuation-notice | N | C | R: incident, datetime(105), qth/latlon, message2; o: datetime_end(⚠), note | EMCOMM 2 | none | public information only |

**Weather** (6 E / 6 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 160 | wx-report (generic) | E | A | R: wx_event(152), wx_time(161), latlon(50); o: note(175) | WX 1–3 (+4–10 new) | none |  |
| 162 | skywarn-compact | E | A | R: wx_event, wx_time, latlon(50) or qth; o: hail_size(153), wind(155)⚠G44, damage(160), obs_id(⚠), wx_basis(⚠) | WX 2, 4 (new) | none | the one-line spotter report; full report is form 10 |
| 163 | wx-observation | E | A | R: wx_time, temp_c(154), wind(155); o: pressure(156), precip_mm(157), humidity(⚠), dew_c(⚠), cloud_cover(⚠), wmo_ww(⚠) | WX 1, 2, 5 (new) | none |  |
| 164 | precip-report | E | A | R: precip_mm(157), wx_time; o: snow_cm(158), snow_depth_cm(⚠), swe_mm(⚠), duration(106), obs_id(⚠) | WX 2, 6 (new) | none |  |
| 165 | storm-damage | E | B | R: damage(160), latlon(50); o: photo(172), wx_event, wx_time | WX 7 (new), 3 | hero(photo) |  |
| 166 | hurricane-net report | E | B | R: wind(155), pressure(156), latlon; o: precip_mm, damage, wx_time, instruments/note | WX 1, 2 | none | Winlink Hurricane Report: wind (sustained/gust), pressure, instruments [S7] |
| 167 | cocorahs-daily | N | B | R: obs_id(⚠ station number), date(5), utc (observation time), precip_mm(157) 24 h; o: snow_cm new snow, snow_depth_cm(⚠), swe_mm(⚠), note | WX 6 (new), 2 | none | CoCoRaHS-style daily precipitation report; the network also has multi-day, significant-weather and condition-monitoring reports [S16]. Field list from the standard daily report; verify against the live form |
| 168 | flood-report | N | A | R: latlon(50)/qth, flood_depth_cm(⚠), flood_trend(⚠); o: wx_event (Flash Flooding, Flooding, Coastal), road closed (bool 55), photo | WX 10 (new), 7, 2 | hero(photo) | NWS flood criteria: streams nearing bankfull, 6 in of water covering a lane [S15] |
| 169 | winter-wx-report | N | A | R: wx_event, wx_time, latlon; o: snow_cm, ice_mm(⚠ radial), precip type change, visibility_m(159) | WX 1, 2 | none | first 2 in of snow, 1 in/hr, ¼ in radial ice, type change [S15] |
| 170 | warning-relay | N | B | R: vtec(⚠ phenomenon+significance, dictionary 5), wx_office(⚠), datetime(105) issued, datetime_end(⚠) expires; o: county(53) list, note | WX 8 (new: alert banner), 2 | none | relaying an NWS warning as heard; theme 32 weather-alert |
| 171 | quake-report | N | C | R: wx_time, latlon, intensity (⚠ uint 1–10); o: note, photo | WX 2 | none | USGS Did-You-Feel-It style [S7] |
| 172 | wx-summary | N | C | R: date, counts by wx_event (⚠count×n), duration; o: note | WX 9 (new), 2 | none | end-of-activation tally for a SKYWARN net |

**APRS / status** (5 E / 6 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 200 | status | E | A | R: aprs_status(163) ≤62 chars; o: latlon(50), call | STATUS 1–3 (+4–10 new) | none | APRS status text is ≤62 chars [S17] |
| 201 | aprs-position | E | A | R: aprs_symbol(162), latlon(50); o: course(164), speed(165), altitude(166), note(175) ≤43 chars, pos_ambiguity(⚠), path(170) | STATUS 1–3 (+4–10 new) | map(dyn) | position comment ≤43 chars [S17] |
| 202 | aprs-message | E | B | R: their_call(12), message2(176) ≤67 chars; o: aprs_msg_id(⚠) ≤5 alnum | STATUS 1–3 (+4–10 new) | none | message text ≤67 chars, message number ≤5 alphanumerics [S17] |
| 203 | beacon-status | E | B | R: battery(167) or supply_v(168), beacon_s(169); o: latlon, note | STATUS 3, 10 (new) | none |  |
| 204 | i-am-ok / check-in status | E | A | R: status(150), latlon(50) or qth; o: note(175), drill(⚠) | STATUS 4 (new), 3 | none |  |
| 205 | aprs-object | N | B | R: object_name(⚠) 9 chars, aprs_symbol, latlon; o: note ≤43, datetime(105), status (live / killed) | STATUS 5 (new), 2 | map(dyn) | APRS objects and items [S17] |
| 206 | aprs-weather | N | B | R: wx_time(161), wind(155), temp_c(154); o: precip_mm(157), humidity(⚠), pressure(156), latlon | STATUS 6 (new), 3 | none | APRS weather report fields [S17] |
| 207 | aprs-bulletin | N | C | R: message2 ≤67 chars, bulletin id (⚠ aprs_msg_id) | STATUS 9 (new) | none |  |
| 208 | track-summary | N | C | R: latlon start/end (50/51), distance_km(197), duration(106); o: speed max, altitude max, track (map) | STATUS 8 (new) | map(dyn) |  |
| 209 | help-request | N | B | R: status(150) = need help, latlon(50) or qth, persons(145); o: resource_need(151), phone(⚠), note, drill(⚠G29) | STATUS 7 (new), 3 | none | Amateur radio is not a distress service: the style must say so; always carries the drill flag |
| 210 | mesh-node-status | N | C | R: node id (str, as in template 38), latlon; o: battery(167), hops (uint), snr(20) | STATUS 10 (new), 3 | none |  |

**Station** (4 E / 4 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 215 | station | E | A | R: call, name, qth; o: grid, rig(98), antenna(99), power(97), logo(171), url2(174) | STATION 1–4 (+5–12 new) | logo, photo |  |
| 216 | station-card (business card) | E | A | R: call, name; o: club, url2, qr(173), ⚠email, phone(⚠) | STATION 1–4 (+5–12 new); business-card | logo(dyn), qr |  |
| 217 | shack / equipment list | E | B | R: call; equipment list (ext 65); o: rig, antenna, photo(172), station_desc(191) | STATION 1–4 (+5–12 new) | hero(photo) |  |
| 218 | operator-bio | E | B | R: call, name; o: age_or_year_lic(114), license_class(⚠), note(175), photo(172) | STATION 1–4 (+5–12 new) | hero(photo) |  |
| 219 | emcomm-profile | N | A | R: call, name, license_class(⚠), capabilities(⚠G41), training(⚠G41); o: ics_position(143), station_kind(G8 in QSL catalog), phone(⚠), grid, power(97), battery hours | STATION 9, 6 (new) | photo, logo | 'readiness card': Winlink RMS/P2P, VARA/ARDOP/Packet, APRS, generator, go-kit, ICS-100/200/700/800, SKYWARN |
| 220 | club-card | N | B | R: club(46), club_call(188); o: venue, datetime (meeting), repeater(194), url2, qr, ⚠address | STATION 10 (new) | logo |  |
| 221 | repeater-card | N | B | R: repeater(194) call, freq(11), tone_hz(195); o: offset (⚠ via freq_r), grid, latlon, club, note, trustee call | STATION 11 (new) | none |  |
| 222 | field-station-plan | N | B | R: call, grid8(49), freq ×n, power(97), antenna(99); o: datetime, power source (flags), note | STATION 3, 12 (new) | map(dyn) | portable/Field Day station plan |

**Satellite** (4 E / 2 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 230 | sat-qso | E | A | R: sat_name(178), their_call, date, utc, band/mode; o: grid, their_grid, max_el(35), uplink(37), downlink(38), sat_mode(36→⚠twin) | SAT 1–3 (+4–8 carried, 9–13 new) | none |  |
| 231 | sat-pass-plan | E | A | R: sat_name, sat_pass_start(179), sat_pass_end(180), max_el(35); o: aos_az(181), los_az(182), tca_utc(⚠), doppler(183), uplink, downlink, tone_hz(195), grid | SAT 3, 10 (new), 11 (new) | none | AOS / TCA / LOS, max elevation, azimuths [S20] |
| 232 | sat-log | E | B | R: sat_name, log_rows(96) | LOG 7, 11–15 | none |  |
| 233 | iss / sstv-receipt | E | B | R: sat_name, utc, photo(172); o: mode, note | SAT 5 (carried) | hero(photo) |  |
| 234 | sat-status-report | N | B | R: sat_name, utc, heard_status(⚠), grid; o: freq, note | SAT 12 (new) | none | 'heard / telemetry only / no signal' reports; the category list is from memory of the AMSAT status pages and needs verifying |
| 235 | rover-sked | N | C | R: sat_name, grid(4), datetime(105) pass; o: grid8, note | SAT 13 (new) | map(dyn) |  |

**Events** (7 E / 6 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 180 | event-card | E | A | R: event_name(184), venue(25), date(5); o: utc, url2(174), qr(173), club(46) | EVENT 1–4 (+5–8 carried, 9–14 new) | hero, logo |  |
| 181 | eyeball | E | A | R: event(24) or event_name, venue, their_call, date; o: qth, grid, photo | EVENT 1–4 (+5–8 carried, 9–14 new) | hero(photo) | aliases 25–26 |
| 182 | hamfest | E | A | R: event_name, venue, date, club(46); o: date_end(107), url2, qr, ⚠address | EVENT 1–4 (+5–8 carried, 9–14 new) | hero, logo |  |
| 183 | special-event station | E | A | R: event_name, date, date_end(107), call, qsl_req(44); o: freq ×4, qsl_via, certificate offer | EVENT 5–6 (carried), 3 | hero(corner) |  |
| 184 | public-service checkpoint | E | B | R: checkpoint(185), bib(186), utc(6), status(150); o: note | EVENT 4, 12 (new) | none |  |
| 185 | participant-tracking | E | B | R: bib(186), checkpoint(185), eta(187); o: latlon(50) | EVENT 4, 11 (new) | none | Winlink Race Tracker is the same job [S7] |
| 186 | club-meeting | E | B | R: club(46), venue, datetime(105); o: note, url2, ⚠address | EVENT 10 (new), 3 | logo(dyn) |  |
| 187 | public-service-request | N | B | R: event_name, venue, datetime(105), duration(106), club(46)/agency; o: persons (volunteers requested), note, call, phone(⚠) | EVENT 3 | none | Oregon-style public event request (agency, requested personnel, event, location, time, duration, operations, services, authorisation) [S7] |
| 188 | event-schedule | N | C | R: event_name, rows of time + item (⚠rows table via form) | EVENT 14 (new) | none | agenda / run-of-show |
| 189 | special-event-listing | N | B | R: call, club(46), qth/state, datetime(105)+datetime_end(⚠) (UTC), message2 ≤ 60 chars, freq ×4, qsl_req(44) certificate or QSL; o: ⚠address, name, phone(⚠), email(⚠G1) | EVENT 3 | none | ARRL Special Events Application: town/state, sponsor, call, start/end UTC, 60-character statement, four frequencies, certificate or QSL, QSL address, contact [S19] |
| 190 | hamfest-listing | N | B | R: event_name, club, venue, date, date_end; o: freq (talk-in), admission (text), VE session (bool 55), url2, phone(⚠) | EVENT 9 (new), 3 | hero(corner) |  |
| 191 | ve-session-notice | N | B | R: club(46) sponsor, venue, datetime(105); o: phone(⚠), email(⚠G1), note (walk-ins, fee) | EVENT 3, 9 | none |  |
| 192 | volunteer-shift | N | C | R: event_name, ics_position(143)/role, datetime(105), datetime_end(⚠); o: call, tactical | EVENT 4, 12 (new) | none |  |

**Contest** (11 E / 5 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 80 | contest-qso | E | A | R: call, contest_id(92), exch_s2(90)/exch_r2(91), serial_s/r(80/81); o: category(93) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none |  |
| 81 | contest-log | E | A | R: log_rows(96), contest_id, claimed_score(94); o: multipliers(95), category | LOG 1–7, 11–15 | none |  |
| 82 | field-day | E | A | R: call, fd_s(86), fd_r(87); o: section_s(82), club | CONTEST 1–6 (+7–14 carried from QSL catalog) | hero(collapse) | class A–F + section; see 2.5 |
| 83 | winter-field-day | E | B | R: call, fd_s, fd_r (class H/I/O/M) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none |  |
| 84 | sweepstakes | E | B | R: call, ss_s(84), ss_r(85) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none | serial, precedence Q/A/B/U/M/S, check, section |
| 85 | cqww | E | A | R: call, cqww_s(88), cqww_r(89) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none |  |
| 86 | serial-contest (generic) | E | A | R: call, serial_s(80), serial_r(81); o: rst | CONTEST 1–6 (+7–14 carried from QSL catalog) | none | RST + serial: CQ WPX, IARU Field Day, REF, Helvetica … [S18] |
| 87 | state-qso-party | E | B | R: call, county(53), state(52), serial; o: their_county(59) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none |  |
| 88 | name-state sprint (NAQP-style) | E | B | R: call, name(2), state(52); o: their_name(14) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none |  |
| 89 | vhf-contest (grid) | E | B | R: call, grid(4), their_grid(13); o: distance_km(197) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none |  |
| 90 | contest-score / certificate | E | B | R: call, claimed_score(94), category(93); o: multipliers(95), rank(⚠G9 in QSL catalog) | CONTEST 1–6 (+7–14 carried from QSL catalog) | corner(seal) |  |
| 91 | iaru-hf | N | B | R: call, exch_s2(90) with RST + ITU zone **or society abbreviation (⚠gen_exch bit, G47)**; o: itu_zone(57) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none | IARU HF: RST + zone or HQ society [S18] |
| 92 | arrl-dx | N | B | R: call, exch_s2 with RST + state/province **or power** (role-dependent); o: state(52), power(97) | CONTEST 1–6 (+7–14 carried from QSL catalog) | none | W/VE send power, DX sends state (not in the sources checked beyond [S18]; verify against current rules) |
| 93 | contest-entry-summary | N | B | R: call, contest_id, category(93), claimed_score(94); o: operators(⚠G4), club(46), club_call(188), note(175) soapbox, address(⚠G1) | CONTEST 15 (new) | logo(dyn) | Cabrillo header block as a card; export mapping G48 |
| 94 | multiplier-sheet | N | C | R: contest_id, multipliers(95); o: log_rows(96) per band | CONTEST 17 (new) | none | worked/needed mults grid |
| 95 | field-day-summary | N | B | R: call, fd_s(86), category(93); o: counts by CW/Digital/Phone (⚠count×3), power source flags (⚠G41), bonus checklist (⚠G41), claimed_score(94) | CONTEST 15 (new) | none | ARRL Field Day Summary Sheet: classes A–F, QSO counts ×2 points, site bonus points [S18] |

**CQ and QSO** (15 E / 5 N)

| id | name | S | tier | fields | styles | art | note |
|---|---|---|---|---|---|---|---|
| 40 | cq | E | A | R: call(1), freq(11), mode(8); o: grid(4), message(23) | CQ 1–4 | none | default CQ |
| 41 | cq-dx | E | B | R: call, freq, mode, cq_zone(56); o: freq_r(108) listening split, message | CQ 1–4 | none |  |
| 42 | cq-pota | E | A | R: call, park(62), freq, mode; o: park2–8, grid, message | CQ 1–4 | badge | reference badge via logo region |
| 43 | cq-sota | E | B | R: call, summit(70), freq, mode; o: elev_m(43) | CQ 1–4 | badge |  |
| 44 | cq-contest | E | B | R: call, contest_id(92), freq, mode; o: exch_s2(90) | CQ 1–4 | none |  |
| 45 | cq-net | E | A | R: net_name(125), net_freq(131), net_start(132); o: net_control(126), net_type(134), repeater(194), tone_hz(195) | CQ 1–4 | logo(dyn) | the call that opens a net; also the invitation card |
| 46 | qso-exchange | E | A | R: call, their_call(12), rst_s(9); o: name, qth, grid, rst_r(10), rig, ant | QSO 1–4 | none |  |
| 47 | signal-report | E | A | R: their_call, rst_s \| snr_s(102); o: freq, note(175) | QSO 1–4 | none |  |
| 48 | sked-request | E | B | R: their_call, sked_time(192), sked_freq(193), mode; o: note | QSO 1–4 | none |  |
| 49 | sked-confirm | E | B | R: their_call, sked_time, sked_freq | QSO 1–4 | none |  |
| 50 | station-info-exchange | E | B | R: their_call; o: rig(98), antenna(99), power(97), antenna_height_m(100) | QSO 1–4 | none |  |
| 51 | 73-closing | E | B | R: their_call; o: message2(176), qsl_req(44) | QSO 1–4 | none |  |
| 52 | qrz?-reply / call-back | E | B | R: their_call, freq | QSO 1–4 | none |  |
| 53 | qsy | E | B | R: their_call, freq_r(108); o: mode_r(110), utc(6) | QSO 1–4 | none |  |
| 54 | test / beacon | E | B | R: call, grid, freq; o: power, beacon_s(169) | QSO 1–4 | none |  |
| 55 | cq-sat | N | B | R: call, sat_name(178), sat_mode(⚠sat_mode_e), grid; o: uplink(37), downlink(38), tone_hz(195), pass_utc(48) | CQ 1–4 + new 6 | none |  |
| 56 | cq-repeater / monitoring | N | B | R: call, repeater(194), freq; o: tone_hz(195), message | CQ 1–4 | none |  |
| 57 | traffic-call (QTC) | N | B | R: call, qtc(130), freq; o: net_name, precedence(136) | CQ 1–4 | none | 'any station for traffic': the call before a net or a relay |
| 58 | qsl-request | N | B | R: their_call, qsl_route(112); o: qsl_via_call(111), note | QSO 1–4 | none | one-line 'please confirm' after a QSO; no card art |
| 59 | qsp-relay-request | N | C | R: their_call, addressee(140), message2; o: freq | QSO 1–4 | none | relay a short message through a third station |

### 2.7 Styles

The 46 existing rows are the ADR's styles (ids as in ADR §7.1); the 66 new rows continue each set after the ids the QSL catalog already used. Bold = new. 'compact' says how the set meets ADR §7.1 (every set has a compact or kv style): a style that **is** compact, one that switches to compact by a style-switch, or its own compact twin.

| set | id | style | orient. | archetype | fields | art regions | compact | S | tier | note |
|---|---|---|---|---|---|---|---|---|---|---|
| FORM | 1 | form-official | L/P per form | block-for-block form: numbered blocks, official order, empty boxes drawn | every dictionary field of the form, with block numbers; extras (e.g. ICS 214 fields 13–14) not drawn as blocks | none | own (form-compact) | E | A | mandatory for every form (ADR §7.1). Needs the layout descriptor (G24); the current §32.6 renderer draws labelled rows and grids, not the paper geometry |
| FORM | 2 | form-compact | L/P | filled fields only, label : value, tables only with values | filled fields | none | is compact | E | A | slow-path style; measured form bodies: ICS 213 filled 140 B, reply 66 B, radiogram 119 B, SKYWARN 79 B [M] |
| FORM | 3 | **form-phone** | P (360 px) | single-column cards per block, tap to expand, tables as stacked rows | filled and empty fields, grouped by block | none | switch (density) | N | A | for composing and reading on a phone; not for print |
| FORM | 4 | **form-thread** | P | original summary + reply blocks + ack/approve chips in REF order | parent id/title, reply fields (e.g. ICS 213 blocks 9–10), approvals | none | switch | N | A | renders REF relations (reply, ack, approve) so the reply sits under the original |
| FORM | 5 | **form-blank-print** | L/P per form | official layout with **empty** fields and extra blank rows for pen | no values | none | n/a (export only, never on air) | N | B | 'print a blank' for go-kits (editor export); same geometry as form-official |
| FORM | 6 | **form-summary-card** | L | inbox/preview card: form code, to/from, subject, time, drill flag | code, 2–3 key fields per form (declared in the dictionary), drill(⚠G29) | none | is compact | N | A | thumbnails and lists; also the notification text |
| NET | 1 | checkin-compact | L | one line: call, name, location, traffic flag | net_checkin(127), net_name(125) | none | is compact | E | — | ADR style 1 |
| NET | 2 | roster-P | P | table of check-ins | net_roster(128), qni, qtc, net_control | none | own (roster-compact) | E | — | ADR style 2 |
| NET | 3 | preamble-P | P | script/preamble page | net_name, net_control, net_freq, net_start, note | none | switch | E | — | ADR style 3 |
| NET | 4 | report-L | L | net summary | qni, qtc, duration, net_control | none | switch | E | — | ADR style 4 |
| NET | 6 | **checkin-card-L** | L | 'checked in to NET at HHMMZ' confirmation, big call | net_checkin, net_name, datetime, band, transport, drill | logo(dyn) | switch | N | A | the receipt an operator keeps; pairs with templates 107–108 |
| NET | 7 | **traffic-list-P** | P | list sorted by precedence, then addressee | qtc, rows precedence(136) + addressee(140) | none | switch | N | B | gives template 103 a style (G42) |
| NET | 8 | **schedule-board-L** | L | weekly grid of nets by day, time, frequency | net_name, net_dow, net_start, net_freq, repeater, tone_hz | logo(dyn) | switch | N | B | gives template 104 a style |
| NET | 9 | **roster-compact** | L | one row per station, no borders | net_roster rows | none | is compact | N | A | slow-path roster |
| NET | 10 | **net-log-sheet-P** | P | print grid of rows (call, name, location, time, traffic, notes) with header (NCS, backup NCS, title, date and time range) | net_roster rows, net_control, backup_control, net_start/end | none | own | N | B | the paper net log; the Winlink Radio Net Log has the same header fields and a row grid [M][S7] |
| NET | 11 | **announcement-banner-L** | L | banner with one message | message2, net_name, date | none | switch | N | C |  |
| EMCOMM | 1 | status-board-L | L | tiles with status colour per tactical | tactical, status, persons, capacity, resource_need | logo(dyn) | switch | E | — | ADR style 1 |
| EMCOMM | 2 | compact-P | P | text lines | any EMCOMM fields | none | is compact | E | — | ADR style 2 |
| EMCOMM | 3 | **chip-compact** | strip | one line plus status colour | status, tactical/call, datetime | none | is compact | N | A | acks, availability, station status |
| EMCOMM | 4 | **welfare-card-L** | L | large warm 'I AM SAFE' text card | name, qth/state, message2, their_name | sticker(check) | switch | N | A | big type, high contrast, no map |
| EMCOMM | 5 | **status-tiles-L** | L | grid of utilities with OK / impaired / out colours and icons | states(⚠G41), latlon/qth | none | switch | N | B | colour never the only signal: text label + icon |
| EMCOMM | 6 | **hospital-board-L** | L | facility header + beds/ED/diversion/power tiles | tactical, status, capacity, occupancy, states | logo(dyn) | switch | N | B |  |
| EMCOMM | 7 | **damage-card-L** | L | photo hero + address + condition badge + map pin | latlon, damage_level, structure, photo | hero(photo) | switch | N | A |  |
| EMCOMM | 8 | **sitrep-P** | P | sections: situation, damage, needs, next | incident, status, damage, persons, note | none | switch | N | A |  |
| EMCOMM | 9 | **tally-board-L** | L | four START-colour counters | triage_red/yellow/green/black | none | switch | N | B | no patient names |
| EMCOMM | 10 | **tactical-assign-L** | L | assignment slip: tactical, position, frequency | tactical, ics_position, call, freq | none | switch | N | A |  |
| EMCOMM | 11 | **callout-response-L** | L | big AVAILABLE / ETA / NOT AVAILABLE | call, status, eta, capabilities | none | switch | N | B |  |
| EMCOMM | 12 | **resource-request-L** | L | item, quantity, where, by when, priority | resource_need, incident, priority, eta | none | switch | N | A |  |
| EMCOMM | 13 | **delivery-slip-L** | L | delivered at time by method; relayed to | REF deliver, datetime, relayed to | none | switch | N | B |  |
| WX | 1 | wx-L | L | event + time + place + details | wx_event, wx_time, latlon, note | none | switch | E | — | ADR style 1 |
| WX | 2 | wx-compact | L | text lines | any WX fields | none | is compact | E | — | ADR style 2 |
| WX | 3 | wx-map-L | L | map hero with report pin | wx_event, latlon, map | map(dyn) | switch | E | — | ADR style 3 |
| WX | 4 | **spotter-card-L** | L | WHO / WHAT / WHEN / WHERE blocks | wx_event, wx_time, latlon, hail_size, wind, damage, obs_id, wx_basis | none | switch | N | A | mirrors the NWS reporting order [S15] |
| WX | 5 | **wx-station-L** | L | gauges: temperature, wind rose, pressure trend | temp_c, wind, pressure, humidity, dew_c, precip_mm | none | switch | N | B |  |
| WX | 6 | **precip-gauge-L** | L | gauge bars for rain, snow, snow depth | precip_mm, snow_cm, snow_depth_cm, swe_mm | none | switch | N | B |  |
| WX | 7 | **wx-damage-photo-L** | L | photo hero + damage line + pin | damage, photo, latlon | hero(photo) | switch | N | B |  |
| WX | 8 | **alert-banner-L** | L | warning-colour banner: phenomenon, area, expires | vtec, county, datetime, datetime_end | none | switch | N | B | default theme 32 weather-alert |
| WX | 9 | **wx-summary-P** | P | counts per event type | counts, date, duration | none | switch | N | C |  |
| WX | 10 | **flood-gauge-L** | L | depth ruler + trend arrow | flood_depth_cm, flood_trend, latlon | none | switch | N | A |  |
| STATUS | 1 | status-L | L | status line + position | aprs_status, latlon | none | switch | E | — | ADR style 1 |
| STATUS | 2 | position-map-L | L | map hero with symbol | aprs_symbol, latlon, course, speed | map(dyn) | switch | E | — | ADR style 2 |
| STATUS | 3 | compact | L | text lines | any STATUS fields | none | is compact | E | — | ADR style 3 |
| STATUS | 4 | **i-am-ok-L** | L | big 'I AM OK' + place + time | status, latlon/qth, note, drill | none | switch | N | A | large type, no map required |
| STATUS | 5 | **object-map-L** | L | object symbol and name callout on a map | object_name, aprs_symbol, latlon | map(dyn) | switch | N | B |  |
| STATUS | 6 | **aprs-wx-compact** | L | one APRS weather line | wind, temp_c, precip_mm, humidity, pressure | none | is compact | N | B |  |
| STATUS | 7 | **help-card-L** | L | high-visibility card; location in decimal degrees and MGRS; 'not a distress service' line | status, latlon, persons, resource_need, phone, drill | none | switch | N | B | default theme 20 high-vis |
| STATUS | 8 | **track-L** | L | track line on a map + distance, duration | latlon ×2, distance_km, duration, track | map(dyn) | switch | N | C |  |
| STATUS | 9 | **bulletin-banner** | L | banner text | message2, bulletin id | none | switch | N | C |  |
| STATUS | 10 | **beacon-chip** | strip | battery, volts, beacon interval | battery, supply_v, beacon_s | none | is compact | N | B |  |
| STATION | 1 | station-L | L | identity + gear | call, name, qth, grid, rig, antenna, power, logo | logo(dyn) | switch | E | — | ADR style 1 |
| STATION | 2 | business-card | L (3.5×2 in) | card with QR | call, name, club, url2, qr | logo(dyn), qr | switch | E | — | ADR style 2 |
| STATION | 3 | shack-P | P | equipment list | rig, antenna, equip list | none | switch | E | — | ADR style 3 |
| STATION | 4 | bio-P | P | bio page | name, age_or_year_lic, note, photo | hero(photo) | switch | E | — | ADR style 4 |
| STATION | 5 | **business-card-P** | P (2×3.5 in) | vertical card | call, name, url2, qr | logo(dyn), qr | switch | N | B |  |
| STATION | 6 | **badge-card-P** | P (ID badge) | photo, name, call, position, valid until, QR | name, call, ics_position, photo, date_end, qr | hero(photo), logo(dyn), qr | switch | N | A | ARES / CERT credential card; **never a credential on its own**: the signature (ADR 0004) is what a checkpoint trusts |
| STATION | 7 | **bio-L** | L | bio with side photo | name, note, photo | sidebar(photo) | switch | N | C |  |
| STATION | 8 | **shack-photo-L** | L | photo hero with equipment overlay | photo, rig, antenna | hero(photo) | switch | N | A |  |
| STATION | 9 | **emcomm-profile-P** | P | readiness checklist with badges | capabilities, training, ics_position, power | logo(dyn) | switch | N | A |  |
| STATION | 10 | **club-card-L** | L | club identity + meeting | club, club_call, venue, datetime, repeater | logo(dyn) | switch | N | B |  |
| STATION | 11 | **repeater-card-L** | L | freq, offset, tone, location | repeater, freq, tone_hz, latlon | none | switch | N | B |  |
| STATION | 12 | **station-compact** | L | text lines | call, name, qth, grid, rig | none | is compact | N | A | ADR §7.1 rule: every set has a compact style, STATION has none (G42) |
| SAT | 1 | sat-L | L | satellite panel | sat_name, mode, up/down, max_el | none | switch | E | — | ADR style 1 |
| SAT | 2 | sat-P | P | satellite panel | as sat-L | none | switch | E | — | ADR style 2 |
| SAT | 3 | pass-plan-L | L | AOS/TCA/LOS timeline | sat_pass_start/end, aos_az, los_az, max_el | none | switch | E | — | ADR style 3 |
| SAT | 9 | **sat-compact** | L | text lines | sat_name, pass start/end, max_el, up/down | none | is compact | N | A | missing compact style (G42) |
| SAT | 10 | **pass-table-P** | P | table of several passes | rows of AOS, TCA, LOS, max_el, azimuths | none | switch | N | A |  |
| SAT | 11 | **sat-polar-L** | L | polar sky plot of the track | aos_az, los_az, max_el, tca | chart(dyn) | switch | N | B |  |
| SAT | 12 | **sat-status-L** | L | status chip + time + grid | heard_status, utc, grid | none | switch | N | B |  |
| SAT | 13 | **rover-sked-L** | L | grid + pass + time | grid, sat_name, datetime | map(dyn) | switch | N | C |  |
| EVENT | 1 | eyeball-L | L | meeting card | event, venue, their_call | hero(photo) | switch | E | — | ADR style 1 |
| EVENT | 2 | eyeball-P | P | meeting card | as above | hero(photo) | switch | E | — | ADR style 2 |
| EVENT | 3 | event-L | L | announcement | event_name, venue, date | hero | switch | E | — | ADR style 3 |
| EVENT | 4 | checkpoint-compact | L | one-line checkpoint log | checkpoint, bib, utc, status | none | is compact | E | — | ADR style 4 |
| EVENT | 9 | **hamfest-flyer-P** | P | flyer: date, place, talk-in, admission, VE session, tailgate | event_name, venue, date, club, freq, admission, qr | hero(corner), sticker | switch | N | A |  |
| EVENT | 10 | **meeting-card-L** | L | club meeting reminder | club, venue, datetime, note | logo(dyn) | switch | N | B |  |
| EVENT | 11 | **tracker-board-L** | L | bib rows by checkpoint with ETA | bib, checkpoint, eta | none | switch | N | B |  |
| EVENT | 12 | **checkpoint-log-P** | P | print log of bibs by time | checkpoint, bib, utc | none | own | N | B | public-service log sheet |
| EVENT | 13 | **event-poster-P** | P | art-forward poster | event_name, date, venue, qr | hero, background | switch | N | C |  |
| EVENT | 14 | **schedule-L** | L | agenda timeline | rows time + item | none | switch | N | C |  |
| CONTEST | 1 | contest-L | L | exchange table | call, contest_id, exch_s2/r2, serial | none | switch | E | — | ADR style 1 |
| CONTEST | 2 | contest-P | P | exchange table | as contest-L | none | switch | E | — | ADR style 2 |
| CONTEST | 3 | fd-L | L | Field Day exchange | fd_s, fd_r, section_s | hero(collapse) | switch | E | — | ADR style 3 |
| CONTEST | 4 | ss-L | L | Sweepstakes exchange | ss_s, ss_r | none | switch | E | — | ADR style 4 |
| CONTEST | 5 | certificate-L | L | certificate | claimed_score, category, multipliers | corner(seal) | switch | E | — | ADR style 5 |
| CONTEST | 6 | compact | L | text lines | call, contest_id, exch | none | is compact | E | — | ADR style 6 |
| CONTEST | 15 | **contest-summary-P** | P | entry summary / Field Day summary: counts by mode × band, bonus checklist, score | claimed_score, category, counts, flags | none | switch | N | B |  |
| CONTEST | 16 | **rate-sheet-L** | L | QSO rate by band and hour (bars) | log_rows, duration | chart(dyn) | switch | N | C |  |
| CONTEST | 17 | **mult-sheet-L** | L | worked/needed multiplier grid | multipliers, log_rows | none | switch | N | C |  |
| CONTEST | 18 | **score-board-L** | L | live score: QSOs, mults, score, by band | claimed_score, multipliers, qso_count | none | switch | N | C |  |
| LOG | 1 | classic-log-L | L | table (multi-QSO) | qsos / qsos2 rows | none | switch | E | — | ADR style 1 (styles 8–10 carried from the QSL catalog) |
| LOG | 2 | dx-log-L | L | table + DX badge | qsos / qsos2 rows | logo(dyn) | switch | E | — | ADR style 2 (styles 8–10 carried from the QSL catalog) |
| LOG | 3 | pota-log-L | L | table + park badge | qsos / qsos2 rows | logo(dyn) | switch | E | — | ADR style 3 (styles 8–10 carried from the QSL catalog) |
| LOG | 4 | log-P | P | table | qsos / qsos2 rows | none | switch | E | — | ADR style 4 (styles 8–10 carried from the QSL catalog) |
| LOG | 5 | log-compact | L | table (compact) | qsos / qsos2 rows | none | is compact | E | — | ADR style 5 (styles 8–10 carried from the QSL catalog) |
| LOG | 6 | contest-log-L | L | table + score | qsos / qsos2 rows | none | switch | E | — | ADR style 6 (styles 8–10 carried from the QSL catalog) |
| LOG | 7 | sat-log-L | L | table + sat columns | qsos / qsos2 rows | none | switch | E | — | ADR style 7 (styles 8–10 carried from the QSL catalog) |
| LOG | 11 | **log-wide-L** | L | many columns: frequency, power, grid, notes | qsos2 columns incl. freq, grid, power | none | switch | N | B |  |
| LOG | 12 | **log-cabrillo-L** | L | Cabrillo column order: freq, mode, date, time, call, sent, received | qsos2 with exch | none | switch | N | A | matches the contest submission order [S18]; see export mapping G48 |
| LOG | 13 | **log-sheet-P** | P | ADIF-like detail per row: grid, name, comment, QSL status | qsos2 full column set | none | switch | N | C |  |
| LOG | 14 | **log-summary-L** | L | counts by band and mode, DXCC count | qso_count, grid_square_count, counts | chart(dyn) | switch | N | C |  |
| LOG | 15 | **log-tally-P** | P | net check-in tally, traffic flags | net_roster rows | none | switch | N | C |  |
| CQ | 1 | cq-L | L | CQ banner + frequency | call, freq, mode, grid, message | none | switch | E | — | ADR style 1 (style 5 cq-sstv carried) |
| CQ | 2 | cq-P | P | as cq-L portrait | as cq-L | none | switch | E | — | ADR style 2 (style 5 cq-sstv carried) |
| CQ | 3 | cq-banner | L | wide banner | call, freq, mode | none | switch | E | — | ADR style 3 (style 5 cq-sstv carried) |
| CQ | 4 | cq-compact | L | one line | call, freq, mode | none | is compact | E | — | ADR style 4 (style 5 cq-sstv carried) |
| CQ | 6 | **cq-sat-L** | L | CQ with satellite badge, up/down | sat_name, sat_mode, uplink, downlink, grid | logo(dyn) | switch | N | B |  |
| CQ | 7 | **cq-ref-badge-L** | L | CQ with reference badge (park, summit, island) | park/summit/other_ref, freq | badge(dyn) | switch | N | B |  |
| QSO | 1 | exchange-L | L | two-way exchange | their_call, rst_s, name, qth | none | switch | E | — | ADR style 1 (styles 5–7 SSTV carried) |
| QSO | 2 | exchange-P | P | as exchange-L portrait | as exchange-L | none | switch | E | — | ADR style 2 (styles 5–7 SSTV carried) |
| QSO | 3 | compact | L | one line | their_call, rst_s | none | is compact | E | — | ADR style 3 (styles 5–7 SSTV carried) |
| QSO | 4 | report-card | L | signal report card | their_call, rst, snr, freq | none | switch | E | — | ADR style 4 (styles 5–7 SSTV carried) |
| QSO | 8 | **sked-card-L** | L | time and frequency, big | sked_time, sked_freq, mode, note | none | switch | N | B | templates 48–49 |

**Carried styles not repeated:** see §1 ('Carried, not repeated'); ids in §4.2.

### 2.8 Counts and id priority

| quantity | existing | new | total |
|---|---|---|---|
| Slot-based templates (non-form) | 66 | 48 | 114 |
| Form-class templates (120–131, 161; aliases 150–159) | 13 | 10 | 23 |
| **All templates in scope** | **79** | **58** | **137** |
| Styles | 46 | 66 | 112 |
| Forms in dictionary 4 | 10 | 60 | 70 |
| Regional/agency forms deferred (D7) | — | — | 53 |
| Provisional slots (`drill` at 199; 231–271) | — | 42 | 42 |
| Gaps (G24–G51, G45 withdrawn) | — | 27 | 27 |

**New items by tier** (templates exclude the 10 form aliases; styles with tier '—' are existing):

| tier | new templates | new styles | new forms |
|---|---|---|---|
| A | 7 | 22 | 10 |
| B | 28 | 30 | 16 |
| C | 13 | 14 | 34 |

**Priority order for implementation (ids first):**

1. **P0 plumbing:** drill flag (slot 199), type 62/63, G42 style fixes, form carrier (120 + `form_id`), checkbox/sign/required in the dictionary (G25, G26, G30).
2. **Tier A forms:** ICS 202, 203, 204, 213RR, 210, HICS 213, ARC Daily Shelter, FSR, Damage Survey, Hospital Status (aliases 150–159), plus the editor workflow in §3.
3. **Tier A native templates:** net-checkin-full (107), flood-report (168), winter-wx-report (169), i-am-ok card (204), help-request (209), emcomm-profile (219), tactical/resource cards (EMC 8, 10, 12), contest and CQ gaps (§2.6).
4. **Tier B:** the rest of the HICS/ARC/CERT forms, APRS object/weather, station cards, sat status, club/repeater cards.
5. **Tier C:** everything else and regional forms.

## 3. Forms in the editor: what's needed

**Scope.** A Forms workflow inside the card editor, not a new app: *pick a form → fill generated fields → preview official vs compact with cost → save/send as a file → receive/view → reply that references the original → export PDF/print.* I did not inspect the editor's code, so "today" means what the ADR and spec require; the implementer should mark which items already exist.

### 3.1 Workflow

| step | what the operator does | what the editor needs | depends on |
|---|---|---|---|
| W1 Pick | opens Forms; sees **Favourites**, **Recent**, categories (ICS, Hospital, Red Cross, Weather, Radiogram, Logs), search by code or name ('213', 'medical') | catalog metadata (category, tier, tags); a 'Tier A only' default; unknown-form handling | G37, G32 |
| W2 Fill | gets a form generated from the dictionary: grouped by official block, number shown (`7. Message`) | one widget per value type: text, date/time with 'now' and UTC/local shown, freq with band check, enum picker, lat/lon with map pick and MGRS/grid shown, table grid, checkbox, sign block, figure | G25, G26, G27, G36 |
| W3 Validate | sees red/amber marks as they type; send is blocked on a required miss | `required`, `required_if`, ranges, computed (radiogram check, row counts, page count) | G30 |
| W4 Mark | chooses **Real / Exercise / Test** before send | explicit choice, banner in every style | G29 |
| W5 Preview | toggles **form-official / form-compact / form-phone**; sees page count, byte size, frames, airtime at the chosen FM/HF mode | live size from the real encoder (not an estimate), §33 airtime formula, warn over a user threshold | G24 |
| W6 Save / send | saves a `.scribe` file; sends by any path (audio, file share, Winlink attachment); **autosaves a draft** | draft store; 'send as file' always available (the weak-link path) | — |
| W7 Receive | opens a file/audio; sees the form in the official layout, with 'Exercise' banner if marked; unknown edition shows raw fields | viewer from the same layout descriptor; edition check | G24, G31 |
| W8 Reply | taps **Reply**; the reply form opens pre-filled (ICS 213: reply block only); sends 66 B-class message referencing the original | REF `reply` with form-field selector; thread view; **Approve** creates a signed `approve` | G26, G28 |
| W9 Export | **PDF** of the official layout (letter, landscape, 17×11 as the form requires), **print**, **blank** for the go-kit, **copy as Winlink text**, **CSV** for table rows | PDF render from the layout descriptor (or FEMA AcroForm fill), print CSS, text exporter | G24, G51 |

### 3.2 What must exist, by component

| component | needed | status in ADR/spec at f16456f |
|---|---|---|
| form dictionary | layout, required, validators, edition, meta, checkbox, sign, figure, table typing (G24–G27, G30, G31, G36, G37) | **missing**; dictionary has 10 forms and 10 value types |
| encoder | form body `u form_id, u nfields, (field_id, value)…` and edition | exists (sizes measured [M]); edition missing |
| renderer | official (geometry), compact, phone, thread, blank, summary styles | compact and a labelled-row official exist; geometry missing |
| REF | field selector, approve/deliver | partly: reply, ack, supersede only |
| exchange | Winlink text + XML, FLmsg ASCII, FEMA PDF | none (G51) |
| safety | drill banner, PII warning, 'not encrypted' notice | none (G29, G50) |

### 3.3 Acceptance tests (all with fictional data; numbers are the f16456f measurements and must be re-taken by the test, not hard-coded without a tolerance rule)

| id | test | pass criterion |
|---|---|---|
| AT-F01 | Open the picker with an empty profile | lists Tier A forms (≥10) first; search '213' returns ICS 213, ICS 213RR, HICS 213, ARC 213 |
| AT-F02 | Pick ICS 213, fill from the invented example (To: Pat Doe / Shelter 2, From: N0CALL, Subject: Cots, Message: 12 cots needed) | encoded body equals the golden bytes; size within ±2 B of the measured 140 B (differences explained) |
| AT-F03 | Leave 'To' empty and press Send | send disabled; error names block 2 |
| AT-F04 | Radiogram: type text of 27 words | check shows 27; changing a word never changes it; 28 words → 28; non-numeric 'ARL' texts count per ARRL rule [S10] |
| AT-F05 | Set precedence EMERGENCY and HX list version 2025-11-16 | label for HXA reads the revised text; a message made with the old table version shows the old label (G34) |
| AT-F06 | Switch Preview from official to compact | page count shown only for official; byte size identical; no field lost |
| AT-F07 | ICS 205 with 11 channel rows | official preview shows 1 form page (landscape) with a continuation header or a clear 'extends to page 2' marker |
| AT-F08 | ICS 211 official preview | page size 17×11, 17 numbered blocks drawn, no clipping at 100% zoom |
| AT-F09 | Airtime line for the 140 B example at FM bulletin mode 16 (80 B/frame) | frames = ceil(size/80); seconds = (frames×7+2)×0.18 for the actual size incl. envelope; value shown to 0.1 s |
| AT-F10 | Mark Exercise and render all styles | banner `EXERCISE – NOT REAL` present in official, compact, phone and thread; absent when Real |
| AT-F11 | Send without choosing Real/Exercise/Test (Tier A) | blocked until chosen; choice remembered for the session only |
| AT-F12 | Save as file, reload, compare | byte-identical re-save; the draft survives an app kill |
| AT-F13 | Receive an ICS 213 and tap Reply | reply form shows only blocks 9–10; sent bytes ≈ the measured 66 B; REF points at the original id and block 7 |
| AT-F14 | Reply, then Approve by a second station | `approve` is a separate signed message; the viewer shows both names with the right wording (not 'signed by approver' when it is typed text) |
| AT-F15 | Receive a form with an unknown edition | opens with a banner; unknown fields listed raw; nothing dropped |
| AT-F16 | Receive a form id ≥ 256 (third-party) with no dictionary | shows 'unknown form 3:77' with the raw field list and an install hint; never crashes |
| AT-F17 | Export ICS 213 to PDF | letter portrait, 10 blocks, text readable at 100%, signature boxes empty, file < 200 KB |
| AT-F18 | Export ICS 205 to PDF | landscape letter |
| AT-F19 | 'Blank' export of ICS 214 | official layout, all fields empty, two form pages |
| AT-F20 | 'Copy as Winlink text' for the ICS 213 example | text opens in Winlink Express as a message body; structure matches the pack's text template (field labels in order) [S7] |
| AT-F21 | SKYWARN: pick hazard 'hail' | only hail fields appear; hail size list shows the NWS comparison objects; mph kept as typed (64 stays 64) |
| AT-F22 | Welfare form (Red Cross style) | PII notice shown before send: 'Anything you send on amateur radio is public' (G50) |
| AT-F23 | Required-if: ICS 213RR priority = Urgent | requires section-chief approval name before send |
| AT-F24 | Table limits: ICS 309 with 40 rows | rows paginate in the official view, header repeats, total rows shown, size warning past the frame threshold |
| AT-F25 | Keyboard-only and screen-reader path through W1–W9 | every step reachable; checkbox groups announced with their block number |

## 4. Id allocation (proposed, provisional)

### 4.1 Template ids

| family | new template ids (all inside existing family blocks 27–255) | count |
|---|---|---|
| CQ | 55–59 | 5 |
| CON | 91–95 | 5 |
| NET | 107–109 | 3 |
| EMC | 139–149 | 11 |
| WX | 167–172 | 6 |
| EVT | 187–192 | 6 |
| STS | 205–210 | 6 |
| STN | 219–222 | 4 |
| SAT | 234–235 | 2 |
| FORM aliases | 150–159 (Tier A forms) | 10 |

Carrier rule: forms 11–70 travel as template **120** + ext-68 form body; no id `120+n`. Third-party forms use namespaced ids ≥ 256. **The EmComm block 120–159 is then full**: ids 120–138 are used today, and the 21 spare ids (139–159) are taken by 11 native templates (139–149) and 10 form aliases (150–159). Any further EmComm template must go to 256+ (ADR: 'future') or reuse the carrier. If Matthew wants headroom, trim the aliases first (D1).

### 4.2 Style ids per set

| set | existing ADR ids | carried from QSL catalog | new ids here | new count |
|---|---|---|---|---|
| FORM | 1–2 | — | 3–6 | 4 |
| NET | 1–4 | 5 `net-cert-L` (QSL) | 6–11 | 6 |
| EMCOMM | 1–2 | — | 3–13 | 11 |
| WX | 1–3 | — | 4–10 | 7 |
| STATUS | 1–3 | — | 4–10 | 7 |
| STATION | 1–4 | — | 5–12 | 8 |
| SAT | 1–3 | 4–8 (QSL) | 9–13 | 5 |
| EVENT | 1–4 | 5–8 (QSL) | 9–14 | 6 |
| CONTEST | 1–6 | 7–14 (QSL) | 15–18 | 4 |
| LOG | 1–7 | 8–10 (QSL) | 11–15 | 5 |
| CQ | 1–4 | 5 `cq-sstv` (QSL) | 6–7 | 2 |
| QSO | 1–4 | 5–7 SSTV (QSL) | 8 | 1 |

**Check:** LOG existing ADR ids are 1–7, carried 8–10, new 11–15; CONTEST existing 1–6, carried 7–14, new 15–18. Max style id is 18, well inside 1–127 (1 B).

### 4.3 Provisional slots: `drill` at 199, others 231–271 (2-byte band)

**Reconciliation (2026-12-05, after ratification).** The first draft of this table started at 223, which collides with the QSL catalog's G16 generic art slots `art1`–`art8` (223–230). Layout now: **199** `drill` (D12, ratified), **200–222** QSL catalog, **223–230** `art1`–`art8`, **231–271** the 41 slots below. All numbers stay provisional until the ADR 0013 addendum is approved.

| slot | key | type / values | gap | used by |
|---|---|---|---|---|
| 199 | `drill` | enum real/exercise/test | G29 | all EMC, FORM, WX, STS |
| 231 | `phone` | text ≤20 | — | welfare, help card, resource request |
| 232 | `transport` | enum RF path (VHF/UHF/HF/packet/Winlink/mesh/other) | — | check-in, delivery slip |
| 233 | `service` | enum (ARES/RACES/CERT/SKYWARN/MARS/Red Cross/club/other) | — | check-in, badge |
| 234 | `capacity` | count | — | shelter, hospital |
| 235 | `occupancy` | count | — | shelter, hospital |
| 236 | `backup_control` | call | G38 | net log, net preamble |
| 237 | `relay_call` | call | — | net relay, delivery slip |
| 238 | `datetime_end` | datetime | — | events, alerts, nets |
| 239 | `humidity` | percent | — | wx station, APRS wx |
| 240 | `dew_c` | temp | — | wx station |
| 241 | `cloud_cover` | enum (clear/few/scattered/broken/overcast) | — | wx station |
| 242 | `wmo_ww` | u present-weather code | — | wx station |
| 243 | `wx_basis` | enum measured/estimated | G35 | spotter, wx |
| 244 | `snow_depth_cm` | u | — | winter report |
| 245 | `swe_mm` | u | — | winter report |
| 246 | `flood_depth_cm` | u | — | flood report |
| 247 | `ice_mm` | u | — | ice report |
| 248 | `flood_trend` | enum rising/steady/falling | G35 | flood report |
| 249 | `obs_id` | text ≤12 | G35 | spotter, CoCoRaHS-style |
| 250 | `aprs_msg_id` | text ≤5 alnum | — | APRS message |
| 251 | `object_name` | text ≤9 | — | APRS object |
| 252 | `ant_gain_dbi` | s | — | station card |
| 253 | `pos_ambiguity` | enum 0–4 | — | APRS position |
| 254 | `license_class` | enum | — | station, badge |
| 255 | `bands_ops` | flags(band) | G41 | station card |
| 256 | `modes_ops` | flags(mode) | G41 | station card |
| 257 | `capabilities` | flags (HF, VHF, packet, Winlink, mesh, generator, mobile, first aid …) | G41 | readiness card, call-out response |
| 258 | `training` | flags (ICS-100/200/700/800, SKYWARN, CERT, FEMA IS-…) | G41 | readiness card |
| 259 | `heard_status` | enum heard/worked/not heard/beacon | — | sat status |
| 260 | `tca_utc` | utc | — | pass plan |
| 261 | `sat_mode_e` | enum (V/U, U/V, L/U, FM, linear, digi, SSTV) | — | sat templates |
| 262 | `priority` | enum low/routine/urgent/immediate | — | resource request, ICS 213RR, HICS 213 |
| 263 | `vtec` | text ≤24 | — | warning relay |
| 264 | `wx_office` | text 3 (NWS WFO id) | — | spotter, warning relay |
| 265 | `damage_level` | enum affected/minor/major/destroyed | G33 | damage line |
| 266 | `structure_kind` | enum residential/business/government/infrastructure | G33 | damage line |
| 267 | `visitors` | count | — | events |
| 268 | `intensity` | enum MMI I–X | — | earthquake report |
| 269 | `qsos_cw` | count | — | FD summary |
| 270 | `qsos_digital` | count | — | FD summary |
| 271 | `qsos_phone` | count | — | FD summary |

Types: **62 `flags`** and **63 `states`** (G41), the last two reserved core ids. Style-switch **14** `coords` (decimal degrees / DM / DMS / MGRS / grid) is proposed beside the QSL catalog's key 13 `face`; it is display only, like switch 11 (units).

### 4.4 Dictionary additions

- Forms 11–70 in dictionary 4 (§2.3), value types `checkbox`, `checks`, `sign`, `figure` (G25, G26, G36), table schemas (G27), `layout`, `required`, `edition`, `meta` (G24, G30, G31, G37).
- Enum lists: `drill`, `transport`, `service`, `cloud_cover`, `flood_trend`, `damage_level`, `structure_kind`, `heard_status`, `sat_mode_e`, `priority`, `license_class`, plus the dated HX table (G34).
- Dictionary 5 (weather): `vtec` phenomena, ice and flood terms; `skywarn.events` gets the tornado ground/funnel entries (G35).

## 5. Gaps needing an ADR addendum (continuing from G23)

P0 = blocks a shippable v1 of these families; P1 = needed by Tier A/B; P2 = nice before v1.x. G45 was merged into G24 and is withdrawn (numbers kept so references hold).

| gap | pri | title | what is missing | proposal | blocks |
|---|---|---|---|---|---|
| G24 | P0 | **Form layout descriptor** | The forms dictionary is a flat field list. It has no page size, orientation, page count, block rectangles, repeating-row regions or continuation rules, so `form-official` (ADR §7.1 'drawn block for block') cannot be produced from it. §32.6 renders labelled rows only. | Add a `layout` object per form in `forms-v1.json`: `pages[]` (size, orientation), `blocks[]` (field id, number, x/y/w/h in 1/100 in), `regions[]` (tables, `max_rows`, continuation header). `form-official` draws from it; `form-compact` and `form-phone` do not need it. Optional second renderer: fill FEMA's own fillable PDF (named AcroForm fields, §1.2) for export only. | every form-official style; PDF export (editor §3) |
| G25 | P0 | **Checkbox value type** | No bool or checkbox. ICS 202, 206, 208, 211, 213RR, 221, 225 and the 201 resources table use checkboxes (§1.2); today they are `enum` Yes/No or text. | Add `checkbox` (1 bit, tri-state: unset / checked / unchecked) and `checks:<list>` (a group that stores a flag byte: ICS 202 block 6 attachments, ICS 206 aid-station boxes). Only checked items travel. | ICS 202, 206, 208, 211, 213RR, 221 |
| G26 | P0 | **Signatures and approval chains** | Signatures are plain `text`. ICS 221 has 15 signature boxes, ICS 213RR three, ICS 213 two. A typed name looks like consent but proves nothing; the SCRIBE message signature (ADR 0004) authenticates the *sender*, not a second person who 'approved'. | Add `sign` value type = typed name + position + datetime. Rule: a `sign` field is a statement by the sender, never an approval by someone else. Approval by another person is a separate signed message that REF-references the form with relation `approve` (G28). The viewer shows 'signed by sender N0CALL (typed name: Pat Doe)' versus 'approved by K4XYZ (message 7F3A, 18:42Z)'. | ICS 213, 213RR, 221, 206 |
| G27 | P1 | **Table column typing and pagination** | `table` rows are untyped text cells and unlimited. Official tables are page-limited (ICS 214: 2 form pages) and have typed columns (time, frequency, checkbox, enum). | Table schema = ordered column list with value types, `max_rows_per_page`, `header_repeat`. A `table` body stays `u n_rows` + cells; the schema supplies types. | ICS 205/205A/211/214/217A/309, Net log |
| G28 | P1 | **REF: field-level references and approve/deliver relations** | REF `fields` selector (kind 6) addresses the `F` chunk, not ext-68 form fields. Relations exist for reply, ack, supersede; none for approve or for delivery (NTS HXC/HXD) . | Selector kind `form-field` = form id + field id. New relations `approve` and `deliver` (with datetime, relayed-to). The ICS 213 reply is `reply` + selector to field 7; an ack stays 12 B. | editor reply, approvals, radiogram delivery |
| G29 | P0 | **Drill / exercise / real marker** | No header-level marker. Winlink Check In has Exercise / Net / Real; a drill form that is rendered or relayed as real can trigger a real response. | Slot 199 `drill` (the reserved 1-byte id, D12) enum (real / exercise / test), allowed on every EmComm, FORM, WX and STATUS template. Renderers draw a banner on every style including compact (`EXERCISE – NOT REAL`). Acks copy the value; a relay may not drop it. Forms from Tier A/B require an explicit choice before send. | all FORM and EMC templates |
| G30 | P0 | **Required/optional flags, validators and computed fields** | The dictionary stores no `required`, no `required_if`, no ranges and no computed fields. Published rules exist: NTS data dictionary (ICS 213 blocks 2–8 required) [S5]; SCC windshield survey underlines required fields [S13]; the radiogram **check** is a computed word-group count [S10]. | Per field: `required` (always / on-reply / if:<field>=<value>), `min/max`, `pattern`, `unit`, `computed` (`word_count`, `sum`, `row_count`, `now`). Composer blocks send on a failed required check and warns on a failed range. | editor §3, form validation |
| G31 | P1 | **Form edition and compatibility** | Edition is a string in the dictionary only. FEMA mixes v3 and v3.1; the Winlink pack versions itself (`1.0.204.0`) and carries two FSR editions (23, 25) [S7]. | Ext-68 form body carries `edition` (u) after `form_id`; field ids append-only per form; a receiver with an older edition shows unknown fields in a raw list (never drops them) and tells the operator. | interop, long-lived archives |
| G32 | P0 | **Form carrier and id allocation** | Template ids 120–131 and 161–162 carry the 10 forms; 60 more forms cannot each have a template (21 spare EmComm ids). Third-party/regional forms (53 in the Winlink pack) cannot be in the core dictionary. | Template 120 `form` is the generic carrier: body = ext-68 `form_id` + fields; `form_id` allocated 1–10 (dictionary now), 11–70 (this catalog), 71–255 reserved v1.x, 256+ = namespaced third-party dictionaries. Aliases 150–159 only for ten Tier A forms (cheaper, template-specific cards). Rule: template id `120 + n` is **not** used. | all missing forms |
| G33 | P1 | **Damage and structure enums** | Damage assessment forms use affected/minor/major/destroyed and residential/business/government [S13]; no enum exists. | Slots 258 `damage_level`, 259 `structure_kind` with registered lists (one per jurisdiction can extend via form-local enum). | damage-line, ARC 5739, CERT 1 |
| G34 | P1 | **Versioned label tables** | The dictionary stores codes (HXA…HXG, precedence letters) but the meaning changes: NTS handling instructions were revised **2025-11-16** (HXA became 'delivery by email and/or text preferred') [S10b]. | Enum labels carry `table_version` (date); the message records the version used; preview shows the label for that version. A second precedence letter in some secondary sources is not in the ARRL text I read: verify before adding. | radiogram, NTS templates |
| G35 | P1 | **SKYWARN fields missing** | Per NWS guidance [S15] reports also include tornado on-ground time/width/path, wall-cloud rotation, funnel, lightning damage, flood trend and a spotter id; the dictionary has 22 fields without these. | Append fields 23–32 to form 10; slots 241 `flood_trend`, 242 `obs_id`, 236 `wx_basis`. Append-only (G31). | SKYWARN |
| G36 | P1 | **Figure / sketch value type** | ICS 201 block 4 (map/sketch), ICS 207 (org chart) are drawings; dictionary has only text. | `figure` = reference to an ADR image kind (drawing, map snapshot, photo) plus a caption; budget stated per figure in the composer. | ICS 201, 207 |
| G37 | P1 | **Catalog metadata for the picker** | No category, tier, jurisdiction, popularity, search keywords or 'last used' for a Forms picker. | Add `meta` per form (category, tier, tags, issuer, edition date). Picker favourites are local state, not in the dictionary. | editor §3 |
| G38 | P2 | **Net roster columns** | `netci` carries call, traffic count, flags and name only. Rosters need location, tactical, time in. | Add optional `loc` and `tactical` to `netci` (2 B per row when present) or a second net-row type. | NET roster, net log |
| G39 | P1 | **netci flag space** | `netci` flags use 7 of 8 bits (traffic, mobile, portable, relay, short-time, late, emergency); only 1 spare for scripts' needs (dropped, returning, QRU). | Add an `x` byte when bit 7 is set; define 3 flags there. | NET |
| G40 | P0 | **New core slots (199; 231–271)** | Slots needed by the new templates (table in §4.3) do not exist: drill, phone, transport, capacity, occupancy, datetime_end, humidity, dew point, cloud cover, snow depth, SWE, flood depth, ice, obs id, damage enums, capabilities flags, and others. | Register `drill` at 199 (ratified, D12) and the other 41 slots at 231–271 (2-byte band) provisionally; ids are provisional and append-only once frozen. Slots 223–230 are the QSL catalog's `art1`–`art8` (QSL G16). | most new templates |
| G41 | P0 | **New types `flags` and `states`** | Several templates need a flag set (capabilities, training, power sources) and an item→state list (utility OK/impaired/out). No type fits. | Type 62 `flags` = `u` bitmask with a named list; type 63 `states` = `u n` + n×(`u item`, `u state` ∈ unknown/ok/impaired/out). These take the **last two reserved core ids**; any further type goes to 64+ via wc 3. | hospital, shelter, utilities, FD bonus |
| G42 | P0 | **Style-set rule violations** | ADR §7.1 requires a compact or kv style in every set. STATION and SAT have none; NET templates 103, 104, 106 have no style at all. | Add STATION 12 `station-compact`, SAT 9 `sat-compact`, NET 7/8 (traffic-list-P, schedule-board-L) and point template 106 at NET 1/9. | STATION, SAT, NET |
| G43 | P2 | **Recurrence** | Nets and meetings recur weekly/monthly; there is no recurrence type, only `net_dow` for a weekday. | `recur` type: weekday mask + week-of-month + start time. | net schedule, meeting card |
| G44 | P1 | **Wind units** | `wind` stores whole knots; US spotters report mph; 64 and 65 mph both become 56 kt, so a received report cannot match the sent one. Also precipitation inches vs mm. | Forms keep original units (`wind_mph`, inches) as native fields; the slot stays kt for display conversions (switch 11 is display only). Add a `unit_sent` bit to the `wind` slot for templates. | SKYWARN, WX templates |
| G46 | P2 | **Contest exchange registry** | Eleven contest templates exist; ~30 major contests would need ~30. Exchanges are data, not layout. | Registry `contest_id → exchange kinds, serial rule, scoring multipliers`; templates stay generic (§2.5). | contests |
| G47 | P2 | **Exchange kind for society/DOK** | IARU HF needs RST + zone *or* HQ society; DARC Xmas needs DOK (QSL catalog G14). | Add one `gen_exch` bit for society abbreviation; share DOK. | IARU HF |
| G48 | P1 | **Log export mapping** | Cabrillo and ADIF rows need column order, band/mode mapping and exchange fields; only the QSO order is set in the LOG styles. | Mapping tables in the spec: `qsos2` columns → ADIF fields; contest id → Cabrillo header + QSO line template [S18]. | LOG, contest summary |
| G49 | P2 | **Dynamic art region kinds** | Regions marked `chart(dyn)`, `map(dyn)`, `badge(dyn)` assume renderer-generated art (polar plot, rate bars, map snapshot, reference badge). | Register region kinds `chart`, `map`, `badge` in the ADR and fix their inputs, so they cost no bytes on air. | SAT, CONTEST, LOG, WX |
| G50 | P0 | **PII and the public airwaves** | Welfare, patient-tracking, casualty and missing-person forms hold personal data; amateur transmissions cannot be encrypted and are public (47 CFR §97.113, §97.309 [S22]). No field is marked sensitive. | Per-field `pii` flag; composer warns before send; patient-tracking, casualty and victim forms stay Tier C and need a no-names mode; the badge card (STN-N02) carries no credential claim. | welfare, HICS 254/255/259, CERT 5 |
| G51 | P1 | **Interop bridges (Winlink / FLmsg / FEMA PDF)** | No import/export mapping to the formats operators actually receive: Winlink body + XML, FLmsg ASCII, FEMA AcroForm PDFs. | Per Tier A form a mapping table (field id ↔ Winlink input name ↔ FLmsg field ↔ AcroForm name). v1: export text and PDF; v1.x: import Winlink XML after a conformance test with real files. | editor §3 (export, import) |

## 6. Decisions for Matthew

| # | decision | recommendation | why |
|---|---|---|---|
| D1 | **Form carrier**: generic template 120 + `form_id`, aliases only for 10 Tier A forms (150–159) | **Yes to the carrier; aliases for at most the 5 most used** (202, 213RR, HICS 213, Daily Shelter, Damage Survey) | 60 forms cannot each take a template id. The 21 spare EmComm ids are all used if every alias is taken (§4.1), leaving none for v1.x |
| D2 | **How `form-official` is drawn**: own layout descriptor vs filling FEMA's PDFs | **Descriptor is the authority** (G24); add FEMA AcroForm fill as an *export* for forms FEMA publishes fillable (all 23 FEMA forms I measured have fillable widgets; I did not check that their field names are stable between editions) | one geometry for screen, print and tests; the PDF is for those who must hand over the official paper. FEMA forms are US-government works: confirm licence wording before bundling, I did not |
| D3 | **v1 form scope** | **Tier A (10 + the 10 already in the dictionary)** in v1; Tier B in v1.x; Tier C and the 53 regional forms via a namespaced dictionary | an operator needs 213, 214, 205, 309, radiogram, SKYWARN, welfare and damage first |
| D4 | **Drill marker** (G29) | **P0, explicit choice before send**, no default | default-real is dangerous, default-exercise gets ignored |
| D5 | **Signatures** (G26) | typed name = sender's statement; approval = separate signed `approve`; no claim of legal e-signature | the message signature authenticates the sender only |
| D6 | **Winlink interop** (G51) | v1: **export text and PDF**; v1.x: **import** after testing against real Winlink Express files | the XML schema is per-form and I did not test a round trip |
| D7 | **Third-party forms** | namespaced ids ≥256 with a local dictionary file; never copy their layouts into the core | the Winlink pack is a third-party repository; this catalog cites field names and counts only |
| D8 | **Versioned labels** (G34) | dated label tables | the HX list changed on 2025-11-16 and will again |
| D9 | **Units** (G44) | forms keep original units; slots stay kt/mm | 64 vs 65 mph must round-trip |
| D10 | **PII** (G50) | per-field flag, composer warning, patient/casualty forms Tier C with a no-names mode | the airwaves are public and unencrypted |
| D11 | **Style-rule fixes** (G42) | add compact styles for STATION and SAT and styles for NET 103/104 now | cheap, and CI otherwise fails ADR §7.1 |
| D12 | **Slots** (G40) | **Ratified 2026-12-05:** `drill` takes the reserved 1-byte id 199; the other 41 go to 231–271 (after QSL 200–222 and art1–8 at 223–230) | the QSL catalog found no free id in 49–199 except 199 |
| D13 | **Contest registry** (G46) | data registry (~30 rows) instead of a template per contest | exchanges are data |
| D14 | **Required-field defaults** (G30) | block send on required misses for Tier A forms, warn only for B/C | a form missing 'To' is useless, a missing optional is not |

## 7. Sources

I read the primary documents I could reach; where only a secondary page or a search excerpt was available it is said. URLs that refused automatic fetching (HTTP 403 to `curl`) are marked; the copies I used were downloaded earlier and are in `/workspace/briefs/research/`.

**Forms**

- [S1] ADR 0013 template/style/theme registry and `spec/scribe-1.0.md` §28, §32.6, §33; `spec/forms/forms-v1.json` and its `SOURCES.md`, all at `origin/main` f16456f (repository, not public).
- [S2] FEMA ICS forms (current list; also the PDF links used for the layout measurements): https://training.fema.gov/icsresource/icsforms.aspx
- [S3] FEMA ICS 213RR instructions (item table, approvals): from the same page [S2].
- [S4] FEMA ICS 213 General Message v3 with instructions ('a three-part form, typically using carbon paper'): https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms/ics%20form%20213,%20general%20message%20(v3).pdf
- [S5] ARRL NTS ICS-213 Data Dictionary (required fields): https://nts2.arrl.org/wp-content/uploads/2023/08/ICS-213-Data-Dictionary-20230810.pdf ; NTS form encoding rules (403 to curl): https://nts2.arrl.org/form-encoding-rules/
- [S6] California EMSA Hospital Incident Command System (HICS) resources: https://emsa.ca.gov/disaster-medical-services-division-hospital-incident-command-system-resources/
- [S7] Winlink standard forms pack, mirrored at https://github.com/JoshuaCarroll/Winlink-Forms (tree sha 8f0ac0d, version file `1.0.204.0`; 131 template entries, 53 of them state/provincial/agency) ; Winlink site: https://winlink.org/ . Third-party; field names and counts only.
- [S8] ARES blank-forms page and Winlink documentation (k7yca page; URL not re-verified).
- [S9] FLmsg Users Manual 4.0: https://www.w1hkj.org/flmsg-help (PDF https://www.w1hkj.org/files/flmsg/flmsg-help.pdf returns 403 to curl); ICS-213 page https://www.w1hkj.org/flmsg-help/ics_213_page.html
- [S10] ARRL message form instructions: https://www.w8vp.org/wp-content/uploads/2022/03/ARRL-MESSAGE-FORM-INSTRUCTIONS-A.PDF ; ARRL message form page https://www.arrl.org/message-form
- [S10b] NTS Handling Instructions, revised November 16, 2025: https://groups.io/g/w8lky/attachment/933/4/Updated-Handling-Instructions-11-16-2025-ARRL-RRI.pdf ; announcement https://nts2.arrl.org/2025/11/23/new-handling-instructions-and-arl-numbered-radiogram-texts/
- [S11] ARC NBEMS Flmsg forms with Winlink (2019 v1.3): https://groups.io/g/NFARES/attachment/4045/0/2019%20-%20ARC%20NBEMS%20Forms%20with%20WinLink.pdf
- [S12] SMCFD CERT Documentation Guide (Forms 1–7): https://www.smcfire.org/files/f2c392382/SMCFD-CERT-Documentation-Guide.pdf
- [S13] Santa Clara County ARES/RACES go-kit forms (windshield survey and damage assessment, required fields underlined): https://www.scc-ares-races.org/operations/forms/go-kit/Windshield_Survey_v20260503.pdf
- [S21] ACP-125 (MARS 16-line message format): not fetched; locate the current public edition before relying on it.

**Other families**

- [S14] NTS 2.0 and net practice: https://nts2.arrl.org/ ; Winlink Radio Net Log form (field names only) [S7].
- [S15] NWS Weather Spotter's Field Guide (2011): https://www.weather.gov/media/pqr/skywarn/SpotterGuide-2011.pdf ; NOAA repository https://repository.library.noaa.gov/view/noaa/26824 ; SKYWARN https://www.weather.gov/skywarn/
- [S16] CoCoRaHS (observation types): https://www.cocorahs.org/ . I did not retrieve the form field list: all CoCoRaHS-style fields are marked *verify*.
- [S17] APRS101 (field lengths: status ≤62, comment ≤43, message ≤67, message id ≤5): http://www.aprs.org/doc/APRS101.PDF (403 to curl; copy `research/aprs101.pdf`).
- [S18] Contest exchanges: WA7BNM Contest Calendar https://www.contestcalendar.com/ and the sponsors' rules pages as notes in `research/contest_ex.md`; Cabrillo specification (403 to curl): https://wwrof.org/cabrillo/
- [S19] ARRL special-event stations: https://www.arrl.org/special-event-stations
- [S20] AMSAT satellite status reports: https://www.amsat.org/status/ . Status categories are *verify*.
- [S22] 47 CFR §97.113 and §97.309 (prohibited transmissions; data codes): https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97 (not re-read for this catalog; verify).

**Not verified (flagged in the text):** Red Cross form numbers other than those shown in a source; a fifth NTS precedence letter in one secondary source; the ARRL DX exchange roles; CoCoRaHS fields; AMSAT categories; FEMA licence wording; ICS block counts for forms I did not re-count after the widget measurement; MARS layouts (clean-room only).
