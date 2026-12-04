"""ADR 0017 section C registry rows (prototype). Each row = category, tier, family text, default scale/angle, view
(cells across the index swatch), three default colours c0..c2 and up to two layers (base, overlay)."""
def C(h, a=255):
    h = h.lstrip("#"); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)
CLR = (0, 0, 0, 0)
INK = C("2b2f3a"); PAPER = C("f7f3e8")

def L(f, ramp, idx, tint=0, thr=32768, k=3, **P):
    return dict(f=f, P=P, ramp=ramp, idx=idx, tint=tint, thr=thr, k=k)

ROWS = []
def add(cat, tier, name, fam, scale, cols, layers, angle=0, view=4, flow=False, theme=False):
    ROWS.append(dict(name=name, cat=cat, tier=tier, fam=fam, scale=scale, colors=cols, layers=layers,
                     angle=angle, view=view, flow=flow, theme=theme))

W_, M_, S_, G_, F_, LQ, FO, IN, MT, MS = ("Woods", "Metals", "Stone and masonry", "Ground and terrain", "Fabrics",
                                           "Liquids", "Foliage", "Industrial", "Map and technical", "Miscellaneous")
# ---------------- woods
def wood(name, tier, scale, cols, warp=90000, g=90, **kw):
    P = dict(kind="linear", prof="tri", warp=warp, wfu=5, wfv=2, woct=2, g=g, gs=10, gv=3, power=2, gain=20)
    P.update(kw)
    add(W_, tier, name, "S·warped", scale, cols, [L("S", "R1", [0, 1, 2], tint=0, **P)], view=3)
wood("oak", "core", 24, [C("d8b27a"), C("b27f45"), C("6e4522")])
add(W_, "core", "pine", "S·warped+X", 28, [C("ecd08f"), C("c9954f"), C("7a4a1f")],
    [L("S", "R1", [0, 1, 2], kind="linear", prof="tri", warp=60000, wfu=4, wfv=2, woct=2, g=70, gs=14, gv=3, power=3, gain=18),
     L("X", "R5", [2, 1], tint=0, shape="ellipse", q=11, rmin=9000, rmax=14000, p=10, K=1, dome=0)], view=3)
wood("walnut", "core", 20, [C("6d4a33"), C("45291a"), C("1f1008")], warp=70000, g=120)
add(W_, "core", "plywood", "S·cathedral", 30, [C("e5c898"), C("c99a62"), C("8a5e30")],
    [L("S", "R1", [0, 1, 2], kind="cathedral", k=52000, prof="tri", warp=18000, wfu=3, wfv=3, g=70, gs=12, gv=3, power=2, gain=18)], view=2)
add(W_, "core", "end-grain", "S·radial", 40, [C("e2bd85"), C("b9864e"), C("6d4522")],
    [L("S", "R1", [0, 1, 2], kind="radial", prof="tri", warp=9000, wfu=8, wfv=8, woct=2, g=30, gs=40, gv=16, power=2, gain=18)], view=1.3)
add(W_, "core", "bark", "N·ridged", 16, [C("7a6048"), C("3d2c1f"), C("17100b")],
    [L("N", "R1", [0, 1, 2], oct=4, aspect=3, warp=26000, mode="ridged", power=2, gain=24, salt=3)], view=3)
# ---------------- metals
add(M_, "core", "brushed", "S·linear fine", 2, [C("cfd3d8"), C("9da3ab"), C("eef0f2")],
    [L("S", "R1", [0, 1, 2], kind="linear", prof="saw", g=230, gs=48, gv=1, gain=14)], view=10)
add(M_, "core", "polished", "N·smooth", 64, [C("f4f6f8"), C("aeb6c0"), C("5b636d")],
    [L("N", "R1", [0, 1, 2], oct=2, aspect=1, warp=20000, mode="smooth", gain=28, bias=0, salt=5)], angle=100, view=1)
add(M_, "core", "diamond-plate", "L·diamond dome", 12, [C("7d848c"), C("c3c9cf"), C("464c53")],
    [dict(f="FLAT", P={}, ramp="R0", idx=[0, 0]),
     L("L", "R6", [2, 1], kind="diamond", r=40000, light=26000)], angle=128, view=4)
add(M_, "core", "perforated", "L·stagger hole", 8, [C("a9b0b8"), C("2c3036"), C("d9dde1")],
    [L("L", "R2", [0, 1], thr=30000, kind="hole", r=14000, stag=True)], view=5)
