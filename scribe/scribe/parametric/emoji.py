from functools import lru_cache
from .resources import rows, registry


@lru_cache(maxsize=1)
def characters():
    return {r["index"]:"".join(chr(int(cp,16)) for cp in r["codepoints"].split())
            for r in rows("emoji-table-v1","entries")}


@lru_cache(maxsize=1)
def by_initial():
    result = {}
    for index, text in characters().items():
        result.setdefault(text[0], []).append((text, index))
    return result


def matches(text, pos):
    for candidate, index in by_initial().get(text[pos],()):
        if text.startswith(candidate,pos):
            yield pos+len(candidate),index


def draw_run(renderer, st, x, y, text, size, align):
    """Draw Noto clusters at the surrounding text baseline."""
    from .. import hershey
    from .art import place
    font = registry("noto-emoji-outlines")
    glyphs = font["glyphs"]
    if not any(str(ord(c)) in glyphs for c in text):
        return False
    runs = []
    plain = ""
    i = 0
    while i < len(text):
        c = text[i]
        glyph = glyphs.get(str(ord(c)))
        if glyph is None or text[i+1:i+2] == "\ufe0e":
            plain += c
            i += 1
            continue
        if plain:
            runs.append((None,plain,hershey.place(st["font"],plain,0,0,size,0)[1]))
            plain = ""
        runs.append((glyph,c,size))
        i += 1
        if text[i:i+1]=="\ufe0f":
            i += 1
    if plain:
        runs.append((None,plain,hershey.place(st["font"],plain,0,0,size,0)[1]))
    if all(g is None for g,_,_ in runs):
        return False
    total = sum(w for _,_,w in runs)
    x -= total/2 if align & 3 == 1 else total if align & 3 == 2 else 0
    ink = "#%02x%02x%02x" % renderer.color_of(st["tcolor"])[:3]
    for glyph,c,w in runs:
        if glyph is None:
            renderer.text(dict(st,emoji_resolved=True),x,y,c,talign=align & ~3,size=size)
        else:
            em = font["units_per_em"]
            k = size/em
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {em} {em}"><path fill="{ink}" d="{glyph["path"]}"/></svg>'
            place(renderer,st,svg,(k,0,0,-k,x,y))
        x += w
    return True
