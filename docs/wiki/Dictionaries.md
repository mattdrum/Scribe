# Dictionaries

Part of the [[Home|SCRIBE 1.0 draft]]. [[Lexicon]] [[Equipment-Dictionary]] [[Starter-Pack]] [[Maps]] [[Registry]] [[Samples-Gallery]]

## 32. Dictionaries: registry, manifest and updates; places, forms, weather, phrase book (x chunk, ext id 68, capability bit 262144)

The equipment dictionary (§29) and the lexicon (§30) are two cases of one idea: a table the receiver already has, so a
message sends a small index instead of the text. This section makes that a **framework**: every table is an
independent **dictionary** with a `dict_id` and an append-only `version`; all of them are listed in one manifest that a
receiver can fetch, verify and cache; and four new dictionaries join: **places**, **forms**, **weather** and a
**phrase book**. Nothing in §29 or §30 changes on the wire. (§31 is reserved for the starter pack, ext 67, capability
bit 131072, in preparation.)

### 32.1 Registry

| dict_id | name | file | entries (v1) | used by |
|---:|---|---|---:|---|
| 0 | equipment | `spec/equipment/equipment-dict-v1.json` | 1,994 | ext 65 (`dict_id` field, default 0), lexicon subs 0–1 |
| 1 | terms | `spec/lexicon/lexicon-v1.json` | 807 | lexicon term segments |
| 2 | names | `spec/lexicon/lexicon-v1.json` | 13,897 | lexicon name segments |
| 3 | places | `spec/places/places-v1.json` | 21,106 | lexicon sub 3, form `place` values |
| 4 | forms | `spec/forms/forms-v1.json` | 10 forms, 137 fields | ext 68 form records, lexicon sub 6 |
| 5 | weather | `spec/weather/weather-v1.json` | 728 texts | lexicon sub 5, form enums |
| 6 | phrases | `spec/phrases/phrases-v1.json` | 220 | lexicon sub 4 |
| 7 | starter | `spec/starter/starter-pack-v1.json` (+ companion `.sbtp`) | 26 templates, 14 themes, 19 blocks | ext 67 template reference (§31) |

Rules for every dictionary: **(a)** an index is a wire code; version N+1 only appends (new entries at the end, new
fields with new ids), so a code sent against version N means the same with any later version; **(b)** a published
version file is frozen: its bytes, size and SHA-256 never change, and a new version is a new file (`…-v2.json`);
**(c)** a receiver keeps every version it has installed; **(d)** a code beyond the receiver's table is shown as a
placeholder (`[place #N]`) with *Upgrade recommended*, never guessed. Ids 1 and 2 share one file and one version.
Ext 65 already carried `dict_id` and `dict_version`, and ext 66 carries the lexicon and equipment versions (§30.3
flag bit 1): the registry names what those fields already meant. `scribe.dicts` is the reference registry and loader.

### 32.2 Dictionary versions in a payload

Ext 66 flag bit **3** (value 8, previously reserved) adds a version list after the existing versions field:
`u n`, then `n` × (`u dict_id`, `u version`). Ext 68 has the same list behind its flag bit 1. The list is optional:
without it a receiver assumes version 1. A receiver that has an older version than a listed one decodes what it can
and shows placeholders for the rest (32.1 d).

### 32.3 Manifest and update protocol

`spec/dictionaries/manifest.json` (built by `tools/build_manifest.py`, checked in CI) lists every dictionary file
with, for **every** version: `version`, `path`, `size`, `sha256` and the raw URL
`https://raw.githubusercontent.com/mattdrum/Scribe/main/<path>`, plus `dict_ids`, the extensions that use it, the
SPEC section and the licence. An optional detached signature `manifest.json.sig` holds the base64 Ed25519 signature
(64 bytes) over the exact bytes of `manifest.json` (`build_manifest.py --sign KEY.pem`; no private key is in the
repository).

A receiver updates as follows (reference: `scribe.dictupdate`, `python -m scribe.dictupdate`):

1. **Conditional fetch** of the manifest: `If-None-Match` with the cached `ETag` and `If-Modified-Since` with the cached
   `Last-Modified`. `304 Not Modified` means the cached manifest is current; nothing else is fetched.
2. **Signature** (when the receiver is configured with one or more trusted Ed25519 public keys): fetch
   `manifest.json.sig` and verify it; a manifest that does not verify is rejected and the cached one stays in use.
3. **Checksum**: fetch each version not yet cached and store it only if its size and SHA-256 match the manifest.
4. **Keep all versions**: `~/.cache/scribe/dictionaries/<file>/v<version>/<file>-v<version>.json`; nothing is deleted or
   overwritten. A loader prefers the newest cached version and falls back to the bundled copy.
