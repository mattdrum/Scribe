import { drawingPages, drawInsertionIndex } from "./pages.mjs";
export { drawingPages };
// Document editing on the decoded SCRIBE op list. DocumentSession owns wire bytes and history.

const TAU = Math.PI * 2;

export const LIB2 = [
  [128, "tower"], [129, "yagi"], [130, "dipole"], [131, "radio"], [132, "star"],
  [133, "arrow"], [134, "house"], [135, "tent"], [136, "tree"], [137, "bolt"],
  [138, "check"], [139, "warning"], [140, "globe"], [141, "sun"], [142, "cloud"], [143, "mic"],
];

export const LIB5 = [
  [256, "resistor"], [257, "capacitor"], [258, "capacitor, polar"], [259, "inductor"],
  [260, "diode"], [261, "LED"], [262, "NPN"], [263, "PNP"], [264, "ground"],
  [265, "antenna"], [266, "battery"], [267, "switch"], [268, "op-amp"], [269, "crystal"],
  [270, "transformer"], [271, "fuse"], [272, "speaker"], [273, "coax"], [274, "lamp"],
  [275, "potentiometer"], [276, "variable capacitor"], [277, "junction"], [278, "microphone"],
  [279, "transceiver"],
];

// Deployed waypoint IDs from scribe/scribe/mapsyms.py.
export const LIB10 = [
  [512, "pin"], [513, "flag"], [514, "flag blue"], [515, "triangle"],
  [516, "square"], [517, "diamond"], [518, "star"], [519, "dot"],
  [520, "x mark"], [521, "house"], [522, "car"], [523, "truck"],
  [524, "bicycle"], [525, "boat"], [526, "aircraft"], [527, "helicopter"],
  [528, "hospital"], [529, "red cross"], [530, "fire"], [531, "police"],
  [532, "school"], [533, "tent"], [534, "shelter"], [535, "water"],
  [536, "command post"], [537, "eoc"], [538, "antenna"], [539, "yagi"],
  [540, "digipeater"], [541, "repeater"], [542, "balloon"], [543, "weather"],
  [544, "dish"], [545, "person"], [546, "ambulance"], [547, "fire truck"],
  [548, "hotel"], [549, "aid station"], [550, "summit"], [551, "trailhead"],
  [552, "parking"], [553, "danger"], [554, "fuel"], [555, "food"],
  [556, "restroom"], [557, "eyeball"], [558, "grid"], [559, "camera"],
  [560, "atv"],
];

const DRAW = new Set(["MOVE", "LINE", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "TEXT", "POLYLINE", "POLYGON", "USE", "QR", "CHART", "IMAGE", "GEOMARK", "GEOPATH", "XOP", "M3_DRAW", "TABLE", "MAPVIEW", "SCHEM"]);

export function blankDoc(w = 800, h = 500) {
  return {
    form: "file", version: 1, caps: 1, libset: 1, libs: [],
    names: {},
    chunks: [
      { type: "H", w, h, bg: 0xffffff, ops: [], cmode: 0 },
      { type: "D", pass: 0, ops: [], cmode: 0 },
    ],
  };
}

export function newDrawingDoc(w = 800, h = 500) {
  const { chunks: [header, drawing], ...doc } = blankDoc(w, h);
  return {
    ...doc, grammar: 2, version: 2, nocrc: false,
    canvas: { w, h, bg: header.bg, npal: 0, ops: [] },
    chunks: [drawing],
  };
}

export function pageSize(doc) {
  const chunks = doc.chunks || [];
  const h = doc.canvas || chunks.find((c) => c.type === "H") || chunks.find((c) => c.type === "T");
  return { w: (h && h.w) || 800, h: (h && h.h) || 500 };
}

// Provenance is an editor concern. It never becomes a wire or document property.
const sources = new WeakMap();
export const sourceOf = object => sources.get(object);
export function linkSource(object,source){sources.set(object,source);}
export function clone(value) {
  if (value===null || typeof value!=="object") return value;
  const copy=Array.isArray(value) ? value.map(clone) :
    Object.fromEntries(Object.entries(value).map(([k,v])=>[k,clone(v)]));
  sources.set(copy,sources.get(value)??value);
  return copy;
}

function drawIndex(doc, page) {
  const pages = drawingPages(doc);
  let i = doc.chunks.findIndex((c, ci) => c.type === "D" && pages[ci] === page);
  if (i < 0) {
    i = drawInsertionIndex(doc, page);
    doc.chunks.splice(i, 0, { type: "D", pass: 0, ops: [], cmode: 0 });
  }
  return i;
}

export function objectOps(cx, cy, rot, inner) {
  return [
    ["PUSH"],
    ["TRANSLATE", Math.round(cx), Math.round(cy)],
    ["ROTATE", Math.round(rot) || 0],
    ...inner,
    ["POP"],
  ];
}

// Explicit headers use the first two bytes of lib_hash() from scribe/scribe/libs.py.
export function declareSymbolLibrary(doc, id) {
  if (doc.libset !== 0) return;
  const library = [[2, LIB2], [5, LIB5], [10, LIB10]].find(([, rows]) => rows.some(([number]) => number === id))?.[0];
  if (library === undefined) return;
  const hashes = { 2: "e9bc", 5: "8fc6", 10: "e76b" };
  if (!doc.libs.some(([number]) => number === library)) doc.libs.push([library, 1, { $hex: hashes[library] }]);
}

export function appendOps(doc, ops, page = 0) {
  for (const op of ops) if (op[0] === "USE") declareSymbolLibrary(doc, op[1]);
  const ci = drawIndex(doc, page);
  const list = doc.chunks[ci].ops;
  const start = list.length;
  list.push(...ops);
  noteCaps(doc);
  return `c${ci}.o${start}`;
}

function noteCaps(doc) {
  let caps = doc.caps | 1;
  const blob = JSON.stringify(doc.chunks);
  if (blob.includes('"MAPVIEW"') || blob.includes('"GEOMARK"') || blob.includes('"GEOPATH"')) caps |= 64;
  if (blob.includes('"IMAGE"')) caps |= 128;
  if (blob.includes('"CHART"') || blob.includes('"DATASET"')) caps |= 32;
  if (blob.includes('"SCHEM"')) {
    caps |= 4096;
    if (doc.libset === 0 && !doc.libs.some(([id]) => id === 9)) doc.libs.push([9, 1, { $hex: "6745" }]);
  }
  doc.caps = caps;
}

export function span(ops, i) {
  if (!ops[i] || ops[i][0] !== "PUSH") return [i, i + 1];
  let depth = 1;
  for (let j = i + 1; j < ops.length; j++) {
    if (ops[j][0] === "PUSH") depth++;
    else if (ops[j][0] === "POP") {
      depth--;
      if (depth === 0) return [i, j + 1];
    }
  }
  return [i, i + 1];
}

// POP restores both the stroke and the pen. Keep a following bare line connected
// to its original start point when the selected primitive advances the pen.
function penAfterShape([name, point, placement]) {
  if (name === "POLYLINE" || name === "POLYGON") return point.at(-1);
  if (name === "USE") return placement;
  if (["MOVE", "LINE", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "PIE", "TEXT", "FIELD",
    "IMAGE", "LINK", "CHART", "TABLE", "QR"].includes(name)) return point;
}

export function wrapStyledPrimitive(list, index, styles) {
  const op = list[index];
  const push = ["PUSH"];
  const end = penAfterShape(op);
  const restorePen = end && index + 1 < list.length ? [["MOVE", end.slice()]] : [];
  list.splice(index, 1, push, ...styles, op, ["POP"], ...restorePen);
  return push;
}

function bodyOf(op) {
  if (!op) return null;
  if (op[0] === "SYMDEF") return op[2];
  if (op[0] === "REPEAT") return op[5];
  return null;
}

export function resolve(doc, id) {
  if (!id) return null;
  const parts = id.split(".");
  const ci = Number(parts[0].slice(1));
  const chunk = doc.chunks[ci];
  if (!chunk) return null;
  let list = chunk.ops || [];
  let index = Number(parts[1].slice(1));
  let op = list[index];
  for (const part of parts.slice(2)) {
    if (!op) return null;
    const k = Number(part.slice(1));
    if (op[0] === "PUSH") {
      const [start] = span(list, index);
      index = start + 1 + k;
      op = list[index];
    } else {
      const body = bodyOf(op);
      if (!body) return null;
      list = body;
      index = k;
      op = list[index];
    }
  }
  return op ? { ci, list, index, op, chunk } : null;
}

