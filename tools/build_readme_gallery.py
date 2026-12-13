#!/usr/bin/env python3
"""Build the native README examples first, then render the exact written bytes.

Offline only. Build/check under the committed Python requirements plus ffmpeg with
libx264. Rendered PNG/GIF are committed; MP4 is derived locally for the benchmark.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
REL = Path("docs/media/readme-v2")
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import Image
from scribe import forms, hershey, records, refs, render, textlayout, tiles
from scribe.builder import Builder
from scribe.format import FILE_MAGIC, Chunk, as_stream, compute_caps, decode, to_grammar2
from scribe.format import encode as _encode
from scribe.maps import MapBuilder
from scribe.schematic import schem_op
from scribe.schematic.examples import opamp_filter
from scribe.svgio import to_svg

INK = "#142b37"
MINT = "#75ddbc"
TEAL = "#00685f"
AMBER = "#ffcb74"
PAPER = "#f3f6ef"
DARK = "#142831"
BLUE = "#bce0e0"
W = 640
H = 360
FPS = 8
SECONDS = 4
FORM = {
    "incident_name": "Exercise Lantern",
    "to": "K2XYZ Logistics",
    "from": "WA4XAB Field Team",
    "subject": "Drill supply request",
    "date": "2026-12-06",
    "time": "1500Z",
    "message": "Please stage two water cases at Training Site A by 1530Z.",
}
REPLY = "Two water cases staged at Training Site A. Exercise complete."
CHAT = "K2XYZ to WA4XAB: Ready at Training Site A."
SIGNED = "WA4XAB confirms receipt of drill message 17 from K2XYZ."
POS = (41.17, -70.90)
MAP_TEXT = "WA4XAB report: Training Gate A 41.17N 70.90W; Waypoint 2 41.38N 70.50W; Training Site B 41.63N 70.13W."


def heading(title, label, w=W, h=H, dark=False):
    b = Builder(w, h, bg=DARK if dark else PAPER)
    b.rect(0, 0, w, 52, fill=DARK, stroke=None)
    b.text(24, 33, title, font=1, size=21, width=2, tcolor="white")
    b.text(w-22, 32, label, align="r", size=11, width=1, tcolor=MINT)
    return b


def wrap(value, width, size):
    words = textlayout.Words(value, lambda word: hershey.advance_width(0, word, size), lambda _: None)
    lines, omitted = words.bounded_lines(width)
    if omitted or any(advance > width for _, advance in lines):
        raise ValueError(f"Gallery text does not fit: {value}")
    return [text for text, _ in lines]


def line_block(b, x, y, value, *, width=None, size=16, color=INK, spacing=24):
    for i, row in enumerate(wrap(value, width or b.w-x-24, size)):
        b.text(x, y+i*spacing, row, align="l", font=0, size=size, width=1, tcolor=color)


def qsl():
    b = Builder(W, H, bg=DARK)
    night = b.lingrad(0, 0, W, H, [(0, "#142130"), (1, "#174b49")])
    b.rect(0, 0, W, H, fill=night, stroke=None)
    b.circle(507, 115, 51, fill=AMBER, stroke=None)
    for i, shade in enumerate(("#334f54", "#254047", "#193640")):
        b.polygon([(316, 235), (440, 116+23*i), (476, 156+19*i), (555, 118+23*i), (640, 181+22*i),
                   (640, 263), (316, 263)], fill=shade, stroke=None)
    b.text(32, 51, "QSL  /  CONTACT CONFIRMED", size=15, width=1, tcolor=MINT)
    b.text(30, 150, "K2XYZ", font=1, size=62, width=6, tcolor="white")
    b.text(34, 194, "DEMO CAY   FN42", font=1, size=18, width=2, tcolor=AMBER)
    b.rect(24, 259, 592, 77, r=10, fill="#132831", stroke="#4a7c78", width=2)
    b.text(43, 287, "TO W1AW   06 DEC 2026   1500 UTC", font=1, size=18, width=2, tcolor="white")
    b.text(44, 316, "20 M  /  FT8  /  -06 dB     THANKS FOR THE CONTACT", size=12, width=1, tcolor=MINT)
    return b.build()


def form(fields):
    b = heading("ICS 213  /  General message", "EXERCISE", h=390)
    doc = b.build()
    doc.append(forms.chunk(forms.Record(1, fields, box=(20, 66, 600, 296))))
    return doc


def position():
    b = heading("Drill approach route", "MAP  /  POSITION", h=392)
    # Hand-off points describe a fictional exercise, not a real station location.
    m = MapBuilder(b)
    b.cur.add("PUSH")
    m.view(22, 69, 596, 276, (42.30, -72.60, 40.15, -68.65), proj="equirect",
           basemap="land", graticule=True)
    a = m.waypoint(*POS, "Gate A")
    b2 = m.waypoint(41.38, -70.50, "Waypoint 2")
    c = m.waypoint(41.63, -70.13, "Site B")
    route = m.route([a, b2, c], name="Exercise route")
    b.style(stroke=TEAL, fill=None, width=5, tcolor=INK)
    m.draw_route(route, dist=False, brg=False, arrows=True, total=False)
    b.style(stroke=INK, fill=AMBER, width=2, tcolor=INK)
    for stop in (a, b2, c):
        m.draw_waypoints(stop, size=14)
    m.scale()
    b.cur.add("POP")
    b.text(24, 374, "WA4XAB   /   TRAINING GATE A: 41.17 N  70.90 W", align="l", size=14, width=1, tcolor=INK)
    return b.build()


def encode(doc, file=None):
    """README examples are 0.2 messages, robust-compressed like every tool-made card."""
    return _encode(to_grammar2(doc), compress="robust", file=file)


def schematic():
    s, title, (w, h), _ = opamp_filter()
    b = heading("700 Hz CW audio filter", "SCHEMATIC", max(w+35, 640), h+119)
    b.rect(17, 62, b.w-34, h+15, r=8, fill="white", stroke=None)
    s.origin = (s.origin[0], s.origin[1]+54)
    b.cur.ops.append(schem_op(s, nets=False, wires=True))
    b.text(25, h+97, title, align="l", size=12, width=1, tcolor=TEAL)
    return b.build()


def message(value, title="Keyboard chat line"):
    b = heading(title, "TEXT", h=168)
    line_block(b, 25, 104, value, size=14, spacing=22)
    return b.build()


def signed():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    b = heading("Signed drill receipt", "DEMO KEY", h=198)
    line_block(b, 24, 101, SIGNED, size=15)
    b.text(24, 164, "TEST SIGNATURE  /  NOT PROOF OF AUTHORITY", align="l", size=13, width=1, tcolor=TEAL)
    doc = b.build()
    doc = to_grammar2(doc)
    doc.caps = compute_caps(doc) | 1024
    prefix = as_stream(_encode(doc, compress="robust", file=False))    # the signature covers everything before its chunk
    key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))  # published fixture key
    doc.append(Chunk("r", ops=[records.sign_stream(prefix, key, "WA4XAB", full_key=True)]))
    result = _encode(doc, compress="robust", file=True)
    assert as_stream(result).startswith(prefix)
    assert records.verify_stream(result, {}) == [("WA4XAB", True)]
    return result


def animation():
    b = heading("Radar sweep", "ANIMATION  /  4 SEC", dark=True)
    x,y = 320,197
    b.circle(x,y,126, fill="#123c3d", stroke="#3a7979", width=3)
    for r in (42,84,126):
        b.circle(x,y,r, fill=None, stroke="#447c77", width=2)
    b.line(x-126,y,x+126,y,stroke="#447c77",width=2)
    b.line(x,y-126,x,y+126)
    b.circle(262,183,4,fill=AMBER,stroke=None)
    b.circle(356,234,4)
    b.circle(380,153,4)
    with b.obj(1, (x,y)):
        b.arc(x, y, 124, -28, 28, pie=True, fill="#75ddbc55", stroke=None)
        b.line(x,y,x+124,y,stroke=MINT,width=3)
    b.track(1,"rot",[(0,0),(SECONDS,360)],cycle=True)
    b.timeline(SECONDS,FPS,True)
    b.text(24, 340, "RECEIVER DRAWS EVERY FRAME FROM THE TRACK", align="l", size=13, width=1, tcolor=MINT)
    return b.build()


def gallery_source(file, *, static=False):
    data = (ROOT / "samples/gallery" / (file + ".sbrd")).read_bytes()
    doc = decode(data)
    if static:
        doc[:] = [chunk for chunk in doc if chunk.type != "A"]
    if file == "model_yagi/model_yagi_drawing":
        # The design's attribution remains on About; no credit on the drawing.
        from scribe import dims
        drawing = next(chunk for chunk in doc if chunk.type == "D")
        replacements = {
            "DK7ZB design, 6 mm elements, plan view, mm": "6 mm elements, plan view, mm",
            "K2XYZ  elements insulated above the boom": "Elements insulated above the boom",
        }
        for i, op in enumerate(drawing.ops):
            if op[0] == "TEXT" and op[-1] in replacements:
                drawing.ops[i] = (*op[:-1], replacements[op[-1]])
            elif op[:2] == ("XOP", 64):
                items = dims.decode_items(op[2])
                for j, item in enumerate(items):
                    if item[0] == "PARAM":
                        items[j] = (*item[:-1], [(key, val) for key, val in item[-1] if val != "DK7ZB"])
                drawing.ops[i] = (*op[:2], dims.encode_items(items))
    if file == "model_satellite/model_satellite":
        # Reframe the static render so the solar panel and shaded body read at
        # gallery size; the 3D scene itself remains the original.
        drawing = next(chunk for chunk in doc if chunk.type == "D")
        for i, op in enumerate(drawing.ops):
            if op[0] == "M3_DRAW":
                drawing.ops[i] = (*op[:3], 86, op[4])
            elif op[0] == "M3_CAMERA":
                drawing.ops[i] = (op[0], 145, *op[2:])
    if file == "chart_bars/chart_bars":
        # Label every bar from the carried dataset's start and spacing.
        from scribe.records import DATA, unkv
        (_, _, attributes, series), = (op for c in doc for op in c.ops if op[0] == "DATASET")
        xdata = unkv(DATA, attributes)
        (_, values), = series
        drawing = next(chunk for chunk in doc if chunk.type == "D")
        drawing.ops.extend([("FONT", 0), ("TALIGN", 1), ("TSIZE", 9), ("WIDTH", 2), ("TCOLOR", 1)])
        for i in range(len(values)):
            x = round(60 + 460*(i+0.5)/len(values))
            hour = xdata["X0"] + i*xdata["DX"]
            drawing.ops.append(("TEXT", (x, 304), f"{hour:02d}"))
    doc.caps = compute_caps(doc)
    return doc


def audio_cue():
    from scribe.audio import AudioBuilder

    b = heading("Exercise arrival cue", "MIDI  /  SYNTH", h=245)
    notes = [60, 64, 67, 72, 67, 76]
    b.rect(22, 70, 596, 119, r=8, fill=DARK, stroke=None)
    for row in range(5):
        b.line(44, 89 + row*17, 593, 89 + row*17, stroke="#46636b", width=1)
    audio = AudioBuilder(tempo=100).program(0, 9)
    for i, note in enumerate(notes):
        b.rect(63+i*84, 169-(note-60)*4, 70, 8, r=4, fill=AMBER if i==5 else MINT, stroke=None)
        audio.note(0, 2*i, note, vel=98, dur=2)
    b.text(23, 221, "SIX NOTE EVENTS  /  RECEIVER SYNTHESIS", align="l", size=14, width=1, tcolor=TEAL)
    doc = b.build()
    doc.append(Chunk("u", ops=audio.ops()))
    return doc


def storyboard(title, turns):
    heights = [max(53, 22 + 18*len(wrap(row, 510, 13))) for row in turns]
    b = heading(title, "EXCHANGE  /  DRILL", h=75+sum(h+8 for h in heights))
    y = 59
    for n, (row, h) in enumerate(zip(turns, heights), 1):
        b.rect(20,y,600,h,r=8,fill="white" if n%2 else "#deeeea",stroke=None)
        b.text(37,y+30,str(n).zfill(2),align="l",font=1,size=15,width=2,tcolor=TEAL)
        line_block(b, 83, y+24, row, width=510, size=13, spacing=18)
        y += h+8
    return b.build()


def native(obj):
    return obj if isinstance(obj, bytes) else encode(obj, file=True)


def produce(stage, make_mp4=False):
    dst=stage/REL
    dst.mkdir(parents=True, exist_ok=True)
    previews=[]
    tiles.configure(source="usgs-topo", online=False, cache=stage/"no-tiles")

    def put(name, obj):
        path=dst/f"{name}.sbrd"
        data=native(obj)
        assert data.startswith(FILE_MAGIC)
        decode(data)
        path.write_bytes(data)
        return (REL/path.name).as_posix()

    def sample(id, title, category, obj, metadata):
        path=put(id,obj)
        entry=dict(id=id,title=title,category=category,source=[path],art=path,png=(REL/f"{id}.png").as_posix(),**metadata)
        previews.append(entry)

    sample("qsl","QSL / picture card","qsl",qsl(),{"text":"QSL from K2XYZ Demo Cay FN42 to W1AW. 2026-12-06 1500Z 20 m FT8 -06 dB."})
    sample("ics213","ICS 213 / structured form","form",form(FORM),{"fields":FORM,"text":"\n".join(f"{k}: {v}" for k,v in FORM.items())})
    sample("route","Map / route and markers","map",position(),{"text":MAP_TEXT,"aprs":"WA4XAB>APRS:!4110.20N/07054.00W>Training Gate A"})
    sample("schematic","Schematic / reusable symbols","schematic",schematic(),{"svg":(REL/"schematic.svg").as_posix(),"text":"Two-stage 700 Hz audio band-pass filter with component labels."})
    sample("dimensions","Dimensioned Yagi drawing","dimensions",gallery_source("model_yagi/model_yagi_drawing"),{
        "svg":(REL/"dimensions.svg").as_posix()})
    sample("model-3d","3D satellite model","model-3d",gallery_source("model_satellite/model_satellite",static=True),{
        "svg":(REL/"model-3d.svg").as_posix()})
    sample("chart","Chart / check-ins by hour","chart",gallery_source("chart_bars/chart_bars"),{
        "svg":(REL/"chart.svg").as_posix()})
    sample("audio","Audio / receiver-synthesized cue","audio",audio_cue(),{
        "wav":(REL/"audio.wav").as_posix(), "midi":(REL/"audio.mid").as_posix()})
    sample("chat","Chat / plain text","chat",message(CHAT),{"text":CHAT})
    sample("signed","Signed receipt / demonstration key","signed",signed(),{"text":SIGNED})
    sample("animation","Animated radar / keyframes","animation",animation(),{
       "text":"Four-second loop of three targets and one sweeping beam.", "gif":(REL/"animation.gif").as_posix(),
       "mp4":(REL/"animation.mp4").as_posix(),"fps":FPS,"seconds":SECONDS})

    def exchange(id,title,turns,docs,**extra):
        sources=[put(f"{id}-{i:02d}",d) for i,d in enumerate(docs,1)]
        art=put(id+"-view",storyboard(title,turns))
        previews.append(dict(id=id,title=title,category="exchange",source=sources,art=art,
                             png=(REL/f"{id}.png").as_posix(),turns=len(turns),messages=turns,
                             text="\n".join(turns),**extra))

    turns=["K2XYZ: CQ exercise, K2XYZ.", "W1AW: K2XYZ from W1AW.",
           "K2XYZ: W1AW report minus six on twenty meters FT8.",
           "K2XYZ: QSL from Demo Cay, FN42, for W1AW on 06 Dec 2026 at 1500 UTC. Twenty meters FT8, minus six dB. Thanks for the contact.",
           "W1AW: QSL received. Seventy-three."]
    exchange("simplex","Simplex QSO",turns,[message(t) if n!=3 else qsl() for n,t in enumerate(turns)])
    turns=["W1QTH chair: Exercise net open. Call for check-ins.",
           "WA4XAB: Hand raise, one position report.",
           "W1QTH chair: WA4XAB, send your report.",
           "WA4XAB: At Training Gate A. Route clear.",
           "W1QTH chair: Received. Resume check-ins."]
    exchange("net","Directed net",turns,[message(t) for t in turns])
    formspeech=["WA4XAB to K2XYZ, ICS 213. " + " ".join(f"{k.replace('_',' ')}: {v}." for k,v in FORM.items()),
                "K2XYZ replies to WA4XAB: "+REPLY]
    request=native(form(FORM))
    reply=refs.with_refs(form({"from":"K2XYZ Logistics","to":"WA4XAB Field Team","reply":REPLY}), [
        refs.make_ref(request, 1, n=8, origin="WA4XAB"),
    ])
    exchange("form-reply","Form fill and reply",formspeech,[request,reply],fields={**FORM,"reply":REPLY})
    turns=[MAP_TEXT,"K2XYZ acknowledges the route and training points."]
    exchange("position-report","Map and position report",turns,[position(),message(turns[1])])
    (dst/"examples.json").write_text(json.dumps({"examples":previews},indent=2)+"\n")

    # Basemaps are receiver data. This gallery permits only the offline Natural Earth
    # library; omit its optional public-domain credit from the art (in About).
    with patch.object(render.Interpreter,"paint_attributions",lambda self:None,create=True):
        for entry in previews:
            doc=decode((stage/entry["art"]).read_bytes())
            img=render.surface_to_pil(render.render_png(doc))
            img.save(stage/entry["png"],optimize=True)
            if "svg" in entry:
                (stage/entry["svg"]).write_text(to_svg(doc,hershey_paths=True))
            if "wav" in entry:
                from scribe.audio import render_audio, write_wav
                from scribe.midi import export_mid_expanded
                ops = [op for chunk in doc if chunk.type == "u" for op in chunk.ops]
                write_wav(stage/entry["wav"], render_audio(doc))
                (stage/entry["midi"]).write_bytes(export_mid_expanded(ops))
            if "gif" in entry:
                frames=[render.surface_to_pil(render.render_png(doc,t=n/FPS)) for n in range(FPS*SECONDS)]
                # Millisecond error is spread across frames; total exactly four seconds.
                # GIF timing is centiseconds; consistent 120/130 ms gives 4 s.
                durations=[120 if n%2==0 else 130 for n in range(FPS*SECONDS)]
                # Use one palette and retain unchanged pixels instead of disposing
                # each frame to the tile color. Clear and restaged deltas stay tiny.
                palette = frames[0].quantize(colors=48, dither=Image.Dither.NONE)
                indexed = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
                indexed[0].save(stage/entry["gif"],save_all=True,append_images=indexed[1:],duration=durations,loop=0,
                                optimize=True,disposal=1)
                assert (stage/entry["gif"]).stat().st_size <= 200_000
                if not make_mp4:
                    continue
                ffmpeg=shutil.which("ffmpeg")
                if not ffmpeg:
                    raise SystemExit("ffmpeg with libx264 is required to measure the matching MP4 baseline.")
                pixels=b"".join(frame.tobytes() for frame in frames)
                subprocess.run([ffmpeg,"-nostdin","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                                "-s",f"{frames[0].width}x{frames[0].height}","-r",str(FPS),"-i","-",
                                "-an","-c:v","libx264","-pix_fmt","yuv420p","-preset","medium","-crf","23",
                                "-threads","1","-movflags","+faststart",str(stage/entry["mp4"])],input=pixels,check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="fail if committed native/PNG/GIF/SVG output drifted")
    parser.add_argument("--mp4",action="store_true",help="also write the reproducible local MP4 baseline")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="scribe-readme-") as temp:
        stage=Path(temp)
        produce(stage, make_mp4=args.mp4)
        bad=[]
        for path in sorted((stage/REL).iterdir()):
            destination=ROOT/REL/path.name
            if path.suffix==".mp4" and not args.mp4:
                continue
            if args.check:
                if not destination.is_file() or destination.read_bytes()!=path.read_bytes():
                    bad.append(destination.relative_to(ROOT).as_posix())
            else:
                destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,destination)
        if bad:
            raise SystemExit("README assets out of date:\n"+"\n".join(bad))


if __name__ == "__main__":
    main()
