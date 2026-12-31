import { previewFile } from "./file-preview.mjs";
import { appendClip, bindAudioPicker } from "./audio-picker.mjs";
import { prepareScore, scheduleScore } from "./audio.js";
import {animationPane, hiddenObject, highlightObject} from "./animation-pane.mjs";
import {arrowPath, circlePath} from "./shape-tools.mjs";
import * as DT from "./drawing-tools.mjs";
import * as MA from "./map-addons.mjs";
import { chartNumber, chartPieces, parseChartTable, scaledSeries, MAX_SERIES, MAX_POINTS } from "./chart-data.mjs";
import { barCard, barPieces, barTextStyle } from "./bar-shapes.mjs";
import { openBarDialog } from "./bar-dialog.mjs";
import { lineStylePlan, lineStyleRow, lineStyleStart, keepRowsUsedElsewhere, specFromOps, writeObjectLineStyle } from "./line-styles.mjs";
import pickerCatalog from "./picker-catalog.json" with { type: "json" };
import { texturePlan, pfxFor, transformFromPfx, pickerSpec, pickerColour, writeGroupFill, editedTransformPfx } from "./texture-fills.mjs";
import { mountGradientPicker, mountLinePicker, mountTexturePicker, textureImage } from "./style-pickers.mjs";
import { installSnap } from "./editor-snap.mjs";
import {confirmUnsignedEdit} from "./signature-dialog.mjs";
import { placementInspector } from "./placement-properties.mjs";
import { drawFieldLabels, siblingId, toParentPoint, measureProjections, sampleTrack, setInkMeasurer, sourceOf, wrapStyledPrimitive } from "./model.js";
import { bindFormEntry, bindReceivedForms, formRecordStatus } from "./form-entry.mjs";
import { responseDrawing, stagedResponse } from "./form-bulletin.mjs";
import { dropCustomRecords, formRecordCodec, formRevision } from "./form-record.mjs";
import { formMetadata } from "./saved-library.mjs";
import { isBundleName, MAX_BUNDLE_BYTES, writeCardBundle } from "./card-bundle.mjs";
import { cardFile, readCompanion, saveCardFiles } from "./card-metadata.mjs";
import { editorSession, bundleDesign } from "./editor-session.mjs";
import {drawingText, reviewTransmission, showDrawingText} from "./send-review.mjs";
import {createMonitor} from "./quill-monitor.mjs";
import {replaySession} from "./quill-replay.mjs";
import { circuitEditor, editComponent } from "./circuit-editor.js";
import { schematicRows, placeSchematics, partAt, describePart } from "./schematic-inspector.js";
import { bindSendChoices, bindQrScanner, showCardQr, QR_LIMIT } from "./send-choices.mjs";
import { buildReply, defaultReplyTemplate, replyKind, replyTemplates } from "./reply-builder.mjs";
import { emptyRequired, requiredFields } from "./send-check.mjs";
import { addressedToStation, loadCountryTable } from "./address-match.mjs";
import { receiptHistory } from "./history-threads.mjs";
import { bindReceivedCards } from "./listen-activity.mjs";
import { radioControls } from "./radio/receiver.js";
import { createTemplatePicker, starredFamilies } from "./template-picker.mjs";
import { families, familyOf, qsoCards } from "./qso-cards.js";
import { bindMessageHeader } from "./message-header.mjs";
import { bindStation, station } from "./station.mjs";
import { OP_GROUPS, MORE_GROUPS, findEntry } from "./op-inserter.js";
import { STANDARD_RGB, definedSlots, documentSolids, gradientGeometry, planPaints, resolvePaint, parseHex, cssOf } from "./document-colors.js";
import { fitStroke, wrap as wrapStroke } from "./freehand/fit.mjs";
import { mapDetail } from "./basemap.js";
import { createPageNav } from "./pages.mjs";
import { downloadBytes, writeFileBytes, formatBytes, loadCore } from "./core.js";
import { checkExampleCatalog, emptyCardView, isEmptyCard, readBase64Bytes, FILE_MAGIC, hasFileMagic, MAX_INPUT_BYTES, checkInputSize, fetchBytes, fetchJson, readFileBytes } from "./receive-input.mjs";
import { animatedGif, checkRasterSize, recordWebm, webmType } from "./animation.js";
import {cardPlayback} from "./card-playback.mjs";
import { DEFAULT_PLACE, boundsFor, fmtDeg, gridToLatLon, latLonToGrid, mapCentre, searchPlaces } from "./map-tools.mjs";
import { cellAt, cellRect, columnEdgeAt, deleteCol, deleteRow, insertCol, insertRow, normalizeTable, resizeTo, rowEdgeAt, tableData } from "./table-tools.mjs";
import {
  LIB2, LIB5, LIB10, airtime, appendOps, blankDoc, newDrawingDoc, boxes, buildTree, clone, convertRepeats,
  declareSymbolLibrary, defaultMap, dimHex, drawingPages, duplicateIds, filterHidden, findMap, groupIds, hitStack, hitsIn, lonLat,
  makeSymbol, nextUserId, nudge, objectOps, pageSize, pngSize, removeIds, reorder, repeatedKeys,
  resolve, reflowText, textFlow, scaleSelection, setAddonBoxFn, setAddonMoveFn, setRotate, setTranslate, summary, symbolsInUse, span, toHex, ungroup, userSymbolIds,
} from "./model.js";
import { mountFontPicker, setFontPreviewCore, DEFAULT_NEW_FONT } from "./outline-fonts.js";

const showMapDetail = mapDetail();
let exporting = false;
let messageHeader, cardForm, updateRadio, sendChoices, animation;
let admitted = false, fieldsValid = true;
const $ = (id) => document.getElementById(id);
const pageNav = createPageNav(showPage);
const player = cardPlayback($("playback"), seek, error => setStatus(error.message));
// Tool palette: [id, label, group, shortcut key, tooltip name, SVG path data (24x24)].
const TOOLS = [
  ["select", "Select", "pick", "V", "Select and move", "M5 3l13 9-6 1.5L15 20l-2.5 1-3-6.5L5 18z"],
  ["fill", "Fill", "pick", "F", "Fill bucket: paint the tapped shape with the fill colour", "M4 12l7-7 8 8-7 7zM11 5L9 3M19 15c0 2 1.5 3 1.5 4.5a1.5 1.5 0 01-3 0c0-1.5 1.5-2.5 1.5-4.5z"],
  ["eyedrop", "Eyedropper", "pick", "O", "Eyedropper: sample a colour from the page", "M7 17l7-7 3 3-7 7H7v-3zM14 10l2.5-2.5 3 3L17 13"],
  ["line", "Line", "draw", "L", "Line", "M4 20L20 4"],
  ["polyline", "Polyline", "draw", "P", "Polyline", "M3 18l5-9 6 6 7-11"],
  ["arrow", "Arrow", "draw", "A", "Arrow", "M4 20L19 5M11 5h8v8"],
  ["arc", "Arc", "draw", "U", "Arc", "M4 18a10 10 0 0116-8"],
  ["pie", "Pie", "draw", "", "Pie slice", "M12 12V3a9 9 0 11-7.8 13.5zM12 12l-7.8 4.5"],
  ["pencil", "Pencil", "draw", "Y", "Pencil (freehand)", "M4 20l1-5L16 4l4 4L9 19zM14 6l4 4"],
  ["curve", "Curve", "draw", "W", "Curve", "M3 17c3-9 6-9 9 0s6 9 9 0"],
  ["pen", "Pen", "draw", "", "Bézier pen: tap for corners, drag for curves", "M4 20c4-12 12-12 16 0M4 20l3-6M20 20l-3-6M7 14h0M17 14h0"],
  ["dim", "Dim", "draw", "D", "Dimension", "M3 8v8M21 8v8M3 12h18M6 9l-3 3 3 3M18 9l3 3-3 3"],
  ["rect", "Rect", "shape", "R", "Rectangle", "M4 6h16v12H4z"],
  ["rounded-rect", "Rounded rectangle", "shape", "", "Rounded rectangle", "M8 6h8q4 0 4 4v4q0 4-4 4H8q-4 0-4-4v-4q0-4 4-4z"],
  ["ellipse", "Ellipse", "shape", "E", "Ellipse", "M12 6c5 0 9 2.7 9 6s-4 6-9 6-9-2.7-9-6 4-6 9-6z"],
  ["circle", "Circle", "shape", "C", "Circle", "M12 4a8 8 0 110 16 8 8 0 010-16z"],
  ["polygon", "Polygon", "shape", "G", "Polygon or star", "M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6l-5.4 2.9 1.2-6-4.5-4.2 6.1-.7z"],
  ["clip", "Clip", "shape", "", "Clip rectangle: drag over objects to clip them", "M7 3v14h14M3 7h14v14"],
  ["text", "Text", "place", "T", "Text", "M5 5h14M12 5v15M9 20h6"],
  ["table", "Table", "place", "J", "Table", "M3 5h18v14H3zM3 10h18M3 15h18M9 5v14M15 5v14"],
  ["textpath", "Text path", "place", "Z", "Text on a path", "M3 19c4-7 14-7 18 0M8 10l1-4h6l1 4M12 6v7"],
  ["field", "Field", "place", "", "Form field", "M3 8h18v9H3zM3 5h7M6 11v3"],
  ["icon", "Icon", "place", "S", "Symbol", "M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6l-5.4 2.9 1.2-6-4.5-4.2 6.1-.7z"],
  ["part", "Schematic", "place", "K", "Schematic part", "M2 12h4l2-4 3 8 3-8 3 8 2-4h3"],
  ["image", "Image", "place", "I", "Image", "M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 6"],
  ["qr", "QR", "place", "Q", "QR code", "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2v2h-2zM18 18h2v2h-2z"],
  ["chart", "Chart", "place", "B", "Chart or graph", "M4 20V4M4 20h16M8 16v-5M12 16V8M16 16v-7"],
  ["link", "Link", "place", "", "Link or hot region", "M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1"],
  ["mapview", "Map view", "map", "M", "Map view", "M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14"],
  ["pin", "Pin", "map", "N", "Map pin", "M12 21s-6-6.2-6-11a6 6 0 0112 0c0 4.8-6 11-6 11z"],
  ["path", "Path", "map", "H", "Map path", "M4 19c3-6 5 0 8-6s5-2 8-8"],
];
// Palette layout: solo tools and flyout groups, in Paint Shop order.
const TOOL_GROUPS = [
  ["pick", "Select", ["select"]],
  ["lines", "Lines and curves", ["line", "polyline", "arrow", "curve", "pen", "arc", "pie", "pencil", "dim"]],
  ["shapes", "Shapes", ["rect", "rounded-rect", "ellipse", "circle", "polygon", "clip"]],
  ["text", "Text and tables", ["text", "table", "textpath", "field"]],
  ["symbols", "Symbols and parts", ["icon", "part"]],
  ["media", "Media and data", ["image", "qr", "chart", "link"]],
  ["map", "Map", ["mapview", "pin", "path"]],
];
// Creation tools make one object and return to Select unless the user keeps them
// (Shift while placing, or "Keep tool after placing"). Select and the fill bucket stay.
const PLACE_TOOLS = new Set(["table", "textpath", "field", "link", "polygon", "curve", "text", "icon", "pin", "chart", "qr", "image", "line", "polyline", "arrow", "arc", "pie", "dim", "rect", "ellipse", "circle", "path"]);
const PALETTE_NAMES = ["Black", "White", "Grey", "Silver", "Red", "Maroon", "Yellow", "Olive", "Lime", "Green", "Aqua", "Teal", "Blue", "Navy", "Magenta", "Purple"];


function updateGuide() {
  const count = state.points.length;
  const multi = ["polyline", "pen", "path", "curve", "textpath"].includes(state.tool);
  $("finish-points").hidden = false;
  $("finish-points").disabled = !multi || count < 2;
  $("cancel-points").hidden = false;
  $("cancel-points").disabled = !count;
}

const state = {
  cycle: null,
  multiPick: false,
  api: null,
  doc: null,
  receipt: null,
  displayBytes: null,
  time: 0,
  page: 0,
  chunkPages: [],
  dirty: false,
  savedBytes: null,
  savedMeta: null,
  pending: null,
  hidden: new Set(),
  hiddenChunks: new Set(),
  locked: new Set(),
  layerOpen: new Set(),
  selected: [],
  inspected: null,
  placement: null,
  schematics: { groups: new Map(), details: new Map(), targets: [] },
  costs: new WeakMap(),
  tool: "select",
  stroke: 1,
  fill: 0,
  fillPfx: null,
  width: 1,
  dash: [],
  lineStyle: null,
  dashoff: 0,
  lineCap: 0,
  lineJoin: 0,
  markers: [0, 0, 14],
  colorTarget: "stroke",
  iconScale: 16,
  iconAngle: 0,
  textAlign: 5,
  textItalic: false,
  toolStyle: {},
  syncingStyle: false,
  textSize: 18,
  textFont: 0,
  textWidth: 1,
  textBold: false,
  textStyle: "body",
  font: DEFAULT_NEW_FONT,
  snap: true,
  grid: 8,
  icon: 128,

  draft: null,
  points: [],
  penOut: [],
  penDrag: null,
  drag: null,
  clipboard: null,
  editing: false,
  viewOnly: false,
  nudges: new Map(),
  orbit: { yaw: 0, pitch: 0, zoom: 0 },
  mapZoom: 1,
  mapPan: { x: 0, y: 0 },
  received: null,
  receivedReport: undefined,
  transportSender: undefined,
  reply: null,
  bytes: null,
  view: null,
};

function setStatus(text, toMe = false) {
  $("status").toggleAttribute("data-to-me", toMe);
  $("status").textContent = text || "";
}

let snapUI = null;
function snapPoint(p, ev) {
  if (snapUI) return snapUI.snap(p, ev);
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
  if (!snap) snapUI?.track(position, ev);
  return snap ? snapPoint(position, ev) : position;
}

let circuit;

// A pending file must never replace a newer open or an edit made while the
// worker was busy. Keep the current session intact until its successor is ready.
let pendingFile;
const openingDrawing = "Opening drawing…";
function setPendingFile(request) {
  pendingFile = request;
  $("view").setAttribute("aria-busy", String(!!request));
  if (request) setStatus(openingDrawing);
  else if ($("status").textContent === openingDrawing) setStatus("");
  updateEditButtons();
}
function cancelFile() {
  if (!pendingFile) return;
  pendingFile.abort();
  setPendingFile(null);
}

function openSession(bytes, meta, initialDoc) {
  return editorSession(state.api, bytes, meta, initialDoc);
}
function historyEntry(doc = state.doc) {
  const defaults = state.savedDefaults ?? state;
  return {
    fill: defaults.fill, fillPfx: defaults.fillPfx,
    doc:state.hidden.size?clone(doc):null,names:{...doc.names},selected:[...state.selected],
    hidden:new Set(state.hidden),nudges:new Map(state.nudges),inspected:state.inspected,
    locked:new Set(state.locked),layerOpen:new Set(state.layerOpen),
  };
}
function restoreEntry(entry){
  state.doc=entry?.doc ? clone(entry.doc) : state.session.model;
  state.doc.names={...entry?.names};
  if (entry && "fill" in entry) {
    const defaults = state.savedDefaults ?? state;
    defaults.fill = entry.fill;
    defaults.fillPfx = entry.fillPfx;
  }
  state.hidden=new Set(entry?.hidden);
  state.locked=new Set(entry?.locked);
  state.layerOpen=new Set(entry?.layerOpen);
  state.nudges=new Map(entry?.nudges);
  state.selected=[...(entry?.selected??[])];
  state.inspected=entry?.inspected??null;
  state.dirty=state.session.changed;
}
function snapshot(doc=state.doc) {
  cancelFile();
  state.pending=historyEntry(doc);
  state.session.remember(state.pending);
  state.dirty=true;
}
// Undo and redo can move in either direction across the last successful save.
function markSaved(bytes = state.bytes) {
  state.savedBytes = bytes;
  state.savedMeta = JSON.stringify(state.session.meta);
}
function hasUnsavedCard() {
  if (!state.doc) return false;
  const { bytes, savedBytes } = state;
  return !fieldsValid || !savedBytes || JSON.stringify(state.session.meta) !== state.savedMeta ||
    bytes.length !== savedBytes.length || (bytes !== savedBytes && !bytes.every((b, i) => b === savedBytes[i]));
}
function hasUnsavedChanges() {
  return hasUnsavedCard() || !!messageHeader?.changed;
}
// Replacing the card (New, Open, a sample) asks first when edits have not been saved.
function confirmReplace({ messageOnly = false } = {}) {
  const card = !messageOnly && hasUnsavedCard(), outgoing = !!messageHeader?.changed;
  if (!card && !outgoing) return Promise.resolve(true);
  const dlg = $("replace-dialog");
  dlg.querySelector("h3").textContent = card ? "Save your changes?" : "Discard message details?";
  $("replace-message").hidden = !outgoing;
  $("replace-save").hidden = !card;
  $("replace-save").textContent = outgoing ? "Save card only" : "Save";
  $("replace-discard").textContent = outgoing ? "Discard changes" : "Don’t save";
  $("replace-save").disabled = !fieldsValid;
  return new Promise(resolve => {
    const done = value => { dlg.close(); resolve(value); };
    $("replace-save").onclick = async () => done(await saveLocalFile());
    $("replace-discard").onclick = () => done(true);
    $("replace-cancel").onclick = () => done(false);
    dlg.oncancel = ev => { ev.preventDefault(); done(false); };
    dlg.showModal();
    if (outgoing) $("replace-cancel").focus();
  });
}
function storedDoc() {
  return filterHidden(state.doc, state.hidden);
}

function previewDoc(applyHidden = true) {
  const copy = clone(state.doc);
  const moves = [...state.nudges].sort(([a], [b]) =>
    (resolve(copy, b)?.index || 0) - (resolve(copy, a)?.index || 0));
  for (const [id, delta] of moves) nudge(copy, [id], delta.dx, delta.dy);
  return applyHidden ? filterHidden(copy, state.hidden) : copy;
}

function wireContent(doc) {
  const {names, ...content} = doc;
  return JSON.stringify(content);
}

function syncPaperColour() {
  const select = $("paper-colour"), h = paletteHost(state.doc);
  if (!select || !h) return;
  const value = String(h.bg || 0);
  select.value = [...select.options].some(o => o.value === value) ? value : "";
  select.disabled = !state.editing || !admitted;
}
function bindPaperColour() {
  $("paper-colour").addEventListener("change", () => {
    const h = paletteHost(state.doc), bg = Number($("paper-colour").value);
    if (!h || !admitted || !Number.isInteger(bg) || $("paper-colour").value === "" || bg === (h.bg || 0)) return;
    snapshot();
    h.bg = bg;
    state.dirty = true;
    refresh("Paper colour changed.");
  });
}
function refresh(message, { updateProperties = true, confirmed=false } = {}) {
  cancelFile();
  if (!state.doc || !state.session) return;
  try {
    const drag=state.drag && state.drag.kind !== "pan";
    const draft=storedDoc();
    if(!drag && state.dirty && !state.session.matches(draft)){
      if(!confirmed && state.session.signed){
        const session=state.session;
        return confirmUnsignedEdit().then(allow=>{
          if(session!==state.session)return false;
          if(allow)return refresh(message,{updateProperties:true,confirmed:true});
          restoreEntry(state.pending);state.pending=null;
          refresh("Edit cancelled. The received signature is intact.");
          return false;
        });
      }
      const names=state.doc.names;
      const applied=state.session.update(draft,{confirmEdit:()=>confirmed,selection:state.selected[0]??null});
      if(!applied){
        restoreEntry(state.pending);updateProperties=true;
        message="Edit cancelled. The received original is unchanged.";
      }else if(!state.hidden.size){
        if(!state.session.matches(state.doc)){state.doc=state.session.model;state.doc.names=names||{};updateProperties=true;}
      }else{
        stripSignatures(state.doc);
        if (state.doc.chunks.some(c => formRevision(c) === 3) &&
            !state.session.model.chunks.some(c => formRevision(c) === 3)) dropCustomRecords(state.doc);
      }
    }
    if(!drag)state.pending=null;
    state.dirty=state.session.changed;
    state.bytes=state.session.encode();
    state.displayBytes=state.nudges.size || drag ? state.session.preview(previewDoc()) : state.bytes;
    $("save-original").disabled=!state.received;
    showBytes(state.displayBytes);
    syncPaperColour();
  } catch (err) {
    restoreEntry(state.pending);state.pending=null;
    state.bytes=state.displayBytes=state.session.encode();
    setStatus(String(err.message || err));
    return;
  }
  if (message) setStatus(message);
  drawOverlay();
  renderTree();
  syncFromSelection();
  markTool();
  if (updateProperties) renderProps();
  renderInventory();
  renderLibraries();
  renderRepeat();
  suggestLibraryTab();
  return true;
}

// Canvas zoom: null fits the page to the window; a number is the scale against
// the page's own pixel size. Zoom is view-only and never touches the file.
function sizeCanvas(svg = $("picture").querySelector("svg")) {
  if (!svg) return;
  const w = Number(svg.getAttribute("width")) || 0;
  if (state.zoom && w) { svg.style.width = `${Math.round(w * state.zoom)}px`; svg.style.maxWidth = "none"; }
  else { svg.style.width = ""; svg.style.maxWidth = ""; }
  const shown = w ? svg.getBoundingClientRect().width / w : 1;
  const pick = $("zoom-level");
  if (!pick) return;
  pick.querySelector("option[data-custom]")?.remove();
  if (!state.zoom) pick.value = "fit";
  else if ([...pick.options].some(o => o.value === String(state.zoom))) pick.value = String(state.zoom);
  else { const o = new Option(`${Math.round(state.zoom * 100)}%`, String(state.zoom)); o.dataset.custom = ""; pick.add(o); pick.value = o.value; }
  pick.options[0].textContent = state.zoom ? "Fit page" : `Fit (${Math.round(shown * 100)}%)`;
  pick.title = `Zoom ${Math.round(shown * 100)}%`;
}
function currentZoom() {
  const svg = $("picture").querySelector("svg");
  const w = Number(svg?.getAttribute("width")) || 1;
  return state.zoom || (svg ? svg.getBoundingClientRect().width / w : 1);
}
function drawingBounds() {
  if (!state.doc || !state.editing) return null;
  const bounds = boxes(state.doc);
  const page = pageSize(state.doc);
  let x = Infinity, y = Infinity, right = -Infinity, bottom = -Infinity;
  for (const { id } of layerNodes()) {
    const b = bounds.get(id);
    if (!b || state.hidden.has(id)) continue;
    if (b.x <= 0 && b.y <= 0 && b.x + b.w >= page.w && b.y + b.h >= page.h) continue;
    x = Math.min(x, b.x);
    y = Math.min(y, b.y);
    right = Math.max(right, b.x + b.w);
    bottom = Math.max(bottom, b.y + b.h);
  }
  return [x, y, right, bottom].every(Number.isFinite)
    ? { x, y, w: right - x, h: bottom - y } : null;
}
function zoomTo(next, anchor) {
  const svg = $("picture").querySelector("svg");
  if (!svg) return;
  const view = $("view");
  const before = svg.getBoundingClientRect();
  const vr = view.getBoundingClientRect();
  const [cx, cy] = anchor || [vr.left + vr.width / 2, vr.top + vr.height / 2];
  // Wheel and pinch keep their pointer anchor. Keyboard and toolbar zoom
  // follow the visible drawing, including when it is away from page centre.
  const drawing = !anchor && next != null && drawingBounds();
  if (next === "drawing") next = drawing ? Math.min((vr.width - 48) / Math.max(1, drawing.w),
    (vr.height - 48) / Math.max(1, drawing.h)) : null;
  const fx = drawing ? (drawing.x + drawing.w / 2) / Number(svg.getAttribute("width")) : (cx - before.left) / before.width;
  const fy = drawing ? (drawing.y + drawing.h / 2) / Number(svg.getAttribute("height")) : (cy - before.top) / before.height;
  state.zoom = next == null ? null : Math.min(16, Math.max(0.1, next));
  sizeCanvas(svg);
  const after = svg.getBoundingClientRect();
  view.scrollLeft += after.left + fx * after.width - cx;
  view.scrollTop += after.top + fy * after.height - cy;
  drawOverlay();
  if (state.selected.length === 1) placePopover(boxes(state.doc).get(state.selected[0]));
}
const ZOOM_STEPS = [0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8, 12, 16];
function zoomStep(dir, anchor) {
  const z = currentZoom();
  const next = dir > 0 ? ZOOM_STEPS.find(s => s > z * 1.01) ?? 16 : [...ZOOM_STEPS].reverse().find(s => s < z * 0.99) ?? 0.1;
  zoomTo(next, anchor);
}
function bindZoom() {
  const view = $("view");
  $("zoom-in-btn").onclick = () => zoomStep(1);
  $("zoom-out").onclick = () => zoomStep(-1);
  $("zoom-fit").onclick = () => zoomTo(null);
  $("zoom-100").onclick = () => zoomTo(1);
  $("zoom-level").onchange = ev => zoomTo(ev.target.value === "fit" ? null : ev.target.value === "drawing" ? "drawing" : Number(ev.target.value));
  // Ctrl/Cmd+wheel and trackpad pinch zoom around the pointer.
  view.addEventListener("wheel", ev => {
    if (!ev.ctrlKey && !ev.metaKey) return;
    ev.preventDefault();
    ev.stopImmediatePropagation();
    zoomTo(currentZoom() * Math.exp(-ev.deltaY * 0.0025), [ev.clientX, ev.clientY]);
  }, { passive: false, capture: true });
  // Space+drag, middle-drag and two-finger touch pan; two fingers also pinch.
  let pan = null;
  const touches = new Map();
  let pinch = null;
  view.addEventListener("pointerdown", ev => {
    if (ev.pointerType === "touch") {
      touches.set(ev.pointerId, [ev.clientX, ev.clientY]);
      if (touches.size === 2) {
        const [a, b] = [...touches.values()];
        pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, z: currentZoom(), mid: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] };
        state.drag = state.draft = null;
        state.points = [];
        ev.stopImmediatePropagation();
        return;
      }
    }
    if (ev.button === 1 || (ev.button === 0 && state.spaceDown)) {
      pan = { x: ev.clientX, y: ev.clientY, left: view.scrollLeft, top: view.scrollTop };
      view.classList.add("panning");
      ev.preventDefault();
      ev.stopImmediatePropagation();
    }
  }, { capture: true });
  window.addEventListener("pointermove", ev => {
    if (pan) { view.scrollLeft = pan.left - (ev.clientX - pan.x); view.scrollTop = pan.top - (ev.clientY - pan.y); return; }
    if (pinch && touches.has(ev.pointerId)) {
      touches.set(ev.pointerId, [ev.clientX, ev.clientY]);
      const [a, b] = [...touches.values()];
      const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      view.scrollLeft -= mid[0] - pinch.mid[0];
      view.scrollTop -= mid[1] - pinch.mid[1];
      pinch.mid = mid;
      zoomTo(pinch.z * Math.hypot(a[0] - b[0], a[1] - b[1]) / pinch.d, mid);
    }
  }, { capture: true });
  const end = ev => {
    touches.delete(ev.pointerId);
    if (touches.size < 2) pinch = null;
    if (pan) { pan = null; view.classList.remove("panning"); }
  };
  window.addEventListener("pointerup", end, { capture: true });
  window.addEventListener("pointercancel", end, { capture: true });
  view.addEventListener("auxclick", ev => { if (ev.button === 1) ev.preventDefault(); });
  window.addEventListener("keydown", ev => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName) || ev.target.isContentEditable;
    if (ev.key === " " && !typing && !document.querySelector("dialog[open]")) {
      if (!state.spaceDown) { state.spaceDown = true; view.classList.add("can-pan"); }
      if (ev.target === document.body || ev.target.closest?.("#view")) ev.preventDefault();
      return;
    }
    if (!(ev.ctrlKey || ev.metaKey) || ev.altKey || typing) return;
    const k = ev.key;
    if (k === "0") { ev.preventDefault(); zoomTo(null); }
    else if (k === "1") { ev.preventDefault(); zoomTo(1); }
    else if (k === "=" || k === "+") { ev.preventDefault(); zoomStep(1); }
    else if (k === "-" || k === "_") { ev.preventDefault(); zoomStep(-1); }
  });
  window.addEventListener("keyup", ev => { if (ev.key === " ") { state.spaceDown = false; view.classList.remove("can-pan"); } });
  window.addEventListener("resize", () => { if (!state.zoom) { sizeCanvas(); drawOverlay(); } });
}
function receiver(bytes, time) {
  const { yaw, pitch, zoom } = state.orbit;
  return JSON.parse(state.api.receiver_view(bytes, time, yaw, pitch, zoom, state.page, state.reply?.kind === "card"));
}

// Measure receiver paths in drawing units. Cache runs across pointer moves,
// zooms and document clones. Their local ink depends only on the drawing ops
// and, for a pin, the symbol library in force.
function receiverInkMeasurer(api) {
  const runs = new WeakMap();
  let pins = new WeakMap(), pinFrame;
  const host = document.createElement("div");
  host.style.cssText = "position:fixed;visibility:hidden;pointer-events:none;width:0;height:0;overflow:hidden";
  host.setAttribute("aria-hidden", "true");
  document.body.append(host);
  return (ops, owner, source, matrix) => {
    // Pin symbols can be redefined by an edit elsewhere in the drawing.
    if (source && pinFrame !== state.displayBytes) { pins = new WeakMap(); pinFrame = state.displayBytes; }
    const byOp = source ? pins : runs;
    owner = sourceOf(owner) || owner;
    const cache = byOp.get(owner) || new Map();
    byOp.set(owner, cache);
    const linear = matrix?.slice(0, 4);
    const key = JSON.stringify([ops, linear]);
    if (cache.has(key)) return cache.get(key);
    const doc = blankDoc();
    doc.chunks[0].bg = 0;
    doc.chunks[1].ops = ops;
    // Custom palette slots live in the header; without them custom-coloured pins are not painted.
    const paletteDoc = source || state.doc;
    const headerOps = paletteHost(paletteDoc)?.ops || [];
    doc.chunks[0].ops = headerOps.filter(op => ["COLOR", "COLORA", "LINGRAD", "RADGRAD", "HATCH", "PATTERN"].includes(op[0]));
    if (source) {
      doc.libset = source.libset;
      doc.libs = source.libs;
      doc.chunks.splice(1, 0, ...source.chunks.filter(c => c.type === "S"));
    }
    let box = null;
    try {
      host.innerHTML = api.svg(api.encode(JSON.stringify(doc)));
      const paths = [...host.querySelectorAll("svg > path:not(.scribe-notice)")];
      // An azimuthal MAPVIEW also paints its circular paper behind the pin.
      if (ops[0][0] === "MAPVIEW" && ops[0][8] === 2) paths.shift();
      const transformed = linear && (linear[0] !== 1 || linear[1] || linear[2] || linear[3] !== 1);
      const group = transformed && document.createElementNS(svgNS, "g");
      if (group) host.querySelector("svg").append(group);
      const scale = group ? Math.sqrt(Math.abs(linear[0] * linear[3] - linear[1] * linear[2])) : 1;
      for (const path of paths) {
        if (group) {
          group.replaceChildren(path);
          path.setAttribute("transform", `matrix(${linear.join(" ")} 0 0)`);
        }
        const { x, y, width, height } = (group || path).getBBox();
        const pen = Number(path.getAttribute("stroke-width"));
        const r = pen ? Math.max(0.5, pen * scale) / 2 : 0;
        const left = Math.min(box?.x ?? Infinity, x - r), top = Math.min(box?.y ?? Infinity, y - r);
        const right = Math.max(box ? box.x + box.w : -Infinity, x + width + r);
        const bottom = Math.max(box ? box.y + box.h : -Infinity, y + height + r);
        box = { x: left, y: top, w: right - left, h: bottom - top };
      }
    } catch {
      // A received extension may be drawable but unavailable to the local encoder.
      box = null;
    } finally {
      host.replaceChildren();
    }
    if (cache.size >= 8) cache.delete(cache.keys().next().value);
    cache.set(key, box);
    return box;
  };
}

function paintFrame(info) {
  $("picture").innerHTML = info.svg;
  const svg = $("picture").querySelector("svg");
  if (!svg) return;
  svg.classList.add("recv");
  sizeCanvas(svg);
  if (!state.session.changed && state.receipt?.badge.length && !svg.querySelector(".scribe-verification")) {
    for (const path of state.receipt.badge) svg.append(path.cloneNode(true));
  }
  placeSchematics(state.schematics, info.components || []);
  transformDrawing(svg);
  showMapDetail(svg, info.tiles);
}

function indexCommands(account) {
  state.costs = new WeakMap();
  function count(ops) {
    if (!ops?.length) return;
    try {
      const sizes = state.api.command_sizes(JSON.stringify(ops));
      ops.forEach((op, i) => state.costs.set(op, sizes[i]));
    } catch { /* Keep estimates for commands the local encoder cannot re-encode. */ }
    for (const op of ops) {
      if (op[0] === "SYMDEF") count(op[2]);
      if (op[0] === "REPEAT") count(op[5]);
    }
  }
  for (const chunk of state.doc?.chunks || []) count(chunk.ops);
  for (const [i, chunk] of (state.doc?.chunks || []).entries()) {
    if (account.chunks?.[i]?.type === chunk.type) state.costs.set(chunk, account.chunks[i].bytes);
  }
  state.chunkPages = drawingPages(state.doc);
  state.hiddenChunks = new Set(currentLayers().filter(layer => layer.hidden).map(layer => "c" + layer.ci));
  state.selected = state.selected.filter(id => !isHidden(id));
  state.treeRoots = state.doc ? buildTree(state.doc, state.costs).filter(root =>
    state.doc.chunks[root.chunk].type !== "D" || state.chunkPages[root.chunk] === state.page) : [];
  state.schematics = schematicRows(state.treeRoots, state.api, state.hidden);
  state.linkBoxes = [];
  if (state.doc) for (const [id, box] of boxes(state.doc)) {
    if (resolve(state.doc, id)?.op?.[0] === "LINK" && onPage(id)) state.linkBoxes.push(box);
  }
  state.inspected = null;
}

function showPage(page) {
  if (!state.bytes || state.page === page) return;
  player.reset();
  state.page = page;
  state.time = 0;
  $("scrub").value = "0";
  cancelPoints();
  state.drag = null;
  state.cycle = null;
  state.nudges.clear();
  state.selected = [];
  $("popover").hidden = true;
  if (state.doc) refresh();
  else showBytes(state.bytes);
}

function onPage(id) {
  const hit = resolve(state.doc, id);
  return hit?.chunk.type === "D" && state.chunkPages[Number(/^c(\d+)/.exec(id)?.[1])] === state.page;
}

const showReceivedForms = bindReceivedForms($("received-forms"), {
  info: raw => JSON.parse(state.api.form_info(raw)),
  writeFile: writeFileBytes,
  async openForms(url) { if (await confirmReplace()) location.assign(url); },
});

function showBytes(bytes, initial) {
  showReceivedForms(state.doc);
  formRecordStatus($("form-version"),state.doc);
  const preview = state.editing && admitted && bytes === state.bytes && state.session?.templatePreview();
  const info = state.doc ? (initial?.view ?? receiver(preview || bytes, state.time || 0)) : emptyCardView();
  state.view = info;
  measureProjections(state.doc,info,state.time);
  const account = state.doc ? (initial?.account ?? JSON.parse(state.api.inspect(state.bytes))) : {};
  indexCommands(account);
  if (bytes === state.received && !state.receipt) {
    const svg = new DOMParser().parseFromString(info.svg, "image/svg+xml");
    state.receipt = {
      verified: info.verified,
      badge: [...svg.querySelectorAll(".scribe-verification")],
      notices: [...info.notices, ...(account.warnings || []), ...(account.undecodable || []), account.reject],
    };
  }
  paintFrame(info);
  const missingGlyph = info.notices?.some(note => note.includes("outside the Hershey set"));
  showDrawingText($("document-text"), missingGlyph ? drawingText(state.doc) : "");
  pageNav.show(info, state.page);
  const extra = $("extra-fields");
  const rowsToShow = info.extra_fields || [];
  extra.hidden = !rowsToShow.length;
  extra.querySelector("pre").textContent = rowsToShow.map(row => `${row.label}: ${row.value}`).join("\n");
  const notes = $("warnings");
  notes.innerHTML = "";
  const list = []
    .concat(state.receipt?.notices || [], state.loadNotice || [], account.warnings || [])
    .concat(account.reject ? [account.reject] : [])
    .concat(account.undecodable || [])
    .concat(info.notices || []);
  const seen = new Set();
  const unique = list.filter((w) => w && !seen.has(w) && seen.add(w));
  if (unique.length || !state.doc) {
    for (const w of unique) {
      const p = document.createElement("p");
      p.className = "warn";
      p.textContent = w;
      notes.append(p);
    }
  }
  const media = player.configure(info, state.doc);
  state.duration = media.duration;
  $("scrub").hidden = document.querySelector('label[for="scrub"]').hidden = !state.duration || state.editing;
  $("scrub").max = String(Math.round(state.duration * 1000));
  animation?.sync();
  updateFileActions();
  const verify = $("verify");
  const verified = state.session.changed ? info.verified : (state.receipt?.verified ?? info.verified);
  const signedDerivative=state.session.changed && typeof state.receipt?.verified==="boolean";
  verify.hidden = typeof verified !== "boolean" && !signedDerivative;
  const status = verified ? "verified" : "unverified";
  verify.textContent = signedDerivative ? "Unsigned edit · received original "+(state.receipt.verified?"verified":"unverified") : state.nudges.size ? `Received file ${status} · adjusted view` : status;
  verify.classList.toggle("bad", verified === false);
  $("orbit").hidden = !JSON.stringify(state.doc || {}).includes("M3_DRAW");
  $("orbit-reset").disabled = !Object.values(state.orbit).some(Boolean);
  if (state.selected.length === 1) showPopover(state.selected[0]);
}

function updateFileActions() {
  $("message-header").hidden = !admitted || state.doc?.grammar !== 2 || state.session?.signed;
  const valid = admitted && fieldsValid;
  for (const id of ["export", "share", "save-new", "save-view", "export-svg", "export-png", "export-jpeg", "export-pdf", "fill-form"]) $(id).disabled = !valid;
  $("save").disabled = !state.bytes || !fieldsValid;
  $("share-bundle").disabled = !admitted;
  $("export-gif").disabled = !valid || !state.view?.timeline?.duration_ms || exporting;
  $("export-webm").disabled = $("export-gif").disabled || !webmType();
  $("share").disabled = $("export").disabled = !valid || !outgoingBytes();
  updateSize();
  updateRadio?.();
  sendChoices?.update();
}
function clearNeedsValue({ currentTarget: field }) {
  if (!field.value.trim()) return;
  field.removeAttribute("aria-invalid");
  field.classList.remove("needs-value");
  field.removeEventListener("input", clearNeedsValue);
}
function markNeedsValue(field) {
  field.setAttribute("aria-invalid", "true");
  field.classList.add("needs-value");
  field.addEventListener("input", clearNeedsValue);
}
function updateEditButtons() {
  // A click during file preparation would still target the previous drawing.
  $("mode").disabled = !!pendingFile || !admitted || !!animation?.locked;
  $("palette-edit").disabled = $("mode").disabled;
}
function updateCommands() {
  updateEditButtons();
  const hits = state.selected.map(id => resolve(state.doc, id)).filter(hit => hit?.op);
  const first = hits[0];
  const sameDrawing = admitted && first?.chunk.type === "D" && hits.every(hit => hit.list === first.chunk.ops);
  const ranges = sameDrawing ? hits.map(hit => span(hit.list, hit.index)).sort((a,b) => a[0]-b[0]) : [];
  $("group").disabled = ranges.length < 2 || ranges.some((range,i) => i && range[0] < ranges[i-1][1]);
  $("ungroup").disabled = !admitted || hits.length !== 1 || first.op[0] !== "PUSH";
  $("duplicate").disabled = $("delete").disabled = !admitted || !hits.length;
  $("back").disabled = ranges.length !== 1 || ranges[0][0] === 0;
  $("forward").disabled = ranges.length !== 1 || ranges[0][1] >= first.list.length;
  $("symbol").disabled = !sameDrawing || nextUserId(state.doc) == null;
  $("copy").disabled = $("cut").disabled = !admitted || !state.editing || !hits.length;
  $("paste").disabled = !admitted || !state.editing || !state.clipboard?.slices.length;
  $("select-all").disabled = !admitted || !state.editing || !state.doc;
  $("undo").disabled = !state.session?.canUndo;
  $("redo").disabled = !state.session?.canRedo;
  for (const k of ["undo", "redo", "duplicate", "delete"]) if ($(`bar-${k}`)) $(`bar-${k}`).disabled = $(k).disabled || !state.editing;
  $("tool-palette").hidden = !state.editing && !state.doc;
  for (const tool of document.querySelectorAll("#tools button, #fill-section [data-tool]")) {
    tool.disabled = !state.editing || !admitted;
    if (!state.editing) tool.dataset.reason = "Choose Edit to use the drawing tools";
    else delete tool.dataset.reason;
  }
  const viewChanged = state.nudges.size || state.mapZoom !== 1 ||
    state.mapPan.x || state.mapPan.y || Object.values(state.orbit).some(Boolean);
  $("clear-adjustments").disabled = !viewChanged;
  $("reset-view").hidden = !state.received || !state.session?.changed;
}
function drawOverlay() {
  updateCommands();
  const svg = $("picture").querySelector("svg");
  const overlay = $("overlay");
  if (!svg || !state.editing) { overlay.replaceChildren(); return; }
  const w = Number(svg.getAttribute("width")) || 1;
  const h = Number(svg.getAttribute("height")) || 1;
  overlay.setAttribute("viewBox", `0 0 ${w} ${h}`);
  const picture = svg.getBoundingClientRect(), view = $("view"), stage = view.getBoundingClientRect();
  overlay.style.width = `${picture.width}px`;
  overlay.style.height = `${picture.height}px`;
  overlay.style.left = `${picture.left - stage.left - view.clientLeft + view.scrollLeft}px`;
  overlay.style.top = `${picture.top - stage.top - view.clientTop + view.scrollTop}px`;
  const parts = [];
  if (state.tool === "wire") circuit?.drawPins(parts);
  if (snapUI) parts.push(...snapUI.overlayParts());
  else if (state.snap) {
    for (let x = 0; x <= w; x += state.grid * 4) parts.push(`<line x1="${x}" y1="0" x2="${x}" y2="${h}" class="grid"/>`);
    for (let y = 0; y <= h; y += state.grid * 4) parts.push(`<line x1="0" y1="${y}" x2="${w}" y2="${y}" class="grid"/>`);
  }
  const labels = [];
  const map = state.doc ? boxes(state.nudges.size ? previewDoc(false) : state.doc,
    { labels, page: state.page, hidden: state.hidden }) : new Map();
  const detail = state.schematics.details.get(state.inspected);
  const outline = bounds => {
    const [l,t,r,b] = bounds;
    parts.push(`<rect x="${l}" y="${t}" width="${Math.max(1,r-l)}" height="${Math.max(1,b-t)}" class="sel"/>`);
  };
  if (detail?.placements) {
    for (const placement of detail.placements) {
      if (state.placement == null || state.placement === placement.instance) {
        const [dx,dy] = state.drag?.kind === "component" ? state.drag.offset : [0,0];
        const [l,t,r,b] = placement.box;
        outline([l+dx,t+dy,r+dx,b+dy]);
      }
    }
  }
  for (const id of state.selected) {
    const schematic = state.schematics.groups.get(id);
    if (schematic?.box) { outline(schematic.box); continue; }
    const box = map.get(id);
    if (!box) continue;
    parts.push(`<rect x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}" class="sel"/>`);
    if (state.selected.length === 1) {
      // Handles keep a constant on-screen size and are drawn last, above every label.
      const scale = overlayScale();
      const frame = handlePoints(box, scale);
      parts.push(`<line x1="${frame.n[0]}" y1="${frame.n[1]}" x2="${frame.rot[0]}" y2="${frame.rot[1]}" class="rot-stem" stroke-width="${1 / scale}"/>`);
      for (const [name, pt] of Object.entries(frame)) {
        parts.push(`<circle cx="${pt[0]}" cy="${pt[1]}" r="${HANDLE_PX / scale}" stroke-width="${1.2 / scale}" class="handle" data-handle="${name}"/>`);
      }
    }
  }
  if (state.hover && state.tool === "select" && !state.selected.includes(state.hover) && !state.drag) {
    const box = map.get(state.hover);
    if (box) parts.push(`<rect x="${box.x}" y="${box.y}" width="${Math.max(1, box.w)}" height="${Math.max(1, box.h)}" class="hover"/>`);
  }
  if (state.draft?.kind === "freehand") {
    parts.push(`<polyline points="${state.draft.pts.map(q => q.join(",")).join(" ")}" class="ink" stroke-width="${Math.max(1, state.width)}"/>`);
  }
  if (state.draft && state.draft.kind === "marquee") {
    const a = state.draft.a, b = state.draft.b;
    const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
    parts.push(`<rect x="${x}" y="${y}" width="${Math.abs(b[0] - a[0])}" height="${Math.abs(b[1] - a[1])}" class="marquee"/>`);
  }
  if(state.draft?.kind==="bend"){const {a,b,control}=state.draft;parts.push(`<path d="M${a.join(" ")} Q${control.join(" ")} ${b.join(" ")}" fill="none" class="draft"/>`);}
  if (state.tool === "pen" && state.points.length) {
    const k = 1 / overlayScale();
    const pts = state.points, out = state.penOut || [];
    const inn = i => out[i] ? [2 * pts[i][0] - out[i][0], 2 * pts[i][1] - out[i][1]] : null;
    let d = `M${pts[0].join(" ")}`;
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1], c1 = out[i], c2 = inn(i + 1);
      d += !c1 && !c2 ? ` L${b.join(" ")}` : ` C${(c1 || a).join(" ")} ${(c2 || b).join(" ")} ${b.join(" ")}`;
    }
    const last = pts.at(-1);
    if (state.rubber && !state.penDrag && (state.rubber[0] !== last[0] || state.rubber[1] !== last[1])) {
      const c1 = out[pts.length - 1];
      d += c1 ? ` C${c1.join(" ")} ${state.rubber.join(" ")} ${state.rubber.join(" ")}` : ` L${state.rubber.join(" ")}`;
    }
    parts.push(`<path d="${d}" class="draft rubber-path" fill="none" stroke-width="${2 * k}"/>`);
    pts.forEach((q, i) => {
      parts.push(`<rect x="${q[0] - 3.5 * k}" y="${q[1] - 3.5 * k}" width="${7 * k}" height="${7 * k}" class="handle" stroke-width="${k}"/>`);
      if (out[i]) {
        const m = inn(i);
        parts.push(`<line x1="${m[0]}" y1="${m[1]}" x2="${out[i][0]}" y2="${out[i][1]}" class="draft rubber-seg" stroke-width="${k}"/>`);
        for (const h of [m, out[i]]) parts.push(`<circle cx="${h[0]}" cy="${h[1]}" r="${2.5 * k}" class="handle" stroke-width="${k}"/>`);
      }
    });
  }
  if (state.points.length && ["polyline", "path", "curve", "textpath"].includes(state.tool)) {
    const k = 1 / overlayScale();
    parts.push(`<polyline points="${state.points.map(q => q.join(",")).join(" ")}" class="draft rubber-path" fill="none" stroke-width="${2 * k}"/>`);
    // Rubber band: a dashed segment from the last point to the cursor.
    const last = state.points.at(-1), cur = state.rubber;
    if (cur && (cur[0] !== last[0] || cur[1] !== last[1])) parts.push(`<line x1="${last[0]}" y1="${last[1]}" x2="${cur[0]}" y2="${cur[1]}" class="draft rubber-seg" stroke-width="${1.5 * k}" stroke-dasharray="${4 * k} ${3 * k}"/>`);
    for (const q of state.points) parts.push(`<circle cx="${q[0]}" cy="${q[1]}" r="${3.5 * k}" class="handle" stroke-width="${k}"/>`);
  }
  for (const box of state.linkBoxes || []) {
    if (state.editing) parts.push(`<rect x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}" class="link-zone" fill="none"/>`);
  }
  if (state.draft && state.draft.kind === "draw" && state.tool === "polygon") {
    const pts = polygonPoints(state.draft.a, state.draft.b).map(([x, y]) => [x + state.draft.a[0], y + state.draft.a[1]]);
    parts.push(`<polygon points="${pts.map(q => q.join(",")).join(" ")}" class="draft" fill="none"/>`);
  } else if (state.draft && state.draft.kind === "draw") {
    const a = state.draft.a, b = state.draft.b;
    if (["rect", "ellipse", "table", "mapview", "link", "field", "chart", "clip"].includes(state.tool)) {
      const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]), w = Math.abs(b[0] - a[0]), h = Math.abs(b[1] - a[1]);
      parts.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" class="draft" fill="none"/>`);
      if (state.tool === "table") {
        const rows = state.tableRows || 3, cols = state.tableCols || 3;
        for (let r = 1; r < rows; r++) parts.push(`<line x1="${x}" y1="${y + r * h / rows}" x2="${x + w}" y2="${y + r * h / rows}" class="draft"/>`);
        for (let c = 1; c < cols; c++) parts.push(`<line x1="${x + c * w / cols}" y1="${y}" x2="${x + c * w / cols}" y2="${y + h}" class="draft"/>`);
      }
    } else parts.push(`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" class="draft"/>`);
  }
  overlay.innerHTML = `<g transform="${mapTransform()}">${parts.join("")}</g>`;
  drawFieldLabels(overlay.firstElementChild, labels);
  drawMapAddonDraft();
}

const HIT_PX = 6;
const HANDLE_PX = 5.5, HANDLE_HIT_PX = 11, HANDLE_MIN_FRAME_PX = 40, ROT_PX = 26;
// Screen pixels per drawing unit for the displayed card.
function overlayScale() {
  const svg = $("picture").querySelector("svg");
  const w = Number(svg?.getAttribute("width")) || 1;
  return (svg?.getBoundingClientRect().width || w) / w * (state.mapZoom || 1);
}
// A tiny symbol still gets a frame big enough to grab each handle separately.
function handlePoints(box, scale = 1) {
  const kinds = state.selected.length === 1 ? objectKinds(state.selected[0]) : [];
  const minW = kinds.length === 1 && kinds[0] === "text" ? 0 : HANDLE_MIN_FRAME_PX / scale;
  const padX = Math.max(0, (minW - box.w) / 2), padY = Math.max(0, (minW - box.h) / 2);
  const x = box.x - padX, y = box.y - padY, w = box.w + padX * 2, h = box.h + padY * 2, cx = x + w / 2, cy = y + h / 2;
  return {
    nw: [x, y], n: [cx, y], ne: [x + w, y], e: [x + w, cy],
    se: [x + w, y + h], s: [cx, y + h], sw: [x, y + h], w: [x, cy],
    rot: [cx, y - ROT_PX / scale],
  };
}

function startHandleDrag(at, p) {
  if (state.viewOnly || state.selected.length !== 1) return false;
  const id = state.selected[0], box = boxes(state.doc).get(id);
  if (!box) return false;
  const scale = overlayScale();
  const frame = handlePoints(box, scale);
  const [left, top] = frame.nw, [right, bottom] = frame.se;
  let best = null, bestDistance = HANDLE_HIT_PX / scale;
  // Leave room to move small text from inside. On and outside the frame, keep the full hit radius.
  if (at[0] > left && at[0] < right && at[1] > top && at[1] < bottom) {
    bestDistance = Math.min(bestDistance, (right - left) / 3, (bottom - top) / 3);
  }
  for (const [name, pt] of Object.entries(frame)) {
    const distance = Math.hypot(pt[0] - at[0], pt[1] - at[1]);
    if (distance <= bestDistance) { best = name; bestDistance = distance; }
  }
  if (!best) return false;
  state.drag = { kind: best === "rot" ? "rot" : "resize", id, handle: best, p,
    ops: clone(sliceOf(id)), box, before: clone(state.doc) };
  return true;
}

function inspectDetail(id, placement = null) {
  const row = state.schematics.details.get(id);
  if (!row) return;
  state.selected = [];
  state.inspected = id;
  circuit?.target(id.split("/")[0]);
  state.placement = placement?.instance ?? null;
  state.cycle = null;
  renderTree();
  renderProps();
  drawOverlay();
  $("popover").hidden = true;
}

function selectOnly(id) {
  if (id && (isLocked(id) || isHidden(id))) return;
  state.inspected = null;
  state.selected = id ? [id] : [];
  renderTree();
  renderProps();
  syncFromSelection();
  markTool();
  drawOverlay();
  if (id) showPopover(id);
  else $("popover").hidden = true;
}

function toggleSelect(id) {
  if (isLocked(id) || isHidden(id)) return;
  state.inspected = null;
  const i = state.selected.indexOf(id);
  if (i >= 0) state.selected.splice(i, 1);
  else state.selected.push(id);
  renderTree();
  renderProps();
  syncFromSelection();
  markTool();
  drawOverlay();
  syncPopover();
}

// Pencil: fit the captured stroke to quantized V1 curves (the same fitter as
// the Freehand study), colour it with the current stroke and width, and add it
// as one ordinary group you can select, move, resize, recolour or delete.
function finishFreehand(raw) {
  state.draft = null;
  drawOverlay();
  if (raw.length < 3) return;
  const tolerance = Number($("smooth").value) || 2;
  const size = ops => {
    const { w, h } = pageSize(state.doc);
    const doc = blankDoc(w, h);
    doc.chunks[1].ops = ops;
    return state.api.encode(JSON.stringify(doc)).length;
  };
  let fit;
  try { fit = fitStroke(raw, { tolerance, method: $("simplify").value, size }); }
  catch (error) { setStatus(String(error.message || error)); return; }
  if (!fit.best) { setStatus("No curve fits this stroke at this smoothing. Raise Smoothing or redraw."); return; }
  const width = Math.max(1, Number($("width").value) || state.width);
  const ops = wrapStroke([fit.best.ops], false).map(op =>
    op[0] === "STROKE" ? ["STROKE", state.stroke || 1] : op);
  ops.splice(1, 0, ["WIDTH", width], ...strokeStyleOps());
  const result = finishDraw(ops);
  setStatus(`Freehand stroke: ${raw.length} points → ${fit.best.bytes} bytes (${fit.best.family}, max error ${fit.best.bound.toFixed(1)}). Escape returns to Select.`);
  return result;
}
// New objects take the Opacity and Corner settings from the options bar.
function withDrawSettings(ops) {
  if (!Array.isArray(ops) || ops[0]?.[0] !== "PUSH") return ops;
  const corner = Math.max(0, Math.round(state.rectCorner || 0));
  if (corner) ops = ops.map(op => op[0] === "RECT" ? ["RRECT", op[1], op[2], op[3], Math.min(corner, Math.trunc(Math.min(op[2], op[3]) / 2))] : op);
  const pct = state.opacity ?? 100;
  if (pct < 100 && !ops.some(op => op[0] === "ALPHA")) {
    let at = 1;
    while (["TRANSLATE", "ROTATE", "SCALE", "MATRIX", "OBJ"].includes(ops[at]?.[0])) at++;
    ops = [...ops.slice(0, at), ["ALPHA", Math.round(pct * 2.55)], ...ops.slice(at)];
  }
  return ops;
}
function editSelectedGroup(test, fn, message) {
  const ids = state.selected.filter(id => { const h = resolve(state.doc, id); return h?.op?.[0] === "PUSH" && test(h); });
  if (!ids.length) return false;
  snapshot();
  editAndRemap(() => {
    let any = false;
    for (const id of ids) {
      const hit = resolve(state.doc, id);
      const [a, b] = span(hit.list, hit.index);
      if (fn(hit.list, a, b)) any = true;
    }
    return any;
  });
  state.dirty = true;
  refresh(message);
  return true;
}
function bindDrawSettings() {
  $("rect-corner").addEventListener("change", () => {
    state.rectCorner = Math.max(0, Math.min(80, Number($("rect-corner").value) || 0));
    editSelectedGroup(h => objectKinds(state.selected[0]).includes("rect"), (list, a, b) => {
      for (let i = a; i < b; i++) {
        const op = list[i];
        if (op[0] !== "RECT" && op[0] !== "RRECT") continue;
        const r = Math.min(state.rectCorner, Math.trunc(Math.min(op[2], op[3]) / 2));
        list[i] = r ? ["RRECT", op[1], op[2], op[3], r] : ["RECT", op[1], op[2], op[3]];
        return true;
      }
      return false;
    }, "Corner updated.");
    markTool();
  });
  $("obj-opacity").addEventListener("change", () => {
    state.opacity = Math.max(5, Math.min(100, Number($("obj-opacity").value) || 100));
    editSelectedGroup(() => true, (list, a, b) => {
      const byte = Math.round(state.opacity * 2.55);
      for (let i = a + 1; i < b; i++) if (list[i][0] === "ALPHA") {
        if (byte >= 255) list.splice(i, 1); else list[i] = ["ALPHA", byte];
        return true;
      }
      if (byte >= 255) return false;
      let at = a + 1;
      while (["TRANSLATE", "ROTATE", "SCALE", "MATRIX", "OBJ"].includes(list[at]?.[0])) at++;
      list.splice(at, 0, ["ALPHA", byte]);
      return true;
    }, "Opacity updated.");
  });
}
function syncDrawSettings(slice) {
  if (!$("obj-opacity") || !slice) return;
  const alpha = slice.find(op => op[0] === "ALPHA");
  if (document.activeElement?.id !== "obj-opacity") $("obj-opacity").value = String(alpha ? Math.round(alpha[1] / 2.55) : 100);
  const rr = slice.find(op => op[0] === "RRECT" || op[0] === "RECT");
  if (rr && document.activeElement?.id !== "rect-corner") $("rect-corner").value = String(rr[0] === "RRECT" ? rr[4] : 0);
}
function finishDraw(ops) {
  ops = withDrawSettings(ops);
  // Resolve a custom selector against this card at placement, including after undo or Open.
  const custom = ops.find(op => op[0] === "LSTYLE" && lineStyleRow(op[1]) != null);
  let header = [];
  if (custom) {
    try {
      const plan = planCardLineStyle(state.lineStyle);
      custom[1] = plan.sel;
      header = plan.ops;
    } catch (error) { setStatus(error.message); return; }
  }
  snapshot();
  commitPaletteOps(header);
  const id = editAndRemap(() => appendOps(state.doc, ops, state.page));
  state.selected = [id];
  state.draft = null;
  state.points = [];
  // Insert adds one object. Tools picked directly from the rail stay armed.
  const oneShot = state.insertOnce;
  state.insertOnce = false;
  if (oneShot) { snapshotToolStyle(); state.tool = "select"; markTool(); }
  updateGuide();
  const result = refresh("Edited.");
  if (oneShot) showPopover(id);
  return result;
}


// ---- Insert actions that are not a canvas tool ------------------------------
async function insertAction(kind) {
  if (!admitted) return;
  if (!state.editing && !await enterDesigner()) return;
  if (kind === "schematic") {
    showLibrary("parts");
    $("circuit-tools").open = true;
    $("circuit-new").click();
    chooseTool("part");
  } else if (kind === "cw") {
    player.reset();
    openAudioPicker();
  } else if (kind === "page") addPage();
  else if (kind === "animate") startAnimate();
}
function addPage() {
  const pages = drawingPages(state.doc);
  const used = new Set([0, ...state.doc.chunks.filter(c => c.type === "G").map(c => c.page)]);
  let id = 1;
  while (used.has(id)) id++;
  snapshot();
  const { w, h } = pageSize(state.doc);
  void pages; void w; void h;
  state.doc.chunks.push({ type: "G", page: id, title: `Page ${used.size + 1}`, cmode: 0, ops: [] }, { type: "D", pass: 0, cmode: 0, ops: [] });
  state.dirty = true;
  refresh(`Page ${used.size + 1} added.`);
  showPage(id);
  setStatus(`Page ${used.size + 1} added.`);
}
let openAudioPicker;
function insertAudio(ops, button, title) {
  if (!state.editing || !state.doc || !admitted) return;
  const index = state.doc.chunks.filter(c => c.type === "u").length;
  snapshot();
  appendClip(state.doc, ops);
  if (button) {
    const { w } = pageSize(state.doc);
    const label = `▶ ${ops[0][5].slice(0, 14)}`;
    const id = editAndRemap(() => appendOps(state.doc, objectOps(Math.round(w - 90), 30, 0, [
      ["STROKE", 1], ["FILL", 4], ["WIDTH", 1], ["RECT", [-70, -14], 140, 28],
      ["TSIZE", 12], ["TCOLOR", 1], ["TALIGN", 5], ["TEXT", [0, 0], label],
      ["LINK", [-70, -14], 140, 28, 2, String(index)],
    ]), state.page));
    state.doc.caps |= 256;
    state.selected = [id];
  }
  refresh(`Added ${title} to the card’s audio.`);
}
function bindNewToolOptions() {
  const polySync = () => {
    state.polySides = Math.max(3, Math.min(12, Number($("poly-sides").value) || 5));
    state.polyStar = $("poly-star").checked;
    state.polyInner = Math.max(0.1, Math.min(0.9, (Number($("poly-inner").value) || 45) / 100));
    const id = state.selected.length === 1 && objectKinds(state.selected[0]).includes("polygon") ? state.selected[0] : null;
    if (!id) return;
    snapshot();
    editAndRemap(() => {
      const slice = resolve(state.doc, id);
      const [a, b] = span(slice.list, slice.index);
      const poly = slice.list.slice(a, b).find(op => op[0] === "POLYGON");
      if (!poly) return false;
      const far = poly[1].reduce((m, q) => Math.max(m, Math.hypot(q[0], q[1])), 4);
      const first = poly[1][0] || [far, 0];
      poly[1] = polygonPoints([0, 0], [Math.cos(Math.atan2(first[1], first[0])) * far, Math.sin(Math.atan2(first[1], first[0])) * far]);
      return true;
    });
    state.dirty = true;
    refresh("Edited.");
  };
  for (const id of ["poly-sides", "poly-star", "poly-inner"]) $(id).addEventListener("change", polySync);
  const linkSync = () => {
    const id = state.selected.length === 1 && objectKinds(state.selected[0]).includes("link") ? state.selected[0] : null;
    if (!id) return;
    snapshot();
    editAndRemap(() => {
      const hit = resolve(state.doc, id);
      const [a, b] = span(hit.list, hit.index);
      const link = hit.list.slice(a, b).find(op => op[0] === "LINK");
      if (!link) return false;
      link[4] = Number($("link-action").value) || 0;
      link[5] = $("link-target").value.trim() || link[5];
      return true;
    });
    state.dirty = true;
    refresh("Link updated.");
  };
  $("link-action").addEventListener("change", linkSync);
  $("link-target").addEventListener("change", linkSync);
  $("link-target").addEventListener("keydown", ev => ev.stopPropagation());
}
// The Label box follows the selected object's text and edits it; it never leaks into the next tool.
function updateLabel(id, held, value) {
  if (!reflowText(state.doc, id, { value })) held[0][held[1]] = value;
  return true;
}
function labelHolder(slice) {
  const flow = textFlow(slice);
  if (flow?.width) return [["TEXT", [flow.x, flow.y], flow.source], 2];
  for (const op of slice) {
    if (op[0] === "TEXT" && typeof op[2] === "string") return [op, 2];
    if (op[0] === "TEXTPATH" && typeof op[3] === "string") return [op, 3];
    if (op[0] === "QR" && typeof op[4] === "string") return [op, 4];
    if (op[0] === "GEOMARK" && typeof op[4] === "string") return [op, 4];
  }
  return null;
}
function selectedLabelHolder() {
  const one = state.selected.length === 1 ? resolve(state.doc, state.selected[0]) : null;
  if (!one?.op) return null;
  const [a, b] = one.op[0] === "PUSH" ? span(one.list, one.index) : [one.index, one.index + 1];
  return labelHolder(one.list.slice(a, b));
}
function restoreToolLabel() {
  if (!state.labelFromSel) return;
  state.labelFromSel = false;
  $("label").readOnly = false;
  $("label").removeAttribute("title");
  const tool = state.labelTool || "text";
  $("label").value = state.labelByTool?.[tool] ?? LABEL_DEFAULTS[tool] ?? "";
}
function syncLabelFromSelection(slice) {
  const input = $("label");
  if (!input || document.activeElement === input) return;
  const held = state.tool === "select" && slice ? labelHolder(slice) : null;
  if (held) {
    input.value = held[0][held[1]];
    state.labelFromSel = true;
    input.readOnly = held[0][0] === "TEXT" && state.doc.chunks.some(c => formRevision(c) === 3);
    if (input.readOnly) input.title = "Reopen in Custom forms to change answers.";
    else input.removeAttribute("title");
  } else restoreToolLabel();
}
function bindLabelEdit() {
  // Live edit of the selected object's text; a blur or a selection change commits at once,
  // always to the object the typing started on.
  let timer = 0, pending = null;
  const flush = () => {
    clearTimeout(timer);
    const job = pending;
    pending = null;
    if (!job || !job.text.trim()) return;
    const saved = state.selected;
    state.selected = [job.id];
    try {
      // Bare (ungrouped) text commands are edited too, not only grouped objects.
      const find = () => {
        const hit = resolve(state.doc, job.id);
        if (!hit?.op) return null;
        const [a, b] = hit.op[0] === "PUSH" ? span(hit.list, hit.index) : [hit.index, hit.index + 1];
        return labelHolder(hit.list.slice(a, b));
      };
      const now = find();
      if (now && now[0][now[1]] !== job.text) {
        snapshot();
        editAndRemap(() => updateLabel(job.id, find(), job.text));
        state.dirty = true;
        refresh("Text updated.");
      }
    } finally {
      // Text edits keep command positions, so the earlier selection ids stay valid.
      if (!(saved.length === 1 && saved[0] === job.id)) { state.selected = saved; renderProps(); drawOverlay(); }
    }
  };
  $("label").addEventListener("input", () => {
    // Edits the selected object (including the one a placement tool just placed) when it holds text.
    if (state.selected.length !== 1 || !selectedLabelHolder()) return;
    pending = { id: state.selected[0], text: $("label").value };
    clearTimeout(timer);
    timer = setTimeout(flush, 350);
  });
  $("label").addEventListener("blur", flush);
  $("label").addEventListener("change", flush);
  $("label").addEventListener("keydown", ev => { if (ev.key === "Enter") flush(); });
}
function syncNewToolOptions() {
  {
    const one = state.selected.length === 1 ? resolve(state.doc, state.selected[0]) : null;
    let slice = null;
    if (one?.op) { const [a, b] = one.op[0] === "PUSH" ? span(one.list, one.index) : [one.index, one.index + 1]; slice = one.list.slice(a, b); }
    syncLabelFromSelection(slice);
  }
  const id = state.selected.length === 1 ? state.selected[0] : null;
  if (!id && $("obj-opacity")) {
    if (document.activeElement?.id !== "obj-opacity") $("obj-opacity").value = String(state.opacity ?? 100);
    if (document.activeElement?.id !== "rect-corner") $("rect-corner").value = String(state.rectCorner ?? 0);
  }
  if (!id || !$("link-action")) return;
  const hit = resolve(state.doc, id);
  if (!hit?.op) return;
  const [a, b] = hit.op[0] === "PUSH" ? span(hit.list, hit.index) : [hit.index, hit.index + 1];
  const slice = hit.list.slice(a, b);
  const link = slice.find(op => op[0] === "LINK");
  if (link) { $("link-action").value = String(link[4] || 0); $("link-target").value = link[5] || ""; }
  syncDrawSettings(slice);
  const poly = slice.find(op => op[0] === "POLYGON");
  if (poly && document.activeElement?.id !== "poly-sides") {
    const n = poly[1].length;
    const r = poly[1].map(q => Math.hypot(q[0], q[1]));
    const star = n >= 6 && n % 2 === 0 && Math.abs(r[1] - r[0]) > 1;
    $("poly-star").checked = star;
    $("poly-sides").value = String(star ? n / 2 : n);
  }
}

// ---- Animation timeline: keys on a track, scrub, play, easing, loop ---------
const ANIM_REST = { 0: 0, 1: 0, 2: 0, 3: 256, 4: 255, 5: 1 };
state.anim = { record: false, playing: false, open: false, dragKey: null, raf: 0 };
function animChunk(doc = state.doc, create = false) {
  let chunk = doc.chunks.find(c => c.type === "A");
  if (!chunk && create) { chunk = { type: "A", cmode: 0, ops: [] }; doc.chunks.push(chunk); }
  return chunk;
}
function timelineOp(doc = state.doc, create = false) {
  const chunk = animChunk(doc, create);
  if (!chunk) return null;
  let op = chunk.ops.find(o => o[0] === "TIMELINE");
  if (!op && create) { op = ["TIMELINE", 300, 25, 1]; chunk.ops.unshift(op); }
  return op;
}
function tracksOf(oid, doc = state.doc) {
  return (animChunk(doc)?.ops || []).filter(o => o[0] === "TRACK" && o[1] === oid && o[4]?.length);
}
function objIdIn(id, doc = state.doc) {
  const hit = resolve(doc, id);
  if (!hit?.op) return null;
  if (hit.op[0] !== "PUSH") return null;
  const [a, b] = span(hit.list, hit.index);
  let depth = 0;
  for (let i = a + 1; i < b - 1; i++) {
    const op = hit.list[i];
    if (op[0] === "PUSH") depth++; else if (op[0] === "POP") depth--;
    else if (!depth && op[0] === "OBJ") return op[1];
  }
  return null;
}
function nextObjId(doc = state.doc) {
  let max = 0;
  const walk = ops => { for (const op of ops || []) { if (op[0] === "OBJ") max = Math.max(max, op[1]); const body = Array.isArray(op.at?.(-1)) && op[0] === "SYMDEF" ? op.at(-1) : null; if (body) walk(body); } };
  for (const c of doc.chunks) walk(c.ops);
  for (const o of animChunk(doc)?.ops || []) if (o[0] === "TRACK") max = Math.max(max, o[1]);
  return max + 1;
}
// Wrap the object's drawing in OBJ … OBJ_END (pivot at its own origin) once.
function ensureObj(id) {
  const have = objIdIn(id);
  if (have != null) return have;
  const hit = resolve(state.doc, id);
  if (!hit?.op || hit.list !== hit.chunk.ops) return null;
  const oid = nextObjId();
  if (hit.op[0] !== "PUSH") {
    const box = boxes(state.doc).get(id);
    const piv = box ? [Math.round(box.x + box.w / 2), Math.round(box.y + box.h / 2)] : [0, 0];
    hit.list.splice(hit.index, 1, ["PUSH"], ["OBJ", oid, piv], hit.op, ["OBJ_END"], ["POP"]);
    return oid;
  }
  const [a, b] = span(hit.list, hit.index);
  let at = a + 1;
  while (at < b - 1 && ["TRANSLATE", "ROTATE", "SCALE"].includes(hit.list[at][0])) at++;
  hit.list.splice(b - 1, 0, ["OBJ_END"]);
  hit.list.splice(at, 0, ["OBJ", oid, [0, 0]]);
  return oid;
}
function sampleProp(oid, prop, tick) {
  const tr = tracksOf(oid).find(o => o[2] === prop);
  return tr ? sampleTrack(tr, tick) : ANIM_REST[prop] ?? 0;
}
function setKey(oid, prop, tick, value) {
  const chunk = animChunk(state.doc, true);
  timelineOp(state.doc, true);
  tick = Math.max(0, Math.round(tick));
  value = Math.round(value);
  let tr = chunk.ops.find(o => o[0] === "TRACK" && o[1] === oid && o[2] === prop);
  if (!tr) {
    const ease = prop === 5 ? 1 : state.anim.ease ?? 2;
    tr = ["TRACK", oid, prop, ease, tick > 0 ? [[0, ANIM_REST[prop] ?? 0]] : []];
    chunk.ops.push(tr);
  }
  const keys = tr[4];
  const same = keys.findIndex(k => Math.abs(k[0] - tick) < 1);
  if (same >= 0) keys[same][1] = value; else keys.push([tick, value]);
  keys.sort((x, y) => x[0] - y[0]);
  const tl = timelineOp(state.doc, true);
  if (tick > tl[1]) tl[1] = tick;
}
function animTick() { return Math.round((state.time || 0) * 100); }
function animApply(message, keepTime = true) {
  state.dirty = true;
  const time = state.time;
  refresh(message);
  renderTimeline();
  if (keepTime) seek(time || 0);
}
function startAnimate() {
  if (!state.doc) return;
  snapshot();
  timelineOp(state.doc, true);
  let msg = "Animation on. Select an object, move the playhead, then drag the object.";
  if (state.selected.length === 1) {
    editAndRemap(() => { const oid = ensureObj(state.selected[0]); if (oid != null) { setKey(oid, 0, 0, 0); setKey(oid, 1, 0, 0); } return true; });
    msg = "Animation on. Move the playhead, then drag, rotate or resize the object to add keys.";
  }
  state.anim.open = true;
  state.anim.record = true;
  animApply(msg);
}
// A move, rotate or resize while recording becomes keys at the playhead.
function recordDrag(drag) {
  // Capture the same drawing-space delta used for the live move. Wrapping
  // bare objects or paths can change their indices during a drag.
  let [dx, dy] = drag.delta || [0, 0];
  let drot = 0, ratio = 1;
  if (drag.kind !== "move") {
    const read = doc => {
      const hit = resolve(doc, drag.id);
      if (!hit?.op) return null;
      const [a, b] = span(hit.list, hit.index);
      const ops = hit.list.slice(a, b);
      const tr = ops.find(o => o[0] === "TRANSLATE"), ro = ops.find(o => o[0] === "ROTATE");
      return { tx: tr ? tr[1] : 0, ty: tr ? tr[2] : 0, rot: ro ? ro[1] : 0, box: boxes(doc).get(drag.id) };
    };
    const before = read(drag.before), after = read(state.doc);
    if (!before || !after) return false;
    dx = after.tx - before.tx;
    dy = after.ty - before.ty;
    drot = after.rot - before.rot;
    if (drag.kind === "resize" && before.box?.w && after.box) ratio = after.box.w / before.box.w;
  }
  // Insert OBJ wrappers back to front so earlier insertions cannot shift
  // another selected object's address before we read it.
  const ids = (drag.group || [drag.id]).slice().sort((a, b) =>
    resolve(drag.before, b).index - resolve(drag.before, a).index);
  state.doc = clone(drag.before);
  snapshot(drag.before);
  const tick = animTick();
  editAndRemap(() => {
    for (const id of ids) {
      const oid = ensureObj(id);
      if (oid == null) continue;
      if (dx || dy) { setKey(oid, 0, tick, sampleProp(oid, 0, tick) + dx); setKey(oid, 1, tick, sampleProp(oid, 1, tick) + dy); }
      if (drot) setKey(oid, 2, tick, sampleProp(oid, 2, tick) + drot);
      if (ratio !== 1) setKey(oid, 3, tick, sampleProp(oid, 3, tick) * ratio);
    }
    return true;
  });
  animApply(`Key at ${(tick / 100).toFixed(2)} s.`);
  return true;
}
function animatedObjects() {
  const out = [];
  for (const node of layerNodes()) {
    const oid = objIdIn(node.id);
    if (oid != null && tracksOf(oid).length) out.push({ oid, id: node.id, name: layerName(node) });
  }
  return out;
}
function renderTimeline() {
  const bar = $("timeline");
  if (!bar) return;
  const tl = state.doc && timelineOp();
  const show = !!state.doc && state.editing && state.anim.open;
  bar.hidden = !show;
  if (!show) return;
  const dur = Math.max(10, tl?.[1] || 300);
  $("tl-duration").value = (dur / 100).toFixed(1);
  $("tl-loop").checked = !!(tl?.[3]);
  $("tl-record").setAttribute("aria-pressed", String(state.anim.record));
  $("tl-play").textContent = state.anim.playing ? "❚❚" : "▶";
  $("tl-play").title = state.anim.playing ? "Pause" : "Play";
  $("tl-time").textContent = `${(state.time || 0).toFixed(2)} s`;
  const rows = $("tl-rows");
  const objs = animatedObjects();
  const selOid = state.selected.length === 1 ? objIdIn(state.selected[0]) : null;
  const selId = state.selected[0];
  rows.replaceChildren(...objs.map(obj => {
    const row = document.createElement("div");
    row.className = "tl-row";
    row.dataset.oid = obj.oid;
    row.classList.toggle("on", obj.id === selId);
    const name = document.createElement("button");
    name.type = "button"; name.className = "tl-name"; name.textContent = obj.name; name.title = obj.name;
    name.onclick = () => selectOnly(obj.id);
    const lane = document.createElement("div");
    lane.className = "tl-lane";
    const ticks = [...new Set(tracksOf(obj.oid).flatMap(tr => tr[4].map(k => k[0])))].sort((x, y) => x - y);
    for (const tick of ticks) {
      const d = document.createElement("button");
      d.type = "button"; d.className = "tl-key"; d.dataset.tick = tick;
      d.style.left = `${(tick / dur) * 100}%`;
      d.title = `${(tick / 100).toFixed(2)} s`;
      d.setAttribute("aria-label", `Key at ${(tick / 100).toFixed(2)} s`);
      d.addEventListener("pointerdown", ev => keyDragStart(ev, obj, tick, lane, dur));
      d.addEventListener("contextmenu", ev => { ev.preventDefault(); keyMenu(ev, obj, tick); });
      lane.append(d);
    }
    row.append(name, lane);
    return row;
  }));
  const head = $("tl-head");
  head.style.left = `${Math.min(100, ((state.time || 0) * 100 / dur) * 100)}%`;
  const ease = selOid != null ? tracksOf(selOid)[0]?.[3] : null;
  $("tl-ease").value = String(ease == null ? state.anim.ease ?? 2 : ease & 127);
  $("tl-cycle").checked = ease != null && !!(ease & 128);
  const opacity = selOid != null ? sampleProp(selOid, 4, animTick()) : 255;
  if (document.activeElement !== $("tl-opacity")) $("tl-opacity").value = String(Math.round(opacity / 2.55));
  $("tl-visible").checked = selOid != null ? sampleProp(selOid, 5, animTick()) >= 0.5 : true;
  for (const id of ["tl-ease", "tl-cycle", "tl-opacity", "tl-visible", "tl-key", "tl-delete"]) $(id).disabled = state.selected.length !== 1;
}
function scrubAt(ev) {
  const ruler = $("tl-ruler").getBoundingClientRect();
  const dur = Math.max(10, timelineOp()?.[1] || 300);
  const u = Math.max(0, Math.min(1, (ev.clientX - ruler.left) / ruler.width));
  const tick = Math.round(u * dur / 5) * 5;
  stopAnim();
  seek(tick / 100);
  renderTimeline();
}
function keyDragStart(ev, obj, tick, lane, dur) {
  if (ev.button !== 0) return;
  ev.preventDefault(); ev.stopPropagation();
  const rect = lane.getBoundingClientRect();
  const before = clone(state.doc);
  let moved = false, to = tick;
  const move = e => {
    const u = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    to = Math.round(u * dur / 5) * 5;
    if (to === tick && !moved) return;
    moved = true;
    ev.target.style.left = `${(to / dur) * 100}%`;
    ev.target.title = `${(to / 100).toFixed(2)} s`;
  };
  const up = () => {
    removeEventListener("pointermove", move); removeEventListener("pointerup", up);
    if (!moved) { selectOnly(obj.id); seek(tick / 100); renderTimeline(); return; }
    snapshot(before);
    for (const tr of tracksOf(obj.oid)) {
      const k = tr[4].find(x => x[0] === tick);
      if (!k) continue;
      tr[4] = tr[4].filter(x => x === k || Math.abs(x[0] - to) >= 1);
      k[0] = to;
      tr[4].sort((x, y) => x[0] - y[0]);
    }
    const tl = timelineOp(state.doc, true);
    if (to > tl[1]) tl[1] = to;
    animApply(`Key moved to ${(to / 100).toFixed(2)} s.`);
  };
  addEventListener("pointermove", move); addEventListener("pointerup", up);
}
function keyMenu(ev, obj, tick) {
  const menu = $("context-menu");
  const item = (label, run) => { const b = document.createElement("button"); b.type = "button"; b.role = "menuitem"; b.textContent = label; b.onclick = () => { closeContextMenu(); run(); }; return b; };
  menu.replaceChildren(
    item("Go to this key", () => { selectOnly(obj.id); seek(tick / 100); renderTimeline(); }),
    item("Delete key", () => deleteKeys(obj.oid, tick)),
  );
  menu.hidden = false;
  const m = menu.getBoundingClientRect();
  menu.style.left = `${Math.min(ev.clientX, innerWidth - m.width - 6)}px`;
  menu.style.top = `${Math.max(6, Math.min(ev.clientY, innerHeight - m.height - 6))}px`;
}
function deleteKeys(oid, tick) {
  snapshot();
  const chunk = animChunk();
  for (const tr of tracksOf(oid)) tr[4] = tr[4].filter(k => k[0] !== tick);
  chunk.ops = chunk.ops.filter(o => o[0] !== "TRACK" || o[4].length);
  animApply(`Key at ${(tick / 100).toFixed(2)} s deleted.`);
}
function stopAnim() {
  if (!state.anim.playing) return;
  state.anim.playing = false;
  cancelAnimationFrame(state.anim.raf);
  renderTimeline();
}
function playAnim() {
  if (state.anim.playing) { stopAnim(); return; }
  const tl = timelineOp();
  if (!tl) return;
  const dur = tl[1] / 100;
  let base = (state.time || 0) >= dur ? 0 : state.time || 0;
  const t0 = performance.now();
  state.anim.playing = true;
  const step = now => {
    if (!state.anim.playing) return;
    let t = base + (now - t0) / 1000;
    if (t >= dur) {
      if ($("tl-loop").checked) t %= dur || 1;
      else { seek(dur); stopAnim(); return; }
    }
    seek(t);
    $("tl-time").textContent = `${t.toFixed(2)} s`;
    $("tl-head").style.left = `${(t / dur) * 100}%`;
    state.anim.raf = requestAnimationFrame(step);
  };
  renderTimeline();
  state.anim.raf = requestAnimationFrame(step);
}
function bindTimeline() {
  $("tl-play").addEventListener("click", playAnim);
  $("tl-start").addEventListener("click", () => { stopAnim(); seek(0); renderTimeline(); });
  $("tl-record").addEventListener("click", () => { state.anim.record = !state.anim.record; renderTimeline(); setStatus(state.anim.record ? "Recording: drags at the playhead add keys." : "Recording off: drags edit the object."); });
  $("tl-ruler").addEventListener("pointerdown", ev => {
    scrubAt(ev);
    const move = e => scrubAt(e);
    const up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); };
    addEventListener("pointermove", move); addEventListener("pointerup", up);
  });
  $("tl-duration").addEventListener("change", () => {
    const tl = timelineOp(); if (!tl) return;
    snapshot();
    const last = Math.max(0, ...(animChunk()?.ops || []).filter(o => o[0] === "TRACK").map(o => o[4].at(-1)?.[0] || 0));
    tl[1] = Math.max(last, Math.round((Number($("tl-duration").value) || 3) * 100), 10);
    animApply("Duration changed.");
  });
  $("tl-loop").addEventListener("change", () => { const tl = timelineOp(); if (!tl) return; snapshot(); tl[3] = $("tl-loop").checked ? 1 : 0; animApply("Loop changed."); });
  const selOid = (create = false) => {
    if (state.selected.length !== 1) return null;
    let oid = objIdIn(state.selected[0]);
    if (oid == null && create) editAndRemap(() => { oid = ensureObj(state.selected[0]); return true; });
    return oid;
  };
  $("tl-ease").addEventListener("change", () => {
    state.anim.ease = Number($("tl-ease").value);
    const oid = selOid(); if (oid == null) return;
    snapshot();
    for (const tr of tracksOf(oid)) if (tr[2] !== 5) tr[3] = (tr[3] & 128) | state.anim.ease;
    animApply("Easing changed.");
  });
  $("tl-cycle").addEventListener("change", () => {
    const oid = selOid(); if (oid == null) return;
    snapshot();
    for (const tr of tracksOf(oid)) tr[3] = $("tl-cycle").checked ? tr[3] | 128 : tr[3] & 127;
    animApply("Repeat changed.");
  });
  $("tl-key").addEventListener("click", () => {
    snapshot();
    const oid = selOid(true); if (oid == null) return;
    const tick = animTick();
    for (const prop of [0, 1, 2, 3]) setKey(oid, prop, tick, sampleProp(oid, prop, tick));
    animApply(`Key at ${(tick / 100).toFixed(2)} s.`);
  });
  $("tl-delete").addEventListener("click", () => {
    const oid = selOid(); if (oid == null) return;
    deleteKeys(oid, animTick());
  });
  $("tl-opacity").addEventListener("change", () => {
    snapshot();
    const oid = selOid(true); if (oid == null) return;
    setKey(oid, 4, animTick(), Math.max(0, Math.min(100, Number($("tl-opacity").value) || 0)) * 2.55);
    animApply("Opacity key added.");
  });
  $("tl-visible").addEventListener("change", () => {
    snapshot();
    const oid = selOid(true); if (oid == null) return;
    setKey(oid, 5, animTick(), $("tl-visible").checked ? 1 : 0);
    animApply($("tl-visible").checked ? "Shown from here." : "Hidden from here.");
  });
  $("tl-close").addEventListener("click", () => { state.anim.open = false; state.anim.record = false; stopAnim(); renderTimeline(); });
  for (const id of ["tl-duration", "tl-opacity"]) $(id).addEventListener("keydown", ev => ev.stopPropagation());
}

// ---- Charts: type, grid, title and a data grid ------------------------------
const DS_KEY = { TITLE: 1, XLABEL: 3, YLABEL: 5, X0: 6, DX: 8, YEXP: 10 };
function recordsChunk(create = false) {
  let rec = state.doc.chunks.find(c => c.type === "r");
  if (!rec && create) { rec = { type: "r", ops: [], cmode: 0 }; state.doc.chunks.push(rec); }
  return rec;
}
function datasetOp(id) {
  return recordsChunk()?.ops.find(op => op[0] === "DATASET" && op[1] === id) || null;
}
function placeChart(a, b) {
  let x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  let w = Math.round(Math.abs(b[0] - a[0])), h = Math.round(Math.abs(b[1] - a[1]));
  if (w < 40 || h < 30) { w = 180; h = 110; x -= 90; y -= 55; }
  const rec = recordsChunk(true);
  const used = new Set(rec.ops.filter(op => op[0] === "DATASET").map(op => op[1]));
  let id = 1; while (used.has(id)) id++;
  rec.ops.push(["DATASET", id, [[DS_KEY.TITLE, "Signal"], [DS_KEY.YEXP, 0]], [["S1", [3, 5, 4, 6, 5]]]]);
  const style = (state.chartStyle ?? 0) | (state.chartGrid === false ? 0 : 16);
  finishDraw(objectOps(Math.round(x + w / 2), Math.round(y + h / 2), 0, [["CHART", [-Math.trunc(w / 2), -Math.trunc(h / 2)], w, h, id, style]]));
}
function selectedChart() {
  if (state.selected.length !== 1) return null;
  const hit = resolve(state.doc, state.selected[0]);
  if (!hit?.op) return null;
  const [a, b] = hit.op[0] === "PUSH" ? span(hit.list, hit.index) : [hit.index, hit.index + 1];
  const chart = hit.list.slice(a, b).find(op => op[0] === "CHART");
  return chart ? { chart, ds: datasetOp(chart[4]) } : null;
}
function dsTable(ds) {
  const exp = (ds?.[2] || []).find(k => k[0] === DS_KEY.YEXP)?.[1] || 0;
  const series = (ds?.[3] || []).map(([name, vals]) => ({ name, vals: vals.map(v => exp < 0 ? v / 10 ** -exp : v * 10 ** exp) }));
  const label = key => ds?.[2]?.find(k => k[0] === key)?.[1] || "";
  return { series, title: label(DS_KEY.TITLE), x: label(DS_KEY.XLABEL), y: label(DS_KEY.YLABEL) };
}
function setChartAttribute(ds, key, value) {
  ds[2] = ds[2].filter(k => k[0] !== key);
  if (value !== "") ds[2].push([key, value]);
  ds[2].sort((a, b) => a[0] - b[0]);
}
function writeDataset(ds, { series }) {
  const { columns, exponent } = scaledSeries(series);
  setChartAttribute(ds, DS_KEY.YEXP, exponent);
  ds[3] = columns;
}
function editChart(fn, message = "Chart updated.") {
  const sel = selectedChart();
  if (!sel || state.viewOnly) return;
  snapshot();
  editAndRemap(() => {
    const cur = selectedChart();
    if (!cur.ds) { const rec = recordsChunk(true); cur.ds = ["DATASET", cur.chart[4], [[DS_KEY.YEXP, 0]], [["S1", [0]]]]; rec.ops.push(cur.ds); }
    fn(cur.chart, cur.ds);
    return true;
  });
  state.dirty = true;
  refresh(message);
  syncChartSection();
}
function syncChartSection() {
  const sec = $("chart-section");
  if (!sec) return;
  const sel = selectedChart();
  const style = sel ? sel.chart[5] : (state.chartStyle ?? 0) | (state.chartGrid === false ? 0 : 16);
  for (const b of sec.querySelectorAll("[data-chart-style]")) b.setAttribute("aria-pressed", String((style & 15) === Number(b.dataset.chartStyle)));
  $("chart-grid").checked = !!(style & 16);
  sec.classList.toggle("has-chart", !!sel);
  if (sel && document.activeElement !== $("chart-title")) $("chart-title").value = dsTable(sel.ds).title;
  if (!$("chart-data").hidden) renderChartData();
}
// Preview settings belong to this chart in this live dataset only. Neither
// object identity survives reopening a file or restoring a history snapshot.
const barDrafts = new WeakMap();
function renderChartData() {
  const sel = selectedChart();
  const box = $("chart-data");
  if (!sel) { box.hidden = true; return; }
  const table = dsTable(sel.ds);
  const n = Math.max(1, ...table.series.map(s => s.vals.length));
  const grid = $("chart-grid-table");
  for (const axis of ["x", "y"]) {
    const input = $("chart-" + axis);
    if (document.activeElement !== input) input.value = table[axis];
  }
  $("chart-add-series").disabled = table.series.length >= MAX_SERIES;
  $("chart-add-row").disabled = n >= MAX_POINTS;
  const bars = (sel.chart[5] & 15) === 1;
  const resume = bars && barDrafts.get(sel.ds)?.has(sel.chart);
  $("chart-style-bars").hidden = !bars;
  $("chart-style-bars").textContent = resume ? "Resume bar preview…" : "Style bars…";
  $("chart-forget-bars").hidden = !resume;
  $("chart-convert").hidden = !!resume;
  // Keep the inputs when only values change so the next click lands in its
  // intended cell. Assign names as text, including quoted CSV headers.
  const shape = `${table.series.length}x${n}`;
  if (grid.dataset.shape !== shape) {
    grid.replaceChildren();
    const head = grid.createTHead().insertRow();
    head.append(document.createElement("th"));
    const body = grid.createTBody();
    for (let r = 0; r < n; r++) {
      const row = body.insertRow();
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = r + 1;
      row.append(th);
    }
    for (let i = 0; i < table.series.length; i++) {
      const th = document.createElement("th");
      th.scope = "col";
      const name = document.createElement("input");
      name.dataset.series = i;
      name.setAttribute("aria-label", `Series ${i + 1} name`);
      th.append(name);
      head.append(th);
      for (let r = 0; r < n; r++) {
        const input = document.createElement("input");
        input.inputMode = "decimal";
        input.dataset.r = r;
        input.dataset.s = i;
        body.rows[r].insertCell().append(input);
      }
    }
    grid.dataset.shape = shape;
  }
  grid.tHead.rows[0].cells[0].textContent = table.x || "Point";
  for (const input of grid.querySelectorAll("input")) {
    if (document.activeElement === input) continue;
    if (input.dataset.series != null) input.value = table.series[+input.dataset.series].name;
    else {
      const s = table.series[+input.dataset.s], r = +input.dataset.r;
      input.value = s.vals[r] ?? "";
      input.setAttribute("aria-label", `${s.name}, ${table.x || "point"} ${r + 1}, ${table.y || "value"}`);
    }
  }
  positionChartData();
}
function positionChartData() {
  const box = $("chart-data");
  if (box.hidden) return;
  const left = $("chart-data-btn").getBoundingClientRect().left;
  box.style.left = Math.max(4, Math.min(left, innerWidth - box.offsetWidth - 8)) + "px";
}
function chartTarget() {
  const sel = selectedChart(), id = state.selected[0];
  if (!sel?.ds || state.viewOnly || isLocked(id)) throw Error("Select an editable chart with data first.");
  const hit = resolve(state.doc, id);
  const [a, b] = span(hit.list, hit.index);
  const at = hit.list.indexOf(sel.chart, a);
  const prefix = hit.list.slice(a + 1, at);
  // Split a standalone chart into layers, copying its local placement onto
  // each piece. Refuse to split through animation or a surrounding group.
  if (id.includes(".b") || (hit.op !== sel.chart && (at !== b - 2 ||
      prefix.some(op => !["TRANSLATE", "ROTATE", "SCALE", "MATRIX"].includes(op[0]))))) {
    throw Error("Select a standalone chart to convert it.");
  }
  return { ...sel, id, hit, a, b, prefix };
}
function convertChart(target, pieces, colours) {
  const { id, hit, a, b, prefix } = target;
  if (chartTarget().chart !== target.chart) throw Error("The chart changed. Reopen the chart data.");
  if (colours.length && !paletteHost(state.doc)) throw Error("This card cannot store the series colours.");
  const ops = pieces.flatMap(piece => [["PUSH"], ...clone(prefix), ...piece, ["POP"]]);
  // Check the complete replacement, including palette and frame limits,
  // before recording an edit or changing the user's document.
  const draft = clone(state.doc);
  if (colours.length) (paletteHost(draft).ops ||= []).push(...colours);
  resolve(draft, id).list.splice(a, b - a, ...ops);
  state.session.preview(draft);
  snapshot();
  editAndRemap(() => {
    commitPaletteOps(colours);
    hit.list.splice(a, b - a, ...ops);
    return true;
  });
  $("chart-data").hidden = true;
  chooseTool("select");
  refresh("Converted chart to editable shapes. The dataset is still available.");
}
function styleBars() {
  const target = chartTarget();
  const { chart, ds } = target, table = dsTable(ds);
  const header = paletteHost(state.doc);
  const paper = definedSlots({ canvas: header }).get(header?.bg - 1);
  const dark = !!paper && paper.r * 0.299 + paper.g * 0.587 + paper.b * 0.114 < 128;
  const widths = new Map();
  const measure = (text, size) => {
    const key = size + "/" + text;
    if (!widths.has(key)) {
      const ink = state.measureInk([...barTextStyle(size), ["TEXT", [0, 0], text]], chart);
      if (widths.size >= 512) widths.clear();
      widths.set(key, ink?.w ?? text.length * size);
    }
    return widths.get(key);
  };
  function plan(options) {
    const palette = planPaints(state.doc);
    const pieces = barPieces(chart, table, { ...options, dark }, palette.solid, measure);
    return { pieces, colours: palette.ops() };
  }
  openBarDialog({
    table, grid: !!(chart[5] & 16), draft: barDrafts.get(ds)?.get(chart),
    keep(options) {
      if (!barDrafts.has(ds)) barDrafts.set(ds, new WeakMap());
      barDrafts.get(ds).set(chart, options);
      renderChartData();
    },
    preview(options) {
      const doc = barCard(chart, table, { ...options, dark }, paper, measure);
      const bytes = state.api.encode(JSON.stringify(doc));
      return { svg: state.api.svg(bytes), bytes };
    },
    async download(bytes) {
      if (state.session.signed && !await confirmUnsignedEdit()) return;
      if (chartTarget().chart !== target.chart) throw Error("The chart changed. Reopen the chart data.");
      await writeFileBytes("bar-chart.sbrd", bytes);
    },
    apply(options) {
      const { pieces, colours } = plan(options);
      convertChart(target, pieces, colours);
    },
  });
}
function bindChartSection() {
  const sec = $("chart-section");
  for (const b of sec.querySelectorAll("[data-chart-style]")) b.addEventListener("click", () => {
    const v = Number(b.dataset.chartStyle);
    if (selectedChart()) editChart(chart => { chart[5] = (chart[5] & 16) | v; });
    else { state.chartStyle = v; syncChartSection(); if (state.tool !== "chart") chooseTool("chart"); }
  });
  $("chart-grid").addEventListener("change", () => {
    const on = $("chart-grid").checked;
    if (selectedChart()) editChart(chart => { chart[5] = (chart[5] & 15) | (on ? 16 : 0); });
    else state.chartGrid = on;
  });
  const box = $("chart-data"), grid = $("chart-grid-table"), paste = $("chart-paste");
  const error = message => {
    $("chart-error").textContent = message;
    $("chart-error").hidden = !message;
  };
  for (const [id, key] of [["chart-title", DS_KEY.TITLE], ["chart-x", DS_KEY.XLABEL], ["chart-y", DS_KEY.YLABEL]]) {
    $(id).addEventListener("change", () => editChart((c, ds) => setChartAttribute(ds, key, $(id).value.trim())));
    $(id).addEventListener("keydown", ev => ev.stopPropagation());
  }
  window.addEventListener("resize", positionChartData);
  $("chart-data-btn").addEventListener("click", () => {
    box.hidden = !box.hidden;
    error("");
    if (!box.hidden) renderChartData();
  });
  $("chart-data-close").addEventListener("click", () => { $("chart-data-btn").focus(); box.hidden = true; });
  box.addEventListener("keydown", ev => {
    ev.stopPropagation();
    if (ev.key === "Escape") { $("chart-data-btn").focus(); box.hidden = true; }
  });
  $("chart-convert").addEventListener("click", () => {
    try {
      const target = chartTarget(), palette = planPaints(state.doc);
      const pieces = chartPieces(target.chart, dsTable(target.ds), palette.solid);
      convertChart(target, pieces, palette.ops());
    } catch (err) { error(err.message); }
  });
  $("chart-forget-bars").addEventListener("click", () => {
    const sel = selectedChart();
    if (sel) barDrafts.get(sel.ds)?.delete(sel.chart);
    renderChartData();
    $("chart-style-bars").focus();
  });
  $("chart-style-bars").addEventListener("click", () => {
    try { error(""); styleBars(); } catch (err) { error(err.message); }
  });
  // Pasting in the dedicated field replaces all series in one undo step.
  // A plain paste into one grid cell only edits that cell.
  function importTable(text) {
    try {
      const series = parseChartTable(text);
      const { columns, exponent } = scaledSeries(series);
      error("");
      paste.value = "";
      editChart((c, ds) => {
        setChartAttribute(ds, DS_KEY.YEXP, exponent);
        ds[3] = columns;
        barDrafts.delete(ds); // Point labels cannot follow a replacement table.
      }, "Chart data pasted.");
    } catch (err) { error(err.message); }
  }
  paste.addEventListener("paste", ev => {
    ev.preventDefault();
    importTable(ev.clipboardData.getData("text/plain"));
  });
  paste.addEventListener("change", () => { if (paste.value.trim()) importTable(paste.value); });
  function updateCell(ds, input) {
    const { series, s, r } = input.dataset;
    if (series != null) {
      ds[3][+series][0] = input.value.trim() || `S${+series + 1}`;
      return;
    }
    const value = chartNumber(input.value);
    if (value == null) throw Error("Enter a number. The last value is unchanged.");
    const table = dsTable(ds), vals = table.series[+s].vals;
    while (vals.length <= +r) vals.push(0);
    vals[+r] = value;
    writeDataset(ds, table);
  }
  grid.addEventListener("input", ev => {
    // Preview a draft while typing. Commit once on change, preserving undo.
    const sel = selectedChart();
    if (!sel?.ds || state.viewOnly || state.session.signed) return;
    try {
      const draft = previewDoc();
      const data = draft.chunks.find(c => c.type === "r").ops.find(o => o[0] === "DATASET" && o[1] === sel.ds[1]);
      updateCell(data, ev.target);
      paintFrame(receiver(state.session.preview(draft), state.time || 0));
      error("");
    } catch (err) { paintFrame(state.view); error(err.message); }
  });
  grid.addEventListener("change", ev => {
    const ds = selectedChart()?.ds;
    if (!ds || state.viewOnly) return;
    try {
      const draft = clone(ds);
      updateCell(draft, ev.target);
      error("");
      editChart((c, data) => { data[2] = draft[2]; data[3] = draft[3]; });
    } catch (err) {
      error(err.message);
      paintFrame(state.view);
      renderChartData();
    }
  });
  const shape = fn => {
    const current = selectedChart()?.ds;
    if (!current) return;
    const table = dsTable(current);
    fn(table);
    try {
      const { columns, exponent } = scaledSeries(table.series);
      error("");
      editChart((c, ds) => {
        setChartAttribute(ds, DS_KEY.YEXP, exponent);
        ds[3] = columns;
        barDrafts.delete(ds); // Rows or series changed.
      });
    } catch (err) { error(err.message); }
  };
  $("chart-add-row").addEventListener("click", () => shape(tb => tb.series.forEach(s => s.vals.push(s.vals.at(-1) ?? 0))));
  $("chart-del-row").addEventListener("click", () => shape(tb => tb.series.forEach(s => { if (s.vals.length > 1) s.vals.pop(); })));
  $("chart-add-series").addEventListener("click", () => shape(tb => { const n = Math.max(1, ...tb.series.map(s => s.vals.length)); if (tb.series.length < MAX_SERIES) tb.series.push({ name: `S${tb.series.length + 1}`, vals: Array(n).fill(1) }); }));
  $("chart-del-series").addEventListener("click", () => shape(tb => { if (tb.series.length > 1) tb.series.pop(); }));
  syncChartSection();
}

// ---- Layers: one row per object, front at the top ---------------------------
const LAYER_ICON = Object.fromEntries(TOOLS.map(t => [t[0], t[5]]));
LAYER_ICON.group = "M4 4h7v7H4zM13 13h7v7h-7zM11 7.5h4.5V13";
LAYER_ICON.schematic = LAYER_ICON.wire || LAYER_ICON.part || LAYER_ICON.group;
function layerKids(node) {
  return (node.children || []).filter(n => n.kind === "group" || n.kind === "draw");
}
function layerName(node) {
  const named = state.doc.names?.[node.id];
  if (named) return named;
  if (state.schematics.groups.has(node.id)) return "Schematic";
  const slice = node.kind === "group" ? sliceOf(node.id) : [node.op];
  const draws = drawingOpsOf(slice);
  const kids = node.kind === "group" ? layerKids(node) : [];
  if (kids.length > 1 && kids.some(k => k.kind === "group")) return `Group (${kids.length})`;
  const text = draws.find(op => op[0] === "TEXT");
  const table = draws.find(op => op[0] === "TABLE");
  if (table && Array.isArray(table[2])) return `Table ${table[2][3]?.length || 0}×${table[2][1]?.length || 0}`;
  if (draws.some(op => op[0] === "MAPVIEW")) return "Map";
  if (draws.length && draws.every(op => op[0] === "GEOMARK")) return `Pin: ${draws[0][4] || ""}`.trim();
  if (draws.some(op => op[0] === "GEOPATH")) return "Map path";
  const tp = slice.find(op => op[0] === "TEXTPATH");
  if (tp) return `Text path: ${String(tp[3] || "").slice(0, 24)}`;
  if (slice.some(op => op[0] === "LINK") && draws.every(op => op[0] === "LINK")) return "Link";
  if (draws.length === 1 && draws[0][0] === "POLYGON") return "Polygon";
  if (slice.some(op => op[0] === "P_CATMULL" || op[0] === "P_CATMULL_CL") && !draws.some(op => !op[0].startsWith("P_"))) return "Curve";
  const base = friendlyName(node.id) || OP_NAMES[node.op?.[0]] || "Object";
  if (text && (base === "Text" || draws.every(op => op[0] === "TEXT"))) return `Text: ${String(textFlow(slice)?.source || text[2] || "").slice(0, 28)}`;
  if (text && !kids.some(k => k.kind === "group")) {
    const others = draws.filter(op => op[0] !== "TEXT");
    const label = String(text[2] || "").slice(0, 24);
    if (slice.some(op => op[0] === "LINK")) return `Button: ${label}`;
    if (others.length && others.every(op => op[0] === "RECT" || op[0] === "RRECT")) return `Field: ${label}`;
  }
  if (kids.length > 1 && base === "Group") return `Group (${kids.length})`;
  return base;
}
function layerKind(node) {
  if (state.schematics.groups.has(node.id)) return "schematic";
  const slice = node.kind === "group" ? sliceOf(node.id) : [node.op];
  const kinds = drawingOpsOf(slice).map(op => KIND_OF[op[0]] || (op[0]?.startsWith("P_") ? "path" : null)).filter(Boolean);
  const kids = node.kind === "group" ? layerKids(node) : [];
  if (kids.length > 1 && kids.some(k => k.kind === "group")) return "group";
  return kinds.find(k => k !== "text") || kinds[0] || "group";
}
function layerNodes() {
  const out = [];
  for (const root of state.treeRoots || []) {
    if (state.doc.chunks[root.chunk]?.type !== "D") continue;
    out.push(...layerKids(root));
  }
  return out.reverse();
}
function isLocked(id) {
  // A group operation would also modify any locked child.
  for (const locked of state.locked) {
    if (id === locked || id.startsWith(locked + ".") || locked.startsWith(id + ".")) return true;
  }
  return false;
}
function isHidden(id) {
  if (state.hiddenChunks.has(id.split(".", 1)[0])) return true;
  // A child of a hidden group is hidden even if its own eye is on.
  for (let end = id.indexOf(".b"); end !== -1; end = id.indexOf(".b", end + 2)) {
    if (state.hidden.has(id.slice(0, end))) return true;
  }
  return state.hidden.has(id);
}
function selectable(id) {
  return onPage(id) && !isHidden(id) && !isLocked(id);
}
function renderLayers() {
  const host = $("layers");
  if (!host) return;
  if (host.querySelector(".layer-rename") && !state.renameDone) return;
  state.renameDone = false;
  const rows = [];
  const add = (node, depth) => {
    const kids = node.kind === "group" ? layerKids(node) : [];
    const container = kids.length > 1 && kids.some(k => k.kind === "group") && !state.schematics.groups.has(node.id);
    const row = document.createElement("div");
    row.className = "layer-row";
    row.role = "treeitem";
    row.dataset.layer = node.id;
    row.draggable = !isLocked(node.id) && (depth === 0 || (depth === 1 && layers.length > 1));
    row.style.paddingLeft = `${4 + depth * 14}px`;
    row.setAttribute("aria-selected", String(state.selected.includes(node.id)));
    const hidden = state.hidden.has(node.id), locked = state.locked.has(node.id);
    row.classList.toggle("is-hidden", hidden);
    const caret = document.createElement("button");
    caret.type = "button"; caret.className = "layer-caret";
    if (container) {
      const open = state.layerOpen.has(node.id);
      caret.textContent = open ? "▾" : "▸";
      caret.title = open ? "Collapse" : "Expand";
      caret.setAttribute("aria-expanded", String(open));
      caret.onclick = ev => { ev.stopPropagation(); open ? state.layerOpen.delete(node.id) : state.layerOpen.add(node.id); renderLayers(); };
    } else caret.disabled = true;
    const eye = document.createElement("button");
    eye.type = "button"; eye.className = "layer-eye";
    eye.title = hidden ? "Show" : "Hide";
    eye.setAttribute("aria-pressed", String(!hidden));
    eye.innerHTML = hidden ? '<svg viewBox="0 0 16 16"><path d="M2 8s2.5-4 6-4 6 4 6 4-2.5 4-6 4-6-4-6-4zM3 13L13 3"/></svg>' : '<svg viewBox="0 0 16 16"><path d="M2 8s2.5-4 6-4 6 4 6 4-2.5 4-6 4-6-4-6-4z"/><circle cx="8" cy="8" r="1.8"/></svg>';
    eye.onclick = ev => {
      ev.stopPropagation();
      snapshot();
      hidden ? state.hidden.delete(node.id) : state.hidden.add(node.id);
      state.dirty = true;
      refresh("Edited.");
    };
    const lock = document.createElement("button");
    lock.type = "button"; lock.className = "layer-lock";
    lock.title = locked ? "Unlock" : "Lock";
    lock.setAttribute("aria-pressed", String(locked));
    lock.innerHTML = locked ? '<svg viewBox="0 0 16 16"><rect x="3.5" y="7" width="9" height="7" rx="1"/><path d="M5.5 7V5a2.5 2.5 0 015 0v2"/></svg>' : '<svg viewBox="0 0 16 16"><rect x="3.5" y="7" width="9" height="7" rx="1"/><path d="M5.5 7V5a2.5 2.5 0 015 0"/></svg>';
    lock.onclick = ev => {
      ev.stopPropagation();
      locked ? state.locked.delete(node.id) : state.locked.add(node.id);
      if (!locked) state.selected = state.selected.filter(id => !isLocked(id));
      renderLayers(); drawOverlay(); renderProps(); updateCommands(); syncPopover();
    };
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("viewBox", "0 0 24 24"); icon.setAttribute("class", "layer-icon"); icon.setAttribute("aria-hidden", "true");
    icon.innerHTML = `<path d="${LAYER_ICON[layerKind(node)] || LAYER_ICON.group}"/>`;
    const name = document.createElement("span");
    name.className = "layer-name";
    name.textContent = layerName(node);
    name.title = name.textContent;
    row.append(caret, eye, lock, icon, name);
    row.onclick = ev => {
      // Rows are rebuilt on every selection, so a double-click is two clicks on the same object.
      const last = state.lastLayerClick, now = performance.now();
      state.lastLayerClick = { id: node.id, t: now };
      if (last?.id === node.id && now - last.t < 450 && !ev.shiftKey) {
        state.lastLayerClick = null;
        const span = [...$("layers").querySelectorAll(".layer-row")].find(r => r.dataset.layer === node.id)?.querySelector(".layer-name");
        if (span) renameLayer(node.id, span);
        return;
      }
      if (locked) return;
      if (ev.shiftKey || ev.ctrlKey || ev.metaKey) toggleSelect(node.id); else selectOnly(node.id);
    };
    row.oncontextmenu = ev => { ev.preventDefault(); if (!selectable(node.id)) return; if (!state.selected.includes(node.id)) selectOnly(node.id); layerMenu(ev); };
    row.ondragstart = ev => { ev.dataTransfer.setData("text/plain", node.id); ev.dataTransfer.effectAllowed = "move"; };
    row.ondragover = ev => {
      ev.preventDefault();
      const r = row.getBoundingClientRect();
      row.classList.toggle("drop-above", ev.clientY < r.top + r.height / 2);
      row.classList.toggle("drop-below", ev.clientY >= r.top + r.height / 2);
    };
    row.ondragleave = () => row.classList.remove("drop-above", "drop-below");
    row.ondrop = ev => {
      ev.preventDefault();
      const above = row.classList.contains("drop-above");
      row.classList.remove("drop-above", "drop-below");
      const from = ev.dataTransfer.getData("text/plain");
      if (!from || from === node.id) return;
      reorderLayer(from, node.id, above);
    };
    rows.push(row);
    if (container && state.layerOpen.has(node.id)) for (const kid of [...kids].reverse()) add(kid, depth + 1);
  };
  const layers = currentLayers();
  if (layers.length < 2) {
    for (const node of layerNodes()) add(node, 0);
  } else {
    // Real layers: one header per drawing pass, front layer at the top.
    const nodes = layerNodes();
    [...layers].reverse().forEach(layer => {
      rows.push(layerHeader(layer, layers.indexOf(layer)));
      for (const node of nodes.filter(n => n.id.startsWith("c" + layer.ci + "."))) add(node, 1);
    });
  }
  host.replaceChildren(...rows);
  renderLayerBar();
}
function layerHeader(layer, index) {
  const row = document.createElement("div");
  row.className = "layer-row layer-head";
  row.role = "treeitem";
  row.dataset.pass = String(layer.pass);
  row.draggable = true;
  const eye = document.createElement("button");
  eye.type = "button"; eye.className = "layer-eye";
  eye.title = layer.hidden ? "Show" : "Hide";
  eye.setAttribute("aria-pressed", String(!layer.hidden));
  eye.textContent = layer.hidden ? "\u25cc" : "\u25c9";
  eye.onclick = ev => {
    ev.stopPropagation();
    snapshot();
    DT.setLayerHidden(state.doc, layer.pass, !layer.hidden);
    refresh("Edited.");
  };
  const name = document.createElement("span");
  name.className = "layer-name";
  name.textContent = layerLabel(layer, index);
  name.title = "Rename";
  name.ondblclick = ev => {
    ev.stopPropagation();
    const input = document.createElement("input");
    input.type = "text"; input.className = "layer-rename"; input.value = name.textContent;
    input.setAttribute("aria-label", "Layer name");
    name.replaceWith(input); input.focus(); input.select();
    let done = false;
    const finish = commit => {
      if (done) return; done = true;
      const value = input.value.trim();
      if (commit && value && value !== name.textContent) {
        snapshot();
        DT.renameLayer(state.doc, layer.pass, value);
        state.renameDone = true;
        refresh("Renamed.");
      } else { state.renameDone = true; renderLayers(); }
    };
    input.addEventListener("keydown", e => { e.stopPropagation(); if (e.key === "Enter") finish(true); if (e.key === "Escape") finish(false); });
    input.addEventListener("blur", () => finish(true));
  };
  row.append(eye, name);
  row.ondragstart = ev => { ev.dataTransfer.setData("text/plain", "L:" + layer.ci); ev.dataTransfer.effectAllowed = "move"; };
  row.ondragover = ev => { ev.preventDefault(); row.classList.add("drop-above"); };
  row.ondragleave = () => row.classList.remove("drop-above");
  row.ondrop = ev => {
    ev.preventDefault();
    row.classList.remove("drop-above");
    const from = ev.dataTransfer.getData("text/plain");
    const layers = currentLayers();
    const to = layers.findIndex(l => l.ci === layer.ci);
    if (!from || (!from.startsWith("L:") && isLocked(from))) return;
    snapshot();
    let ok = false;
    if (from.startsWith("L:")) {
      const ci = Number(from.slice(2));
      ok = ci !== layer.ci && editAndRemap(() => DT.reorderLayer(state.doc, ci, to, state.page || 0));
    } else if (from) {
      ok = editAndRemap(() => DT.moveToLayer(state.doc, [from], layer.ci));
    }
    if (ok) { state.selected = []; refresh("Edited."); } else renderLayers();
  };
  return row;
}
// Above in the list means in front, which is later in the drawing.
function reorderLayer(from, to, above) {
  if (isLocked(from)) return;
  const a = resolve(state.doc, from), b = resolve(state.doc, to);
  if (!a || !b || a.ci !== b.ci || a.list !== a.chunk.ops || b.list !== b.chunk.ops) { setStatus("Layers can move within one drawing."); return; }
  snapshot();
  editAndRemap(() => {
    const end = spanEnd(a.list, a.index);
    const block = a.list.splice(a.index, end - a.index);
    const bi = b.list.indexOf(b.op);
    const dest = above ? spanEnd(b.list, bi) : bi;
    b.list.splice(dest, 0, ...block);
    return true;
  });
  state.dirty = true;
  refresh("Edited.");
}
function renameLayer(id, span) {
  const input = document.createElement("input");
  input.type = "text"; input.className = "layer-rename"; input.value = span.textContent;
  input.setAttribute("aria-label", "Layer name");
  span.replaceWith(input);
  input.focus(); input.select();
  let done = false;
  const finish = commit => {
    if (done) return; done = true;
    state.renameDone = true;
    const value = input.value.trim();
    if (commit && value && value !== span.textContent) {
      snapshot();
      state.doc.names = { ...(state.doc.names || {}), [id]: value };
      refresh("Renamed.");
    } else renderLayers();
  };
  input.addEventListener("keydown", ev => { ev.stopPropagation(); if (ev.key === "Enter") finish(true); if (ev.key === "Escape") finish(false); });
  input.addEventListener("blur", () => finish(true));
}
function layerMenu(ev) {
  updateCommands();
  const menu = $("context-menu");
  const items = [["duplicate", "Duplicate"], ["delete", "Delete"], null, ["group", "Group"], ["ungroup", "Ungroup"], null, ["forward", "Bring forward"], ["back", "Send back"]];
  menu.replaceChildren(...items.map(item => {
    if (!item) return Object.assign(document.createElement("hr"), { role: "separator" });
    const b = document.createElement("button");
    b.type = "button"; b.role = "menuitem"; b.textContent = item[1]; b.disabled = $(item[0]).disabled;
    b.addEventListener("click", () => { closeContextMenu(); $(item[0]).click(); });
    return b;
  }));
  menu.hidden = false;
  const m = menu.getBoundingClientRect();
  menu.style.left = `${Math.min(ev.clientX, innerWidth - m.width - 6)}px`;
  menu.style.top = `${Math.max(6, Math.min(ev.clientY, innerHeight - m.height - 6))}px`;
}

// Double-click a plain Text object to edit its text in place (#174).
let textEdit = null;
function closeTextEditor(commit) {
  const box = textEdit;
  if (!box) return;
  textEdit = null;
  box.input.remove();
  const text = box.input.value;
  const find = () => {
    const hit = resolve(state.doc, box.id);
    if (!hit?.op) return null;
    const [a, b] = hit.op[0] === "PUSH" ? span(hit.list, hit.index) : [hit.index, hit.index + 1];
    return labelHolder(hit.list.slice(a, b));
  };
  const now = find();
  if (commit && now && text.trim() && now[0][now[1]] !== text) {
    snapshot();
    editAndRemap(() => updateLabel(box.id, find(), text));
    state.dirty = true;
    refresh("Text updated.");
  }
}
function openTextEditor(id) {
  const hit = resolve(state.doc, id);
  if (!hit?.op) return false;
  const [a, b] = hit.op[0] === "PUSH" ? span(hit.list, hit.index) : [hit.index, hit.index + 1];
  const slice = hit.list.slice(a, b);
  const held = labelHolder(slice);
  const draws = drawingOpsOf(slice);
  if (isLocked(id) || !held || draws.length !== 1 || draws[0][0] !== "TEXT") return false;
  closeTextEditor(true);
  const box = boxes(state.doc).get(id);
  if (!box) return false;
  const [x, y, k] = pageToClient(box.x, box.y);
  const input = document.createElement("input");
  input.type = "text";
  input.id = "text-editor";
  input.className = "cell-editor";
  input.maxLength = 80;
  input.setAttribute("aria-label", "Text");
  input.value = held[0][held[1]];
  Object.assign(input.style, { left: `${x}px`, top: `${y}px`, width: `${Math.max(80, box.w * k + 16)}px`, height: `${Math.max(22, box.h * k)}px` });
  document.body.append(input);
  textEdit = { input, id };
  input.addEventListener("keydown", ev => {
    ev.stopPropagation();
    if (ev.key === "Escape") { ev.preventDefault(); closeTextEditor(false); }
    else if (ev.key === "Enter") { ev.preventDefault(); closeTextEditor(true); }
  });
  input.addEventListener("blur", () => setTimeout(() => { if (textEdit?.input === input) closeTextEditor(true); }, 0));
  input.focus();
  input.select();
  return true;
}
// ---- Right-click menu and the canvas edit strip ----------------------------
function closeContextMenu() { const m = $("context-menu"); if (m) m.hidden = true; }
function openContextMenu(ev) {
  if (!state.editing || !state.doc || !admitted) return;
  ev.preventDefault();
  closeCellEditor(true);
  const q = point(ev, false);
  const ids = hitStack(state.doc, q[0], q[1], state.hidden, HIT_PX / overlayScale()).filter(selectable);
  if (ids.length && !ids.some(id => state.selected.includes(id))) selectOnly(ids[0]);
  if (!ids.length && state.selected.length) selectOnly(null);
  updateCommands();
  const menu = $("context-menu");
  const items = [];
  const cmd = (id, label) => items.push({ label, disabled: $(id).disabled, run: () => $(id).click() });
  const sep = () => items.push(null);
  cmd("undo", "Undo"); cmd("redo", "Redo"); sep();
  cmd("cut", "Cut"); cmd("copy", "Copy"); cmd("paste", "Paste"); cmd("duplicate", "Duplicate"); cmd("delete", "Delete"); sep();
  cmd("group", "Group"); cmd("ungroup", "Ungroup"); cmd("forward", "Bring forward"); cmd("back", "Send back");
  const at = ids.indexOf(state.selected[0]);
  items.push({ label: ids.length > 1 ? `Select below (${((at + 1) % ids.length) + 1} of ${ids.length})` : "Select below", disabled: ids.length < 2,
    run: () => { const next = ids[(at + 1) % ids.length]; selectOnly(next); setStatus(`Layer ${((at + 1) % ids.length) + 1} of ${ids.length} under the pointer.`); } });
  const table = selectedTable();
  const cell = table && cellAt(table, q[0], q[1]);
  if (cell) {
    state.tableCell = cell;
    sep();
    items.push({ label: "Edit cell", run: () => openCellEditor(cell.r, cell.c) });
    items.push({ label: "Insert row above", run: () => editTable(op => insertRow(op, cell.r), "Row added.") });
    items.push({ label: "Insert row below", run: () => editTable(op => insertRow(op, cell.r + 1), "Row added.") });
    items.push({ label: "Delete row", run: () => editTable(op => deleteRow(op, cell.r), "Row removed.") });
    items.push({ label: "Insert column left", run: () => editTable(op => insertCol(op, cell.c), "Column added.") });
    items.push({ label: "Insert column right", run: () => editTable(op => insertCol(op, cell.c + 1), "Column added.") });
    items.push({ label: "Delete column", run: () => editTable(op => deleteCol(op, cell.c), "Column removed.") });
  }
  menu.replaceChildren(...items.map(item => {
    if (!item) return Object.assign(document.createElement("hr"), { role: "separator" });
    const b = document.createElement("button");
    b.type = "button"; b.role = "menuitem"; b.textContent = item.label; b.disabled = !!item.disabled;
    b.addEventListener("click", () => { closeContextMenu(); item.run(); });
    return b;
  }));
  menu.hidden = false;
  const host = $("view").getBoundingClientRect(), m = menu.getBoundingClientRect();
  menu.style.left = `${Math.min(ev.clientX, innerWidth - m.width - 6)}px`;
  menu.style.top = `${Math.max(6, Math.min(ev.clientY, innerHeight - m.height - 6))}px`;
  void host;
}
function bindCanvasActions() {
  for (const k of ["undo", "redo", "duplicate", "delete"]) $(`bar-${k}`)?.addEventListener("click", () => $(k).click());
  $("view").addEventListener("contextmenu", openContextMenu);
  document.addEventListener("pointerdown", ev => { if (!ev.target.closest("#context-menu")) closeContextMenu(); }, true);
  document.addEventListener("keydown", ev => { if (ev.key === "Escape" && !$("context-menu").hidden) { closeContextMenu(); ev.stopPropagation(); } }, true);
}

// ---- Tables: locate, edit cells, resize rows and columns -------------------
function tableInfo(id, doc = state.doc) {
  const hit = id && resolve(doc, id);
  if (!hit?.op) return null;
  let op = hit.op;
  if (op[0] === "PUSH") {
    const [a, b] = span(hit.list, hit.index);
    const inner = hit.list.slice(a + 1, b - 1);
    if (inner.some(o => o[0] === "PUSH")) return null;
    op = inner.find(o => o[0] === "TABLE");
  }
  if (op?.[0] !== "TABLE" || !Array.isArray(op[2])) return null;
  const box = boxes(doc).get(id);
  if (!box) return null;
  return { id, op, ox: box.x, oy: box.y };
}
function selectedTable() {
  return state.selected.length === 1 ? tableInfo(state.selected[0]) : null;
}
function editTable(fn, message = "Edited.") {
  const info = selectedTable();
  if (!info || state.viewOnly) return false;
  snapshot();
  const ok = editAndRemap(() => { const r = fn(info.op); normalizeTable(info.op); return r !== false; });
  state.dirty = true;
  refresh(ok ? message : "Nothing to change.");
  syncTableSection();
  return ok;
}
function pageToClient(x, y) {
  const svg = $("picture").querySelector("svg");
  const rect = svg.getBoundingClientRect();
  const w = Number(svg.getAttribute("width")) || rect.width;
  const h = Number(svg.getAttribute("height")) || rect.height;
  return [rect.left + ((x * state.mapZoom + state.mapPan.x) / w) * rect.width,
    rect.top + ((y * state.mapZoom + state.mapPan.y) / h) * rect.height, rect.width / w * state.mapZoom];
}
let cellInput = null;
// r7: an object whose box covers the whole page (background rectangle) is treated as the backdrop.
function isBackdrop(id) { const b = boxes(state.doc).get(id); const pg = pageSize(state.doc); return !!b && b.x <= 0 && b.y <= 0 && b.x + b.w >= pg.w && b.y + b.h >= pg.h; }
function closeCellEditor(commit) {
  const box = cellInput;
  if (!box) return;
  cellInput = null;
  box.input.remove();
  if (commit && box.input.value !== box.before) {
    const { r, c } = box;
    editTable(op => { op[2][3][r][c] = box.input.value; }, "Cell updated.");
  }
}
function openCellEditor(r, c) {
  closeCellEditor(true);
  const info = selectedTable();
  if (!info) return;
  const rows = info.op[2][3];
  if (r >= rows.length) r = 0;
  const cell = cellRect(info, r, c);
  const [x, y, k] = pageToClient(cell.x, cell.y);
  const input = document.createElement("input");
  input.type = "text";
  input.id = "cell-editor";
  input.className = "cell-editor";
  input.setAttribute("aria-label", `Row ${r + 1}, column ${c + 1}`);
  const v = rows[r][c];
  input.value = typeof v === "string" ? v : "";
  Object.assign(input.style, { left: `${x}px`, top: `${y}px`, width: `${Math.max(40, cell.w * k)}px`, height: `${Math.max(18, cell.h * k)}px` });
  document.body.append(input);
  cellInput = { input, r, c, before: input.value };
  input.addEventListener("keydown", ev => {
    ev.stopPropagation();
    if (ev.key === "Escape") { ev.preventDefault(); closeCellEditor(false); }
    else if (ev.key === "Enter" || ev.key === "Tab") {
      ev.preventDefault();
      const cols = info.op[2][1].length;
      let nr = r, nc = c;
      if (ev.key === "Tab") { nc += ev.shiftKey ? -1 : 1; if (nc >= cols) { nc = 0; nr++; } if (nc < 0) { nc = cols - 1; nr--; } }
      else nr++;
      closeCellEditor(true);
      if (nr >= 0 && selectedTable() && nr < selectedTable().op[2][3].length) openCellEditor(nr, nc);
    }
  });
  input.addEventListener("blur", () => setTimeout(() => { if (cellInput?.input === input) closeCellEditor(true); }, 0));
  input.focus();
  input.select();
}
function syncTableSection() {
  const info = selectedTable();
  const sec = $("table-section");
  if (!sec) return;
  sec.classList.toggle("has-table", !!info);
  const rows = info ? info.op[2][3].length : state.tableRows || 3;
  const cols = info ? info.op[2][1].length : state.tableCols || 3;
  $("table-size").textContent = `${rows} × ${cols}`;
  $("table-header").checked = info ? !!(info.op[2][0] & 1) : state.tableHeader !== false;
  $("table-zebra").checked = info ? !!(info.op[2][0] & 2) : !!state.tableZebra;
}
function tableGrid() {
  const pop = $("table-grid");
  if (!pop.childElementCount) {
    for (let r = 1; r <= 8; r++) for (let c = 1; c <= 8; c++) {
      const b = document.createElement("button");
      b.type = "button"; b.dataset.r = r; b.dataset.c = c;
      b.setAttribute("aria-label", `${r} × ${c}`);
      pop.append(b);
    }
    pop.addEventListener("pointerover", ev => {
      const b = ev.target.closest("button"); if (!b) return;
      for (const x of pop.children) x.classList.toggle("on", +x.dataset.r <= +b.dataset.r && +x.dataset.c <= +b.dataset.c);
      $("table-grid-label").textContent = `${b.dataset.r} × ${b.dataset.c}`;
    });
    pop.addEventListener("click", ev => {
      const b = ev.target.closest("button"); if (!b) return;
      const r = +b.dataset.r, c = +b.dataset.c;
      $("table-grid-wrap").hidden = true;
      if (selectedTable()) editTable(op => resizeTo(op, r, c), `Table is ${r} × ${c}.`);
      else { state.tableRows = r; state.tableCols = c; syncTableSection(); if (state.tool !== "table") chooseTool("table"); }
    });
  }
  const wrap = $("table-grid-wrap");
  wrap.hidden = !wrap.hidden;
}
function bindTableSection() {
  $("table-size-btn").addEventListener("click", tableGrid);
  const flag = (bit, on) => {
    if (selectedTable()) editTable(op => { op[2][0] = on ? op[2][0] | bit : op[2][0] & ~bit; });
    else if (bit === 1) state.tableHeader = on; else state.tableZebra = on;
  };
  $("table-header").addEventListener("change", ev => flag(1, ev.target.checked));
  $("table-zebra").addEventListener("change", ev => flag(2, ev.target.checked));
  const at = () => state.tableCell || { r: Infinity, c: Infinity };
  $("table-add-row").addEventListener("click", () => editTable(op => insertRow(op, at().r + 1), "Row added."));
  $("table-del-row").addEventListener("click", () => editTable(op => deleteRow(op, Math.min(at().r, op[2][3].length - 1)), "Row removed."));
  $("table-add-col").addEventListener("click", () => editTable(op => insertCol(op, at().c + 1), "Column added."));
  $("table-del-col").addEventListener("click", () => editTable(op => deleteCol(op, Math.min(at().c, op[2][1].length - 1)), "Column removed."));
  syncTableSection();
}

// ---- Map views: place search, grid, pan and zoom ----------------------------
function selectedMapView() {
  if (state.selected.length !== 1) return null;
  const hit = resolve(state.doc, state.selected[0]);
  return hit?.op?.[0] === "MAPVIEW" ? hit.op : null;
}
function activeMap() {
  return selectedMapView() || findMap(state.doc, state.page);
}
function setMapCentre(lat, lon, spanLat, message) {
  state.mapPlace = { lat, lon, spanLat };
  const op = selectedMapView();
  if (op && !state.viewOnly) {
    snapshot();
    editAndRemap(() => {
      const live = resolve(state.doc, state.selected[0]).op;
      const [n, w, s, e] = boundsFor(lat, lon, spanLat, live[2], live[3]);
      live[4] = n; live[5] = w; live[6] = s; live[7] = e;
      return true;
    });
    state.dirty = true;
    refresh(message || "Map moved.");
  } else setStatus(message || "Next map view starts here.");
  syncMapSection();
}
function syncMapSection() {
  const op = selectedMapView();
  const c = op ? mapCentre(op) : state.mapPlace || DEFAULT_PLACE;
  if ($("map-centre")) $("map-centre").textContent = fmtDeg(c.lat, c.lon);
  if ($("map-grid") && document.activeElement !== $("map-grid")) $("map-grid").value = latLonToGrid(c.lat, c.lon);
  $("map-section")?.classList.toggle("has-map", !!op);
}
function zoomMap(factor) {
  const op = selectedMapView();
  const c = op ? mapCentre(op) : state.mapPlace || DEFAULT_PLACE;
  setMapCentre(c.lat, c.lon, Math.min(160, Math.max(0.004, c.spanLat * factor)), factor < 1 ? "Zoomed in." : "Zoomed out.");
}
function bindMapSection() {
  const input = $("map-search"), list = $("map-results");
  let token = 0;
  const show = rows => {
    list.replaceChildren(...rows.map(row => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = row.qual ? `${row.name} · ${row.qual}` : row.name;
      b.title = fmtDeg(row.lat, row.lon);
      b.addEventListener("click", () => {
        list.hidden = true; input.value = row.name;
        const cur = selectedMapView();
        setMapCentre(row.lat, row.lon, cur ? mapCentre(cur).spanLat : (state.mapPlace || DEFAULT_PLACE).spanLat, `Map centred on ${row.name}.`);
      });
      return b;
    }));
    list.hidden = !rows.length;
  };
  input.addEventListener("input", async () => { const t = ++token; const rows = await searchPlaces(input.value); if (t === token) show(rows); });
  input.addEventListener("keydown", ev => { ev.stopPropagation(); if (ev.key === "Enter") list.querySelector("button")?.click(); if (ev.key === "Escape") list.hidden = true; });
  const grid = $("map-grid");
  const applyGrid = () => {
    const g = gridToLatLon(grid.value);
    if (!g) { grid.setCustomValidity("Grid like FN31pr"); grid.reportValidity(); return; }
    grid.setCustomValidity("");
    setMapCentre(g.lat, g.lon, Math.max(g.spanLat * 1.5, 0.05), `Map centred on ${grid.value.trim()}.`);
  };
  grid.addEventListener("change", applyGrid);
  grid.addEventListener("keydown", ev => { ev.stopPropagation(); if (ev.key === "Enter") applyGrid(); });
  $("map-zoom-in").addEventListener("click", () => zoomMap(0.5));
  $("map-zoom-out").addEventListener("click", () => zoomMap(2));
  syncMapSection();
}
function mapPanStart(p) {
  const op = selectedMapView();
  if (!op) return false;
  const [x, y] = op[1];
  if (p[0] < x || p[1] < y || p[0] > x + op[2] || p[1] > y + op[3]) return false;
  state.drag = { kind: "mappan", id: state.selected[0], p, start: op.slice(4, 8), before: clone(state.doc) };
  return true;
}
function mapPanMove(p) {
  const d = state.drag;
  const live = resolve(state.doc, d.id)?.op;
  if (!live) return;
  const [n, w, s, e] = d.start;
  const dLon = (p[0] - d.p[0]) / live[2] * (e - w), dLat = (p[1] - d.p[1]) / live[3] * (n - s);
  live[4] = Math.round(n + dLat); live[6] = Math.round(s + dLat);
  live[5] = Math.round(w - dLon); live[7] = Math.round(e - dLon);
  d.moved = true;
  state.dirty = true;
  refresh("Map moved.");
  syncMapSection();
}

function onDown(ev) {
  if (animation?.locked || !admitted || ev.button !== 0 || ev.target.closest("button, input, select")) return;
  if ((!state.editing || state.viewOnly) && !ev.altKey && pageNav.activateAt(state.view?.links, ...point(ev, false))) return;
  if (!state.doc) return;
  if (cardForm.active) { cardForm.place(point(ev, false)); return; }
  if (!state.editing) {
    if (ev.altKey && overMap(point(ev,false))) state.drag = {kind:"pan",cx:ev.clientX,cy:ev.clientY,pan:{...state.mapPan}};
    return;
  }
  const p = point(ev);
  state.shiftPlace = ev.shiftKey;
  if (state.tool==="arrow" && state.draft?.kind==="bend") {
    finishDraw(lineOps(state.draft.a,state.draft.b,true,p));return;
  }
  // Sticky placement tools still let the user grab the handles of what was just placed.
  if (state.tool !== "select" && !state.points.length && !state.draft && startHandleDrag(point(ev, false), p)) return;
  // With the Table tool still active, a press inside the selected table can start a move.
  if (state.tool === "table" && !state.viewOnly) {
    const table = selectedTable(), q = point(ev, false);
    const cell = table && cellAt(table, q[0], q[1]);
    if (cell) {
      state.tableCell = cell;
      state.drag = { kind: "move", id: table.id, p, before: clone(state.doc), origin: p,
        previous: state.nudges.get(table.id) || { dx: 0, dy: 0 }, next: table.id, cell, cycle: null };
      return;
    }
  }
  if (state.tool === "part" || state.tool === "wire") {
    circuit.canvasClick(point(ev, false));
    return;
  }
  if (state.editing && mapAddonDown(ev)) return;
  if (state.tool === "mapview") {
    const q = point(ev, false);
    const id = hitStack(state.doc, q[0], q[1], state.hidden, 0).filter(onPage).find(i => resolve(state.doc, i)?.op?.[0] === "MAPVIEW");
    if (id) {
      if (state.selected[0] !== id || state.selected.length !== 1) selectOnly(id);
      syncMapSection();
      mapPanStart(q);
      return;
    }
  }
  if (state.tool === "select") {
    if (ev.altKey && overMap(p)) {
      state.drag = { kind: "pan", cx: ev.clientX, cy: ev.clientY, pan: { ...state.mapPan } };
      return;
    }
    const [hitX, hitY] = point(ev, false);
    const stacked = hitStack(state.nudges.size ? previewDoc(false) : state.doc, hitX, hitY, state.hidden, HIT_PX / overlayScale()).filter(selectable);
    // Keep front-to-back drawing order, with the page background last.
    const ids = [...stacked.filter(id => !isBackdrop(id)), ...stacked.filter(isBackdrop)];
    if (ev.altKey && ids.length) {
      // Alt-click picks the next object down the stack under the pointer.
      const at = ids.indexOf(state.selected[0]);
      selectOnly(ids[(at + 1) % ids.length]);
      setStatus(`Layer ${((at + 1) % ids.length) + 1} of ${ids.length} under the pointer.`);
      return;
    }
    const previous = state.cycle;
    const repeat = previous && Math.hypot(ev.clientX - previous.x, ev.clientY - previous.y) < 5 &&
      previous.ids === ids.join() && ids.includes(state.selected[0]);
    // r7: a second tap within 300 ms at the same spot on a table edits the cell; a slower one cycles layers.
    const quick = repeat && previous.t != null && ev.timeStamp - previous.t <= 300;
    const cycling = repeat && ids.length > 1;
    const additive = ev.shiftKey || ev.ctrlKey || ev.metaKey || state.multiPick;
    if (!cycling && !state.multiPick && startHandleDrag([hitX, hitY], p)) return;
    const table = !state.viewOnly && selectedTable();
    if (quick && !additive) {
      const t = table || (ids[0] && tableInfo(ids[0]));
      const c = t && cellAt(t, hitX, hitY);
      if (c) {
        if (!table) selectOnly(t.id);
        state.tableCell = c;
        state.drag = { kind: "move", id: t.id, p, before: clone(state.doc), origin: p,
          previous: state.nudges.get(t.id) || { dx: 0, dy: 0 }, next: t.id, cell: c, editCell: true, cycle: null };
        return;
      }
    }
    if (state.multiPick) {
      // r7: Select toggle acts like Shift held; a drag anywhere draws an additive box, a tap toggles the object.
      state.cycle = null;
      state.draft = { kind: "marquee", a: p, b: p, add: true, full: true, tapId: ids[0] && !isBackdrop(ids[0]) ? ids[0] : null };
      return;
    }
    if (table && !additive) {
      const tol = HIT_PX / overlayScale();
      const col = columnEdgeAt(table, hitX, hitY, tol);
      const row = col < 0 ? rowEdgeAt(table, hitX, hitY, tol) : 0;
      if ((col >= 0 || row) && !cycling) {
        closeCellEditor(true);
        state.drag = { kind: col >= 0 ? "tablecol" : "tablerow", id: table.id, col, row, p: [hitX, hitY],
          w0: col >= 0 ? table.op[2][1][col] : 0, h0: table.op[2][2], before: clone(state.doc) };
        return;
      }
      const cell = cellAt(table, hitX, hitY);
      if (cell && ids.includes(table.id) && !cycling) {
        state.tableCell = cell;
        state.drag = { kind: "move", id: table.id, p, before: clone(state.doc), origin: p,
          previous: state.nudges.get(table.id) || { dx: 0, dy: 0 }, next: table.id, cell,
          cycle: { x: ev.clientX, y: ev.clientY, ids: ids.join(), t: ev.timeStamp } };
        return;
      }
    }
    // A single click on a cell of a table that isn't selected yet selects it and enters the cell.
    const topTable = !state.viewOnly && !cycling && !table && ids[0] && !ev.shiftKey && !ev.ctrlKey && !ev.metaKey && tableInfo(ids[0]);
    const topCell = topTable && cellAt(topTable, hitX, hitY);
    if (topCell) {
      selectOnly(topTable.id);
      state.tableCell = topCell;
      state.drag = { kind: "move", id: topTable.id, p, before: clone(state.doc), origin: p,
        previous: state.nudges.get(topTable.id) || { dx: 0, dy: 0 }, next: topTable.id, cell: topCell,
        cycle: { x: ev.clientX, y: ev.clientY, ids: ids.join(), t: ev.timeStamp } };
      return;
    }
    const detail = partAt(state.schematics.targets, hitX, hitY);
    if (detail) {
      const part = detail.data;
      inspectDetail(detail.id, detail);
      if (!state.viewOnly) state.drag = {kind:"component",hit:detail,origin:[hitX,hitY],offset:[0,0]};
      const box = $("popover");
      box.textContent = [part.reference, part.kind, part.value].filter(Boolean).join(" · ");
      box.style.left = `${ev.clientX - $("view").getBoundingClientRect().left}px`;
      box.style.top = `${ev.clientY - $("view").getBoundingClientRect().top + 12}px`;
      box.hidden = false;
      return;
    }
    state.inspected = null;
    const id = repeat ? state.selected[0] : ids[0];
    if (!id) {
      const group = [...state.schematics.groups].reverse().find(([,g]) => g.box &&
        hitX >= g.box[0] && hitY >= g.box[1] && hitX <= g.box[2] && hitY <= g.box[3]);
      if (group) { selectOnly(group[0]); return; }
    }
    if (additive && id && !isBackdrop(id)) {
      state.cycle = null;
      state.drag = { kind: "move", id, p, before: clone(state.doc), origin: p,
        previous: state.nudges.get(id) || { dx: 0, dy: 0 }, next: id, cycle: null, toggleOnUp: true, keep: state.selected.slice() };
      return;
    }
    if (additive && !repeat) {
      state.cycle = null;
      state.draft = { kind: "marquee", a: p, b: p, add: true };
      return;
    }
    if (id && isBackdrop(id) && !repeat && !state.selected.includes(id)) {
      // r7: a drag on the unselected page background starts a selection box; a plain tap selects the background.
      state.cycle = null;
      state.draft = { kind: "marquee", a: p, b: p, backdrop: id };
      return;
    } else if (id) {
      const group = !repeat && state.selected.length > 1 && state.selected.includes(id) ? state.selected.slice() : null;
      if (!group) selectOnly(id);
      state.drag = {
        kind: "move", id, p, before: clone(state.doc), origin: p,
        previous: state.nudges.get(id) || { dx: 0, dy: 0 },
        next: repeat ? ids[(ids.indexOf(id) + 1) % ids.length] : id,
        cycle: { x: ev.clientX, y: ev.clientY, ids: ids.join(), t: ev.timeStamp },
        group,
      };
    } else {
      state.cycle = null;
      state.selected = [];
      state.draft = { kind: "marquee", a: p, b: p };
      renderTree();
      renderProps();
      drawOverlay();
    }
    return;
  }
  if (["text", "icon", "pin", "qr", "image", "part"].includes(state.tool)) {
    state.shiftPlace = ev.shiftKey;
    placeClick(p);
    return;
  }
  if (state.tool === "fill") {
    const [hx, hy] = point(ev, false);
    const id = hitStack(state.doc, hx, hy, state.hidden, HIT_PX / overlayScale()).find(selectable);
    if (!id) { setStatus("Tap a shape to fill it."); return; }
    applyPaint([id], "FILL", state.fill);
    return;
  }
  if (state.tool === "eyedrop") {
    const [hx, hy] = point(ev, false);
    const id = hitStack(state.doc, hx, hy, state.hidden, HIT_PX / overlayScale()).filter(onPage)[0];
    if (!id) { setStatus("Tap a shape to sample."); return; }
    const hit = resolve(state.doc, id);
    const [a, b] = span(hit.list, hit.index);
    const paint = styleBefore(hit.list, hit.op[0] === "PUSH" ? b - 1 : hit.index);
    const kinds = objectKinds(id);
    const wantStroke = ev.shiftKey ? state.colorTarget === "fill" : state.colorTarget !== "fill";
    if (wantStroke) state.stroke = kinds.includes("text") ? (paint.TCOLOR || paint.STROKE || 1) : (paint.STROKE || 1);
    else {
      state.fill = paint.FILL;
      state.fillPfx = paint.pfx.get(state.fill - 1) ?? null;
    }
    paintSwatches();
    if (!ev.shiftKey) chooseTool("select");
    return;
  }
  if (state.tool === "pencil") {
    state.draft = { kind: "freehand", pts: [point(ev, false)] };
    $("view").setPointerCapture?.(ev.pointerId);
    return;
  }
  if (state.tool === "pen") {
    state.points.push(p);
    state.penOut.push(null);
    state.penDrag = { index: state.points.length - 1, start: p };
    state.rubber = p;
    $("view").setPointerCapture?.(ev.pointerId);
    updateGuide();
    drawOverlay();
    setStatus(state.points.length + " points. Choose Finish, press Enter or double-click.");
    return;
  }
  if (["polyline", "path", "curve", "textpath"].includes(state.tool)) {
    // Coincident endpoint: clicking exactly on the first point closes the path.
    if (state.tool === "polyline" && state.points.length >= 3 && p[0] === state.points[0][0] && p[1] === state.points[0][1]) {
      state.closePoly = true;
      finishPoly();
      state.closePoly = false;
      return;
    }
    state.points.push(p);
    state.rubber = p;
    updateGuide();
    drawOverlay();
    setStatus(state.points.length + " points. Choose Finish, press Enter or double-click.");
    return;
  }
  if (state.tool === "arc" || state.tool === "pie") {
    state.points.push(p);
    updateGuide();
    if (state.points.length === 3) placeArc(state.points, state.tool === "pie");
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
  const map = findMap(state.doc, state.page);
  if (!map) return false;
  const x = map[1][0], y = map[1][1];
  return p[0] >= x && p[1] >= y && p[0] <= x + map[2] && p[1] <= y + map[3];
}

function onMove(ev) {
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
  if (state.drag?.kind === "component") {circuit.move(state.drag,point(ev,false),false);return;}
  if (state.drag && mapAddonMove(p)) return;
  if (state.drag) {
    applyDrag(p);
    return;
  }
  if(state.draft?.kind==="bend"){state.draft.control=point(ev);drawOverlay();return;}
  if (state.tool === "pen" && state.penDrag) {
    const d = state.penDrag, a = state.points[d.index];
    state.penOut[d.index] = Math.hypot(p[0] - a[0], p[1] - a[1]) >= 3 / overlayScale() ? p : null;
    state.rubber = p;
    drawOverlay();
    return;
  }
  if (state.points.length && ["polyline", "pen", "path", "curve", "textpath"].includes(state.tool)) { state.rubber = p; drawOverlay(); return; }
  if (state.draft?.kind === "freehand") {
    const q = point(ev, false), last = state.draft.pts.at(-1);
    if (Math.hypot(q[0] - last[0], q[1] - last[1]) >= 0.5) { state.draft.pts.push(q); drawOverlay(); }
    return;
  }
  if (state.editing && state.tool === "select" && !state.draft && ev.buttons === 0) {
    // Hover highlight: outline what a click would select.
    const [hx, hy] = point(ev, false);
    const table = selectedTable(), tol = HIT_PX / overlayScale();
    $("view").style.cursor = table ? (columnEdgeAt(table, hx, hy, tol) >= 0 ? "col-resize" : rowEdgeAt(table, hx, hy, tol) ? "row-resize" : cellAt(table, hx, hy) ? "text" : "") : "";
    const hover = hitStack(state.doc, hx, hy, state.hidden, HIT_PX / overlayScale()).filter(onPage)[0] ?? null;
    if (hover !== state.hover) { state.hover = hover; drawOverlay(); }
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
  if (drag.kind === "mappan") { mapPanMove(p); return; }
  if (drag.kind === "tablecol" || drag.kind === "tablerow") {
    state.doc = clone(drag.before);
    const info = tableInfo(drag.id);
    if (!info) return;
    if (drag.kind === "tablecol") info.op[2][1][drag.col] = Math.max(12, Math.round(drag.w0 + p[0] - drag.p[0]));
    else info.op[2][2] = Math.max(8, Math.round(drag.h0 + (p[1] - drag.p[1]) / drag.row));
    drag.moved = true;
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
      state.nudges.set(drag.id, { dx: drag.previous.dx + dx, dy: drag.previous.dy + dy });
      refresh("Moved on this screen.");
      return;
    }
    state.doc = clone(drag.before);
    drag.delta = [dx, dy];
    nudge(state.doc, drag.group || [drag.id], dx, dy);
    state.dirty = true;
    refresh("Edited.");
    return;
  }
  const node = resolve(state.doc, drag.id);
  if (!node) return;
  const end = spanEnd(node.list, node.index);
  const flow = drag.kind === "resize" && textFlow(drag.ops);
  if (flow) {
    // Restore placement and size before computing an absolute drag from the
    // original frame. Keep the PUSH identity for selection and layer locks.
    node.list.splice(node.index + 1, flow.start - 1, ...clone(drag.ops.slice(1, flow.start)));
  } else node.list.splice(node.index, end - node.index, ...clone(drag.ops));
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
    if (!flow || !editAndRemap(() => reflowText(state.doc, drag.id, { width: box.w * sx, sy }))) {
      scaleSelection(state.doc, drag.id, sx, sy);
    }
    // Corner and edge handles anchor the opposite corner or edge, whatever tool is active.
    const h = drag.handle;
    const ax = h.includes("e") ? box.x : h.includes("w") ? box.x + box.w : box.x + box.w / 2;
    const ay = h.includes("s") ? box.y : h.includes("n") ? box.y + box.h : box.y + box.h / 2;
    const after = boxes(state.doc).get(drag.id);
    if (after) {
      const bx = h.includes("e") ? after.x : h.includes("w") ? after.x + after.w : after.x + after.w / 2;
      const by = h.includes("s") ? after.y : h.includes("n") ? after.y + after.h : after.y + after.h / 2;
      const mx = Math.round(ax - bx), my = Math.round(ay - by);
      if (mx || my) nudge(state.doc, [drag.id], mx, my);
    }
  }
  state.dirty = true;
  refresh("Edited.");
}

function onUp(ev) {
  if (state.penDrag) { state.penDrag = null; drawOverlay(); return; }
  if (state.drag?.kind === "component") {
    const gesture=state.drag;state.drag=null;
    circuit.move(gesture,point(ev,false),true);
    return;
  }
  if (state.drag && state.drag.kind === "pan") {
    state.drag = null;
    setStatus("Map moved on this screen.");
    return;
  }
  if (state.drag && mapAddonUp(point(ev))) return;
  if (state.drag) {
    if (state.drag.kind === "move" && !state.drag.moved && state.drag.cell) {
      const { cell, cycle, editCell } = state.drag;
      state.drag = null;
      state.cycle = cycle || null; // r7: remember the tap so a tap-again can cycle layers
      if (editCell) openCellEditor(cell.r, cell.c);
      return; // r7: a single tap only selects the table; a quick double-tap/double-click edits the cell
    }
    if (state.drag.kind === "mappan" && !state.drag.moved) { state.drag = null; return; }
    if (state.drag.kind === "move" && !state.drag.moved && state.drag.toggleOnUp) {
      const { id, keep } = state.drag;
      state.drag = null;
      state.selected = keep;
      toggleSelect(id);
      return;
    }
    if (state.drag.kind === "move" && !state.drag.moved && state.drag.group) {
      const { id } = state.drag;
      state.drag = null;
      selectOnly(id);
      state.cycle = null;
      return;
    }
    if (state.drag.kind === "move" && !state.drag.moved) {
      const { next, cycle } = state.drag;
      state.drag = null;
      selectOnly(next);
      state.cycle = cycle;
      return;
    }
    state.cycle = null;
    if (state.anim?.record && timelineOp() && !state.viewOnly && ["move", "rot", "resize"].includes(state.drag.kind)) {
      const drag = state.drag;
      state.drag = null;
      if (recordDrag(drag)) return;
      state.drag = drag;
    }
    if (state.drag.kind !== "move" || !state.viewOnly) {
      snapshot(state.drag.before);
      state.dirty = state.drag.kind === "move" ? !state.viewOnly : true;
    }
    state.drag = null;
    refresh(state.viewOnly ? "Moved on this screen." : "Edited.");
    return;
  }
  if (!state.draft || state.draft.kind==="bend") return;
  const p = point(ev);
  if (state.draft.kind === "freehand") { finishFreehand(state.draft.pts); return; }
  if (state.draft.kind === "marquee") {
    const a = state.draft.a, b = state.draft.b;
    const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
    const tiny = Math.abs(b[0] - a[0]) < 3 && Math.abs(b[1] - a[1]) < 3;
    const d_tap = state.draft.tapId;
    if (state.draft.add) {
      const w = Math.abs(b[0] - a[0]), h = Math.abs(b[1] - a[1]);
      if (tiny) {
        state.draft = null;
        if (state.multiPick && d_tap) toggleSelect(d_tap);
        return;
      }
      let found = hitsIn(state.doc, x, y, w, h).filter(selectable).filter(id => !isBackdrop(id));
      if (state.draft.full) {
        const all = boxes(state.doc);
        found = found.filter(id => { const bx = all.get(id); return bx && bx.x >= x && bx.y >= y && bx.x + bx.w <= x + w && bx.y + bx.h <= y + h; });
      }
      state.selected = [...new Set([...state.selected, ...found])];
      state.draft = null;
      renderTree(); renderProps(); syncFromSelection(); markTool(); drawOverlay(); syncPopover();
      return;
    }
    state.selected = tiny ? (state.draft.backdrop ? [state.draft.backdrop] : []) : hitsIn(state.doc, x, y, Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])).filter(selectable).filter(id => !isBackdrop(id));
    if (tiny) $("popover").hidden = true;
    state.draft = null;
    renderTree();
    renderProps();
    syncFromSelection();
    markTool();
    drawOverlay();
    syncPopover();
    return;
  }
  commitDrawnShape(state.draft.a, p, state.tool);
}

function commitDrawnShape(a, b, tool = state.tool) {
  state.draft = null;
  drawOverlay();
  if (Math.hypot(b[0] - a[0], b[1] - a[1]) < 2 && !["table", "mapview", "chart", "field"].includes(tool)) return;
  const width = Math.max(1, Number($("width").value) || state.width);
  state.width = width;
  if(tool==="arrow" && $("arrow-curved").checked){
    state.draft={kind:"bend",a,b,control:[(a[0]+b[0])/2,(a[1]+b[1])/2]};
    $("arrow-guide").textContent="Tap the control point.";drawOverlay();return;
  }
  if(tool==="circle"){finishDraw(objectOps(a[0],a[1],0,[...fillOps(),["STROKE",state.stroke],["WIDTH",state.width],...strokeStyleOps({markers:false}),circlePath([0,0],[b[0]-a[0],b[1]-a[1]])]));return;}
  if (tool === "line" || tool === "arrow") finishDraw(lineOps(a, b, tool === "arrow"));
  else if (tool === "rect" || tool === "ellipse") finishDraw(boxOps(a, b, tool));
  else if (tool === "dim") finishDraw(dimOps(a, b));
  else if (tool === "table") finishDraw(tableOps(a, b));
  else if (tool === "mapview") finishDraw(mapViewOps(a, b));
  else if (tool === "polygon") finishDraw(objectOps(a[0], a[1], 0, [["STROKE", state.stroke], ...fillOps(), ["WIDTH", state.width], ...strokeStyleOps({ markers: false }), ["POLYGON", polygonPoints(a, b)]]));
  else if (tool === "link") finishDraw(linkOps(a, b));
  else if (tool === "chart") placeChart(a, b);
  else if (tool === "field") finishDraw(fieldOps(a, b));
  else if (tool === "clip") placeClipRect(a, b);
}

// Clip rectangle: the selected top-level objects (or, with no selection, the top-level objects
// the rectangle touches) move into one PUSH … POP group that starts with CLIPRECT.
function placeClipRect(a, b) {
  const x = Math.round(Math.min(a[0], b[0])), y = Math.round(Math.min(a[1], b[1]));
  const w = Math.max(1, Math.round(Math.abs(b[0] - a[0]))), h = Math.max(1, Math.round(Math.abs(b[1] - a[1])));
  const clip = ["CLIPRECT", [x, y], w, h];
  const topLevel = id => /^c\d+\.o\d+$/.test(id) && selectable(id);
  let ids = state.selected.filter(topLevel);
  if (!ids.length) {
    const r = { x, y, w, h };
    for (const [id, box] of boxes(state.doc)) {
      if (!topLevel(id) || !box) continue;
      if (box.x < r.x + r.w && box.x + box.w > r.x && box.y < r.y + r.h && box.y + box.h > r.y) ids.push(id);
    }
  }
  if (!ids.length) { setStatus("Nothing to clip."); return; }
  snapshot();
  const gid = editAndRemap(() => {
    const id = groupIds(state.doc, ids);
    if (!id) return null;
    const g = resolve(state.doc, id);
    g.list.splice(g.index + 1, 0, clip);
    return id;
  });
  if (!gid) { setStatus("Nothing to clip."); return; }
  state.selected = [gid];
  refresh("Edited.");
}


const KIND_OF = {
  LINE: "line", POLYLINE: "polyline", ARC: "arc",
  RECT: "rect", RRECT: "rect", ELLIPSE: "ellipse", CIRCLE: "circle", PIE: "ellipse",
  TEXT: "text", FIELD: "text",
  USE: "icon", IMAGE: "image", QR: "qr", CHART: "chart",
  GEOPATH: "path", GEOMARK: "pin", TABLE: "table", MAPVIEW: "mapview",
  POLYGON: "polygon", TEXTPATH: "textpath", LINK: "link",
};
const ITALIC_FACE = { 5: 7, 7: 5, 6: 8, 8: 6 };
const ITALIC_FACES = new Set([5, 6, 7, 8]);
const TEXT_CHARS = "°±µΩ×÷→←↑↓≈≠≤≥∞πΔΣ√·•–—′″“”‘’©®§";

function capjoinValue() {
  return (state.lineCap & 3) | ((state.lineJoin & 3) << 2);
}
function planCardLineStyle(spec, explicitSolid = false) {
  const canvas = paletteHost(state.doc);
  const plan = lineStylePlan({ canvas }, spec, explicitSolid);
  if (plan.ops.length && !canvas) throw Error("This card has no header for a line style.");
  return plan;
}
function lineStyleOps(sel = lineStylePlan(null, state.lineStyle).sel) {
  return sel == null ? [] : [["LSTYLE", sel]];
}
function hasDashPattern() {
  const kind = state.lineStyle?.kind;
  return !!state.dash?.length || (kind >= 1 && kind <= 5);
}
function strokeStyleOps({ markers = true, sel } = {}) {
  const ops = lineStyleOps(sel);
  const pattern = state.dash || [];
  if (pattern.length) ops.push(["DASH", pattern.slice()]);
  if (state.dashoff && hasDashPattern()) ops.push(["DASHOFF", state.dashoff]);
  const cj = capjoinValue();
  if (cj) ops.push(["CAPJOIN", cj]);
  if (markers) {
    const [s, e, sz] = state.markers || [0, 0, 14];
    if (s || e) ops.push(["MARKERS", s, e, sz || 14]);
  }
  return ops;
}
function styleBefore(list, index) {
  let s = { STROKE: 1, FILL: 0, WIDTH: 1, TSIZE: 18, TCOLOR: 1, FONT: 0, TALIGN: 0, DASH: [], LSTYLE: null, MARKERS: [0, 0, 14], CAPJOIN: 0, DASHOFF: 0 };
  s.pfx = new Map();
  const stack = [];
  for (const op of list.slice(0, index)) {
    if (op[0] === "PUSH") stack.push({ ...s, DASH: s.DASH.slice(), MARKERS: s.MARKERS.slice() });
    else if (op[0] === "POP" && stack.length) s = stack.pop();
    else if (op[0] === "PFX") {
      s.pfx = new Map(s.pfx);
      if (op[2]) s.pfx.set(op[1], op);
      else s.pfx.delete(op[1]);
    } else if (op[0] === "DASH") s.DASH = Array.isArray(op[1]) ? op[1].slice() : [];
    else if (op[0] === "MARKERS") s.MARKERS = [op[1] | 0, op[2] | 0, op[3] || 14];
    else if (op[0] === "CAPJOIN") s.CAPJOIN = op[1] | 0;
    else if (op[0] === "DASHOFF") s.DASHOFF = op[1] | 0;
    else if (Object.hasOwn(s, op[0]) && !["DASH", "MARKERS"].includes(op[0])) s[op[0]] = op[1];
  }
  return s;
}
function objectKinds(id) {
  const hit = resolve(state.doc, id);
  if (!hit?.op) return [];
  const [a, b] = span(hit.list, hit.index);
  const ops = hit.op[0] === "PUSH" ? hit.list.slice(a, b) : [hit.op];
  const kinds = new Set();
  for (const op of ops) {
    if (KIND_OF[op[0]]) kinds.add(KIND_OF[op[0]]);
    if (op[0]?.startsWith("P_")) kinds.add("polyline");
  }
  if (state.schematics.groups.get(id) || state.schematics.details.get(id)) kinds.add("part");
  return [...kinds];
}
function optionTargets() {
  const keys = new Set([state.tool]);
  if (state.selected.length) {
    keys.add("selection");
    for (const id of state.selected) for (const k of objectKinds(id)) keys.add(k);
  }
  return [...keys];
}
function collectObjectStyle(id) {
  const hit = resolve(state.doc, id);
  if (!hit?.op) return null;
  const [a, b] = span(hit.list, hit.index);
  const at = hit.op[0] === "PUSH" ? b - 1 : hit.index;
  const s = styleBefore(hit.list, at);
  const slice = hit.list.slice(a, b);
  const use = slice.find(op => op[0] === "USE");
  const rot = slice.find(op => op[0] === "ROTATE");
  s.isText = slice.some(op => op[0] === "TEXTPATH") || (slice.some(op => op[0] === "TEXT" || op[0] === "FIELD") && !slice.some(op => /^(RECT|RRECT|CIRCLE|ELLIPSE|LINE|POLYLINE|POLYGON|ARC|PIE|USE|P_MOVE)$/.test(op[0])));
  s.iconScale = use ? (use[3] ?? 16) : null;
  s.iconAngle = rot ? Math.round((rot[1] || 0) * 360 / 1024) : null;
  return s;
}
function writeGroupStyle(list, a, b, key, value, isDefault) {
  let depth = 0, found = -1, insertAt = a + 1;
  for (let i = a + 1; i < b - 1; i++) {
    const op = list[i];
    if (op[0] === "PUSH") depth++;
    else if (op[0] === "POP") depth--;
    else if (!depth && op[0] === key) found = i;
    if (i === insertAt && ["TRANSLATE", "ROTATE", "SCALE", "STROKE", "FILL", "WIDTH", "TCOLOR", "TSIZE", "FONT", "TALIGN"].includes(op[0]))
      insertAt = i + 1;
  }
  if (isDefault) {
    if (found >= 0) list.splice(found, 1);
    return;
  }
  if (found >= 0) list[found][1] = value;
  else list.splice(insertAt, 0, [key, value]);
}
function applyStrokeStyle(ids, key, value, inheritedOnly = false) {
  const grouped = new Map();
  editAndRemap(() => {
    const hits = ids.map(id => resolve(state.doc, id)).filter(hit => hit?.op)
      .sort((a, b) => b.index - a.index);
    for (const { list, op } of hits) {
      const index = list.indexOf(op);
      if (index < 0) continue;
      if (key === "LSTYLE") {
        const previous = styleBefore(list, lineStyleStart(list, index));
        const selector = inheritedOnly && previous.LSTYLE == null ? null : value;
        const group = writeObjectLineStyle(list, index, selector, previous);
        grouped.set(op, group);
      } else if (op[0] === "PUSH") {
        const [a, b] = span(list, index);
        const inherited = key === "DASHOFF" && styleBefore(list, a).DASHOFF;
        writeGroupStyle(list, a, b, key, value, !value && !inherited);
      } else {
        const previous = styleBefore(list, index)[key];
        if (value !== previous) changePaint(list, index, key, value, previous);
      }
    }
    return true;
  }, grouped);
}
function applyUseScale(ids, scale, angle) {
  if (!admitted || !state.editing || !ids.length) return;
  snapshot();
  editAndRemap(() => {
    for (const id of ids) {
      const hit = resolve(state.doc, id);
      if (!hit) continue;
      const [a, b] = span(hit.list, hit.index);
      for (let i = a; i < b; i++) {
        if (hit.list[i][0] === "USE" && scale != null) hit.list[i][3] = scale;
      }
      if (angle != null) setRotate(state.doc, id, Math.round(angle / 360 * 1024));
    }
    return true;
  });
  refresh("Edited.");
}

let linePicker;
function closeStylePops() {
  linePicker?.close();
  $("char-pop")?.remove();
}
function placeStylePop(pop, anchor) {
  if (!pop.isConnected) document.body.append(pop);
  const r = anchor.getBoundingClientRect();
  const w = pop.offsetWidth, h = pop.offsetHeight;
  let left = r.left, top = r.bottom + 4;
  if (left + w > innerWidth - 8) left = Math.max(8, innerWidth - w - 8);
  if (pop.id === "line-pop" || pop.id === "palette-pop") {
    const above = r.top - 4, below = innerHeight - top;
    const opensAbove = h > below - 8 && above > below;
    const inset = opensAbove ? innerHeight - above : top;
    pop.style.maxHeight = `min(34rem, calc(100dvh - ${inset + 8}px))`;
    pop.style.bottom = opensAbove ? `${inset}px` : "auto";
    pop.style.top = opensAbove ? "auto" : `${top}px`;
  } else {
    if (top + h > innerHeight - 8) top = Math.max(8, r.top - h - 4);
    pop.style.top = `${top}px`;
  }
  pop.style.left = `${left}px`;
}
function styleCostLabel() {
  let plan;
  try { plan = planCardLineStyle(state.lineStyle); }
  catch { return ""; }
  const n = paletteBytes(plan.ops, strokeStyleOps({ sel: plan.sel }));
  return n ? `${n} B` : "";
}
function paintStrokeChips() {
  linePicker?.refresh();
  const cost = $("stroke-cost");
  const label = styleCostLabel();
  cost.hidden = !label;
  cost.textContent = label;
  $("dash-phase").hidden = !hasDashPattern();
  $("line-offset").value = state.dashoff || 0;
  if ($("line-cap")) $("line-cap").value = String(state.lineCap || 0);
  if ($("line-join")) $("line-join").value = String(state.lineJoin || 0);
  if ($("width") && !state.syncingStyle && $("width").value !== "" && document.activeElement !== $("width"))
    $("width").value = String(state.width || 1);
}
// Rows whose only selectors are being replaced can be reused or removed in the same undo step.
function replaceableLineRows() {
  const replaced = new Set();
  for (const id of state.selected) {
    const hit = resolve(state.doc, id);
    if (hit?.op?.[0] !== "PUSH") continue;
    const [a, b] = span(hit.list, hit.index);
    for (let i = a + 1; i < b - 1; i++) {
      const op = hit.list[i];
      if (op[0] === "LSTYLE" && lineStyleRow(op[1]) != null) replaced.add(op);
    }
  }
  const rows = new Set([...replaced].map(op => lineStyleRow(op[1])));
  if (rows.size) {
    keepRowsUsedElsewhere(state.doc.canvas?.ops, replaced, rows);
    for (const chunk of state.doc.chunks) keepRowsUsedElsewhere(chunk.ops, replaced, rows);
    for (const slice of state.clipboard?.slices || []) keepRowsUsedElsewhere(slice, replaced, rows);
  }
  return rows;
}

function commitLineStyle(spec) {
  if (!state.editing || !admitted) return false;
  const header = paletteHost(state.doc);
  const rows = replaceableLineRows();
  let plan, retained, explicitSolid = false;
  try {
    // Plan against the header without rows that this edit can replace, so a full card can reuse them.
    retained = rows.size ? header.ops.filter(op => op[0] !== "SSTYLE" || !rows.has(op[1])) : undefined;
    const planFor = (explicit = false) => rows.size ? lineStylePlan({ canvas: { ops: retained } }, spec, explicit) : planCardLineStyle(spec, explicit);
    plan = planFor();
    if (plan.ops.length && !header) throw Error("This card has no header for a line style.");
    // The encoder omits LSTYLE 0. Only an inherited selector needs an explicit solid row.
    if (plan.sel == null) {
      explicitSolid = state.selected.some(id => {
        const hit = resolve(state.doc, id);
        return hit?.op && styleBefore(hit.list, lineStyleStart(hit.list, hit.index)).LSTYLE != null;
      });
      if (explicitSolid) plan = planFor(true);
    }
    if (!plan.ops.length) rows.delete(lineStyleRow(plan.sel));
    if (rows.size) {
      retained = header.ops.filter(op => op[0] !== "SSTYLE" || !rows.has(op[1]));
    }
  } catch (error) { setStatus(error.message); return false; }
  state.lineStyle = plan.sel == null ? null : spec;
  state.dash = [];
  state.markers = [0, 0, 14];
  state.dashoff = 0;
  snapshotToolStyle();
  if (state.selected.length) {
    snapshot();
    if (rows.size) header.ops = retained;
    commitPaletteOps(plan.ops);
    applyStrokeStyle(state.selected, "LSTYLE", plan.sel, explicitSolid);
    refresh("Edited.");
  }
  paintStrokeChips();
  return true;
}

function commitStrokeChange() {
  if (state.syncingStyle || !admitted || !state.editing) return;
  snapshotToolStyle();
  if (state.selected.length) {
    snapshot();
    applyStrokeStyle(state.selected, "CAPJOIN", capjoinValue());
    refresh("Edited.");
  }
  paintStrokeChips();
}
function snapshotToolStyle() {
  if (state.syncingStyle || state.savedDefaults || state.tool === "select" || state.tool === "eyedrop") return;
  state.toolStyle[state.tool] = {
    width: state.width, lineStyle: state.lineStyle, dash: (state.dash || []).slice(), dashoff: state.dashoff,
    lineCap: state.lineCap, lineJoin: state.lineJoin, markers: [...(state.markers || [0, 0, 14])],
    textSize: state.textSize, textFont: state.textFont, textWidth: state.textWidth,
    textBold: state.textBold, textStyle: state.textStyle, textAlign: state.textAlign,
    textItalic: state.textItalic, iconScale: state.iconScale, iconAngle: state.iconAngle,
  };
}
function restoreToolStyle(id) {
  const s = state.toolStyle[id];
  if (!s) return;
  state.width = s.width;
  state.lineStyle = s.lineStyle ?? null;
  state.dash = (s.dash || []).slice();
  state.dashoff = s.dashoff || 0;
  state.lineCap = s.lineCap || 0;
  state.lineJoin = s.lineJoin || 0;
  state.markers = [...(s.markers || [0, 0, 14])];
  state.textSize = s.textSize;
  state.textFont = s.textFont;
  state.textWidth = s.textWidth;
  state.textBold = s.textBold;
  state.textStyle = s.textStyle;
  state.textAlign = s.textAlign ?? 0;
  state.textItalic = !!s.textItalic;
  state.iconScale = s.iconScale ?? 16;
  state.iconAngle = s.iconAngle ?? 0;
}
function setMixed(el, mixed, value) {
  if (!el) return;
  if (el.type === "checkbox") {
    el.indeterminate = mixed;
    if (!mixed) el.checked = !!value;
    return;
  }
  if (mixed) {
    if (el.tagName === "SELECT") el.value = "";
    else { el.value = ""; el.placeholder = "Mixed"; }
  } else {
    el.placeholder = "";
    el.value = String(value);
  }
}
// While something is selected the chips and options bar show (and edit) its
// style; the drawing defaults are stashed and come back when it is deselected.
const STYLE_KEYS = ["stroke", "fill", "fillPfx", "width", "lineStyle", "dash", "dashoff", "lineCap", "lineJoin", "markers", "textSize", "textFont",
  "textWidth", "textBold", "textAlign", "textItalic", "textStyle", "iconScale", "iconAngle"];
function captureStyle() {
  return Object.fromEntries(STYLE_KEYS.map(k => [k, Array.isArray(state[k]) ? state[k].slice() : state[k]]));
}
function applyStyleState(s) {
  for (const k of STYLE_KEYS) if (k in s) state[k] = Array.isArray(s[k]) ? s[k].slice() : s[k];
}
function clearMixed() {
  state.mixedPaint = null;
  for (const id of ["width", "icon-scale", "icon-angle", "text-size", "text-width"]) { const el = $(id); if (el) el.placeholder = ""; }
}
function restoreDrawDefaults() {
  if (!state.savedDefaults) { paintSwatches(); return; }
  applyStyleState(state.savedDefaults);
  state.savedDefaults = null;
  clearMixed();
  state.syncingStyle = true;
  paintSwatches();
  paintStrokeChips();
  syncTextOptions();
  if ($("width")) $("width").value = String(state.width || 1);
  state.syncingStyle = false;
}
function syncFromSelection() {
  if (!state.selected.length && !state.inspected) $("popover").hidden = true;
  if (cellInput && !selectedTable()) closeCellEditor(true);
  syncTableSection();
  syncMapSection();
  syncNewToolOptions();
  syncChartSection();
  if (!state.selected.length) { restoreDrawDefaults(); return; }
  const styles = state.selected.map(collectObjectStyle).filter(Boolean);
  if (!styles.length) return;
  if (!state.savedDefaults) state.savedDefaults = captureStyle();
  const mixed = key => styles.some(s => JSON.stringify(s[key]) !== JSON.stringify(styles[0][key]));
  const first = styles[0];
  state.syncingStyle = true;
  const strokeOf = s => s.isText ? (s.TCOLOR ?? s.STROKE ?? 1) : (s.STROKE ?? 1);
  state.stroke = strokeOf(first);
  state.fill = first.FILL ?? 0;
  state.fillPfx = first.pfx.get(state.fill - 1) ?? null;
  state.mixedPaint = {
    stroke: styles.some(s => strokeOf(s) !== strokeOf(first)),
    fill: styles.some(s => (s.FILL ?? 0) !== (first.FILL ?? 0)),
  };
  paintSwatches();
  state.width = first.WIDTH || 1;
  state.lineStyle = first.LSTYLE == null ? null : specFromOps(paletteHost(state.doc)?.ops, first.LSTYLE);
  state.dash = (first.DASH || []).slice();
  state.dashoff = first.DASHOFF || 0;
  state.lineCap = (first.CAPJOIN || 0) & 3;
  state.lineJoin = ((first.CAPJOIN || 0) >> 2) & 3;
  state.markers = (first.MARKERS || [0, 0, 14]).slice();
  state.textSize = first.TSIZE;
  state.textFont = first.FONT;
  state.textWidth = first.WIDTH || 1;
  state.textBold = (first.WIDTH || 1) >= 3;
  state.textAlign = first.TALIGN & 3;
  state.textItalic = ITALIC_FACES.has(first.FONT) && (first.FONT === 7 || first.FONT === 8);
  if (first.iconScale != null) state.iconScale = first.iconScale;
  if (first.iconAngle != null) state.iconAngle = first.iconAngle;
  paintStrokeChips();
  syncTextOptions();
  setMixed($("width"), mixed("WIDTH"), first.WIDTH);
  const icons = styles.filter(s => s.iconScale != null);
  if (icons.length) {
    setMixed($("icon-scale"), icons.some(s => s.iconScale !== icons[0].iconScale), icons[0].iconScale);
    setMixed($("icon-angle"), icons.some(s => s.iconAngle !== icons[0].iconAngle), icons[0].iconAngle ?? 0);
  }
  setMixed($("text-size"), mixed("TSIZE"), first.TSIZE);
  setMixed($("text-width"), mixed("WIDTH"), first.WIDTH);
  setMixed($("text-align"), mixed("TALIGN") || ((first.TALIGN & 3) !== first.TALIGN && styles.some(s => (s.TALIGN & 3) !== (first.TALIGN & 3))), first.TALIGN & 3);
  state.syncingStyle = false;
}
function updateSelectActions() {
  const n = state.selected.length;
  const hits = state.selected.map(id => resolve(state.doc, id)).filter(hit => hit?.op);
  const canUngroup = n === 1 && hits[0]?.op[0] === "PUSH";
  const hide = (id, off) => { if ($(id)) $(id).hidden = !!off; };
  hide("arrange-section", n === 0);
  hide("edit-section", n === 0);
  hide("align-set", n < 2);
  hide("dist-set", n < 3);
  hide("opt-group", n < 2);
  hide("opt-ungroup", !canUngroup);
}
function alignSelection(edge) {
  if (state.selected.length < 2 || !admitted) return;
  snapshot();
  const map = boxes(state.doc);
  const items = state.selected.map(id => [id, map.get(id)]).filter(([, b]) => b);
  if (items.length < 2) return;
  let ux = Infinity, uy = Infinity, ur = -Infinity, ub = -Infinity;
  for (const [, b] of items) {
    ux = Math.min(ux, b.x); uy = Math.min(uy, b.y);
    ur = Math.max(ur, b.x + b.w); ub = Math.max(ub, b.y + b.h);
  }
  for (const [id, b] of items) {
    let dx = 0, dy = 0;
    if (edge === "left") dx = ux - b.x;
    else if (edge === "right") dx = ur - (b.x + b.w);
    else if (edge === "center") dx = (ux + ur) / 2 - (b.x + b.w / 2);
    else if (edge === "top") dy = uy - b.y;
    else if (edge === "bottom") dy = ub - (b.y + b.h);
    else if (edge === "middle") dy = (uy + ub) / 2 - (b.y + b.h / 2);
    if (dx || dy) nudge(state.doc, [id], Math.round(dx), Math.round(dy));
  }
  refresh("Edited.");
}
function distributeSelection(axis) {
  if (state.selected.length < 3 || !admitted) return;
  snapshot();
  const map = boxes(state.doc);
  const items = state.selected.map(id => [id, map.get(id)]).filter(([, b]) => b);
  if (items.length < 3) return;
  items.sort((a, b) => axis === "x" ? a[1].x - b[1].x : a[1].y - b[1].y);
  const first = items[0][1], last = items.at(-1)[1];
  const start = axis === "x" ? first.x + first.w / 2 : first.y + first.h / 2;
  const end = axis === "x" ? last.x + last.w / 2 : last.y + last.h / 2;
  const step = (end - start) / (items.length - 1);
  for (let i = 1; i < items.length - 1; i++) {
    const b = items[i][1];
    const cur = axis === "x" ? b.x + b.w / 2 : b.y + b.h / 2;
    const d = Math.round(start + step * i - cur);
    if (d) nudge(state.doc, [items[i][0]], axis === "x" ? d : 0, axis === "x" ? 0 : d);
  }
  refresh("Edited.");
}
function openCharPop() {
  closeStylePops();
  const pop = document.createElement("div");
  pop.id = "char-pop";
  pop.setAttribute("role", "listbox");
  pop.setAttribute("aria-label", "Characters");
  const face = state.textFont || 0;
  const extra = face === 15 || face === 16 || face === 17 || face === 19
    ? " !\"#$%&'()*+,-./0123456789:<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~"
    : TEXT_CHARS;
  for (const ch of extra) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = ch;
    btn.title = ch;
    btn.addEventListener("click", () => {
      const input = $("label");
      const start = input.selectionStart ?? input.value.length;
      const end = input.selectionEnd ?? start;
      input.value = input.value.slice(0, start) + ch + input.value.slice(end);
      input.focus();
      input.setSelectionRange(start + ch.length, start + ch.length);
      closeStylePops();
    });
    pop.append(btn);
  }
  placeStylePop(pop, $("text-chars"));
}
function bindStrokeStyle() {
  let storage;
  try { storage = window.localStorage; } catch { /* Private windows can disable storage. */ }
  linePicker = mountLinePicker($("line-style"), {
    api: state.api, getDoc: () => state.doc, storage, getStyle: () => state.lineStyle, getWidth: () => state.width,
    commitStyle: commitLineStyle, commitWidth(value) {
      $("width").value = value;
      $("width").dispatchEvent(new Event("change"));
    },
    closePops: closeStylePops, placePop: placeStylePop,
  });
  $("line-offset").addEventListener("change", ev => {
    if (!admitted || !state.editing || !hasDashPattern() || !ev.target.reportValidity()) return;
    state.dashoff = ev.target.valueAsNumber;
    snapshotToolStyle();
    if (state.selected.length) {
      snapshot();
      applyStrokeStyle(state.selected, "DASHOFF", state.dashoff);
      refresh("Edited.");
    }
    paintStrokeChips();
  });
  $("line-cap").addEventListener("change", () => {
    state.lineCap = Number($("line-cap").value) || 0;
    commitStrokeChange();
  });
  $("line-join").addEventListener("change", () => {
    state.lineJoin = Number($("line-join").value) || 0;
    commitStrokeChange();
  });
  document.addEventListener("pointerdown", ev => {
    if (!ev.target.closest("#line-pop, #line-style, #char-pop, #text-chars")) closeStylePops();
  }, true);
  paintStrokeChips();
  $("opt-dup")?.addEventListener("click", () => $("duplicate").click());
  $("opt-delete")?.addEventListener("click", () => $("delete").click());
  $("opt-group")?.addEventListener("click", () => $("group").click());
  $("opt-ungroup")?.addEventListener("click", () => $("ungroup").click());
  $("opt-back")?.addEventListener("click", () => $("back").click());
  $("opt-forward")?.addEventListener("click", () => $("forward").click());
  for (const btn of document.querySelectorAll("#arrange-section [data-align]")) {
    btn.addEventListener("click", () => alignSelection(btn.dataset.align));
  }
  for (const btn of document.querySelectorAll("#arrange-section [data-dist]")) {
    btn.addEventListener("click", () => distributeSelection(btn.dataset.dist));
  }
  for (const btn of document.querySelectorAll("#text-section [data-halign]")) {
    btn.addEventListener("click", () => {
      state.textAlign = (state.textAlign & ~3) | (Number(btn.dataset.halign) || 0);
      snapshotToolStyle();
      syncTextOptions();
      applyTextToSelection();
    });
  }
  for (const btn of document.querySelectorAll("#text-section [data-valign]")) {
    btn.addEventListener("click", () => {
      state.textAlign = (state.textAlign & 3) | ((Number(btn.dataset.valign) || 0) << 2);
      snapshotToolStyle();
      syncTextOptions();
      applyTextToSelection();
    });
  }
  $("icon-scale")?.addEventListener("change", () => {
    if (state.syncingStyle) return;
    state.iconScale = Math.max(1, Number($("icon-scale").value) || 16);
    snapshotToolStyle();
    if (state.selected.length) applyUseScale(state.selected, state.iconScale, null);
  });
  $("icon-angle")?.addEventListener("change", () => {
    if (state.syncingStyle) return;
    state.iconAngle = Number($("icon-angle").value) || 0;
    snapshotToolStyle();
    if (state.selected.length) applyUseScale(state.selected, null, state.iconAngle);
  });
  $("text-chars")?.addEventListener("click", ev => {
    ev.stopPropagation();
    $("char-pop") ? closeStylePops() : openCharPop();
  });
}


// A 2D dimension is ordinary drawing commands (extension lines, a measured
// label and arrowheads). XOP 64 only annotates a preceding M3_DRAW, so it
// cannot stand alone on a flat card.
function dimOps(a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const len = Math.hypot(dx, dy) || 1;
  const ox = (-dy / len) * 16, oy = (dx / len) * 16;
  const loc = q => [Math.round(q[0] - a[0]), Math.round(q[1] - a[1])];
  const a2 = [a[0] + ox, a[1] + oy], b2 = [b[0] + ox, b[1] + oy];
  const mid = [(a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2];
  const ux = dx / len, uy = dy / len, ah = 6;
  const arrow = (tip, inward) => {
    const tx = tip[0] + ux * inward * ah, ty = tip[1] + uy * inward * ah;
    return [
      ["MOVE", loc([tx - uy * 3, ty + ux * 3])],
      ["LINE", loc(tip)],
      ["LINE", loc([tx + uy * 3, ty - ux * 3])],
    ];
  };
  return objectOps(Math.round(a[0]), Math.round(a[1]), 0, [
    ["STROKE", state.stroke || 1], ["FILL", 0], ["WIDTH", Math.max(1, state.width || 1)], ...strokeStyleOps({markers:false}),
    ["MOVE", loc(a)], ["LINE", loc(a2)],
    ["MOVE", loc(b)], ["LINE", loc(b2)],
    ["MOVE", loc(a2)], ["LINE", loc(b2)],
    ...arrow(a2, 1), ...arrow(b2, -1),
    ["TSIZE", 12], ["TCOLOR", state.stroke || 1], ["TALIGN", 1],
    ["TEXT", loc(mid), String(Math.round(len))],
  ]);
}

function lineOps(a,b,arrow,control=null) {
  const local=p=>[p[0]-a[0],p[1]-a[1]];
  const shaft = control
    ? [["P_MOVE",[0,0]],["P_QUAD",[control && local(control),local(b)]],["P_END",2]]
    : [["MOVE",[0,0]],["LINE",local(b)]];
  return objectOps(a[0],a[1],0,[["STROKE",state.stroke],["FILL",0],["WIDTH",state.width],...strokeStyleOps(),...shaft]);
}

function fillOps(paint = state.fill) {
  const ops = [["FILL", paint]];
  if (state.fillPfx?.[1] === paint - 1) ops.push(state.fillPfx.slice());
  return ops;
}

function boxOps(a, b, kind) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  const w = Math.max(1, Math.abs(b[0] - a[0])), h = Math.max(1, Math.abs(b[1] - a[1]));
  const inner = [["STROKE", state.stroke], ...fillOps(), ["WIDTH", state.width], ...strokeStyleOps({markers:false})];
  if (kind === "ellipse") inner.push(["ELLIPSE", [0, 0], Math.max(1, Math.trunc(w / 2)), Math.max(1, Math.trunc(h / 2))]);
  else inner.push(["RECT", [Math.trunc(-w / 2), Math.trunc(-h / 2)], w, h]);
  return objectOps(x + w / 2, y + h / 2, 0, inner);
}

function polygonPoints(a, b) {
  const n = Math.max(3, Math.min(12, state.polySides || 5));
  const star = !!state.polyStar;
  const r = Math.max(4, Math.hypot(b[0] - a[0], b[1] - a[1]));
  const start = Math.atan2(b[1] - a[1], b[0] - a[0]);
  const count = star ? n * 2 : n;
  const pts = [];
  for (let i = 0; i < count; i++) {
    const rr = star && i % 2 ? r * (state.polyInner || 0.45) : r;
    const t = start + (i * 2 * Math.PI) / count;
    pts.push([Math.round(Math.cos(t) * rr), Math.round(Math.sin(t) * rr)]);
  }
  return pts;
}
function linkOps(a, b) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  const w = Math.max(8, Math.round(Math.abs(b[0] - a[0]))), h = Math.max(8, Math.round(Math.abs(b[1] - a[1])));
  const action = Number($("link-action")?.value) || 0;
  const target = ($("link-target")?.value || "").trim() || (action === 1 ? "1" : action ? "0" : "https://github.com/mattdrum/Scribe");
  return objectOps(Math.round(x + w / 2), Math.round(y + h / 2), 0, [["LINK", [-Math.trunc(w / 2), -Math.trunc(h / 2)], w, h, action, target]]);
}
function fieldOps(a, b) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  let w = Math.round(Math.abs(b[0] - a[0])), h = Math.round(Math.abs(b[1] - a[1]));
  if (w < 30 || h < 12) { w = 160; h = 24; }
  const label = $("label").value.trim() || "Call sign";
  const tsize = Math.max(8, Math.min(16, Math.round(h * 0.45)));
  return objectOps(x, y, 0, [
    ["STROKE", state.stroke || 1], ...fillOps(), ["WIDTH", 1], ["RECT", [0, 0], w, h],
    ["TSIZE", tsize], ["TCOLOR", state.stroke || 1], ["TALIGN", 0], ["TEXT", [0, -4], label],
  ]);
}

function tableOps(a, b) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  const rows = state.tableRows || 3, cols = state.tableCols || 3;
  let w = Math.abs(b[0] - a[0]), h = Math.abs(b[1] - a[1]);
  if (w < 24 || h < 12) { w = cols * 60; h = rows * 22; }
  const flags = (state.tableHeader === false ? 0 : 1) | (state.tableZebra ? 2 : 0);
  const data = tableData(rows, cols, w, h, flags);
  const tsize = Math.max(8, Math.min(40, Math.round(data[2] * 0.55)));
  const fill = state.fill === 0 || state.fill == null ? 4 : state.fill;
  return objectOps(x, y, 0, [
    ["STROKE", state.stroke || 1], ...fillOps(fill), ["WIDTH", Math.max(1, state.width || 1)],
    ["TSIZE", tsize], ["TCOLOR", 1], ["TABLE", [0, 0], data],
  ]);
}

function mapViewOps(a, b) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  let w = Math.round(Math.abs(b[0] - a[0])), h = Math.round(Math.abs(b[1] - a[1]));
  if (w < 40 || h < 30) { w = 320; h = 200; }
  const c = state.mapPlace || DEFAULT_PLACE;
  return [["MAPVIEW", [Math.round(x), Math.round(y)], w, h, ...boundsFor(c.lat, c.lon, c.spanLat, w, h), 0, 0]];
}

function placeClick(p) {
  const label = $("label").value.trim();
  if (state.tool === "text") {
    if (!label) { setStatus("Type the text first."); return; }
    finishDraw(objectOps(p[0], p[1], 0, [
      ["FONT", state.textFont || 0],
      ["WIDTH", Math.max(1, state.textWidth || 1)],
      ["TSIZE", state.textSize], ["TCOLOR", state.stroke || 1], ["TALIGN", state.textAlign ?? 5], ["TEXT", [0, (state.textAlign ?? 5) >> 2 ? 0 : 4], label],
    ]));
    return;
  }
  if (state.tool === "icon") {
    finishDraw(objectOps(p[0], p[1], Math.round((state.iconAngle || 0) / 360 * 1024), [
      ["WIDTH", state.width], ["STROKE", state.stroke], ...fillOps(),
      ...lineStyleOps(), ["USE", state.icon, [0, 0], state.iconScale || 16],
    ]));
    return;
  }
  if (state.tool === "pin") {
    let map = findMap(state.doc, state.page);
    const extra = [];
    if (!map) {
      map = defaultMap([40, 40]);
      extra.push(map);
    }
    const [lat, lon] = lonLat(map, p[0], p[1]);
    const sym = state.icon >= 512 ? state.icon : 512;
    finishDraw(extra.concat([["PUSH"], ["TSIZE", 12], ["TCOLOR", state.stroke || 1], ["GEOMARK", lat, lon, sym, uniquePinLabel(label || "pin")], ["POP"]]));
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
    finishDraw(objectOps(p[0], p[1], 0, [["QR", [-36, -36], 3, 1, label || "K2XYZ"]]));
    return;
  }
  if (state.tool === "image") placeImage(p);
}

async function placeImage(p) {
  const file = $("image-file").files && $("image-file").files[0];
  if (!file) { setStatus("Choose an image file, then click the page."); return; }
  let bytes;
  try {
    // Hex costs two UTF-8 bytes per image byte, before editor JSON overhead.
    bytes = await readFileBytes(file, Math.floor(MAX_INPUT_BYTES / 2) - 4096);
  } catch (err) {
    setStatus(String(err.message || err));
    return;
  }
  const [w, h] = pngSize(bytes);
  const scale = Math.min(1, 180 / Math.max(w, h, 1));
  const dw = Math.max(1, Math.round(w * scale));
  const dh = Math.max(1, Math.round(h * scale));
  const codec = bytes[0] === 0x89 ? 1 : 2;
  finishDraw(objectOps(p[0], p[1], 0, [["IMAGE", [Math.trunc(-dw / 2), Math.trunc(-dh / 2)], dw, dh, codec, { $hex: toHex(bytes) }]]));
}

function placeArc(pts, pie = false) {
  const [c, s, e] = pts;
  const r = Math.max(1, Math.hypot(s[0] - c[0], s[1] - c[1]));
  const ang = (q) => Math.atan2(q[1] - c[1], q[0] - c[0]);
  let sweep = ang(e) - ang(s);
  if (sweep < 0) sweep += Math.PI * 2;
  const u = (a) => Math.round(a / (Math.PI * 2) * 1024);
  finishDraw(objectOps(c[0], c[1], 0, [
    // A pie is a filled wedge: use the fill colour, or the stroke colour when there is no fill.
    ["STROKE", state.stroke], ...fillOps(pie ? (state.fill || state.stroke || 1) : 0), ["WIDTH", state.width], ...strokeStyleOps({ markers: !pie }),
    [pie ? "PIE" : "ARC", [0, 0], Math.round(r), u(ang(s)), Math.max(1, u(sweep))],
  ]));
}

function finishPoly() {
  if (!["polyline", "pen", "path", "curve", "textpath"].includes(state.tool)) return;
  if (state.points.length < 2) { setStatus("Add at least two points."); return; }
  const pts = state.points;
  let sx = 0, sy = 0;
  for (const p of pts) { sx += p[0]; sy += p[1]; }
  const cx = sx / pts.length, cy = sy / pts.length;
  const local = pts.map((p) => [Math.round(p[0] - cx), Math.round(p[1] - cy)]);
  if (state.tool === "curve" || state.tool === "textpath") {
    const even = local.map(([x, y]) => [Math.round(x / 2) * 2, Math.round(y / 2) * 2]);
    const closed = state.tool === "curve" && $("curve-closed")?.checked && even.length > 2;
    const path = [["P_MOVE", even[0]], [closed ? "P_CATMULL_CL" : "P_CATMULL", even.slice(1)]];
    if (state.tool === "textpath") {
      const label = $("label").value.trim();
      if (!label) { setStatus("Type the text first."); return; }
      finishDraw(objectOps(cx, cy, 0, [["TSIZE", state.textSize], ["TCOLOR", state.stroke || 1], ["FONT", state.textFont || 0], ...path, ["TEXTPATH", 1, 0, label]]));
    } else {
      finishDraw(objectOps(cx, cy, 0, [["STROKE", state.stroke], ...fillOps(closed ? state.fill : 0), ["WIDTH", state.width], ...strokeStyleOps(),
        ...path, ["P_END", closed ? 3 : 2]]));
    }
    return;
  }
  if (state.tool === "pen") {
    // Cubic Bézier through the anchors. A dragged handle is the outgoing control; the matching
    // incoming control is its mirror. Anchors without handles get controls on the segment.
    const out = state.penOut || [];
    const inn = i => {
      const o = out[i];
      if (!o) return null;
      return [2 * pts[i][0] - o[0], 2 * pts[i][1] - o[1]];
    };
    const L = q => [Math.round(q[0] - cx), Math.round(q[1] - cy)];
    const path = [["P_MOVE", L(pts[0])]];
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1];
      let c1 = out[i], c2 = inn(i + 1);
      if (!c1 && !c2) { path.push(["P_LINE", L(b)]); continue; }
      c1 = c1 || [a[0] + (b[0] - a[0]) / 3, a[1] + (b[1] - a[1]) / 3];
      c2 = c2 || [b[0] - (b[0] - a[0]) / 3, b[1] - (b[1] - a[1]) / 3];
      path.push(["P_CUBIC", [L(c1), L(c2), L(b)]]);
    }
    state.penOut = [];
    finishDraw(objectOps(cx, cy, 0, [["STROKE", state.stroke], ["FILL", 0], ["WIDTH", state.width], ...strokeStyleOps(),
      ...path, ["P_END", 2]]));
    return;
  }
  if (state.tool === "path") {
    let map = findMap(state.doc, state.page);
    const head = [];
    if (!map) {
      map = defaultMap([40, 40]);
      head.push(map);
    }
    const geo = pts.map((p) => lonLat(map, p[0], p[1]));
    finishDraw(head.concat([
      ["PUSH"],
      // A route reads over busy basemaps: bold, and red unless a colour other than black was chosen.
      ["STROKE", state.stroke === 1 ? 5 : state.stroke], ["FILL", 0], ["WIDTH", Math.max(5, state.width)], ...strokeStyleOps(),
      ["GEOPATH", 0, [0, geo]],
      ["POP"],
    ]));
    return;
  }
  finishDraw(objectOps(cx, cy, 0, [
    ["STROKE", state.stroke], ...fillOps(state.closePoly ? state.fill : 0), ["WIDTH", state.width], ...strokeStyleOps(),
    [state.closePoly ? "POLYGON" : "POLYLINE", local],
  ]));
}

// Keep the actual buttons attached while an inspector blur commits an edit.
// Replacing the button between pointerdown and click loses the user's selection.
const treeRows = new WeakMap();

function renderTree() {
  function sync(parent, nodes, depth) {
    let cursor = parent.firstElementChild;
    for (const node of nodes) {
      const key = node.data || node.op || state.doc.chunks[node.chunk];
      let row = treeRows.get(key);
      if (!row) {
        row = createTreeRow(node.kind);
        treeRows.set(key, row);
      }
      const { wrap, line, eye, children } = row;
      line.style.paddingLeft = `${8 + depth * 12}px`;
      line.dataset.id = node.id;
      line.setAttribute("aria-selected", String(state.selected.includes(node.id) || state.inspected === node.id));
      const values = [state.doc.names?.[node.id] || node.name, node.args || "", node.bytes ? node.bytes + " B" : ""];
      values.forEach((value, i) => {
        if (line.children[i].textContent !== value) line.children[i].textContent = value;
      });
      if (eye) eye.textContent = state.hidden.has(node.id) ? "show" : "hide";
      if (wrap !== cursor) parent.insertBefore(wrap, cursor);
      cursor = wrap.nextElementSibling;
      sync(children, state.schematics.groups.get(node.id)?.children || node.children || [], depth + 1);
    }
    while (cursor) {
      const next = cursor.nextElementSibling;
      cursor.remove();
      cursor = next;
    }
  }
  sync($("tree"), state.doc ? state.treeRoots || [] : [], 0);
  renderLayers();
  renderTimeline();
}

function createTreeRow(kind) {
  const wrap = document.createElement("div");
  const row = document.createElement("div");
  const children = document.createElement("div");
  row.className = "node";
  const line = document.createElement("button");
  line.type = "button";
  line.className = "node-line";
  line.innerHTML = '<span class="op"></span><span class="args"></span><span class="cost"></span>';
  const detail = kind === "component" || kind === "net";
  line.disabled = kind === "chunk";
  if (line.disabled) line.dataset.reason = "Select a command inside this chunk";
  line.draggable = !detail && kind !== "chunk";
  line.onclick = ev => {
    if (kind === "chunk") return;
    if (detail) { inspectDetail(line.dataset.id); return; }
    if (ev.shiftKey) toggleSelect(line.dataset.id);
    else selectOnly(line.dataset.id);
  };
  line.ondragstart = ev => ev.dataTransfer.setData("text/plain", line.dataset.id);
  line.ondragover = ev => ev.preventDefault();
  line.ondrop = ev => {
    ev.preventDefault();
    const from = ev.dataTransfer.getData("text/plain");
    if (detail || !from || from === line.dataset.id || isLocked(from)) return;
    snapshot();
    editAndRemap(() => moveBefore(from, line.dataset.id));
    refresh("Edited.");
  };
  let eye;
  if (kind !== "chunk" && !detail) {
    eye = document.createElement("button");
    eye.type = "button";
    eye.className = "eye";
    eye.title = "Hide or show in the receiver picture";
    eye.onclick = () => {
      const id = line.dataset.id;
      snapshot();
      if (state.hidden.has(id)) state.hidden.delete(id);
      else state.hidden.add(id);
      state.dirty = true;
      refresh("Edited.");
    };
    row.append(eye);
  }
  row.append(line);
  wrap.append(row, children);
  return { wrap, line, eye, children };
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
  return true;
}

// Each row describes consecutive operands in the wire command. Coordinates and
// point lists are expanded separately, so editing one vertex preserves its peers.
const dims = ["Shape width", "Shape height"];
const propertyLabels = {
  RECT: [null, ...dims], RRECT: [null, ...dims, "Corner radius"],
  CLIPRECT: [null, ...dims], IMAGE: [null, ...dims], CHART: [null, ...dims, "Dataset", "Chart style"],
  CIRCLE: [null, "Radius"], ELLIPSE: [null, "Horizontal radius", "Vertical radius"],
  ARC: [null, "Radius", "Start angle", "Sweep angle"], PIE: [null, "Radius", "Start angle", "Sweep angle"],
  QR: [null, "Module size", "Error correction", "QR content"], TEXT: [null, "Text"],
  FIELD: [null, "Field number"], GEOMARK: ["Latitude (1/100000°)", "Longitude (1/100000°)", "Waypoint symbol", "Text"],
  MAPVIEW: [null, ...dims, "North latitude", "West longitude", "South latitude", "East longitude", "Projection", "Basemap"],
  MOVE: [], LINE: [], POLYLINE: [], POLYGON: [], USE: [],
  TRANSLATE: ["X", "Y"], SCALE: ["Horizontal scale (256 = 1×)", "Vertical scale (256 = 1×)"],
  DASHOFF: ["Dash offset"], ROTATE: ["Rotation (1/1024 turn)"], MARKERS: ["Start marker", "End marker", "Marker size"],
  COLOR: ["Palette slot", "Red", "Green", "Blue"], COLORA: ["Palette slot", "Red", "Green", "Blue", "Alpha"],
  STROKE: ["Stroke"], FILL: ["Fill"], WIDTH: ["Stroke width"], TSIZE: ["Text size"], TCOLOR: ["Text colour"],
  FONT: ["Font"], TALIGN: ["Text alignment"], ALPHA: ["Opacity (0–255)"],
};

const initialPaint = { STROKE: 1, FILL: 0, WIDTH: 1, TSIZE: 20, TCOLOR: 1, FONT: 0, TALIGN: 0 };

// D chunks start with a fresh drawing state. PUSH/POP also scope colours and fonts.
function paintBefore(list, index) {
  let paint = { ...initialPaint };
  const stack = [];
  for (const op of list.slice(0, index)) {
    if (op[0] === "PUSH") stack.push({ ...paint });
    else if (op[0] === "POP" && stack.length) paint = stack.pop();
    else if (Object.hasOwn(paint, op[0])) paint[op[0]] = op[1];
  }
  return paint;
}

function changePaint(list, index, key, value, previous) {
  let before = index - 1, after = index + 1;
  while (before >= 0 && Object.hasOwn(initialPaint, list[before][0]) && list[before][0] !== key) before--;
  while (after < list.length && Object.hasOwn(initialPaint, list[after][0]) && list[after][0] !== key) after++;
  const restores = list[after]?.[0] === key || list[after]?.[0] === "POP" || after === list.length;
  if (!restores) list.splice(index + 1, 0, [key, previous]);
  if (list[before]?.[0] === key) list[before][1] = value;
  else list.splice(index, 0, [key, value]);
  return true;
}

// Size, position and angle of the selection: X, Y, W, H, rotation and radius.
// Each field commits on Enter and on blur; values are whole canvas units.
function renderGeometryFields(host, id) {
  const box = boxes(state.doc).get(id);
  if (!box) return;
  const slice = sliceOf(id);
  const rot = slice.find(op => op[0] === "ROTATE");
  const circle = slice.find(op => op[0] === "CIRCLE");
  const grid = document.createElement("div");
  grid.className = "props-geom";
  grid.id = "props-geom";
  const deg = rot ? Math.round(((rot[1] || 0) / 1024 * 360) * 10) / 10 % 360 : null;
  const items = [
    ["X", Math.round(box.x), "x"], ["Y", Math.round(box.y), "y"],
    ["W", Math.round(box.w), "w"], ["H", Math.round(box.h), "h"],
  ];
  if (rot) items.push(["Rotation", ((deg + 360) % 360), "rot"]);
  if (circle) items.push(["Radius", circle[2], "radius"]);
  for (const [label, value, key] of items) {
    const l = document.createElement("label");
    l.textContent = label;
    l.htmlFor = `geom-${key}`;
    const inp = document.createElement("input");
    inp.type = "number";
    inp.step = key === "rot" ? "1" : "1";
    inp.id = `geom-${key}`;
    // Distinct accessible name so the per-op X/Y fields keep their own labels.
    inp.setAttribute("aria-label", `${label} (selection)`);
    inp.value = value;
    inp.dataset.geom = key;
    let done = false;
    const commit = () => {
      if (done) return;
      const next = Number(inp.value);
      if (!Number.isFinite(next) || inp.value.trim() === "" || next === value) return;
      done = true;
      applyGeometry(id, key, next, box);
    };
    inp.addEventListener("keydown", ev => { ev.stopPropagation(); if (ev.key === "Enter") { ev.preventDefault(); commit(); inp.blur(); } });
    inp.addEventListener("change", commit);
    inp.addEventListener("blur", commit);
    grid.append(l, inp);
  }
  host.append(grid);
}

function applyGeometry(id, key, next, box) {
  snapshot();
  // Size changes keep the top-left corner where it is.
  const keepTopLeft = () => {
    const after = boxes(state.doc).get(id);
    if (!after) return;
    const dx = Math.round(box.x) - Math.round(after.x), dy = Math.round(box.y) - Math.round(after.y);
    if (dx || dy) nudge(state.doc, [id], dx, dy);
  };
  if (key === "x" || key === "y") {
    const dx = key === "x" ? Math.round(next) - Math.round(box.x) : 0;
    const dy = key === "y" ? Math.round(next) - Math.round(box.y) : 0;
    editAndRemap(() => { nudge(state.doc, [id], dx, dy); return true; });
  } else if (key === "w" || key === "h") {
    const sx = key === "w" && box.w > 0 ? Math.max(0.01, next / box.w) : 1;
    const sy = key === "h" && box.h > 0 ? Math.max(0.01, next / box.h) : 1;
    editAndRemap(() => {
      if (!reflowText(state.doc, id, { width: box.w * sx, sy })) scaleSelection(state.doc, id, sx, sy);
      keepTopLeft();
      return true;
    });
  } else if (key === "rot") {
    editAndRemap(() => { setRotate(state.doc, id, Math.round(next / 360 * 1024)); return true; });
  } else if (key === "radius") {
    editAndRemap(() => { const c = sliceOf(id).find(op => op[0] === "CIRCLE"); if (c) c[2] = Math.max(1, Math.round(next)); keepTopLeft(); return true; });
  }
  state.dirty = true;
  refresh("Edited.");
}

function renderProps() {
  const host = $("props");
  host.replaceChildren();
  const detail = state.schematics.details.get(state.inspected);
  $("edit-properties").textContent = detail?.kind === "net" ? "Inspect properties" : "Edit properties";
  $("edit-properties").disabled = state.selected.length !== 1 && !detail;
  if (detail) {
    describePart(host, detail);
    if (detail.kind === "component") editComponent(host, detail, change => circuit.edit(detail.id, change));
    return;
  }
  if (state.selected.length !== 1) {
    host.textContent = state.selected.length ? `${state.selected.length} selected` : "Select an object in the picture or command tree to edit its properties.";
    return;
  }
  const id = state.selected[0];
  const node = resolve(state.doc, id);
  if (!node) return;
  placementInspector(host,state.doc,id,change=>{
    snapshot();editAndRemap(change);refresh("Edited.");
  });
  function field(label, value, write, { key, min, max, session = false } = {}) {
    const choices = pickers.get(label);
    if (choices) {
      const row = selectCtl(label, choices, value, next => write(next, value));
      const input = row.querySelector("select");
      if (key) input.id = key;
      input.setAttribute("aria-label", label);
      host.append(row);
      return;
    }
    const row = document.createElement("label");
    row.textContent = label;
    const box = document.createElement("input");
    const numeric = typeof value === "number";
    box.type = numeric ? "number" : "text";
    if (numeric) {
      box.required = true;
      box.min = min ?? -2147483648;
      box.max = max ?? 2147483647;
    }
    if (key) box.id = key;
    box.value = value;
    if (session) box.placeholder = "Session label";
    row.append(box);
    host.append(row);
    box.onkeydown = ev => { if (ev.key === "Enter") box.blur(); };
    box.onchange = () => {
      if (!box.reportValidity()) return;
      const next = numeric ? box.valueAsNumber : box.value;
      if (next === value) return;
      if (!session) snapshot();
      write(next, value);
      value = next;
      if (session) renderTree();
      else refresh("Edited.", { updateProperties: false });
    };
  }
  const paints = new Map(["None", "Black", "White", "Grey", "Silver", "Red", "Maroon", "Yellow", "Olive",
    "Lime", "Green", "Aqua", "Teal", "Blue", "Navy", "Fuchsia", "Purple"].map((name, id) => [id, name]));
  for (const op of paletteHost(state.doc)?.ops || []) {
    if (["COLOR", "COLORA"].includes(op[0])) paints.set(op[1] + 1, "#" + op.slice(2).map(n => n.toString(16).padStart(2, "0")).join(""));
    if (["LINGRAD", "RADGRAD", "CONIC", "HATCH", "PATTERN", "TEXTURE"].includes(op[0])) {
      paints.set(op[1] + 1, paintName(op));
    }
  }
  const markers = ["None", "Arrow", "Open arrow", "Dot", "Bar", "Diamond"].map((name, i) => [i, name]);
  const alignments = ["Baseline", "Middle", "Top"].flatMap((v, row) =>
    ["left", "centre", "right"].map((h, col) => [row * 4 + col, v + " " + h]));
  const pickers = new Map([
    ["Fill", paints], ["Stroke", paints], ["Text colour", paints],
    ["Text alignment", alignments], ["Start marker", markers], ["End marker", markers],
    ["Waypoint symbol", [[0, "Dot"], ...LIB10]],
    ["Error correction", [[0, "Low"], [1, "Medium"], [2, "Quartile"], [3, "High"]]],
    ["Chart style", ["Line", "Bar", "Scatter"].flatMap((name, i) => [[i, name], [16 + i, name + " with grid"]])],
  ]);
  heading(host, "Position and size");
  field("Name", state.doc.names?.[id] || "", value => {
    (state.doc.names ||= {})[state.selected[0]] = value;
  }, { key: "prop-name", session: true });
  renderGeometryFields(host, id);

  const grouped = node.op[0] === "PUSH";
  const flow = grouped && textFlow(sliceOf(id));
  if (flow?.width) {
    field("Text", flow.source, next => {
      if (next.trim()) editAndRemap(() => reflowText(state.doc, id, { value: next }));
    }, { key: "prop-text-flow" });
    $("prop-text-flow").maxLength = 80;
    return;
  }
  const ops = grouped ? sliceOf(id).slice(1, -1) : [node.op];
  const direct = [];
  for (let i = 0; i < ops.length; i++) {
    if (ops[i][0] === "PUSH") { i = spanEnd(ops, i) - 1; continue; }
    direct.push(ops[i]);
  }
  function operands(op, local) {
    const kind = op[0];
    function point(value, prefix = "") {
      for (const [i, axis] of ["X", "Y"].entries()) {
        field(prefix + axis, value[i], next => { value[i] = next; });
      }
    }
    const at = kind === "USE" ? op[2] : op[1];
    if (Array.isArray(at)) {
      function points(coords, prefix) {
        if (coords.length === 2 && coords.every(Number.isFinite)) point(coords, prefix);
        else coords.forEach((entry, i) => { if (Array.isArray(entry)) points(entry, `${prefix}${i + 1} · `); });
      }
      const endpoint = kind === "MOVE" ? "Start " : kind === "LINE" ? "End " : "";
      points(at, endpoint || (local ? "Local " : ""));
    }
    for (const [n, label] of (propertyLabels[kind] || []).entries()) {
      if (!label) continue;
      const i = n + 1;
      if (label === "Font") {
        mountFontPicker(host, op[i], (next) => {
          snapshot();
          op[i] = next;
          refresh("Edited.", { updateProperties: false });
        }, { id: `prop-${kind}-${i}` });
        continue;
      }
      const signed = ["TRANSLATE", "ROTATE", "SCALE"].includes(kind) || /angle|latitude|longitude/i.test(label);
      const byte = (["COLOR", "COLORA"].includes(kind) && i > 1) || ["ALPHA", "TALIGN"].includes(kind) || ["Chart style", "Projection", "Basemap"].includes(label);
      const max = byte ? 255 : label === "Error correction" ? 3 : ["Start marker", "End marker"].includes(label) ? 5 : undefined;
      field(label, op[i], next => { op[i] = next; }, { key: `prop-${kind}-${i}`, min: signed ? undefined : 0, max });
    }
  }

  const commands = direct.filter(op => Object.hasOwn(propertyLabels, op[0]) || op[0].startsWith("P_"));
  // An enclosing group can contain several independently styled drawings.
  // Offer its transform, and let the tree select the exact child for detailed edits.
  const drawings = commands.filter(op => !["TRANSLATE", "ROTATE", "SCALE", "ALPHA", "MARKERS", "DASHOFF"].includes(op[0]) && !Object.hasOwn(initialPaint, op[0]));
  const composite = grouped && (direct.length !== ops.length || drawings.filter(op => op[0] !== "MOVE").length > 1);
  const exposed = [];
  for (const op of commands) {
    if (composite && !["TRANSLATE", "SCALE", "ROTATE"].includes(op[0])) break;
    exposed.push(op);
  }
  const lastDrawing = drawings.at(-1);
  if (grouped && !composite && lastDrawing) exposed.splice(exposed.indexOf(lastDrawing) + 1);
  const placement = op => ["TRANSLATE", "ROTATE", "SCALE"].includes(op[0]);
  const appearance = op => Object.hasOwn(initialPaint, op[0]) || ["ALPHA", "MARKERS", "DASHOFF"].includes(op[0]);
  const geometry = exposed.filter(op => !placement(op) && !appearance(op));
  if (geometry.length) {
    heading(host, OP_NAMES[geometry.at(-1)[0]] || "Geometry");
    for (const op of geometry) operands(op, grouped);
  }
  const styles = exposed.filter(appearance);
  const shape = grouped ? drawings.filter(op => op[0] !== "MOVE")[0] : node.op;
  const kind = shape?.[0];
  const styleKeys = kind==="USE" ? ["STROKE","FILL"] : ["TEXT", "FIELD"].includes(kind) ? ["TCOLOR", "TSIZE", "FONT", "TALIGN"] :
    ["RECT", "RRECT", "CIRCLE", "ELLIPSE", "PIE", "POLYGON", "USE"].includes(kind) ? ["STROKE", "FILL", "WIDTH"] :
    ["LINE", "POLYLINE", "ARC"].includes(kind) ? ["STROKE", "WIDTH"] : [];
  if (styles.length || (!composite && styleKeys.length)) heading(host, "Appearance");
  for (const op of styles) operands(op, grouped);
  if (!composite && styleKeys.length && node.list === node.chunk.ops && node.chunk.type === "D") {
    const paint = paintBefore(node.list, node.list.indexOf(shape));
    for (const key of styleKeys) {
      if (exposed.some(op => op[0] === key)) continue;
      if (key === "FONT") {
        mountFontPicker(host, paint[key], (next, previous) => {
          snapshot();
          editAndRemap(() => changePaint(node.list, node.list.indexOf(shape), key, next, previous));
          refresh("Edited.", { updateProperties: false });
        });
        continue;
      }
      field(propertyLabels[key][0], paint[key], (next, previous) => {
        editAndRemap(() => changePaint(node.list, node.list.indexOf(shape), key, next, previous));
      }, { min: 0, max: key === "TALIGN" ? 255 : undefined });
    }
  }
  const uses = exposed.filter(item => item[0] === "USE");
  if (uses.length === 1) {
    const use = uses[0];
    const label = document.createElement("label");
    const select = document.createElement("select");
    const mine = userSymbolIds(state.doc).map(id => [id, "Custom symbol"]);
    for (const [title, rows] of [["Drawing symbols", LIB2], ["Schematic", LIB5], ["Map symbols", LIB10], ["This drawing", mine]]) {
      if (!rows.length) continue;
      const group = document.createElement("optgroup");
      group.label = title;
      for (const [id, name] of rows) group.append(new Option(name, id));
      select.append(group);
    }
    if (![...select.options].some(option => Number(option.value) === use[1])) {
      select.add(new Option("Custom symbol", use[1]));
    }
    select.value = use[1];
    select.setAttribute("aria-label", "Symbol");
    label.append("Symbol", select);
    host.append(label);
    select.onchange = () => {
      snapshot();
      use[1] = Number(select.value);
      declareSymbolLibrary(state.doc, use[1]);
      refresh("Edited.");
    };

  }
  const transforms = exposed.filter(placement);
  if (transforms.length) {
    heading(host, "Transform");
    for (const op of transforms) operands(op, grouped);
  }
  const note = document.createElement("p");
  note.className = "muted";
  const label = friendlyName(id);
  if (label && label !== (state.doc.names?.[id] || "")) {
    note.textContent = label;
    host.append(note);
  }
  renderMapProps(host);
}

function renderInventory() {
  const host = $("inventory");
  if (!state.doc) return;
  const ids = symbolsInUse(state.doc);
  const defined = userSymbolIds(state.doc);
  host.textContent = ids.length || defined.length
    ? `In this message: ${[...new Set(ids)].map((id) => symbolName(id)).join(", ")}`
    : "";
}

function symbolName(id) {
  const hit = [...LIB2, ...LIB5, ...LIB10].find((row) => row[0] === id);
  if (hit) return hit[1];
  if (userSymbolIds(state.doc || { chunks: [] }).includes(id)) return "Custom symbol";
  return "Unknown symbol";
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
    const id = editAndRemap(() => convertRepeats(state.doc, key));
    refresh(id ? `Edited. Symbol ${id} replaces the copies.` : "Could not make a symbol.");
  });
  box.append(text, button);
}

// Library browser: pictorials (library 2 and 5) on Symbols, every library 10
// map symbol on the Map tab, then schematic parts, art, templates and samples.
// Library 5, grouped by what the V1 set actually contains. No invented symbols.
const CIRCUIT_GROUPS = [
  ["passives", "Passives", [256, 257, 258, 259, 269, 275, 276]],
  ["semiconductors", "Semiconductors", [260, 261, 262, 263]],
  ["ics-opamps", "ICs and op-amps", [268]],
  ["power", "Power and sources", [264, 266, 270, 271, 274]],
  ["connectors", "Connectors and switches", [267, 277]],
  ["rf", "RF and antennas", [265, 273, 279]],
  ["audio", "Audio", [272, 278]],
];
const SYMBOL_CATEGORIES = [
  ["station", "Radio station", "Library 2", () => LIB2.slice(0, 4), 131],
  ["signs", "Signs and field", "Library 2", () => LIB2.slice(4), 139],
  ["schematic", "Circuit symbols", "Library 5", () => LIB5, 256],
  ["mine", "This drawing", "Your symbols", () => userSymbolIds(state.doc || { chunks: [] }).map(id => [id, "Custom symbol"]), "star"],
];
const MAP_CATEGORIES = [
  ["waypoints", "Waypoints", "Library 10", [512, 513, 514, 515, 516, 517, 518, 519, 520, 557, 558, 559], 512],
  ["transport", "Transport", "Library 10", [522, 523, 524, 525, 526, 527, 546, 547, 560], 522],
  ["services", "Services and POIs", "Library 10", [521, 528, 529, 530, 531, 532, 534, 536, 537, 548, 549, 545, 552, 554, 555, 556], 521],
  ["terrain", "Terrain and outdoors", "Library 10", [533, 535, 550, 551, 543], 550],
  ["hazards", "Hazards", "Library 10", [553], 553],
  ["radio-sites", "Radio sites", "Library 10", [538, 539, 540, 541, 542, 544], 538],
];
const GLYPH_STAR = "M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6l-5.4 2.9 1.2-6-4.5-4.2 6.1-.7z";
const thumbCache = new Map();
function symbolThumb(id) {
  if (thumbCache.has(id)) return thumbCache.get(id);
  let svg = "";
  try {
    const doc = blankDoc(80, 80);
    doc.chunks[1].ops = [["PUSH"], ["TRANSLATE", 40, 40], ["ROTATE", 0], ["WIDTH", 2], ["USE", id, [0, 0], 16], ["POP"]];
    declareSymbolLibrary(doc, id);
    svg = JSON.parse(state.api.receiver_view(state.api.encode(JSON.stringify(doc)), 0, 0, 0, 1, 0)).svg || "";
    svg = svg.replace(/<svg\b/, '<svg aria-hidden="true" focusable="false" class="thumb"').replace(/\swidth="[^"]*"/, "").replace(/\sheight="[^"]*"/, "");
  } catch { svg = ""; }
  thumbCache.set(id, svg);
  return svg;
}
function libOpenSet() {
  if (!(state.libOpen instanceof Set)) state.libOpen = new Set(["station", "waypoints", "symbols-cat-ham", "symbols-cat-ham-station-and-operating", "map-cat-ems", "map-cat-ems-incident-command"]);
  return state.libOpen;
}
function libBranch(host, key, title, icon, count, haystack, renderBody, forceOpen, group) {
  const open = forceOpen || libOpenSet().has(key);
  const details = document.createElement("details");
  details.className = "lib-branch";
  details.dataset.libKey = key;
  if (group) details.dataset.libGroup = group;
  details.open = open;
  const summary = document.createElement("summary");
  const glyph = typeof icon === "number" && state.api ? symbolThumb(icon) : `<svg class="cat-glyph" viewBox="0 0 24 24" aria-hidden="true"><path d="${GLYPH_STAR}"/></svg>`;
  summary.innerHTML = `<span class="lib-branch-icon" aria-hidden="true">${glyph}</span><span class="lib-branch-name">${title}</span><span class="lib-branch-count">${count}</span>`;
  summary.title = haystack;
  details.append(summary);
  const body = document.createElement("div");
  body.className = "lib-branch-body";
  details.append(body);
  details.addEventListener("toggle", () => {
    if (details.open) libOpenSet().add(key);
    else libOpenSet().delete(key);
  });
  host.append(details);
  renderBody(body);
  return details;
}
function libGrid(host, rows, tool, query, haystack) {
  const grid = document.createElement("div");
  grid.className = "lib lib-grid";
  let n = 0;
  for (const row of rows) {
    const [id, name] = Array.isArray(row) ? row : [null, row];
    const index = `${haystack} ${id ?? ""} ${name}`;
    if (query && !index.toLowerCase().includes(query)) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "lib-item";
    if (tool === "part") button.title = `${name} · Library 9`;
    else if (id !== null) button.title = `${name} · USE ${id}`;
    const art = tool === "icon" && id !== null && state.api ? symbolThumb(id) : "";
    button.innerHTML = art ? `<span class="thumb-box" aria-hidden="true">${art}</span>` : "";
    const caption = document.createElement("span");
    caption.className = "lib-name";
    caption.textContent = name;
    button.append(caption);
    if (tool === "icon" && id === state.icon && state.tool === "icon") button.setAttribute("aria-pressed", "true");
    if (tool === "part" || (tool === "icon" && id !== null)) {
      // Parts and symbols can be dragged onto the picture as well as clicked.
      button.draggable = true;
      button.addEventListener("dragstart", ev => {
        ev.dataTransfer.setData("text/plain", `scribe-${tool}:${id}`);
        ev.dataTransfer.effectAllowed = "copy";
      });
    }
    button.addEventListener("click", () => {
      if (tool === "part") { circuit.choose(id); return; }
      if (id !== null) state.icon = id;
      state.points = [];
      state.draft = null;
      state.tool = tool;
      markTool();
      renderLibraries();
      setStatus(`Click the page to place ${name}. Shift-click places more.`);
    });
    grid.append(button);
    n++;
  }
  if (n) host.append(grid);
  return n;
}
const PART_CATEGORIES = {
  passive: ["Passives", 256], diode: ["Diodes", 260], transistor: ["Transistors", 262],
  power: ["Power", 264], antenna: ["Antennas", 273], source: ["Sources", 270],
  switch: ["Switches", 277], analog: ["Analog", 268], magnetic: ["Magnetics", 258],
  protection: ["Protection", 139], audio: ["Audio", 272], connector: ["Connectors", 267],
  indicator: ["Indicators", 137], annotation: ["Annotations", 132], block: ["Blocks", 134],
  relay: ["Relays", 277], tube: ["Tubes", 263], logic: ["Logic", 268], ic: ["ICs", 268],
  meter: ["Meters", 257], misc: ["Other", "star"], rf: ["RF", 265], user: ["Your parts", "star"],
};
// Library 9 parts follow the catalog's Electronics subgroups; user parts keep their own group.
function partSections() {
  const schem = state.libCatalog?.schem;
  if (!schem || !circuit) return circuit?.sections || [];
  const out = new Map();
  for (const [section, rows] of circuit.sections) {
    for (const row of rows) {
      const hit = section !== "user" && schem[row[0]];
      const key = hit ? hit[0] : section;
      if (!out.has(key)) out.set(key, []);
      out.get(key).push(row);
    }
  }
  return [...out];
}
const CATALOG_PART_ICONS = {
  "Passive components": 256, "Semiconductors": 260, "Energy production and conversion": 264,
  "Switchgear, controlgear and protection": 277, "RF block diagram: receive and transmit": 265,
  "Grounds, rails and net marks": 264, "Conductors and connections": 267, "Electron tubes": 263,
  "Logic and digital": 268, "Antennas and propagation": 273, "Analog and mixed-signal elements": 268,
  "Telecommunications: audio and transmission": 272, "Measuring instruments, lamps and signals": 257,
};
function partCategory(key) {
  if (CATALOG_PART_ICONS[key]) return [key, CATALOG_PART_ICONS[key]];
  if (PART_CATEGORIES[key]) return PART_CATEGORIES[key];
  const title = String(key || "Parts").replace(/_/g, " ").replace(/(^| )[a-z]/g, c => c.toUpperCase());
  return [title, "star"];
}
const slug = s => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
// Library tabs and subgroups come from the symbol catalog (library-catalog.json).
function catalogBranches(host, cat, group, query) {
  let shown = 0;
  for (const tab of cat.tabs) {
    const groups = tab.groups.map(g => ({ name: g.name, items: g.items.filter(r => r[3] === group) })).filter(g => g.items.length);
    if (!groups.length) continue;
    const kids = document.createElement("div");
    let total = 0;
    for (const g of groups) {
      const wrap = document.createElement("div");
      const haystack = `${tab.name} ${g.name}`;
      const rows = g.items.map(([id, name, words]) => [id, name, words]);
      const count = libGridKeywords(wrap, rows, query, haystack);
      if (!count) continue;
      total += count;
      libBranch(kids, `${group}-cat-${tab.id}-${slug(g.name)}`, g.name, g.items[0][0], count, haystack, body => body.append(...wrap.childNodes), !!query);
    }
    if (!total) continue;
    if (groups.length === 1 && kids.firstChild) {
      // A tab with one subgroup shows its symbols directly.
      const only = kids.firstChild.querySelector(".lib-branch-body");
      libBranch(host, `${group}-cat-${tab.id}`, tab.name, groups[0].items[0][0], total, tab.name, body => body.append(...only.childNodes), !!query, group);
    } else {
      libBranch(host, `${group}-cat-${tab.id}`, tab.name, groups[0].items[0][0], total, tab.name, body => body.append(kids), !!query, group);
    }
    shown++;
  }
  return shown;
}
function libGridKeywords(host, rows, query, haystack) {
  const keep = rows.filter(([id, name, words]) => !query || `${haystack} ${id} ${name} ${words}`.toLowerCase().includes(query));
  return libGrid(host, keep.map(([id, name]) => [id, name]), "icon", "", haystack);
}
async function loadLibraryCatalog() {
  try {
    state.libCatalog = await fetchJson("library-catalog.json");
    if (state.libCatalog.showPlanned) {
      state.libPlanned = {};
      for (const id of Object.keys(state.libCatalog.planned || {})) state.libPlanned[id] = await fetchJson(`library-catalog/planned-${id}.json`);
    }
  } catch { state.libCatalog = null; }
  renderLibraries();
}
function renderLibraries() {
  const host = $("libraries");
  const query = $("symbol-search").value.trim().toLowerCase();
  const root = $("library-browser");
  if (root) { if (query) root.setAttribute("data-search", ""); else root.removeAttribute("data-search"); }
  host.replaceChildren();
  $("lib-cats") && ($("lib-cats").hidden = true);
  $("lib-cat-name") && ($("lib-cat-name").hidden = true);
  let shown = 0;
  function addBranch(key, title, library, rows, icon, group) {
    const haystack = `${library} ${title}`;
    if (key === "schematic") {
      let any = false;
      const kids = document.createElement("div");
      for (const [sub, subTitle, ids] of CIRCUIT_GROUPS) {
        const subRows = ids.map(id => [id, symbolName(id)]);
        const match = !query || subRows.some(([id, name]) => `${haystack} ${subTitle} ${id} ${name}`.toLowerCase().includes(query));
        if (query && !match) continue;
        const wrap = document.createElement("div");
        const count = libGrid(wrap, subRows, "icon", query, `${haystack} ${subTitle}`);
        if (!count) continue;
        any = true;
        libBranch(kids, `circuit-${sub}`, subTitle, ids[0], count, `Library 5 ${subTitle}`, body => body.append(...wrap.childNodes), !!query);
      }
      if (!any && query) return;
      libBranch(host, key, title, icon, LIB5.length, haystack, body => body.append(kids), !!query, group);
      shown++;
      return;
    }
    if (query && !rows.some(([id, name]) => `${haystack} ${id} ${name}`.toLowerCase().includes(query)) && !haystack.toLowerCase().includes(query)) return;
    if (!rows.length && key === "mine" && !query) return;
    const wrap = document.createElement("div");
    const count = libGrid(wrap, rows, "icon", query, haystack);
    if (!count && query) return;
    libBranch(host, key, title, icon, rows.length, haystack, body => body.append(...wrap.childNodes), !!query, group);
    shown++;
  }
  const cat = state.libCatalog;
  if (cat?.tabs?.length) {
    for (const group of ["symbols", "map"]) shown += catalogBranches(host, cat, group, query);
    const mine = SYMBOL_CATEGORIES.find(c => c[0] === "mine");
    addBranch(mine[0], mine[1], mine[2], mine[3](), mine[4], "symbols");
  } else {
    for (const [key, title, library, rowsFn, icon] of SYMBOL_CATEGORIES) {
      addBranch(key, title, library, rowsFn(), icon, "symbols");
    }
    for (const [key, title, library, ids, icon] of MAP_CATEGORIES) {
      addBranch(key, title, library, ids.map(id => [id, symbolName(id)]), icon, "map");
    }
  }
  if (circuit) renderPartsTree(query);
  circuit?.refresh();
  if (!shown) host.textContent = "No matching symbols.";
}
function renderPartsTree(query = $("symbol-search")?.value.trim().toLowerCase() || "") {
  const host = $("parts-tree");
  if (!host || !circuit) return;
  host.replaceChildren();
  const onParts = $("library-browser")?.dataset.lib === "parts";
  for (const [section, rows] of partSections()) {
    const [title, icon] = partCategory(section);
    const haystack = `Library 9 ${title} ${section}`;
    if (query && !rows.some(r => `${haystack} ${r[0]} ${r[1]}`.toLowerCase().includes(query)) && !haystack.toLowerCase().includes(query)) continue;
    const wrap = document.createElement("div");
    const count = libGrid(wrap, rows, "part", query, haystack);
    if (!count) continue;
    libBranch(host, `part-${section}`, title, icon, count, haystack, body => body.append(...wrap.childNodes), !!query);
  }
  host.hidden = !onParts && !query;
  if (query && !host.querySelector(".lib-branch")) host.hidden = true;
  // Keep no hidden copy of the parts tree in the page.
  if (host.hidden) host.replaceChildren();
}

async function loadArtLibrary() {
  const host = $("art-library");
  let catalog;
  try { catalog = await fetchJson("starter/art/manifest.json"); } catch { host.textContent = "Art library unavailable."; return; }
  for (const item of catalog.items || []) {
    if (!/^starter\/art\/[a-z_]+\.sbrd$/.test(item.file || "")) continue;
    let bytes;
    try { bytes = await fetchBytes(item.file); } catch { continue; }
    const button = document.createElement("button");
    button.type = "button";
    button.className = "lib-item";
    button.title = `${item.label} · ${bytes.length} bytes as drawing commands`;
    let art = "";
    try { art = JSON.parse(state.api.receiver_view(bytes, 0, 0, 0, 1, 0)).svg.replace(/<svg\b/, '<svg aria-hidden="true" class="thumb"').replace(/\swidth="[^"]*"/, "").replace(/\sheight="[^"]*"/, ""); } catch {}
    button.innerHTML = `<span class="thumb-box" aria-hidden="true">${art}</span>`;
    const caption = document.createElement("span");
    caption.className = "lib-name";
    caption.textContent = item.label;
    button.append(caption);
    button.onclick = () => insertArt(bytes, item);
    host.append(button);
  }
}
// Art is unsigned app-bundled drawing commands, not V1 symbol IDs: it is copied
// into the drawing as one movable group at the middle of the page.
async function insertArt(bytes, item) {
  if (!state.editing && !await enterDesigner()) return;
  if (!state.doc || !admitted) return;
  const art = JSON.parse(state.api.decode_json(bytes));
  const ops = (art.chunks || []).filter(c => c.type === "D").flatMap(c => c.ops || []);
  const { w, h } = pageSize(state.doc);
  const [aw, ah] = item.size || [128, 128];
  state.tool = "select";
  markTool();
  finishDraw(objectOps(Math.round(w / 2 - aw / 2), Math.round(h / 2 - ah / 2), 0, ops));
}

function documentHasMapView(doc = state.doc) {
  return !!(doc?.chunks || []).some(chunk => (chunk.ops || []).some(op => op[0] === "MAPVIEW"));
}
function syncLibraryTabOrder() {
  const tabs = document.querySelector(".lib-tabs");
  const mapBtn = tabs?.querySelector('[data-lib-jump="map"]');
  const symbolsBtn = tabs?.querySelector('[data-lib-jump="symbols"]');
  if (!tabs || !mapBtn || !symbolsBtn) return;
  if (documentHasMapView()) tabs.insertBefore(mapBtn, tabs.firstElementChild);
  else if (mapBtn.previousElementSibling !== symbolsBtn) tabs.insertBefore(mapBtn, symbolsBtn.nextSibling);
}
function suggestLibraryTab() {
  // Reorder and arm the tab only. Do not steal the dock or focus mid-edit.
  syncLibraryTabOrder();
  if (state.libTabPicked) return;
  const want = documentHasMapView() ? "map" : "symbols";
  const root = $("library-browser");
  if (!root || root.dataset.lib === want) return;
  root.dataset.lib = want;
  for (const button of document.querySelectorAll(".lib-tabs [data-lib-jump]")) {
    button.setAttribute("aria-pressed", String(button.dataset.libJump === want));
  }
}
async function showLibrary(section, { picked = true } = {}) {
  showDock("library-browser");
  const root = $("library-browser");
  root.dataset.lib = section;
  if (picked) state.libTabPicked = true;
  if (["symbols", "map", "parts", "art"].includes(section) && !state.editing && admitted && !await enterDesigner()) return;
  for (const button of document.querySelectorAll(".lib-tabs [data-lib-jump]")) button.setAttribute("aria-pressed", String(button.dataset.libJump === section));
  if (section === "parts") {
    renderPartsTree();
    if ($("parts-tree")) $("parts-tree").hidden = false;
  }
  const target = document.querySelector(`#library-browser [data-lib="${section}"]`) || $("libraries-panel");
  if (target?.tagName === "DETAILS") target.open = true;
  const parentDetails = target?.parentElement?.closest("details");
  if (parentDetails) parentDetails.open = true;
  root.scrollTop = 0;
  const dock = root.closest("aside.dock");
  if (dock) dock.scrollTop = 0;
  if (!picked) return;
  (section === "symbols" || section === "map" ? $("symbol-search") : section === "parts" ? $("parts-tree") : target?.querySelector("summary, input, button"))?.focus({ preventScroll: true });
}

// Each new pin gets its own label: W1QTH, then W1QTH 2, W1QTH 3, ...
function uniquePinLabel(label) {
  const used = new Set();
  const walk = ops => { for (const op of ops || []) { if (op[0] === "GEOMARK") used.add(String(op[4])); if (op[0] === "SYMDEF") walk(op[2]); } };
  for (const c of state.doc?.chunks || []) walk(c.ops);
  if (!used.has(label)) return label;
  const base = label.replace(/ \d+$/, "");
  let n = 2;
  while (used.has(`${base} ${n}`)) n++;
  return `${base} ${n}`;
}
const LABEL_DEFAULTS = { text: "73", qr: "W1AW", pin: "W1QTH", textpath: "W1AW", field: "Call sign" };
function swapToolLabel(id) {
  if (!(id in LABEL_DEFAULTS) || id === state.labelTool) return;
  state.labelByTool ||= {};
  state.labelTool ||= "text";
  state.labelByTool[state.labelTool] = $("label").value;
  $("label").value = state.labelByTool[id] ?? LABEL_DEFAULTS[id];
  state.labelTool = id;
}
function chooseTool(id, insertOnce = false) {
  state.insertOnce = insertOnce;
  restoreToolLabel();
  swapToolLabel(id);
  if (id === "part") { $("circuit-tools").open = true; showLibrary("parts"); $("circuit-search").focus(); }
  const showing = !!state.savedDefaults;
  if (showing) { applyStyleState(state.savedDefaults); state.savedDefaults = null; }
  snapshotToolStyle();
  if (id !== "select" && id !== "eyedrop") restoreToolStyle(id);
  if (id === "text" && !state.toolStyle.text) state.stroke = 1;
  if (id === "arrow" && !state.toolStyle.arrow && !state.lineStyle && !(state.markers[0] || state.markers[1]))
    state.markers = [0, 1, state.markers[2] || 14];
  if (showing && state.selected.length) state.savedDefaults = captureStyle();
  state.mapAddon = null;
  state.mapRegion = null;
  state.tool = id;
  state.points = [];
  state.penOut = [];
  state.rubber = null;
  state.draft = null;
  markTool();
  if (state.savedDefaults) { const keep = state.savedDefaults; state.savedDefaults = null; applyStyleState(keep); state.savedDefaults = keep; }
  syncFromSelection();
  drawOverlay();
}

// Hershey faces. "Bold" in the text tool is a heavier pen on a single-stroke
// face, never a jump to a duplex/triplex face (those look hollow at WIDTH >= 2).
const TEXT_FACES = [
  [0, "futural", false], [2, "rowmans", false], [5, "timesr", false], [7, "timesi", false],
  [9, "scripts", false], [11, "cursive", false], [13, "greek", false],
  [1, "futuram", true], [3, "rowmand", true], [4, "rowmant", true],
  [6, "timesrb", true], [8, "timesib", true], [10, "scriptc", true], [12, "gothiceng", true],
  [14, "cyrillic", true], [15, "markers", false], [16, "meteorology", false],
  [17, "symbolic", true], [18, "japanese", true], [19, "music", true],
];
const MULTI_STROKE_FACES = new Set(TEXT_FACES.filter(r => r[2]).map(r => r[0]));
const SIMPLEX_PAIR = { 1: 0, 3: 2, 4: 2, 6: 5, 8: 7, 10: 9, 12: 0, 14: 0 };
function fillTextFaces() {
  const sel = $("text-face");
  if (!sel || sel.options.length) return;
  for (const [id, name, multi] of TEXT_FACES) {
    sel.append(new Option(name, String(id)));
  }
}
let fontPicker = null;
function syncTextOptions() {
  fontPicker?.sync(state.textFont || 0);
  fillTextFaces();
  if (state.syncingStyle) {
    if ($("text-italic")) $("text-italic").disabled = !ITALIC_FACES.has(state.textFont || 0);
    return;
  }
  if ($("text-face")) $("text-face").value = String(state.textFont || 0);
  if ($("text-size")) $("text-size").value = String(state.textSize || 18);
  if ($("text-width")) $("text-width").value = String(state.textWidth || 1);
  if ($("text-bold")) $("text-bold").checked = !!state.textBold;
  if ($("text-style")) $("text-style").value = state.textStyle || "body";
  const align = state.textAlign || 0;
  for (const btn of document.querySelectorAll("#text-section [data-halign]")) btn.setAttribute("aria-pressed", String((Number(btn.dataset.halign) || 0) === (align & 3)));
  for (const btn of document.querySelectorAll("#text-section [data-valign]")) btn.setAttribute("aria-pressed", String((Number(btn.dataset.valign) || 0) === ((align >> 2) & 3)));
  if ($("text-italic")) {
    $("text-italic").disabled = !ITALIC_FACES.has(state.textFont || 0);
    $("text-italic").checked = !!state.textItalic && ITALIC_FACES.has(state.textFont || 0);
  }
  if ($("icon-scale") && document.activeElement !== $("icon-scale")) $("icon-scale").value = String(state.iconScale || 16);
  if ($("icon-angle") && document.activeElement !== $("icon-angle")) $("icon-angle").value = String(state.iconAngle || 0);
}
function applyTextToSelection() {
  if (state.syncingStyle || !state.selected.length) return;
  // Apply every text attribute before refresh, so style sync does not restore
  // the previous Bold/width (or typeface) from a half-updated group.
  applyPaint(state.selected, "FONT", state.textFont || 0, false, false);
  applyPaint(state.selected, "TSIZE", state.textSize || 18, true, false);
  applyPaint(state.selected, "TALIGN", state.textAlign || 0, true, false);
  applyPaint(state.selected, "WIDTH", state.textWidth || 1, true, false);
  const frames = state.selected.filter(id => textFlow(sliceOf(id))?.width);
  for (const id of frames.sort((a, b) => resolve(state.doc, b).index - resolve(state.doc, a).index)) {
    editAndRemap(() => reflowText(state.doc, id));
  }
  refresh("Edited.");
}
function applyTextStyle(role) {
  state.textStyle = role;
  if (role === "title") {
    // Title: the simplex sans face with a heavier pen, not a bold Hershey face.
    state.textFont = 0;
    state.textSize = 32;
    state.textWidth = Math.max(3, state.textWidth || 1);
    state.textBold = true;
  } else {
    state.textSize = 18;
    if (state.textBold) state.textWidth = Math.max(3, state.textWidth || 1);
    else state.textWidth = 1;
  }
  syncTextOptions();
}
function setTextBold(on) {
  state.textBold = on;
  if (on && MULTI_STROKE_FACES.has(state.textFont)) {
    state.textFont = SIMPLEX_PAIR[state.textFont] ?? 0;
  }
  if (on) state.textWidth = Math.max(3, state.textWidth || 1);
  else state.textWidth = 1;
  syncTextOptions();
}
function bindTextOptions() {
  fillTextFaces();
  $("text-face")?.addEventListener("change", () => {
    state.textFont = Number($("text-face").value) || 0;
    state.textItalic = state.textFont === 7 || state.textFont === 8;
    snapshotToolStyle();
    syncTextOptions();
    applyTextToSelection();
  });
  $("text-size").addEventListener("change", () => {
    state.textSize = Math.max(4, Number($("text-size").value) || 18);
    snapshotToolStyle();
    applyTextToSelection();
  });
  $("text-width").addEventListener("change", () => {
    state.textWidth = Math.max(1, Number($("text-width").value) || 1);
    state.textBold = state.textWidth >= 3;
    if ($("text-bold")) $("text-bold").checked = state.textBold;
    snapshotToolStyle();
    applyTextToSelection();
  });
  $("text-bold")?.addEventListener("change", () => { setTextBold($("text-bold").checked); snapshotToolStyle(); applyTextToSelection(); });
  $("text-style").addEventListener("change", () => { applyTextStyle($("text-style").value); snapshotToolStyle(); applyTextToSelection(); });
  $("text-align")?.addEventListener("change", () => {
    state.textAlign = Number($("text-align").value) || 0;
    snapshotToolStyle();
    applyTextToSelection();
  });
  $("text-italic")?.addEventListener("change", () => {
    const on = $("text-italic").checked;
    const font = state.textFont || 0;
    if (ITALIC_FACE[font] != null) {
      state.textFont = on ? (font === 5 || font === 6 ? ITALIC_FACE[font] : font) : (font === 7 || font === 8 ? ITALIC_FACE[font] : font);
      state.textItalic = on;
    } else state.textItalic = false;
    syncTextOptions();
    snapshotToolStyle();
    applyTextToSelection();
  });
}
function markTool() {
  syncTextOptions();
  const targets = optionTargets();
  for (const group of document.querySelectorAll("#draw-panel [data-for]")) {
    group.hidden = !group.dataset.for.split(" ").some(k => targets.includes(k));
  }
  if ($("arrow-options")) $("arrow-options").hidden = !targets.includes("arrow");
  // Finish and Cancel belong to the multi-point tool in use, not to a selected object.
  const points = $("finish-points")?.closest(".opt-section");
  if (points) points.hidden = !["polyline", "path", "arc", "curve", "textpath"].includes(state.tool);
  if ($("repeat-place") && state.tool === "select") $("repeat-place").closest(".opt-section, .opt").hidden = true;
  if ($("arrow-guide")) $("arrow-guide").textContent=$("arrow-curved").checked?"Drag tail to head, then tap the control point.":"Drag tail to head.";
  paintStrokeChips();
  updateSelectActions();
  state.cycle = null;
  updateGuide();
  const subtype = state.tool === "rect" && state.rectCorner > 0 ? "rounded-rect" : state.tool;
  document.querySelectorAll("#tools [data-tool], #fill-section [data-tool]").forEach((button) => {
    const selected = button.dataset.tool === subtype;
    button.setAttribute("aria-pressed", String(selected));
    if (button.getAttribute("role") === "menuitemradio") button.setAttribute("aria-checked", String(selected));
  });
  for (const box of document.querySelectorAll("#tools .tool-group")) {
    if (box.querySelector(`[data-tool="${subtype}"]`)) box.dataset.current = subtype;
    const row = TOOLS.find(r => r[0] === box.dataset.current);
    const face = box.querySelector(".tool-face");
    face.innerHTML = `<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="${row[5]}"/></svg>`;
    face.title = `${face.dataset.title}: ${row[4]}${row[3] ? ` (${row[3]})` : ""}. Right-click or the corner triangle for more.`;
    face.setAttribute("aria-label", `${face.dataset.title}: ${row[1]}`);
    face.setAttribute("aria-pressed", String(box.dataset.current === subtype));
  }
}
function openFlyout(box) {
  closeFlyouts();
  const fly = box.querySelector(".flyout");
  fly.hidden = false;
  box.querySelector(".flyout-toggle").setAttribute("aria-expanded", "true");
  // Fixed positioning so the palette's own scrolling never clips the flyout.
  const r = box.getBoundingClientRect(), f = fly.getBoundingClientRect();
  // Open past the palette's right edge so a flyout never covers the next tool.
  const edge = Math.max(r.right, $("tools").getBoundingClientRect().right);
  const beside = edge + 4 + f.width <= innerWidth;
  fly.style.left = `${Math.max(4, beside ? edge + 4 : Math.min(r.left, innerWidth - f.width - 4))}px`;
  fly.style.top = `${Math.max(4, beside ? Math.min(r.top, innerHeight - f.height - 4) : r.top - f.height - 4)}px`;
  (fly.querySelector('[aria-pressed="true"]') || fly.querySelector("[data-tool]")).focus();
}
function closeFlyouts() {
  for (const fly of document.querySelectorAll("#tools .flyout")) { fly.hidden = true; delete fly.parentElement.dataset.insertOnce; }
  for (const t of document.querySelectorAll("#tools .flyout-toggle")) t.setAttribute("aria-expanded", "false");
}

function cancelPoints() {
  state.mapAddon = null;
  state.mapRegion = null;
  state.points = [];
  state.penOut = [];
  state.penDrag = null;
  state.rubber = null;
  state.draft = null;
  updateGuide();
  drawOverlay();
}

function setMultiPick(on) {
  state.multiPick = on;
  const b = $("multi-select");
  if (b) b.setAttribute("aria-pressed", String(on));
}
function buildTools() {
  $("freehand-study").onclick=async()=>{
    const session=state.session;
    if(!session || state.viewOnly)return;
    const {openFreehand}=await import("./freehand/dialog.mjs");
    const h=state.doc.chunks.find(c=>c.type==="H") ?? (state.doc.canvas && {type:"H",w:state.doc.canvas.w,h:state.doc.canvas.h,bg:state.doc.canvas.bg,ops:[],cmode:0});
    if(!h || state.session!==session)return;
    const encode=doc=>state.api.encode(JSON.stringify(doc));
    const render=ops=>JSON.parse(state.api.receiver_view(encode({...blankDoc(h.w,h.h),chunks:[{...h,bg:2},{type:"D",pass:0,cmode:0,ops}]}),0,0,0,1,0)).svg;
    openFreehand({width:h.w,height:h.h,encode,render,background:()=>receiver(state.bytes,0).svg,
      accept:ops=>state.session===session && finishDraw(ops),undo:()=>{if(state.session===session)undo();}});
  };
  $("arrow-curved").onchange=()=>{state.draft=null;markTool();drawOverlay();};
  const host = $("tools");
  const toolButton = ([id, label, , key, name, path], inFlyout) => {
    const button = document.createElement("button");
    button.type = "button";
    button.id = "tool-" + id;
    button.dataset.tool = id;
    button.dataset.shortcut = key;
    button.setAttribute("aria-keyshortcuts", key);
    button.title = name;
    button.setAttribute("aria-label", name);
    if (inFlyout) button.setAttribute("role", "menuitemradio");
    button.innerHTML = `<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="${path}"/></svg><span class="tool-label">${inFlyout ? name : label}</span>${inFlyout ? `<kbd>${key}</kbd>` : ""}`;
    button.addEventListener("click", () => {
      const once = inFlyout && button.closest(".tool-group")?.dataset.insertOnce === "true";
      closeFlyouts();
      if (id === "rect" || id === "rounded-rect") {
        state.rectCorner = id === "rect" ? 0 : 8;
        chooseTool("rect", once);
        $("rect-corner").value = state.rectCorner;
      } else chooseTool(id, once);
    });
    return button;
  };
  for (const id of ["fill", "eyedrop"]) {
    const button = toolButton(TOOLS.find(row => row[0] === id), false);
    button.setAttribute("role", "menuitemradio");
    button.className = "icon-btn";
    $("fill-section").append(button);
  }
  for (const [key, title, ids] of TOOL_GROUPS) {
    const rows = ids.map(id => TOOLS.find(row => row[0] === id));
    if (rows.length === 1) { const b = toolButton(rows[0], false); b.dataset.groupStart = key; host.append(b); continue; }
    // A flyout group, as in Paint Shop or Photoshop: the face shows the last
    // tool used from the group; the corner triangle (or right-click, or a long
    // press) opens the rest.
    const box = document.createElement("div");
    box.className = "tool-group";
    box.dataset.group = key;
    box.dataset.groupStart = key;
    box.dataset.current = ids[0];
    const face = document.createElement("button");
    face.type = "button";
    face.className = "tool-face";
    face.dataset.title = title;
    face.setAttribute("aria-haspopup", "menu");
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "flyout-toggle";
    toggle.setAttribute("aria-label", `More ${title.toLowerCase()} tools`);
    toggle.setAttribute("aria-expanded", "false");
    toggle.title = `${title}: show all`;
    const fly = document.createElement("div");
    fly.className = "flyout";
    fly.setAttribute("role", "menu");
    fly.setAttribute("aria-label", title);
    fly.hidden = true;
    fly.append(Object.assign(document.createElement("p"), { className: "flyout-title", textContent: title }));
    for (const row of rows) fly.append(toolButton(row, true));
    const open = () => openFlyout(box);
    face.addEventListener("click", () => { closeFlyouts(); chooseTool(box.dataset.current === "rounded-rect" ? "rect" : box.dataset.current); });
    face.addEventListener("contextmenu", ev => { ev.preventDefault(); open(); });
    let press;
    face.addEventListener("pointerdown", () => { press = setTimeout(open, 450); });
    for (const type of ["pointerup", "pointerleave", "pointercancel"]) face.addEventListener(type, () => clearTimeout(press));
    toggle.addEventListener("click", () => (fly.hidden ? open() : closeFlyouts()));
    box.append(face, toggle, fly);
    host.append(box);
  }
  const multi = document.createElement("button");
  multi.type = "button";
  multi.id = "multi-select";
  multi.setAttribute("aria-pressed", "false");
  multi.title = "Select: tap objects to add or remove them; drag to box-select";
  multi.setAttribute("aria-label", multi.title);
  multi.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M4 4h7v7H4zM13 13h7v7h-7z" stroke-dasharray="2 2" fill="none" stroke="currentColor" stroke-width="2"/></svg><span class="tool-label">Multi</span>';
  multi.addEventListener("click", () => setMultiPick(!state.multiPick));
  host.append(multi);
  document.addEventListener("pointerdown", ev => { if (!ev.target.closest(".tool-group")) closeFlyouts(); });
  document.addEventListener("keydown", ev => { if (ev.key === "Escape" && document.querySelector(".flyout:not([hidden])")) { closeFlyouts(); ev.stopPropagation(); } }, true);
  markTool();
  paintSwatches();
  $("stroke-chip").onclick = () => { state.colorTarget = "stroke"; $("stroke-chip").classList.add("active-chip"); $("fill-chip").classList.remove("active-chip"); togglePalette("stroke"); };
  $("fill-chip").onclick = () => { state.colorTarget = "fill"; $("fill-chip").classList.add("active-chip"); $("stroke-chip").classList.remove("active-chip"); togglePalette("fill"); };
  const fontHost = $("font-tool");
  if (fontHost) {
    // The picker sets the same typeface the Text options use for new text.
    fontPicker = mountFontPicker(fontHost, state.textFont ?? 0, (next) => {
      state.textFont = next;
      state.textItalic = next === 7 || next === 8;
      snapshotToolStyle();
      syncTextOptions();
      applyTextToSelection();
    });
  }
}

// Colour: the 16 V1 palette indices. Choosing a colour sets the next shapes'
// colour and, with a selection, repaints the selected objects.
function paintSwatches() {
  const chip = (id, n) => {
    const span = $(id).firstElementChild;
    const paint = resolvePaint(state.doc || { chunks: [] }, n);
    span.style.background = paint.css;
    if (id === "fill-chip" && paint.texture && state.api) {
      try {
        const image = textureImage(state.api, paint.texture);
        span.style.backgroundImage = `url("${image}")`;
        span.style.backgroundSize = "cover";
      } catch { /* Keep the average colour if the renderer cannot preview this texture. */ }
    }
    span.classList.toggle("translucent", paint.a < 255 || !!paint.gradient);
    span.classList.toggle("none", !!paint.none);
    const base = $(id).getAttribute("aria-label") || $(id).title.replace(/ ·.*$/, "");
    $(id).title = paint.none ? `${base} · None` : `${base} · ${paint.title || PALETTE_NAMES[n - 1] || paint.hex || "Colour"}`;
  };
  chip("stroke-chip", state.stroke);
  chip("fill-chip", state.fill);
  $("palette-pop")?.refreshPanel?.();
  for (const [id, key] of [["stroke-chip", "stroke"], ["fill-chip", "fill"]]) {
    const mixed = !!(state.selected.length && state.mixedPaint?.[key]);
    $(id).classList.toggle("mixed", mixed);
    if (mixed) $(id).title = `${$(id).getAttribute("aria-label")} · Mixed`;
  }
}
function setColour(which, n, already = false) {
  state[which] = n;
  if (which === "fill") state.fillPfx = null;
  if (state.mixedPaint) state.mixedPaint[which] = false;
  if (n) state.recentColors = [n, ...(state.recentColors || []).filter(c => c !== n)].slice(0, 8);
  paintSwatches();
  if (state.editing && admitted && state.selected.length && state.tool !== "fill") {
    applyPaint(state.selected, which === "stroke" ? "STROKE" : "FILL", n, already);
  } else if (already) refresh("Edited.");
}
function paletteBytes(ops, drawing = []) {
  if (!ops.length && !drawing.length) return 0;
  try {
    const pack = doc => state.api.encode(JSON.stringify(doc)).length;
    const next = clone(state.doc);
    const h = paletteHost(next);
    (h.ops ||= []).push(...ops);
    if (drawing.length) appendOps(next, drawing, state.page);
    return pack(next) - pack(state.doc);
  } catch {
    return [...ops, ...drawing].reduce((n, op) => n + (op[0] === "COLORA" ? 6 : op[0] === "COLOR" ? 5 : 8), 0);
  }
}
const paletteHost = doc => doc?.canvas || doc?.chunks?.find(c => c.type === "H");
function commitPaletteOps(ops) {
  if (ops.length) (paletteHost(state.doc).ops ||= []).push(...ops);
}
function commitColourOps(ops, which, paint) {
  if (!state.doc || !admitted) return;
  if (ops.length && !paletteHost(state.doc)) { setStatus("This card has no header to hold a colour."); return; }
  snapshot();
  commitPaletteOps(ops);
  setColour(which, which === "stroke" ? paint || 1 : paint, true);
}
function gradientBounds() {
  return (state.selected.length && boxes(state.doc).get(state.selected[0])) || pageSize(state.doc);
}
function gradientPickerStyle() {
  const slots = definedSlots(state.doc);
  const entry = slots.get(state.fill - 1);
  const seed = entry?.a != null ? entry : parseHex("#1d4ed8");
  const defaults = [{ ...seed, offset: 0, none: seed.a === 0 }, { ...parseHex("#ffffff"), offset: 255 }];
  if (!["LINGRAD", "RADGRAD", "CONIC"].includes(entry?.kind)) {
    return { kind: "LINGRAD", ...gradientGeometry("LINGRAD", 90, gradientBounds()), stops: defaults, slots };
  }
  // Keep intermediate stops from received gradients, including their original paint references.
  const stops = entry.stops.map(([offset, ref], i) => {
    if (i > 0 && i < entry.stops.length - 1) return [offset, ref];
    const p = slots.get(ref - 1);
    return { ...(p?.a != null ? p : parseHex("#888888")), offset, none: p?.kind === "COLORA" && p.a === 0 };
  });
  if (stops.length === 1) stops.push({ ...stops[0], offset: 255 });
  return { ...entry, stops: stops.length ? stops : defaults, slots };
}
function commitGradient(style) {
  const plan = planPaints(state.doc);
  let paint;
  try { paint = plan.gradient(style.kind, style, style.stops); }
  catch (err) { setStatus(err.message); return; }
  if (paint !== state.fill || state.mixedPaint?.fill || state.fillPfx || plan.ops().length) {
    commitColourOps(plan.ops(), "fill", paint);
  }
}
function resetCardTexture() {
  const defaults = state.savedDefaults ?? state;
  if (defaults.fill > 16 && pickerSpec(definedSlots(state.doc), defaults.fill)) {
    defaults.fill = 0;
    defaults.fillPfx = null;
  }
}

function texturePickerStyle() {
  const slots = definedSlots(state.doc);
  return {
    spec: pickerSpec(slots, state.fill), transform: transformFromPfx(state.fillPfx),
    colours: { stroke: pickerColour(slots, state.stroke, 1), fill: pickerColour(slots, state.fill, 2) },
  };
}

async function commitTexture(spec) {
  if (!state.editing || !admitted) return false;
  let plan;
  try { plan = texturePlan(state.doc, spec); }
  catch (err) { setStatus(err.message); return false; }
  if (plan.ops.length && !paletteHost(state.doc)) { setStatus("This card has no header to hold a colour."); return false; }
  if (plan.ops.length || state.selected.length) snapshot();
  commitPaletteOps(plan.ops);
  state.fill = plan.slot + 1;
  state.fillPfx = plan.pfx;
  const saved = state.selected.length ? await applyPaint(state.selected, "FILL", state.fill, true)
    : !plan.ops.length || await refresh("Edited.");
  if (!saved) { syncFromSelection(); return false; }
  paintSwatches();
  return true;
}

function editedPfx(paint, pfx, key, value) {
  const transform = transformFromPfx(pfx);
  if (key === "scalePct") delete transform.scaleYPct;
  return pfxFor(paint - 1, { ...transform, [key]: value });
}

// Texture fill opacity uses the existing ALPHA drawing state (0-255), scoped by the object's PUSH/POP.
function selectedOpacityGroups() {
  return state.selected.filter(id => resolve(state.doc, id)?.op?.[0] === "PUSH");
}
function textureOpacity() {
  const ids = selectedOpacityGroups();
  if (!ids.length) return state.opacity ?? 100;
  const hit = resolve(state.doc, ids[0]);
  const [a, b] = span(hit.list, hit.index);
  const alpha = hit.list.slice(a + 1, b).find(op => op[0] === "ALPHA");
  return alpha ? alpha[1] * 100 / 255 : 100;
}
async function commitTextureOpacity(pct) {
  pct = Math.max(0, Math.min(100, pct));
  if (!state.editing || !admitted) return false;
  if (!selectedOpacityGroups().length) { state.opacity = pct; return true; }
  const byte = Math.round(pct * 2.55);
  return editSelectedGroup(() => true, (list, a, b) => {
    for (let i = a + 1; i < b; i++) if (list[i][0] === "ALPHA") {
      if (byte >= 255) list.splice(i, 1); else list[i] = ["ALPHA", byte];
      return true;
    }
    if (byte >= 255) return false;
    let at = a + 1;
    while (["TRANSLATE", "ROTATE", "SCALE", "MATRIX", "OBJ"].includes(list[at]?.[0])) at++;
    list.splice(at, 0, ["ALPHA", byte]);
    return true;
  }, "Opacity updated.");
}
function commitTextureTransform(key, value) {
  if (!state.editing || !admitted || !state.fill) return false;
  if (state.selected.length) return applyPaint(state.selected, "FILL", state.fill, false, true, { key, value });
  state.fillPfx = editedPfx(state.fill, state.fillPfx, key, value);
  return true;
}
function swapColors() {
  const [stroke, fill] = [state.fill || 1, state.stroke];
  [state.stroke, state.fill] = [stroke, fill];
  state.fillPfx = null;
  if (state.mixedPaint) state.mixedPaint = { stroke: false, fill: false };
  paintSwatches();
  if (state.editing && admitted && state.selected.length) {
    applyPaint(state.selected, "STROKE", stroke, false, false);
    applyPaint(state.selected, "FILL", fill, true, true);
  }
}
function togglePalette(which) {
  const open = $("palette-pop");
  open?.remove();
  if (open?.dataset.which === which) return;
  closeStylePops();
  const chip = $(which + "-chip");
  const pop = Object.assign(document.createElement("div"), { id: "palette-pop" });
  pop.dataset.which = which;
  pop.setAttribute("role", "dialog");
  pop.setAttribute("aria-label", chip.getAttribute("aria-label"));
  const placePop = () => placeStylePop(pop, chip);
  function close() { pop.remove(); chip.focus(); }
  pop.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close();
    }
  });
  const panel = Object.assign(document.createElement("div"), { id: "palette-panel" });
  pop.append(panel);
  if (which === "stroke") {
    showSolidPanel(panel, which, placePop, close);
    placePop();
    panel.querySelector("[aria-pressed=true]")?.focus({ preventScroll: true });
    return;
  }

  const tabs = Object.assign(document.createElement("div"), { id: "fill-tabs" });
  tabs.setAttribute("role", "tablist");
  tabs.setAttribute("aria-label", "Fill");
  pop.prepend(tabs);
  panel.setAttribute("role", "tabpanel");
  function selectTab(tab, apply = false) {
    for (const button of tabs.children) {
      const selected = button === tab;
      button.setAttribute("aria-selected", String(selected));
      button.tabIndex = selected ? 0 : -1;
    }
    panel.setAttribute("aria-labelledby", tab.id);
    panel.replaceChildren();
    pop.refreshPanel = null;
    switch (tab.textContent) {
      case "None": {
        if (apply && (state.fill || state.mixedPaint?.fill)) setColour("fill", 0);
        const none = Object.assign(document.createElement("button"), {
          id: "fill-none-swatch", type: "button", className: "swatch none-swatch", title: "No fill", textContent: "∅",
        });
        none.setAttribute("aria-label", "No fill");
        none.setAttribute("aria-pressed", String(!state.fill));
        none.onclick = () => {
          if (state.fill || state.mixedPaint?.fill) setColour("fill", 0);
          close();
        };
        panel.append(none);
        break;
      }
      case "Solid":
        pop.refreshPanel = showSolidPanel(panel, which, placePop, close);
        break;
      case "Gradient":
        pop.refreshPanel = mountGradientPicker(panel, {
          getStyle: gradientPickerStyle, getBounds: gradientBounds, commitStyle: commitGradient,
        });
        break;
      case "Texture": {
        let storage;
        try { storage = window.localStorage; } catch { /* Storage may be unavailable. */ }
        pop.refreshPanel = mountTexturePicker(panel, {
          api: state.api, storage, getStyle: texturePickerStyle,
          commitStyle: commitTexture, commitTransform: commitTextureTransform,
          getOpacity: textureOpacity, commitOpacity: commitTextureOpacity, placePop, close,
        });
        break;
      }
    }
    placePop();
    tab.focus({ preventScroll: true });
  }
  for (const name of ["None", "Solid", "Gradient", "Texture"]) {
    const tab = Object.assign(document.createElement("button"), { type: "button", id: "fill-tab-" + name.toLowerCase(), textContent: name });
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-controls", panel.id);
    tab.onclick = () => selectTab(tab, true);
    tabs.append(tab);
  }
  tabs.onkeydown = event => {
    const buttons = [...tabs.children], i = buttons.indexOf(event.target);
    const count = buttons.length;
    const next = { ArrowRight: (i + 1) % count, ArrowLeft: (i + count - 1) % count, Home: 0, End: count - 1 }[event.key];
    if (next == null) return;
    event.preventDefault();
    selectTab(buttons[next], true);
  };
  const paint = resolvePaint(state.doc, state.fill);
  const name = paint.none ? "none" : paint.gradient ? "gradient" : paint.texture || paint.patterned ? "texture" : "solid";
  selectTab(tabs.querySelector("#fill-tab-" + name));
}

function showSolidPanel(host, which, placePop, close) {
  const slots = definedSlots(state.doc);
  const colours = Object.assign(document.createElement("div"), { className: "solid-colours" });
  host.append(colours);
  function row(label, className) {
    const grid = Object.assign(document.createElement("div"), { className: "swatches " + className });
    colours.append(Object.assign(document.createElement("p"), { className: "pop-label", textContent: label }), grid);
    return grid;
  }
  function swatch(parent, group, ref, title, css, choose) {
    const button = Object.assign(document.createElement("button"), { type: "button", className: "swatch", title, id: `palette-${group}-${ref}` });
    button.dataset.paintRef = ref;
    button.style.background = css;
    button.setAttribute("aria-pressed", String(state[which] === ref));
    button.onclick = () => { choose(); close(); };
    parent.append(button);
  }
  function applySolid(r, g, b, alpha) {
    const plan = planPaints(state.doc);
    let ref;
    try { ref = plan.solid(r, g, b, alpha); }
    catch (err) { setStatus(err.message); return; }
    if (plan.ops().length) commitColourOps(plan.ops(), which, ref);
    else setColour(which, ref);
  }

  const recent = row("Recent", "recent-row recent-fixed");
  const documentRow = row("Document colours", "recent-row");
  function renderColours(slots) {
    recent.replaceChildren();
    for (const ref of state.recentColors || []) {
      const paint = resolvePaint(state.doc, ref, slots);
      if (paint.hex) swatch(recent, "recent", ref, paint.title || `Recent · ${PALETTE_NAMES[ref - 1]}`, paint.css, () => setColour(which, ref));
    }
    documentRow.replaceChildren();
    const solids = documentSolids(state.doc, slots);
    documentRow.hidden = documentRow.previousElementSibling.hidden = !solids.length;
    for (const p of solids) {
      const ref = p.slot + 1;
      swatch(documentRow, "document", ref, resolvePaint(state.doc, ref, slots).title, p.css, () => setColour(which, ref));
    }
  }
  renderColours(slots);
  const grid = row("Palette", "standard-swatches");
  PALETTE_NAMES.forEach((name, i) => {
    const p = slots.get(i);
    const rgb = p?.a == null ? STANDARD_RGB[i] : [p.r, p.g, p.b];
    swatch(grid, "standard", i + 1, `Colour ${i + 1} · ${name}`, cssOf(...rgb, p?.a), () => {
      const alpha = which === "fill" ? resolvePaint(state.doc, state.fill).a : undefined;
      if (p?.a == null || (alpha != null && alpha < 255 && alpha !== p.a)) applySolid(...rgb, alpha ?? 255);
      else setColour(which, i + 1);
    });
  });
  const custom = Object.assign(document.createElement("button"), { type: "button", id: "palette-custom", textContent: "Custom…" });
  const editor = document.createElement("div");
  host.append(custom, editor);
  custom.onclick = () => {
    if (which === "fill") host.replaceChildren(editor);
    showCustomPanel(editor, which, placePop, close);
  };
  if (which !== "fill") return;

  const label = Object.assign(document.createElement("label"), { htmlFor: "fill-solid-opacity", className: "texture-slider" });
  const input = Object.assign(document.createElement("input"), { id: label.htmlFor, type: "range", min: 0, max: 100 });
  const output = document.createElement("output");
  output.htmlFor = input.id;
  label.append("Opacity", input, output);
  host.insertBefore(label, editor);
  input.oninput = () => { output.value = input.value + "%"; };
  input.onchange = () => {
    const paint = resolvePaint(state.doc, state.fill);
    if (!paint.hex) return;
    const { r, g, b } = parseHex(paint.hex);
    applySolid(r, g, b, Math.round(Number(input.value) * 255 / 100));
    renderColours(definedSlots(state.doc));
    sync();
    placePop();
  };
  function sync() {
    const paint = resolvePaint(state.doc, state.fill);
    input.disabled = !paint.hex;
    input.value = Math.round((paint.a ?? 255) * 100 / 255);
    output.value = input.value + "%";
    for (const b of host.querySelectorAll(".swatch")) b.setAttribute("aria-pressed", String(Number(b.dataset.paintRef) === state.fill));
  }
  sync();
  return sync;
}
function rgbaFromInputs(hexBox, alphaBox) {
  const parsed = parseHex(hexBox.value) || parseHex("#000000");
  parsed.a = Number(alphaBox.value);
  return parsed;
}
function showCustomPanel(host, which, placePop, close) {
  host.replaceChildren();
  const current = resolvePaint(state.doc || { chunks: [] }, state[which]);
  const seed = parseHex(current.hex || "#336699") || { r: 51, g: 102, b: 153, a: 255 };
  if (current.a != null) seed.a = current.a;
  const panel = document.createElement("div");
  panel.className = "custom-panel";
  panel.innerHTML = `<p class="pop-label">Custom colour</p>
    <div class="custom-row">
      <input id="custom-color" type="color" aria-label="Colour" value="${cssOf(seed.r, seed.g, seed.b)}">
      <input id="custom-hex" type="text" spellcheck="false" maxlength="9" aria-label="Hex colour" value="${cssOf(seed.r, seed.g, seed.b)}">
    </div>
    <div class="custom-row">
      <label for="custom-alpha">Opacity</label>
      <input id="custom-alpha" type="range" min="0" max="255" value="${seed.a}">
      <output id="custom-alpha-out" for="custom-alpha">${Math.round(seed.a / 255 * 100)}%</output>
    </div>
    <p id="custom-cost" class="cost-note"></p>
    <button type="button" id="custom-use" class="primary">Use colour</button>`;
  host.append(panel);
  const color = panel.querySelector("#custom-color");
  const hex = panel.querySelector("#custom-hex");
  const alpha = panel.querySelector("#custom-alpha");
  const out = panel.querySelector("#custom-alpha-out");
  const cost = panel.querySelector("#custom-cost");
  const sync = from => {
    if (from === "color") hex.value = color.value;
    else if (from === "hex") {
      const p = parseHex(hex.value);
      if (p) { color.value = cssOf(p.r, p.g, p.b); if (hex.value.replace("#","").length >= 8) alpha.value = p.a; }
    }
    out.textContent = `${Math.round(Number(alpha.value) / 255 * 100)}%`;
    const { r, g, b, a } = rgbaFromInputs(hex, alpha);
    const plan = planPaints(state.doc);
    const paint = plan.solid(r, g, b, a);
    const bytes = paletteBytes(plan.ops());
    cost.textContent = `${bytes} B`;
  };
  color.oninput = () => sync("color");
  hex.oninput = () => sync("hex");
  alpha.oninput = () => sync("alpha");
  panel.querySelector("#custom-use").onclick = () => {
    const { r, g, b, a } = rgbaFromInputs(hex, alpha);
    const plan = planPaints(state.doc);
    const paint = plan.solid(r, g, b, a);
    commitColourOps(plan.ops(), which, paint);
    close();
  };
  sync();
  hex.focus();
  hex.select();
  placePop();
}
// Set STROKE or FILL (and text colour with stroke) on each selected object.
function applyPaint(ids, key, value, already = false, refreshView = true, transformEdit = null) {
  if (!admitted || !state.editing) return;
  if (!already) snapshot();
  let changed = 0;
  const grouped = new Map();
  const slots = transformEdit && definedSlots(state.doc);
  editAndRemap(() => {
    const hits = ids.map(id => resolve(state.doc, id)).filter(hit => hit?.op)
      .sort((a, b) => b.index - a.index);
    for (const hit of hits) {
      if (key === "FILL") {
        const [a, b] = span(hit.list, hit.index);
        const style = styleBefore(hit.list, b - 1);
        const paint = transformEdit ? style.FILL : value;
        if (transformEdit && !pickerSpec(slots, paint)) continue;
        const pfx = transformEdit ? editedTransformPfx(paint, style.pfx.get(paint - 1), transformEdit.key, transformEdit.value,
          styleBefore(hit.list, a).pfx.get(paint - 1)) : state.fillPfx;
        if (hit.op[0] === "PUSH") {
          writeGroupFill(hit.list, a, b, style, paint, pfx, !!transformEdit);
        } else if (pfx) {
          const push = wrapStyledPrimitive(hit.list, a, [["FILL", paint], pfx.slice()]);
          grouped.set(hit.op, push);
        } else if (!transformEdit) {
          changePaint(hit.list, a, key, paint, style.FILL);
        }
        changed++;
        continue;
      }
      const keys = key === "STROKE" ? ["STROKE", "TCOLOR"] : [key];
      if (hit.op[0] === "PUSH") {
        const [a, b] = span(hit.list, hit.index);
        let depth = 0, found = new Set(), insertAt = a + 1;
        for (let i = a + 1; i < b - 1; i++) {
          const op = hit.list[i];
          if (op[0] === "PUSH") depth++;
          else if (op[0] === "POP") depth--;
          else if (!depth && keys.includes(op[0])) { op[1] = value; found.add(op[0]); }
          if (i === insertAt && ["TRANSLATE", "ROTATE", "SCALE"].includes(op[0])) insertAt = i + 1;
        }
        const hasText = hit.list.slice(a, b).some(op => op[0] === "TEXT" || op[0] === "TEXTPATH");
        for (const k of keys) {
          if (found.has(k) || (k === "TCOLOR" && !hasText)) continue;
          hit.list.splice(insertAt, 0, [k, value]);
        }
      } else {
        const k = hit.op[0] === "TEXT" && key === "STROKE" ? "TCOLOR" : key;
        changePaint(hit.list, hit.index, k, value, paintBefore(hit.list, hit.index)[k]);
      }
      changed++;
    }
    return true;
  }, grouped);
  if (refreshView) return refresh(changed ? "Edited." : "Nothing to colour.");
}

// Clipboard (in this page only): copies keep their own transform and paint.
function selectedSlices() {
  return state.selected.map(id => resolve(state.doc, id)).filter(hit => hit?.op && hit.list === hit.chunk.ops)
    .map(hit => { const [a, b] = span(hit.list, hit.index); return clone(hit.list.slice(a, b)); });
}
function doCopy() {
  const slices = selectedSlices();
  if (!slices.length) { setStatus("Select something to copy."); return false; }
  state.clipboard = { slices, pasted: 0 };
  setStatus(`Copied ${slices.length} object${slices.length > 1 ? "s" : ""}.`);
  updateCommands();
  return true;
}
function doCut() {
  if (!doCopy()) return;
  state.clipboard.pasted = -1;
  doDelete();
}
function doPaste() {
  const clip = state.clipboard;
  if (!clip?.slices.length || !state.editing || !admitted) return;
  clip.pasted++;
  const offset = clip.pasted * state.grid * 2;
  snapshot();
  const ids = editAndRemap(() => clip.slices.map(ops => {
    const id = appendOps(state.doc, clone(ops), state.page);
    if (offset) nudge(state.doc, [id], offset, offset);
    return id;
  }));
  state.selected = ids || [];
  refresh(`Pasted ${state.selected.length} object${state.selected.length === 1 ? "" : "s"}.`);
}
function doSelectAll() {
  if (!state.doc || !state.editing) return;
  state.selected = hitsIn(state.doc, -1e6, -1e6, 2e6, 2e6).filter(selectable);
  state.inspected = null;
  renderTree();
  renderProps();
  syncFromSelection();
  markTool();
  drawOverlay();
  syncPopover();
  setStatus(`${state.selected.length} selected.`);
}


function restoreHistory(action){
  if(!state.session)return;
  state.session.remember(historyEntry());
  if(!state.session[action]())return;
  restoreEntry(state.session.context);
  if (cardForm?.active) cardForm.restore(state.doc);
  refresh(action==="undo"?"Undone.":"Redone.");
}
const undo=()=>restoreHistory("undo");
const redo=()=>restoreHistory("redo");

function doDelete() {
  const ids = state.selected.filter(id => !isLocked(id) && !isHidden(id));
  if (!ids.length) return;
  snapshot();
  editAndRemap(() => { removeIds(state.doc, ids); return true; });
  state.selected = [];
  $("popover").hidden = true;
  refresh("Edited.");
}

function doDuplicate() {
  if (!state.selected.length) return;
  snapshot();
  duplicateIds(state.doc, state.selected, state.grid, state.grid);
  refresh("Edited.");
}

function doGroup() {
  if ($("group").disabled) return;
  snapshot();
  const id = editAndRemap(() => groupIds(state.doc, state.selected));
  state.selected = id ? [id] : [];
  refresh("Edited.");
}

function doUngroup() {
  if (state.selected.length !== 1 || resolve(state.doc, state.selected[0])?.op[0] !== "PUSH") {
    setStatus("Nothing to ungroup.");
    return;
  }
  snapshot();
  editAndRemap(() => {
    ungroup(state.doc, state.selected[0]);
    return true;
  });
  state.selected = [];
  refresh("Edited.");
}

// Reconnect editor state to surviving operations when tree paths change.
function editAndRemap(edit, replacements) {
  const oldIds = new Set([...state.hidden, ...state.locked, ...state.layerOpen, ...state.nudges.keys(), ...state.selected, ...Object.keys(state.doc.names || {})]);
  const oldOps = new Map([...oldIds].map(id => [id, resolve(state.doc, id)?.op]));
  const result = edit();
  if (!result || !oldIds.size) return result;
  const paths = new Map();
  function visit(node) {
    if (node.op) paths.set(node.op, node.id);
    for (const child of node.children || []) visit(child);
  }
  for (const root of buildTree(state.doc)) visit(root);
  const path = id => paths.get(replacements?.get(oldOps.get(id)) ?? oldOps.get(id));
  state.selected = state.selected.map(path).filter(Boolean);
  state.hidden = new Set([...state.hidden].map(path).filter(Boolean));
  state.locked = new Set([...state.locked].map(path).filter(Boolean));
  state.layerOpen = new Set([...state.layerOpen].map(path).filter(Boolean));
  const remap = entries => entries.filter(([id]) => path(id)).map(([id, value]) => [path(id), value]);
  state.nudges = new Map(remap([...state.nudges]));
  if (state.doc.names) state.doc.names = Object.fromEntries(remap(Object.entries(state.doc.names)));
  return result;
}

function doSymbol() {
  if (!state.selected.length) return;
  if (nextUserId(state.doc) == null) { setStatus("All 127 user symbol ids are in use."); return; }
  snapshot();
  const made = editAndRemap(() => makeSymbol(state.doc, state.selected));
  state.selected = made ? [made.node] : [];
  renderLibraries();
  refresh(made ? `Edited. Saved as symbol ${made.id}.` : "Select a drawing first.");
}

function safeStem(name) {
  return name.trim().replace(/[\\/:*?"<>|\x00-\x1f]/g, "-").replace(/\.(?:sbrd|scribe-bundle)$/i, "").replace(/[. ]+$/, "");
}

function drawingFilename(suffix, fallback = "message") {
  const stem = safeStem($("filename").value);
  if (stem) return stem + suffix;
  if (fallback === "frame" || fallback === "animation") return fallback + suffix;
  // A new drawing with no file name can use its title, label or pin.
  const ops = state.doc?.chunks.find(c => c.type === "D")?.ops || [];
  const text = ops.find(o => (o[0] === "TEXT" && o[2]) || (o[0] === "GEOMARK" && o[4]));
  const label = text && (text[0] === "TEXT" ? text[2] : text[4]);
  const title = safeStem(String(label || "")).replace(/\s+/g, " ").slice(0, 52).trim();
  return (title || fallback) + "-" + new Date().toISOString().slice(0, 10) + suffix;
}

function askCopyName(name) {
  const dialog = $("save-copy-dialog"), field = $("copy-filename");
  return new Promise(resolve => {
    dialog.returnValue = "";
    field.value = name;
    const validate = () => field.setCustomValidity(safeStem(field.value) ? "" : "Enter a file name.");
    field.oninput = validate;
    validate();
    $("copy-cancel").onclick = () => dialog.close();
    dialog.onclose = () => resolve(dialog.returnValue === "save" ? safeStem(field.value) + ".sbrd" : null);
    dialog.showModal();
    field.focus();
    field.setSelectionRange(0, Math.max(0, name.length - 5));
  });
}

let savingLocalFile = false;
async function saveLocalFile({ copy = false } = {}) {
  const session = state.session;
  if (!session || savingLocalFile) return false;
  savingLocalFile = true;
  const snapshot = state.bytes;
  const meta = session.meta;
  const paired = Object.keys(meta).length > 0;
  let name = drawingFilename(copy ? (session.changed ? "-edited.sbrd" : "-copy.sbrd") : ".sbrd");
  const native = /Android/i.test(navigator.userAgent) && (window.__TAURI_INTERNALS__?.invoke || window.__TAURI__?.core?.invoke);
  let write = writeFileBytes;
  try {
    const design = !cardForm.active && !state.reply && session.changed;
    let bytes = state.received && !design ? session.encode() : session.designBytes({ blankStation: design });
    if (copy && session.changed) {
      const doc = JSON.parse(state.api.decode_json(bytes));
      if (doc.version === 1) {
        doc.grammar = doc.version = 2;
        doc.form = "file";
        for (const chunk of doc.chunks) if (chunk.type === "T") delete chunk.tcrc;
        bytes = state.api.encode(JSON.stringify(doc));
      }
    }
    // Keep the native picker when available. Browser download fallback
    // still needs a name and a way to cancel before writing either file.
    if (copy && !native && !(paired ? window.showDirectoryPicker : window.showSaveFilePicker)) {
      name = await askCopyName(name);
      if (!name) { setStatus("Save cancelled."); return false; }
      if (state.session !== session || state.bytes !== snapshot) return false;
    }
    let directory;
    if (copy && !native && paired && window.showDirectoryPicker) {
      directory = await window.showDirectoryPicker({ mode: "readwrite" });
    }
    if (directory || (copy && !native && !paired && window.showSaveFilePicker)) {
      write = async (filename, data) => {
        const handle = directory ? await directory.getFileHandle(filename, { create: true })
          : await window.showSaveFilePicker({ suggestedName: filename, types: [{ description: "SCRIBE card", accept: { "application/vnd.scribe": [".sbrd"] } }] });
        if (!handle) return false;
        const stream = await handle.createWritable();
        await stream.write(data);
        await stream.close();
        return handle.name;
      };
    }
    if (!await saveCardFiles(name, bytes, meta, write)) {
      setStatus("Save cancelled.");
      return false;
    }
    if (state.session !== session || state.bytes !== snapshot) return false;
    markSaved();
    if (paired) setStatus(native || directory ? "Card and metadata saved." : "Card and metadata downloads requested.");
    else if (copy) setStatus(session.changed ? "Saved the edited copy. The received file is unchanged." : "Saved the original bytes.");
    return true;
  } catch (error) {
    setStatus(error?.name === "AbortError" ? "Save cancelled." : error.message || "Save incomplete.");
    return false;
  } finally {
    savingLocalFile = false;
  }
}
// Share hands the .sbrd file to the system share sheet (mail, chat, Nearby
// Share and so on). Browsers without file sharing save the file instead so it
// can be attached by hand.
async function shareCard(bytes = outgoingBytes(), silent = false) {
  if (!bytes) return;
  const name = drawingFilename(".sbrd");
  const file = new File([bytes], name, { type: "application/octet-stream" });
  if (navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ files: [file], title: name });
      if (!silent) setStatus(`Shared ${name}.`);
    } catch (error) {
      if (!silent && error?.name !== "AbortError") setStatus(`Could not share: ${error?.message || error}. Use Save instead.`);
    }
    return;
  }
  downloadBytes(name, bytes);
  if (!silent) setStatus(`This browser cannot share files directly, so ${name} was saved. Attach it to an email or message, or send it by radio.`);
}

async function shareBundle() {
  const name = drawingFilename(".scribe-bundle");
  const meta = { ...state.session.meta, shared_by: station().call };
  const card = bundleDesign(state.api, state.session.encode());
  const frame = JSON.parse(state.api.receiver_export(card, 0, true, 0, 0, 1, 0));
  const scale = Math.min(1, 320 / Math.max(frame.width, frame.height));
  const width = Math.max(1, Math.round(frame.width * scale));
  const height = Math.max(1, Math.round(frame.height * scale));
  const svg = new DOMParser().parseFromString(frame.svg, "image/svg+xml").documentElement;
  svg.setAttribute("width", width);
  svg.setAttribute("height", height);
  const canvas = await rasterFrame({ svg: new XMLSerializer().serializeToString(svg), width, height });
  const png = await new Promise((resolve, reject) => {
    canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error("Could not create thumbnail.")), "image/png");
  });
  const bytes = writeCardBundle({ card, meta, thumb: new Uint8Array(await png.arrayBuffer()) });
  const file = new File([bytes], name, { type: "application/octet-stream" });
  if (navigator.canShare?.({ files: [file] })) {
    await navigator.share({ files: [file], title: name });
  } else {
    downloadBytes(name, bytes, file.type);
  }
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

async function enterDesigner(proposed) {
  const session = state.session;
  const scrub = session.needsScrub(state.receivedViaTransport, station().call);
  if (scrub || proposed) {
    if (scrub && messageHeader.changed && !await confirmReplace({ messageOnly: true })) return false;
    if (session.signed && !await confirmUnsignedEdit() || session !== state.session) return false;
    try {
      session.startDesign(proposed ?? session.model, { scrub, confirmEdit: () => true });
    } catch { return false; }
    cardForm.close();
    if (scrub) messageHeader.reset();
    restoreEntry();
    refresh();
  }
  setEditMode(true);
  return true;
}

function setEditMode(editing) {
  state.insertOnce = false;
  state.editing = editing;
  $("qso-form").inert = !editing && !cardForm?.active;
  state.drag = state.draft = null;
  state.points = [];
  state.penOut = [];
  state.rubber = null;
  state.selected = [];
  state.inspected = null;
  state.tool = "select";
  state.viewOnly = false;
  $("viewonly").checked = false;
  $("popover").hidden = true;
  document.body.classList.toggle("card-edit", editing);
  $("mode").textContent = editing ? "Done" : "Edit";
  $("mode").classList.toggle("primary", !editing);
  syncPaperColour();
  $("mode").title = editing ? "Keep changes and return to view mode" : "Edit this card";
  $("editing-banner").hidden = !editing;
  for (const node of document.querySelectorAll("#draw-panel, #libraries-panel, .tree-panel, #props-panel")) node.hidden = !editing;
  // The palette stays on screen in view mode (tools greyed, with an Edit
  // button) so the tools are never a hidden mode away.
  $("tool-palette").hidden = !editing && !state.doc;
  for (const button of document.querySelectorAll('.lib-tabs [data-lib-jump="symbols"], .lib-tabs [data-lib-jump="map"], .lib-tabs [data-lib-jump="parts"], .lib-tabs [data-lib-jump="art"]')) button.hidden = !editing;
  $("palette-pop")?.remove();
  animation?.mode(editing);
  if (state.view && state.session) {
    if (state.session.standaloneTemplate) showBytes(state.bytes);
    else seek(0);
  }
  $("scrub").hidden = document.querySelector('label[for="scrub"]').hidden = editing || !state.duration;
  updateGuide();
  markTool();
  drawOverlay();
  animation?.mark();
}
function resetLayers() {
  state.hidden.clear();
  state.locked.clear();
  state.layerOpen.clear();
  state.lastLayerClick = null;
}
function clearView() {
  cancelFile();
  $("shared-by").hidden = true;
  $("shared-by").textContent = "";
  state.cycle = null;
  circuit?.reset();
  player.reset();
  state.nudges.clear();
  state.orbit = { yaw: 0, pitch: 0, zoom: 0 };
  state.mapZoom = 1;
  state.mapPan = { x: 0, y: 0 };
  state.time = 0;
  state.page = 0;
  state.viewOnly = false;
  state.points = [];
  state.draft = state.drag = null;
  updateGuide();
  $("popover").hidden = true;
  $("viewonly").checked = false;
  $("scrub").value = "0";
}

async function resetView() {
  if (state.received) {
    if (messageHeader.changed && !await confirmReplace({ messageOnly: true })) return;
    const opening = openBytes(state.received, $("name").textContent, {autoplay: false, report: state.receivedReport, meta: state.session.originalMeta, receivedViaTransport: state.receivedViaTransport, transportSender: state.transportSender});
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
    chunk.ops = chunk.ops.filter((op) => op[0] !== "SIG" && op[0]!=="HASH");
  }
}

function saveSidecar() {
  const body = JSON.stringify({
    nudges: [...state.nudges.entries()],
    orbit: state.orbit,
    mapZoom: state.mapZoom || 1,
    mapPan: state.mapPan || { x: 0, y: 0 },
    time: state.time || 0,
  }, null, 2);
  downloadBytes(drawingFilename(".view.json"), new TextEncoder().encode(body), "application/json");
  setStatus("View sidecar saved. The received file was not changed.");
}

function exportSource() {
  const bytes = state.bytes;
  const { yaw, pitch, zoom } = state.orbit;
  const hide = !$("include-verify").checked;
  const page = state.page;
  const transform = mapTransform();
  const mapAdjusted = state.mapZoom !== 1 || state.mapPan.x !== 0 || state.mapPan.y !== 0;
  return (time) => {
    const info = JSON.parse(state.api.receiver_export(bytes, time, hide, yaw, pitch, zoom, page));
    if (mapAdjusted) {
      const svg = new DOMParser().parseFromString(info.svg, "image/svg+xml").documentElement;
      groupDrawing(svg, transform);
      info.svg = new XMLSerializer().serializeToString(svg);
    }
    return info;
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

async function rasterFrame({ svg, width, height }) {
  checkRasterSize(width, height);
  const img = await loadSvg(svg);
  checkRasterSize(img.naturalWidth, img.naturalHeight);
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  canvas.getContext("2d").drawImage(img, 0, 0, width, height);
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
  const frame = exportSource()(state.time || 0);
  if (!frame.svg) return;
  if (kind === "svg") {
    downloadBytes(drawingFilename(".svg", "frame"), new TextEncoder().encode(frame.svg), "image/svg+xml");
  } else {
    const canvas = await rasterFrame(frame);
    const type = kind === "jpeg" || kind === "pdf" ? "image/jpeg" : "image/png";
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, type, 0.92));
    const bytes = new Uint8Array(await blob.arrayBuffer());
    if (kind === "pdf") downloadBytes(drawingFilename(".pdf", "frame"), pdfFromJpeg(bytes, canvas.width, canvas.height), "application/pdf");
    else downloadBytes(drawingFilename(kind === "jpeg" ? ".jpg" : ".png", "frame"), bytes, type);
  }
  setStatus("Exported the current page and frame, not the whole document.");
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
      : await recordWebm(render, Math.max(timeline.duration_ms, state.duration * 1000), state.view.audio, state.doc);
    downloadBytes(drawingFilename(`.${kind}`, "animation"), data, kind === "gif" ? "image/gif" : "video/webm");
    setStatus(`Exported ${kind.toUpperCase()} animation.`);
  } catch (err) {
    setStatus(String(err.message || err));
  } finally {
    exporting = false;
    updateFileActions();
  }
}

function receivedInfo() {
  if (!state.received) return;
  try {
    const info = JSON.parse(state.api.reply_info(state.received, state.transportSender));
    if (!info.error && info.reply_ref) return info;
  } catch { /* A partial receipt may have no reply reference. */ }
}

function setReceived(bytes, report, transportSender, receivedViaTransport = false) {
  state.received = bytes;
  state.receivedViaTransport = receivedViaTransport;
  state.receivedReport = report;
  state.transportSender = transportSender;
  $("received-card").hidden = $("reply-card").hidden = !receivedInfo();
}

function setReplyMode(reply) {
  if (state.reply === reply) return;
  state.reply = reply;
  document.body.classList.toggle("reply-mode", !!reply);
  $("change-look").textContent = reply ? "Change card" : "Change look";
  $("change-look").hidden = !!reply && reply.allowedIds.length <= 1;
  const fill = $("fill-form");
  if (reply?.kind === "form") {
    $("view").after($("message-header"));
    fill.textContent = "Fill form";
    $("fill-bar").append(fill);
  } else if ($("fill-bar").contains(fill)) {
    fill.textContent = "Fill form data";
    $("form-version").after(fill);
    $("qso-form").after($("message-header"));
  }
  const radioCall = $("radio-call");
  if ($("fill-bar").contains(radioCall)) $("radio-send").before(radioCall.closest("label"));
  layoutControls();
}

export async function openBytes(bytes, name, options) {
  return displayBytes(bytes, name, options);
}

function displayBytes(bytes, name, {autoplay = true, report, transportSender, receivedViaTransport = transportSender != null, meta, reply = null, draft = false, onReceipt, bundle = false, sharedBy = ""} = {}, initial) {
  checkInputSize(bytes.byteLength);
  cardForm.close();
  setReplyMode(reply);
  setEditMode(false);
  clearView();
  state.receipt = null;
  state.loadNotice = "";
  resetCardTexture();
  state.session=openSession(bytes, meta, initial?.doc);
  admitted = initial?.admitted ?? state.api.edit_admitted(bytes);
  state.bytes = state.session.original();
  markSaved(draft ? null : state.bytes);
  state.displayBytes = state.bytes;
  state.dirty = false;
  resetLayers();
  state.selected = [];
  state.pending=null;
  state.doc = state.session.model;
  const msg = state.doc.msg;
  messageHeader.reset(msg, !!reply);
  const empty = isEmptyCard(state.doc, () => admitted);
  if (empty) {
    state.doc = null;
    admitted = false;
    if (!$("send-review").hidden) $("review-back").click();
    if ($("qr-dialog").open) $("qr-dialog").close();
    name = "empty card";
    setReplyMode(null);
  } else {
    state.doc.names = state.doc.names || {};
  }
  state.originalContent = state.doc ? wireContent(state.doc) : null;
  setReceived(empty || reply || draft || bundle ? null : state.bytes, report, transportSender, receivedViaTransport);
  $("save-original").disabled = !state.received;
  $("name").textContent = name || "opened file";
  if (!empty && sharedBy) {
    $("shared-by").textContent = `Shared by ${sharedBy}`;
    $("shared-by").hidden = false;
  }
  $("filename").value = (name || "message").replace(/\.(?:sbrd|scribe-bundle)$/i, "");
  showBytes(state.bytes, initial);
  if (empty) {
    drawOverlay();
    renderTree();
    $("inventory").replaceChildren();
    $("repeat").hidden = true;
    setStatus("");
    return;
  }
  drawOverlay();
  renderTree();
  renderProps();
  renderInventory();
  renderLibraries();
  renderRepeat();
  state.libTabPicked = false;
  suggestLibraryTab();
  if (admitted) cardForm.restore(state.doc);
  if (cardForm.active) {
    setEditMode(false);
    showLibrary("templates", { picked: false });
  }
  if (autoplay) player.autoplay();
  setStatus(state.loadNotice);
  onReceipt?.(msg?.subject || name, addressedToStation(msg, transportSender), bytes);
}

async function newDrawing() {
  if (!await confirmReplace()) return;
  if (state.anim) { state.anim.open = false; state.anim.record = false; stopAnim(); }
  $("popover").hidden = true;
  cardForm.close();
  setReplyMode(null);
  clearView();
  state.receipt = null;
  state.loadNotice = "";
  messageHeader.reset();
  // Open the authored bytes so the session and the editor start with the same canvas model.
  resetCardTexture();
  state.session = openSession(state.api.encode(JSON.stringify(newDrawingDoc())));
  markSaved(state.session.original());
  state.doc = state.session.model;
  state.doc.names = {};
  setReceived(null);
  admitted = true;
  state.libTabPicked = false;
  state.points = []; state.draft = state.rubber = null;
  setEditMode(true);
  $("save-original").disabled = true;
  state.originalContent = null;
  state.dirty = true;
  resetLayers();
  state.selected = [];
  state.pending=null;
  $("name").textContent = "new drawing";
  $("filename").value = "";
  refresh("New drawing.");
}


const OP_NAMES = {
  LINE: "Line", POLYLINE: "Polyline", ARC: "Arc",
  RECT: "Rectangle", RRECT: "Rounded rectangle", ELLIPSE: "Ellipse", CIRCLE: "Circle",
  PIE: "Pie", POLYGON: "Polygon",
  TEXT: "Text", FIELD: "Field",
  USE: "Symbol", IMAGE: "Image", QR: "QR code", CHART: "Chart",
  GEOPATH: "Map path", GEOMARK: "Map pin", MAPVIEW: "Map",
};

function drawingOpsOf(slice) {
  return (slice || []).filter(op => {
    const n = op[0];
    if (!n || n === "PUSH" || n === "POP" || n === "MOVE" || n === "P_MOVE" || n === "P_END" || n === "P_CLOSE" || n === "OBJ" || n === "OBJ_END") return false;
    if (["TRANSLATE", "ROTATE", "SCALE", "MATRIX", "STROKE", "FILL", "WIDTH", "DASH", "DASHOFF", "CAPJOIN", "MARKERS", "PFX",
         "TSIZE", "TCOLOR", "TALIGN", "FONT", "ALPHA", "TALIGN"].includes(n)) return false;
    return true;
  });
}

function friendlyName(id) {
  const named = state.doc?.names?.[id];
  if (named) return named;
  const hit = resolve(state.doc, id);
  if (!hit?.op) return "";
  const slice = hit.op[0] === "PUSH" ? sliceOf(id) : [hit.op];
  const drawings = drawingOpsOf(slice);
  const use = drawings.find(op => op[0] === "USE");
  if (use && drawings.every(op => op[0] === "USE")) {
    const name = symbolName(use[1]);
    return name ? `Symbol: ${name}` : "Symbol";
  }
  const kinds = [...new Set(drawings.map(op => op[0]?.startsWith("P_") ? "PATH" : op[0]))];
  if (kinds.length === 1) {
    if (kinds[0] === "PATH") return "Path";
    return OP_NAMES[kinds[0]] || "";
  }
  if (kinds.includes("TEXT") && kinds.every(k => k === "TEXT" || k === "LINE")) return "Dimension";
  if (drawings.length > 1 || hit.op[0] === "PUSH") return "Group";
  return OP_NAMES[hit.op[0]] || "";
}

function syncPopover() {
  if (state.selected.length === 1) showPopover(state.selected[0]);
  else $("popover").hidden = true;
}
function showPopover(id) {
  const box = $("popover");
  const node = resolve(state.doc, id);
  if (!node || !node.op) { box.hidden = true; return; }
  const slice = sliceOf(id);
  const title = friendlyName(id);
  const lines = title ? [title] : [];
  let qr = "";
  for (const item of slice) {
    if (item[0] === "TEXT") {
      const words = String(item[2] || "");
      if (words && words !== title) lines.push(words);
    }
    if (item[0] === "QR") { qr = String(item[4] || ""); if (qr && qr !== title) lines.push(qr); }
    if (item[0] === "GEOMARK") {
      const mark = String(item[4] || "");
      if (mark && mark !== title) lines.push(mark);
    }
    if (item[0] === "CHART") {
      const sets = (state.doc.chunks || []).flatMap((c) => (c.ops || []).filter((row) => row[0] === "DATASET"));
      const set = sets.find(row => row[1] === item[4]) || sets[0];
      if (set) {
        const table = dsTable(set);
        if (table.title && table.title !== title) lines.push(table.title);
        for (const row of table.series) lines.push(`${row.name}: ${row.vals.map(v => Math.round(v * 1000) / 1000).join(", ")}`);
      }
    }
  }
  if (state.view && state.view.spice && slice.some((item) => item[0] === "USE" || item[0] === "SCHEM")) {
    lines.push(state.view.spice.split("\n").slice(0, 8).join("\n"));
  }
  const link = slice.find(item => item[0] === "LINK");
  if (link && link[5] && !lines.includes(link[5])) lines.push(link[5]);
  const useful = lines.filter(Boolean);
  if (!useful.length) { box.hidden = true; return; }
  box.innerHTML = useful.map((line) => `<p>${escapeHtml(line)}</p>`).join("");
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
  box.hidden = false;
  placePopover(boxes(state.doc).get(id));
}

// Keep the description chip off the selected object and its handles: prefer
// the right side, then the left, then fully below (or above) with a clear gap.
function placePopover(hitBox) {
  const box = $("popover");
  if (!hitBox || box.hidden) return;
  const scale = overlayScale();
  const frame = handlePoints(hitBox, scale);
  const picture = $("picture"), view = $("view");
  const gap = HANDLE_HIT_PX + 10;
  const fx = k => picture.offsetLeft + frame[k][0] * scale;
  const fy = k => picture.offsetTop + frame[k][1] * scale;
  const w = box.offsetWidth, h = box.offsetHeight;
  const minX = 4, maxX = view.scrollLeft + view.clientWidth - w - 4;
  const minY = view.scrollTop + 4, maxY = view.scrollTop + view.clientHeight - h - 4;
  const rightX = fx("ne") + gap, leftX = fx("nw") - gap - w, topY = fy("nw");
  let x, y;
  if (rightX <= maxX) { x = rightX; y = Math.max(minY, Math.min(topY, maxY)); }
  else if (leftX >= minX) { x = leftX; y = Math.max(minY, Math.min(topY, maxY)); }
  else {
    x = Math.max(minX, Math.min(fx("sw"), maxX));
    const below = fy("sw") + gap, above = fy("rot") - gap - h;
    y = below <= maxY ? below : Math.max(minY, above);
  }
  box.style.left = `${Math.max(minX, Math.min(x, maxX))}px`;
  box.style.top = `${Math.max(minY, Math.min(y, maxY))}px`;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

function seek(time) {
  state.time = time;
  $("scrub").value = String(Math.round(time * 1000));
  if (state.view?.timeline?.duration_ms) {
    const info = receiver(state.displayBytes || state.bytes, time);
    state.view = info;
    if (state.editing && !animation?.locked) measureProjections(state.doc, info, time);
    paintFrame(info);
    if (state.inspected || state.selected.length) drawOverlay();
  }
}

function onKey(ev) {
  if (ev.defaultPrevented) return;
  if(!state.editing || animation?.locked || document.querySelector("dialog[open]") || document.body.classList.contains("reviewing-send"))return;
  if (!cardForm || cardForm.active || state.reply) return;
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName) || ev.target.isContentEditable ||
    /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || "") || !!cellInput;
  if (typing) return;
  // With a table selected, typing goes into a cell instead of firing tool shortcuts.
  const table = !state.viewOnly && selectedTable();
  if (table && !ev.ctrlKey && !ev.metaKey && !ev.altKey && (ev.key.length === 1 || ev.key === "Enter" || ev.key === "F2")) {
    ev.preventDefault();
    const at = state.tableCell || { r: 0, c: 0 };
    openCellEditor(at.r, at.c);
    if (ev.key.length === 1 && cellInput) cellInput.input.value = ev.key;
    return;
  }
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "z") {
    ev.preventDefault();
    $(ev.shiftKey ? "redo" : "undo").click();
    return;
  }
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "y") { ev.preventDefault(); $("redo").click(); return; }
  if (state.inspected && ev.key !== "Escape") {
    if (!ev.ctrlKey && !ev.metaKey && circuit.shortcut(ev.key)) ev.preventDefault();
    return;
  }
  const mod = ev.metaKey || ev.ctrlKey, key = ev.key.toLowerCase();
  if (mod && !ev.shiftKey && !ev.altKey && ["c", "x", "v", "a"].includes(key)) {
    ev.preventDefault();
    $({c: "copy", x: "cut", v: "paste", a: "select-all"}[key]).click();
    return;
  }
  if (!mod && !ev.altKey && !ev.shiftKey && ev.key.length === 1) {
    if (key === "x") { swapColors(); return; }
    const tool = TOOLS.find(row => row[3].toLowerCase() === key);
    if (tool) { ev.preventDefault(); chooseTool(tool[0]); return; }
  }
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "d") { ev.preventDefault(); $("duplicate").click(); }
  else if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "g") {
    ev.preventDefault();
    $(ev.shiftKey ? "ungroup" : "group").click();
  } else if (ev.key === "Delete" || ev.key === "Backspace") $("delete").click();
  else if (ev.key === "Tab" && (ev.target === document.body || ev.target.closest?.("#view"))) {
    // Tab and Shift+Tab step through the objects on this page.
    const ids = [...boxes(state.doc).keys()].filter(id => !id.includes(".b") && onPage(id) && resolve(state.doc, id)?.chunk.type === "D");
    if (!ids.length) return;
    ev.preventDefault();
    const at = ids.indexOf(state.selected[0]);
    const next = ids[(at + (ev.shiftKey ? -1 : 1) + ids.length) % ids.length] ?? ids[0];
    selectOnly(next);
    showPopover(next);
  }
  else if (ev.key === "Escape" && state.multiPick) {
    setMultiPick(false);
  }
  else if (ev.key === "Escape") {
    // Escape leaves any drawing or placement tool for Select; a second Escape clears the selection.
    if ($("line-pop") || $("char-pop")) { closeStylePops(); ev.preventDefault(); return; }
    const busy = state.points.length || state.draft;
    cancelPoints();
    if (state.tool !== "select") chooseTool("select");
    else if (!busy) selectOnly(null);
  }
  else if (ev.key === "Enter" && ev.target.tagName !== "BUTTON") $("finish-points").click();
  else if (!admitted || !state.selected.length) return;
  else if (ev.key === "ArrowLeft") { snapshot(); nudge(state.doc, state.selected, -state.grid, 0); refresh("Edited."); }
  else if (ev.key === "ArrowRight") { snapshot(); nudge(state.doc, state.selected, state.grid, 0); refresh("Edited."); }
  else if (ev.key === "ArrowUp") { snapshot(); nudge(state.doc, state.selected, 0, -state.grid); refresh("Edited."); }
  else if (ev.key === "ArrowDown") { snapshot(); nudge(state.doc, state.selected, 0, state.grid); refresh("Edited."); }
  else if (ev.key === "[") $("back").click();
  else if (ev.key === "]") $("forward").click();
}

// Examples gallery from app/web (examples/catalog.json), listed in the Samples panel.
let examplesCatalog = [];
async function loadExamples() {
  const list = $("examples-list");
  if (!list) return;
  try { examplesCatalog = checkExampleCatalog(await fetchJson("examples/catalog.json")); }
  catch { return; }
  const paint = () => {
    const query = ($("examples-search")?.value || "").trim().toLowerCase();
    const items = examplesCatalog.filter((item) =>
      `${item.id} ${item.name} ${item.category} ${item.description}`.toLowerCase().includes(query));
    list.replaceChildren(...items.map((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.id = item.id;
      const about = document.createElement("small");
      about.textContent = `${item.category} · ${item.description}`;
      button.append(document.createTextNode(item.name), about);
      button.addEventListener("click", () => openExample(item));
      return button;
    }));
  };
  if ($("examples-search")) $("examples-search").oninput = paint;
  paint();
}

// Sample and gallery downloads share the pending-file guard with file opens, so an
// edit, clear or newer open made while they download cancels them.
function beginSampleLoad() {
  cancelFile();
  const request = new AbortController();
  setPendingFile(request);
  return request;
}
function endSampleLoad(request) {
  if (pendingFile === request) setPendingFile(null);
}

async function openExample(item) {
  if (!await confirmReplace()) return;
  const request = beginSampleLoad();
  const { signal } = request;
  try {
    if (!/^[a-zA-Z0-9_-]+\/[a-zA-Z0-9_-]+\.sbrd$/.test(item.file)) throw Error("Invalid example file path");
    const bytes = await fetchBytes("examples/" + item.file, undefined, signal);
    if (signal.aborted) return;
    endSampleLoad(request);
    await openBytes(bytes, item.name);
  } catch (err) {
    if (!signal.aborted) setStatus("Could not open " + item.name + ": " + String(err.message || err));
  } finally {
    endSampleLoad(request);
  }
}

async function openSample(item, { onlyIfEmpty = false } = {}) {
  if (onlyIfEmpty && (state.session || pendingFile)) return;
  if (!onlyIfEmpty && !await confirmReplace()) return;
  if (onlyIfEmpty && (state.session || pendingFile)) return;
  const request = beginSampleLoad();
  const { signal } = request;
  let bytes;
  try {
    // The Pages catalog points to bundled files, not inline data/base64 URLs.
    if (!/^samples\/[a-zA-Z0-9_-]+\.sbrd$/.test(item.file)) throw Error("Invalid sample file path");
    bytes = await fetchBytes(item.file, undefined, signal);
  } catch (err) {
    if (!signal.aborted) setStatus("Could not fetch " + item.file + ": " + String(err.message || err));
    endSampleLoad(request);
    return;
  }
  if (signal.aborted || (onlyIfEmpty && (state.session || pendingFile !== request))) {
    endSampleLoad(request);
    return;
  }
  endSampleLoad(request);
  document.querySelectorAll("#samples button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.id === item.id ? "true" : "false"));
  await openBytes(bytes, item.title);
}

const narrow = matchMedia("(max-width: 860px)");
function showDock(id) {
  const dock = document.querySelector("aside.dock");
  if (!dock) return;
  state.dockTab = id;
  dock.dataset.dock = id;
  for (const btn of document.querySelectorAll(".dock-tabs [data-dock]")) {
    btn.setAttribute("aria-selected", String(btn.dataset.dock === id));
  }
}
function bindDockTabs() {
  const tabs = document.querySelector(".dock-tabs");
  if (!tabs) return;
  tabs.addEventListener("click", ev => {
    const btn = ev.target.closest("[data-dock]");
    if (!btn) return;
    showDock(btn.dataset.dock);
    const panel = document.getElementById(btn.dataset.dock) || document.querySelector("." + btn.dataset.dock);
    panel?.scrollTo?.(0, 0);
  });
  showDock(state.dockTab || "library-browser");
}
function designProfile() {
  const localDesign = state.session?.scrubbed || (state.received && !state.receivedViaTransport && !state.session?.changed);
  return localDesign && !state.reply ? station() : undefined;
}
function headerBytes(session, profile) {
  if (session.signed) return session.airBytes();
  const header = messageHeader.read();
  return header && session.airBytes(station().call, profile, header);
}
function outgoingBytes() {
  return admitted && state.session ? headerBytes(state.session, designProfile()) : null;
}

function updateSize() {
  if (!state.bytes) return;
  const filling = document.body.matches(".qso-mode, .reply-mode");
  const bytes = outgoingBytes();
  $("bytes").textContent = bytes ? formatBytes(bytes.length, filling) + (filling ? " · QR max " + formatBytes(QR_LIMIT, true) : "") : "—";
  const body = $("chunks");
  body.replaceChildren();
  $("airtime").textContent = "";
  if (!bytes) return;
  const call = $("radio-call").value.trim();
  const suffix = call.indexOf("/");
  const extra = suffix < 0 ? 0 : new TextEncoder().encode(call.slice(suffix)).length;
  const air = airtime(bytes.length + (hasFileMagic(bytes) ? 0 : FILE_MAGIC.length) + extra);
  $("airtime").textContent = `${air.seconds.toFixed(2)} s on the air · ${air.data} frame${air.data === 1 ? "" : "s"} · mode ${air.mode}`;
  const account = JSON.parse(state.api.inspect(bytes));
  for (const row of [{type: "header", bytes: account.header_bytes}, ...(account.chunks || [])]) {
    const tr = body.insertRow();
    tr.insertCell().textContent = row.type;
    tr.insertCell().textContent = row.bytes;
  }
}
function layoutControls() {
  const filling = document.body.matches(".qso-mode, .reply-mode");
  const send = $("send-control");
  if (filling && send.parentNode !== $("fill-bar")) $("fill-bar").prepend(send);
  if (!filling && send.parentNode === $("fill-bar")) $("export").before(send);
  for (const id of ["qso-library", "sample-library", "card-details"]) $(id).open = !narrow.matches || (filling && id === "qso-library");
  if (narrow.matches && !filling) $("mobile-actions").append($("document-actions"));
  else $("bytes").before($("document-actions"));
  updateSize();
}
function showTools() {
  $("draw-panel").hidden = $("tool-palette").hidden = false;
  document.body.classList.add("tools-shown");
  if (narrow.matches) $("view").scrollIntoView({block: "start"});
  $("view").focus({preventScroll: true});
}
// "Add any command": every V1 drawing command is reachable from the UI.
function bindOpInserter() {
  const choice = $("op-choice");
  for (const [group, rows] of [...OP_GROUPS, ...MORE_GROUPS]) {
    const optgroup = document.createElement("optgroup");
    optgroup.label = group;
    for (const [label] of rows) optgroup.append(new Option(label, label));
    choice.append(optgroup);
  }
  const show = () => {
    const entry = findEntry(choice.value);
    $("op-args").value = JSON.stringify(entry.ops);
  };
  choice.onchange = show;
  show();
  $("op-insert").onclick = () => {
    let ops;
    try { ops = JSON.parse($("op-args").value); } catch { setStatus("The commands are not valid JSON."); return; }
    if (!Array.isArray(ops) || !ops.every(op => Array.isArray(op) && typeof op[0] === "string")) { setStatus("Enter a list of commands, such as [[\"CIRCLE\",[0,0],10]]."); return; }
    const { chunk } = findEntry(choice.value);
    if (chunk === "D") insertCommands(ops, choice.value.split(" ")[0]);
    else insertRecord(ops, chunk, choice.value.split(" ")[0]);
  };
}
// Non-drawing commands append to the first chunk of their kind, creating it
// when the card has none, so a card can carry audio, animation and records
// built from scratch in the editor.
async function insertRecord(ops, type, name) {
  if (!state.editing && admitted && !await enterDesigner()) return;
  if (!state.doc || !admitted) return;
  snapshot();
  let chunk = state.doc.chunks.find(c => c.type === type);
  if (!chunk) {
    chunk = { type, cmode: 0, ops: [] };
    state.doc.chunks.push(chunk);
  }
  chunk.ops.push(...ops);
  refresh(`Edited. Added ${name} to the card’s ${{ A: "animation", u: "audio", r: "records" }[type]}.`);
}
async function insertCommands(ops, name = "command") {
  for (const op of ops) normalizeTable(op);
  if (!state.editing && admitted && !await enterDesigner()) return;
  if (!state.doc || !admitted) return;
  const target = state.selected.length === 1 ? resolve(state.doc, state.selected[0]) : null;
  if (target?.op?.[0] === "PUSH") {
    snapshot();
    editAndRemap(() => { const [, b] = span(target.list, target.index); target.list.splice(b - 1, 0, ...ops); return true; });
    refresh(`Edited. Added ${name} to the selected group.`);
    return;
  }
  const { w, h } = pageSize(state.doc);
  const tool = state.tool;
  state.tool = "select";
  finishDraw(objectOps(Math.round(w / 2), Math.round(h / 2), 0, ops));
  if (tool !== "select") markTool();
}

async function openInserter() {
  if (!state.editing && admitted && !await enterDesigner()) return;
  showDock("tree-panel");
  $("advanced-tree").open = true;
  $("op-inserter").open = true;
  $("op-inserter").scrollIntoView({ block: "start" });
  $("op-choice").focus({ preventScroll: true });
}
// Menu bar entries run the same buttons and panels as the rest of the editor.
function bindMenus() {
  const menus = [...document.querySelectorAll("#menubar details, header .menu")];
  const closeAll = except => menus.forEach(menu => { if (menu !== except) menu.open = false; });
  for (const menu of menus) {
    menu.addEventListener("toggle", () => { if (menu.open) { closeAll(menu); syncMenu(menu); } });
    menu.addEventListener("click", async event => {
      const item = event.target.closest("button");
      if (!item) return;
      menu.open = false;
      if (item.dataset.cmd) $(item.dataset.cmd).click();
      else if (item.dataset.toggle) $(item.dataset.toggle).click();
      else if (item.dataset.libJump) showLibrary(item.dataset.libJump);
      else if (item.hasAttribute("data-op-inserter")) openInserter();
      else if (item.dataset.useTool) {
        if (!state.editing && admitted && !await enterDesigner()) return;
        chooseTool(item.dataset.useTool, true);
        const group = item.dataset.flyout && document.querySelector(`#tools .tool-group[data-group="${item.dataset.flyout}"]`);
        if (group) { openFlyout(group); group.dataset.insertOnce = "true"; }
      }
      else if (item.dataset.insert) insertAction(item.dataset.insert);
      else if (item.dataset.panel) {
        const panel = $(item.dataset.panel) || document.querySelector("." + item.dataset.panel);
        if (panel.closest("aside.dock")) {
          const tab = panel.id === "props-panel" ? "props-panel" : panel.classList.contains("tree-panel") || panel.id === "op-inserter" ? "tree-panel" : panel.id === "card-details" ? "dock-more" : "library-browser";
          showDock(tab);
        }
        if (panel.tagName === "DETAILS") panel.open = true;
        panel.scrollIntoView({ block: "start" });
      }
    });
  }
  document.addEventListener("pointerdown", event => {
    if (!event.target.closest("#menubar, header .menu")) closeAll(null);
    if (!event.target.closest("#palette-pop, #stroke-chip, #fill-chip")) $("palette-pop")?.remove();
  });
  document.addEventListener("keydown", event => { if (event.key === "Escape") { closeAll(null); $("palette-pop")?.remove(); closeStylePops(); } });
  for (const button of document.querySelectorAll(".lib-tabs [data-lib-jump]")) button.onclick = () => showLibrary(button.dataset.libJump);
}
function syncMenu(menu) {
  for (const item of menu.querySelectorAll("button")) {
    const target = item.dataset.cmd ? $(item.dataset.cmd) : item.dataset.toggle ? $(item.dataset.toggle) : null;
    if (target) item.disabled = target.disabled;
    if (item.dataset.toggle) item.setAttribute("aria-checked", String($(item.dataset.toggle).checked));
    if (item.dataset.useTool || item.dataset.insert) item.disabled = !admitted;
    if (item.dataset.insert === "animate") {
      item.disabled = !admitted || !state.selected.length;
      item.title = state.selected.length ? "" : "Select an object first";
    }
    if (item.dataset.key) item.dataset.hint = item.dataset.key;
  }
}

async function main() {
  snapUI = installSnap({ $, state, boxes, findMap, lonLat, pageSize, overlayScale, drawOverlay, refresh, snapshot, nudge,
    editAndRemap, resolve, span, commitDraw: (a, b, tool) => commitDrawnShape(a, b, tool) });
  layoutControls();
  updateCommands();
  updateFileActions();
  narrow.addEventListener("change", layoutControls);
  $("mode").onclick = () => state.editing ? setEditMode(false) : enterDesigner();
  $("palette-edit").onclick = () => $("mode").click();
  $("open").addEventListener("click", () => $("file").click());
  setStatus("Loading the preview engine…");
  [state.api] = await Promise.all([loadCore(), loadCountryTable("./cty.dat")]);
  state.measureInk = receiverInkMeasurer(state.api);
  setInkMeasurer(state.measureInk);
  setFontPreviewCore(state.api);
  animation = animationPane($("animation-pane"), {
    model: () => state.doc, player, paint:seek, canvas:$("view"),
    change(edit) {
      const draft = clone(state.doc);
      edit(draft); snapshot(); state.doc = draft;
      return refresh("Updated animation.");
    },
    highlight(id, time) {
      const bytes = state.session.preview(hiddenObject(clone(state.doc), id));
      highlightObject($("picture").querySelector("svg"), receiver(bytes, time).svg);
    },
  });
  const formInfo = raw => JSON.parse(state.api.form_info(raw));
  const formCodec = formRecordCodec(formInfo);
  const openFormEntry = bindFormEntry($("fill-form"),{
    model:()=>state.doc,info:formInfo,
    onClose() {
      if (state.reply) return;
      if (cardForm.active) { cardForm.close(); refresh(); }
      showTools();
    },
    async commit(index,chunk){
      snapshot();
      if(index===null)state.doc.chunks.push(chunk);else state.doc.chunks[index]=chunk;
      return refresh("Applied form data.");
    }
  });
  function focusCardFields() {
    showLibrary("templates");
    const panel = $("qso-library");
    panel.open = true;
    const dock = panel.closest("aside.dock");
    if (dock) dock.scrollTop = Math.max(0, panel.offsetTop - 8);
    $("qso-form").querySelector("input, select, textarea")?.focus();
  }
  $("fill-form").onclick = ev => {
    // A templated QSL card's own fields live in the card form, not in an ICS record.
    if (cardForm?.active) {
      ev?.preventDefault?.();
      focusCardFields();
      return;
    }
    if (state.reply?.kind === "form") {
      const index = state.doc.chunks.findIndex(chunk => formRevision(chunk) === 1);
      const { schema } = formCodec.read(state.doc.chunks[index]);
      openFormEntry({ index, field: schema?.id === 9 ? "text" : "reply" })?.focus();
    } else openFormEntry();
  };

  circuit = circuitEditor(state, {
    snapshot, refresh, inspectDetail, markTool, drawOverlay, setStatus,
  });
  const picker = createTemplatePicker(state.api);
  async function composeReply(relation) {
    const parentBytes = state.received;
    const info = receivedInfo();
    if (!info || !await confirmReplace() || state.received !== parentBytes) return;
    try {
      const api = state.api, profile = station();
      const template = defaultReplyTemplate(api, parentBytes, { defaults: profile.replies, starred: starredFamilies() });
      const { bytes, name } = buildReply(api, parentBytes, info, profile, { template, report: state.receivedReport, relation });
      const kind = replyKind(api, bytes);
      const allowedIds = kind === "form" ? [] : replyTemplates(api, parentBytes);
      await openBytes(bytes, name, { autoplay: false, reply: { parentBytes, info, kind, allowedIds } });
    } catch (error) { setStatus(String(error.message || error)); }
  }
  $("reply-card").onclick = () => composeReply("reply");
  const receivedButton = $("received-card");
  receivedButton.onclick = () => composeReply("ack");
  window.addEventListener("keydown", ev => {
    if (ev.defaultPrevented || ev.repeat || (ev.key !== "a" && ev.key !== "A") || ev.ctrlKey || ev.metaKey || ev.altKey) return;
    const focus = document.activeElement;
    if (focus?.isContentEditable || focus?.closest("input, textarea, select, dialog, [role=dialog]")) return;
    if (!receivedButton.getClientRects().length || getComputedStyle(receivedButton).visibility !== "visible") return;
    ev.preventDefault();
    receivedButton.click();
  });
  function pickCard(change = false) {
    picker.open({
      allowedIds: change ? state.reply?.allowedIds : undefined,
      current: change ? cardForm.current() : null,
      async onUse({ layout, theme }) {
        if (!change) {
          if (!await confirmReplace()) return;
          setReplyMode(null);
          messageHeader.reset();
        }
        cardForm.start(layout, theme, change);
        queueMicrotask(focusCardFields);
      },
    });
  }
  $("new-card").onclick = $("choose-look").onclick = () => pickCard();
  messageHeader = bindMessageHeader($("message-header"), () => {
    cardForm.updateCost();
    updateFileActions();
  });
  cardForm = qsoCards(state.api, {
    changeLook: () => pickCard(true),
    layoutControls,
    profile: station, designProfile, headerBytes,
    availability(ok) { fieldsValid = ok; updateFileActions(); },
    async unlock(doc, label) {
      const name = state.received ? "Custom card" : label;
      if (!await enterDesigner(doc)) return;
      $("received-card").hidden = $("reply-card").hidden = true;
      $("name").textContent = $("filename").value = name;
      showTools();
    },
    openSession, currentSession:()=>state.session,
    display(bytes,session) {
      const typing = document.activeElement;
      clearView();
      setEditMode(false);
      // Keep focus and the cursor in the form field being typed in.
      if (typing && typing !== document.activeElement && $("qso-form").contains(typing)) {
        const [from, to] = [typing.selectionStart, typing.selectionEnd];
        typing.focus({ preventScroll: true });
        try { typing.setSelectionRange(from, to); } catch { /* not a text field */ }
      }
      const fresh = state.session !== session;
      if (fresh) {
        setReceived(null);
        state.receipt = null;
        resetLayers();
      }
      state.pending=null;state.selected=[];
      state.bytes = state.displayBytes = bytes;
      state.session=session;state.doc=state.session.model;
      if (fresh) markSaved();
      admitted = true;
      state.dirty = session.changed;
      $("save-original").disabled=!state.received;
      state.loadNotice = "";
      $("name").textContent = cardForm.label;
      showBytes(bytes);
      $("overlay").replaceChildren();
      updateCommands();
      setStatus("");
    },
  });
  $("picture").addEventListener("click", event => {
    if (state.reply && cardForm.active) cardForm.focusField(event.target);
  });
  const previewPage = (bytes, page = 0) => JSON.parse(state.api.receiver_view(bytes, 0, 0, 0, 1, page));
  const readText = bytes => {
    try { return drawingText(JSON.parse(state.api.decode_json(bytes))); } catch { return ""; }
  };
  const review = details => reviewTransmission({...details, originalText: details.bytes ? readText(details.bytes) : ""}, previewPage);
  const addReceivedCard = bindReceivedCards($("history-cards"), $("history-to-me"), receiptHistory);
  function onReceipt(title, toMe, bytes) {
    addReceivedCard(title, toMe, bytes && state.api.receiptReferences(bytes));
    $("receive-history").hidden = false;
    if (toMe) setStatus(title + " · To you", true);
  }
  const replay = replaySession();
  const monitor = createMonitor(replay, {review, readText, onReceipt, decode: bytes => JSON.parse(state.api.decode_json(bytes)),
    viewOf: (bytes, time, page) => JSON.parse(state.api.receiver_view(bytes, time, 0, 0, 1, page))});
  $("try-quill").onclick = () => {
    const panel = $("quill-chat-panel");
    panel.open = true;
    replay.start();
    panel.querySelector("summary").focus();
    panel.scrollIntoView({block: "start"});
  };
  $("quill-chat-panel").append(monitor.panel);
  const radioCall = $("radio-call");
  sendChoices = bindSendChoices(sendCard, () => fieldsValid ? outgoingBytes() : null);
  function senderChanged() {
    cardForm.updateCost();
    updateFileActions();
  }
  radioCall.addEventListener("input", senderChanged);
  window.addEventListener("storage", senderChanged);
  const openReceipt = (bytes, name, options) =>
    openDrawing(() => bytes, name, { ...options, receivedViaTransport: true });
  bindQrScanner(confirmReplace, (bytes, name) => openReceipt(bytes, name, {onReceipt}));
  updateRadio = radioControls({
    setAudioAvailable: sendChoices.setAudioAvailable,
    canSend: () => admitted && fieldsValid,
    review: details => review({...details, sourceName: $("name").textContent}),
    getBytes: outgoingBytes,
    validate: bytes => JSON.parse(state.api.decode_json(bytes)), onReceipt, stopPlayback: player.pause,
    async open(bytes, name, options) {
      if (await confirmReplace()) await openReceipt(bytes, name, options);
    },
  });
  function sendCard(method) {
    if (!admitted || !fieldsValid) return;
    const missing = cardForm.missing();
    if (method === "audio" && !radioCall.value.trim()) {
      if (cardForm.active) $("qso-form").prepend(radioCall.closest("label"));
      else if (state.reply) $("fill-bar").prepend(radioCall.closest("label"));
      else {
        $("browser-radio").open = true;
        showDock("dock-more");
      }
      missing.unshift(radioCall);
    } else if (missing.length && (!$("qso-library").open || !missing[0].offsetWidth)) {
      showLibrary("templates", { picked: false });
      $("qso-library").open = true;
    }

    const index = state.doc.chunks.findIndex(chunk => {
      if (formRevision(chunk) !== 1) return false;
      const { schema, meta } = formCodec.read(chunk);
      if (schema?.id !== 1) return false;
      const message = schema.fields.find(field => field.key === "message");
      const value = meta.fields.find(answer => answer.id === message.id)?.value;
      return emptyRequired([{ name: "message", value }], requiredFields({ kind: "form", form: schema.id })).length > 0;
    });
    if (index !== -1) {
      const field = openFormEntry({ index, field: "message", modal: !missing.length });
      if (field) missing.push(field);
    }
    for (const field of missing) markNeedsValue(field);
    if (missing.length || index !== -1) {
      missing[0]?.scrollIntoView({ block: "center" });
      missing[0]?.focus({ preventScroll: true });
      return;
    }
    if (method === "audio") updateRadio.send({ review: false });
    else if (method === "file") shareCard(outgoingBytes(), true);
    else showCardQr(state.api, outgoingBytes());
  }
  if (!$("radio-call").value) { $("radio-call").value = station().call; updateRadio?.(); }
  buildTools();
  $("finish-points").addEventListener("click", finishPoly);
  $("cancel-points").addEventListener("click", cancelPoints);
  $("symbol-search").addEventListener("input", renderLibraries);
  renderLibraries();
  loadLibraryCatalog();
  loadArtLibrary();
  bindDockTabs();
  bindMenus();
  bindOpInserter();
  $("new").addEventListener("click", newDrawing);
  // One active request across file reads, bundle unpacking and transport opens.
  // A radio bulletin is already in history. Only files and QR add a new entry.
  async function openDrawing(read, name, options, files = []) {
    cancelFile();
    const request = new AbortController();
    setPendingFile(request);
    const { signal } = request;
    try {
      const bytes = await read();
      if (signal.aborted) return;
      const bundle = !!options.bundle;
      const meta = files.length && !bundle ? await readCompanion(files, name, bytes) : undefined;
      if (signal.aborted) return;
      const initial = await previewFile(bytes, signal, state.api.compiledModule, bundle);
      if (signal.aborted) return;
      setPendingFile(null);
      if (bundle) {
        const { shared_by, ...library } = initial.meta;
        displayBytes(initial.card, name, { bundle: true, meta: library, sharedBy: shared_by }, initial);
      } else {
        displayBytes(bytes, name, { ...options, meta }, initial);
      }
    } catch (err) {
      if (!signal.aborted) setStatus(String(err.message || err));
    } finally {
      if (pendingFile === request) setPendingFile(null);
    }
  }
  async function openFile(files) {
    const file = cardFile(files);
    if (!file) return;
    if (!await confirmReplace()) return;
    cancelFile();
    const bundle = isBundleName(file.name);
    const limit = bundle ? MAX_BUNDLE_BYTES : MAX_INPUT_BYTES;
    return openDrawing(() => readFileBytes(file, limit), file.name, { bundle, onReceipt }, files);
  }
  async function openSelectedFile() {
    const files = Array.from($("file").files);
    if (!files.length) return;
    $("file").value = "";
    await openFile(files);
  }
  $("file").addEventListener("change", openSelectedFile);
  // A file selected while WASM was starting is already in the input.
  await openSelectedFile();
  // Tauri: a file opened from the OS is handed over as base64 (opened_file).
  const tauriHost = window.__TAURI_INTERNALS__?.invoke ? window.__TAURI_INTERNALS__
    : window.__TAURI__?.core?.invoke ? window.__TAURI__.core : null;
  if (tauriHost && !state.session && !pendingFile && !$("file").files[0]) {
    try {
      const b64 = await tauriHost.invoke("opened_file");
      if (b64 != null && !state.session && !pendingFile) {
        // UEsD is the first three bytes of a ZIP local file header in base64.
        if (b64.startsWith("UEsD")) {
          await openDrawing(() => readBase64Bytes(b64, MAX_BUNDLE_BYTES), "opened.scribe-bundle", { bundle: true });
        } else {
          await openDrawing(() => readBase64Bytes(b64), "opened.sbrd", { onReceipt });
        }
      }
    } catch (err) { setStatus(String(err.message || err)); }
  }
  $("save").addEventListener("click", () => saveLocalFile());
  $("share").addEventListener("click", () => shareCard());
  $("share-bundle").addEventListener("click", () => shareBundle().catch(error => {
    if (error?.name !== "AbortError") setStatus(String(error.message || error));
  }));
  $("export").addEventListener("click", () => {
    const bytes = outgoingBytes();
    if (bytes) downloadBytes(drawingFilename(".sbrd"), bytes);
  });
  for (const kind of ["gif", "webm"]) {
    $("export-" + kind).addEventListener("click", () => exportAnimation(kind));
  }
  $("reset-view").addEventListener("click", resetView);
  $("save-original").onclick=()=>downloadBytes(drawingFilename("-original.sbrd"),state.session.original());
  $("save-new").addEventListener("click", () => saveLocalFile({ copy: true }));
  $("clear-adjustments").onclick = () => {
    state.selected = [];
    state.cycle = state.inspected = null;
    $("popover").hidden = true;
    state.nudges.clear();
    state.orbit = {yaw:0, pitch:0, zoom:0};
    state.mapPan = {x:0, y:0};
    state.mapZoom = 1;
    refresh("View adjustments cleared.");
  };
  $("save-view").addEventListener("click", saveSidecar);
  $("export-png").addEventListener("click", () => exportFrame("png").catch(err => setStatus(err.message)));
  $("export-jpeg").addEventListener("click", () => exportFrame("jpeg").catch(err => setStatus(err.message)));
  $("export-svg").addEventListener("click", () => exportFrame("svg"));
  $("export-pdf").addEventListener("click", () => exportFrame("pdf").catch(err => setStatus(err.message)));
  $("edit-properties").onclick = () => {
    const field = $("props").querySelector("input:not(#prop-name), select") || $("prop-name");
    $("popover").hidden = true;
    if (field) field.focus();
    else $("props").focus();
    $("props").scrollIntoView({ block: "nearest" });
  };
  $("undo").addEventListener("click", undo);
  $("redo").addEventListener("click", redo);
  $("delete").addEventListener("click", doDelete);
  $("copy").addEventListener("click", doCopy);
  $("cut").addEventListener("click", doCut);
  $("paste").addEventListener("click", doPaste);
  $("select-all").addEventListener("click", doSelectAll);
  $("duplicate").addEventListener("click", doDuplicate);
  $("group").addEventListener("click", doGroup);
  $("ungroup").addEventListener("click", doUngroup);
  $("symbol").addEventListener("click", doSymbol);
  $("forward").addEventListener("click", () => { if (state.selected[0]) { snapshot(); editAndRemap(() => reorder(state.doc, state.selected[0], 1)); refresh("Edited."); } });
  $("back").addEventListener("click", () => { if (state.selected[0]) { snapshot(); editAndRemap(() => reorder(state.doc, state.selected[0], -1)); refresh("Edited."); } });
  $("viewonly").addEventListener("change", () => {
    state.viewOnly = $("viewonly").checked;
    if (!state.viewOnly) state.nudges = new Map();
    refresh(state.viewOnly ? "Moves stay on this screen." : "");
  });
  $("scrub").addEventListener("input", () => {
    player.seek(Number($("scrub").value) / 1000);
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
    if (state.editing && state.tool === "mapview" && selectedMapView()) {
      const op = selectedMapView(), q = point(ev, false);
      if (q[0] >= op[1][0] && q[1] >= op[1][1] && q[0] <= op[1][0] + op[2] && q[1] <= op[1][1] + op[3]) {
        ev.preventDefault();
        clearTimeout(state.mapWheel);
        state.mapWheelFactor = (state.mapWheelFactor || 1) * (ev.deltaY < 0 ? 0.8 : 1.25);
        state.mapWheel = setTimeout(() => { const f = state.mapWheelFactor; state.mapWheelFactor = 1; zoomMap(f); }, 120);
        return;
      }
    }
    const map = findMap(state.doc, state.page);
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
  // Number fields in the options bar apply while typing or spinning, not only on blur.
  for (const input of document.querySelectorAll("#draw-panel input[type=number], #props-panel input[type=number]")) {
    let timer;
    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => { if (input.value !== "" && input.checkValidity()) input.dispatchEvent(new Event("change", { bubbles: true })); }, 250);
    });
  }
  bindTableSection();
  bindMapSection();
  bindNewToolOptions();
  bindDrawSettings();
  bindLabelEdit();
  bindPaperColour();
  // A click on the picture or a list can change the selection before a field blurs on its own,
  // so commit the field being typed in first.
  document.addEventListener("pointerdown", ev => {
    const field = document.activeElement;
    if (!field || field === ev.target || !/^(INPUT|SELECT|TEXTAREA)$/.test(field.tagName) || field.contains(ev.target)) return;
    if (ev.target.closest?.("label") && ev.target.closest("label").contains(field)) return;
    field.blur();
  }, true);
  openAudioPicker = bindAudioPicker({ prepareScore, scheduleScore, insert: insertAudio });
  bindTimeline();
  bindChartSection();
  bindCanvasActions();
  $("smooth").addEventListener("input", () => { $("smooth-out").textContent = $("smooth").value; });
  $("width").addEventListener("change", () => {
    if (state.syncingStyle) return;
    state.width = Math.max(1, Number($("width").value) || 1);
    snapshotToolStyle();
    if (state.selected.length) applyPaint(state.selected, "WIDTH", state.width);
    paintStrokeChips();
  });
  bindTextOptions();
  bindStrokeStyle();
  const view = $("view");
  bindZoom();
  view.addEventListener("pointerdown", onDown);
  view.addEventListener("dragover", ev => { if (state.editing && [...(ev.dataTransfer?.types || [])].includes("text/plain")) { ev.preventDefault(); ev.dataTransfer.dropEffect = "copy"; } });
  view.addEventListener("drop", ev => {
    const [, kind, id] = /^scribe-(part|icon):(\d+)$/.exec(ev.dataTransfer?.getData("text/plain") || "") || [];
    if (!kind || !state.editing) return;
    ev.preventDefault();
    const at = point(ev, kind === "part" ? false : true);
    if (kind === "part") {
      circuit.choose(Number(id));
      circuit.canvasClick(at);
    } else {
      state.icon = Number(id);
      state.tool = "icon";
      placeClick(at);
    }
  });
  view.addEventListener("dblclick", ev => {
    if (state.editing && !state.viewOnly && (state.tool === "table" || state.tool === "select") &&
        !state.multiPick && !ev.shiftKey && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      const table = selectedTable();
      const cell = table && cellAt(table, ...point(ev, false));
      if (cell) {
        state.tableCell = cell;
        if (!cellInput) openCellEditor(cell.r, cell.c);
        return;
      }
    }
    // Double-click finishes a multi-point shape. The second click of the pair added a point
    // on top of the first, so drop it when the last two points coincide.
    if (state.editing && ["polyline", "pen", "path", "curve", "textpath"].includes(state.tool) && state.points.length) {
      const pts = state.points, tol = 4 / overlayScale();
      if (pts.length >= 2 && Math.hypot(pts.at(-1)[0] - pts.at(-2)[0], pts.at(-1)[1] - pts.at(-2)[1]) <= tol) { pts.pop(); if (state.tool === "pen") state.penOut.pop(); }
      finishPoly();
      state.rubber = null;
      return;
    }
    if (state.editing && state.tool === "select" && state.selected.length === 1 && openTextEditor(state.selected[0])) return;
    // Double-click a group to step inside it and pick the part under the pointer.
    if (!state.editing || state.tool !== "select" || state.selected.length !== 1) return;
    const group = state.selected[0];
    if (resolve(state.doc, group)?.op[0] !== "PUSH") return;
    const [x, y] = point(ev, false), pad = HIT_PX / overlayScale();
    const inside = [...boxes(state.doc)].filter(([id, b]) => id.startsWith(group + ".b") && selectable(id) &&
      !resolve(state.doc, id)?.op[0].startsWith("P_") &&
      x >= b.x - pad && y >= b.y - pad && x <= b.x + b.w + pad && y <= b.y + b.h + pad).map(([id]) => id);
    const pick = inside.filter(id => id.split(".").length === group.split(".").length + 1).at(-1) ?? inside.at(-1);
    if (!pick) { setStatus("This group has no separate parts here. Use Ungroup to split it."); return; }
    selectOnly(pick);
    if (openTextEditor(pick)) return;
    setStatus("Inside the group. Double-click again to go deeper; Escape clears the selection.");
  });
  view.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("keydown", onKey);
  view.addEventListener("dragover", (ev) => ev.preventDefault());
  view.addEventListener("drop", async (ev) => {
    ev.preventDefault();
    await openFile(Array.from(ev.dataTransfer.files));
  });
  const catalog = await fetchJson("samples/catalog.json");
  const samples = $("samples");
  for (const item of catalog) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.id = item.id;
    const about = document.createElement("small");
    about.textContent = item.about;
    button.append(document.createTextNode(item.title), about);
    button.addEventListener("click", () => openSample(item));
    samples.append(button);
  }
  await loadExamples();
  const first = catalog.find((item) => item.id === "qsl") || catalog[0];
  if (first) await openSample(first, { onlyIfEmpty: true });
  else if (!state.session) newDrawing();
  const { templates } = JSON.parse(state.api.starter_palette());
  const replyChoices = Object.entries(families).flatMap(([key, label]) => {
    const designs = templates.filter(t => familyOf(t) === key && t.slots.includes("call") && t.slots.includes("their_call"));
    return designs.length >= 2
      ? [{ key, label, options: designs.map(t => ({ value: String(t.id), label: t.label })) }]
      : [];
  });
  replyChoices.push({ key: "ics213", label: "ICS 213", options: [
    { value: "", label: "Same form" }, { value: "qsl", label: "QSL card" },
  ] });
  bindStation(saved => {
    radioCall.value = saved.call;
    radioCall.dispatchEvent(new Event("input"));
  }, { firstRun: true, replyChoices });
}

if ("serviceWorker" in navigator) {
  // A new build takes over at once. The page reloads only when no edits are waiting to be saved.
  const hadController = Boolean(navigator.serviceWorker.controller);
  let reloaded = false;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (!hadController || reloaded) return;
    if (hasUnsavedChanges() || state.pending || state.drag) { setStatus("New version ready. Save, then reload."); return; }
    reloaded = true;
    location.reload();
  });
  navigator.serviceWorker.register("./sw.js", { updateViaCache: "none" }).then(reg => reg.update()).catch(() => {});
}

main().then(async () => {
  const token = new URLSearchParams(location.search).get("response");
  if (!token) return;
  const { doc, includeRecord } = await stagedResponse(token);
  const encodeForm = form => state.api.encode_custom_form(JSON.stringify(form), true);
  const drawing = responseDrawing(doc, includeRecord ? encodeForm : null);
  const bytes = state.api.encode(JSON.stringify(drawing));
  await openBytes(bytes, doc.schema.title, { meta: formMetadata(doc.schemaHash) });
}).catch((err) => setStatus(String(err.message || err)));


// ---- Mirror, skew, clip to shape, pattern ------------------------------------
function selectionBox() {
  const map = boxes(state.doc);
  return DT.unionBox(state.selected.map(id => map.get(id)));
}
function transformSelection(make) {
  const box = selectionBox();
  if (!box || !state.selected.length) return;
  snapshot();
  const id = editAndRemap(() => DT.applyMatrix(state.doc, state.selected, make(box)));
  if (id) state.selected = [id];
  refresh("Edited.");
}
$("flip-h")?.addEventListener("click", () => transformSelection(box => DT.mirrorOps("h", box)));
$("flip-v")?.addEventListener("click", () => transformSelection(box => DT.mirrorOps("v", box)));
for (const axis of ["x", "y"]) {
  $("skew-" + axis + "-apply")?.addEventListener("click", () => {
    const deg = Number($("skew-" + axis).value) || 0;
    if (deg) transformSelection(box => DT.skewOps(axis, deg, box));
  });
}
$("clip-shape")?.addEventListener("click", () => {
  if (state.selected.length < 2) return;
  snapshot();
  const id = editAndRemap(() => DT.clipToShape(state.doc, state.selected));
  if (id) state.selected = [id];
  refresh("Edited.");
});
$("clip-release")?.addEventListener("click", () => {
  const id = state.selected[0];
  if (state.selected.length !== 1 || !DT.isClipGroup(state.doc, id)) return;
  snapshot();
  editAndRemap(() => DT.releaseClip(state.doc, id));
  refresh("Edited.");
});
function syncPatternFields() {
  const mode = $("pattern-mode").value;
  for (const el of document.querySelectorAll("#pattern-set [data-pattern]")) {
    el.hidden = !el.dataset.pattern.split(" ").includes(mode);
  }
}
$("pattern-mode")?.addEventListener("change", syncPatternFields);
if ($("pattern-mode")) syncPatternFields();
$("pattern-apply")?.addEventListener("click", () => {
  if (!state.selected.length) return;
  const num = id => Number($(id).value) || 0;
  const mode = $("pattern-mode").value;
  const p = { n: num("pattern-n"), dx: num("pattern-dx"), dy: num("pattern-dy"), rows: num("pattern-rows"), cols: num("pattern-cols"), arc: num("pattern-arc") };
  if (mode === "grid") p.dy = num("pattern-dy") || 20;
  snapshot();
  const id = editAndRemap(() => DT.makePattern(state.doc, state.selected, mode, p));
  if (id) state.selected = [id];
  refresh("Edited.");
});

// ---- Layers (LAYER) -----------------------------------------------------------
function currentLayers() {
  return state.doc ? DT.layersOf(state.doc, state.page || 0) : [];
}
function layerLabel(layer, i) {
  return layer.name || "Layer " + (i + 1);
}
function renderLayerBar() {
  const sel = $("layer-move");
  if (!sel) return;
  const layers = currentLayers();
  sel.replaceChildren(Object.assign(document.createElement("option"), { value: "", textContent: "Move to…" }),
    ...layers.map((l, i) => Object.assign(document.createElement("option"), { value: String(l.ci), textContent: layerLabel(l, i) })));
  sel.value = "";
  sel.disabled = !state.selected.length || layers.length < 2;
}
$("layer-add")?.addEventListener("click", () => {
  if (!state.doc) return;
  snapshot();
  editAndRemap(() => DT.addLayer(state.doc, state.page || 0));
  refresh("Edited.");
});
$("layer-move")?.addEventListener("change", ev => {
  if (ev.target.value === "") return;
  const ci = Number(ev.target.value);
  if (!state.selected.length) return;
  snapshot();
  editAndRemap(() => DT.moveToLayer(state.doc, state.selected, ci));
  state.selected = [];
  refresh("Edited.");
});

// Keep the More popup under its button; the options bar scrolls, so the popup is fixed.
$("arrange-more")?.addEventListener("toggle", ev => {
  const box = ev.currentTarget;
  if (!box.open) return;
  const at = box.querySelector("summary").getBoundingClientRect();
  const pop = box.querySelector(".arrange-more-pop");
  pop.style.top = (at.bottom + 4) + "px";
  pop.style.left = Math.max(4, Math.min(at.left, innerWidth - pop.offsetWidth - 4)) + "px";
});
// ---- Map add-ons -----------------------------------------------------------
setAddonBoxFn(MA.addonBoxTransformed);
setAddonMoveFn(MA.moveAddon);

function selectedMapHit() {
  if (state.selected.length !== 1) return null;
  const hit = resolve(state.doc, state.selected[0]);
  return hit?.op?.[0] === "MAPVIEW" ? hit : null;
}

function mapOfAddon(id) {
  const hit = resolve(state.doc, id);
  if (!hit || !MA.ADDON_OPS.has(hit.op[0]) || hit.op[0] === "MOPT") return null;
  const owner = MA.ownerMap(state.doc, id);
  return owner ? { hit, map: owner.op } : null;
}

function placeAddon(kind, a, b) {
  const pend = state.mapAddon;
  const hit = pend && resolve(state.doc, pend.mapId);
  if (!hit || hit.op[0] !== "MAPVIEW") { state.mapAddon = null; return; }
  const op = MA.defaultOp(kind, hit.op, a, b);
  if (!op) return;
  snapshot();
  const at = MA.insertIndex(hit.list, hit.index);
  editAndRemap(() => { hit.list.splice(at, 0, op); return true; });
  state.mapAddon = null;
  state.selected = [siblingId(pend.mapId, at, hit.index)];
  state.dirty = true;
  refresh("Edited.");
}


function startAddon(kind) {
  const hit = selectedMapHit();
  if (!hit) return;
  const place = MA.PICKER.flatMap(([, rows]) => rows).find(([op]) => op === kind)?.[2];
  if (place === "now") {
    state.mapAddon = { kind, mapId: state.selected[0] };
    placeAddon(kind);
  } else {
    state.mapAddon = { kind, mapId: state.selected[0], place };
  }
}

function mapAddonDown(ev) {
  const q = point(ev, false);
  if (state.mapAddon && state.mapAddon.place) {
    const hit = resolve(state.doc, state.mapAddon.mapId);
    if (!hit) { state.mapAddon = null; return false; }
    const c = toParentPoint(state.doc, state.mapAddon.mapId, q);
    const [x, y] = hit.op[1];
    if (c[0] < x || c[1] < y || c[0] > x + hit.op[2] || c[1] > y + hit.op[3]) { state.mapAddon = null; return false; }
    if (state.mapAddon.place === "drag") state.drag = { kind: "addon-drag", p: q, before: clone(state.doc) };
    else placeAddon(state.mapAddon.kind, MA.unproject(hit.op, c[0], c[1]));
    return true;
  }
  if (state.mapRegion && state.selected[0] === state.mapRegion) {
    const hit = resolve(state.doc, state.mapRegion);
    if (hit?.op[0] === "MAPVIEW") {
      const c = toParentPoint(state.doc, state.mapRegion, q);
      const op = hit.op, [x, y] = op[1];
      if (c[0] >= x && c[1] >= y && c[0] <= x + op[2] && c[1] <= y + op[3]) {
        state.drag = { kind: "region-drag", id: state.mapRegion, p: q, before: clone(state.doc) };
        return true;
      }
    }
  }
  return false;
}

function mapAddonMove(p) {
  const d = state.drag;
  if (d) d.q = p;
  if (d && (d.kind === "addon-drag" || d.kind === "region-drag")) { d.moved = true; drawOverlay(); return true; }
  return false;
}

function mapAddonUp(p) {
  const d = state.drag;
  if (!d || (d.kind !== "addon-drag" && d.kind !== "region-drag")) return false;
  state.drag = null;
  const q = p || d.p;
  if (d.kind === "addon-drag") {
    const pend = state.mapAddon;
    const hit = pend && resolve(state.doc, pend.mapId);
    const a = hit && toParentPoint(state.doc, pend.mapId, d.p), b = hit && toParentPoint(state.doc, pend.mapId, q);
    if (hit && Math.hypot(q[0] - d.p[0], q[1] - d.p[1]) > 2) {
      placeAddon(pend.kind, MA.unproject(hit.op, a[0], a[1]), MA.unproject(hit.op, b[0], b[1]));
    } else state.mapAddon = null;
    drawOverlay();
    return true;
  }
  const hit = resolve(state.doc, d.id);
  const a = toParentPoint(state.doc, d.id, d.p), b = toParentPoint(state.doc, d.id, q);
  if (hit?.op[0] === "MAPVIEW" && Math.abs(q[0] - d.p[0]) > 3 && Math.abs(q[1] - d.p[1]) > 3) {
    const region = MA.regionFromDrag(hit.op, a, b);
    snapshot();
    hit.op.splice(4, 4, ...region);
    state.mapRegion = null;
    state.dirty = true;
    refresh("Edited.");
    syncMapSection();
  } else drawOverlay();
  return true;
}

function drawMapAddonDraft() {
  const d = state.drag;
  if (!d || (d.kind !== "addon-drag" && d.kind !== "region-drag") || !d.q) return;
  const overlay = $("overlay");
  const el = document.createElementNS("http://www.w3.org/2000/svg", d.kind === "region-drag" ? "rect" : "line");
  if (d.kind === "region-drag") {
    el.setAttribute("x", Math.min(d.p[0], d.q[0])); el.setAttribute("y", Math.min(d.p[1], d.q[1]));
    el.setAttribute("width", Math.abs(d.q[0] - d.p[0])); el.setAttribute("height", Math.abs(d.q[1] - d.p[1]));
  } else {
    el.setAttribute("x1", d.p[0]); el.setAttribute("y1", d.p[1]); el.setAttribute("x2", d.q[0]); el.setAttribute("y2", d.q[1]);
  }
  el.setAttribute("fill", "none"); el.setAttribute("stroke", "#1a73e8"); el.setAttribute("stroke-dasharray", "4 3");
  overlay.append(el);
}

function ctl(label, input, title) {
  const row = document.createElement("label");
  row.textContent = label;
  if (title) row.title = title;
  row.append(input);
  return row;
}
function selectCtl(label, options, value, write) {
  const s = document.createElement("select");
  for (const [v, name] of options) s.append(new Option(name, v));
  if (![...s.options].some(o => Number(o.value) === value)) s.append(new Option(String(value), value));
  s.value = value;
  s.onchange = () => { snapshot(); write(Number(s.value)); state.dirty = true; refresh("Edited."); };
  return ctl(label, s);
}
function numberCtl(label, value, write, { step = 1, min, max, title } = {}) {
  const i = document.createElement("input");
  i.type = "number"; i.step = step; i.value = value;
  if (min != null) i.min = min;
  if (max != null) i.max = max;
  i.onchange = () => { if (!Number.isFinite(i.valueAsNumber)) return; snapshot(); write(i.valueAsNumber); state.dirty = true; refresh("Edited."); };
  return ctl(label, i, title);
}
function textCtl(label, value, write) {
  const i = document.createElement("input");
  i.type = "text"; i.value = value ?? "";
  i.onchange = () => { snapshot(); write(i.value); state.dirty = true; refresh("Edited."); };
  return ctl(label, i);
}
function checkCtl(label, on, write) {
  const i = document.createElement("input");
  i.type = "checkbox"; i.checked = !!on;
  i.onchange = () => { snapshot(); write(i.checked); state.dirty = true; refresh("Edited."); };
  const row = document.createElement("label");
  row.className = "check";
  row.append(i, label);
  return row;
}
const bit = (op, i, b) => ((op[i] || 0) >> b) & 1;
const setBit = (op, i, b, on) => { op[i] = on ? (op[i] || 0) | (1 << b) : (op[i] || 0) & ~(1 << b); };

function recordOptions(type) {
  const out = [];
  for (const c of state.doc.chunks || []) for (const op of c.ops || []) if (op[0] === type && !out.includes(op[1])) out.push(op[1]);
  return out;
}

function heading(host, text) {
  const h = document.createElement("h4");
  h.textContent = text;
  host.append(h);
}

function renderMapProps(host) {
  if (state.selected.length !== 1 || !state.doc) return;
  const id = state.selected[0];
  const hit = resolve(state.doc, id);
  if (!hit) return;
  if (hit.op[0] === "MAPVIEW") { renderMapViewProps(host, hit, id); return; }
  const owned = mapOfAddon(id);
  if (owned) renderAddonProps(host, hit.op, owned.map);
}

function renderMapViewProps(host, hit, id) {
  const op = hit.op;
  for (const key of ["prop-MAPVIEW-9", "prop-MAPVIEW-10"]) $(key)?.closest("label")?.remove();
  host.append(selectCtl("Projection", MA.PROJECTIONS, op[8] || 0, v => { op[8] = v; }));
  const base = op[9] || 0;
  host.append(selectCtl("Basemap", MA.BASEMAPS, base & 15, v => { op[9] = ((op[9] || 0) & ~15) | v; }));
  host.append(checkCtl("Graticule", base & 16, on => { op[9] = on ? (op[9] || 0) | 16 : (op[9] || 0) & ~16; }));
  host.append(checkCtl("Frame", !(base & 32), on => { op[9] = on ? (op[9] || 0) & ~32 : (op[9] || 0) | 32; }));

  heading(host, "Map add-ons");
  const pick = document.createElement("select");
  pick.id = "map-addon-picker";
  pick.title = "Map add-ons";
  pick.setAttribute("aria-label", "Map add-ons");
  pick.append(new Option("Map add-ons…", ""));
  for (const [group, rows] of MA.PICKER) {
    const og = document.createElement("optgroup");
    og.label = group;
    for (const [kind, name] of rows) og.append(new Option(name, kind));
    pick.append(og);
  }
  pick.onchange = () => { const k = pick.value; pick.value = ""; if (k) startAddon(k); };
  host.append(pick);
  const list = MA.mapAddons(hit.list, hit.index);
  if (list.length) {
    const items = document.createElement("div");
    items.className = "map-addon-list";
    for (const i of list) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = MA.NAMES[hit.list[i][0]] || hit.list[i][0];
      b.onclick = () => selectOnly(siblingId(id, i, hit.index));
      items.append(b);
    }
    host.append(items);
  }

  heading(host, "Map options");
  const moptAt = list.find(i => hit.list[i][0] === "MOPT");
  const mopt = moptAt != null ? hit.list[moptAt] : ["MOPT", 0, 0, 0];
  const editMopt = fn => editAndRemap(() => {
    let m = moptAt != null ? hit.list[moptAt] : null;
    if (!m) { m = ["MOPT", 0, 0, 0]; hit.list.splice(hit.index + 1, 0, m); }
    fn(m);
    if (m.length <= 4 && !m[1] && !m[2] && !m[3] && !MA.mapInheritsOptions(hit.chunk.ops, hit.op)) hit.list.splice(hit.list.indexOf(m), 1);
    return true;
  });
  host.append(checkCtl("Avoid label overlap", (mopt[1] || 0) & 1, on => editMopt(m => setBit(m, 1, 0, on))));
  host.append(checkCtl("Label halo", !((mopt[1] || 0) & 2), on => editMopt(m => setBit(m, 1, 1, !on))));
  host.append(selectCtl("Units", MA.UNITS, mopt[2] || 0, v => editMopt(m => { m[2] = v; })));
  host.append(selectCtl("Coordinates", MA.FORMATS, mopt[3] || 0, v => editMopt(m => { m[3] = v; })));
  host.append(selectCtl("Distance model", [[0, "Ellipsoid"], [1, "Sphere"]], (mopt[4] || 0) & 1, v => editMopt(m => {
    while (m.length < 5) m.push(0);
    m[4] = ((m[4] || 0) & ~1) | v;
    if (!m[4] && m.length === 5) m.length = 4;
  })));

  heading(host, "Region");
  const rb = document.createElement("button");
  rb.type = "button";
  rb.id = "map-region-pick";
  rb.textContent = state.mapRegion === id ? "Cancel region" : "Pick region";
  rb.title = "Drag a rectangle on the map";
  rb.setAttribute("aria-pressed", String(state.mapRegion === id));
  rb.onclick = () => { state.mapRegion = state.mapRegion === id ? null : id; renderProps(); };
  const zin = document.createElement("button");
  zin.type = "button"; zin.textContent = "+"; zin.title = "Zoom region in"; zin.setAttribute("aria-label", "Zoom region in");
  zin.onclick = () => { snapshot(); op.splice(4, 4, ...MA.zoomRegion(op.slice(4, 8), 0.5, op)); state.dirty = true; refresh("Edited."); syncMapSection(); };
  const zout = document.createElement("button");
  zout.type = "button"; zout.textContent = "−"; zout.title = "Zoom region out"; zout.setAttribute("aria-label", "Zoom region out");
  zout.onclick = () => { snapshot(); op.splice(4, 4, ...MA.zoomRegion(op.slice(4, 8), 2, op)); state.dirty = true; refresh("Edited."); syncMapSection(); };
  host.append(rb, zin, zout);
  const det = document.createElement("details");
  det.id = "map-region-numbers";
  const sum = document.createElement("summary");
  sum.textContent = "Region numbers";
  det.append(sum);
  for (let k = 5; k <= 8; k++) {
    const row = $("prop-MAPVIEW-" + k)?.closest("label");
    if (row) det.append(row);
  }
  host.append(det);
}

function renderAddonProps(host, op, map) {
  const n = op[0];
  heading(host, MA.NAMES[n] || n);
  const latlon = (i, label) => {
    const pre = label ? label + " " : "";
    host.append(numberCtl(pre + "latitude (°)", op[i] / MA.E5, v => { op[i] = Math.round(v * MA.E5); }, { step: 0.00001 }));
    host.append(numberCtl(pre + "longitude (°)", op[i + 1] / MA.E5, v => { op[i + 1] = Math.round(v * MA.E5); }, { step: 0.00001 }));
  };
  const flags = (i, names) => names.forEach(([b, label]) => host.append(checkCtl(label, bit(op, i, b), on => setBit(op, i, b, on))));
  const record = (type, label) => {
    const opts = recordOptions(type).map(v => [v, label + " " + v]);
    if (!opts.length) opts.push([op[1], label + " " + op[1]]);
    if (type === "WPT") opts.unshift([0, "All waypoints"]);
    host.append(selectCtl(label, opts, op[1], v => { op[1] = v; }));
  };
  if (n === "MWPT") {
    record("WPT", "Waypoint");
    flags(2, [[0, "Name"], [1, "Elevation"], [2, "Comment"], [3, "Time"], [4, "Coordinates"]]);
    host.append(numberCtl("Size (px)", op[3] ?? 16, v => { op[3] = Math.max(1, Math.round(v)); }, { min: 1 }));
  } else if (n === "MROUTE") {
    record("ROUTE", "Route");
    flags(2, [[0, "Leg distance"], [1, "Leg bearing"], [2, "Arrows"], [3, "Total"], [4, "Leg numbers"], [5, "Geodesic legs"]]);
  } else if (n === "MTRACK") {
    record("GTRACK", "Track");
    flags(2, [[0, "Start/end markers"], [1, "Elevation colours"], [2, "Stats label"], [3, "Time ticks"]]);
  } else if (n === "MAREA") {
    record("AREA", "Area");
    flags(2, [[0, "Name"], [1, "Area"], [2, "Perimeter"]]);
    host.append(numberCtl("Sector rows", op[3] || 0, v => { op[3] = Math.max(0, Math.round(v)); }, { min: 0 }));
    host.append(numberCtl("Sector columns", op[4] || 0, v => { op[4] = Math.max(0, Math.round(v)); }, { min: 0 }));
  } else if (n === "GROUNDTRACK") {
    record("ORBIT", "Orbit");
    const start = new Date((op[2] || 0) * 60000);
    const inp = document.createElement("input");
    inp.type = "datetime-local";
    inp.value = Number.isFinite(start.getTime()) ? start.toISOString().slice(0, 16) : "";
    inp.onchange = () => { const t = Date.parse(inp.value + "Z"); if (Number.isFinite(t)) { snapshot(); op[2] = Math.round(t / 60000); state.dirty = true; refresh("Edited."); } };
    host.append(ctl("Start (UTC)", inp));
    host.append(numberCtl("Duration (min)", op[3] ?? 90, v => { op[3] = Math.max(1, Math.round(v)); }, { min: 1 }));
    host.append(numberCtl("Step (s)", op[4] ?? 60, v => { op[4] = Math.max(1, Math.round(v)); }, { min: 1 }));
  } else if (n === "MRINGS") {
    latlon(1, "Centre");
    host.append(numberCtl("Spacing", (op[3] || 0) / 10, v => { op[3] = Math.max(0, Math.round(v * 10)); }, { step: 0.1, min: 0 }));
    host.append(selectCtl("Units", MA.UNITS, op[5] || 0, v => { op[5] = v; }));
    host.append(numberCtl("Rings", op[4] || 0, v => { op[4] = Math.max(0, Math.round(v)); }, { min: 0 }));
    flags(6, [[0, "Labels"]]);
  } else if (n === "MLINE") {
    latlon(1, "Start"); latlon(3, "End");
    host.append(selectCtl("Line", [[0, "Straight on map"], [1, "Great circle"], [2, "Rhumb line"]], (op[5] || 0) & 3, v => { op[5] = ((op[5] || 0) & ~3) | v; }));
    flags(5, [[2, "Distance"], [3, "Bearing"], [4, "Arrow"], [5, "Label at midpoint"], [6, "Magnetic bearing"]]);
    host.append(textCtl("Label", op[6], v => { op[6] = v; }));
  } else if (n === "MRAY") {
    latlon(1, "Start");
    host.append(numberCtl("Bearing (°)", (op[3] || 0) / 10, v => { op[3] = ((Math.round(v * 10) % 3600) + 3600) % 3600; }, { step: 0.1 }));
    host.append(numberCtl("Length", op[4] || 0, v => { op[4] = Math.max(0, Math.round(v)); }, { step: 0.1, min: 0, title: "0 = to the frame edge" }));
    host.append(selectCtl("Units", MA.UNITS, op[5] || 0, v => { op[5] = v; }));
    host.append(selectCtl("Line", [[0, "Rhumb line"], [1, "Great circle"]], (op[6] || 0) & 1, v => { op[6] = ((op[6] || 0) & ~1) | v; }));
    flags(6, [[2, "Bearing label"], [4, "Arrow"], [6, "Magnetic bearing"]]);
    host.append(textCtl("Label", op[7], v => { op[7] = v; }));
  } else if (n === "MGRID") {
    host.append(selectCtl("Grid", [[0, "Latitude/longitude"], [1, "Maidenhead"]], op[1] || 0, v => { op[1] = v; }));
    if ((op[1] || 0) === 1) host.append(selectCtl("Step", [[1, "Field"], [2, "Square"], [3, "Subsquare"]], op[2] || 1, v => { op[2] = v; }));
    else host.append(numberCtl("Step (°)", (op[2] || MA.gridStep(map)) / 100, v => { op[2] = Math.max(Math.round(MA.minGridStep(map) * 100), Math.round(v * 100)); }, { step: 0.01, min: MA.minGridStep(map) }));
    flags(3, [[0, "Labels"], [1, "Dashed"], [2, "Labels only"]]);
  } else if (n === "MTEXT") {
    latlon(1, "");
    host.append(textCtl("Text", op[4], v => { op[4] = v; }));
    flags(3, [[0, "Dot"]]);
  } else if (n === "MCOORD") {
    latlon(1, "");
    host.append(selectCtl("Format", [[255, "Map default"], ...MA.FORMATS], op[3] ?? 255, v => { op[3] = v; }));
    flags(4, [[0, "Cross"]]);
    host.append(textCtl("Label", op[5], v => { op[5] = v; }));
  } else if (["MSCALE", "MNORTH", "MLEGEND", "MDECL"].includes(n)) {
    host.append(selectCtl("Corner", MA.CORNERS, op[1] || 0, v => { op[1] = v; }));
    if (n === "MNORTH") host.append(numberCtl("Size (px)", op[2] ?? 28, v => { op[2] = Math.max(1, Math.round(v)); }, { min: 1 }));
    if (n === "MDECL") {
      host.append(numberCtl("Size (px)", op[2] ?? 48, v => { op[2] = Math.max(1, Math.round(v)); }, { min: 1 }));
      flags(3, [[0, "Diagram"], [2, "Annual change"]]);
    }
    if (n === "MLEGEND") renderLegendRows(host, op);
  } else if (n === "MLAYER") {
    host.append(selectCtl("Layer", MA.LAYERS, op[1] || 1, v => { op[1] = v; }));
    flags(2, [[1, "Labels"]]);
    if (op[1] === 5) host.append(numberCtl("Contour interval (m)", (op[3] || 0) / 10, v => { op[3] = Math.max(0, Math.round(v * 10)); }, { step: 0.1, min: 0 }));
  }
  const del = document.createElement("button");
  del.type = "button";
  del.textContent = "Delete";
  del.onclick = () => { snapshot(); const h = resolve(state.doc, state.selected[0]); editAndRemap(() => { h.list.splice(h.index, 1); return true; }); state.selected = []; state.dirty = true; refresh("Edited."); };
  host.append(del);
}

// Paint slots are internal numbers, so name each defined paint by its preset.
const titleCase = text => text.replace(/(^|[\s-])([a-z])/g, (_, sep, ch) => sep + ch.toUpperCase());
function paintName(op) {
  if (op[0] === "HATCH") {
    const hatch = pickerCatalog.hatches.find(h => h.id === op[2]);
    return hatch ? hatch.name + " hatch" : "Custom hatch";
  }
  if (op[0] === "TEXTURE") {
    const texture = pickerCatalog.textures.find(t => t.id === op[2]);
    return texture ? titleCase(texture.name) : "Custom texture";
  }
  if (op[0] === "PATTERN") return "Custom pattern";
  return { LINGRAD: "Linear gradient", RADGRAD: "Radial gradient", CONIC: "Conic gradient" }[op[0]];
}
function legendPaints() {
  const paints = new Map(["None", "Black", "White", "Grey", "Silver", "Red", "Maroon", "Yellow", "Olive",
    "Lime", "Green", "Aqua", "Teal", "Blue", "Navy", "Fuchsia", "Purple"].map((name, id) => [id, name]));
  for (const op of paletteHost(state.doc)?.ops || []) {
    if (["COLOR", "COLORA"].includes(op[0])) paints.set(op[1] + 1, "#" + op.slice(2).map(n => n.toString(16).padStart(2, "0")).join(""));
    if (["LINGRAD", "RADGRAD", "CONIC", "HATCH", "PATTERN", "TEXTURE"].includes(op[0])) {
      paints.set(op[1] + 1, paintName(op));
    }
  }
  return paints;
}

function renderLegendRows(host, op) {
  const rows = Array.isArray(op[2]) ? op[2] : (op[2] = []);
  const kinds = [[0, "Line"], [1, "Area"], [2, "Dot"], [3, "Symbol"], [4, "Dashed line"]];
  rows.forEach((row, k) => {
    const wrap = document.createElement("span");
    wrap.className = "legend-row";
    const kind = document.createElement("select");
    kind.title = "Kind";
    for (const [v, name] of kinds) kind.append(new Option(name, v));
    kind.value = row[0];
    kind.onchange = () => { snapshot(); row[0] = Number(kind.value); state.dirty = true; refresh("Edited."); };
    const arg = document.createElement("select");
    arg.title = row[0] === 3 ? "Symbol" : "Paint";
    if (row[0] === 3) {
      for (const [sid, name] of LIB10) arg.append(new Option(name, sid >= 512 ? sid - 512 : sid));
    } else {
      legendPaints().forEach((name, slot) => arg.append(new Option(name, slot)));
    }
    if (![...arg.options].some(o => Number(o.value) === row[1])) arg.append(new Option(row[0] === 3 ? "Current symbol" : "Current paint", row[1]));
    arg.value = row[1];
    arg.onchange = () => { snapshot(); row[1] = Number(arg.value); state.dirty = true; refresh("Edited."); };
    const text = document.createElement("input");
    text.type = "text"; text.value = row[2] ?? ""; text.title = "Text"; text.style.width = "8em";
    text.onchange = () => { snapshot(); row[2] = text.value; state.dirty = true; refresh("Edited."); };
    const rm = document.createElement("button");
    rm.type = "button"; rm.textContent = "×"; rm.title = "Remove entry";
    rm.onclick = () => { snapshot(); rows.splice(k, 1); state.dirty = true; refresh("Edited."); };
    wrap.append(kind, arg, text, rm);
    host.append(wrap);
  });
  const add = document.createElement("button");
  add.type = "button"; add.textContent = "Add entry";
  add.onclick = () => { snapshot(); rows.push([0, 1, ""]); state.dirty = true; refresh("Edited."); };
  host.append(add);
}
