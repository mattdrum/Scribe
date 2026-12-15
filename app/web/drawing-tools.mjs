// Editor tools for MATRIX (mirror, skew), CLIP (clip to shape), REPEAT (pattern) and LAYER.
import { resolve, span, drawingPages, boxes } from "./editor-model.mjs";

const clone = v => JSON.parse(JSON.stringify(v));
const topLevel = id => /^c\d+\.o\d+$/.test(id);

// Top-level selected objects of one drawing, in drawing order.
function targets(doc, ids) {
  const hits = ids.filter(topLevel).map(id => resolve(doc, id)).filter(h => h && h.list === h.chunk.ops);
  if (!hits.length || hits.some(h => h.ci !== hits[0].ci)) return null;
  const ranges = hits.map(h => span(h.list, h.index)).sort((a, b) => a[0] - b[0]);
  return { ci: hits[0].ci, ops: doc.chunks[hits[0].ci].ops, ranges };
}

// Group-level placement every tool group carries: translate(c), rotate, scale, translate(-c),
// so move, rotate and resize act on the group about its centre.
// A placement prefix is active unless it is only translations that cancel out.
export function prefixActive(prefix) {
  let tx = 0, ty = 0;
  for (const op of prefix) {
    if (op[0] === "TRANSLATE") { tx += op[1] || 0; ty += op[2] || 0; }
    else if (op[0] === "ROTATE" ? op[1] : op[0] === "SCALE" ? (op[1] !== 256 || op[2] !== 256) : true) return true;
  }
  return Boolean(tx || ty);
}

export function placement(c) {
  const [cx, cy] = c || [0, 0];
  return [["TRANSLATE", cx, cy], ["ROTATE", 0], ["SCALE", 256, 256], ["TRANSLATE", -cx, -cy]];
}

function centreOf(doc, ids) {
  const all = boxes(doc);
  const b = unionBox(ids.map(id => all.get(id)));
  return b ? [Math.round(b.x + b.w / 2), Math.round(b.y + b.h / 2)] : [0, 0];
}

// Wrap the selected objects in one group that starts with lead ops. Returns the group id.
function wrap(doc, ids, lead) {
  const t = targets(doc, ids);
  if (!t) return null;
  const centre = centreOf(doc, ids);
  const taken = [];
  for (const [a, b] of t.ranges) taken.push(...t.ops.slice(a, b));
  for (let i = t.ranges.length - 1; i >= 0; i--) t.ops.splice(t.ranges[i][0], t.ranges[i][1] - t.ranges[i][0]);
  const at = t.ranges[0][0];
  t.ops.splice(at, 0, ["PUSH"], ...placement(centre), ...lead, ...taken, ["POP"]);
  return "c" + t.ci + ".o" + at;
}

// ---- Mirror and skew -------------------------------------------------------
// MATRIX a b c d e f: x' = a x + c y + e, y' = b x + d y + f, a..d in 1/1024.
export function mirrorOps(axis, box) {
  const cx = Math.round(box.x + box.w / 2), cy = Math.round(box.y + box.h / 2);
  return axis === "h" ? ["MATRIX", -1024, 0, 0, 1024, 2 * cx, 0] : ["MATRIX", 1024, 0, 0, -1024, 0, 2 * cy];
}

export function skewOps(axis, degrees, box) {
  const k = Math.tan(Math.max(-89, Math.min(89, degrees)) * Math.PI / 180);
  const q = Math.round(k * 1024);
  const cx = Math.round(box.x + box.w / 2), cy = Math.round(box.y + box.h / 2);
  return axis === "x" ? ["MATRIX", 1024, 0, q, 1024, -Math.round(k * cy), 0] : ["MATRIX", 1024, q, 0, 1024, 0, -Math.round(k * cx)];
}

export function unionBox(list) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const b of list) {
    if (!b) continue;
    x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y);
    x1 = Math.max(x1, b.x + b.w); y1 = Math.max(y1, b.y + b.h);
  }
  return x0 === Infinity ? null : { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}

