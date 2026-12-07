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
    ["FONT · font", [["FONT", 1]]], ["TSIZE · text size", [["TSIZE", 18]]], ["TALIGN · text alignment", [["TALIGN", 1]]], ["TCOLOR · text colour", [["TCOLOR", 13]]],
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
  ]],
];
export function findTemplate(label) {
  for (const [, rows] of OP_GROUPS) for (const [name, ops] of rows) if (name === label) return JSON.parse(JSON.stringify(ops));
  return null;
}
