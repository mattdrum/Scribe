// Every V1 drawing command, grouped for the "Any command" inserter. Each entry
// is [label, ops template]. Templates are ordinary V1 commands in the decoder's
// JSON shape; nothing here adds to the wire format. Path segments come wrapped
// in P_MOVE … P_END, OBJ in OBJ … OBJ_END, so every insert is a complete figure.
const P = (seg, end = 2) => [["P_MOVE", [0, 0]], seg, ["P_END", end]];
export const OP_GROUPS = [
  ["Paint and text style", [
    ["FILL · fill colour", [["FILL", 5]]], ["STROKE · stroke colour", [["STROKE", 1]]], ["WIDTH · stroke width", [["WIDTH", 2]]],
    ["DASH · dash pattern", [["DASH", [6, 3]]]], ["DASHOFF · dash offset", [["DASHOFF", 2]]], ["CAPJOIN · caps and joins", [["CAPJOIN", 5]]],
    ["ALPHA · opacity", [["ALPHA", 128]]], ["MARKERS · line-end markers", [["MARKERS", 1, 3, 6]]], ["SHIFT · coarse chain grid", [["SHIFT", 1]]],
    ["FONT · font", [["FONT", 0]]], ["TSIZE · text size", [["TSIZE", 18]]], ["TALIGN · text alignment", [["TALIGN", 1]]], ["TCOLOR · text colour", [["TCOLOR", 13]]],
  ]],
  ["Colours, gradients and patterns", [
    ["COLOR · define palette slot", [["COLOR", 48, 255, 128, 0]]], ["COLORA · palette slot with alpha", [["COLORA", 49, 0, 128, 255, 128]]],
    ["LINGRAD · linear gradient", [["LINGRAD", 50, -20, 0, 20, 0, [[0, 5], [255, 13]]]]],
    ["RADGRAD · radial gradient", [["RADGRAD", 51, 0, 0, 20, [[0, 7], [255, 13]]]]],
    ["HATCH · hatch fill", [["HATCH", 52, 4, 4, 1, 1, 2]]],
    ["PATTERN · tiled pattern", [["PATTERN", 53, 8, 8, [["FILL", 13], ["RECT", [0, 0], 4, 4]]]]],
  ]],
  ["Shapes", [
    ["LINE · line", [["MOVE", [-20, 0]], ["LINE", [20, 0]]]], ["POLYLINE · open polyline", [["POLYLINE", [[-20, 10], [0, -10], [20, 10]]]]],
    ["POLYGON · closed polygon", [["POLYGON", [[-20, 16], [0, -16], [20, 16]]]]], ["RECT · rectangle", [["RECT", [-20, -16], 40, 30]]],
    ["RRECT · rounded rectangle", [["RRECT", [-20, -16], 40, 30, 6]]], ["CIRCLE · circle", [["CIRCLE", [0, 0], 18]]],
    ["ELLIPSE · ellipse", [["ELLIPSE", [0, 0], 26, 14]]], ["ARC · arc", [["ARC", [0, 0], 18, 0, 256]]], ["PIE · pie wedge", [["PIE", [0, 0], 18, 0, 256]]],
    ["CLIPRECT · rectangular clip + shape", [["CLIPRECT", [-16, -16], 30, 30], ["CIRCLE", [0, 0], 22]]],
  ]],
  ["Paths and curves", [
    ["P_LINE · path line", P(["P_LINE", [30, 0]])], ["P_LINES · path lines", P(["P_LINES", [[16, -10], [30, 0]]])],
    ["P_CUBIC · cubic Bézier", P(["P_CUBIC", [[10, -20], [20, 20], [30, 0]]])], ["P_CUBICS · cubic chain", P(["P_CUBICS", [[[10, -20], [20, 20], [30, 0]], [[40, -20], [50, 20], [60, 0]]]])],
    ["P_SCUBIC · smooth cubic", P(["P_SCUBIC", [[20, 20], [30, 0]]])], ["P_SCUBICS · smooth cubic chain", P(["P_SCUBICS", [[[20, 20], [30, 0]], [[50, -20], [60, 0]]]])],
    ["P_QUAD · quadratic", P(["P_QUAD", [[16, -20], [30, 0]]])], ["P_QUADS · quadratic chain", P(["P_QUADS", [[[16, -20], [30, 0]], [[44, 20], [60, 0]]]])],
    ["P_TQUAD · smooth quadratic", P(["P_TQUAD", [30, 0]])], ["P_TQUADS · smooth quadratic chain", P(["P_TQUADS", [[30, 0], [60, 0]]])],
    ["P_CATMULL · Catmull-Rom spline", P(["P_CATMULL", [[10, -10], [20, 10], [30, 0]]])], ["P_CATMULL_CL · closed Catmull-Rom", P(["P_CATMULL_CL", [[20, -20], [30, 10], [0, 16]]], 3)],
    ["P_BSPLINE · B-spline", P(["P_BSPLINE", [[10, -10], [20, 10], [30, 0]]])], ["P_BSPLINE_CL · closed B-spline", P(["P_BSPLINE_CL", [[20, -20], [30, 10], [0, 16]]], 3)],
    ["P_CLOSE · closed filled path", [["P_MOVE", [0, 0]], ["P_LINES", [[30, 0], [16, -24]]], ["P_CLOSE"], ["P_END", 3]]],
    ["CLIP · clip to a path", [["P_MOVE", [-16, -16]], ["P_LINES", [[16, -16], [0, 16]]], ["P_CLOSE"], ["CLIP", 0], ["RECT", [-20, -20], 40, 40]]],
    ["TEXTPATH · text along a path", [["P_MOVE", [-40, 10]], ["P_QUAD", [[0, -30], [40, 10]]], ["TEXTPATH", 1, 0, "W1AW"]]],
  ]],
  ["Text, data and codes", [
    ["TEXT · text", [["TEXT", [0, 0], "73"]]], ["FIELD · template field slot", [["FIELD", [0, 0], 0]]],
    ["TABLE · table", [["TABLE", [-40, -12], [1, [40, 40], 12, [["Call", "RST"], ["W1AW", "59"]]]]]],
    ["QR · QR code", [["QR", [-20, -20], 2, 1, "W1AW"]]], ["LINK · hot region", [["RECT", [-20, -10], 40, 20], ["LINK", [-20, -10], 40, 20, 0, "https://github.com/mattdrum/Scribe"]]],
  ]],
  ["Structure, transforms and repeats", [
    ["TRANSLATE · move origin", [["TRANSLATE", 10, 0]]], ["SCALE · scale (256 = 1×)", [["SCALE", 384, 384]]], ["ROTATE · rotate (1/1024 turn)", [["ROTATE", 128]]],
    ["MATRIX · affine matrix", [["MATRIX", 256, 0, 64, 256, 0, 0]]],
    ["REPEAT · repeated copies", [["REPEAT", 4, 14, 0, 0, [["CIRCLE", [0, 0], 5]]]]],
    ["OBJ · animatable object", [["OBJ", 1, [0, 0]], ["CIRCLE", [0, 0], 10], ["OBJ_END"]]],
    ["NOP · no operation", [["NOP"]]],
    ["PUSH · group", [["PUSH"], ["CIRCLE", [0, 0], 10], ["POP"]]],
    ["USE · library symbol", [["USE", 128, [0, 0], 16]]],
    ["IMAGE · image placeholder", [["IMAGE", [0, 0], 8, 8, 1, {"$hex": "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63fccfc0500f000485018084a98c210000000049454e44ae426082"}]]],
    ["CHART · chart", [["CHART", [-90, -55], 180, 110, 1, 16]]],
    ["MAPVIEW · map frame", [["MAPVIEW", [0, 0], 160, 100, 4175000, -7280000, 4165000, -7265000, 0, 0]]],
    ["GEOMARK · map marker", [["GEOMARK", 4169700, -7272300, 512, "W1AW"]]],
    ["GEOPATH · map path", [["GEOPATH", 0, [0, [[4169700, -7272300], [4170000, -7272000]]]]]],
  ]],
];
export function findTemplate(label) {
  return findEntry(label)?.ops ?? null;
}
// Returns { ops, chunk } for a label; chunk is "D" for the drawing list.
export function findEntry(label) {
  for (const [, rows] of [...OP_GROUPS, ...MORE_GROUPS]) for (const [name, ops, chunk = "D"] of rows) if (name === label) return { ops: JSON.parse(JSON.stringify(ops)), chunk };
  return null;
}

