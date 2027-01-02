"""SCRIBE (SCRIBE) bytecode: opcode table, intermediate representation (IR),
binary encoder/decoder, chunk framing with CRC-16.

IR conventions
--------------
A Document is a list of Chunk objects. Each chunk has a type letter and
(for D/T/S/A/H chunks) a list of ops. An op is a tuple ``(name, *args)``.
All coordinates in the IR are ABSOLUTE integers in canvas grid units; the
encoder turns them into pen-relative deltas and the decoder reconstructs
absolute values.  encode(decode(b)) == b is a tested invariant.
"""
from __future__ import annotations
from collections.abc import Sequence
from dataclasses import dataclass, field
import struct
import threading

from . import hdr02, lstyle, paintfx, textures, v02_ops, v02_tables

FILE_MAGIC = b"\x89SCRB\r\n\x1a"   # file form only (PNG-style): 89 53 43 52 42 0D 0A 1A. Never sent on the air.
CORE_VERSION = 1
TEXT_CODING = True      # encoder may use STX1 for strings (set False to force raw)


class RawStr(str):
    """A string the sender deliberately sent raw although STX1 would be shorter."""

# ----------------------------------------------------------------- primitives

def crc16(data: bytes, crc: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) - same family as AX.25 FCS uses."""
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def zz(v: int) -> int:          # zigzag encode signed -> unsigned
    return (v << 1) ^ (v >> 63) if v < 0 else v << 1


def unzz(u: int) -> int:
    return (u >> 1) ^ -(u & 1)


class W:
    """Byte writer."""
    def __init__(self, version=CORE_VERSION, *, fusion=True, classes=True):
        self.b = bytearray()
        self.version = version
        self.fusion = fusion
        self.classes = classes

    def child(self):
        return W(self.version, fusion=self.fusion, classes=self.classes)

    def u8(self, v):
        assert 0 <= v < 256, v
        self.b.append(v)

    def u(self, v):
        assert v >= 0, v
        while True:
            x = v & 0x7F
            v >>= 7
            if v:
                self.b.append(x | 0x80)
            else:
                self.b.append(x)
                return

    def s(self, v):
        self.u(zz(int(v)))

    def str(self, t: str, *, coding=None):
        """tstr: u (len << 1 | coded) + bytes. coded = STX1 short-text code (lib 6).
        Plain str: the shorter form is chosen (tie = raw). RawStr forces raw."""
        d = t.encode("utf-8")
        if coding is None:
            coding = TEXT_CODING
        if not isinstance(t, RawStr) and t and coding:
            from . import textcode
            if textcode.codable(t):
                z = textcode.encode(t)
                if len(z) < len(d):
                    self.u(len(z) << 1 | 1)
                    self.b += z
                    return
        self.u(len(d) << 1)
        self.b += d

    def rawstr(self, t: str):
        d = t.encode("utf-8")
        self.u(len(d))
        self.b += d

    def raw(self, d):
        self.b += d


from .textcode import DecodeTextArithmetic, DecodeTextLimit, MAX_OUTPUT as MAX_STX_OUTPUT

MAX_INPUT_BYTES = 4 * 1024 * 1024
INPUT_LIMIT_NOTE = "input exceeds the SCRIBE receive limit"


class ReceiveInputLimit(ValueError):
    """The untrusted byte buffer is too large to admit before copying."""


def receive_bytes(data) -> bytes:
    """Check the actual buffer byte size before copying, including wide views."""
    if type(data) is bytes:
        if len(data) > MAX_INPUT_BYTES:
            raise ReceiveInputLimit(INPUT_LIMIT_NOTE)
        return data
    # A memoryview acquires the buffer without coercing it or copying bytes.
    # nbytes measures storage, not the first dimension or element count.
    with memoryview(data) as view:
        if view.nbytes > MAX_INPUT_BYTES:
            raise ReceiveInputLimit(INPUT_LIMIT_NOTE)
        return view.tobytes()


MAX_RECEIVE_WORK = 1 << 24
RECEIVE_WORK_NOTE = "receive work exceeds the per-stream limit"


class ReceiveWorkLimit(ValueError):
    pass


class ReceiveFuel:
    def __init__(self, remaining=MAX_RECEIVE_WORK, stx_remaining=MAX_STX_OUTPUT):
        self.remaining = remaining
        self.stx_remaining = stx_remaining
        self.exhausted = False

    def charge(self, amount):
        if self.exhausted or amount > self.remaining:
            self.remaining = 0
            self.exhausted = True
            raise ReceiveWorkLimit(RECEIVE_WORK_NOTE)
        self.remaining -= amount


class R:
    """Byte reader."""
    def __init__(self, b: bytes, pos=0, end=None, *, fuel=None):
        self.b = b
        self.fuel = fuel
        self.p = pos
        self.end = len(b) if end is None else end

    def charge(self, amount):
        if self.fuel is not None:
            self.fuel.charge(amount)

    def more(self):
        return self.p < self.end

    def u8(self):
        if self.p >= self.end:
            raise ValueError("read past end")
        self.charge(1)
        v = self.b[self.p]
        self.p += 1
        return v

    def u(self):
        v = 0
        for sh in range(0, 64, 7):
            x = self.u8()
            # Match the portable u64 primitive. Non-minimal encodings within
            # this bound still decode without rewriting the carried bytes.
            if sh == 63 and x & 0xFE:
                raise ValueError("varint overflow")
            v |= (x & 0x7F) << sh
            if not x & 0x80:
                return v
        raise ValueError("varint overflow")

    def s(self):
        return unzz(self.u())

    def str(self):
        h = self.u()
        n = h >> 1
        d = self.raw(n)
        if h & 1:
            from . import textcode
            return textcode.decode(d, fuel=self.fuel)
        s = d.decode("utf-8")
        from . import textcode
        if TEXT_CODING and s and textcode.codable(s) and len(textcode.encode(s)) < n:
            return RawStr(s)       # remember that the sender chose raw
        return s

    def rawstr(self):
        return self.raw(self.u()).decode("utf-8")

    def raw(self, n):
        if n < 0 or n > min(self.end, len(self.b)) - self.p:
            raise ValueError("short read")
        self.charge(n)
        d = bytes(self.b[self.p:self.p + n])
        self.p += n
        return d


# ------------------------------------------------------------------- opcodes
# field codes:
#  u  unsigned varint            s  zigzag varint          b  u8
#  P  point, delta from pen, updates pen
#  str  utf-8 string             stops  gradient stops
#  L  chain of points (each delta from previous; first from pen) -- nibble/shift aware
#  C3 cubic (c1,c2,e)  Q2 quad (c,e)  S2 smooth cubic (c2,e)
#  LC3 / LQ2 / LS2  chains of the above
#  TBL table body   ops  nested op list (symbol bodies)   keys  animation keys
#  ulist list of unsigned
OPS = [
    # code, name, fields
    (0x00, "NOP", ""),
    (0x01, "END", ""),
    # --- control / capability (0x02-0x0F)
    (0x03, "REQLIB", "u u h4"),   # standard library id, version, first 4 bytes of its SHA-256
    (0x04, "LAYER", "b b str"),   # pass number, flags (1 hidden, 2 locked, 4 non-printing), name
    (0x0E, "XOP", "u bytes"),     # extension op, IGNORABLE: registry id, payload
    (0x0F, "XOPM", "u bytes"),    # extension op, MUST-UNDERSTAND: unknown -> picture flagged incomplete
    # --- state
    (0x10, "FILL", "u"),          # paint ref: 0 none, k = palette slot k-1
    (0x11, "STROKE", "u"),
    (0x12, "WIDTH", "u"),         # stroke width in half grid units
    (0x13, "FONT", "u"),          # standard Hershey font id
    (0x14, "TSIZE", "u"),         # cap height in grid units
    (0x15, "TALIGN", "b"),        # bits0-1 h (0 L,1 C,2 R) bits2-3 v (0 base,1 mid,2 top)
    (0x16, "TCOLOR", "u"),        # paint for text strokes
    (0x17, "CAPJOIN", "b"),       # bits0-1 cap (butt,round,square) bits2-3 join (miter,round,bevel)
    (0x18, "DASH", "ulist"),      # dash lengths in grid units, empty = solid
    (0x19, "SHIFT", "u"),         # chain deltas are multiplied by 2**SHIFT (coarse mode)
    (0x1A, "ALPHA", "b"),         # absolute scope opacity 0..255
    (0x1B, "MARKERS", "b b u"),   # start marker, end marker (0 none 1 arrow 2 open arrow 3 dot 4 bar 5 diamond), size
    (0x1C, "DASHOFF", "u"),       # dash phase in grid units
    # --- palette (normally in H chunk)
    (0x20, "COLOR", "u b b b"),   # slot r g b
    (0x21, "COLORA", "u b b b b"),  # slot r g b a
    (0x22, "LINGRAD", "u s s s s stops"),   # slot x1 y1 x2 y2 stops
    (0x23, "RADGRAD", "u s s u stops"),     # slot cx cy r stops
    (0x24, "HATCH", "u b u u u u"),         # slot style spacing width(half) fg bg  (styles: 0 - 1 | 2 / 3 \\ 4 + 5 x 6 dots)
    (0x25, "PATTERN", "u u u ops"),         # slot tile_w tile_h tile-ops
    # --- primitives (fill+stroke with current state)
    (0x30, "MOVE", "P"),
    (0x31, "LINE", "P"),
    (0x32, "POLYLINE", "L"),
    (0x33, "POLYGON", "L"),
    (0x34, "RECT", "P u u"),
    (0x35, "RRECT", "P u u u"),
    (0x36, "CIRCLE", "P u"),
    (0x37, "ELLIPSE", "P u u"),
    (0x38, "ARC", "P u s s"),     # centre r start sweep (1/1024 turn, clockwise, 0 = +x)
    (0x39, "PIE", "P u s s"),
    (0x3A, "CLIP", "b"),          # current path becomes a clip (intersected; bit0 even-odd). Until POP
    (0x3B, "CLIPRECT", "P u u"),
    # --- path construction; path is drawn by P_END
    (0x40, "P_MOVE", "P"),
    (0x41, "P_LINE", "P"),
    (0x42, "P_LINES", "L"),
    (0x43, "P_CUBIC", "C3"),
    (0x44, "P_CUBICS", "LC3"),
    (0x45, "P_SCUBIC", "S2"),     # smooth cubic (SVG 'S'), c1 implied by reflection
    (0x46, "P_SCUBICS", "LS2"),
    (0x47, "P_QUAD", "Q2"),
    (0x48, "P_QUADS", "LQ2"),
    (0x49, "P_TQUAD", "P"),       # smooth quad (SVG 'T')
    (0x4A, "P_TQUADS", "L"),
    (0x4B, "P_CATMULL", "L"),     # Catmull-Rom through points (open)
    (0x4C, "P_CATMULL_CL", "L"),  # closed Catmull-Rom loop
    (0x4D, "P_BSPLINE", "L"),     # uniform cubic B-spline, clamped ends
    (0x4E, "P_BSPLINE_CL", "L"),  # closed periodic B-spline
    (0x4F, "P_CLOSE", ""),
    (0x50, "P_END", "b"),         # bit0 fill, bit1 stroke, bit2 even-odd
    # --- text / table / templates
    (0x60, "TEXT", "P str"),
    (0x61, "FIELD", "P u"),       # draw template field value as text
    (0x62, "TABLE", "P TBL"),
    (0x63, "TEXTPATH", "b s str"),  # text along the current path: align (0 start 1 mid 2 end), offset, text
    (0x64, "QR", "P u b str"),      # QR code (ISO/IEC 18004, byte mode, lowest version): pos, module size, ecc 0-3, data
    (0x65, "CHART", "P u u u b"),   # chart of DATASET id: pos w h id style (0 line 1 bar 2 scatter; +16 grid)
    (0x66, "MAPVIEW", "P u u s s s s b b"),  # frame, lat0 lon0 (top-left) lat1 lon1 (1e-5 deg), projection, basemap
    (0x67, "GEOPATH", "b GL"),      # flags (1 closed, 2 fill), geo chain in the current map view
    (0x68, "GEOMARK", "s s u str"), # lat lon (1e-5 deg), symbol id (0 = dot), label
    (0x69, "GROUNDTRACK", "u u u u"), # ORBIT record id, start (unix minutes), duration (min), step (s)
    # --- grouping / transforms
    (0x70, "PUSH", ""),
    (0x71, "POP", ""),
    (0x72, "TRANSLATE", "s s"),
    (0x73, "SCALE", "s s"),       # 1/256 units
    (0x74, "ROTATE", "s"),        # 1/1024 turn
    (0x75, "MATRIX", "s s s s s s"),  # a b c d (1/1024) e f (grid units)
    # --- symbols
    (0x78, "SYMDEF", "u ops"),
    (0x79, "USE", "u P u"),       # id, position, scale in 1/16 (16 = 1.0)
    (0x7A, "REPEAT", "u s s s ops"),  # count, step dx dy, step rotation (1/1024 turn), body
    # --- animation
    (0x80, "OBJ", "u P"),         # begin animatable object id with pivot point
    (0x81, "OBJ_END", ""),
    (0x82, "TIMELINE", "u b b"),  # duration (10 ms ticks), fps, loop
    (0x83, "TRACK", "u b b keys"),  # obj prop ease keys[(dt, dv)]
    (0x84, "MORPH", "!"),          # obj, kind, 1..N shape targets (length-prefixed body)
    (0x85, "PMORPH", "!"),         # obj, channel (0 fill, 1 stroke), paint refs
    # --- audio (in U chunks). All events sit on one time cursor measured in ticks
    #     (TPQ ticks per quarter note at TEMPO bpm); each event has a delta time.
    (0x90, "TEMPO", "u"),         # beats per minute
    (0x91, "TPQ", "u"),           # ticks per quarter note (default 4 = 16th notes)
    (0x92, "PROGRAM", "b u"),     # channel, General MIDI program 0..127 (channel 9 = GM drums)
    (0x93, "NOTES", "b NOTES"),   # channel, note list
    (0x94, "CW", "u u u b str"),  # dt, wpm, tone Hz, volume, text (receiver keys Morse)
    (0x95, "TONE", "u u u b b"),  # dt, freq Hz, duration ticks, volume, waveform (0 sine 1 square 2 tri 3 saw 4 noise)
    (0x96, "CHIRP", "u u u u b"), # dt, f0 Hz, f1 Hz, duration ticks, volume (linear sweep)
    (0x97, "WAIT", "u"),          # advance cursor by dt ticks
    (0x98, "START", "u"),         # clip starts at timeline time (10 ms ticks)
    (0x99, "START_KEY", "u b u"), # clip starts at key #k of animation track (obj, prop)
    (0x9A, "VOLUME", "b"),        # master volume 0..255
    (0x9B, "PATDEF", "u b NOTES"),  # define note pattern id on channel (not played)
    (0x9C, "PLAY", "u u u u"),    # dt, pattern id, count, period (ticks); does not move the cursor
    # --- typed data records (r chunks; 0xA0-0xBF)
    (0xA0, "META", "kv"),         # document metadata
    (0xA1, "GEO", "u s s kv"),    # point id, lat, lon (1e-5 deg), extras
    (0xA2, "GRID", "u b"),        # Maidenhead locator packed as an integer, number of characters
    (0xA3, "APRS", "s s b b kv"), # lat lon (1e-5 deg), symbol table, symbol code, extras (course, speed, wx...)
    (0xA4, "VCARD", "kv"),
    (0xA5, "QSO", "kv"),          # ADIF subset
    (0xA6, "SCHED", "u u rows"),  # id, base time (unix minutes), rows of entries
    (0xA7, "DATASET", "u kv SER"),# id, attributes, series
    (0xA8, "ORBIT", "u u u u u u u u u u s s s s s u str str"),  # binary TLE: satnum yy day*1e8 incl raan ecc argp M n*1e8 rev ndot nddot(m,e) bstar(m,e) elset intl-designator name
    (0xA9, "HASH", "b u bytes"),  # algorithm (1 SHA-256), scope (0 = whole stream before this chunk), digest
    (0xAA, "SIG", "b str bytes bytes"),  # algorithm (1 Ed25519), signer, key id or public key, signature
    # --- simple 3D (0xC0-0xCF)
    (0xC0, "M3_LATHE", "u u b u PL"),     # mesh id, segments, flags (1 cap bottom 2 cap top), paint, profile (r, y)
    (0xC1, "M3_EXTRUDE", "u u b u PL"),   # mesh id, depth, flags, paint, polygon (x, y)
    (0xC2, "M3_MESH", "u u P3L FL"),      # mesh id, paint, vertices, faces
    (0xC3, "M3_WIRE", "u u u P3LL"),      # mesh id, paint, width (half units), polylines
    (0xC4, "M3_PLACE", "u u s s s s s s u u u"),   # group, child, tx ty tz, rx ry rz (1/1024 turn), scale/256, paint, anim obj
    (0xC5, "M3_REPEAT", "u u u s s s s s s u"),    # group, child, count, step tx ty tz, step rx ry rz, paint
    (0xC6, "M3_CAMERA", "s s u b"),       # yaw, pitch (1/1024 turn), distance (0 = orthographic), flags (reserved)
    (0xC7, "M3_LIGHT", "s s b"),          # light yaw, pitch, ambient 0-255
    (0xC8, "M3_DRAW", "u P u b"),         # mesh/group id, screen centre, scale (1/16), mode bit0 shade, bit1 edges
    # --- interactive / media (0xD0-0xDF)
    (0xD0, "LINK", "P u u b str"),        # hot region: rect, action (0 URI 1 page 2 play audio clip 3 toggle layer), target
    (0xD1, "IMAGE", "P u u b bytes"),     # raster escape hatch: rect, codec (1 PNG 2 JPEG 3 WebP 4 AVIF), data
]
# 0xE0-0xEF: reserved for core. Never valid in a v1 stream (new features use XOP/XOPM).
# 0xF0-0xFF: private / experimental, always length-prefixed so any decoder can skip them.
for _c in range(0xF0, 0x100):
    OPS.append((_c, f"PRIV_{_c:02X}", "bytes"))
BY_NAME = {n: (c, f.split()) for c, n, f in OPS}
BY_CODE = {c: (n, f.split()) for c, n, f in OPS}

# Ops added after the first prototype are registered by their own modules (see maps.py). Every one
# is length-prefixed on the wire (`code u len body`), so a decoder that lacks it can skip it.
CODEC = {}       # name -> (enc(w, args), dec(r) -> args)
OP_CAPS = {}     # name -> capability bit (stream header caps) the op needs


def register_ops(entries):
    """entries: (code, name, enc, dec, cap_bit). Refuses to overwrite an existing code or name."""
    for code, name, enc, dec, cap in entries:
        if code in BY_CODE or name in BY_NAME:
            raise ValueError(f"opcode 0x{code:02x} {name} collides with {BY_CODE.get(code, ('?',))[0]}")
        OPS.append((code, name, "!"))
        BY_NAME[name] = (code, ["!"])
        BY_CODE[code] = (name, ["!"])
        CODEC[name] = (enc, dec)
        OP_CAPS[name] = cap

# Native grammar-2 ops have no entry in the frozen alpha cross-reference.
V02_NATIVE = {0x26: "TEXTURE", 0x27: "CONIC", 0xDA: "PFX", 0xDE: "SSTYLE", 0xDF: "LSTYLE"}
BY_NAME["SSTYLE"] = (0xDE, ["!"])
BY_NAME["LSTYLE"] = (0xDF, ["!"])
CODEC["SSTYLE"] = (lstyle.encode_row, lstyle.decode_row)
CODEC["LSTYLE"] = (lstyle.encode_selection, lstyle.decode_selection)
BY_NAME["CONIC"] = (0x27, "u s s s stops".split())
BY_NAME["PFX"] = (0xDA, ["!"])
CODEC["PFX"] = (paintfx.encode, paintfx.decode)
BY_NAME["TEXTURE"] = (0x26, ["!"])
CODEC["TEXTURE"] = (textures.encode, textures.decode)

PROPS = {"tx": 0, "ty": 1, "rot": 2, "scale": 3, "opacity": 4, "visible": 5,
         "rx": 6, "ry": 7, "rz": 8,           # rx/ry/rz rotate 3D content inside the object (1/1024 turn)
         "dash_phase": 9, "dash-phase": 9,  # 1/8 unit; ADR 0016, live in both renderers
         "reveal": 10,                      # ADR 0053 path reveal; alpha static fallback
         "morph": 11, "scale_x": 12, "scale_y": 13,
         "skew_x": 14, "skew_y": 15, "stroke_width": 16,
         "fill_morph": 17, "stroke_morph": 18}
# Stream-header capability flags. (bit, must_understand). A decoder that lacks a
# must-understand capability rejects the stream with a reason; a missing ignorable one is
# skipped. Bits not defined in this core version are classed by position (SPEC 3.1.1): bit
# indexes 14..29 are ignorable, 30 and up are must-understand.
CAPS = {"text": (1, True), "template": (2, True), "anim": (4, True), "audio": (8, False),
        "3d": (16, True), "records": (32, False), "geo": (64, True), "raster": (128, True),
        "interactive": (256, False), "pages": (512, True), "crypto": (1024, False), "ext": (2048, True),
        "schematic": (4096, False), "dimensions": (8192, False), "refs": (16384, False),
        "equipment": (32768, False), "lexicon": (65536, False), "tplref": (131072, False), "forms": (262144, False)}
PROFILE_BITS = {k: v[0] for k, v in CAPS.items()}
ALL_CAPS = sum(PROFILE_BITS.values())
# SPEC 3.1.1: capability classes by position, so a bit defined in the future needs no flag day.
# Bit indexes 0..13 are the assigned table above. 14..29 (values 2^14 .. 2^29) are IGNORABLE: a
# receiver that does not know the bit never rejects on it. 30..62 are MUST-UNDERSTAND. Bit 63 up is reserved.
OPTIONAL_CAP_MASK = ((1 << 30) - 1) & ~((1 << 14) - 1)
# Ignorable bits that are only advisory: the content they announce is skipped by length by every
# v1 decoder (XOP, ancillary chunks), so a sender leaves them out unless asked (SPEC 3.1.1). A
# receiver that understands the content renders it whether or not the bit is set.
ADVISORY_CAPS = 8192 | 16384 | 32768 | 65536 | 131072 | 262144
# Decided assignments for the parametric FLAG command (docs/adr/proposed-flag-command.md, 7 Dec 2026):
# ignorable XOP extension 71, flag library 13, advisory capability bit 2^22 (unset by default).
# Recorded here only; no encoder or decoder implements FLAG yet, so these are not in CAPS.
FLAG_XOP_EXT = 71
FLAG_LIBRARY_ID = 13
FLAG_CAPABILITY_BIT = 1 << 22
# Assignments for the label box LBOX (docs/adr/proposed-label-box.md, PR 160; 0.2 numbering plan):
# alpha carrier XOP extension 70, 0.2 native skippable code 0xD1 (alpha 0xD1 is IMAGE, so the native
# form is not emitted here), advisory capability bit 2^20 (unset by default).
LBOX_XOP_EXT = 70
LBOX_NATIVE_02 = 0xD1
LBOX_CAPABILITY_BIT = 1 << 20
DEFAULT_LIBSET = 1


class ScribeReject(ValueError):
    """The decoder must not render this stream (reason in args[0])."""


class Doc(list):
    """A decoded document: list of chunks + stream-header fields."""
    version = CORE_VERSION
    caps = None          # None = computed by the encoder
    libset = DEFAULT_LIBSET
    libs = ()            # explicit (lib_id, version, hash2) when libset == 0
    warnings = ()
    undecodable = ()     # ((chunk_type, reason), ...)
    unsupported = 0      # cap bits present in the stream but not supported by the decoder
    advisory_caps = False   # encoder: also set the advisory capability bits (SPEC 3.1.1)
    form = "stream"      # "stream" (on the air, no magic) or "file" (FILE_MAGIC prefix); set by decode
EASE = {"linear": 0, "step": 1, "smooth": 2}

# Standard palette (slots 0..15, the HTML/VGA 16 colours) - preinstalled.
STD_PALETTE = [
    (0, 0, 0), (255, 255, 255), (128, 128, 128), (192, 192, 192),
    (255, 0, 0), (128, 0, 0), (255, 255, 0), (128, 128, 0),
    (0, 255, 0), (0, 128, 0), (0, 255, 255), (0, 128, 128),
    (0, 0, 255), (0, 0, 128), (255, 0, 255), (128, 0, 128),
]
STD_COLOR_NAMES = ["black", "white", "gray", "silver", "red", "maroon", "yellow", "olive",
                   "lime", "green", "aqua", "teal", "blue", "navy", "fuchsia", "purple"]
NUM_STD_SLOTS = 16

# Standard Hershey font table (ids are part of the spec).
FONTS = ["futural", "futuram", "rowmans", "rowmand", "rowmant", "timesr", "timesrb",
         "timesi", "timesib", "scripts", "scriptc", "cursive", "gothiceng", "greek",
         "cyrillic", "markers", "meteorology", "symbolic", "japanese", "music"]

DEFAULT_STATE = dict(fill=0, stroke=1, width=2, font=0, tsize=20, talign=0, tcolor=1,
                     capjoin=0, dash=(), shift=0, alpha=255)

# ------------------------------------------------------------------ chunks
# Chunk type byte: ASCII letter. UPPER case = critical (changes what is drawn; an unknown
# critical chunk makes the picture flagged incomplete). lower case = ancillary (safe to skip).
CHUNK_TYPES = {"H": "header", "D": "draw", "S": "symbols", "T": "template",
               "F": "fields", "A": "animation", "G": "page", "X": "extension (critical)",
               "u": "audio", "r": "records", "x": "extension (ancillary)",
               "p": "reference (REF, refs.py)"}


def to_grammar2(doc):
    """Make a built (alpha-shaped) document a grammar-2 one: the header chunk becomes the stream-header canvas, and
    the META title, author and creation time move into the message header (as migrate.py does for old cards)."""
    from . import records
    doc.grammar = 2
    for i, c in enumerate(doc):
        if c.type == "H":
            doc.canvas = dict(w=c.w, h=c.h, bg=c.bg, ops=c.ops)
            del doc[i]
            break
    if any(op[0] == "SIG" for c in doc if c.type == "r" for op in c.ops):
        return doc      # moving records ahead of a signature would change what it covers
    roles = {"TITLE": "subject", "AUTHOR": "from", "CREATED": "time"}
    msg = dict(getattr(doc, "msg", {}))
    for c in doc:
        if c.type != "r":
            continue
        ops = []
        for op in c.ops:
            if op[0] == "META":
                kept = []
                for k, value in op[1]:
                    role = roles.get(records.META[1].get(k))
                    if role and role not in msg:
                        msg[role] = value
                    else:
                        kept.append((k, value))
                if not kept and op[1]:
                    continue
                op = ("META", kept)
            ops.append(op)
        c.ops = ops
    if msg:
        doc.msg = msg
    return doc


def is_critical(t: str) -> bool:
    return t.isupper()


@dataclass
class Chunk:
    type: str                      # one letter
    ops: list = field(default_factory=list)
    # header
    w: int = 0
    h: int = 0
    bg: int = 0
    # draw
    pass_: int = 0
    # template / fields
    tid: int = 0
    tcrc: int = 0
    values: list = field(default_factory=list)
    # page / extension / unknown
    page: int = 0
    title: str = ""
    ext_id: int = 0
    data: bytes = b""
    # compression (0 raw, 1 zstd, 2 zstd + standard dictionary)
    cmode: int = 0
    dict_version: int = 0
    # Local decode metadata, absent on a template constructed by the editor.
    received_tcrc: int | None = None

    def _key(self):
        return (self.type, self.ops, self.w, self.h, self.bg, self.pass_, self.tid, self.tcrc,
                self.values, self.page, self.title, self.ext_id, self.data, self.cmode,
                self.dict_version)

    def __eq__(self, o):
        return self._key() == o._key()


# ------------------------------------------------------------ op encoding

class Pen:
    __slots__ = ("x", "y", "shift")

    def __init__(self):
        self.x = self.y = 0
        self.shift = 0


def _nib_ok(vals):
    return all(-8 <= v <= 7 for v in vals)


def _enc_chain(w: W, pen: Pen, groups, layout):
    """Encode a chain. groups: list of tuples of absolute points.
    layout: function(prev_pt, group)-> list of (ref_point, point) pairs giving the
    delta order; returns flattened delta list. Deltas are quantised by SHIFT."""
    sh = pen.shift
    q = 1 << sh
    deltas = []
    cur = (pen.x, pen.y)
    for g in groups:
        recon = {}
        for ref_key, pt_idx in layout:
            ref = cur if ref_key == "cur" else recon[ref_key]
            p = g[pt_idx]
            dx = round((p[0] - ref[0]) / q)
            dy = round((p[1] - ref[1]) / q)
            deltas += [dx, dy]
            recon[pt_idx] = (ref[0] + dx * q, ref[1] + dy * q)
        cur = recon[layout_end(layout)]
    nib = _nib_ok(deltas)
    w.u(len(groups) << 1 | (1 if nib else 0))
    if nib:
        for i in range(0, len(deltas), 2):
            w.u8(((deltas[i] & 0xF) << 4) | (deltas[i + 1] & 0xF))
    else:
        for d in deltas:
            w.s(d)
    pen.x, pen.y = cur


def layout_end(layout):
    return LAYOUT_END[id(layout)]


class DecodeArithmeticLimit(ValueError):
    """A framed payload reconstructs a value outside the shared i64 domain."""


class DecodeSchematicLimit(ValueError):
    """A framed SCHEM body cannot be admitted."""


def _timeline_ms(ticks):
    """Convert 10 ms ticks within the shared exact JavaScript integer range."""
    ms = ticks * 10
    return ms if 0 <= ms <= (1 << 53) - 1 else None


class DecodeTableLimit(ValueError):
    """A framed payload exceeds the stream's remaining table work."""


