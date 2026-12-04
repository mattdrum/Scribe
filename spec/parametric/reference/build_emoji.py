#!/usr/bin/env python3
"""ADR 0017 section E (standard Unicode emoji + reference font): the lexicon shortcut table, the fallback resolver, the vectors and the table sheet.
Glyphs on the sheet come from Noto Emoji (monochrome, OFL 1.1, instanced at wght 400). The sheet draws the font's own outlines; nothing here is custom artwork.
Needs: fontTools, cairosvg, Hershey-Fonts, and the `emoji` package (CLDR names) on PYTHONPATH (pip install --target /tmp/emojipkg emoji)."""
import json, hashlib, sys, os, zlib, io
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
sys.path.insert(0, os.environ.get("EMOJI_PKG", "/tmp/emojipkg"))
from svgkit import text
import cairosvg, emoji as emojipkg
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools import subset
from HersheyFonts import HersheyFonts

REF = HERE.parent / "work" / "emoji-ref"; FONT_VAR = REF / "NotoEmoji-wght.ttf"; FONT_400 = REF / "NotoEmoji-400.ttf"
SEED = HERE / "emoji-table-seed.json"
if not FONT_VAR.exists():
    import urllib.request; REF.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve("https://github.com/google/fonts/raw/main/ofl/notoemoji/NotoEmoji%5Bwght%5D.ttf", FONT_VAR)
if not FONT_400.exists():
    from fontTools.varLib import instancer
    instancer.instantiateVariableFont(TTFont(FONT_VAR), {"wght": 400}).save(FONT_400)
font = TTFont(FONT_400); cmap = font.getBestCmap(); gs = font.getGlyphSet(); UPM = font["head"].unitsPerEm

_hf = HersheyFonts(); _hf.load_default_font("futural"); _hf.normalize_rendering(1.0)
def hs(x, y, s, size=8, color="#333", anchor="start", w=1.3):
    segs = list(_hf.lines_for_text(s))
    if not segs: return ""
    wx = max(p[0] for sg in segs for p in sg) + .15; k = size / 0.75
    ox = x - (wx * k / 2 if anchor == "middle" else 0)
    d = "".join("M%.1f %.1fL%.1f %.1f" % (ox + a[0] * k, y - (a[1] - .25) * k, ox + b[0] * k, y - (b[1] - .25) * k) for a, b in segs)
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'

def cldr(cps):
    s = "".join(chr(c) for c in cps); d = emojipkg.EMOJI_DATA.get(s)
    return d["en"].strip(":").replace("_", " ") if d else None
def glyph_svg(cp, x, y, size, color="#1b2430"):
    """the reference font's own outline for one codepoint, scaled to `size` px, box top-left (x, y)"""
    gn = cmap.get(cp)
    if gn is None: return ""
    pen = SVGPathPen(gs); k = size / UPM * 0.86
    asc = font["hhea"].ascent; adv = font["hmtx"][gn][0]
    gs[gn].draw(TransformPen(pen, (k, 0, 0, -k, x + (size - adv * k) / 2, y + asc * k * 0.98 + size * 0.02)))
    return f'<path d="{pen.getCommands()}" fill="{color}"/>'
def lex_token(index, space=False):
    v = (index << 3) | (4 if space else 0); out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v: out.append(b | 0x80)
        else: out.append(b); break
    return bytes(out)
def lex_decode(b):
    """one emoji token -> (index, space_before, consumed)"""
    v = 0; sh = 0; n = 0
    for byte in b:
        v |= (byte & 0x7F) << sh; sh += 7; n += 1
        if not byte & 0x80: break
    assert v != 0 and v & 3 == 0, "not an emoji token"
    return v >> 3, bool(v & 4), n

# ------------------------------------------------------------------ the table (index order = the 15 commonest first; design placeholder, not measured)
seed = json.loads(SEED.read_text())
TABLE = []
for e in seed["entries"]:
    if e["category"] == "ZWJ composites": continue
    send = [int(x, 16) for x in e["send_codepoints"].split()]
    name = cldr(send)
    assert name, ("no CLDR name", e["name"], send)
    TABLE.append(dict(index=e["index"], cps=send, name=name, utf8=len("".join(chr(c) for c in send).encode()), lex=len(lex_token(e["index"])), in_font=all(cmap.get(c) for c in send if c != 0xFE0F), group=e["category"]))
