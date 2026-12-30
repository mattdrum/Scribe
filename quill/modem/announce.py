"""Draft HF250 ID information record. Receiving a record has no station-control effects."""

import re
from zlib import crc32

LENGTHS = (64, 80)
TAG = 0x41
DEFAULT = "QUILL INFO GITHUB.COM/MATTDRUM/SCRIBE"
# Uppercase, printable, unambiguous International Morse characters. No control escapes.
NOTICE = re.compile(r"[A-Z0-9.,/?=:+@'()!-]+(?: [A-Z0-9.,/?=:+@'()!-]+)*")
CALL = re.compile(r"(?=[A-Z0-9/]*[0-9])(?=[A-Z0-9/]*[A-Z])[A-Z0-9]+(?:/[A-Z0-9]+)*")


def line(call, text=DEFAULT):
    if len(call) > 12 or not CALL.fullmatch(call):
        raise ValueError("invalid ID callsign")
    if not 1 <= len(text) <= 48 or not NOTICE.fullmatch(text):
        raise ValueError(
            "use 1–48 uppercase Morse-compatible ASCII characters with single spaces"
        )
    return f"DE {call} {text}"


def pack(call, text=DEFAULT):
    body = line(call, text).encode("ascii")
    used = 2 + len(body) + 4
    wire = next(n for n in LENGTHS if used <= n)
    data = bytes([TAG, len(body)]) + body
    return data + crc32(data).to_bytes(4, "big") + bytes(wire - used)


def unpack(packet):
    if len(packet) not in LENGTHS or packet[0] != TAG:
        raise ValueError("unsupported ID information record")
    end = 2 + packet[1]
    if (
        end + 4 > len(packet)
        or any(packet[end + 4 :])
        or (len(packet) == 80 and end + 4 <= 64)
    ):
        raise ValueError("noncanonical ID information length")
    if packet[end : end + 4] != crc32(packet[:end]).to_bytes(4, "big"):
        raise ValueError("ID information checksum")
    try:
        prefix, call, text = packet[2:end].decode("ascii").split(" ", 2)
    except (UnicodeError, ValueError) as exc:
        raise ValueError("invalid ID information text") from exc
    if prefix != "DE" or line(call, text).encode() != packet[2:end]:
        raise ValueError("invalid ID information prefix")
    return call, line(call, text)
