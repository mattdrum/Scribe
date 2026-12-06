"""Exercise the production decoders on the same bytes. Spec owns the freeze fixtures."""
import binascii
import ctypes
import hashlib
import json
import subprocess
from functools import lru_cache
from pathlib import Path

import pytest
from scribe import dims, equip, forms, lexicon, tplref
from scribe import format as F
from scribe.render import render_png

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "conformance/freeze"
SLOTS = json.loads((ROOT / "spec/library/freeze/slots.json").read_bytes())
SKIPS = json.loads((FIX / "skip.json").read_bytes())
STREAMS = json.loads((FIX / "streams.json").read_bytes())


RECOVERY = json.loads((FIX / "field-recovery.json").read_bytes())["cases"]


def uint(n):
    value = bytearray()
    while n >= 128:
        value.append((n & 127) | 128)
        n >>= 7
    value.append(n)
    return bytes(value)


def chunk(kind, body):
    frame = kind + uint(len(body)) + body
    return frame + binascii.crc_hqx(frame, 0xffff).to_bytes(2, "big")


def document(ext=None, body=b""):
    header = chunk(b"H", bytes.fromhex("8005980300"))  # 640 x 408
    record = chunk(b"x", uint(ext) + body) if ext else b""
    return b"\x01\x00\x01" + header + record + chunk(b"D", b"\x00\x00")


CALL = b"\x06\x04W1AW"
CONTROL = document(67, b"\x08\x01\x01" + CALL)
BLANK = document()
CARD_CASES = {}


def add_slot(name, field, verdict="keep"):
    CARD_CASES[name] = (document(67, b"\x08\x01\x02" + field + CALL), verdict)


# Positive encodings come from #129. Add a visible known field after every sample.
# A future semantic version on the registered slot must also skip its opaque body.
for case in SLOTS:
    if 13 <= case["type"] <= 59:
        block = bytes.fromhex(case["slots_hex"])
        assert block[0] == 1
        add_slot(case["name"], block[1:], "field_error" if case["name"] == "callsign_invalid" else "keep")
        tag = uint(case["slot"] << 2 | 3)
        add_slot(f"future_semver_{case['type']}", tag + uint(case["type"]) + b"\x03\x01\xff\x00")

# Enumerate all one-byte namespaces and exercise wider integer boundaries.
for type_id in [*range(60, 257), 16383, 16384, (1 << 64) - 1]:
    add_slot(f"unknown_type_{type_id}", uint(199 << 2 | 3) + uint(type_id) + b"\x03\x00\xff\x00")

for size in (7, 9):
    digest = bytes(range(size))
    add_slot(f"image_sha256_width_{size}", uint(171 << 2 | 2) + uint(2 + size) + b"\x04\x01" + digest, "field_error")

for case in json.loads((FIX / "reserved-card-values.json").read_bytes()):
    CARD_CASES[case["name"]] = (document(67, bytes.fromhex(case["hex"])), case["expect"])


def test_slot_type_coverage():
    assert {case["type"] for case in SLOTS if case["type"] >= 13} == set(range(13, 60))
    assert all(f"future_semver_{i}" in CARD_CASES for i in range(13, 60))


def python_view(op, raw):
    info = {}
    surface = render_png(F.decode(raw), info=info)
    if op == "recovery":
        return info["card_recovery"]
    return hashlib.sha256(surface.get_data()).hexdigest(), info["notices"]


def native_probe():
    # Cargo reports the actual library path, including custom target directories.
    built = subprocess.run(["cargo", "build", "--locked", "--lib", "--message-format=json",
                            "--manifest-path", str(ROOT / "app/core/Cargo.toml")],
                           check=True, capture_output=True, text=True)
    artifacts = (json.loads(line) for line in built.stdout.splitlines())
    path, = [p for a in artifacts if a.get("target", {}).get("name") == "scribe_core"
             for p in a.get("filenames", []) if Path(p).suffix in {".so", ".dylib", ".dll"}]
    lib = ctypes.CDLL(path)
    size, i32, ptr = ctypes.c_size_t, ctypes.c_int32, ctypes.c_void_p
    for name, args in (("scribe_in", [size]), ("scribe_view", [size, ctypes.c_double, i32]),
                       ("scribe_doc", [size]), ("scribe_dim_move", [size, i32, i32])):
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, ptr

    lib.scribe_edit_admitted.argtypes = [size]
    lib.scribe_edit_admitted.restype = ctypes.c_uint32

    def probe(op, raw):
        n = len(raw)
        ctypes.memmove(lib.scribe_in(n), raw, n)
        if op == "admit":
            return bool(lib.scribe_edit_admitted(n))
        if op in ("view", "recovery"):
            out = lib.scribe_view(n, 0, 0)
        elif op == "dim":
            out = lib.scribe_dim_move(n, 1, 1)
        else:
            out = lib.scribe_doc(n)
        length = int.from_bytes(ctypes.string_at(out, 4), "little")
        data = ctypes.string_at(out + 4, length)
        if op == "dim":
            return data.hex()
        value = json.loads(data)
        if op == "recovery":
            return value["card_recovery"]
        return (hashlib.sha256(value["svg"].encode()).hexdigest(), value["notices"]) if op == "view" else value

    return probe


