import { downloadBytes, formatBytes, loadBasemap, loadCore, needsBasemap } from "./core.js";
import { playClip } from "./audio.js";
import {
  LIB2, LIB5, LIB9, LIB10, airtime, appendOps, blankDoc, boxes, buildTree, clone, convertRepeats,
  defaultMap, dimHex, duplicateIds, filterHidden, findMap, groupIds, hit, hitsIn, lonLat,
  makeSymbol, nextUserId, nudge, objectOps, pageSize, pngSize, removeIds, reorder, repeatedKeys,
  resolve, scaleSelection, setRotate, setTranslate, summary, symbolsInUse, toHex, ungroup, userSymbolIds,
} from "./model.js";

const $ = (id) => document.getElementById(id);
const TOOLS = [
  ["select", "Select"], ["line", "Line"], ["polyline", "Polyline"], ["rect", "Rect"],
  ["ellipse", "Ellipse"], ["arc", "Arc"], ["text", "Text"], ["arrow", "Arrow"],
  ["icon", "Icon"], ["pin", "Pin"], ["path", "Path"], ["chart", "Chart"],
  ["qr", "QR"], ["image", "Image"], ["dim", "Dim"],
];

const state = {
  api: null,
  doc: null,
  original: null,
  dirty: false,
  undo: [],
  redo: [],
  hidden: new Set(),
  selected: [],
  tool: "select",
  stroke: 1,
  fill: 0,
  width: 2,
  textSize: 18,
  snap: true,
  grid: 8,
  icon: 128,
  part: "",
  draft: null,
  points: [],
  drag: null,
  clipboard: null,
  viewOnly: false,
  nudges: new Map(),
  orbit: { yaw: 0, pitch: 0, zoom: 0 },
  mapZoom: 1,
  mapPan: { x: 0, y: 0 },
  received: null,
  bytes: null,
  view: null,
  raf: 0,
  actx: null,
};

function setStatus(text) {
  $("status").textContent = text || "";
}

function snapPoint(p) {
  if (!state.snap) return [Math.round(p[0]), Math.round(p[1])];
  const g = state.grid;
  return [Math.round(p[0] / g) * g, Math.round(p[1] / g) * g];
}

function point(ev) {
  const svg = $("picture").querySelector("svg");
  if (!svg) return [0, 0];
  const rect = svg.getBoundingClientRect();
  const w = Number(svg.getAttribute("width")) || rect.width;
  const h = Number(svg.getAttribute("height")) || rect.height;
  const x = ((ev.clientX - rect.left) / rect.width) * w;
  const y = ((ev.clientY - rect.top) / rect.height) * h;
  return snapPoint([x, y]);
}

function snapshot() {
  state.undo.push(clone(state.doc));
  if (state.undo.length > 80) state.undo.shift();
  state.redo = [];
  state.dirty = true;
}

function storedDoc() {
  return filterHidden(state.doc, state.hidden);
}

function previewDoc() {
  const doc = storedDoc();
  if (!state.viewOnly) return doc;
  for (const [id, delta] of state.nudges) nudge(doc, [id], delta.dx, delta.dy);
  return doc;
}

function refresh(message) {
  if (!state.doc) return;
  let bytes = state.original;
  const local = state.viewOnly && state.nudges.size > 0;
  const orbiting = state.orbit.yaw || state.orbit.pitch || state.orbit.zoom;
  if (state.dirty || local || orbiting || !bytes) {
    try {
      const doc = local ? previewDoc() : storedDoc();
      bytes = state.api.encode(JSON.stringify(doc));
    } catch (err) {
      setStatus(String(err.message || err));
      return;
    }
  }
  if (!local && (state.dirty || !state.original)) state.bytes = bytes;
  showBytes(bytes, orbiting);
  if (message) setStatus(message);
  drawOverlay();
  renderTree();
  renderProps();
  renderInventory();
  renderLibraries();
  renderRepeat();
}

function showBytes(bytes, orbiting) {
  const info = JSON.parse(orbiting
    ? state.api.receiver_view(bytes, state.time || 0, state.orbit.yaw, state.orbit.pitch, state.orbit.zoom || 0)
    : state.api.receiver(bytes, state.time || 0));
  state.view = info;
  $("picture").innerHTML = info.svg;
  const svg = $("picture").querySelector("svg");
  if (svg) svg.classList.add("recv");
  $("bytes").textContent = formatBytes(bytes.length);
  const air = airtime(bytes.length);
  $("airtime").textContent = `${air.seconds.toFixed(2)} s on the air · ${air.data} frame${air.data === 1 ? "" : "s"} · mode ${air.mode}`;
  const account = JSON.parse(state.api.inspect(bytes));
  const body = $("chunks");
  body.innerHTML = "";
  const rows = [{ type: "header", bytes: account.header_bytes }].concat(account.chunks || []);
  for (const row of rows) {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${row.type}</td><td>${row.bytes}</td>`;
    body.append(tr);
  }
  const notes = $("warnings");
  notes.innerHTML = "";
  const list = []
    .concat(account.warnings || [])
    .concat(account.reject ? [account.reject] : [])
    .concat(account.undecodable || [])
    .concat(info.notices || []);
  const seen = new Set();
  const unique = list.filter((w) => w && !seen.has(w) && seen.add(w));
  if (!unique.length) {
    const p = document.createElement("p");
    p.className = "ok";
    p.textContent = "No decode warnings.";
    notes.append(p);
  } else {
    for (const w of unique) {
      const p = document.createElement("p");
      p.className = "warn";
      p.textContent = w;
      notes.append(p);
    }
  }
  $("play").disabled = !(info.audio && info.audio.length) && !(info.timeline && info.timeline.duration_ms);
  const verify = $("verify");
  if (info.verified === true || info.verified === false) {
    verify.hidden = false;
    verify.textContent = info.verified ? "verified" : "unverified";
    verify.classList.toggle("bad", !info.verified);
  } else {
    verify.hidden = true;
  }
  const has3d = JSON.stringify(state.doc || {}).includes("M3_DRAW");
  $("orbit").hidden = !has3d;
  if (info.timeline && info.timeline.duration_ms) {
    $("scrub").max = String(Math.round(info.timeline.duration_ms));
  }
  if (state.selected.length === 1) showPopover(state.selected[0]);
}

function drawOverlay() {
  const svg = $("picture").querySelector("svg");
  const overlay = $("overlay");
  if (!svg) { overlay.innerHTML = ""; return; }
  const w = Number(svg.getAttribute("width")) || 1;
  const h = Number(svg.getAttribute("height")) || 1;
  overlay.setAttribute("viewBox", `0 0 ${w} ${h}`);
  overlay.style.width = `${svg.clientWidth}px`;
  overlay.style.height = `${svg.clientHeight}px`;
  const parts = [];
  if (state.snap) {
    for (let x = 0; x <= w; x += state.grid * 4) parts.push(`<line x1="${x}" y1="0" x2="${x}" y2="${h}" class="grid"/>`);
    for (let y = 0; y <= h; y += state.grid * 4) parts.push(`<line x1="0" y1="${y}" x2="${w}" y2="${y}" class="grid"/>`);
  }
  const map = state.doc ? boxes(state.doc) : new Map();
  for (const id of state.selected) {
    const box = map.get(id);
    if (!box) continue;
    parts.push(`<rect x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}" class="sel"/>`);
    if (state.selected.length === 1) {
      for (const [name, pt] of Object.entries(handlePoints(box))) {
        parts.push(`<circle cx="${pt[0]}" cy="${pt[1]}" r="5" class="handle" data-handle="${name}"/>`);
      }
    }
  }
  if (state.draft && state.draft.kind === "marquee") {
    const a = state.draft.a, b = state.draft.b;
    const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
    parts.push(`<rect x="${x}" y="${y}" width="${Math.abs(b[0] - a[0])}" height="${Math.abs(b[1] - a[1])}" class="marquee"/>`);
  }
  if (state.draft && state.draft.kind === "draw") {
    const a = state.draft.a, b = state.draft.b;
    parts.push(`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" class="draft"/>`);
  }
  overlay.innerHTML = parts.join("");
}