# Implementation guard, not a normative value; the ADR 0033 target remains TBD.
MAX_TABLE_WORK = 1 << 20


def _checked_i64(value):
    if not -(1 << 63) <= value < (1 << 63):
        raise DecodeArithmeticLimit("decoded arithmetic is outside supported bounds")
    return value


def _coordinate_scale(shift):
    if not 0 <= shift < 63:
        raise DecodeArithmeticLimit("decoded arithmetic is outside supported bounds")
    return 1 << shift


def _charge_table_work(left, cols, rows):
    if rows and not cols:
        raise DecodeTableLimit("table rows require at least one column")
    work = cols * rows + cols + rows
    if work > left[0]:
        raise DecodeTableLimit("table work exceeds the per-stream limit")
    left[0] -= work


def _dec_chain(r: R, pen: Pen, layout, npts):
    hdr = r.u()
    n, nib = hdr >> 1, hdr & 1
    q = _coordinate_scale(pen.shift)
    out = []
    cur = (pen.x, pen.y)

    def nxt():
        if nib:
            b = r.u8()
            hi, lo = b >> 4, b & 0xF
            return (hi - 16 if hi > 7 else hi), (lo - 16 if lo > 7 else lo)
        return r.s(), r.s()
    for _ in range(n):
        recon = {}
        for ref_key, pt_idx in layout:
            ref = cur if ref_key == "cur" else recon[ref_key]
            dx, dy = nxt()
            recon[pt_idx] = (
                _checked_i64(ref[0] + _checked_i64(dx * q)),
                _checked_i64(ref[1] + _checked_i64(dy * q)),
            )
        g = tuple(recon[i] for i in range(npts))
        out.append(g)
        cur = recon[layout_end(layout)]
    pen.x, pen.y = cur
    return out


