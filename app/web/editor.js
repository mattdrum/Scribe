import {animationPane, highlightObject, hiddenObject} from "./animation-pane.mjs";
import {arrowPath, circlePath} from "./shape-tools.mjs";
import { LIB2, LIB5, LIB10, userSymbolIds } from "./editor-model.mjs";
import {signatureChip} from "./trusted-keys.mjs";
import {confirmUnsignedEdit} from "./signature-dialog.mjs";
import { placementInspector } from "./placement-properties.mjs";
import { customReplyRecipient } from "./form-record.mjs";
import { bindFormEntry, formRecordStatus } from "./form-entry.mjs";
import { designSlots, station } from "./station.mjs";
import { DocumentSession } from "./document-session.mjs";
import { drawFieldLabels, blankDoc, newDrawingDoc, declareSymbolLibrary, hitStack, nudge, removeIds, resolve, measureProjections, boxes } from "./editor-model.mjs";
import {bindStarterLibrary, starterSpec, starterMeta, previewStarter} from "./starter-library.mjs";
export {previewStarter};
// View/Edit for the same SCRIBE document. The drawing is the decoded op list;
// Save encodes it with the core so an untouched file comes back byte for byte.

import * as dicts from "./dicts.js";
import { drawingPages, drawInsertionIndex } from "./pages.mjs";
import { fetchBytes, fetchJson, readFileBytes } from "./receive-input.mjs";

const PALETTE = ["#000000", "#ffffff", "#808080", "#c0c0c0", "#ff0000", "#800000", "#ffff00", "#808000",
  "#00ff00", "#008000", "#00ffff", "#008080", "#0000ff", "#000080", "#ff00ff", "#800080"];
const TOOLS = [
  ["select", "Select"], ["pan", "Pan"], ["line", "Line"], ["polyline", "Polyline"],
  ["rect", "Rect"], ["ellipse", "Ellipse"], ["circle","Circle"], ["arc", "Arc"], ["text", "Text"],
  ["arrow", "Arrow"], ["label", "Label"], ["icon", "Icon"], ["pin", "Pin"], ["path", "Path"],
  ["chart", "Chart"], ["qr", "QR"], ["image", "Image"], ["dim", "Dim"],
];

const editor = {
  mode: "view",
  doc: null,
  dirty: false,
  session:null,
  tool: "select",
  snap: true,
  grid: 8,
  fill: 0,
  stroke: 1,
  width: 1,
  layer: 0,
  hidden: new Set(),
  selected: null,
  draft: null,
  thread: [],
  sourceAdmitted: false,
  underBytes: null,
};

let api = null;
const $ = (id) => document.getElementById(id);

