// View/Edit for the same SCRIBE document. The drawing is the decoded op list;
// Save encodes it with the core so an untouched file comes back byte for byte.

import * as dicts from "./dicts.js";

const PALETTE = ["#000000", "#ffffff", "#808080", "#c0c0c0", "#ff0000", "#800000", "#ffff00", "#808000",
  "#00ff00", "#008000", "#00ffff", "#008080", "#0000ff", "#000080", "#ff00ff", "#800080"];
const TOOLS = [
  ["select", "Select"], ["pan", "Pan"], ["line", "Line"], ["polyline", "Polyline"],
  ["rect", "Rect"], ["ellipse", "Ellipse"], ["arc", "Arc"], ["text", "Text"],
  ["arrow", "Arrow"], ["icon", "Icon"], ["pin", "Pin"], ["path", "Path"],
  ["chart", "Chart"], ["qr", "QR"], ["image", "Image"], ["dim", "Dim"],
];

const editor = {
  mode: "view",
  doc: null,
  dirty: false,
  undo: [],
  redo: [],
  tool: "select",
  snap: true,
  grid: 8,
  fill: 0,
  stroke: 1,
  width: 2,
  layer: 0,
  hidden: new Set(),
  selected: null,
  draft: null,
  thread: [],
  underBytes: null,
  icon: 128,
};

let api = null;
const $ = (id) => document.getElementById(id);

export function bind(coreApi) {
  api = coreApi;
  buildTools();
  $("mode").onclick = () => setMode(editor.mode === "edit" ? "view" : "edit");
  $("newdoc").onclick = () => newDocument();
  $("undo").onclick = () => undo();
  $("redo").onclick = () => redo();
  $("del").onclick = () => removeSelected();
  $("snap").onchange = () => { editor.snap = $("snap").checked; paintOverlay(); };
  $("grid").onchange = () => { editor.grid = Math.max(1, Number($("grid").value) || 8); paintOverlay(); };
  $("add-layer").onclick = () => addLayer();
  $("reply").onclick = () => spawn(0);
  $("annotate").onclick = () => spawn(2);
  $("share").onclick = () => share();
  $("lookup").addEventListener("input", onLookup);
  $("lookup-custom").onclick = () => keepWording();
  $("dict-update").onclick = () => runUpdate();
  $("tn-pack").onclick = () => downloadTennessee();
  loadTemplates();
  loadStarter();
  $("make-card").onclick = () => makeCard();
  dicts.load().catch(() => {});
  window.addEventListener("keydown", onKey);
}

export function onOpened() {
  if (!api.current) return;
  try {
    editor.doc = api.docOf(api.current.bytes);
    editor.dirty = false;
    editor.undo = [];
    editor.redo = [];
    editor.hidden = new Set();
    editor.selected = null;
    editor.underBytes = null;
    editor.layer = Math.max(0, editor.doc.chunks.findIndex((c) => c.type === "D"));
  } catch (e) {
    editor.doc = null;
  }
  paintAccount(api.current.bytes);
  paintLayers();
  paintThread();
  paintOverlay();
  dicts.paint($("viewport").querySelector("svg"), editor.doc).catch(() => {});
}

export function editing() { return editor.mode === "edit"; }
export function toolIsPan() { return editor.tool === "pan"; }

export function pointerDown(e) {
  if (editor.mode !== "edit" || editor.tool === "pan" || e.button !== 0 || e.altKey) return false;
  if (!editor.doc) newDocument();
  const p = canvasPoint(e);
  if (editor.tool === "select") {
    editor.selected = hit(p);
    editor.draft = { kind: "move", a: p, b: p, sel: editor.selected };
    if (editor.selected) editor.layer = editor.selected.ci;
    paintOverlay();
    return true;
  }
  if (editor.tool === "polyline" || editor.tool === "path") {
    if (!editor.draft || editor.draft.kind !== editor.tool) editor.draft = { kind: editor.tool, pts: [] };
    editor.draft.pts.push(p);
    paintOverlay();
    return true;
  }
  if (editor.tool === "arc") {
    if (!editor.draft || editor.draft.kind !== "arc") editor.draft = { kind: "arc", pts: [] };
    editor.draft.pts.push(p);
    if (editor.draft.pts.length === 3) commitArc(editor.draft.pts);
    else paintOverlay();
    return true;
  }
  if (editor.tool === "dim") {
    if (!editor.draft || editor.draft.kind !== "dim") editor.draft = { kind: "dim", pts: [] };
    editor.draft.pts.push(p);
    if (editor.draft.pts.length === 2) commitDim(editor.draft.pts[0], editor.draft.pts[1]);
    else paintOverlay();
    return true;
  }
  if (editor.tool === "text") { placeText(p); return true; }
  if (editor.tool === "pin") { placePin(p); return true; }
  if (editor.tool === "icon") { placeIcon(p); return true; }
  if (editor.tool === "qr") { placeQr(p); return true; }
  if (editor.tool === "chart") { placeChart(p); return true; }
  if (editor.tool === "image") { placeImage(p); return true; }
  editor.draft = { kind: editor.tool, a: p, b: p };
  paintOverlay();
  return true;
}

export function pointerMove(e) {
  if (!editor.draft || !editor.draft.a) return false;
  editor.draft.b = canvasPoint(e);
  paintOverlay();
  return true;
}

export function pointerUp(e) {
  const d = editor.draft;
  if (!d) return false;
  // A short touch drag can finish before the browser delivers its last pointermove.
  if (d.a) d.b = canvasPoint(e);
  if (d.kind === "move") {
    const dx = d.b[0] - d.a[0], dy = d.b[1] - d.a[1];
    if (d.sel && (dx || dy)) moveOp(d.sel, dx, dy);
    editor.draft = null;
    paintOverlay();
    return true;
  }
  if (d.kind === "line" || d.kind === "arrow" || d.kind === "rect" || d.kind === "ellipse") {
    if (d.a[0] !== d.b[0] || d.a[1] !== d.b[1]) commitBox(d.kind, d.a, d.b);
    else { editor.draft = null; paintOverlay(); }
    return true;
  }
  return false;
}

