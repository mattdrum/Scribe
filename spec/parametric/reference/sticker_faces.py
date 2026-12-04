from stickerkit import *
LE, RE = 42, 86   # eye x
def base(f="Y", e="YD"): return [circle(64, 64, 58, f, e, 4)]
def eyes(kind, y=52):
    L, R = LE, 128 - LE
    if kind == "dot": return [ellipse(L, y + 2, 6, 8, "F"), ellipse(R, y + 2, 6, 8, "F")]
    if kind == "big": return [ellipse(L, y + 2, 8, 11, "F"), ellipse(R, y + 2, 8, 11, "F"), circle(L + 3, y - 3, 3, "W"), circle(R + 3, y - 3, 3, "W")]
    if kind == "happy": return [path("M%d %d Q%d %d %d %d" % (L - 11, y + 6, L, y - 12, L + 11, y + 6), None, "F", 5), path("M%d %d Q%d %d %d %d" % (R - 11, y + 6, R, y - 12, R + 11, y + 6), None, "F", 5)]
    if kind == "closed": return [path("M%d %d Q%d %d %d %d" % (L - 11, y - 2, L, y + 12, L + 11, y - 2), None, "F", 5), path("M%d %d Q%d %d %d %d" % (R - 11, y - 2, R, y + 12, R + 11, y - 2), None, "F", 5)]
    if kind == "squint": return [line([(L - 10, y - 8), (L + 8, y + 2), (L - 10, y + 12)], "F", 5), line([(R + 10, y - 8), (R - 8, y + 2), (R + 10, y + 12)], "F", 5)]
    if kind == "heart": return [heart(L, y + 2, 10, "R"), heart(R, y + 2, 10, "R")]
    if kind == "star": return [star(L, y + 2, 15, 7, "GO", 5, -90, "YD", 2), star(R, y + 2, 15, 7, "GO", 5, -90, "YD", 2)]
    if kind == "wide": return [circle(L, y + 2, 12, "W", "F", 3), circle(R, y + 2, 12, "W", "F", 3), circle(L, y + 4, 5, "F"), circle(R, y + 4, 5, "F")]
    if kind == "roll": return [circle(L, y + 2, 12, "W", "F", 3), circle(R, y + 2, 12, "W", "F", 3), circle(L + 2, y - 4, 5, "F"), circle(R + 2, y - 4, 5, "F")]
    if kind == "flat": return [line([(L - 9, y + 4), (L + 9, y + 4)], "F", 5), line([(R - 9, y + 4), (R + 9, y + 4)], "F", 5)]
    if kind == "x": return [line([(L - 8, y - 6), (L + 8, y + 10)], "F", 5), line([(L + 8, y - 6), (L - 8, y + 10)], "F", 5), line([(R - 8, y - 6), (R + 8, y + 10)], "F", 5), line([(R + 8, y - 6), (R - 8, y + 10)], "F", 5)]
    if kind == "wink": return [ellipse(L, y + 2, 6, 8, "F"), path("M%d %d Q%d %d %d %d" % (R - 11, y + 6, R, y - 12, R + 11, y + 6), None, "F", 5)]
    if kind == "shine": return [ellipse(L, y + 4, 10, 13, "F"), ellipse(R, y + 4, 10, 13, "F"), circle(L + 3, y - 2, 4, "W"), circle(R + 3, y - 2, 4, "W"), circle(L - 3, y + 8, 2, "W"), circle(R - 3, y + 8, 2, "W")]
    if kind == "tongueeye": return [line([(L - 10, y - 4), (L + 6, y + 6), (L - 10, y + 12)], "F", 5), ellipse(R, y + 2, 6, 8, "F")]
    if kind == "up": return [ellipse(L, y + 2, 6, 8, "F"), ellipse(R, y + 2, 6, 8, "F")]
    if kind == "shades": return [path("M22 %d L106 %d L102 %d Q96 %d 88 %d Q78 %d 72 %d L68 %d Q64 %d 60 %d L56 %d Q50 %d 40 %d Q32 %d 26 %d Z" % (y - 4, y - 4, y + 10, y + 22, y + 22, y + 22, y + 10, y + 6, y + 4, y + 6, y + 10, y + 22, y + 22, y + 22, y + 10), "K"), line([(30, y - 1), (52, y - 1)], "GY", 3)]
    if kind == "nerd": return [circle(L, y + 4, 13, "W", "K", 4), circle(R, y + 4, 13, "W", "K", 4), line([(L + 13, y + 4), (R - 13, y + 4)], "K", 4), circle(L, y + 5, 5, "F"), circle(R, y + 5, 5, "F")]
    raise KeyError(kind)