add(M_, "core", "galvanized", "C·F1 flat", 14, [C("c4c9ce"), C("8f969d"), C("eef1f3")],
    [L("C", "R1", [1, 0, 2], mode=2, jit=65000, tint=0)], view=3)
add(M_, "core", "corrugated", "S·sine", 10, [C("9aa2aa"), C("e6e9ec"), C("565d65")],
    [L("S", "R1", [2, 0, 1], kind="linear", prof="sine", g=40, gs=30, gv=2, gain=18)], view=3)
add(M_, "core", "rust", "N+X", 18, [C("b8561f"), C("6a2c10"), C("8a6a4a")],
    [L("N", "R1", [0, 2, 1], oct=5, warp=20000, mode="turb", power=2, gain=22, salt=7),
     L("X", "R6", [1, 2], shape="disc", rmin=3000, rmax=9000, p=90, K=2)], view=3)
# ---------------- stone and masonry
def brick_row(name, kind, tier="core"):
    add(S_, tier, name, "L·bond " + kind, 16, [C("a8452f"), C("7a2e20"), C("cfc6b8")],
        [L("L", "R0", [0, 0], kind="brick_" + kind, m=7000),
         ][0:1] and [dict(f="L", P=dict(kind="brick_" + kind, m=7000), ramp="R7", idx=[0, 1, 2], tint=14)], view=3)
brick_row("brick-running", "running"); brick_row("brick-stack", "stack")
brick_row("brick-herringbone", "herringbone"); brick_row("brick-flemish", "flemish")
add(S_, "core", "cobble", "C·F2-F1", 18, [C("8d8a84"), C("55524d"), C("6b5f52")],
    [L("C", "R1", [1, 0, 0], mode=0, jit=52000, power=2, gain=20, edge=7000, tint=80)], view=3)
add(S_, "core", "slate", "C·F1 + N", 20, [C("5e6a76"), C("37414b"), C("8793a0")],
    [L("C", "R0", [1, 0], mode=2, jit=30000, edge=2500, tint=45)], view=3)
add(S_, "core", "marble", "N·ridged warped", 48, [C("f1f1ee"), C("c9cbcf"), C("6f7480")],
    [L("N", "R1", [2, 1, 0], oct=5, warp=70000, mode="turb", power=3, gain=36, bias=8000, salt=9)], angle=60, view=1.5)
add(S_, "core", "granite", "X·disc", 6, [C("c9bcb6"), C("2e2a2b"), C("f3eeea")],
    [L("N", "R0", [0, 2], oct=3, gain=14, bias=0, salt=11, aspect=16),
     L("X", "R6", [1, 2], shape="disc", rmin=1800, rmax=6000, p=130, K=4)], view=6)
add(S_, "core", "concrete", "N+X", 8, [C("a4a6a4"), C("c3c5c3"), C("6f716f")],
    [L("N", "R1", [0, 1, 2], oct=5, gain=14, salt=13, power=1),
     L("X", "R6", [2, 2], shape="disc", rmin=700, rmax=2200, p=40, K=4)], view=6)
add(S_, "core", "tile-square", "L·rect grout", 24, [C("eef0f2"), C("9fa4a9"), C("c9ced3")],
    [L("L", "R2", [1, 0], thr=30000, kind="rect", m=6000, tint=0),
     ][0:1] and [dict(f="L", P=dict(kind="rect", m=5000), ramp="R7", idx=[0, 2, 1], tint=6)], view=3)
add(S_, "core", "tile-hex", "L·hex grout", 24, [C("e7ecef"), C("a3a9ae"), C("cfd5d9")],
    [dict(f="L", P=dict(kind="hex", m=5000), ramp="R7", idx=[0, 2, 1], tint=6)], view=3)
add(S_, "core", "stucco", "N·rough", 4, [C("e8dcc0"), C("cdbd9c"), C("f4ecd8")],
    [L("N", "R1", [1, 0, 2], oct=4, aspect=16, gain=16, salt=15, power=1),
     L("X", "R6", [1, 2], shape="disc", rmin=1200, rmax=3500, p=70, K=3)], view=8)
# ---------------- ground
add(G_, "core", "gravel", "X·ellipse", 6, [C("9b958a"), C("d0b88c"), C("5d5851")],
    [L("N", "R0", [2, 0], oct=2, gain=12, salt=17),
     L("X", "R5", [0, 1], shape="ellipse", q=11, rmin=14000, rmax=30000, p=255, K=3, dome=150, light=30, tint=60)][:2], view=6)
