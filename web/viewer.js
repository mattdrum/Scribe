import { creditsOf, formatBytes, loadBasemap, loadCore, needsBasemap, noticesOf, paint, showCredit } from "./core.js";

const $ = (id) => document.getElementById(id);
let api = null;
let catalog = [];

function setStatus(text) {
  $("status").textContent = text || "";
}

function showInfo(name, bytes, info, frame) {
  $("name").textContent = name;
  $("bytes").textContent = formatBytes(bytes.length);
  $("dims").textContent = frame ? `${frame.width} × ${frame.height}` : "—";
  const box = $("warnings");
  box.innerHTML = "";
  const warnings = []
    .concat(info.warnings || [])
    .concat(info.reject ? [info.reject] : [])
    .concat(info.undecodable || [])
    .concat(frame ? noticesOf(frame) : []);
  const seen = new Set();
  const unique = warnings.filter((w) => w && !seen.has(w) && seen.add(w));
  if (!unique.length) {
    const p = document.createElement("p");
    p.className = "ok";
    p.textContent = "No decode warnings.";
    box.append(p);
  } else {
    for (const w of unique) {
      const p = document.createElement("p");
      p.className = "warn";
      p.textContent = w;
      box.append(p);
    }
  }
  const body = $("chunks");
  body.innerHTML = "";
  const rows = [{ type: "header", bytes: info.header_bytes }].concat(info.chunks || []);
  for (const row of rows) {
    const tr = document.createElement("tr");
    const a = document.createElement("td");
    const b = document.createElement("td");
    a.textContent = row.type;
    b.textContent = String(row.bytes);
    tr.append(a, b);
    body.append(tr);
  }
}

async function openBytes(bytes, name) {
  setStatus("Decoding…");
  let doc = null;
  try {
    doc = JSON.parse(api.decode_json(bytes));
  } catch (err) {
    setStatus(String(err.message || err));
  }
  if (doc && needsBasemap(doc)) {
    try {
      await loadBasemap(api, setStatus);
    } catch (err) {
      setStatus("Natural Earth did not load (" + (err.message || err) + "). Vectors still draw.");
    }
  }
  const info = JSON.parse(api.inspect(bytes));
  let frame = null;
  try {
    frame = api.render(bytes);
    paint($("view"), frame);
    showCredit($("credit"), creditsOf(frame));
    setStatus(doc && needsBasemap(doc) ? $("status").textContent : "");
  } catch (err) {
    setStatus(String(err.message || err));
  }
  showInfo(name, bytes, info, frame);
  if (!frame) showCredit($("credit"), []);
}

async function openSample(item) {
  document.querySelectorAll("#samples button").forEach((b) => {
    b.setAttribute("aria-pressed", b.dataset.id === item.id ? "true" : "false");
  });
  const res = await fetch(item.file);
  if (!res.ok) {
    setStatus("Could not fetch " + item.file);
    return;
  }
  await openBytes(new Uint8Array(await res.arrayBuffer()), item.title);
}

function wireDrop() {
  const drop = $("drop");
  const file = $("file");
  const take = async (f) => {
    if (!f) return;
    document.querySelectorAll("#samples button").forEach((b) => b.setAttribute("aria-pressed", "false"));
    await openBytes(new Uint8Array(await f.arrayBuffer()), f.name);
  };
  file.addEventListener("change", () => take(file.files && file.files[0]));
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("hot"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("hot"));
  drop.addEventListener("drop", (e) => {
    e.preventDefault();
    drop.classList.remove("hot");
    take(e.dataTransfer.files && e.dataTransfer.files[0]);
  });
}

async function main() {
  catalog = await fetch("samples/catalog.json").then((r) => r.json());
  const host = $("samples");
  for (const item of catalog) {
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.id = item.id;
    b.innerHTML = `${item.title}<small>${item.about}</small>`;
    b.addEventListener("click", () => openSample(item));
    host.append(b);
  }
  wireDrop();
  setStatus("Loading the preview engine…");
  api = await loadCore();
  const params = new URLSearchParams(location.search);
  const want = params.get("sample");
  const first = catalog.find((item) => item.id === want) || catalog[0];
  if (first) await openSample(first);
}

main().catch((err) => setStatus(String(err.message || err)));
