import {typeLegacyFrames} from "./map-types.js";
import {mapControls} from "./map-controls.js";
import {information} from "./info-products.js";
import {requestFields, readRequest, showRequest, replyDocument} from "./info-service.js";
import { matchesSymbol, searchTerms } from "./symbol-search.js";
import {scriptureControls} from "./scripture.js";
import {gradientFill} from "./fills.js";
import { downloadBytes, formatBytes, loadBasemap, loadCore, needsBasemap } from "./core.js";
import { resetTiles, paintTiles } from "./maps.js";
import { receiverControls } from "./receiver.js";
import { recordControls } from "./card-records.js";
import { cardMaker } from "./card-maker.js";
let maker;
let documentRequest = 0;
import { animatedGif, recordWebm, webmType } from "./animation.js";
import { playClip } from "./audio.js";
import {
  LIB2, LIB5, airtime, appendOps, blankDoc, boxes, buildTree, clone, convertRepeats,
  defaultMap, dimHex, duplicateIds, effectParts, objectBounds, symbolDefinitions, filterHidden, findMap, groupIds, hitStack, hitsIn, lonLat,
  makeSymbol, nextUserId, nudge, objectOps, pageSize, removeIds, reorder, repeatedKeys,
  setComponentBoxes, resolve, scaleSelection, setRotate, setTranslate, summary, symbolsInUse, toHex, ungroup, userSymbolIds,
} from "./model.js";

let syncMapControls = () => {};
let renderRecords = () => {};
let renderPassages = () => {};
let exporting = false;
const $ = (id) => document.getElementById(id);
const TOOLS = [
  ["select", "Select"], ["line", "Line"], ["polyline", "Polyline"], ["rect", "Rect"],
  ["ellipse", "Ellipse"], ["arc", "Arc"], ["text", "Text"], ["arrow", "Arrow"],
  ["icon", "Icon"], ["pin", "Pin"], ["path", "Path"], ["chart", "Chart"],
  ["qr", "QR"], ["dim", "Dim"],
];

const toolHints = {
  select: "Select · Tap an object to edit it or drag it to move. Tap again to cycle layers.",
  rect: "Rectangle · Drag from one corner to the opposite corner.",
  ellipse: "Ellipse · Drag across the area the ellipse should fill.",
  line: "Line · Drag from the start to the end.",
  arrow: "Arrow · Drag toward the arrowhead.",
  dim: "Dimension · Drag between the two points to measure.",
  text: "Text · Enter your words and size in Draw, then tap the canvas.",
  qr: "QR · Enter a link or text in Draw, then tap to place the code.",
  image: "Image · Choose a PNG or JPEG in Draw, then tap to place it.",
  chart: "Chart · Tap to place a chart, then edit the series in Properties.",
  icon: "Icon · Tap to place the selected drawing symbol.",
  part: "Schematic part · Tap to place the selected component.",
  logo: "Logo · Tap to place the selected logo.",
  pin: "Pin · Enter a waypoint label, then tap the map.",
  arc: "Arc · Tap the centre, start, then end.",
  polyline: "Polyline · Tap each corner, then choose Finish.",
  path: "Path · Tap each waypoint, then choose Finish.",
};

function updateGuide() {
  const count = state.points.length;
  const multi = ["polyline","path"].includes(state.tool);
  const arcSteps = ["Tap the centre.","Tap the start of the arc.","Tap the end of the arc."];
  $("tool-hint").textContent = state.tool === "arc" ? "Arc · " + arcSteps[count] :
    toolHints[state.tool] + (multi && count ? " Points placed: " + count : "");
  $("finish-points").hidden = !multi;
  $("finish-points").disabled = count < 2;
  $("cancel-points").hidden = !count;
}