assert [t["index"] for t in TABLE] == list(range(1, len(TABLE) + 1))
miss = [t for t in TABLE if not t["in_font"]]; assert not miss, miss

# ------------------------------------------------------------------ the fallback resolver (section E.5, E.6)
def resolve(cps, ref="color", system=True):
    """cps = one grapheme cluster. ref: 'color' (full reference set: every emoji, flags, tones) or 'mono' (small receiver: the table subset only, no tones, no flags).
    system: the receiver has a system font. Returns draw items: ('ref', hex...) | ('system', hex) | ('box', text) | ('keycap', ch)"""
    cps = list(cps); table_cps = {t["cps"][0] for t in TABLE}
    parts = []; cur = []
    for c in cps + [0x200D]:                       # every ZWJ sequence decomposes: split at U+200D, drop the joiner
        if c == 0x200D:
            if cur: parts.append(cur)
            cur = []
        else: cur.append(c)
    out = []
    for p in parts:
        if len(p) == 3 and p[1] == 0xFE0F and p[2] == 0x20E3 and (0x30 <= p[0] <= 0x39 or p[0] in (0x23, 0x2A)): out.append(("keycap", chr(p[0]))); continue
        if len(p) == 2 and all(0x1F1E6 <= c <= 0x1F1FF for c in p):
            out.append(("ref", " ".join("%X" % c for c in p)) if ref == "color" else ("box", "".join(chr(c - 0x1F1E6 + 65) for c in p))); continue
        base = p[0]; tone = [c for c in p[1:] if 0x1F3FB <= c <= 0x1F3FF]; text_style = 0xFE0E in p[1:]
        in_ref = (base in table_cps) if ref == "mono" else (bool(cmap.get(base)) or base in table_cps or 0x1F000 <= base <= 0x1FAFF or base in (0x2764, 0x2600, 0x2601, 0x2744, 0x2603, 0x26A0, 0x2708, 0x261D, 0x270C))
        if in_ref and not text_style:
            if tone and ref == "color": out.append(("ref", "%X %X" % (base, tone[0])))     # the reference set decides which tones exist
            else: out.append(("ref", "%X" % base))                                         # a modifier the set cannot draw is dropped, the base stays
        elif in_ref and text_style: out.append(("system", "%X" % base) if system else ("ref", "%X" % base))
        else: out.append(("system", "%X" % base) if system else ("box", "%X" % base))
    return out

# ------------------------------------------------------------------ reference font subset (what a small receiver would ship)
def subset_bytes(cps, flavor=None):
    opts = subset.Options(); opts.layout_features = []; opts.name_IDs = [0, 1, 2, 4, 6, 13, 14]; opts.notdef_outline = True; opts.glyph_names = False; opts.hinting = False; opts.flavor = flavor
    f = TTFont(FONT_400); sub = subset.Subsetter(opts); sub.populate(unicodes=cps); sub.subset(f); f.flavor = flavor
    bio = io.BytesIO(); f.save(bio); return bio.getvalue(), len(f.getGlyphOrder())
base_cps = sorted({c for t in TABLE for c in t["cps"]} | {0xFE0F})
ttf, nglyph = subset_bytes(base_cps); zl = len(zlib.compress(ttf, 9))
try: woff2 = len(subset_bytes(base_cps, "woff2")[0])
except Exception: woff2 = None
full = FONT_400.stat().st_size; full_var = FONT_VAR.stat().st_size
FONTINFO = dict(reference="Noto Emoji (monochrome), instanced at wght 400 (variable source wght 300-700)", license="SIL OFL 1.1", source_font_bytes=full_var, instanced_ttf_bytes=full,
                subset_codepoints=len(base_cps), subset_glyphs=nglyph, subset_ttf_bytes=len(ttf), subset_ttf_deflated=zl, subset_woff2_bytes=woff2)
print(FONTINFO)

