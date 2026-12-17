"""References, threads, corrections, store-and-forward and the capability-class rule (SPEC 3.1.1, 28)."""
import json
import os
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scribe import format as F  # noqa: E402
from scribe import refs as RF  # noqa: E402
from scribe import threadview as TV  # noqa: E402
from scribe.asm import assemble, disassemble  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.maps import MapBuilder  # noqa: E402
from scribe.render import render_png, surface_to_pil  # noqa: E402
from scribe.transport import sfsim, storefwd as SF, wire  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / "samples" / "refs"


def _card(text, bg="white"):
    b = Builder(160, 80, bg=bg)
    b.text(8, 30, text, size=10, tcolor="black", width=1)
    return b.build()


def _stream(doc):
    return F.encode(doc, file=False)


# ------------------------------------------------------------------ message ID
def test_id_is_stable_across_forms_crc_and_caps():
    doc = _card("CQ CQ DE K2XYZ")
    s = _stream(doc)
    f = F.encode(doc, file=True)
    assert RF.message_id(s) == RF.message_id(f) == RF.message_id(doc)
    assert RF.message_id(F.set_caps(s, add=8192)) == RF.message_id(s)            # caps is not part of the ID
    nocrc = F.encode(doc, file=False, with_crc=False)
    assert RF.message_id(nocrc, with_crc=False) == RF.message_id(s)
    assert len(RF.message_id(s, 8)) == 8 and RF.message_id(s, 8)[:4] == RF.message_id(s, 4)
    with pytest.raises(ValueError):
        RF.message_id(s, 3)


def test_id_changes_with_content_and_follows_the_chunk_bytes_as_sent():
    a, b = _stream(_card("A")), _stream(_card("B"))
    assert RF.message_id(a) != RF.message_id(b)
    z = F.encode(_ops_doc(80), file=False, compress="robust")
    plain = F.encode(_ops_doc(80), file=False)
    assert len(z) < len(plain) and RF.message_id(z) != RF.message_id(plain)          # recompressing is a different message (documented)


def test_canonical_form_layout():
    s = _stream(_card("hi"))
    c = RF.canonical(s)
    assert c[0] == 1 and c[1] == 1                          # version, libset (caps skipped)
    assert c[2] == ord("H")
    assert b"\x89SCRB" not in c
    import hashlib
    assert RF.message_id(s, 8) == hashlib.sha256(b"SCRIBE-ID1" + c).digest()[:8]


def test_id_known_answer():
    """Pinned so another implementation can check itself: a one-rectangle message."""
    b = Builder(32, 24, bg="white")
    b.rect(1, 2, 10, 8, fill="black", stroke=None)
    s = _stream(b.build())
    assert RF.canonical(s).hex() == _KAT_CANON
    assert RF.message_id(s, 8).hex() == _KAT_ID


_KAT_CANON = "01014803201802440a00100111003402040a08"        # also in spec/vectors (id_kat)
_KAT_ID = "1e47b3b2b95ee1be"


# ------------------------------------------------------------------ REF chunk codec
def test_entry_layouts_and_sizes():
    i4 = bytes.fromhex("b9c29a10")
    e = RF.Ref("reply", i4)
    assert RF.encode_entries([e]).hex() == "00b9c29a10"                  # 5 bytes: b0 + id
    assert len(F.frame_chunk(RF.ref_chunk([e]))) == 9                   # + type, len, CRC-16
    e = RF.Ref("annotate", i4, origin="K2XYZ")
    assert RF.encode_entries([e]).hex() == "44b9c29a10054b3258595a"
    e2 = RF.Ref("supersede", i4, target=RF.sel_fields(3, 1))
    assert RF.encode_entries([e2]).hex() == "62b9c29a10" + "03" + "060301"
    e3 = RF.Ref("ack", i4, origin=0x1234)
    assert RF.encode_entries([e3]).hex() == "84b9c29a10" + "021234"
    # 8-byte id, id-length code 3
    e4 = RF.Ref("reply", bytes(range(8)))
    assert RF.encode_entries([e4])[0] == 0b000_11_000


@pytest.mark.parametrize("sel", [None, RF.sel_ops(5, 3), RF.sel_records(0, 1), RF.sel_fields(2, 2),
                                 RF.sel_cell(1, 4, 2), RF.sel_rect(-10, 20, 100, 50), RF.sel_time(1500, 4000),
                                 RF.sel_bbox(36.2, -82.7, 36.21, -82.69), RF.sel_bbox(36.2, -82.7, 36.21, -82.69, e=2)])
