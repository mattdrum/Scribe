import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import samples_gen as S
import samples2 as S2
from scribe import format as F, records as RC, asm, textcode
from scribe.format import encode, decode, Chunk, ScribeReject
from scribe.render import render_png, surface_to_pil
from scribe.audio import AudioBuilder, clip_events


ALL = {**{k: v for k, v in S.SAMPLES.items()}, **S2.PHASE2, "xmas": S.xmas}


# ------------------------------------------------------------- header / extensibility
def test_default_header_is_3_bytes_and_file_form_adds_the_magic():
    d = S.mapsketch().build()
    b = encode(d)
    assert b[0] == 1 and len(b) - sum(len(F.frame_chunk(c)) for c in d) == 3       # version, caps, libset: no magic
    f = encode(d, file=True)
    assert f[:8] == b"\x89SCRB\r\n\x1a" and f[8:] == b and len(f) == len(b) + 8
    # both forms are auto-detected and decode to the same content; the form survives a round trip
    ds, df = decode(b), decode(f)
    assert ds.form == "stream" and df.form == "file" and list(ds) == list(df)
    assert encode(df) == f and encode(ds) == b
    # a file whose magic was damaged (CRLF translation, 7-bit transfer) is named as such
    with pytest.raises(ValueError, match="damaged SCRIBE file magic"):
        decode(f.replace(b"\r\n", b"\n"))
    with pytest.raises(ValueError, match="damaged SCRIBE file magic"):
        decode(b"\x89SCR" + f[4:].replace(b"\x1a", b"\x00", 1))
    # the file magic never collides with a stream: stream versions are < 0x80
    assert F.FILE_MAGIC[0] >= 0x80


def test_signature_covers_the_stream_form_so_both_forms_verify():
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from scribe import records as RC
    priv = Ed25519PrivateKey.generate()
    d = S.qsl().build()
    b = encode(d)
    pub = priv.public_key().public_bytes(*[__import__("cryptography.hazmat.primitives.serialization", fromlist=["x"]).Encoding.Raw,
                                           __import__("cryptography.hazmat.primitives.serialization", fromlist=["x"]).PublicFormat.Raw])
    sig = RC.sign_stream(b, priv, "N0CALL", full_key=True)
    c = F.Chunk("r"); c.ops = [sig]
    signed = b + F.frame_chunk(c)
    assert RC.verify_stream(signed, {}) == [("N0CALL", True)]
    assert RC.verify_stream(F.FILE_MAGIC + signed, {}) == [("N0CALL", True)]


def test_reject_rules_and_best_effort():
    b = bytearray(encode(S.qsl().build())); b[0] = 2
    d = decode(bytes(b))
    assert "Core version 2 (this decoder: 1)" in d.warnings[0] and "Upgrade recommended" in d.warnings[0]
    assert [c.type for c in d] == [c.type for c in decode(encode(S.qsl().build()))]
    t = encode(S2.tree3d().build())
    with pytest.raises(ScribeReject, match="3d"):
        decode(t, supported=F.ALL_CAPS & ~16)
    assert any("does not support audio content" in w for w in decode(t, supported=F.ALL_CAPS & ~8).warnings)
    e = encode(S2.ext_demo())
    with pytest.raises(ScribeReject):
        decode(e)
    rep = []
    d = decode(e, policy="best-effort", report=rep)
    assert ("q", "unknown-skipped") in rep and ("Q", "unknown-critical") in rep
    info = {}
    render_png(d, None, info=info)
    assert info["incomplete"]


def test_ignorable_ext_and_private_ops_skip():
    b = S.mapsketch()
    b.xop(500, b"hello")
    b.cur.add("PRIV_F3", b"\x01\x02\x03")
    d = decode(encode(b.build()))        # strict decode accepts
    assert any(op[0] == "XOP" for c in d for op in c.ops)


def test_unknown_caps_bit_rejected():
    # SPEC 3.1.1: bit indexes 14..29 are ignorable, 30 and up are must-understand
    d = S.mapsketch().build(); d.caps = 1 << 31
    with pytest.raises(ScribeReject, match="unknown capability"):
        decode(encode(d))
    d.caps = 1 << 20
    got = decode(encode(d))
    assert got.caps == 1 << 20 and any("optional capability" in w for w in got.warnings)


def test_explicit_libset_and_mismatch():
    from scribe.libs import LIBSETS, lib_hash
    d = S.mapsketch().build(); d.libset = 0
    d.libs = tuple((i, v, lib_hash(i)[:2]) for i, v in LIBSETS[1].items())
    b = encode(d)
    d2 = decode(b)
    assert encode(d2) == b and not d2.warnings
    d.libs = ((2, 7, b"\x00\x00"),)
    w = decode(encode(d)).warnings[0]
    assert w == "Library mismatch: symbols v7 required, v1 installed. Upgrade recommended."
    d.libs = ((4, 9, b"\x00\x00"),)
    w = decode(encode(d)).warnings[0]
    assert w == "Library mismatch: zstd-dict v9 required, v1 installed. Upgrade recommended."


def test_no_whole_stream_container():
    """The old VZ container is gone: a leading 'V' is not special, and there is no compress_stream."""
    assert not hasattr(F, "compress_stream") and not hasattr(F, "decompress_stream")