function nodeId(prefix, i) {
  return prefix ? `${prefix}.b${i}` : "";
}

export function buildTree(doc, costs) {
  const roots = [];
  (doc.chunks || []).forEach((chunk, ci) => {
    const kids = walkOps(chunk.ops || [], `c${ci}.o`, "", costs);
    roots.push({
      id: `c${ci}`,
      kind: "chunk",
      name: chunkLabel(chunk),
      bytes: costs?.get(chunk),
      chunk: ci,
      children: kids,
    });
  });
  return roots;
}

function chunkLabel(chunk) {
  if (chunk.type === "H") return `H page ${chunk.w}×${chunk.h}`;
  if (chunk.type === "D") return "D drawing";
  if (chunk.type === "S") return "S symbols";
  if (chunk.type === "u") return "u audio";
  if (chunk.type === "A") return "A animation";
  if (chunk.type === "r") return "r records";
  if (chunk.type === "G") return `G ${chunk.title || "page"}`;
  if (chunk.type === "T") return "T template";
  if (chunk.type === "F") return "F fields";
  if (chunk.type === "X") return `X extension ${chunk.ext_id ?? ""}`;
  return `${chunk.type || "?"} chunk`;
}

function walkOps(ops, idBase, nestBase, costs) {
  const out = [];
  for (let i = 0; i < ops.length; i++) {
    const op = ops[i];
    const id = nestBase ? `${nestBase}.b${i}` : `${idBase}${i}`;
    if (op[0] === "PUSH") {
      const [a, b] = span(ops, i);
      const inner = ops.slice(a + 1, b - 1);
      out.push({
        id,
        kind: "group",
        name: "PUSH",
        args: summary(op),
        bytes: ops.slice(a, b).reduce((n, item) => n + (costs?.get(item) ?? estimateOp(item)), 0),
        children: walkOps(inner, "", id, costs),
        op,
      });
      i = b - 1;
      continue;
    }
    const body = bodyOf(op);
    const children = body ? walkOps(body, "", id, costs) : [];
    out.push({
      id,
      kind: DRAW.has(op[0]) ? "draw" : "op",
      name: op[0],
      args: summary(op),
      bytes: costs?.get(op) ?? estimateOp(op),
      children,
      op,
    });
  }
  return out;
}

export function summary(op) {
  if (!op) return "";
  const n = op[0];
  if (n === "TEXT") return String(op[2] || "").slice(0, 24);
  if (n === "USE") return `#${op[1]} ×${op[3]}`;
  if (n === "SYMDEF") return `#${op[1]}`;
  if (n === "RECT") return `${op[2]}×${op[3]}`;
  if (n === "ELLIPSE") return `${op[2]}×${op[3]}`;
  if (n === "TRANSLATE") return `${op[1]}, ${op[2]}`;
  if (n === "ROTATE") return `${((op[1] || 0) / 1024 * 360).toFixed(0)}°`;
  if (n === "STROKE" || n === "FILL" || n === "WIDTH" || n === "TSIZE" || n === "TCOLOR" || n === "FONT" || n === "TALIGN" || n === "COLOR" || n === "COLORA" || n === "CAPJOIN" || n === "DASHOFF") return String(op[1]);
  if (n === "DASH") return (op[1] || []).join(" ") || "solid";
  if (n === "MARKERS") return `${op[1]} ${op[2]} ${op[3]}`;
  if (n === "QR") return String(op[4] || "").slice(0, 18);
  if (n === "GEOMARK") return String(op[4] || "pin");
  if (n === "CHART") return `${op[2]}×${op[3]}`;
  if (n === "IMAGE") return `${op[2]}×${op[3]}`;
  if (n === "XOP") return `ext ${op[1]}`;
  if (n === "META") {
    const rows = Array.isArray(op[1]) ? op[1] : [];
    const edited = rows.find((row) => row && row[0] === 13);
    return edited ? String(edited[1]) : `${rows.length} fields`;
  }
  if (n === "LINE" || n === "MOVE") return `${op[1][0]}, ${op[1][1]}`;
  if (n === "POLYLINE") return `${(op[1] || []).length} pts`;
  if (n === "ARC") return `r ${op[2]}`;
  return "";
}

function varint(n) {
  n = Math.abs(Math.round(n)) || 0;
  let c = 1;
  while (n > 127) { n = Math.floor(n / 128); c++; }
  return c;
}

export function estimateOp(op) {
  if (!op) return 0;
  let n = 1;
  if (op[0] === "TEXT" || op[0] === "QR") n += varint(String(op[op.length - 1] || "").length) + String(op[op.length - 1] || "").length;
  else if (op[0] === "SYMDEF" || op[0] === "REPEAT") n += 8;
  else if (op[0] === "SCHEM" && op[1]?.$hex !== undefined) {
    const bytes = op[1].$hex.length / 2;
    n += bytes + varint(bytes);
  }
  else n += op.slice(1).flat(3).filter((v) => typeof v === "number").reduce((s, v) => s + varint(v), 0);
  return n;
}

function mul(a, b) {
  return [
    a[0] * b[0] + a[2] * b[1],
    a[1] * b[0] + a[3] * b[1],
    a[0] * b[2] + a[2] * b[3],
    a[1] * b[2] + a[3] * b[3],
    a[0] * b[4] + a[2] * b[5] + a[4],
    a[1] * b[4] + a[3] * b[5] + a[5],
  ];
}