5. **Offline**: with no network the cache, then the bundled files, are used; updating never blocks decoding.
6. **Transport security**: HTTPS with normal certificate checks; a client MUST NOT disable them.

**Viewer summary.** A viewer checks the manifest at start-up and then at most daily, with the conditional GET of
step 1 (normally a 304 of a few hundred bytes). It downloads only versions it does not have, verifies size and SHA-256
(and the signature, when it ships a trusted key), stores each version side by side and never deletes one. A message
whose codes are newer than the installed dictionary decodes with placeholders and an *Upgrade recommended* notice;
after the next update the same message shows in full. With no network nothing changes except that newer codes stay
placeholders.

### 32.4 New lexicon segments (ext 66 subs 3–6)

```
v & 3 == 3, sub = v >> 3, bit 2 = one space before:
  sub 3  place      u (index << 2 | form)    form 0 name, 1 code, 2 "name, qual"; 3 reserved
  sub 4  phrase     u (index << 1 | upper), then for each "{}" slot of the template: u nseg, nseg segments
                    (any kind except a phrase); upper = the template's literal text in upper case
  sub 5  weather    u index into the weather dictionary's texts
  sub 6  other      u dict_id, u index into that dictionary's texts (forms, dictionary 4)
```

A text that uses only subs 0–2 is byte-for-byte what §30 produced. The encoder's dynamic program (§30.6) simply has
more edges: `Washington County, TN` is one place token (form 2), `TORNADO WARNING` one weather token, and
`Am in Johnson City Medical Center hospital. Receiving excellent care and recovering fine.` one phrase (ARL THREE) with
a slot of name tokens. The free-text encoder codes a place's bare name only for countries, subdivisions, airports and
`… County` names; NWS zone names (`Central`, `Sullivan`) and FIPS numbers are coded only in their qualified or code
form, so a receiver's hints never attach a zone to an ordinary word. A phrase may contain protected spans (§30.8) only
inside its slots. Coding stays lossless whatever is matched.

### 32.5 Places (dictionary 3)

| category | entries | source | licence |
|---|---:|---|---|
| countries (ISO 3166-1 alpha-2) | 258 | Wikidata P297 with coordinates | CC0 |
| subdivisions (ISO 3166-2) | 4,156 | Wikidata P300 with coordinates | CC0 |
| airports | 9,343 | OurAirports large and medium worldwide (5,280) plus US public-use airports from FAA NASR (cycle 26 Nov 2026) | public domain |
| US counties (FIPS) | 3,269 | NWS counties shapefile `c_16ap26` | public domain (US Government) |
| NWS public forecast zones | 4,080 | NWS zones shapefile `z_16ap26` | public domain (US Government) |

Each entry: category, code (`US-TN`, `KTRI`, `47059`, `TNZ042`), name, qualifier (country, region or state), latitude and
longitude (five decimals) and source notes. **Not included:** POTA parks (§30.7), SOTA summits (General Rules 3.17:
"No documents or data may be copied or used for commercial or website use without permission"), IOTA islands
(the directory is offered "for your own personal non-commercial home use"). `spec/places/SOURCES.md`.

### 32.6 Forms (dictionary 4) and form records (ext 68)

The forms dictionary holds field schemas for **ICS 201, 205, 205A, 206, 211, 213, 214** (FEMA, block for block),
**ICS 309** (the ARES/RACES communications log; not a NIMS form), the **ARRL Radiogram** (FSD-218) and a **SKYWARN
spotter report** (NWS Spotter's Field Guide), with enumerations (precedence, HX codes, check-in locations, START
categories, hail sizes and SKYWARN events from dictionary 5, …) and three reference lists: the **NIMS resource typing
library** (612 RTLT entries: id, kind, name, discipline, core capability, status), **incident types** (28 OpenFEMA
values, plus NIMS complexity Types 1–5) and **START triage** categories (Immediate/red, Delayed/yellow, Minor/green,
Expectant/black). Field ids are per form and append-only.

A **form record** is one lower-case `x` chunk with extension id **68**, ancillary; capability bit **262144** (`forms`,
*ignorable*, bit index 18) is **advisory** (§3.1.1). Payload:

