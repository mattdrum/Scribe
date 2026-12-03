import { PALETTE, creditsOf, downloadBytes, formatBytes, loadCore, paint, showCredit } from "./core.js";

const $ = (id) => document.getElementById(id);
const REF_TYPES = new Set(["str", "grid", "utc", "uint"]);
const PRESET = {
  call: "K4MBD",
  name: "Matthew",
  qth: "Chuckey, TN",
  grid: "EM86pe",
  date: "2026-12-02",
  utc: "1432",
  band: "20 m",
  mode: "FT8",
  rst_s: "599",
  rst_r: "599",
  their_call: "W1AW",
  their_name: "Hiram",
  greeting: "73",
  rig_text: "IC-705",
  ant_text: "EFHW",
};

const state = {
  api: null,
  palette: null,
  doc: null,
  bytes: null,
  undo: [],
  tool: "line",
  stroke: 1,
  fill: 0,
  draft: null,
};

function setStatus(text) {
  $("status").textContent = text || "";
}

function slotMeta(name) {
  return (state.palette.slots || []).find((s) => s.name === name);
}

function selectedTemplate() {
  const id = Number($("template").value);
  return (state.palette.templates || []).find((t) => t.id === id) || state.palette.templates[0];
}

function readSlots(byRef) {
  const slots = {};
  for (const input of document.querySelectorAll("#slots input")) {
    const meta = slotMeta(input.name);
    if (byRef && meta && !REF_TYPES.has(meta.type)) continue;
    const value = input.value.trim();
    if (value) slots[input.name] = value;
  }
  return slots;
}

function specOf(byRef) {
  const tpl = selectedTemplate();
  const spec = {
    template: tpl.id,
    theme: Number($("theme").value) || tpl.default_theme,
    by_ref: byRef,
    slots: readSlots(byRef),
  };
  if ($("accent-on").checked) spec.overrides = { accent: $("accent").value };
  return spec;
}

function renderCurrent() {
  const frame = state.api.render(state.bytes);
  paint($("view"), frame);
  const draft = $("draft");
  draft.width = frame.width;
  draft.height = frame.height;
  $("bytes").textContent = formatBytes(state.bytes.length);
  showCredit($("credit"), creditsOf(frame));
  return frame;
}

function showCompare() {
  try {
    const filled = state.api.starter_card(JSON.stringify(specOf(false)));
    const refd = state.api.starter_card(JSON.stringify(specOf(true)));
    $("compare").textContent = `Baked card ${formatBytes(filled.length)}. By reference ${formatBytes(refd.length)} (text, grid, UTC and integer slots).`;
  } catch (err) {
    $("compare").textContent = "";
  }
}

function buildCard() {
  const byRef = $("byref").checked;
  const bytes = state.api.starter_card(JSON.stringify(specOf(byRef)));
  state.bytes = bytes;
  state.doc = JSON.parse(state.api.decode_json(bytes));
  state.undo = [];
  renderCurrent();
  showCompare();
  setStatus(byRef ? "Template reference. A receiver with the pack draws the card." : "Card baked into drawing operations.");
}

function blank() {
  const json = state.api.blank(800, 500);
  state.doc = JSON.parse(json);
  state.bytes = state.api.encode(json);
  state.undo = [];
  renderCurrent();
  $("compare").textContent = "Blank card. Draw on it, then export.";
  setStatus("");
}

function fillSlots() {
  const tpl = selectedTemplate();
  const host = $("slots");
  host.innerHTML = "";
  const byRef = $("byref").checked;
  for (const name of tpl.slots || []) {
    const meta = slotMeta(name) || { label: name, type: "str", example: "" };
    if (meta.type === "qsos") continue;
    const label = document.createElement("label");
    label.htmlFor = "slot-" + name;
    label.textContent = meta.label + (byRef && !REF_TYPES.has(meta.type) ? " (baked card only)" : "");
    const input = document.createElement("input");
    input.type = "text";
    input.id = "slot-" + name;
    input.name = name;
    input.value = PRESET[name] || "";
    input.placeholder = meta.example || "";
    input.disabled = byRef && !REF_TYPES.has(meta.type);
    host.append(label, input);
  }
}

function point(ev) {
  const canvas = $("view");
  const rect = canvas.getBoundingClientRect();
  const x = Math.round((ev.clientX - rect.left) * canvas.width / rect.width);
  const y = Math.round((ev.clientY - rect.top) * canvas.height / rect.height);
  return {
    x: Math.max(0, Math.min(canvas.width, x)),
    y: Math.max(0, Math.min(canvas.height, y)),
  };
}

function clearDraft() {
  const canvas = $("draft");
  canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
}

function strokeDraft(a, b) {
  clearDraft();
  const ctx = $("draft").getContext("2d");
  ctx.strokeStyle = PALETTE[state.stroke - 1] || "#000";
  ctx.lineWidth = Math.max(1, Number($("width").value) || 2);
  ctx.strokeRect(Math.min(a.x, b.x), Math.min(a.y, b.y), Math.abs(b.x - a.x), Math.abs(b.y - a.y));
}

