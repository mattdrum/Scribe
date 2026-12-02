"""SCRIBE PARTS: transport for lossy, small-MTU packet links (Meshtastic, MeshCore, APRS, AX.25, QR sequences).

    from scribe.transport import Sender, Receiver
    s = Sender(stream_bytes, mtu="meshtastic", repair="25%")
    for pkt in s.initial_packets(): radio.send(pkt)
    r = Receiver(); events = r.feed(pkt, now)       # 'complete' event carries the message
Spec: TRANSPORT_SPEC.md. Depends only on scribe.format (framing/CRC) for chunk-aware features.
"""
from .sender import Sender, auto_repair, parse_repair  # noqa: F401
from .receiver import Receiver, Event  # noqa: F401
from .presets import PRESETS, LORA, lora_toa, resolve_mtu  # noqa: F401
from .progressive import salvage, salvage_slot, render_partial  # noqa: F401