# ------------------------------------------------------------------ sheet
W = 1304; PAD = 12; COLS = 16; TW = 80; TH = 96
body = []; y = 0
body.append(text(PAD, 32, "ADR 0017 §E  Lexicon emoji shortcut table: %d entries (standard Unicode, CLDR names)" % len(TABLE), 21, "#111", weight="bold"))
body.append(text(PAD, 50, "Glyphs: Noto Emoji monochrome outlines (OFL 1.1), the reference set. Emoji travel as UTF-8 codepoints; the table only makes the commonest 1 B (index 1–15, cream) or 2 B.", 11.5, "#444"))
body.append(text(PAD, 64, "Order of the first 15 is a design placeholder (to be replaced by measured counts). Tile: glyph · hex · token bytes · index · CLDR short name.", 11.5, "#444"))
y = 78
GROUPS = ["faces", "hands", "hearts and symbols", "radio, tech and tools", "weather and nature", "animals", "food, travel and things"]
for g in GROUPS:
    items = [t for t in TABLE if t["group"] == g]
    body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="22" fill="#1d3557"/>' + text(PAD + 8, y + 15.5, f"{g} ({len(items)})", 13, "#fff", weight="bold")); y += 26
    for i, t in enumerate(items):
        cx = PAD + (i % COLS) * TW; cy = y + (i // COLS) * TH
        body.append(f'<rect x="{cx+1}" y="{cy}" width="{TW-2}" height="{TH-3}" fill="{"#fffbe8" if t["lex"]==1 and t["index"] <= 15 else "#f7f9fb"}" stroke="#e3e8ee"/>')
        body.append(glyph_svg(t["cps"][0], cx + 14, cy + 3, 52))
        body.append(text(cx + TW / 2, cy + 68, "%X" % t["cps"][0] + (" FE0F" if len(t["cps"]) > 1 else ""), 8.5, "#555", anchor="middle"))
        body.append(text(cx + TW / 2, cy + 78, "%d B · #%d" % (t["lex"], t["index"]), 8.5, "#888", anchor="middle"))
        nm = t["name"] if len(t["name"]) <= 17 else t["name"][:16] + "…"
        body.append(text(cx + TW / 2, cy + 89, nm, 7.5, "#444", anchor="middle"))
    y += ((len(items) + COLS - 1) // COLS) * TH + 6

def panel(title, y):
    body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="24" fill="#2b6f4e"/>' + text(PAD + 8, y + 16.5, title, 13, "#fff", weight="bold")); return y + 32
def box(x, yy, label, w=52, h=52):
    return f'<rect x="{x}" y="{yy}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="#232a31" stroke-width="2.2"/>' + hs(x + w / 2, yy + h / 2 + 4, label, 8 if len(label) > 4 else 11, "#232a31", "middle")
def draw_items(items, x, yy, size=52):
    cx = x
    for it in items:
        if it[0] == "ref":
            cps = [int(h, 16) for h in it[1].split()]
            g = glyph_svg(cps[0], cx, yy - 4, size)
            if len(cps) > 1 and cps[0] in range(0x1F1E6, 0x1F200): g += glyph_svg(cps[1], cx + size * .5, yy - 4, size)
            body.append(g if g else box(cx, yy, "%X" % cps[0], size, size))
        elif it[0] == "system": body.append(f'<rect x="{cx}" y="{yy}" width="{size}" height="{size}" rx="12" fill="#eef1f5" stroke="#9aa4ae" stroke-dasharray="5 4"/>' + text(cx + size / 2, yy + size / 2 + 4, "font", 12, "#667", anchor="middle"))
        elif it[0] == "box": body.append(box(cx, yy, it[1], size, size))
        elif it[0] == "keycap": body.append(f'<rect x="{cx}" y="{yy}" width="{size}" height="{size}" rx="9" fill="#e9eef4" stroke="#7b8794" stroke-width="2"/>' + hs(cx + size / 2, yy + size / 2 + 9, it[1], 22, "#232a31", "middle", 2.4))
        cx += size + 6
    return cx

y = panel("Render order (§E.5): reference set → system font → hex box. Nothing is ever dropped silently", y)
x0 = PAD + 50
body.append(glyph_svg(0x1F44D, x0, y - 6, 66) + text(x0 + 33, y + 78, "1  reference set", 11, "#111", anchor="middle", weight="bold") + text(x0 + 33, y + 91, "Noto Emoji: color or mono", 9, "#666", anchor="middle"))
x1 = x0 + 240
body.append(f'<rect x="{x1}" y="{y+2}" width="60" height="60" rx="14" fill="#eef1f5" stroke="#9aa4ae" stroke-dasharray="5 4"/>' + text(x1 + 30, y + 37, "font", 14, "#667", anchor="middle") + text(x1 + 30, y + 78, "2  system font", 11, "#111", anchor="middle", weight="bold") + text(x1 + 30, y + 91, "anything the set lacks; shape not normative", 9, "#666", anchor="middle"))
x2 = x1 + 260
body.append(box(x2, y + 2, "1F6DD", 60, 60) + text(x2 + 30, y + 78, "3  hex box", 11, "#111", anchor="middle", weight="bold") + text(x2 + 30, y + 91, "Hershey digits, any receiver", 9, "#666", anchor="middle"))
body.append(text(x2 + 110, y + 20, "Small receivers ship the monochrome subset below, plus the box.", 10.5, "#444") + text(x2 + 110, y + 36, "Receivers with a color font use it as step 1 and keep the default colors.", 10.5, "#444") + text(x2 + 110, y + 52, "U+FE0E asks for text style: system font first, reference set if no font.", 10.5, "#444"))
y += 108

y = panel("Sequences (§E.6): every ZWJ sequence decomposes; tones follow the reference set; flags and keycaps. Shown: small receiver (mono subset, no system font)", y)
CASES = [([0x1F44D, 0x1F3FD], "1F44D 1F3FD → base only (mono has no tones)"), ([0x2764, 0xFE0F, 0x200D, 0x1F525], "2764 200D 1F525 → heart, fire"), ([0x1F43B, 0x200D, 0x2744, 0xFE0F], "1F43B 200D 2744 → bear, snowflake"),
         ([0x1F3F3, 0xFE0F, 0x200D, 0x1F308], "1F3F3 200D 1F308 → box, rainbow"), ([0x1F468, 0x200D, 0x1F469, 0x200D, 0x1F467], "1F468 200D 1F469 200D 1F467 → 3 boxes"),
         ([0x1F62E, 0x200D, 0x1F4A8], "1F62E 200D 1F4A8 → face, box"), ([0x1F1FA, 0x1F1F8], "1F1FA 1F1F8 → letters in a box"), ([0x35, 0xFE0F, 0x20E3], "0035 FE0F 20E3 → keycap, drawn"), ([0x1F600, 0x1F3FD], "1F600 1F3FD → base only")]
for i, (cps, lab) in enumerate(CASES):
    col = i % 5; row = i // 5; x = PAD + 6 + col * 256; yy = y + row * 84
    draw_items(resolve(cps, "mono", False), x, yy); body.append(text(x, yy + 66, lab, 8.5, "#555"))
y += 2 * 84 + 6

y = panel("Byte costs (design estimates for the table; the font is receiver data and never goes on air)", y)
lines = [("one emoji, plain text (UTF-8)", "3 B (BMP, U+2615), 4 B (most), 6 B (red heart = U+2764 + FE0F), 8 B (thumbs up + skin tone), 13–14 B (a two-emoji ZWJ sequence), up to 25 B (families)"),
         ("one emoji, lexicon token (x chunk, §E.4)", "1 B for the 15 commonest, 2 B for index 16–2047 (this table: %d entries)" % len(TABLE)),
         ("five common emoji in one text", "21 B as UTF-8 → 5 B as tokens (+ about 6 B of chunk framing once)"),
         ("reference font on a small receiver (measured)", "Noto Emoji mono subset of the %d table emoji: %d glyphs, %s B TTF, %s B deflated%s; full variable font %s B" % (len(TABLE), nglyph, f"{len(ttf):,}", f"{zl:,}", (", %s B WOFF2" % f"{woff2:,}") if woff2 else "", f"{full_var:,}")),
         ("reference color font", "NotoColorEmoji.ttf about 10.7 MB (CBDT/CBLC); for receivers with storage and a color screen")]
for i, (a, b) in enumerate(lines): body.append(text(PAD + 8, y + 14 + i * 18, a, 11, "#111", weight="bold") + text(PAD + 330, y + 14 + i * 18, b, 11, "#333"))
y += 14 + len(lines) * 18 + 10
H = y + 6
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#ffffff"/>' + "".join(body) + "</svg>"
(HERE / "emoji-table-index.svg").write_text(svg); cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "emoji-table-index.png"), scale=1.0)

