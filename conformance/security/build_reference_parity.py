"""Generate safe shared QA fixtures, not deployment or attack artifacts.

The reference entries and SHA-256 preimages are laid out independently of the
viewers; the standard library frames the chunks. The optional signature uses a
fixed public test key and only tests proposal presentation of fictional content.
"""
from binascii import crc_hqx
import hashlib
import json
from pathlib import Path
import sys

import zstandard

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


OUT = Path(__file__).with_name("reference-parity.json")
MAGIC = bytes.fromhex("89534352420d0a1a")
HEADER = bytes.fromhex("010001")
H = bytes.fromhex("4803201802")
D = bytes.fromhex("440a00100111003402040a08")


def uv(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    return bytes(out) + bytes([value])


def crc(span):
    return crc_hqx(span, 0xffff).to_bytes(2, "big")


def frame(span):
    return span + crc(span)


def chunk(tag, payload):
    return tag + uv(len(payload)) + payload


def identity(library_bytes, spans):
    return hashlib.sha256(b"SCRIBE-ID1\x01" + library_bytes + b"".join(spans)).hexdigest()


def valid(name, spans, entries=(), header=HEADER, libset=b"\x01", wrapper=b"", signer=False):
    digest = identity(libset, spans)
    return dict(name=name, hex=(wrapper + header + b"".join(map(frame, spans))).hex(),
                transfer_complete=True, digest=digest, id4=digest[:8], entries=list(entries),
                verify_test_signature=signer)


def denied(name, b, complete=True):
    return dict(name=name, hex=b.hex(), transfer_complete=complete, digest=None, id4=None,
                entries=[], verify_test_signature=False)


def make():
    rect = valid("plain_rectangle", [H,D])
    assert rect["digest"] == "1e47b3b2b95ee1beaa565456fbe6ffc1f616e84ccc91e27efaf157d6b072017f"
    alt = valid("nonminimal_library", [H,D], header=bytes.fromhex("01008100"), libset=b"\x81\x00")
    assert alt["digest"] != rect["digest"]
    parent = bytes.fromhex(rect["digest"])
    # p: reply with 4-byte target; proposal with 8-byte target, fictional origin
    # and field selector; a separate chunk carries annotate and a later proposal.
    one = chunk(b"p", b"\x00" + parent[:4] + b"\x7e" + parent[:8]
                + b"\x05N0SIM\x03\x06\x00\x01")
    two = chunk(b"p", b"\x40" + parent[:4] + b"\x68" + parent[:5])
    spans = [H,one,D,two]
    entries = [dict(relation=0, target=parent[:4].hex()),
               dict(relation=3, target=parent[:8].hex(), proposal=True),
               dict(relation=2, target=parent[:4].hex()),
               dict(relation=3, target=parent[:5].hex(), proposal=True)]
    packed_p = chunk(bytes([ord("p") | 128]),
                     b"\x01" + zstandard.ZstdCompressor(level=3).compress(one[2:]))
    received = HEADER + b"".join(map(frame, spans))
    key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    pub = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    # Legacy SIG: algorithm 1, plain tstr identity, length-tagged key and signature.
    sig = chunk(b"r", b"\xaa\x01\x0aN0SIM\x20" + pub + b"\x40" + key.sign(received))
    return [rect, valid("file_wrapper_same_identity", [H,D], wrapper=MAGIC), alt,
            valid("modified_advisory_same_identity", [H,D], header=b"\x01"+uv(8192)+b"\x01"),
            valid("multiple_entries_and_chunks", spans, entries),
            valid("compressed_first_ref_chunk", [H,packed_p,D,two], entries),
            valid("verified_test_signature_still_proposals", spans+[sig], entries, signer=True),
            valid("complete_unsupported_presentation", [H,chunk(b"Z",b"abc"),D]),
            denied("complete_prefix_reported_incomplete", received, False),
            denied("intact_qr_sequence_member", MAGIC + HEADER +
                   b"".join(map(frame, [chunk(b"q", b"\x01\x02\x11\x22"),H,D]))),
            denied("ordinary_truncated_transfer", received[:-1]),
            denied("ordinary_damaged_checksum", received[:-1]+bytes([received[-1]^1]))]


if __name__ == "__main__":
    output = json.dumps({"vectors": make()}, indent=2) + "\n"
    if "--write" in sys.argv:
        OUT.write_text(output)
    else:
        assert OUT.read_text() == output
        print("Reference parity fixture bytes reproducible.")