function handlePoints(box) {
  const x = box.x, y = box.y, w = box.w, h = box.h, cx = x + w / 2, cy = y + h / 2;
  return {
    nw: [x, y], n: [cx, y], ne: [x + w, y], e: [x + w, cy],
    se: [x + w, y + h], s: [cx, y + h], sw: [x, y + h], w: [x, cy],
    rot: [cx, y - 22],
  };
}

function hitHandle(p) {
  if (state.selected.length !== 1 || !state.doc) return null;
  const box = boxes(state.doc).get(state.selected[0]);
  if (!box) return null;
  for (const [name, pt] of Object.entries(handlePoints(box))) {
    if (Math.hypot(pt[0] - p[0], pt[1] - p[1]) <= 8) return name;
  }
  return null;
}

function selectOnly(id) {
  state.selected = id ? [id] : [];
  renderTree();
  renderProps();
  drawOverlay();
  if (id) showPopover(id);
  else $("popover").hidden = true;
}

function toggleSelect(id) {
  const i = state.selected.indexOf(id);
  if (i >= 0) state.selected.splice(i, 1);
  else state.selected.push(id);
  renderTree();
  renderProps();
  drawOverlay();
}

function finishDraw(ops) {
  snapshot();
  const id = appendOps(state.doc, ops);
  state.selected = [id];
  state.draft = null;
  state.points = [];
  refresh("Edited.");
}

function onDown(ev) {
  if (ev.button !== 0 || !state.doc) return;
  const p = point(ev);
  if (state.tool === "select") {
    if (ev.altKey && overMap(p)) {
      state.drag = { kind: "pan", cx: ev.clientX, cy: ev.clientY, pan: { ...state.mapPan } };
      return;
    }
    const handle = hitHandle(p);
    if (handle) {
      const id = state.selected[0];
      state.drag = {
        kind: handle === "rot" ? "rot" : "resize",
        id,
        handle,
        p,
        ops: clone(sliceOf(id)),
        box: boxes(state.doc).get(id),
        before: clone(state.doc),
      };
      return;
    }
    const id = hit(state.doc, p[0], p[1]);
    if (ev.shiftKey && id) toggleSelect(id);
    else if (id) {
      selectOnly(id);
      state.drag = { kind: "move", id, p, before: clone(state.doc), origin: { ...p } };
    } else {
      state.selected = [];
      state.draft = { kind: "marquee", a: p, b: p };
      renderTree();
      renderProps();
      drawOverlay();
    }
    return;
  }
  if (["text", "icon", "pin", "chart", "qr", "image", "part"].includes(state.tool)) {
    placeClick(p);
    return;
  }
  if (state.tool === "polyline" || state.tool === "path") {
    state.points.push(p);
    setStatus(state.points.length + " points. Press Enter to finish.");
    return;
  }
  if (state.tool === "arc") {
    state.points.push(p);
    if (state.points.length === 3) placeArc(state.points);
    else setStatus(state.points.length === 1 ? "Click the start of the arc." : "Click the end of the arc.");
    return;
  }
  state.draft = { kind: "draw", a: p, b: p };
}

function sliceOf(id) {
  const node = resolve(state.doc, id);
  if (!node) return [];
  const end = node.op[0] === "PUSH" ? spanEnd(node.list, node.index) : node.index + 1;
  return node.list.slice(node.index, end);
}

function spanEnd(ops, i) {
  if (ops[i][0] !== "PUSH") return i + 1;
  let depth = 1;
  for (let j = i + 1; j < ops.length; j++) {
    if (ops[j][0] === "PUSH") depth++;
    else if (ops[j][0] === "POP" && --depth === 0) return j + 1;
  }
  return i + 1;
}

function overMap(p) {
  const map = findMap(state.doc);
  if (!map) return false;
  const x = map[1][0], y = map[1][1];
  return p[0] >= x && p[1] >= y && p[0] <= x + map[2] && p[1] <= y + map[3];
}

function onMove(ev) {
  if (!state.doc) return;
  const p = point(ev);
  if (state.drag && state.drag.kind === "pan") {
    state.mapPan = {
      x: state.drag.pan.x + (ev.clientX - state.drag.cx),
      y: state.drag.pan.y + (ev.clientY - state.drag.cy),
    };
    applyMapView();
    return;
  }
  if (state.drag) {
    applyDrag(p);
    return;
  }
  if (state.draft && state.draft.kind === "draw") {
    state.draft.b = p;
    drawOverlay();
  } else if (state.draft && state.draft.kind === "marquee") {
    state.draft.b = p;
    drawOverlay();
  }
}