export function cancelGesture() { editor.draft = null; paintOverlay(); }

export function finishGesture() {
  const d = editor.draft;
  if (!d) return;
  if (d.kind === "polyline" && d.pts && d.pts.length >= 2) {
    touch();
    ops().push(...paint(), ["POLYLINE", d.pts.map((p) => [p[0], p[1]])]);
    editor.draft = null;
    refresh();
  } else if (d.kind === "path" && d.pts && d.pts.length >= 2) {
    placePath(d.pts);
  }
}

function buildTools() {
  const row = $("tool-row");
  for (const [id, label] of TOOLS) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.dataset.tool = id;
    b.onclick = () => { editor.tool = id; markTool(); if (id !== "polyline" && id !== "path" && id !== "arc" && id !== "dim") editor.draft = null; paintOverlay(); };
    row.appendChild(b);
  }
  const sw = $("swatches");
  const none = document.createElement("button");
  none.type = "button"; none.textContent = "none"; none.title = "No fill";
  none.onclick = () => { editor.fill = 0; };
  sw.appendChild(none);
  PALETTE.forEach((c, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "swatch";
    b.style.background = c;
    b.title = "Colour " + c;
    b.setAttribute("aria-label", b.title);
    b.onclick = (e) => { if (e.shiftKey || $("paint-target")?.value === "fill") editor.fill = i + 1; else editor.stroke = i + 1; };
    sw.appendChild(b);
  });
  markTool();
}

function markTool() {
  document.querySelectorAll("#tool-row button").forEach((b) => b.classList.toggle("on", b.dataset.tool === editor.tool));
  $("stage").classList.toggle("editing", editor.mode === "edit" && editor.tool !== "pan");
}

function setMode(mode) {
  editor.mode = mode;
  $("tools").hidden = mode !== "edit";
  $("mode").textContent = mode === "edit" ? "View" : "Edit";
  $("mode-label").textContent = mode === "edit" ? "editor" : "viewer";
  markTool();
  paintOverlay();
  if (mode === "edit" && !editor.doc && api.current) onOpened();
  if (mode === "edit" && !editor.doc) newDocument();
}

function blank(w, h) {
  return {
    form: "file", version: 1, caps: 1, libset: 1, libs: [], warnings: [], undecodable: [], reject: null,
    chunks: [
      { type: "H", w, h, bg: 0xffffff, ops: [], cmode: 0 },
      { type: "D", pass: 0, ops: [], cmode: 0 },
    ],
  };
}

function newDocument() {
  editor.doc = blank(800, 500);
  editor.dirty = true;
  editor.undo = [];
  editor.redo = [];
  editor.hidden = new Set();
  editor.layer = 1;
  editor.underBytes = null;
  editor.selected = null;
  if (!api.current) api.current = { bytes: new Uint8Array(), extra: null, name: "drawing", view: null };
  api.current.name = "drawing";
  setMode("edit");
  refresh();
}

function drawChunks() {
  return editor.doc.chunks.map((c, i) => ({ c, i })).filter((x) => x.c.type === "D");
}

function activeDraw() {
  const ds = drawChunks();
  if (!ds.length) {
    editor.doc.chunks.push({ type: "D", pass: 0, ops: [], cmode: 0 });
    editor.layer = editor.doc.chunks.length - 1;
    return editor.doc.chunks[editor.layer];
  }
  const hit = ds.find((d) => d.i === editor.layer) || ds[ds.length - 1];
  editor.layer = hit.i;
  return hit.c;
}

function ops() { return activeDraw().ops; }

function paint() {
  return [["FILL", editor.fill], ["STROKE", editor.stroke], ["WIDTH", editor.width]];
}

function touch() {
  editor.undo.push(JSON.stringify(editor.doc));
  if (editor.undo.length > 80) editor.undo.shift();
  editor.redo = [];
  editor.dirty = true;
}

function undo() {
  if (!editor.undo.length) return;
  editor.selected = null;
  editor.redo.push(JSON.stringify(editor.doc));
  editor.doc = JSON.parse(editor.undo.pop());
  editor.dirty = true;
  refresh();
}
function redo() {
  if (!editor.redo.length) return;
  editor.selected = null;
  editor.undo.push(JSON.stringify(editor.doc));
  editor.doc = JSON.parse(editor.redo.pop());
  editor.dirty = true;
  refresh();
}

function addLayer() {
  if (!editor.doc) return;
  touch();
  editor.doc.chunks.push({ type: "D", pass: 0, ops: [], cmode: 0 });
  editor.layer = editor.doc.chunks.length - 1;
  refresh();
}

function commitBox(kind, a, b) {
  touch();
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  const w = Math.abs(b[0] - a[0]), h = Math.abs(b[1] - a[1]);
  const list = ops();
  if (kind === "line") list.push(...paint(), ["MOVE", [a[0], a[1]]], ["LINE", [b[0], b[1]]]);
  else if (kind === "arrow") list.push(...paint(), ["MARKERS", 0, 1, 14], ["MOVE", [a[0], a[1]]], ["LINE", [b[0], b[1]]], ["MARKERS", 0, 0, 0]);
  else if (kind === "rect") list.push(...paint(), ["RECT", [x, y], w, h]);
  else if (kind === "ellipse") list.push(...paint(), ["ELLIPSE", [x + w / 2, y + h / 2], Math.max(w / 2, 1), Math.max(h / 2, 1)]);
  editor.draft = null;
  refresh();
}