# delta layouts: (reference, point index). Points per group are in IR order.
L_PT = (("cur", 0),)                                 # chain of points
L_C3 = (("cur", 0), ("cur", 2), (2, 1))              # c1-P0, e-P0, c2-e   (IR: c1,c2,e)
L_Q2 = (("cur", 0), (0, 1))                          # c-P0, e-c           (IR: c,e)
L_S2 = (("cur", 1), (1, 0))                          # e-P0, c2-e          (IR: c2,e)
LAYOUT_END = {id(L_PT): 0, id(L_C3): 2, id(L_Q2): 1, id(L_S2): 1}
LAYOUTS = {"L": (L_PT, 1), "LC3": (L_C3, 3), "LQ2": (L_Q2, 2), "LS2": (L_S2, 2),
           "C3": (L_C3, 3), "Q2": (L_Q2, 2), "S2": (L_S2, 2)}


def _single(layout, w, pen, pts):
    """single curve segment: plain zigzag varints, no header, shift ignored."""
    cur = (pen.x, pen.y)
    recon = {}
    for ref_key, i in layout:
        ref = cur if ref_key == "cur" else recon[ref_key]
        w.s(pts[i][0] - ref[0])
        w.s(pts[i][1] - ref[1])
        recon[i] = pts[i]
    pen.x, pen.y = pts[layout_end(layout)]


