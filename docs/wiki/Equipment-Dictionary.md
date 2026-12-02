# Equipment Dictionary

Part of the [[Home|SCRIBE 1.0 draft]]. [[Lexicon]] [[3D]] [[Mismatch-Policy]] [[Registry]] [[Samples-Gallery]]

## 29. Equipment dictionary (x chunk, ext id 65, capability bit 32768)

Hams describe a station with the same few hundred names: the rig, the beam, the tower, the program. An **equipment
list** replaces those names with short codes into a **dictionary the receiver already has**, so `Icom IC-7300, 100 W`
costs about 8 bytes instead of 19, and a viewer can show the facts behind the name (bands, power, loss per 100 ft)
without any of them being sent. The dictionary is optional, versioned, append-only and ignorable: a receiver without it
draws the picture exactly as before.

### 29.1 Carriage

An equipment list is one lower-case **`x` chunk** with extension id **65** (`u ext_id`, then the payload below). Any
number of lists may appear in a stream (a field day has one per station). `x` is ancillary: every v1 decoder skips an
`x` chunk whose id it does not know (§3.1), so the picture always renders. The reference encoder does **not** set the
capability bit by default, because bits at or above 16384 grow the `caps` varint to three bytes. Setting
`doc.advisory_caps = True` adds **bit 32768** (`equipment`, *ignorable*), so a receiver that knows the bit can say what
it left out. A list is drawn only when it carries a layout box (29.3); otherwise the receiver offers the lines in a side
panel or tap sheet. A damaged or newer-than-understood payload is skipped with a notice and never blocks the picture.

### 29.2 The dictionary

Dictionary **id 0, version 1** is `spec/equipment/equipment-dict-v1.json` (all data, with a source URL per entry where
one exists) and `equipment-dict-v1.sbeq` (a compact binary form of the names and main numeric facts). Entries are
grouped by **category** and addressed by `index` within it. Ids are **frozen**: a later version only appends entries.

| cat | name | what an entry is | key fields |
|---:|---|---|---|
| 1 | rig | transceiver, receiver, SDR, handheld, mobile, LoRa node | make, model, type, bands, modes, max power, years, source |
| 2 | computer | generic class (laptop, mini PC, Raspberry Pi 5/4B/3B+/Zero 2 W, SBC, tablet, phone) | CPU class, RAM, OS, interfaces |
| 3 | antenna | generic type (dipole, EFHW, Yagi, vertical, loop, ...) and common commercial models | type, bands, elements, gain, boom |
| 4 | tower | tower, mast, push-up, crank-up, tilt-over (ROHN 25G/45G/55G, ...) | face width, section, guyed height, load |
| 5 | rotator | Hy-Gain HAM-IV, T2X, Yaesu G-450/800/1000/2800 and others | vertical load, mast, brake |
| 6 | software | WSJT-X, JS8Call, fldigi, Winlink Express, VARA, Pat, N1MM+, Log4OM, HRD, SDR++, SDR#, GQRX, CHIRP, Direwolf, ... | kind, platforms, modes (only those the project page states), URL |
| 7 | amplifier | HF/VHF power amplifiers | max output |
| 8 | tuner | antenna tuners | power, range |
| 9 | feedline | coax and ladder line types | Z, loss per 100 ft at 30/50/150/450/900 MHz |
| 10 | power | power supplies and batteries | max current |
| 11 | interface | SignaLink, DigiRig, RigExpert, CAT cables | ports, PTT |
| 12 | accessory | microphones, keys, paddles, headsets | kind |
| 13 | mode | CW, SSB, FT8, VARA, Packet, ... | family |

Fields the sources did not state are **blank**. Nothing is estimated. `spec/equipment/README.md` lists the sources and
caveats per category and `STATS.md` the counts.

**Code.** `code = index << 4 | cat`. It is used by link attributes and by dimension PARAM key 26 (13.1). Inside a list the
category is in the item header, so the index alone is written (a LEB128 `u`: indexes 0 to 127 cost one byte; the 128
most common rigs are numbered first, so the popular ones do).

### 29.3 Payload

```
u8   dict_version        version of the dictionary the sender used
u8   flags               1 box, 2 user table, 4 dict_id, 8 title; bits 4-7 reserved (reject the payload)
[u   dict_id]            when flag 4 (0 = the SCRIBE dictionary; any other id is a private or third-party table)
[str title]              when flag 8
[u x, u y, u w, u h]     when flag 1: layout box in canvas units
[u n, n x user item]     when flag 2: the inline user table (29.5)
u    count
count x item
```

Item:

```
u8  header      bits 0-3 category | 16 has attributes | 32 has note | form << 6   (form 3 reserved: reject)
form 0 (dictionary)  u index
form 1 (free text)   str text
form 2 (user table)  u user_index
[attrs]  when 16
[str note]  when 32
```