@pytest.mark.parametrize("idlen", [4, 5, 6, 8])
@pytest.mark.parametrize("origin", [None, "K2XYZ", 0xBEEF])
def test_entry_roundtrip(sel, idlen, origin):
    r = RF.Ref("annotate", bytes(range(1, idlen + 1)), origin, sel)
    back, ok = RF.decode_entries(RF.encode_entries([r]))
    assert ok and back == [r]


def test_multiple_entries_inherit_origin_and_unknown_relation():
    es = [RF.Ref("reply", b"\1\2\3\4", "K2XYZ"), RF.Ref("root", b"\5\6\7\x08", same_origin=True), RF.Ref(9, b"\x09" * 4)]
    back, ok = RF.decode_entries(RF.encode_entries(es))
    assert ok and [b.rel for b in back] == [0, 6, 9]
    assert back[1].origin == "K2XYZ" and back[2].rel_name == "rel9"


def test_unknown_selector_kind_is_kept_and_truncation_is_reported():
    raw = bytes([0b010_00_010]) + b"\1\2\3\4" + bytes([3, 99, 7, 7])      # selector kind 99, 2 payload bytes
    (r,), ok = RF.decode_entries(raw)
    assert ok and r.target.kind == 99 and r.target.raw == b"\7\7" and "unknown" in str(r.target)
    ents, ok = RF.decode_entries(RF.encode_entries([RF.Ref("reply", b"\1\2\3\4")]) + b"\x00\x01")   # truncated 2nd entry
    assert not ok and len(ents) == 1


def test_ref_chunk_is_ancillary_and_old_decoders_skip_it(monkeypatch):
    parent = _stream(_card("parent"))
    child = RF.with_refs(_card("child"), [RF.make_ref(parent, "reply")])
    raw = _stream(child)
    assert raw.count(b"p") >= 1 and not F.is_critical("p")
    new = F.decode(raw)
    assert [c.type for c in new] == ["H", "p", "D"] and not new.warnings and new.caps == 1
    # a decoder that has never heard of chunk 'p': it is skipped silently, under the strictest policy
    monkeypatch.setitem(F.CHUNK_TYPES, "p", "x")
    monkeypatch.delitem(F.CHUNK_TYPES, "p")
    rep = []
    old = F.decode(raw, policy="reject", report=rep)
    assert [c.type for c in old] == ["H", "D"] and ("p", "unknown-skipped") in rep and not old.warnings
    a = surface_to_pil(render_png(old)).tobytes()
    monkeypatch.undo()
    b = surface_to_pil(render_png(F.decode(raw))).tobytes()
    assert a == b                                           # the REF chunk draws nothing


def test_asm_roundtrip_and_comment():
    child = RF.with_refs(_card("c"), [RF.make_ref(b"x" * 0 + _stream(_card("p")), "supersede", target=RF.sel_ops(1, 2))])
    raw = F.encode(child, file=True)
    text = disassemble(raw)
    assert "REF: supersede" in text and "ops[1:3]" in text
    assert F.as_stream(assemble(text)) == F.as_stream(raw)


# ------------------------------------------------------------------ capability classes (3.1.1)
def test_default_encoder_leaves_advisory_bits_out():
    doc = _card("x")
    assert F.compute_caps(doc) == 1
    child = RF.with_refs(doc, [RF.Ref("reply", b"\1\2\3\4")])
    assert F.compute_caps(child) == 1 and F.compute_caps(child, advisory=True) == 1 | 16384
    child.advisory_caps = True
    assert F.decode(_stream(child)).caps == 1 | 16384


def test_classes_by_bit_position():
    assert F.OPTIONAL_CAP_MASK == sum(1 << i for i in range(14, 30))


def _stream_with_caps(caps):
    w = F.W(); w.u8(1); w.u(caps); w.u(1)
    return bytes(w.b)


LEGACY = F.ALL_CAPS & ~(8192 | 16384)       # a receiver from before 13.1: knows bits up to 4096