def _single_dec(layout, n, r, pen):
    cur = (pen.x, pen.y)
    recon = {}
    for ref_key, i in layout:
        ref = cur if ref_key == "cur" else recon[ref_key]
        recon[i] = (_checked_i64(ref[0] + r.s()), _checked_i64(ref[1] + r.s()))
    pen.x, pen.y = recon[layout_end(layout)]
    return tuple(recon[i] for i in range(n))


class RequiresGrammar2(ValueError):
    """A native op has no alpha spelling."""


def encode_ops(ops, w: W, pen: Pen = None):
    pen = pen or Pen()
    if w.version == hdr02.GRAMMAR:
        _encode_list02(ops, w, pen)
    else:
        for name, *args in ops:
            if name in V02_NATIVE.values():
                raise RequiresGrammar2(f"{name} requires grammar 2")
            w.u8(BY_NAME[name][0])
            _encode_fields(name, args, w, pen)
    return w


def _encode_list02(ops, w, pen):
    if not isinstance(ops, Sequence) or any(op[0] == "LSTYLE" for op in ops):
        # Omit solid before choosing fusions and counting header ops.
        ops = tuple(op for op in ops if tuple(op) != ("LSTYLE", 0))
    pages = iter(v02_ops.class_pages(ops) if w.classes else ())
    page = 0
    pos = count = 0
    while pos < len(ops):
        name, *args = ops[pos]
        code, size = v02_ops.fusion(ops, pos) if w.fusion else (None, 1)
        if code is None:
            op_code = BY_NAME[name][0]
            code = op_code if name in V02_NATIVE.values() else v02_tables.V02_OF_ALPHA[op_code]
        if name == "USE":
            dest = next(pages, 0)
            if dest != page:
                w.u8(v02_ops.CLASS)
                w.u(dest)
                page = dest
                count += 1
            g = v02_ops.global_id(args[0])
            if g < page * 128:
                code, args[0] = v02_ops.USEG, g
            else:
                args[0] = g - page * 128
        w.u8(code)
        _encode_fields(name, args, w, pen)
        for op in ops[pos + 1:pos + size]:
            _encode_fields(op[0], op[1:], w, pen)
        pos += size
        count += 1
    return count


def _encode_fields(name, args, w, pen):
    fields = BY_NAME[name][1]
    if name in CODEC:                      # registered, length-prefixed op
        sub = w.child()
        CODEC[name][0](sub, args)
        w.u(len(sub.b))
        w.raw(bytes(sub.b))
        return
    if name == "HATCH" and w.version == hdr02.GRAMMAR and args[1] in (7, 8):
        fields = [*fields, "s"]
    assert len(args) == len(fields), (name, args, fields)
    for f, a in zip(fields, args):
        if f == "u":
            w.u(a)
        elif f == "s":
            w.s(a)
        elif f == "b":
            w.u8(a)
        elif f == "str":
            w.str(a)
        elif f == "P":
            w.s(a[0] - pen.x)
            w.s(a[1] - pen.y)
            pen.x, pen.y = a
        elif f in ("C3", "Q2", "S2"):
            _single(LAYOUTS[f][0], w, pen, a)
        elif f == "L":
            _enc_chain(w, pen, [(p,) for p in a], L_PT)
        elif f in ("LC3", "LQ2", "LS2"):
            _enc_chain(w, pen, a, LAYOUTS[f][0])
        elif f == "ulist":
            w.u(len(a))
            for v in a:
                w.u(v)
        elif f == "stops":
            w.u(len(a))
            for off, paint in a:
                w.u8(off)
                w.u(paint)
        elif f == "TBL":
            flags, colw, rowh, cells = a
            nrows = len(cells)
            w.u8(flags)
            w.u(len(colw))
            w.u(nrows)
            w.u(rowh)
            for c in colw:
                w.u(c)
            for row in cells:
                assert len(row) == len(colw)
                for cell in row:
                    if isinstance(cell, tuple):      # ("F", fid)
                        w.u(cell[1] << 1 | 1)
                    else:
                        d = cell.encode()
                        w.u(len(d) << 1)
                        w.raw(d)
        elif f == "ops":
            sub = w.child()
            encode_ops(a, sub, Pen())
            w.u(len(sub.b))
            w.raw(sub.b)
        elif f == "NOTES":
            # (dt, note, vel, dur); velocity sent only when it changes (note bit7 flag)
            w.u(len(a))
            pv = 100
            for dt, note, vel, dur in a:
                w.u(dt)
                if vel != pv:
                    w.u8(note | 0x80); w.u8(vel); pv = vel
                else:
                    w.u8(note)
                w.u(dur)
        elif f == "keys":
            w.u(len(a))
            pt = pv = 0
            for t, v in a:
                w.u(t - pt)
                w.s(v - pv)
                pt, pv = t, v
        else:
            enc_field(w, f, a)
    if name == "SHIFT":
        pen.shift = args[0]


class _OpNotices:
    """Shared by the header, chunks and nested op bodies of one receive."""
    def __init__(self, skipped):
        self.skipped = skipped
        self.wire_ops = 0
        self.style_rows = 0
        self.style_notices = set()

    def append(self, code):
        if self.skipped is not None:
            self.skipped.append(code)


_NEST = threading.local()


def decode_ops(r: R, end: int, pen: Pen = None, version=CORE_VERSION, skipped=None, *,
               table_work=None, count=None):
    # SPEC 21: the depth counts every nested op body, also one reached through an op codec (a SCHEM
    # custom symbol), so no path can recurse without bound.
    depth = getattr(_NEST, "depth", 0)
    if depth >= MAX_NEST_DEPTH:
        raise NestingTooDeep(f"op bodies nest deeper than {MAX_NEST_DEPTH} levels")
    _NEST.depth = depth + 1
    try:
        if version == hdr02.GRAMMAR and not isinstance(skipped, _OpNotices):
            skipped = _OpNotices(skipped)
        return _decode_ops(r, end, pen, version, skipped, table_work, count)
    finally:
        _NEST.depth = depth


def _decode_ops(r: R, end: int, pen: Pen = None, version=CORE_VERSION, skipped=None,
                table_work=None, count=None):
    if table_work is None:
        table_work = [MAX_TABLE_WORK]
    pen = pen or Pen()
    v02 = version == hdr02.GRAMMAR
    page = 0
    ops = []
    notices = skipped if isinstance(skipped, _OpNotices) else None
    # The header counts top-level wire ops, including ones skipped by a codec.
    while r.p < end and count != 0:
        if notices is not None:
            notices.wire_ops += 1
        if count is not None:
            count -= 1
        code = r.u8()
        if v02 and code == v02_ops.CLASS:
            page = r.u()
            continue
        if v02 and code in v02_tables.FUSED:
            names = v02_tables.FUSED[code]
            r.charge(len(names) - 1)
            for name in names:
                ops.append(_decode_fields(name, BY_NAME[name][1], r, pen, version, skipped, table_work, page))
            continue
        alpha_code = v02_tables.ALPHA_OF_V02.get(code) if v02 else code
        if v02 and code == v02_ops.USEG:
            alpha_code = BY_NAME["USE"][0]
        entry = BY_CODE.get(alpha_code)
        if v02 and code in V02_NATIVE:
            name = V02_NATIVE[code]
            entry = (name, BY_NAME[name][1])
        if entry is None:
            # Unknown skippable ops carry a length prefix in both grammars.
            skippable = (v02_tables.SKIPPABLE_LO <= code <= v02_tables.SKIPPABLE_HI
                         if v02 else version > CORE_VERSION)
            if skippable:
                try:
                    n = r.u()
                    if n < 0 or r.p + n > end:
                        raise ValueError("overrun")
                    r.raw(n)
                    if skipped is not None:
                        skipped.append(code)
                    continue
                except ReceiveWorkLimit:
                    raise
                except Exception as exc:
                    if count is not None:
                        raise ValueError("invalid palette op length") from exc
                    r.p = end
                    if skipped is not None:
                        skipped.append(code)
                    break
            error = ScribeReject if v02 else ValueError
            raise error(f"unknown opcode 0x{code:02x} at {r.p-1} (reserved; stream invalid)")
        name, fields = entry
        if name in CODEC:
            n = r.u()
            if r.p + n > end:
                raise ValueError("op length overruns its chunk")
            body = r.raw(n)
            if name == "SSTYLE":
                if skipped.style_rows >= lstyle.MAX_ROWS:
                    skipped.style_notices.add(lstyle.ROW_LIMIT_NOTE)
                    continue
                skipped.style_rows += 1
            try:
                if name == "SCHEM":
                    args = CODEC[name][1](R(body, fuel=r.fuel), table_work=table_work, v02=v02)
                else:
                    args = CODEC[name][1](R(body, fuel=r.fuel))
            except (DecodeSchematicLimit, ReceiveWorkLimit, DecodeTextLimit, DecodeTextArithmetic):
                raise
            except lstyle.StyleLimit as exc:
                skipped.style_notices.add(str(exc))
                continue
            except Exception as e:             # a body we cannot parse: skip it by length
                if skipped is not None:
                    skipped.append(code)
                continue
            ops.append((name, *args))
            continue
        use_page = 0 if v02 and code == v02_ops.USEG else page
        ops.append(_decode_fields(name, fields, r, pen, version, skipped, table_work, use_page))
    if count:
        raise ValueError("read past end")
    return ops


