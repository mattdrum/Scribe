"""PCB perimeter artwork drawn with existing SCRIBE vector operations."""

def mix(a, b, t):
    channels = (round(int(a[i:i+2], 16)*(1-t) + int(b[i:i+2], 16)*t)
                for i in (1, 3, 5))
    return "#" + "".join(f"{x:02x}" for x in channels)


def draw(b, roles, assembled=False):
    """Draw the board, leaving room for a separate foreground data panel."""
    r = roles
    bg, board, metal = r["bg"], r["panel"], r["accent"]
    edge, silk = r["line"], r["muted"]
    solder = r["accent2"]
    shadow = mix(board, r["shade"], .36)
    trace = mix(board, metal, .71)
    fine = mix(board, metal, .48)
    core = b.lingrad(26, 32, 580, 380, [(0, mix(board, r["hilite"], .13)),
                                       (.56, board), (1, shadow)])
    board_path = [(627, 33), (627, 375), (608, 394), (32, 394), (13, 375),
                  (13, 33), (32, 14), (608, 14)]
    b.path(608, 14, fill=core, stroke=edge, width=2).lines(board_path).close().end()
    inset = [(599, 23), (618, 42), (618, 366), (599, 385), (41, 385),
             (22, 366), (22, 42), (41, 23)]
    b.path(41, 23, fill=None, stroke=mix(board, silk, .46), width=1).lines(inset).close().end()
    # Subtle hatched soldermask around the board fingers; copper stays above.
    hatch = b.pal.hatch("/", 8, .5, mix(board, r["hilite"], .28))
    b.rect(34, 115, 28, 174, r=5, fill=hatch, stroke=None)
    b.rect(578, 115, 28, 174, r=5, fill=hatch, stroke=None)

    def via(sid, radius):
        sym = b.symbol(sid)
        sym.circle(0, 0, radius, fill=metal, stroke=shadow, width=1)
        sym.circle(0, 0, max(1, radius-2), fill=bg, stroke=None)

    via(31, 4)
    via(32, 8)
    for x, y in ((42, 42), (598, 42), (42, 366), (598, 366)):
        b.circle(x, y, 13, fill=None, stroke=fine, width=1)
        b.use(32, x, y)

    def route(pts, color, width):
        b.path(*pts[0], fill=None, stroke=color, width=width,
               capjoin=5).lines(pts[1:]).end()

    # The mechanically repeated 45-degree offset gives the trace banks rhythm.
    left = [
        [(66, 51), (84, 51), (112, 79), (174, 79), (194, 99), (232, 99)],
        [(59, 69), (78, 69), (106, 97), (146, 97), (170, 121)],
        [(50, 94), (50, 118), (70, 138), (70, 209), (84, 223)],
        [(32, 118), (32, 238), (55, 261), (55, 289), (76, 310)],
        [(41, 154), (41, 232), (64, 255), (64, 276), (93, 305)],
        [(71, 233), (81, 243), (81, 280), (105, 304)],
        [(62, 347), (96, 347), (115, 328), (145, 328), (163, 310)],
        [(69, 365), (114, 365), (136, 343), (210, 343), (227, 326)],
        [(83, 376), (125, 376), (147, 354), (214, 354), (239, 329)],
    ]
    for mirror in (False, True):
        for i, pts in enumerate(left):
            if mirror:
                pts = [(640-x, y) for x, y in pts]
            route(pts, trace if i%3 == 0 else fine, 2 if i%3 == 0 else 1)
            b.use(31, *pts[0])
            b.use(31, *pts[-1])

    # Board fingers and plated test-pads form reusable native symbols.
    pad = b.symbol(33)
    pad.rect(-5, -9, 10, 18, r=2, fill=metal, stroke=shadow, width=1)
    pad.rect(-3, -6, 2, 12, fill=mix(metal, r["hilite"], .38), stroke=None)
    for x in range(285, 356, 14):
        b.use(33, x, 383)
    for x in range(261, 380, 23):
        b.use(31, x, 93)
        b.use(31, x, 325)

    # Reuse a length-matched pair around the two center edge banks.
    pair = b.symbol(39)
    for y in (0, 5):
        pair.path(-41, y, fill=None, stroke=fine, width=1, capjoin=5) \
            .lines([(-25, y), (-17, y+8), (17, y+8), (25, y), (41, y)]).end()
    b.use(39, 320, 69)
    b.use(39, 320, 340)

    # Small layout marks are silkscreen, not QSO data.
    for x, y, label in ((66, 34, "TP1"), (547, 34, "TP2"), (78, 334, "GND"),
                        (540, 334, "RF"), (253, 367, "J1"), (384, 364, "REV A")):
        b.text(x, y, label, size=10, tcolor=silk)
    b.style(dash=[4, 3])
    route([(235, 39), (252, 56), (394, 56), (411, 39)], fine, 1)
    b.style(dash=[])
    if not assembled:
        return

    # SMDs, RF connector, IC and crystal. Each motif is placed through USE.
    resistor = b.symbol(34)
    resistor.rect(-13, -5, 26, 10, r=2, fill=metal, stroke=shadow, width=1)
    resistor.rect(-8, -4, 16, 8, r=1, fill=r["shade"], stroke=None)
    resistor.rect(-4, -2, 8, 1, fill=silk, stroke=None)
    capacitor = b.symbol(35)
    capacitor.rect(-12, -6, 24, 12, r=2, fill=metal, stroke=shadow, width=1)
    capacitor.rect(-7, -5, 14, 10, r=1, fill=solder, stroke=None)
    crystal = b.symbol(36)
    crystal.rect(-23, -11, 46, 22, r=5, fill=shadow, stroke=metal, width=1)
    crystal.rect(-20, -8, 40, 15, r=4, fill=r["hilite"], stroke=None)
    crystal.rect(-16, 1, 32, 4, r=2, fill=mix(r["hilite"], silk, .5), stroke=None)
    ic = b.symbol(37)
    for x in range(-21, 22, 6):
        ic.rect(x, -19, 3, 38, fill=metal, stroke=None)
    ic.rect(-26, -12, 52, 24, r=3, fill=r["shade"], stroke=shadow, width=1)
    ic.circle(-18, -5, 2, fill=solder, stroke=None)
    ic.line(-10, 1, 17, 1, stroke=silk, width=.7)
    coax = b.symbol(38)
    coax.rect(-19, -13, 38, 26, r=2, fill=metal, stroke=shadow, width=2)
    coax.circle(0, 0, 10, fill=r["hilite"], stroke=shadow, width=1)
    coax.circle(0, 0, 5, fill=bg, stroke=metal, width=1)
    coax.circle(0, 0, 2, fill=metal, stroke=None)

    for sid, x, y, name, lx, ly in (
        (37, 147, 67, "U1", 145, 47), (36, 491, 69, "Y1", 486, 48),
        (38, 528, 352, "J2", 528, 374),
        (34, 47, 206, "R1", 39, 192), (35, 49, 227, "C1", 40, 249),
        (35, 590, 181, "C2", 581, 169), (34, 588, 202, "R2", 580, 222),
        (34, 151, 355, "R3", 146, 377), (35, 199, 355, "C3", 196, 377),
        (37, 326, 344, "U2", 365, 342), (36, 427, 322, "Y2", 408, 349),
        (34, 77, 275, "R4", 69, 297), (35, 563, 265, "C5", 553, 288),
        (34, 223, 59, "R5", 213, 81), (35, 276, 53, "C6", 267, 76),
        (34, 349, 46, "R6", 337, 70), (35, 405, 71, "C7", 398, 94),
    ):
        b.use(sid, x, y, scale=1.25)
        b.text(lx, ly, name, size=10, tcolor=silk)