def test_unknown_optional_bit_never_rejects_under_the_rule_but_does_for_legacy_decoders():
    s = _stream_with_caps(1 | 1 << 20)
    d = F.decode(s, policy="reject")                      # rule: bit 20 is ignorable
    assert d.caps == 1 | 1 << 20 and any("optional capability" in w and "Upgrade recommended" in w for w in d.warnings)
    with pytest.raises(F.ScribeReject):
        F.decode(s, policy="reject", caps_rule="legacy")


def test_unknown_required_bit_rejects_under_the_rule_and_best_effort_continues():
    s = _stream_with_caps(1 | 1 << 31)
    with pytest.raises(F.ScribeReject):
        F.decode(s, policy="reject")
    d = F.decode(s, policy="best-effort")
    assert any("unknown capability bits" in w for w in d.warnings)
    with pytest.raises(F.ScribeReject):                      # the old must-understand range keeps its meaning
        F.decode(_stream_with_caps(1 << 13 | 1 << 30), policy="reject")


def test_existing_decoder_accepts_new_files_without_advisory_bits_and_set_caps_downgrades_old_ones():
    # a file from before 3.1.1 that carries bit 8192 or 16384: strict legacy decoders reject it ...
    old = _stream_with_caps(1 | 8192)
    # (a legacy decoder that predates bit 8192 does not have it in its supported mask)
    legacy_all = F.ALL_CAPS & ~8192
    with pytest.raises(F.ScribeReject):
        F.decode(old, policy="reject", supported=legacy_all, caps_rule="legacy")
    # ... and the gateway fix is to rewrite the caps field. The chunks are untouched.
    fixed = F.set_caps(old)
    assert F.decode(fixed, policy="reject", supported=legacy_all, caps_rule="legacy").caps == 1
    # a stream written by the 3.1.1 encoder never needs the fix
    doc = _card("hello")
    doc.advisory_caps = False
    assert F.decode(_stream(doc), policy="reject", supported=legacy_all, caps_rule="legacy").caps == 1


def test_set_caps_keeps_chunks_and_file_magic():
    doc = _card("hello")
    doc.advisory_caps = True
    f = F.encode(doc, file=True)
    g = F.set_caps(F.set_caps(f, add=8192 | 16384))
    assert g[:8] == F.FILE_MAGIC and F.decode(g).caps == 1
    assert F.as_stream(f)[3:] == F.as_stream(g)[3:]


def test_gallery_dimension_samples_load_under_a_legacy_decoder():
    for n in ("model_yagi", "model_tower", "model_ground_plane"):
        raw = (ROOT / "samples" / "gallery" / n / f"{n}.sbrd").read_bytes()
        d = F.decode(raw, policy="reject", supported=F.ALL_CAPS & ~(8192 | 16384), caps_rule="legacy")
        assert not d.caps & 8192 and d.canvas["w"] > 0


# ------------------------------------------------------------------ store, patches
def _ids(*docs):
    return [_stream(d) for d in docs]


def test_store_resolves_prefix_origin_and_children():
    p = _stream(_card("parent"))
    c = _stream(RF.with_refs(_card("child"), [RF.make_ref(p, "reply", 4, origin="K2XYZ")]))
    st = RF.Store()
    pm, cm = st.add(p, origin="K2XYZ"), st.add(c, origin="WA4XAB")
    assert st.find(cm.refs[0]) is pm
    assert [x[1] for x in st.children(pm)] == [cm] and st.root_of(cm) is pm and not st.orphans()
    st.add(p, origin="K2XYZ")                                     # duplicate: same digest, same message
    assert len(st) == 2
    # wrong origin: the same id from another originator does not match a scoped reference
    st2 = RF.Store()
    st2.add(p, origin="W1AW")
    assert st2.find(cm.refs[0]) is None
    # a 16-bit hash origin matches the callsign it was made from
    r = RF.Ref("reply", pm.digest[:4], RF.callsign_hash("k2xyz"))
    assert st.find(r) is pm


def test_orphan_and_late_parent():
    p = _stream(_card("parent"))
    c = _stream(RF.with_refs(_card("child"), [RF.make_ref(p, "reply")]))
    st = RF.Store()
    cm = st.add(c)
    assert st.orphans() == [cm] and st.find(cm.refs[0]) is None
    st.add(p)
    assert not st.orphans()


def _ops_doc(n=4):
    b = Builder(100, 60, bg="white")
    for i in range(n):
        b.rect(5 + 20 * i, 5, 10, 10, fill="black", stroke=None)
    return b.build()