function commitArc(pts) {
  const [c, s, e] = pts;
  const r = Math.max(1, Math.hypot(s[0] - c[0], s[1] - c[1]));
  const ang = (p) => Math.atan2(p[1] - c[1], p[0] - c[0]);
  let sweep = ang(e) - ang(s);
  if (sweep < 0) sweep += Math.PI * 2;
  const u = (a) => Math.round(a / (Math.PI * 2) * 1024);
  touch();
  ops().push(...paint(), ["ARC", [c[0], c[1]], Math.round(r), u(ang(s)), Math.max(1, u(sweep))]);
  editor.draft = null;
  refresh();
}

function commitDim(a, b) {
  touch();
  const payload = dimBytes(a, b);
  ops().push(["XOP", 64, { $hex: hex(payload) }]);
  editor.draft = null;
  const mm = Math.hypot(b[0] - a[0], b[1] - a[1]);
  $("dim-readout").textContent = `Dimension ${mm.toFixed(0)} mm, measured from the two anchors.`;
  refresh();
}

async function textEntry(label, value = "") {
  const dialog = $("text-entry");
  if (!dialog) return prompt(label, value);
  $("text-label").textContent = label;
  $("object-text").value = value;
  dialog.returnValue = "cancel";
  dialog.showModal();
  $("object-text").focus();
  return new Promise(resolve => dialog.addEventListener("close", () =>
    resolve(dialog.returnValue === "apply" ? $("object-text").value : null), {once:true}));
}

async function placeText(p) {
  const t = await textEntry("Drawing text");
  if (!t) return;
  touch();
  ops().push(["TSIZE", 18], ["TCOLOR", editor.stroke || 1], ["TEXT", [p[0], p[1]], t]);
  refresh();
}

function placeIcon(p) {
  touch();
  ops().push(["USE", editor.icon, [p[0], p[1]], 16]);
  editor.icon = editor.icon >= 135 ? 128 : editor.icon + 1;
  refresh();
}

async function placeQr(p) {
  const t = await textEntry("QR text", "K4MBD");
  if (!t) return;
  touch();
  ops().push(["QR", [p[0], p[1]], 96, 1, t]);
  refresh();
}

function placeChart(p) {
  touch();
  let rec = editor.doc.chunks.find((c) => c.type === "r");
  if (!rec) {
    rec = { type: "r", ops: [], cmode: 0 };
    editor.doc.chunks.push(rec);
  }
  if (!rec.ops.some((o) => o[0] === "DATASET" && o[1] === 1)) {
    rec.ops.push(["DATASET", 1, [[10, 0]], [["S", [1, 3, 2, 5, 4, 3]]]]);
  }
  ops().push(["CHART", [p[0], p[1]], 180, 110, 1, 16]);
  refresh();
}

function placeImage(p) {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = "image/png,image/jpeg";
  input.onchange = async () => {
    const f = input.files && input.files[0];
    if (!f) return;
    const bytes = new Uint8Array(await f.arrayBuffer());
    const png = bytes[0] === 0x89 && bytes[1] === 0x50;
    let w = 160, h = 120;
    if (png && bytes.length > 24) {
      const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      w = dv.getUint32(16); h = dv.getUint32(20);
      const s = 200 / Math.max(w, h);
      if (s < 1) { w = Math.round(w * s); h = Math.round(h * s); }
    }
    touch();
    ops().push(["IMAGE", [p[0], p[1]], w, h, png ? 1 : 2, { $hex: hex(bytes) }]);
    refresh();
  };
  input.click();
}

function ensureMap(at) {
  for (const c of editor.doc.chunks) {
    for (const op of c.ops || []) if (op[0] === "MAPVIEW") return op;
  }
  const op = ["MAPVIEW", [at[0], at[1]], 640, 400, Math.round(36.6e5), Math.round(-83.2e5), Math.round(35.9e5), Math.round(-82.2e5), 0, 1];
  ops().push(op);
  return op;
}

function lonLat(op, p) {
  const x = op[1][0], y = op[1][1], w = op[2], h = op[3];
  const la0 = op[4] / 1e5, lo0 = op[5] / 1e5, la1 = op[6] / 1e5, lo1 = op[7] / 1e5;
  const proj = op[8];
  const lon = lo0 + ((p[0] - x) / w) * (lo1 - lo0);
  let lat;
  if (proj === 1) {
    const m = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 180 / 2));
    const my = m(la0) - ((p[1] - y) / h) * (m(la0) - m(la1));
    lat = (2 * Math.atan(Math.exp(my)) - Math.PI / 2) * 180 / Math.PI;
  } else {
    lat = la0 - ((p[1] - y) / h) * (la0 - la1);
  }
  return [Math.round(lat * 1e5), Math.round(lon * 1e5)];
}

async function placePin(p) {
  const label = await textEntry("Pin label", "pin");
  if (label === null) return;
  touch();
  const map = ensureMap([40, 40]);
  const [lat, lon] = lonLat(map, p);
  ops().push(["GEOMARK", lat, lon, 128, label]);
  refresh();
}

function placePath(pts) {
  touch();
  const map = ensureMap([40, 40]);
  const geo = pts.map((p) => lonLat(map, p));
  ops().push(["GEOPATH", 0, [0, geo]]);
  editor.draft = null;
  refresh();
}

function hit(p) {
  const ds = drawChunks();
  for (let k = ds.length - 1; k >= 0; k--) {
    const { c, i } = ds[k];
    if (editor.hidden.has(i)) continue;
    const ops = c.ops || [];
    for (let oi = ops.length - 1; oi >= 0; oi--) {
      if (bounds(ops[oi], p)) return { ci: i, oi };
    }
  }
  return null;
}

