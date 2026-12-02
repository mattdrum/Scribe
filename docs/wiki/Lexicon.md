# Lexicon

Part of the [[Home|SCRIBE 1.0 draft]]. [[Equipment-Dictionary]] [[Dictionaries]] [[Starter-Pack]] [[Maps]] [[Mismatch-Policy]] [[Registry]] [[Samples-Gallery]]

## 30. Lexicon text: ham terms, names, park references, greetings (x chunk, ext id 66, capability bit 65536)

Radio text repeats a small vocabulary: `CQ`, `DE`, `TNX`, `QTH`, `73`, section and state abbreviations, the
operator's name, `NO TRAFFIC`, `Merry Christmas`. **Lexicon text** writes such a text as a list of segments, each
either a literal string or a short token into tables the receiver already has. A token decodes to **exactly** the
characters it replaced, so the coding is **lossless**: what the sender typed is what the receiver shows. The tables are
optional, versioned and append-only, and the chunk is ignorable: a receiver without them never sees a different
picture, only a skipped chunk.

### 30.1 Carriage

One lower-case **`x` chunk** with extension id **66**. Like ext 65 (§29) it is ancillary and its capability bit
**65536** (`lexicon`, *ignorable*, bit index 16) is **advisory** (§3.1.1): the reference encoder leaves it unset unless
`doc.advisory_caps = True`. A text with a layout box is drawn there in the default font, sized to fit; a text without
one is offered beside the picture. A damaged, truncated or newer-than-understood payload is skipped with a notice.

### 30.2 Tables (lexicon version 1, `spec/lexicon/lexicon-v1.json`)

| table | entries | content | order |
|---|---:|---|---|
| terms | 807 | Q codes (ITU-R M.1172 QOA–QUZ and the ARRL amateur set, each also with `?`), QN net signals and HX handling codes (ARRL FSD-218), prosigns and CW abbreviations, ITU phonetics (`Alfa` and `ALFA`), precedences and ARL numbered texts (`ARL FIFTY`, ARRL FSD-3), net phrases, ARRL/RAC sections, US state and Canadian province codes, bands (47 CFR 97.301), modes, greetings and ham variants, holiday names, the generic words of park names | the commonest tokens of CW, FT8 and net traffic first |
| names | 13,897 | the top 5,000 US given names (SSA, births 1880–2017) merged with the top 10,000 surnames (2010 Census); a name in both lists appears once | by population share, so `James`, `John`, `Smith` are one byte |

Every term carries a kind, a meaning where the source gives one, and a source key (`term_sources`: title and URL).
`spec/lexicon/SOURCES.md` cites each source. Coverage: the 5,000 given names cover **94.20 %** of SSA births, the
10,000 surnames **68.36 %** of the 2010 population. Anything else (rarer names, `O'Brien`, which the Census lists
without the apostrophe) stays literal. Indexes are **wire codes**: a later version only appends.

Contest-exchange fields (Field Day classes, CQ zones 1–40, ITU zones 1–90, RST) are listed under `fields` for editor
forms. They are numbers or one- or two-letter codes that plain text already carries in a byte or two, so they are not
tokens. A token is worth having only when it is strictly shorter than the text; many two-letter terms are not, and the
encoder then simply leaves them literal (30.6).

### 30.3 Payload

```
u8   version            1
u8   flags              bit 0 box, bit 1 table versions present, bit 2 names upper case, bit 3 dictionary
                        version list (§32.2); bits 4-7 reserved (0)
[u x, u y, u w, u h]    if bit 0
[u lexicon_version, u equipment_dict_version]   if bit 1 (absent = 1, 1)
[u n, n x (u dict_id, u version)]               if bit 3
u    nseg
nseg x segment:  u v, then
  v == 0          literal: str (§2; raw or STX1, whichever is shorter)
  v & 3 == 1      term  index v >> 3; bit 2 = one space before the token
  v & 3 == 2      name  index v >> 3; bit 2 = one space before; upper case when flag bit 2 is set
  v & 3 == 3      extension sub = v >> 3, bit 2 = one space before:
                    sub 0  equipment, display name   u code (§29.2: index << 4 | cat)
                    sub 1  equipment, model only     u code
                    sub 2  park / award reference    u (prefix << 1 | five_digits), u number
                    sub 3-6  place, phrase, weather, other dictionary (§32.4)
```

A term or name index below 16 costs one byte with its space; below 2,048 two bytes. The park reference
`PP-NNNN` / `PP-NNNNN` (POTA, WWFF style) writes the 1–3 letter prefix in base 27 (`A` = 1) and the number, with the
digit count in the low bit, so `US-2942` is 5 bytes **and needs no park table**. Only canonical spellings are tokens:
a term exactly as listed, a name in Title case (or all upper case with flag bit 2). `jOHN` stays literal.

### 30.4 Receiver behaviour (normative)

| situation | action |
|---|---|
| no lexicon extension | skip the chunk (ancillary) |
| index beyond the receiver's table | show `[term #N]` / `[name #N]` / `[equipment #N]` in place; notice *Upgrade recommended* |
| unknown extension sub, reserved flag, truncated payload | skip the text with a notice |
| a park reference | show it as sent; a receiver MAY add name, location and grid from a park table it imported itself (30.7) |
| a term | MAY offer its meaning (tap to explain); MUST show the text as decoded |

