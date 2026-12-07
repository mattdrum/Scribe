// Collect snap targets (segments, circles, points) from a document's top-level objects.
import { boxes, resolve, span, findMap } from "./model.js";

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
  const all = boxes(doc);
  for (const [id, box] of all) {
    if (id.includes(".b") || skip.has(id)) continue;
    const ops = sliceOf(doc, id);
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
      } else if (n === "GEOMARK") {
        // A map pin's anchor is its tip: the symbol is drawn with its point at the projected lat/lon.
        const map = findMap(doc);
        const at = map ? pinPoint(map, n, op) : null;
        out.push({ id, kind: "pin", pts: [at || [box.x + box.w / 2, box.y + box.h]] });
      }
    }
    if (axisAligned) {
      const { x, y, w, h } = box;
      out.push({ id, kind: "box", pts: [[x, y], [x + w, y], [x + w, y + h], [x, y + h]], centre: [round(x + w / 2), round(y + h / 2)] });
    }
  }
  return out;
}

// Inverse of lonLat(): page position of a GEOMARK's lat/lon on its map.
function pinPoint(map, _n, op) {
  const lat = op[1] / 1e5, lon = op[2] / 1e5;
  const ox = map[1][0], oy = map[1][1], w = map[2], h = map[3];
  const la0 = map[4] / 1e5, lo0 = map[5] / 1e5, la1 = map[6] / 1e5, lo1 = map[7] / 1e5;
  if (lo1 === lo0 || la0 === la1) return null;
  return [round(ox + ((lon - lo0) / (lo1 - lo0)) * w), round(oy + ((la0 - lat) / (la0 - la1)) * h)];
}