let animation;
export function previewing() { return Boolean(animation?.locked); }
export function seekPlayback(seconds) { api.player.seek(seconds); }
export function bind(coreApi) {
  api = coreApi;
  animation = animationPane($("animation-pane"), {
    model: () => editor.doc, player:api.player, paint(seconds) {
      api.paintAnimationFrame(seconds);
      if (api.current) measureProjections(editor.doc, api.current.view, seconds);
      paintOverlay();
    }, canvas:$("stage"),
    change(edit) {
      const proposed = editor.session.model;
      edit(proposed); editor.doc = proposed; touch(); return refresh();
    },
    highlight(id, time) {
      const raw = editor.session.preview(hiddenObject(editor.session.model, id));
      const view = api.viewOf(raw, time, api.current.page ?? 0, api.current.extra);
      highlightObject($("viewport").querySelector("svg"), view.svg);
    },
  });
  bindFormEntry($("fill-form"),{
    model:()=>editor.doc, info:api.formInfo,
    onClose() {
      $("tools").hidden = false;
      $("stage").focus({preventScroll:true});
      $("stage").scrollIntoView({block:"nearest"});
    },
    async commit(index,chunk){
      if(index===null)editor.doc.chunks.push(chunk);else editor.doc.chunks[index]=chunk;
      touch();
      return refresh();
    }
  });
  $("freehand-study").onclick = async () => {
    const session = editor.session;
    if (!session) return;
    const {openFreehand} = await import("./freehand/dialog.mjs");
    const header = session.model.chunks.find(c => c.type === "H") ?? (session.model.canvas && { type: "H", w: session.model.canvas.w, h: session.model.canvas.h, bg: session.model.canvas.bg, ops: [], cmode: 0 });
    if (!header || session !== editor.session) return;
    openFreehand({
      width: header.w, height: header.h, encode: api.encode,
      background: () => api.viewOf(fileBytes(), 0, api.current?.page ?? 0, api.current?.extra).svg,
      render: ops => api.viewOf(api.encode({...blankDoc(header.w,header.h),chunks:[
        {...header,bg:2}, {type:"D",pass:0,cmode:0,ops}]}),0,0,null).svg,
      accept: async ops => {
        if (editor.session !== session) return false;
        for (const op of ops) if (op[0] === "USE") declareSymbolLibrary(editor.doc,op[1]);
        insertDraw(ops);
        touch();
        return await refresh();
      },
      undo: () => { if (session === editor.session) undo(); }
    });
  };
  buildTools();
  $("mode").onclick = async () => {
    if (editor.mode === "edit") { setMode("view"); return; }
    const session = editor.session;
    if (session?.needsScrub(api.current.receivedViaTransport, station().call)) {
      if (session.signed && !await confirmUnsignedEdit() || session !== editor.session) return;
      try { session.startDesign(session.model, { scrub: true, confirmEdit: () => true }); }
      catch { return; }
      editor.doc = session.model;
      editor.hidden.clear();
      editor.layer = Math.max(0, editor.doc.chunks.findIndex(c => c.type === "D"));
      refresh();
    }
    setMode("edit");
  };
  $("newdoc").onclick = () => { if (api.canReplace()) newDocument(); };
  $("undo").onclick = () => undo();
  $("redo").onclick = () => redo();
  $("finish-path").onclick = finishGesture;
  $("del").onclick = () => removeSelected();
  $("snap").onchange = () => { editor.snap = $("snap").checked; paintOverlay(); };
  $("grid").onchange = () => { editor.grid = Math.max(1, Number($("grid").value) || 8); paintOverlay(); };
  $("add-layer").onclick = () => addLayer();
  $("reply").onclick = () => spawn(0);
  $("annotate").onclick = () => spawn(2);
  $("share").onclick = () => share();
  $("lookup").addEventListener("input", onLookup);
  $("lookup-custom").disabled = true;
  $("lookup-custom").onclick = () => keepWording();
  $("dict-update").onclick = () => runUpdate();
  $("tn-pack").onclick = () => downloadTennessee();
  loadTemplates();
  loadStarter();
  $("make-card").onclick = () => makeCard();
  $("template-send").onclick = () => {
    try {
      api.reviewCard(api.cardOf(starterSpec()), $("preset-name").value.trim() || $("tpl").selectedOptions[0].textContent);
    } catch (error) { $("card-status").textContent = error.message; }
  };
  dicts.load().catch(() => {});
  window.addEventListener("keydown", onKey);
}

export function onOpened() {
  if (!api.current) return;
  const { bytes, empty, meta, transferComplete, view } = api.current;
  editor.session = empty ? null : openSession(bytes, meta, transferComplete === true);
  editor.originalSignature = view?.signature;
  editor.doc = editor.session?.model ?? null;
  editor.dirty = false;
  editor.hidden = new Set();
  editor.underBytes = null;
  editor.layer = Math.max(0, editor.doc?.chunks.findIndex(c => c.type === "D") ?? -1);
  const state = empty ? null : inspectReferences(bytes, transferComplete === true);
  // Editing a salvage preview must not mint a reference to the preview.
  // Explicit New/Card creation starts a different, locally authored document.
  editor.sourceAdmitted = !!state?.id4;
  $("save-original").disabled=!editor.sourceAdmitted;
  setMode("view");
  paintUnder();
  signatureStatus();
  measureProjections(editor.doc,api.current.view);
  paintAccount();
  paintLayers();
  paintThread(state);
  paintOverlay();
  dicts.paint($("viewport").querySelector("svg"), editor.doc).catch(() => {});
}

export function onPageChanged() {
  editor.selected = null;
  editor.draft = null;
  editor.layer = drawChunks()[0]?.i ?? -1;
  paintLayers();
}

// A drawing may have new work before its operation list is dirty.
export function hasDrawingEdits() {
  const { doc, dirty, draft } = editor;
  if (!doc) return false;
  if (dirty || draft?.pts?.length) return true;
  // A click to select an object is not an edit; a live drag can be.
  return Boolean(draft?.a && draft.b && (draft.kind !== "move" || draft.sel) &&
    (draft.a[0] !== draft.b[0] || draft.a[1] !== draft.b[1]));
}
export function hasValidCard() { return editor.sourceAdmitted; }
export function differsFromReceipt() { return Boolean(editor.session?.changed); }
export function editing() { return editor.mode === "edit"; }
export function toolIsPan() { return editor.tool === "pan"; }

