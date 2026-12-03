"""Build the frozen station, project and card-art library from ordinary SCRIBE ops."""
import argparse
import hashlib
import json
from pathlib import Path

import brotli

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "scribe/lib/station-v1.json.br"
catalog = {}
draw = {}


def add(sid, name, folder, ops, **data):
    assert sid not in catalog
    catalog[sid] = dict(name=name, folder=folder, **data)
    draw[sid] = ops


def pen(stroke=14, fill=0, width=2):
    return [["STROKE", stroke], ["FILL", fill], ["WIDTH", width]]


def rect(x, y, w, h):
    return ["RECT", [x, y], w, h]


def circle(x, y, r):
    return ["CIRCLE", [x, y], r]


def line(*points):
    return ["POLYLINE", list(points)]


def poly(*points):
    return ["POLYGON", list(points)]


def label(text, x=0, y=25, size=6, color=14):
    return [["FONT", 1], ["TSIZE", size], ["TCOLOR", color], ["TALIGN", 1],
            ["WIDTH", 1], ["TEXT", [x, y], text]]


def chassis():
    return pen(14, 4) + [["RRECT", [-30, -14], 60, 28, 3]] + pen(14, 2, 1)


def meter():
    return [rect(-24, -9, 26, 16), line((-21, 3), (-18, -3), (-12, -5), (-5, -3)),
            line((-13, 5), (-7, -3))]


def dip():
    return pen(14, 4) + [rect(-16, -9, 32, 18), circle(-11, -4, 2)] + [
        line((x, y), (x, y * 2)) for x in (-12, -4, 4, 12) for y in (-9, 9)]


categories = [
    ("Transceivers", chassis() + [rect(-24,-8,28,13), circle(17,1,8)]),
    ("Computers", pen(14,4) + [rect(-21,-15,42,27),rect(-3,12,6,4),rect(-12,16,24,2)]),
    ("Antennas", pen() + [line((-29,6),(0,-12),(29,6)),line((0,-12),(0,14))]),
    ("Towers", pen() + [line((-12,17),(0,-17),(12,17)),line((-7,7),(6,5),(-4,-4),(3,-5))]),
    ("Rotators", pen(14,4) + [rect(-2,-19,4,13),circle(0,0,10),rect(-12,10,24,4)]),
    ("Software", pen(14,2) + [rect(-24,-16,48,32),line((-24,-8),(24,-8)),
                                line((-8,-3),(-13,1),(-8,5)),line((8,-3),(13,1),(8,5))]),
    ("Amplifiers", chassis() + meter() + [circle(15,0,7)]),
    ("Tuners", chassis() + [rect(-9,-9,18,8),circle(-18,4,5),circle(18,4,5)]),
    ("Feedlines", pen() + [line((-28,-9),(-10,-9),(6,9),(28,9)),rect(-30,-12,7,6),rect(23,6,7,6)]),
    ("Power supplies", chassis() + meter() + [circle(16,-4,3),circle(16,5,3)]),
    ("Interfaces", chassis() + [rect(-21,-5,12,9),rect(10,-5,12,9),line((-5,0),(6,0))]),
    ("Accessories", pen(14,4) + [rect(-15,-11,30,22),circle(0,0,6),line((15,0),(28,0))]),
    ("Operating modes", pen() + [line((-30,2),(-23,2),(-18,-11),(-9,12),(-2,-7),(6,9),(12,-5),(18,2),(30,2))]),
]
for cat, (name, ops) in enumerate(categories, 1):
    add(652 + cat, name, "Station symbols/Equipment classes", ops)

