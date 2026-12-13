import ctypes
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from scribe import format as F
from scribe.schematic import schem

from test_v02_numbering import json_ir, operand


ROOT = Path(__file__).resolve().parents[2]
VECTORS = json.loads((ROOT / "spec/vectors/v02-encoder.json").read_text())
SAMPLES = sorted(p for d in ("samples", "scribe/samples") for p in (ROOT / d).rglob("*.sbrd"))


@pytest.mark.parametrize("vector", VECTORS, ids=lambda v: v["name"])
def test_encoder_vector(vector):
    expected = vector["ops"]
    wire = bytes.fromhex(vector["hex"])
    if expected is None:
        for policy in ("best-effort", "reject"):
            with pytest.raises(F.ScribeReject, match=r"^unknown opcode 0x06 at 0 \(reserved; stream invalid\)$"):
                F.decode(wire, policy=policy)
        return
    doc = F.Doc(F.Chunk(c["type"], pass_=c["pass"], ops=operand(c["ops"])) for c in expected["chunks"])
    doc.grammar, doc.nocrc = 2, True
    doc.caps = 0  # the vectors carry caps 0; an unset caps is now computed by the writer
    if "canvas" in expected:
        doc.canvas = dict(expected["canvas"], ops=operand(expected["canvas"]["ops"]))
    assert F.encode(doc) == wire
    got = F.decode(wire)
    assert got.warnings == got.undecodable == ()
    assert [dict(type=c.type, ops=json_ir(c.ops), **{"pass": c.pass_}) for c in got] == expected["chunks"]
    if "canvas" in expected:
        assert dict(got.canvas, ops=json_ir(got.canvas["ops"])) == expected["canvas"]
    else:
        assert not hasattr(got, "canvas")
    assert F.encode(got) == wire


def _sample_document(path):
    doc = F.decode(path.read_bytes(), policy="best-effort")
    if getattr(doc, "grammar", None) == 2:
        pytest.skip("sample already uses grammar 2")
    doc.grammar = 2
    for i, c in enumerate(doc):
        if c.type == "H":
            doc.canvas = dict(w=c.w, h=c.h, bg=c.bg, ops=c.ops)
            doc.pop(i)
            break
    return doc


@pytest.mark.parametrize("path", SAMPLES, ids=lambda p: str(p.relative_to(ROOT)))
def test_sample_round_trip(path):
    doc = _sample_document(path)
    got = F.decode(F.encode(doc), policy="best-effort")
    assert got.grammar == 2
    assert got.undecodable == ()
    canvas = getattr(got, "canvas", {}).copy()
    canvas.pop("npal", None)
    assert canvas == getattr(doc, "canvas", {})
    assert [(c.type, c.pass_, c.ops) for c in got] == [(c.type, c.pass_, c.ops) for c in doc]


@pytest.fixture(scope="module")
def rust_core():
    if not shutil.which("cargo"):
        pytest.skip("Rust comparison requires cargo")
    build = subprocess.run(["cargo", "build", "--locked", "--lib", "--message-format=json"],
                           cwd=ROOT / "app/core", check=True, capture_output=True, text=True)
    artifacts = (json.loads(line) for line in build.stdout.splitlines())
    library = next(path for entry in artifacts if entry.get("target", {}).get("name") == "scribe_core"
                   for path in entry.get("filenames", []) if path.endswith((".so", ".dylib", ".dll")))
    core = ctypes.CDLL(library)
    for func in (core.scribe_in, core.scribe_doc, core.scribe_encode, core.scribe_encode_for_air):
        func.argtypes = [ctypes.c_size_t]
        func.restype = ctypes.c_void_p

    def call(func, data):
        src = core.scribe_in(len(data))
        assert src
        ctypes.memmove(src, data, len(data))
        ptr = func(len(data))
        size = int.from_bytes(ctypes.string_at(ptr, 4), "little")
        return ctypes.string_at(ptr + 4, size)

    def decode(data):
        return json.loads(call(core.scribe_doc, data))

    def encode(doc, *, trim=False):
        result = call(core.scribe_encode_for_air if trim else core.scribe_encode, json.dumps(doc).encode())
        assert not result.startswith(b"ERR:"), result
        return result

    return decode, encode


