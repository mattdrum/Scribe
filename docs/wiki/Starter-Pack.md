# Starter Pack

Part of the [[Home|SCRIBE 1.0 draft]]. [[Equipment-Dictionary]] [[Lexicon]] [[Maps]] [[Mismatch-Policy]] [[Registry]] [[Samples-Gallery]]

## 31. Starter pack: templates, themes, blocks and template-by-reference (x chunk, ext id 67, capability bit 131072)

A QSL card is mostly the same few things (callsign banner, QSO table, signal report, map, station block) in a style the
operator likes. The **starter pack** is a set of ready-made *templates* (26 layouts: classic, minimal, contest, POTA,
SOTA, DX/IOTA, satellite, holiday, SWL report, digital-mode, eyeball), a separate layer of *themes* (14 looks: palette,
fonts, frame, ornaments, background, accent shape), and a library of drop-in *blocks* that the templates are built from.
Any template takes any theme, so 26 × 14 = **364** ready combinations, and any palette role can be overridden besides.
Everything is ordinary SCRIBE. A **filled-in** card is a plain `H` + `D` stream any v1 receiver draws; it needs nothing
from this section. **Template-by-reference** is an optional shortcut for receivers that hold the same pack: the sender
names the template and theme and sends only the slot values, about a quarter of the bytes (§31.8).

### 31.1 Layers

| layer | what it is | where it lives |
|---|---|---|
| theme | 12 palette roles (`bg paper ink muted accent accent2 head headink line panel hilite shade`), a font and weight per text style (`title head body mono script`), a frame style, an ornament set, a background treatment, a header accent shape | `scribe/themes.py`, manifest `themes` |
| template | a layout tree of blocks with named *slots*; draws nothing by itself | `scribe/templates.py`, manifest `templates` |
| block | one drop-in drawing (header, QSO table, map, ...) with a size, parameters and the slots it reads | `scribe/blocks.py`, manifest `blocks` |
| slot | a named, typed value (call, grid, UTC, ...) with a global id | `scribe/slots.py`, manifest `slots` |

A theme never changes a template's structure, only its look. A template never contains colours, only palette *roles*.
That is what makes the two orthogonal. Blocks available: `frame`, `panel`, `header`, `banner`, `to_radio`, `qso_table`, `signal_report`, `map_pin`, `equip_block`, `station_info`, `badge`, `qr`, `logo_placeholder`, `separator`, `icon`, `chart_stub`, `greeting`, `kv`, `text_line`.

### 31.2 Slots

Slot ids are global, append-only and never reused. A receiver that does not have a template can still decode every slot
it knows and list `label: value`. A keyed receiver skips unfamiliar fields by their wire class and continues with later fields.
A historical alpha list ends at the first unknown slot ID.

| id | name | type | label |
|---:|---|---|---|
| 1 | `call` | str | Call |
| 2 | `name` | str | Name |
| 3 | `qth` | str | QTH |
| 4 | `grid` | grid | Grid |
| 5 | `date` | date | Date |
| 6 | `utc` | utc | UTC |
| 7 | `band` | band | Band |
| 8 | `mode` | mode | Mode |
| 9 | `rst_s` | rst | RST sent |
| 10 | `rst_r` | rst | RST rcvd |
| 11 | `freq` | freq | Frequency MHz |
| 12 | `their_call` | str | To radio |
| 13 | `their_grid` | grid | Their grid |
| 14 | `their_name` | str | Their name |
| 15 | `park_ref` | str | Park |
| 16 | `summit_ref` | str | Summit |
| 17 | `iota_ref` | str | IOTA |
| 18 | `satellite` | str | Satellite |
| 19 | `power_w` | uint | Power W |
| 20 | `snr` | snr | SNR dB |
| 21 | `qsl_via` | str | QSL via |
| 22 | `greeting` | str | Greeting |
| 23 | `message` | str | Message |
| 24 | `event` | str | Event |
| 25 | `venue` | str | Venue |
| 26 | `contest` | str | Contest |
| 27 | `exch_s` | str | Exchange sent |
| 28 | `exch_r` | str | Exchange rcvd |
| 29 | `dxcc` | str | Country |
| 30 | `operator` | str | Operator |
| 31 | `year` | uint | Year |
| 32 | `rig_text` | str | Rig |
| 33 | `ant_text` | str | Antenna |
| 34 | `qsos` | qsos | QSOs |
| 35 | `max_el` | uint | Max elevation |
| 36 | `sat_mode` | str | Sat mode |
| 37 | `uplink` | freq | Uplink MHz |
| 38 | `downlink` | freq | Downlink MHz |
| 39 | `score` | uint | Score |
| 40 | `qso_num` | uint | QSO number |
| 41 | `url` | str | URL |
| 42 | `sota_pts` | uint | SOTA points |
| 43 | `elev_m` | uint | Elevation m |
| 44 | `qsl_req` | qslreq | QSL request |
| 45 | `tagline` | str | Tagline |
| 46 | `club` | str | Club |
| 47 | `heard` | str | Heard |
| 48 | `pass_utc` | utc | Pass UTC |

