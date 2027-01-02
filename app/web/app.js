import {drawingText, reviewTransmission, showDrawingText} from "./send-review.mjs";
import {chooseSavedSetup} from "./starter-library.mjs";
import {mountDesktop} from "./desktop.mjs";
import {createMonitor} from "./quill-monitor.mjs";
import {replaySession} from "./quill-replay.mjs";
import {cardFile, readCompanion, saveCardFiles} from "./card-metadata.mjs";
import {formMetadata, libraryEntries, savedSetups} from "./saved-library.mjs";
import {bindReceivedForms} from "./form-entry.mjs";
import {responseDrawing, stagedResponse} from "./form-bulletin.mjs";
import { station, bindStation } from "./station.mjs";
import { loadCountryTable } from "./address-match.mjs";
import { bindReceivedCards } from "./listen-activity.mjs";
import { radioControls } from "./radio/receiver.js";
import { mapDetail } from "./basemap.js";
import { createPageNav } from "./pages.mjs";
import {cardPlayback} from "./card-playback.mjs";
import * as editor from "./editor.js";
import * as fm from "./fm.js";
import { guardRenderer, checkExampleCatalog, emptyCardView, isEmptyCard, scanQrCamera, checkInputSize, checkUtf8Size, fetchBytes, fetchJson, MAX_INPUT_BYTES, readBase64Bytes, readFileBytes } from "./receive-input.mjs";

const $ = (id) => document.getElementById(id);
import {syncKeys, inspectKeys} from "./trusted-keys.mjs";
let core = null;
let memory = null;
let current = null; // { bytes, extra, view, name, page }
const pageNav = createPageNav(showPage);
let preparedCard = null;
const sendable = () => Boolean(preparedCard || (current?.transferComplete && editor.hasValidCard()));
function sendingBytes() {
  if (!preparedCard) return editor.sendBytes();
  preparedCard.session ??= editor.openSession(preparedCard.bytes);
  return preparedCard.session.airBytes(transmittingCall());
}
function transmittingCall() {
  return station().call || $(nativeRadio ? "fm-call" : "radio-call").value;
}
let catalog = [];
let renderedFrameBytes;
function paintAnimationFrame(seconds) {
  if (!current?.view?.timeline?.duration_ms) return;
  const bytes = renderedFrameBytes ?? current.bytes;
  current.view = viewOf(bytes, seconds, current.page ?? 0, current.extra);
  $("viewport").innerHTML = current.view.svg;
  showMapDetail(svgEl(), current.view.tiles);
  applyPan();
}
const player = cardPlayback($("playback"), paintAnimationFrame, showOpenError);
let camera;
let desktop = null, updateRadio;
await loadCountryTable("./dist/cty.dat");
const replay = replaySession();
const monitor = createMonitor(replay, {review: reviewSend, viewOf, decode: docOf, readText: readDrawingText});
$("quill-mobile").append(monitor.panel);

