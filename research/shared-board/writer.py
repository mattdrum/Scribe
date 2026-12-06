"""Local board research objects. All framing, IDs, selectors and FETCH use V1 writers."""
import json
from pathlib import Path

from scribe import format as F, refs as R
from scribe.transport.wire import Fetch, encode_fetch

ROSTER = ["W1AW", "K2XYZ", "WA4XAB", "KA0XTT", "W1QTH"]
LIMIT = 1792
HIDE = json.loads(Path(__file__).with_name("relations.json").read_text(encoding="utf-8"))["hide"]
DRAW = {"POLYLINE", "CIRCLE", "TEXT", "RECT"}
STYLE = {"MOVE", "WIDTH", "STROKE", "TSIZE", "TCOLOR", "FILL", "DASH"}


def wire_id(value):
    if not isinstance(value, str) or len(value) != 16:
        raise ValueError("Expected an eight-byte SCRIBE ID")
    return bytes.fromhex(value)


def receipt(chunks):
    data = F.encode(F.Doc(chunks), file=False)
    if len(data) > LIMIT:
        raise ValueError("Object exceeds the 1,792 B profile")
    refs = R.refs_of(F.decode(data))
    return {"id": R.message_id(data, 8).hex(), "hex": data.hex(),
            "refs": [{"rel": r.rel, "id": r.id.hex(),
                      "range": list(r.target.a) if r.target else None} for r in refs]}


def build(req):
    kind = req["kind"]
    if kind == "fetch":
        request = encode_fetch(Fetch((wire_id(req["target"]),), src=1))
        return {"hex": request.hex(), "size": len(request)}
    chunks, refs = [], []
    if kind in ("root", "snapshot", "clear"):
        chunks.append(F.Chunk("H", w=640, h=360, bg=2))
        if kind != "root":
            refs.append(R.Ref("root", wire_id(req["board"])))
            refs.extend(R.Ref("quote", wire_id(value)) for value in req.get("sources", []))
    elif kind == "turn":
        refs = [R.Ref("annotate", wire_id(req["board"])), R.Ref("reply", wire_id(req["prev"]))]
        for hide in req.get("hides", []):
            if req.get("experimental") is not True:
                raise ValueError("Enable the proposed hide experiment first")
            first, count = hide["range"]
            if not (0 <= first < 256 and 1 <= count <= 256 - first):
                raise ValueError("Invalid ops selector")
            refs.append(R.Ref(HIDE, wire_id(hide["id"]), target=R.sel_ops(first, count)))
    else:
        raise ValueError("Unknown board object")
    if refs:
        chunks.append(R.ref_chunk(refs))
    groups = req.get("groups", [])
    if sum(map(len, groups)) > 256:
        raise ValueError("Drawing op cap exceeded")
    for ops in groups:
        if not all(isinstance(op, list) and op and op[0] in DRAW | STYLE for op in ops):
            raise ValueError("Board prototype accepts vector marks and notes only")
        if ops:
            expanded = []
            for op in ops:
                if op[0] == "POLYLINE" and (not expanded or expanded[-1][0] != "MOVE"):
                    expanded.append(["MOVE", op[1][0]])
                    op = ["POLYLINE", op[1][1:]]
                expanded.append(op)
            chunks.append(F.Chunk("D", ops=expanded))
    if kind == "turn" and not groups and not req.get("hides"):
        raise ValueError("Empty turn")
    return receipt(chunks)


def mark(kind, x, y, note="Crossing open"):
    if kind == "Arrow":
        return ["POLYLINE", [[x-70,y+30],[x,y],[x-22,y-5],[x,y],[x-8,y+22]]]
    if kind == "Circle":
        return ["CIRCLE", [x,y], 27]
    if kind == "Note":
        return ["TEXT", [x,y], note]
    if kind == "Rectangle":
        return ["RECT", [x,y], 94, 42]
    return ["POLYLINE", [[x,y],[x+42,y-20],[x+88,y+10],[x+150,y-15]]]


def scenario(net):
    rows = []
    def add(obj, author, label):
        rows.append(dict(obj, author=author, label=label, received=1796544000000 + len(rows)*23000))
        return obj["id"]
    root = add(build({"kind":"root"}), ROSTER[0 if net else 1], "Blank board")
    def turn(author, label, parent, ops=None, target=None):
        hides = [{"id":target,"range":[0,1]}] if target else []
        return add(build(dict(kind="turn", board=root, prev=parent, groups=[ops] if ops else [],
                              hides=hides, experimental=True)), author, label)
    a = turn("K2XYZ","Arrow",root,[mark("Arrow",220,135)])
    c = turn("WA4XAB","Circle",a,[mark("Circle",286,126)])
    n = turn("KA0XTT" if net else "K2XYZ","Note",a if net else c,[mark("Note",128,88,"Crossing open")])
    r = turn("W1QTH" if net else "WA4XAB","Rectangle",a if net else n,[mark("Rectangle",360,193)])
    if net:
        route = turn("K2XYZ","Route",c,[mark("Route",155,254)])
        own = turn("WA4XAB","Author hide",route,target=c)
        mod = turn("W1AW","NCS hide",own,target=r)
        denied = turn("W1QTH","Requested hide",mod,target=n)
        turn("W1AW","NCS un-hide",denied,target=mod)
    return rows


def study_bundle():
    """Three drawable marks with naturally shared pen coordinates and style."""
    arrow = ["POLYLINE", [[98,225],[114,225],[135,222],[156,216],[178,206],[198,198],
                          [218,188],[238,181],[245,180],[239,172],[268,174],[253,196],
                          [251,187],[236,190],[217,197],[198,207],[177,217],[156,227],
                          [133,233],[98,225]]]
    circle = [["WIDTH",4],["STROKE",1],["CIRCLE",[110,216],27]]
    note = ["TEXT",[42,271],"Meet at footbridge A"]
    return [arrow, *circle, note]
