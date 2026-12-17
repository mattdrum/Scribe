import json
from pathlib import Path

import pytest

from scribe import format as F, refs, tplref


VECTORS = json.loads((Path(__file__).resolve().parents[2] / "spec/vectors/v02-header.json").read_text())


def document_fields(doc):
    """Project Python's tuple/bytes IR onto the document fields in the vectors."""
    fields = {key: getattr(doc, key) for key in
              ("version", "form", "caps", "libset", "warnings", "undecodable",
               "grammar", "nocrc", "lite", "canvas", "msg") if hasattr(doc, key)}
    fields["libs"] = [[lid, ver, {"$hex": hint.hex()}] for lid, ver, hint in doc.libs]
    fields["chunks"] = [{"type": c.type, "cmode": c.cmode, "ops": c.ops,
                         **({"ext_id": c.ext_id, "data": {"$hex": c.data.hex()}}
                            if c.type == "x" else {"pass": c.pass_})}
                        for c in doc]
    return json.loads(json.dumps(fields))


@pytest.mark.parametrize("vector", VECTORS, ids=lambda v: v["name"])
def test_v02_vector(vector):
    name, expected = vector["name"], vector["expect"]
    wire = bytes.fromhex(vector["hex"])
    if name == "message-id2":
        assert refs.message_id(wire, 8).hex() == expected
        assert F.encode(F.decode(wire)) == wire
    elif isinstance(expected, str):
        with pytest.raises(ValueError) as error:
            F.decode(wire, reject_alpha=name == "reject-alpha")
        assert str(error.value) == expected
    else:
        expected = {"version": expected.get("grammar", 1), "form": "stream", "caps": 0, "libset": 1,
                    "libs": [], "warnings": [], "undecodable": [], "chunks": [], **expected}
        doc = F.decode(wire)
        assert document_fields(doc) == expected
        if "render_slots" in vector:
            from scribe.render import render_png

            ref, = tplref.find(doc)
            explicit = F.Doc([tplref.chunk(tplref.TplRef(ref.template, slots=vector["render_slots"]))])
            assert bytes(render_png(doc).get_data()) == bytes(render_png(explicit).get_data())
            if name == "tplref-header-calls":
                assert ref.slots == {}
                doc[0] = explicit[0]
                assert F.decode(F.encode(doc))[0].data == explicit[0].data
                assert F.encode(doc, trim=True) == wire
                assert tplref.find(doc)[0].slots == vector["render_slots"]
                doc = F.decode(wire)
        if name.endswith("bad-header-crc"):
            with pytest.raises(refs.MessageIntegrityError) as error:
                refs.message_id(wire)
            assert str(error.value) == expected["warnings"][0]
        if name == "canvas-nocrc":
            doc.nocrc = False
            assert refs.message_id(F.encode(doc), 8) == refs.message_id(wire, 8)
            doc.nocrc = True
        if name == "receive-compressed-canvas":
            raw = F.encode(doc)
            expected["chunks"] = [dict(expected["chunks"][0], cmode=0)]
            assert document_fields(F.decode(raw)) == expected
        elif not name.startswith("receive-"):
            assert F.encode(doc) == wire


def test_id2_checks_header_and_preserves_carried_bytes():
    doc = F.Doc([F.Chunk("r", ops=[("NOP",)])])
    doc.grammar = 2
    doc.msg = {"from": "K2XYZ"}
    wire = F.encode(doc)
    digest = refs.full_digest(wire)
    assert refs.parse_message(wire, origin="RELAY").origin == "K2XYZ"
    damaged = bytearray(wire)
    damaged[1] ^= 1
    assert F.decode(damaged).warnings == ("message header damaged",)
    with pytest.raises(refs.MessageIntegrityError, match="^message header damaged$"):
        refs.full_digest(damaged)
    doc.nocrc = doc.lite = True
    doc.caps = 256
    assert refs.full_digest(F.encode(doc, file=True)) == digest
    doc.msg = {"from": "W1AW"}
    assert refs.full_digest(F.encode(doc)) != digest
    del doc.msg
    assert refs.parse_message(F.encode(doc), origin="RELAY").origin == "RELAY"


