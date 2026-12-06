import {autoplayEnabled,playbackCount,playbackLabel,playbackSetup} from "./animation-playback.mjs";
import {createReceiveDock} from "./receive-dock.mjs";
import {drawingText, reviewTransmission, showDrawingText} from "./send-review.mjs";
import {chooseSavedSetup} from "./starter-library.mjs";
import {mountDesktop} from "./desktop.mjs";
import {createMonitor} from "./quill-monitor.mjs";
import {replaySession} from "./quill-replay.mjs";
import {libraryEntries, savedSetups} from "./saved-library.mjs";
import {responseDrawing, stagedResponse} from "./form-bulletin.mjs";
import { station, bindStation } from "./station.mjs";
import { radioControls } from "./radio/receiver.js";
import { mapDetail } from "./basemap.js";
import { createPageNav } from "./pages.mjs";
import { prepareScore, previewDuration, previewFps, scheduleScore } from "./audio.js";
import * as editor from "./editor.js";
import * as fm from "./fm.js";
import { boundedCaptureSize, checkInputSize, checkUtf8Size, fetchBytes, fetchJson, MAX_INPUT_BYTES, readBase64Bytes, readFileBytes } from "./receive-input.mjs";
import { PENDING_FORM_KEY, localFormText, readForm } from "./custom-form-model.mjs";

const $ = (id) => document.getElementById(id);
let core = null;
let memory = null;
let current = null; // { bytes, extra, view, name, page }
const pageNav = createPageNav(showPage);
let preparedCard = null;
const sourceBytes = () => preparedCard?.bytes ?? editor.fileBytes();
const animationSetup = playbackSetup($("send-animation"), docOf, encode);
const sendingBytes = () => animationSetup.bytes(sourceBytes());
let catalog = [];
let playing = null;
let playbackEnd = null;
let camTimer = null;
let desktop = null;
const replay = replaySession();
const monitor = createMonitor(replay, {composeFm() {
  desktop?.reveal(); location.hash = "fm-chat";
  requestAnimationFrame(() => $("fm-text").focus());
}, review: reviewSend, viewOf, decode:docOf, readText: readDrawingText});
$("quill-mobile").append(monitor.panel);

const views = ["workspace", "examples", "templates", "document", "radio"];
const radioModes = ["listen", "send", "chat", "fm-chat"];
const nativeRadio = Boolean(window.__TAURI_INTERNALS__) || new URLSearchParams(location.search).get("fmshot") === "1";
let webRadio;
const dock = createReceiveDock({changeNativeCapture:fm.changeCapture, onHfEvent:monitor.hfEvent, onDirect:(call,text)=>monitor.audioMessage(call,text,true),nativeFm:nativeRadio, openDocument:openReceivedBulletin,
  stopFm:() => nativeRadio ? fm.stopReceiving() : webRadio?.stopReceiving(),
  onChange(source) {
    if (source !== "quill" && replay.state.active) replay.stop();
    if (desktop) {
      monitor.setSource(source);
      const activity = monitor.panel.querySelector('[data-monitor="activity"]');
      const hfEvents = dock.panel.querySelector(".hf-events") || activity.querySelector(".hf-events");
      hfEvents.hidden = source !== "hf";
      activity.append(hfEvents, $("fm-listen-panel"));
      monitor.choose("activity");
    }
    showRadio();
  }});
$("quill-mobile").before(dock.panel);
const audioButton = $(nativeRadio ? "fm-listen" : "listen");
dock.fmSlot.append(audioButton);
audioButton.addEventListener("click", () => {
  if (dock.source() !== "fm") dock.select("fm");
}, {capture:true});
monitor.panel.querySelector(".replay-toggle").addEventListener("click", () => {
  if (dock.source() !== "quill") dock.select("quill");
}, {capture:true});
dock.fmPanel.append($("fm-listen-panel"));
const audioStatus = $(nativeRadio ? "fm-status" : "rx-status");
new MutationObserver(() => { dock.status.textContent = audioStatus.textContent; })
  .observe(audioStatus,{childList:true,subtree:true,characterData:true});