export function pointerDown(e) {
  if (editor.mode !== "edit" || editor.tool === "pan" || e.button !== 0 || e.altKey) return false;
  if (!editor.sourceAdmitted) return false;
  const p = canvasPoint(e);
  if (editor.tool==="arrow" && editor.draft?.kind==="bend") {
    commitBox("arrow",editor.draft.a,editor.draft.b,p);
    return true;
  }
  if (editor.tool === "select") {
    editor.selected = hit(p);
    editor.session.select(editor.selected);
    editor.draft = { kind: "move", a: p, b: p, sel: editor.selected };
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
  if (editor.tool === "label") { placeLabelBox(p); return true; }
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
  if(editor.draft.kind==="bend") editor.draft.control=canvasPoint(e);
  else editor.draft.b = canvasPoint(e);
  paintOverlay();
  return true;
}

export function pointerUp(e) {
  const d = editor.draft;
  if (!d) return false;
  if (d.kind === "move") {
    const dx = d.b[0] - d.a[0], dy = d.b[1] - d.a[1];
    if (d.sel && (dx || dy)) moveOp(d.sel, dx, dy);
    editor.draft = null;
    paintOverlay();
    return true;
  }
  if (d.kind === "bend") return true;
  if (["line","arrow","rect","circle","ellipse"].includes(d.kind)) {
    d.b = canvasPoint(e);
    if (d.kind==="arrow" && $("arrow-curved").checked && (d.a[0]!==d.b[0] || d.a[1]!==d.b[1])) {
      editor.draft={kind:"bend",a:d.a,b:d.b,control:[(d.a[0]+d.b[0])/2,(d.a[1]+d.b[1])/2]};
      $("arrow-guide").textContent="Tap the control point.";
      paintOverlay();return true;
    }
    if (d.a[0] !== d.b[0] || d.a[1] !== d.b[1]) commitBox(d.kind, d.a, d.b);
    else { editor.draft = null; paintOverlay(); }
    return true;
  }
  return false;
}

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
  $("arrow-curved").onchange=()=>{editor.draft=null;markTool();paintOverlay();};
  const row = $("tool-row");
  for (const [id, label] of TOOLS) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.dataset.tool = id;
    b.onclick = () => chooseTool(id);
    $("tool-choice").add(new Option(label, id));
    row.appendChild(b);
  }
  $("tool-choice").onchange = e => chooseTool(e.target.value);
  const sw = $("swatches");
  const none = document.createElement("button");
  none.type = "button"; none.title = "No fill";
  none.textContent = "No fill";
  none.onclick = () => { editor.fill = 0; $("color-target").value = "fill"; markColor(); };
  sw.appendChild(none);
  PALETTE.forEach((c, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "swatch";
    b.style.background = c;
    b.title = ["Black", "White", "Gray", "Silver", "Red", "Maroon", "Yellow", "Olive",
      "Lime", "Green", "Aqua", "Teal", "Blue", "Navy", "Magenta", "Purple"][i];
    b.dataset.color = i + 1;
    b.onclick = e => {
      const target = e.shiftKey ? "fill" : $("color-target").value;
      editor[target] = i + 1;
      $("color-target").value = target;
      markColor();
    };
    sw.appendChild(b);
  });
  $("color-target").onchange = markColor;
  markColor();
  markTool();
}

function markColor() {
  const target = $("color-target").value;
  for (const swatch of $("swatches").children) {
    swatch.setAttribute("aria-pressed", swatch.dataset.color
      ? Number(swatch.dataset.color) === editor[target] : target === "fill" && editor.fill === 0);
  }
}
function chooseTool(id) {
  editor.tool = id;
  if (!["polyline", "path", "arc", "dim"].includes(id)) editor.draft = null;
  markTool();
  paintOverlay();
}
function markTool() {
  $("arrow-options").hidden=editor.tool!=="arrow";
  $("arrow-guide").textContent=$("arrow-curved").checked?"Drag tail to head, then tap the control point.":"Drag tail to head.";
  $("symbol-options").hidden=editor.tool!=="icon";
  $("label-options").hidden=editor.tool!=="label";
  if(editor.tool==="icon"){
    const pick=$("symbol-pick"), previous=pick.value;
    pick.replaceChildren();
    const own=editor.doc ? userSymbolIds(editor.doc).map(id=>[id,"Symbol "+id]) : [];
    for(const [label,entries] of [["Drawing",LIB2],["Map and field",LIB10],["Schematic",LIB5],["This drawing",own]]){
      if(!entries.length)continue;
      const group=document.createElement("optgroup");group.label=label;
      for(const [id,name] of entries)group.append(new Option(name+" · "+id,String(id)));
      pick.append(group);
    }
    if([...pick.options].some(o=>o.value===previous)) pick.value=previous;
  }
  $("tool-choice").value = editor.tool;
  document.querySelectorAll("#tool-row button").forEach(b => b.setAttribute("aria-pressed", b.dataset.tool === editor.tool));
  $("stage").classList.toggle("editing", editor.mode === "edit" && editor.tool !== "pan");
}