def test_leading_h_migrates_and_first_drawing_starts_with_a_fresh_pen():
    doc = F.Doc([F.Chunk("H", w=80, h=60, ops=[("MOVE", (20, 30))]),
                 F.Chunk("D", pass_=3, ops=[("END",)]),
                 F.Chunk("D", ops=[("MOVE", (21, 31))])])
    doc.grammar = 2
    doc.nocrc = True
    wire = F.encode(doc)
    assert wire.endswith(bytes.fromhex("2a 3e"))  # signed deltas (+21, +31) from the origin
    decoded = F.decode(wire)
    assert decoded.canvas["ops"] == doc[0].ops
    assert decoded[:] == doc[1:]
    assert F.encode(decoded) == wire


def test_message_limits_include_framing():
    doc = F.Doc()
    doc.grammar = 2
    doc.msg = {"subject": "a" * 2045}
    assert F.decode(F.encode(doc)).msg == doc.msg
    doc.msg["subject"] += "a"
    with pytest.raises(ValueError, match="^message header damaged$"):
        F.encode(doc)
    doc.msg = {"to": [{"cq": None}] * 65}
    with pytest.raises(ValueError, match="^too many To entries$"):
        F.encode(doc)


def test_invalid_wire_chunks_and_palette_boundaries():
    for chunk in (b"H\x00", b"L\x00", b"L\x01\x00"):
        with pytest.raises(F.ScribeReject, match="^invalid grammar-2 chunk$"):
            F.decode(b"\x12\x00" + chunk, policy="best-effort")
    canvas = bytes.fromhex("52 00 10 10 00 01")
    with pytest.raises(ValueError, match="read past end"):
        F.decode(canvas)
    with pytest.raises(F.ScribeReject, match="^unknown must-understand extension op 7$"):
        F.decode(canvas + bytes.fromhex("05 07 00"))
    with pytest.raises(F.ScribeReject, match=r"^old format \(0\.1\)$"):
        F.decode(F.as_file(b"\x01\x00\x01"), reject_alpha=True)


def test_territory_aliases_and_reserved_targets():
    doc = F.Doc()
    doc.grammar = 2
    doc.msg = {"to": [{"cq": x} for x in ["as", "us-as", "gu", "mp", "pr", "vi", {"raw": 104}]]}
    decoded = F.decode(F.encode(doc))
    assert [to["cq"] for to in decoded.msg["to"]] == [
        "AS", "US-AS", "US-GU", "US-MP", "US-PR", "US-VI", {"raw": 104}]


def _palette_card(grammar):
    doc = F.Doc([F.Chunk("H", w=40, h=30, bg=2, ops=[("COLOR", 0, 0x12, 0x34, 0x56)]),
                 F.Chunk("D", ops=[("FILL", 1), ("RECT", (4, 5), 20, 10)])])
    if grammar == 2:
        doc.grammar = 2
    return doc


def test_python_renderers_read_the_folded_canvas():
    from scribe.render import render_png
    from scribe.svgio import to_svg
    alpha = F.decode(F.encode(_palette_card(1)))
    folded = F.decode(F.encode(_palette_card(2)))
    assert folded.canvas["w"] == 40 and not any(c.type == "H" for c in folded)
    a, b = render_png(alpha), render_png(folded)
    assert (b.get_width(), b.get_height()) == (40, 30)
    assert bytes(b.get_data()) == bytes(a.get_data())
    assert to_svg(folded) == to_svg(alpha)


def test_grammar2_writer_computes_caps_when_unset():
    doc = F.Doc([F.Chunk("A", ops=[("TIMELINE", 100, 10, 1)]), F.Chunk("D", ops=[("END",)])])
    doc.grammar = 2
    expected = F.compute_caps(doc)
    assert expected
    assert F.decode(F.encode(doc)).caps == expected
    with pytest.raises(F.ScribeReject):
        F.decode(F.encode(doc), supported=0, policy="reject")


def _two_chunk_doc(nocrc):
    doc = F.Doc([F.Chunk("H", w=40, h=30, ops=[("COLOR", 1, 2, 3, 4)]),
                 F.Chunk("D", ops=[("END",)]), F.Chunk("D", pass_=1, ops=[("END",)])])
    doc.grammar, doc.nocrc, doc.caps = 2, nocrc, 0
    doc.msg = {"from": "K2XYZ"}
    return doc


