# TOOLS — exact commands discovered for SCRIBE card generation

Repo: `/home/mdrummonds/Scribe` (branch `main`). All commands verified by running them.

## Environment setup (done)

```bash
cd /home/mdrummonds/Scribe
uv venv --python 3.12 .venv-scribe
uv pip install --python .venv-scribe/bin/python -r scribe/requirements.txt
uv pip install --python .venv-scribe/bin/python -e .     # installs the `scribe` console script
```

Notes:
- The package (`scribe-radio`) is defined by **the repo-root `pyproject.toml`**, not `scribe/pyproject.toml`.
  Installing only `requirements.txt` gives you the libraries but NOT the CLI.
- `python -m scribe` does **not** work (no `__main__`). Use the console script: `.venv-scribe/bin/scribe`.
- Python interpreter for all tooling: `/home/mdrummonds/Scribe/.venv-scribe/bin/python`.

## CLI commands (`scribe <cmd> <inp> [out]`)

| command | what it does | verified |
|---|---|---|
| `scribe encode in.svg out.sbrd [--chunk N] [--robust\|--compress dict]` | **SVG → .sbrd** via `compile_svg`. Input is SVG, not text/JSON. Prints stream bytes (file form = +8 magic). | yes |
| `scribe pack in.sbrd out.sbrd [--robust\|--compress dict]` | re-encode an existing doc with per-chunk compression (`min(raw, zstd)` for robust; also tries zstd+dict) — the size optimizer. Defaults to robust when no flag given. | yes |
| `scribe render in.sbrd out.png [--w W --h H] [--t T] [--page N] [--best-effort]` | decode (reject policy by default → exits with reason on invalid) and render PNG. No `--w` = native canvas size. | yes |
| `scribe info in.sbrd` | **the validator**: decodes under reject policy; prints form, core version, caps, libs and verdict `OK` or `REJECT: …`, plus notices/undecodable chunks. | yes |
| `scribe dump in.sbrd` | best-effort decode; chunk summary + every op (inspection/debug). | yes |
| `scribe disasm in.sbrd [out.scribe-asm]` / `scribe asm in.scribe-asm out.sbrd` | exact round-trip assembly text ↔ binary. Useful for hand-tuning bytes. | yes |
| `scribe svg in.sbrd out.svg` | SCRIBE → SVG (alternative visual check). | yes |
| `scribe id in.sbrd [--id-len 4\|5\|6\|8]` | message ID + refs. | not exercised |
| `scribe thread dir/ out.png` | render a thread of .sbrd files. | not exercised |
| `scribe gpx2sbrd in.gpx out.sbrd [--simplify M]`, `kml2sbrd`, `sbrd2gpx`, `sbrd2kml` | GPX/KML ↔ map records (old names gpx2vr etc. still work). | not exercised |
| `scribe qr in.sbrd [out.png] [--ecc L\|M\|Q\|H] [--scale 8] [--border 4] [--max-version V] [--svg]` | QR of the file (byte mode, smallest version; no out = print versions per ECC). Past v40 → multi-QR sequence. | not exercised |
| `scribe qr-decode scan.png\|dir\|'glob*' [out.sbrd]` | read QR back to .sbrd. | not exercised |

Global flags: `--stream` (write bare stream form, no 8-byte magic), `--best-effort`, `--compress none|robust|dict`.

**There is no "encode text/JSON" command and no standalone "measure size" command.**
Workarounds (repo library code):
- Generate from Python with the Builder API (below) — this is how all benchmark cards are made.
- Measure: `stat -c %s out.sbrd` for file-form bytes; stream form = file − 8. `encode`/`pack` also print the stream size.

## Budget gate (1,281 cases)

```bash
cd /home/mdrummonds/Scribe && .venv-scribe/bin/python tools/check_slot_budgets.py
# verified output: "1283/1283 template and input budgets passed."  (~2.4 s)
# (An earlier session note said 1281/1281; re-runs on this checkout deterministically report 1283/1283 — transcription error.)
```

## Python generation API (the workhorse)

```python
from scribe.builder import Builder          # b = Builder(w, h, bg="#fff")
b.rect(...); b.text(x, y, "…", size=10); b.table(x, y, colw, rowh, cells, header=True)
b.chart(x, y, w, h, did, style="line", grid=True)   # needs dataset via b.record(("DATASET"?, ...)) — see samples_gen.py
b.mapview(x, y, w, h, lat0, lon0, lat1, lon1, proj=..., basemap="land")
b.geomark(lat, lon, label="", sym=0); b.geopath(latlon, q=4)
b.dims(*items)                               # LIN/CHAIN/RAD/ANG/NOTE/PARAM dimension items
b.qr(x, y, module, data, ecc="M"); b.link(x, y, w, h, target, action="uri")
b.lathe/extrude/mesh/wire/place/camera/light/draw3d   # 3D (gid-scoped)
doc = b.build()                              # F.Doc with H/S/T/D/A/u/r chunks as needed

from scribe.format import encode, as_file    # bytes = as_file(encode(doc, compress="robust"))
```

Higher-level generators (all verified to exist; signatures checked):
- `scribe.templates.list()` / `.fill(name, theme=…, accent=…, **slots)` → filled-in Doc (plain H+D+x65); `.fill_ref(...)` → by-reference TPLREF (ext 67) doc. 26 templates × 14 themes; sizes in spec §31.8 (`spec/starter/COSTS.md`).
- `scribe.lexicon.place(doc, text, box=None, compress=(None,"robust","dict"))` — encodes a text as plain TEXT ops or lexicon x-chunk and keeps the smallest on-air form (lossless). Also `.segment(text)`.
- `scribe.equip.Dictionary` / `equip.code(cat, index)`; items with attrs → ext 65 list (`x` chunk).
- `scribe.forms.schema(form_id)`, `_wval/_rval` — ICS/ARRL/SKYWARN form schemas (dict 4); a form record is one x-chunk ext 68: only filled fields are sent.
- `scribe.blocks.place(builder, block_name, x, y, w, h, theme=…, **params)` — drop-in blocks (frame, header, qso_table, map_pin, equip_block, …).

Reference pipelines to copy from: `scribe/samples_gen.py` (QSL, ICS-213 drawn vs form record, map sketch, animation), `scribe/samples2.py`, `samples3.py`.

## Validation + render loop used for every benchmark round

```bash
S=/home/mdrummonds/Scribe/.venv-scribe/bin/scribe
$S info  card.sbrd                 # must print "OK" (reject policy) = valid
$S render card.sbrd card.png       # native size; invalid input exits non-zero with reason
stat -c %s card.sbrd               # file-form bytes (stream + 8)
```

Visual scoring is done by looking at the PNG (vision), against a written checklist per prompt.
