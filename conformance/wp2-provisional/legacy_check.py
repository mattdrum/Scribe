"""Check the review-only v2 model against the shipped Python v1 reader."""
from datetime import date
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from scribe import format as F, forms, refs
from scribe.builder import Builder
from scribe.render import Interpreter
from scribe.svgio import SvgBackend

from check import drill_state, pack_record, unpack_record

HERE = Path(__file__).resolve().parent
DATA = {
    "incident_name": "Training Site A",
    "to": "Net Control",
    "from": "W1QTH",
    "subject": "Exercise logistics",
    "date": "2026-12-06",
    "time": "1530Z",
    "message": "Exercise Shelter 1 requests water and batteries. Confirm receipt.",
}
SIBLING = "Independent sibling"


def draw(title, rows):
    b = Builder(640, 336, bg="white")
    b.rect(16, 46, 608, 32, fill="navy", stroke=None)
    b.text(30, 67, title, size=9, tcolor="white")
    for i, (label, value) in enumerate(rows):
        y = 86 + i * 29
        b.rect(16, y, 608, 27, fill="silver", stroke="navy", width=1)
        b.text(26, y + 18, label, size=7, tcolor="black")
        b.text(165, y + 18, value, size=7, tcolor="black")
    return b.build()


def fallback(record):
    assert drill_state(record) == "exercise"
    names = {1:"Incident", 2:"To", 3:"From", 4:"Subject",
             5:"Date UTC", 6:"Time", 7:"Message"}
    rows = []
    for fid, t, value in record["fields"]:
        if t == 3:
            value = date.fromordinal(date(2025, 1, 1).toordinal()+value).isoformat()
        elif t == 4:
            minute, zone = value
            value = f"{minute//60:02d}{minute%60:02d}" + ("", "L", "Z")[zone]
        rows.append((names[fid], value))
    built = draw("ICS 213 / GENERAL MESSAGE / EXERCISE", rows)
    assert built[0].ops == []     # fallback must not rely on a private H palette
    return built[-1]


def assess(record, candidate, installed=True):
    """Prototype policy; does not hide anything on a production renderer."""
    if not record.get("fallback"):
        return "not bound"
    if candidate is None or candidate.type != "D" or candidate.pass_ != 0:
        return "missing"
    if not installed:
        return "unverified fallback retained"
    if F.chunk_payload(fallback(record)) != F.chunk_payload(candidate):
        return "mismatch; adjacent drawing retained"
    return "bound fallback may hide"


def test_refs(v):
    for row in v["refs"]:
        raw = bytes.fromhex(row["hex"])
        entries, complete = refs.decode_entries(raw)
        assert complete and len(entries) == 1, row["name"]
        assert entries[0].rel == row["relation"] and entries[0].id.hex() == row["id"]
        assert refs.encode_entries(entries) == raw
        if "selector" in row:
            assert entries[0].target.kind == 7
            assert entries[0].target.raw == raw[-3:]     # opaque to a shipped reader
            assert not entries[0].target.a
    # Synthetic local cache entries; no search for real digest collisions.
    for row in v["ref_binding"]:
        prefix = bytes.fromhex(row["prefix"])
        store = refs.Store()
        for suffix in row["suffixes"]:
            full = prefix + bytes.fromhex(suffix)
            store.msgs[full] = SimpleNamespace(digest=full, origin=None)
        target = refs.Ref(0, prefix)
        assert store.ambiguous(target) == row["ambiguous"]
        assert (store.find(target) is not None) == row["match"]


def main():
    vectors = json.loads((HERE/"vectors.json").read_text())
    test_refs(vectors)
    v1 = forms.encode(forms.Record(1, DATA))
    assert forms.decode(v1).values == DATA
    hz100 = forms._parse("freq", "146.520")
    assert hz100 * 100 == 146_520_000
    t = F.W()
    forms._wtext(t, DATA["message"])
    assert forms._rtext(F.R(bytes(t.b))) == DATA["message"]
    v1_literal = len(DATA["message"].encode("utf-8"))

    fields = [[i,1,DATA[key]] for i,key in enumerate(
        ("incident_name", "to", "from", "subject"), 1)]
    fields += [
        [5,3,(date.fromisoformat(DATA["date"])-date(2025,1,1)).days],
        [6,4,[15*60+30,2]],
        [7,1,DATA["message"]],
    ]
    rec = {"form":1,"edition":1,"drill":2,"fields":fields}
    v2 = pack_record(rec)
    assert unpack_record(v2) == rec
    flagged = dict(rec,fallback=True)
    ext = F.Chunk("x", ext_id=68, data=pack_record(flagged))
    assert forms.from_chunk(ext) is None
    legacy_doc = draw("Independent page",[])
    # Keep the text-only D sibling after the one candidate D.
    sibling = Builder(640,336,bg="white")
    sibling.text(40,306,SIBLING,size=8)
    sibling_chunk = sibling.build()[-1]
    fallback_chunk = fallback(flagged)
    candidates = {"matching": fallback_chunk, "mismatch": sibling_chunk, "missing": None}
    for row in vectors["fallback"]:
        present = candidates[row["candidate"]]
        single = F.Doc()
        single.extend([legacy_doc[0], ext])
        # A framed REF between the x/68 and D explicitly breaks adjacency.
        single.append(present if present is not None else refs.ref_chunk([refs.Ref(4,b"TEST")]))
        single.append(sibling_chunk)
        carried = F.encode(single,file=True)
        prod = F.decode(carried,policy="best-effort")
        i = next(i for i,c in enumerate(prod) if c.type=="x" and c.ext_id==68 and c.data==ext.data)
        assert assess(flagged,prod[i+1],row.get("installed",True)) == row["v2"]
        backend = SvgBackend(False, False)
        old = Interpreter(backend)
        old.run(prod)
        assert any("Form record uses a form" in warning for warning in old.warnings)
        assert not old.incomplete
        svg = backend.svg()
        assert SIBLING in svg
        assert ("GENERAL MESSAGE / EXERCISE" in svg) == row["old_draw"]
        assert ("Confirm receipt." in svg) == row["old_draw"]
        if "--write-preview" in sys.argv and row["candidate"] == "matching" and row.get("installed",True):
            from scribe.render import render_png
            render_png(prod, HERE.parents[1]/"docs/review/wp2/legacy-fallback.png")
        print(f"{row['name']}: existing Python draws sibling, fallback visible={row['old_draw']}; "
              f"v2 review policy: {row['v2']}")
    fd = F.frame_chunk(fallback_chunk)
    v2_framed = F.frame_chunk(ext)
    v1_framed = F.frame_chunk(forms.chunk(forms.Record(1, DATA)))
    result = {"v1_body":len(v1),"v2_body":len(v2),"v1_framed_ext":len(v1_framed),
              "v2_framed_ext":len(v2_framed),"fallback_framed_D":len(fd),
              "v2_plus_fallback_framed":len(v2_framed)+len(fd),
              "message_literal_utf8":v1_literal,"message_legacy_lexicon_body":len(t.b)}
    for key, expected in vectors.get("measurement",{}).items():
        assert result[key]==expected,(key,result[key],expected)
    print(json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