fm.onChat(monitor.audioMessage);
function radioMode() {
  const mode = location.hash.slice(1);
  return radioModes.includes(mode) ? mode : "listen";
}
function showRadio() {
  const requested = radioMode();
  const mode = desktop && (requested === "listen" || requested === "chat") ? "send" : requested;
  const listenView = mode === "listen", quillListen = listenView && dock.source() === "quill";
  const fmChat = mode === "fm-chat";
  const quillChat = mode === "chat";
  const quillSend = mode === "send" && $("send-transport").value === "quill";
  const fmMode = !quillChat && !quillSend;
  for (const link of document.querySelectorAll(".radio-modes a")) {
    if (link.hash === "#" + (fmChat ? "chat" : mode)) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  dock.panel.hidden = !desktop && !listenView;
  $("receive-mode").hidden = true;
  $("fm-listen-panel").hidden = dock.source() !== "fm";
  $("send-mode").hidden = mode !== "send";
  $("chat-mode").hidden = $("chat-history").hidden = !fmChat;
  $("chat-transports").hidden = !quillChat && !fmChat;
  for (const link of $("chat-transports").querySelectorAll("a")) {
    if (link.hash === "#" + mode) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  $("quill-mobile").hidden = !(quillChat || quillListen) || Boolean(desktop);
  document.querySelector(".radio-grid").hidden = quillChat || listenView;
  if (quillChat) monitor.choose("threads");
  else if (quillListen) monitor.choose("activity");
  $("radio-title").textContent = { listen: "Listen", send: "Send", chat: "Chat", "fm-chat":"Chat" }[mode];
  $("native-call").hidden = !nativeRadio || !fmMode;
  $("browser-call").hidden = nativeRadio || mode === "listen" || !fmMode;
  $("chat-compose").hidden = false;
  $("chat-help").textContent = nativeRadio ? "Listen for messages or send plain text with your station callsign." :
    "Hold push-to-talk while your text plays. Listening resumes after playback if it was active.";
  $("native-settings").hidden = $("native-signal").hidden = $("fm-airtime").hidden = !nativeRadio || !fmMode;
  $("fm-status").hidden = !nativeRadio || !fmMode;
  $("fm-send").hidden = !nativeRadio || !fmMode || !(current || preparedCard);
  $("rx-status").hidden = nativeRadio || !fmMode;
  $("radio-send").hidden = $("browser-ptt").hidden = nativeRadio || !fmMode || !(current || preparedCard);
  $("send-transport-label").hidden = mode !== "send";
  $("quill-send").hidden = !quillSend;
  updateQuillSend();
  (fmChat && !desktop ? $("chat-listen-slot") : dock.fmSlot).append(audioButton);
  audioButton.hidden = false;
  $("native-signal").hidden = !nativeRadio || dock.source() !== "fm";
  if (mode === "send" && core && (preparedCard || current)) animationSetup.load(sourceBytes());
  else if (!preparedCard && !current) animationSetup.load(null);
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
  if (name !== "document") stopPlay();
  if (!views.includes(name) || (name === "document" && !current)) name = "workspace";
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
  $("use-current").hidden = !current;
  $("radio-source").textContent = preparedCard ? (preparedCard.responseToken ? "Reviewed form · " : "Prepared template · ") + preparedCard.name :
    current ? "Open document · " + current.name : "Choose a document or template to send.";
  if (name === "workspace") listSavedItems();
  if (name === "templates") editor.previewStarter();
  if (name === "radio") {
    if (desktop && radioMode() === "chat") monitor.choose("threads");
    showRadio();
  }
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
  const {bytes, name, responseToken} = preparedCard;
  openBytes(bytes, name, null, {transferComplete: true, responseToken}).catch(showOpenError);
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
  core = instance.exports;
  memory = core.memory;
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
  const text = JSON.stringify(doc);
  checkUtf8Size(text, inputLimit());
  const json = new TextEncoder().encode(text);
  const raw = pull(core.scribe_encode(push(json)));
  const head = new TextDecoder().decode(raw.subarray(0, Math.min(4, raw.length)));
  if (head.startsWith("ERR:")) throw new Error(new TextDecoder().decode(raw));
  return raw;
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
  stopPlay();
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
  $("play").hidden = !view.timeline?.duration_ms && !view.audio?.length;
  document.title = "SCRIBE · " + $("document-title").textContent;
  const ul = $("notices");
  ul.innerHTML = "";
  for (const n of view.notices || []) {
    const li = document.createElement("li");
    li.textContent = n;
    ul.appendChild(li);
  }
  const meta = $("meta");
  const tl = view.timeline && view.timeline.duration_ms ? `${(view.timeline.duration_ms / 1000).toFixed(1)} s · ${playbackLabel(playbackCount(docOf(renderedBytes ?? current.bytes),view.timeline))}` : "still";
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
  applyPan();
}

async function openBytes(bytes, name, extra, { transferComplete = false, example = null, navigate = true, responseToken = null } = {}) {
  checkInputSize(bytes.byteLength, inputLimit());
  if (extra) checkInputSize(extra.byteLength, inputLimit());
  stopPlay();
  const view = viewOf(bytes, 0, 0, extra);
  preparedCard = null;
  current = { bytes, extra: extra || null, name, view, page: 0, transferComplete, example, responseToken };
  $("file-save-result").textContent = "";
  if (navigate) enterDocument(example);
  show(current.view, bytes);
  editor.onOpened();
  if (view.timeline?.duration_ms && !$("document").hidden && autoplayEnabled()) play();
}

function download(name, blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

async function loadCatalog() {
  catalog = await fetchJson("examples/catalog.json");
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

let exampleRequest = 0;
async function openExample(item, navigate = true) {
  const request = ++exampleRequest;
  const url = location.href;
  const bytes = await fetchBytes("examples/" + item.file, inputLimit());
  let extra = null;
  if (item.template) {
    extra = await fetchBytes("examples/" + item.template, inputLimit());
  }
  if (request !== exampleRequest || url !== location.href) return;
  await openBytes(bytes, item.id, extra, { transferComplete: true, example: item.id, navigate });
  paintGrid();
}

function stopPlay() {
  $("play").textContent = "Play";
  if (playing !== null) { cancelAnimationFrame(playing); playing = null; }
  if (playbackEnd !== null) { clearTimeout(playbackEnd); playbackEnd = null; }
  if (window.__actx) { window.__actx.close().catch(() => {}); window.__actx = null; }
}

function play() {
  if (!current?.view) return;
  stopPlay();
  const item = current;
  const tl = item.view.timeline || {};
  const clips = item.view.audio || [];
  const score = clips.length ? prepareScore(clips, docOf(item.bytes)) : null;
  const rawVisual = (tl.duration_ms || 0) / 1000;
  const visual = previewDuration(rawVisual);
  const duration = Math.max(score?.duration || 0, visual);
  if (score?.limited || visual < rawVisual) {
    const note = document.createElement("li");
    note.textContent = "Playback stopped at the receiver’s preview limit.";
    $("notices").appendChild(note);
  }
  if (!duration) return;
  $("play").textContent = "Pause";
  const count = playbackCount(docOf(item.bytes),tl);
  let audioPass = -1;
  function playSound(pass, offset) {
    if (pass === audioPass || !score?.events.length) return;
    audioPass = pass;
    if (window.__actx) window.__actx.close().catch(() => {});

    const ctx = new AudioContext();
    window.__actx = ctx;
    scheduleScore(score, ctx, ctx.currentTime + 0.05, offset);
  }
  playSound(0,0);
  if (!visual) {
    // An audio-only card never needs another WASM document render.
    playbackEnd = setTimeout(stopPlay, duration * 1000 + 60);
    return;
  }
  const fps = previewFps(tl.fps);
  const t0 = performance.now();
  let lastSample = -1;
  const frame = (now) => {
    const elapsed = Math.max(0, (now - t0) / 1000);
    const done = elapsed >= count * duration;
    const local = done ? duration : elapsed % duration;
    if (!done) playSound(Math.floor(elapsed/duration),local);
    const t = Math.min(visual,local);
    const sample = t >= visual ? visual : Math.floor(t * fps) / fps;
    if (sample !== lastSample) {
      try {
        item.view = viewOf(editor.editing() ? editor.previewBytes() : item.bytes, sample, item.page ?? 0, item.extra);
        $("viewport").innerHTML = item.view.svg;
        showMapDetail(svgEl(), item.view.tiles);
        applyPan();
        lastSample = sample;
      } catch (err) {
        stopPlay();
        showOpenError(err);
        return;
      }
    }
    if (done) stopPlay();
    else playing = requestAnimationFrame(frame);
  };
  playing = requestAnimationFrame(frame);
}

async function scan() {
  const video = $("video");
  const box = $("cam");
  box.hidden = false;
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 960 } },
  });
  video.srcObject = stream;
  const canvas = $("camc");
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  camTimer = setInterval(() => {
    const size = boundedCaptureSize(video.videoWidth, video.videoHeight);
    if (!size || !window.jsQR) return;
    const [width, height] = size;
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    ctx.drawImage(video, 0, 0, width, height);
    const img = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const code = window.jsQR(img.data, img.width, img.height);
    if (code && code.binaryData && code.binaryData.length) {
      closeCam();
      try {
        checkInputSize(code.binaryData.length, inputLimit());
        openBytes(Uint8Array.from(code.binaryData), "qr", null, { transferComplete: true }).catch(showOpenError);
      } catch (err) { showOpenError(err); }
    }
  }, 250);
}