add(G_, "core", "sand", "X·disc fine", 3, [C("d9bd85"), C("efd8a4"), C("a98a55")],
    [L("S", "R1", [2, 0, 1], kind="linear", prof="sine", warp=40000, wfu=3, wfv=1, g=0, gain=12, power=1),
     L("X", "R6", [1, 2], shape="disc", rmin=1200, rmax=3000, p=210, K=4)], angle=40, view=14)
add(G_, "core", "dirt", "N+X", 10, [C("7a5a3b"), C("4d3622"), C("a98558")],
    [L("N", "R1", [0, 1, 2], oct=5, gain=18, salt=19, power=2),
     L("X", "R5", [1, 2], shape="ellipse", q=11, rmin=3500, rmax=9000, p=60, K=2, dome=100, light=20)], view=5)
add(G_, "core", "mud", "N·smooth", 12, [C("5c4430"), C("3a291b"), C("1c130c")],
    [L("N", "R1", [0, 1, 2], oct=3, warp=30000, gain=20, salt=21, power=2),
     L("C", "R6", [2, 1], mode=1, edge=1500, jit=60000)][:1], view=4)
add(G_, "core", "rock", "N·ridged + C", 24, [C("8a8780"), C("4d4a46"), C("b4aea0")],
    [L("N", "R1", [1, 0, 2], oct=5, mode="ridged", warp=16000, gain=26, bias=-4000, salt=23, power=2),
     L("C", "R6", [1, 0], mode=1, edge=2500, jit=40000)][:1], view=3)
add(G_, "core", "snow", "N·soft + X", 10, [C("f6f9fc"), C("d3e1f0"), C("eef2f6")],
    [L("N", "R0", [1, 0], oct=3, gain=10, salt=25),
     L("X", "R6", [2, 0], shape="disc", rmin=700, rmax=1800, p=30, K=3)], view=6)
add(G_, "core", "ice", "C·F2-F1 sparse", 24, [C("d6ecf8"), C("f6fcff"), C("7fb2d4")],
    [L("C", "R1", [2, 0, 1], mode=1, jit=52000, power=3, gain=16)], view=3)
# ---------------- fabrics
add(F_, "core", "weave-plain", "W·plain 1/1", 4, [C("d7c9a8"), C("b9a780"), C("efe6d0")],
    [L("W", "R0", [0, 1], pat="plain", gap=3500, tint=30)], view=10)
add(F_, "core", "twill", "W·twill 2/1", 4, [C("8a9bb0"), C("5d6f86"), C("b7c4d4")],
    [L("W", "R0", [0, 1], pat="twill", ab=(2, 1), gap=2500, tint=25)], view=10)
add(F_, "core", "denim", "W·twill 3/1 + N", 3, [C("2b4a7a"), C("e8edf3"), C("1b3256")],
    [L("W", "R5", [0, 1], pat="twill", ab=(3, 1), gap=1500, tint=30, fade=True)], view=14)
add(F_, "core", "knit", "L·stitch V", 8, [C("d9c7a6"), C("a88f66"), C("efe2c8")],
    [dict(f="L", P=dict(kind="chevron", k=65535, w=11000), ramp="R6", idx=[0, 1], tint=30)], view=6)
add(F_, "core", "burlap", "W·plain rough", 10, [C("b79866"), C("7c6038"), C("d9bf8f")],
    [L("W", "R0", [0, 1], pat="plain", gap=6000, rough=70, tint=50, sheen=True)], view=6)
add(F_, "core", "carbon-fiber", "W·twill 2/2", 6, [C("3a3d42"), C("0f1114"), C("7b808a")],
    [L("W", "R0", [0, 1], pat="twill", ab=(2, 2), gap=1500, tint=10, sheen=True)], angle=128, view=8)
add(F_, "core", "mesh", "W·open", 5, [C("8a9199"), C("2c3238"), C("c8ced4")],
    [L("W", "R6", [1, 0], pat="plain", gap=15000)], view=8)
# ---------------- liquids
add(LQ, "core", "water-ripple", "N·warped sine", 20, [C("1d5d8f"), C("4aa3d6"), C("e8f6ff")],
    [L("S", "R1", [0, 1, 2], kind="linear", prof="sine", warp=110000, wfu=10, wfv=10, woct=3, power=3, gain=22, bias=2000)],
    angle=60, view=3, flow=True)