# Wire IDs in this section are assigned explicitly and never depend on display order.
art = "Card artwork/"
add(670, "Double-line frame", art+"Frames", pen() + [rect(-31,-19,62,38),rect(-28,-16,56,32)])
add(671, "Clipped-corner frame", art+"Frames", pen() + [poly((-24,-18),(24,-18),(31,-11),(31,11),(24,18),(-24,18),(-31,11),(-31,-11))])
add(672, "Ticket frame", art+"Frames", pen() + [poly((-30,-16),(30,-16),(30,-6),(25,0),(30,6),(30,16),(-30,16),(-30,6),(-25,0),(-30,-6))])
add(673, "Folded ribbon", art+"Banners", pen(14,12) + [poly((-31,-5),(-15,-5),(-15,12),(-31,12),(-26,4)),poly((15,-5),(31,-5),(26,4),(31,12),(15,12))] + pen(14,2) + [rect(-21,-10,42,16)])
add(674, "Pennant", art+"Banners", pen(14,12) + [poly((-20,-16),(26,-5),(-20,7)),line((-20,-18),(-20,18))])
add(675, "Diamond divider", art+"Dividers", pen(14,12) + [line((-31,0),(-7,0)),poly((-5,0),(0,-4),(5,0),(0,4)),line((7,0),(31,0))])
add(676, "Morse 73 divider", art+"Dividers", pen(14,14) + [rect(x,-1,w,2) for x,w in [(-31,7),(-21,7),(-11,2),(-6,2),(-1,2),(6,2),(11,2),(16,2),(21,7),(31,7)]])
add(677, "Summit badge", art+"Badges", pen(14,2) + [circle(0,0,18)] + pen(14,12) + [poly((-15,8),(-3,-9),(2,-3),(6,-7),(16,8))])
add(678, "Compass rose", art+"Ornaments", pen(14,2) + [circle(0,0,12),poly((0,-19),(4,-3),(17,0),(3,3),(0,19),(-3,3),(-17,0),(-3,-3))] + pen(14,12) + [poly((0,-19),(0,0),(4,-3))])
add(679, "Callsign nameplate", art+"Callsign panels", pen(14,2) + [["RRECT",[-32,-12],64,24,4],circle(-27,0,1),circle(27,0,1)])
add(680, "Signal meter", art+"Meters", chassis() + meter() + label("S",16,4,9))
add(681, "Locator grid inset", art+"Map insets", pen(14,2) + [rect(-24,-16,48,32)] + pen(4,0,1) + [line((x,-16),(x,16)) for x in (-12,0,12)] + [line((-24,y),(24,y)) for y in (-8,0,8)] + pen(14,12) + [circle(6,4,3)])
add(682, "Yagi silhouette", art+"Antennas", pen() + [line((-22,12),(23,-11)),line((0,2),(0,18))] + [line((x-5,y-9),(x+5,y+9)) for x,y in [(-18,10),(-7,4),(4,-1),(15,-7)]])
add(683, "Vertical ground plane", art+"Antennas", pen() + [line((0,-20),(0,7),(-22,16)),line((0,7),(22,16)),line((0,7),(0,18))])
add(684, "Loop silhouette", art+"Antennas", pen() + [circle(0,-3,13),line((0,10),(0,17)),line((-10,17),(10,17))])
add(685, "Laurel sprig", art+"Ornaments", pen(14,12) + [line((-22,13),(0,4),(20,-13))] + [poly((x,y),(x+1,y-8),(x+6,y-7),(x+4,y-1)) for x,y in [(-15,10),(-4,5),(7,-3)]])
add(686, "Postmark rings", art+"Ornaments", pen() + [circle(-11,0,14),circle(-11,0,11)] + [line((0,y),(7,y-2),(15,y+1),(23,y-1),(30,y)) for y in (-5,0,5)])
add(687, "Signal bars", art+"Meters", pen(14,12) + [rect(x,12-h,6,h) for x,h in [(-20,5),(-10,11),(0,18),(10,26)]])
add(688, "Field activation shield", art+"Badges", pen(14,2) + [poly((-15,-15),(15,-15),(14,3),(9,11),(0,18),(-9,11),(-14,3))] + pen(14,12) + [poly((0,-10),(9,5),(-9,5)),rect(-1,5,2,5)])

icom = "https://www.icomeurope.com/wp-content/uploads/2019/07/IC-7300_ENG_Basic_6.pdf#page=11"
yaesu = "https://www.yaesu.com/Files/4CB893D7-1018-01AF-FA97E9E9AD48B50C/FT-891_OM_ENG_EH065H201_1611A-BO-2.pdf#page=26"


def rear(ports):
    ops = pen(14,4) + [["RRECT",[-32,-16],64,32,3]]
    for x,y,shape in ports:
        ops += pen(14,2,1) + [circle(x,y,shape) if isinstance(shape,int) else rect(x-3,y-2,6,4)]
    return ops


add(690, "IC-7300 rear panel", "Station symbols/Rear panels", rear([
    (-24,-9,"DC"),(-27,0,2),(-24,8,4),(-9,-1,8),(4,-10,"TUNER"),(1,8,4),
    (11,8,"USB"),(20,8,2),(27,8,2),(26,-8,2),(20,-3,2),(13,-3,2)]),
    description="Rear view. DC, ground and antenna at left. ACC, USB, CI-V and external speaker along the lower right.",
    links={"Icom basic manual · rear panel, PDF page 11":icom})