function bounds(op, p) {
  const n = op[0];
  const nearP = (q, r) => q && Math.hypot(q[0] - p[0], q[1] - p[1]) <= (r || 8);
  if (n === "RECT" || n === "CHART" || n === "IMAGE") return p[0] >= op[1][0] && p[1] >= op[1][1] && p[0] <= op[1][0] + op[2] && p[1] <= op[1][1] + op[3];
  if (n === "QR") return p[0] >= op[1][0] && p[1] >= op[1][1] && p[0] <= op[1][0] + op[2] && p[1] <= op[1][1] + op[2];
  if (["MOVE", "LINE", "TEXT", "CIRCLE", "ELLIPSE", "ARC"].includes(n)) {
    if (n === "LINE" || n === "MOVE") return nearP(op[1], 10);
    return nearP(op[1], n === "ELLIPSE" ? Math.max(op[2], op[3]) : 14);
  }
  if (n === "POLYLINE" || n === "POLYGON") return (op[1] || []).some((q) => nearP(q, 8));
  if (n === "USE") return nearP(op[2], 12);
  if (n === "XOP" && op[1] === 64) return true && nearHex(op[2], p);
  return false;
}

function nearHex(node, p) {
  const raw = unhex(node && node.$hex || "");
  if (raw.length < 8) return false;
  // A dimension is selectable when the click is near either anchor of the first LIN.
  const pts = linPoints(raw);
  return pts.some((q) => Math.hypot(q[0] - p[0], q[1] - p[1]) < 14) || (pts.length === 2 && distSeg(p, pts[0], pts[1]) < 10);
}

function moveOp(sel, dx, dy) {
  const chunk = editor.doc.chunks[sel.ci];
  const op = chunk.ops[sel.oi];
  if (!op) return;
  touch();
  const n = op[0];
  const sh = (q) => { if (Array.isArray(q)) { q[0] += dx; q[1] += dy; } };
  if (["MOVE", "LINE", "RECT", "TEXT", "QR", "CHART", "IMAGE", "CIRCLE", "ELLIPSE", "ARC", "MAPVIEW"].includes(n)) sh(op[1]);
  else if (n === "POLYLINE" || n === "POLYGON") op[1].forEach(sh);
  else if (n === "USE") sh(op[2]);
  else if (n === "XOP" && op[1] === 64 && op[2] && op[2].$hex) {
    op[2].$hex = hex(api.dimMove(unhex(op[2].$hex), dx, dy));
    const pts = linPoints(unhex(op[2].$hex));
    if (pts.length === 2) {
      const mm = Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]);
      $("dim-readout").textContent = `Dimension ${mm.toFixed(0)} mm, measured from the anchors.`;
    }
  }
  refresh();
}

function removeSelected() {
  if (!editor.selected) return;
  touch();
  const chunk = editor.doc.chunks[editor.selected.ci];
  chunk.ops.splice(editor.selected.oi, 1);
  editor.selected = null;
  refresh();
}

function capsOf(doc) {
  let caps = 1;
  for (const c of doc.chunks) {
    if (c.type === "T" || c.type === "F") caps |= 3;
    if (c.type === "A") caps |= 4;
    if (c.type === "u") caps |= 8;
    if (c.type === "r") caps |= 32;
    if (c.type === "G") caps |= 512;
    if (c.type === "X" || (c.type && c.type === c.type.toUpperCase() && !"HDSTAUG".includes(c.type))) caps |= 2048;
    for (const op of c.ops || []) {
      const n = op[0];
      if (n === "MAPVIEW" || n === "GEOPATH" || n === "GEOMARK" || n === "GROUNDTRACK") caps |= 64;
      if (n === "IMAGE") caps |= 128;
      if (n === "LINK") caps |= 256;
      if (n === "XOPM") caps |= 2048;
    }
  }
  return caps;
}

function displayDoc() {
  const doc = JSON.parse(JSON.stringify(editor.doc));
  doc.chunks = doc.chunks.filter((_, i) => !editor.hidden.has(i));
  if (editor.dirty) doc.caps = capsOf(doc);
  return doc;
}

function encodedFull() {
  const doc = JSON.parse(JSON.stringify(editor.doc));
  if (editor.dirty) doc.caps = capsOf(doc);
  return api.encode(doc);
}

export function fileBytes() {
  if (editor.doc && editor.dirty) return encodedFull();
  return api.current ? api.current.bytes : new Uint8Array();
}

function refresh() {
  const bytes = api.encode(displayDoc());
  const saved = fileBytes();
  if (api.current) {
    api.current.bytes = saved;
    api.current.view = api.viewOf(bytes, 0, 0, api.current.extra);
    api.show(api.current.view);
  }
  paintAccount(saved);
  paintLayers();
  paintThread();
  paintOverlay();
  if (editor.underBytes) paintUnder();
}

function paintUnder() {
  const box = $("underlay");
  if (!editor.underBytes) { box.innerHTML = ""; return; }
  const view = api.viewOf(editor.underBytes, 0, 0, null);
  box.innerHTML = view.svg;
  const svg = box.querySelector("svg");
  if (svg) svg.style.opacity = "0.45";
  api.applyPan();
}

export function afterShow() {
  api.applyPan();
  paintOverlay();
  if (editor.mode === "edit") {
    const svg = $("viewport").querySelector("svg");
    if (svg && editor.underBytes) {
      svg.style.background = "transparent";
      const r = svg.querySelector("rect");
      if (r) r.setAttribute("fill", "none");
    }
  }
  const svg = $("viewport").querySelector("svg");
  dicts.paint(svg, editor.doc).catch(() => {});
}