export function applyMatrix(doc, ids, matrix) {
  return wrap(doc, ids, [matrix]);
}

// ---- Clip to shape ---------------------------------------------------------
const K = 0.5522847498;
const r = Math.round;

function ellipsePath(cx, cy, rx, ry) {
  const kx = rx * K, ky = ry * K;
  return [
    ["P_MOVE", [r(cx + rx), r(cy)]],
    ["P_CUBIC", [[r(cx + rx), r(cy + ky)], [r(cx + kx), r(cy + ry)], [r(cx), r(cy + ry)]]],
    ["P_CUBIC", [[r(cx - kx), r(cy + ry)], [r(cx - rx), r(cy + ky)], [r(cx - rx), r(cy)]]],
    ["P_CUBIC", [[r(cx - rx), r(cy - ky)], [r(cx - kx), r(cy - ry)], [r(cx), r(cy - ry)]]],
    ["P_CUBIC", [[r(cx + kx), r(cy - ry)], [r(cx + rx), r(cy - ky)], [r(cx + rx), r(cy)]]],
    ["P_CLOSE"],
  ];
}

function rrectPath(x, y, w, h, rad) {
  const k = Math.min(rad, w / 2, h / 2), c = k * K;
  const X = v => r(v), p = (a, b) => [X(a), X(b)];
  return [
    ["P_MOVE", p(x + k, y)], ["P_LINE", p(x + w - k, y)],
    ["P_CUBIC", [p(x + w - k + c, y), p(x + w, y + k - c), p(x + w, y + k)]],
    ["P_LINE", p(x + w, y + h - k)],
    ["P_CUBIC", [p(x + w, y + h - k + c), p(x + w - k + c, y + h), p(x + w - k, y + h)]],
    ["P_LINE", p(x + k, y + h)],
    ["P_CUBIC", [p(x + k - c, y + h), p(x, y + h - k + c), p(x, y + h - k)]],
    ["P_LINE", p(x, y + k)],
    ["P_CUBIC", [p(x, y + k - c), p(x + k - c, y), p(x + k, y)]],
    ["P_CLOSE"],
  ];
}

const TRANSFORMS = new Set(["TRANSLATE", "ROTATE", "SCALE", "MATRIX"]);
const STYLE = /^(FILL|STROKE|WIDTH|DASH|DASHOFF|ALPHA|MARKERS|CAP|JOIN|CAPJOIN|TCOLOR|LSTYLE|FONT|TSIZE|TALIGN|PFX)$/;

// Bake the object's transforms into absolute path points.
function affine(ops) {
  let m = [1, 0, 0, 1, 0, 0];
  const mul = (a, b) => [
    a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1],
    a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
    a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5],
  ];
  for (const op of ops) {
    if (op[0] === "TRANSLATE") m = mul(m, [1, 0, 0, 1, op[1], op[2]]);
    else if (op[0] === "ROTATE") {
      const t = (op[1] || 0) / 1024 * Math.PI * 2, c = Math.cos(t), sn = Math.sin(t);
      m = mul(m, [c, sn, -sn, c, 0, 0]);
    } else if (op[0] === "SCALE") m = mul(m, [(op[1] ?? 256) / 256, 0, 0, (op[2] ?? 256) / 256, 0, 0]);
    else if (op[0] === "MATRIX") m = mul(m, [op[1] / 1024, op[2] / 1024, op[3] / 1024, op[4] / 1024, op[5], op[6]]);
  }
  return p => [r(m[0] * p[0] + m[2] * p[1] + m[4]), r(m[1] * p[0] + m[3] * p[1] + m[5])];
}

const isPoint = v => Array.isArray(v) && v.length === 2 && typeof v[0] === "number" && typeof v[1] === "number";
function mapPoints(v, f) {
  if (isPoint(v)) return f(v);
  if (Array.isArray(v)) return v.map(x => mapPoints(x, f));
  return v;
}

