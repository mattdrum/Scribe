"""ADR 0017 section F: SCRIBE stickers (library 11), the built-in vector symbol set. 193 original vector pictures, distinct from Unicode emoji.
Ids, tiers, pack/unpack (the library's own packed format), the tint map, the skin-tone ids, the Unicode fallback and the optional emoji-art matcher."""
from stickerkit import *
from sticker_faces import FACES
from sticker_hands import HANDS
from sticker_sym import SYM
from sticker_nature import NAT

ROLES = list(PAL)                                   # role index = position (1 byte)
NEEDS_FE0F = {0x2764, 0x2600, 0x2601, 0x2744, 0x2603, 0x26A0, 0x2708, 0x261D, 0x270C, 0x26C8, 0x1F324, 0x1F327, 0x1F329, 0x1F32A, 0x1F3D4, 0x1F5A5, 0x1F399, 0x1F6F0, 0x27A1, 0x2B05, 0x2B06, 0x2B07}
TEXT_DEFAULT = NEEDS_FE0F

def recolor(shapes, m):
    out = []
    for s in shapes:
        q = dict(s)
        if q.get("f") in m: q["f"] = m[q["f"]]
        if q.get("s") in m: q["s"] = m[q["s"]]
        out.append(q)
    return out

CAT = []
def cat(lst, name_fn):
    for n, c, sh in lst: CAT.append((n, c, sh, name_fn(n)))
cat(FACES, lambda n: "faces")
cat([(n, c, s) for n, c, s in HANDS], lambda n: "hands")
names_sym = [n for n, c, s in SYM]; first_radio = names_sym.index("radio")
for i, (n, c, s) in enumerate(SYM): CAT.append((n, c, s, "hearts and symbols" if i < first_radio else "radio, tech and tools"))
names_nat = [n for n, c, s in NAT]; ia = names_nat.index("dog face"); ib = names_nat.index("hot beverage")
for i, (n, c, s) in enumerate(NAT): CAT.append((n, c, s, "weather and nature" if i < ia else ("animals" if i < ib else "food, travel and things")))
SKIN_OK = {0x270B, 0x1F44B, 0x1F596, 0x270C, 0x1F91E, 0x261D, 0x1F449, 0x1F448, 0x1F44D, 0x1F44E, 0x1F44C, 0x1F919, 0x270A, 0x1F44A, 0x1F4AA, 0x1F64F, 0x1F44F, 0x1F64C}


# ------------------------------------------------------------------ registry: ids, tiers
CORE = ["thumbs up", "folded hands", "waving hand", "handshake", "raised hand", "victory hand", "OK hand", "clapping hands",
        "grinning face", "face with tears of joy", "smiling face with smiling eyes", "winking face", "smiling face with heart-eyes", "smiling face with sunglasses", "thinking face", "crying face",
        "red heart", "fire", "check mark button", "cross mark", "warning", "star", "sparkles", "red exclamation mark", "red question mark", "red circle", "green circle", "blue circle", "right arrow", "left arrow", "up arrow", "down arrow",
        "radio", "high voltage", "satellite antenna", "battery", "electric plug", "antenna bars", "studio microphone", "headphone", "laptop", "alarm clock", "compass", "satellite", "tokyo tower (radio tower glyph)", "round pushpin", "globe", "locked", "wrench",
        "sun", "cloud", "cloud with rain", "cloud with lightning", "snowflake", "tornado", "rainbow", "droplet", "snow-capped mountain", "evergreen tree",
        "party popper", "hot beverage", "house", "automobile", "airplane"]
assert len(CORE) == 64 and len(set(CORE)) == 64
BASE_ID = 1024; TINT_OFFSET = 512; TONE_BASE = 1280; ID_END = 2047
RENAME = {"tokyo tower (radio tower glyph)": "radio tower"}
ORDER = CORE + [n for n, c, s, g in CAT if n not in CORE]
BYNAME = {n: (c, s, g) for n, c, s, g in CAT}
import re
STICKERS = []
for i, n in enumerate(ORDER):
    c, s, g = BYNAME[n]; nm = RENAME.get(n, n)
    STICKERS.append(dict(id=BASE_ID + i, name=nm, slug=re.sub(r"[^a-z0-9]+", "-", nm.lower()).strip("-"), group=g, tier="core" if n in CORE else "extended",
                         cps=c, shapes=s, skin=(len(c) == 1 and c[0] in SKIN_OK)))