```
u8 version (1)   u8 flags (bit 0 box, bit 1 dictionary version list; bits 2-7 reserved = 0)
[u x, u y, u w, u h]   [u n, n x (u dict_id, u version)]
u form_id   u nfields   nfields x (u field_id, value)
value by the field's type:
  text      u v: v = 0 one literal str follows; else v >> 1 lexicon segments follow (§30.3, §32.4), names upper if v & 1;
            v = 1 reserved
  table     u nrows; each row: u presence mask (bit j = column j+1), then the present cells' values
  other     u tag; tag & 1: the value follows as text; else x = tag >> 1:
              date      days since 2020-01-01, shown YYYY-MM-DD
              time      minutes << 2 | zone (0 none, 1 L, 2 Z), shown HHMM + zone
              datetime  minutes since 2020-01-01 00:00 << 2 | zone, shown "YYYY-MM-DD HHMM" + zone
              int       the number          freq   hertz / 100, shown in MHz (3 decimals, 4 if needed)
              enum      index into the list place  index into dictionary 3, shown as the code
              latlon    x = 0, then s lat·1e5, s lon·1e5, shown "lat, lon" (5 decimals)
```

Only filled fields are sent (an empty ICS 213 is 4 bytes). A typed value is used **only** when it renders back to
exactly the characters typed; anything else (`5:10 pm`, `pea`, `TNZ999`) is sent as text, so a form record is
lossless. The receiver draws the form in the box from its schema (title band, labelled rows, wrapped long text, a grid
per table with only the columns that have values) and exposes the values as lines. A form, field or code newer than
the receiver's dictionary skips the record with a notice. A sender that cannot assume ext 68 sends the drawn form
(§30.6's rule applies: send whichever form the receivers can show).

### 32.7 Weather (dictionary 5)

WMO code table **4677** (present weather, ww 00–99), the ten **cloud genera** (WMO International Cloud Atlas) and the
spotter cloud features, NWS **VTEC** phenomenon codes (56) and significance codes (W, A, Y, S, F, O, N; NWSI 10-1703),
the **Beaufort** scale 0–12 (SPC), NWS hail-size objects and the **SKYWARN** report fields and events
(WHO/WHAT/WHEN/WHERE). Its `texts` list (lexicon sub 5) holds headline names in title and upper case, phenomenon names,
Beaufort and cloud names, hail phrases and the WMO 4677 texts. `spec/weather/SOURCES.md`.

### 32.8 Phrase book (dictionary 6)

220 templates with `{}` slots in six categories: the 48 **ARL** numbered radiogram texts (ARRL FSD-3; blanks become
slots), the **Red Cross Safe and Well** standard messages, 91 **logistics, status, welfare and emergency** phrases
written from ICS 213/214 and ARES net practice, and 73 **prowords** (USCG CGTTP 6-01.1A as compiled for FEMA SHARES;
the ACP 125(F) set). Greetings stay lexicon terms (§30.5); the phrase book lists them and adds the ARL greeting texts.

### 32.9 Measured (`spec/dictionaries/SAVINGS.md`)

| content | before | after |
|---|---:|---:|
| ICS 213 gallery sample, drawn → form record (whole file) | 709 | 258 |
| ICS 205, six channels | 541 | 298 |
| ICS 214, six log rows | 538 | 240 |
| `Everyone safe here. Please don't worry.` (§30 lexicon → §32) | 22 | 5 |
| welfare radiogram text, 181 characters | 80 | 29 |
| `TORNADO WARNING for Washington County, TN. …` (82 characters) | 49 | 35 |
| date / time / frequency field, as text → typed | 10 / 7 / 7 | 2 / 2 / 4 |

### Examples

![ics213_form](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/ics213_form/ics213_form.png)

**ics213_form**: the gallery's ICS-213 sent as a form record (ext 68): 258 B against 709 B for the drawn [ics213](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/ics213/ics213.png). Only the ten filled fields travel; date and time are typed, the message text uses the phrase book; the viewer draws the form from its forms dictionary.

![skywarn_report](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/skywarn_report/skywarn_report.png)

**skywarn_report**: a SKYWARN spotter report on a map with NWS zone TNZ042 (Northwest Greene). The zone and county are places-dictionary codes, the event and hail size are enums from the weather dictionary.

![welfare_message](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/welfare_message/welfare_message.png)

**welfare_message**: an ARRL radiogram, precedence WELFARE. Its 181-character text is four phrase-book entries (Safe and Well, ARL FOUR, ARL SIX and a shelter phrase with a slot): 29 bytes.

### Byte savings

#### Text

Bytes on air. *UTF-8* is the raw text; *SPEC 30* the ext-66 lexicon payload with terms, names, equipment and park references only; *SPEC 32* the same payload with places, weather, forms texts and the phrase book (lexicon subs 3-6). *stream* is the whole smallest-on-air stream holding only this text (SPEC 30.6: plain TEXT ops or lexicon chunk, each raw, robust or dict compressed; the smallest is kept). All lossless.

| case | text | UTF-8 | SPEC 30 | SPEC 32 | saved | stream SPEC 30 → 32 |
|---|---|---:|---:|---:|---:|---|
| ARL welfare | `Everyone safe here. Please don't worry.` | 39 | 22 | 5 | 77% | 36 → 20 |
| ARL with a slot | `Am in Johnson City Medical Center hospital. Receiving exc...` | 89 | 42 | 20 | 52% | 56 → 35 |
| ARL, radiogram caps | `AM IN JOHNSON CITY MEDICAL CENTER HOSPITAL. RECEIVING EXC...` | 89 | 44 | 19 | 56% | 59 → 34 |
| Safe and Well | `I am safe and well.` | 19 | 14 | 5 | 64% | 28 → 20 |
| welfare radiogram text | `I am safe and well. I am at a shelter: Riverbend Elementa...` | 183 | 80 | 29 | 63% | 94 → 44 |
| logistics | `Shelter 3 at the Riverbend site is on generator. Fuel rem...` | 124 | 63 | 54 | 14% | 77 → 69 |
| logistics | `Need 20 cots and 40 blankets at Riverbend Elementary School.` | 60 | 36 | 34 | 5% | 50 → 49 |
| status | `Net opened on 146.520. 12 stations checked in.` | 46 | 25 | 21 | 16% | 39 → 36 |
| emergency | `Need medical assistance at 1200 Main St, Greeneville. Amb...` | 87 | 45 | 35 | 22% | 59 → 50 |
| proword | `THIS IS K4XYZ OVER` | 18 | 15 | 15 | 0% | 29 → 29 |
| weather headline | `TORNADO WARNING for Washington County, TN. Golf ball size...` | 82 | 49 | 35 | 28% | 63 → 50 |
| weather | `Cumulonimbus to the west, Beaufort 7 at the ridge. Flash ...` | 81 | 45 | 34 | 24% | 59 → 49 |
| places | `Greene County, TN to Knox County, TN via KTRI and KTYS` | 54 | 40 | 31 | 22% | 55 → 46 |
| place, country | `Operating from Canada and Mexico this summer` | 44 | 26 | 26 | 0% | 40 → 40 |
| forms text | `ICS 213 General Message to Net Control` | 38 | 26 | 16 | 38% | 40 → 31 |

#### ICS forms: the drawn gallery sample vs the same content as a form record (ext 68)

Whole `.sbrd` files. The drawn sample sends every rule, label and cell as drawing ops; the form record sends the filled values (field id + value, typed where exact) and the receiver draws the form from the forms dictionary. *payload* is the ext-68 chunk payload alone.

| form | drawn sample | form record sample | payload | saved |
|---|---:|---:|---:|---:|
| ics213 → ics213_form | 698 | 256 | 159 | 63% |
| ics205 → ics205_form | 535 | 295 | 264 | 44% |
| ics214 → ics214_form | 531 | 237 | 206 | 55% |
| skywarn → skywarn_report | 382 | 449 | 147 | -18% |

`skywarn_report` is larger than the old `skywarn` card on purpose: it adds a map, the NWS zone outline (28 points) and three markers, and its form carries 17 fields against the card's 7 rows. Its form payload alone is the column to compare.

#### Field-level

| value | as text | typed |
|---|---:|---:|
| date `2026-12-02` | 10 | 2 |
| time `1515L` | 7 | 2 |
| datetime `2026-12-02 1600` | 13 | 4 |
| freq `146.520` | 7 | 4 |
| latlon `36.19170, -82.70000` | 14 | 9 |
| place `TNZ042` | 5 | 3 |
| enum:precedence `WELFARE` | 3 | 1 |
| enum:hail_size `Golf Ball` | 5 | 1 |

### Updates (viewer summary)

**Viewer summary.** Check the manifest at start-up and at most daily with the conditional GET (usually a 304). Fetch
only versions you do not have; verify size and SHA-256 (and the signature if you ship a key); keep every version. A
message with codes newer than your dictionary shows placeholders and *Upgrade recommended*; after the next update the
same message shows in full. No network: nothing breaks, newer codes stay placeholders.

### The data

Under `spec/`: `dictionaries/` (`manifest.json`, `README.md`, `SAVINGS.md`), `places/`, `forms/`, `weather/` and `phrases/`, each with its CSV sources, the `*-v1.json` bundle and `SOURCES.md`. Builders: `tools/build_places.py`, `build_forms.py`, `build_weather.py`, `build_phrases.py`, `build_manifest.py`, `dict_savings.py`. Reference API: `scribe/scribe/dicts.py` (registry, loaders), `forms.py` (ext 68), `dictupdate.py` (update client), and the lexicon subs in `lexicon.py`.