### 30.5 Holidays and greetings

`holidays` lists 34 holidays with a **date rule**: `fixed MM-DD`, `nth N DAY MM`, `last DAY MM`, `easter ±d`
(Gregorian computus) or `orthodox-easter ±d` (Julian computus, shown on the Gregorian calendar, 1900–2099). US
federal holidays (5 U.S.C. 6103, per OPM) carry the Saturday→Friday, Sunday→Monday observed rule. Lunar and lunisolar
holidays (Eid al-Fitr, Eid al-Adha, Ramadan, Hanukkah, Passover, Rosh Hashanah, Yom Kippur, Diwali, Holi, Lunar New Year,
Vesak) carry a note instead of a rule, because their dates depend on a calendar or a moon sighting that this table does
not compute. `lexicon.holiday_date(name, year)` returns the date or `None`.

Greetings are terms: *Merry Christmas, Happy New Year, Happy holidays, Happy birthday, Congratulations, Get well soon,
Condolences, Best wishes, Season's greetings* and others, in Title and upper case, plus ham variants such as `73 and
Merry Christmas`, `73 ES HNY` and `Happy New Year de`. A greeting with a **slot** (`call`, `name`, `year`) is followed by
ordinary text, so `Happy New Year 2027 de K4MBD` is one token and a literal, losslessly.

### 30.6 Smallest on air (encoder rule)

The encoder **SHOULD** send each text in whichever lossless form is smallest on air: plain `TEXT` ops in the draw chunk,
or the lexicon chunk; each with every chunk-compression mode it supports (raw, robust, dict; §3.3). The reference
`lexicon.place(doc, text, box)` encodes the whole stream every way and keeps the minimum; `lexicon.segment` is a
dynamic program over token matches and literal runs that picks the cheapest segmentation. Because every option is
lossless the choice never changes what is shown. Measured (`spec/lexicon/SAVINGS.md`, whole stream holding only the text):

| text | plain | chosen |
|---|---:|---:|
| `John Smith` | 25 | 20 (lexicon) |
| `Matthew Drummond` | 30 | 23 (lexicon) |
| CW exchange (85 characters) | 80 | 74 (lexicon) |
| net check-in (67 characters) | 60 | 46 (lexicon) |
| `73 and Merry Christmas de K4MBD` | 40 | 30 (lexicon) |
| FT8 QSO log (6 lines) | 116 | 84 (lexicon + robust) |
| `TEST` × 60 | 160 | 41 (lexicon + robust) |

### 30.7 Optional receiver-side lookups (not bundled)

* **Parks.** The POTA park list is not bundled (its terms of use could not be confirmed to allow redistribution;
  `spec/lexicon/POTA.md`). `tools/pota_import.py` builds a local table from the user's own download of
  `all_parks_ext.csv`; `lexicon.park_info(ref, table)` reads it.
* **Callsign to name.** `tools/uls_hint.py` reads the user's own copy of the FCC ULS `EN.dat` and keeps only call sign,
  first and last name. The hint is shown only on the receiver, marked *per FCC ULS*, next to the call that was actually
  sent; it is never sent, never required and never bundled. ULS is public record but personal data; delete the file to
  remove the feature.

### 30.8 Suggest or replace (non-normative encoder guidance)

Coding is lossless and needs no policy. A **replacement** changes the wording (`ic7300` → `Icom IC-7300`) and is
governed by one shared matcher (`scribe.matcher`), used for equipment, places and the phrase book alike:

* **replace** automatically only on an exact, normalised-exact (case and punctuation only) or alias match, or a score
  at or above `auto_threshold` (0.97), and only when the coded form is **strictly shorter** on air;
* **suggest** (shown to the user; the message is unchanged) for scores from `suggest_threshold` (0.75) up to
  `auto_threshold`, for a strong match that is not shorter, and for any non-identical match when
  `preserve_exact_wording` is set;
* **keep** below `suggest_threshold`; when two different candidates are within `ambiguity_margin` (0.04); inside
  quoted text, a callsign, or a number next to a unit (`73 W` is seventy-three watts, not best regards); and for an
  entry flagged as a common word unless the case matches exactly (`Mobile` the city, `mobile` the word).

Each decision carries the score and a reason (`exact`, `normalized`, `alias`, `fuzzy`, `fuzzy-high`, `ambiguous`,
`low-confidence`, `common-word`, `not-shorter`, `preserve-exact-wording`, `protected:<kind>`). Examples: `IC-7300` →
*Icom IC-7300* and `IC-730` → *Icom IC-730* (both exact, never each other); `Rohn 25` → suggestion *Rohn 25G* (0.92);
`Happy New Yaer` → suggestion *Happy New Year*.

### Examples

![pota_spot](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/pota_spot/pota_spot.png)

**pota_spot**: a park pin on a map plus a spot line. `US-2942` is a 5-byte structured reference (no park table is sent or bundled); `FT8`, `TNX`, `ES`, `73` and the park-name words are terms; the encoder kept the lexicon form because it was smaller than plain text.

![holiday_qsl](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/holiday_qsl/holiday_qsl.png)

**holiday_qsl**: a holiday QSL greeting. `73 and Merry Christmas` and `Happy New Year` are single terms; the year and the call are ordinary text in the greeting's slots.

### Byte savings

Bytes on air. *UTF-8* is the raw text; *str* the existing string coding (raw or STX1, whichever is shorter); *lexicon* the ext-66 payload. The last columns are whole streams (3-byte header, chunks with CRC) holding only this text: as plain TEXT ops in a draw chunk vs as a lexicon x chunk, each encoded raw, robust (zstd per chunk) and dict (zstd + standard dictionary). The encoder keeps the smallest (SPEC 30.6, lexicon.place). All forms are lossless.

| case | text | UTF-8 | str | lexicon | plain stream (raw/robust/dict) | lexicon stream (raw/robust/dict) | chosen |
|---|---|---:|---:|---:|---|---|---|
| name | `John Smith` | 10 | 7 | 5 | 25/25/25 | 20/20/20 | lexicon 20 |
| name | `Mary Johnson` | 12 | 8 | 5 | 26/26/26 | 20/20/20 | lexicon 20 |
| name | `Matthew Drummond` | 16 | 12 | 8 | 30/30/30 | 23/23/23 | lexicon 23 |
| name | `MATTHEW DRUMMOND` | 16 | 11 | 8 | 29/29/29 | 23/23/23 | lexicon 23 |
| name (surname not in top 10k) | `Matthew Drummonds` | 17 | 12 | 13 | 30/30/30 | 28/28/28 | lexicon 28 |
| CW exchange | `W1AW DE K4MBD TNX FER CALL UR RST 599 599 NAME HR MATTHEW...` | 85 | 62 | 59 | 80/80/80 | 74/74/74 | lexicon 74 |
| CW contest | `TU K4MBD 5NN TN` | 15 | 16 | 15 | 34/34/34 | 30/30/30 | lexicon 30 |
| FT8 QSO log | `CQ K4MBD EM86 / K4MBD W1AW FN31 / W1AW K4MBD -10 / K4MBD W1AW R...` | 90 | 92 | 92 | 120/118/116 | 107/84/84 | lexicon+robust 84 |
| net check-in | `NET CONTROL THIS IS K4MBD CHECKING IN NO TRAFFIC MATTHEW ...` | 67 | 42 | 31 | 60/60/60 | 46/46/46 | lexicon 46 |
| net check-in (QN) | `QNI K4MBD NO TRAFFIC` | 20 | 19 | 15 | 37/37/37 | 30/30/30 | lexicon 30 |
| radiogram text | `ARL FIFTY ARL SIXTY TWO` | 23 | 16 | 7 | 34/34/34 | 22/22/22 | lexicon 22 |
| greeting | `73 and Merry Christmas de K4MBD` | 31 | 22 | 15 | 40/40/40 | 30/30/30 | lexicon 30 |
| greeting | `Happy New Year 2027 de K4MBD` | 28 | 21 | 20 | 39/39/39 | 35/35/35 | lexicon 35 |
| greeting | `Happy Birthday, John` | 20 | 13 | 6 | 31/31/31 | 21/21/21 | lexicon 21 |
| POTA spot | `K4MBD 14.074 FT8 US-2942 Davy Crockett Birthplace State P...` | 87 | 71 | 63 | 89/89/89 | 78/78/78 | lexicon 78 |
| POTA reference only | `US-2942` | 7 | 8 | 8 | 26/26/26 | 23/23/23 | lexicon 23 |
| equipment in text | `Rig here is an Icom IC-7300 at 100 W into a dipole` | 50 | 30 | 30 | 48/48/48 | 45/45/45 | lexicon 45 |
| too short to gain | `OK` | 2 | 3 | 5 | 21/21/21 | 20/20/20 | lexicon 20 |
| long repetitive (compression wins) | `TEST TEST TEST TEST TEST TEST TEST TEST TEST TEST TEST TE...` | 300 | 141 | 126 | 160/160/160 | 141/41/41 | lexicon+robust 41 |

#### Gallery samples (whole stream, every option)

| sample | plain TEXT stream (raw/robust/dict) | lexicon stream (raw/robust/dict) | chosen |
|---|---|---|---|
| pota_spot | 153/153/153 | 152/152/152 | lexicon + raw = 152 B |
| holiday_qsl | 320/180/180 | 309/166/166 | lexicon + robust = 166 B |

### The data

In the repository under `spec/lexicon/`: `lexicon-v1.json` (terms, names, holidays, fields), `terms.csv`, `given_names.csv`, `surnames.csv`, `holidays.csv`, `SOURCES.md` (ITU, ARRL, SSA, Census, OPM and the rest), `STATS.md`, `SAVINGS.md` and `POTA.md` (why the park list is not bundled). The reference API is `scribe/scribe/lexicon.py` (`code_text`, `place`, `smallest`, `render`, `holiday_date`, `greeting_text`) and the shared suggest-or-replace policy `scribe/scribe/matcher.py`.