add(LQ, "core", "waves", "S·sine rows", 24, [C("0f4a7d"), C("2f87bf"), C("e6f4fb")],
    [L("S", "R1", [0, 1, 2], kind="linear", prof="sine", warp=28000, wfu=2, wfv=14, woct=2, power=3, gain=20)],
    angle=256, view=3, flow=True)
add(LQ, "core", "foam", "X·ellipse", 8, [C("3b86b8"), C("f2fbff"), C("a9d3ee")],
    [L("N", "R0", [0, 2], oct=3, gain=12, salt=29),
     L("X", "R4", [2, 1, 0], shape="ring", rmin=3000, rmax=11000, p=200, K=4)], view=5, flow=True)
# ---------------- foliage
add(FO, "core", "grass", "X·blade", 8, [C("3f7d2a"), C("86b84a"), C("1f4a14")],
    [L("N", "R0", [2, 0], oct=2, gain=10, salt=31),
     L("X", "R5", [0, 1], shape="blade", rmin=9000, rmax=20000, p=255, K=4, tint=70)], view=8)
add(FO, "core", "leaves", "X·oval", 14, [C("3c7a34"), C("1f4a22"), C("86a340")],
    [L("N", "R0", [1, 0], oct=2, gain=10, salt=33),
     L("X", "R5", [0, 2], shape="ellipse", q=8, rmin=12000, rmax=22000, p=255, K=4, tint=90, dome=60)], view=5)
add(FO, "core", "moss", "X·disc fine", 5, [C("567a2c"), C("8aa63c"), C("2e4a18")],
    [L("N", "R1", [2, 0, 1], oct=4, gain=14, salt=35),
     L("X", "R5", [0, 1], shape="disc", rmin=1500, rmax=4500, p=255, K=4, tint=70, dome=100, light=10)], view=8)
add(FO, "core", "hedge", "C·F1 clumps", 16, [C("2f6a2a"), C("56983a"), C("12300f")],
    [L("C", "R1", [2, 0, 1], mode=0, jit=60000, power=2, gain=18, tint=0),
     L("X", "R6", [1, 2], shape="disc", rmin=1500, rmax=3500, p=100, K=3)][:2], view=4)
# ---------------- industrial
add(IN, "core", "chain-link", "L·wire diamond", 14, [C("a9b0b8"), C("5b636b"), C("e7eaee")],
    [L("L", "R6", [0, 2], kind="wire", w=7000)], angle=128, view=4)
add(IN, "core", "grating", "L·bars", 12, [C("4a5058"), C("969da6"), C("c3c8ce")],
    [L("L", "R6", [0, 2], kind="bars", w=17000)], view=4)
add(IN, "core", "expanded-metal", "L·slit diamond", 16, [C("7f868e"), C("c5cacf"), C("30353b")],
    [L("L", "R6", [0, 1], kind="slit", r=26000)], view=4)
add(IN, "core", "rivets", "L·stagger dome", 12, [C("727982"), C("d0d5da"), C("3a3f45")],
    [dict(f="FLAT", P={}, ramp="R0", idx=[0, 0]),
     L("L", "R6", [2, 1], kind="dome", r=17000, light=26000, stag=True)], view=5)
add(IN, "core", "tread", "L·chevron", 14, [C("43484f"), C("858c95"), C("c8cdd3")],
    [dict(f="FLAT", P={}, ramp="R0", idx=[0, 0]),
     L("L", "R6", [2, 1], kind="chevron", k=40000, w=9000)], view=4)
# ---------------- map and technical
add(MT, "core", "marsh", "X·glyph tuft", 24, [PAPER, C("3b6ea8"), C("3d8a4e")],
    [L("X", "R4", [0, 1, 2], shape="tuft", rmin=4500, rmax=5500, p=255, K=1, theta=0)], view=4, theme=True)
add(MT, "core", "forest", "X·glyph tree", 20, [PAPER, C("2f7a3d"), C("1d4d27")],
    [L("X", "R4", [0, 1, 2], shape="tree", rmin=8000, rmax=11500, p=255, K=1, theta=0)], view=4, theme=True)
add(MT, "core", "urban", "L·blocks", 12, [PAPER, C("8a8f98"), INK],
    [L("L", "R4", [0, 1, 2], kind="blocks", m=7000, p=190)], view=5, theme=True)