// Commands that live outside the main drawing list, harvested from the shipped
// examples so each template is a known-good V1 shape. The third field names the
// chunk the command goes into; drawing-chunk commands without it are wrapped in
// an object group like every other insert.
export const MORE_GROUPS = [
  ["Maps (overlay commands)", [
    ["MOPT \u00b7 map options", [["MOPT", 0, 0, 0]]],
    ["MWPT \u00b7 map waypoint", [["MWPT", 0, 1, 16]]],
    ["MROUTE \u00b7 map route", [["MROUTE", 1, 4]]],
    ["MTRACK \u00b7 map track", [["MTRACK", 1, 7]]],
    ["MAREA \u00b7 map area", [["MAREA", 1, 3, 0, 0]]],
    ["MRINGS \u00b7 range rings", [["MRINGS", 3620500, -8266000, 5, 1, 0, 0]]],
    ["MLINE \u00b7 map line", [["MLINE", 3623100, -8270000, 3620900, -8266400, 16, ""]]],
    ["MRAY \u00b7 map bearing ray", [["MRAY", 3635000, -8255000, 2200, 25, 0, 21, "favored"]]],
    ["MGRID \u00b7 map grid", [["MGRID", 1, 2, 5]]],
    ["MSCALE \u00b7 scale bar", [["MSCALE", 0, 0]]],
    ["MNORTH \u00b7 north arrow", [["MNORTH", 3, 26]]],
    ["MLEGEND \u00b7 map legend", [["MLEGEND", 0, [[3, 25, "EOC"], [3, 16, "Hospital"], [3, 22, "Shelter"], [3, 18, "Fire"]]]]],
    ["MTEXT \u00b7 map label", [["MTEXT", 3720000, -8520000, 0, "COLD FRONT"]]],
    ["MDECL \u00b7 declination", [["MDECL", 1, 64, 7, 542]]],
    ["MCOORD \u00b7 map coordinate readout", [["MCOORD", 0, 0, 1, 0, "lat/lon"]]],
    ["MLAYER \u00b7 map layer", [["MLAYER", 1, 0, 0]]],
    ["GROUNDTRACK \u00b7 satellite ground track", [["GROUNDTRACK", 25544, 29934918, 90, 60]]],
  ]],
  ["3D models", [
    ["M3_LATHE \u00b7 3D lathe solid", [["M3_LATHE", 1, 8, 3, 18, [[2, 0], [2, 478]]]]],
    ["M3_EXTRUDE \u00b7 3D extrusion", [["M3_EXTRUDE", 2, 32, 0, 22, [[-26, 16], [0, 30], [26, 16]]]]],
    ["M3_MESH \u00b7 3D mesh", [["M3_MESH", 9, 0, [[0, 0, 0], [40, 0, 0], [0, 40, 0], [0, 0, 40]], [[0, 1, 2], [0, 1, 3], [0, 2, 3]]]]],
    ["M3_WIRE \u00b7 3D wire", [["M3_WIRE", 10, 18, 5, [[[0, 0, 0], [355, -355, 0]]]]]],
    ["M3_PLACE \u00b7 3D placement", [["M3_PLACE", 3, 1, 0, 0, 0, 0, 0, 0, 256, 0, 0]]],
    ["M3_REPEAT \u00b7 3D repeat", [["M3_REPEAT", 31, 30, 4, 0, 1920, 0, 0, 0, 0, 0]]],
    ["M3_CAMERA \u00b7 3D camera", [["M3_CAMERA", 0, 0, 0, 0]]],
    ["M3_LIGHT \u00b7 3D light", [["M3_LIGHT", -85, 114, 89]]],
    ["M3_DRAW \u00b7 draw 3D model", [["M3_DRAW", 10, [300, 262], 6, 3]]],
  ]],
  ["Layers, symbols and schematics", [
    ["LAYER \u00b7 layer", [["LAYER", 1, 0, "Background"]]],
    ["SYMDEF \u00b7 define symbol", [["SYMDEF", 1024, [["CIRCLE", [0, 0], 8]]]]],
    ["SCHEM \u00b7 packed schematic", [["SCHEM", {"$hex": "106006861913036c10200c000448461111000c6108000f080200041e100d03000c1007000402000e03000c1500"}]]],
  ]],
  ["Animation (A chunk)", [
    ["TIMELINE \u00b7 animation timeline", [["TIMELINE", 400, 8, 1]], "A"],
    ["TRACK \u00b7 animation track", [["TRACK", 1, 5, 1, [[0, 1], [0, 1]]]], "A"],
  ]],
  ["Audio and CW (u chunk)", [
    ["TEMPO \u00b7 tempo", [["TEMPO", 160]], "u"],
    ["TPQ \u00b7 ticks per quarter", [["TPQ", 96]], "u"],
    ["PROGRAM \u00b7 instrument", [["PROGRAM", 0, 9]], "u"],
    ["NOTES \u00b7 note run", [["NOTES", 1, [[68, 53, 90, 7], [8, 48, 80, 7], [8, 48, 90, 7], [8, 55, 80, 7], [8, 43, 90, 7], [8, 50, 80, 7], [8, 43, 90, 7], [8, 50, 80, 7]]]], "u"],
    ["CW \u00b7 Morse code", [["CW", 0, 18, 700, 180, "W1AW"]], "u"],
    ["TONE \u00b7 tone", [["TONE", 800, 200, 0, 0, 0]], "u"],
    ["CHIRP \u00b7 frequency sweep", [["CHIRP", 0, 300, 1500, 3, 90]], "u"],
    ["WAIT \u00b7 rest", [["WAIT", 100]], "u"],
    ["START \u00b7 start time", [["START", 0]], "u"],
    ["START_KEY \u00b7 start on key", [["START_KEY", 1, 3, 0]], "u"],
    ["VOLUME \u00b7 volume", [["VOLUME", 200]], "u"],
    ["PATDEF \u00b7 pattern definition", [["PATDEF", 2, 1, [[0, 48, 90, 7], [8, 55, 80, 7]]]], "u"],
    ["PLAY \u00b7 play pattern", [["PLAY", 4, 1, 8, 16]], "u"],
  ]],
  ["Data records (r chunk)", [
    ["META \u00b7 card details", [["META", [[1, "Observing log"], [3, "W1AW"], [4, 29409120], [9, "CC0"], [11, "en"], [13, "scribe gallery"], [7, "Visual notes from Newington."]]]], "r"],
    ["GEO \u00b7 geographic point", [["GEO", 1, 4169700, -7272300, []]], "r"],
    ["GRID \u00b7 grid locator", [["GRID", 5983433, 6]], "r"],
    ["APRS \u00b7 APRS position", [["APRS", 4169700, -7272300, 47, 95, [[7, "W1AW FN31pr"], [8, 315], [10, 25], [12, 35], [14, 44], [27, "W1AW"]]]], "r"],
    ["VCARD \u00b7 contact card", [["VCARD", [[1, "Alex"], [19, "W1AW"], [15, "Newington, CT"], [20, 47655950], [17, "QRZ"]]]], "r"],
    ["QSO \u00b7 contact log entry", [["QSO", [[1, "K2XYZ"], [2, 20789], [4, 881], [6, 7074000], [8, 8], [13, "FN31pr"], [15, "-04"], [16, 82564], [27, "W1AW"], [29, "W1AW"], [22, 5]]]], "r"],
    ["SCHED \u00b7 schedule", [["SCHED", 1, 29937300, [[[0, 0], [2, 60], [4, 3925000], [6, 3], [9, "ARES"], [13, "Newington"], [10, 10080]], [[0, 90], [2, 30], [4, 146520000], [6, 5], [9, "simplex"]], [[0, 180], [2, 45], [4, 14074000], [6, 8], [9, "casual"]]]]], "r"],
    ["DATASET \u00b7 data series", [["DATASET", 1, [[1, "seeing 1-5"], [10, 0], [6, 2], [8, 1]], [["see", [3, 4, 3]]]]], "r"],
    ["ORBIT \u00b7 orbit elements", [["ORBIT", 25544, 26, 33551782528, 516416, 2474627, 6703, 1305360, 3250288, 1550377579, 48761, 16717, 0, 0, 30270, -3, 999, "98067A", "ISS (ZARYA)"]], "r"],
    ["WPT \u00b7 waypoint", [["WPT", 1, 4169700, -7272300, null, null, 25, "EOC", ""]], "r"],
    ["ROUTE \u00b7 route", [["ROUTE", 1, "Exercise route", 0, [["w", 2], ["w", 3], ["w", 4]]]], "r"],
    ["GTRACK \u00b7 GPS track", [["GTRACK", 1, "hike", 3, [[[4169000, -7272300, 4815, 1788256800], [4169100, -7272200, 4842, 1788256890]]]]], "r"],
    ["AREA \u00b7 area polygon", [["AREA", 1, "sector", 0, [[[4172000, -7275000], [4172000, -7265000], [4166000, -7265000], [4166000, -7275000]]]]], "r"],
  ]],
];
