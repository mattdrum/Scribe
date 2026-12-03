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

from scribe.format import FILE_MAGIC, ScribeReject, crc16, decode  # noqa: E402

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


def header(caps=0, libset=1, version=1) -> bytes:
    return bytes([version]) + varint(caps) + varint(libset)


def file_of(body: bytes) -> bytes:
    return FILE_MAGIC + body


def chunk_spans(data: bytes):
    """[(start, payload_start, payload_end, end)] of the chunks in a valid file-form vector."""
    p = len(FILE_MAGIC) + 1
    for _ in range(2):          # caps, libset
        while data[p] & 0x80:
            p += 1
        p += 1
    spans = []
    while p < len(data):
        s = p
        p += 1
        n = shift = 0
        while True:
            b = data[p]
            p += 1
            n |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                break
        spans.append((s, p, p + n, p + n + 2))
        p += n + 2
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
            "chunk_types": rle("".join(c.type for c in doc)),
            "undecodable": len(doc.undecodable),
            "notices": bool(doc.warnings or doc.undecodable),
        }
    return out


def ok(chunk_types, undecodable=0, notices=None, caps=None, form="file", version=1):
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

    v["bad_crc_drawing_chunk"] = (flip(sp[1][1] + 3), "one payload byte of the D chunk changed, CRC left alone: the chunk is skipped, the rest decodes",
                                  {"strict": {"outcome": "ok", "chunk_types": "H"}, "best_effort": {"outcome": "ok", "chunk_types": "H"}})
    v["bad_crc_header_chunk"] = (flip(sp[0][1] + 1), "one payload byte of the H chunk changed: that chunk is skipped, the D chunk still decodes",
                                 {"strict": {"outcome": "ok", "chunk_types": "D"}, "best_effort": {"outcome": "ok", "chunk_types": "D"}})
    v["bad_crc_stored"] = (base[:-1] + bytes([base[-1] ^ 0xFF]), "the CRC bytes of the last chunk are wrong",
                           {"strict": {"outcome": "ok", "chunk_types": "H"}, "best_effort": {"outcome": "ok", "chunk_types": "H"}})
    over = bytearray(base[:h_end])
    over += bytes([ord("D")]) + varint(5000) + b"\x01\x02\x03" + b"\x00\x00"
    v["bad_length_overrun"] = (bytes(over), "the second chunk claims 5000 payload bytes and the file ends first: parsing stops, the first chunk is kept",
                               {"strict": {"outcome": "ok", "chunk_types": "H"}, "best_effort": {"outcome": "ok", "chunk_types": "H"}})
    huge = bytearray(base[:h_end])
    huge += bytes([ord("D")]) + varint(2 ** 62) + b"\x00" * 8
    v["bad_length_huge_varint"] = (bytes(huge), "a chunk length of 2^62: refused without allocating, the first chunk is kept",
                                   {"strict": {"outcome": "ok", "chunk_types": "H"}, "best_effort": {"outcome": "ok", "chunk_types": "H"}})
    v["bad_length_varint_overflow"] = (file_of(header() + bytes([ord("D")]) + b"\xff" * 12 + b"\x01"),
                                       "a chunk length varint 13 bytes long",
                                       {"best_effort": {"outcome": "ok", "chunk_types": ""}})
    b = bytearray(base)
    b[3] = 0x00
    v["bad_magic"] = (bytes(b), "the file magic is damaged (a 7-bit transfer would do this)",
                      {"strict": {"outcome": "damaged"}, "best_effort": {"outcome": "damaged"}})
    v["empty"] = (b"", "zero bytes", {"strict": {"outcome": "damaged"}, "best_effort": {"outcome": "damaged"}})
    v["magic_only"] = (FILE_MAGIC, "magic and nothing else", {"strict": {"outcome": "damaged"}, "best_effort": {"outcome": "damaged"}})
    rect = base[len(FILE_MAGIC):]
    new_hdr = bytes([1]) + varint(1 << 30) + varint(1)
    body = bytearray(new_hdr + rect[3:])
    v["must_understand_cap_bit30"] = (file_of(bytes(body)), "capability bit 30 set: unknown and must-understand (SPEC 3.1.1)",
                                      {"strict": {"outcome": "reject"}, "best_effort": {"outcome": "ok", "chunk_types": "HD", "notices": True}})
    body = bytearray(bytes([1]) + varint(1 | (1 << 20)) + varint(1) + rect[3:])
    v["ignorable_cap_bit20"] = (file_of(bytes(body)), "capability bit 20 set: unknown but ignorable by position (SPEC 3.1.1)",
                                {"strict": {"outcome": "ok", "chunk_types": "HD"}, "best_effort": {"outcome": "ok", "chunk_types": "HD"}})
    extra = chunk("Q", b"hello")
    v["unknown_critical_chunk"] = (base + extra, "an unknown upper-case (must-understand) chunk type",
                                   {"strict": {"outcome": "reject"}, "best_effort": {"outcome": "ok"}})
    extra = chunk("z", b"hello")
    v["unknown_ancillary_chunk"] = (base + extra, "an unknown lower-case (ancillary) chunk type is skipped",
                                    {"strict": {"outcome": "ok"}, "best_effort": {"outcome": "ok"}})
    v["unknown_cmode"] = (base + chunk("D", bytes([9]) + b"abc", compressed=True), "compression mode 9 does not exist: the chunk is undecodable, the rest decodes",
                          {"best_effort": {"outcome": "ok", "chunk_types": "HD", "undecodable": 1}})
    import zstandard as zstd
    frame = zstd.ZstdCompressor(level=3).compress(bytes(64 << 20))
    v["zstd_bomb_64mib"] = (file_of(header() + chunk("D", bytes([1]) + frame, compressed=True)),
                            "a 2 KB chunk that inflates to 64 MiB: refused at the decompression cap (SPEC 21), never expanded",
                            {"strict": {"outcome": "ok", "chunk_types": "", "undecodable": 1}, "best_effort": {"outcome": "ok", "chunk_types": "", "undecodable": 1}})
    # an op array whose declared count is 2^60 with a valid CRC: must not allocate
    pl = bytes([0x15]) + varint(2 ** 60) + b"\x00" * 6        # op code 0x15 then a huge count
    v["oversize_count_in_payload"] = (file_of(header() + chunk("H", varint(100) + varint(100) + bytes([1])) + chunk("D", pl)),
                                      "a drawing op whose element count is 2^60, in a chunk with a valid CRC: no allocation, no crash",
                                      {"best_effort": {"outcome": "ok"}})
    many = chunk("D", b"\x00") * 20000
    v["too_many_chunks"] = (file_of(header() + chunk("H", varint(10) + varint(10) + bytes([1])) + many),
                            "20 000 one-byte D chunks: decoding stops at the chunk limit (16 384, SPEC 21); the first 16 384 are kept",
                            {"best_effort": {"outcome": "ok", "chunk_types": "HD*16383", "notices": True}})
    return v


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
    out["stream_header_cut"] = (FILE_MAGIC + b"\x01", "version byte only")
    return out