def _fields_builder():
    t = Builder(100, 60, bg="white")
    tp = t.template(5)
    tp.text(5, 20, "NET", size=10, tcolor="black", width=1)
    tp.field(60, 20, 0, size=10, tcolor="black", width=1)
    tp.text(5, 40, "N", size=10, tcolor="black", width=1)
    tp.field(60, 40, 1, size=10, tcolor="black", width=1)
    return t


def test_supersede_patch_ops_records_fields_and_whole():
    parent = _ops_doc(4)
    n_before = len(next(c for c in parent if c.type == "D").ops)
    b = Builder(100, 60)
    b.rect(5, 30, 40, 10, fill="red", stroke=None)
    child = b.build()
    out, note = RF.apply_supersede(parent, child, RF.sel_ops(1, 1))
    d = next(c for c in out if c.type == "D")
    assert len(d.ops) == len([op for c in child if c.type == "D" for op in c.ops]) + n_before - 1 and "replaced" in note
    whole, note = RF.apply_supersede(parent, child, None)
    assert note == "replaced" and [c.type for c in whole] == [c.type for c in child]
    # fields
    bb = _fields_builder()
    pf = F.Doc(); pf.append(bb.fields_chunk(5, ["a", "b", "c", "d"]))
    cf = F.Doc(); cf.append(bb.fields_chunk(5, ["X"]))
    out, note = RF.apply_supersede(pf, cf, RF.sel_fields(2, 1))
    assert next(c for c in out if c.type == "F").values == ["a", "b", "X", "d"] and "field 2" in note
    out, note = RF.apply_supersede(pf, cf, RF.sel_cell(0, 0, 0))
    assert "not usable" in note


CORRECTION_CASES = json.loads(
    (ROOT / "conformance/security/correction-policy.json").read_text()
)["vectors"]


@pytest.mark.parametrize("case", CORRECTION_CASES, ids=lambda row: row["name"])
def test_correction_policy_vectors_are_non_authoritative(case):
    p = _stream(_card("Original exercise estimate: 4"))
    r = RF.make_ref(p, "supersede", 8)
    proposal = _stream(RF.with_refs(_card("Proposed estimate: 5"), [r]))
    if case["signature"] != "none":
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from scribe import records
        key = Ed25519PrivateKey.generate()
        sig = records.sign_stream(proposal, key, case["reply_origin"], full_key=True)
        proposal += F.frame_chunk(F.Chunk("r", ops=[sig]))
        if case["signature"] == "verified":
            assert records.verify_stream(proposal, {}) == [(case["reply_origin"], True)]
    st = RF.Store()
    original = st.add(p, origin=case["parent_origin"])
    reply = st.add(proposal, origin=case["reply_origin"])
    assert RF.correction_valid(original, reply) is case["authoritative"]
    assert st.head(original) == (original, False)
    assert st.superseded_by(original) == []
    assert st.children(original) == [(r, reply)]
    assert TV.effective_doc(st, reply)[1:] == (
        "reply", original, r, "Proposed correction only; original unchanged")
    assert original.raw == p


def test_proposal_chain_cannot_move_the_head():
    p = _stream(_card("Original"))
    a = _stream(RF.with_refs(_card("One proposal"), [RF.make_ref(p, "supersede", 8)]))
    b = _stream(RF.with_refs(_card("Another proposal"), [RF.make_ref(p, "supersede", 8)]))
    c = _stream(RF.with_refs(_card("Reply to first proposal"), [RF.make_ref(a, "supersede", 8)]))
    st = RF.Store()
    original, first, second, third = [st.add(raw, origin="SIM01") for raw in (p, a, b, c)]
    assert st.head(original) == (original, False)
    assert st.head(first) == (first, False)
    assert st.root_of(third) is original
    assert [m for _, m in st.children(original)] == [first, second]



# ------------------------------------------------------------------ rendering
def _map_parent():
    b = Builder(320, 200, bg="white")
    m = MapBuilder(b)
    m.view(10, 10, 300, 180, (36.24, -82.78, 36.14, -82.62), basemap="none")
    m.waypoint(36.20, -82.72, "ICP", sym="command_post")
    m.draw_waypoints(name=True, size=12)
    return b.build()