# ------------------------------------------------------------------ table json, vectors, picker rows
hx = lambda c: " ".join("%04X" % x for x in c)
table = dict(note="ADR 0017 section E. Lexicon table `emoji` (ext 66, payload version 2): index -> standard Unicode sequence (fully qualified, no ZWJ). Names are CLDR short names (emoji package %s). Order of the first 15 is a placeholder for measured frequency; append-only." % emojipkg.__version__,
             reference_set=dict(name="Noto Emoji", color_font="https://github.com/googlefonts/noto-emoji/raw/main/2D/fonts/NotoColorEmoji.ttf", mono_font="https://fonts.google.com/noto/specimen/Noto+Emoji", license="SIL OFL 1.1", alt="OpenMoji (CC BY-SA 4.0) https://openmoji.org/"),
             font_subset=FONTINFO, count=len(TABLE),
             entries=[dict(index=t["index"], codepoints=hx(t["cps"]), cldr=t["name"], group=t["group"], utf8_bytes=t["utf8"], lexicon_bytes=t["lex"], token_hex=lex_token(t["index"]).hex()) for t in TABLE])
(HERE / "emoji-table-v1.json").write_text(json.dumps(table, ensure_ascii=False, indent=0))
V = []
def vec(name, **kw): V.append(dict(name=name, **kw))
vec("table_hash", count=len(TABLE), sha256=hashlib.sha256("\n".join("%d %s" % (t["index"], hx(t["cps"])) for t in TABLE).encode()).hexdigest(), note="sha256 of the lines '<index> <codepoints>' for the whole table")
for t in TABLE: vec("table_entry", index=t["index"], codepoints=hx(t["cps"]), cldr=t["name"], utf8_bytes=t["utf8"], lexicon_bytes=t["lex"])
for idx, sp in [(1, False), (1, True), (15, False), (15, True), (16, False), (127, False), (128, True), (len(TABLE), False), (2047, False)]:
    tk = lex_token(idx, sp); vec("lexicon_token", index=idx, space_before=sp, hex=tk.hex(), bytes=len(tk))