add(MT, "core", "contours", "N·isoline", 64, [PAPER, C("9a6b3a"), INK],
    [L("N", "R4", [0, 1, 2], oct=3, gain=16, salt=37, iso=dict(levels=22, lw=2400))], view=1.4, theme=True)
add(MT, "core", "hatch", "S·hatch", 6, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="linear", prof="hatch", lw=9000)], angle=128, view=6, theme=True)
add(MT, "core", "crosshatch", "S·hatch ×2", 6, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="linear", prof="hatch", lw=8000, cross=-256)], angle=128, view=6, theme=True)
add(MT, "core", "stipple", "X·disc", 4, [PAPER, INK, INK],
    [L("X", "R4", [0, 1, 2], shape="disc", rmin=1800, rmax=3200, p=170, K=2)], view=8, theme=True)
add(MT, "core", "dots", "L·dot grid", 6, [PAPER, INK, INK],
    [L("L", "R4", [0, 1, 2], kind="dot", r=11000, stag=False)], view=8, theme=True)
add(MT, "core", "section-general", "S·hatch", 6, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="linear", prof="hatch", lw=7000)], angle=128, view=6, theme=True)
# ---------------- misc core
add(MS, "core", "camo", "N·posterize", 40, [C("6b7a3a"), C("4a3b22"), C("1e2314")],
    [dict(f="N", P=dict(oct=2, post=3, gain=16, salt=39, warp=30000), ramp="R3", idx=[0, 1, 2], k=3)], view=2)
add(MS, "core", "clouds", "N·soft", 80, [C("3f86d1"), C("ffffff"), C("d9e8f7")],
    [L("N", "R0", [0, 1], oct=5, gain=40, bias=-4000, salt=41, power=1)], view=1.2, flow=True)
add(MS, "core", "honeycomb", "L·hex outline", 10, [C("f0b429"), C("7a4a05"), C("ffd978")],
    [dict(f="L", P=dict(kind="hexline", m=4500), ramp="R0", idx=[0, 1], tint=0)], view=5)

# ======================================================================= revisions after the first contact sheet
def row(name): return next(r for r in ROWS if r["name"] == name)
def redo(name, **kw): row(name).update(kw)
FLAT = lambda: dict(f="FLAT", P={}, ramp="R0", idx=[0, 0])

for nm, sc, vw in (("oak", 9, 9), ("pine", 10, 8), ("walnut", 8, 9)):
    redo(nm, scale=sc, view=vw)
row("oak")["layers"][0]["P"].update(g=110, power=3, gain=18, warp=80000)
row("pine")["layers"][0]["P"].update(power=3)
row("walnut")["layers"][0]["P"].update(g=140)
redo("marble", layers=[L("N", "R1", [2, 1, 0], oct=5, warp=80000, mode="turb", gain=56, bias=-22000, salt=9)], view=1.6)
redo("contours", layers=[L("N", "R4", [0, 1, 2], oct=2, gain=30, salt=37, iso=dict(levels=9, lw=2200))], view=1.1, scale=80)
redo("rock", layers=[L("N", "R1", [1, 0, 2], oct=5, mode="ridged", warp=16000, gain=26, bias=-4000, salt=23, power=2),
                      L("C", "R6", [2, 2], mode=1, edge=2800, jit=40000, jointcov=True, alpha=200)], view=3)
redo("ice", layers=[L("N", "R0", [0, 1], oct=3, gain=12, salt=27),
                    L("C", "R6", [1, 2], mode=1, edge=1800, jit=52000, jointcov=True, alpha=210)], view=3)
redo("snow", layers=[L("N", "R1", [1, 2, 0], oct=4, gain=26, salt=25, power=1),
                     L("X", "R6", [2, 0], shape="disc", rmin=700, rmax=1800, p=30, K=3)], view=6)
redo("sand", layers=[L("N", "R1", [2, 0, 1], oct=3, warp=50000, gain=14, salt=43),
                     L("X", "R6", [1, 2], shape="disc", rmin=800, rmax=2200, p=255, K=4, tint=110)], angle=0, scale=3, view=16)
redo("marsh", scale=22, view=3); row("marsh")["layers"][0]["P"].update(rmin=7500, rmax=8500, jx=100)
redo("forest", view=3); row("forest")["layers"][0]["P"].update(rmin=11000, rmax=14500, jx=140)
redo("stipple", scale=3, view=10)
redo("mesh", scale=5); row("mesh")["layers"][0]["P"].update(gap=19000)