# #130 scopes an error to its carrier. Compare a visible successor with a clean
# control so a decoder that swallows the whole list cannot pass by doing nothing.
def boxed(ext, raw):
    assert raw[:2] == b"\x01\x00"
    return document(ext, b"\x01\x01" + b"".join(map(uint, (8, 8, 300, 60))) + raw[2:])


RECORDS = {}
DIM_CASES = {}
NOTE = bytes.fromhex("0500000000000857314157")
for case in SKIPS:
    raw = bytes.fromhex(case["hex"])
    name = case["name"]
    if case["format"] == "xop64":
        DIM_CASES[name] = raw + NOTE if name.startswith("dims_kind_") else raw
    elif name.startswith("lex_sub_"):
        phrase = f" [lex #{name.split('_')[-1]}]CQ".encode()
        literal = b"\x01\x00\x01\x00" + uint(2 * len(phrase)) + phrase
        RECORDS[name] = (boxed(66, raw), boxed(66, literal), boxed(66, b"\x01\x00\x01\x01"))
        # The same lexicon segments also occur in ICS 213 field 7. This
        # carrier is implemented by both app builds, including on the web.
        form = b"\x01\x00\x01\x01\x07"
        RECORDS["form_" + name] = (boxed(68, form + b"\x04" + raw[3:]),
                                    boxed(68, form + b"\x00" + uint(2 * len(phrase)) + phrase),
                                    boxed(68, form + b"\x02\x01"))
    elif name == "equipment_form_escape":
        control = boxed(65, bytes.fromhex("010001400857314157"))
        RECORDS[name] = (boxed(65, raw), control, control)
    else:
        ext = 65 if case["format"] == "ext65" else 66
        positive = bytes.fromhex("010001400857314157" if ext == 65 else "01000101")
        RECORDS[name] = (boxed(ext, raw), BLANK, boxed(ext, positive))


OCCURRENCES = [
    # A bounded bad string in the short-tag form leaves the following call readable.
    (bytes.fromhex("0801420202ff010857314157"),
     [(0, 2, "unreadable field"), (1, 1, "W1AW")]),
    # A compact group's malformed text is bounded too.
    (bytes.fromhex("08010202030202ff060457314157"),
     [(0, 2, "unreadable field"), (1, 1, "W1AW")]),
    # A later valid duplicate takes its binding but cannot erase the error.
    (bytes.fromhex("08010306045731415706012e060457314157"),
     [(0, 1, "W1AW"), (1, 1, "unreadable field"), (2, 1, "W1AW")]),
]


def qso_prefix_card(call):
    row = uint(len(call)) + call + bytes((0, 0, 1)) + uint(599) * 2
    table = b"\x02" + row + b"\x08K"  # Second call overruns the table slice.
    fields = uint(34 << 2 | 2) + uint(len(table)) + table + CALL
    return document(67, b"\x0c\x02\x01\x02" + fields)  # An unavailable pack uses the field list.


FORM_TEXT = b"\x00\x08W1AW"
FORM_PREFIX = bytes((1, 0, 1, 3, 4)) + FORM_TEXT
FORM_BAD_TIME = boxed(68, FORM_PREFIX + bytes((6, 6, 7)) + FORM_TEXT)  # Reserved time zone.
FORM_BROKEN = boxed(68, FORM_PREFIX + bytes((127, 7)) + FORM_TEXT)  # No boundary for unknown field 127.


def all_probes():
    for call in (b"W1AW", b"K2XYZ"):
        for op in ("view", "recovery"):
            yield op, qso_prefix_card(call)
    for raw in (FORM_BAD_TIME, FORM_BROKEN):
        yield "recovery", raw
    for payload, _ in OCCURRENCES:
        yield "recovery", document(67, payload)
    yield "view", BLANK
    yield "view", CONTROL
    for case in RECOVERY:
        yield "recovery", bytes.fromhex(case["stream_hex"])
    for raw, verdict in CARD_CASES.values():
        if verdict in ("field_error", "damaged", "drop"):
            yield "recovery", raw
        yield "view", raw
        yield "doc", raw
    for test, expected, positive in RECORDS.values():
        yield "doc", test
        for raw in (test, expected, positive):
            yield "view", raw
    for raw in DIM_CASES.values():
        yield "dim", raw
    for case in STREAMS:
        raw = bytes.fromhex(case["stream_hex"])
        yield "doc", raw
        yield "admit", raw