function apply(m, x, y) {
  return [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
}

// Evaluate V1 §5 TRACK keys at the displayed time, in 10 ms ticks.
export function sampleTrack(op, tick) {
  const keys = op[4], first = keys[0], last = keys.at(-1);
  if ((op[3] & 128) && tick > last[0] && last[0] > first[0])
    tick = first[0] + (tick-first[0]) % (last[0]-first[0]);
  if (tick <= first[0]) return first[1];
  const i = keys.findIndex(([t]) => t >= tick);
  if (i < 0) return last[1];
  const [a,x] = keys[i-1], [b,y] = keys[i];
  const ease = op[3] & 127;
  if (ease === 1 || a === b) return x;
  const u = (tick-a)/(b-a);
  return x + (y-x)*(ease === 2 ? u*u*(3-2*u) : u);
}

const projectionBoxes=new WeakMap();
const ADDON_BOX_OPS = new Set(["MOPT", "MWPT", "MROUTE", "MTRACK", "MAREA", "MRINGS", "MLINE", "MRAY", "MGRID", "MSCALE", "MNORTH", "MLEGEND", "MCOORD", "MTEXT", "MDECL", "MLAYER", "GROUNDTRACK"]);
let ADDON_BOX = null;
export function setAddonBoxFn(fn) { ADDON_BOX = fn; }
let ADDON_MOVE = null;
export function setAddonMoveFn(fn) { ADDON_MOVE = fn; }
const animatedPoses = new WeakMap();
export function measureProjections(doc,receiver,seconds=0){
  if(!doc)return;
  if (receiver?.timeline?.duration_ms) {
    const poses = new Map();
    for (const chunk of doc.chunks) if (chunk.type === "A") {
      for (const op of chunk.ops) if (op[0] === "TRACK" && op[4]?.length) {
        const values = poses.get(op[1]) ?? [];
        if (op[2] <= 5) values[op[2]] = sampleTrack(op, seconds * 100);
        poses.set(op[1], values);
      }
    }
    animatedPoses.set(doc, poses);
  } else animatedPoses.delete(doc);
  const measured=new Map();
  for(const {source,bounds:[x,y,r,b]} of receiver?.projections??[]){
    const op=resolve(doc,source)?.op;
    if(op)measured.set(op,union(measured.get(op),{x,y,w:r-x,h:b-y}));
  }
  for(const [op,box] of measured)projectionBoxes.set(op,box);
}
// The web editor supplies local ink bounds from the receiver's SVG paths.
let measureInk;
export function setInkMeasurer(fn) { measureInk = fn; }

const defaultStyle = { size: 20, align: 0, font: 0, width: 2, stroke: 1, fill: 0 };

function textBox(op, value, style, align, matrix) {
  const measured = measureInk?.([["FONT", style.font], ["TSIZE", style.size], ["WIDTH", style.width],
    ["TALIGN", align], ["TEXT", [0, 0], value]], op, null, matrix);
  if (measured) return measured;
  // A model without a receiver still provides a target for an unpainted run.
  const w = Math.max(8, value.length * style.size * 0.8);
  const x = (align & 3) === 1 ? -w / 2 : (align & 3) === 2 ? -w : 0;
  const y = ((align >> 2) === 1 ? -0.5 : (align >> 2) === 2 ? 0 : -1) * style.size;
  if (!matrix) return { x, y, w, h: style.size };
  const [a, b, c, d] = matrix;
  return { x: a * x + c * y + Math.min(0, a * w) + Math.min(0, c * style.size),
    y: b * x + d * y + Math.min(0, b * w) + Math.min(0, d * style.size),
    w: Math.abs(a * w) + Math.abs(c * style.size), h: Math.abs(b * w) + Math.abs(d * style.size) };
}

// A resized label remains a regular, scoped drawing. Receivers paint each
// line as TEXT. Two pen moves mark the left and right margins for the editor,
// and POP restores the pen. No private metadata or new opcode is required.
export function textFlow(slice) {
  if (slice[0]?.[0] !== "PUSH" || slice.at(-1)?.[0] !== "POP") return null;
  const start = slice.findIndex(op => op[0] === "TEXT");
  if (start < 0 || !slice.slice(1, start).every(op =>
    ["TRANSLATE", "ROTATE", "FONT", "TSIZE", "TALIGN", "TCOLOR", "STROKE", "FILL", "WIDTH", "ALPHA"].includes(op[0]))) return null;
  if (!slice.slice(1, start).some(op => op[0] === "TSIZE")) return null;
  const [x, y] = slice[start][1];
  let end = slice.length - 1, width = 0;
  if (slice[end - 1][0] === "MOVE" && slice[end - 2]?.[0] === "MOVE") {
    const [[, left], [, right]] = slice.slice(end - 2, end);
    if (left[1] !== y || right[1] !== y || left[0] > x || right[0] < x || right[0] <= left[0]) return null;
    width = right[0] - left[0];
    end -= 2;
  }
  if (!width && end !== start + 1) return null; // Independent labels.
  const lines = slice.slice(start, end);
  if (lines.some(op => op[0] !== "TEXT" || op[1][0] !== x || typeof op[2] !== "string")) return null;
  const source = lines.map(op => op[2]).join("");
  // Bound interactive measurement to plain editor labels. Leave imported
  // paragraphs, explicit breaks and independently styled runs alone.
  if (!source || source.length > 160 || /[\r\n]/.test(source)) return null;
  return { start, x, y, source, width };
}

function breakLines(source, fits) {
  const lines = [];
  let current = "";
  for (const word of source.match(/\S+\s*|\s+/gu) || []) {
    if (current && !fits(current + word)) {
      lines.push(current);
      current = "";
    }
    if (fits(current + word)) {
      current += word;
      continue;
    }
    // A long callsign may have no whitespace. Split only between graphemes.
    const parts = new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(word);
    for (const { segment } of parts) {
      if (current && !fits(current + segment)) {
        lines.push(current);
        current = "";
      }
      current += segment;
    }
  }
  if (current) lines.push(current);
  return lines;
}

export function reflowText(doc, id, { width, sy = 1, value } = {}) {
  const hit = resolve(doc, id);
  if (hit?.op?.[0] !== "PUSH") return false;
  const [a, b] = span(hit.list, hit.index);
  const slice = hit.list.slice(a, b);
  const flow = textFlow(slice);
  if (!flow || (!flow.width && width == null)) return false;
  const { start, x, y, source } = flow;
  const size = slice.findLast(op => op[0] === "TSIZE");
  size[1] = Math.max(1, Math.round(size[1] * sy));
  const read = (key, fallback) => slice.findLast(op => op[0] === key)?.[1] ?? fallback;
  const style = { size: size[1], font: read("FONT", 0), width: read("WIDTH", 2) };
  const align = read("TALIGN", 0);
  width = Math.max(1, Math.round(width ?? flow.width));
  const left = x - Math.round(width * (align & 3) / 2);
  const fits = s => textBox(slice[start], s, style, align).w <= width;
  const lines = breakLines(value ?? source, fits);
  const step = Math.ceil(style.size * 1.35);
  const runs = lines.map((s, i) => ["TEXT", [x, y + i * step], s]);
  hit.list.splice(a + start, b - a - start - 1, ...runs, ["MOVE", [left, y]], ["MOVE", [left + width, y]]);
  return true;
}

function pinBox(op, style) {
  const map = style.map;
  if (!map) return null;
  // Suppress the basemap and frame in the measurement drawing. The receiver
  // still projects the marker, expands its symbol and positions its label.
  const frame = [...map.slice(0, 9), 32];
  const paint = [["FONT", style.font], ["TSIZE", style.size], ["WIDTH", style.width], ["STROKE", style.stroke], ["FILL", style.fill]];
  if (style.labelBox) paint.push(style.labelBox);
  const measured = measureInk?.([frame, ...paint, op], op, style.doc);
  if (measured && (!style.collide || !op[4])) return measured;

  let x, y;
  if (map[8] === 2) {
    // A bare dot gives the geodesic projection's centre in drawing units.
    const dot = measureInk?.([frame, ["GEOMARK", op[1], op[2], 0, ""]], op, style.doc);
    if (!dot) return measured;
    x = dot.x + dot.w / 2;
    y = dot.y + dot.h / 2;
  } else {
    const latitude = v => map[8] === 1
      ? Math.log(Math.tan(Math.PI / 4 + Math.max(-85.05, Math.min(85.05, v / 1e5)) * Math.PI / 360)) : v;
    x = map[1][0] + map[2] * (op[2] - map[5]) / (map[7] - map[5]);
    y = map[1][1] + map[3] * (latitude(op[1]) - latitude(map[4])) / (latitude(map[6]) - latitude(map[4]));
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
  }
  const r = op[3] ? 9 : 2.5 + style.width / 4;
  const marker = { x: x - r, y: y - r, w: 2 * r, h: 2 * r };
  if (!op[4]) return marker;
  const label = textBox(op, op[4], style, 0);
  if (!style.collide) return union(marker, { ...label, x: x + 5 + label.x, y: y + style.size / 2 - 1 + label.y });
  // map_label can place the baseline E/NE/SE, W/NW/SW or N/S. The left
  // and right aligned runs include the font's side bearings at both ends.
  const height = Math.max(6, style.size), gap = 0.8 * height, dy = gap + height / 2;
  const rightAligned = textBox(op, op[4], { ...style, size: height }, 2);
  const leftAligned = height === style.size ? label : textBox(op, op[4], { ...style, size: height }, 0);
  const advance = Math.max(8, leftAligned.x - rightAligned.x);
  return union(measured || marker, { x: x - gap - advance + label.x, y: y - dy + label.y,
    w: 2 * gap + advance + label.w, h: 2 * dy + label.h });
}

function cornersOf(op, m, text) {
  const n = op[0];
  const pts = [];
  const put = (x, y) => pts.push(apply(m, x, y));
  if (n === "RECT" || n === "RRECT" || n === "IMAGE" || n === "CHART") {
    const [x, y] = op[1];
    put(x, y); put(x + op[2], y); put(x, y + (op[3] || op[2])); put(x + op[2], y + (op[3] || op[2]));
  } else if (n === "QR") {
    const [x, y] = op[1];
    const s = (op[2] || 4) * 29;
    put(x, y); put(x + s, y); put(x, y + s); put(x + s, y + s);
  } else if (n === "ELLIPSE") {
    const [x, y] = op[1];
    put(x - op[2], y - op[3]); put(x + op[2], y - op[3]); put(x - op[2], y + op[3]); put(x + op[2], y + op[3]);
  } else if (n === "CIRCLE" || n === "ARC") {
    const [x, y] = op[1];
    const r = op[2] || 8;
    put(x - r, y - r); put(x + r, y + r);
  } else if (n === "TEXT" || n === "FIELD") {
    const [x, y] = apply(m, ...op[1]);
    const value = n === "TEXT" ? op[2] : text.fields?.[op[2]] || "";
    const box = textBox(op, value, text, text.align, m);
    return { x: x + box.x, y: y + box.y, w: box.w, h: box.h };
  } else if (n === "GEOMARK") {
    const box = pinBox(op, text);
    if (!box) return null;
    const { x, y, w, h } = box;
    put(x, y); put(x + w, y); put(x, y + h); put(x + w, y + h);
  } else if (n === "LINE" || n === "MOVE") {
    const [x, y] = op[1];
    put(x, y);
  } else if (n.startsWith("P_")) {
    // Path segments: the control points bound the curve.
    const walk = v => {
      if (!Array.isArray(v)) return;
      if (v.length === 2 && typeof v[0] === "number" && typeof v[1] === "number") put(v[0], v[1]);
      else v.forEach(walk);
    };
    op.slice(1).forEach(walk);
  } else if (n === "PIE") {
    const [x, y] = op[1];
    const r = op[2] || 8;
    put(x - r, y - r); put(x + r, y + r);
  } else if (n === "LINK") {
    const [x, y] = op[1];
    put(x, y); put(x + (op[2] || 8), y + (op[3] || 8));
  } else if (n === "POLYLINE" || n === "POLYGON") {
    for (const p of op[1] || []) put(p[0], p[1]);
  } else if (n === "USE") {
    const [x, y] = op[2];
    const s = ((op[3] || 16) / 16) * 32;
    put(x - s, y - s); put(x + s, y + s);
  } else if(n==="M3_DRAW"){
    const measured=projectionBoxes.get(op);
    if(measured)return measured;
    const [x,y]=op[2];return {x:x-4,y:y-4,w:8,h:8};
  } else if (n === "MAPVIEW") {
    const [x, y] = op[1];
    put(x, y); put(x + op[2], y + op[3]);
  } else if (n === "TABLE") {
    const [x, y] = op[1], t = op[2] || [];
    const w = (t[1] || []).reduce((a, b) => a + (Number(b) || 0), 0), h = (Number(t[2]) || 0) * ((t[3] || []).length || 1);
    put(x, y); put(x + w, y + h);
  } else if (n === "XOP") {
    const lin = linPoints(op[2] && op[2].$hex);
    for (const p of lin) put(p[0], p[1]);
  }
  if (!pts.length) return null;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const p of pts) {
    x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]);
    x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]);
  }
  // Path segments are bounded together by their points; a lone P_MOVE point must not add an 8-unit box.
  const min = n.startsWith("P_") ? 0 : 8;
  return { x: x0, y: y0, w: Math.max(min, x1 - x0), h: Math.max(min, y1 - y0) };
}