function applyEdit(kind, args) {
  state.undo.push(JSON.stringify(state.doc));
  if (state.undo.length > 40) state.undo.shift();
  const next = state.api.edit(JSON.stringify(state.doc), kind, JSON.stringify(args));
  state.doc = JSON.parse(next);
  state.bytes = state.api.encode(next);
  renderCurrent();
  setStatus("Edited. Export writes this file.");
}

function onDown(ev) {
  if (!state.doc || ev.button !== 0) return;
  const p = point(ev);
  if (state.tool === "text") {
    const text = $("label").value.trim();
    if (!text) { setStatus("Type the text first."); return; }
    applyEdit("text", { x: p.x, y: p.y, text, size: 18, color: state.stroke });
    return;
  }
  state.draft = p;
}

function onMove(ev) {
  if (!state.draft) return;
  const p = point(ev);
  if (state.tool === "line") {
    clearDraft();
    const ctx = $("draft").getContext("2d");
    ctx.strokeStyle = PALETTE[state.stroke - 1] || "#000";
    ctx.lineWidth = Math.max(1, Number($("width").value) || 2);
    ctx.beginPath();
    ctx.moveTo(state.draft.x, state.draft.y);
    ctx.lineTo(p.x, p.y);
    ctx.stroke();
  } else {
    strokeDraft(state.draft, p);
  }
}

function onUp(ev) {
  if (!state.draft) return;
  const a = state.draft;
  const b = point(ev);
  state.draft = null;
  clearDraft();
  if (a.x === b.x && a.y === b.y) return;
  const width = Math.max(1, Number($("width").value) || 2);
  if (state.tool === "line") {
    applyEdit("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, stroke: state.stroke, width });
  } else {
    applyEdit("rect", {
      x: Math.min(a.x, b.x),
      y: Math.min(a.y, b.y),
      w: Math.abs(b.x - a.x),
      h: Math.abs(b.y - a.y),
      fill: state.fill,
      stroke: state.stroke,
      width,
    });
  }
}

function swatches(host, current, onPick, includeNone) {
  host.innerHTML = "";
  if (includeNone) {
    const none = document.createElement("button");
    none.type = "button";
    none.className = "swatch";
    none.textContent = "∅";
    none.title = "No fill";
    none.style.color = "#e7eee4";
    none.setAttribute("aria-pressed", current() === 0 ? "true" : "false");
    none.addEventListener("click", () => { onPick(0); mark(); });
    host.append(none);
  }
  PALETTE.forEach((color, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "swatch";
    b.style.background = color;
    b.title = "Colour " + (i + 1);
    b.setAttribute("aria-pressed", current() === i + 1 ? "true" : "false");
    b.addEventListener("click", () => { onPick(i + 1); mark(); });
    host.append(b);
  });
  function mark() {
    host.querySelectorAll("button").forEach((b, n) => {
      const id = includeNone ? n : n + 1;
      b.setAttribute("aria-pressed", current() === id ? "true" : "false");
    });
  }
}

function tools() {
  const host = $("tools");
  for (const [id, label] of [["line", "Line"], ["rect", "Rect"], ["text", "Text"]]) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.setAttribute("aria-pressed", state.tool === id ? "true" : "false");
    b.addEventListener("click", () => {
      state.tool = id;
      host.querySelectorAll("button").forEach((n) => n.setAttribute("aria-pressed", n === b ? "true" : "false"));
    });
    host.append(b);
  }
}

async function main() {
  setStatus("Loading the preview engine…");
  state.api = await loadCore();
  state.palette = JSON.parse(state.api.starter_palette());
  const templates = $("template");
  for (const t of state.palette.templates) {
    const o = document.createElement("option");
    o.value = String(t.id);
    o.textContent = t.label;
    templates.append(o);
  }
  const themes = $("theme");
  for (const t of state.palette.themes) {
    const o = document.createElement("option");
    o.value = String(t.id);
    o.textContent = t.label;
    themes.append(o);
  }
  const syncTheme = () => {
    const tpl = selectedTemplate();
    if (tpl && tpl.default_theme) themes.value = String(tpl.default_theme);
    fillSlots();
  };
  templates.addEventListener("change", syncTheme);
  $("byref").addEventListener("change", fillSlots);
  syncTheme();
  tools();
  swatches($("stroke"), () => state.stroke, (n) => { state.stroke = n || 1; }, false);
  swatches($("fill"), () => state.fill, (n) => { state.fill = n; }, true);
  $("build").addEventListener("click", () => {
    try { buildCard(); } catch (err) { setStatus(String(err.message || err)); }
  });
  $("blank").addEventListener("click", () => {
    try { blank(); } catch (err) { setStatus(String(err.message || err)); }
  });
  $("undo").addEventListener("click", () => {
    const prev = state.undo.pop();
    if (!prev) return;
    try {
      state.doc = JSON.parse(prev);
      state.bytes = state.api.encode(prev);
      renderCurrent();
      setStatus("Undone.");
    } catch (err) {
      setStatus(String(err.message || err));
    }
  });
  $("export").addEventListener("click", () => {
    if (!state.bytes) return;
    downloadBytes("card.sbrd", state.bytes);
  });
  const stage = $("stage");
  stage.addEventListener("pointerdown", onDown);
  stage.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  try { buildCard(); } catch (err) { setStatus(String(err.message || err)); }
}

main().catch((err) => setStatus(String(err.message || err)));
