"""Material palette and mono paint for the built-in line styles.

The renderer accepts RGB8 overrides keyed by a named slot (e.g. copper.base).
Other colours use kind.<id>.<default hex RGB>, scoped to their own kind.
"""
from dataclasses import dataclass

# The catalogue records mono even for kinds with no natural palette.
MONO_DEFAULT = {12, 21, 22, 25, 27, *range(30, 39), 70, 75, 77, 78, 93, 94, 95,
                *range(114, 126)}
COLOUR_DEFAULT = {106, 107, 108, 110, 111, 112, 113, 151, *range(159, 168)}


@dataclass(frozen=True)
class Slot:
    name: str
    default: int
    accent: bool = False


LIGHTNING_BASE = Slot("lightning.base", 0xf0a000)


def ramp(name, *colours):
    return tuple(Slot(f"{name}.{role}", colour) for role, colour in
                 zip(("outline", "shade", "base", "light", "specular"), colours))


def rgb(colour):
    return (colour >> 16, (colour >> 8) & 255, colour & 255)


def luminance(colour):
    r, g, b = colour[:3]
    return .2126*r + .7152*g + .0722*b


def mono(source, line):
    """Match the source luminance in RGB8, retaining its alpha."""
    y, base = luminance(source), luminance(line)
    return (*at_luminance(line, y, base), source[3])


def at_luminance(line, y, base):
    if y == base:
        return tuple(line[:3])
    if y < base:
        ratio = y/base
        return tuple(round(c*ratio) for c in line[:3])
    ratio = (y-base)/(255-base)
    return tuple(round(c+(255-c)*ratio) for c in line[:3])


def mode(kind, fields):
    toggle = bool(fields.get("params", {}).get("CM"))
    if kind in MONO_DEFAULT:
        return "colour" if toggle else "mono"
    if kind in COLOUR_DEFAULT:
        return "mono" if toggle else "colour"
    return None


def slot_rgb(material, kind, palette):
    if isinstance(material, tuple):
        first, second = (slot_rgb(slot, kind, palette) for slot in material)
        return tuple((a+b+1)//2 for a, b in zip(first, second))
    if isinstance(material, Slot):
        return palette.get(material.name, rgb(material.default))
    return palette.get(f"kind.{kind}.{material:06x}", rgb(material))


def paint_rgba(material, line, kind, selected_mode, palette, authored):
    source = (*slot_rgb(material, kind, palette if selected_mode == "colour" else {}), line[3])
    if selected_mode == "mono":
        return mono(source, line)
    if kind == 151 and authored:
        # Map the natural accent base to the authored colour, keeping the
        # relative positions of the lighter layers between base and white.
        y, anchor, base = luminance(source), luminance(rgb(LIGHTNING_BASE.default)), luminance(line)
        target = base*y/anchor if y < anchor else base+(255-base)*((y-anchor)/(255-anchor))
        return (*at_luminance(line, target, base), line[3])
    if isinstance(material, Slot) and material.accent:
        return line
    return source