function applyDrag(p) {
  const drag = state.drag;
  if (drag.kind === "move") {
    const dx = p[0] - drag.origin[0];
    const dy = p[1] - drag.origin[1];
    if (state.viewOnly) {
      state.nudges.set(drag.id, { dx, dy });
      refresh("Moved on this screen.");
      return;
    }
    state.doc = clone(drag.before);
    nudge(state.doc, [drag.id], dx, dy);
    state.dirty = true;
    refresh("Edited.");
    return;
  }
  const node = resolve(state.doc, drag.id);
  if (!node) return;
  const end = spanEnd(node.list, node.index);
  node.list.splice(node.index, end - node.index, ...clone(drag.ops));
  if (drag.kind === "rot") {
    const box = drag.box;
    const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
    const ang = Math.atan2(p[1] - cy, p[0] - cx);
    setRotate(state.doc, drag.id, Math.round(ang / (Math.PI * 2) * 1024));
  } else {
    const box = drag.box;
    const dx = p[0] - drag.p[0];
    const dy = p[1] - drag.p[1];
    let sx = 1, sy = 1;
    if ("ew".includes(drag.handle)) sx = Math.max(0.2, (box.w + (drag.handle === "w" ? -dx : dx)) / Math.max(1, box.w));
    if ("ns".includes(drag.handle[0] === "n" || drag.handle.includes("n") || drag.handle.includes("s") ? "n" : "")) {
      /* sized below */
    }
    if (drag.handle.includes("e")) sx = Math.max(0.2, (box.w + dx) / Math.max(1, box.w));
    if (drag.handle.includes("w")) sx = Math.max(0.2, (box.w - dx) / Math.max(1, box.w));
    if (drag.handle.includes("s")) sy = Math.max(0.2, (box.h + dy) / Math.max(1, box.h));
    if (drag.handle.includes("n")) sy = Math.max(0.2, (box.h - dy) / Math.max(1, box.h));
    if (drag.handle === "e" || drag.handle === "w") sy = 1;
    if (drag.handle === "n" || drag.handle === "s") sx = 1;
    scaleSelection(state.doc, drag.id, sx, sy);
  }
  state.dirty = true;
  refresh("Edited.");
}

function onUp(ev) {
  if (state.drag && state.drag.kind === "pan") {
    state.drag = null;
    setStatus("Map moved on this screen.");
    return;
  }
  if (state.drag) {
    if (state.drag.kind !== "move" || !state.viewOnly) {
      state.undo.push(state.drag.before);
      if (state.undo.length > 80) state.undo.shift();
      state.redo = [];
      state.dirty = state.drag.kind === "move" ? !state.viewOnly : true;
    }
    state.drag = null;
    refresh(state.viewOnly ? "Moved on this screen." : "Edited.");
    return;
  }
  if (!state.draft) return;
  const p = point(ev);
  if (state.draft.kind === "marquee") {
    const a = state.draft.a, b = state.draft.b;
    const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
    state.selected = hitsIn(state.doc, x, y, Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]));
    state.draft = null;
    renderTree();
    renderProps();
    drawOverlay();
    return;
  }
  const a = state.draft.a, b = p;
  state.draft = null;
  drawOverlay();
  if (Math.hypot(b[0] - a[0], b[1] - a[1]) < 2) return;
  const width = Math.max(1, Number($("width").value) || state.width);
  state.width = width;
  if (state.tool === "line" || state.tool === "arrow") finishDraw(lineOps(a, b, state.tool === "arrow"));
  else if (state.tool === "rect" || state.tool === "ellipse") finishDraw(boxOps(a, b, state.tool));
  else if (state.tool === "dim") finishDraw([["XOP", 64, { $hex: dimHex(a, b) }]]);
}

function lineOps(a, b, arrow) {
  const cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2;
  const len = Math.max(1, Math.hypot(b[0] - a[0], b[1] - a[1]));
  const rot = Math.round(Math.atan2(b[1] - a[1], b[0] - a[0]) / (Math.PI * 2) * 1024);
  const inner = [["STROKE", state.stroke], ["FILL", 0], ["WIDTH", state.width]];
  if (arrow) inner.push(["MARKERS", 0, 1, 14]);
  inner.push(["MOVE", [-len / 2, 0]], ["LINE", [len / 2, 0]]);
  if (arrow) inner.push(["MARKERS", 0, 0, 0]);
  return objectOps(cx, cy, rot, inner);
}

function boxOps(a, b, kind) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  const w = Math.max(1, Math.abs(b[0] - a[0])), h = Math.max(1, Math.abs(b[1] - a[1]));
  const inner = [["STROKE", state.stroke], ["FILL", state.fill], ["WIDTH", state.width]];
  if (kind === "ellipse") inner.push(["ELLIPSE", [0, 0], Math.max(1, w / 2), Math.max(1, h / 2)]);
  else inner.push(["RECT", [-w / 2, -h / 2], w, h]);
  return objectOps(x + w / 2, y + h / 2, 0, inner);
}

function placeClick(p) {
  const label = $("label").value.trim();
  if (state.tool === "text") {
    if (!label) { setStatus("Type the text first."); return; }
    finishDraw(objectOps(p[0], p[1], 0, [
      ["TSIZE", state.textSize], ["TCOLOR", state.stroke || 1], ["TALIGN", 0], ["TEXT", [0, 4], label],
    ]));
    return;
  }
  if (state.tool === "icon") {
    finishDraw(objectOps(p[0], p[1], 0, [["USE", state.icon, [0, 0], 16]]));
    return;
  }
  if (state.tool === "part") {
    finishDraw(objectOps(p[0], p[1], 0, [
      ["STROKE", 1], ["FILL", 2], ["WIDTH", 1],
      ["RECT", [-46, -14], 92, 28],
      ["TSIZE", 11], ["TCOLOR", 1], ["TALIGN", 1],
      ["TEXT", [0, 4], state.part || "part"],
    ]));
    return;
  }
  if (state.tool === "pin") {
    let map = findMap(state.doc);
    const extra = [];
    if (!map) {
      map = defaultMap([40, 40]);
      extra.push(map);
    }
    const [lat, lon] = lonLat(map, p[0], p[1]);
    const sym = state.icon >= 512 ? state.icon : 512;
    finishDraw(extra.concat([["GEOMARK", lat, lon, sym, label || "pin"]]));
    return;
  }
  if (state.tool === "chart") {
    let rec = state.doc.chunks.find((c) => c.type === "r");
    if (!rec) {
      rec = { type: "r", ops: [], cmode: 0 };
      state.doc.chunks.push(rec);
    }
    if (!rec.ops.some((op) => op[0] === "DATASET")) {
      rec.ops.push(["DATASET", 1, [[10, 0]], [["S", [1, 3, 2, 5, 4, 3]]]]);
    }
    finishDraw(objectOps(p[0], p[1], 0, [["CHART", [-90, -55], 180, 110, 1, 16]]));
    return;
  }
  if (state.tool === "qr") {
    finishDraw(objectOps(p[0], p[1], 0, [["QR", [-36, -36], 3, 1, label || "K4MBD"]]));
    return;
  }
  if (state.tool === "image") placeImage(p);
}

