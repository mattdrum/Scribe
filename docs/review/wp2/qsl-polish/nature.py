"""Native SCRIBE studies: summit skyline and a tropical reef.

The same scenery geometry is drawn in each appearance. Every source color
comes from the starter pack role mapping supplied by the caller.
"""

from pcb import mix

CANVAS_W = 640
CANVAS_H = 408
ANTENNA = 41
PALM = 42


def _mountain_shapes(b, r):
    # Three ridges: muted far silhouettes, a shaded snow peak and a
    # near shelf. Earlier detail deliberately trails into the data panel.
    far = b.lingrad(0, 272, 0, 398, [(0, r["muted"]), (1, r["shade"])])
    stone = b.lingrad(362, 341, 590, 382, [(0, r["shade"]), (.52, r["head"]), (1, r["accent"])])
    low = b.lingrad(0, 352, 0, 408, [(0, r["shade"]), (1, r["bg"])])
    hatch = b.pal.hatch("/", 7, .6, r["line"], r["head"])
    b.polygon([(0, 339), (57, 293), (73, 300), (125, 265), (161, 299),
               (195, 319), (239, 301), (295, 348), (338, 332), (387, 351),
               (441, 323), (469, 337), (506, 311), (551, 342), (623, 301),
               (640, 316), (640, 408), (0, 408)], fill=far, stroke=None)
    b.polygon([(0, 369), (106, 344), (160, 365), (233, 339), (284, 348),
               (325, 331), (369, 356), (421, 342), (457, 347), (506, 310),
               (531, 303), (565, 276), (585, 302), (598, 313), (615, 329),
               (640, 346), (640, 408), (0, 408)], fill=stone, stroke=None)
    # Etched left-facing foothills lead into the inset, not into the text.
    for i, (start, peak, end) in enumerate(((0,60,235),(0,103,296),(0,131,330))):
        yy=352+i*11
        b.path(start,yy,fill=mix(r["head"],r["shade"],.28+i*.16),
               stroke=mix(r["muted"],r["head"],.72),width=.8).cubic(
            (peak-29,yy+1),(peak-14,yy-32),(peak,yy-26)).cubic(
            (peak+25,yy-14),(end-35,yy+12),(end,yy+1)).line(end,408).line(0,408).close().end()
    b.polygon([(565, 276), (554, 304), (536, 316), (530, 327), (510, 338),
               (487, 370), (570, 392), (620, 368), (597, 326)], fill=hatch)
    b.polygon([(531, 303), (565, 276), (585, 302), (598, 313),
               (584, 312), (577, 302), (567, 308), (561, 296),
               (552, 303), (542, 302), (542, 309), (525, 313)],
              fill=r["hilite"])
    b.polyline([(506, 310), (531, 303), (565, 276), (585, 302), (598, 313),
                (615, 329), (640, 346)], fill=None, stroke=r["ink"], width=1, capjoin=5)
    b.path(0, 381, fill=low, stroke=None).cubics([
        ((65, 374), (87, 354), (152, 368)),
        ((189, 376), (215, 394), (261, 392)),
        ((315, 388), (343, 359), (389, 367)),
        ((441, 378), (474, 393), (531, 381)),
        ((570, 369), (610, 367), (640, 379)),
    ]).lines([(640, 408), (0, 408)]).close().end()
    p = b.path(31, 390, fill=None, stroke=r["line"], width=1, dash=(4, 5), capjoin=5)
    p.cubics([((110, 371), (130, 371), (172, 385)),
              ((221, 403), (261, 405), (302, 392)),
              ((357, 374), (377, 370), (421, 384)),
              ((477, 405), (541, 393), (593, 382))]).end()
    b.style(dash=())


def antenna_symbol(b, r, sid=ANTENNA):
    """A stand-alone local symbol for a mast, two elements and three wave arcs."""
    a = b.symbol(sid)
    a.polyline([(-9, 0), (0, -48), (9, 0)], fill=None, stroke=r["headink"], width=4, capjoin=5)
    a.polyline([(-9, 0), (0, -48), (9, 0)], stroke=r["ink"], width=1.5)
    a.line(-6, -14, 6, -14)
    a.line(-4, -27, 4, -27)
    a.line(-12, -42, 12, -42, stroke=r["accent2"], width=2.25)
    a.line(-7, -48, 7, -48)
    # ARC angles in screen coordinates, centered above the physical radiator.
    for radius in (10, 17, 25):
        a.arc(0, -48, radius, 217, 106, stroke=r["accent"], width=3, capjoin=5)
    a.circle(0, -48, 2, fill=r["headink"], stroke=None)
    return sid


def _summit(b, r):
    _mountain_shapes(b, r)
    b.use(antenna_symbol(b, r), 565, 276, scale=1.625)


