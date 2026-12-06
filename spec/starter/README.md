# SCRIBE starter pack

Ready-made QSL templates, independent themes, drop-in blocks, and an optional template-by-reference chunk
(`x` chunk, ext id 67, capability bit 131072, SPEC section 31). Wiki: **Starter Pack**.

| file | what |
|---|---|
| `starter-pack-v1.json` | manifest: slot registry, themes, templates (layout tree, field formats, example data), blocks; the palette the viewer/editor loads. Carries the sha256 of the `.sbtp` |
| `starter-pack-v1.sbtp` | compiled templates, one `T` chunk per template and theme (26 x 14 = 364), brotli. What a receiver needs to expand a reference |
| `COSTS.md`, `costs.json` | byte costs: filled-in vs by reference vs slots only, per template and per theme |
| `vectors.json` | known-answer vectors: slot encodings, field formats, template-reference payloads |

Everything here is generated. `python tools/build_starter.py` rebuilds it and the previews in `samples/starter/`;
`--check` (run by the test suite) fails when the committed files differ from what the code builds.
Ids (slots, themes, templates, blocks) are append-only: add new ones at the end, never renumber or remove.

```python
from scribe import templates, blocks
templates.list()                      # what is in the pack
doc = templates.fill("classic-l", theme="dark", accent="#e63946", call="N0SIM", grid="FN42ab", their_call="W1AW")
ref = templates.fill_ref("classic-l", theme="dark", call="N0SIM", their_call="W1AW")   # by reference
```

Loading: a receiver loads the manifest and `.sbtp` from this directory, or from a directory it chooses
(`scribe.tplref.load_pack(dir)`; the sha256 is verified). The manifest has the same shape as the other versioned
dictionaries (manifest + data file + hash, append-only ids) so a common GitHub updater can fetch them together.

## Manifest format (`starter-pack-v1.json`)

For editors and viewers (the "palette"). JSON, UTF-8. Ids are append-only; unknown keys must be ignored. A manifest whose
`format` is not `scribe-starter-pack` or whose `version` is newer than the reader knows is shown read-only.

| key | type | meaning |
|---|---|---|
| `format` | string | always `"scribe-starter-pack"` |
| `id` | int | the dictionary id in the dictionary registry (SPEC 32.1): 7 |
| `companions` | string[] | files that travel with the manifest and are listed in the dictionary manifest as its companions: the `.sbtp` |
| `pack_id` | int | the pack named in a template reference (1 = this pack; the id is omitted from the chunk when 1) |
| `version` | int | pack version, bumped when anything is appended |
| `ext_id`, `capability_bit` | int | `67`, `131072`: the reference chunk (SPEC section 31) |
| `roles` | string[12] | colour roles in order: `bg paper ink muted accent accent2 head headink line panel hilite shade`. The index is the role number in a reference's palette override |
| `role_slot0` | int | palette slot of role 0 in compiled templates (16); paint value = slot + 1 |
| `slots` | object | slot id (string) -> `{name, type, label, example}`. `type` is one of `str grid date utc band mode rst snr freq uint qslreq qsos`; wire encodings in SPEC 31.2 |
| `enums` | object | `bands`, `modes`, `qsl_req`: the lists whose indexes the `band`, `mode` and `qslreq` slot types use. Index 0 of `modes` and `qsl_req` is "none/other" |
| `themes[]` | object | `id`, `key`, `label`, `tags[]`, `colors` (role -> `#rrggbb`), `fonts` (style -> Hershey font id), `weights` (style -> stroke weight), and the style names `bg`, `frame`, `ornament`, `accent`. Styles are `title head body mono script` |
| `templates[]` | object | `id`, `key`, `label`, `desc`, `family`, `orientation`, `size [w, h]`, `default_theme`, `slots[]` (names the template reads, `equip` = the equipment list), `fields[]` (field formats, in the order of the `F` chunk's values), `regions` (`map`, `equip`, `qr`: `[x, y, w, h]` where the sender's own chunks go), `layout`, `boxes` |
| `templates[].layout` | tree | the structure: `{"col": [[size, node], ...], "gap": n}`, `{"row": [...], "gap": n}` or a leaf `{"b": block, "p": params}`. `size` is pixels (int) or `"Nfr"` (share of what is left after fixed sizes and gaps) |
| `templates[].boxes` | list | the layout resolved: `{block, params, rect: [x, y, w, h]}` in card pixels, in drawing order. Use this to show drop zones without re-implementing the layout |
| `blocks[]` | object | `name`, `label`, `size [w, h]` (default), `params` (name -> description of accepted values), `slots[]` (slots the block reads) |
| `sbtp` | object | `file`, `bytes`, `sha256`, `entries`: the compiled-template file this manifest belongs to; refuse a file whose hash differs |

Previews: `samples/starter/templates/<key>/<key>.png` (and `.sbrd`, `.ref.sbrd`), `samples/starter/blocks/<name>.png`,
`samples/starter/themes/<key>.png`. A template with theme `T` is the template's layout drawn with theme `T`'s colours, fonts,
frame, ornaments, background and header shape; nothing else changes.

Editor workflow: list templates and themes from the manifest; fill `slots` (types give the input widgets); to send, either
call the encoder (Python `templates.fill` / `fill_ref`) or, in a client without it, draw the template with the receiver's
renderer and add the map, QR and equipment chunks in the `regions`. A template reference is always optional: if in doubt
send the filled-in card.

## Dictionary framework

The starter pack is **dictionary id 7** (`starter`) in the dictionary registry (SPEC section 32.1). It uses the same
update path as the others: `spec/dictionaries/manifest.json` lists `starter-pack-v1.json` with its size, SHA-256 and raw
URL, and the compiled `starter-pack-v1.sbtp` as a *companion* file of that version (same fields; the update client fetches
and verifies both, into `~/.cache/scribe/dictionaries/starter/v1/`). `scribe.tplref.load_pack()` prefers the newest cached
version over the copy in the repository. Allocation, checked against the dictionary framework: ext 67 / capability bit
131072 / SPEC section 31 here; ext 68 / 262144 / section 32 there.