// Path ops that outline one object, in the coordinates of its parent list, or null.
export function shapePath(slice) {
  let body = slice[0]?.[0] === "PUSH" && slice.at(-1)?.[0] === "POP" ? slice.slice(1, -1) : slice;
  const lead = [];
  let rest = [];
  // Descend through wrapper groups (flip, skew) that hold one shape, keeping their transforms.
  for (let depth = 0; depth < 16; depth++) {
    rest = [];
    let group = null, nested = false;
    for (let i = 0; i < body.length; i++) {
      const op = body[i];
      if (op[0] === "PUSH") {
        const [a, b] = span(body, i);
        if (group || rest.length) { nested = true; break; }
        group = body.slice(a + 1, b - 1);
        rest.push(op);
        i = b - 1;
        continue;
      }
      if (TRANSFORMS.has(op[0]) && !rest.length) lead.push(op);
      else if (!STYLE.test(op[0])) rest.push(op);
    }
    if (nested || !group || rest.length !== 1) break;
    body = group;
  }
  if (rest.length === 1 && rest[0][0] === "PUSH") rest = [];
  let path = null;
  if (rest.length === 1) {
    const [n, a, b, c, d] = rest[0];
    if (n === "RECT") path = [["P_MOVE", [a[0], a[1]]], ["P_LINES", [[a[0] + b, a[1]], [a[0] + b, a[1] + c], [a[0], a[1] + c]]], ["P_CLOSE"]];
    else if (n === "RRECT") path = rrectPath(a[0], a[1], b, c, d || 0);
    else if (n === "ELLIPSE") path = ellipsePath(a[0], a[1], b, c);
    else if (n === "CIRCLE") path = ellipsePath(a[0], a[1], b, b);
    else if (n === "POLYGON" && a.length > 2) path = [["P_MOVE", a[0]], ["P_LINES", a.slice(1)], ["P_CLOSE"]];
  } else if (rest.length && rest.every(op => op[0].startsWith("P_"))) {
    path = rest.filter(op => op[0] !== "P_END").map(clone);
    if (!path.some(op => op[0] === "P_CLOSE")) path.push(["P_CLOSE"]);
  }
  if (!path) return null;
  const f = affine(lead);
  return path.map(op => [op[0], ...op.slice(1).map(v => mapPoints(v, f))]);
}

// The top selected shape clips the objects under it. Returns the clip group id or null.
export function clipToShape(doc, ids) {
  const t = targets(doc, ids);
  if (!t || t.ranges.length < 2) return null;
  const centre = centreOf(doc, ids);
  const [ta, tb] = t.ranges[t.ranges.length - 1];
  const path = shapePath(t.ops.slice(ta, tb));
  if (!path) return null;
  const under = t.ranges.slice(0, -1);
  const taken = [];
  for (const [a, b] of under) taken.push(...t.ops.slice(a, b));
  for (let i = t.ranges.length - 1; i >= 0; i--) t.ops.splice(t.ranges[i][0], t.ranges[i][1] - t.ranges[i][0]);
  const at = under[0][0];
  t.ops.splice(at, 0, ["PUSH"], ...placement(centre), ...path, ["CLIP", 0], ...taken, ["POP"]);
  return "c" + t.ci + ".o" + at;
}

function clipIndex(slice) {
  return slice[0]?.[0] === "PUSH" ? slice.findIndex(op => op[0] === "CLIP" || op[0] === "CLIPRECT") : -1;
}

export function isClipGroup(doc, id) {
  const h = resolve(doc, id);
  if (!h || h.op[0] !== "PUSH") return false;
  const [a, b] = span(h.list, h.index);
  return clipOwner(h.list, a, b) !== null;
}

