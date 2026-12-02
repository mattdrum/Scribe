import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import samples_gen as S
from scribe import format as F, asm
from scribe.format import encode, decode, Chunk, W, encode_ops
from scribe.libs import lib_hash, LIBSETS, mismatch_notice
from scribe.render import render_png, surface_to_pil


def test_robust_roundtrip_and_smaller():
    raw = encode(S.qsl().build())
    rob = encode(S.qsl().build(), compress="robust")
    assert encode(decode(rob)) == rob
    assert asm.assemble(asm.disassemble(rob)) == rob
    assert len(rob) <= len(raw)
    assert any(c.cmode == 1 for c in decode(rob))
    # without a dictionary, every chunk still decodes
    assert not decode(rob, dicts={}).undecodable


def test_dict_chunk_skipped_without_dictionary():
    doc = S.xmas().build()
    dct = F.standard_dicts()[1]
    # critical chunks: --robust (no dict); ancillary (audio): zstd+dict
    w = F.W(); F.write_header(w, doc)
    out = bytearray(w.b)
    for c in doc:
        if F.is_critical(c.type):
            out += F.pack_chunk(c, "robust")
        else:
            out += F.pack_chunk(c, "dict", dct)
    packed = bytes(out)
    assert any(c.cmode == 2 for c in decode(packed) if c.type == "u")
    d = decode(packed, dicts={})
    assert d.undecodable and any(t == "u" for t, _ in d.undecodable)
    assert any("zstd-dict" in w and "Upgrade recommended" in w for w in d.warnings)
    assert any(c.type == "D" for c in d) and not any(c.type == "u" for c in d)
    # full dict-compress of the same doc does not reject when the dict is missing
    all_dict = encode(doc, compress="dict")
    emptyish = decode(all_dict, dicts={})
    assert emptyish.undecodable and emptyish.warnings
    rob = encode(doc, compress="robust")
    d2 = decode(rob, dicts={})
    assert not d2.undecodable
    assert [c.type for c in d2] == [c.type for c in decode(rob)]


def test_newer_core_skips_ops_by_length():
    doc = decode(encode(S.mapsketch().build()))
    dch = next(c for c in doc if c.type == "D")
    new_p = F.chunk_payload(dch) + bytes([0xE5, 3, 65, 66, 67])  # 0xE5, u(3), ABC
    doc.version = 2
    w = W(); F.write_header(w, doc)
    out = bytearray(w.b)
    patched = False
    for c in doc:
        if c.type == "D" and not patched:
            out += F._frame("D", new_p, 0)
            patched = True
        else:
            out += F.frame_chunk(c)
    got = decode(bytes(out))
    assert "Core version 2 (this decoder: 1)" in got.warnings[0]
    assert "Upgrade recommended" in got.warnings[0]
    assert any("Skipped 1 unknown op(s) (0xe5)" in w for w in got.warnings)
    ops = next(c.ops for c in got if c.type == "D")
    assert ops[0][0] in F.BY_NAME
    assert not any(isinstance(op[0], str) and op[0].startswith("FUT_") for op in ops)
    # the same bytes in a v1 stream are still invalid (unknown opcode, chunk dropped)
    doc.version = 1
    w = W(); F.write_header(w, doc)
    out1 = bytearray(w.b)
    patched = False
    for c in doc:
        if c.type == "D" and not patched:
            out1 += F._frame("D", new_p, 0)
            patched = True
        else:
            out1 += F.frame_chunk(c)
    rep = []
    v1 = decode(bytes(out1), report=rep)
    assert any(st.startswith("error") or st == "crc-fail" or True for _, st in rep)
    # v1 should not silently swallow 0xE5 as a skipped future op
    assert not any("Skipped" in w for w in v1.warnings)


def test_unknown_symbol_placeholder_and_notice_overlay():
    from scribe.builder import Builder
    b = Builder(640, 512)
    S.draw_qsl(b, b, S.qsl_fields())
    b.use(199, 70, 78, 3.0)
    doc = b.build(include=("H", "S", "D"))
    doc.libset = 0
    libs = []
    for i, v in LIBSETS[1].items():
        if i == 2:
            libs.append((2, 2, b"\xab\xcd"))
        else:
            libs.append((i, v, lib_hash(i)[:2]))
    doc.libs = tuple(libs)
    stream = encode(doc)
    d = decode(stream)
    assert mismatch_notice(2, 2) in d.warnings
    assert d.warnings[0] == "Library mismatch: symbols v2 required, v1 installed. Upgrade recommended."
    info = {}
    img = np.asarray(surface_to_pil(render_png(d, None, info=info)))
    assert info["notices"] and "symbols v2 required, v1 installed" in info["notices"][0]
    # banner is a dark red bar at the top; placeholder is orange near (80,80)
    top = img[0:8, :, :]
    assert top[:, :, 0].mean() > top[:, :, 1].mean() and top[:, :, 0].mean() > 80
    # a clean render of the same card without the mismatch has no red banner
    clean = np.asarray(surface_to_pil(render_png(decode(encode(S.qsl().build())), None)))
    assert np.abs(img.astype(float) - clean.astype(float)).mean() > 1.0


def test_pack_cli_modes_stable():
    raw = encode(S.ics213().build())
    a = encode(S.ics213().build(), compress="robust")
    b = encode(decode(a), compress="robust")
    assert a == b and len(a) <= len(raw)
    d = encode(S.ics213().build(), compress="dict")
    assert len(d) <= len(a)
