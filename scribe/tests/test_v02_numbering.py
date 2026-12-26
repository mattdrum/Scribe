import csv
import json
from pathlib import Path
import subprocess

import pytest

from scribe import format as F, v02_tables as tables


ROOT = Path(__file__).resolve().parents[2]
with (ROOT / "spec/v02/opcode-crossref-alpha-to-0.2.csv").open(newline="") as file:
    CROSSREF = list(csv.DictReader(file))

# Canonical operands from app/core/tests/v02_numbering.rs, keyed by opcode name.
OPS = {op[0]: op for op in json.loads(r"""[
    ["NOP"],
    ["END"],
    ["REQLIB",1,1,{"$hex":"01020304"}],
    ["LAYER",1,1,"test"],
    ["XOP",1,{"$hex":"010203"}],
    ["XOPM",1,{"$hex":"010203"}],
    ["FILL",1],
    ["STROKE",1],
    ["WIDTH",1],
    ["FONT",1],
    ["TSIZE",1],
    ["TALIGN",1],
    ["TCOLOR",1],
    ["CAPJOIN",1],
    ["DASH",[2,3]],
    ["SHIFT",1],
    ["ALPHA",1],
    ["MARKERS",1,1,1],
    ["DASHOFF",1],
    ["COLOR",1,1,1,1],
    ["COLORA",1,1,1,1,1],
    ["LINGRAD",1,1,1,1,1,[[0,1],[255,2]]],
    ["RADGRAD",1,1,1,1,[[0,1],[255,2]]],
    ["HATCH",1,1,1,1,1,1],
    ["PATTERN",1,1,1,[["TSIZE",2],["USE",300,[1,2],0]]],
    ["MOVE",[3,4]],
    ["LINE",[3,4]],
    ["POLYLINE",[[1,2],[3,4]]],
    ["POLYGON",[[1,2],[3,4]]],
    ["RECT",[3,4],1,1],
    ["RRECT",[3,4],1,1,1],
    ["CIRCLE",[3,4],1],
    ["ELLIPSE",[3,4],1,1],
    ["ARC",[3,4],1,1,1],
    ["PIE",[3,4],1,1,1],
    ["CLIP",1],
    ["CLIPRECT",[3,4],1,1],
    ["P_MOVE",[3,4]],
    ["P_LINE",[3,4]],
    ["P_LINES",[[1,2],[3,4]]],
    ["P_CUBIC",[[1,2],[3,4],[5,6]]],
    ["P_CUBICS",[[[1,2],[3,4],[5,6]]]],
    ["P_SCUBIC",[[1,2],[3,4]]],
    ["P_SCUBICS",[[[1,2],[3,4]]]],
    ["P_QUAD",[[1,2],[3,4]]],
    ["P_QUADS",[[[1,2],[3,4]]]],
    ["P_TQUAD",[3,4]],
    ["P_TQUADS",[[1,2],[3,4]]],
    ["P_CATMULL",[[1,2],[3,4]]],
    ["P_CATMULL_CL",[[1,2],[3,4]]],
    ["P_BSPLINE",[[1,2],[3,4]]],
    ["P_BSPLINE_CL",[[1,2],[3,4]]],
    ["P_CLOSE"],
    ["P_END",1],
    ["TEXT",[3,4],"test"],
    ["FIELD",[3,4],1],
    ["TABLE",[3,4],[0,[5],2,[["cell"]]]],
    ["TEXTPATH",1,1,"test"],
    ["QR",[3,4],1,1,"test"],
    ["CHART",[3,4],1,1,1,1],
    ["MAPVIEW",[3,4],1,1,1,1,1,1,1,1],
    ["GEOPATH",1,[0,[[1,2],[3,4]]]],
    ["GEOMARK",1,1,1,"test"],
    ["GROUNDTRACK",1,1,1,1],
    ["SCHEM",{"$hex":"00000100000000"}],
    ["PUSH"],
    ["POP"],
    ["TRANSLATE",1,1],
    ["SCALE",1,1],
    ["ROTATE",1],
    ["MATRIX",1,1,1,1,1,1],
    ["SYMDEF",1,[["TSIZE",2],["USE",300,[1,2],0]]],
    ["USE",1,[3,4],1],
    ["REPEAT",1,1,1,1,[["TSIZE",2],["USE",300,[1,2],0]]],
    ["OBJ",1,[3,4]],
    ["OBJ_END"],
    ["TIMELINE",1,1,1],
    ["TRACK",1,1,1,[[1,2]]],
    ["MORPH",1,1,[[1,2,3,4]]],
    ["PMORPH",1,0,[2,3]],
    ["TEMPO",1],
    ["TPQ",1],
    ["PROGRAM",1,1],
    ["NOTES",1,[[0,60,100,1]]],
    ["CW",1,1,1,1,"test"],
    ["TONE",1,1,1,1,1],
    ["CHIRP",1,1,1,1,1],
    ["WAIT",1],
    ["START",1],
    ["START_KEY",1,1,1],
    ["VOLUME",1],
    ["PATDEF",1,1,[[0,60,100,1]]],
    ["PLAY",1,1,1,1],
    ["META",[[1,"test"],[2,-1]]],
    ["GEO",1,1,1,[[1,"test"],[2,-1]]],
    ["GRID",1,1],
    ["APRS",1,1,1,1,[[1,"test"],[2,-1]]],
    ["VCARD",[[1,"test"],[2,-1]]],
    ["QSO",[[1,"test"],[2,-1]]],
    ["SCHED",1,1,[[[1,"row"]]]],
    ["DATASET",1,[[1,"test"],[2,-1]],[["series",[1,2]]]],
    ["ORBIT",1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,"test","test"],
    ["HASH",1,1,{"$hex":"010203"}],
    ["SIG",1,"test",{"$hex":"010203"},{"$hex":"010203"}],
    ["WPT",1,2,3,null,null,4,"wpt",""],
    ["ROUTE",1,"route",0,[]],
    ["GTRACK",1,"track",0,[]],
    ["AREA",1,"area",0,[]],
    ["MOPT",0,1,0],
    ["MWPT",1,1,1],
    ["MROUTE",1,1],
    ["MTRACK",1,1],
    ["MAREA",1,1,1,1],
    ["MRINGS",3,4,1,1,1,1],
    ["MLINE",3,4,1,1,1,"test"],
    ["MRAY",3,4,1,1,1,1,"test"],
    ["MGRID",1,1,1],
    ["MSCALE",1,1],
    ["MNORTH",1,1],
    ["MLEGEND",0,[[1,2,"legend"]]],
    ["MCOORD",3,4,1,1,"test"],
    ["MTEXT",3,4,1,"test"],
    ["MDECL",0,1,0],
    ["MLAYER",0,0,1],
    ["M3_LATHE",1,1,1,1,[[1,2],[3,4]]],
    ["M3_EXTRUDE",1,1,1,1,[[1,2],[3,4]]],
    ["M3_MESH",1,1,[[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]]],
    ["M3_WIRE",1,1,1,[[[1,2,3]]]],
    ["M3_PLACE",1,1,1,1,1,1,1,1,1,1,1],
    ["M3_REPEAT",1,1,1,1,1,1,1,1,1,1],
    ["M3_CAMERA",1,1,1,1],
    ["M3_LIGHT",1,1,1],
    ["M3_DRAW",1,[3,4],1,1],
    ["LINK",[3,4],1,1,1,"test"],
    ["IMAGE",[3,4],1,1,1,{"$hex":"010203"}],
    ["PRIV_F0",{"$hex":"010203"}],
    ["PRIV_F1",{"$hex":"010203"}],
    ["PRIV_F2",{"$hex":"010203"}],
    ["PRIV_F3",{"$hex":"010203"}],
    ["PRIV_F4",{"$hex":"010203"}],
    ["PRIV_F5",{"$hex":"010203"}],
    ["PRIV_F6",{"$hex":"010203"}],
    ["PRIV_F7",{"$hex":"010203"}],
    ["PRIV_F8",{"$hex":"010203"}],
    ["PRIV_F9",{"$hex":"010203"}],
    ["PRIV_FA",{"$hex":"010203"}],
    ["PRIV_FB",{"$hex":"010203"}],
    ["PRIV_FC",{"$hex":"010203"}],
    ["PRIV_FD",{"$hex":"010203"}],
    ["PRIV_FE",{"$hex":"010203"}],
    ["PRIV_FF",{"$hex":"010203"}]
]""")}