// Remove the clip, keeping the clipped objects. Returns false when id is not a clip group.
// Span of the innermost-to-outermost PUSH group in [a, b) whose own body holds the CLIP.
function clipOwner(list, a, b) {
  for (let i = a; i < b; i++) {
    if (list[i][0] !== "PUSH") continue;
    const [ga, gb] = span(list, i);
    if (gb > b) continue;
    let depth = 0, found = false;
    for (let j = ga + 1; j < gb - 1; j++) {
      if (list[j][0] === "PUSH") depth++;
      else if (list[j][0] === "POP") depth--;
      else if (depth === 0 && (list[j][0] === "CLIP" || list[j][0] === "CLIPRECT")) found = true;
    }
    if (found) return [ga, gb];
    i = ga;
  }
  return null;
}

export function releaseClip(doc, id) {
  const h = resolve(doc, id);
  if (!h || h.op[0] !== "PUSH" || h.list !== h.chunk.ops) return false;
  const [a, b] = span(h.list, h.index);
  // The clip group may sit inside wrapper groups added later (flip, skew).
  const owner = clipOwner(h.list, a, b);
  if (!owner) return false;
  const [ga, gb] = owner;
  const slice = h.list.slice(ga, gb);
  const at = clipIndex(slice);
  // Keep the clip group's own placement (move, rotate, scale) around the released objects.
  let pe = 1;
  while (pe < slice.length - 1 && TRANSFORMS.has(slice[pe][0])) pe++;
  const prefix = slice.slice(1, pe);
  const moved = prefixActive(prefix);
  const place = moved ? [["PUSH"], ...prefix] : [];
  h.list.splice(ga, gb - ga, ...place, ...slice.slice(at + 1, -1), ...(place.length ? [["POP"]] : []));
  return true;
}

// ---- Pattern (REPEAT) ------------------------------------------------------
const turn = deg => Math.round(deg / 360 * 1024) % 1024;

export function patternOp(mode, p, body, centre) {
  const n = Math.max(1, Math.round(p.n || 1));
  if (mode === "grid") {
    const rows = Math.max(1, Math.round(p.rows || 1)), cols = Math.max(1, Math.round(p.cols || 1));
    return ["REPEAT", rows, 0, r(p.dy || 0), 0, [["REPEAT", cols, r(p.dx || 0), 0, 0, body]]];
  }
  if (mode === "circular") {
    const arc = Number(p.arc ?? 360);
    const full = Math.abs(arc) % 360 === 0 && arc !== 0;
    const step = n > 1 ? (full ? arc / n : arc / (n - 1)) : 0;
    const drot = p.rotate === false ? 0 : turn(step);
    const [cx, cy] = centre || [0, 0];
    return ["REPEAT", n, 0, 0, drot, [["TRANSLATE", -cx, -cy], ...body]];
  }
  return ["REPEAT", n, r(p.dx || 0), r(p.dy || 0), 0, body];
}

export function makePattern(doc, ids, mode, p) {
  const t = targets(doc, ids);
  if (!t) return null;
  const centre = centreOf(doc, ids);
  const body = [];
  for (const [a, b] of t.ranges) body.push(...t.ops.slice(a, b));
  // Circular copies turn about the current origin
  const op = patternOp(mode, p, clone(body), [0, 0]);
  for (let i = t.ranges.length - 1; i >= 0; i--) t.ops.splice(t.ranges[i][0], t.ranges[i][1] - t.ranges[i][0]);
  const at = t.ranges[0][0];
  // Wrap in the group construct the editor selects and measures, as Clip does.
  t.ops.splice(at, 0, ["PUSH"], ...placement(centre), op, ["POP"]);
  const gid = "c" + t.ci + ".o" + at;
  // Copies spread away from the source, so turn and scale about the pattern's own centre.
  const all = boxes(doc);
  const gb = all.get(gid);
  const ext = gb && [gb.x, gb.y, gb.x + gb.w, gb.y + gb.h];
  if (ext) {
    const [cx, cy] = [Math.round((ext[0] + ext[2]) / 2), Math.round((ext[1] + ext[3]) / 2)];
    t.ops[at + 1] = ["TRANSLATE", cx, cy];
    t.ops[at + 4] = ["TRANSLATE", -cx, -cy];
  }
  return gid;
}