function linPoints(hex) {
  if (!hex) return [];
  const raw = [];
  for (let i = 0; i + 1 < hex.length; i += 2) raw.push(parseInt(hex.substr(i, 2), 16));
  const i = { n: 0 };
  const readU = () => {
    let v = 0, sh = 0;
    while (i.n < raw.length) {
      const x = raw[i.n++];
      v += (x & 0x7f) * 2 ** sh;
      sh += 7;
      if ((x & 0x80) === 0) return v;
    }
    return 0;
  };
  const readS = () => {
    const z = readU();
    return (z % 2) ? -((z + 1) / 2) : z / 2;
  };
  const pts = [];
  let pen = [0, 0, 0];
  while (i.n < raw.length) {
    const head = raw[i.n++];
    const k = head & 15;
    const fl = head >> 4;
    if (k === 0) {
      i.n += 2;
      if (fl & 1) readU();
      if (fl & 2) readU();
    } else if (k === 1) {
      const a = [pen[0] + readS(), pen[1] + readS(), pen[2] + readS()];
      const b = [a[0] + readS(), a[1] + readS(), a[2] + readS()];
      pts.push(a, b);
      break;
    } else break;
  }
  return pts;
}

// Collect unfilled slots during the same transform walk used for selection.
// Names are local to Designer. FIELD and table references carry only an index.
function collectFields(op, id, m, style) {
  const { labels, hidden } = style.overlay;
  const parents = id.split(".b");
  let path = parents.shift();
  if (hidden?.has(path.split(".")[0]) || hidden?.has(path)) return;
  let name = style.doc.names?.[path];
  for (const part of parents) {
    path += ".b" + part;
    if (hidden?.has(path)) return;
    name = style.doc.names?.[path] || name;
  }
  function add(index, title, x, y, align, size) {
    if (style.fields?.[index] || labels.length >= 2048) return;
    const label = (typeof title === "string" && title.trim()) || "Field " + index;
    labels.push({ label, x, y, align, size, matrix: m });
  }
  const [x, y] = op[1];
  if (op[0] === "FIELD") {
    add(op[2], name, x, y, style.align, style.size);
    return;
  }
  const [flags, widths, height, rows] = op[2];
  for (const [r, row] of rows.entries()) {
    let left = x;
    for (const [c, cell] of row.entries()) {
      if (Array.isArray(cell) && cell[0] === "F") {
        const title = flags & 1 ? rows[0][c] : row[c - 1];
        const size = Math.min(style.size, height * 0.72);
        add(cell[1], title, left + size * 0.4, y + (r + 0.5) * height, 4, size);
      }
      left += widths[c];
    }
  }
}

// Render on the separate editing surface, never inside the receiver SVG.
export function drawFieldLabels(host, labels) {
  if (!labels.length) return;
  const svg = tag => document.createElementNS("http://www.w3.org/2000/svg", tag);
  const group = svg("g");
  group.setAttribute("class", "field-placeholders");
  group.setAttribute("pointer-events", "none");
  group.setAttribute("opacity", "0.65");
  group.setAttribute("fill", "#254969");
  group.setAttribute("stroke", "white");
  group.setAttribute("paint-order", "stroke");
  group.setAttribute("font-family", "system-ui, sans-serif");
  for (const { label, x, y, align, size, matrix } of labels) {
    const text = svg("text");
    text.setAttribute("transform", "matrix(" + matrix.join(" ") + ")");
    text.setAttribute("x", x);
    text.setAttribute("y", y);
    text.setAttribute("font-size", size);
    text.setAttribute("stroke-width", size * 0.22);
    text.setAttribute("text-anchor", ["start", "middle", "end"][align & 3] || "start");
    text.setAttribute("dominant-baseline", ["alphabetic", "central", "text-before-edge"][align >> 2] || "alphabetic");
    text.textContent = label;
    group.append(text);
  }
  host.prepend(group);
}

export function boxes(doc, overlay, onPin) {
  const map = new Map();
  repeatBudget.left = 10000;
  const pages = overlay && drawingPages(doc);
  (doc.chunks || []).forEach((chunk, ci) => {
    const fields = chunk.type === "T" && doc.chunks.find(c => c.type === "F" && c.tid === chunk.tid && c.tcrc === chunk.tcrc);
    const visible = overlay && pages[ci] === overlay.page && !overlay.hidden?.has(ci);
    measure(chunk.ops || [], [1, 0, 0, 1, 0, 0], `c${ci}.o`, map, animatedPoses.get(doc), { ...defaultStyle, fields: fields?.values, doc, onPin, overlay: visible ? overlay : null });
  });
  return map;
}