@pytest.fixture(scope="module", params=["python", "rust", "wasm"])
def decoder(request):
    if request.param == "python":
        return "python", lru_cache(maxsize=None)(python_view)
    if request.param == "rust":
        return "rust", lru_cache(maxsize=None)(native_probe())
    jobs = list(dict.fromkeys(all_probes()))
    proc = subprocess.run(["node", FIX / "wasm-probe.mjs", ROOT / "app/web/scribe_core.wasm"],
                          input=json.dumps([(op, raw.hex()) for op, raw in jobs]),
                          text=True, capture_output=True, check=True)
    results = dict(zip(jobs, json.loads(proc.stdout), strict=True))
    return "wasm", lambda op, raw: results[op, raw]


@pytest.mark.parametrize("name", CARD_CASES)
def test_slot_boundary(decoder, name):
    backend, probe = decoder
    raw, expected = CARD_CASES[name]
    # The receive/store path also keeps the original, length-framed extension.
    doc = F.decode(raw)
    assert F.encode(doc) == raw
    if backend != "python":
        chunk_data = probe("doc", raw)["chunks"][1]["data"]["$hex"]
        assert bytes.fromhex(chunk_data) == doc[1].data
    if expected in ("drop", "damaged", "field_error"):
        card, = probe("recovery", raw)
        notices = probe("view", raw)[1]
        if expected == "field_error":
            sid = 111 if name == "callsign_invalid" else 198 if name == "missing_typed_version" else 171
            assert card["rendered"] == [{"slot": sid, "ordinal": 0, "error": "unreadable field"},
                                        {"slot": 1, "ordinal": 1, "value": "W1AW"}]
            assert card["notices"] == ["some fields could not be read"]
        else:
            assert not card["rendered"] and card["stopped_at"]["ordinal"] == 0
            assert card["notices"] == ["damaged card"]
        assert card["notices"] == notices
        assert card["verification"] == "unverified"
        return
    assert probe("view", CONTROL)[0] != probe("view", BLANK)[0]
    assert probe("view", raw)[0] == probe("view", CONTROL)[0]
    if backend == "python":
        ref = tplref.decode(doc[1].data)
        assert ref.slots["call"] == "W1AW"
        if name.startswith(("future_semver_", "unknown_type_")):
            assert len(ref.unknown_slots) == 1


@pytest.mark.parametrize("case", RECOVERY, ids=lambda case: case["name"])
def test_field_recovery(decoder, case):
    _, probe = decoder
    actual, = probe("recovery", bytes.fromhex(case["stream_hex"]))
    assert actual == case["expected"]


@pytest.mark.parametrize("case", STREAMS, ids=lambda c: c["name"])
def test_stream_boundary(decoder, case):
    backend, probe = decoder
    raw = bytes.fromhex(case["stream_hex"])
    name = case["name"]
    if backend == "python":
        if name == "unknown_X":
            with pytest.raises(F.ScribeReject, match="must-understand"):
                F.decode(raw)
            return
        errors = []
        doc = F.decode(raw, report=errors)
        chunks = [(c.type, c.ops) for c in doc]
        warnings = doc.warnings
    else:
        doc = probe("doc", raw)
        if name == "unknown_X":
            # scribe_doc uses best effort. The editor admission ABI uses Policy::Reject.
            positive = next(c for c in STREAMS if c["name"] == "local_x")
            assert probe("admit", bytes.fromhex(positive["stream_hex"]))
            assert not probe("admit", raw)
            return
        chunks = [(c["type"], c.get("ops", [])) for c in doc["chunks"]]
        warnings = doc["warnings"]
        assert not doc["reject"]
    assert chunks[0][0] == "H"
    if name == "reserved_e0_v1":
        # #130 permits stopping at H or recovery at the independently CRC-checked final D.
        assert [kind for kind, ops in chunks] in (["H"], ["H", "D"])
        assert not any("skipped" in w.lower() and "0xe0" in w.lower() for w in warnings)
    else:
        assert chunks[-1][0] == "D" and chunks[-1][1][-1][0] == "NOP"
        if name in ("stream_v2", "private_ops"):
            assert any(op[0] == "NOP" for op in chunks[-2][1])
        if name == "libset_2":
            assert any("library" in w.lower() and "2" in w for w in warnings)