def operand(value):
    if isinstance(value, dict):
        return bytes.fromhex(value["$hex"])
    if isinstance(value, list):
        return [operand(item) for item in value]
    return value


def json_ir(value):
    if isinstance(value, bytes):
        return {"$hex": value.hex()}
    if isinstance(value, (list, tuple)):
        return [json_ir(item) for item in value]
    return value


def drawing(ops, grammar=2):
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = grammar
    doc.caps = 0
    return F.encode(doc)


def drawing_payload(wire, header):
    assert wire.startswith(header)
    reader = F.R(wire, pos=len(header))
    assert reader.u8() == ord("D")
    return reader.raw(reader.u())


@pytest.mark.parametrize("row", CROSSREF, ids=lambda row: row["name"])
def test_opcode_numbering(row):
    name = row["name"]
    ops = [operand(OPS[name])]
    alpha = drawing(ops, grammar=1)
    assert drawing_payload(alpha, b"\x01\x00\x01")[1] == int(row["alpha_code"], 16)
    wire = drawing(ops)
    assert drawing_payload(wire, b"\x02\x00")[0] == int(row["v02_code"], 16)
    decoded = F.decode(wire, policy="best-effort")
    assert json_ir(decoded[0].ops) == [OPS[name]]
    assert F.encode(decoded) == wire


