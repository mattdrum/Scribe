"""Independent SCRIBE-ID1 research oracle: byte-01, standard library only."""
from binascii import crc_hqx
import hashlib
import json
from pathlib import Path


def frame_digest(raw, *, transfer_complete=True):
    """Independent byte-01 framing/CRC oracle; never re-encode libset or its list."""
    if not transfer_complete:
        return None
    magic = b"\x89SCRB\x0d\x0a\x1a"
    if raw.startswith(magic):
        raw = raw[len(magic):]
    if not raw or raw[0] != 1:
        return None
    pos = 1

    def uleb():
        # Research oracle bound for these vectors, not a production width policy.
        nonlocal pos
        value = 0
        for shift in range(0, 70, 7):
            if pos == len(raw):
                raise ValueError("short varint")
            b = raw[pos]
            pos += 1
            if shift == 63 and b > 1:
                raise ValueError("ULEB128 exceeds u64")
            value |= (b & 127) << shift
            if b < 128:
                return value
        raise ValueError("varint exceeds oracle bound")

    try:
        uleb()  # caps are excluded
        library_start = pos
        libset = uleb()
        if libset == 0:
            count = uleb()
            if count > (len(raw) - pos) // 4:
                return None
            for _ in range(count):
                uleb()  # library id
                uleb()  # library version
                if len(raw) - pos < 2:
                    return None
                pos += 2  # unchanged carried hint
        digest = hashlib.sha256(b"SCRIBE-ID1" + raw[:1] + raw[library_start:pos])
        while pos < len(raw):
            start = pos
            pos += 1  # carried type octet (including compression flag)
            size = uleb()
            if size > len(raw) - pos - 2:
                return None
            pos += size
            carried = raw[start:pos]
            if crc_hqx(carried, 0xffff) != int.from_bytes(raw[pos:pos + 2], "big"):
                return None
            digest.update(carried)  # original type, length varint and payload
            pos += 2
        return digest.hexdigest()
    except ValueError:
        return None


def identity_known_answers():
    """Check a literal preimage table and fixed digests before any decoder comparison."""
    table = json.loads(Path(__file__).with_name("identity-kat.json").read_text())
    observed = {}
    for row in table["vectors"]:
        carried = bytes.fromhex(row["stream_hex"])
        literal = b"SCRIBE-ID1" + bytes.fromhex(row["preimage_suffix_hex"])
        assert hashlib.sha256(literal).hexdigest() == row["sha256"], row["name"]
        assert frame_digest(carried) == row["sha256"], row["name"]
        assert frame_digest(bytes.fromhex("89534352420d0a1a") + carried) == row["sha256"]
        assert frame_digest(carried, transfer_complete=False) is None
        assert frame_digest(carried[:-1]) is None
        observed[row["name"]] = row["sha256"]
    assert observed["default_minimal"] != observed["default_nonminimal_libset"]
    assert observed["default_minimal"] == observed["default_nonminimal_caps"]
    assert observed["explicit_minimal"] != observed["explicit_nonminimal_fields"]
    return len(observed)



if __name__ == "__main__":
    print(f"Independent identity known answers passed: {identity_known_answers()}.")