async function placeImage(p) {
  const file = $("image-file").files && $("image-file").files[0];
  if (!file) { setStatus("Choose an image file, then click the page."); return; }
  const bytes = new Uint8Array(await file.arrayBuffer());
  const [w, h] = pngSize(bytes);
  const scale = Math.min(1, 180 / Math.max(w, h, 1));
  const dw = Math.max(1, Math.round(w * scale));
  const dh = Math.max(1, Math.round(h * scale));
  const codec = bytes[0] === 0x89 ? 1 : 2;
  finishDraw(objectOps(p[0], p[1], 0, [["IMAGE", [-dw / 2, -dh / 2], dw, dh, codec, { $hex: toHex(bytes) }]]));
}

function placeArc(pts) {
  const [c, s, e] = pts;
  const r = Math.max(1, Math.hypot(s[0] - c[0], s[1] - c[1]));
  const ang = (q) => Math.atan2(q[1] - c[1], q[0] - c[0]);
  let sweep = ang(e) - ang(s);
  if (sweep < 0) sweep += Math.PI * 2;
  const u = (a) => Math.round(a / (Math.PI * 2) * 1024);
  finishDraw(objectOps(c[0], c[1], 0, [
    ["STROKE", state.stroke], ["FILL", 0], ["WIDTH", state.width],
    ["ARC", [0, 0], Math.round(r), u(ang(s)), Math.max(1, u(sweep))],
  ]));
}

function finishPoly() {
  if (state.points.length < 2) { setStatus("Add at least two points."); return; }
  const pts = state.points;
  let sx = 0, sy = 0;
  for (const p of pts) { sx += p[0]; sy += p[1]; }
  const cx = sx / pts.length, cy = sy / pts.length;
  const local = pts.map((p) => [Math.round(p[0] - cx), Math.round(p[1] - cy)]);
  if (state.tool === "path") {
    let map = findMap(state.doc);
    const head = [];
    if (!map) {
      map = defaultMap([40, 40]);
      head.push(map);
    }
    const geo = pts.map((p) => lonLat(map, p[0], p[1]));
    finishDraw(head.concat([["GEOPATH", 0, [0, geo]]]));
    return;
  }
  finishDraw(objectOps(cx, cy, 0, [
    ["STROKE", state.stroke], ["FILL", state.fill], ["WIDTH", state.width],
    ["POLYLINE", local],
  ]));
}

function renderTree() {
  const host = $("tree");
  host.innerHTML = "";
  if (!state.doc) return;
  const roots = buildTree(state.doc);
  for (const node of roots) host.append(treeNode(node, 0));
}

function treeNode(node, depth) {
  const row = document.createElement("div");
  row.className = "node";
  const line = document.createElement("button");
  line.type = "button";
  line.className = "node-line";
  line.style.paddingLeft = `${8 + depth * 12}px`;
  line.dataset.id = node.id;
  line.setAttribute("aria-selected", state.selected.includes(node.id) ? "true" : "false");
  line.draggable = node.kind !== "chunk";
  const name = (state.doc.names && state.doc.names[node.id]) || node.name;
  line.innerHTML = `<span class="op">${name}</span><span class="args">${node.args || ""}</span><span class="cost">${node.bytes ? node.bytes + " B" : ""}</span>`;
  line.addEventListener("click", (ev) => {
    if (node.kind === "chunk") return;
    if (ev.shiftKey) toggleSelect(node.id);
    else selectOnly(node.id);
  });
  line.addEventListener("dragstart", (ev) => {
    ev.dataTransfer.setData("text/plain", node.id);
  });
  line.addEventListener("dragover", (ev) => ev.preventDefault());
  line.addEventListener("drop", (ev) => {
    ev.preventDefault();
    const from = ev.dataTransfer.getData("text/plain");
    if (!from || from === node.id) return;
    snapshot();
    moveBefore(from, node.id);
    refresh("Edited.");
  });
  if (node.kind !== "chunk") {
    const eye = document.createElement("button");
    eye.type = "button";
    eye.className = "eye";
    eye.textContent = state.hidden.has(node.id) ? "show" : "hide";
    eye.title = "Hide or show in the receiver picture";
    eye.addEventListener("click", () => {
      if (state.hidden.has(node.id)) state.hidden.delete(node.id);
      else state.hidden.add(node.id);
      state.dirty = true;
      refresh("Edited.");
    });
    row.append(eye);
  }
  row.append(line);
  const wrap = document.createElement("div");
  wrap.append(row);
  for (const child of node.children || []) wrap.append(treeNode(child, depth + 1));
  return wrap;
}

function moveBefore(from, to) {
  const a = resolve(state.doc, from);
  const b = resolve(state.doc, to);
  if (!a || !b || a.ci !== b.ci || a.list !== a.chunk.ops || b.list !== b.chunk.ops) return;
  const end = spanEnd(a.list, a.index);
  const block = a.list.splice(a.index, end - a.index);
  let dest = b.index;
  if (dest > a.index) dest -= block.length;
  a.list.splice(dest, 0, ...block);
}