const repeatBudget = { left: 0 };
function measure(ops, m, idBase, map, poses, text = defaultStyle) {
  const stack = [];
  const margins = ops.at(-1)?.[0] === "MOVE" && ops.at(-2)?.[0] === "MOVE" && textFlow([["PUSH"], ...ops, ["POP"]])?.width;
  text = { ...text };
  for (let i = 0; i < ops.length; i++) {
    const op = ops[i];
    const id = `${idBase}${i}`;
    const n = op[0];
    if (n === "PUSH") {
      stack.push(m.slice());
      const [a, b] = span(ops, i);
      const child = new Map();
      measure(ops.slice(a + 1, b - 1), m.slice(), `${id}.b`, child, poses, text);
      let box = null;
      for (const value of child.values()) box = union(box, value);
      if (box) map.set(id, box);
      for (const [k, v] of child) map.set(k, v);
      i = b - 1;
      m = stack.pop();
      continue;
    }
    if (n === "POP") continue;
    if (text.overlay && (n === "FIELD" || n === "TABLE")) collectFields(op, id, m, text);
    if (n === "MAPVIEW") text.map = op;
    if (n === "GEOMARK" && text.map) text.onPin?.(id, text.map, op, p => apply(m, ...p));
    if (ADDON_BOX_OPS.has(n) && text.map) {
      const box = ADDON_BOX && ADDON_BOX(op, text.map, m);
      if (box) map.set(id, box);
    }
    if (n === "XOP" && op[1] === 70) {
      // Persistent LBOX settings may anchor a pin label or give it an offset.
      if (!(parseInt(op[2]?.$hex?.slice(0, 2), 16) & 32)) text.labelBox = op;
      continue;
    }
    if (n === "STROKE") { text.stroke = op[1]; continue; }
    if (n === "FILL") { text.fill = op[1]; continue; }
    if (n === "MOPT") { text.collide = op[1] & 1; continue; }
    if (n === "FONT") { text.font = op[1]; continue; }
    if (n === "WIDTH") { text.width = op[1]; continue; }
    if (n === "TSIZE") { text.size = op[1]; continue; }
    if (n === "TALIGN") { text.align = op[1]; continue; }
    if (n === "OBJ" && poses?.has(op[1])) {
      const [tx=0, ty=0, turn=0, scale=256, opacity=255, visible=1] = poses.get(op[1]);
      // PUSH/POP scopes the object's transform and visibility in the receiver.
      if (visible < 0.5 || opacity <= 0) return;
      const [x,y] = op[2], radians = turn * TAU / 1024;
      const c = scale * Math.cos(radians) / 256, s = scale * Math.sin(radians) / 256;
      m = mul(m, [c,s,-s,c,x+tx-c*x+s*y,y+ty-s*x-c*y]);
    } else if (n === "MATRIX") m = mul(m, [op[1] / 1024, op[2] / 1024, op[3] / 1024, op[4] / 1024, op[5], op[6]]);
    else if (n === "TRANSLATE") m = mul(m, [1, 0, 0, 1, op[1], op[2]]);
    else if (n === "ROTATE") {
      const t = (op[1] || 0) / 1024 * TAU;
      const c = Math.cos(t), s = Math.sin(t);
      m = mul(m, [c, s, -s, c, 0, 0]);
    } else if (n === "SCALE") m = mul(m, [(op[1] || 256) / 256, 0, 0, (op[2] || 256) / 256, 0, 0]);
    else if (n === "REPEAT") {
      // Copies are drawn with translate(i dx, i dy) then rotate(i drot); bound all of them cheaply.
      const body = bodyOf(op);
      if (body) {
        const count = Math.max(1, Math.min(100000, Number(op[1]) || 1));
        const [dx, dy, dr] = [Number(op[2]) || 0, Number(op[3]) || 0, Number(op[4]) || 0];
        const child = new Map();
        measure(body, m.slice(), `${id}.b`, child, poses, text);
        let base = null;
        for (const value of child.values()) base = union(base, value);
        for (const [key, value] of child) map.set(key, value);
        let box = base;
        if (base && count > 1) {
          if (!dr) {
            // Translation only: the union of all copies is the body bounds joined with the last copy's.
            const sx = dx * (count - 1), sy = dy * (count - 1);
            // A transformed (sheared or rotated) frame maps the shift through m; extents follow the mapped corners.
            const corners = [[0, 0], [base.w, 0], [0, base.h], [base.w, base.h]].map(([cx, cy]) => [base.x + cx + m[0] * sx + m[2] * sy, base.y + cy + m[1] * sx + m[3] * sy]);
            const xs = corners.map(p => p[0]), ys = corners.map(p => p[1]);
            box = union(base, { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) });
          } else if ((repeatBudget.left -= count) >= 0) {
            box = null;
            for (let k = 0; k < count; k++) {
              const t = dr * k / 1024 * TAU, c = Math.cos(t), sn = Math.sin(t);
              const copy = new Map();
              measure(body, mul(m, [c, sn, -sn, c, dx * k, dy * k]), `${id}.b`, copy, poses, { ...text, overlay: null });
              for (const value of copy.values()) box = union(box, value);
            }
          } else {
            // Too many rotated copies: bound in the REPEAT's local space by a circle around the local
            // rotation origin, then map that circle's bounding square through the parent transform m.
            const local = new Map();
            measure(body, [1, 0, 0, 1, 0, 0], id + ".b", local, poses, { ...text, overlay: null });
            let lb = null;
            for (const value of local.values()) lb = union(lb, value);
            lb = lb || { x: 0, y: 0, w: 0, h: 0 };
            const rad = Math.max(...[[lb.x, lb.y], [lb.x + lb.w, lb.y], [lb.x, lb.y + lb.h], [lb.x + lb.w, lb.y + lb.h]].map(([x, y]) => Math.hypot(x, y)))
              + Math.hypot(dx, dy) * (count - 1);
            const pts = [[-rad, -rad], [rad, -rad], [-rad, rad], [rad, rad]].map(([x, y]) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]]);
            const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
            box = { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
          }
        }
        if (box) map.set(id, box);
      }
    } else if (n === "SYMDEF") {
      const body = bodyOf(op);
      if (body) measure(body, m.slice(), `${id}.b`, map, poses, { ...text, overlay: null });
    } else {
      // Margin points in a text box contribute their positions only.
      if (margins && i >= ops.length - 2) {
        const [x, y] = apply(m, ...op[1]);
        map.set(id, { x, y, w: 0, h: 0 });
        continue;
      }
      const box = cornersOf(op, m, text);
      if (box) map.set(id, box);
    }
  }
}

function union(a, b) {
  if (!a) return b;
  if (!b) return a;
  const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y);
  const r = Math.max(a.x + a.w, b.x + b.w), bo = Math.max(a.y + a.h, b.y + b.h);
  return { x, y, w: r - x, h: bo - y };
}

// `pad` is the hit tolerance in drawing units (the editor passes about six
// screen pixels at the current zoom), so thin lines and small marks stay easy
// to pick.
// A drawing pass hidden by its LAYER flag (bit 0) is not drawn, so it cannot be picked.
function onHiddenLayer(doc, hit) {
  if (!hit || hit.chunk?.type !== "D") return false;
  const pass = hit.chunk.pass || 0;
  const entries = doc.canvas?.ops || doc.chunks.find(c => c.type === "H")?.ops || [];
  return entries.some(op => op[0] === "LAYER" && op[1] === pass && (op[2] & 1) !== 0);
}

export function hitStack(doc, x, y, hidden, pad = 4) {
  return [...boxes(doc)].reverse().filter(([id, box]) => {
    const hit=resolve(doc,id);
    if(!hit || hit.chunk.type!=="D" || hidden.has(id) || onHiddenLayer(doc, hit))return false;
    if(id.includes(".b") && (hit.op[0]!=="M3_DRAW" || [...hidden].some(parent=>id.startsWith(parent+"."))))return false;
    return x >= box.x - pad && y >= box.y - pad && x <= box.x + box.w + pad && y <= box.y + box.h + pad;
  }).map(([id]) => id);
}

export function hitsIn(doc, x, y, w, h) {
  const all = boxes(doc);
  const ids = [];
  for (const [id, box] of all) {
    if (box.x + box.w < x || box.x > x + w || box.y + box.h < y || box.y > y + h) continue;
    if (id.includes(".b")) continue;
    const resolved = resolve(doc, id);
    if (onHiddenLayer(doc, resolved)) continue;
    if (resolved && resolved.op && resolved.op[0] === "PUSH") ids.push(id);
    else if (resolved && resolved.op && (DRAW.has(resolved.op[0]) || ADDON_BOX_OPS.has(resolved.op[0])) && !insideGroup(doc, id)) ids.push(id);
  }
  return ids;
}

function insideGroup(doc, id) {
  const hit = resolve(doc, id);
  if (!hit) return false;
  const ops = hit.chunk.ops;
  for (let i = 0; i < hit.index; i++) {
    if (ops[i][0] !== "PUSH") continue;
    const [, end] = span(ops, i);
    if (hit.index > i && hit.index < end - 1) return true;
  }
  return false;
}

export function removeIds(doc, ids) {
  const byChunk = new Map();
  for (const id of ids) {
    const hit = resolve(doc, id);
    if (!hit || hit.list !== hit.chunk.ops) continue;
    const [a, b] = span(hit.list, hit.index);
    const key = hit.ci;
    if (!byChunk.has(key)) byChunk.set(key, []);
    byChunk.get(key).push([a, b]);
  }
  for (const [ci, ranges] of byChunk) {
    ranges.sort((p, q) => q[0] - p[0]);
    const ops = doc.chunks[ci].ops;
    let last = Infinity;
    for (const [a, b] of ranges) {
      if (b > last) continue;
      ops.splice(a, b - a);
      last = a;
    }
  }
}

export function duplicateIds(doc, ids, dx = 16, dy = 16) {
  const copies = [];
  for (const id of ids) {
    const hit = resolve(doc, id);
    if (!hit || hit.list !== hit.chunk.ops) continue;
    const [a, b] = span(hit.list, hit.index);
    copies.push({ ci: hit.ci, ops: JSON.parse(JSON.stringify(hit.list.slice(a, b))) });
  }
  for (const copy of copies) {
    if (copy.ops[0][0] === "PUSH") {
      const first = copy.ops[1];
      if (first?.[0] === "TRANSLATE") {
        first[1] += dx;
        first[2] += dy;
      } else {
        copy.ops.splice(1, 0, ["TRANSLATE", dx, dy]);
      }
    } else {
      shiftOps(copy.ops, dx, dy);
    }
    doc.chunks[copy.ci].ops.push(...copy.ops);
  }
}