def check_expect(name, summary, expect):
    for key, want in expect.items():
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


def vectors():
    """-> {relative path: bytes}"""
    files = {}
    for name, src, want_png in VALID:
        data = (SAMPLES / src).read_bytes()
        d = f"valid/{name}"
        files[d + ".sbrd"] = data
        meta = {"source": f"scribe/samples/{src}", "description": f"valid: {src}", **summarize(data)}
        if want_png:
            files[d + ".png"] = render_png_bytes(data)
            meta["png"] = f"{name}.png"
        files[d + ".json"] = (json.dumps(meta, indent=1) + "\n").encode()
    for name, (data, desc, expect) in invalid_vectors().items():
        s = summarize(data)
        check_expect(name, s, expect)
        meta = {"description": desc, "expect": expect, **s}
        files[f"invalid/{name}.sbrd"] = data
        files[f"invalid/{name}.json"] = (json.dumps(meta, indent=1) + "\n").encode()
    for name, (data, desc) in truncated_vectors().items():
        s = summarize(data)
        assert s["best_effort"]["outcome"] in ("ok", "damaged"), name
        files[f"truncated/{name}.sbrd"] = data
        files[f"truncated/{name}.json"] = (json.dumps({"description": desc, **s}, indent=1) + "\n").encode()
    return files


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
        on_disk = {str(p.relative_to(HERE)) for d in ("valid", "invalid", "truncated") for p in (HERE / d).glob("*") if p.is_file()}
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
