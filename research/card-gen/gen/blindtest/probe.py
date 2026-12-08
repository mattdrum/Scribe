"""Probe: verify pattern tiles, texpath, animation, audio, arc angles, repeat drot."""
import sys, os
sys.path.insert(0, "/home/mdrummonds/Scribe")
from scribe.builder import Builder
from scribe.format import encode, as_file, decode
from scribe.render import render_png

b = Builder(480, 360, bg="#101828")

# 1. pattern tile: dot grid
pat = b.pal.pattern(16, 16, [("FILL", b.color("#ffffff")), ("CIRCLE", (4, 4), 2)])
b.rect(10, 10, 150, 80, fill=pat)

# 2. hatch
h = b.pal.hatch("/", 8, 2, "#ffcc66")
b.rect(170, 10, 150, 80, fill=h)

# 3. arc: start 0 sweep 90 -- which quadrant?
b.arc(400, 60, 40, 0, 90, stroke="#ff0000", width=2)
b.arc(400, 150, 40, 90, 90, stroke="#00ff00", width=2)

# 4. texpath on cubic
p = b.path(60, 300).cubic((180, 240), (300, 360), (420, 300))
b.style(size=14, tcolor="#ffffff", width=1)
p.text("CURVED TITLE", align="mid")

# 5. repeat with drot: 8 spokes
with b.repeat(8, drot_deg=45):
    b.line(240, 190, 240, 160, stroke="#cccccc", width=1)

# 6. animation obj + track (opacity blink)
b.timeline(1.0, fps=10, loop=True)
with b.obj(1, (300, 250)):
    b.circle(300, 250, 8, fill="#ffdd44", stroke="none")
b.track(1, "opacity", [(0.0, 1.0), (0.5, 0.1), (1.0, 1.0)])

# 7. markers arrow line
b.markers(end="arrow", size=8)
b.line(60, 220, 140, 220, stroke="#66ccff", width=2)
b.markers(start=0, end=0)

# 8. audio cw
a = b.audio()
a.cw(0, "K2XYZ")
a.start(0)

doc = b.build()
data = as_file(encode(doc))
print("bytes:", len(data))
d2 = decode(data)
info = {}
img = render_png(d2, info=info)
print("incomplete:", info.get("incomplete"))
print("warnings:", info.get("warnings"))
out = "/home/mdrummonds/Scribe/research/card-gen/gen/blindtest/probe.png"
img.save(out) if hasattr(img, "save") else None
render_png(d2, path=out, scale=1.0)
# mid-animation frame
render_png(d2, path="/home/mdrummonds/Scribe/research/card-gen/gen/blindtest/probe_t05.png", scale=1.0, t=0.5)
print("saved")