TONES = [t for t in STICKERS if t["skin"]]                      # registry order; tone ids = TONE_BASE + 5 k + (tone - 1)
for k, t in enumerate(TONES): t["tone_base"] = TONE_BASE + 5 * k
BYID = {t["id"]: t for t in STICKERS}; BYCP = {t["cps"][0]: t for t in STICKERS}
def send_cps(t):
    cps = list(t["cps"])
    if len(cps) == 1 and cps[0] in NEEDS_FE0F: cps.append(0xFE0F)
    return tuple(cps)

# ------------------------------------------------------------------ pack / unpack (the prototype's own wire format for the library)
KIND = {"c": 0, "e": 1, "r": 2, "p": 3, "d": 4}; KIND_R = {v: k for k, v in KIND.items()}
def cq(x): return max(0, min(255, int(round((x + 16) * 1.75))))
def cd(b): return b / 1.75 - 16
def sz(x): return max(0, min(255, int(round(x * 2))))
def pack(shapes):
    out = bytearray([len(shapes)]); assert len(shapes) < 256
    for s in shapes:
        k = s["k"]; has_f = bool(s.get("f")); has_s = bool(s.get("s")); flag = 0
        if k == "e" and s.get("rot"): flag = 1
        if k == "r" and s.get("r"): flag = 1
        closed = k == "d" and s["d"].rstrip().endswith("Z")
        if closed: flag = 1
        out.append(KIND[k] | (has_s << 3) | ((not has_f) << 4) | (flag << 5))
        if has_f: out.append(ROLES.index(s["f"]))
        if has_s: out += bytes([ROLES.index(s["s"]), sz(s["sw"])])
        if k == "c": out += bytes([cq(s["cx"]), cq(s["cy"]), sz(s["r"])])
        elif k == "e":
            out += bytes([cq(s["cx"]), cq(s["cy"]), sz(s["rx"]), sz(s["ry"])])
            if flag: out.append(int(round((s["rot"] % 360) / 2)) % 180)
        elif k == "r":
            out += bytes([cq(s["x"]), cq(s["y"]), sz(s["w"]), sz(s["h"])])
            if flag: out.append(sz(s["r"]))
        elif k == "p":
            out.append(len(s["pts"]))
            for x, y in s["pts"]: out += bytes([cq(x), cq(y)])
        elif k == "d":
            toks = tokens(s["d"]); cmds = []; coords = []; i = 0
            while i < len(toks):
                t = toks[i]; i += 1
                if t == "Z": continue
                n = {"M": 1, "L": 1, "Q": 2, "C": 3}[t]; cmds.append("MLQC".index(t))
                for _ in range(n): coords += [cq(float(toks[i])), cq(float(toks[i + 1]))]; i += 2
            out.append(len(cmds))
            for j in range(0, len(cmds), 4):
                b = 0
                for m, c in enumerate(cmds[j:j + 4]): b |= c << (2 * m)
                out.append(b)
            out += bytes(coords)
    return bytes(out)
