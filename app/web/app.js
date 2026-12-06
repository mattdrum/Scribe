import { radioControls } from "./radio/receiver.js";
import { mapDetail } from "./basemap.js";
import { mapExport, pngCreditMetadata } from "./map-credit.mjs";
import { createPageNav } from "./pages.mjs";
import { prepareScore, previewDuration, previewFps, scheduleScore } from "./audio.js";
import * as editor from "./editor.js";
import * as fm from "./fm.js";
import { boundedCaptureSize, checkInputSize, checkUtf8Size, fetchBytes, fetchJson, MAX_INPUT_BYTES, readBase64Bytes, readFileBytes } from "./receive-input.mjs";

const $ = (id) => document.getElementById(id);
let core = null;
let memory = null;
let current = null; // { bytes, extra, view, name, page }
const pageNav = createPageNav(showPage);
let catalog = [];
let playing = null;
let playbackEnd = null;
let camTimer = null;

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

function installMapExportControls() {
  // Keep the stage and its receiver-only credit as siblings in the same column.
  const stage = $("stage");
  const column = document.createElement("div");
  column.className = "map-stage-column";
  stage.before(column);
  const liveCredit = document.createElement("a");
  liveCredit.id = "live-map-credit";
  liveCredit.className = "live-map-credit";
  liveCredit.target = "_blank";
  liveCredit.rel = "noopener";
  liveCredit.hidden = true;
  column.append(stage, liveCredit);
  const setting = document.createElement("label");
  const check = document.createElement("input");
  check.id = "credit-free";
  check.type = "checkbox";
  setting.append(check, " Credit-free export");
  $("svg").after(setting);
}

installMapExportControls();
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
  $("empty").hidden = true;
  $("viewport").innerHTML = view.svg;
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
  const ul = $("notices");
  ul.innerHTML = "";
  for (const n of view.notices || []) {
    const li = document.createElement("li");
    li.textContent = n;
    ul.appendChild(li);
  }
  const meta = $("meta");
  const tl = view.timeline && view.timeline.duration_ms ? `${(view.timeline.duration_ms / 1000).toFixed(1)} s` : "still";
  meta.innerHTML = `<dt>Size</dt><dd>${view.width} × ${view.height}</dd><dt>Bytes</dt><dd>${current.bytes.length}</dd><dt>Timeline</dt><dd>${tl}</dd><dt>Name</dt><dd>${current.name || "opened file"}</dd>`;
  fit();
  $("gpx").disabled = !current.transferComplete || !view.gpx;
  editor.afterShow();
}

const pan = { x: 16, y: 16, z: 1 };
function fit() {
  const svg = $("viewport").querySelector("svg");
  if (!svg || !current) return;
  const w = current.view.width, h = current.view.height;
  const key = `${w}x${h}`;
  if (current.fitKey === key) { applyPan(); return; }
  current.fitKey = key;
  const box = $("stage").getBoundingClientRect();
  pan.z = Math.min((box.width - 32) / w, (box.height - 32) / h, 3);
  pan.x = 16; pan.y = 16;
  applyPan();
}

async function openBytes(bytes, name, extra, { transferComplete = false } = {}) {
  checkInputSize(bytes.byteLength, inputLimit());
  if (extra) checkInputSize(extra.byteLength, inputLimit());
  stopPlay();
  const view = viewOf(bytes, 0, 0, extra);
  current = { bytes, extra: extra || null, name, view, page: 0, transferComplete };
  show(current.view, bytes);
  editor.onOpened();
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
  sel.onchange = () => paintGrid(sel.value);
  paintGrid("");
}

function paintGrid(cat) {
  const grid = $("ex-grid");
  grid.innerHTML = "";
  for (const item of catalog) {
    if (cat && item.category !== cat) continue;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "card" + (current && current.name === item.id ? " on" : "");
    b.innerHTML = `${item.thumb ? `<img alt="" src="examples/${item.thumb}">` : "<span></span>"}<span><b>${item.name}</b><small>${item.category} · ${item.bytes} B</small><small>${item.description}</small></span>`;
    b.onclick = () => openExample(item).catch(showOpenError);
    grid.appendChild(b);
  }
}

async function openExample(item) {
  const bytes = await fetchBytes("examples/" + item.file, inputLimit());
  let extra = null;
  if (item.template) {
    extra = await fetchBytes("examples/" + item.template, inputLimit());
  }
  await openBytes(bytes, item.id, extra, { transferComplete: true });
  paintGrid($("ex-filter").value);
  history.replaceState(null, "", "?example=" + item.id);
}