@pytest.mark.parametrize("nocrc", [False, True])
@pytest.mark.parametrize("with_msg", [False, True])
def test_stream_scanners_honor_nocrc(nocrc, with_msg):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from scribe import records
    from scribe.transport import chunkmap
    doc = _two_chunk_doc(nocrc)
    if not with_msg:
        del doc.msg
    prefix = F.encode(doc)
    sig = records.sign_stream(prefix, Ed25519PrivateKey.from_private_bytes(bytes(range(32))), "W1AW", full_key=True)
    doc.append(F.Chunk("r", ops=[sig]))
    signed = F.encode(doc)
    assert signed.startswith(prefix)
    assert records.verify_stream(signed, {}) == [("W1AW", True)]
    head, spans = chunkmap.spans(signed)
    assert [t for _, _, t in spans] == ["D", "L", "r"] and spans[-1][1] == len(signed)
    assert chunkmap.header_len(signed) == head == spans[0][0]
    assert chunkmap.has_crc(signed) is not nocrc


def test_qr_shrink_uses_the_stream_grammar():
    from scribe import qr
    ops = [("NOP",)] * 60
    raw = F._frame("r", F.chunk_payload(F.Chunk("r", ops=ops), version=2))
    pieces = qr._shrink("r", raw, 24, 2, True)
    assert len(pieces) > 1
    got = []
    for _, piece in pieces:
        r = F.R(piece); r.u8(); n = r.u()
        got += F.parse_payload("r", r.raw(n), version=2).ops
    assert got == ops


@pytest.mark.parametrize("nocrc", [False, True])
def test_qr_parts_repeat_palette_and_merge_exact_bytes(nocrc):
    from scribe import qr
    doc = _palette_card(2)
    doc.nocrc = nocrc
    doc.msg = {"from": "K2XYZ"}
    doc.extend(F.Chunk("D", pass_=x, ops=[("MOVE", (x, 7))] * 8) for x in range(8))
    original = F.encode(doc, file=True)
    parts = qr.split_parts(original, "L", max_version=4)
    assert len(parts) >= 2
    decoded = F.decode(original)
    drawing = []
    for part in parts:
        partial = F.decode(part)
        assert partial.canvas == decoded.canvas and partial.msg == doc.msg
        assert partial.nocrc == nocrc and partial[0].type == "q"
        drawing.extend(partial[1:])
    assert drawing == list(decoded)
    assert qr.merge_parts(reversed(parts)) == original


def test_qr_merge_checks_repeated_folded_canvas_crc(monkeypatch):
    from scribe import qr
    from scribe.transport import chunkmap
    original = F.encode(_palette_card(2))
    end = chunkmap.header_len(original)
    damaged = original[:end - 1] + bytes([original[end - 1] ^ 1]) + original[end:]
    part, = qr.split_parts(original)
    with pytest.raises(ValueError, match="stream header damaged"):
        qr.merge_parts([damaged[:end] + F.as_stream(part)[end:]])
    # Preserve a standalone scan so its decoder can warn and show surviving drawings.
    monkeypatch.setattr(qr, "decode_image", lambda _: ([damaged], "test"))
    assert qr.decode_images([None])[0] == F.as_file(damaged)


def test_single_qr_with_nocrc_palette_scans_as_a_file():
    from scribe import qr
    original = F.encode(_two_chunk_doc(True), file=True)
    codes, notes = qr.export(original)
    assert len(codes) == 1 and not notes
    assert qr.decode_images([qr.to_image(codes[0])])[0] == original