add(691, "FT-891 rear panel", "Station symbols/Rear panels", rear([
    (-28,-9,2),(-21,-9,"SW"),(-12,-8,3),(-3,-8,3),(5,-8,"USB"),(13,-8,2),(20,-8,2),(27,-8,2),
    (-23,8,5),(24,8,"DC")]),
    description="Rear connector guide. Open the Yaesu panel drawing for connector positions and callouts.",
    links={"Yaesu operating manual · rear panel, PDF page 26":yaesu})

plug = pen(14,4) + [rect(-22,-6,12,12),rect(-10,-9,20,18),rect(10,-5,9,10),rect(19,-1,7,2)]
socket = pen(14,4) + [rect(-13,-13,26,26),circle(0,0,9),circle(0,0,3)] + [circle(x,y,1) for x in (-10,10) for y in (-10,10)]
parts = "Projects/"
add(700,"PL-259 plug", parts+"Connectors/UHF",plug, aliases=["UHF male","83-1SP"], mate=701,
    facts={"Manufacturer":"Amphenol RF","MPN":"83-1SP","Mount":"Straight cable plug, solder termination"},
    links={"Manufacturer drawing":"https://www.amphenolrf.com/en-us/assets/file/4065788636/#page=1"})
add(701,"SO-239 socket", parts+"Connectors/UHF",socket, aliases=["UHF female","83-1R"], mate=700,
    facts={"Manufacturer":"Amphenol RF","MPN":"83-1R","Mount":"Four-hole flange, solder cup"},
    links={"DigiKey part and drawing":"https://www.digikey.com/en/products/detail/amphenol-rf/83-1R/80248"})
for sid,family in [(702,"BNC"),(704,"SMA"),(706,"Type N"),(708,"TNC")]:
    for offset,kind in enumerate(("plug","jack")):
        add(sid+offset,f"{family} {kind}",parts+"Connectors/"+family,(plug,socket)[offset],
            description=f"Standard-polarity {family} {'male' if not offset else 'female'} connector symbol.",
            mate=sid+1-offset)
for sid,model,description,schematic in [(712,"NE555P","Single precision timer","Timer, 8 terminals"),
                                       (713,"LM358P","Dual operational amplifier","Two op-amps with shared supply")]:
    add(sid,model,parts+"Semiconductors/Through-hole ICs",dip()+label(model),description=description,
        facts={"Manufacturer":"Texas Instruments","MPN":model,"Package":"PDIP-8 (P), 2.54 mm pitch","Schematic":schematic},
        links={"Datasheet":"https://www.ti.com/lit/ds/symlink/"+model[:-1].lower()+".pdf",
               "TI ordering and CAD":"https://www.ti.com/product/"+model[:-1]+"/part-details/"+model})
add(714,"Raspberry Pi Pico board",parts+"Boards",pen(14,12)+[rect(-24,-10,48,20),rect(-28,-4,8,8),rect(-6,-4,8,8)]+[circle(x,y,1) for x in range(-18,23,5) for y in (-7,7)],
    facts={"Board":"Original Raspberry Pi Pico","Controller":"RP2040"},links={"Board documentation":"https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html"})
add(715,"Pico printed enclosure",parts+"Printable enclosures",pen(14,4)+[["RRECT",[-26,-12],52,24,4],rect(-26,-4,5,8),circle(13,0,3)],
    facts={"Board fit":"Original Raspberry Pi Pico","Design":"Adafruit 3D Printed Case for Raspberry Pi Pico"},
    links={"Model files and assembly guide":"https://learn.adafruit.com/raspberry-pi-pico-case/3d-printing"})

add(716,"Pi 5 snap-fit enclosure",parts+"Printable enclosures",pen(14,4)+[["RRECT",[-26,-16],52,32,4],circle(5,0,10)]+[line((x,-6),(x,6)) for x in (0,4,8,12)],
    facts={"Board fit":"Raspberry Pi 5","Design":"Adafruit snap-fit case"},
    links={"Model files and assembly guide":"https://learn.adafruit.com/pi-5-case/cad-files"})