function stopPlay() {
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
  if (score?.events.length) {
    const ctx = new AudioContext();
    window.__actx = ctx;
    scheduleScore(score, ctx, ctx.currentTime + 0.05);
  }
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
    const t = Math.min(visual, tl.loop ? elapsed % duration : elapsed);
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
    if (!tl.loop && elapsed >= duration + 0.05) stopPlay();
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
}

async function openLocalFile(f) {
  if (!f) return;
  try {
    await openBytes(await readFileBytes(f, inputLimit()), f.name, null, { transferComplete: true });
  } catch (err) { showOpenError(err); }
}
$("file").onchange = (e) => openLocalFile(e.target.files[0]);
$("stage").addEventListener("dragover", (e) => e.preventDefault());
$("stage").addEventListener("drop", async (e) => {
  e.preventDefault();
  const f = e.dataTransfer.files[0];
  await openLocalFile(f);
});
$("paste").onclick = async () => {
  const text = prompt("Paste base64 of a .sbrd file");
  if (!text) return;
  try {
    await openBytes(readBase64Bytes(text, inputLimit()), "pasted", null, { transferComplete: true });
  } catch (err) { showOpenError(err); }
};
$("scan").onclick = () => scan().catch((e) => alert(e.message));
$("camclose").onclick = closeCam;
$("play").onclick = play;
async function exportMapPage(kind) {
  const active = svgEl();
  const name = current?.name || "scribe";
  if (!active) return;
  const { svg, width, height, metadata } = mapExport(active, { creditFree: $("credit-free").checked });
  const blob = new Blob([svg], { type: "image/svg+xml" });
  if (kind === "svg") { download(name + ".svg", blob); return; }
  if (width > 8192 || height > 8192 || width * height > 16_777_216) throw Error("Export page is too large");
  const url = URL.createObjectURL(blob);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    canvas.getContext("2d").drawImage(img, 0, 0);
    const png = await new Promise(resolve => canvas.toBlob(resolve));
    download(name + ".png", await pngCreditMetadata(png, metadata));
  } finally { URL.revokeObjectURL(url); }
}
$("png").onclick = () => exportMapPage("png").catch(showOpenError);
$("svg").onclick = () => exportMapPage("svg").catch(showOpenError);
$("gpx").onclick = () => {
  if (!current?.transferComplete || !current.view.gpx) return;
  download((current.name || "scribe") + ".gpx", new Blob([current.view.gpx], { type: "application/gpx+xml" }));
};
$("spice").onclick = () => {
  const netlist = fullSpice();
  if (!netlist) return;
  download((current.name || "scribe") + ".cir", new Blob([netlist], { type: "text/plain" }));
};
$("save").onclick = () => {
  const bytes = editor.fileBytes();
  if (!bytes || !bytes.length) return;
  const name = ((current && current.name) || "scribe").replace(/\.sbrd$/, "");
  download(name + ".sbrd", new Blob([bytes], { type: "application/vnd.scribe" }));
};

editor.bind({
  get current() { return current; },
  set current(v) { current = v; },
  docOf, refsOf, encode, dimMove, cardOf, installRegion, viewOf, show, applyPan, download,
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
$("stage").addEventListener("wheel", (e) => {
  e.preventDefault();
  pan.z = Math.min(8, Math.max(0.15, pan.z * (e.deltaY < 0 ? 1.1 : 0.9)));
  applyPan();
}, { passive: false });

// FM receivers call this only when their bulletin assembler emits a whole document.
const openReceivedBulletin = (bytes, name) => openBytes(bytes, name, null, { transferComplete: true });
const nativeRadio = window.__TAURI_INTERNALS__ || new URLSearchParams(location.search).get("fmshot") === "1";
if (nativeRadio) fm.bind(openReceivedBulletin);
else {
  $("native-radio").hidden = true;
  $("browser-radio").hidden = false;
  radioControls({getBytes: editor.fileBytes, validate: docOf, open: openReceivedBulletin, stopPlayback: stopPlay});
}

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js", { type: "module" }).catch(() => {});
}

loadCore().then(loadCatalog).then(async () => {
  const id = new URLSearchParams(location.search).get("example");
  if (id) {
    const item = catalog.find((c) => c.id === id);
    if (item) await openExample(item);
  }
  // Tauri: a file opened from the OS is handed over as base64.
  const tauri = window.__TAURI_INTERNALS__;
  if (tauri && tauri.invoke) {
    try {
      const b64 = await tauri.invoke("opened_file");
      if (b64) await openBytes(readBase64Bytes(b64, inputLimit()), "opened", null, { transferComplete: true });
    } catch (err) { showOpenError(err); }
  }
  if (nativeRadio) fm.afterLoad();
}).catch((e) => {
  $("empty").textContent = "The viewer core did not load: " + e.message;
});