@pytest.mark.parametrize("nocrc", [False, True])
@pytest.mark.parametrize("lost", [0, 1])
def test_salvage_with_a_gap_in_the_header(nocrc, lost):
    from scribe.transport import Receiver, Sender, chunkmap, salvage_slot
    doc = _palette_card(2)
    doc.nocrc, doc.lite, doc.libset = nocrc, True, 0
    doc.msg = {"subject": "x" * 100}
    doc.append(F.Chunk("D", pass_=2, ops=[("END",)]))
    stream = F.encode(doc)
    sender = Sender(stream, mtu=30)
    assert chunkmap.header_len(stream) > 2 * sender.s
    receiver = Receiver(nack="off")
    for i, packet in enumerate(sender.initial_packets()):
        if i != lost:
            receiver.feed(packet, now=i)
    saved = salvage_slot(next(iter(receiver.slots.values())))
    assert not saved.header_known and not saved.complete and saved.missing == [lost]
    assert "PARTIAL" in saved.notice
    partial = saved.doc()
    if lost == 0:
        assert not saved.chunks and not partial
        assert "0 chunk(s) arrived whole" in saved.notice
    else:
        assert list(partial) == list(F.decode(stream))
        assert partial.grammar == 2 and partial.nocrc == nocrc and partial.lite
        assert partial.caps == 0 and partial.libset == F.DEFAULT_LIBSET
        assert not hasattr(partial, "msg") and not hasattr(partial, "canvas")


def test_salvage_keeps_header_palette_after_losing_first_drawing():
    from scribe.transport import chunkmap, progressive
    doc = _palette_card(2)
    doc.caps = 0
    header = F.W()
    F.write_header(header, doc)
    size = len(header.b)
    # Align the first D with the missing shard; the next D begins at pointer 0.
    doc[1].ops = [("NOP",)] * (size - 4)
    doc.append(F.Chunk("D", ops=[("MOVE", (8, 9))]))
    original = F.encode(doc)
    prefix, [(a, b, _), (c, end, _)] = chunkmap.spans(original)
    assert (prefix, a, b, c) == (size, size, 2 * size, 2 * size)
    saved = progressive.salvage({0: original[:a], 2: original[c:]}, 3, size, end - c, {2: 0})
    assert saved.header_known and saved.missing == [1]
    assert saved.stream == original[:a] + original[c:]
    decoded = saved.doc()
    assert decoded.canvas == F.decode(original).canvas
    assert list(decoded) == [doc[2]]


@pytest.mark.parametrize("name", ["receive-skipped-palette-op", "palette-skippable-overrun"])
def test_skipped_palette_op_reencodes_with_retained_count(name):
    names = {v["name"] for v in VECTORS}
    if name not in names:
        pytest.skip("vector not on this branch")
    vector = next(v for v in VECTORS if v["name"] == name)
    if isinstance(vector["expect"], str):
        return
    doc = F.decode(bytes.fromhex(vector["hex"]), policy="best-effort")
    again = F.decode(F.encode(doc), policy="best-effort")
    assert again.canvas["ops"] == doc.canvas["ops"]
    assert again.canvas["npal"] == len(doc.canvas["ops"])


def test_threadview_reads_the_folded_canvas():
    from scribe import threadview as TV
    docs = []
    for g in (1, 2):
        d = F.Doc([F.Chunk("H", w=200, h=100, bg=1, ops=[("COLOR", 0, 10, 20, 30)]),
                   F.Chunk("D", ops=[("FILL", 1), ("RECT", (0, 0), 200, 100)])])
        if g == 2:
            d.grammar = 2
        docs.append(F.decode(F.encode(d)))
    for d in docs:
        assert TV._canvas(d) == (200, 100)
        assert TV._source_canvas(d, None) == (200, 100)
        assert len(TV._palette(d)) == 1
    a, b = TV.overlay_doc(docs[0], docs[0]), TV.overlay_doc(docs[1], docs[1])
    assert [c.ops for c in a if c.type == "D"] == [c.ops for c in b if c.type == "D"]


def test_use_ids_that_alias_are_rejected():
    from scribe import v02_tables as T
    dest = next(g for g in T.LEGACY_OF_GLOBAL if g not in T.GLOBAL_OF_LEGACY and not 128 <= g < 640)
    doc = F.Doc([F.Chunk("H", w=40, h=30), F.Chunk("D", ops=[("USE", dest, (1, 1), 100)])])
    doc.grammar = 2
    with pytest.raises(ValueError, match="aliasing"):
        F.encode(doc)
    ok = F.Doc([F.Chunk("H", w=40, h=30), F.Chunk("D", ops=[("USE", 200, (1, 1), 100)])])
    ok.grammar = 2
    assert F.decode(F.encode(ok))[0].ops[0][1] == 200