function shiftOps(ops, dx, dy) {
  for (const op of ops) {
    const n = op[0];
    if (n === "TRANSLATE") { op[1] += dx; op[2] += dy; }
    else if (["MOVE", "LINE", "TEXT", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "QR", "CHART", "IMAGE", "MAPVIEW", "TABLE"].includes(n)) {
      op[1][0] += dx; op[1][1] += dy;
    } else if (n === "USE" || n==="M3_DRAW") { op[2][0] += dx; op[2][1] += dy; }
    else if (n === "POLYLINE" || n === "POLYGON") op[1].forEach((p) => { p[0] += dx; p[1] += dy; });
    else if (n === "XOP" && op[1] === 64 && op[2] && op[2].$hex) op[2].$hex = shiftDim(op[2].$hex, dx, dy);
    const body = bodyOf(op);
    if (body && n !== "SYMDEF") shiftOps(body, dx, dy);
  }
}

function shiftDim(hex, dx, dy) {
  const pts = linPoints(hex);
  if (pts.length < 2) return hex;
  return dimHex([pts[0][0] + dx, pts[0][1] + dy], [pts[1][0] + dx, pts[1][1] + dy]);
}

export function dimHex(a, b) {
  const o = [];
  const uPush = (v) => {
    v = Math.floor(v);
    while (v > 127) { o.push((v & 127) | 128); v = Math.floor(v / 128); }
    o.push(v & 127);
  };
  const sPush = (v) => uPush(v >= 0 ? v * 2 : (-v * 2 - 1));
  o.push(0, 0, 4 << 4, 1);
  sPush(a[0]); sPush(a[1]); sPush(0);
  sPush(b[0] - a[0]); sPush(b[1] - a[1]); sPush(0);
  return o.map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function groupIds(doc, ids) {
  const hits = ids.map((id) => resolve(doc, id)).filter((h) => h && h.list === h.chunk.ops);
  if (hits.length < 1) return null;
  const ci = hits[0].ci;
  if (hits.some((h) => h.ci !== ci)) return null;
  const ranges = hits.map((h) => span(h.list, h.index)).sort((a, b) => a[0] - b[0]);
  const ops = doc.chunks[ci].ops;
  const taken = [];
  for (const [a, b] of ranges) taken.push(...ops.slice(a, b));
  for (let i = ranges.length - 1; i >= 0; i--) ops.splice(ranges[i][0], ranges[i][1] - ranges[i][0]);
  const at = ranges[0][0];
  ops.splice(at, 0, ["PUSH"], ...taken, ["POP"]);
  return `c${ci}.o${at}`;
}

export function ungroup(doc, id) {
  const hit = resolve(doc, id);
  if (!hit || !hit.op || hit.op[0] !== "PUSH") return;
  const [a, b] = span(hit.list, hit.index);
  // Tool groups: never let the placement or a CLIP leak onto the objects that follow.
  const g = groupPlacement(doc, id);
  if (g) {
    const [, b2] = span(g.list, a);
    const prefix = g.list.slice(a + 1, g.end);
    const inner = g.list.slice(g.end, b2 - 1);
    let tx = 0, ty = 0, other = false;
    for (const op of prefix) {
      if (op[0] === "TRANSLATE") { tx += op[1] || 0; ty += op[2] || 0; }
      else if (op[0] === "ROTATE" ? op[1] : op[0] === "SCALE" ? (op[1] !== 256 || op[2] !== 256) : true) other = true;
    }
    const active = other || Boolean(tx || ty);
    // A bare REPEAT cannot be rotated or resized, so pattern pieces always stay wrapped.
    const wrapPiece = piece => active || piece[0]?.[0] === "REPEAT" ? [["PUSH"], ...cloneOps(prefix), ...piece, ["POP"]] : piece;
    let depth = 0, clipAt = -1;
    for (let k = 0; k < inner.length; k++) {
      if (inner[k][0] === "PUSH") depth++;
      else if (inner[k][0] === "POP") depth--;
      else if (depth === 0 && (inner[k][0] === "CLIP" || inner[k][0] === "CLIPRECT")) clipAt = k;
    }
    let out = [];
    if (clipAt >= 0) {
      // Like Release clip: drop the clip path and keep the clipped objects together.
      const rest = inner.slice(clipAt + 1);
      out = active ? [["PUSH"], ...cloneOps(prefix), ...rest, ["POP"]] : rest;
    } else {
      for (let k = 0; k < inner.length;) {
        const [x, y] = span(inner, k);
        out.push(...wrapPiece(inner.slice(x, y)));
        k = y;
      }
    }
    g.list.splice(a, b2 - a, ...out);
    return;
  }
  hit.list.splice(b - 1, 1);
  hit.list.splice(a, 1);
}
const cloneOps = v => JSON.parse(JSON.stringify(v));

export function userSymbolIds(doc) {
  const ids = [];
  for (const chunk of doc.chunks || []) {
    for (const op of chunk.ops || []) if (op[0] === "SYMDEF") ids.push(op[1]);
  }
  return ids;
}

export function nextUserId(doc) {
  const used = new Set(userSymbolIds(doc));
  for (let i = 1; i < 128; i++) if (!used.has(i)) return i;
  return null;
}

function symbolDefinitions(doc) {
  // A decoder resolves each USE with the definitions it has already read.
  const firstDraw = doc.chunks.findIndex(chunk => chunk.type === "D");
  const existing = doc.chunks.slice(0, firstDraw).find(chunk => chunk.type === "S");
  if (existing) return existing.ops;
  const chunk = { type: "S", ops: [], cmode: 0 };
  doc.chunks.splice(firstDraw, 0, chunk);
  return chunk.ops;
}

function symbolParts(ops) {
  let start = 0, end = ops.length;
  let cx = 0, cy = 0, rot = 0;
  // Factor out only the outer placement. Transforms after this prefix belong
  // to the drawing, including the placements of any nested group members.
  if (ops[0]?.[0] === "PUSH" && span(ops, 0)[1] === end && ops[end - 1][0] === "POP") {
    start++;
    end--;
    if (ops[start]?.[0] === "TRANSLATE") {
      [, cx, cy] = ops[start++];
    }
    if (ops[start]?.[0] === "ROTATE") rot = ops[start++][1];
  }
  return { cx, cy, rot, body: ops.slice(start, end) };
}

export function makeSymbol(doc, ids) {
  const id = nextUserId(doc);
  if (id == null) return null;
  const hits = ids.map(x => resolve(doc, x)).filter(h => h && h.list === h.chunk.ops && h.chunk.type === "D");
  if (!hits.length || hits.some(h => h.chunk !== hits[0].chunk)) return null;
  const chunk = hits[0].chunk;
  const ops = chunk.ops;
  const ranges = [];
  for (const range of hits.map(h => span(ops, h.index)).sort((a, b) => a[0] - b[0])) {
    if (!ranges.length || range[0] >= ranges[ranges.length - 1][1]) ranges.push(range);
  }
  const selected = ranges.flatMap(([a, b]) => ops.slice(a, b));
  let { cx, cy, rot, body } = symbolParts(selected);
  if (!body.length) return null;
  if (!cx && !cy && !rot) {
    // A group or loose geometry may use page coordinates. Give future copies
    // a local origin within the artwork without changing child transforms.
    const bounds = new Map();
    measure(body, [1, 0, 0, 1, 0, 0], "", bounds);
    let box = null;
    for (const part of bounds.values()) box = union(box, part);
    if (box) {
      cx = Math.round(box.x + box.w / 2);
      cy = Math.round(box.y + box.h / 2);
      if (cx || cy) body = [["TRANSLATE", -cx, -cy], ...body];
    }
  }
  symbolDefinitions(doc).push(["SYMDEF", id, body]);
  for (const [a, b] of [...ranges].reverse()) ops.splice(a, b - a);
  const at = ranges[0][0];
  const instance = objectOps(cx, cy, rot, [["USE", id, [0, 0], 16]]);
  if (ranges.length === 1 && selected[0][0] === "PUSH") instance[0] = selected[0];
  ops.splice(at, 0, ...instance);
  return { id, node: `c${doc.chunks.indexOf(chunk)}.o${at}` };
}

export function shapeKey(ops) {
  return JSON.stringify(symbolParts(ops).body);
}

export function repeatedKeys(doc) {
  const counts = new Map();
  for (const chunk of doc.chunks || []) {
    if (chunk.type !== "D") continue;
    const ops = chunk.ops || [];
    for (let i = 0; i < ops.length; i++) {
      if (ops[i][0] !== "PUSH") continue;
      const [a, b] = span(ops, i);
      const key = shapeKey(ops.slice(a, b));
      if (key && key !== "[]") counts.set(key, (counts.get(key) || 0) + 1);
      i = b - 1;
    }
  }
  return [...counts.entries()].filter(([, n]) => n > 1);
}

export function convertRepeats(doc, key) {
  const spots = [];
  for (const chunk of doc.chunks) {
    if (chunk.type !== "D") continue;
    const ops = chunk.ops;
    for (let i = 0; i < ops.length; i++) {
      if (ops[i][0] !== "PUSH") continue;
      const [a, b] = span(ops, i);
      if (shapeKey(ops.slice(a, b)) === key) spots.push({ ops, a, b, slice: ops.slice(a, b) });
      i = b - 1;
    }
  }
  if (spots.length < 2) return null;
  const sid = nextUserId(doc);
  if (sid == null) return null;
  const body = symbolParts(spots[0].slice).body;
  symbolDefinitions(doc).push(["SYMDEF", sid, body]);
  for (const spot of spots.reverse()) {
    const place = symbolParts(spot.slice);
    const wrapped = objectOps(place.cx, place.cy, place.rot, [["USE", sid, [0, 0], 16]]);
    wrapped[0] = spot.slice[0];
    spot.ops.splice(spot.a, spot.b - spot.a, ...wrapped);
  }
  return sid;
}


const GROUP_TRANSFORMS = new Set(["TRANSLATE", "ROTATE", "SCALE", "MATRIX"]);

// Tool groups (clip, pattern, Mirror/Skew wrapper), and any group holding one at any depth, carry their own placement right after PUSH:
// TRANSLATE c, ROTATE, SCALE, TRANSLATE -c. Returns where that placement is, upgrading older
// groups that lack it, or null when id is not a tool group.
function groupPlacement(doc, id) {
  const hit = resolve(doc, id);
  if (!hit || hit.op[0] !== "PUSH") return null;
  const [a, b] = span(hit.list, hit.index);
  const list = hit.list;
  let depth = 0, tool = false;
  for (let i = a + 1; i < b - 1; i++) {
    const n = list[i][0];
    if (n === "PUSH") depth++;
    else if (n === "POP") depth--;
    else if (n === "CLIP" || n === "CLIPRECT" || n === "REPEAT" || n === "MATRIX") tool = true;
  }
  if (!tool) return null;
  let end = a + 1;
  while (end < b - 1 && GROUP_TRANSFORMS.has(list[end][0])) end++;
  const pre = list.slice(a + 1, end);
  const placed = pre.length >= 4 && pre[0][0] === "TRANSLATE" && pre[1][0] === "ROTATE" && pre[2][0] === "SCALE" && pre[3][0] === "TRANSLATE";
  if (placed) return { list, a, end, rot: a + 2, scale: a + 3 };
  const box = boxes(doc).get(id);
  const cx = box ? Math.round(box.x + box.w / 2) : 0, cy = box ? Math.round(box.y + box.h / 2) : 0;
  list.splice(a + 1, 0, ["TRANSLATE", cx, cy], ["ROTATE", 0], ["SCALE", 256, 256], ["TRANSLATE", -cx, -cy]);
  return { list, a, end: end + 4, rot: a + 2, scale: a + 3 };
}

export function scaleSelection(doc, id, sx, sy) {
  const g = groupPlacement(doc, id);
  if (g) {
    // Resize the group through its own SCALE so clip paths, repeats and wrappers scale together.
    const sc = g.list[g.scale];
    sc[1] = Math.max(1, Math.round((sc[1] ?? 256) * sx));
    sc[2] = Math.max(1, Math.round((sc[2] ?? 256) * sy));
    return;
  }
  const hit = resolve(doc, id);
  if (!hit) return;
  const [a, b] = span(hit.list, hit.index);
  const slice = hit.list.slice(a, b);
  const inner = slice.filter((op) => !["PUSH", "POP", "TRANSLATE", "ROTATE"].includes(op[0]));
  for (const op of inner) scaleOp(op, sx, sy);
}

function scaleOp(op, sx, sy) {
  const n = op[0];
  if (n === "RECT" || n === "RRECT" || n === "IMAGE" || n === "CHART") {
    op[1][0] = Math.round(op[1][0] * sx);
    op[1][1] = Math.round(op[1][1] * sy);
    op[2] = Math.max(1, Math.round(op[2] * sx));
    if (op[3]) op[3] = Math.max(1, Math.round(op[3] * sy));
  } else if (n === "ELLIPSE") {
    op[2] = Math.max(1, Math.round(op[2] * sx));
    op[3] = Math.max(1, Math.round(op[3] * sy));
  } else if (n === "CIRCLE" || n === "ARC") {
    op[2] = Math.max(1, Math.round(op[2] * (sx + sy) / 2));
  } else if (n === "USE") {
    op[3] = Math.max(1, Math.round((op[3] || 16) * (sx + sy) / 2));
  } else if (n === "LINE" || n === "MOVE" || n === "TEXT") {
    op[1][0] = Math.round(op[1][0] * sx);
    op[1][1] = Math.round(op[1][1] * sy);
  } else if (n === "POLYLINE" || n === "POLYGON") {
    op[1].forEach((p) => { p[0] = Math.round(p[0] * sx); p[1] = Math.round(p[1] * sy); });
  } else if (n === "QR") {
    op[2] = Math.max(1, Math.round(op[2] * (sx + sy) / 2));
  } else if (n === "TABLE" && Array.isArray(op[2])) {
    op[1][0] = Math.round(op[1][0] * sx);
    op[1][1] = Math.round(op[1][1] * sy);
    op[2][1] = op[2][1].map((w) => Math.max(8, Math.round(w * sx)));
    op[2][2] = Math.max(6, Math.round(op[2][2] * sy));
  } else if (n.startsWith("P_")) {
    // Path points stay on the even quantum the path coder expects.
    const walk = (v) => {
      if (!Array.isArray(v)) return;
      if (v.length === 2 && typeof v[0] === "number" && typeof v[1] === "number") {
        v[0] = Math.round((v[0] * sx) / 2) * 2;
        v[1] = Math.round((v[1] * sy) / 2) * 2;
      } else v.forEach(walk);
    };
    op.slice(1).forEach(walk);
  }
}

export function setRotate(doc, id, units) {
  const g = groupPlacement(doc, id);
  if (g) { g.list[g.rot][1] = Math.round(units); return; }
  const hit = resolve(doc, id);
  if (!hit) return;
  const [a, b] = span(hit.list, hit.index);
  const rot = hit.list.slice(a, b).find((op) => op[0] === "ROTATE");
  if (rot) rot[1] = Math.round(units);
}

export function setTranslate(doc, id, x, y) {
  const hit = resolve(doc, id);
  if (!hit) return;
  const [a, b] = span(hit.list, hit.index);
  const tr = hit.list.slice(a, b).find((op) => op[0] === "TRANSLATE");
  if (tr) { tr[1] = Math.round(x); tr[2] = Math.round(y); }
  else shiftOps(hit.list.slice(a, b), Math.round(x), Math.round(y));
}

export function nudge(doc, ids, dx, dy) {
  const movedMaps = new Set(ids.map((id) => resolve(doc, id)?.op).filter((op) => op?.[0] === "MAPVIEW"));
  for (const id of ids) {
    const hit = resolve(doc, id);
    if (!hit) continue;
    const [a, b] = span(hit.list, hit.index);
    // A dimension payload may contain several measurements and unknown extensions.
    // Translate its projection without decoding or discarding any of those bytes.
    if (hit.op[0] === "XOP" && hit.op[1] === 64) {
      hit.list.splice(a, 1, ["PUSH"], ["TRANSLATE", dx, dy], hit.op, ["POP"]);
      continue;
    }
    const slice = hit.list.slice(a, b);
    const tr = slice.find((op) => op[0] === "TRANSLATE");
    if (tr && slice[0][0] === "PUSH") { tr[1] += dx; tr[2] += dy; }
    else if (slice[0][0] === "PUSH" && slice.some((op) => op[0].startsWith("P_"))) {
      // Freehand and other path groups move by gaining a group offset, so
      // every curve segment moves together without rewriting its points.
      hit.list.splice(a + 1, 0, ["TRANSLATE", dx, dy]);
    }
    else if (ADDON_BOX_OPS.has(hit.op[0]) && ADDON_MOVE) {
      const owner = ownerMapOp(hit);
      // The owning map carries its add-ons along, so skip them when it moves too.
      if (owner && !movedMaps.has(owner)) { const [ax, ay] = toParentDelta(doc, id, dx, dy); ADDON_MOVE(hit.op, owner, ax, ay); }
    }
    else {
      // A pin can be bare or wrapped with its label style. Move its geographic
      // anchor unless the selected map already carries it along.
      if (ADDON_MOVE) for (let i = a; i < b; i++) {
        if (hit.list[i][0] !== "GEOMARK") continue;
        const mapIndex = effectiveMapIndex(hit.list, i);
        const map = hit.list[mapIndex];
        if (!map || mapIndex >= a || movedMaps.has(map)) continue;
        const [ax, ay] = toParentDelta(doc, siblingId(id, i, hit.index), dx, dy);
        ADDON_MOVE(hit.list[i], map, ax, ay);
      }
      shiftOps(slice, dx, dy);
    }
  }
}

// The map in effect just before list[index], honouring PUSH/POP: a map inside a closed
// group no longer applies after its POP, while the map in effect before the PUSH does.
export function effectiveMapIndex(list, index) {
  let depth = 0;
  for (let i = index - 1; i >= 0; i--) {
    const name = list[i][0];
    if (name === "POP") depth++;
    else if (name === "PUSH") { if (depth) depth--; }
    else if (name === "MAPVIEW" && !depth) return i;
  }
  return -1;
}

function ownerMapOp(hit) {
  const i = effectiveMapIndex(hit.list, hit.index);
  return i >= 0 ? hit.list[i] : null;
}

export function reorder(doc, id, dir) {
  const hit = resolve(doc, id);
  if (!hit || hit.list !== hit.chunk.ops) return false;
  const [a, b] = span(hit.list, hit.index);
  const ops = hit.list;
  if (dir < 0) {
    if (a === 0) return false;
    let prev = a - 1;
    if (ops[prev][0] === "POP") {
      for (let i = prev; i >= 0; i--) if (ops[i][0] === "PUSH" && span(ops, i)[1] - 1 === prev) { prev = i; break; }
    }
    const block = ops.splice(a, b - a);
    ops.splice(prev, 0, ...block);
  } else {
    if (b >= ops.length) return false;
    const after = span(ops, b);
    const dest = after[1] - (b - a);
    const block = ops.splice(a, b - a);
    ops.splice(dest, 0, ...block);
  }
  return true;
}

export function filterHidden(doc, hidden) {
  if (!hidden || !hidden.size) return doc;
  const copy = clone(doc);
  const ids = [...hidden].filter((id) => !id.includes(".b"));
  const spans = ids.map((id) => {
    const hit = resolve(copy, id);
    return hit ? { ci: hit.ci, a: span(hit.list, hit.index)[0], b: span(hit.list, hit.index)[1] } : null;
  }).filter(Boolean).sort((p, q) => q.a - p.a);
  for (const item of spans) {
    copy.chunks[item.ci].ops.splice(item.a, item.b - item.a);
  }
  return copy;
}

export function symbolsInUse(doc) {
  const used = [];
  const walk = (ops) => {
    for (const op of ops || []) {
      if (op[0] === "USE") used.push(op[1]);
      if (op[0] === "SYMDEF") used.push(op[1]);
      const body = bodyOf(op);
      if (body) walk(body);
      if (op[0] === "PUSH") { /* children are siblings */ }
    }
  };
  for (const chunk of doc.chunks || []) walk(chunk.ops);
  return used;
}

export function findMap(doc, page = 0) {
  const pages = drawingPages(doc);
  for (const [i, chunk] of (doc.chunks || []).entries()) {
    if (chunk.type === "D" && pages[i] !== page) continue;
    for (const op of chunk.ops || []) if (op[0] === "MAPVIEW") return op;
  }
  return null;
}

export function lonLat(map, x, y) {
  const ox = map[1][0], oy = map[1][1], w = map[2], h = map[3];
  const la0 = map[4] / 1e5, lo0 = map[5] / 1e5, la1 = map[6] / 1e5, lo1 = map[7] / 1e5;
  const lon = lo0 + ((x - ox) / w) * (lo1 - lo0);
  const lat = la0 - ((y - oy) / h) * (la0 - la1);
  return [Math.round(lat * 1e5), Math.round(lon * 1e5)];
}

export function defaultMap(at) {
  return ["MAPVIEW", [at[0], at[1]], 640, 400, 4175000, -7286000, 4163000, -7260000, 0, 0];
}

const SYMBOL = 0.18;
const CAP = { 16: 85, 15: 128, 14: 170 };

export function airtime(byteLength, mode = 16) {
  const parity = 0;
  const lead = 2;
  const payload = byteLength >= 8 ? byteLength - 8 : byteLength;
  const app = payload + 1;
  const cap = (CAP[mode] || 85) - 5;
  const data = Math.max(1, Math.ceil(app / cap));
  const frames = data + parity;
  return { seconds: (lead + 7 * frames) * SYMBOL, data, frames, mode };
}

export function pngSize(bytes) {
  if (bytes.length > 24 && bytes[0] === 0x89 && bytes[1] === 0x50) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    return [view.getUint32(16), view.getUint32(20)];
  }
  return [64, 64];
}