function closeCam() {
  clearInterval(camTimer);
  const v = $("video");
  if (v.srcObject) v.srcObject.getTracks().forEach((t) => t.stop());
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

async function openLocalFile(f) {
  const fromSend = location.hash === "#send";
  if (!f || !canReplace()) return;
  try {
    const bytes = await readFileBytes(f, inputLimit());
    const formText = localFormText(bytes);
    if (formText !== null) {
      try { await readForm(formText); }
      catch (error) {
        if (error instanceof SyntaxError) throw new Error("Unsupported local form file.");
        throw error;
      }
      sessionStorage.setItem(PENDING_FORM_KEY, formText);
      location.assign("custom-forms.html?open=device");
      return;
    }
    await openBytes(bytes, f.name, null, { transferComplete: true, navigate: !fromSend });
    if (fromSend) {
      const url = new URL(location.href);
      url.searchParams.delete("example");
      url.searchParams.delete("response");
      history.replaceState(null, "", url);
      route(true);
    }
  } catch (err) {
    sessionStorage.removeItem(PENDING_FORM_KEY);
    showOpenError(err);
  }
}
// Android document providers can label .sbrd as application/octet-stream.
// Let the native picker show it; openLocalFile still enforces the input cap and decodes the bytes.
const fileInput = $("file");
if (window.__TAURI_INTERNALS__?.invoke && /Android/i.test(navigator.userAgent)) fileInput.removeAttribute("accept");
for (const button of document.querySelectorAll("[data-open-file]")) {
  button.onclick = () => fileInput.click();
}
fileInput.onchange = e => {
  const file = e.target.files[0];
  e.target.value = "";
  openLocalFile(file);
};
$("stage").addEventListener("dragover", (e) => e.preventDefault());
$("stage").addEventListener("drop", async (e) => {
  e.preventDefault();
  const f = e.dataTransfer.files[0];
  await openLocalFile(f);
});
$("paste").onclick = async () => {
  const text = prompt("Paste base64 of a .sbrd file");
  if (!text || !canReplace()) return;
  try {
    await openBytes(readBase64Bytes(text, inputLimit()), "pasted", null, { transferComplete: true });
  } catch (err) { showOpenError(err); }
};
$("scan").onclick = () => {
  if (canReplace()) scan().catch(err => { closeCam(); showOpenError(err); });
};
$("camclose").onclick = closeCam;
$("play").onclick = () => playing !== null || playbackEnd !== null ? stopPlay() : play();
window.addEventListener("scribe-autoplay", () => {
  if (!autoplayEnabled()) stopPlay();
  else if (!$("document").hidden && $("send-review").hidden && current?.view?.timeline?.duration_ms) play();
});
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
$("save").onclick = async () => {
  const button = $("save"), result = $("file-save-result");
  if (button.disabled) return;
  try {
    const bytes = animationSetup.bytes(editor.fileBytes());
    if (!bytes?.length) return;
    const name = ((current && current.name) || "scribe").replace(/\.sbrd$/i, "") + ".sbrd";
    if (window.__TAURI_INTERNALS__?.invoke && /Android/i.test(navigator.userAgent)) {
      button.disabled = true;
      let binary = "";
      for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i,i+8192));
      const saved = await window.__TAURI_INTERNALS__.invoke("save_android_document",{name,bytes:btoa(binary)});
      result.textContent = saved ? "Saved " + name : "Save cancelled.";
    } else download(name, new Blob([bytes], {type:"application/vnd.scribe"}));
  } catch (error) { result.textContent = error.message || String(error); }
  finally { button.disabled = false; }
};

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
  $("quill-submit").disabled = !active || !calls.length || !(current || preparedCard);
  $("quill-submit").textContent = active ? "Review simulated card" : "QUILL send unavailable";
  $("quill-start").hidden = active || Boolean(desktop);
  $("quill-last").hidden = !replay.state.lastSent;
  $("quill-send-state").textContent = active ? "Replay session · Simulation only" : "QUILL disconnected. Live send unavailable.";
}
replay.subscribe(updateQuillSend);
$("quill-start").onclick = () => { dock.select("quill"); replay.start(); };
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
    if (!approved) return;
    replay.simulate({type:"card", station:target, title:source.name, bytes}, generation);
    $("quill-send-result").textContent = "Simulated card sent to " + target + " · " + bytes.length + " bytes";
  } catch (error) { $("quill-send-result").textContent = error.message; }
};
function openDeskForm(href) {
  if (desktop.openForms(href) && location.hash !== "#forms") history.pushState(null, "", "#forms");
}
async function reviewedCard(token) {
  const {doc} = await stagedResponse(token);
  return {bytes: encode(responseDrawing(doc)), name: doc.schema.title, responseToken: token};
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
  monitor.panel.before(dock.panel);
  dock.select("quill");
  $("send-transport").value = "quill";
  route(false);
}

