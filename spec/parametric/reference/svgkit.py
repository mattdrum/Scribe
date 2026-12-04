"""tiny SVG helpers shared by the index builders"""
import base64, io, html
import numpy as np
from PIL import Image

FONT = "DejaVu Sans, Liberation Sans, sans-serif"

def esc(s): return html.escape(str(s), quote=True)

def png_uri(rgba, quant=False):
    im = Image.fromarray(rgba, "RGBA") if rgba.shape[-1] == 4 else Image.fromarray(rgba, "RGB")
    if quant:
        im = im.convert("RGB").quantize(colors=192, method=Image.MEDIANCUT, dither=Image.NONE)
    b = io.BytesIO(); im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

def text(x, y, s, size=11, fill="#222", anchor="start", weight="normal", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}" {extra}>{esc(s)}</text>')

CHECKER = ('<pattern id="chk" width="10" height="10" patternUnits="userSpaceOnUse">'
           '<rect width="10" height="10" fill="#e9eef4"/><rect width="5" height="5" fill="#d6dde6"/>'
           '<rect x="5" y="5" width="5" height="5" fill="#d6dde6"/></pattern>')

def svg_doc(w, h, body, defs="", bg="#ffffff"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{CHECKER}{defs}</defs>'
            f'<rect width="{w}" height="{h}" fill="{bg}"/>{body}</svg>')