function renderProps() {
  const host = $("props");
  host.innerHTML = "";
  if (state.selected.length !== 1) {
    host.textContent = state.selected.length ? `${state.selected.length} selected` : "Nothing selected. Click the picture or a row in the tree.";
    return;
  }
  const id = state.selected[0];
  const node = resolve(state.doc, id);
  if (!node) return;
  const name = document.createElement("label");
  name.textContent = "Name";
  const input = document.createElement("input");
  input.type = "text";
  input.value = (state.doc.names && state.doc.names[id]) || "";
  input.placeholder = "Session label";
  input.addEventListener("change", () => {
    state.doc.names = state.doc.names || {};
    state.doc.names[id] = input.value;
    renderTree();
  });
  host.append(name, input);
  const slice = sliceOf(id);
  const fields = [
    ["TRANSLATE", 1, "X"], ["TRANSLATE", 2, "Y"], ["ROTATE", 1, "Rotation (1/1024 turn)"],
    ["STROKE", 1, "Stroke"], ["FILL", 1, "Fill"], ["WIDTH", 1, "Width"],
    ["TSIZE", 1, "Text size"], ["TCOLOR", 1, "Text colour"],
  ];
  for (const [opcode, index, label] of fields) {
    const op = slice.find((item) => item[0] === opcode);
    if (!op) continue;
    const lab = document.createElement("label");
    lab.textContent = label;
    const box = document.createElement("input");
    box.type = "number";
    box.value = op[index];
    box.addEventListener("change", () => {
      snapshot();
      op[index] = Number(box.value);
      refresh("Edited.");
    });
    host.append(lab, box);
  }
  const text = slice.find((item) => item[0] === "TEXT");
  if (text) {
    const lab = document.createElement("label");
    lab.textContent = "Text";
    const box = document.createElement("input");
    box.type = "text";
    box.value = text[2];
    box.addEventListener("change", () => {
      snapshot();
      text[2] = box.value;
      refresh("Edited.");
    });
    host.append(lab, box);
  }
  const use = slice.find((item) => item[0] === "USE");
  if (use) {
    const lab = document.createElement("label");
    lab.textContent = "Symbol scale (16 = 1×)";
    const box = document.createElement("input");
    box.type = "number";
    box.value = use[3];
    box.addEventListener("change", () => {
      snapshot();
      use[3] = Math.max(1, Number(box.value));
      refresh("Edited.");
    });
    host.append(lab, box);
  }
  const note = document.createElement("p");
  note.className = "muted";
  note.textContent = summary(node.op) ? `${node.op[0]} ${summary(node.op)}` : node.op[0];
  host.append(note);
}

function renderInventory() {
  const host = $("inventory");
  if (!state.doc) return;
  const ids = symbolsInUse(state.doc);
  const defined = userSymbolIds(state.doc);
  host.textContent = ids.length || defined.length
    ? `In this message: ${[...new Set(ids)].map((id) => symbolName(id)).join(", ")}`
    : "No symbols in this message yet.";
}

function symbolName(id) {
  const hit = [...LIB2, ...LIB5, ...LIB10].find((row) => row[0] === id);
  if (hit) return hit[1];
  if (id < 128) return `symbol ${id}`;
  return `#${id}`;
}

function renderRepeat() {
  const box = $("repeat");
  if (!state.doc) return;
  const reps = repeatedKeys(state.doc);
  if (!reps.length) { box.hidden = true; return; }
  box.hidden = false;
  box.innerHTML = "";
  const [key, count] = reps[0];
  const text = document.createElement("span");
  text.textContent = `A shape is drawn ${count} times. `;
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Make it a symbol";
  button.addEventListener("click", () => {
    snapshot();
    const id = convertRepeats(state.doc, key);
    refresh(id ? `Edited. Symbol ${id} replaces the copies.` : "Could not make a symbol.");
  });
  box.append(text, button);
}

function renderLibraries() {
  const host = $("libraries");
  host.innerHTML = "";
  const add = (title, rows, tool) => {
    const h = document.createElement("h3");
    h.textContent = title;
    host.append(h);
    const grid = document.createElement("div");
    grid.className = "lib";
    for (const row of rows) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = Array.isArray(row) ? row[1] : row;
      button.addEventListener("click", () => {
        if (Array.isArray(row)) {
          state.icon = row[0];
          state.tool = tool;
        } else {
          state.part = row;
          state.tool = "part";
        }
        markTool();
        setStatus(`Click the page to place ${button.textContent}.`);
      });
      grid.append(button);
    }
    host.append(grid);
  };
  add("Library 2 · symbols", LIB2, "icon");
  add("Library 5 · schematic", LIB5, "icon");
  add("Library 9 · parts", LIB9, "part");
  add("Library 10 · map", LIB10, "icon");
  const mine = userSymbolIds(state.doc || { chunks: [] });
  if (mine.length) add("Your symbols", mine.map((id) => [id, `symbol ${id}`]), "icon");
}

function markTool() {
  document.querySelectorAll("#tools button").forEach((button) => {
    button.setAttribute("aria-pressed", button.dataset.tool === state.tool ? "true" : "false");
  });
}

function swatches(host, get, set, allowNone) {
  host.innerHTML = "";
  const paint = (n, label, color) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "swatch";
    button.title = label;
    button.textContent = color ? "" : "∅";
    if (color) button.style.background = color;
    button.setAttribute("aria-pressed", get() === n ? "true" : "false");
    button.addEventListener("click", () => { set(n); swatches(host, get, set, allowNone); });
    host.append(button);
  };
  if (allowNone) paint(0, "No fill", "");
  ["#000", "#fff", "#808080", "#c0c0c0", "#f00", "#800", "#ff0", "#880", "#0f0", "#080", "#0ff", "#088", "#00f", "#008", "#f0f", "#808"].forEach((color, i) => {
    paint(i + 1, "Colour " + (i + 1), color);
  });
}

function buildTools() {
  const host = $("tools");
  for (const [id, label] of TOOLS) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.tool = id;
    button.textContent = label;
    button.addEventListener("click", () => {
      state.tool = id;
      state.points = [];
      state.draft = null;
      markTool();
    });
    host.append(button);
  }
  markTool();
  swatches($("stroke"), () => state.stroke, (n) => { state.stroke = n || 1; }, false);
  swatches($("fill"), () => state.fill, (n) => { state.fill = n; }, true);
}

function undo() {
  if (!state.undo.length) return;
  state.redo.push(clone(state.doc));
  state.doc = state.undo.pop();
  state.dirty = true;
  state.selected = [];
  refresh("Undone.");
}

function redo() {
  if (!state.redo.length) return;
  state.undo.push(clone(state.doc));
  state.doc = state.redo.pop();
  state.dirty = true;
  state.selected = [];
  refresh("Redone.");
}

function doDelete() {
  if (!state.selected.length) return;
  snapshot();
  removeIds(state.doc, state.selected);
  state.selected = [];
  refresh("Edited.");
}

function doDuplicate() {
  if (!state.selected.length) return;
  snapshot();
  duplicateIds(state.doc, state.selected, state.grid, state.grid);
  refresh("Edited.");
}

