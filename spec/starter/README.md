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
doc = templates.fill("classic-l", theme="dark", accent="#e63946", call="K4MBD", grid="EM86pe", their_call="W1AW")
ref = templates.fill_ref("classic-l", theme="dark", call="K4MBD", their_call="W1AW")   # by reference
```

Loading: a receiver loads the manifest and `.sbtp` from this directory, or from a directory it chooses
(`scribe.tplref.load_pack(dir)`; the sha256 is verified). The manifest has the same shape as the other versioned
dictionaries (manifest + data file + hash, append-only ids) so a common GitHub updater can fetch them together.
