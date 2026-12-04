#!/usr/bin/env python3
"""ADR 0017 section C: texture contact sheet, per-swatch SVGs and registry rows from the integer-math prototype."""
import colorsys, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import texgen as T, presets as P
from svgkit import *

SZ = 120                      # swatch px in the sheet
OUT = HERE / "swatches"; OUT.mkdir(exist_ok=True)

def hue_rot(c, deg):
    r, g, b, a = c
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    r2, g2, b2 = colorsys.hls_to_rgb((h + deg / 360) % 1, l, s)
    return (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)

def recolor(row):
    if row["theme"]:                       # theme presets: a blue-ink theme (as an alternate theme would give)
        ink = (29, 78, 137, 255); paper = (234, 242, 251, 255)
        return [paper, ink, ink] if row["colors"][0][3] else [paper, ink, ink]
    return [hue_rot(c, 205) if c[3] else c for c in row["colors"]]

def sample(row, **kw):
    ppu = SZ / (row["scale"] * row["view"]) * kw.pop("zoom", 1.0)
    o = -row["view"] * row["scale"] / 2 if row.get("center") else 0.0
    return T.render_texture(row, SZ, SZ, ppu, ox=o, oy=o, **kw)

BLOCKS = []
meta = []
for row in P.ROWS:
    base = sample(row)
    rc = sample(row, cols=recolor(row))
    # rotated / scaled variant: +34 degrees, scale x1.5, seed 7  (rendered at the same pixels-per-unit as the default)
    v3 = sample(row, angle=row["angle"] + 96, scale=row["scale"] * 1.5, seed=7, zoom=1 / 1.5)
    avg = T.flat_average(row)
    row["avg"] = avg
    BLOCKS.append((row, base, rc, v3))

# ------------------------------------------------------------------ registry rows json
rows_json = []
for r in P.ROWS:
    rows_json.append(dict(id=r["id"], name=r["name"], category=r["cat"], tier=r["tier"], family=r["fam"], scale=r["scale"],
                          angle=r["angle"], flow=bool(r["flow"]), theme_colors=bool(r["theme"]),
                          colors=["#%02x%02x%02x%s" % (c[0], c[1], c[2], "" if c[3] == 255 else "%02x" % c[3]) for c in r["colors"]],
                          avg_rgba=r["avg"],
                          layers=[dict(family=L["f"], ramp=L["ramp"], colors=L["idx"], tint=L.get("tint", 0),
                                       params={k: (list(v) if isinstance(v, tuple) else v) for k, v in L["P"].items()}) for L in r["layers"]]))
(HERE / "textures-v1.json").write_text(json.dumps(dict(
    note="ADR 0017 section C prototype registry rows. Numbers are fitted to the prototype in texgen.py and are provisional.",
    sin1024_sha_hint="S[i]=round(32768*sin(2*pi*i/1024))", presets=rows_json), indent=1))

# ------------------------------------------------------------------ per-swatch svgs (default look, 128 px)
def swatch_svg(row, img, size=128):
    body = (f'<rect width="{size}" height="{size}" fill="url(#chk)"/>'
            f'<image width="{size}" height="{size}" xlink:href="{png_uri(img)}"/>'
            f'<rect x=".5" y=".5" width="{size-1}" height="{size-1}" fill="none" stroke="#9aa5b1" stroke-width="1"/>')
    return svg_doc(size, size, body)

index = []
for row, base, rc, v3 in BLOCKS:
    fn = f"tex_{row['id']:03d}_{row['name']}.svg"
    big = sample(row)  # same pixels; 120 px
    (OUT / fn).write_text(swatch_svg(row, base, SZ))
    index.append(dict(file=f"swatches/{fn}", section="texture", id=row["id"], name=row["name"], category=row["cat"],
                      tier=row["tier"], family=row["fam"], scale=row["scale"], angle=row["angle"], flow=bool(row["flow"]),
                      theme_colors=bool(row["theme"]), avg_rgba=row["avg"],
                      bytes_define=5, bytes_use=2, note="raster swatch embedded in SVG; the preset is generated at the receiver"))
(HERE / "index-textures.json").write_text(json.dumps(index, indent=1))