for tk in ["08", "0c", "78", "7c", "8001", "f807", "8408"]:
    i, sp, n = lex_decode(bytes.fromhex(tk)); entry = next((t for t in TABLE if t["index"] == i), None)
    vec("lexicon_decode", hex=tk, index=i, space_before=sp, consumed=n, codepoints=hx(entry["cps"]) if entry else None, shown=None if entry else "[emoji #%d]" % i)
vec("lexicon_decode_beyond_table", hex="a80c", index=lex_decode(bytes.fromhex("a80c"))[0], shown="[emoji #197]", note="index beyond the receiver's table: placeholder and the Upgrade recommended notice")
vec("lexicon_v1_reader", expect="payload version 2 text is skipped with a notice (30.4); a text without emoji tokens stays version 1")
for t in TABLE[:12] + TABLE[-6:]: vec("utf8_cost", codepoints=hx(t["cps"]), utf8_bytes=t["utf8"], lexicon_bytes=t["lex"])
RES = [[0x1F44D], [0x1F44D, 0x1F3FD], [0x1F600, 0x1F3FD], [0x2764], [0x2764, 0xFE0F], [0x2764, 0xFE0E], [0x2764, 0xFE0F, 0x200D, 0x1F525], [0x1F43B, 0x200D, 0x2744, 0xFE0F], [0x1F3F3, 0xFE0F, 0x200D, 0x1F308],
       [0x1F62E, 0x200D, 0x1F4A8], [0x1F468, 0x200D, 0x1F469, 0x200D, 0x1F467], [0x1F1FA, 0x1F1F8], [0x35, 0xFE0F, 0x20E3], [0x2603], [0x1FAE0], [0x4E2D]]
for c in RES:
    vec("resolve", codepoints=hx(c), color_with_font=[list(i) for i in resolve(c, "color", True)], mono_with_font=[list(i) for i in resolve(c, "mono", True)], mono_no_font=[list(i) for i in resolve(c, "mono", False)])
vec("fallback_box", codepoints="1F6DD", layout="square side 1.2 x cap height, 1 px outline, Hershey font 0 hex digits in up to two rows (U+ on the first row for 5+ digits)")
vec("no_raster_no_gif", expect="a GIF or raster payload is not part of this ADR; an editor converts simple GIFs to vector animation before sending (§E.10)")
(HERE / "emoji-table-vectors.json").write_text(json.dumps(dict(note="ADR 0017 section E: expected values for the shortcut table, token decoding and the fallback resolver (build_emoji.py). The reference font itself is not tested here (its glyphs are the font's).", count=len(V), vectors=V), indent=1, ensure_ascii=False))
(HERE / "index-emoji.json").write_text(json.dumps([dict(file="emoji-table-index.svg", section="emoji", id=t["index"], name=t["name"], codepoints=hx(t["cps"]), group=t["group"], lexicon_bytes=t["lex"]) for t in TABLE], indent=1, ensure_ascii=False))
print("emoji table sheet", W, H, "entries", len(TABLE), "vectors", len(V))
