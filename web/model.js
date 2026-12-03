import {mapStyle,topographic} from "./map-types.js";
// Document editing on the decoded SCRIBE op list. The file on disk is whatever encode() emits.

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

const componentBoxes = new Map();
export function setComponentBoxes(items) {
  for (const item of items) if (item.hex) componentBoxes.set(item.hex, item.box);
}

const DRAW = new Set(["MOVE", "LINE", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "TEXT", "POLYLINE", "POLYGON", "USE", "QR", "CHART", "IMAGE", "GEOMARK", "GEOPATH", "XOP"]);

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

export function pageSize(doc) {
  const h = (doc.chunks || []).find((c) => c.type === "H");
  return { w: (h && h.w) || 800, h: (h && h.h) || 500 };
}

export function clone(doc) {
  return JSON.parse(JSON.stringify(doc));
}

function drawIndex(doc) {
  let i = doc.chunks.findIndex((c) => c.type === "D");
  if (i < 0) {
    doc.chunks.push({ type: "D", pass: 0, ops: [], cmode: 0 });
    i = doc.chunks.length - 1;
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

export function appendOps(doc, ops) {
  let ci = drawIndex(doc);
  const geographic = ops.some(op => ["MAPVIEW", "GEOMARK", "GEOPATH"].includes(op[0]));
  // MAPVIEW clips subsequent drawing in this pass. Give page annotations their own pass.
  if (doc.chunks[ci].ops.some(op => op[0] === "MAPVIEW") && !geographic) {
    if (doc.chunks[ci + 1]?.type !== "D" || doc.chunks[ci + 1].ops.some(op => op[0] === "MAPVIEW")) {
      doc.chunks.splice(ci + 1, 0, {type:"D", pass:doc.chunks[ci].pass, ops:[], cmode:0});
    }
    ci++;
  }
  const list = doc.chunks[ci].ops;
  const start = list.length;
  list.push(...ops);
  noteCaps(doc);
  const index = ops[0]?.[0] === "MAPVIEW" && ops.length > 1 ? start + 1 : start;
  return `c${ci}.o${index}`;
}

function noteCaps(doc) {
  let caps = doc.caps | 1;
  const blob = JSON.stringify(doc.chunks);
  if (blob.includes('"MAPVIEW"') || blob.includes('"GEOMARK"') || blob.includes('"GEOPATH"')) caps |= 64;
  if (blob.includes('"IMAGE"')) caps |= 128;
  if (blob.includes('"CHART"') || blob.includes('"DATASET"')) caps |= 32;
  if (blob.includes('"SCHEM"')) caps |= 4096;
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
  if (!chunk || !parts[1]) return null;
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

export function buildTree(doc) {
  const roots = [];
  (doc.chunks || []).forEach((chunk, ci) => {
    const kids = walkOps(chunk.ops || [], `c${ci}.o`, "");
    roots.push({
      id: `c${ci}`,
      kind: "chunk",
      name: chunkLabel(chunk),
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

function walkOps(ops, idBase, nestBase) {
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
        bytes: estimateRange(ops.slice(a, b)),
        children: walkOps(inner, "", id),
        op,
      });
      i = b - 1;
      continue;
    }
    const body = bodyOf(op);
    const children = body ? walkOps(body, "", id) : [];
    out.push({
      id,
      kind: DRAW.has(op[0]) ? "draw" : "op",
      name: op[0],
      args: summary(op),
      bytes: estimateOp(op),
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
  if (n === "STROKE" || n === "FILL" || n === "WIDTH" || n === "TSIZE" || n === "TCOLOR") return String(op[1]);
  if (n === "QR") return String(op[4] || "").slice(0, 18);
  if (n === "MAPVIEW") return mapStyle(op).name;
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
  else if (op[0] === "IMAGE" || op[0] === "XOP") n += 4;
  else n += op.slice(1).flat(3).filter((v) => typeof v === "number").reduce((s, v) => s + varint(v), 0);
  return n;
}

function estimateRange(ops) {
  return ops.reduce((s, op) => s + estimateOp(op), 0);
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

export function effectParts(id) {
  const n=id-268435456;
  if(n<0 || n>=65536*131072)return null;
  return {source:Math.floor(n/131072),tint:Math.floor(n/65536)%2,slot:n%65536};
}

function cornersOf(op, m, style) {
  const n = op[0];
  const pts = [];
  const put = (x, y) => pts.push(apply(m, x, y));
  if (n === "SCHEM") {
    const box = componentBoxes.get(op[1]?.$hex);
    if (!box) return null;
    const [x,y,r,b] = box;
    put(x,y); put(r,y); put(r,b); put(x,b);
  } else if (n === "TEXT") {
    const [x,y] = op[1];
    const w = Math.max(4, [...String(op[2])].length * style.size * .85);
    const align = style.align & 3, vertical = (style.align >> 2) & 3;
    const left = x - (align === 1 ? w/2 : align === 2 ? w : 0);
    const top = y - style.size + (vertical === 1 ? style.size/2 : vertical === 2 ? style.size : 0);
    put(left,top); put(left+w,top); put(left+w,top+style.size+4); put(left,top+style.size+4);
  } else if (n === "RECT" || n === "RRECT" || n === "IMAGE" || n === "CHART") {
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
  } else if (n === "LINE" || n === "MOVE") {
    put(...op[1]);
  } else if (n.startsWith("P_") && n!=="P_END" && n!=="P_CLOSE") {
    const visit=value=>{
      if(!Array.isArray(value))return;
      if(value.length===2 && value.every(Number.isFinite))put(...value);
      else for(const item of value)visit(item);
    };
    for(const arg of op.slice(1))visit(arg);
  } else if (n === "POLYLINE" || n === "POLYGON") {
    for (const p of op[1] || []) put(p[0], p[1]);
  } else if (n === "USE") {
    const [x, y] = op[2];
    const scale = (op[3] || 16) / 16;
    const source=(style.effects && effectParts(op[1])?.source) || op[1];
    const b = style.symbols?.get(source) || ((source>=20000 && source<=20708) || (source>=20710 && source<=20760) ? {x:-24,y:-16,w:48,h:32} : {x:-32,y:-32,w:64,h:64});
    for (const px of [b.x, b.x+b.w]) for (const py of [b.y, b.y+b.h]) put(x+px*scale, y+py*scale);
  } else if (n === "GEOMARK" && style.map && mapStyle(style.map).projection <= 1) {
    const [x,y] = mapPoint(style.map,op[1],op[2]);
    put(x-5,y-7); put(x+8,y+5);
  } else if (n === "MAPVIEW") {
    const [x, y] = op[1];
    put(x, y); put(x + op[2], y + op[3]);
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

  return { x: x0, y: y0, w: Math.max(8, x1 - x0), h: Math.max(8, y1 - y0) };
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

export function objectBounds(ops,doc=null) {
  if(doc) {
    const chunks=[...doc.chunks.filter(c=>c.type==="H" || c.type==="S"),{type:"D",ops}];
    const prefix="c"+(chunks.length-1)+".o";
    return [...boxes({chunks})].filter(([id])=>id.startsWith(prefix)).map(([,bounds])=>bounds).reduce(union,null);
  }
  const result=new Map();
  measure(ops,[1,0,0,1,0,0],"",result);
  return [...result.values()].reduce(union,null);
}

export function boxes(doc) {
  const map = new Map();
  const symbols = new Map();
  (doc.chunks || []).forEach((chunk, ci) => {
    const style = {size:20, align:0, symbols, effects:doc.chunks[0]?.ops?.some(op=>op[0]==="REQLIB" && op[1]===14 && op[3]?.$hex==="9c41dffe")};
    if (chunk.type === "S") {
      for (const op of chunk.ops || []) if (op[0] === "SYMDEF") {
        const shapes = new Map();
        measure(op[2], [1,0,0,1,0,0], "", shapes, {...style});
        const bounds = [...shapes.values()].reduce(union, null);
        if (bounds) symbols.set(op[1],bounds);
      }
      return;
    }
    if (chunk.type === "r") return;
    measure(chunk.ops || [], [1, 0, 0, 1, 0, 0], `c${ci}.o`, map, style);
  });
  return map;
}

function measure(ops, m, idBase, map, style = {size:20, align:0}) {
  const stack = [];
  for (let i = 0; i < ops.length; i++) {
    const op = ops[i];
    const id = `${idBase}${i}`;
    const n = op[0];
    if (n === "PUSH") {
      stack.push(m.slice());
      const [a, b] = span(ops, i);
      const child = new Map();
      measure(ops.slice(a + 1, b - 1), m.slice(), `${id}.b`, child, {...style});
      let box = null;
      for (const value of child.values()) box = union(box, value);
      if (box) map.set(id, box);
      for (const [k, v] of child) map.set(k, v);
      i = b - 1;
      m = stack.pop();
      continue;
    }
    if (n === "POP") continue;
    if (n === "TSIZE") style.size = op[1];
    else if (n === "TALIGN") style.align = op[1];
    else if (n === "TRANSLATE") m = mul(m, [1, 0, 0, 1, op[1], op[2]]);
    else if (n === "ROTATE") {
      const t = (op[1] || 0) / 1024 * TAU;
      const c = Math.cos(t), s = Math.sin(t);
      m = mul(m, [c, s, -s, c, 0, 0]);
    } else if (n === "SCALE") m = mul(m, [(op[1] || 256) / 256, 0, 0, (op[2] || 256) / 256, 0, 0]);
    else if (n === "SYMDEF" || n === "REPEAT") {
      const body = bodyOf(op);
      if (body) measure(body, m.slice(), `${id}.b`, map);
    } else {
      if (n === "MAPVIEW") style.map=op;
      const box = cornersOf(op, m, style);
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

export function hitStack(doc, x, y, hidden) {
  return [...boxes(doc)].reverse().filter(([id,box]) =>
    !id.includes(".b") && !hidden?.has(id) &&
    x >= box.x-4 && y >= box.y-4 && x <= box.x+box.w+4 && y <= box.y+box.h+4
  ).map(([id]) => id);
}

export function hitsIn(doc, x, y, w, h) {
  const all = boxes(doc);
  const ids = [];
  for (const [id, box] of all) {
    if (box.x + box.w < x || box.x > x + w || box.y + box.h < y || box.y > y + h) continue;
    if (id.includes(".b")) continue;
    const resolved = resolve(doc, id);
    if (resolved && resolved.op && resolved.op[0] === "PUSH") ids.push(id);
    else if (resolved && resolved.op && DRAW.has(resolved.op[0]) && !insideGroup(doc, id)) ids.push(id);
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
  return copies.map(copy => {
    const ops = doc.chunks[copy.ci].ops;
    const id = `c${copy.ci}.o${ops.length}`;
    ops.push(...copy.ops);
    nudge(doc, [id], dx, dy);
    return id;
  });
}

function shiftOps(ops, dx, dy) {
  for (const op of ops) {
    const n = op[0];
    if (n === "TRANSLATE") { op[1] += dx; op[2] += dy; }
    else if (["MOVE", "LINE", "TEXT", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "QR", "CHART", "IMAGE", "MAPVIEW"].includes(n)) {
      op[1][0] += dx; op[1][1] += dy;
    } else if (n === "USE") { op[2][0] += dx; op[2][1] += dy; }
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
  const bounds = boxes(doc);
  const box = ids.map(id => bounds.get(id)).filter(Boolean).reduce(union, null);
  const cx = box ? Math.round(box.x + box.w/2) : 0;
  const cy = box ? Math.round(box.y + box.h/2) : 0;
  const taken = [["TRANSLATE", -cx, -cy]];
  for (const [a, b] of ranges) {
    if (ops[a][0] === "PUSH") taken.push(...ops.slice(a,b));
    else taken.push(["PUSH"], ...ops.slice(a,b), ["POP"]);
  }
  for (let i = ranges.length - 1; i >= 0; i--) ops.splice(ranges[i][0], ranges[i][1] - ranges[i][0]);
  const at = ranges[0][0];
  ops.splice(at, 0, ...objectOps(cx, cy, 0, taken));
  return `c${ci}.o${at}`;
}

export function ungroup(doc, id) {
  const hit = resolve(doc, id);
  if (!hit || !hit.op || hit.op[0] !== "PUSH") return;
  const [a, b] = span(hit.list, hit.index);
  const inner = hit.list.slice(a + 1, b - 1);
  const first = inner.findIndex(op => op[0] === "PUSH");
  if (first < 0) return;
  const transforms = inner.slice(0, first);
  if (!transforms.every(op => ["TRANSLATE", "ROTATE", "SCALE"].includes(op[0]))) return;
  const children = [];
  for (let i = first; i < inner.length;) {
    if (inner[i][0] !== "PUSH") return;
    const end = span(inner, i)[1];
    children.push(...inner.slice(i, i + 1), ...clone(transforms), ...inner.slice(i + 1, end));
    i = end;
  }
  hit.list.splice(a, b - a, ...children);
}

export function symbolDefinitions(doc) {
  const firstDrawing = drawIndex(doc);
  let chunk = doc.chunks.slice(0,firstDrawing).find(c => c.type === "S");
  if (!chunk) {
    chunk = {type:"S", ops:[], cmode:0};
    doc.chunks.splice(firstDrawing, 0, chunk);
  }
  return chunk;
}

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

export function makeSymbol(doc, ids) {
  const id = nextUserId(doc);
  if (id == null) return null;
  const hits = ids.map((x) => resolve(doc, x)).filter((h) => h && h.list === h.chunk.ops);
  if (!hits.length) return null;
  const ci = hits[0].ci;
  const ranges = hits.map((h) => span(h.list, h.index)).sort((a, b) => a[0] - b[0]);
  const ops = doc.chunks[ci].ops;
  if (hits.some(hit => hit.ci !== ci)) return null;
  const anchor = placement(ops.slice(...ranges[0]));
  const cx = anchor?.cx || 0, cy = anchor?.cy || 0;
  const body = [["TRANSLATE", -cx, -cy]];
  for (const [a, b] of ranges) body.push(...clone(ops.slice(a, b)));
  const sym = symbolDefinitions(doc);
  sym.ops.push(["SYMDEF", id, body]);
  for (let i = ranges.length - 1; i >= 0; i--) ops.splice(ranges[i][0], ranges[i][1] - ranges[i][0]);
  const at = ranges[0][0];
  const wrapped = objectOps(cx, cy, 0, [["USE", id, [0, 0], 16]]);
  ops.splice(at, 0, ...wrapped);
  return { id, node: `c${doc.chunks.indexOf(hits[0].chunk)}.o${at}` };
}

function placement(ops) {
  if (ops[0]?.[0] !== "PUSH") return null;
  const tr = ops[1]?.[0] === "TRANSLATE" ? ops[1] : null;
  const rot = ops[tr ? 2 : 1];
  return {cx:tr?.[1] || 0, cy:tr?.[2] || 0, rot:rot?.[0] === "ROTATE" ? rot[1] : 0};
}

function innerDrawing(ops) {
  if (ops[0]?.[0] === "PUSH") {
    let start = 1;
    if (ops[start]?.[0] === "TRANSLATE") start++;
    if (ops[start]?.[0] === "ROTATE") start++;
    return ops.slice(start, span(ops, 0)[1] - 1);
  }
  return ops;
}

export function shapeKey(ops) {
  const inner = innerDrawing(ops);
  return JSON.stringify(inner);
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
  const body = innerDrawing(spots[0].slice);
  const sym = symbolDefinitions(doc);
  sym.ops.push(["SYMDEF", sid, JSON.parse(JSON.stringify(body))]);
  for (const spot of spots.reverse()) {
    const place = placement(spot.slice) || { cx: 40, cy: 40, rot: 0 };
    const wrapped = objectOps(place.cx, place.cy, place.rot, [["USE", sid, [0, 0], 16]]);
    spot.ops.splice(spot.a, spot.b - spot.a, ...wrapped);
  }
  return sid;
}

export function scaleSelection(doc, id, sx, sy) {
  const hit = resolve(doc, id);
  if (!hit) return;
  const [a, b] = span(hit.list, hit.index);
  const slice = hit.list.slice(a, b);
  if (slice.slice(1).some(op => op[0] === "PUSH")) {
    const at = a + 1 + Number(slice[1]?.[0] === "TRANSLATE") + Number(slice[2]?.[0] === "ROTATE");
    if (hit.list[at]?.[0] !== "SCALE") hit.list.splice(at, 0, ["SCALE",256,256]);
    const scale = hit.list[at];
    scale[1] = Math.round(scale[1] * sx);
    scale[2] = Math.round(scale[2] * sy);
    return;
  }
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
  } else if (n === "TSIZE") {
    op[1] = Math.max(1, Math.min(255, Math.round(op[1] * (sx + sy) / 2)));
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
  } else if (n.startsWith("P_") && n!=="P_END" && n!=="P_CLOSE") {
    const visit=value=>{
      if(!Array.isArray(value))return;
      if(value.length===2 && value.every(Number.isFinite))put(...value);
      else for(const item of value)visit(item);
    };
    for(const arg of op.slice(1))visit(arg);
  } else if (n === "POLYLINE" || n === "POLYGON") {
    op[1].forEach((p) => { p[0] = Math.round(p[0] * sx); p[1] = Math.round(p[1] * sy); });
  } else if (n === "QR") {
    op[2] = Math.max(1, Math.round(op[2] * (sx + sy) / 2));
  }
}

export function setRotate(doc, id, units) {
  const hit = resolve(doc, id);
  if (!hit) return;
  const [a, b] = span(hit.list, hit.index);
  const rot = hit.list.slice(a, b).find((op) => op[0] === "ROTATE");
  if (rot) rot[1] = Math.round(units);
  else if (hit.op[0] === "USE") {
    const [,symbol,[x,y],scale] = hit.op;
    hit.list.splice(a,1,...objectOps(x,y,units,[["USE",symbol,[0,0],scale]]));
  }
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
    if (hit.op[0] === "GEOMARK") {
      const map = hit.list.slice(0,a).findLast(op=>op[0]==="MAPVIEW");
      if (map && mapStyle(map).projection <= 1) {
        const [x,y]=mapPoint(map,hit.op[1],hit.op[2]);
        [hit.op[1],hit.op[2]]=lonLat(map,x+dx,y+dy);
      }
      continue;
    }
    const slice = hit.list.slice(a, b);
    if (slice[0][0] === "PUSH") {
      const tr = slice[1];
      if (tr?.[0] === "TRANSLATE") { tr[1] += dx; tr[2] += dy; }
      else hit.list.splice(a + 1, 0, ["TRANSLATE", dx, dy]);
    }
    else shiftOps(slice, dx, dy);
  }
}

export function reorder(doc, id, dir) {
  const hit = resolve(doc, id);
  if (!hit || hit.list !== hit.chunk.ops) return;
  const [a, b] = span(hit.list, hit.index);
  const ops = hit.list;
  if (dir < 0) {
    if (a === 0) return;
    let prev = a - 1;
    if (ops[prev][0] === "POP") {
      for (let i = prev; i >= 0; i--) if (ops[i][0] === "PUSH" && span(ops, i)[1] - 1 === prev) { prev = i; break; }
    }
    const block = ops.splice(a, b - a);
    ops.splice(prev, 0, ...block);
    return `c${hit.ci}.o${prev}`;
  } else {
    if (b >= ops.length) return;
    const after = span(ops, b);
    const dest = after[1] - (b - a);
    const block = ops.splice(a, b - a);
    ops.splice(dest, 0, ...block);
    return `c${hit.ci}.o${dest}`;
  }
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

export function findMap(doc) {
  for (const chunk of doc.chunks || []) {
    for (const op of chunk.ops || []) if (op[0] === "MAPVIEW") return op;
  }
  return null;
}

function latitudeUnit(lat, projection) {
  if (projection !== 1) return lat;
  return Math.asinh(Math.tan(Math.max(-85.05,Math.min(85.05,lat))*Math.PI/180));
}

function mapPoint(map,lat,lon) {
  const {projection}=mapStyle(map);
  const top=latitudeUnit(map[4]/1e5,projection), bottom=latitudeUnit(map[6]/1e5,projection);
  return [map[1][0]+map[2]*(lon-map[5])/(map[7]-map[5]),
          map[1][1]+map[3]*(latitudeUnit(lat/1e5,projection)-top)/(bottom-top)];
}

export function lonLat(map, x, y) {
  const {projection}=mapStyle(map);
  const top=latitudeUnit(map[4]/1e5,projection), bottom=latitudeUnit(map[6]/1e5,projection);
  const v=top+(bottom-top)*(y-map[1][1])/map[3];
  const lat=projection===1 ? Math.atan(Math.sinh(v))*180/Math.PI : v;
  return [Math.round(lat*1e5), Math.round(map[5]+(map[7]-map[5])*(x-map[1][0])/map[2])];
}

export function defaultMap(at) {
  return ["MAPVIEW", [at[0], at[1]], 640, 400, Math.round(36.6e5), Math.round(-83.2e5), Math.round(35.9e5), Math.round(-82.2e5), topographic.projection, topographic.id];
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

export function toHex(bytes) {
  return [...bytes].map((b) => b.toString(16).padStart(2, "0")).join("");
}