function paintLayers() {
  const ul = $("layers");
  ul.innerHTML = "";
  if (!editor.doc) return;
  if ($("phone")) { paintObjectTree(ul); return; }
  editor.doc.chunks.forEach((c, i) => {
    if (c.type !== "D") return;
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = (editor.hidden.has(i) ? "○ " : "● ") + "Layer " + i + (i === editor.layer ? " · drawing" : "");
    b.onclick = () => { editor.layer = i; paintLayers(); };
    b.ondblclick = () => { if (editor.hidden.has(i)) editor.hidden.delete(i); else editor.hidden.add(i); refresh(); };
    li.appendChild(b);
    ul.appendChild(li);
  });
}

const objectNames = {
  LINE:"Line", RECT:"Rectangle", RRECT:"Rounded rectangle", ELLIPSE:"Ellipse", CIRCLE:"Circle",
  ARC:"Arc", PIE:"Sector", POLYLINE:"Polyline", POLYGON:"Polygon", TEXT:"Text", FIELD:"Field",
  TABLE:"Table", TEXTPATH:"Text on path", QR:"QR code", CHART:"Chart", IMAGE:"Image", USE:"Symbol",
  MAPVIEW:"Map", GEOPATH:"Route", GEOMARK:"Map pin", GROUNDTRACK:"Ground track", REPEAT:"Repeated artwork",
  LINK:"Link", XOP:"Extension", XOPM:"Required extension",
};
function objectName(op) {
  if (op[0] === "XOP" && op[1] === 64) return "Dimension";
  if (op[0] === "TEXT") return "Text · " + op[2];
  return objectNames[op[0]] || op[0];
}

function paintObjectTree(ul) {
  let count = 0;
  for (const [ci,c] of editor.doc.chunks.entries()) {
    if (c.type !== "D") {
      if (c.type === "F" || (c.type === "x" && c.ext_id === 67)) {
        const entry = document.createElement("li");
        entry.textContent = c.type === "F" ? "Template " + c.tid + " · " + c.values.join(" · ") : "Starter template reference";
        ul.append(entry);
      }
      continue;
    }
    const li = document.createElement("li"), details = document.createElement("details");
    const title = document.createElement("summary"), objects = document.createElement("ul");
    objects.className = "object-list";
    const actions = document.createElement("div");
    actions.className = "layer-tools";
    const button = (text, action) => {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = text; b.onclick = action; return b;
    };
    const active = ci === editor.layer, hidden = editor.hidden.has(ci);
    title.textContent = "Layer " + (++count) + (active ? " · active" : "") + (hidden ? " · hidden" : "");
    details.open = active;
    actions.append(button("Draw on layer", () => {
      editor.layer = ci; editor.selected = null;
      if (editor.hidden.delete(ci)) refresh(); else { paintLayers(); paintOverlay(); }
      editor.tool = "select"; markTool(); api.selectOnPhone();
    }), button(hidden ? "Show layer" : "Hide layer", () => {
      if (hidden) editor.hidden.delete(ci); else editor.hidden.add(ci);
      editor.selected = null; refresh();
    }));
    for (const [oi,op] of c.ops.entries()) {
      if (!objectNames[op[0]]) continue;
      const row = document.createElement("li");
      const b = button(objectName(op), () => {
        editor.selected = {ci,oi}; editor.layer = ci;
        editor.tool = "select"; editor.draft = null; markTool();
        if (editor.hidden.delete(ci)) refresh(); else { paintLayers(); paintOverlay(); }
        api.selectOnPhone();
      });
      b.setAttribute("aria-pressed", String(editor.selected?.ci === ci && editor.selected.oi === oi));
      row.append(b); objects.append(row);
    }
    if (!objects.childElementCount) objects.textContent = "Empty layer";
    details.append(title, actions, objects); li.append(details); ul.append(li);
  }
}

function selectionOverlay() {
  if (!$("selected-object")) return "";
  const sel = editor.selected, op = sel && editor.doc?.chunks[sel.ci]?.ops?.[sel.oi];
  $("selected-object").hidden = !op;
  if (!op) return "";
  $("selection-name").textContent = objectName(op);
  const change = $("edit-object-text");
  change.hidden = op[0] !== "TEXT" && op[0] !== "QR";
  change.onclick = async () => {
    const index = op[0] === "QR" ? 4 : 2;
    const value = await textEntry("Edit " + (index === 4 ? "QR text" : "text"), op[index]);
    if (value === null || value === op[index]) return;
    touch(); op[index] = value; refresh();
  };
  const anchor = op[0] === "USE" ? op[2] : op[0] === "POLYLINE" || op[0] === "POLYGON" ? op[1]?.[0] : op[1];
  if (!Array.isArray(anchor) || !anchor.slice(0,2).every(Number.isFinite)) return "";
  const [x,y] = anchor;
  return `<circle cx="${x}" cy="${y}" r="6" stroke="#176c45" stroke-width="3" fill="white" vector-effect="non-scaling-stroke"/>`;
}

function paintThread() {
  const ul = $("thread");
  ul.innerHTML = "";
  for (const item of editor.thread) {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = `${item.rel} ${item.name} ${item.id || ""}`;
    b.onclick = () => openThread(item);
    li.appendChild(b);
    ul.appendChild(li);
  }
  if (editor.doc) {
    for (const c of editor.doc.chunks) {
      if (c.type !== "p" || !c.data || !c.data.$hex) continue;
      const raw = unhex(c.data.$hex);
      if (!raw.length) continue;
      const rel = raw[0] >> 5;
      const names = ["reply", "quote", "annotate", "supersede", "ack", "forward", "root"];
      const li = document.createElement("li");
      li.textContent = `REF ${names[rel] || rel} ${hex(raw.slice(1, 5))}`;
      ul.appendChild(li);
    }
  }
}

function openThread(item) {
  editor.doc = JSON.parse(JSON.stringify(item.doc));
  editor.dirty = true;
  editor.underBytes = item.under || null;
  if (api.current) api.current.name = item.name;
  refresh();
  if (editor.underBytes) paintUnder();
}