def _decode_fields(name, fields, r, pen, version, skipped, table_work, page):
    args = []
    for i, f in enumerate(fields):
        if version == hdr02.GRAMMAR and name == "USE" and i == 0:
            g = 128 * page + r.u()
            if g >= 1 << 64:
                raise DecodeArithmeticLimit("decoded arithmetic is outside supported bounds")
            a = v02_ops.alpha_id(g)
            if a == g and (g in v02_tables.GLOBAL_OF_LEGACY or v02_tables.UNDEFINED_LO <= g < v02_tables.UNDEFINED_HI):
                raise ScribeReject(f"USE id {g} cannot be represented in the alpha IR without aliasing another symbol")
            args.append(a)
        elif f == "u":
            args.append(r.u())
        elif f == "s":
            args.append(r.s())
        elif f == "b":
            args.append(r.u8())
        elif f == "str":
            args.append(r.str())
        elif f == "P":
            x = _checked_i64(pen.x + r.s())
            y = _checked_i64(pen.y + r.s())
            pen.x, pen.y = x, y
            args.append((x, y))
        elif f in ("C3", "Q2", "S2"):
            lay, n = LAYOUTS[f]
            args.append(_single_dec(lay, n, r, pen))
        elif f == "L":
            args.append([g[0] for g in _dec_chain(r, pen, L_PT, 1)])
        elif f in ("LC3", "LQ2", "LS2"):
            lay, n = LAYOUTS[f]
            args.append(_dec_chain(r, pen, lay, n))
        elif f == "ulist":
            args.append(tuple(r.u() for _ in range(r.u())))
        elif f == "stops":
            args.append([(r.u8(), r.u()) for _ in range(r.u())])
        elif f == "TBL":
            flags = r.u8()
            ncols, nrows, rowh = r.u(), r.u(), r.u()
            _charge_table_work(table_work, ncols, nrows)
            r.charge(ncols * nrows + ncols + nrows)
            colw = [r.u() for _ in range(ncols)]
            cells = []
            for _ in range(nrows):
                row = []
                for _ in range(ncols):
                    h = r.u()
                    if h & 1:
                        row.append(("F", h >> 1))
                    else:
                        row.append(r.raw(h >> 1).decode())
                cells.append(row)
            args.append((flags, colw, rowh, cells))
        elif f == "ops":
            body = r.raw(r.u())
            args.append(decode_ops(R(body, fuel=r.fuel), len(body), Pen(), version, skipped, table_work=table_work))
        elif f == "NOTES":
            ns = []
            pv = 100
            for _ in range(r.u()):
                dt = r.u()
                nb = r.u8()
                if nb & 0x80:
                    pv = r.u8()
                ns.append((dt, nb & 0x7F, pv, r.u()))
            args.append(ns)
        elif f == "keys":
            ks = []
            pt = pv = 0
            for _ in range(r.u()):
                pt = _checked_i64(pt + _checked_i64(r.u()))
                pv = _checked_i64(pv + r.s())
                ks.append((pt, pv))
            args.append(ks)
        else:
            args.append(dec_field(r, f))
    if name == "TIMELINE" and _timeline_ms(args[0]) is None:
        raise DecodeArithmeticLimit("decoded arithmetic is outside supported bounds")
    if name == "SHIFT":
        if args[0] >= 1 << 32:
            raise DecodeArithmeticLimit("decoded arithmetic is outside supported bounds")
        pen.shift = args[0]
    if name == "HATCH" and version == hdr02.GRAMMAR and args[1] in (7, 8):
        args.append(r.s())
    return (name, *args)


# ------------------------------------------------- generic field types
def _enc_deltas(w, vals):
    """signed list: header u(count << 1 | nibble); nibble mode packs 2 values per byte."""
    nib = _nib_ok(vals)
    w.u(len(vals) << 1 | (1 if nib else 0))
    if nib:
        v = list(vals) + ([0] if len(vals) % 2 else [])
        for i in range(0, len(v), 2):
            w.u8(((v[i] & 0xF) << 4) | (v[i + 1] & 0xF))
    else:
        for d in vals:
            w.s(d)


def _dec_deltas(r):
    h = r.u()
    n, nib = h >> 1, h & 1
    if not nib:
        return [r.s() for _ in range(n)]
    out = []
    while len(out) < n:
        b = r.u8()
        for x in (b >> 4, b & 0xF):
            out.append(x - 16 if x > 7 else x)
    return out[:n]