User item: `u8 (category | 16 if attrs)`, `str text`, `[attrs]`. Attributes: `u n`, then `n` times `u key` and a value.
`key = id << 2 | class`; class 0 `u`, 1 `s` (zigzag), 2 `str`, 3 list (`u count`, count x `u`). A reader
skips an id it does not know **by class**, so the registry can grow without a version bump.

| id | name | class | meaning (shown as) |
|---:|---|---|---|
| 1 | power_w | u | `100 W` |
| 2 | height_dm | u | decimetres, `12 m high` |
| 3 | bands | u | bitmask over BANDS (below), `40m/20m` |
| 4 | elements | u | `3-el` |
| 5 | gain_dbi_x10 | s | `-3.5 dBi` |
| 6 | boom_cm | u | |
| 7 | length_dm | u | feedline or wire length, `30 m` |
| 8 | count | u | quantity |
| 9, 10, 11 | version, os, cpu | str | |
| 12 | ram_mb | u | |
| 13 | iface | u | bitmask over IFACES |
| 14 | modes | list | mode-category indexes |
| 15 | sections | u | `4 sections` |
| 16 | wind_area_dft2 | u | tenths of ft2 |
| 17-20, 27 | rotator, feedline, antenna, tower, link | u | a full code (29.2) |
| 21 | freq_khz | u | |
| 22 | name | str | a label ("main", "club") shown in front |
| 23 | role | u | index of ROLES (main, backup, portable, mobile, base, repeater, receive only, contest, emergency) |
| 24 | power_mw | u | |
| 25 | serial | str | |
| 26 | year | u | |
| 28, 29, 30 | capacity_kg, mast_mm, tilt_deg | u | |
| 31 | custom | str, str | **generic key/value**: `str key`, `str value`; may repeat |

BANDS (bit 0 first): 2200 m, 630 m, 160 m, 80 m, 60 m, 40 m, 30 m, 20 m, 17 m, 15 m, 12 m, 10 m, 6 m, 4 m, 2 m, 1.25 m,
70 cm, 33 cm, 23 cm, 13 cm, 9 cm, 5 cm, 3 cm, other. IFACES: USB, CAT, soundcard, serial, Ethernet, WiFi,
Bluetooth, GPIO, USB-OTG, GPS, CI-V, PTT, I2C.

Strings are `str` as in §2 (raw UTF-8 or STX1). The layout box is optional: without one the receiver decides how to show
the list. A box makes the list a drawn element: lines are `- ` plus the expanded item, the title (if any) first and larger,
the type size fitted to the box and never above 9 units.

### 29.4 Receiver behaviour (normative)

| situation | action |
|---|---|
| receiver has no equipment extension | skip the `x` chunk (it is ancillary); draw the picture |
| `dict_id` is not installed | show every code item as *unknown model #N (dict vV)*; show free-text and user items normally; notice *Equipment dictionary id N is not installed*; suggest installing it |
| `dict_version` newer than the receiver's | resolve the codes it has; for a code it lacks show *unknown model #N (dict vV): upgrade the equipment dictionary*; notice *Upgrade recommended* (the mismatch policy of §19) |
| `dict_version` older | resolve normally (ids are never reused) |
| attribute id unknown, class known | parse and ignore |
| reserved flag bit or reserved item form | skip the whole list with a notice |
| payload truncated or malformed | skip the list with a notice |

The receiver MAY show the entry's own facts from its dictionary (`spec_summary`) and, for a coax item with a length, the loss at
a stated frequency by log-log interpolation of the dictionary's datasheet points (30 to 900 MHz only; no extrapolation).
The sender MUST NOT rely on a receiver showing more than the lines.

### 29.5 Custom entries

Nothing about a piece of gear has to be in the dictionary:

1. **Free text.** Form 1 carries the name as a string with the category in the header and the same attributes, so a
   homebrew receiver is `{cat rig, text "Homebrew DC receiver", bands 40 m, custom IF=none}`.