async function spawn(rel) {
  if (!editor.doc && api.current) onOpened();
  if (!editor.doc) return;
  const bytes = fileBytes();
  const id = await messageId(bytes);
  const parentName = (api.current && api.current.name) || "message";
  editor.thread.push({ rel: "opened", name: parentName, id: hex(id), doc: JSON.parse(JSON.stringify(editor.doc)), under: null });
  const h = editor.doc.chunks.find((c) => c.type === "H") || { w: 800, h: 500 };
  const doc = blank(h.w, h.h);
  doc.chunks.push({ type: "p", data: { $hex: hex(refBytes(rel, id)) }, ops: [], cmode: 0 });
  editor.doc = doc;
  editor.dirty = true;
  editor.layer = 1;
  editor.underBytes = rel === 2 ? bytes : null;
  $("dim-readout").textContent = "";
  if (api.current) api.current.name = rel === 2 ? parentName + "-note" : parentName + "-reply";
  setMode("edit");
  refresh();
  paintUnder();
}

async function share() {
  const bytes = fileBytes();
  const name = ((api.current && api.current.name) || "scribe").replace(/\.sbrd$/, "") + ".sbrd";
  const file = new File([bytes], name, { type: "application/vnd.scribe" });
  if (navigator.share && navigator.canShare && navigator.canShare({ files: [file] })) {
    try { await navigator.share({ files: [file], title: name }); return; } catch (_) { /* fall through to save */ }
  }
  api.download(name, new Blob([bytes], { type: "application/vnd.scribe" }));
}

function paintAccount(bytes) {
  if (!bytes || !bytes.length) { $("bytes").textContent = "—"; $("chunks").innerHTML = ""; return; }
  const rows = account(bytes);
  const total = bytes.length;
  $("bytes").textContent = total + " bytes on the air";
  const ul = $("chunks");
  ul.innerHTML = "";
  for (const row of rows) {
    const li = document.createElement("li");
    li.textContent = row;
    ul.appendChild(li);
  }
}

function paintOverlay() {
  const svg = $("overlay");
  const view = api.current && api.current.view;
  const w = view ? view.width : 800;
  const h = view ? view.height : 500;
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.setAttribute("width", w);
  svg.setAttribute("height", h);
  const g = editor.grid;
  let body = "";
  if (editor.mode === "edit" && editor.snap) {
    for (let x = 0; x <= w; x += g) body += `<line x1="${x}" y1="0" x2="${x}" y2="${h}" stroke="#8aa0bd" stroke-opacity="0.35" stroke-width="0.4"/>`;
    for (let y = 0; y <= h; y += g) body += `<line x1="0" y1="${y}" x2="${w}" y2="${y}" stroke="#8aa0bd" stroke-opacity="0.35" stroke-width="0.4"/>`;
  }
  const d = editor.draft;
  const line = (a, b) => `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="#ffb703" stroke-width="1.5" fill="none"/>`;
  if (d && d.a && d.b && (d.kind === "line" || d.kind === "arrow" || d.kind === "move")) body += line(d.a, d.b);
  if (d && d.a && d.b && (d.kind === "rect" || d.kind === "ellipse")) {
    const x = Math.min(d.a[0], d.b[0]), y = Math.min(d.a[1], d.b[1]);
    body += `<rect x="${x}" y="${y}" width="${Math.abs(d.b[0] - d.a[0])}" height="${Math.abs(d.b[1] - d.a[1])}" fill="none" stroke="#ffb703" stroke-width="1.5"/>`;
  }
  if (d && d.pts) {
    for (let i = 1; i < d.pts.length; i++) body += line(d.pts[i - 1], d.pts[i]);
    for (const p of d.pts) body += `<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="#ffb703"/>`;
  }
  svg.innerHTML = body + selectionOverlay();
  api.applyPan();
}

function canvasPoint(e) {
  const svg = $("viewport").querySelector("svg") || $("overlay");
  const r = svg.getBoundingClientRect();
  const w = Number(svg.getAttribute("width")) || (api.current && api.current.view && api.current.view.width) || r.width;
  const h = Number(svg.getAttribute("height")) || (api.current && api.current.view && api.current.view.height) || r.height;
  let x = r.width ? (e.clientX - r.left) / r.width * w : 0;
  let y = r.height ? (e.clientY - r.top) / r.height * h : 0;
  if (editor.snap) {
    x = Math.round(x / editor.grid) * editor.grid;
    y = Math.round(y / editor.grid) * editor.grid;
  } else {
    x = Math.round(x); y = Math.round(y);
  }
  return [x, y];
}

function onKey(e) {
  if (editor.mode !== "edit") return;
  if ((e.metaKey || e.ctrlKey) && e.key === "z") { e.preventDefault(); undo(); }
  if ((e.metaKey || e.ctrlKey) && (e.key === "y" || (e.shiftKey && e.key === "Z"))) { e.preventDefault(); redo(); }
  if (e.key === "Escape") { editor.draft = null; paintOverlay(); }
  if (e.key === "Enter") finishGesture();
  if (e.key === "Delete" || e.key === "Backspace") { if (document.activeElement === $("stage") || document.activeElement === document.body) removeSelected(); }
}

