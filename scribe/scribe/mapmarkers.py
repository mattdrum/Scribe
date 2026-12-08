"""V1 map-marker authoring. Registered identities select a compound document-local body."""

from dataclasses import dataclass
from functools import lru_cache

from . import fieldicons, mapsyms, themes
from .svgio import optimize_path, parse_path


def path_ops(path, size, flags=2):
    return optimize_path(
        parse_path(path),
        lambda pt: tuple(round((v - 12) * size / 24) for v in pt),
        detect_splines=False,
    ) + [("P_END", flags)]


def intern(builder, ops, *, nonzero=False):
    for sid, sub in builder.symbols:
        if (sid or not nonzero) and sub.cur.ops == ops:
            return sid
    occupied = {sid for sid, _ in builder.symbols}
    for sid in range(int(nonzero), 128):
        if sid not in occupied:
            builder.symbol(sid).cur.ops.extend(ops)
            return sid
    raise ValueError("no free document-local symbol ID")


# These are role definitions. Bodies never contain literal RGB values.
ROLES = {
    "waypoint": ("#252746", "#d9d8fd"),
    "flag-red": ("#79132e", "#ffb3bf"),
    "flag-blue": ("#153977", "#a9cbff"),
    "terrain": ("#163a1d", "#a9df99"),
    "transport": ("#203853", "#b2d4ea"),
    "water": ("#084361", "#8ee3ef"),
    "service": ("#101e40", "#b8d6ff"),
    "radio": ("#461853", "#edb7fd"),
    "medical": ("#521023", "#ffafbc"),
    "hazard": ("#4a3000", "#ffda70"),
    "fire": ("#501207", "#ffb49a"),
    "fire-apparatus": ("#bf2919", "#ff6271"),
    "fire-apparatus-shadow": ("#740012", "#ff6271"),
    "command": ("#301c54", "#d9bdff"),
}
SHAPES = {
    "resource": "M4 1H20Q23 1 23 4V20Q23 23 20 23H4Q1 23 1 20V4Q1 1 4 1Z",
    "round": fieldicons.ring(12, 12, 11),
    "diamond": "M12 1L23 12 12 23 1 12Z",
    "triangle": "M12 1L23 22H1Z",
    "square": "M1 1H23V23H1Z",
    "star": "M12 1l3 7 8 1-6 6 2 8-7-4-7 4 2-8-6-6 8-1Z",
    "pin": "M12 24Q1 13 2 9Q2 1 12 1Q22 1 22 9Q23 13 12 24Z",
}
# Glyphs already drawn in C2 are read from their unframed centreline masters.
# The remainder are original map features in the same 24-unit design square.
EXTRA = {
    "pin": fieldicons.ring(12, 12, 5),
    "flag": "M4 22V2l16 4-6 4 6 4-16-3",
    "flag_blue": "M4 22V2l16 4-6 4 6 4-16-3M7 6l5 1",
    "triangle": "M12 5l7 13H5Z",
    "square": "M5 5h14v14H5Z",
    "diamond": "M12 3l9 9-9 9-9-9Z",
    "star": "M12 3l2 6 7 1-5 5 1 6-5-3-5 3 1-6-5-5 7-1Z",
    "dot": fieldicons.ring(12, 12, 3),
    "x_mark": "M3 3l18 18M21 3L3 21",
    "house": "M1 11l11-9 11 9M5 9v13h14V9M10 22v-7h4v7",
    "car": "M2 15l2-6 4-4h8l4 4 2 6v3H2ZM5 12h14M6 18v3m12-3v3",
    "truck": "M1 5h13v12H1ZM14 9h5l4 5v3h-9"
    + fieldicons.ring(5, 18, 2)
    + fieldicons.ring(19, 18, 2),
    "bicycle": fieldicons.ring(5, 16, 4)
    + fieldicons.ring(19, 16, 4)
    + "M5 16l5-9 4 9H5m9 0 4-8-2-4h4M8 7h5",
    "boat": "M1 16h22l-5 6H7ZM12 2v12H3ZM14 5l6 9h-6Z",
    "aircraft": "M12 1l2 8 9 5-9-2v6l4 3-6-1-6 1 4-3v-6l-9 2 9-5Z",
    "school": "M1 10l11-8 11 8M4 9v13h16V9M10 22v-6h4v6" + fieldicons.ring(12, 9, 2),
    "tent": "M1 21L12 3l11 18ZM7 21l5-10 5 10",
    "water": "M12 1Q4 11 4 15a8 8 0 0 0 16 0Q20 11 12 1Z",
    "balloon": fieldicons.ring(12, 8, 6) + "M7 13l3 6h4l3-6M9 19h6v3H9Z",
    "weather": "M2 16q-2-6 5-7 2-8 10-3 4 1 3 6 6 5-2 5H5M8 19l-2 3m8-3-2 3",
    "hotel": "M4 2v20M20 2v20M4 12h16",
    "summit": "M1 21L10 3l6 10 3-5 4 13ZM7 9l3 2 3-3",
    "trailhead": "M8 23V2m0 2h11l4 4-4 4H8M8 14H4l-3 3 3 3h4",
    "parking": "M7 22V3h6q9 0 6 7-1 3-6 3H7",
    "fuel": "M3 21V3h11v18ZM5 6h7v5H5ZM14 12h2q2 0 2 3v3q4 4 4-1V9l-5-5",
    "food": "M3 2v7q0 5 6 5V2m-3 0v21m14 0V2q-8 5-6 12h6",
    "restroom": fieldicons.ring(6, 4, 2)
    + fieldicons.ring(18, 4, 2)
    + "M3 9h6v7H8v6H4v-6H3ZM18 8l4 9h-3v5h-2v-5h-3Z",
    "grid": "M2 2h20v20H2ZM9 2v20m6-20v20M2 9h20M2 15h20",
    "camera": "M1 7h6l2-4h6l2 4h6v14H1Z" + fieldicons.ring(12, 13, 4),
}
LEGEND_GLYPHS = {
    "hospital": "M1 10l11-8 11 8M4 9v13h16V9M12 10v9m-4-5h8",
    "grid": "M12 2v20M2 12h20",
    "ambulance": "M2 16V5h12v5h5l3 6h-3m-4 0H8m-5 0H2M8 7v6m-3-3h6"
    + fieldicons.ring(6, 17, 2)
    + fieldicons.ring(18, 17, 2),
    "fire_truck": "M1 16V9h13l3-4h3l3 6v5h-3m-5 0H8M2 6l12-4m-10 6 10-4"
    + fieldicons.ring(5, 17, 2)
    + fieldicons.ring(18, 17, 2),
}
# Reduced centreline cues for the authoring legend, not the registered USE
# bodies. Give the Yagi a horizontal boom and three successively shorter
# elements. The repeater instead has a detached pair of outward radio arcs
# above a vertical mast. Keep both sets of gaps open at native key size.
COMPACT_RADIO = {
    "yagi": "M3 12H22M5 3V21M12 6V18M19 9V15",
    "repeater": "M5 3Q-1 8 5 12M19 3Q25 8 19 12M12 8V22M8 22H16",
}
# On-face ink alternatives for a boxed legend. The resolver tests these named
# neutral roles against both the semantic face and the local map.
LEGEND_INKS = {
    "slate": "#526171",
    "steel": "#6c7987",
    "mist": "#89949e",
    "silver": "#a4b0bb",
}