@pytest.mark.parametrize("payload,trimmed", [
    # Legacy positional slots followed by a field whose extent this registry cannot read.
    ("000503010a4b3258595a0c0857314157feaabb", "0005020c0857314157feaabb"),
    # Keyed call, an explicit empty contact, and an opaque field (ID 201).
    ("08050306054b3258595a3200a60602aabb", "0805023200a60602aabb"),
])
def test_header_call_omission_preserves_other_fields(payload, trimmed, rust_core):
    from scribe import tplref

    decode, encode = rust_core
    chunk = F.Chunk("x", ext_id=tplref.EXT_ID, data=bytes.fromhex(payload))
    doc = F.Doc([chunk])
    doc.grammar = 2
    bare = F.encode(doc)
    rust = decode(bare)
    doc.msg = rust["msg"] = {"from": "K2XYZ", "to": [{"call": "K2XYZ"}]}
    default = F.encode(doc)
    assert F.decode(default)[0].data.hex() == payload
    assert encode(rust) == default
    wire = F.encode(doc, trim=True)
    assert F.decode(wire)[0].data.hex() == trimmed
    assert encode(rust, trim=True) == wire


@pytest.mark.parametrize("path", SAMPLES, ids=lambda p: str(p.relative_to(ROOT)))
def test_sample_matches_rust(path, rust_core):
    decode, encode = rust_core
    rust = decode(path.read_bytes())
    assert not rust.get("reject")
    rust["grammar"] = 2
    chunks = rust["chunks"]
    for i, c in enumerate(chunks):
        if c["type"] == "H":
            rust["canvas"] = chunks.pop(i)
            break
    doc = _sample_document(path)
    # The alpha readers differ on unknown ancillary chunks (roundtrip.rs).
    # Compare the complete sample as well as the document Python retained.
    full = F.Doc(doc)
    full.__dict__.update(vars(doc))
    retained = []
    for i, chunk in enumerate(chunks):
        typ = chunk["type"]
        if typ not in F.CHUNK_TYPES and not F.is_critical(typ):
            full.insert(i, F.Chunk(typ, data=operand(chunk["data"])))
        else:
            retained.append(chunk)
    assert F.encode(full) == encode(rust)
    if len(retained) != len(chunks):
        assert F.encode(doc) == encode(dict(rust, chunks=retained))


@pytest.mark.parametrize("fusion", [True, False])
@pytest.mark.parametrize("classes", [True, False])
def test_nested_options(fusion, classes):
    symbol = ("USE", 128, (0, 0), 1)
    body = [("FONT", 2), ("TSIZE", 7), symbol, symbol, symbol]
    doc = F.Doc([F.Chunk("D", ops=[("SYMDEF", 1, body)])])
    doc.grammar, doc.nocrc = 2, True
    wire = F.encode(doc, fusion=fusion, classes=classes)
    expected = "e30207" if fusion else "17021807"
    expected += "5a28" + "5900000001" * 3 if classes else "598028000001" * 3
    assert wire[7:] == bytes.fromhex(expected)
    assert F.decode(wire)[0].ops == doc[0].ops
    doc.grammar = 1
    assert F.encode(doc, fusion=fusion, classes=classes) == F.encode(doc)


def test_palette_and_drawing_have_independent_page_plans_and_pens():
    symbol = ("USE", 128, (4, 2), 1)
    doc = F.Doc([F.Chunk("D", ops=[symbol] * 2)])
    doc.grammar, doc.nocrc = 2, True
    doc.canvas = dict(w=8, h=8, bg=0, ops=[symbol] * 3)
    wire = bytes.fromhex("5200080800045a28590008040159000000015900000001440c598028080401598028000001")
    assert F.encode(doc) == wire
    got = F.decode(wire)
    assert got.canvas == dict(doc.canvas, npal=4)
    assert got[0].ops == doc[0].ops
    assert F.encode(got) == wire


def _schem_stream(body):
    payload = F.W()
    payload.u8(0xC8)
    payload.u(len(body))
    payload.raw(body)
    return b"\x12\x00" + F._frame("D", bytes(payload.b), with_crc=False)


