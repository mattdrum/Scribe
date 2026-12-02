# SCRIBE equipment dictionary

A versioned, append-only table of amateur-radio gear that a receiver holds locally, so a station list is a few codes
instead of text. Format and receiver rules: SPEC section 29 (`spec/scribe-1.0.md`). Optional and ignorable: a receiver that does not
have it draws the picture without the list.

## Files (stable paths for editors and viewers)

| file | what |
|---|---|
| `equipment-dict-v1.json` | **the bundle**: all categories and entries, ids frozen. Dictionary id 0, version 1. About 459 KB (50 KB deflated). |
| `equipment-dict-v1.sbeq` | compact binary form: names and the main numeric facts. About 37 KB (19 KB deflated). Read with `equip.from_binary`. |
| `*.csv` | the editable sources, one per category. `id` columns are frozen. |
| `SOURCES.md` | where each category's figures come from, and the caveats |
| `STATS.md` | counts, field coverage, sizes |
| `SAVINGS.md` | byte-savings table (dictionary vs plain UTF-8, SCRIBE strings, zlib, brotli) |
| `VECTORS.md`, `vectors.json` | payload vectors: hex and what a receiver shows |

Regenerate with `python tools/build_equipment.py` (`--check` fails on a stale file or any change that renumbers or removes an entry).
`tools/equipment_seed/` holds the one-off scripts that seeded the CSVs from the public sources. Once released, ids are never reused:
to add gear, append rows (new `id` = next number) and bump `DICT_VERSION`.

## Categories

13 categories, 1,994 entries in version 1. Every figure has a source URL on its row; a blank field means the source did not state it.

| cat | file | entries | fields |
|---:|---|---:|---|
| 1 rig | rigs.csv | 835 | make, model, nickname, type, bands (+`bands_mask`), modes (+`modes_mask`), max_power_w, power_note, year_intro / year_from / year_to, sdr, note, source |
| 2 computer | computers.csv | 26 | name, class, os, cpu_class, ram, interfaces (generic classes plus Raspberry Pi 5 / 4B / 3B+ / Zero 2 W) |
| 3 antenna | antennas.csv | 427 | make, model, type, family, directivity, bands, max_gain, params (which attributes make sense) |
| 4 tower | towers.csv | 17 | name, kind, face_width_in, section_ft, std_guyed_height_ft (ROHN 25G / 45G / 55G, crank-up, tilt-over, push-up, ...) |
| 5 rotator | rotators.csv | 88 | make, model, type, wind area, effective moment, vertical load, mast OD (Hy-Gain HAM-IV, T2X; Yaesu G-450A / 800DXA / 1000DXA / 2800DXA; ...) |
| 6 software | software.csv | 57 | name, category, modes (only those the page states), url |
| 7 amplifier | amplifiers.csv | 112 | make, model, bands, max_output_w |
| 8 tuner | tuners.csv | 68 | make, model, type |
| 9 feedline | feedlines.csv | 19 | name, kind, z_ohm, od_in, loss per 100 ft at 30 / 50 / 150 / 450 / 900 MHz |
| 10 power | power.csv | 221 | make, model, type, voltage, max_current_a |
| 11 interface | interfaces.csv | 20 | make, model, kind (SignaLink, Digirig, RigExpert, ...) |
| 12 accessory | accessories.csv | 59 | make, model, type (microphones, keys, paddles, CW gear) |
| 13 mode | modes.csv | 45 | name, family |

Rig coverage: 835 transceivers, receivers, SDRs, handhelds, mobiles and LoRa nodes; see `STATS.md` for the split by type and make.

## For editors: lookup, match, custom entry

```python
from scribe import equip as E
d = E.load()                                   # the bundled JSON; E.load(path) for another copy
d.find("rig", "Icom IC-7300")                  # exact (normalised) -> index or None
d.search("ic 7300", cat="rig")                 # fuzzy: [(score, cat_name, index, display_name), ...]
d.best("ft-991a")                              # best match >= 0.8, or None
item = E.suggest("IC-7300 100 W")              # free text -> dictionary item + attributes; free-text item if nothing matches
eq = E.Equip([item, E.text("antenna", "Random wire, 41 m", {"height_dm": 60}),
              E.text("rig", "Homebrew DC receiver", {"custom": {"IF": "none"}})],
             title="Home", box=(10, 10, 200, 150))
doc.append(E.chunk(eq))                        # an ignorable x chunk, ext id 65
E.lines(eq)                                    # what a receiver shows, one string per item
```

Custom entries need no dictionary: free text (`E.text`) with attributes, the generic `custom` key/value attribute, or an inline user table
(`Equip(user_table=[...])` with `E.user_ref` items) that travels in the file. Attribute ids and units are in SPEC section 29.3. A code is `index << 4 | cat`
(`E.code(cat, index)`); dimension PARAM key 26 carries one.

Compat: the dictionary id and version travel with each list. An older receiver shows `unknown model #N (dict vV)` and suggests an upgrade.
The encoder leaves capability bit 32768 unset unless `doc.advisory_caps = True` (advisory, like bits 8192 and 16384).