function uPush(o, v) {
  v = Math.floor(v);
  while (v > 127) { o.push((v & 127) | 128); v = Math.floor(v / 128); }
  o.push(v & 127);
}
function sPush(o, v) {
  const zz = v >= 0 ? v * 2 : (-v * 2 - 1);
  uPush(o, zz);
}
function dimBytes(a, b) {
  const o = [];
  o.push(0, 0, 4 << 4, 1);
  sPush(o, a[0]); sPush(o, a[1]); sPush(o, 0);
  sPush(o, b[0] - a[0]); sPush(o, b[1] - a[1]); sPush(o, 0);
  return new Uint8Array(o);
}
function hex(bytes) { return [...bytes].map((b) => b.toString(16).padStart(2, "0")).join(""); }
function unhex(s) {
  const o = new Uint8Array(s.length / 2);
  for (let i = 0; i < o.length; i++) o[i] = parseInt(s.substr(i * 2, 2), 16);
  return o;
}
function readU(b, i) {
  let v = 0, sh = 0;
  while (i.n < b.length) {
    const x = b[i.n++];
    v += (x & 0x7f) * 2 ** sh;
    sh += 7;
    if ((x & 0x80) === 0) return v;
  }
  return v;
}
function readS(b, i) {
  const z = readU(b, i);
  return (z % 2) ? -((z + 1) / 2) : z / 2;
}
function linPoints(raw) {
  const i = { n: 0 };
  const pts = [];
  let pen = [0, 0, 0];
  while (i.n < raw.length) {
    const head = raw[i.n++];
    const k = head & 15, fl = head >> 4;
    if (k === 0) { i.n += 2; if (fl & 1) readU(raw, i); if (fl & 2) readU(raw, i); }
    else if (k === 1) {
      const a = [pen[0] + readS(raw, i), pen[1] + readS(raw, i), pen[2] + readS(raw, i)];
      const b = [a[0] + readS(raw, i), a[1] + readS(raw, i), a[2] + readS(raw, i)];
      pts.push(a, b);
      break;
    } else break;
  }
  return pts;
}
function distSeg(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const l2 = dx * dx + dy * dy || 1;
  let t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy));
}
function refBytes(rel, id) {
  const o = new Uint8Array(1 + id.length);
  o[0] = rel << 5;
  o.set(id, 1);
  return o;
}
function canonical(file) {
  let p = file[0] === 0x89 ? 8 : 0;
  const i = { n: p + 1 };
  readU(file, i);
  const start = i.n;
  const libset = readU(file, i);
  if (libset === 0) {
    const n = readU(file, i);
    for (let k = 0; k < n; k++) { readU(file, i); readU(file, i); i.n += 2; }
  }
  const parts = [file.subarray(p, p + 1), file.subarray(start, i.n)];
  while (i.n < file.length) {
    const s = i.n;
    i.n += 1;
    const n = readU(file, i);
    i.n += n;
    parts.push(file.subarray(s, i.n));
    i.n += 2;
  }
  const len = parts.reduce((a, c) => a + c.length, 0);
  const out = new Uint8Array(len);
  let o = 0;
  for (const c of parts) { out.set(c, o); o += c.length; }
  return out;
}
async function messageId(bytes) {
  const dig = await crypto.subtle.digest("SHA-256", canonical(bytes));
  return new Uint8Array(dig).slice(0, 4);
}
function account(bytes) {
  const rows = [];
  let p = bytes[0] === 0x89 ? 8 : 0;
  const i = { n: p };
  const head = i.n;
  i.n += 1;
  readU(bytes, i);
  const libset = readU(bytes, i);
  if (libset === 0) {
    const n = readU(bytes, i);
    for (let k = 0; k < n; k++) { readU(bytes, i); readU(bytes, i); i.n += 2; }
  }
  rows.push(`header ${i.n - head + (p === 8 ? 8 : 0)} B`);
  while (i.n < bytes.length) {
    const s = i.n;
    const typ = String.fromCharCode(bytes[i.n++] & 0x7f);
    const n = readU(bytes, i);
    i.n += n + 2;
    rows.push(`${typ} ${i.n - s} B`);
  }
  return rows;
}

let lookupTimer = 0;
let lookupGen = 0;
function onLookup() {
  clearTimeout(lookupTimer);
  lookupTimer = setTimeout(async () => {
    const gen = ++lookupGen;
    const q = $("lookup").value;
    const res = await dicts.lookup(q);
    if (gen !== lookupGen) return;
    const box = $("lookup-decision");
    const ul = $("lookup-hits");
    ul.innerHTML = "";
    const d = res.decision;
    if (!d || !d.candidate) { box.textContent = q.trim().length >= 2 ? "No match. Keep my wording leaves the text unchanged." : ""; return; }
    if (d.action === "replace" && d.candidate.text !== q) {
      $("lookup").value = d.candidate.text;
      box.textContent = `Replaced with ${d.candidate.text} (${d.reason}, ${d.saved} bytes shorter).`;
    } else if (d.action === "suggest") {
      box.textContent = `Suggestion: ${d.candidate.text} (${d.reason}, score ${d.score.toFixed(2)}). The text is unchanged until you choose it.`;
    } else {
      box.textContent = d.reason === "not-shorter" ? "Exact, and not shorter on the air, so the wording stays." : `Kept (${d.reason || "keep"}).`;
    }
    for (const hit of res.hits) {
      const li = document.createElement("li");
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = `${hit.text} · ${hit.kind} ${hit.score.toFixed(2)}`;
      b.onclick = () => insertHit(hit);
      li.appendChild(b);
      ul.appendChild(li);
    }
  }, 120);
}

function ensureDoc() {
  if (!editor.doc) newDocument();
}

function addX(ext, bytes) {
  ensureDoc();
  touch();
  editor.doc.chunks.push({ type: "x", ext_id: ext, data: { $hex: dicts.hex(bytes) }, ops: [], cmode: 0 });
  editor.dirty = true;
  refresh();
}

function insertHit(hit) {
  if (hit.kind === "equip") addX(65, dicts.equipDictBytes(hit.cat, hit.index));
  else addX(66, dicts.lexiconBytes(hit.kind, hit.index));
  $("lookup-decision").textContent = `Inserted ${hit.text}.`;
}