@pytest.mark.parametrize("wire,alpha", [
    ("06030831011f910101140a0105000028", "060308800d1501910101140a0105000028"),
    ("0000082000", "00000800010100"),
    ("0000012100010400008280808080808020", "0000018082808080808080100100010400008280808080808020"),
    ("0000080014140100000000", "0000080014140108000000"),
    ("800080008800900088008800810082008f00", "00000800080801000800008f00"),
])
def test_schem_receive_spellings(wire, alpha):
    got = F.decode(_schem_stream(bytes.fromhex(wire)))
    assert got.undecodable == ()
    assert got[0].ops == [("SCHEM", bytes.fromhex(alpha))]
    schem.decode(got[0].ops[0][1])


@pytest.mark.parametrize("wire,reason", [
    (bytes.fromhex("120044105affffffffffffffffff015900000001"), "arithmetic"),
    *[(_schem_stream(bytes.fromhex("00000810080801") + bytes([high << 5 | 31])), "reserved SCHEM ESC")
      for high in range(1, 8)],
])
def test_chunk_local_errors(wire, reason):
    got = F.decode(wire + b"D\x01\x01")
    assert len(got.undecodable) == 1
    assert reason in got.undecodable[0][1]
    assert [c.ops for c in got] == [[("END",)]]


def test_noext_catalog_geometry_matches_rust(rust_core):
    # The shipped core catalog determines bounds, including its missing-body
    # fallback for parameter variants. A quarter turn exchanges the far edges.
    from scribe import v02_tables as tables

    decode, _ = rust_core
    for symbol in schem.REG:
        for param in (None, 9):
            body = F.W()
            body.raw(bytes.fromhex("0000082001"))
            body.u(tables.SCHEM_WIRE_OF_LEGACY[symbol.idx])
            body.u8(1 if param is None else 129)
            body.s(10)
            body.s(10)
            if param is not None:
                body.u(param)
            if symbol.name == "ic":
                body.raw(bytes([1]) * len(symbol.pins(param)))
            wire = _schem_stream(body.b)
            rust = decode(wire)
            got = F.decode(wire)
            assert not rust["undecodable"] and not got.undecodable, (symbol.name, param)
            assert json_ir(got[0].ops) == rust["chunks"][0]["ops"], (symbol.name, param)


def test_schem_unsigned_extents_and_unknown_symbols():
    for symbol in (145, 806, 807, 1023, 1300):
        prefix = F.W()
        prefix.raw(bytes.fromhex("000008"))
        tail = F.W()
        tail.u((1 << 64) - 1)
        tail.u(1 << 63)
        tail.u(1)
        placement = F.W()
        placement.u(symbol)
        placement.raw(bytes.fromhex("000406"))
        alpha = bytes(prefix.b + b"\x00" + tail.b + placement.b)
        packed = bytes(prefix.b + b"\x10" + tail.b + b"\x1f" + placement.b)
        wire = _schem_stream(packed)
        got = F.decode(wire)
        assert got[0].ops == [("SCHEM", alpha)]
        assert F.encode(got) == wire
        scene = schem.decode(got[0].ops[0][1])
        scene.assign_refs()
        part, = scene.parts
        assert (part.sym.idx, part.x, part.y, part.refname) == (symbol, 2, 3, "U1")
        assert ("RECT", (-16, -12), 32, 24) in part.sym.build().ops
        with pytest.raises(ValueError, match="integer does not fit"):
            schem.decode(alpha)


def test_fusion_preserves_received_template_binding():
    template = F.Chunk("T", tid=7, ops=[("FONT", 2), ("TSIZE", 7)])
    raw = F.chunk_payload(template, version=2, fusion=False)
    doc = F.Doc([template, F.Chunk("F", tid=7, tcrc=F.crc16(raw))])
    doc.grammar = 2
    plain = F.encode(doc, fusion=False)
    received = F.decode(plain)
    with pytest.raises(ValueError, match="would change a form binding"):
        F.encode(received)
    assert F.encode(received, fusion=False) == plain