# ---------------- extended tier
def wood2(name, scale, cols, warp, g, view=8, **kw):
    P = dict(kind="linear", prof="tri", warp=warp, wfu=5, wfv=2, woct=2, g=g, gs=10, gv=3, power=3, gain=18)
    P.update(kw)
    add(W_, "ext", name, "S·warped", scale, cols, [L("S", "R1", [0, 1, 2], **P)], view=view)
wood2("maple", 8, [C("f1e1bd"), C("d9bf8c"), C("a98a55")], 40000, 80)
wood2("cherry", 8, [C("c9774a"), C("93482a"), C("5a2412")], 60000, 100)
add(W_, "ext", "bamboo", "S·linear + nodes", 20, [C("d9c777"), C("a8963f"), C("5e5420")],
    [L("S", "R1", [0, 1, 2], kind="linear", prof="tri", g=130, gs=22, gv=2, power=2, gain=16, cross=256, lw=1500)], view=3)
add(W_, "ext", "plank-floor", "L·planks + S", 32, [C("c99a62"), C("8a5e30"), C("2d1c0e")],
    [L("S", "R1", [0, 1, 2], kind="linear", prof="tri", warp=50000, wfu=4, wfv=2, g=110, gs=10, gv=3, power=3, gain=18, rot=256),
     L("L", "R6", [2, 2], kind="planks", len=4, m=3500, inv=True)], view=3)
add(W_, "ext", "driftwood", "N·ridged + S", 20, [C("cfc6b6"), C("8f8574"), C("4c453a")],
    [L("N", "R1", [0, 1, 2], oct=4, aspect=4, warp=30000, mode="ridged", power=2, gain=20, salt=47)], view=4)
add(M_, "ext", "hammered", "C·F1 dimple", 14, [C("e0a070"), C("8a4f28"), C("ffe0c0")],
    [L("C", "R1", [1, 0, 2], mode=0, jit=60000, power=2, gain=18)], view=5)
add(M_, "ext", "verdigris", "N+X", 18, [C("5fa89a"), C("b8693a"), C("a8d6c4")],
    [L("N", "R1", [1, 0, 2], oct=5, warp=20000, mode="turb", power=2, gain=20, bias=-3000, salt=49),
     L("X", "R6", [0, 2], shape="disc", rmin=2500, rmax=7000, p=80, K=2, tint=60)], view=3)
add(S_, "ext", "flagstone", "C·F2-F1", 36, [C("a79f8c"), C("7e7664"), C("4a4538")],
    [L("C", "R0", [1, 0], mode=2, jit=45000, edge=5000, tint=45)], view=2.5)
add(S_, "ext", "limestone-block", "L·bond running", 32, [C("dcd2b8"), C("bdb398"), C("8f8670")],
    [dict(f="L", P=dict(kind="brick_running", m=2200), ramp="R7", idx=[0, 1, 2], tint=10)], view=3)
add(S_, "ext", "terrazzo", "X·chip", 8, [C("eee9de"), C("b8532f"), C("55606b")],
    [L("N", "R0", [0, 0], oct=2, gain=10, salt=51),
     L("X", "R5", [1, 2], shape="chip", rmin=2500, rmax=7500, p=255, K=4, tint=40)], view=5)
add(S_, "ext", "adobe", "N·rough + X", 6, [C("c9966a"), C("a1714a"), C("e6c9a0")],
    [L("N", "R1", [1, 0, 2], oct=4, gain=16, salt=53),
     L("X", "R6", [2, 1], shape="needle", rmin=3000, rmax=6500, p=60, K=3)], view=6)
add(G_, "ext", "cracked-earth", "C·F2-F1", 24, [C("c8a77a"), C("8a6a45"), C("2f2214")],
    [L("C", "R0", [1, 0], mode=2, jit=62000, edge=1800, tint=40)], view=3)
add(G_, "ext", "dunes", "S·warped wave", 32, [C("d8b878"), C("efd7a0"), C("a07d48")],
    [L("S", "R1", [2, 0, 1], kind="linear", prof="saw", warp=60000, wfu=2, wfv=3, woct=2, g=20, gs=40, gv=8, gain=14)], angle=40, view=2.5)
add(F_, "ext", "basket", "W·basket 2/2", 6, [C("c8b48a"), C("8a7248"), C("e8d9b4")],
    [L("W", "R0", [0, 1], pat="basket", gap=3000, tint=35)], view=5)