Keyed strings carry a byte count and raw UTF-8. A standard band or mode is one unsigned index. A custom enum label uses the class-3 escape described in ADR 0013 §3.1. The class-2 QSO list wraps its row count and positional row data in a byte length. Historical alpha strings use a tagged length and support STX1. The slot registry and the value encodings are specified in ADR 0013 §§3–4.

**Field formats.** A template draws text through *field formats*, evaluated by the receiver over the slots (these become
the `F` chunk's strings): `{name}` is the slot's display text, `{name|default}` falls back to the default when the
slot was not sent, and `{? text with {name} ?}` is an optional group, shown only when every slot inside it was sent. A
slot that is absent and has no default makes its field the empty string; the receiver never draws a placeholder.

### 31.3 Themes

| id | key | name | background / frame / ornament / header shape |
|---:|---|---|---|
| 1 | `parchment` | Classic parchment | fibers / double / flourish / ribbon |
| 2 | `modern` | Modern flat | flat / thin / none / tab |
| 3 | `dark` | Dark | gradient / rounded / ticks / bar |
| 4 | `contrast` | High contrast (accessible) | flat / thick / none / bar |
| 5 | `retro` | Retro 70s | dots / rounded / stripes / stripe |
| 6 | `tactical` | Military / tactical | hatch / corners / chevrons / slash |
| 7 | `nautical` | Nautical | waves / rope / anchor / ribbon |
| 8 | `christmas` | Holiday: Christmas | snow / lights / stars / ribbon |
| 9 | `winter` | Holiday: winter ice | snow / double / snow / bar |
| 10 | `mono` | Minimal mono | flat / none / none / underline |
| 11 | `print` | Print-friendly B&W | flat / single / none / outline |
| 12 | `blueprint` | Blueprint | grid / corners / ticks / bar |
| 13 | `sunset` | Sunset gradient | gradient / rounded / stars / slash |
| 14 | `park` | Park / field | contour / stitched / pines / tab |

Theme ids are append-only. Each theme supplies all 12 roles; the pack's checks hold ink on paper to a contrast ratio of at least
7:1, header text on header, accent on panel and muted on paper to at least 4.5:1, and the *High contrast* theme to 7:1
for every text pair. Overrides set single roles to any 24-bit colour (§31.5), which is how a sender adds its own accent
to any theme.

### 31.4 The pack and its manifest

The pack is two files and one hash, published at `spec/starter/` and meant to be fetched from GitHub the same way as the
other dictionaries:

* `starter-pack-v1.json`: the manifest. Fields: `pack_id` (1), `version`, `ext_id` 67, `capability_bit` 131072,
  `roles`, `slots`, `themes`, `templates` (id, key, label, family, orientation, size, default theme, example slots, the
  field formats, the layout tree and its resolved `boxes`), `blocks` (name, label, default size, parameters, slots read), and
  `sbtp` (`file`, `bytes`, `sha256`). The viewer or editor loads it as a palette: pick a template, a theme, fill the
  slots, drop blocks on a canvas.
* `starter-pack-v1.sbtp`: the compiled templates. `"SBTP"`, version byte 1, `u pack_id`, then a brotli stream of
  `u n` and per entry `u template_id, u theme_id, u length`, and a stream-form SCRIBE `T` chunk. One entry per
  template and theme (364 entries, about 17.8 KB together). A receiver that holds the pack needs this file and no other.
* `COSTS.md` and `costs.json`: byte tables, generated.

Updates are append-only: new templates, themes, blocks and slots take new ids, and nothing is renumbered or removed. A
receiver verifies `sha256` and refuses a pack that does not match its manifest. The reference build is
`tools/build_starter.py`; `--check` fails when the committed files differ from what the code builds. The pack is **dictionary id 7** (`starter`, §32.1): the dictionary manifest (`spec/dictionaries/manifest.json`, §32.3)
lists the JSON with its size, SHA-256 and URL and the `.sbtp` as a *companion* file of the same version, and the update
client fetches and verifies both; a receiver prefers the newest cached version over its bundled copy. The manifest keys are
documented in `spec/starter/README.md`.

**Compiled templates.** A `T` chunk is ordinary: palette ops, then drawing ops whose text is `FIELD` (and table cells
`("F", i)`), so the matching `F` chunk (SPEC §3.4) supplies the strings. Palette slots: 0..15 standard; **16..27 the 12
theme roles** (paint value = slot + 1); 28..47 gradients and shades a template needs; **48 and up** are left to the
sender's own chunks (below). A palette override replaces the RGB of one of the role slots; no other part of the `T`
chunk changes.

**Dynamic regions.** A map with a path, a QR code and an equipment list depend on data a template cannot hold. A
template reserves a *region* for each; the sender adds that content as ordinary chunks (a `D` chunk with `MAPVIEW`,
`GEOMARK`, `GEOPATH` or `QR`, an `x` chunk ext 65) after the reference, using palette slots from 48. A receiver without
the pack draws those chunks anyway, which is why they are part of the stream rather than of the pack. A future version
may let the receiver generate them from the slots (§31.9).

### 31.5 Template reference payload

One lower-case **`x` chunk**, extension id **67**, ancillary. Payload after the `u ext_id`:

```
TPLREF  = b flags  [u pack_id]  [u lib_version]  u template_id  [u style_id]
          [u theme_id]  [overrides]  [switches]  [header_extensions]  slots
flags   = bit 0 theme id present (else the template's default theme)
          bit 1 palette overrides present
          bit 2 pack id present (else pack 1)
          bit 3 keyed slots (set on every new payload)
          bit 4 style, bit 5 switches, bit 6 library version, bit 7 header extensions
switches = u n, n * ( u key, u value )
header_extensions = u n, n * ( u key, u length, length bytes )
overrides = u n, n * ( b role, b r, b g, b b )          role = index into the 12 theme roles
slots   = keyed_count n, n * ( u key, value )                      key = slot_id << 2 | wire_class
          class 0 = u; class 1 = signed zigzag; class 2 = u len + bytes
          class 3 = u type_id + u len + (u sem_ver + payload)
          or: b (0x40 + n), n * ( b frozen_slot_id, value_by_tag ), n = 1..48
          historical bit 3 clear = u n, n * ( b slot_id, alpha value )
```

With bit 3 set, a first list octet of `0x41`–`0x70` selects short tags for the frozen slots 1–48. Keyed counts 65–112 use two octets, `(n | 0x80), 0x00`. Ordinary keys and length-delimited compact groups carry future fields. Writers encode each valid candidate and emit the smallest. Ties prefer plain keyed fields, then groups, then short tags. ADR 0013 §§4.4–4.5 defines the value layouts and grouping rules.

So a theme costs **1 byte** (its id) and **0 bytes** when the template's default theme is wanted; the first palette
override costs 5 bytes (`u n` + 4) and every further one 4. Slots are sent in any order; a slot sent twice keeps the last
value. Test vectors: `spec/starter/vectors.json`
(slot encodings, field formats and three complete payloads, e.g. template 1, theme 7 + accent override).

### 31.6 Capability bit and receiver behaviour (normative)

Capability bit **131072** (`tplref`, *ignorable*, bit index 17) is **advisory** (§3.1.1): the reference encoder leaves
it unset unless `doc.advisory_caps = True`. It is not a profile bit a decoder must support. **Coordination:** ext id 66
and bit 65536 are the lexicon (§30); 67 and 131072 are this section; ids and bits in the same ranges are assigned by
adding a row to `spec/registry.md`.

A receiver that knows ext 67 and holds pack `pack_id` with the template:

1. expands the reference: the compiled `T` chunk for (template, theme), the overrides applied to the role colours,
   and an `F` chunk whose strings are the template's field formats evaluated over the slots (`F` chunk `tcrc` is the
   template CRC of the result);