# Electrical views and package views have separate IDs so a parts sheet can use either.
timer = pen(14,2) + [rect(-19,-16,38,32)]
for y,left,right in [(-10,"TRIG","OUT"),(0,"THR","DIS"),(10,"RESET","CONT")]:
    timer += [line((-30,y),(-19,y)),line((19,y),(30,y))] + label(left,-10,y+1,3) + label(right,10,y+1,3)
timer += [line((0,-22),(0,-16)),line((0,16),(0,22))] + label("VCC",0,-12,3) + label("GND",0,15,3)
add(717,"NE555P timer schematic",parts+"Electrical symbols",timer, facts={"MPN":"NE555P"},related=712)
opamp = pen(14,2) + [poly((-17,-16),(-17,16),(18,0)),line((-28,-8),(-17,-8)),line((-28,8),(-17,8)),line((18,0),(30,0))]
opamp += label("+",-12,-5,5) + label("-",-12,10,5)
add(718,"LM358P amplifier section",parts+"Electrical symbols",opamp,facts={"MPN":"LM358P","Section":"One of two amplifiers"},related=713)
catalog[712]["related"] = 717
catalog[713]["related"] = 718
catalog[714]["related"] = 715
catalog[715]["related"] = 714

add(719, "Handheld transceiver", "Station symbols/Radios", pen(14,4)+[
    ["RRECT",[-10,-12],20,30,3],rect(-8,-24,3,12),rect(-7,-6,14,6),circle(4,5,2)])
add(720, "Mobile transceiver", "Station symbols/Radios", chassis()+[rect(-20,-6,29,10),circle(20,0,5)])
add(721, "SDR module", "Station symbols/Radios", pen(14,4)+[
    rect(-20,-8,40,16),rect(-28,-5,8,10),rect(20,-3,5,6),rect(-8,-5,15,10)])
add(722, "Single-board computer", "Station symbols/Computers", pen(14,12)+[
    rect(-22,-14,44,28),rect(-2,-5,10,10),rect(-19,-12,22,3),rect(17,-6,7,10)])
add(723, "Hand microphone", "Station symbols/Accessories", pen(14,4)+[
    ["RRECT",[-10,-17],20,26,5],line((0,9),(0,14),(7,18),(15,14))]+
    [line((-6,y),(6,y)) for y in (-10,-6,-2)])
for sid, model, make, package, url in [
        (724,"1N4148","onsemi","DO-35 (DO-204AH)","https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf#page=1"),
        (725,"1N4007","Vishay","DO-41 (DO-204AL)","https://www.vishay.com/docs/88503/1n4001.pdf#page=1")]:
    add(sid, model, parts+"Semiconductors/Axial diodes",
        pen(14,4)+[line((-28,0),(28,0)),rect(-13,-5,26,10),rect(7,-5,3,10)]+label(model),
        facts={"Manufacturer":make,"MPN":model,"Package":package,"Cathode":"Banded end","Schematic":"Diode"},
        links={"Manufacturer datasheet":url})
add(726, "L7805CV", parts+"Semiconductors/Regulators", pen(14,4)+[rect(-12,-17,24,24),circle(0,-12,2),
    rect(-12,-6,24,13)]+[line((x,7),(x,17)) for x in (-8,0,8)]+label("L7805CV"),
    facts={"Manufacturer":"STMicroelectronics","MPN":"L7805CV","Package":"TO-220","Output":"5 V"},
    links={"ST datasheet · order codes, PDF page 50":"https://www.st.com/resource/en/datasheet/l78.pdf#page=50"})
for sid, family, shape in [(727,"USB Type-A",rect(-8,-4,16,8)),(729,"USB Type-C",["RRECT",[-9,-3],18,6,3]),
                           (731,"5.5 × 2.1 mm DC barrel",circle(0,0,6))]:
    for offset, kind in enumerate(("plug","receptacle")):
        name = family+" "+kind
        add(sid+offset,name,parts+"Connectors/"+("USB" if sid!=731 else "DC power"),
            (pen(14,4)+[rect(-20,-8,23,16),rect(3,-4,13,8)] if not offset else pen(14,4)+[rect(-14,-9,28,18),shape])
            +label(family.replace("5.5 × 2.1 mm DC barrel","DC 5.5 x 2.1")),mate=sid+1-offset)
for sid in range(700,710):
    draw[sid] = draw[sid] + label(catalog[sid]["name"])
catalog[716]["related"] = 32768+14*16+2

