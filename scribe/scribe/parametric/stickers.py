"""Decode library 11 from the installed packed artwork."""
from functools import lru_cache
from .stickerkit import *
from .resources import registry
data = registry("stickers-v1")
BASE_ID, TONE_BASE, TINT_OFFSET, ID_END = 1024, 1280, 512, 2047
ROLES = data["palette_roles"]
RID = {r:i for i,r in enumerate(ROLES)}
STICKERS = []
for row in data["entries"]:
    cps = [int(cp,16) for cp in row["unicode"].split()]
    STICKERS.append(dict(name=row["name"], id=row["id"], cps=cps, tier=row["tier"],
                         packed=bytes.fromhex(row["packed_hex"]), skin=bool(row["skin_tone_ids"]),
                         tone_base=row["skin_tone_ids"]))
TONES = [t for t in STICKERS if t["skin"]]
BYID = {t["id"]:t for t in STICKERS}
NEEDS_FE0F = {int(r["unicode"].split()[0],16) for r in data["entries"] if r["unicode_send"].endswith("FE0F")}
BYCP = {t["cps"][0]:t for t in STICKERS}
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


def draw(renderer, state, sid, x, y, scale):
    from .art import place
    result = decode_id(sid)
    if not result:
        return False
    row = result["sticker"]
    skin = SKINS[result["tone"] or 0]
    tint = None
    if result["tint"]:
        rgb = renderer.color_of(state["tcolor"])
        tint = ("#%02x%02x%02x" % rgb[:3], "#ffffff")
    body = to_svg_shapes(unpack(row["packed"]), skin, palette(skin, tint))
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">'+body+'</svg>'
    k = scale/32
    place(renderer,state,svg,(k,0,0,k,x-64*k,y-64*k))
    return True