function setMode(mode) {
  const wasEditing = editing();
  editor.mode = mode;
  $("tools").hidden = $("layer-panel").hidden = mode !== "edit";
  $("mode").textContent = mode === "edit" ? "Done" : "Edit";
  $("mode").title = mode === "edit" ? "Keep changes and return to view mode" : "Edit this card";
  $("editing-banner").hidden = mode !== "edit";
  $("blocks").inert = $("art").inert = $("gallery-templates").inert = mode !== "edit";
  document.body.classList.toggle("card-edit", mode === "edit");
  editor.draft = editor.selected = null;
  animation?.mode(mode === "edit");
  if (api?.current && editor.session) {
    if (wasEditing !== editing() && editor.session.standaloneTemplate) {
      const bytes = previewBytes();
      api.current.view = api.viewOf(bytes, 0, api.current.page ?? 0, api.current.extra);
      api.show(api.current.view, bytes);
    } else api.paintAnimationFrame(0);
  }
  animation?.mark();
  $("lookup-custom").disabled = !editing() || !$("lookup").value.trim();
  for (const button of $("lookup-hits").querySelectorAll("button")) button.disabled = !editing();
  $("mode-label").textContent = mode === "edit" ? "designer" : "viewer";
  markTool();
  paintOverlay();
  if (mode === "edit" && !editor.doc && api.current) onOpened();
  if (mode === "edit" && !editor.doc) newDocument();
}

export function openSession(bytes, meta, transferComplete = true) {
  return new DocumentSession({decode:api.docOf,encode:api.encode,encodeForAir:api.encodeForAir,account:api.frameTable,patch:api.patchFrame,
    unbindStation:api.unbindStation,formInfo:api.formInfo,readStarter:api.readStarter,cardOf:api.cardOf,
    complete:raw=>transferComplete && api.editAdmitted(raw)},bytes,meta);
}
function startDocument(doc,bytes=api.encode(doc),meta){
  editor.session=openSession(bytes, meta);editor.doc=editor.session.model;editor.originalSignature=null;
  if (api.current) {
    api.current.meta = editor.session.originalMeta;
    api.current.receivedViaTransport = false;
  }
}
function newDocument() {
  startDocument(newDrawingDoc());
  editor.sourceAdmitted = true;
  editor.dirty = true;

  editor.hidden = new Set();
  editor.layer = 0;
  editor.underBytes = null;
  editor.draft = editor.selected = null;
  if (!api.current) api.current = { bytes: new Uint8Array(), extra: null, name: "drawing", view: null };
  api.current.extra = null;
  delete api.current.responseToken;
  api.current.name = "drawing";
  api.current.page = 0;
  api.current.transferComplete = true;
  delete api.current.empty;
  api.enterDocument();
  setMode("edit");
  refresh();
}

function drawChunks() {
  const page = api.current?.page ?? 0;
  const pages = drawingPages(editor.doc);
  return (editor.doc?.chunks || []).map((c, i) => ({ c, i })).filter(x => x.c.type === "D" && pages[x.i] === page);
}

function insertDraw(ops = []) {
  const doc = editor.doc;
  const i = drawInsertionIndex(doc, api.current?.page ?? 0);
  doc.chunks.splice(i, 0, { type: "D", pass: 0, ops, cmode: 0 });
  editor.hidden = new Set([...editor.hidden].map(n => n < i ? n : n + 1));
  editor.selected=null;
  editor.layer = i;
  return doc.chunks[i];
}

function activeDraw() {
  const ds = drawChunks();
  if (!ds.length) return insertDraw();
  const hit = ds.find((d) => d.i === editor.layer) || ds[ds.length - 1];
  editor.layer = hit.i;
  return hit.c;
}

function ops() { return activeDraw().ops; }

function paint() {
  return [["FILL", editor.fill], ["STROKE", editor.stroke], ["WIDTH", editor.width]];
}

function touch(){ editor.dirty=true; }
function restore(action){
  if(!editor.session?.[action]())return;
  editor.doc=editor.session.model;
  editor.dirty=editor.session.changed;
  onPageChanged();editor.selected=editor.session.selection;refresh();
}
function undo(){restore("undo");}
function redo(){restore("redo");}

function addLayer() {
  if (!editor.doc) return;
  touch();
  insertDraw();
  refresh();
}

