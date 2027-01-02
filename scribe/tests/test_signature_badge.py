from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from scribe import format as F, records


def test_signature_badges():
    demo = Path(__file__).resolve().parents[2] / "docs/media/readme-v2/signed.sbrd"
    signed = demo.read_bytes().removeprefix(F.FILE_MAGIC)
    r = F.R(signed)
    F.read_header(r, F.Doc(), policy="best-effort")
    while r.more():
        start = r.p
        r.u8()
        r.raw(r.u())
        r.raw(2)
    prefix = signed[:start]

    def wire(chunk):
        doc = F.Doc([chunk])
        doc.grammar = 2
        return F.encode(doc, header=False)

    def frame(*ops):
        return prefix + wire(F.Chunk("r", ops=list(ops)))

    assert records.verify_document(prefix) is None
    assert records.verify_document(signed)["status"] == "demo_key"
    op = F.decode(signed)[-1].ops[0]
    renamed = (*op[:2], "W1AW", *op[3:])
    assert records.verify_document(frame(renamed))["status"] == "demo_key"
    key = Ed25519PrivateKey.generate()
    fresh = records.sign_stream(prefix, key, "W1AW", True)
    pins = {" w1aw ": fresh[3]}
    assert records.verify_document(frame(fresh))["status"] == "unknown_key"
    assert records.verify_document(frame(fresh), pins)["verified"]
    assert records.verify_document(frame(fresh), {"W1AW": op[3]})["status"] == "key_mismatch"
    unknown = F._frame("?", b"")
    with_unknown = prefix + unknown
    closing = records.sign_stream(with_unknown, key, "W1AW", True)
    assert records.verify_document(with_unknown + wire(F.Chunk("r", ops=[closing])), pins)["verified"]
    assert records.verify_document(frame(fresh) + unknown, pins)["status"] == "partial"

    raw = F.R(wire(F.Chunk("r", ops=[fresh])))
    assert raw.u8() == ord("r")
    compressed = F._zstd_comp(raw.raw(raw.u()))
    for suffix in (b"", b"trailing", F._zstd_comp(b"second frame")):
        chunk = F._frame(chr(ord("r") | F.CHUNK_COMP_FLAG), b"\x01" + compressed + suffix)
        verdict = records.verify_document(prefix + chunk, pins)
        if suffix:
            assert verdict is None or not (verdict["intact"] or verdict["verified"])
        else:
            assert verdict["verified"]
    compact = (*fresh[:3], records.key_id(fresh[3]), fresh[4])
    assert records.verify_document(frame(compact), pins)["verified"]
    assert records.verify_document(frame(compact))["status"] == "invalid"
    assert records.verify_document(frame(compact), {"W1AW": op[3]})["status"] == "key_mismatch"
    assert records.verify_document(frame((*fresh[:4], bytes(64))), pins)["status"] == "invalid"
    for partial in (frame(fresh) + wire(F.Chunk("D")),
                    frame(fresh, ("WPT", 1, 2, 3, None, None, 0, "point", ""))):
        verdict = records.verify_document(partial, pins)
        assert verdict["status"] == "partial"
        assert not any(verdict[k] for k in ("verified", "intact", "full_coverage"))
    first = frame(fresh, ("WPT", 1, 2, 3, None, None, 0, "point", ""))
    closing = records.sign_stream(first, Ed25519PrivateKey.generate(), "W2ABC", True)
    assert records.verify_document(first + wire(F.Chunk("r", ops=[closing])))["intact"]
    bad_alg = (fresh[0], 2, *fresh[2:])
    assert records.verify_document(frame(bad_alg, fresh), pins)["status"] == "invalid"