function doGroup() {
  if (!state.selected.length) return;
  snapshot();
  const id = groupIds(state.doc, state.selected);
  state.selected = id ? [id] : [];
  refresh("Edited.");
}

function doUngroup() {
  if (state.selected.length !== 1) return;
  snapshot();
  ungroup(state.doc, state.selected[0]);
  state.selected = [];
  refresh("Edited.");
}

function doSymbol() {
  if (!state.selected.length) return;
  if (nextUserId(state.doc) == null) { setStatus("All 127 user symbol ids are in use."); return; }
  snapshot();
  const made = makeSymbol(state.doc, state.selected);
  state.selected = made ? [made.node] : [];
  renderLibraries();
  refresh(made ? `Edited. Saved as symbol ${made.id}.` : "Select a drawing first.");
}

function exportFile() {
  if (!state.bytes) return;
  downloadBytes("message.sbrd", state.bytes);
}

function applyMapView() {
  const pic = $("picture");
  const z = state.mapZoom || 1;
  const pan = state.mapPan || { x: 0, y: 0 };
  if (z === 1 && !pan.x && !pan.y) {
    pic.style.transform = "";
    pic.style.transformOrigin = "";
    return;
  }
  pic.style.transform = `translate(${pan.x}px, ${pan.y}px) scale(${z})`;
}

function resetView() {
  state.nudges = new Map();
  state.orbit = { yaw: 0, pitch: 0, zoom: 0 };
  state.mapZoom = 1;
  state.mapPan = { x: 0, y: 0 };
  state.time = 0;
  if ($("scrub")) $("scrub").value = "0";
  applyMapView();
  if (state.received && !state.dirty) {
    state.bytes = state.received;
    showBytes(state.received, false);
    setStatus("Showing the file as it was received.");
    drawOverlay();
    return;
  }
  refresh("View adjustments cleared.");
}

function stripSignatures(doc) {
  for (const chunk of doc.chunks || []) {
    if (!chunk.ops) continue;
    chunk.ops = chunk.ops.filter((op) => op[0] !== "SIG");
  }
}

function markLocallyEdited(doc) {
  let rec = (doc.chunks || []).find((c) => c.type === "r");
  if (!rec) {
    rec = { type: "r", ops: [], cmode: 0 };
    doc.chunks.push(rec);
  }
  rec.ops.push(["META", [[13, "locally edited"]]]);
}

function saveNewFile() {
  if (!state.doc) return;
  const doc = JSON.parse(JSON.stringify(previewDoc()));
  stripSignatures(doc);
  markLocallyEdited(doc);
  let bytes;
  try {
    bytes = state.api.encode(JSON.stringify(doc));
  } catch (err) {
    setStatus(String(err.message || err));
    return;
  }
  downloadBytes("message-edited.sbrd", bytes);
  setStatus("Saved a new message. The received file is unchanged. The new file is locally edited and unsigned.");
}

function saveSidecar() {
  const body = JSON.stringify({
    nudges: [...state.nudges.entries()],
    orbit: state.orbit,
    mapZoom: state.mapZoom || 1,
    mapPan: state.mapPan || { x: 0, y: 0 },
    time: state.time || 0,
  }, null, 2);
  downloadBytes("message.view.json", new TextEncoder().encode(body));
  setStatus("View sidecar saved. The received file was not changed.");
}

function previewSource() {
  if (state.dirty || (state.viewOnly && state.nudges.size)) {
    try {
      return state.api.encode(JSON.stringify(state.viewOnly ? previewDoc() : storedDoc()));
    } catch (_) {
      return state.bytes;
    }
  }
  return state.received || state.bytes;
}

function frameSvg() {
  const bytes = previewSource();
  if (!bytes) return "";
  const hide = !($("include-verify") && $("include-verify").checked);
  const info = JSON.parse(state.api.receiver_export(
    bytes,
    state.time || 0,
    hide,
    state.orbit.yaw || 0,
    state.orbit.pitch || 0,
    state.orbit.zoom || 0,
  ));
  return withMapView(info.svg || "");
}

function withMapView(svg) {
  const z = state.mapZoom || 1;
  const pan = state.mapPan || { x: 0, y: 0 };
  if (!svg || (z === 1 && !pan.x && !pan.y)) return svg;
  return svg
    .replace(/(<svg\b[^>]*>)/, `$1<g transform="translate(${pan.x} ${pan.y}) scale(${z})">`)
    .replace(/<\/svg>\s*$/, "</g></svg>");
}

function loadSvg(svg) {
  return new Promise((resolve, reject) => {
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const img = new Image();
    img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("could not draw the frame")); };
    img.src = url;
  });
}

async function rasterFrame() {
  const svg = frameSvg();
  const img = await loadSvg(svg);
  const canvas = document.createElement("canvas");
  canvas.width = img.naturalWidth || 800;
  canvas.height = img.naturalHeight || 500;
  canvas.getContext("2d").drawImage(img, 0, 0);
  return canvas;
}

function pdfFromJpeg(jpeg, w, h) {
  const pw = 612, ph = 792;
  const scale = Math.min(pw / w, ph / h);
  const dw = (w * scale).toFixed(2), dh = (h * scale).toFixed(2);
  const x = ((pw - w * scale) / 2).toFixed(2), y = ((ph - h * scale) / 2).toFixed(2);
  const content = `q ${dw} 0 0 ${dh} ${x} ${y} cm /Im Do Q\n`;
  const enc = new TextEncoder();
  const cBytes = enc.encode(content);
  const objects = [];
  const add = (s) => { objects.push(enc.encode(s)); };
  add("1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n");
  add("2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n");
  add(`3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 ${pw} ${ph}] /Contents 4 0 R /Resources << /XObject << /Im 5 0 R >> >> >> endobj\n`);
  add(`4 0 obj << /Length ${cBytes.length} >> stream\n${content}endstream endobj\n`);
  const header = enc.encode("%PDF-1.4\n");
  const imgHead = enc.encode(`5 0 obj << /Type /XObject /Subtype /Image /Width ${w} /Height ${h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpeg.length} >> stream\n`);
  const imgTail = enc.encode("\nendstream endobj\n");
  let pos = header.length;
  const xref = [0];
  const parts = [header];
  for (const obj of objects) {
    xref.push(pos);
    parts.push(obj);
    pos += obj.length;
  }
  xref.push(pos);
  parts.push(imgHead, jpeg, imgTail);
  pos += imgHead.length + jpeg.length + imgTail.length;
  let xrefBody = `xref\n0 ${xref.length}\n0000000000 65535 f \n`;
  for (let i = 1; i < xref.length; i++) xrefBody += `${String(xref[i]).padStart(10, "0")} 00000 n \n`;
  xrefBody += `trailer << /Size ${xref.length} /Root 1 0 R >>\nstartxref\n${pos}\n%%EOF`;
  parts.push(enc.encode(xrefBody));
  const total = parts.reduce((n, p) => n + p.length, 0);
  const out = new Uint8Array(total);
  let o = 0;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}