@dataclass(frozen=True)
class Marker:
    sid: int
    name: str
    frame: str
    role: str
    glyph: str
    anchor: str


def _marker(index, entry):
    name = entry[0]
    sid = mapsyms.SYM_BASE + index
    frame, role = "resource", "service"
    group_roles = {
        "waypoint": "pin square diamond star dot x_mark",
        "flag-red": "flag",
        "flag-blue": "flag_blue",
        "terrain": "triangle tent summit trailhead",
        "transport": "car truck bicycle aircraft helicopter balloon",
        "water": "water boat",
        "medical": "hospital red_cross ambulance aid_station",
        "fire": "fire",
        "fire-apparatus": "fire_truck",
        "command": "eoc command_post",
        "hazard": "danger",
        "radio": "antenna yagi digipeater repeater dish atv",
    }
    for candidate, names in group_roles.items():
        if name in names.split():
            role = candidate
            break
    if name in SHAPES:
        frame = name
    elif name in ("danger", "fire"):
        frame = "diamond"
    elif (
        name
        in "dot x_mark eoc aid_station red_cross person eyeball antenna yagi repeater digipeater dish atv".split()
    ):
        frame = "round"
    map_glyphs = {
        "hospital": LEGEND_GLYPHS["hospital"],
        "digipeater": EXTRA["star"],
        "repeater": "M12 8v14m-5 0h10M7 5q-5 4 0 8m10-8q5 4 0 8M4 2q-9 7 0 14m16-14q9 7 0 14",
    }
    inner = map_glyphs[name] if name in map_glyphs else (
        fieldicons.ICONS[fieldicons.ALIASES[sid]].stylized
        if sid in fieldicons.ALIASES
        else EXTRA[name]
    )
    return Marker(sid, name, frame, role, inner, "tip" if name == "pin" else "centre")