def _map_annotation():
    b = Builder(320, 200)
    m = MapBuilder(b)
    b.style(stroke="#ff0000", width=3, fill=None)
    m.rings(36.19, -82.68, 1.0, 1, unit="km", labels=False)
    wid = m.waypoint(36.17, -82.64, "cache", sym="x_mark", wid=9)
    m.draw_waypoints(wid=wid, name=True, size=12)
    return b.build()


def _red(img):
    import numpy as np
    a = np.asarray(img.convert("RGB")).astype(int)
    return int(((a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] < 60)).sum())


def test_overlay_inherits_the_parent_map_and_marks_it():
    parent = _stream(_map_parent())
    ann = _stream(RF.with_refs(_map_annotation(), [RF.make_ref(parent, "annotate", 4, origin="K2XYZ")]))
    st = RF.Store()
    st.add(parent, origin="K2XYZ")
    am = st.add(ann, origin="WA4XAB")
    v = TV.render_message(st, am)
    assert v.status == "annotate" and "re: K2XYZ #" in v.banner[0] and "annotation by WA4XAB" in v.banner[0]
    assert _red(v.image) > 150                              # the circle is drawn on the parent's map
    assert not any("MAPVIEW" in n for n in v.notices) and not v.missing


def test_orphan_renders_standalone_with_notice_and_lists_the_map_items():
    parent = _stream(_map_parent())
    ann = _stream(RF.with_refs(_map_annotation(), [RF.make_ref(parent, "annotate", 4, origin="K2XYZ")]))
    st = RF.Store()
    am = st.add(ann, origin="WA4XAB")
    v = TV.render_message(st, am)
    assert v.status == "orphan" and "ORIGINAL NOT RECEIVED" in v.banner[1]
    assert [r.id for r in v.missing] == [RF.message_id(parent)]
    assert not any("MAPVIEW" in n for n in v.notices)
    assert v.image.width == 320 and v.image.height > 200      # the strip sits above the picture


def test_correction_renders_separately_and_original_is_unchanged():
    b = _fields_builder()
    pf = F.Doc(); pf.append(b.fields_chunk(5, ["Net", "71"]))
    tm = b.build(include=("H", "T"))
    tc = next(c for c in tm if c.type == "T")
    parent = _stream(pf)
    fx = F.Doc(); fx.append(b.fields_chunk(5, ["17"]))
    corr = _stream(RF.with_refs(fx, [RF.make_ref(parent, "supersede", 8, target=RF.sel_fields(1, 1))]))
    st = RF.Store()
    cm = st.add(corr, origin="SIM01")
    v_orphan = TV.render_message(st, cm, {5: tc})
    assert v_orphan.status == "orphan" and "proposal not applied" in v_orphan.banner[1]

    # Adding the parent resolves the thread, but does not authorize or apply the edit.
    pm = st.add(parent, origin="SIM01")
    v_new, v_old = TV.render_message(st, cm, {5: tc}), TV.render_message(st, pm, {5: tc})
    assert v_new.status == "reply" and v_new.banner[0].startswith("PROPOSED CORRECTION")
    assert v_old.status == "plain" and not v_old.banner
    doc, status, *_ = TV.effective_doc(st, cm)
    assert status == "reply" and next(c for c in doc if c.type == "F").values == ["17"]
    assert next(c for c in pm.doc if c.type == "F").values == ["Net", "71"]
    assert pm.raw == parent


def test_ack_card_and_thread_view():
    parent = _stream(_card("hello"))
    ack = F.Doc()
    ack = RF.with_refs(ack, [RF.make_ref(parent, "ack")])
    raw = _stream(ack)
    assert len(raw) == 3 + 9                                  # header + one REF chunk: 12 bytes
    st = RF.Store()
    pm = st.add(parent, origin="K2XYZ")
    am = st.add(raw, origin="WA4XAB", arrived=1)
    v = TV.render_message(st, am)
    assert v.status == "ack" and v.image.width > 100
    img = TV.render_thread(st, pm)
    assert img.height > 100
    st3 = RF.Store()
    v3 = TV.render_message(st3, st3.add(raw, origin="WA4XAB"))
    assert v3.status == "orphan" and "original not received" in "".join(v3.banner).lower()


