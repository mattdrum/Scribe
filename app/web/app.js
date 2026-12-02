import { playClip } from "./audio.js";

const $ = (id) => document.getElementById(id);
let core = null;
let memory = null;
let current = null; // { bytes, extra, view, name }
let catalog = [];
let playing = null;
let camTimer = null;

function mem() { return new Uint8Array(memory.buffer); }

async function loadCore() {
  const buf = await fetch("scribe_core.wasm").then((r) => {
    if (!r.ok) throw new Error("scribe_core.wasm missing");
    return r.arrayBuffer();
  });
  const { instance } = await WebAssembly.instantiate(buf, {});
  core = instance.exports;
  memory = core.memory;
}

function viewOf(bytes, t, page, extra) {
  if (extra && extra.length) {
    const p = core.scribe_extra(extra.length);
    mem().set(extra, p);
  } else {
    core.scribe_extra(0);
  }
  const ip = core.scribe_in(bytes.length);
  mem().set(bytes, ip);
  const out = core.scribe_view(bytes.length, t, page);
  const m = mem();
  const len = new DataView(m.buffer).getUint32(out, true);
  const json = new TextDecoder().decode(m.subarray(out + 4, out + 4 + len));
  return JSON.parse(json);
}

const TILE_TEMPLATES = {
  "usgs-topo": "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
  "usgs-imagery": "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
  osm: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  opentopomap: "https://a.tile.opentopomap.org/{z}/{x}/{y}.png",
};
let tileToken = 0;

function tileUrl(template, t) {
  return template.replace("{z}", t.z).replace("{x}", t.x).replace("{y}", t.y);
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

// One tile at a time, cached by the service worker. A failure leaves the placeholder.
function placeTile(svg, url, t) {
  return new Promise((resolve) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", "image");
    node.setAttribute("href", url);
    node.setAttribute("x", t.dx);
    node.setAttribute("y", t.dy);
    node.setAttribute("width", Math.max(t.dw, 0.5));
    node.setAttribute("height", Math.max(t.dh, 0.5));
    node.setAttribute("preserveAspectRatio", "none");
    node.setAttribute("class", "basetile");
    const done = (ok) => {
      if (!ok) node.remove();
      resolve(ok);
    };
    node.addEventListener("load", () => done(true));
    node.addEventListener("error", () => done(false));
    const bg = svg.querySelector("rect");
    if (bg && bg.nextSibling) svg.insertBefore(node, bg.nextSibling);
    else svg.appendChild(node);
  });
}

async function paintTiles(view) {
  const token = ++tileToken;
  const svg = $("viewport").querySelector("svg");
  if (!svg) return;
  svg.querySelectorAll(".basetile").forEach((n) => n.remove());
  svg.querySelectorAll(".tileph").forEach((p) => p.removeAttribute("display"));
  const plans = Array.isArray(view.tiles) ? view.tiles : [];
  const template = TILE_TEMPLATES[$("basemap").value] || TILE_TEMPLATES["usgs-topo"];
  let placed = false;
  for (const plan of plans) {
    const tiles = (plan.tiles || []).slice(0, plan.max || 40);
    for (const t of tiles) {
      if (token !== tileToken) return;
      const ok = await placeTile(svg, tileUrl(template, t), t);
      if (token !== tileToken) return;
      if (ok && !placed) {
        svg.querySelectorAll(".tileph").forEach((p) => p.setAttribute("display", "none"));
        placed = true;
      }
      await sleep(plan.pause_ms || 250);
    }
  }
}

function show(view) {
  $("empty").hidden = true;
  $("viewport").innerHTML = view.svg;
  $("viewport").style.transform = `translate(${pan.x}px, ${pan.y}px) scale(${pan.z})`;
  paintTiles(view);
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
  const basemap = $("basemap");
  basemap.onchange = () => { if (current && current.view) paintTiles(current.view); };
}

const pan = { x: 16, y: 16, z: 1 };
function fit() {
  const svg = $("viewport").querySelector("svg");
  if (!svg || !current) return;
  const w = current.view.width, h = current.view.height;
  const box = $("stage").getBoundingClientRect();
  pan.z = Math.min((box.width - 32) / w, (box.height - 32) / h, 3);
  pan.x = 16; pan.y = 16;
  $("viewport").style.transform = `translate(${pan.x}px, ${pan.y}px) scale(${pan.z})`;
}

async function openBytes(bytes, name, extra) {
  stopPlay();
  current = { bytes, extra: extra || null, name, view: null };
  current.view = viewOf(bytes, 0, 0, extra);
  show(current.view);
}