MARKERS = {m.sid: m for m in (_marker(i, e) for i, e in enumerate(mapsyms.SYMS))}


def paints(theme, role, overrides=None, underlay=None, *, boxed=False):
    """Resolve semantic fill, on-face glyph and two casing roles at placement."""
    paper = theme["colors"]["paper"]
    ink = theme["colors"]["ink"]
    face = max(ROLES[role], key=lambda c: themes.contrast(underlay or paper, c))
    # Use the vermilion face on light paper. The deep pair protects its casing on
    # midtone terrain where a saturated red cannot clear the contrast floor.
    if role == "fire-apparatus" and themes.contrast(underlay or paper, face) < 4.5:
        face = max(ROLES["fire-apparatus-shadow"], key=lambda c: themes.contrast(underlay or paper, c))
    opposite = max((paper, ink), key=lambda c: themes.contrast(face, c))
    # Where the display gives the *whole* symbol 13 pixels, a midtone can
    # distinguish the glyph from both its coloured face and its surroundings.
    if boxed and underlay:
        candidates = (opposite, *LEGEND_INKS.values())
        legible = [c for c in candidates if themes.contrast(c, face) >= 3.5]
        opposite = max(
            legible or [opposite],
            key=lambda c: min(themes.contrast(c, face), themes.contrast(c, underlay)),
        )
    edge, halo = sorted(
        (paper, ink), key=lambda c: themes.contrast(underlay or paper, c)
    )
    chosen = {
        "face": face,
        "glyph": opposite,
        "halo": halo,
        "edge": edge,
        "keyline": opposite,
    }
    chosen.update(overrides or {})
    return chosen


@lru_cache(maxsize=1024)
def _frame(shape, size):
    return path_ops(SHAPES[shape], size, 3)