async function exportFrame(kind) {
  const svg = frameSvg();
  if (!svg) return;
  if (kind === "svg") {
    downloadBytes("frame.svg", new TextEncoder().encode(svg));
  } else {
    const canvas = await rasterFrame();
    const type = kind === "jpeg" || kind === "pdf" ? "image/jpeg" : "image/png";
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, type, 0.92));
    const bytes = new Uint8Array(await blob.arrayBuffer());
    if (kind === "pdf") downloadBytes("frame.pdf", pdfFromJpeg(bytes, canvas.width, canvas.height));
    else downloadBytes(kind === "jpeg" ? "frame.jpg" : "frame.png", bytes);
  }
  setStatus("Exported the current frame.");
}

async function openBytes(bytes, name) {
  stopPlay();
  state.received = bytes.slice();
  state.original = state.received;
  state.bytes = state.received;
  state.dirty = false;
  state.nudges = new Map();
  state.orbit = { yaw: 0, pitch: 0, zoom: 0 };
  state.mapZoom = 1;
  state.mapPan = { x: 0, y: 0 };
  state.hidden = new Set();
  state.selected = [];
  state.undo = [];
  state.redo = [];
  let decodeError = "";
  try {
    state.doc = JSON.parse(state.api.decode_json(bytes));
    state.doc.names = state.doc.names || {};
  } catch (err) {
    decodeError = String(err.message || err);
    state.doc = null;
  }
  $("name").textContent = name || "opened file";
  if (!state.doc) {
    state.bytes = bytes;
    showBytes(bytes);
    $("tree").innerHTML = "";
    setStatus(decodeError);
    return;
  }
  if (needsBasemap(state.doc)) {
    try {
      await loadBasemap(state.api, () => {});
    } catch (err) {
      showBytes(bytes);
      renderTree();
      setStatus("Natural Earth land was not used (" + (err.message || err) + "). Vectors still draw.");
      return;
    }
  }
  showBytes(bytes);
  drawOverlay();
  renderTree();
  renderProps();
  renderInventory();
  renderLibraries();
  renderRepeat();
  if (!decodeError) setStatus("");
}

function newDrawing() {
  stopPlay();
  state.doc = blankDoc(800, 500);
  state.original = null;
  state.received = null;
  state.dirty = true;
  state.nudges = new Map();
  state.orbit = { yaw: 0, pitch: 0, zoom: 0 };
  state.mapZoom = 1;
  state.mapPan = { x: 0, y: 0 };
  state.time = 0;
  applyMapView();
  state.hidden = new Set();
  state.selected = [];
  state.undo = [];
  state.redo = [];
  $("name").textContent = "new drawing";
  refresh("New drawing.");
}

function stopPlay() {
  if (state.raf) cancelAnimationFrame(state.raf);
  state.raf = 0;
  if (state.actx) { state.actx.close(); state.actx = null; }
}

function showPopover(id) {
  const box = $("popover");
  const node = resolve(state.doc, id);
  if (!node || !node.op) { box.hidden = true; return; }
  const slice = sliceOf(id);
  const op = node.op;
  const lines = [`<strong>${op[0]}</strong> ${summary(op)}`];
  let qr = "";
  for (const item of slice) {
    if (item[0] === "USE") lines.push(symbolName(item[1]));
    if (item[0] === "TEXT") lines.push(String(item[2] || ""));
    if (item[0] === "QR") { qr = String(item[4] || ""); lines.push(qr); }
    if (item[0] === "GEOMARK") lines.push(String(item[4] || ""));
    if (item[0] === "CHART") {
      const sets = (state.doc.chunks || []).flatMap((c) => (c.ops || []).filter((row) => row[0] === "DATASET"));
      for (const set of sets) lines.push("data " + JSON.stringify(set[3] || set[2] || "").slice(0, 160));
    }
  }
  if (state.view && state.view.spice && slice.some((item) => item[0] === "USE" || item[0] === "SCHEM")) {
    lines.push(state.view.spice.split("\n").slice(0, 8).join("\n"));
  }
  const link = (state.view && state.view.links || []).find((item) => item && item.target);
  if (slice.some((item) => item[0] === "LINK") && link) lines.push(link.target);
  box.innerHTML = lines.map((line) => `<p>${escapeHtml(line)}</p>`).join("");
  if (/^https?:\/\//.test(qr)) {
    const a = document.createElement("a");
    a.href = qr;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = "Open";
    box.append(a);
  }
  if (op[0] === "LINK" && link && link.target) {
    const a = document.createElement("a");
    a.href = link.target;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = "Open link";
    box.append(a);
  }
  const hitBox = boxes(state.doc).get(id);
  if (hitBox) {
    box.style.left = `${Math.max(8, hitBox.x)}px`;
    box.style.top = `${Math.max(8, hitBox.y)}px`;
  }
  box.hidden = false;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

function play() {
  if (state.raf) { stopPlay(); return; }
  if (!state.view) return;
  const tl = state.view.timeline || {};
  const dur = (tl.duration_ms || 0) / 1000;
  const ctx = new AudioContext();
  state.actx = ctx;
  for (const clip of state.view.audio || []) playClip(clip, ctx, ctx.currentTime + 0.05);
  if (dur <= 0) return;
  const bytes = state.bytes;
  const t0 = performance.now();
  const frame = () => {
    let t = (performance.now() - t0) / 1000;
    if (tl.loop && dur > 0) t %= dur;
    if (!tl.loop && t > dur) { state.raf = 0; return; }
    const info = JSON.parse(state.api.receiver(bytes, t));
    $("picture").innerHTML = info.svg;
    state.raf = requestAnimationFrame(frame);
  };
  state.raf = requestAnimationFrame(frame);
}

function onKey(ev) {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName);
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "z") {
    ev.preventDefault();
    if (ev.shiftKey) redo(); else undo();
    return;
  }
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "y") { ev.preventDefault(); redo(); return; }
  if (typing) return;
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "d") { ev.preventDefault(); doDuplicate(); }
  else if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "g") {
    ev.preventDefault();
    if (ev.shiftKey) doUngroup(); else doGroup();
  } else if (ev.key === "Delete" || ev.key === "Backspace") doDelete();
  else if (ev.key === "Escape") { state.points = []; state.draft = null; selectOnly(null); }
  else if (ev.key === "Enter") finishPoly();
  else if (ev.key === "ArrowLeft") { snapshot(); nudge(state.doc, state.selected, -state.grid, 0); refresh("Edited."); }
  else if (ev.key === "ArrowRight") { snapshot(); nudge(state.doc, state.selected, state.grid, 0); refresh("Edited."); }
  else if (ev.key === "ArrowUp") { snapshot(); nudge(state.doc, state.selected, 0, -state.grid); refresh("Edited."); }
  else if (ev.key === "ArrowDown") { snapshot(); nudge(state.doc, state.selected, 0, state.grid); refresh("Edited."); }
  else if (ev.key === "[") { if (state.selected[0]) { snapshot(); reorder(state.doc, state.selected[0], -1); refresh("Edited."); } }
  else if (ev.key === "]") { if (state.selected[0]) { snapshot(); reorder(state.doc, state.selected[0], 1); refresh("Edited."); } }
}