const views = ["workspace", "examples", "templates", "document", "radio"];
const radioModes = ["listen", "send", "chat", "fm-chat"];
const nativeRadio = Boolean(window.__TAURI_INTERNALS__) || new URLSearchParams(location.search).get("fmshot") === "1";
function radioMode() {
  const mode = location.hash.slice(1);
  return radioModes.includes(mode) ? mode : "listen";
}
function showRadio() {
  const mode = radioMode();
  const fmChat = mode === "fm-chat";
  const quillChat = mode === "chat";
  const quillSend = mode === "send" && $("send-transport").value === "quill";
  const fmMode = !quillChat && !quillSend;
  for (const link of document.querySelectorAll(".radio-modes a")) {
    if (link.hash === "#" + (fmChat ? "chat" : mode)) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  $("receive-mode").hidden = $("fm-listen-panel").hidden = mode !== "listen";
  $("send-mode").hidden = mode !== "send";
  $("chat-mode").hidden = $("chat-history").hidden = !fmChat;
  $("chat-transports").hidden = !quillChat && !fmChat;
  for (const link of $("chat-transports").querySelectorAll("a")) {
    if (link.hash === "#" + mode) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  $("quill-mobile").hidden = !quillChat || Boolean(desktop);
  document.querySelector(".radio-grid").hidden = quillChat;
  if (quillChat) monitor.choose("threads");
  $("radio-title").textContent = { listen: "Listen", send: "Send", chat: "Chat", "fm-chat":"Chat" }[mode];
  $("native-call").hidden = !nativeRadio || !fmMode;
  $("browser-call").hidden = nativeRadio || mode === "listen" || !fmMode;
  $("chat-compose").hidden = false;
  $("chat-help").textContent = nativeRadio ? "Listen for messages or send plain text with your station callsign." :
    "Hold push-to-talk while your text plays. Listening resumes after playback if it was active.";
  $("native-settings").hidden = $("native-signal").hidden = $("fm-airtime").hidden = !nativeRadio || !fmMode;
  $("fm-status").hidden = !nativeRadio || !fmMode;
  $("fm-send").hidden = !nativeRadio || !fmMode;
  $("rx-status").hidden = nativeRadio || !fmMode;
  $("rx-open").hidden = nativeRadio;
  $("radio-send").hidden = $("browser-ptt").hidden = nativeRadio || !fmMode;
  updateRadio?.();
  $("send-transport-label").hidden = mode !== "send";
  $("quill-send").hidden = !quillSend;
  updateQuillSend();
  const listen = $(nativeRadio ? "fm-listen" : "listen");
  $(fmChat ? "chat-listen-slot" : "listen-slot").append(listen);
  listen.hidden = false;
  if (nativeRadio) fm.updateAirtime();
}

function listSavedItems() {
  const picker = $("quick-pick");
  picker.replaceChildren(new Option("Choose a template or form", ""));
  for (const [kind, read] of [["template", savedSetups], ["form", libraryEntries]]) {
    let rows;
    try { rows = read(); } catch { continue; }
    for (const favorite of [true, false]) {
      const group = document.createElement("optgroup");
      group.label = (favorite ? "Favorite " : "Saved ") + kind + "s";
      for (const row of rows.filter(row => Boolean(row.favorite) === favorite)) {
        const name = kind === "form" ? row.title + " · " + row.hash.slice(0, 8) : row.name;
        group.append(new Option(name, kind + "/" + (row.hash || row.id)));
      }
      if (group.childElementCount) picker.append(group);
    }
  }
  $("workspace-library").hidden = picker.options.length <= 1;
}
$("quick-pick").onchange = event => {
  const [kind, id] = event.target.value.split("/");
  if (!id) return;
  if (kind === "form") {
    const url = "custom-forms.html?version=" + encodeURIComponent(id);
    if (desktop) openDeskForm(url);
    else if (canLeaveDrawing()) location.assign(url);
    else event.target.selectedIndex = 0;
    return;
  }
  history.pushState(null, "", "#templates");
  showDestination("templates");
  chooseSavedSetup(id);
};
window.addEventListener("pageshow", listSavedItems);
window.addEventListener("storage", () => { if (!$("workspace").hidden) listSavedItems(); });
function showDestination(name, focus = true) {
  desktop?.showForms(false);
  if (!views.includes(name) || (name === "document" && !current)) name = "workspace";
  if (name !== "document") player.pause();
  for (const id of views) $(id).hidden = id !== name;
  for (const link of document.querySelectorAll("[data-nav]")) {
    if (link.dataset.nav === (name === "examples" ? "workspace" : name)) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  const responseToken = preparedCard ? preparedCard.responseToken : (current?.responseToken || (!current && new URLSearchParams(location.search).get("response")));
  $("return-response").hidden = !responseToken;
  if (responseToken) $("return-response").href = "custom-forms.html?resume=" + encodeURIComponent(responseToken);
  $("resume").hidden = !current;
  const form = preparedCard?.responseToken;
  const link = $("radio-document");
  link.hidden = !current && !form;
  const formUrl = new URL(location.href);
  formUrl.searchParams.delete("example");
  if (form) formUrl.searchParams.set("response", form);
  formUrl.hash = "document";
  link.href = form ? formUrl.href : "#document";
  $("prepared-actions").hidden = !preparedCard || Boolean(preparedCard.responseToken);
  $("use-current").disabled = !current;
  $("radio-source").textContent = preparedCard ? (preparedCard.responseToken ? "Reviewed form · " : "Prepared template · ") + preparedCard.name :
    current ? "Open document · " + current.name : "Choose a document or template to send.";
  if (name === "workspace") listSavedItems();
  if (name === "templates") editor.previewStarter();
  if (name === "radio") showRadio();
  document.title = "SCRIBE · " + $(name + "-title").textContent;
  if (name === "document") fit();
  if (desktop) $("app-main").scrollTo(0, 0);
  else window.scrollTo(0, 0);
  if (focus) $(name + "-title").focus({ preventScroll: true });
}
$("radio-document").onclick = event => {
  if (!preparedCard?.responseToken || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (!canReplace()) return;
  const {bytes, name, responseToken, meta} = preparedCard;
  openBytes(bytes, name, null, {transferComplete: true, responseToken, meta}).catch(showOpenError);
};
$("use-current").onclick = () => { preparedCard = null; showDestination("radio"); };
$("send-current").onclick = () => { preparedCard = null; };
function route(focus) {
  const name = location.hash.slice(1) ||
    (current && new URLSearchParams(location.search).has("example") ? "document" : "workspace");
  if (name === "forms" && desktop) { desktop.showForms(true); return; }
  if (name === "editor" && core) {
    if (!current) { $("newdoc").click(); return; }
    if (!editor.editing()) $("mode").click();
  }
  showDestination(radioModes.includes(name) ? "radio" : name === "editor" ? "document" : name, focus);
}
function enterDocument(example = null) {
  preparedCard = null;
  current.example = example;
  const url = new URL(location.href);
  if (current.responseToken) url.searchParams.set("response", current.responseToken);
  else url.searchParams.delete("response");
  if (example) url.searchParams.set("example", example);
  else url.searchParams.delete("example");
  url.hash = example ? "" : "document";
  if (url.href !== location.href) history.pushState(null, "", url);
  showDestination("document");
}
document.addEventListener("click", event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (location.hash !== link.hash) history.pushState(null, "", link.hash);
  route(true);
});
window.addEventListener("popstate", async () => {
  const url = new URL(location.href);
  const example = url.searchParams.get("example");
  if (example && current?.example !== example) {
    const item = catalog.find(item => item.id === example);
    if (item && canReplace()) {
      try { await openExample(item, false); } catch (err) { showOpenError(err); }
    } else if (current) {
      if (current.example) url.searchParams.set("example", current.example);
      else url.searchParams.delete("example");
      if (!url.hash) url.hash = "document";
      history.replaceState(null, "", url);
    }
  }
  route(true);
});
for (const tab of document.querySelectorAll("[data-panel]")) {
  tab.onclick = () => {
    for (const other of document.querySelectorAll("[data-panel]")) {
      const selected = other === tab;
      $(other.dataset.panel).hidden = !selected;
      if (selected) other.setAttribute("aria-current", "true");
      else other.removeAttribute("aria-current");
    }
  };
}
$("style-open").onclick = () => $("style-dialog").showModal();
$("fit").onclick = () => { if (current) { current.fitKey = null; fit(); } };
new ResizeObserver(() => fit()).observe($("stage"));

function mem() { return new Uint8Array(memory.buffer); }

async function loadCore() {
  // A separate bound for the bundled runtime, not received SCRIBE data.
  const buf = await fetchBytes("scribe_core.wasm", 16 * 1024 * 1024);
  const { instance } = await WebAssembly.instantiate(buf, {});
  core = guardRenderer(instance.exports);
  memory = core.memory;
  $("saved-keys").onclick = () => inspectKeys();
  syncKeys(json => {
    const bytes = new TextEncoder().encode(json);
    checkInputSize(bytes.length, inputLimit());
    const ptr = core.scribe_in(bytes.length);
    if (!ptr) throw Error("Could not load saved keys.");
    mem().set(bytes, ptr);
    core.scribe_set_trusted_keys(ptr, bytes.length);
  }, editor.keysChanged);
}

function pull(ptr) {
  const m = mem();
  const len = new DataView(m.buffer).getUint32(ptr, true);
  return m.slice(ptr + 4, ptr + 4 + len);
}
function inputLimit() {
  const exported = typeof core?.scribe_input_max === "function" ? core.scribe_input_max() : MAX_INPUT_BYTES;
  return Math.min(exported, MAX_INPUT_BYTES);
}
function copyInput(reserve, bytes) {
  checkInputSize(bytes.length, inputLimit());
  const ptr = reserve(bytes.length);
  if (!ptr && bytes.length) throw new Error("Could not reserve SCRIBE input.");
  if (bytes.length) mem().set(bytes, ptr);
}
function push(bytes) {
  copyInput(core.scribe_in, bytes);
  return bytes.length;
}
function docOf(bytes) {
  const raw = pull(core.scribe_doc(push(bytes)));
  return JSON.parse(new TextDecoder().decode(raw));
}
function readDrawingText(bytes, includeAll = false) {
  try { return drawingText(docOf(bytes), includeAll); } catch { return ""; }
}
function refsOf(bytes, transferComplete = false) {
  // A viewer with an older cached core must fail closed; never derive a target in JS.
  if (typeof core.scribe_refs !== "function") return null;
  return JSON.parse(new TextDecoder().decode(pull(core.scribe_refs(push(bytes), transferComplete ? 1 : 0))));
}
function encode(doc) {
  return writeDocument(doc, core.scribe_encode);
}
function writeDocument(doc, writer) {
  const text = JSON.stringify(doc);
  checkUtf8Size(text, inputLimit());
  const json = new TextEncoder().encode(text);
  const raw = pull(writer(push(json)));
  const head = new TextDecoder().decode(raw.subarray(0, Math.min(4, raw.length)));
  if (head.startsWith("ERR:")) throw new Error(new TextDecoder().decode(raw));
  return raw;
}
function frameTable(bytes){
  const rows=JSON.parse(new TextDecoder().decode(pull(core.scribe_frame_table(push(bytes)))));
  return {header_bytes:bytes.length-rows.reduce((n,row)=>n+row[1],0),chunks:rows.map(([type,bytes])=>({type,bytes}))};
}
function patchFrame(raw,chunk){
  const text=JSON.stringify(chunk);
  checkUtf8Size(text,inputLimit()-raw.length);
  const json=new TextEncoder().encode(text),input=new Uint8Array(raw.length+json.length);
  input.set(raw);input.set(json,raw.length);
  const result=pull(core.scribe_edit_frame(push(input),raw.length));
  if(new TextDecoder().decode(result.subarray(0,4))==="ERR:")throw Error(new TextDecoder().decode(result));
  return result;
}
function dimMove(payload, dx, dy) {
  return pull(core.scribe_dim_move(push(payload), dx | 0, dy | 0));
}
function installRegion(bytes) {
  if (!core.scribe_region) return;
  if (!bytes || !bytes.length) { core.scribe_region(0); return; }
  copyInput(core.scribe_region, bytes);
  core.scribe_region_commit(bytes.length);
}
function cardOf(spec) {
  const text = JSON.stringify(spec);
  checkUtf8Size(text, inputLimit());
  const json = new TextEncoder().encode(text);
  const raw = pull(core.scribe_card(push(json)));
  const head = new TextDecoder().decode(raw.subarray(0, Math.min(4, raw.length)));
  if (head.startsWith("ERR:")) throw new Error(new TextDecoder().decode(raw));
  return raw;
}

function viewOf(bytes, t, page, extra) {
  if (extra && extra.length) {
    copyInput(core.scribe_extra, extra);
  } else {
    core.scribe_extra(0);
  }
  const out = core.scribe_app_view(push(bytes), t, page);
  const m = mem();
  const len = new DataView(m.buffer).getUint32(out, true);
  const json = new TextDecoder().decode(m.subarray(out + 4, out + 4 + len));
  return JSON.parse(json);
}

const showMapDetail = mapDetail();

function applyPan() {
  $("zoom-in").disabled = pan.z >= 8;
  $("zoom-out").disabled = pan.z <= 0.15;
  const fitted = current?.fitPan;
  $("fit").disabled = !fitted || (pan.x === fitted.x && pan.y === fitted.y && pan.z === fitted.z);
  $("reset-view").hidden = !current || !editor.differsFromReceipt();
  const t = `translate(${pan.x}px, ${pan.y}px) scale(${pan.z})`;
  for (const id of ["viewport", "underlay", "overlay"]) {
    const n = $(id);
    if (n) n.style.transform = t;
  }
}

// ADR 0006 / 0012: credits for receiver-side data are listed on the About screen, not on the card.
function showCredits(view) {
  const ul = $("about-current");
  if (!ul) return;
  ul.innerHTML = "";
  const credits = (view && view.credits) || [];
  for (const c of credits.length ? credits : ["No receiver-side map data."]) {
    const li = document.createElement("li");
    li.textContent = c;
    ul.appendChild(li);
  }
}

if ($("about")) {
  $("about").onclick = () => {
    showCredits(current && current.view);
    $("about-dlg").showModal();
  };
}

function showPage(page) {
  if (!current || (current.page ?? 0) === page) return;
  player.reset();
  try {
    const bytes = editor.editing() ? editor.previewBytes() : current.bytes;
    current.view = viewOf(bytes, 0, page, current.extra);
    current.page = page;
    editor.onPageChanged();
    show(current.view, bytes);
  } catch (err) {
    showOpenError(err);
  }
}

// The editor may render an incrementally edited and layer-filtered preview.
// Export admission is against the exact unfiltered bytes used by Save.
let spiceAdmission = null;
function fullSpice() {
  if (!current?.transferComplete || !current.bytes?.length) return "";
  return viewOf(current.bytes, 0, 0, current.extra).spice || "";
}

function show(view, renderedBytes = null) {
  editor.showSignature(view.signature);
  renderedFrameBytes = renderedBytes ?? current.bytes;
  $("document-title").textContent = catalog.find(item => item.id === current.name)?.name || current.name || "Document";
  $("app-error").hidden = true;
  $("empty").hidden = true;
  $("viewport").innerHTML = view.svg;
  const missingGlyph = view.notices?.some(note => note.includes("outside the Hershey set"));
  showDrawingText($("document-text"), missingGlyph ? readDrawingText(renderedBytes ?? current.bytes) : "");
  applyPan();
  showMapDetail($("viewport").querySelector("svg"), view.tiles);
  if (!current?.transferComplete || !current.bytes?.length) {
    spiceAdmission = null;
  } else if (renderedBytes === current.bytes && (current.page ?? 0) === 0) {
    spiceAdmission = { bytes: current.bytes, extra: current.extra, value: view.spice || "" };
  } else if (spiceAdmission?.bytes !== current.bytes || spiceAdmission?.extra !== current.extra) {
    spiceAdmission = { bytes: current.bytes, extra: current.extra, value: fullSpice() };
  }
  const spiceReady = Boolean(spiceAdmission?.value);
  $("spice").disabled = !spiceReady;
  $("spice").title = spiceReady ? "Download the decoded SPICE netlist" :
    "Requires one standalone schematic with an explicit netlist and numeric values; nested or multiple schematics are not exported";
  pageNav.show(view, current.page ?? 0);
  if (view.pages?.length === 1 && !$("page-links").childElementCount) $("page-nav").hidden = true;
  player.reset();
  const media = player.configure(view, view.audio?.length ? docOf(renderedBytes ?? current.bytes) : null);
  document.title = "SCRIBE · " + $("document-title").textContent;
  const extra = $("extra-fields");
  const rowsToShow = view.extra_fields || [];
  extra.hidden = !rowsToShow.length;
  extra.querySelector("pre").textContent = rowsToShow.map(row => `${row.label}: ${row.value}`).join("\n");
  const ul = $("notices");
  ul.innerHTML = "";
  const notices = [...(view.notices || [])];
  if (media.limited) notices.push("Playback stops at the receiver’s preview limit.");
  for (const n of notices) {
    const li = document.createElement("li");
    li.textContent = n;
    ul.appendChild(li);
  }
  const meta = $("meta");
  const tl = view.timeline && view.timeline.duration_ms ? `${(view.timeline.duration_ms / 1000).toFixed(1)} s` : "still";
  meta.replaceChildren();
  for (const [key, value] of [["Size", `${view.width} × ${view.height}`], ["Bytes", current.bytes.length],
    ["Timeline", tl], ["Name", current.name || "Opened file"]]) {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = key;
    dd.textContent = value;
    meta.append(dt, dd);
  }
  fit();
  $("gpx").disabled = !current.transferComplete || !view.gpx;
  editor.afterShow();
}

const pan = { x: 16, y: 16, z: 1 };
function fit() {
  const svg = $("viewport").querySelector("svg");
  if (!svg || !current?.view) return;
  const w = current.view.width, h = current.view.height;
  const box = $("stage").getBoundingClientRect();
  if (!box.width || !box.height) return;
  const key = `${w}x${h}/${box.width}x${box.height}`;
  if (current.fitKey === key) { applyPan(); return; }
  current.fitKey = key;
  pan.z = Math.min((box.width - 32) / w, (box.height - 32) / h, 3);
  pan.x = (box.width - w * pan.z) / 2; pan.y = (box.height - h * pan.z) / 2;
  current.fitPan = {...pan};
  applyPan();
}

async function openBytes(bytes, name, extra, { transferComplete = false, example = null, navigate = true, responseToken = null, autoplay = true, meta, receivedViaTransport = false } = {}) {
  checkInputSize(bytes.byteLength, inputLimit());
  if (extra) checkInputSize(extra.byteLength, inputLimit());
  player.reset();
  const empty = isEmptyCard(docOf(bytes), () => core.scribe_edit_admitted(push(bytes)));
  const view = empty ? emptyCardView() : viewOf(bytes, 0, 0, extra);
  preparedCard = null;
  if (empty && !$("send-review").hidden) $("review-back").click();
  current = empty
    ? { bytes, name: "empty card", view, page: 0, empty }
    : { bytes, meta, extra: extra || null, name, view, page: 0, transferComplete, example, responseToken, receivedViaTransport };
  $("file-save-result").textContent = "";
  if (empty || navigate) enterDocument(empty ? null : example);
  show(current.view, bytes);
  editor.onOpened();
  updateRadio?.();
  updateQuillSend();
  if (nativeRadio) fm.updateAirtime();
  if (autoplay && !$("document").hidden) player.autoplay();
}

function download(name, blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

async function loadCatalog() {
  catalog = checkExampleCatalog(await fetchJson("examples/catalog.json"));
  const cats = [...new Set(catalog.map((c) => c.category))];
  const sel = $("ex-filter");
  for (const c of cats) {
    const o = document.createElement("option");
    o.value = c; o.textContent = c;
    sel.appendChild(o);
  }
  sel.onchange = paintGrid;
  $("ex-search").oninput = paintGrid;
  for (const id of ["sat_pass", "qsl_card", "model_yagi"]) {
    const item = catalog.find(item => item.id === id);
    if (item) $("featured-grid").append(exampleCard(item));
  }
  paintGrid();
}

function exampleCard(item) {
  const card = document.createElement("button");
  card.type = "button";
  card.className = "card";
  card.classList.toggle("on", current?.name === item.id);
  const art = document.createElement("span");
  art.className = "card-art";
  if (item.thumb) {
    const image = document.createElement("img");
    image.alt = "";
    image.loading = "lazy";
    image.src = "examples/" + item.thumb;
    art.append(image);
  }
  const copy = document.createElement("span");
  copy.className = "card-copy";
  const title = document.createElement("b"), detail = document.createElement("small"), meta = document.createElement("small");
  title.textContent = item.name;
  detail.textContent = item.description;
  meta.className = "card-meta";
  meta.textContent = `${item.category} · ${item.bytes} B`;
  copy.append(title, detail, meta);
  card.append(art, copy);
  card.onclick = () => { if (canReplace()) openExample(item).catch(showOpenError); };
  return card;
}

function paintGrid() {
  const query = $("ex-search").value.trim().toLowerCase();
  const category = $("ex-filter").value;
  const items = catalog.filter(item => (!category || item.category === category) &&
    `${item.id} ${item.name} ${item.category} ${item.description}`.toLowerCase().includes(query));
  $("ex-count").textContent = `${items.length} ${items.length === 1 ? "example" : "examples"}`;
  $("ex-grid").replaceChildren(...items.map(exampleCard));
  if (!items.length) $("ex-grid").textContent = "No matching examples. Try another name or category.";
}
function canReplace() {
  return !editor.hasDrawingEdits() || window.confirm("Replace this drawing and discard its unsaved edits?");
}

let openRequest = 0;
async function openExample(item, navigate = true, { startup = false } = {}) {
  const request = startup ? openRequest : ++openRequest;
  const url = location.href;
  const bytes = await fetchBytes("examples/" + item.file, inputLimit());
  let extra = null;
  if (item.template) {
    extra = await fetchBytes("examples/" + item.template, inputLimit());
  }
  if (request !== openRequest || url !== location.href) return;
  await openBytes(bytes, item.id, extra, { transferComplete: true, example: item.id, navigate });
  paintGrid();
}

async function scan() {
  closeCam();
  const session = camera = new AbortController();
  $("cam").hidden = false;
  try {
    const bytes = await scanQrCamera($("video"), session.signal);
    if (bytes && camera === session) {
      checkInputSize(bytes.length, inputLimit());
      await openBytes(bytes, "qr", null, { transferComplete: true, receivedViaTransport: true });
    }
  } catch (error) {
    if (camera === session) showOpenError(error);
  } finally {
    if (camera === session) closeCam();
  }
}

function closeCam() {
  camera?.abort();
  camera = null;
  $("cam").hidden = true;
}

function svgEl() { return $("viewport").querySelector("svg"); }

function showOpenError(err) {
  const notice = document.createElement("li");
  notice.textContent = err?.message || String(err);
  $("notices").replaceChildren(notice);
  $("app-error").textContent = notice.textContent;
  $("app-error").hidden = false;
}

async function openLocalFile(files) {
  const f = cardFile(files);
  const fromSend = location.hash === "#send";
  if (!f || !canReplace()) return;
  const request = ++openRequest;
  try {
    await coreReady;
    const bytes = await readFileBytes(f, inputLimit());
    const meta = await readCompanion(files, f.name, bytes);
    if (request !== openRequest) return;
    await openBytes(bytes, f.name, null, { transferComplete: true, navigate: !fromSend, meta });
    if (fromSend && !current.empty) {
      const url = new URL(location.href);
      url.searchParams.delete("example");
      url.searchParams.delete("response");
      history.replaceState(null, "", url);
      route(true);
    }
  } catch (err) { showOpenError(err); }
}
for (const button of document.querySelectorAll("[data-open-file]")) {
  button.onclick = () => $("file").click();
}
$("file").onchange = e => {
  const files = Array.from(e.target.files);
  e.target.value = "";
  openLocalFile(files);
};
$("stage").addEventListener("dragover", (e) => e.preventDefault());
$("stage").addEventListener("drop", async (e) => {
  e.preventDefault();
  await openLocalFile(Array.from(e.dataTransfer.files));
});
$("paste").onclick = async () => {
  const text = prompt("Paste base64 of a .sbrd file");
  if (!text || !canReplace()) return;
  try {
    await openBytes(readBase64Bytes(text, inputLimit()), "pasted", null, { transferComplete: true, receivedViaTransport: true });
  } catch (err) { showOpenError(err); }
};
$("scan").onclick = () => {
  if (canReplace()) scan();
};
$("camclose").onclick = closeCam;
$("reset-view").onclick = async () => {
  if (!current || $("reset-view").hidden) return;
  const {name, extra, transferComplete, example, responseToken} = current;
  await openBytes(editor.originalBytes(), name, extra, {transferComplete, example, responseToken, meta: current.meta, receivedViaTransport:current.receivedViaTransport, navigate:false, autoplay:false});
};
$("png").onclick = () => {
  const svg = svgEl(); if (!svg || !current) return;
  const blob = new Blob([svg.outerHTML], { type: "image/svg+xml" });
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.onload = () => {
    const c = document.createElement("canvas");
    c.width = current.view.width; c.height = current.view.height;
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    c.toBlob((b) => download((current.name || "scribe") + ".png", b));
    URL.revokeObjectURL(url);
  };
  img.src = url;
};
$("svg").onclick = () => {
  const svg = svgEl(); if (!svg) return;
  download((current.name || "scribe") + ".svg", new Blob([svg.outerHTML], { type: "image/svg+xml" }));
};
$("gpx").onclick = () => {
  if (!current?.transferComplete || !current.view.gpx) return;
  download((current.name || "scribe") + ".gpx", new Blob([current.view.gpx], { type: "application/gpx+xml" }));
};
$("spice").onclick = () => {
  const netlist = fullSpice();
  if (!netlist) return;
  download((current.name || "scribe") + ".cir", new Blob([netlist], { type: "text/plain" }));
};
function androidDocumentHost() {
  const host = window.__TAURI_INTERNALS__?.invoke ? window.__TAURI_INTERNALS__ : window.__TAURI__?.core;
  return host?.invoke && /Android/i.test(navigator.userAgent) ? host : null;
}
async function writeDocumentFile(name, bytes, type) {
  const host = androidDocumentHost();
  if (!host) return download(name, new Blob([bytes], {type}));
  let binary = "";
  for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return host.invoke("save_android_document", {name, bytes: btoa(binary)});
}
async function saveDocument(original=false) {
  const button = $("save"), result = $("file-save-result");
  if (button.disabled) return;
  try {
    const bytes = original ? editor.originalBytes() : editor.saveBytes();
    if (!bytes || !current) return;
    const name = (original ? "original-" : "") + ((current && current.name) || "scribe").replace(/\.sbrd$/i, "") + ".sbrd";
    button.disabled = true;
    const meta = original ? {} : editor.metadata();
    const saved = await saveCardFiles(name, bytes, meta, writeDocumentFile);
    if (androidDocumentHost()) result.textContent = saved ? "Saved " + name : "Save cancelled.";
  } catch (error) { result.textContent = error.message || String(error); }
  finally { button.disabled = false; }
}
$("save").onclick=()=>saveDocument();
$("save-original").onclick=()=>saveDocument(true);

function canLeaveDrawing() {
  return !editor.hasDrawingEdits() || window.confirm("This drawing has edits in memory, possibly including an unfinished gesture. Finish it and save a copy before leaving to keep your work. Leave SCRIBE?");
}
document.addEventListener("click", event => {
  if (!event.target.closest('a[href^="custom-forms.html"]')) return;
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  if (desktop) {
    event.preventDefault();
    openDeskForm(event.target.closest("a").href);
    return;
  }
  if (!canLeaveDrawing()) event.preventDefault();
});

function startDocumentReview() {
  if ($("send-transport").value === "quill") {
    if (!$("quill-submit").disabled) $("quill-submit").click();
    return;
  }
  const call = $(nativeRadio ? "fm-call" : "radio-call");
  if (call.value.trim()) $(nativeRadio ? "fm-send" : "radio-send").click();
  else call.focus();
}

function updateQuillSend() {
  const select = $("quill-to"), selected = select.value;
  const calls = [...replay.state.stations.keys()];
  select.replaceChildren(...calls.map(call => new Option(call, call)));
  if (calls.includes(selected)) select.value = selected;
  if (!calls.length) select.add(new Option("No station heard", ""));
  const active = replay.state.active;
  $("quill-submit").disabled = !active || !calls.length || !sendable() || !sendingBytes();
  $("quill-submit").textContent = active ? "Review simulated card" : "QUILL send unavailable";
  $("quill-start").hidden = Boolean(desktop);
  $("quill-start").disabled = active;
  $("quill-last").disabled = !replay.state.lastSent;
  $("quill-send-state").textContent = active ? "Replay session · Simulation only" : "QUILL disconnected. Live send unavailable.";
}
replay.subscribe(updateQuillSend);
$("quill-start").onclick = replay.start;
$("quill-last").onclick = () => {
  const card = replay.state.lastSent;
  if (!card) return;
  monitor.openSent(card);
};
$("send-transport").onchange = showRadio;
$("quill-submit").onclick = async () => {
  const generation = replay.state.generation, target = $("quill-to").value;
  if (!replay.state.active || !target) return;
  try {
    const bytes = sendingBytes(), source = preparedCard || current;
    if (!bytes?.length) return;
    const approved = await reviewSend({bytes, call: station().call || "Local station",
      mode: "QUILL replay · To " + target, action: "Simulate send"});
    if (!approved || bytes !== sendingBytes()) return;
    replay.simulate({type:"card", station:target, title:source.name, bytes}, generation);
    $("quill-send-result").textContent = "Simulated card sent to " + target + " · " + bytes.length + " bytes";
  } catch (error) { $("quill-send-result").textContent = error.message; }
};
function openDeskForm(href) {
  if (desktop.openForms(href) && location.hash !== "#forms") history.pushState(null, "", "#forms");
}
async function reviewedCard(token) {
  const {doc, includeRecord} = await stagedResponse(token);
  const encodeForm = form => writeDocument(form, n => core.scribe_encode_custom_form(n, true));
  const drawing = responseDrawing(doc, includeRecord ? encodeForm : null);
  return {bytes: encode(drawing), name: doc.schema.title, responseToken: token, meta: formMetadata(doc.schemaHash)};
}
async function desktopFormReview(token) {
  preparedCard = await reviewedCard(token);
  history.pushState(null, "", "#send");
  showDestination("radio");
  startDocumentReview();
}
async function detectDesktop() {
  const host = window.__TAURI_INTERNALS__;
  const preview = new URLSearchParams(location.search).get("desktop") === "1";
  if (!preview && !(await host?.invoke?.("desktop_workspace").catch(() => false))) return;
  desktop = mountDesktop(monitor, desktopFormReview);
  $("send-transport").value = "quill";
  route(false);
}

const formInfo = raw => JSON.parse(new TextDecoder().decode(pull(core.scribe_form_info(push(raw)))));
const showReceivedForms = bindReceivedForms($("received-forms"), {
  info: formInfo, writeFile: writeDocumentFile,
  openForms(url) {
    if (desktop) openDeskForm(url);
    else if (canLeaveDrawing()) location.assign(url);
  },
});

editor.bind({
  player, paintAnimationFrame, showReceivedForms, formInfo,
  get current() { return current; },
  set current(v) { current = v; },
  reviewCard(bytes, name) {
    preparedCard = {bytes, name};
    history.pushState(null, "", "#send");
    showDestination("radio");
    startDocumentReview();
  },
  readStarter(hex) {
    if (hex.length > inputLimit()) return null;
    return JSON.parse(new TextDecoder().decode(pull(core.scribe_starter_read(push(new TextEncoder().encode(hex))))));
  },
  unbindStation(raw) {
    const bytes = pull(core.scribe_unbind_station(push(raw)));
    if (new TextDecoder().decode(bytes.subarray(0, 4)) === "ERR:") throw Error("Invalid template reference");
    return bytes;
  },
  transmittingCall, encodeForAir: doc => writeDocument(doc, core.scribe_encode_for_air),
  ready: () => Boolean(core), docOf, refsOf, encode, frameTable, patchFrame, editAdmitted:bytes=>Boolean(core.scribe_edit_admitted(push(bytes))), dimMove, cardOf, installRegion, viewOf, show, applyPan, download, writeDocumentFile, enterDocument, canReplace,
});

let drag = null;
let drawing = false;
$("stage").addEventListener("pointerdown", (e) => {
  const svg = svgEl();
  if (editor.previewing()) return;
  if (e.button === 0 && !e.altKey && !editor.editing() && current && svg) {
    const box = svg.getBoundingClientRect();
    const x = (e.clientX - box.left) * current.view.width / box.width;
    const y = (e.clientY - box.top) * current.view.height / box.height;
    if (pageNav.activateAt(current.view.links, x, y)) return;
  }
  if (editor.pointerDown(e)) { drawing = true; return; }
  drag = { x: e.clientX, y: e.clientY, px: pan.x, py: pan.y };
});
window.addEventListener("pointermove", (e) => {
  if (drawing) { editor.pointerMove(e); return; }
  if (!drag) return;
  pan.x = drag.px + e.clientX - drag.x;
  pan.y = drag.py + e.clientY - drag.y;
  applyPan();
});
window.addEventListener("pointerup", (e) => {
  if (drawing) { editor.pointerUp(e); drawing = false; }
  drag = null;
});
$("stage").addEventListener("dblclick", () => editor.finishGesture());
function zoom(factor, x, y) {
  const box = $("stage").getBoundingClientRect();
  const cx = x === undefined ? box.width / 2 : x - box.left;
  const cy = y === undefined ? box.height / 2 : y - box.top;
  const next = Math.min(8, Math.max(0.15, pan.z * factor));
  pan.x = cx - (cx - pan.x) * next / pan.z;
  pan.y = cy - (cy - pan.y) * next / pan.z;
  pan.z = next;
  applyPan();
}
$("zoom-in").onclick = () => zoom(1.25);
$("zoom-out").onclick = () => zoom(0.8);
$("stage").addEventListener("wheel", e => {
  e.preventDefault();
  zoom(e.deltaY < 0 ? 1.1 : 0.9, e.clientX, e.clientY);
}, {passive: false});

// FM receivers call this only when their bulletin assembler emits a whole document.
async function openReceivedBulletin(bytes, name) {
  if (!canReplace()) return false;
  await openBytes(bytes, name, null, { transferComplete: true, receivedViaTransport: true });
  return true;
}

function reviewSend(details) {
  const source = preparedCard || current;
  const sourceName = details.sourceName || (details.bytes ? "Document · " + (source?.name || "SCRIBE document") : "Rattlegram text");
  const formReview = Boolean(details.bytes && source?.responseToken);
  const originalText = details.bytes ? readDrawingText(details.bytes, formReview) : "";
  return reviewTransmission({...details, sourceName, originalText, formReview}, (bytes, page) => viewOf(bytes, 0, page, source?.extra));
}
const addBulletin = bindReceivedCards($("fm-rx-log"), $("fm-to-me"));
if (nativeRadio) fm.bind(openReceivedBulletin, reviewSend, sendingBytes, sendable, docOf, addBulletin);
else {
  updateRadio = radioControls({
    canSend: sendable,
    getBytes: sendingBytes, validate: docOf, onReceipt: (title, toMe) => addBulletin(title, toMe), open: openReceivedBulletin, stopPlayback: player.pause,
    chat: {input: $("fm-text"), send: $("fm-text-send")},
    review: reviewSend, onText: (call, text) => fm.chatMessage(call, text),
  });
}

let previousStation = {};
function applyStation(data) {
  for (const key of ["call", "name", "qth", "grid"]) {
    const input = $("slot-" + key);
    if (!input.value || input.value === previousStation[key]) input.value = data[key] || "";
  }
  for (const input of [$("radio-call"), $("fm-call")]) {
    if (!input.value || input.value === previousStation.call) input.value = data.call || "";
  }
  if (current) editor.paintAccount();
  updateRadio?.();
  if (nativeRadio) fm.updateAirtime();
  previousStation = data;
  editor.previewStarter();
}
$(nativeRadio ? "fm-call" : "radio-call").addEventListener("input", () => { if (current) editor.paintAccount(); });
applyStation(station());
bindStation(applyStation);

route(false);
const desktopReady = detectDesktop();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js", { type: "module" }).catch(() => {});
}

const coreReady = loadCore();
coreReady.then(async () => {
  await desktopReady;
  for (const id of ["newdoc", "file", "paste", "scan"]) $(id).disabled = false;
  for (const button of document.querySelectorAll("[data-open-file]")) button.disabled = false;
  await loadCatalog();
  const responseToken = new URLSearchParams(location.search).get("response");
  if (responseToken && !openRequest) {
    const card = await reviewedCard(responseToken);
    if (!openRequest) {
      const {bytes} = card;
      const view = viewOf(bytes, 0, 0, null);
      current = {...card, view, extra: null, page: 0, transferComplete: true};
      show(view, bytes);
      editor.onOpened();
    }
  }
  const id = new URLSearchParams(location.search).get("example");
  if (!responseToken && id && !openRequest) {
    const item = catalog.find((c) => c.id === id);
    if (item) await openExample(item, !location.hash, { startup: true });
  }
  if (location.hash) route(false);
  const url = new URL(location.href);
  if (responseToken && url.hash === "#send" && url.searchParams.has("review")) {
    url.searchParams.delete("review");
    history.replaceState(null, "", url);
    startDocumentReview();
  }
  // Tauri: a file opened from the OS is handed over as base64.
  const tauri = window.__TAURI_INTERNALS__;
  if (!responseToken && tauri?.invoke && !openRequest) {
    try {
      const b64 = await tauri.invoke("opened_file");
      if (b64 != null && !openRequest)
        await openBytes(readBase64Bytes(b64, inputLimit()), "opened", null, { transferComplete: true });
    } catch (err) { showOpenError(err); }
  }
  if (nativeRadio) {
    fm.afterLoad();
    if (new URLSearchParams(location.search).get("fmshot") === "1") {
      location.hash = new URLSearchParams(location.search).get("fmview") === "listen" ? "listen" : "send";
    }
  }
}).catch((e) => {
  showOpenError(e);
});
