from stickerkit import *
HANDS = []
def H(name, cps, shapes, skin=True): HANDS.append((name, cps, shapes, skin))
def cuff(x=34, y=106, w=60, h=26, f="B"): return [rect(x, y, w, h, 6, f, "BD", 3)]
def fingers(spec, w=13): return [capsule(p, w) for p in spec]
PALM = lambda x=32, y=58, w=64, h=54, r=22: rect(x, y, w, h, r)

# raised hand
def raised(): return silhouette(fingers([[(46, 70), (45, 28)], [(62, 66), (62, 16)], [(78, 68), (79, 24)], [(93, 76), (96, 42)]]) + [capsule([(36, 92), (14, 66)], 15), PALM(32, 62, 64, 52, 22)])
H("raised hand", (0x270B,), raised())
H("waving hand", (0x1F44B,), rot(raised(), -18) + [arc(104, 22, 118, 46, 6, "GY", 4), arc(112, 14, 126, 40, 6, "GY", 4)])
H("vulcan salute", (0x1F596,), silhouette(fingers([[(48, 70), (38, 26)], [(62, 66), (58, 14)], [(80, 68), (90, 20)], [(94, 76), (108, 44)]]) + [capsule([(36, 92), (14, 68)], 15), PALM(32, 62, 64, 52, 22)]))
H("victory hand", (0x270C,), silhouette(fingers([[(54, 72), (38, 22)], [(74, 70), (90, 20)]], 14) + [capsule([(40, 98), (86, 94)], 18), circle(94, 90, 14), capsule([(36, 80), (62, 94)], 15), PALM(34, 66, 62, 46, 20)]))
H("crossed fingers", (0x1F91E,), silhouette(fingers([[(52, 72), (72, 22)], [(72, 72), (56, 22)]], 14) + [capsule([(34, 84), (60, 98)], 15), capsule([(88, 82), (98, 96)], 13), PALM(34, 66, 62, 46, 20)]))
def point_up(): return silhouette(fingers([[(62, 66), (62, 16)]], 15) + [PALM(34, 58, 60, 52, 22), capsule([(40, 86), (82, 86)], 4), capsule([(38, 100), (30, 88)], 14)]) + [line([(50, 78), (84, 78)], "SKD", 3), line([(50, 92), (84, 92)], "SKD", 3)] + cuff(34, 108, 60, 20)
H("index pointing up", (0x261D,), point_up())
H("backhand index pointing right", (0x1F449,), rot(point_up(), 90))
H("backhand index pointing left", (0x1F448,), rot(point_up(), -90))
def thumbs(): return silhouette([capsule([(56, 66), (68, 20)], 17), PALM(40, 58, 70, 52, 18)]) + [line([(56, 78), (104, 78)], "SKD", 3), line([(58, 90), (102, 90)], "SKD", 3), line([(60, 101), (98, 101)], "SKD", 3)] + cuff(6, 56, 28, 56)
H("thumbs up", (0x1F44D,), thumbs())
H("thumbs down", (0x1F44E,), flipy(thumbs()))
H("OK hand", (0x1F44C,), [circle(44, 78, 22, None, "SKD", 24), circle(44, 78, 22, None, "SK", 18)] + silhouette(fingers([[(70, 64), (80, 14)], [(86, 70), (102, 24)], [(98, 82), (118, 46)]], 14) + [PALM(48, 64, 52, 54, 20)])[:0] + silhouette(fingers([[(72, 70), (82, 16)], [(88, 74), (104, 26)], [(100, 86), (118, 48)]], 14) + [rect(54, 70, 48, 44, 18)]) + [circle(44, 78, 22, None, "SK", 18)])
H("call me hand", (0x1F919,), silhouette([capsule([(50, 78), (16, 62)], 15), capsule([(86, 66), (112, 30)], 13), PALM(38, 52, 56, 60, 24)]) + [line([(50, 72), (86, 72)], "SKD", 3), line([(50, 86), (86, 86)], "SKD", 3), line([(52, 98), (84, 98)], "SKD", 3)])
H("raised fist", (0x270A,), silhouette([rect(26, 40, 76, 66, 28), capsule([(40, 92), (86, 94)], 10)]) + [line([(54, 44), (54, 66)], "SKD", 3), line([(70, 44), (70, 66)], "SKD", 3), line([(86, 46), (86, 68)], "SKD", 3)])
H("oncoming fist", (0x1F44A,), rot(silhouette([rect(24, 44, 80, 62, 26), circle(40, 46, 13), circle(58, 42, 13), circle(76, 42, 13), circle(92, 46, 13), capsule([(36, 94), (92, 94)], 12)]) + [line([(49, 38), (49, 64)], "SKD", 3), line([(67, 36), (67, 64)], "SKD", 3), line([(84, 38), (84, 64)], "SKD", 3)], -12) + [line([(10, 40), (22, 50)], "GY", 4), line([(6, 64), (20, 64)], "GY", 4), line([(10, 88), (22, 78)], "GY", 4)])
H("flexed biceps", (0x1F4AA,), silhouette([capsule([(18, 102), (70, 104)], 30), capsule([(84, 94), (78, 42)], 24), circle(78, 30, 19), circle(54, 84, 20)]) + [path("M44 86 Q54 70 68 82", None, "SKD", 3), line([(70, 26), (86, 26)], "SKD", 3), line([(68, 36), (88, 36)], "SKD", 3)])
H("folded hands", (0x1F64F,), silhouette([capsule([(52, 100), (58, 22)], 30), capsule([(76, 100), (70, 22)], 30), capsule([(40, 88), (48, 66)], 15)]) + [line([(64, 30), (64, 100)], "SKD", 3), line([(48, 30), (50, 44)], "SKD", 2), line([(80, 30), (78, 44)], "SKD", 2), line([(54, 24), (57, 40)], "SKD", 2), line([(74, 24), (71, 40)], "SKD", 2)] + cuff(26, 104, 76, 22, "GL"))
H("clapping hands", (0x1F44F,), scale(rot(raised(), 40), 0.8, 64, 64, -14, 12) + scale(rot(mirror(raised()), -40), 0.8, 64, 64, 14, 12) + [line([(64, 6), (64, 20)], "O", 5), line([(32, 14), (42, 26)], "O", 5), line([(96, 14), (86, 26)], "O", 5)])
H("handshake", (0x1F91D,), silhouette([capsule([(18, 74), (104, 70)], 36), capsule([(80, 52), (100, 44)], 12), capsule([(70, 46), (86, 38)], 12), capsule([(58, 44), (72, 34)], 12), capsule([(46, 46), (58, 38)], 11)]) + cuff(0, 46, 20, 56, "B") + cuff(108, 42, 20, 56, "G"))
H("raising hands", (0x1F64C,), scale(rot(raised(), -16), 0.7, 64, 64, -26, 8) + scale(rot(mirror(raised()), 16), 0.7, 64, 64, 26, 8) + [line([(64, 8), (64, 22)], "O", 5), line([(40, 12), (48, 22)], "O", 5), line([(88, 12), (80, 22)], "O", 5)])
HANDS[:] = [(n, c, s) for n, c, s, _ in HANDS]