add(F_, "ext", "tweed", "W·twill + X", 5, [C("7b7f84"), C("a68b6a"), C("b8532f")],
    [L("W", "R0", [0, 1], pat="twill", ab=(2, 2), gap=2000, tint=40),
     L("X", "R6", [2, 2], shape="needle", rmin=3500, rmax=6000, p=40, K=2)], view=8)
add(F_, "ext", "tartan", "S·bands ×2", 32, [C("9c1c24"), C("1f6b3a"), C("14233f")],
    [FLAT(), L("S", "R6", [1, 1], kind="linear", prof="hatch", lw=22000, alpha=150),
     L("S", "R6", [2, 2], kind="linear", prof="hatch", lw=12000, rot=256, alpha=150)], view=2.5)
add(LQ, "ext", "caustics", "C·F2-F1 warped", 24, [C("1b6aa0"), C("e8fbff"), C("0e3f6a")],
    [L("C", "R1", [1, 0, 2], mode=1, jit=62000, power=3, gain=16)], view=3, flow=True)
add(LQ, "ext", "rain-ripples", "X·ring", 16, [C("5f8ba8"), C("e8f3f8"), C("2e5a78")],
    [L("N", "R0", [2, 0], oct=2, gain=10, salt=55),
     L("X", "R4", [2, 1, 0], shape="ring", rmin=7000, rmax=15000, p=190, K=2)], view=3, flow=True)
add(LQ, "ext", "lava", "N·ridged + warp", 30, [C("ff8a1f"), C("ffd35c"), C("1c1210")],
    [L("C", "R1", [2, 0, 2], mode=1, jit=62000, power=3, gain=18),
     ], view=3, flow=True)
add(FO, "ext", "lawn-stripes", "S·square soft", 24, [C("4c9a38"), C("86b84a"), C("1f4a14")],
    [L("N", "R0", [0, 1], oct=2, gain=10, salt=57),
     L("X", "R5", [0, 1], shape="blade", rmin=5000, rmax=11000, p=255, K=3, tint=40),
     L("S", "R6", [2, 2], kind="linear", prof="square", duty=32768, alpha=60)], angle=0, view=3)
add(FO, "ext", "pine-needles", "X·blade long", 12, [C("6f6a2c"), C("a28f4c"), C("2a3a1a")],
    [L("N", "R0", [2, 0], oct=3, gain=12, salt=59),
     L("X", "R5", [1, 0], shape="needle", rmin=14000, rmax=24000, p=255, K=4, tint=60)], view=4)
add(IN, "ext", "welded-wire", "L·rect wire", 12, [C("8d949c"), C("5b636b"), C("e0e4e8")],
    [L("L", "R6", [0, 2], kind="wire", w=3800)], angle=0, view=5)
add(IN, "ext", "safety-stripes", "S·square 45°", 16, [C("f5c400"), C("15171a"), C("f5c400")],
    [L("S", "R2", [0, 1], kind="linear", prof="square", duty=32768)], angle=128, view=4, flow=True)
add(IN, "ext", "rubber-mat", "L·dome grid", 10, [C("2a2c30"), C("5b5f66"), C("0c0d0f")],
    [FLAT(), L("L", "R6", [2, 1], kind="dome", r=24000, light=26000, stag=False)], view=5)
add(MT, "ext", "section-steel", "S·hatch ×2", 6, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="linear", prof="hatch", lw=5000, pair=22000)], angle=128, view=6, theme=True)
add(MT, "ext", "section-bronze", "S·hatch + dash", 6, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="linear", prof="hatch", lw=7500, altdash=True)], angle=128, view=7, theme=True)
add(MT, "ext", "section-rubber", "S·hatch dense", 4, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="linear", prof="hatch", lw=26000)], angle=128, view=8, theme=True)
add(MT, "ext", "section-insulation", "S·zigzag", 8, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="zigzag", prof="hatch", lw=6500, k=60000)], view=6, theme=True)
add(MT, "ext", "section-earth", "S·hatch + X", 8, [PAPER, INK, INK],
    [L("S", "R4", [0, 1, 2], kind="linear", prof="hatch", lw=5500, rot=0),
     L("X", "R6", [1, 1], shape="disc", rmin=1200, rmax=2200, p=90, K=2)], angle=128, view=6, theme=True)