export function toHex(bytes) {
  return [...bytes].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Transform in effect just before list[index], within that list and its enclosing groups.
function transformBefore(list, index) {
  let m = [1, 0, 0, 1, 0, 0];
  const stack = [];
  for (let i = 0; i < index && i < list.length; i++) {
    const op = list[i], n = op[0];
    if (n === "PUSH") stack.push(m.slice());
    else if (n === "POP") { if (stack.length) m = stack.pop(); }
    else if (n === "MATRIX") m = mul(m, [op[1] / 1024, op[2] / 1024, op[3] / 1024, op[4] / 1024, op[5], op[6]]);
    else if (n === "TRANSLATE") m = mul(m, [1, 0, 0, 1, op[1], op[2]]);
    else if (n === "ROTATE") { const t = (op[1] || 0) / 1024 * TAU, c = Math.cos(t), sn = Math.sin(t); m = mul(m, [c, sn, -sn, c, 0, 0]); }
    else if (n === "SCALE") m = mul(m, [(op[1] || 256) / 256, 0, 0, (op[2] || 256) / 256, 0, 0]);
  }
  return m;
}

// Map a drawing-space point into the parent coordinates of the op at id.
export function toParentPoint(doc, id, p) {
  if (!id) return p;
  const parts = id.split(".");
  let list = doc.chunks?.[Number(parts[0].slice(1))]?.ops;
  if (!list) return p;
  let m = [1, 0, 0, 1, 0, 0];
  let index = Number(parts[1].slice(1));
  for (const part of parts.slice(2)) {
    const op = list[index];
    if (!op) return p;
    const k = Number(part.slice(1));
    if (op[0] === "PUSH") { const [a] = span(list, index); index = a + 1 + k; }
    else {
      // PUSH shares its list with its children. Only accumulate when leaving a list.
      m = mul(m, transformBefore(list, index));
      list = bodyOf(op);
      if (!list) return p;
      index = k;
    }
  }
  return applyInverse(mul(m, transformBefore(list, index)), p);
}

function applyInverse(m, p) {
  const det = m[0] * m[3] - m[1] * m[2];
  if (!det) return p;
  const x = p[0] - m[4], y = p[1] - m[5];
  return [(m[3] * x - m[2] * y) / det, (m[0] * y - m[1] * x) / det];
}

// Map a drawing-space delta vector into the parent coordinates of the op at id
// (linear part only, so translation drops out).
export function toParentDelta(doc, id, dx, dy) {
  const [ox, oy] = toParentPoint(doc, id, [0, 0]);
  const [px, py] = toParentPoint(doc, id, [dx, dy]);
  return [px - ox, py - oy];
}

// Id of the op at index i in the same list as the op at id (nested PUSH/REPEAT paths kept).
export function siblingId(id, i, sourceIndex) {
  // A PUSH child index is relative to the opening PUSH in the shared list.
  return id.replace(/([ob])(\d+)$/, (_, kind, local) =>
    kind + (sourceIndex == null ? i : Number(local) + (i - sourceIndex)));
}