def unpack(b):
    p = 1; shapes = []
    for _ in range(b[0]):
        h = b[p]; p += 1; k = KIND_R[h & 7]; has_s = (h >> 3) & 1; no_f = (h >> 4) & 1; flag = (h >> 5) & 1
        f = None
        if not no_f: f = ROLES[b[p]]; p += 1
        st = None; sw = 0
        if has_s: st = ROLES[b[p]]; sw = b[p + 1] / 2; p += 2
        if k == "c": s = circle(cd(b[p]), cd(b[p + 1]), b[p + 2] / 2, f, st, sw); p += 3
        elif k == "e":
            rot_ = 0; cx, cy, rx, ry = cd(b[p]), cd(b[p + 1]), b[p + 2] / 2, b[p + 3] / 2; p += 4
            if flag: rot_ = b[p] * 2; p += 1
            s = ellipse(cx, cy, rx, ry, f, st, sw, rot_)
        elif k == "r":
            x, y, w, h_ = cd(b[p]), cd(b[p + 1]), b[p + 2] / 2, b[p + 3] / 2; p += 4; r_ = 0
            if flag: r_ = b[p] / 2; p += 1
            s = rect(x, y, w, h_, r_, f, st, sw)
        elif k == "p":
            n = b[p]; p += 1; pts = [(cd(b[p + 2 * i]), cd(b[p + 2 * i + 1])) for i in range(n)]; p += 2 * n; s = poly(pts, f, st, sw)
        else:
            n = b[p]; p += 1; nb = (n + 3) // 4; cmds = []
            for j in range(n): cmds.append((b[p + j // 4] >> (2 * (j % 4))) & 3)
            p += nb; d = []
            for c in cmds:
                nn = {0: 1, 1: 1, 2: 2, 3: 3}[c]; d.append("MLQC"[c])
                for _ in range(nn): d.append("%s %s" % (fmtn(cd(b[p])), fmtn(cd(b[p + 1])))); p += 2
            if flag: d.append("Z")
            s = path(" ".join(d), f, st, sw)
        shapes.append(s)
    assert p == len(b), (p, len(b))
    return shapes


for t in STICKERS:
    t["packed"] = pack(t["shapes"]); t["bytes"] = len(t["packed"]); t["decoded"] = unpack(t["packed"]); t["nshapes"] = len(t["shapes"])

# ------------------------------------------------------------------ ids (section F.3)
def decode_id(i):
    """-> dict(sticker, tint, tone) or None (unknown id: the caller draws a box)"""
    tint = False
    if TINT_OFFSET + BASE_ID <= i <= ID_END: tint = True; i -= TINT_OFFSET
    tone = 0
    if TONE_BASE <= i < TONE_BASE + 5 * len(TONES): k, r = divmod(i - TONE_BASE, 5); return dict(sticker=TONES[k], tint=tint, tone=0x1F3FB + r)
    t = BYID.get(i)
    return dict(sticker=t, tint=tint, tone=0) if t else None
def varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v: out.append(b | 0x80)
        else: out.append(b); break
    return bytes(out)

# ------------------------------------------------------------------ tint (section F.5): integer math, ink over paper
def lum(h): r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16); return (299 * r + 587 * g + 114 * b + 500) // 1000
def tint_color(h, ink, paper):
    l = lum(h); t = min(1000, (1150 * (255 - l)) // 255)
    ch = lambda s, i: int(s[1 + 2 * i:3 + 2 * i], 16)
    return "#%02X%02X%02X" % tuple((ch(paper, i) * (1000 - t) + ch(ink, i) * t + 500) // 1000 for i in range(3))
def palette(skin=SKINS[0], tint=None):
    p = {r: (skin[0] if r == "SK" else skin[1] if r == "SKD" else PAL[r]) for r in PAL}
    if tint: p = {r: tint_color(h, tint[0], tint[1]) for r, h in p.items()}
    return p

# ------------------------------------------------------------------ fallback of a USE id (section F.7)
def use_fallback(i, level="full"):
    """level: full (all vectors), core (core 64 vectors), map (only the id -> Unicode map), none (no library 11).
    -> ('vector', name, tint, tone) | ('unicode', 'XXXX [XXXX]') | ('box', 'decimal id')"""
    d = decode_id(i)
    if d is None or level == "none": return ("box", str(i))
    t = d["sticker"]
    if level == "full" or (level == "core" and t["tier"] == "core"): return ("vector", t["name"], d["tint"], d["tone"])
    hx = " ".join("%X" % c for c in t["cps"])
    return ("unicode", hx + (" %X" % d["tone"] if d["tone"] else ""))

# ------------------------------------------------------------------ emoji-art matcher (section F.8, setting off by default)
def emoji_art(cluster, on=True):
    """One cluster that section E.6 has already split at ZWJ. -> ('vector', id, tone) when the SCRIBE art matches, else None (section E draws it)."""
    if not on: return None
    cps = [c for c in cluster if c != 0xFE0F]
    if not cps or 0xFE0E in cluster: return None
    base = cps[0]; tone = [c for c in cps[1:] if 0x1F3FB <= c <= 0x1F3FF]
    if len(cps) - len(tone) != 1: return None
    t = BYCP.get(base)
    if t is None: return None
    if tone and t["skin"]: return ("vector", t["tone_base"] + tone[-1] - 0x1F3FB, tone[-1])
    return ("vector", t["id"], 0)