# ------------------------------------------------------------------ transport: FETCH, HAVE, RELAY
def test_fetch_have_relay_wire_roundtrips_and_byte_counts():
    f = wire.Fetch((b"\xb9\xc2\x9a\x10",), "K2XYZ")
    e = wire.encode_fetch(f)
    assert e.hex() == "c820054b3258595ab9c29a10" and len(e) == 12 and wire.parse(e) == f
    assert len(wire.encode_fetch(wire.Fetch((b"\1\2\3\4",)))) == 6                 # no origin, no src byte
    assert len(wire.encode_fetch(wire.Fetch((b"\1\2\3\4",), src=9))) == 7
    h = wire.Have("list", (b"\1\2\3\4", b"\5\6\7\x08"), 4)
    assert wire.parse(wire.encode_have(h)) == h and len(wire.encode_have(h)) == 2 + 8
    bl = wire.Have("bloom", k=5, seed=3, bits=bytes(range(20)))
    assert wire.parse(wire.encode_have(bl)) == bl and len(wire.encode_have(bl)) == 2 + 1 + 20
    inner = wire.encode_single(wire.Single(b"hello"))
    r = wire.Relay(5, 2, inner)
    assert wire.parse(wire.encode_relay(r)) == r and len(wire.encode_relay(r)) == len(inner) + 2
    with pytest.raises(wire.WireError):
        wire.encode_fetch(wire.Fetch((b"\1\2\3",)))


def test_old_receivers_ignore_the_new_packets():
    """A receiver built before FETCH/HAVE/RELAY: PARTS version 0 control packet with an unknown subtype, kind 2."""
    from scribe.transport.receiver import Receiver
    for pkt in (wire.encode_fetch(wire.Fetch((b"\1\2\3\4",))), wire.encode_have(wire.Have("list", (b"\1\2\3\4",), 4)),
                wire.encode_relay(wire.Relay(3, 0, wire.encode_single(wire.Single(b"x"))))):
        rx = Receiver()
        assert rx.feed(pkt, 0.0) in ([], ) or all(e.kind != "complete" for e in rx.feed(pkt, 1.0))


def test_bloom_has_no_false_negatives_and_the_fpr_matches_theory():
    rng = random.Random(3)
    ids = [rng.randbytes(8) for _ in range(64)]
    bits = wire.bloom_build([i[:4] for i in ids], 96, 5, 2)
    assert all(wire.bloom_has(bits, i, 5, 2) for i in ids)
    probe = [rng.randbytes(4) for _ in range(20000)]
    fp = sum(wire.bloom_has(bits, p, 5, 2) for p in probe) / len(probe)
    assert abs(fp - SF.bloom_fpr(64, 96)) < 0.01


def test_cache_dedup_eviction_tombstones_and_wants():
    c = SF.Cache(capacity=300, policy="fifo", seen_cap=100)
    es = [SF.Entry(bytes([i]) * 8, 100) for i in range(5)]
    assert all(c.offer(e, i) for i, e in enumerate(es))
    assert not c.offer(SF.Entry(es[4].id, 100), 9)             # duplicate
    assert len(c.entries) == 3 and es[0].key() not in c.entries and c.has_seen(es[0].id)
    assert c.has_seen(es[0].id)                                # evicted, yet remembered as seen
    assert c.offer(SF.Entry(es[0].id, 100), 10) is False       # not new, but it is stored again (a FETCH reply)
    child = SF.Entry(b"\x70" * 8, 50, parents=((0, b"\x77" * 4),))
    c.offer(child, 11)
    assert c.missing_parents() == [b"\x77" * 4]


def test_correction_proposal_does_not_target_parent_for_eviction():
    c = SF.Cache(capacity=250, policy="thread")
    a = SF.Entry(b"\1" * 8, 100)
    b = SF.Entry(b"\2" * 8, 100)
    c.offer(a, 0)
    c.offer(b, 1)
    fix = SF.Entry(b"\3" * 8, 100, parents=((3, a.key()),))
    c.offer(fix, 2)
    assert a.key() in c.entries and b.key() not in c.entries and fix.key() in c.entries

    # Ordinary capacity eviction still works; the orphan continues to want its parent.
    fifo = SF.Cache(capacity=150, policy="fifo")
    fifo.offer(a, 0)
    fifo.offer(fix, 1)
    assert fifo.missing_parents() == [a.key()]