def _pts_to_deltas(pts, dim, q=1):
    prev = (0,) * dim
    out = []
    for p in pts:
        for i in range(dim):
            d = p[i] - prev[i]
            assert d % q == 0, (p, q)
            out.append(d // q)
        prev = p
    return out


def _deltas_to_pts(vals, dim, q=1):
    prev = [0] * dim
    out = []
    for i in range(0, len(vals), dim):
        prev = [_checked_i64(prev[k] + _checked_i64(vals[i + k] * q)) for k in range(dim)]
        out.append(tuple(prev))
    return out


KV_STR = 1          # kv key bit 0 = value is a string, else a signed integer


def enc_field(w, f, a):
    if f == "h4":
        assert len(a) == 4
        w.raw(a)
    elif f == "bytes":
        w.u(len(a)); w.raw(a)
    elif f == "kv":
        w.u(len(a))
        for k, v in a:
            w.u(k)
            if k & KV_STR:
                w.str(v)
            else:
                w.s(v)
    elif f == "rows":
        w.u(len(a))
        for row in a:
            enc_field(w, "kv", row)
    elif f == "slist":
        _enc_deltas(w, _pts_to_deltas([(v,) for v in a], 1))
    elif f == "SER":
        w.u(len(a))
        for name, vals in a:
            w.str(name)
            enc_field(w, "slist", vals)
    elif f == "PL":
        if len(a) == 0:
            w.u(0)
        else:
            _enc_chain(w, Pen(), [(p,) for p in a], L_PT)
    elif f == "P3L":
        n = len(a)
        w.u(n)
        if n:
            _enc_deltas(w, _pts_to_deltas(a, 3))
    elif f == "P3LL":
        w.u(len(a))
        for pl in a:
            enc_field(w, "P3L", pl)
    elif f == "FL":
        w.u(len(a))
        prev = 0
        for face in a:
            w.u(len(face))
            for i in face:
                w.s(i - prev); prev = i
    elif f == "GL":
        q, pts = a
        w.u8(q)
        _enc_deltas(w, _pts_to_deltas(pts, 2, 1 << q))
    else:
        raise ValueError(f)


def dec_field(r, f):
    if f == "h4":
        return r.raw(4)
    if f == "bytes":
        return r.raw(r.u())
    if f == "kv":
        out = []
        for _ in range(r.u()):
            k = r.u()
            out.append((k, r.str() if k & KV_STR else r.s()))
        return out
    if f == "rows":
        return [dec_field(r, "kv") for _ in range(r.u())]
    if f == "slist":
        return [p[0] for p in _deltas_to_pts(_dec_deltas(r), 1)]
    if f == "SER":
        return [(r.str(), dec_field(r, "slist")) for _ in range(r.u())]
    if f == "PL":
        p = r.p
        if r.b[p] == 0:
            r.p += 1
            return []
        return [g[0] for g in _dec_chain(r, Pen(), L_PT, 1)]
    if f == "P3L":
        n = r.u()
        return _deltas_to_pts(_dec_deltas(r), 3) if n else []
    if f == "P3LL":
        return [dec_field(r, "P3L") for _ in range(r.u())]
    if f == "FL":
        out = []
        prev = 0
        for _ in range(r.u()):
            face = []
            for _ in range(r.u()):
                prev = _checked_i64(prev + r.s()); face.append(prev)
            out.append(face)
        return out
    if f == "GL":
        q = r.u8()
        return (q, _deltas_to_pts(_dec_deltas(r), 2, _coordinate_scale(q)))
    raise ValueError(f)


# ---------------------------------------------------------- chunk framing

def chunk_payload(c: Chunk, *, version=CORE_VERSION, fusion=True, classes=True) -> bytes:
    w = W(version, fusion=fusion, classes=classes)
    if c.type == "H":
        w.u(c.w); w.u(c.h); w.u(c.bg)
        encode_ops(c.ops, w)
    elif c.type == "D":
        w.u8(c.pass_)
        encode_ops(c.ops, w)
    elif c.type == "T":
        w.u(c.tid); w.u(c.w); w.u(c.h); w.u(c.bg)
        encode_ops(c.ops, w)
    elif c.type in ("S", "A", "u", "r"):
        encode_ops(c.ops, w)
    elif c.type == "F":
        w.u(c.tid)
        w.raw(struct.pack(">H", c.tcrc))
        w.u(len(c.values))
        for v in c.values:
            w.str(v)
    elif c.type == "G":
        w.u(c.page); w.str(c.title)
    elif c.type in ("X", "x", "p") or c.type not in CHUNK_TYPES:
        if c.type in ("X", "x"):
            w.u(c.ext_id)
        w.raw(c.data)
    else:
        raise ValueError(c.type)
    return bytes(w.b)


def parse_payload(t: str, p: bytes, version=CORE_VERSION, skipped=None, *, table_work=None, fuel=None,
                  pass_zero=False) -> Chunk:
    r = R(receive_bytes(p), fuel=fuel)
    p = r.b
    c = Chunk(t)
    if t == "H":
        c.w, c.h, c.bg = r.u(), r.u(), r.u()
        c.ops = decode_ops(r, len(p), version=version, skipped=skipped, table_work=table_work)
    elif t == "D":
        c.pass_ = 0 if pass_zero else r.u8()
        c.ops = decode_ops(r, len(p), version=version, skipped=skipped, table_work=table_work)
    elif t == "T":
        # Compute from the received logical payload, not normalized operations.
        r.charge(len(p))
        c.received_tcrc = crc16(p)
        c.tid, c.w, c.h, c.bg = r.u(), r.u(), r.u(), r.u()
        c.ops = decode_ops(r, len(p), version=version, skipped=skipped, table_work=table_work)
    elif t in ("S", "A", "u", "r"):
        c.ops = decode_ops(r, len(p), version=version, skipped=skipped, table_work=table_work)
    elif t == "G":
        c.page, c.title = r.u(), r.str()
    elif t in ("X", "x"):
        c.ext_id = r.u()
        c.data = bytes(p[r.p:])
    elif t == "p" or t not in CHUNK_TYPES:
        c.data = bytes(p)
    elif t == "F":
        c.tid = r.u()
        c.tcrc = struct.unpack(">H", r.raw(2))[0]
        c.values = [r.str() for _ in range(r.u())]
    return c


KNOWN_EXT = set()          # registry ids this decoder implements (none in the reference decoder)


def _find_xopm(ops):
    for op in ops:
        if op[0] == "XOPM" and op[1] not in KNOWN_EXT:
            return op[1]
        for a in op[1:]:
            if isinstance(a, list) and a and isinstance(a[0], tuple) and isinstance(a[0][0], str) and a[0][0] in BY_NAME:
                x = _find_xopm(a)
                if x is not None:
                    return x
    return None


# ---- compression: per chunk (on the air and in files). There is no whole-stream container.
# cmode 0 = raw, 1 = zstd, 2 = zstd + standard dictionary (library 4)
COMP_RAW, COMP_ZSTD, COMP_ZSTD_DICT = 0, 1, 2
CHUNK_COMP_FLAG = 0x80          # type byte bit 7: payload is cmode-prefixed zstd


class ScribeUndecodable(ValueError):
    """A compressed unit cannot be opened (usually a missing dictionary).
    This is a notice, not a stream reject: other chunks may still render."""


def _zstd_comp(data: bytes, dict_bytes=None, level=19) -> bytes:
    import zstandard as zstd
    d = zstd.ZstdCompressionDict(dict_bytes) if dict_bytes else None
    return zstd.ZstdCompressor(level=level, dict_data=d, write_checksum=False,
                               write_content_size=False, write_dict_id=False).compress(data)


# SPEC 21 resource limits (docs/adr/0009). Every number here is enforced by both reference decoders
# (app/core/src/decode.rs has the same constants) and exercised by a vector in conformance/invalid/.
MAX_CHUNKS = 16384                  # chunks read from one stream; the rest is ignored with a notice
CHUNK_INFLATE_MAX = 1 << 20         # one chunk never inflates past 1 MiB ...
CHUNK_INFLATE_RATIO = 64            # ... or 64 x its compressed size ...
CHUNK_INFLATE_FLOOR = 64 * 1024     # ... but a chunk may always reach 64 KiB, so small chunks still open
STREAM_INFLATE_RATIO = 64           # all chunks of one stream together inflate to at most
STREAM_INFLATE_FLOOR = 1 << 20      # max(1 MiB, 64 x the stream length)
MAX_NEST_DEPTH = 32                 # nested op bodies (SYMDEF, REPEAT, PATTERN, ...) inside one chunk


class NestingTooDeep(ValueError):
    """A chunk whose op bodies nest deeper than MAX_NEST_DEPTH. The chunk is framed correctly, so the
    decoder lists it as undecodable and goes on with the next chunk."""


def chunk_inflate_cap(compressed_len: int) -> int:
    """SPEC 21: min(1 MiB, max(64 KiB, 64 x compressed length))."""
    return min(max(CHUNK_INFLATE_RATIO * compressed_len, CHUNK_INFLATE_FLOOR), CHUNK_INFLATE_MAX)


def stream_inflate_budget(stream_len: int) -> int:
    """SPEC 21: max(1 MiB, 64 x stream length), shared by every compressed chunk of the stream."""
    return max(STREAM_INFLATE_FLOOR, STREAM_INFLATE_RATIO * stream_len)


def _zstd_decomp(data: bytes, dict_bytes=None, budget=None, fuel=None) -> bytes:
    import zstandard as zstd
    d = zstd.ZstdCompressionDict(dict_bytes) if dict_bytes else None
    # Reading one byte past the cap tells "too big" from "exactly the cap" without ever holding the
    # bomb in memory.
    cap = chunk_inflate_cap(len(data))
    stream_limited = budget is not None and budget < cap
    if stream_limited:
        cap = budget
    if fuel is not None:
        # Charge the attempted input and maximum output before entering native code;
        # failures cannot refund it or make a retry free.
        fuel.charge(len(data) + cap + 1)
    params = zstd.get_frame_parameters(data)
    if (params.window_size > CHUNK_INFLATE_MAX or
            params.content_size not in (zstd.CONTENTSIZE_UNKNOWN, zstd.CONTENTSIZE_ERROR)
            and params.content_size > cap):
        raise ValueError("zstd expands past the receive limit (declared window or content size)")
    # stream_reader can buffer input beyond the frame. Locate its exact end
    # from the block headers before handing it to the bounded output reader.
    pos = zstd.frame_header_size(data)
    while pos + 3 <= len(data):
        block = int.from_bytes(data[pos:pos + 3], "little")
        block_type = (block >> 1) & 3
        if block_type == 3:
            raise ValueError("reserved zstd block type")
        pos += 3 + (1 if block_type == 1 else block >> 3)
        if block & 1:
            pos += 4 if params.has_checksum else 0
            if pos != len(data):
                raise ValueError("zstd frame length differs from chunk payload")
            break
    else:
        raise ValueError("incomplete zstd frame")
    import io
    with zstd.ZstdDecompressor(dict_data=d, max_window_size=CHUNK_INFLATE_MAX).stream_reader(
            io.BytesIO(data), read_across_frames=False) as reader:
        out = reader.read(cap + 1)
    if len(out) > cap:
        if stream_limited:
            raise ValueError(f"the stream's decompression budget has {cap // 1024} KiB left and this chunk needs more")
        raise ValueError(f"it expands past the {cap // 1024} KiB limit for a chunk")
    return out


def standard_dicts() -> dict:
    """Local standard zstd dictionaries, keyed by library-4 version."""
    from .libs import REGISTRY, ROOT
    pth = ROOT / "dict/scribe_std_4k.zdict"
    if not pth.exists():
        return {}
    return {REGISTRY[4][1]: pth.read_bytes()}


def as_file(b: bytes) -> bytes:
    """Stream form -> file form (prefix the 8-byte magic). Idempotent."""
    return b if b[:len(FILE_MAGIC)] == FILE_MAGIC else FILE_MAGIC + b


def as_stream(b: bytes) -> bytes:
    """File form -> stream form (drop the magic). Idempotent. Raises on a damaged magic."""
    if b[:1] == b"\x89":
        if b[:len(FILE_MAGIC)] != FILE_MAGIC:
            raise ValueError("damaged SCRIBE file magic (line endings or the high bit changed in transfer; "
                             "send it as binary)")
        return b[len(FILE_MAGIC):]
    return b


def _template_encode_work(v, fuel, depth=0):
    """Pre-admit canonical serialization without building a shadow operand tree."""
    if depth > 4 * MAX_NEST_DEPTH:
        raise ValueError("template nesting exceeds the render limit")
    # Cover the header/operand visit and bounded varint/point staging.
    fuel.charge(24)
    if isinstance(v, str):
        # UTF-8 (up to four bytes per scalar), text-code trial, and copying.
        fuel.charge(16 * len(v))
    elif isinstance(v, (bytes, bytearray)):
        fuel.charge(4 * len(v))
    elif isinstance(v, (tuple, list)):
        for item in v:
            _template_encode_work(item, fuel, depth + 1)
    elif isinstance(v, dict):
        for key, value in v.items():
            _template_encode_work(key, fuel, depth + 1)
            _template_encode_work(value, fuel, depth + 1)
    elif not isinstance(v, (int, float, type(None))):
        raise ValueError("unsupported template operand")


def template_crc(c: Chunk, *, fuel=None, version=None) -> int:
    """CRC of the template payload. version=None keeps the alpha spelling; version=2 is the
    grammar-2 payload, which is what a grammar-2 F chunk binds to."""
    if fuel is not None:
        _template_encode_work((c.tid, c.w, c.h, c.bg, c.ops), fuel)
    payload = chunk_payload(c) if version is None else chunk_payload(c, version=version)
    if fuel is not None:
        fuel.charge(len(payload))
    return crc16(payload)


def _frame(typ: str, payload: bytes, cmode=0, dict_bytes=None, dict_version=1, with_crc=True) -> bytes:
    p, flag = payload, 0
    if cmode:
        w = W(); w.u(cmode)
        if cmode == COMP_ZSTD_DICT:
            w.u(dict_version)
            w.raw(_zstd_comp(payload, dict_bytes))
        elif cmode == COMP_ZSTD:
            w.raw(_zstd_comp(payload, None))
        else:
            raise ValueError(f"unknown cmode {cmode}")
        p, flag = bytes(w.b), CHUNK_COMP_FLAG
    w = W()
    w.u8(ord(typ) | flag)
    w.u(len(p))
    w.raw(p)
    if with_crc:
        w.raw(struct.pack(">H", crc16(bytes(w.b))))
    return bytes(w.b)


def frame_chunk(c: Chunk, with_crc=True, cmode=None, dict_bytes=None, dict_version=1) -> bytes:
    if cmode is None:
        cmode = getattr(c, "cmode", 0) or 0
        dv = getattr(c, "dict_version", 0) or dict_version
    else:
        dv = dict_version
    d = dict_bytes
    if cmode == COMP_ZSTD_DICT and d is None:
        d = standard_dicts().get(dv)
        if d is None:
            raise ScribeUndecodable(f"cannot encode cmode 2: zstd dictionary v{dv} not available locally")
    return _frame(c.type, chunk_payload(c), cmode, d, dv, with_crc)


def pack_chunk(c: Chunk, compress, dict_bytes=None, dict_version=1, with_crc=True) -> bytes:
    """Pick the smallest encoding allowed by `compress` and return the framed bytes.
    compress: None/'none' (honor c.cmode), 'robust' (min of raw, plain zstd),
    'dict' (min of raw, zstd, zstd+dict)."""
    if not compress or compress == "none":
        return frame_chunk(c, with_crc, dict_bytes=dict_bytes, dict_version=dict_version)
    return _pack_payload(c.type, chunk_payload(c), compress, dict_bytes, dict_version, with_crc)


def _pack_payload(typ, raw, compress, dict_bytes, dict_version, with_crc):
    if not compress or compress == "none":
        return _frame(typ, raw, with_crc=with_crc)
    modes = [COMP_RAW, COMP_ZSTD]
    if compress == "dict" and dict_bytes:
        modes.append(COMP_ZSTD_DICT)
    best = None
    for m in modes:
        b = _frame(typ, raw, m, dict_bytes, dict_version, with_crc)
        if best is None or len(b) < len(best[0]):
            best = (b, m)
    return best[0]


_TEXT_OPS = {"TEXT", "FIELD", "TABLE", "TEXTPATH", "CHART", "GEOMARK"}


def compute_caps(doc, advisory=None) -> int:
    """Capability flags for a document. advisory=True also sets the advisory bits (ADVISORY_CAPS);
    None (default) takes doc.advisory_caps, which defaults to False."""
    caps = 0

    def walk(ops):
        nonlocal caps
        for op in ops:
            n = op[0]
            if n in _TEXT_OPS:
                caps |= 1
            caps |= OP_CAPS.get(n, 0)
            if n.startswith("M3_"):
                caps |= 16
            if n in ("MAPVIEW", "GEOPATH", "GEOMARK", "GROUNDTRACK"):
                caps |= 64
            if n == "IMAGE":
                caps |= 128
            if n == "LINK":
                caps |= 256
            if n in ("SIG", "HASH"):
                caps |= 1024
            if n == "XOPM":
                caps |= 2048
            if n == "XOP" and op[1] == 64:
                caps |= 8192            # dimension annotations (dims.py); advisory, see ADVISORY_CAPS
            for a in op[1:]:
                if isinstance(a, list) and a and isinstance(a[0], tuple) and isinstance(a[0][0], str) \
                        and a[0][0] in BY_NAME:
                    walk(a)
    for c in doc:
        t = c.type
        caps |= {"T": 2, "F": 2 | 1, "A": 4, "u": 8, "r": 32, "G": 512, "X": 2048}.get(t, 0)
        if t not in CHUNK_TYPES and is_critical(t):
            caps |= 2048
        if t == "p":
            caps |= 16384               # REF chunk (refs.py); advisory
        if t == "x" and getattr(c, "ext_id", None) == 65:
            caps |= 32768               # equipment dictionary list (equip.py); advisory
        if t == "x" and getattr(c, "ext_id", None) == 66:
            caps |= 65536               # lexicon-coded text (lexicon.py); advisory
        if t == "x" and getattr(c, "ext_id", None) == 67:
            caps |= 131072              # template by reference (tplref.py); advisory
        if t == "x" and getattr(c, "ext_id", None) == 68:
            caps |= 262144              # form record (forms.py, SPEC 32.6); advisory
        walk(c.ops)
    if advisory is None:
        advisory = getattr(doc, "advisory_caps", False)
    if not advisory:
        caps &= ~ADVISORY_CAPS
    return caps


def write_header(w, doc):
    """Write the selected grammar's stream header without the file magic."""
    if getattr(doc, "grammar", None) == hdr02.GRAMMAR:
        canvas, _ = _canvas02(doc)
        hdr02.write_header(w, doc, canvas, getattr(doc, "nocrc", False) is True)
        return
    v = getattr(doc, "version", CORE_VERSION)
    assert 0 < v < 0x80, v
    w.u8(v)
    caps = getattr(doc, "caps", None)
    w.u(compute_caps(doc) if caps is None else caps)
    write_libset(w, doc, getattr(doc, "libset", DEFAULT_LIBSET))


def write_libset(w, doc, libset, *, v02=False):
    w.u(libset)
    if libset == 0:
        libs = getattr(doc, "libs", ())
        w.u(len(libs))
        for lid, ver, h2 in libs:
            hint = bytes(h2)
            if v02 and len(hint) < 2:
                raise ValueError("lib hash")
            w.u(lid)
            w.u(ver)
            w.raw(hint[:2] if v02 else hint)


def read_header(r, doc, supported=ALL_CAPS, policy="reject", caps_rule="classed", *,
                reject_alpha=False, skipped=None, table_work=None):
    """caps_rule "classed" (SPEC 3.1.1, default): an unknown bit is ignorable when its index is 14..29 and
    must-understand otherwise. "legacy" is the behaviour before 3.1.1: every unknown bit is must-understand
    (kept so the compatibility tests can play an old receiver)."""
    byte = r.u8()
    if reject_alpha and byte == 1:
        raise ScribeReject("old format (0.1)")
    doc.version = byte
    warn = []
    effective = policy
    known_caps = ALL_CAPS
    if hdr02.is_v02(byte):
        doc.version = doc.grammar = hdr02.GRAMMAR
        doc.nocrc = bool(byte & hdr02.NOCRC)
        doc.lite = bool(byte & hdr02.LITE)
        libs = []
        header = hdr02.read_header(r, byte, libs, skipped=skipped, table_work=table_work)
        doc.caps, doc.libset, doc.libs = header.caps, header.libset, tuple(libs)
        if header.canvas is not None:
            doc.canvas = header.canvas
        if header.crc_error:
            warn.append(header.crc_error)
        elif header.entries is not None:
            try:
                doc.msg, notices = hdr02.decode_message(header.entries, r.fuel)
                warn.extend(notices)
            except ReceiveWorkLimit:
                raise
            except ValueError:
                warn.append(hdr02.DAMAGED)
        # Slice 1's reference capability table ends at the REF bit.
        known_caps = (1 << 15) - 1
    else:
        if doc.version > CORE_VERSION:
            warn.append(f"Core version {doc.version} (this decoder: {CORE_VERSION}). "
                        f"Some content may be missing. Upgrade recommended.")
            effective = "best-effort"          # never reject a newer core; skip by length
        elif doc.version < CORE_VERSION:
            warn.append(f"Core version {doc.version} (this decoder: {CORE_VERSION}).")
        doc.caps = r.u()
        doc.libset = r.u()
        if doc.libset == 0:
            count = r.u()
            # Every explicit library entry needs two varints and a two-byte hash.
            if count > (min(r.end, len(r.b)) - r.p) // 4:
                raise ValueError("short read")
            doc.libs = tuple((r.u(), r.u(), r.raw(2)) for _ in range(count))
    missing = doc.caps & ~supported
    doc.unsupported = missing           # capabilities the sender used and this decoder lacks
    for name, (bit, must) in CAPS.items():
        if missing & bit:
            if must and effective == "reject":
                raise ScribeReject(f"needs capability '{name}'")
            warn.append(f"This receiver does not support {name} content: it is skipped or drawn as a placeholder. "
                        f"Upgrade recommended.")
    unknown = doc.caps & ~(supported if caps_rule == "legacy" else known_caps)    # legacy: what it supports is all it knows
    optional = 0 if caps_rule == "legacy" else unknown & OPTIONAL_CAP_MASK
    required = unknown & ~optional
    if required:
        msg = f"unknown capability bits 0x{required:x}"
        if effective == "reject":
            raise ScribeReject(msg)
        warn.append(msg)
    if optional:
        warn.append(f"This message uses optional capability bits 0x{optional:x} that this receiver does not know: "
                    f"that content is skipped. Upgrade recommended.")
    from .libs import check_libset
    warn += check_libset(doc)              # library mismatch never rejects
    if effective == "reject" and getattr(doc, "canvas", None) is not None:
        xm = _find_xopm(doc.canvas["ops"])
        if xm is not None:
            raise ScribeReject(f"unknown must-understand extension op {xm}")
    doc.warnings = tuple(warn)
    return effective


def set_caps(b: bytes, remove: int = ADVISORY_CAPS, add: int = 0) -> bytes:
    """Rewrite only established advisory advertisements on a verified unsigned V1 stream.

    Other bits are not safe to edit merely because SCRIBE-ID1 excludes the field.
    Keep exact bytes for a no-op, including an accepted non-minimal representation.
    """
    b = receive_bytes(b)
    raw = as_stream(b)
    r = R(raw)
    ver = r.u8()
    caps = r.u()
    target = (caps & ~remove) | add
    if target == caps:
        return b
    if (caps ^ target) & ~ADVISORY_CAPS:
        raise ValueError("only established advisory capability bits may be rewritten")
    if ver != CORE_VERSION:
        raise ValueError("cannot rewrite capability bits for an unfamiliar version")

    # Validate outer framing before inspecting recorded ops. A signed prefix
    # must stay byte-for-byte intact, even when the sender's SIG cap is absent
    # or the verifier does not know the key. Fail closed when records cannot be
    # inspected, rather than rewriting a possibly protected prefix.
    from .refs import full_digest
    full_digest(raw)
    report = []
    doc = decode(raw, report=report, policy="reject")
    if (doc.undecodable or any(state.startswith("error") for _, state in report)
            or any(w.startswith("Skipped ") for w in doc.warnings)):
        raise ValueError("cannot safely inspect signed-prefix status")

    def has_sig(ops):
        for name, *args in ops:
            if name == "SIG":
                return True
            for arg in args:
                if isinstance(arg, list) and arg and isinstance(arg[0], tuple) and isinstance(arg[0][0], str):
                    if has_sig(arg):
                        return True
        return False

    if any(has_sig(c.ops) for c in doc):
        raise ValueError("cannot rewrite a stream that carries a signed prefix")
    w = W()
    w.u(target)
    return b[:len(b) - len(raw)] + bytes([ver]) + bytes(w.b) + raw[r.p:]


def _bind02(chunks, fusion=True, classes=True):
    """Authored F chunks carry the alpha template CRC. In grammar 2 the binding is the CRC of the
    grammar-2 template payload, so rewrite those F chunks (a copy; the caller's chunks are unchanged).
    Received chunks keep their carried binding."""
    import copy
    templates = {}
    for c in chunks:
        if c.type == "T" and c.received_tcrc is None:
            templates.setdefault(c.tid, []).append(c)
    out = []
    for c in chunks:
        # A tid can be reused by a later T chunk, so match the template whose alpha CRC the F carries.
        for t in templates.get(c.tid, []) if c.type == "F" else []:
            try:
                alpha = template_crc(t)
            except RequiresGrammar2:
                # A native template is bound to its default grammar-2 payload.
                alpha = crc16(chunk_payload(t, version=hdr02.GRAMMAR))
            new = crc16(chunk_payload(t, version=hdr02.GRAMMAR, fusion=fusion, classes=classes))
            if c.tcrc == alpha and new != alpha:
                c = copy.copy(c)
                c.tcrc = new
                break
        out.append(c)
    return out


def _canvas02(doc):
    canvas = getattr(doc, "canvas", None)
    if doc and doc[0].type == "H":
        if canvas is not None:
            raise ValueError("two canvases")
        h = doc[0]
        return dict(w=h.w, h=h.h, bg=h.bg, ops=h.ops), doc[1:]
    return canvas, doc


def _encode02(doc, with_crc, header, compress, dict_bytes, dict_version, file, fusion, classes):
    canvas, chunks = _canvas02(doc)
    chunks = _bind02(chunks, fusion, classes)
    bindings = {(c.tid, c.tcrc) for c in chunks if c.type == "F"}
    with_crc = with_crc and getattr(doc, "nocrc", False) is not True
    w = W(hdr02.GRAMMAR, fusion=fusion, classes=classes)
    if header:
        if file:
            w.raw(FILE_MAGIC)
        if isinstance(canvas, dict) and isinstance(canvas.get("ops", []), list):
            from .recipes import pin_canvas
            canvas = pin_canvas(canvas, chunks)
        hdr02.write_header(w, doc, canvas, not with_crc)
    for c in chunks:
        typ = c.type
        if typ == "D":
            draw = w.child()
            if c.pass_:
                typ = "L"
                if type(c.pass_) is not int or not 0 <= c.pass_ < 256:
                    raise ValueError(f"byte out of range: {c.pass_}")
                draw.u8(c.pass_)
            encode_ops(c.ops, draw)
            payload = bytes(draw.b)
        else:
            if typ in ("H", "L"):
                raise ValueError("invalid logical chunk for grammar 2")
            payload = chunk_payload(c, version=hdr02.GRAMMAR, fusion=fusion, classes=classes)
            if typ == "T" and bindings and c.received_tcrc is not None:
                canonical = crc16(payload)
                if canonical != c.received_tcrc and (
                    (c.tid, c.received_tcrc) in bindings or (c.tid, canonical) in bindings
                ):
                    raise ValueError("canonical encoding would change a form binding; "
                                     "edit the received template with its receipt")
        w.raw(_pack_payload(typ, payload, compress, dict_bytes, dict_version, with_crc))
    return bytes(w.b)


def encode(doc, with_crc=True, header=True, compress=None, dict_bytes=None, dict_version=1, file=None, *,
           fusion=True, classes=True, trim=False) -> bytes:
    """Write a SCRIBE stream.
    doc.grammar == 2 selects grammar-2 framing. header=False emits bare chunks for measurements.
    trim=True applies the grammar-2 on-air trims before choosing the shorter encoding.
    fusion and classes independently enable grammar-2 fused opcodes and CLASS page selection.
    file=True: prepend the 8-byte file magic (file form); None = whatever the document was read as.
    compress: None (raw for grammar 2, carried cmode for alpha), "robust" (per chunk, whichever of raw or
    plain zstd is smaller; survives a dictionary mismatch), "dict" (per chunk, also consider zstd+dict)."""
    if compress == "dict" and dict_bytes is None:
        dict_bytes = standard_dicts().get(dict_version)
    if file is None:
        file = getattr(doc, "form", "stream") == "file"
    from .morph import bind_for_encode
    doc = bind_for_encode(doc)
    if getattr(doc, "grammar", None) == hdr02.GRAMMAR:
        if trim:
            from .airtrim import trim_for_air
            trimmed = trim_for_air(doc, header=header)
            args = with_crc, header, compress, dict_bytes, dict_version, file, fusion, classes
            # Removing a repeated operand can make a compressed frame larger.
            return min((_encode02(card, *args) for card in (trimmed, doc)), key=len)
        return _encode02(doc, with_crc, header, compress, dict_bytes, dict_version, file, fusion, classes)
    w = W()
    if header:
        write_header(w, doc)
    out = bytearray(FILE_MAGIC if (file and header) else b"") + bytearray(w.b)
    for c in doc:
        out += pack_chunk(c, compress, dict_bytes, dict_version, with_crc)
    return bytes(out)


def decode(b: bytes, with_crc=True, header=True, report=None, policy="reject",
           supported=ALL_CAPS, dicts=None, caps_rule="classed", *, reject_alpha=False, _fuel=None):
    """Decode a stream. Chunks failing CRC or a missing zstd dictionary are skipped.
    report (list) receives (chunk_type, status) tuples.
    policy "reject": raise ScribeReject for unknown must-understand content (caps,
    critical chunk types, XOPM ops) on a same-version stream. Library or dictionary
    mismatch, and a core version newer than this decoder, never reject: the decoder
    renders what it can and records notices on doc.warnings / doc.undecodable.
    "best-effort": also keep going past unknown extensions and cap bits.
    Files start with FILE_MAGIC. Streams start with the grammar byte. Set reject_alpha=True to
    require migration of alpha input. header=False reads bare alpha chunks."""
    b = receive_bytes(b)
    if dicts is None:
        dicts = standard_dicts()
    form = "stream"
    if header and b[:1] == b"\x89":
        if b[:len(FILE_MAGIC)] != FILE_MAGIC:
            raise ValueError("damaged SCRIBE file magic (line endings or the high bit changed in transfer; "
                             "send it as binary)")
        b = b[len(FILE_MAGIC):]
        form = "file"
    fuel = ReceiveFuel() if _fuel is None else _fuel
    r = R(b, fuel=fuel)
    doc = Doc()
    doc.form = form
    effective = policy
    from .notice import SkippedOps
    skipped_ops = SkippedOps()
    op_notices = _OpNotices(skipped_ops)
    table_work = [MAX_TABLE_WORK]
    if header:
        effective = read_header(r, doc, supported, policy, caps_rule, reject_alpha=reject_alpha,
                                skipped=op_notices, table_work=table_work)
    v02 = getattr(doc, "grammar", None) == hdr02.GRAMMAR
    op_version = doc.version
    if v02:
        with_crc = not doc.nocrc
    warn = list(doc.warnings)
    refused_library_update = False
    undec = []
    seen = 0
    inflate_left = stream_inflate_budget(len(b))
    while r.more():
        seen += 1
        if seen > MAX_CHUNKS:
            warn.append(f"The stream has more than {MAX_CHUNKS} chunks; the rest is ignored.")
            break
        start = r.p
        try:
            fuel.charge(1)
            typ_b = r.u8()
            compressed = typ_b & CHUNK_COMP_FLAG
            t = chr(typ_b & 0x7F)
            pass_zero = v02 and t == "D"
            later_pass = v02 and t == "L"
            if later_pass:
                t = "D"
            n = r.u()
            p = r.raw(n)
            if with_crc:
                crc = struct.unpack(">H", r.raw(2))[0]
                fuel.charge(r.p - start - 2)
                if crc != crc16(b[start:start + (r.p - start - 2)]):
                    if report is not None:
                        report.append((t, "crc-fail"))
                    continue
            cmode = dver = 0
            if compressed:
                pr = R(p, fuel=fuel)
                cmode = pr.u()
                if cmode == COMP_ZSTD_DICT:
                    dver = pr.u()
                try:
                    if cmode == COMP_ZSTD:
                        p = _zstd_decomp(p[pr.p:], None, inflate_left, fuel)
                    elif cmode == COMP_ZSTD_DICT:
                        if dver not in dicts:
                            from .libs import mismatch_notice
                            have = max(dicts) if dicts else None
                            reason = (mismatch_notice(4, dver, have) +
                                      f" Chunk '{t}' is undecodable without that dictionary.")
                            undec.append((t, reason))
                            warn.append(reason)
                            if report is not None:
                                report.append((t, "undecodable"))
                            continue
                        p = _zstd_decomp(p[pr.p:], dicts[dver], inflate_left, fuel)
                    else:
                        raise ValueError(f"unknown cmode {cmode}")
                except (ScribeUndecodable, ReceiveWorkLimit):
                    raise
                except Exception as e:
                    reason = f"Chunk '{t}' could not be decompressed (cmode {cmode}): {e}"
                    undec.append((t, reason))
                    warn.append(reason)
                    if report is not None:
                        report.append((t, "undecodable"))
                    continue
                inflate_left -= len(p)
            if v02 and (t == "H" or (later_pass and (not p or p[0] == 0))):
                raise ScribeReject("invalid grammar-2 chunk")
            if t not in CHUNK_TYPES:
                if is_critical(t) and effective == "reject":
                    raise ScribeReject(f"unknown must-understand chunk type {t!r}")
                if v02 or is_critical(t):
                    # keep a placeholder so the renderer can flag the picture as incomplete
                    c = parse_payload(t, p, version=op_version, skipped=op_notices, table_work=table_work, fuel=fuel)
                    c.cmode, c.dict_version = cmode, dver
                    doc.append(c)
                if report is not None:
                    report.append((t, "unknown-critical" if is_critical(t) else "unknown-skipped"))
                continue
            wire_ops_before = op_notices.wire_ops
            c = parse_payload(t, p, version=op_version, skipped=op_notices, table_work=table_work,
                              fuel=fuel, pass_zero=pass_zero)
            if t == "r":
                c.record_wire_ops = op_notices.wire_ops - wire_ops_before
            c.cmode, c.dict_version = cmode, dver
            if effective == "reject":
                xm = _find_xopm(c.ops)
                if xm is not None:
                    raise ScribeReject(f"unknown must-understand extension op {xm}")
                if t == "X":
                    raise ScribeReject(f"unknown must-understand extension chunk {c.ext_id}")
            doc.append(c)
            if not v02 and t == "x" and c.ext_id == 69:
                # Keep the ancillary bytes for forwarding, without interpreting the object.
                if not refused_library_update:
                    from .starter_bundle import BUNDLE_ONLY
                    warn.append("OTA library object refused. " + BUNDLE_ONLY)
                    refused_library_update = True
                if report is not None:
                    report.append((t, "library-update-refused"))
            elif report is not None:
                report.append((t, "ok"))
        except ScribeReject:
            raise
        except ReceiveWorkLimit as e:
            warn.append(str(e))
            if report is not None:
                report.append(("?", "work-limit"))
            break
        except (NestingTooDeep, DecodeArithmeticLimit, DecodeTableLimit, DecodeSchematicLimit,
                DecodeTextLimit, DecodeTextArithmetic) as e:
            # The chunk is framed correctly, so only it is lost.
            reason = f"Chunk '{t}' could not be decoded: {e}"
            undec.append((t, reason))
            warn.append(reason)
            if report is not None:
                report.append((t, "undecodable"))
            continue
        except Exception as e:  # truncated / garbage: stop
            if report is not None:
                report.append(("?", f"error {e}"))
            break
    warn.extend(sorted(op_notices.style_notices))
    if skipped_ops.count:
        warn.append(skipped_ops.message())
    doc.receive_work_left = fuel.remaining
    doc.receive_stx_left = fuel.stx_remaining
    doc.warnings = tuple(warn)
    doc.undecodable = tuple(undec)
    from .morph import realize_after_decode
    return realize_after_decode(doc)


from . import maps  # noqa: E402,F401  registers the map records and drawing ops
from . import schematic  # noqa: E402,F401  registers SCHEM (0x6A), cap 4096, library 9
from . import dims  # noqa: E402,F401  dimension annotations: XOP 64, cap 8192
from . import morph as _morph  # noqa: E402

CODEC["MORPH"] = (_morph.encode_morph, _morph.decode_morph)
CODEC["PMORPH"] = (_morph.encode_pmorph, _morph.decode_pmorph)
OP_CAPS["MORPH"] = 4
OP_CAPS["PMORPH"] = 4
