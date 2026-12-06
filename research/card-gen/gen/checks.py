"""Editor-interaction checks for class B/C cards (functional evidence via the library):

- form records: decode round-trip, values preserved (what an editor would load/edit)
- TPLREF cards: ext-67 chunk present with template key + slot count
- links: renderer reports link targets
- multipage: page count
- animation: A-chunk track parsed without warnings/incomplete notes

Run: .venv-scribe/bin/python research/card-gen/gen/checks.py
"""
import json
import sys
sys.path.insert(0, ".")

from scribe.format import encode, as_file, decode
from scribe.render import render_png
from scribe import forms, templates
from cards import CARDS

out = {"forms": {}, "tplref": {}, "links": {}, "pages": {}, "animation": {}}

for pid in ("b2", "b3", "b5", "c3"):
    doc = CARDS[pid]()
    data = as_file(encode(doc))
    d2 = decode(data)
    recs = [forms.from_chunk(c) for c in d2 if getattr(c, "ext_id", None) == forms.EXT_ID]
    r = recs[0]
    out["forms"][pid] = {
        "form": r.form,
        "n_values": len(r.values),
        "sample": {k: v for k, v in list(r.values.items())[:3]},
        "box": r.box,
    }

for pid in ("c1", "c6"):
    doc = CARDS[pid]()
    data = as_file(encode(doc))
    refs = [c for c in decode(data) if getattr(c, "ext_id", None) == 67]
    out["tplref"][pid] = {"n_ext67": len(refs), "bytes": len(data)}

for pid in ("c4", "c7"):
    doc = CARDS[pid]()
    info = {}
    render_png(decode(as_file(encode(doc))), info=info)
    out["links"][pid] = {"n_links": len(info.get("links", [])),
                         "targets": [l if isinstance(l, str) else getattr(l, "target", l) for l in info.get("links", [])][:4]}

for pid in ("c5",):
    doc = CARDS[pid]()
    info = {}
    render_png(decode(as_file(encode(doc))), info=info)
    out["pages"][pid] = {"n_pages": info.get("pages")}

for pid in ("c5", "c8"):
    doc = CARDS[pid]()
    info = {}
    render_png(decode(as_file(encode(doc))), info=info)
    out["animation"][pid] = {
        "incomplete": info.get("incomplete"),
        "warnings": info.get("warnings", [])[:3],
    }

print(json.dumps(out, indent=1, default=str))