def test_unknown_opcode_rules():
    # The skippable body contains bytes that would otherwise be interpreted as opcodes.
    wire = b"\x02\x00" + F._frame("D", bytes.fromhex("d202066a01"))
    doc = F.decode(wire)
    assert doc[0].ops == [("END",)]
    assert doc.warnings == ("Skipped 1 unknown op(s) (0xd2) from a newer core version.",)

    reserved = b"\x02\x00" + F._frame("D", bytes.fromhex("0600"))
    for policy in ("reject", "best-effort"):
        with pytest.raises(F.ScribeReject, match=r"^unknown opcode 0x06 at 0 \(reserved; stream invalid\)$"):
            F.decode(reserved, policy=policy)

    future = b"\x03\x00\x01" + F._frame("D", bytes.fromhex("00060200011405"))
    doc = F.decode(future)
    assert doc[0].ops == [("TSIZE", 5)]
    assert "Skipped 1 unknown op(s) (0x06)" in doc.warnings[1]


@pytest.mark.parametrize("legacy,global_id", [
    next(iter(tables.GLOBAL_OF_LEGACY.items())),
    (300, 16684), (5, 5), (700, 700), (2**64 - 1, 2**64 - 1),
])
def test_use_ids(legacy, global_id):
    ops = [("USE", legacy, (0, 0), 1)]
    wire = drawing(ops)
    reader = F.R(drawing_payload(wire, b"\x02\x00"))
    assert reader.u8() == 0x59
    assert reader.u() == global_id
    decoded = F.decode(wire)
    assert decoded[0].ops == ops
    assert F.encode(decoded) == wire


def test_nested_numbering():
    body = [("USE", 300, (0, 0), 1)]
    ops = [("SYMDEF", 5, body), ("REPEAT", 1, 0, 0, 0, body), ("PATTERN", 2, 3, 4, body)]
    wire = drawing(ops)
    payload = drawing_payload(wire, b"\x02\x00")
    # The Rust nested fixture asserts these seven wire bytes at each use site.
    assert payload.count(bytes.fromhex("59ac8201000001")) == 3
    decoded = F.decode(wire)
    assert decoded[0].ops == ops
    assert F.encode(decoded) == wire


def test_numbering_tables_are_inverse():
    assert len(CROSSREF) == len(OPS) == len(tables.V02_OF_ALPHA) == len(tables.ALPHA_OF_V02) == 151
    assert {v: k for k, v in tables.V02_OF_ALPHA.items()} == tables.ALPHA_OF_V02
    assert {v: k for k, v in tables.GLOBAL_OF_LEGACY.items()} == tables.LEGACY_OF_GLOBAL
    assert len(tables.GLOBAL_OF_LEGACY) == len(tables.LEGACY_OF_GLOBAL)


def test_generated_tables_are_current():
    subprocess.run(["python3", "tools/gen_v02_tables.py", "--check"], cwd=ROOT, check=True)