// ---- Layers (D passes + LAYER names and flags) -----------------------------
function canvasOps(doc) {
  if (doc.canvas) return (doc.canvas.ops ||= []);
  const h = doc.chunks.find(c => c.type === "H");
  return h ? (h.ops ||= []) : null;
}

function pageChunks(doc, page) {
  const pages = drawingPages(doc);
  return doc.chunks.map((c, ci) => ({ c, ci })).filter(({ c, ci }) => c.type === "D" && pages[ci] === page);
}

export function layersOf(doc, page = 0) {
  const defs = new Map((canvasOps(doc) || []).filter(op => op[0] === "LAYER").map(op => [op[1], op]));
  return pageChunks(doc, page).map(({ c, ci }) => {
    const pass = c.pass || 0, def = defs.get(pass);
    return { ci, pass, name: def ? def[3] : "", hidden: !!def && (def[2] & 1) !== 0, flags: def ? def[2] : 0 };
  });
}

function setDef(doc, pass, change) {
  const ops = canvasOps(doc);
  if (!ops) return;
  let def = ops.find(op => op[0] === "LAYER" && op[1] === pass);
  if (!def) { def = ["LAYER", pass, 0, ""]; ops.push(def); }
  change(def);
}

export function addLayer(doc, page = 0) {
  const list = pageChunks(doc, page);
  if (!list.length) return null;
  const pass = Math.max(...doc.chunks.filter(c => c.type === "D").map(c => c.pass || 0)) + 1;
  if (pass > 255) return null;
  const at = list[list.length - 1].ci + 1;
  doc.chunks.splice(at, 0, { type: "D", pass, cmode: 0, ops: [] });
  setDef(doc, pass, def => { def[3] = "Layer " + (list.length + 1); });
  return at;
}

export function renameLayer(doc, pass, name) {
  setDef(doc, pass, def => { def[3] = String(name).slice(0, 64); });
}

export function setLayerHidden(doc, pass, hidden) {
  setDef(doc, pass, def => { def[2] = hidden ? def[2] | 1 : def[2] & ~1; });
}

// Move a layer to another position in the page's stack (0 = bottom). Pass numbers travel with it.
export function reorderLayer(doc, ci, to, page = 0) {
  const list = pageChunks(doc, page);
  const from = list.findIndex(x => x.ci === ci);
  if (from < 0 || to < 0 || to >= list.length || from === to) return false;
  const order = list.map(x => x.c);
  const slots = list.map(x => x.ci);
  const [moved] = order.splice(from, 1);
  order.splice(to, 0, moved);
  slots.forEach((slot, i) => { doc.chunks[slot] = order[i]; });
  return true;
}

// Move top-level selected objects to the end of layer ci. Returns false if nothing moved.
export function moveToLayer(doc, ids, ci) {
  const dest = doc.chunks[ci];
  if (!dest || dest.type !== "D") return false;
  const hits = ids.filter(topLevel).map(id => resolve(doc, id)).filter(h => h && h.list === h.chunk.ops && h.ci !== ci);
  if (!hits.length) return false;
  const byChunk = new Map();
  // Collect in document order (chunk, then position) so stacking is kept whatever the selection order.
  for (const h of [...hits].sort((a, b) => a.ci - b.ci || a.index - b.index)) {
    if (!byChunk.has(h.ci)) byChunk.set(h.ci, []);
    byChunk.get(h.ci).push(span(h.list, h.index));
  }
  const moved = [];
  for (const [from, ranges] of byChunk) {
    ranges.sort((a, b) => a[0] - b[0]);
    for (const [a, b] of ranges) moved.push(...doc.chunks[from].ops.slice(a, b));
    for (let i = ranges.length - 1; i >= 0; i--) doc.chunks[from].ops.splice(ranges[i][0], ranges[i][1] - ranges[i][0]);
  }
  dest.ops.push(...moved);
  return true;
}