2. **Generic attributes.** Attribute 31 carries any `key`/`value` pair, and may repeat.
3. **Inline user table** (flag 2). The sender defines its own entries once (category, name, attributes) and refers to them with
   form 2 as many times as it likes. This is how a club sends its own gear list (or an editor's "my equipment" table) and
   how a private dictionary extension travels: entries are local to the file and use no registry id.
4. **Another dictionary** (`dict_id` > 0) for a table a group publishes itself. A receiver that does not hold it falls back to
   the lines it can show (free text, user items) and says so.

Editors should offer the dictionary for matching and fall back to a custom entry rather than losing the text:
`equip.suggest("IC-7300 100 W into a 3 el Yagi 12 m up")` returns an item for the best dictionary match with `power_w`
and, separately, a free-text item for what does not match.

### 29.6 Integration with other features

- **Station and QSL cards.** A list in a box replaces the `Rig / Ant / Pwr` text line (`samples/gallery/station_card`,
  `fieldday_setup`). A separate list can sit beside the QSO table.
- **Dimension models.** Dimension PARAM key **26** (`Model`, a `u` code) names the dictionary entry behind a dimensioned
  model, for example the ROHN 25G tower (`samples/gallery/model_tower_equip`). The receiver prints the entry name; a code it lacks
  prints *unknown model #N (dict vV)*.

### 29.7 Size

`spec/equipment/SAVINGS.md` (generated by `tools/equipment_savings.py`) compares the list as a dictionary payload, as plain UTF-8,
as SCRIBE strings, and as zlib and brotli of the plain text. The 15-item home station is 367 bytes of plain text and
95 bytes as an `x` chunk (26 %); `Icom IC-7300, 100 W` is 19 bytes of text and 13 bytes in a file, 8 of them the payload.
A list whose entries are all free text costs about what the strings cost (3 items: 54 bytes of payload, 75 bytes of plain text), plus the chunk framing.
Test vectors are in `spec/equipment/VECTORS.md` (payloads, and what a receiver shows) and the core vector `equipment_list`.
The dictionary is built by `tools/build_equipment.py` from `spec/equipment/*.csv`; its `--check` refuses any change that
renumbers or removes an entry.

### Examples

The equipment on these cards is illustrative. The names and specifications are not in the files: each line is a dictionary code plus a few attributes, and the viewer expands it from its own copy.

![station_card](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/station_card/station_card.png)

**station_card**: a station card with a 15-item equipment list (an `x` chunk, ext 65) beside a QSO table.

![fieldday_setup](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/fieldday_setup/fieldday_setup.png)

**fieldday_setup**: three stations, each its own list with a title and a layout box.

![model_tower_equip](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/model_tower_equip/model_tower_equip.png)

**model_tower_equip**: the dimensioned ROHN 25G tower. Its `Model` row is PARAM key 26, a dictionary code that the viewer prints as the entry name.

### Byte savings

Generated by `tools/equipment_savings.py`. All numbers are measured with the reference encoder.

| scenario | items | plain UTF-8 | as SCRIBE strings | zlib | brotli | dictionary payload | x chunk in file | vs plain | vs brotli |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| one rig line | 1 | 19 | 16 | 27 | 23 | 8 | 13 | 68% | 57% |
| QSL rig/ant/power line | 2 | 42 | 37 | 50 | 46 | 10 | 15 | 36% | 33% |
| home station (station_card) | 15 | 367 | 287 | 280 | 264 | 90 | 95 | 26% | 36% |
| field day (fieldday_setup) | 16 | 302 | 242 | 247 | 231 | 121 | 136 | 45% | 59% |
| free text only | 3 | 75 | 48 | 79 | 77 | 54 | 59 | 79% | 77% |

- *plain UTF-8*: the text a receiver shows for the list, one line per item.
- *as SCRIBE strings*: the same lines as TEXT strings (raw or STX1, with length prefixes).
- *zlib / brotli*: the plain text compressed, no preset dictionary. Short lists barely compress.
- *dictionary payload*: the extension payload alone. *x chunk in file*: the bytes it adds to a `.sbrd` (framing, CRC, ext id).
- *vs plain / vs brotli*: the in-file cost as a share of those two. Below 100 % is a saving.

The dictionary is held by the receiver, so its size is not in the file; the viewer carries it once (see STATS.md for the JSON and compact binary sizes).

Notes:

- **one rig line**: `Icom IC-7300, 100 W`.
- **QSL rig/ant/power line**: the QSL card's `Rig / Ant / Pwr` line, with a real rig.
- **home station (station_card)**: 15 items: rig, amp, tuner, beam, dipole, coax, tower, Pi, 3 programs, interface, PSU, key.
- **field day (fieldday_setup)**: three stations, 16 items; the payload also carries titles and layout boxes, which the plain column does not.
- **free text only**: worst case: nothing in the dictionary, just the container.

### The data

The dictionary has 1994 entries in 13 categories (about 835 of them rigs). Files, in the repository under `spec/equipment/`: `equipment-dict-v1.json` (the bundle for editors and viewers), `equipment-dict-v1.sbeq` (compact binary), the `*.csv` sources, `SOURCES.md`, `STATS.md`, `SAVINGS.md`, `VECTORS.md` and `vectors.json`. The reference API is `scribe/scribe/equip.py`: `load()`, `Dictionary.find / search / best`, `suggest()`, `encode / decode`, `chunk / from_chunk`, `lines()`, `to_binary / from_binary`.