# ------------------------------------------------------------- strings
def test_stx_roundtrip_and_raw_choice():
    for s in S.ics_values() + ["", "a", "73", "CQ CQ DE N1VEC K"]:
        assert textcode.decode(textcode.encode(s)) == s
    w = F.W(); w.str("Grüße"); assert w.b[0] & 1 == 0       # non-ASCII -> raw
    d = Chunk("F", tid=1, values=[F.RawStr("Generator fuel and cots"), "Generator fuel and cots"])
    b = encode([d])
    d2 = decode(b)[0]
    assert isinstance(d2.values[0], F.RawStr) and not isinstance(d2.values[1], F.RawStr)
    assert encode([d2]) == b


# ------------------------------------------------------------- ASM
@pytest.mark.parametrize("name", sorted(ALL))
def test_asm_roundtrip(name):
    b = encode(ALL[name]().build())
    assert asm.assemble(asm.disassemble(b)) == b


def test_asm_named_keys():
    t = ".scribe\n.chunk r {}\nGRID 5957207, 6\nVCARD [('CALL', 'N1VEC'), ('FN', 'Cameron')]\n"
    d = decode(asm.assemble(t))
    assert RC.unkv(RC.VCARD, d[0].ops[1][1]) == {"CALL": "N1VEC", "FN": "Cameron"}


# ------------------------------------------------------------- records
def test_tle_exact_and_groundtrack():
    op = RC.tle_pack(*S2.TLE)
    assert RC.tle_unpack(op) == S2.TLE
    w = F.W(); F.encode_ops([op], w)
    assert F.decode_ops(F.R(bytes(w.b)), len(w.b))[0] == op
    tr = RC.ground_track(op, S2.EPOCH_MIN, 90, 60)
    assert max(abs(la) for la, _ in tr) < 52.0 and max(abs(la) for la, _ in tr) > 50.0   # ISS inclination


def test_grid_and_kv():
    for g in ("FN42", "FN42li", "JO65ha", "RR99xx", "AA00aa00"):
        assert RC.grid_unpack(*RC.grid_pack(g)) == g
    b = S2.Builder(10, 10); S2.station_records(b)
    d = b.build(); assert decode(encode(d)) == d


def test_signature():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    priv = Ed25519PrivateKey.generate()
    s = encode(S.qsl().build())
    signed = s + F.frame_chunk(Chunk("r", ops=[RC.sign_stream(s, priv, "N1VEC", full_key=True)]))
    assert RC.verify_stream(signed, {}) == [("N1VEC", True)]
    bad = bytearray(signed); bad[30] ^= 4
    assert RC.verify_stream(bytes(bad), {}) == [("N1VEC", False)]


# ------------------------------------------------------------- rendering of new features
def _img(doc, **kw):
    return np.asarray(surface_to_pil(render_png(doc, None, **kw)), dtype=float)


def test_3d_rotates():
    d = decode(encode(S2.tree3d(audio=False).build()))
    a, b = _img(d, t=1.0), _img(d, t=2.0)
    assert np.abs(a - b).mean() > 0.5
    assert np.abs(_img(d, t=0.5) - _img(d, t=6.5)).mean() < 0.05       # cyclic track: one turn = 6 s


def test_qr_decodes():
    cv2 = pytest.importorskip("cv2")
    surf = render_png(S2.qr_card().build(), None, scale=3)
    img = np.asarray(surface_to_pil(surf))[:, :, ::-1].copy()
    assert cv2.QRCodeDetector().detectAndDecode(img)[0] == "https://example.org/station/K2XYZ"


def test_pages_and_links():
    d = decode(encode(S2.multipage().build()))
    seen = []
    for p in range(3):
        info = {}
        seen.append(_img(d, page=p, info=info).mean())
        assert any(l[2] == 1 for l in info["links"])
    assert len(set(round(v, 2) for v in seen)) == 3


def test_hidden_layer_and_features_render():
    d = decode(encode(S2.features().build()))
    a = _img(d)
    from scribe.render import Interpreter, CairoBackend
    be = CairoBackend(); Interpreter(be, show_hidden=True).run(d)
    b = np.asarray(surface_to_pil(be.surface), dtype=float)
    assert np.abs(a - b).mean() > 0.05          # construction grid only when shown


def test_repeat_equals_unrolled():
    from scribe.builder import Builder
    b1 = Builder(100, 100, bg="white")
    with b1.repeat(5, 15, 0):
        b1.rect(5, 40, 10, 10, fill="red", stroke=None)
    b2 = Builder(100, 100, bg="white")
    for i in range(5):
        b2.rect(5 + 15 * i, 40, 10, 10, fill="red", stroke=None)
    assert np.abs(_img(b1.build()) - _img(b2.build())).max() == 0
    assert len(encode(b1.build())) < len(encode(b2.build()))


def test_clip_limits_drawing():
    from scribe.builder import Builder
    b = Builder(100, 100, bg="white")
    b.clip_rect(0, 0, 50, 100)
    b.rect(0, 0, 100, 100, fill="black", stroke=None)
    im = _img(b.build())
    assert im[50, 25].sum() == 0 and im[50, 75].sum() == 765


def test_audio_patterns_same_notes():
    flat = clip_events(S.jingle(AudioBuilder()).ops())[1]
    pat = clip_events(S.jingle(AudioBuilder(), patterns=True).ops())[1]
    key = lambda ev: sorted((round(t, 6), p.get("note"), p.get("ch"), p.get("vel")) for k, t, p in ev)
    assert key(flat) == key(pat)
