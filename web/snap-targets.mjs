// Collect snap targets (segments, circles, points) from a document's top-level objects.
import { boxes, resolve, span } from "./model.js";
import { E5, project } from "./map-addons.mjs";

const round = v => Math.round(v * 1000) / 1000;

function sliceOf(doc, id) {
  const hit = resolve(doc, id);
  if (!hit) return [];
  if (hit.op[0] !== "PUSH") return [hit.op];
  const [a, b] = span(hit.list, hit.index);
  return hit.list.slice(a, b);
}

// Returns [{ id, kind: "line"|"polyline"|"box"|"ellipse"|"circle"|"point", pts, circle }]
export function snapGeometry(doc, { skip = new Set() } = {}) {
  const out = [];
  // Reuse the measurement pass so every pin inherits the same scoped map
  // and transforms as its label without a second scan for each pin.
  const pins = [];
  const all = boxes(doc, null, (path, map, op, toPage) => {
    const id = path.split(".b")[0];
    if (skip.has(id)) return;
    const pt = toPage(project(map, op[1] / E5, op[2] / E5));
    if (pt.every(Number.isFinite)) pins.push({ id, kind: "pin", pts: [pt.map(round)] });
  });
  for (const [id, box] of all) {
    if (id.includes(".b") || skip.has(id)) continue;
    const ops = sliceOf(doc, id);
    // Map pins snap by their tip, not by the corners of their marker-and-label box.
    const draws = ops.filter(op => !["PUSH", "POP", "TRANSLATE", "ROTATE", "SCALE", "MATRIX", "OBJ"].includes(op[0]) && !/^(TSIZE|TALIGN|TCOLOR|FONT|WIDTH|STROKE|FILL|LBOX|XOP)$/.test(op[0]));
    if (draws.length && draws.every(op => op[0] === "GEOMARK")) continue;
    const tr = ops.find(op => op[0] === "TRANSLATE");
    const ox = tr ? tr[1] : 0, oy = tr ? tr[2] : 0;
    const rot = ops.find(op => op[0] === "ROTATE");
    const axisAligned = !rot || !rot[1];
    let pen = [0, 0];
    for (const op of ops) {
      const n = op[0];
      if (n === "MOVE" && Array.isArray(op[1])) { pen = op[1]; continue; }
      if (n === "LINE" && axisAligned) {
        out.push({ id, kind: "line", pts: [[ox + pen[0], oy + pen[1]], [ox + op[1][0], oy + op[1][1]]] });
        pen = op[1];
        continue;
      } else if ((n === "POLYLINE" || n === "POLYGON") && axisAligned) {
        const pts = op[1].map(([x, y]) => [ox + x, oy + y]);
        if (n === "POLYGON" && pts.length > 2) pts.push(pts[0]);
        out.push({ id, kind: "polyline", pts });
      } else if ((n === "CIRCLE") && axisAligned) {
        out.push({ id, kind: "circle", circle: { c: [ox + op[1][0], oy + op[1][1]], r: op[2] } });
      } else if (n === "ELLIPSE" && axisAligned && op[2] === op[3]) {
        out.push({ id, kind: "circle", circle: { c: [ox + op[1][0], oy + op[1][1]], r: op[2] } });
      }
    }
    if (axisAligned) {
      const { x, y, w, h } = box;
      out.push({ id, kind: "box", pts: [[x, y], [x + w, y], [x + w, y + h], [x, y + h]], centre: [round(x + w / 2), round(y + h / 2)] });
    }
  }
  return out.concat(pins);
}