def brows(kind, y=36):
    L, R = LE, 128 - LE
    if kind == "angry": return [line([(L - 12, y - 4), (L + 10, y + 8)], "F", 5), line([(R + 12, y - 4), (R - 10, y + 8)], "F", 5)]
    if kind == "worry": return [line([(L - 12, y + 8), (L + 10, y - 2)], "F", 4), line([(R + 12, y + 8), (R - 10, y - 2)], "F", 4)]
    if kind == "up": return [arc(L - 12, y + 2, L + 12, y + 2, -4, "F", 4), arc(R - 12, y + 2, R + 12, y + 2, -4, "F", 4)]
    if kind == "one": return [line([(L - 12, y + 2), (L + 12, y - 2)], "F", 4), arc(R - 12, y + 2, R + 12, y - 4, -5, "F", 4)]
    raise KeyError(kind)
def mouth(kind, y=84):
    if kind == "smile": return [arc(38, y - 2, 90, y - 2, -18, "F", 5)]
    if kind == "smallsmile": return [arc(46, y, 82, y, -10, "F", 5)]
    if kind == "grin": return [path("M32 %d Q64 %d 96 %d Q96 %d 64 %d Q32 %d 32 %d Z" % (y - 8, y, y - 8, y + 30, y + 30, y + 30, y - 8), "MO"), path("M36 %d Q64 %d 92 %d L90 %d Q64 %d 38 %d Z" % (y - 6, y + 2, y - 6, y + 4, y + 12, y + 4), "W")]
    if kind == "laugh": return [path("M28 %d Q64 %d 100 %d Q100 %d 64 %d Q28 %d 28 %d Z" % (y - 12, y - 2, y - 12, y + 30, y + 30, y + 30, y - 12), "MO"), path("M32 %d Q64 %d 96 %d L94 %d Q64 %d 34 %d Z" % (y - 10, y, y - 10, y - 2, y + 8, y - 2), "W"), ellipse(64, y + 22, 16, 8, "PK")]
    if kind == "flat": return [line([(46, y + 6), (82, y + 6)], "F", 5)]
    if kind == "frown": return [arc(42, y + 14, 86, y + 14, 14, "F", 5)]
    if kind == "o": return [ellipse(64, y + 8, 9, 12, "MO", "F", 3)]
    if kind == "open": return [path("M44 %d Q64 %d 84 %d Q84 %d 64 %d Q44 %d 44 %d Z" % (y, y - 2, y, y + 26, y + 26, y + 26, y), "MO")]
    if kind == "tongue": return [path("M52 %d L52 %d Q64 %d 76 %d L76 %d Z" % (y + 4, y + 22, y + 38, y + 22, y + 4), "PK", "PD", 3), arc(38, y - 2, 90, y - 2, -18, "F", 5)]
    if kind == "wavy": return [path("M36 %d Q46 %d 56 %d Q66 %d 76 %d Q82 %d 90 %d" % (y + 8, y - 2, y + 8, y + 18, y + 8, y + 2, y + 6), None, "F", 5)]
    if kind == "smirk": return [path("M46 %d Q70 %d 90 %d" % (y + 8, y + 12, y - 4), None, "F", 5)]
    if kind == "grimace": return [rect(36, y + 2, 56, 24, 8, "W", "F", 4), line([(36, y + 14), (92, y + 14)], "F", 3), line([(50, y + 2), (50, y + 26)], "F", 3), line([(64, y + 2), (64, y + 26)], "F", 3), line([(78, y + 2), (78, y + 26)], "F", 3)]
    if kind == "kiss": return [path("M58 %d Q50 %d 58 %d Q54 %d 64 %d Q74 %d 70 %d Q78 %d 70 %d Q74 %d 64 %d Q54 %d 58 %d Z" % (y + 4, y + 8, y + 12, y + 18, y + 22, y + 18, y + 12, y + 8, y + 4, y - 2, y, y - 2, y + 4), "R")]
    if kind == "zip": return [rect(34, y + 4, 60, 12, 6, "GY", "GK", 3), line([(44, y + 4), (44, y + 16)], "GK", 3), line([(54, y + 4), (54, y + 16)], "GK", 3), line([(64, y + 4), (64, y + 16)], "GK", 3), line([(74, y + 4), (74, y + 16)], "GK", 3), line([(84, y + 4), (84, y + 16)], "GK", 3)]
    if kind == "drool": return [arc(40, y + 6, 88, y + 6, -10, "F", 5), path("M80 %d Q84 %d 80 %d Q76 %d 80 %d Z" % (y + 8, y + 22, y + 30, y + 22, y + 8), "LB")]
    if kind == "bigfrown": return [path("M40 %d Q64 %d 88 %d Q64 %d 40 %d Z" % (y + 20, y - 2, y + 20, y + 14, y + 20), "MO")]
    if kind == "scream": return [ellipse(64, y + 14, 15, 22, "MO", "F", 3)]
    if kind == "teeth_bite": return [path("M38 %d Q64 %d 90 %d L90 %d Q64 %d 38 %d Z" % (y + 2, y + 12, y + 2, y + 14, y + 22, y + 14), "W", "F", 3), line([(51, y + 8), (51, y + 18)], "F", 2), line([(64, y + 9), (64, y + 20)], "F", 2), line([(77, y + 8), (77, y + 18)], "F", 2)]
    raise KeyError(kind)
