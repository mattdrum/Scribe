"""LBOX: parametric label boxes (docs/adr/proposed-label-box.md).

Numbering (0.2 plan, decided Q6):
  * XOP extension id 70 carries LBOX in the alpha grammar. Every decoder skips an unknown XOP by length.
  * Native 0xD1 is the 0.2 code, in the skippable block 0xB0-0xDF (`code u len body`). In the alpha
    grammar 0xD1 is IMAGE, so the native form is only recorded here, not emitted or decoded.
  * Advisory capability bit 2^20, unset by default.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

EXT_ID = 70
NATIVE_02 = 0xD1
CAPABILITY_BIT = 1 << 20

SHAPES = {"none": 0, "rect": 1, "rounded": 2, "pill": 3, "ellipse": 4, "circle": 5, "tag": 6}
POINTERS = {None: 0, "none": 0, "tail": 1, "leader": 2, "elbow": 3}
ANCHORS = {"auto": 0, "c": 1, "e": 2, "ne": 3, "n": 4, "nw": 5, "w": 6, "sw": 7, "s": 8, "se": 9}
LIMIT = 32767


@dataclass(frozen=True)
class LBox:
    shape: int = 0
    ink: bool = False
    once: int | None = None
    pointer: int = 0
    target: tuple[int, int] | None = None
    pad: tuple[int, int] | None = None       # tenths of text size, (across, down)
    radius: int | None = None
    minw: int | None = None
    icon: int | None = None                  # (symbol id << 1) | trailing
    anchor: int = 0
    offset: tuple[int, int] | None = None
    nosym: bool = False
    inkpaint: int | None = None

    @property
    def active(self) -> bool:
        return self.shape != 0


def _name(table, v, default=0):
    if v is None:
        return default
    return table[v] if isinstance(v, str) else v


def encode(shape="pill", ink=False, once=None, pointer=None, target=None, pad=None, radius=None,
           minw=None, icon=None, icon_trailing=False, anchor="auto", offset=None, nosym=False,
           inkpaint=None) -> bytes:
    """LBOX payload (without the XOP envelope)."""
    from .format import W
    w = W()
    shape = _name(SHAPES, shape)
    pointer = _name(POINTERS, pointer)
    anchor = _name(ANCHORS, anchor)
    if not 0 <= shape <= 15 or not 0 <= pointer <= 3 or not 0 <= anchor <= 15:
        raise ValueError("LBOX field out of range")
    if once is not None and not 1 <= once <= 16:
        raise ValueError("LBOX once must be 1..16")
    head = shape | (16 if ink else 0)
    opts = pointer
    opts2 = anchor
    tail = W()
    if once is not None:
        head |= 32
        tail.u(once)
    if target is not None:
        opts |= 4
    if pad is not None:
        if not (0 <= pad[0] <= 15 and 0 <= pad[1] <= 15):
            raise ValueError("LBOX pad nibbles are 0..15")
        opts |= 8
    if radius is not None:
        opts |= 16
    if minw is not None:
        opts |= 32
    if icon is not None:
        opts |= 64
    if offset is not None:
        opts2 |= 16
    if nosym:
        opts2 |= 32
    if inkpaint is not None:
        opts2 |= 64
    if opts2:
        opts |= 128
    if opts:
        head |= 64
    if pad is not None:
        tail.u8((pad[0] << 4) | pad[1])
    if radius is not None:
        tail.u(radius)
    if minw is not None:
        tail.u(minw)
    if icon is not None:
        tail.u((icon << 1) | (1 if icon_trailing else 0))
    if target is not None:
        tail.s(target[0]); tail.s(target[1])
    if offset is not None:
        tail.s(offset[0]); tail.s(offset[1])
    if inkpaint is not None:
        tail.u(inkpaint)
    w.u8(head)
    if head & 64:
        w.u8(opts)
        if opts & 128:
            w.u8(opts2)
    w.raw(bytes(tail.b))
    return bytes(w.b)


def decode(data) -> LBox | None:
    """Parse an LBOX payload. None means the op is ignored whole (truncated known fields, n out of 1..16).
    Trailing unknown bytes are ignored."""
    from .format import R
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    r = R(bytes(data))
    try:
        head = r.u8()
        opts = opts2 = 0
        if head & 64:
            opts = r.u8()
            if opts & 128:
                opts2 = r.u8()
        box = LBox(shape=head & 15, ink=bool(head & 16))
        if head & 32:
            n = r.u()
            if not 1 <= n <= 16:
                return None
            box = replace(box, once=n)
        if opts & 8:
            p = r.u8()
            box = replace(box, pad=(p >> 4, p & 15))
        if opts & 16:
            box = replace(box, radius=min(r.u(), LIMIT))
        if opts & 32:
            box = replace(box, minw=min(r.u(), LIMIT))
        if opts & 64:
            box = replace(box, icon=r.u())
        target = None
        if opts & 4:
            target = (r.s(), r.s())
        if target is not None:
            if all(abs(v) <= LIMIT for v in target):
                box = replace(box, target=target)
            # a target out of range: draw without the pointer
        anchor = opts2 & 15
        box = replace(box, pointer=opts & 3 if (box.target is not None or not opts & 4) else 0,
                      anchor=anchor if anchor <= 9 else 0, nosym=bool(opts2 & 32))
        if opts2 & 16:
            off = (r.s(), r.s())
            box = replace(box, offset=tuple(max(-LIMIT, min(LIMIT, v)) for v in off))
        if opts2 & 64:
            box = replace(box, inkpaint=r.u())
    except (ValueError, IndexError):
        return None
    return box


def xop(payload: bytes):
    """The alpha carrier: ("XOP", 70, payload)."""
    return ("XOP", EXT_ID, bytes(payload))