function commitBox(kind, a, b, control=null) {
  touch();
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  const w = Math.abs(b[0] - a[0]), h = Math.abs(b[1] - a[1]);
  const list = ops();
  if (kind === "line") list.push(...paint(), ["MOVE", [a[0], a[1]]], ["LINE", [b[0], b[1]]]);
  else if (kind === "arrow") list.push(...paint(), ...arrowPath(a,b,$("arrow-head").value,control));
  else if (kind === "circle") list.push(...paint(),circlePath(a,b));
  else if (kind === "rect") list.push(...paint(), ["RECT", [x, y], w, h]);
  else if (kind === "ellipse") list.push(...paint(), ["ELLIPSE", [Math.trunc(x + w / 2), Math.trunc(y + h / 2)], Math.max(Math.trunc(w / 2), 1), Math.max(Math.trunc(h / 2), 1)]);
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

function placeText(p) {
  const t = prompt("Text");
  if (!t) return;
  touch();
  ops().push(["TSIZE", 18], ["TCOLOR", editor.stroke || 1], ["TEXT", [p[0], p[1]], t]);
  refresh();
}

function placeLabelBox(p) {
  const t = prompt("Label", "W1AW");
  if (!t) return;
  const shape = Number($("label-shape").value);
  const ink = $("label-ink").checked;
  const head = shape | (ink ? 16 : 0);
  touch();
  ops().push(["PUSH"], ["TSIZE", 18], ["FILL", editor.fill], ["STROKE", 0], ["TCOLOR", editor.stroke || 1],
    ["TALIGN", 5], ["XOP", 70, { $hex: head.toString(16).padStart(2, "0") }], ["TEXT", [p[0], p[1]], t], ["POP"]);
  refresh();
}

function placeIcon(p) {
  touch();
  const id=Number($("symbol-pick").value);
  const size=Math.max(1,Math.min(1024,Math.round(Number($("symbol-size").value)||16)));
  const angle=Math.round((Number($("symbol-angle").value)||0)*1024/360);
  declareSymbolLibrary(editor.doc,id);
  ops().push(["PUSH"],["WIDTH",editor.width],["TRANSLATE",...p],["ROTATE",angle],["USE",id,[0,0],size],["POP"]);
  refresh();
}

function placeQr(p) {
  const t = prompt("QR text", "K2XYZ");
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
    let bytes;
    try { bytes = await readFileBytes(f); }
    catch (err) { window.alert(err.message); return; }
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
  for (const { c } of drawChunks()) {
    for (const op of c.ops || []) if (op[0] === "MAPVIEW") return op;
  }
  const op = ["MAPVIEW", [at[0], at[1]], 640, 400, 4175000, -7286000, 4163000, -7260000, 0, 1];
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

function placePin(p) {
  touch();
  const map = ensureMap([40, 40]);
  const [lat, lon] = lonLat(map, p);
  const label = prompt("Pin label", "pin") || "";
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

function hit(p){
  const allowed=new Set(drawChunks().map(d=>d.i).filter(i=>!editor.hidden.has(i)));
  return hitStack(editor.doc,...p,new Set()).find(id=>allowed.has(resolve(editor.doc,id).ci))??null;
}
function moveOp(id,dx,dy){
  if(!resolve(editor.doc,id))return;
  touch();nudge(editor.doc,[id],dx,dy);refresh();
}
function removeSelected(){
  if(!editor.selected)return;
  touch();removeIds(editor.doc,[editor.selected]);editor.selected=null;refresh();
}

function capsOf(doc) {
  let caps = 1;
  for (const c of doc.chunks) {
    if (c.type === "T" || c.type === "F") caps |= 3;
    if (c.type === "A") caps |= 4;
    if (c.type === "u") caps |= 8;
    if (c.type === "r") caps |= 32;
    if (c.type === "G") caps |= 512;
    if (c.type === "X" || (c.type && c.type === c.type.toUpperCase() && !"HDSTFAUG".includes(c.type))) caps |= 2048;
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

export function fileBytes(){return editor.session?.encode()??api.current?.bytes??new Uint8Array();}
export function saveBytes() {
  return editor.session?.changed && !api.current?.responseToken
    ? editor.session.designBytes({ blankStation: true }) : fileBytes();
}
export function sendBytes(){return editor.sourceAdmitted ? editor.session?.airBytes(api.transmittingCall(), api.current?.receivedViaTransport && !editor.session.scrubbed ? undefined : station()) : null;}
export function metadata(){return editor.session?.meta;}
export function originalBytes(){return editor.session?.original()??fileBytes();}
export function previewBytes() {
  if (editor.hidden.size && editor.session) return editor.session.preview(displayDoc());
  if (editing() && editor.sourceAdmitted) return editor.session?.templatePreview() ?? fileBytes();
  return fileBytes();
}
function signatureStatus(){
  api.showReceivedForms(editor.doc);
  formRecordStatus($("form-version"),editor.doc);
  showSignature(api.current?.view?.signature);
}
export function showSignature(current) {
  signatureChip($("signature-status"), current ?? editor.originalSignature, !current);
}
export function keysChanged() {
  if (!editor.session || !api.current) return;
  editor.originalSignature = api.viewOf(editor.session.original(), 0, 0).signature;
  signatureStatus();
  const bytes = previewBytes();
  api.current.view = api.viewOf(bytes, animation.time, api.current.page ?? 0, api.current.extra);
  api.show(api.current.view, bytes);
}
function refresh(confirmed=false){
  if(!editor.session)return;
  let failure="";
  if(editor.dirty && !editor.session.matches(editor.doc)){
    if(!confirmed && editor.session.signed){
      const session=editor.session;
      return confirmUnsignedEdit().then(allow=>{
        if(session!==editor.session)return false;
        if(allow)return refresh(true);
        editor.doc=session.model;editor.dirty=session.changed;
        refresh();$("file-save-result").textContent="Edit cancelled. The received signature is intact.";
        return false;
      });
    }
    try {
      const added = capsOf(editor.doc) & ~capsOf(editor.session.model);
      if (added) {
        if (!Number.isSafeInteger(editor.doc.caps)) throw Error("The capability header cannot be changed exactly.");
        editor.doc.caps = Number(BigInt(editor.doc.caps) | BigInt(added));
      }
      const ok=editor.session.update(editor.doc,{confirmEdit:()=>confirmed,selection:editor.selected});
      if(!ok)failure="Edit cancelled. The original is unchanged.";
    }catch(e){failure=e.message;}
    editor.doc=editor.session.model;
  }
  editor.dirty=editor.session.changed;
  const saved=fileBytes(),bytes=previewBytes();
  signatureStatus();
  $("save-original").disabled=!editor.sourceAdmitted;
  if (api.current) {
    api.current.bytes = saved;
    api.current.view = api.viewOf(bytes, animation.time, api.current.page ?? 0, api.current.extra);
    measureProjections(editor.doc,api.current.view,animation.time);
    api.show(api.current.view, bytes);
  }
  const state = inspectReferences(saved, editor.sourceAdmitted);
  paintAccount();
  paintLayers();
  paintThread(state);
  paintOverlay();
  if (editor.underBytes) paintUnder();
  animation.sync();
  if(failure)$("file-save-result").textContent=failure;
  return !failure;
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
  drawChunks().forEach(({ i }) => {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = (editor.hidden.has(i) ? "○ " : "● ") + "Layer " + i + (i === editor.layer ? " · drawing" : "");
    b.onclick = () => { editor.layer = i; paintLayers(); };
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.textContent = editor.hidden.has(i) ? "Show" : "Hide";
    toggle.setAttribute("aria-label", toggle.textContent + " layer " + i);
    toggle.onclick = b.ondblclick = () => {
      if (editor.hidden.has(i)) editor.hidden.delete(i);
      else editor.hidden.add(i);
      refresh();
    };
    li.append(b, toggle);
    ul.appendChild(li);
  });
}

function inspectReferences(bytes, complete) {
  if (!bytes?.length) return null;
  try {
    const result = api.refsOf(bytes, complete);
    // Reference targets must come from the shared core. A missing/old ABI is not
    // permission to derive one locally.
    return typeof result?.id4 === "string" && /^[0-9a-f]{8}$/.test(result.id4) ? result : null;
  } catch (_) {
    return null;
  }
}

function paintThread(state) {
  const ul = $("thread");
  ul.replaceChildren();
  for (const item of editor.thread) {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = `${item.rel} ${item.name} ${item.id}`;
    b.onclick = () => openThread(item);
    li.appendChild(b);
    ul.appendChild(li);
  }

  const list = $("reference-list");
  list.replaceChildren();
  $("reply").disabled = !editor.doc || !state?.reply4;
  $("annotate").disabled = !editor.doc || !state?.annotate4;
  $("reference-status").textContent = api.current && !api.current.empty && !state?.id4
    ? "Reply and Annotate are unavailable for incomplete or unverified input."
    : (state?.notices ?? []).join(" ");
  for (const entry of state?.entries ?? []) {
    const li = document.createElement("li");
    li.textContent = `${entry.label} · ${entry.target}`;
    list.appendChild(li);
  }
  $("reference-panel").hidden = !list.childElementCount;
}

function openThread(item) {
  const view = api.viewOf(item.bytes, 0, 0, item.extra);
  api.current = { bytes: item.bytes, name: item.name, meta: item.meta, receivedViaTransport: item.receivedViaTransport, extra: item.extra, view, page: 0, transferComplete: true };
  api.show(view, item.bytes);
  onOpened();
}

function spawn(rel) {
  if (!editor.doc && api.current) onOpened();
  if (!editor.doc || !editor.sourceAdmitted) return;
  const bytes = fileBytes();
  const state = inspectReferences(bytes, true);
  const record = rel === 2 ? state?.annotate4 : state?.reply4;
  if (!record) return;
  const parentName = api.current?.name || "message";
  editor.thread.push({ rel: "opened", name: parentName, meta: metadata(), receivedViaTransport: api.current?.receivedViaTransport, id: state.id4, bytes, extra: api.current?.extra ?? null });
  const h = editor.doc.canvas || editor.doc.chunks.find((c) => c.type === "H") || editor.doc.chunks.find((c) => c.type === "T") || { w: 800, h: 500 };
  const doc = newDrawingDoc(h.w, h.h);
  if (rel === 0) {
    const to = customReplyRecipient(editor.doc, api.formInfo);
    if (to !== undefined) {
      const from = station().call.trim().toUpperCase();
      doc.msg = {...(from && {from}), ...(to && {to: [{call: to}]})};
    }
  }
  doc.chunks.push({ type: "p", data: { $hex: record }, ops: [], cmode: 0 });
  startDocument(doc);
  editor.dirty = true;
  editor.layer = 0;
  editor.underBytes = rel === 2 ? bytes : null;
  $("dim-readout").textContent = "";
  if (api.current) {
    api.current.name = rel === 2 ? parentName + "-note" : parentName + "-reply";
    api.current.page = 0;
  }
  setMode("edit");
  refresh();
  paintUnder();
}

async function share() {
  const bytes = sendBytes();
  if (!bytes) return;
  const name = ((api.current && api.current.name) || "scribe").replace(/\.sbrd$/, "") + ".sbrd";
  const file = new File([bytes], name, { type: "application/vnd.scribe" });
  if (navigator.share && navigator.canShare && navigator.canShare({ files: [file] })) {
    try { await navigator.share({ files: [file], title: name }); return; } catch (error) { if (error.name === "AbortError") return; }
  }
  await api.writeDocumentFile(name, bytes, "application/vnd.scribe");
}

export function paintAccount() {
  const bytes = sendBytes();
  $("share").disabled = !bytes;
  const ul = $("chunks");
  ul.replaceChildren();
  $("bytes").textContent = bytes ? bytes.length + " bytes on the air" : "—";
  if (!bytes) return;
  const table = api.frameTable(bytes);
  const rows = [`header ${table.header_bytes} B`, ...table.chunks.map(row => `${row.type} ${row.bytes} B`)];
  for (const row of rows) {
    const li = document.createElement("li");
    li.textContent = row;
    ul.appendChild(li);
  }
}

function paintPlacement(){
  const root=$("placement");
  root.replaceChildren();
  const id=editor.selected;
  root.hidden=!editor.doc || !id || !placementInspector(root,editor.doc,id,change=>{
    touch();change();
    refresh();paintPlacement();
  });
}
function paintOverlay() {
  $("undo").disabled = !editing() || !editor.session?.canUndo;
  $("redo").disabled = !editing() || !editor.session?.canRedo;
  $("del").disabled = !editor.selected || !editor.sourceAdmitted;
  for (const id of ["mode", "add-layer", "fill-form", "png", "svg", "share"]) $(id).disabled = !editor.sourceAdmitted;
  $("share").disabled = !sendBytes();
  $("send-current").hidden = Boolean(api.current?.empty);
  for (const tool of $("tool-row").children) {
    tool.disabled = !editing() || !editor.sourceAdmitted;
    if (!editing()) tool.dataset.reason = "Choose Edit to use the drawing tools";
    else delete tool.dataset.reason;
  }
  $("tool-choice").disabled = !editing() || !editor.sourceAdmitted;
  $("style-open").disabled = !editing();
  if(!editor.draft || editor.draft.kind==="move")paintPlacement();
  if (!editing()) $("placement").hidden = true;
  $("finish-path").hidden = !editing();
  $("finish-path").disabled = !["path", "polyline"].includes(editor.draft?.kind) || editor.draft.pts.length < 2;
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
  if(d?.kind==="bend")body+=`<path d="M${d.a.join(" ")} Q${d.control.join(" ")} ${d.b.join(" ")}" fill="none" stroke="currentColor"/>`;
  if(d?.kind==="circle") body+=`<circle cx="${d.a[0]}" cy="${d.a[1]}" r="${circlePath(d.a,d.b)[2]}" fill="none" stroke="currentColor"/>`;
  if (d && d.a && d.b && (d.kind === "line" || d.kind === "arrow" || d.kind === "move")) body += line(d.a, d.b);
  if (d && d.a && d.b && (d.kind === "rect" || d.kind === "ellipse")) {
    const x = Math.min(d.a[0], d.b[0]), y = Math.min(d.a[1], d.b[1]);
    body += `<rect x="${x}" y="${y}" width="${Math.abs(d.b[0] - d.a[0])}" height="${Math.abs(d.b[1] - d.a[1])}" fill="none" stroke="#ffb703" stroke-width="1.5"/>`;
  }
  if (d && d.pts) {
    for (let i = 1; i < d.pts.length; i++) body += line(d.pts[i - 1], d.pts[i]);
    for (const p of d.pts) body += `<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="#ffb703"/>`;
  }
  svg.innerHTML = body;
  if (editing() && editor.doc?.chunks.some(c => c.type === "T" ||
      c.ops?.some(op => ["FIELD", "TABLE", "REPEAT"].includes(op[0])))) {
    const labels = [];
    boxes(editor.doc, { labels, page: api.current?.page ?? 0, hidden: editor.hidden });
    drawFieldLabels(svg, labels);
  }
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
  if (previewing() || editor.mode !== "edit" || $("document").hidden || document.querySelector("dialog[open]") ||
      e.target.matches("input, select, textarea, [contenteditable=true]")) return;
  if ((e.metaKey || e.ctrlKey) && e.key === "z") { e.preventDefault(); $("undo").click(); }
  if ((e.metaKey || e.ctrlKey) && (e.key === "y" || (e.shiftKey && e.key === "Z"))) { e.preventDefault(); $("redo").click(); }
  if (e.key === "Escape") { editor.draft = null; paintOverlay(); }
  if (e.key === "Enter" && e.target.tagName !== "BUTTON") $("finish-path").click();
  if (e.key === "Delete" || e.key === "Backspace") { if (document.activeElement === $("stage") || document.activeElement === document.body) $("del").click(); }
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
let lookupTimer = 0;
let lookupGen = 0;
function onLookup() {
  $("lookup-custom").disabled = !editing() || !$("lookup").value.trim();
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
      b.disabled = !editing();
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
  try { mf = await fetchJson("dictionaries/starter-pack-v1.json"); } catch (_) { return; }
  const theme = $("theme");
  for (const t of mf.themes || []) {
    const o = document.createElement("option");
    o.value = t.id;
    o.textContent = t.label || t.key;
    theme.appendChild(o);
  }
  bindStarterLibrary(mf, api);
  previewStarter();
  const box = $("blocks");
  for (const b of mf.blocks || []) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = b.name || b.key || b.label;
    const name = b.name || b.key;
    btn.onclick = () => dropBlock(name);
    box.appendChild(btn);
  }
  bindArtLibrary();
}

async function bindArtLibrary() {
  const box = $("art");
  if (!box) return;
  let catalog = {items: []};
  try { catalog = await fetchJson("starter/art/manifest.json"); } catch (_) { return; }
  for (const item of catalog.items || []) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = item.label || item.name;
    const file = item.file;
    if (!file || !/^[a-z_]+$/.test(item.name || "")) continue;
    btn.onclick = () => dropArt(file);
    box.appendChild(btn);
  }
}

function makeCard() {
  if (!api.canReplace()) return false;
  const spec = starterSpec();
  spec.slots = designSlots(spec.slots);
  let bytes;
  try { bytes = api.cardOf(spec); $("card-status").textContent = ""; } catch (e) { $("card-status").textContent = e.message; return; }
  const doc = api.docOf(bytes);
  api.current = { bytes, extra: null, view: null, page: 0, transferComplete: true,
    name: $("preset-name").value.trim() || $("tpl").selectedOptions[0].textContent };
  editor.sourceAdmitted = true;
  startDocument(doc,bytes,starterMeta());
  editor.dirty = true;

  editor.draft = editor.selected = editor.underBytes = null;
  editor.hidden.clear();
  editor.layer = Math.max(0, doc.chunks.findIndex(chunk => chunk.type === "D"));
  api.enterDocument();
  setMode("edit");
  refresh();
  return true;
}

async function dropBlock(name) {
  await dropDrawing("starter/blocks/" + name + ".sbrd");
}

async function dropArt(file) {
  await dropDrawing(file);
}

async function dropDrawing(file) {
  const bytes = await fetchBytes(file);
  const src = api.docOf(bytes);
  ensureDoc();
  touch();
  const draw = (src.chunks || []).find((c) => c.type === "D");
  insertDraw(JSON.parse(JSON.stringify((draw && draw.ops) || [])));
  refresh();
}

async function loadTemplates() {
  const box = $("gallery-templates");
  if (!box) return;
  let catalog = [];
  try { catalog = await fetchJson("examples/catalog.json"); } catch (_) { return; }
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
  const bytes = await fetchBytes("examples/" + item.file);
  const src = api.docOf(bytes);
  ensureDoc();
  touch();
  const templates = (src.chunks || []).filter((c) => c.type === "T");
  if (templates.length) {
    for (const t of templates) {
      if (!editor.doc.chunks.some((c) => c.type === "T" && c.tid === t.tid)) editor.doc.chunks.push(JSON.parse(JSON.stringify(t)));
      editor.doc.chunks.push({ type: "F", tid: t.tid, tcrc: 0, values: (src.chunks.find((c) => c.type === "F" && c.tid === t.tid) || {}).values || [], ops: [], cmode: 0 });
    }
  } else {
    const draw = (src.chunks || []).find((c) => c.type === "D");
    insertDraw(JSON.parse(JSON.stringify((draw && draw.ops) || [])));
  }
  refresh();
}
