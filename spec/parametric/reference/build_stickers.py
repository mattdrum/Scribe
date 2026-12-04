#!/usr/bin/env python3
"""ADR 0017 section F: SCRIBE stickers (library 11). Draws symbol-index.png/.svg, swatches/sticker_NNNN_*.svg, stickers-v1.json, stickers-vectors.json, index-symbols.json.
Every picture on the sheet is drawn from its PACKED bytes (the prototype's library format), not from the authoring shapes."""
import json, hashlib, sys, zlib, math, re
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
from svgkit import text, esc
from sticker_set import *
import sticker_set as S
import cairosvg
from HersheyFonts import HersheyFonts
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

_hf = HersheyFonts(); _hf.load_default_font("futural"); _hf.normalize_rendering(1.0)
def hs(x, y, s, size=8, color="#333", anchor="start", w=1.3):
    segs = list(_hf.lines_for_text(s))
    if not segs: return ""
    wx = max(p[0] for sg in segs for p in sg) + .15; k = size / 0.75
    ox = x - (wx * k / 2 if anchor == "middle" else 0)
    d = "".join("M%.1f %.1fL%.1f %.1f" % (ox + a[0] * k, y - (a[1] - .25) * k, ox + b[0] * k, y - (b[1] - .25) * k) for a, b in segs)
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'
# the reference font (Noto Emoji monochrome) only for the fallback and setting panels
FONT = HERE.parent / "work" / "emoji-ref" / "NotoEmoji-400.ttf"
font = TTFont(FONT); cmap = font.getBestCmap(); gs = font.getGlyphSet(); UPM = font["head"].unitsPerEm
def uglyph(cp, x, y, size, color="#1b2430"):
    gn = cmap.get(cp)
    if gn is None: return ""
    pen = SVGPathPen(gs); k = size / UPM * 0.86; adv = font["hmtx"][gn][0]
    gs[gn].draw(TransformPen(pen, (k, 0, 0, -k, x + (size - adv * k) / 2, y + font["hhea"]["ascent"] * k * 0.98 + size * 0.02 if False else y + font["hhea"].ascent * k * 0.98 + size * 0.02)))
    return f'<path d="{pen.getCommands()}" fill="{color}"/>'

def draw(t, x, y, size, tone=0, tint=None, rot=0):
    sk = SKINS[tone or 0]; pal = palette(sk, tint) if tint else None
    svg = to_svg_shapes(t["decoded"], sk, pal)
    r = f' rotate({rot:.1f} 64 64)' if rot else ""
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({size/128:.4f}){r}">{svg}</g>'
def by_name(n): return next(t for t in STICKERS if t["name"] == n)
def box(x, yy, label, w=52, h=52):
    return f'<rect x="{x}" y="{yy}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="#232a31" stroke-width="2.2"/>' + hs(x + w / 2, yy + h / 2 + 4, label, 8 if len(label) > 4 else 12, "#232a31", "middle")

W = 1304; PAD = 12; COLS = 16; TW = 80; TH = 92
body = []
tot = sum(t["bytes"] for t in STICKERS); core_tot = sum(t["bytes"] for t in STICKERS if t["tier"] == "core"); ext_tot = tot - core_tot
raw = b"".join(t["packed"] for t in STICKERS); zl = len(zlib.compress(raw, 9))
UMAP = sum(len(varint(t["cps"][0])) + (1 if len(send_cps(t)) > 1 else 0) for t in STICKERS)       # id -> codepoint map: one varint per row (ids implicit by position) + 1 B flag bit folded in, counted as +1 for FE0F rows
body.append(text(PAD, 32, "ADR 0017 §F  SCRIBE stickers (library 11): %d built-in vector symbols, drawn from their packed bytes" % len(STICKERS), 21, "#111", weight="bold"))
body.append(text(PAD, 50, "Original SCRIBE artwork (project license), distinct from Unicode emoji (§E). Own registry ids 1024–1216; 2 B as a USE id; recolorable (id + 512 = one-ink tint) and themeable.", 11.5, "#444"))
body.append(text(PAD, 64, "Library: %d B packed (core 64: %d B, extended 129: %d B), %d B deflated; 128×128 integer grid, 31 palette roles, ≤ 27 shapes each. Receiver data, 0 B on air." % (tot, core_tot, ext_tot, zl), 11.5, "#444"))
y = 78
def band(title, note, y, color="#1d3557"):
    body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="22" fill="{color}"/>' + text(PAD + 8, y + 15.5, title, 13, "#fff", weight="bold") + text(W - PAD - 8, y + 15, note, 10, "#cfd8e6", anchor="end")); return y + 26