@pytest.mark.parametrize("name", RECORDS)
def test_nested_record_boundary(decoder, name):
    backend, probe = decoder
    raw, expected, positive = RECORDS[name]
    if backend == "python":
        doc = F.decode(raw)
        assert doc[-1].ops[-1][0] == "NOP"
        if name.startswith("form_"):
            decoded = forms.from_chunk(doc[1])
            assert decoded is not None and f" [lex #{name.split('_')[-1]}]CQ" in decoded.values.values()
            return
        record = (equip if doc[1].ext_id == 65 else lexicon).from_chunk(doc[1])
        if name.startswith("truncated"):
            assert record is None
        elif name.startswith("lex_sub_"):
            assert record is not None and lexicon.render(record) == f" [lex #{name.split('_')[-1]}]CQ"
        else:
            assert record is not None and record.items[-1]["text"] == "W1AW"
        return
    assert probe("doc", raw)["chunks"][-1]["ops"][-1][0] == "NOP"
    if not name.startswith("form_") and probe("view", positive)[0] == probe("view", BLANK)[0]:
        pytest.skip("the viewer skips this optional carrier even for the valid control")
    assert probe("view", positive)[0] != probe("view", BLANK)[0]
    if name.startswith("truncated"):
        assert probe("view", raw)[0] != probe("view", positive)[0]
    else:
        assert probe("view", raw)[0] == probe("view", expected)[0]


@pytest.mark.parametrize("name", DIM_CASES)
def test_dimension_boundary(decoder, name):
    backend, probe = decoder
    raw = DIM_CASES[name]
    if backend == "python":
        items = dims.decode_items(raw)
        if name.startswith("truncated"):
            assert all(item[0] == "STOP" for item in items)
        elif name == "param_future":
            param, = [item for item in items if item[0] == "PARAM"]
            assert (5, 1) in param[-1]
        else:
            assert [i[0] for i in items][-2:] == ["SETUP", "NOTE"]
            assert items[-1][1] == (0, 0, 0) and items[-1][4] == "W1AW"
        return
    moved = bytes.fromhex(probe("dim", raw))
    if name.startswith("truncated"):
        assert not moved
    elif name == "param_future":
        assert moved.startswith(bytes.fromhex("060101")) and moved.endswith(bytes.fromhex("0501"))
    else:
        # The editor may encode NOTE text literally or with STX1.
        setup, note = dims.decode_items(moved)
        assert setup == dims.decode_items(bytes.fromhex("000000"))[0]
        assert note == ("NOTE", (1, 1, 0), 0, 0, "W1AW", 0)


@pytest.mark.parametrize("raw, expected", OCCURRENCES)
def test_field_occurrences(decoder, raw, expected):
    _, probe = decoder
    card, = probe("recovery", document(67, raw))
    assert [(r["ordinal"], r["slot"], r.get("value", r.get("error"))) for r in card["rendered"]] == expected
    assert card["notices"] == ["some fields could not be read"]
    assert card["stopped_at"] is None


def test_truncated_standalone_carriers_keep_the_prefix():
    # A complete known entry, then a reserved entry whose length runs past its carrier.
    eq = equip.decode(bytes.fromhex("010002400857314157c00201"))
    assert eq.damaged and [item["text"] for item in eq.items] == ["W1AW"]
    text = lexicon.decode(bytes.fromhex("010002013b02aa"))
    assert text.damaged and lexicon.render(text) == "CQ"

def test_qso_table_keeps_complete_rows(decoder):
    _, probe = decoder
    raw, other = qso_prefix_card(b"W1AW"), qso_prefix_card(b"K2XYZ")
    card, = probe("recovery", raw)
    assert card["rendered"] == [{"ordinal": 0, "slot": 34, "error": "unreadable field"},
                                {"ordinal": 1, "slot": 1, "value": "W1AW"}]
    assert card["notices"] == ["some fields could not be read"] and card["stopped_at"] is None
    # Changing just the validated table row must change the displayed card.
    assert probe("view", raw)[0] != probe("view", other)[0]


def test_form_prefix_and_bounded_scalar(decoder):
    _, probe = decoder
    prefix = {"ordinal": 0, "slot": 4, "value": "W1AW"}
    bounded, = probe("recovery", FORM_BAD_TIME)
    assert bounded == {"rendered": [prefix, {"ordinal": 1, "slot": 6, "error": "unreadable field"},
                                     {"ordinal": 2, "slot": 7, "value": "W1AW"}],
                       "notices": ["some fields could not be read"], "stopped_at": None, "verification": "unverified"}
    broken, = probe("recovery", FORM_BROKEN)
    assert broken == {"rendered": [prefix], "notices": ["damaged card"],
                      "stopped_at": {"ordinal": 1, "slot": 127}, "verification": "unverified"}
