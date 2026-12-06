from writer import build, scenario, study_bundle
from scribe import format as F, refs as R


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
    # Target ID and ops[2,1] from #110's ref_hide vector, using the Dec 6 allocation.
    target = "b29fa9a968e185aa"
    turn = build(dict(kind="turn", board=target, prev=target, experimental=True,
                      hides=[dict(id=target, range=[2, 1])]))
    hide = R.refs_of(F.decode(bytes.fromhex(turn["hex"])))[-1]
    assert R.encode_entries([hide]).hex() == "fa03b29fa9a968e185aa03000201"
    assert F.frame_chunk(R.ref_chunk([hide])).hex() == "700efa03b29fa9a968e185aa0300020122c9"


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