# ------------------------------------------------------------------ contact sheet
COLS = 4
PAD = 14; GAP = 4
BW = 3 * SZ + 2 * GAP                          # one preset block width
HEAD = 30
BH = HEAD + SZ + 12
W = PAD * 2 + COLS * BW + (COLS - 1) * 18
y = 96
body = [text(PAD, 34, "ADR 0017 §C  Vector texture library: 100 presets (63 core, 37 extended)", 22, "#111", weight="bold"),
        text(PAD, 56, "Each block: default colours | recolour (hue turned 205°, or an alternate blue-ink theme for theme presets) | "
                      "rotated +34°, scale ×1.5, seed 7.  Chip = flat-average fallback colour.", 12, "#444"),
        text(PAD, 74, "Integer-math prototype (texgen.py): lowbias32 hash, Q16.16 value noise, 3×3 Worley, six families.  "
                      "Checker = transparent ('through') areas.  Swatches are magnified views; the cells-across count differs per preset.", 12, "#444")]
cats = []
for row, *_ in BLOCKS:
    if row["cat"] not in cats: cats.append(row["cat"])
for tier_label, tier in (("CORE TIER (ids 1–63): every decoder must render these", "core"),
                         ("EXTENDED TIER (ids 64–100): bundled; may fall back to the flat average", "ext")):
    body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="30" fill="#1d3557"/>')
    body.append(text(PAD + 10, y + 20, tier_label, 15, "#fff", weight="bold")); y += 42
    for cat in cats:
        items = [b for b in BLOCKS if b[0]["cat"] == cat and b[0]["tier"] == tier]
        if not items: continue
        body.append(text(PAD, y + 14, f"{cat}  ({len(items)})", 15, "#1d3557", weight="bold"))
        body.append(f'<line x1="{PAD}" x2="{W-PAD}" y1="{y+20}" y2="{y+20}" stroke="#c4ccd6"/>'); y += 28
        for k, (row, base, rc, v3) in enumerate(items):
            cx = PAD + (k % COLS) * (BW + 18); cy = y + (k // COLS) * (BH + 8)
            col = "#b3261e" if row["tier"] == "ext" else "#1b6e3c"
            body.append(f'<rect x="{cx}" y="{cy}" width="{BW}" height="{HEAD-6}" fill="#f1f4f8"/>')
            body.append(text(cx + 5, cy + 15, f'{row["id"]}', 13, "#111", weight="bold"))
            body.append(text(cx + 5 + 8 * len(str(row["id"])) + 10, cy + 15, row["name"], 13, "#111", weight="bold"))
            body.append(text(cx + 5, cy + 26, f'{row["fam"]}  ·  scale {row["scale"]}' + ("  ·  flow" if row["flow"] else ""), 9.5, "#555"))
            body.append(f'<rect x="{cx+BW-62}" y="{cy+4}" width="36" height="14" rx="3" fill="{col}"/>')
            body.append(text(cx + BW - 44, cy + 14.5, "CORE" if row["tier"] == "core" else "EXT", 9, "#fff", "middle", "bold"))
            a = row["avg"]
            body.append(f'<rect x="{cx+BW-22}" y="{cy+3}" width="18" height="18" rx="3" fill="rgb({a[0]},{a[1]},{a[2]})" stroke="#888" stroke-width=".7"/>')
            for j, img in enumerate((base, rc, v3)):
                sx = cx + j * (SZ + GAP); sy = cy + HEAD
                body.append(f'<rect x="{sx}" y="{sy}" width="{SZ}" height="{SZ}" fill="url(#chk)"/>')
                body.append(f'<image x="{sx}" y="{sy}" width="{SZ}" height="{SZ}" xlink:href="{png_uri(img)}"/>')
                body.append(f'<rect x="{sx+.5}" y="{sy+.5}" width="{SZ-1}" height="{SZ-1}" fill="none" stroke="#9aa5b1"/>')
        y += ((len(items) + COLS - 1) // COLS) * (BH + 8) + 6
H = y + 10
svg = svg_doc(W, H, "".join(body))
(HERE / "texture-index.svg").write_text(svg)
import cairosvg
cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "texture-index.png"))
print("texture sheet", W, H, "svg KB", len(svg) // 1024)