2. draws it as for any `T`/`F` pair, then the sender's other chunks (map, QR, equipment) on top;
3. draws the result **pixel-identically** to the filled-in card the sender would have sent with the same theme, slots
   and overrides (the reference implementation tests this for every template).

Otherwise (no ext 67, no such pack, no such template or theme, or a damaged payload) the receiver follows §19: it draws
what it has (`H` canvas, the map, QR and equipment chunks after the reference are normal chunks), lists the slot values it
could decode as `label: value` text, and says so in a notice: which template and pack the message uses and that the
starter pack should be installed or updated. A receiver that does not know ext 67 at all skips the chunk as any
unknown ancillary chunk and shows nothing for it. **A sender that cannot be sure the receiver holds the pack
sends the filled-in form; the filled-in form is always valid and always renders.**

A by-reference card is drawn at the template's nominal text sizes. The filled-in form may shrink text to fit a long
value; a by-reference receiver cannot, so the sender checks the fit (the reference sender warns) and falls back to
filled-in or shortens the text.

### 31.7 Filled-in cards

`scribe.templates.fill(name, theme=..., accent=..., **slots)` returns a normal document (`H`, `D`, and an `x` chunk of ext 65 for
the equipment list): no `T`/`F`, no ext 67, nothing that a v1 receiver lacks. `fill_ref` returns the by-reference
form. `scribe.blocks.place(builder, block, x, y, w, h, theme=..., **params)` draws one block into a builder. Python API summary: `templates.list()`,
`templates.fill(...)`, `templates.fill_ref(...)`, `templates.manifest()`, `templates.example(key)`, `blocks.list()`,
`blocks.place(...)`, `blocks.suggest_greeting(date, ...)` (a seasonal greeting from the lexicon's holiday table, §30.5).

### 31.8 Byte cost

File-form sizes for the fictional starter examples are generated from the shipped cards. See `spec/starter/COSTS.md` for the full tables.

| id | template | size | filled-in (B) | by reference (B) | slots only (B) |
|---:|---|---|---:|---:|---:|
| 1 | `classic-l` | 640×408 | 858 | 285 | 68 |
| 2 | `classic-p` | 408×640 | 976 | 285 | 68 |
| 3 | `classic-l-multi` | 640×408 | 961 | 345 | 128 |
| 4 | `classic-l-nomap` | 640×408 | 815 | 164 | 68 |
| 5 | `minimal-l` | 640×408 | 464 | 93 | 68 |
| 6 | `minimal-p` | 408×640 | 497 | 93 | 68 |
| 7 | `contest-l` | 640×408 | 838 | 281 | 184 |
| 8 | `contest-p` | 408×640 | 726 | 254 | 199 |
| 9 | `pota-l` | 640×408 | 1349 | 305 | 90 |
| 10 | `pota-p` | 408×640 | 1134 | 265 | 90 |
| 11 | `pota-l-multi` | 640×408 | 1452 | 366 | 151 |
| 12 | `sota-l` | 640×408 | 1386 | 297 | 83 |
| 13 | `sota-p` | 408×640 | 1174 | 258 | 83 |
| 14 | `dx-l` | 640×408 | 1422 | 281 | 90 |
| 15 | `dx-p` | 408×640 | 1199 | 242 | 90 |
| 16 | `dx-l-multi` | 640×408 | 1491 | 326 | 134 |
| 17 | `sat-l` | 640×408 | 979 | 188 | 92 |
| 18 | `sat-p` | 408×640 | 911 | 145 | 92 |
| 19 | `holiday-l` | 640×408 | 1043 | 117 | 92 |
| 20 | `holiday-p` | 408×640 | 1014 | 117 | 92 |
| 21 | `swl-l` | 640×408 | 603 | 168 | 72 |
| 22 | `swl-p` | 408×640 | 561 | 125 | 72 |
| 23 | `ft8-l` | 640×408 | 849 | 244 | 147 |
| 24 | `ft8-p` | 408×640 | 942 | 258 | 161 |
| 25 | `eyeball-l` | 640×408 | 875 | 191 | 123 |
| 26 | `eyeball-p` | 408×640 | 769 | 191 | 123 |

The 26 default-theme examples average **972 B filled-in and 226 B by reference**.
The reference file includes the canvas and any map, QR or equipment chunks. The slots-only column counts the extension-67 payload. A non-default theme adds its varint ID.
The filled-in examples average 670 B in Minimal mono and 1,306 B in Nautical.

### 31.9 Not in version 1

The receiver does not yet generate the map, QR or equipment regions from the slots, so those travel as chunks and
dominate the by-reference size; the `greeting` slot is plain text, not a lexicon token (§30) (a `phrase` slot type
would cut it to a couple of bytes); the map base is the built-in coarse `land` outline unless the sender asks for the
receiver-side `osm` tiles; the pack's updater shares its manifest shape with the other dictionaries but not yet code.

### Every template

One picture per template, default theme, with the bytes of the filled-in card and of the by-reference form (fictional example data and illustrative contacts).

![contact sheet](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/starter/contact_sheet.png)

### Every theme

![themes](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/starter/themes_sheet.png)

### Every template with every theme

26 templates x 14 themes = 364 ready combinations; the same cards, one theme per column.

![matrix, landscape templates](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/starter/matrix_landscape.png)

![matrix, portrait templates](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/starter/matrix_portrait.png)

### Drop-in blocks

The building blocks the templates are made of. Each is available through `scribe.blocks.place(...)` and as a `.sbrd` + `.png` under `samples/starter/blocks/`.

![blocks](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/starter/blocks_sheet.png)

![block variants](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/starter/block_variants_sheet.png)

### Byte cost per theme

Average over all templates, same data. By reference, a theme costs 0 or 1 byte.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 902 | 625-1149 | 227 | 1 |
| Modern flat | 2 | 732 | 464-978 | 227 | 1 |
| Dark | 3 | 801 | 531-1045 | 227 | 1 |
| High contrast (accessible) | 4 | 721 | 456-961 | 227 | 1 |
| Retro 70s | 5 | 812 | 544-1054 | 227 | 1 |
| Military / tactical | 6 | 868 | 591-1115 | 227 | 1 |
| Nautical | 7 | 1306 | 969-1623 | 227 | 1 |
| Holiday: Christmas | 8 | 1239 | 969-1486 | 227 | 1 |
| Holiday: winter ice | 9 | 969 | 698-1207 | 227 | 1 |
| Minimal mono | 10 | 670 | 419-918 | 227 | 1 |
| Print-friendly B&W | 11 | 672 | 410-907 | 224 | 1 |
| Blueprint | 12 | 864 | 596-1101 | 227 | 1 |
| Sunset gradient | 13 | 882 | 610-1130 | 227 | 1 |
| Park / field | 14 | 1140 | 803-1452 | 227 | 1 |

### Using it

```python
from scribe import templates, blocks
templates.list()                                   # id, key, family, size, slots, example data
doc = templates.fill('pota-l', theme='nautical', accent='#00a86b',
                     call='K4XYZ', name='Alex', grid='EM86qe',
                     their_call='W1AW', park_ref='K-4571')   # plain SCRIBE, any receiver draws it
ref = templates.fill_ref('pota-l', theme='nautical', ...)   # by reference; needs the pack at the receiver
blocks.place(builder, 'qso_table', 20, 200, 600, 100, theme='dark', qsos=[...])
```

`python -m scribe.templates list|themes|blocks|fill KEY out.sbrd --theme N --ref slot=value ...` does the same from the command line. The editor palette is `spec/starter/starter-pack-v1.json`.

### The data

In the repository under `spec/starter/`: `starter-pack-v1.json` (manifest), `starter-pack-v1.sbtp` (compiled templates), `COSTS.md`, `costs.json`, `vectors.json`. Rebuilt and checked by `tools/build_starter.py` (`--check` in the test suite). Code: `scribe/scribe/{slots,themes,blocks,templates,tplref}.py`.