# These are individual panel pictograms. All other entries use a named class symbol.
fronts = {
    "IC-705": chassis() + [rect(-27,-10,35,18),circle(20,4,7),circle(14,-8,3),circle(24,-8,3)]
              + pen(12,0,1) + [line((-24,4),(-19,2),(-15,4),(-11,-4),(-8,3),(4,2))],
    "TS-590SG": chassis() + [rect(-24,-10,34,7),circle(3,5,7),circle(22,5,4),circle(23,-6,3)]
                + [rect(x,y,3,2) for x in (-24,-18,-12) for y in (1,7)],
}
manuals = {
    "IC-7300":{"Icom basic manual · rear panel, PDF page 11":icom},
    "FT-891":{"Yaesu operating manual · rear panel, PDF page 26":yaesu},
    "IC-705":{"Icom product and documentation":"https://www.icomjapan.com/lineup/products/IC-705/"},
    "TS-590SG":{"Kenwood instruction manual B5A-0180-00":"https://www.kenwood.com/usa/Support/pdf/B5A-0180-00.pdf"},
}
legacy = {"IC-7300":16384, "FT-891":16385, "UV-5R":16386}
models = {}


def equipment():
    source = ROOT / "spec/equipment/equipment-dict-v1.json"
    for category in json.loads(source.read_text())["categories"].values():
        cat = category["cat"]
        for entry in category["entries"]:
            model = entry.get("model") or entry.get("name")
            make = entry.get("make") or ""
            name = (make+" "+model).strip()
            sid = 32768 + (entry["id"] << 4) + cat
            glyph = 652 + cat
            if cat == 1:
                glyph = {"handheld":719,"mobile VHF/UHF":720,"SDR":721,"SDR receiver":721,
                         "LoRa node":721}.get(entry.get("type"),glyph)
            if cat == 2 and ("Pi" in model or "SBC" in model):
                glyph = 722
            if cat == 12 and "hand microphone" in entry.get("type","").lower():
                glyph = 723
            if cat == 3:
                glyph = {"beam":682, "vertical":683, "loop":684}.get(entry.get("family"), glyph)
            facts = {k.replace("_"," ").capitalize():str(v) for k,v in entry.items()
                     if k not in {"id","name","model","make","source_name","source_url","url","url_status",
                                  "bands_mask","modes_mask","note"} and v != ""}
            links = dict(manuals.get(model, {})) if cat == 1 else {}
            url = entry.get("source_url") or entry.get("url")
            if url and url.startswith(("https://","http://")):
                links[entry.get("source_name") or "Dictionary source"] = url
            aliases = [entry["nickname"]] if entry.get("nickname") else []
            caption = model.split(" (")[0]
            if len(caption) > 19:
                caption = caption[:16].rstrip()+"..."
            data = dict(name=name, folder="Equipment/"+categories[cat-1][0]+("/"+make if make else ""),
                        equipment=[cat,entry["id"]], description=entry.get("note") or "",
                        aliases=aliases, facts=facts, links=links)
            if cat == 2 and model == "Raspberry Pi 5":
                data["related"] = 716
                data["links"]["Board and mechanical drawing"] = "https://www.raspberrypi.com/products/raspberry-pi-5/"
            if cat == 1 and model in legacy:
                sid = legacy[model]
                data["legacy"] = True
            elif cat == 1 and model in fronts:
                draw[sid] = fronts[model]+label(caption)
            else:
                models[sid] = [glyph, label(caption, size=min(7,max(4,72//len(caption))))]
            assert sid not in catalog
            catalog[sid] = data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    equipment()
    # In SCRIBE a polyline or polygon starts at the current point.
    # Our source specifies every vertex, including the start of each separate contour.
    for sid, body in draw.items():
        ops = []
        for op in body:
            if op[0] in ("POLYLINE","POLYGON"):
                first, *rest = op[1]
                ops.extend([["MOVE",first],[op[0],rest]])
            else:
                ops.append(op)
        draw[sid] = ops
    raw = json.dumps(dict(draw=draw, models=models, catalog=catalog), separators=(",",":"),
                     sort_keys=True, ensure_ascii=False).encode()
    if args.check:
        if brotli.decompress(PACK.read_bytes()) != raw:
            raise SystemExit("Station library is stale")
    else:
        PACK.write_bytes(brotli.compress(raw, quality=9))
    print(f"{len(catalog)} symbols; canonical SHA-256 {hashlib.sha256(raw).hexdigest()}")