def test_have_summary_pushes_only_what_the_peer_lacks():
    mine, theirs = SF.Cache(10 ** 6), SF.Cache(10 ** 6)
    rng = random.Random(5)
    es = [SF.Entry(rng.randbytes(8), 50) for _ in range(30)]
    for e in es:
        mine.offer(e, 0)
    for e in es[:20]:
        theirs.offer(SF.Entry(e.id, 50), 0)
    lacking = {e.key() for e in es[20:]}
    for h in (SF.make_have(theirs, 48), SF.make_have_list(theirs, 16)):
        got = {p.key() for p in SF.to_push(mine, h, limit=50)}
        if h.kind == "bloom":
            assert got <= lacking and len(got) >= 8            # no false negatives; a false positive may hide a message
        else:
            listed = {i for i in h.ids}
            assert lacking <= got and not got & listed         # a list names only 16 of the 20, so 4 extra are pushed


def test_fetch_answer_and_sizes():
    c = SF.Cache(10 ** 6)
    e = SF.Entry(b"\x09" * 8, 80)
    c.offer(e, 0)
    assert SF.answer_fetch(c, wire.Fetch((b"\x09" * 4, b"\1" * 4)), 4) == [e]
    assert SF.fetch_bytes(1) == 7 and SF.fetch_bytes(2, origin="K2XYZ") == 1 + 1 + 1 + 6 + 8
    assert SF.have_bytes("bloom", m_bytes=48) == 52 and SF.have_bytes("bloom", m_bytes=48, src=False) == 51
    assert SF.have_bytes("list", 16) == 3 + 64


def test_sfsim_orders_the_three_behaviours():
    kw = dict(steps=240, n_msgs=20, n_nodes=24)
    a = sfsim.run("flood", seed=2, **kw)
    b = sfsim.run("dedupe", seed=2, **kw)
    c = sfsim.run("s&f", seed=2, **kw)
    assert c["delivered"] > b["delivered"] + 0.1
    assert a["total_bytes"] > 10 * b["total_bytes"] and a["dup_per_delivery"] > 10 * b["dup_per_delivery"]
    assert c["orphan_frac"] < b["orphan_frac"]
    assert sfsim.run("s&f", seed=2, **kw) == c                 # deterministic


def test_sfsim_packet_model():
    assert sfsim.packets(100, False) == (1, 0, 103)
    k, r, nb = sfsim.packets(1000, False)
    assert k == 5 and r == 2 and nb == 7 * (218 + 7)
    assert abs(sfsim.p_msg(1, 0, 0.3) - 0.7) < 1e-12 and sfsim.p_msg(4, 2, 0.0) == 1.0


# ------------------------------------------------------------------ the committed samples
def test_sample_files_are_consistent():
    gal = ROOT / "samples" / "gallery" / "map_sar" / "map_sar.sbrd"
    ann = (REFS / "sar_markup" / "annotation.sbrd").read_bytes()
    doc = F.decode(ann)
    (r,) = RF.refs_of(doc)
    assert r.rel_name == "annotate" and r.id == RF.message_id(gal.read_bytes()) and r.origin == "K2XYZ"
    assert (REFS / "sar_markup" / "parent.sbrd").read_bytes() == gal.read_bytes()
    t = REFS / "thread3"
    m1, m2, m3 = (RF.message_id((t / f"msg{i}.sbrd").read_bytes()) for i in (1, 2, 3))
    r2 = RF.refs_of(F.decode((t / "msg2.sbrd").read_bytes()))
    r3 = RF.refs_of(F.decode((t / "msg3.sbrd").read_bytes()))
    assert [(x.rel_name, x.id) for x in r2] == [("reply", m1)]
    assert [(x.rel_name, x.id) for x in r3] == [("reply", m2), ("root", m1)] and r3[0].origin == RF.callsign_hash("WA4XAB")
    c = REFS / "correction"
    (rc,) = RF.refs_of(F.decode((c / "correction.sbrd").read_bytes()))
    assert rc.rel_name == "supersede" and rc.id == RF.message_id((c / "report.sbrd").read_bytes())
    assert str(rc.target) == "fields[3:4]"
    data = json.loads((REFS / "bytes.json").read_text())
    for key, v in data.items():
        if "on_air" in v:
            raw = (REFS / f"{key}.sbrd").read_bytes()
            assert len(F.as_stream(raw)) == v["on_air"] and RF.message_id(raw, 8).hex() == v["id"]
    s = data["sar_markup/summary"]
    assert s["annotation"] < s["resend"] / 2 and s["ref_chunk"] <= 15