def _palm(b, r):
    p = b.symbol(PALM)
    # Leaning trunk, dark silhouette broken by a single engraved seam.
    p.path(-4, 0, fill=r["ink"], stroke=r["accent"], width=1.05, capjoin=5).cubic(
        (-6, -32), (4, -68), (16, -88)
    ).line(22, -87).cubic(
        (12, -57), (9, -32), (8, 0)
    ).close().end()
    p.path(4, -8, fill=None, stroke=r["line"], width=1, dash=(2, 4)).cubic(
        (4, -36), (8, -66), (18, -84)
    ).end()
    p.style(dash=())
    # Break the palm's crown into unmistakable curved fronds, not a star.
    for outer, turn, inner in (
        (((4, -107), (-22, -112), (-38, -89)), ((-19, -100), (-6, -99), (3, -91)), (-4, -89)),
        (((-1, -99), (-22, -99), (-39, -65)), ((-21, -79), (-10, -80), (1, -81)), (-5, -78)),
        (((3, -103), (8, -126), (25, -126)), ((16, -114), (15, -107), (20, -99)), (24, -104)),
        (((30, -105), (50, -106), (66, -84)), ((47, -94), (38, -93), (32, -85)), (38, -89)),
        (((34, -96), (50, -87), (55, -64)), ((43, -77), (36, -80), (30, -77)), (33, -83)),
    ):
        p.path(18, -89, fill=r["ink"], stroke=r["accent"], width=1.05).cubic(*outer).cubic(
            *turn
        ).line(*inner).line(18, -83).close().end()
    p.circle(18, -84, 3, fill=r["accent2"], stroke=r["ink"], width=.5)
    return PALM


def _island(b, r):
    water = b.lingrad(0, 299, 0, 407, [(0, mix(r["head"],r["muted"],.24)), (.48, r["head"]), (1, mix(r["head"],r["bg"],.46))])
    b.rect(0, 299, 640, 109, fill=water, stroke=None)
    b.line(0, 299, 640, 299, fill=None, stroke=r["line"], width=1)
    b.line(23, 302, 85, 302, stroke=r["hilite"], width=1.25)
    b.line(548, 302, 632, 302)
    # A flat reef line and a curling beach in perspective, never a mountain.
    b.path(0, 369, fill=r["paper"], stroke=None).cubics([
        ((82, 374), (92, 354), (159, 361)),
        ((209, 367), (249, 392), (311, 396)),
        ((390, 401), (434, 360), (510, 351)),
        ((559, 345), (596, 349), (640, 337)),
    ]).lines([(640, 408), (0, 408)]).close().end()
    foam = b.path(0, 363, fill=None, stroke=r["headink"], width=2, capjoin=5)
    foam.cubics([((83, 365), (100, 346), (159, 354)),
                 ((222, 363), (257, 388), (319, 388)),
                 ((415, 386), (439, 348), (502, 345)),
                 ((560, 337), (602, 341), (640, 330))]).end()
    b.path(0, 397, fill=None, stroke=r["accent2"], width=1, dash=(5, 5), capjoin=5).cubics([
        ((44, 405), (91, 388), (129, 389)),
        ((185, 388), (205, 399), (230, 406)),
    ]).end()
    b.style(dash=())
    for x, y in [(55, 318), (174, 323), (292, 339), (416, 317), (511, 324)]:
        b.path(x, y, fill=None, stroke=r["headink"], width=1.2, capjoin=5).cubics([
            ((x + 9, y - 6), (x + 16, y + 6), (x + 26, y)),
            ((x + 31, y - 4), (x + 37, y - 3), (x + 42, y - 1)),
        ]).end()
    for x,y in ((11,340),(110,338),(243,322),(368,349),(465,332),(562,320),(590,345)):
        b.path(x,y,fill=None,stroke=mix(r["head"],r["headink"],.53),width=.85,
               capjoin=5).cubic((x+9,y-3),(x+19,y+2),(x+34,y)).end()
    sand = b.pal.hatch(".", 8, .6, r["line"], r["paper"])
    b.path(463, 408, fill=sand, stroke=None).cubic(
        (497, 381), (544, 367), (591, 365)
    ).quad((620, 364), (640, 357)).line(640, 408).close().end()
    palm = _palm(b, r)
    b.use(palm, 40, 379, scale=.625)
    b.use(palm, 565, 386, scale=1.0625)


def draw(b, roles, family):
    """Draw one theme-role-based background before the common QSL panel."""
    b.cur.add("PUSH")
    try:
        if family == "summit":
            _summit(b, roles)
        elif family == "island":
            _island(b, roles)
        else:
            raise ValueError(f"unknown nature sample: {family}")
    finally:
        b.cur.add("POP")