const state = {
  api: null,
  doc: null,
  receipt: null,
  displayBytes: null,
  time: 0,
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
  libraryItem: null,
  library: [],
  libraryById: new Map(),
  cycle: null,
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

function point(ev, snap = true) {
  const svg = $("picture").querySelector("svg");
  if (!svg) return [0, 0];
  const rect = svg.getBoundingClientRect();
  const w = Number(svg.getAttribute("width")) || rect.width;
  const h = Number(svg.getAttribute("height")) || rect.height;
  const x = ((ev.clientX - rect.left) / rect.width) * w;
  const y = ((ev.clientY - rect.top) / rect.height) * h;
  const position = [(x - state.mapPan.x) / state.mapZoom, (y - state.mapPan.y) / state.mapZoom];
  return snap ? snapPoint(position) : position;
}

function snapshot() {
  state.undo.push({doc:clone(state.doc), hidden:new Set(state.hidden)});
  if (state.undo.length > 80) state.undo.shift();
  state.redo = [];
  state.dirty = true;
}

function storedDoc() {
  return filterHidden(state.doc, state.hidden);
}

function previewDoc(visibleOnly = true) {
  const copy = clone(state.doc);
  const moves = [...state.nudges].sort(([a], [b]) =>
    (resolve(copy, b)?.index || 0) - (resolve(copy, a)?.index || 0));
  for (const [id, delta] of moves) nudge(copy, [id], delta.dx, delta.dy);
  return visibleOnly ? filterHidden(copy, state.hidden) : copy;
}

function editedBytes(doc) {
  const copy = clone(doc);
  typeLegacyFrames(copy);
  stripSignatures(copy);
  markLocallyEdited(copy);
  return state.api.encode(JSON.stringify(copy));
}

function refresh(message) {
  if (!state.doc) return;
  try {
    state.bytes = state.dirty ? editedBytes(storedDoc()) : state.received;
    const local = state.nudges.size > 0;
    state.displayBytes = local ? editedBytes(previewDoc()) : state.bytes;
    showBytes(state.displayBytes);
  } catch (err) {
    setStatus(String(err.message || err));
    return;
  }
  if (message) setStatus(message);
  drawOverlay();
  renderTree();
  renderProps();
  renderInventory();
  renderLibraries();
  renderRepeat();
  renderPassages();
}

function receiver(bytes, time) {
  const { yaw, pitch, zoom } = state.orbit;
  return JSON.parse(state.api.receiver_view(bytes, time, yaw, pitch, zoom));
}

function paintFrame(info) {
  $("picture").innerHTML = info.svg;
  const svg = $("picture").querySelector("svg");
  if (!svg) return;
  svg.classList.add("recv");
  if (state.receipt?.badge.length && !svg.querySelector(".scribe-verification")) {
    for (const path of state.receipt.badge) svg.append(path.cloneNode(true));
  }
  transformDrawing(svg);
  paintTiles(svg, info.tiles, message => { $("map-status").textContent = message; });
}

function showBytes(bytes) {
  syncMapControls(state.doc,!maker?.active && !state.viewOnly);
  renderRecords();
  const info = receiver(bytes, state.time || 0);
  state.view = info;
  const account = JSON.parse(state.api.inspect(state.bytes));
  if (bytes === state.received && !state.receipt) {
    const svg = new DOMParser().parseFromString(info.svg, "image/svg+xml");
    state.receipt = {
      verified: info.verified,
      badge: [...svg.querySelectorAll(".scribe-verification")],
      notices: [...info.notices, ...(account.warnings || []), ...(account.undecodable || []), account.reject],
    };
  }
  paintFrame(info);
  $("bytes").textContent = formatBytes(state.bytes.length);
  const air = airtime(state.bytes.length);
  $("airtime").textContent = `${air.seconds.toFixed(2)} s on the air · ${air.data} frame${air.data === 1 ? "" : "s"} · mode ${air.mode}`;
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
    .concat(state.receipt?.notices || [], state.loadNotice || [], account.warnings || [])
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
  const timeline = info.timeline?.duration_ms || 0;
  const audioTime = (info.audio || []).reduce((end, clip) => Math.max(end, playClip(clip, null)), 0);
  state.duration = Math.max(timeline / 1000, audioTime);
  $("play").disabled = !state.duration;
  $("scrub").disabled = !state.duration;
  $("scrub").max = String(Math.round(state.duration * 1000));
  $("export-gif").disabled = !timeline || exporting;
  $("export-webm").disabled = !timeline || exporting || !webmType();
  const verify = $("verify");
  const verified = state.receipt?.verified ?? info.verified;
  verify.hidden = typeof verified !== "boolean";
  const status = verified ? "verified" : "unverified";
  verify.textContent = state.dirty || state.nudges.size ? `Received file ${status} · adjusted view` : status;
  verify.classList.toggle("bad", verified === false);
  $("orbit").hidden = !JSON.stringify(state.doc || {}).includes("M3_DRAW");
  if (state.selected.length === 1) showPopover(state.selected[0]);
}

function drawOverlay() {
  updateGuide();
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
  const map = state.doc ? boxes(state.nudges.size ? previewDoc(false) : state.doc) : new Map();
  for (const id of state.selected) {
    const b = state.component?.id === id ? state.component.bounds : null;
    const box = b ? {x:b[0],y:b[1],w:b[2]-b[0],h:b[3]-b[1]} : map.get(id);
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
    const w=Math.abs(b[0]-a[0]), h=Math.abs(b[1]-a[1]);
    if (state.tool==="rect") parts.push(`<rect x="${Math.min(a[0],b[0])}" y="${Math.min(a[1],b[1])}" width="${w}" height="${h}" class="draft" fill="none"/>`);
    else if (state.tool==="ellipse") parts.push(`<ellipse cx="${(a[0]+b[0])/2}" cy="${(a[1]+b[1])/2}" rx="${w/2}" ry="${h/2}" class="draft" fill="none"/>`);
    else parts.push(`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" class="draft"/>`);
  }
  if (state.points.length) {
    parts.push(`<polyline points="${state.points.map(p=>p.join(",")).join(" ")}" class="draft" fill="none"/>`);
    for (const [x,y] of state.points) parts.push(`<circle cx="${x}" cy="${y}" r="3" class="handle"/>`);
  }
  overlay.style.left = `${$("picture").offsetLeft}px`;
  overlay.style.top = `${$("picture").offsetTop}px`;
  overlay.innerHTML = `<g transform="${mapTransform()}">${parts.join("")}</g>`;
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
  if (state.component || state.selected.length !== 1 || !state.doc) return null;
  const box = boxes(state.doc).get(state.selected[0]);
  if (!box) return null;
  for (const [name, pt] of Object.entries(handlePoints(box))) {
    if (Math.hypot(pt[0] - p[0], pt[1] - p[1]) <= 8) return name;
  }
  return null;
}

function selectOnly(id) {
  state.component = null;
  state.selected = id ? [id] : [];
  renderTree();
  renderProps();
  drawOverlay();
  if (id) showPopover(id);
  else $("popover").hidden = true;
}

function toggleSelect(id) {
  state.component=null;
  const i = state.selected.indexOf(id);
  if (i >= 0) state.selected.splice(i, 1);
  else state.selected.push(id);
  renderTree();
  renderProps();
  drawOverlay();
}

function finishDraw(ops, beforeAppend) {
  const alpha = alphaValue("object-alpha");
  if (alpha === null) {setStatus("Object opacity must be between 0 and 100.");return;}
  snapshot();
  state.component=null;
  if (beforeAppend) beforeAppend();
  if (alpha < 255) ops = setOpacity(ops,alpha);
  const id = appendOps(state.doc, ops);
  state.selected = [id];
  state.draft = null;
  state.points = [];
  refresh("Edited.");
}

function onDown(ev) {
  if (maker?.active) { maker.place(point(ev,false)); return; }
  if (ev.button !== 0 || !state.doc || ev.target.closest("a,button")) return;
  const p = point(ev);
  if (state.tool === "select") {
    if (ev.altKey && overMap(p)) {
      state.drag = { kind: "pan", cx: ev.clientX, cy: ev.clientY, pan: { ...state.mapPan } };
      return;
    }
    const raw = point(ev, false);
    const ids = hitStack(state.nudges.size ? previewDoc(false) : state.doc, ...raw, state.hidden);
    const sameSpot = state.cycle && Math.hypot(ev.clientX-state.cycle.x,ev.clientY-state.cycle.y) < 5 &&
      ids.join() === state.cycle.ids && ids.includes(state.selected[0]);
    const handle = !state.viewOnly && !(sameSpot && ids.length>1) && hitHandle(raw);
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
    const [hitX, hitY] = point(ev, false);
    const part = state.view?.components?.findLast(({ bounds: [l, t, r, b] }) =>
      hitX >= l && hitX <= r && hitY >= t && hitY <= b);
    if (part && !ids.some(id => sliceOf(id).some(op=>op[0]==="SCHEM"))) {
      const edit = !state.viewOnly && findEditablePart(part);
      selectOnly(edit?.id);
      state.component = edit;
      if (edit) {
        state.drag = {kind:"component", origin:raw, edit, before:clone(state.doc)};
        renderProps();
        drawOverlay();
      }
      const box = $("popover");
      box.textContent = [part.reference, part.kind, part.value].filter(Boolean).join(" · ");
      box.style.left = `${ev.clientX - $("view").getBoundingClientRect().left}px`;
      box.style.top = `${ev.clientY - $("view").getBoundingClientRect().top + 12}px`;
      box.hidden = false;
      return;
    }
    const selectedHit = ids.find(id => state.selected.includes(id));
    const id = selectedHit && !ev.shiftKey ? selectedHit : ids[0];
    if (ev.shiftKey && id) { state.cycle=null; toggleSelect(id); }
    else if (id) {
      const clickId = sameSpot ? ids[(ids.indexOf(state.selected[0])+1) % ids.length] : ids[0];
      if (!state.selected.includes(id)) selectOnly(id);
      state.drag = { kind:"move", id, ids:[...state.selected], p, before:clone(state.doc), origin:p,
        clickId, cycle:{x:ev.clientX,y:ev.clientY,ids:ids.join()}, previous:new Map(state.nudges) };
    } else {
      state.component = null;
      state.cycle = null;
      state.selected = [];
      state.draft = { kind: "marquee", a: p, b: p };
      renderTree();
      renderProps();
      drawOverlay();
    }
    return;
  }
  if (["text", "icon", "pin", "chart", "qr", "image", "part", "logo"].includes(state.tool)) {
    placeClick(p);
    return;
  }
  if (state.tool === "polyline" || state.tool === "path") {
    state.points.push(p);
    drawOverlay();
    setStatus(state.points.length + " points. Choose Finish or press Enter.");
    return;
  }
  if (state.tool === "arc") {
    state.points.push(p);
    drawOverlay();
    if (state.points.length === 3) placeArc(state.points);
    else setStatus(state.points.length === 1 ? "Click the start of the arc." : "Click the end of the arc.");
    return;
  }
  state.draft = { kind: "draw", a: p, b: p };
}

// Match the rendered part to its source record. A transformed or reused instance may
// have different canvas bounds; only edit when the source is unambiguous.
function findEditablePart(component) {
  const matches = [];
  state.doc.chunks.forEach((chunk, ci) => {
    (chunk.ops || []).forEach((op,i) => {
      if (op[0] !== "SCHEM") return;
      for (const part of JSON.parse(state.api.schematic_parts(op[1].$hex))) {
        if (part.reference === component.reference && part.bounds.every((v,k)=>Math.abs(v-component.bounds[k])<0.01)) {
          matches.push({...part,id:`c${ci}.o${i}`,hex:op[1].$hex});
        }
      }
    });
  });
  return matches.length === 1 ? matches[0] : null;
}

function movePart(part,x,y,rotation) {
  const op = resolve(state.doc,part.id).op;
  const hex = state.api.edit_schematic_part(part.hex,part.index,x,y,rotation);
  op[1] = {$hex:hex};
  const updated = JSON.parse(state.api.schematic_parts(hex)).find(p => p.index === part.index);
  state.component = {...updated,id:part.id,hex};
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
  if (maker?.active) return;
  if (!state.doc) return;
  const p = point(ev);
  if (state.drag && state.drag.kind === "pan") {
    const svg = $("picture").querySelector("svg");
    const units = svg.viewBox.baseVal.width / svg.getBoundingClientRect().width;
    state.mapPan = {
      x: state.drag.pan.x + (ev.clientX - state.drag.cx) * units,
      y: state.drag.pan.y + (ev.clientY - state.drag.cy) * units,
    };
    applyMapView();
    return;
  }
  if (state.drag) {
    applyDrag(state.drag.kind === "component" ? point(ev,false) : p);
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
  if (drag.kind === "component") {
    const part = drag.edit;
    const x = part.x + Math.round((p[0]-drag.origin[0])/part.step);
    const y = part.y + Math.round((p[1]-drag.origin[1])/part.step);
    if (x === state.component.x && y === state.component.y) return;
    drag.moved = true;
    movePart(part,x,y,part.rotation);
    state.dirty = true;
    refresh("Edited.");
    return;
  }
  if (drag.kind === "move") {
    const dx = p[0] - drag.origin[0];
    const dy = p[1] - drag.origin[1];
    if (!drag.moved && dx === 0 && dy === 0) return;
    drag.moved = true;
    if (state.viewOnly) {
      for (const id of drag.ids) {
        const old = drag.previous.get(id);
        state.nudges.set(id,{dx:(old?.dx || 0)+dx,dy:(old?.dy || 0)+dy});
      }
      refresh("Moved on this screen.");
      return;
    }
    state.doc = clone(drag.before);
    nudge(state.doc, [...drag.ids].reverse(), dx, dy);
    state.dirty = true;
    refresh("Edited.");
    return;
  }
  if (!drag.moved && p[0]===drag.p[0] && p[1]===drag.p[1]) return;
  drag.moved=true;
  const node = resolve(state.doc, drag.id);
  if (!node) return;
  const end = spanEnd(node.list, node.index);
  node.list.splice(node.index, end - node.index, ...clone(drag.ops));
  if (drag.kind === "rot") {
    const box = drag.box;
    const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
    const ang = Math.atan2(p[1] - cy, p[0] - cx);
    const start = Math.atan2(drag.p[1] - cy, drag.p[0] - cx);
    const rotation = drag.ops.find(op => op[0] === "ROTATE")?.[1] || 0;
    setRotate(state.doc, drag.id, rotation + Math.round((ang - start) / (Math.PI * 2) * 1024));
  } else {
    const box = drag.box;
    const dx = p[0] - drag.p[0];
    const dy = p[1] - drag.p[1];
    let sx = 1, sy = 1;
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
  if (maker?.active) return;
  if (state.drag && state.drag.kind === "pan") {
    state.drag = null;
    setStatus("Map moved on this screen.");
    return;
  }
  if (state.drag) {
    if (["component","resize","rot"].includes(state.drag.kind) && !state.drag.moved) { state.drag=null; return; }
    if (state.drag.kind === "move" && !state.drag.moved) {
      const {clickId, cycle} = state.drag;
      state.drag = null;
      selectOnly(clickId);
      state.cycle = cycle;
      return;
    }
    state.cycle = null;
    if (state.drag.kind !== "move" || !state.viewOnly) {
      state.undo.push({doc:state.drag.before, hidden:new Set(state.hidden)});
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
  else if (state.tool === "rect" || state.tool === "ellipse") {
    const shape = boxOps(a, b, state.tool);
    finishDraw(shape, () => applyFill(shape));
  }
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

function alphaValue(id) {
  const input=$(id);
  return input.value && input.checkValidity() ? Math.round(input.valueAsNumber*255/100) : null;
}

function setOpacity(ops,value) {
  const group=ops[0][0]==="PUSH" && spanEnd(ops,0)===ops.length ? [...ops] : [["PUSH"],...ops,["POP"]];
  if(group[1]?.[0]==="ALPHA") group.splice(1,1);
  if(value!==255) group.splice(1,0,["ALPHA",value]);
  return group;
}

function changeAppearance(transform) {
  if(state.selected.length!==1 || !state.doc) {setStatus("Select one object or group first.");return;}
  const id=state.selected[0], node=resolve(state.doc,id);
  if(!node || !boxes(state.doc).has(id)){setStatus("Choose an object on the canvas.");return;}
  const ops=sliceOf(id);
  const next=transform(ops,node);
  if(!next)return;
  node.list.splice(node.index,ops.length,...next);
  state.selected=[id.replace(/^c\d+/,"c"+state.doc.chunks.indexOf(node.chunk))];
  state.component=null;
  refresh("Appearance changed.");
}

function applyFill(ops) {
  const shape = ops.find(op => ["RECT","RRECT","ELLIPSE","CIRCLE"].includes(op[0]));
  const fill = ops.find(op => op[0] === "FILL");
  if (!shape || !fill) return false;
  const [x,y] = shape[1], w=shape[2], h=shape[3] || w;
  const box = ["CIRCLE","ELLIPSE"].includes(shape[0]) ? [x-w,y-h,2*w,2*h] : [x,y,w,h];
  const kind = $("fill-mode").value;
  fill[1] = kind === "solid" ? state.fill : gradientFill(state.doc,kind,$("fill-start").value,$("fill-end").value,box,alphaValue("stop-start") ?? 255,alphaValue("stop-end") ?? 255);
  return true;
}

function placeClick(p) {
  const label = $("label").value.trim();
  if (state.tool === "text") {
    if (!label) { setStatus("Type the text first."); return; }
    finishDraw(objectOps(p[0], p[1], 0, [
      ["WIDTH", state.width], ["TSIZE", state.textSize], ["TCOLOR", state.stroke || 1], ["TALIGN", 0], ["TEXT", [0, 4], label],
    ]));
    return;
  }
  if (state.tool === "icon") {
    const item = state.libraryItem?.id === state.icon ? state.libraryItem : state.libraryById.get(state.icon);
    if (item?.requires && userSymbolIds(state.doc).includes(item.id)) {
      setStatus("This drawing already defines symbol " + item.id + ". Choose its version under This message.");
      return;
    }
    const required = item?.requires;
    const conflict = required && state.doc.chunks.find(c=>c.type==="H").ops.find(op=>
      op[0]==="REQLIB" && op[1]===required[0] && (op[2]!==required[1] || op[3]?.$hex!==required[2]));
    if (conflict) { setStatus("This drawing requires a different version of this symbol library."); return; }
    finishDraw([["USE",state.icon,p,16]], () => pinSymbolLibrary(state.doc,item));
    return;
  }
  if (state.tool === "part") {
    const item = state.libraryItem;
    finishDraw(objectOps(...p, 0, [["SCHEM", {$hex:item.hex}]]));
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
    const records = state.doc.chunks.find(c=>c.type==="r");
    const dataset = records?.ops.find(op=>op[0]==="DATASET");
    const id = dataset?.[1] ?? 1;
    finishDraw(objectOps(...p,0,[["CHART",[-90,-55],180,110,id,16]]), () => {
      if (dataset) return;
      const chunk = records || {type:"r",ops:[],cmode:0};
      if (!records) state.doc.chunks.push(chunk);
      chunk.ops.push(["DATASET",id,[[10,0]],[["S",[1,3,2,5,4,3]]]]);
    });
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
  const doc = state.doc;
  try {
    const bytes = new Uint8Array(await file.arrayBuffer());
    const codec = bytes[0] === 0x89 && bytes[1] === 0x50 ? 1 :
      bytes[0] === 0xff && bytes[1] === 0xd8 ? 2 : 0;
    if (!codec) throw new Error("Unsupported image");
    const bitmap = await createImageBitmap(file, { imageOrientation: "none" });
    const scale = Math.min(1, 180 / Math.max(bitmap.width, bitmap.height));
    const w = Math.max(1, Math.round(bitmap.width * scale));
    const h = Math.max(1, Math.round(bitmap.height * scale));
    bitmap.close();
    if (state.doc !== doc || state.tool !== "image") return;
    finishDraw(objectOps(...p, 0, [["IMAGE", [-Math.round(w/2), -Math.round(h/2)], w, h, codec, { $hex: toHex(bytes) }]]));
  } catch {
    if (state.doc === doc) setStatus("Could not read this image. Choose a PNG or JPEG and try again.");
  }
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
  line.innerHTML = `<span class="op">${escapeHtml(name)}</span><span class="args">${escapeHtml(node.args || "")}</span><span class="cost">${node.bytes ? node.bytes + " B" : ""}</span>`;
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
      snapshot();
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
  if (!state.selected.includes(state.component?.id)) state.component=null;
  for (const action of ["delete","duplicate","group","ungroup","symbol","back","forward"]) {
    $(action).disabled=Boolean(state.component);
  }
  host.innerHTML = "";
  if(state.selected.length===1 && boxes(state.doc).has(state.selected[0])){
    const lab=document.createElement("label"), control=document.createElement("input");
    const ops=sliceOf(state.selected[0]);
    lab.textContent="Selected opacity (%)"; control.type="number";control.min=0;control.max=100;
    control.value=ops[0]?.[0]==="PUSH" && ops[1]?.[0]==="ALPHA" ? Math.round(ops[1][1]*100/255) : 100;
    lab.append(control);host.append(lab);
    control.onchange=()=>{if(control.value && control.checkValidity())changeAppearance(current=>{
      snapshot();return setOpacity(current,Math.round(control.valueAsNumber*255/100));
    });};
  }
  if (state.component && state.selected[0] === state.component.id) {
    const part = state.component;
    const name = document.createElement("strong");
    name.textContent = part.reference;
    host.append(name);
    for (const [key,title] of [["x","Grid X"],["y","Grid Y"],["rotation","Quarter turns"]]) {
      const label = document.createElement("label"), field = document.createElement("input");
      field.type="number"; field.value=part[key]; label.append(title,field); host.append(label);
      field.onchange=()=>{
        if (!Number.isInteger(field.valueAsNumber) || Math.abs(field.valueAsNumber)>2147483647) return;
        const values={...part,[key]:field.valueAsNumber};
        snapshot(); movePart(part,values.x,values.y,values.rotation); refresh("Edited.");
      };
    }
    return;
  }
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
  const uses = slice.filter(op => op[0] === "USE");
  if (uses.length === 1) showReference(host, installedItem(uses[0][1]));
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
  if (node.op[0] !== "PUSH") {
    const at = node.op[0] === "USE" ? node.op[2] : node.op[1];
    if (Array.isArray(at) && at.length === 2 && at.every(Number.isFinite)) {
      ["X","Y"].forEach((name,i) => {
        const label = document.createElement("label"), input = document.createElement("input");
        input.type="number"; input.value=at[i]; label.append(name,input); host.append(label);
        input.onchange=()=>{ if (!Number.isFinite(input.valueAsNumber)) return; snapshot(); at[i]=Math.round(input.valueAsNumber); refresh("Edited."); };
      });
    }
  }
  const text = slice.find((item) => ["TEXT","GEOMARK"].includes(item[0]));
  if (text) {
    const lab = document.createElement("label");
    lab.textContent = "Text";
    const box = document.createElement("input");
    box.type = "text";
    const valueIndex=text[0] === "TEXT" ? 2 : 4;
    box.value = text[valueIndex];
    box.addEventListener("change", () => {
      snapshot();
      text[valueIndex] = box.value;
      refresh("Edited.");
    });
    host.append(lab, box);
  }
  const chart=slice.find(op=>op[0]==="CHART");
  if (chart) {
    const dataset=state.doc.chunks.flatMap(c=>c.ops || []).find(op=>op[0]==="DATASET" && op[1]===chart[4]);
    for (const series of dataset?.[3] || []) {
      const label=document.createElement("label"), input=document.createElement("input");
      label.append("Values for " + series[0] + " (comma-separated)",input);
      input.value=series[1].join(", ");
      input.onchange=()=>{
        const parts=input.value.split(",").map(v=>v.trim());
        if (parts.some(v=>!v || !Number.isSafeInteger(Number(v)))) {
          input.setCustomValidity("Enter whole numbers separated by commas."); input.reportValidity(); return;
        }
        snapshot(); series[1]=parts.map(Number); refresh("Edited.");
      };
      input.oninput=()=>input.setCustomValidity("");
      host.append(label);
    }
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
  const parts = new Set();
  const namedParts = new Map(state.library.filter(item=>item.hex).map(item=>[item.hex,item.name]));
  for (const chunk of state.doc.chunks) for (const op of chunk.ops || []) {
    if (op[0] === "SCHEM" && namedParts.has(op[1].$hex)) parts.add(namedParts.get(op[1].$hex));
  }
  const defined = userSymbolIds(state.doc);
  host.textContent = ids.length || defined.length || parts.size
    ? `In this message: ${[...new Set(ids.map(symbolName)), ...parts].join(", ")}`
    : "No symbols in this message yet.";
}

function symbolName(id) {
  const entry = state.libraryById.get(id);
  if (entry?.equipment || entry?.requires?.[0] === 16) return installedItem(id)?.name || `#${id}`;
  if (entry) return entry.name;
  if (id < 128) return `symbol ${id}`;
  return `#${id}`;
}

function renderRepeat() {
  const box = $("repeat");
  if (!state.doc) return;
  box.hidden = true;
  if (state.hidden.size) return;
  const reps = repeatedKeys(state.doc);
  if (!reps.length) return;
  const before = editedBytes(state.doc).length;
  let key, count, saved;
  for (const [shape, copies] of reps) {
    const candidate = clone(state.doc);
    if (!convertRepeats(candidate,shape)) continue;
    const delta = before - editedBytes(candidate).length;
    if (delta > 0) { key=shape; count=copies; saved=delta; break; }
  }
  if (!key) return;
  box.hidden = false;
  box.innerHTML = "";
  const text = document.createElement("span");
  text.textContent = `One symbol for these ${count} copies saves ${saved} bytes. `;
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

function pinSymbolLibrary(doc,item) {
  if (!item?.requires) return;
  const [library,version,hash] = item.requires;
  const header = doc.chunks.find(c=>c.type==="H");
  if (!header.ops.some(op=>op[0]==="REQLIB" && op[1]===library))
    header.ops.push(["REQLIB",library,version,{$hex:hash}]);
}

function libraryBody(item) {
  if (item.hex) return [["SCHEM",{$hex:item.hex}]];
  return [["USE",item.id,[0,0],16]];
}

const iconCache = new Map();
const previewIcons = new IntersectionObserver(entries => {
  for (const {target, isIntersecting} of entries) {
    if (!isIntersecting) continue;
    previewIcons.unobserve(target);
    const item = target.libraryItem;
    let picture = iconCache.get(item);
    if (!picture) {
      const doc = blankDoc(96,96);
      pinSymbolLibrary(doc,item);
      appendOps(doc,objectOps(48,48,0,libraryBody(item)));
      picture = state.api.svg(state.api.encode(JSON.stringify(doc)));
      iconCache.set(item,picture);
    }
    const preview = new DOMParser().parseFromString(picture,"image/svg+xml").documentElement;
    preview.setAttribute("aria-hidden","true");
    target.prepend(preview);
  }
});

// Resolve with the requirements of the opened file, including an appearance wrapper.
function installedItem(id) {
  const requirements = state.doc?.chunks.filter(c => c.type === "H").flatMap(c => c.ops) || [];
  const has = ([lib, version, hash]) => requirements.some(op =>
    op[0] === "REQLIB" && op[1] === lib && op[2] === version && op[3]?.$hex === hash);
  const privateIds = userSymbolIds(state.doc || {chunks:[]});
  if (privateIds.includes(id)) return null;
  const effect = effectParts(id);
  if (effect && has([14,1,"9c41dffe"])) id = effect.source;
  if (privateIds.includes(id)) return null;
  const item = state.libraryById.get(id);
  return item && (!item.requires || has(item.requires)) ? item : null;
}

function showReference(host, item) {
  if (!item || (!item.equipment && item.requires?.[0] !== 16)) return;
  const group = document.createElement("section");
  group.className = "symbol-reference";
  const title = document.createElement("strong");
  title.textContent = item.name;
  group.append(title);
  if (item.description) {
    const description = document.createElement("p");
    description.textContent = item.description;
    group.append(description);
  }
  for (const [label, value] of Object.entries(item.facts || {})) {
    const row = document.createElement("div");
    row.textContent = label + " · " + value;
    group.append(row);
  }
  for (const [label, url] of Object.entries(item.links || {})) {
    if (!/^https?:\/\//i.test(url)) continue;
    const link = document.createElement("a");
    link.textContent = label;
    link.href = url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    group.append(link);
  }
  for (const [key, label] of [["mate","Mates with"],["related","See also"]]) {
    const target = state.libraryById.get(item[key]);
    if (!target) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label + " · " + target.name;
    button.onclick = () => {
      $("symbol-search").value = target.name;
      renderLibraries();
      $("symbol-search").focus();
    };
    group.append(button);
  }
  host.append(group);
}

let libraryKey;
function renderLibraries() {
  const host = $("libraries");
  const mine = userSymbolIds(state.doc || { chunks: [] });
  const q = $("symbol-search").value.trim().toLowerCase();
  const key = JSON.stringify([mine,q]);
  if (libraryKey === key) return;
  $("library-reference").replaceChildren();
  libraryKey = key;
  const expanded = new Set([...host.querySelectorAll("details[open]")].map(el=>el.dataset.folder));
  previewIcons.disconnect();
  host.replaceChildren();
  const folders = new Map();
  function folder(path) {
    if (!path) return host;
    if (folders.has(path)) return folders.get(path);
    const parts = path.split("/");
    const label = parts.pop();
    const parent = folder(parts.join("/"));
    const details = document.createElement("details"), summary = document.createElement("summary");
    details.dataset.folder = path;
    details.open = Boolean(q) || expanded.has(path);
    summary.textContent = label;
    details.append(summary);
    parent.append(details);
    folders.set(path,details);
    return details;
  }
  const terms = searchTerms(q);
  const deferred = new Map();
  for (const item of [...state.library, ...mine.map(id=>({name:"symbol "+id,folder:"This message",id}))]) {
    if (!matchesSymbol(item, terms)) continue;
    const parent = folder(item.folder);
    let grid = parent.querySelector(":scope > .lib");
    if (!grid) { grid = document.createElement("div"); grid.className="lib"; parent.append(grid); }
    if (!q && item.equipment && !parent.open) {
      if (!deferred.has(parent)) {
        const items = [];
        deferred.set(parent,items);
        parent.addEventListener("toggle", function populate() {
          if (!parent.open) return;
          parent.removeEventListener("toggle",populate);
          for (const entry of items) addButton(grid,entry);
        });
      }
      deferred.get(parent).push(item);
    } else addButton(grid,item);
  }
  function addButton(grid,item) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = item.name;
    button.libraryItem = item;
    if (item.id === undefined || item.id >= 128) previewIcons.observe(button);
    button.onclick = () => {
      state.component = null;
      state.points = []; state.draft = null; drawOverlay();
      state.libraryItem = item;
      $("library-reference").replaceChildren();
      showReference($("library-reference"), item);
      state.tool = item.hex ? "part" : "icon";
      if (item.id !== undefined) state.icon = item.id;
      markTool();
      setStatus("Click the page to place " + item.name + ".");
    };
    grid.append(button);
  }
  if (!host.childElementCount) host.textContent="No matching symbols.";
}

function markTool() {
  updateGuide();
  document.querySelectorAll("#tools button").forEach((button) => {
    button.setAttribute("aria-pressed", button.dataset.tool === state.tool ? "true" : "false");
  });
}

function swatches(host, get, set, allowNone) {
  host.innerHTML = "";
  const names = ["Black","White","Gray","Silver","Red","Maroon","Yellow","Olive","Lime","Green","Cyan","Teal","Blue","Navy","Magenta","Purple"];
  const paint = (n, label, color) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "swatch";
    button.title = label;
    button.setAttribute("aria-label", label);
    button.textContent = color ? "" : "∅";
    if (color) button.style.background = color;
    button.setAttribute("aria-pressed", get() === n ? "true" : "false");
    button.addEventListener("click", () => { set(n); swatches(host, get, set, allowNone); });
    host.append(button);
  };
  if (allowNone) paint(0, "No fill", "");
  ["#000", "#fff", "#808080", "#c0c0c0", "#f00", "#800", "#ff0", "#880", "#0f0", "#080", "#0ff", "#088", "#00f", "#008", "#f0f", "#808"].forEach((color, i) => {
    paint(i + 1, names[i], color);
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
      $("popover").hidden = true;
      drawOverlay();
      markTool();
    });
    host.append(button);
  }
  markTool();
  swatches($("stroke"), () => state.stroke, (n) => { state.stroke = n || 1; }, false);
  swatches($("fill"), () => state.fill, (n) => { state.fill = n; }, true);
}

function undo() {
  state.component=null;
  if (!state.undo.length) return;
  state.redo.push({doc:clone(state.doc), hidden:new Set(state.hidden)});
  ({doc:state.doc, hidden:state.hidden} = state.undo.pop());
  state.dirty = true;
  state.selected = [];
  refresh("Undone.");
}

function redo() {
  state.component=null;
  if (!state.redo.length) return;
  state.undo.push({doc:clone(state.doc), hidden:new Set(state.hidden)});
  ({doc:state.doc, hidden:state.hidden} = state.redo.pop());
  state.dirty = true;
  state.selected = [];
  refresh("Redone.");
}

function changeLayer(direction) {
  const id = state.selected[0];
  if (!id) return;
  snapshot();
  state.selected = [reorder(state.doc, id, direction) || id];
  refresh("Edited.");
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
  state.selected = duplicateIds(state.doc, state.selected, state.grid, state.grid);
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
  const base=$("filename").value.trim().replace(/[\\/]/g,"-").replace(/\.sbrd$/i,"") || "message";
  downloadBytes(base+".sbrd", state.bytes);
  setStatus("Saved " + base + ".sbrd");
}

const svgNS = "http://www.w3.org/2000/svg";

function mapTransform() {
  return `translate(${state.mapPan.x} ${state.mapPan.y}) scale(${state.mapZoom})`;
}

function transformDrawing(svg) {
  if (state.mapZoom === 1 && !state.mapPan.x && !state.mapPan.y) return;
  groupDrawing(svg, mapTransform());
}

function groupDrawing(svg, transform) {
  let group = svg.querySelector(":scope > .map-view");
  if (!group) {
    group = document.createElementNS(svgNS, "g");
    group.setAttribute("class", "map-view");
    for (const child of [...svg.children]) {
      if (!child.matches("defs, rect:first-child, .scribe-notice, .scribe-verification")) group.append(child);
    }
    svg.insertBefore(group, svg.querySelector(".scribe-verification, .scribe-notice"));
  }
  group.setAttribute("transform", transform);
}

function applyMapView() {
  const svg = $("picture").querySelector("svg");
  if (svg) transformDrawing(svg);
  drawOverlay();
}

function clearView() {
  state.component = null;
  state.cycle = null;
  stopPlay();
  state.nudges.clear();
  state.orbit = { yaw: 0, pitch: 0, zoom: 0 };
  state.mapZoom = 1;
  state.mapPan = { x: 0, y: 0 };
  state.time = 0;
  state.viewOnly = false;
  state.points = [];
  state.draft = state.drag = null;
  $("popover").hidden = true;
  $("viewonly").checked = false;
  $("scrub").value = "0";
}

async function resetView() {
  if (state.received) {
    const opening = openBytes(state.received, $("name").textContent);
    const expected = state.received;
    await opening;
    if (state.doc && state.received === expected) setStatus("Showing the file as it was received.");
  } else {
    clearView();
    state.selected = [];
    refresh("View adjustments cleared.");
  }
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
  if (!rec.ops.some(op => op[0] === "META" && op[1].some(([k, v]) => k === 13 && v === "locally edited"))) {
    rec.ops.push(["META", [[13, "locally edited"]]]);
  }
}

function saveNewFile() {
  if (!state.doc) return;
  let bytes;
  try {
    bytes = editedBytes(storedDoc());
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
  downloadBytes("message.view.json", new TextEncoder().encode(body), "application/json");
  setStatus("View sidecar saved. The received file was not changed.");
}

function exportSource() {
  const bytes = state.bytes;
  const { yaw, pitch, zoom } = state.orbit;
  const hide = !$("include-verify").checked;
  const transform = mapTransform();
  const mapAdjusted = state.mapZoom !== 1 || state.mapPan.x !== 0 || state.mapPan.y !== 0;
  return (time) => {
    const info = JSON.parse(state.api.receiver_export(bytes, time, hide, yaw, pitch, zoom));
    if (!mapAdjusted && !info.tiles?.length) return info.svg;
    const svg = new DOMParser().parseFromString(info.svg, "image/svg+xml").documentElement;
    paintTiles(svg, info.tiles, () => {}, true);
    if (mapAdjusted) groupDrawing(svg, transform);
    return new XMLSerializer().serializeToString(svg);
  };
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

async function rasterFrame(svg) {
  const img = await loadSvg(svg);
  if (img.naturalWidth > 4096 || img.naturalHeight > 4096) throw new Error("Frame exceeds the 4096-pixel preview limit.");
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
  const svg = exportSource()(state.time || 0);
  if (!svg) return;
  if (kind === "svg") {
    downloadBytes("frame.svg", new TextEncoder().encode(svg), "image/svg+xml");
  } else {
    const canvas = await rasterFrame(svg);
    const type = kind === "jpeg" || kind === "pdf" ? "image/jpeg" : "image/png";
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, type, 0.92));
    const bytes = new Uint8Array(await blob.arrayBuffer());
    if (kind === "pdf") downloadBytes("frame.pdf", pdfFromJpeg(bytes, canvas.width, canvas.height), "application/pdf");
    else downloadBytes(kind === "jpeg" ? "frame.jpg" : "frame.png", bytes, type);
  }
  setStatus("Exported the current frame.");
}

async function exportAnimation(kind) {
  const timeline = state.view?.timeline;
  if (exporting || !timeline?.duration_ms) return;
  exporting = true;
  $("export-gif").disabled = $("export-webm").disabled = true;
  const source = exportSource();
  const render = (time) => rasterFrame(source(time));
  try {
    setStatus(`Exporting ${kind.toUpperCase()}…`);
    const data = kind === "gif"
      ? await animatedGif(render, timeline, state.api.GifWriter)
      : await recordWebm(render, timeline.duration_ms);
    downloadBytes(`animation.${kind}`, data, kind === "gif" ? "image/gif" : "video/webm");
    setStatus(`Exported ${kind.toUpperCase()} animation.`);
  } catch (err) {
    setStatus(String(err.message || err));
  } finally {
    exporting = false;
    const hasTimeline = Boolean(state.view?.timeline?.duration_ms);
    $("export-gif").disabled = !hasTimeline;
    $("export-webm").disabled = !hasTimeline || !webmType();
  }
}

async function openBytes(bytes, name) {
  documentRequest++;
  maker?.close();
  resetTiles();
  $("map-status").textContent = "";
  clearView();
  state.receipt = null;
  state.loadNotice = "";
  state.received = bytes.slice();
  state.displayBytes = state.received;
  state.bytes = state.received;
  state.dirty = false;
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
  $("filename").value=(name || "message").replace(/\.sbrd$/i,"");
  $("name").textContent = name || "opened file";
  if (!state.doc) {
    state.bytes = bytes;
    showBytes(state.received);
    $("overlay").replaceChildren();
    $("tree").innerHTML = "";
    setStatus(decodeError);
    return;
  }
  const request=readRequest(bytes,doc=>state.api.encode(JSON.stringify(doc)));
  if (request) showRequest($("info-form"),request);
  $("info-status").textContent=request ? "Request for "+request.gateway+" · "+request.product.name+(request.zip?" · ZIP "+request.zip:"") : "";
  maker?.restore(state.doc);
  const opened = state.received;
  if (needsBasemap(state.doc)) {
    try {
      await loadBasemap(state.api, message => { if (opened === state.received) state.loadNotice = message; });
    } catch (err) {
      if (opened !== state.received) return;
      state.loadNotice = "Natural Earth land was not used (" + (err.message || err) + "). Vectors still draw.";
    }
  }
  if (opened !== state.received) return;
  showBytes(state.received);
  drawOverlay();
  renderTree();
  renderProps();
  renderInventory();
  renderLibraries();
  renderRepeat();
  renderPassages();
  if (!decodeError) setStatus(state.loadNotice);
}

function newDrawing() {
  documentRequest++;
  maker?.close();
  resetTiles();
  $("map-status").textContent = "";
  clearView();
  state.receipt = null;
  state.loadNotice = "";
  state.doc = blankDoc(800, 500);
  state.received = null;
  state.dirty = true;
  state.hidden = new Set();
  state.selected = [];
  state.undo = [];
  state.redo = [];
  $("filename").value="message";
  state.tool="select";
  markTool();
  $("name").textContent = "new drawing";
  refresh("New drawing.");
}

function stopPlay() {
  $("play").textContent = "Play";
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
  const lines = [`${op[0]} ${summary(op)}`];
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
  const link = slice.find(item => item[0] === "LINK");
  if (link) lines.push(link[5]);
  box.innerHTML = lines.map((line) => `<p>${escapeHtml(line)}</p>`).join("");
  if (/^https?:\/\//.test(qr)) {
    const a = document.createElement("a");
    a.href = qr;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = "Open";
    box.append(a);
  }
  if (link && link[4] === 0 && /^https?:\/\//i.test(link[5])) {
    const a = document.createElement("a");
    a.href = link[5];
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

function seek(time) {
  state.time = time;
  $("scrub").value = String(Math.round(time * 1000));
  if (state.view?.timeline?.duration_ms) {
    paintFrame(receiver(state.displayBytes || state.bytes, time));
  }
}

function play() {
  if (state.raf) { stopPlay(); return; }
  if (!state.duration) return;
  if (state.time >= state.duration) seek(0);
  if (state.view.audio?.length) {
    const ctx = new AudioContext();
    state.actx = ctx;
    for (const clip of state.view.audio) playClip(clip, ctx, ctx.currentTime, state.time);
  }
  $("play").textContent = "Pause";
  const start = performance.now() - state.time * 1000;
  const frame = () => {
    const time = (performance.now() - start) / 1000;
    seek(Math.min(time, state.duration));
    if (time >= state.duration) {
      stopPlay();
      if (state.view.timeline?.loop) play();
    } else state.raf = requestAnimationFrame(frame);
  };
  state.raf = requestAnimationFrame(frame);
}

function onKey(ev) {
  if (maker?.active) return;
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName);
  if (typing || !state.doc) return;
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "z") {
    ev.preventDefault();
    if (ev.shiftKey) redo(); else undo();
    return;
  }
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "y") { ev.preventDefault(); redo(); return; }
  if (state.component) {
    const part=state.component;
    const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[ev.key];
    if (delta) {
      ev.preventDefault(); snapshot();
      movePart(part,part.x+delta[0],part.y+delta[1],part.rotation); refresh("Edited.");
    } else if (ev.key === "Escape") selectOnly(null);
    return;
  }
  if (ev.key.startsWith("Arrow") && !state.selected.length) return;
  if (ev.key.startsWith("Arrow")) ev.preventDefault();
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "d") { ev.preventDefault(); doDuplicate(); }
  else if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "g") {
    ev.preventDefault();
    if (ev.shiftKey) doUngroup(); else doGroup();
  } else if (ev.key === "Delete" || ev.key === "Backspace") doDelete();
  else if (ev.key === "Escape") { state.points = []; state.draft = null; selectOnly(null); }
  else if (ev.key === "Enter" && ["polyline", "path"].includes(state.tool) && state.points.length >= 2) { ev.preventDefault(); finishPoly(); }
  else if (ev.key === "ArrowLeft") { snapshot(); nudge(state.doc, state.selected, -state.grid, 0); refresh("Edited."); }
  else if (ev.key === "ArrowRight") { snapshot(); nudge(state.doc, state.selected, state.grid, 0); refresh("Edited."); }
  else if (ev.key === "ArrowUp") { snapshot(); nudge(state.doc, state.selected, 0, -state.grid); refresh("Edited."); }
  else if (ev.key === "ArrowDown") { snapshot(); nudge(state.doc, state.selected, 0, state.grid); refresh("Edited."); }
  else if (ev.key === "[") changeLayer(-1);
  else if (ev.key === "]") changeLayer(1);
}

async function openSample(item) {
  const request = ++documentRequest;
  const res = await fetch(item.file);
  if (request !== documentRequest) return;
  if (!res.ok) { setStatus("Could not fetch " + item.file); return; }
  const bytes = new Uint8Array(await res.arrayBuffer());
  if (request !== documentRequest) return;
  document.querySelectorAll("#samples button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.id === item.id ? "true" : "false"));
  await openBytes(bytes, item.title);
}

async function main() {
  setStatus("Loading the preview engine…");
  state.api = await loadCore();
  receiverControls(state.api, openBytes);
  const requestForm=$("info-form");
  const createRequest=requestFields(requestForm);
  requestForm.onsubmit=async event=>{
    event.preventDefault();
    try {
      const preview=event.submitter?.name==="preview";
      const bytes=createRequest(doc=>state.api.encode(JSON.stringify(doc)),preview?"LOCAL":"");
      if(preview) {
        const button=event.submitter;
        const original=state.bytes;
        button.disabled=true;
        $("info-status").textContent="Retrieving bulletin…";
        try {
          const encode=doc=>state.api.encode(JSON.stringify(doc));
          const request=readRequest(bytes,encode);
          const data=await information(request.product,request.zip);
          const reply=encode(await replyDocument(request,"PREVIEW",data));
          if(state.bytes!==original) {
            downloadBytes("bulletin-preview.sbrd",reply);
            $("info-status").textContent="The canvas changed during lookup. Saved the reply as a file.";
            return;
          }
          await openBytes(reply,"bulletin-preview.sbrd");
          $("info-status").textContent=data.unavailable ? data.rows[0] : "Reply preview opened.";
        } finally {button.disabled=false;}
        return;
      }
      downloadBytes("information-request.sbrd",bytes);
      $("info-status").textContent="Saved "+bytes.length+" bytes. The request is ready for QUILL.";
    } catch (error) { $("info-status").textContent=error.message; }
  };
  syncMapControls = mapControls($("map-controls"), async (existing,change)=>{
    if (!state.doc || maker?.active || state.viewOnly) return;
    const document=state.doc;
    snapshot();
    const frame=existing || defaultMap([40,40]);
    change(frame);
    if (!existing) appendOps(document,[frame]);
    refresh("Map type saved in the drawing.");
    if (needsBasemap(document)) {
      try { await loadBasemap(state.api, message=>{if(state.doc===document)setStatus(message);}); }
      catch { if(state.doc===document)setStatus("Natural Earth is unavailable online and in the local cache."); }
      if (state.doc===document) refresh();
    }
  });
  renderPassages = scriptureControls(() => state.doc, mutate => {
    if (!state.doc) return;
    snapshot(); mutate(state.doc); refresh("Edited.");
  }, label => {
    $("label").value = label; $("tools").querySelector('[data-tool="text"]').click();
    setStatus("Tap the canvas to place the citation.");
  });
  $("image-file").onchange=()=>{
    const file=$("image-file").files[0];
    $("image-cost").textContent=file ? file.size.toLocaleString()+" bytes of image data before drawing overhead. Choose Image, then tap the canvas." : "";
  };
  $("place-bitmap").onclick=()=>{state.tool="image"; state.draft=null; state.points=[]; markTool(); drawOverlay();};
  const station = await fetch("station-library.json").then(r => r.json());
  const legacy = new Set(station.filter(item => item.legacy).map(item => item.id));
  state.library = [
    ...LIB2.map(([id,name])=>({id,name,folder:"Drawing symbols/Station and field"})),
    ...LIB5.map(([id,name])=>({id,name,folder:"Drawing symbols/Circuit symbols"})),
    ...(await fetch("library.json").then(r=>r.json())).filter(item => !legacy.has(item.id)),
    ...station,
    ...await fetch("flags.json").then(r=>r.json()),
    ...(await fetch("state-flags.json").then(r=>r.json())).sort((a,b) => a.name.localeCompare(b.name)),
  ];
  state.libraryById = new Map(state.library.filter(item => Number.isInteger(item.id)).map(item => [item.id,item]));
  maker = cardMaker(state.api,state.library,{
    pin:pinSymbolLibrary,blank:newDrawing,unlock:openBytes,
    show(bytes, name, newFile) {
      if (newFile) {
        documentRequest++;
        state.received = null;
        $("filename").value = name;
      }
      clearView();
      state.receipt = null;
      state.hidden.clear();
      state.selected = [];
      state.doc = JSON.parse(state.api.decode_json(bytes));
      state.bytes = state.displayBytes = bytes;
      state.dirty = true;
      $("name").textContent = name;
      showBytes(bytes);
      $("overlay").replaceChildren();
      setStatus("");
    },
  });
  const prefixes = await fetch("link-prefixes-v1.json").then(response => response.json());
  renderRecords = recordControls(prefixes, {
    getDoc: () => state.doc,
    getBusiness: () => maker.contact,
    filename: () => $("filename").value,
    mutate(change) {
      if (!state.doc) throw Error("Open a drawing or choose New first.");
      if (maker.active) { maker.changeRecords(change); return; }
      snapshot(); change(state.doc); refresh("Card details updated.");
    },
  });
  setComponentBoxes(state.library);
  $("symbol-search").oninput = renderLibraries;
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
  for (const kind of ["gif", "webm"]) {
    $("export-" + kind).addEventListener("click", () => exportAnimation(kind));
  }
  $("reset-view").addEventListener("click", resetView);
  $("save-new").addEventListener("click", saveNewFile);
  $("save-view").addEventListener("click", saveSidecar);
  $("export-png").addEventListener("click", () => exportFrame("png").catch(err => setStatus(err.message)));
  $("export-jpeg").addEventListener("click", () => exportFrame("jpeg").catch(err => setStatus(err.message)));
  $("export-svg").addEventListener("click", () => exportFrame("svg"));
  $("export-pdf").addEventListener("click", () => exportFrame("pdf").catch(err => setStatus(err.message)));
  $("undo").addEventListener("click", undo);
  $("redo").addEventListener("click", redo);
  $("delete").addEventListener("click", doDelete);
  $("duplicate").addEventListener("click", doDuplicate);
  $("group").addEventListener("click", doGroup);
  $("ungroup").addEventListener("click", doUngroup);
  $("symbol").addEventListener("click", doSymbol);
  $("forward").addEventListener("click", () => changeLayer(1));
  $("back").addEventListener("click", () => changeLayer(-1));
  $("play").addEventListener("click", play);
  $("snap").addEventListener("change", () => { state.snap = $("snap").checked; drawOverlay(); });
  $("viewonly").addEventListener("change", () => {
    state.viewOnly = $("viewonly").checked;
    if (!state.viewOnly) state.nudges = new Map();
    refresh(state.viewOnly ? "Moves stay on this screen." : "");
  });
  $("scrub").addEventListener("input", () => {
    const resume = Boolean(state.raf);
    stopPlay();
    seek(Number($("scrub").value) / 1000);
    if (resume) play();
  });
  const orbitBy = (yaw, pitch, zoom) => {
    state.orbit.yaw += yaw;
    state.orbit.pitch += pitch;
    if (zoom) state.orbit.zoom = zoom;
    refresh("Local 3D view. The file is unchanged.");
  };
  $("yaw-left").addEventListener("click", () => orbitBy(-32, 0, state.orbit.zoom));
  $("yaw-right").addEventListener("click", () => orbitBy(32, 0, state.orbit.zoom));
  $("pitch-up").addEventListener("click", () => orbitBy(0, -24, state.orbit.zoom));
  $("zoom-in").addEventListener("click", () => orbitBy(0, 0, Math.max(0.1, (state.orbit.zoom || 1) * 0.8)));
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
    state.mapPan.x += (state.mapZoom - next) * p[0];
    state.mapPan.y += (state.mapZoom - next) * p[1];
    state.mapZoom = next;
    applyMapView();
  }, { passive: false });
  $("finish-points").onclick=finishPoly;
  $("cancel-points").onclick=()=>{state.points=[];drawOverlay();setStatus("Drawing cancelled.");};
  $("fill-mode").onchange = () => { $("gradient-colors").hidden = $("fill-mode").value === "solid"; };
  $("apply-alpha").onclick=()=>changeAppearance(ops=>{
    const alpha=alphaValue("object-alpha");
    if(alpha===null){setStatus("Choose an opacity between 0 and 100.");return;}
    snapshot();return setOpacity(ops,alpha);
  });
  $("apply-gradient").onclick=()=>changeAppearance((ops,node)=>{
    const direction=$("effect-direction").value, target=$("gradient-target").value;
    const start=alphaValue("effect-start"),end=alphaValue("effect-end");
    if(start===null || end===null){setStatus("Both opacities must be between 0 and 100.");return;}
    const originalBounds=boxes(state.doc).get(state.selected[0]);
    if(target==="opacity" || target==="color"){
      if(state.doc.chunks[0].ops.some(op=>op[0]==="REQLIB" && op[1]===14 && (op[2]!==1 || op[3]?.$hex!=="9c41dffe"))){
        setStatus("This drawing requires a different version of the symbol effects library.");return;
      }
      const onlyUse=ops.length===1 && ops[0][0]==="USE";
      let call=onlyUse ? ops[0] : null;
      const pinned=state.doc.chunks[0].ops.some(op=>op[0]==="REQLIB" && op[1]===14 && op[3]?.$hex==="9c41dffe");
      const previous=call && pinned && effectParts(call[1]);
      const sid=previous?.source ?? (call && call[1]<=65535 ? call[1] : nextUserId(state.doc));
      if(sid==null){setStatus("This drawing uses every short private symbol ID.");return;}
      const box=objectBounds(ops,state.doc) || originalBounds;
      snapshot();
      if(!call || (!previous && call[1]>65535)){
        symbolDefinitions(state.doc).ops.push(["SYMDEF",sid,clone(ops)]);
        call=["USE",sid,[0,0],16];
      }
      const opacity=target==="opacity";
      const a=opacity?"#ffffff":$("effect-color-a").value,b=opacity?"#ffffff":$("effect-color-b").value;
      const scale=call[3]/16 || 1;
      const local=[(box.x-call[2][0])/scale,(box.y-call[2][1])/scale,box.w/scale,box.h/scale];
      const paint=gradientFill(state.doc,direction,a,b,local,start,end);
      pinSymbolLibrary(state.doc,{requires:[14,1,"9c41dffe"]});
      return [["USE",268435456+(sid*2+(opacity?0:1))*65536+(paint-1),call[2],call[3]]];
    }
    // Work in the selected object's coordinate system, after its placement transform.
    const result=clone(ops);
    let at=result[0][0]==="PUSH"?1:0;
    while(at<result.length && ["TRANSLATE","SCALE","ROTATE","MATRIX","ALPHA"].includes(result[at][0]))at++;
    const local=objectBounds(result.slice(at)) || originalBounds;
    snapshot();
    const paint=gradientFill(state.doc,direction,$("effect-color-a").value,$("effect-color-b").value,[local.x,local.y,local.w,local.h],start,end);
    for(const op of result) if(op[0]===target && op[1]!==0)op[1]=paint;
    result.splice(at,0,[target,paint]);
    return result[0][0]==="PUSH" ? result : [["PUSH"],...result,["POP"]];
  });
  $("apply-fill").onclick = () => {
    if (state.selected.length !== 1 || !sliceOf(state.selected[0]).some(op=>["RECT","RRECT","CIRCLE","ELLIPSE"].includes(op[0]))) {
      setStatus("Select one rectangle or ellipse to change its fill."); return;
    }
    const ops = sliceOf(state.selected[0]);
    if (!ops.some(op=>op[0]==="FILL")) { setStatus("This imported shape inherits its fill."); return; }
    snapshot(); applyFill(ops); refresh("Fill changed.");
  };
  $("text-size").onchange=()=>{state.textSize=Math.max(1,Math.min(255,Math.round(Number($("text-size").value)||18))); $("text-size").value=state.textSize;};
  $("width").addEventListener("change", () => { state.width = Math.max(1, Number($("width").value) || 1); });
  const view = $("view");
  view.addEventListener("pointerdown", onDown);
  view.addEventListener("pointermove", onMove);
  view.addEventListener("pointercancel", () => {
    if (state.drag?.before && state.drag.moved) state.doc=state.drag.before;
    if (state.drag?.previous) state.nudges=state.drag.previous;
    state.drag=null; state.draft=null; state.component=null;
    refresh("");
  });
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
  if (documentRequest === 0) {
    if (first) await openSample(first);
    else newDrawing();
  }
}

main().catch((err) => setStatus(String(err.message || err)));