function keepWording() {
  const text = $("lookup").value.trim();
  if (!text) return;
  ensureDoc();
  touch();
  ops().push(["TSIZE", 16], ["TCOLOR", editor.stroke || 1], ["TEXT", [24, 40], text]);
  editor.dirty = true;
  refresh();
  $("lookup-decision").textContent = "Kept your wording as text. Nothing was substituted.";
}

async function downloadTennessee() {
  const el = $("dict-status");
  el.textContent = "Downloading the Tennessee pack…";
  try {
    const r = await dicts.checkUpdates({ optionalNames: ["regions"] });
    el.textContent = r.fetched.length ? "Tennessee pack saved. " + r.fetched.join(", ") : "Tennessee pack " + (r.present.length ? "already cached" : r.manifest);
    const bytes = await dicts.regionBytes();
    if (bytes && api.installRegion) api.installRegion(bytes);
  } catch (e) {
    el.textContent = "Tennessee pack: " + e.message;
  }
}

async function runUpdate() {
  const el = $("dict-status");
  el.textContent = "Checking the manifest…";
  try {
    const r = await dicts.checkUpdates();
    const lines = [`manifest ${r.manifest}`];
    if (r.fetched.length) lines.push("fetched " + r.fetched.join(", "));
    if (r.present.length) lines.push("cached " + r.present.length);
    if (r.failed.length) lines.push(r.failed.join("; "));
    el.textContent = lines.join(" · ");
    dicts.paint($("viewport").querySelector("svg"), editor.doc).catch(() => {});
  } catch (e) {
    el.textContent = "Update failed: " + e.message;
  }
}

async function loadStarter() {
  let mf = null;
  try { mf = await fetch("dictionaries/starter-pack-v1.json").then((r) => r.json()); } catch (_) { return; }
  const tpl = $("tpl");
  const theme = $("theme");
  for (const t of mf.templates || []) {
    const o = document.createElement("option");
    o.value = t.id;
    o.textContent = t.label || t.key;
    tpl.appendChild(o);
  }
  for (const t of mf.themes || []) {
    const o = document.createElement("option");
    o.value = t.id;
    o.textContent = t.label || t.key;
    theme.appendChild(o);
  }
  const box = $("blocks");
  for (const b of mf.blocks || []) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = b.name || b.key || b.label;
    const name = b.name || b.key;
    btn.onclick = () => dropBlock(name);
    box.appendChild(btn);
  }
}

function makeCard() {
  const spec = {
    template: Number($("tpl").value),
    theme: Number($("theme").value),
    by_ref: $("byref").checked,
    overrides: { accent: $("accent").value },
    slots: {
      call: $("slot-call").value,
      name: $("slot-name").value,
      qth: $("slot-qth").value,
      grid: $("slot-grid").value,
    },
  };
  let bytes;
  try { bytes = api.cardOf(spec); } catch (e) { $("lookup-decision").textContent = e.message; return; }
  const doc = api.docOf(bytes);
  if (!api.current) api.current = { bytes, extra: null, name: "card", view: null };
  api.current.name = spec.by_ref ? "card-ref" : "card-filled";
  editor.doc = doc;
  editor.selected = null; editor.redo = []; editor.hidden = new Set(); editor.layer = 0;
  editor.dirty = true;
  editor.undo = [];
  setMode("edit");
  refresh();
}

async function dropBlock(name) {
  const bytes = new Uint8Array(await fetch("starter/blocks/" + name + ".sbrd").then((r) => r.arrayBuffer()));
  const src = api.docOf(bytes);
  ensureDoc();
  touch();
  const draw = (src.chunks || []).find((c) => c.type === "D");
  editor.doc.chunks.push({ type: "D", pass: 0, ops: JSON.parse(JSON.stringify((draw && draw.ops) || [])), cmode: 0 });
  editor.layer = editor.doc.chunks.length - 1;
  refresh();
}

async function loadTemplates() {
  const box = $("templates");
  if (!box) return;
  let catalog = [];
  try { catalog = await fetch("examples/catalog.json").then((r) => r.json()); } catch (_) { return; }
  const items = catalog.filter((c) => /template/i.test(c.id) || c.category === "Forms" || c.category === "QSL and templates");
  for (const item of items) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = item.name;
    b.onclick = () => insertTemplate(item);
    box.appendChild(b);
  }
}

async function insertTemplate(item) {
  const bytes = new Uint8Array(await fetch("examples/" + item.file).then((r) => r.arrayBuffer()));
  const src = api.docOf(bytes);
  ensureDoc();
  touch();
  const templates = (src.chunks || []).filter((c) => c.type === "T");
  const fields = (src.chunks || []).filter((c) => c.type === "F");
  if (templates.length || fields.length) {
    for (const t of templates) {
      // The encoder may normalize strings. Reference the exact T payload we will save.
      const saved = api.docOf(api.encode({ ...src, chunks: [t] })).chunks[0];
      if (!editor.doc.chunks.some((c) => c.type === "T" && c.tid === saved.tid && c.tcrc === saved.tcrc)) {
        editor.doc.chunks.push(saved);
      }
      const matches = fields.filter((c) => c.tid === t.tid && c.tcrc === t.tcrc);
      for (const c of matches) c.tcrc = saved.tcrc;
      if (!matches.length) fields.push({ type: "F", tid: saved.tid, tcrc: saved.tcrc, values: [], ops: [], cmode: 0 });
    }
    editor.doc.chunks.push(...fields);
  } else {
    const draw = (src.chunks || []).find((c) => c.type === "D");
    editor.doc.chunks.push({ type: "D", pass: 0, ops: JSON.parse(JSON.stringify((draw && draw.ops) || [])), cmode: 0 });
    editor.layer = editor.doc.chunks.length - 1;
  }
  refresh();
}