editor.bind({
  get current() { return current; },
  set current(v) { current = v; },
  reviewCard(bytes, name) {
    preparedCard = {bytes, name};
    history.pushState(null, "", "#send");
    showDestination("radio");
    startDocumentReview();
  },
  ready: () => Boolean(core), docOf, refsOf, encode, dimMove, cardOf, installRegion, viewOf, show, applyPan, download, enterDocument, canReplace,
});

let drag = null;
let drawing = false;
$("stage").addEventListener("pointerdown", (e) => {
  const svg = svgEl();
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
  if (desktop) {
    await monitor.openReceived(bytes, name, dock.source() === "hf" ? "HF audio" : "FM / Rattlegram");
    return true;
  }
  if (!canReplace()) return false;
  await openBytes(bytes, name, null, { transferComplete: true });
  return true;
}

function reviewSend(details) {
  const source = preparedCard || current;
  const sourceName = details.sourceName || (details.bytes ? "Document · " + (source?.name || "SCRIBE document") : "Rattlegram text");
  const formReview = Boolean(details.bytes && source?.responseToken);
  const originalText = details.bytes ? readDrawingText(details.bytes, formReview) : "";
  stopPlay();
  return reviewTransmission({...details, sourceName, originalText, formReview}, (bytes,page,time) => viewOf(bytes,time,page,source?.extra),
    details.bytes ? docOf(details.bytes) : null);
}
if (nativeRadio) fm.bind(openReceivedBulletin, reviewSend, sendingBytes, () => dock.device());
else {
  webRadio = radioControls({
    getDevice:() => dock.device(), onInputOpened:dock.inputs, getBytes: sendingBytes, validate: docOf, open: openReceivedBulletin, stopPlayback: stopPlay,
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
  previousStation = data;
  editor.previewStarter();
}
applyStation(station());
bindStation(applyStation);

dock.select("fm");
route(false);
const desktopReady = detectDesktop();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js", { type: "module" }).catch(() => {});
}

loadCore().then(async () => {
  await desktopReady;
  for (const id of ["newdoc", "file", "paste", "scan"]) $(id).disabled = false;
  for (const button of document.querySelectorAll("[data-open-file]")) button.disabled = false;
  await loadCatalog();
  const responseToken = new URLSearchParams(location.search).get("response");
  if (responseToken) {
    const card = await reviewedCard(responseToken);
    const {bytes} = card;
    const view = viewOf(bytes, 0, 0, null);
    current = {...card, view, extra: null, page: 0, transferComplete: true};
    show(view, bytes);
    editor.onOpened();
  }
  const id = new URLSearchParams(location.search).get("example");
  if (!responseToken && id) {
    const item = catalog.find((c) => c.id === id);
    if (item) await openExample(item, !location.hash);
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
  if (!responseToken && tauri && tauri.invoke) {
    try {
      const b64 = await tauri.invoke("opened_file");
      if (b64) await openBytes(readBase64Bytes(b64, inputLimit()), "opened", null, { transferComplete: true });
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