add(MT, "ext", "section-concrete", "X·disc+tri", 8, [PAPER, INK, INK],
    [L("X", "R4", [0, 1, 2], shape="disc", rmin=1300, rmax=2400, p=150, K=2),
     L("X", "R6", [1, 1], shape="tri", rmin=3500, rmax=5200, p=50, K=1, sd=9)], view=6, theme=True)
add(MT, "ext", "orchard", "X·glyph tree", 14, [PAPER, C("3f8a3c"), C("1f4f22")],
    [L("X", "R4", [0, 1, 2], shape="tree", rmin=7500, rmax=9500, p=255, K=1, theta=0, jx=30)], view=4, theme=True)
add(MS, "ext", "fur", "X·blade fine + N", 3, [C("8a5a34"), C("c79a66"), C("4a2e18")],
    [L("N", "R1", [2, 0, 1], oct=3, gain=14, salt=61),
     L("X", "R5", [1, 2], shape="needle", rmin=9000, rmax=16000, p=255, K=4, tint=50)], view=7)
add(MS, "ext", "scales", "L·scale", 10, [C("2f7a4a"), C("8fd1a0"), C("123d26")],
    [FLAT(), L("L", "R6", [2, 1], kind="scale", r=42000, tint=60)], view=4)
add(MS, "ext", "cork", "X·chip + N", 5, [C("c89a62"), C("8a5e36"), C("e6c28f")],
    [L("N", "R1", [0, 1, 2], oct=4, gain=16, salt=63),
     L("X", "R5", [1, 2], shape="ellipse", q=11, rmin=2500, rmax=6500, p=255, K=4, tint=60, dome=80)], view=6)
add(MS, "ext", "paper", "N·rough fine", 3, [C("f7f3ea"), C("e9e2d2"), C("fffdf8")],
    [L("N", "R1", [1, 0, 2], oct=4, gain=12, salt=65),
     L("X", "R6", [1, 2], shape="needle", rmin=3000, rmax=8000, p=40, K=2, alpha=70)], view=8)
add(MS, "ext", "leather", "C·F1 + N", 6, [C("7a4a2a"), C("4a2a14"), C("a6703f")],
    [L("C", "R1", [1, 0, 2], mode=0, jit=60000, power=2, gain=14, tint=0),
     L("N", "R6", [1, 1], oct=3, gain=12, salt=67, alpha=40)][:1], view=5)
add(MS, "ext", "halftone", "L·dot rot", 6, [PAPER, INK, INK],
    [L("L", "R4", [0, 1, 2], kind="htdot", r=38000)], angle=128, view=14, theme=True)

# numbering: core in order 1..63, extended 64..
_core = [r for r in ROWS if r["tier"] == "core"]; _ext = [r for r in ROWS if r["tier"] == "ext"]
ROWS[:] = _core + _ext
for i, r in enumerate(_core, 1): r["id"] = i
for i, r in enumerate(_ext, 64): r["id"] = i

redo("end-grain", scale=12, view=4, center=True)
row("end-grain")["layers"][0]["P"].update(warp=7000, g=40)
row("rock")["layers"][0]["P"].update(gain=34, bias=-6000)
redo("rock", colors=[C("8a8780"), C("3c3a37"), C("b9b3a3")])
redo("contours", layers=[L("N", "R4", [0, 1, 2], oct=2, gain=30, salt=37, iso=dict(levels=14, lw=2000))])
row("plank-floor")["layers"][1]["P"].update(m=1800)
redo("plank-floor", colors=[C("c99a62"), C("8a5e30"), C("4a2e14")])
redo("caustics", layers=[L("C", "R1", [1, 0, 2], mode=1, jit=62000, mul=44)])
redo("lava", layers=[L("C", "R1", [1, 0, 2], mode=1, jit=62000, mul=30)])
redo("rock", layers=[L("N", "R1", [1, 0, 2], oct=5, mode="ridged", aspect=20, warp=22000, gain=44, bias=-2000, salt=23),
                      L("C", "R6", [1, 1], mode=1, edge=1700, jit=40000, jointcov=True, alpha=220)])
redo("plank-floor", view=4)
row("mesh")["layers"][0]["P"].update(gap=22000)
redo("welded-wire", colors=[C("3d444b"), C("3d444b"), C("8f979f")])
row("section-concrete")["layers"][0]["P"].update(p=230, K=3, rmin=1800, rmax=3200)
row("section-concrete")["layers"][1]["P"].update(p=110, rmin=4200, rmax=6200)
row("section-earth")["layers"][1]["P"].update(rmin=1800, rmax=3000, p=140)
