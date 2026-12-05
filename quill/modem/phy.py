"""Single-channel HF TX/RX using the QUILL reference PHY and explicit DATA."""
from dataclasses import dataclass
from pathlib import Path
import sys

# The reference PHY is a script tree with sibling imports.
_CHANNEL = Path(__file__).resolve().parents[1] / "research" / "channel"
sys.path.insert(0, str(_CHANNEL))
from flutter import FS, WIRE, encode, normal_burst
from heartbeat_rx import decode_information
from transport import CHUNK, CRC, DATA, Inbox, checked, fragments

RATE = int(FS)


@dataclass(frozen=True)
class FrameResult:
    status: str
    onset: int | None
    payload: bytes | None


def render(payload: bytes):
    if len(payload) > CHUNK:
        raise ValueError(f"M1 accepts one DATA fragment, up to {CHUNK} bytes")
    packet, = fragments(payload, (1, 1, 1))
    return normal_burst(encode(packet, WIRE), WIRE)


def decode_frame(samples, first_tick: int) -> FrameResult:
    raw, start, status = decode_information(samples, (WIRE,))
    onset = None if start is None else int(first_tick + start)
    if raw is None:
        return FrameResult(status, onset, None)

    return accept_explicit(raw, onset)


def accept_explicit(raw, onset):
    """Validate and deliver an M1 explicit fragment after the common PHY."""
    _, _, _, _, _, index, count, length, _ = DATA.unpack_from(raw)
    if index or count != 1 or length > CHUNK:
        return FrameResult("invalid_fragment", onset, None)
    end = DATA.size + length + CRC.size
    if any(raw[end:]):
        return FrameResult("invalid_padding", onset, None)
    packet = raw[:end]
    try:
        checked(packet)
    except ValueError:
        return FrameResult("frame_crc_rejected", onset, None)
    try:
        _, body = Inbox().accept(packet)
    except ValueError:
        return FrameResult("object_rejected", onset, None)
    return FrameResult("delivered", onset, body)