def define(builder, marker, size, colors, *, boxed=False, compact=False):
    """Bind the two casing paints; face and glyph still inherit the USE state."""
    if size <= 0:
        raise ValueError("positive marker size required")
    inset = {
        "diamond": 0.55,
        "triangle": 0.49,
        "star": 0.43,
        "pin": 0.55,
        "round": 0.69,
    }.get(marker.frame, 0.76)
    radio = COMPACT_RADIO.get(marker.name) if boxed or compact else None
    glyph_path = radio or marker.glyph
    if radio:
        # The two radio shapes spend a little more of the available face on
        # their primary cue; keep their strokes inherited just like other glyphs.
        inset = 0.79
    elif boxed:
        # At legend size the semantic frame supplies the perimeter. Keep the two
        # wheel centres, cab and medical cross or ladder on the emergency vehicles.
        glyph_path = LEGEND_GLYPHS.get(marker.name, glyph_path)
    # A digipeater uses a solid five-point APRS star inside the radio frame.
    # Bind the glyph fill to the caller's glyph paint in its own scope.
    glyph = path_ops(glyph_path, size * inset * (0.89 if boxed and not radio else 1))
    if marker.name == "digipeater":
        glyph = [("PUSH",), ("FILL", builder.color(colors["glyph"])), *glyph[:-1], ("P_END", 1), ("POP",)]
    # Reserve both slots before modifying the builder if the document is full.
    existing = next((i for i, s in builder.symbols if s.cur.ops == glyph), None)
    if existing is None and len({i for i, _ in builder.symbols}) >= 127:
        raise ValueError("compound marker needs two free document-local symbol IDs")
    inner = intern(builder, glyph)
    # Case thickness belongs to the outer marker. The nested line glyph inherits caller WIDTH.
    if boxed:
        # Flat fills register even the outer ring inside the available keyline.
        fsize = size * 24 / 22
        if marker.frame == "pin":
            fsize = size * 24 / 23
        y = -round(fsize / 2) if marker.anchor == "tip" else 0
        gy = y + round(
            size
            * (
                -0.10
                if marker.frame == "pin"
                else 0.10
                if marker.frame == "triangle"
                else 0
            )
        )
        ops = [("PUSH",), ("TRANSLATE", 0, y), ("PUSH",)]
        # A knockout isolates the coloured frame even over an unrelated contour
        # or a second map feature. Its square is the allocated legend cell.
        plate = SHAPES["resource"]
        ops.extend(
            [
                ("FILL", builder.color(colors["halo"])),
                *path_ops(plate, size * 24 / 22, 1),
            ]
        )
        ops.extend(
            [
                ("FILL", builder.color(colors["keyline"])),
                *path_ops(SHAPES[marker.frame], fsize * 0.89, 1),
            ]
        )
        ops.extend(
            [
                ("POP",),
                *path_ops(SHAPES[marker.frame], fsize * 0.84, 1),
                ("POP",),
                ("USE", inner, (0, gy), 16),
            ]
        )
        return intern(builder, ops, nonzero=True)
    # Keep the semantic frame at its nominal map size. As on a road shield,
    # a round exterior casing continues at corners and outside narrow points.
    frame_size = size
    outer_width, inner_width = 0.24 * size, 0.17 * size
    y = -round((frame_size + outer_width) / 2) if marker.anchor == "tip" else 0
    gy = y + round(
        size
        * (
            -0.10
            if marker.frame == "pin"
            else 0.10
            if marker.frame == "triangle"
            else 0
        )
    )
    frame = _frame(marker.frame, frame_size)
    ops = [("PUSH",), ("TRANSLATE", 0, y), ("CAPJOIN", 5)]
    for name, width in (("edge", outer_width), ("halo", inner_width)):
        ops.extend(
            [
                ("STROKE", builder.color(colors[name])),
                ("WIDTH", max(1, round(2 * width))),
                *frame,
            ]
        )
    ops.extend([("POP",), ("USE", inner, (0, gy), 16)])
    return intern(builder, ops, nonzero=True)


def place(
    builder,
    sid,
    x,
    y,
    size=26,
    theme="modern",
    role=None,
    overrides=None,
    *,
    geographic=False,
    label="",
    width=None,
    underlay=None,
    boxed=False,
    compact=False,
):
    """Place a known waypoint or a Marker carrying a site glyph. Width in output grid units."""
    marker = sid if isinstance(sid, Marker) else MARKERS[sid]
    theme = themes.get(theme) if isinstance(theme, str) else theme
    colors = paints(theme, role or marker.role, overrides, underlay, boxed=boxed)
    compact = compact or (geographic and size <= 13)
    if (boxed or compact) and marker.name in COMPACT_RADIO and "glyph" not in (overrides or {}):
        # The surrounding keyline still balances both sides of the edge.
        # Give the radio centreline its own paint when that compromise is too dim.
        if themes.contrast(colors["glyph"], colors["face"]) < 4.5:
            colors["glyph"] = max(
                (theme["colors"]["paper"], theme["colors"]["ink"]),
                key=lambda color: themes.contrast(color, colors["face"]),
            )
    scale = 4 if geographic else 1  # GEOMARK's registered physical scale is 1/4.
    sym = define(
        builder, marker, size * scale, colors,
        boxed=boxed, compact=compact,
    )
    with builder.group():
        # Raw ops preserve the builder's cached caller state across PUSH/POP.
        builder.cur.add("FILL", builder.color(colors["face"]))
        builder.cur.add("STROKE", builder.color(colors["glyph"]))
        builder.cur.add("CAPJOIN", 5)
        if width is not None or geographic:
            builder.cur.add(
                "WIDTH", max(1, round(2 * scale * (0.5 if width is None else width)))
            )
        if geographic:
            builder.geomark(x, y, label, sym)
        else:
            builder.use(sym, x, y)
    return sym