# ---------------------------------------------------------------- command line
def _sample_dir():
    from pathlib import Path
    return Path(__file__).resolve().parents[2] / "samples" / "refs"


def test_cli_id_matches_bytes_json(monkeypatch, capsys):
    import json
    import sys
    from scribe.cli import main
    d = _sample_dir()
    want = json.loads((d / "bytes.json").read_text())["thread3/msg2"]["id"]
    monkeypatch.setattr(sys, "argv", ["scribe", "id", str(d / "thread3" / "msg2.sbrd")])
    main()
    out = capsys.readouterr().out
    assert out.startswith("id " + want) and "reply K2XYZ #" in out


def test_cli_thread_writes_png(monkeypatch, capsys, tmp_path):
    import sys
    from PIL import Image
    from scribe.cli import main
    out = tmp_path / "t.png"
    monkeypatch.setattr(sys, "argv", ["scribe", "thread", str(_sample_dir() / "thread3"), str(out)])
    main()
    assert "3 messages" in capsys.readouterr().out and Image.open(out).width > 300


def test_history_limits_count_and_wire_bytes_without_charging_duplicates(monkeypatch):
    store = RF.Store()
    cards = [_stream(_card(label)) for label in ("ONE", "TWO", "THREE")]
    monkeypatch.setattr(store, "MAX_MESSAGES", 2)
    first = store.add(cards[0])
    store.add(cards[0])
    assert len(store) == 1 and store.raw_bytes == len(cards[0])
    store.add(cards[1])
    store.add(cards[2])
    assert len(store) == 2 and first.digest not in store
    assert store.raw_bytes == sum(map(len, cards[1:]))
    monkeypatch.setattr(store, "MAX_RAW_BYTES", max(map(len, cards)))
    store.add(cards[0])
    assert len(store) == 1 and store.raw_bytes == len(cards[0])
    monkeypatch.setattr(store, "MAX_RAW_BYTES", len(cards[1]) - 1)
    with pytest.raises(RF.MessageIntegrityError, match="history byte limit"):
        store.add(cards[1])
    assert first.digest in store


def test_retiring_a_prefix_match_cannot_resolve_an_ambiguous_reference(monkeypatch):
    store = RF.Store()
    monkeypatch.setattr(store, "MAX_MESSAGES", 2)
    # Substitute a synthetic common prefix at the identity boundary.
    frame = RF._frame_message
    def collision(raw, complete):
        data, digest, caps, fuel = frame(raw, complete)
        return data, b"TEST" + digest[4:], caps, fuel
    monkeypatch.setattr(RF, "_frame_message", collision)
    store.add(_stream(_card("FIRST")))
    retained = store.add(_stream(_card("SECOND")))
    ref = RF.Ref("reply", b"TEST")
    assert store.ambiguous(ref)
    monkeypatch.setattr(RF, "_frame_message", frame)
    child = store.add(_stream(RF.with_refs(_card("THIRD"), [ref])))
    for index in (store, TV._Context(store)):
        assert index.find(ref) is None
        assert not index.children(retained)
        assert index.find(RF.Ref("reply", retained.digest[:8])) is retained
    assert store.ambiguous(ref) and store.root_of(child) is child
    assert store.head(retained) == (retained, False)


def test_thread_directory_is_admitted_before_loading(monkeypatch, tmp_path):
    from scribe import cli
    from scribe.receive_io import InputLimit
    a, b = tmp_path / "a.sbrd", tmp_path / "b.sbrd"
    b.write_bytes(b"abc")
    a.write_bytes(b"def")
    monkeypatch.setattr(RF.Store, "MAX_RAW_BYTES", 6)
    assert cli._thread_files(tmp_path) == [(a, 3), (b, 3)]
    monkeypatch.setattr(RF.Store, "MAX_MESSAGES", 1)
    with pytest.raises(InputLimit, match="too many"):
        cli._thread_files(tmp_path)
    monkeypatch.setattr(RF.Store, "MAX_MESSAGES", 2)
    a.write_bytes(b"abcd")
    monkeypatch.setattr(cli, "read_file", lambda *_: pytest.fail("unexpected read"))
    monkeypatch.setattr(sys, "argv", ["scribe", "thread", str(tmp_path), str(tmp_path / "t.png")])
    with pytest.raises(SystemExit, match="history byte limit"):
        cli.main()
