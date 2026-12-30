#!/usr/bin/env python3
"""Build and check the SCRIBE conformance vectors.

    python conformance/build.py            # regenerate vectors and expected results
    python conformance/build.py --check    # fail if anything on disk differs (CI)

Layout (see README.md):  conformance/{valid,invalid,truncated}/NAME.sbrd  +  NAME.json  [+ NAME.png]

Every decoder (Python reference, Rust core) must reproduce NAME.json from NAME.sbrd. The invalid
vectors carry a hand-written `expect` block that the Python decoder is asserted against while building,
so the expected results are the specification's, not a copy of whatever the code does.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import format as F  # noqa: E402
from scribe.format import FILE_MAGIC, R, ScribeReject, crc16, decode  # noqa: E402
from scribe.transport import chunkmap  # noqa: E402

SAMPLES = ROOT / "scribe" / "samples"

# Valid vectors: (name, source file under scribe/samples, expected PNG too?)
VALID = [
    ("qsl", "qsl.sbrd", True),
    ("diagram", "diagram.sbrd", True),
    ("ics213", "ics213.sbrd", True),
    ("map", "map.sbrd", True),
    ("chart", "p2/chart.sbrd", True),
    ("schematic", "p2/schematic.sbrd", True),
    ("tree3d_anim", "p2/tree3d.sbrd", True),
    ("signed_qsl", "p2/qsl_signed.sbrd", False),
    ("template", "qsl_template.sbrd", False),
    ("fields_only", "qsl_fields.sbrd", False),
    ("multipage", "p2/multipage.sbrd", False),
    ("orbit", "p2/orbit.sbrd", False),
    ("library_mismatch", "p2/lib_mismatch.sbrd", False),
    ("unknown_extension_op", "p2/ext_demo.sbrd", False),
]


def varint(v: int) -> bytes:
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        out.append(b | 0x80 if v else b)
        if not v:
            return bytes(out)


def chunk(t: str, payload: bytes, compressed=False) -> bytes:
    c = bytes([ord(t) | (0x80 if compressed else 0)]) + varint(len(payload)) + payload
    return c + crc16(c).to_bytes(2, "big")


def header(w=100, h=100, caps=0) -> bytes:
    """A 0.2 stream header: grammar 2 with a canvas (w x h, background slot 1, no palette ops) and its CRC."""
    head = bytes([0x42]) + varint(caps) + varint(w) + varint(h) + varint(1) + varint(0)
    return head + crc16(head).to_bytes(2, "big")


def card(*passes, canvas_ops=(), w=100, h=100) -> bytes:
    """A 0.2 file made natively from op lists: one D chunk per list (pass zero, then later passes)."""
    doc = F.Doc()
    doc.grammar = 2
    doc.canvas = dict(w=w, h=h, bg=1, ops=list(canvas_ops))
    for i, ops in enumerate(passes):
        doc.append(F.Chunk("D", ops=list(ops), pass_=i))
    return F.encode(doc, file=True)


def with_caps(data: bytes, caps: int) -> bytes:
    """The same 0.2 file with another capability word in its header (header CRC recomputed)."""
    first = chunk_spans(data)[0][0]
    head = data[len(FILE_MAGIC):first - 2]
    assert head[1] < 0x80, "single-byte caps expected"
    head = head[:1] + varint(caps) + head[2:]
    return FILE_MAGIC + head + crc16(head).to_bytes(2, "big") + data[first:]


def file_of(body: bytes) -> bytes:
    return FILE_MAGIC + body


def chunk_spans(data: bytes):
    """[(start, payload_start, payload_end, end)] of the chunks in a valid file-form vector."""
    offset = len(FILE_MAGIC)
    stream = memoryview(data)[offset:]
    header = chunkmap.header_len(stream)
    if header is None:
        raise ValueError("invalid stream header")
    r = R(data, pos=offset + header)
    crc_width = 2 if chunkmap.has_crc(stream) else 0
    spans = []
    while r.more():
        start = r.p
        r.u8()
        size = r.u()
        payload = r.p
        r.raw(size)
        end = r.p
        r.raw(crc_width)
        spans.append((start, payload, end, r.p))
    return spans


def rle(s: str) -> str:
    """Runs of four or more of one letter are written X*n, so a 16 384-chunk stream stays readable."""
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(f"{s[i]}*{j - i}" if j - i >= 4 else s[i:j])
        i = j
    return "".join(out)


def summarize(data: bytes) -> dict:
    """The decoder-neutral summary every implementation must produce."""
    out = {}
    for key, policy in (("strict", "reject"), ("best_effort", "best-effort")):
        try:
            doc = decode(data, policy=policy)
        except ScribeReject:
            out[key] = {"outcome": "reject"}
            continue
        except ValueError:
            out[key] = {"outcome": "damaged"}
            continue
        out[key] = {
            "outcome": "ok",
            "form": doc.form,
            "version": doc.version,
            "caps": doc.caps,
            # Unknown lower-case chunks are skipped by the reference (SPEC 3.2) and left out of the
            # summary, as the Rust runner does; 0.2 keeps them as placeholders, so filter them here.
            "chunk_types": rle("".join(c.type for c in doc if not (c.type.islower() and c.type not in ("u", "r", "x", "p")))),
            "undecodable": len(doc.undecodable),
            "notices": bool(doc.warnings or doc.undecodable),
        }
    return out


def ok(chunk_types, undecodable=0, notices=None, caps=None, form="file", version=2):
    d = {"outcome": "ok", "form": form, "version": version, "chunk_types": chunk_types, "undecodable": undecodable}
    if caps is not None:
        d["caps"] = caps
    if notices is not None:
        d["notices"] = notices
    return d


def invalid_vectors():
    """name -> (bytes, description, expect). `expect` lists only what the specification fixes; the
    rest of the summary is whatever the reference decoder produces and the others must match."""
    base = (SAMPLES / "qsl.sbrd").read_bytes()
    sp = chunk_spans(base)
    h_end = sp[0][3]
    v = {}

    def flip(i):
        b = bytearray(base)
        b[i] ^= 0x55
        return bytes(b)

    def both(**kw):
        return {"strict": {"outcome": "ok", **kw}, "best_effort": {"outcome": "ok", **kw}}

    v["bad_crc_drawing_chunk"] = (flip(sp[0][1] + 3), "one payload byte of the D chunk changed, CRC left alone: the chunk is skipped, the stream header still decodes",
                                  both(chunk_types=""))
    v["bad_crc_header"] = (flip(len(FILE_MAGIC) + 4), "one byte of the stream header (canvas) changed, header CRC left alone: the decoder keeps the chunks and "
                           "says the header is damaged (SPEC 3.1)",
                           both(chunk_types="D", notices=True))
    v["bad_crc_stored"] = (base[:-1] + bytes([base[-1] ^ 0xFF]), "the CRC bytes of the last chunk are wrong",
                           both(chunk_types=""))
    over = bytearray(base)
    over += bytes([ord("D")]) + varint(5000) + b"\x01\x02\x03" + b"\x00\x00"
    v["bad_length_overrun"] = (bytes(over), "a second chunk claims 5000 payload bytes and the file ends first: parsing stops, the first chunk is kept",
                               both(chunk_types="D"))
    huge = bytearray(base)
    huge += bytes([ord("D")]) + varint(2 ** 62) + b"\x00" * 8
    v["bad_length_huge_varint"] = (bytes(huge), "a chunk length of 2^62: refused without allocating, the first chunk is kept",
                                   both(chunk_types="D"))
    v["bad_length_varint_overflow"] = (file_of(header() + bytes([ord("D")]) + b"\xff" * 12 + b"\x01"),
                                       "a chunk length varint 13 bytes long",
                                       {"best_effort": {"outcome": "ok", "chunk_types": ""}})
    b = bytearray(base)
    b[3] = 0x00
    v["bad_magic"] = (bytes(b), "the file magic is damaged (a 7-bit transfer would do this)",
                      {"strict": {"outcome": "damaged"}, "best_effort": {"outcome": "damaged"}})
    v["empty"] = (b"", "zero bytes", {"strict": {"outcome": "damaged"}, "best_effort": {"outcome": "damaged"}})
    v["magic_only"] = (FILE_MAGIC, "magic and nothing else", {"strict": {"outcome": "damaged"}, "best_effort": {"outcome": "damaged"}})
    v["must_understand_cap_bit30"] = (with_caps(base, 1 << 30), "capability bit 30 set: unknown and must-understand (SPEC 3.1.1)",
                                      {"strict": {"outcome": "reject"}, "best_effort": {"outcome": "ok", "chunk_types": "D", "notices": True}})
    v["ignorable_cap_bit20"] = (with_caps(base, 1 | (1 << 20)), "capability bit 20 set: unknown but ignorable by position (SPEC 3.1.1)",
                                both(chunk_types="D"))
    v["unknown_critical_chunk"] = (base + chunk("Q", b"hello"), "an unknown upper-case (must-understand) chunk type",
                                   {"strict": {"outcome": "reject"}, "best_effort": {"outcome": "ok"}})
    v["unknown_ancillary_chunk"] = (base + chunk("z", b"hello"), "an unknown lower-case (ancillary) chunk type is skipped",
                                    {"strict": {"outcome": "ok"}, "best_effort": {"outcome": "ok"}})
    v["unknown_cmode"] = (base + chunk("D", bytes([9]) + b"abc", compressed=True), "compression mode 9 does not exist: the chunk is undecodable, the rest decodes",
                          {"best_effort": {"outcome": "ok", "chunk_types": "D", "undecodable": 1}})
    import zstandard as zstd
    frame = zstd.ZstdCompressor(level=3).compress(bytes(64 << 20))
    v["zstd_bomb_64mib"] = (file_of(header() + chunk("D", bytes([1]) + frame, compressed=True)),
                            "a 2 KB chunk that inflates to 64 MiB: refused at the decompression cap (SPEC 21), never expanded",
                            both(chunk_types="", undecodable=1))
    # an op array whose declared count is 2^60 with a valid CRC: must not allocate
    pl = bytes([0x42]) + varint(2 ** 60) + b"\x00" * 6        # P_LINES then a huge point count
    v["oversize_count_in_payload"] = (file_of(header() + chunk("D", pl)),
                                      "a drawing op whose element count is 2^60, in a chunk with a valid CRC: no allocation, no crash",
                                      {"best_effort": {"outcome": "ok"}})
    many = chunk("D", b"") * 20000
    v["too_many_chunks"] = (file_of(header() + many),
                            "20 000 empty D chunks: decoding stops at the chunk limit (16 384, SPEC 21); the first 16 384 are kept",
                            {"best_effort": {"outcome": "ok", "chunk_types": "D*16384", "notices": True}})
    # SPEC 21 stream-wide inflate budget: 40 ancillary chunks of about 20 bytes, each inflating to exactly the
    # 64 KiB per-chunk floor. Per chunk that is allowed; together they would be 2.5 MiB from 1 KB. The budget is
    # max(1 MiB, 64 x stream length) = 1 MiB, so 16 chunks inflate and the other 24 are undecodable.
    small = zstd.ZstdCompressor(level=19).compress(bytes(64 * 1024))
    bombs = chunk("z", bytes([1]) + small, compressed=True) * 40
    v["zstd_stream_budget"] = (file_of(header() + bombs),
                               "40 small chunks that each inflate to 64 KiB: the stream-wide budget "
                               "max(1 MiB, 64 x stream length) stops after 16 (SPEC 21)",
                               both(chunk_types="", undecodable=24, notices=True))
    v["nesting_at_limit"] = (card(nested_repeat(31)),
                             "31 REPEAT bodies inside a D chunk: 32 op lists deep, the most SPEC 21 allows; it decodes",
                             both(chunk_types="D", undecodable=0))
    v["nesting_too_deep"] = (card(nested_repeat(32), [("RECT", (0, 0), 1, 1)]),
                             "32 REPEAT bodies inside a D chunk: one level past the SPEC 21 limit. Only that chunk is "
                             "undecodable; the chunk after it still decodes",
                             both(chunk_types="D", undecodable=1, notices=True))
    # Render limits (SPEC 21). The stream is valid; the renderer must stop with its safety-limit notice instead of
    # recursing until the stack overflows or running for hours.
    v["render_symbol_recursion"] = (card([("SYMDEF", 300, [("USE", 300, (0, 0), 16)]), ("USE", 300, (0, 0), 16)]),
                                    "a symbol whose body uses itself: decodes, and the renderer stops at the call depth "
                                    "limit (32) with a notice",
                                    {"best_effort": {"outcome": "ok", "chunk_types": "D"}, "render": {"limit_notice": True}})
    v["render_pattern_self_reference"] = (card([("FILL", 21), ("RECT", (0, 0), 50, 50)],
                                               canvas_ops=[("PATTERN", 20, 8, 8, [("FILL", 21), ("RECT", (0, 0), 8, 8)])]),
                                          "a PATTERN tile filled with its own pattern: the tile interpreters share the "
                                          "render's depth and step budgets, so this stops with a notice",
                                          {"best_effort": {"outcome": "ok", "chunk_types": "D"}, "render": {"limit_notice": True}})
    v["render_repeat_fanout"] = (card(fanout(4)),
                                 "four nested REPEATs of 1000: 10^12 rectangles from 30 bytes. The renderer stops at its "
                                 "drawing-command limit (100 000) with a notice",
                                 {"best_effort": {"outcome": "ok", "chunk_types": "D"}, "render": {"limit_notice": True}})
    # Implementation-only budget check (no wire change): a REPEAT whose whole expansion cannot fit in the
    # remaining step budget is refused before it runs, so the notice comes back at once. Cards from Steward's
    # report; the Rust and Python timing tests hold them to a fast refusal.
    v["render_repeat_budget_56b"] = (card(fanout(4)),
                                     "four nested REPEATs of 1000 around one RECT. The step budget is checked before "
                                     "the REPEAT runs, so it is refused at once with the safety-limit notice",
                                     {"best_effort": {"outcome": "ok", "chunk_types": "D"}, "render": {"limit_notice": True}})
    v["render_repeat_budget_42b"] = (card(fanout(3)),
                                     "three nested REPEATs of 1000 around one RECT. The step budget is checked before "
                                     "the REPEAT runs, so it is refused at once with the safety-limit notice",
                                     {"best_effort": {"outcome": "ok", "chunk_types": "D"}, "render": {"limit_notice": True}})
    return v


def nested_repeat(levels: int, count: int = 1) -> list:
    """Ops: REPEAT(count) nested this many levels deep around one RECT."""
    body = [("RECT", (0, 0), 1, 1)]
    for _ in range(levels):
        body = [("REPEAT", count, 0, 0, 0, body)]
    return body


def fanout(levels: int) -> list:
    return nested_repeat(levels, 1000)


def truncated_vectors():
    out = {}
    for name, src in (("qsl", "qsl.sbrd"), ("map", "map.sbrd"), ("schematic", "p2/schematic.sbrd")):
        data = (SAMPLES / src).read_bytes()
        sp = chunk_spans(data)
        cuts = {
            "header_only": sp[0][0],
            "inside_first_chunk": (sp[0][1] + sp[0][2]) // 2,
            "inside_crc": sp[0][3] - 1,
            "after_first_chunk": sp[0][3],
            "inside_last_chunk": (sp[-1][1] + sp[-1][2]) // 2,
            "one_byte_short": len(data) - 1,
        }
        for label, at in cuts.items():
            out[f"{name}_{label}"] = (data[:at], f"{src} cut at byte {at} of {len(data)}")
    out["magic_cut_in_half"] = (FILE_MAGIC[:4], "the 8-byte magic cut after 4 bytes")
    out["stream_header_cut"] = (FILE_MAGIC + b"\x42", "grammar byte only")
    return out


LIMIT_NOTE = "safety limit"


def render_limited(data: bytes) -> bool:
    """True when the reference renderer stops at a SPEC 21 render limit and says so."""
    from scribe.render import render_png
    info = {}
    render_png(decode(data, policy="best-effort"), info=info)
    return any(LIMIT_NOTE in n for n in list(info.get("incomplete", ())) + list(info.get("notices", ())))


def check_expect(name, summary, expect):
    for key, want in expect.items():
        if key == "render":
            continue
        got = summary[key]
        for field, val in want.items():
            assert got.get(field) == val, f"{name}: {key}.{field} = {got.get(field)!r}, specification says {val!r}"


def render_png_bytes(data: bytes) -> bytes | None:
    import io
    from scribe.render import render_png, surface_to_pil
    doc = decode(data, policy="best-effort")
    im = surface_to_pil(render_png(doc))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def valid_vectors(*, pictures=True):
    """Sample aliases and their decoder summaries."""
    files = {}
    for name, src, want_png in VALID:
        data = (SAMPLES / src).read_bytes()
        d = f"valid/{name}"
        files[d + ".sbrd"] = data
        meta = {"source": f"scribe/samples/{src}", "description": f"valid: {src}", **summarize(data)}
        if want_png:
            if pictures:
                files[d + ".png"] = render_png_bytes(data)
            meta["png"] = f"{name}.png"
        files[d + ".json"] = (json.dumps(meta, indent=1) + "\n").encode()
    return files


def vectors():
    """-> {relative path: bytes}"""
    files = valid_vectors()
    for name, (data, desc, expect) in invalid_vectors().items():
        s = summarize(data)
        check_expect(name, s, expect)
        meta = {"description": desc, "expect": expect, **s}
        if "render" in expect:
            assert render_limited(data) == expect["render"]["limit_notice"], f"{name}: render limit notice"
            meta["render"] = expect["render"]
        files[f"invalid/{name}.sbrd"] = data
        files[f"invalid/{name}.json"] = (json.dumps(meta, indent=1) + "\n").encode()
    for name, (data, desc) in truncated_vectors().items():
        s = summarize(data)
        assert s["best_effort"]["outcome"] in ("ok", "damaged"), name
        files[f"truncated/{name}.sbrd"] = data
        files[f"truncated/{name}.json"] = (json.dumps({"description": desc, **s}, indent=1) + "\n").encode()
    files["SHA256SUMS"] = sha256sums(files)
    return files


def sha256sums(files: dict) -> bytes:
    """`sha256sum -c` format, for the reproducible baseline (BASELINE.md). The PNGs are left out: they are
    compared with a tolerance because cairo builds anti-alias differently, so their bytes are not fixed."""
    import hashlib
    lines = [f"{hashlib.sha256(data).hexdigest()}  {rel}" for rel, data in sorted(files.items()) if not rel.endswith(".png")]
    return ("\n".join(lines) + "\n").encode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files = vectors()
    bad = []
    for rel, data in sorted(files.items()):
        p = HERE / rel
        if a.check:
            # PNGs are checked by the runner with a tolerance; byte equality is only for the rest
            if rel.endswith(".png"):
                if not p.exists():
                    bad.append(rel)
            elif not p.exists() or p.read_bytes() != data:
                bad.append(rel)
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
    if a.check:
        on_disk = {p.relative_to(HERE).as_posix() for d in ("valid", "invalid", "truncated") for p in (HERE / d).glob("*") if p.is_file()}
        bad += sorted(on_disk - set(files))
        if bad:
            print("conformance vectors out of date:", *bad[:10], sep="\n  ")
            sys.exit(1)
        print(f"{len(files)} conformance files match")
    else:
        n = sum(1 for r in files if r.endswith(".sbrd"))
        print(f"wrote {n} vectors ({len(files)} files)")


if __name__ == "__main__":
    main()