def test_grammar2_form_binding_uses_the_renumbered_template():
    from scribe.render import render_png
    t = F.Chunk("T", tid=1, w=40, h=30, bg=0, ops=[("TSIZE", 12), ("MOVE", (2, 12)), ("TEXT", (2, 20), "Hi")])
    f = F.Chunk("F", tid=1, tcrc=F.template_crc(t), values=[])
    alpha = F.Doc([F.Chunk("H", w=40, h=30), t, f])
    doc = F.Doc([F.Chunk("H", w=40, h=30), t, f])
    doc.grammar = 2
    wire = F.encode(doc)
    got = F.decode(wire)
    ff = next(c for c in got if c.type == "F")
    assert ff.tcrc == F.template_crc(t, version=2) != f.tcrc
    assert bytes(render_png(got).get_data()) == bytes(render_png(F.decode(F.encode(alpha))).get_data())


def test_grammar2_form_binding_follows_a_reused_template_id():
    a = F.Chunk("T", tid=7, w=80, h=40, bg=0, ops=[("TSIZE", 12), ("MOVE", (2, 12)), ("TEXT", (2, 20), "A")])
    b = F.Chunk("T", tid=7, w=80, h=40, bg=0, ops=[("TSIZE", 13), ("MOVE", (2, 12)), ("TEXT", (2, 20), "B")])
    fa = F.Chunk("F", tid=7, tcrc=F.template_crc(a), values=[])
    fb = F.Chunk("F", tid=7, tcrc=F.template_crc(b), values=[])
    doc = F.Doc([F.Chunk("H", w=80, h=40), a, fa, b, fb])
    doc.grammar = 2
    got = F.decode(F.encode(doc))
    fs = [c.tcrc for c in got if c.type == "F"]
    assert fs == [F.template_crc(a, version=2), F.template_crc(b, version=2)]
    assert F.template_crc(b) != F.template_crc(b, version=2)


def test_unknown_wire_use_id_on_a_legacy_id_is_rejected():
    def varint(n):
        out = bytearray()
        while True:
            b = n & 0x7F
            n >>= 7
            if n:
                out.append(b | 0x80)
            else:
                out.append(b)
                return bytes(out)

    def wire(i):
        body = bytes([0x59]) + varint(i) + bytes.fromhex("0a0a64")
        return bytes.fromhex("5200281e000044") + bytes([len(body)]) + body

    for i in (134, 300, 560):
        with pytest.raises(F.ScribeReject, match="aliasing"):
            F.decode(wire(i))
    for i, want in ((700, 700), (128, 133), (640, 640), (16583, 199)):
        got = [op for c in F.decode(wire(i)) for op in c.ops]
        assert got == [("USE", want, (5, 5), 100)]


def test_authored_grammar2_form_renders_before_serialization():
    from scribe.render import render_png
    t = F.Chunk("T", tid=1, w=40, h=30, bg=0, ops=[("TSIZE", 12), ("MOVE", (2, 12)), ("TEXT", (2, 20), "Hi")])
    f = F.Chunk("F", tid=1, tcrc=F.template_crc(t), values=[])
    doc = F.Doc([F.Chunk("H", w=40, h=30), t, f])
    doc.grammar = 2
    alpha = F.Doc([F.Chunk("H", w=40, h=30), t, f])
    info = {}
    assert bytes(render_png(doc, info=info).get_data()) == bytes(render_png(alpha).get_data())
    assert not info["incomplete"]


def test_grammar2_form_binding_follows_encoder_options():
    from scribe.render import render_png
    t = F.Chunk("T", tid=1, w=40, h=30, bg=0, ops=[("FONT", 2), ("TSIZE", 7), ("MOVE", (2, 12)), ("TEXT", (2, 20), "Hi")])
    f = F.Chunk("F", tid=1, tcrc=F.template_crc(t), values=[])
    doc = F.Doc([F.Chunk("H", w=40, h=30), t, f])
    doc.grammar = 2
    for fusion in (True, False):
        for classes in (True, False):
            got = F.decode(F.encode(doc, fusion=fusion, classes=classes))
            tt = next(c for c in got if c.type == "T")
            ff = next(c for c in got if c.type == "F")
            assert ff.tcrc == tt.received_tcrc
            info = {}
            render_png(got, info=info)
            assert not info["incomplete"]