function download(name, blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

async function loadCatalog() {
  const res = await fetch("examples/catalog.json");
  catalog = await res.json();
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
    b.onclick = () => openExample(item);
    grid.appendChild(b);
  }
}

async function openExample(item) {
  const bytes = new Uint8Array(await fetch("examples/" + item.file).then((r) => r.arrayBuffer()));
  let extra = null;
  if (item.template) {
    extra = new Uint8Array(await fetch("examples/" + item.template).then((r) => r.arrayBuffer()));
  }
  await openBytes(bytes, item.id, extra);
  paintGrid($("ex-filter").value);
  history.replaceState(null, "", "?example=" + item.id);
}

function stopPlay() {
  if (playing) { cancelAnimationFrame(playing); playing = null; }
  if (window.__actx) { window.__actx.close(); window.__actx = null; }
}

function play() {
  if (!current || !current.view) return;
  stopPlay();
  const tl = current.view.timeline || {};
  const dur = (tl.duration_ms || 0) / 1000;
  const fps = tl.fps || 12;
  const ctx = new AudioContext();
  window.__actx = ctx;
  for (const clip of current.view.audio || []) playClip(clip, ctx, ctx.currentTime + 0.05);
  if (dur <= 0) return;
  const t0 = performance.now();
  const frame = () => {
    let t = (performance.now() - t0) / 1000;
    if (tl.loop && dur > 0) t = t % dur;
    if (!tl.loop && t > dur) { playing = null; return; }
    current.view = viewOf(current.bytes, t, 0, current.extra);
    $("viewport").innerHTML = current.view.svg;
    $("viewport").style.transform = `translate(${pan.x}px, ${pan.y}px) scale(${pan.z})`;
    playing = requestAnimationFrame(frame);
  };
  playing = requestAnimationFrame(frame);
  void fps;
}

async function scan() {
  const video = $("video");
  const box = $("cam");
  box.hidden = false;
  const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  video.srcObject = stream;
  const canvas = $("camc");
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  camTimer = setInterval(() => {
    if (!video.videoWidth || !window.jsQR) return;
    canvas.width = video.videoWidth; canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0);
    const img = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const code = window.jsQR(img.data, img.width, img.height);
    if (code && code.binaryData && code.binaryData.length) {
      closeCam();
      openBytes(Uint8Array.from(code.binaryData), "qr");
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

$("file").onchange = async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  openBytes(new Uint8Array(await f.arrayBuffer()), f.name);
};
$("stage").addEventListener("dragover", (e) => e.preventDefault());
$("stage").addEventListener("drop", async (e) => {
  e.preventDefault();
  const f = e.dataTransfer.files[0];
  if (f) openBytes(new Uint8Array(await f.arrayBuffer()), f.name);
});
$("paste").onclick = async () => {
  const text = prompt("Paste base64 of a .sbrd file");
  if (!text) return;
  const bin = Uint8Array.from(atob(text.trim()), (c) => c.charCodeAt(0));
  openBytes(bin, "pasted");
};
$("scan").onclick = () => scan().catch((e) => alert(e.message));
$("camclose").onclick = closeCam;
$("play").onclick = play;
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
  if (!current) return;
  download((current.name || "scribe") + ".gpx", new Blob([current.view.gpx || ""], { type: "application/gpx+xml" }));
};
$("spice").onclick = () => {
  if (!current) return;
  download((current.name || "scribe") + ".cir", new Blob([current.view.spice || "* no schematic\n"], { type: "text/plain" }));
};
$("save").onclick = () => {
  if (!current) return;
  download((current.name || "scribe") + ".sbrd", new Blob([current.bytes], { type: "application/vnd.scribe" }));
};

let drag = null;
$("stage").addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, px: pan.x, py: pan.y }; });
window.addEventListener("pointermove", (e) => {
  if (!drag) return;
  pan.x = drag.px + e.clientX - drag.x;
  pan.y = drag.py + e.clientY - drag.y;
  $("viewport").style.transform = `translate(${pan.x}px, ${pan.y}px) scale(${pan.z})`;
});
window.addEventListener("pointerup", () => { drag = null; });
$("stage").addEventListener("wheel", (e) => {
  e.preventDefault();
  pan.z = Math.min(8, Math.max(0.15, pan.z * (e.deltaY < 0 ? 1.1 : 0.9)));
  $("viewport").style.transform = `translate(${pan.x}px, ${pan.y}px) scale(${pan.z})`;
}, { passive: false });

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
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
      if (b64) openBytes(Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)), "opened");
    } catch (_) { /* desktop shell without a launch file */ }
  }
}).catch((e) => {
  $("empty").textContent = "The viewer core did not load: " + e.message;
});