def tiles(items, y, cream_core=True):
    for i, t in enumerate(items):
        cx = PAD + (i % COLS) * TW; cy = y + (i // COLS) * TH
        body.append(f'<rect x="{cx+1}" y="{cy}" width="{TW-2}" height="{TH-3}" fill="#f7f9fb" stroke="#e3e8ee"/>')
        body.append(draw(t, cx + 10, cy + 4, 60))
        body.append(text(cx + TW / 2, cy + 74, "%d" % t["id"], 9.5, "#333", anchor="middle", weight="bold"))
        body.append(text(cx + TW / 2, cy + 85, "%d B · %s" % (t["bytes"], "".join("%X" % c for c in t["cps"][:1])), 8, "#888", anchor="middle"))
    return y + ((len(items) + COLS - 1) // COLS) * TH + 6
core = [t for t in STICKERS if t["tier"] == "core"]
y = band("core tier: 64 symbols, ids 1024–1087 (every receiver that has library 11 MUST draw them)", "%d B packed" % core_tot, y, "#1d3557"); y = tiles(core, y)
GROUPS = ["faces", "hands", "hearts and symbols", "radio, tech and tools", "weather and nature", "animals", "food, travel and things"]
ext = [t for t in STICKERS if t["tier"] == "extended"]
y = band("extended tier: 129 symbols, ids 1088–1216 (SHOULD draw; otherwise the Unicode fallback of §F.7)", "%d B packed" % ext_tot, y, "#35506f")
for g in GROUPS:
    items = [t for t in ext if t["group"] == g]
    if not items: continue
    body.append(text(PAD + 4, y + 12, "%s (%d)" % (g, len(items)), 11, "#35506f", weight="bold")); y += 18; y = tiles(items, y)
body.append(text(PAD, y + 8, "Tile: USE id; library bytes · the matching Unicode codepoint (the §F.7 fallback and the §F.8 match). Tone ids and tint ids are formulas, not rows.", 10, "#666")); y += 20

def panel(title, y): 
    body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="24" fill="#2b6f4e"/>' + text(PAD + 8, y + 16.5, title, 13, "#fff", weight="bold")); return y + 32

# ---- id plan
y = panel("Id plan (§F.3): one library, ids 1024–2047, all 2 B as a varint; formulas for tone and tint variants", y)
rows = [("1024–1087", "core 64", "registry rows 1–64", "#1d3557"), ("1088–1216", "extended 129", "registry rows 65–193", "#35506f"), ("1217–1279", "reserved", "append-only: next rows", "#9aa4ae"),
        ("1280–1369", "skin-tone variants", "1280 + 5·k + (tone − 1), k = hand index 0–17, tone 1–5 (U+1F3FB–FF)", "#a5704a"), ("1370–1535", "reserved", "", "#9aa4ae"),
        ("1536–2047", "one-ink tint", "any id above + 512 (1536 = tinted 1024); same picture, theme or stroke colors (§F.5)", "#2b6f4e")]
for i, (rng, nm, note, col) in enumerate(rows):
    yy = y + i * 20
    body.append(f'<rect x="{PAD}" y="{yy}" width="150" height="17" fill="{col}"/>' + text(PAD + 6, yy + 12.5, rng, 11.5, "#fff", weight="bold") + text(PAD + 164, yy + 12.5, nm, 11.5, "#111", weight="bold") + text(PAD + 330, yy + 12.5, note, 11, "#444"))
y += len(rows) * 20 + 12

# ---- tone ids
y = panel("Skin tones (§F.3): 18 hand symbols x 5 tones are ids 1280–1369; the tone only remaps the two skin roles (no new art)", y)
for row, nm in enumerate(["thumbs up", "waving hand", "folded hands", "OK hand"]):
    t = by_name(nm); k = TONES.index(t)
    for j, tone in enumerate([0, 1, 2, 3, 4, 5]):
        xx = PAD + row * 320 + j * 52; i_ = t["id"] if tone == 0 else t["tone_base"] + tone - 1
        body.append(draw(t, xx, y, 48, 0x1F3FA + tone if tone else 0) + text(xx + 24, y + 58, str(i_), 8, "#777", anchor="middle"))
y += 72

# ---- recolor / theme
y = panel("Recolor and theme (§F.5): default colors, or id + 512 for a one-ink tint from the current stroke color over the theme paper", y)
sample = ["red heart", "thumbs up", "high voltage", "radio", "cloud with lightning", "snow-capped mountain", "evergreen tree", "hot beverage", "grinning face", "satellite antenna", "fire", "antenna bars"]
labels = [("color ids (all themes, any paper)", None, "#ffffff", 0), ("id + 512: ink #1D3557 on white", ("#1D3557", "#FFFFFF"), "#ffffff", 512), ("id + 512: ink #F1FAEE on dark paper", ("#F1FAEE", "#1B2430"), "#1b2430", 512), ("id + 512: stroke #A82424 on cream", ("#A82424", "#FFF8E7"), "#fff8e7", 512)]
for r, (lab, tn, bg, off) in enumerate(labels):
    yy = y + r * 58
    body.append(f'<rect x="{PAD}" y="{yy}" width="{W-2*PAD}" height="54" fill="{bg}" stroke="#d6dde6"/>' + text(PAD + 8, yy + 32, lab, 10.5, "#111" if bg in ("#ffffff", "#fff8e7") else "#e8eef5", weight="bold"))
    for j, nm in enumerate(sample):
        t = by_name(nm); body.append(draw(t, PAD + 270 + j * 84, yy + 3, 48, 0, tn) + text(PAD + 294 + j * 84, yy + 53, str(t["id"] + off), 7.5, "#777" if bg in ("#ffffff", "#fff8e7") else "#aab", anchor="middle"))
y += 4 * 58 + 12

# ---- where stickers go
y = panel("Anywhere a library symbol id fits (§F.4): a card, a map overlay, a PRIM badge, and as the repeat unit of a line style (ADR 0016)", y)
sx = PAD + 6; sw_ = 300; sh_ = 170
# (a) card
body.append(f'<rect x="{sx}" y="{y}" width="{sw_}" height="{sh_}" rx="6" fill="#fffdf6" stroke="#c9b98f" stroke-width="2"/><rect x="{sx}" y="{y}" width="{sw_}" height="30" rx="6" fill="#1d3557"/>')
body.append(hs(sx + 12, y + 20, "QSL  W1AW", 14, "#ffffff"))
for j, nm in enumerate(["antenna bars", "radio"]): body.append(draw(by_name(nm), sx + sw_ - 70 + j * 32, y + 3, 26))
body.append(hs(sx + 14, y + 58, "2026-11-28 1432Z  20m SSB", 11, "#222") + hs(sx + 14, y + 78, "RST 59  FM18", 11, "#222"))
for j, nm in enumerate(["waving hand", "thumbs up", "high voltage", "hot beverage"]): body.append(draw(by_name(nm), sx + 14 + j * 62, y + 96, 54))
body.append(text(sx, y + sh_ + 14, "card: USE id 2 B + position 2–4 B + scale 1 B (6–8 B with the op)", 9.5, "#555"))
# (b) map
mx = sx + 322
body.append(f'<rect x="{mx}" y="{y}" width="{sw_}" height="{sh_}" rx="6" fill="#e8f1e4" stroke="#8aa383" stroke-width="2"/>')
for g in range(1, 6): body.append(f'<path d="M{mx+g*50} {y} V{y+sh_} M{mx} {y+g*28} H{mx+sw_}" stroke="#b9ccb2" stroke-width="1"/>')
body.append(f'<path d="M{mx+10} {y+120} C{mx+80} {y+90} {mx+150} {y+150} {mx+290} {y+40}" stroke="#4a86c5" stroke-width="5" fill="none" opacity=".7"/>')
for nm, px, py in [("house", 60, 60), ("satellite antenna", 150, 30), ("tent", 210, 105), ("radio tower", 255, 55), ("round pushpin", 100, 125)]:
    t = by_name(nm); body.append(draw(t, mx + px - 17, y + py - 17, 34))
body.append(hs(mx + 8, y + 18, "EMCOMM  W1AW  net", 10, "#223"))
body.append(text(mx, y + sh_ + 14, "map overlay: one USE per point", 9.5, "#555"))
# (c) PRIM badge
bx = mx + 322
body.append(f'<rect x="{bx}" y="{y}" width="{sw_}" height="{sh_}" rx="6" fill="#f7f9fb" stroke="#d6dde6"/>')
for k, (lab, nm, fill) in enumerate([("NET ON AIR", "radio", "#2b6f4e"), ("STORM WARNING", "cloud with lightning", "#a82424"), ("73 ES GL", "waving hand", "#1d3557")]):
    yy = y + 14 + k * 50
    body.append(f'<rect x="{bx+20}" y="{yy}" width="250" height="38" rx="19" fill="{fill}"/>')
    body.append(f'<circle cx="{bx+39}" cy="{yy+19}" r="15" fill="#fff"/>' + draw(by_name(nm), bx + 26, yy + 6, 26) + hs(bx + 62, yy + 25, lab, 13, "#ffffff"))
body.append(text(bx, y + sh_ + 14, "PRIM badge: icon = sticker id (2 B)", 9.5, "#555"))
# (d) line style repeat
lx = bx + 322 - 0
body.append(f'<rect x="{lx}" y="{y}" width="{1304-PAD-lx}" height="{sh_}" rx="6" fill="#ffffff" stroke="#d6dde6"/>')
pts = []; Lw = 1304 - PAD - lx - 40
for i in range(0, 101):
    u = i / 100; pts.append((lx + 20 + u * Lw, y + 60 + math.sin(u * 2 * math.pi) * 36))
body.append('<path d="M' + " L".join("%.1f %.1f" % p for p in pts) + '" stroke="#9aa4ae" stroke-width="2" fill="none"/>')
for k in range(1, 7):
    i = int(k * 100 / 7); a = math.degrees(math.atan2(pts[min(i + 1, 100)][1] - pts[i - 1][1], pts[min(i + 1, 100)][0] - pts[i - 1][0]))
    t = by_name("high voltage"); body.append(draw(t, pts[i][0] - 13, pts[i][1] - 13, 26, 0, None, a))
body.append(hs(lx + 12, y + 135, "power line: unit 31 + sticker id", 10, "#223"))
body.append(text(lx, y + sh_ + 14, "line style: 9 B once, 1 B per use", 9.5, "#555"))
y += sh_ + 30

# ---- fallback chain
y = panel("Fallback (§F.7): the same id on four receivers: full library 11, core only, the id→Unicode map only (%d B)" % UMAP + ", nothing", y)
cases = [("1024 thumbs up (core)", 1024), ("1216 sailboat (extended)", 1216), ("1536 = tinted 1024", 1536), ("1282 thumbs up, tone 3", 1282), ("1500 unknown id", 1500)]
levels = [("full library", "full"), ("core only", "core"), ("map only", "map"), ("no library 11", "none")]
for ci, (lab, i) in enumerate(cases):
    x = PAD + 6 + ci * 256
    body.append(text(x, y + 10, lab, 10, "#111", weight="bold"))
    for li, (ln, lv) in enumerate(levels):
        it = use_fallback(i, lv); xx = x + li * 60
        if it[0] == "vector":
            t = by_name(it[1]); body.append(draw(t, xx, y + 18, 50, it[3], ("#1D3557", "#FFFFFF") if it[2] else None))
        elif it[0] == "unicode":
            cps = [int(h, 16) for h in it[1].split()]; body.append(f'<rect x="{xx}" y="{y+18}" width="50" height="50" rx="10" fill="#f1f3f6" stroke="#9aa4ae" stroke-dasharray="4 3"/>' + uglyph(cps[0], xx, y + 18, 50))
        else: body.append(box(xx, y + 18, it[1], 50, 50))
        body.append(text(xx + 25, y + 80, ln, 7.5, "#777", anchor="middle"))
y += 102
body.append(text(PAD + 8, y - 6, "dashed tile = the matching Unicode emoji drawn by §E (reference set, system font or hex box; shown here in Noto Emoji monochrome). A box is a labelled box carrying the decimal id.", 10, "#555"))
y += 14

# ---- emoji-art setting
y = panel("Optional setting (§F.8), switch 19 `emoji art`: draw Unicode emoji with the SCRIBE art when a match exists. Off by default.", y)
line = [0x1F44B, 0x1F44D, 0x2615, 0x1F4FB, 0x2764, 0x26A1, 0x1F3A4]
for r, (lab, on) in enumerate([("switch 19 = 0 (default): reference set (§E)", False), ("switch 19 = 1: SCRIBE art on a match", True)]):
    yy = y + r * 64
    body.append(f'<rect x="{PAD}" y="{yy}" width="{W-2*PAD}" height="60" fill="#f7f9fb" stroke="#d6dde6"/>' + text(PAD + 8, yy + 34, lab, 10.5, "#111", weight="bold"))
    for j, cp in enumerate(line + [0x1FAE1 + 0]):
        xx = PAD + 440 + j * 70
        m = emoji_art([cp], on)
        if m: body.append(draw(BYID[m[1]] if m[1] in BYID else decode_id(m[1])["sticker"], xx, yy + 5, 50, m[2]))
        else: body.append(uglyph(cp, xx, yy + 5, 50))
y += 2 * 64 + 16
body.append(text(PAD + 8, y, "The last glyph (saluting face) matches a sticker too; U+1F3A4 (microphone) has no sticker and stays on the reference set in both rows.", 10, "#555")); y += 24

# ---- sizes
y = panel("Legibility at small sizes (16, 24, 32, 48 px; below 12 px only the first shape is drawn)", y)
small = ["grinning face", "face with tears of joy", "thumbs up", "folded hands", "red heart", "fire", "radio", "high voltage", "cloud with lightning", "snow-capped mountain", "evergreen tree", "hot beverage", "satellite antenna", "check mark button", "party popper", "waving hand", "handshake", "antenna bars"]
for r, px in enumerate([16, 24, 32, 48]):
    yy = y + sum([16, 24, 32, 48][:r]) + 6 * r
    body.append(text(PAD + 4, yy + px / 2 + 4, f"{px} px", 10, "#555"))
    for j, nm in enumerate(small): body.append(draw(by_name(nm), PAD + 60 + j * 66, yy, px))
y += sum([16, 24, 32, 48]) + 30

# ---- costs
y = panel("Byte costs (§F.6; design estimates for the id plan, measured sizes for the library)", y)
lines = [("USE of a sticker (op 79)", "op 1 + id 2 + position 2–4 + scale 1 = 6–8 B. Ids ≥ 128 are 2 B varints, like every library symbol."),
         ("after a SYMDEF alias (user id 0–127)", "9 B once (SYMDEF 1 + id 1 + len 1 + a USE of 6), then the id is 1 B; it pays back from the 9th use"),
         ("PRIM badge icon, ADR 0013 image slot kind 1", "2 B for the id (3 B in an image slot with its kind)"),
         ("line-style repeat unit (ADR 0016 unit 31)", "9 B for the style row once (the id is 2 B), then 1 B per use"),
         ("the same picture drawn by hand", "about %d B on average per picture in the packed form alone; a sticker is its 2 B id" % (tot // len(STICKERS))),
         ("library 11 in the receiver", "core 64: %d B; full 193: %d B packed (%d B deflated); the id→Unicode map alone: about %d B" % (core_tot, tot, zl, UMAP))]
for i, (a, b) in enumerate(lines): body.append(text(PAD + 8, y + 14 + i * 18, a, 11, "#111", weight="bold") + text(PAD + 360, y + 14 + i * 18, b, 11, "#333"))
y += 14 + len(lines) * 18 + 10
H = y + 6
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#ffffff"/>' + "".join(body) + "</svg>"
(HERE / "symbol-index.svg").write_text(svg); cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "symbol-index.png"), scale=1.0)

# ---- swatches
sw = HERE / "swatches"; sw.mkdir(exist_ok=True)
for f in sw.glob("sticker_*.svg"): f.unlink()
for t in STICKERS:
    inner = to_svg_shapes(t["decoded"])
    (sw / ("sticker_%04d_%s.svg" % (t["id"], t["slug"]))).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">{inner}</svg>')

# ---- registry
cp_str = lambda c: " ".join("%04X" % x for x in c)
reg = dict(note="ADR 0017 section F. SCRIBE stickers: library 11 `stickers` v1, USE ids 1024-1216 (core 1024-1087, extended 1088-1216), 128x128 integer grid, 31 palette roles. 'packed' is the prototype's own library format (design). Tone ids 1280+5k+(tone-1); tint = id + 512.",
           license="original SCRIBE artwork, project license (Apache-2.0 as the spec repository)",
           palette_roles=ROLES, palette=PAL, skin_modifiers={("%X" % k): v for k, v in SKINS.items() if k}, count=len(STICKERS), core=64, extended=len(STICKERS) - 64,
           unicode_map_bytes=UMAP, packed_total_bytes=tot, packed_core_bytes=core_tot, packed_extended_bytes=ext_tot, deflated_bytes=zl, tone_hands=[t["id"] for t in TONES],
           entries=[dict(id=t["id"], name=t["name"], slug=t["slug"], tier=t["tier"], group=t["group"], unicode=cp_str(t["cps"]), unicode_send=cp_str(send_cps(t)), skin_tone_ids=t.get("tone_base"), shapes=t["nshapes"], packed_bytes=t["bytes"], packed_hex=t["packed"].hex()) for t in STICKERS])
(HERE / "stickers-v1.json").write_text(json.dumps(reg, ensure_ascii=False, indent=0))

# ---- vectors
V = []
def vec(_kind, **kw): V.append(dict(vector=_kind, **kw))
vec("id_plan", base=BASE_ID, core=[1024, 1087], extended=[1088, 1216], tones=[TONE_BASE, TONE_BASE + 5 * len(TONES) - 1], tint_offset=TINT_OFFSET, last=ID_END, hands=len(TONES))
for t in STICKERS: vec("sticker_pack", id=t["id"], name=t["name"], tier=t["tier"], unicode=cp_str(t["cps"]), shapes=t["nshapes"], packed_bytes=t["bytes"], sha256=hashlib.sha256(t["packed"]).hexdigest())
for t in STICKERS: vec("sticker_roundtrip", id=t["id"], reencoded_equal=pack(unpack(t["packed"])) == t["packed"])
for nm in ["thumbs up", "red heart", "hollow red circle", "high voltage", "radio", "fire"]:
    t = by_name(nm); vec("sticker_pack_kat", sticker=nm, id=t["id"], packed_hex=t["packed"].hex())
for i in [1024, 1087, 1088, 1216, 1217, 1279, 1280, 1281, 1284, 1285, 1369, 1370, 1535, 1536, 1792, 1880, 1881, 2047, 2048, 640, 128]:
    d = decode_id(i); vec("id_decode", id=i, varint_hex=varint(i).hex(), bytes=len(varint(i)), sticker=d["sticker"]["name"] if d else None, tint=d["tint"] if d else None, tone="%X" % d["tone"] if d and d["tone"] else None)
for i in [1024, 1088, 1216, 1280, 1536, 1500, 2048]:
    for lv in ("full", "core", "map", "none"): vec("use_fallback", id=i, receiver=lv, result=list(use_fallback(i, lv)))
for i in [1024, 1100, 1281]: vec("use_cost", id=i, op_bytes_with_default_position=1 + len(varint(i)) + 2 + 1, id_bytes=len(varint(i)), alias_bytes=9)
for ink, paper in [("#1D3557", "#FFFFFF"), ("#F1FAEE", "#1B2430"), ("#A82424", "#FFF8E7")]:
    p = palette(SKINS[0], (ink, paper)); vec("tint_map", ink=ink, paper=paper, roles={r: p[r] for r in ("Y", "R", "B", "G", "GO", "W", "K", "SK")})
vec("lum_kat", note="L = (299 R + 587 G + 114 B + 500) // 1000; t = min(1000, 1150 (255 - L) // 255); out = (paper (1000 - t) + ink t + 500) // 1000 per channel", samples={h: lum(h) for h in ("#FFCB2B", "#E8433B", "#3D8DE0", "#232A31", "#FFFFFF")})
vec("skin_map", modifiers={("%X" % k): v for k, v in SKINS.items()})
for c in [[0x1F44D], [0x1F44D, 0x1F3FD], [0x1F600, 0x1F3FD], [0x2764], [0x2764, 0xFE0F], [0x2764, 0xFE0E], [0x2603], [0x1FAE1], [0x1F3A4], [0x1F1FA, 0x1F1F8], [0x35, 0xFE0F, 0x20E3], [0x1F44B, 0x1F3FF], [0x1F468, 0x1F3FB]]:
    vec("emoji_art", codepoints=cp_str(c), setting_off=emoji_art(c, False), setting_on=list(emoji_art(c, True)) if emoji_art(c, True) else None)
vec("zwj_before_match", expect="a ZWJ sequence is split first (§E.6); each part is matched separately: 2764 200D 1F525 gives ids 1026... see emoji_art on 2764 and 1F525", parts=[list(emoji_art([0x2764], True)), list(emoji_art([0x1F525], True))])
vec("setting_default", switch=19, default=0, expect="Unicode emoji use the reference set (§E) unless the viewer sets switch 19 to 1")
vec("library_hash_mismatch", expect="never reject: draw with the local copy and show the library-mismatch notice (§3.2)")
(HERE / "stickers-vectors.json").write_text(json.dumps(dict(note="ADR 0017 section F: expected values from the prototype (sticker_set.py, build_stickers.py).", count=len(V), vectors=V), indent=1, ensure_ascii=False))
(HERE / "index-symbols.json").write_text(json.dumps([dict(file="swatches/sticker_%04d_%s.svg" % (t["id"], t["slug"]), section="symbol", id=t["id"], name=t["name"], tier=t["tier"], category=t["group"], unicode=cp_str(t["cps"]), packed_bytes=t["bytes"]) for t in STICKERS], indent=1, ensure_ascii=False))
print("sticker sheet", W, H, "entries", len(STICKERS), "packed", tot, "core", core_tot, "deflated", zl, "vectors", len(V))
