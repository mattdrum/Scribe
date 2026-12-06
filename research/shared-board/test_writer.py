import json
from pathlib import Path

from writer import build, scenario, study_bundle
from scribe import format as F, refs as R


VECTORS = Path(__file__).resolve().parents[2] / "docs/research/shared-board"


def test_reference_receipts_and_costs():
    rows = scenario(True)
    root, arrow, circle = [r["id"] for r in rows[:3]]
    assert sum(len(bytes.fromhex(row["hex"])) for row in rows) == 372
    assert len(rows[0]["hex"]) == 24
    for row in rows:
        data = bytes.fromhex(row["hex"])
        assert R.message_id(data, 8).hex() == row["id"]
        if row["id"] != root:
            doc = F.decode(data)
            assert all(c.type != "H" for c in doc)
            assert len(F.frame_chunk(R.ref_chunk(R.refs_of(doc)[:2]))) == 22
    bundle = study_bundle()
    request = dict(kind="turn", board=root, prev=arrow)
    def size(ops):
        return len(build(dict(request, groups=[ops]))["hex"]) // 2
    assert [size(bundle[:2]), size(bundle[2:5]), size(bundle[5:]), size(bundle)] == [75,40,46,99]
    control = dict(request, hides=[dict(id=circle, range=[0,1])], experimental=True)
    assert len(build(control)["hex"]) // 2 == 39
    assert len(build(dict(control, groups=[bundle]))["hex"]) // 2 == 113
    packet = build(dict(kind="fetch", target=root, src=3))
    assert packet["size"] == 11
    assert bytes.fromhex(packet["hex"])[1] == 3
    assert len(build(dict(kind="clear",board=root))["hex"]) // 2 == 25


def test_hide_wire_allocation():
    vector = json.loads((VECTORS / "ref_hide.json").read_bytes())
    session = json.loads((VECTORS / "session.json").read_bytes())
    example = next(obj for obj in session["objects"] if obj["key"] == "author-hide")
    parent = next(obj for obj in session["objects"] if obj["key"] == example["reply"])
    selector = vector["selector"]
    turn = build(dict(kind="turn", board=session["board"]["id8"], prev=parent["id8"],
                      experimental=True, hides=[dict(id=vector["id8"], range=[selector["first"], selector["count"]])]))
    data = bytes.fromhex(turn["hex"])
    assert data.hex() == example["stream_hex"] and len(data) == example["bytes"] == 39
    hide = R.refs_of(F.decode(data))[-1]
    entry = R.encode_entries([hide])
    assert hide.rel == vector["relation"] == 10 and entry[1] == vector["extended_offset"] == 3
    assert entry.hex() == vector["entry_hex"] and len(entry) == vector["entry_bytes"] == 14
    assert F.frame_chunk(R.ref_chunk([hide])).hex() == vector["chunk_hex"]


def test_host_assignments_and_rejoins():
    trace = json.loads((VECTORS / "roster.json").read_bytes())
    seen = {}
    for event in trace["events"]:
        if event["kind"] == "join":
            msg = event["message"]
            doc = F.decode(bytes.fromhex(msg["stream_hex"]))
            call = next(op[-1].split()[1] for c in doc for op in c.ops if op[0] == "TEXT")
            req = dict(kind="join", call=call)
            if call in seen:
                req["board"] = trace["board"]
                assert msg["bytes"] == 33 and msg["id8"] != seen[call]
            join = build(req)
            assert (join["hex"], join["id"]) == (msg["stream_hex"], msg["id8"])
            seen[call] = join["id"]
        elif event["kind"] == "assign":
            msg = event["message"]
            assignment = build(dict(kind="assign", join=join["id"], number=event["assigned"], sequence=event["sequence"]))
            assert assignment["hex"] == msg["stream_hex"]
            assert len(bytes.fromhex(assignment["hex"])) == trace["assignment_bytes"] == 28
    third = build(dict(kind="join", call=call, board=trace["board"], previous=join["id"]))
    assert third["id"] != join["id"]


def test_experimental_write_and_snapshot_quotes():
    root = scenario(False)[0]["id"]
    hidden = dict(kind="turn", board=root, prev=root, hides=[dict(id=root, range=[0,1])])
    try:
        build(hidden)
    except ValueError as exc:
        assert "proposed hide" in str(exc)
    else:
        raise AssertionError("Experimental authoring must default off")
    sources = [r["id"] for r in scenario(True)[1:4]]
    snapshot = build(dict(kind="snapshot",board=root,sources=sources,
                          groups=[[["CIRCLE",[100,120],10]]] * 3))
    assert [(r["rel"],r["id"]) for r in snapshot["refs"]] == [(6,root),*((1,s) for s in sources)]