def blush(): return [ellipse(24, 74, 10, 6, "PK"), ellipse(104, 74, 10, 6, "PK")]
def sweat(): return [path("M104 20 Q116 40 104 48 Q92 40 104 20 Z", "LB", "BD", 2)]
def tear(side=1): x = LE if side == 0 else 128 - LE; return [path("M%d 70 Q%d 84 %d 92 Q%d 84 %d 70 Z" % (x, x + 8, x, x - 8, x), "LB")]
def tears_joy(): return [path("M20 60 Q8 72 14 88 Q26 86 28 70 Z", "LB", "BD", 2), path("M108 60 Q120 72 114 88 Q102 86 100 70 Z", "LB", "BD", 2)]
def face(e, m, extra=(), br=None, f="Y", edge="YD"): return base(f, edge) + (brows(br) if br else []) + eyes(e) + mouth(m) + list(extra)

FACES = []
def F(name, cps, shapes): FACES.append((name, cps, shapes))
F("grinning face", (0x1F600,), face("dot", "grin"))
F("grinning face with big eyes", (0x1F603,), face("big", "grin"))
F("grinning face with smiling eyes", (0x1F604,), face("happy", "grin"))
F("beaming face", (0x1F601,), face("happy", "grin"))
F("grinning squinting face", (0x1F606,), face("squint", "laugh"))
F("grinning face with sweat", (0x1F605,), face("dot", "grin", sweat()))
F("rolling on the floor laughing", (0x1F923,), rot(face("squint", "laugh", tears_joy()), -20))
F("face with tears of joy", (0x1F602,), face("squint", "laugh", tears_joy()))
F("slightly smiling face", (0x1F642,), face("dot", "smile"))
F("upside-down face", (0x1F643,), rot(face("dot", "smile"), 180))
F("winking face", (0x1F609,), face("wink", "smile"))
F("smiling face with smiling eyes", (0x1F60A,), face("happy", "smile", blush()))
F("smiling face with halo", (0x1F607,), face("dot", "smile") + [ellipse(64, 6, 30, 7, None, "GO", 5)])
F("smiling face with hearts", (0x1F970,), face("happy", "smile", blush() + [heart(18, 28, 8, "R"), heart(106, 22, 10, "R"), heart(116, 46, 6, "PK")]))
F("smiling face with heart-eyes", (0x1F60D,), face("heart", "grin"))
F("star-struck", (0x1F929,), face("star", "grin"))
F("face blowing a kiss", (0x1F618,), face("wink", "kiss", [heart(104, 78, 11, "R")]))
F("face savoring food", (0x1F60B,), face("happy", "tongue"))
F("face with tongue", (0x1F61B,), face("dot", "tongue"))
F("winking face with tongue", (0x1F61C,), face("wink", "tongue"))
F("zany face", (0x1F92A,), face("wide", "tongue")[:-0 or None])
F("squinting face with tongue", (0x1F61D,), face("squint", "tongue"))
F("thinking face", (0x1F914,), face("dot", "flat", br="one") + silhouette([capsule([(98, 120), (88, 96)], 14), ellipse(104, 116, 14, 10, "Y")], "Y", "YD", 4))
F("zipper-mouth face", (0x1F910,), face("dot", "zip"))
F("neutral face", (0x1F610,), face("dot", "flat"))
F("expressionless face", (0x1F611,), face("flat", "flat"))
F("face without mouth", (0x1F636,), base() + eyes("dot"))
F("smirking face", (0x1F60F,), face("dot", "smirk", br="up"))
F("unamused face", (0x1F612,), face("flat", "smirk", br="worry"))
F("face with rolling eyes", (0x1F644,), face("roll", "flat"))
F("grimacing face", (0x1F62C,), face("dot", "grimace"))
F("relieved face", (0x1F60C,), face("closed", "smile", blush()))
F("pensive face", (0x1F614,), face("flat", "frown", br="worry"))
F("sleeping face", (0x1F634,), face("closed", "o") + [path("M96 22 L112 22 L96 36 L112 36", None, "BD", 4), path("M108 8 L118 8 L108 18 L118 18", None, "BD", 3)])
F("face with medical mask", (0x1F637,), face("dot", "flat") + [rect(30, 68, 68, 36, 12, "LB", "BD", 3), line([(30, 78), (14, 70)], "BD", 3), line([(98, 78), (114, 70)], "BD", 3), line([(40, 82), (88, 82)], "BD", 3), line([(40, 92), (88, 92)], "BD", 3)])
F("face with thermometer", (0x1F912,), face("flat", "flat", br="worry") + [rect(70, 78, 40, 8, 4, "W", "GK", 3), circle(106, 82, 8, "R", "GK", 3)])
F("hot face", (0x1F975,), face("wide", "open", [path("M56 8 Q62 -2 66 10", None, "R", 4)], f="R", edge="RD") )
F("cold face", (0x1F976,), face("wide", "grimace", f="LB", edge="BD") + [path("M30 18 L38 30 M46 8 L50 24 M92 24 L98 10", None, "W", 4)])
F("smiling face with sunglasses", (0x1F60E,), base() + eyes("shades") + mouth("smile"))
F("nerd face", (0x1F913,), base() + eyes("nerd") + mouth("teeth_bite"))
F("confused face", (0x1F615,), face("dot", "wavy", br="worry"))
F("worried face", (0x1F61F,), face("dot", "frown", br="worry"))
F("slightly frowning face", (0x1F641,), face("dot", "frown"))
F("face with open mouth", (0x1F62E,), face("dot", "o"))
F("astonished face", (0x1F632,), face("wide", "o", br="up"))
F("flushed face", (0x1F633,), face("wide", "flat", blush(), br="up"))
F("pleading face", (0x1F97A,), face("shine", "smallsmile", br="worry") )
F("crying face", (0x1F622,), face("dot", "frown", tear(0), br="worry"))
F("loudly crying face", (0x1F62D,), face("squint", "bigfrown", tears_joy()))
F("face screaming in fear", (0x1F631,), face("wide", "scream", [path("M20 48 L12 44 M108 48 L116 44", None, "BD", 3)], br="up", f="Y") )
F("disappointed face", (0x1F61E,), face("dot", "frown", br="worry"))
F("enraged face", (0x1F621,), face("dot", "frown", br="angry", f="R", edge="RD"))
F("angry face", (0x1F620,), face("dot", "frown", br="angry", f="O", edge="OD"))
F("skull", (0x1F480,), [path("M64 8 Q112 8 112 56 Q112 76 98 84 L98 104 Q98 112 90 112 L38 112 Q30 112 30 104 L30 84 Q16 76 16 56 Q16 8 64 8 Z", "SN", "GY", 4), ellipse(44, 58, 13, 15, "K"), ellipse(84, 58, 13, 15, "K"), poly([(64, 70), (57, 86), (71, 86)], "K"), line([(48, 100), (48, 112)], "GY", 3), line([(64, 100), (64, 112)], "GY", 3), line([(80, 100), (80, 112)], "GY", 3)])
F("ghost", (0x1F47B,), [path("M64 8 Q106 8 106 52 L106 116 L90 100 L77 116 L64 100 L51 116 L38 100 L22 116 L22 52 Q22 8 64 8 Z", "SN", "GY", 4), ellipse(48, 52, 7, 10, "K"), ellipse(80, 52, 7, 10, "K"), ellipse(64, 78, 9, 12, "K")])
F("robot", (0x1F916,), [rect(20, 34, 88, 74, 16, "GL", "GK", 4), line([(64, 34), (64, 14)], "GK", 4), circle(64, 12, 7, "R", "RD", 2), rect(8, 58, 12, 26, 5, "GY", "GK", 3), rect(108, 58, 12, 26, 5, "GY", "GK", 3), circle(44, 62, 11, "CY", "GK", 4), circle(84, 62, 11, "CY", "GK", 4), rect(38, 86, 52, 12, 5, "W", "GK", 3), line([(51, 86), (51, 98)], "GK", 3), line([(64, 86), (64, 98)], "GK", 3), line([(77, 86), (77, 98)], "GK", 3)])
F("smiling face with horns", (0x1F608,), face("wink", "grin", f="P", edge="PDK") + [poly([(24, 24), (14, 2), (40, 14)], "P", "PDK", 3), poly([(104, 24), (114, 2), (88, 14)], "P", "PDK", 3)])
F("saluting face", (0x1FAE1,), face("dot", "flat") + silhouette([capsule([(62, 30), (114, 26)], 14), capsule([(100, 28), (116, 34)], 12)]))
F("partying face", (0x1F973,), face("happy", "grin", [poly([(26, 38), (50, 4), (74, 38)], "P", "PDK", 3), circle(50, 4, 6, "R"), line([(34, 28), (66, 28)], "GO", 3)]))