async function openSample(item) {
  const res = await fetch(item.file);
  if (!res.ok) { setStatus("Could not fetch " + item.file); return; }
  const bytes = new Uint8Array(await res.arrayBuffer());
  document.querySelectorAll("#samples button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.id === item.id ? "true" : "false"));
  await openBytes(bytes, item.title);
}

async function main() {
  setStatus("Loading the preview engine…");
  state.api = await loadCore();
  buildTools();
  renderLibraries();
  $("new").addEventListener("click", newDrawing);
  $("open").addEventListener("click", () => $("file").click());
  $("file").addEventListener("change", async () => {
    const file = $("file").files && $("file").files[0];
    if (!file) return;
    await openBytes(new Uint8Array(await file.arrayBuffer()), file.name);
  });
  $("save").addEventListener("click", exportFile);
  $("export").addEventListener("click", exportFile);
  $("reset-view").addEventListener("click", resetView);
  $("save-new").addEventListener("click", saveNewFile);
  $("save-view").addEventListener("click", saveSidecar);
  $("export-png").addEventListener("click", () => exportFrame("png"));
  $("export-jpeg").addEventListener("click", () => exportFrame("jpeg"));
  $("export-svg").addEventListener("click", () => exportFrame("svg"));
  $("export-pdf").addEventListener("click", () => exportFrame("pdf"));
  $("undo").addEventListener("click", undo);
  $("redo").addEventListener("click", redo);
  $("delete").addEventListener("click", doDelete);
  $("duplicate").addEventListener("click", doDuplicate);
  $("group").addEventListener("click", doGroup);
  $("ungroup").addEventListener("click", doUngroup);
  $("symbol").addEventListener("click", doSymbol);
  $("forward").addEventListener("click", () => { if (state.selected[0]) { snapshot(); reorder(state.doc, state.selected[0], 1); refresh("Edited."); } });
  $("back").addEventListener("click", () => { if (state.selected[0]) { snapshot(); reorder(state.doc, state.selected[0], -1); refresh("Edited."); } });
  $("play").addEventListener("click", play);
  $("snap").addEventListener("change", () => { state.snap = $("snap").checked; drawOverlay(); });
  $("viewonly").addEventListener("change", () => {
    state.viewOnly = $("viewonly").checked;
    if (!state.viewOnly) state.nudges = new Map();
    refresh(state.viewOnly ? "Moves stay on this screen." : "");
  });
  $("scrub").addEventListener("input", () => {
    state.time = Number($("scrub").value) / 1000;
    if (state.bytes) showBytes(state.bytes, false);
  });
  const orbitBy = (yaw, pitch, zoom) => {
    state.orbit.yaw += yaw;
    state.orbit.pitch += pitch;
    if (zoom) state.orbit.zoom = zoom;
    refresh("Local 3D view. The file is unchanged.");
  };
  $("yaw-left").addEventListener("click", () => orbitBy(-0.4, 0, state.orbit.zoom));
  $("yaw-right").addEventListener("click", () => orbitBy(0.4, 0, state.orbit.zoom));
  $("pitch-up").addEventListener("click", () => orbitBy(0, -0.3, state.orbit.zoom));
  $("zoom-in").addEventListener("click", () => orbitBy(0, 0, (state.orbit.zoom || 1) * 0.8));
  $("orbit-reset").addEventListener("click", () => { state.orbit = { yaw: 0, pitch: 0, zoom: 0 }; refresh(""); });
  $("view").addEventListener("wheel", (ev) => {
    if (!state.doc) return;
    const map = findMap(state.doc);
    if (!map) return;
    const p = point(ev);
    const x = map[1][0], y = map[1][1];
    if (p[0] < x || p[1] < y || p[0] > x + map[2] || p[1] > y + map[3]) return;
    ev.preventDefault();
    const next = Math.min(3, Math.max(0.6, (state.mapZoom || 1) * (ev.deltaY < 0 ? 1.08 : 0.92)));
    state.mapZoom = next;
    $("picture").style.transformOrigin = `${p[0]}px ${p[1]}px`;
    applyMapView();
  }, { passive: false });
  $("width").addEventListener("change", () => { state.width = Math.max(1, Number($("width").value) || 1); });
  const view = $("view");
  view.addEventListener("pointerdown", onDown);
  view.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("keydown", onKey);
  view.addEventListener("dragover", (ev) => ev.preventDefault());
  view.addEventListener("drop", async (ev) => {
    ev.preventDefault();
    const file = ev.dataTransfer.files && ev.dataTransfer.files[0];
    if (file) await openBytes(new Uint8Array(await file.arrayBuffer()), file.name);
  });
  const catalog = await fetch("samples/catalog.json").then((r) => r.json());
  const samples = $("samples");
  for (const item of catalog) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.id = item.id;
    button.innerHTML = `${item.title}<small>${item.about}</small>`;
    button.addEventListener("click", () => openSample(item));
    samples.append(button);
  }
  const first = catalog.find((item) => item.id === "qsl") || catalog[0];
  if (first) await openSample(first);
  else newDrawing();
}

main().catch((err) => setStatus(String(err.message || err)));
