// Editor integration for the snap engine, the status-strip coordinate readout,
// the live dimension label and typed exact values while drawing.
import { pickSnap } from "./snap-engine.mjs";
import { snapStrip, loadSnapSettings } from "./snap-ui.mjs";
import { snapGeometry, pinTargets } from "./snap-targets.mjs";
import { absoluteText, relativeText, kmPerUnit, parseLength, lengthToUnits } from "./coord-units.mjs";

const LINE_TOOLS = new Set(["line", "arrow", "dim"]);
const BOX_TOOLS = new Set(["rect", "ellipse", "table", "mapview", "link", "field", "chart", "polygon"]);
const MULTI_TOOLS = new Set(["polyline", "path", "curve", "textpath"]);

const MARKER = {
  endpoint: (x, y, s) => `<rect x="${x - 4 * s}" y="${y - 4 * s}" width="${8 * s}" height="${8 * s}" class="snap-marker"/>`,
  midpoint: (x, y, s) => `<path d="M${x} ${y - 5 * s}L${x + 5 * s} ${y + 4 * s}H${x - 5 * s}z" class="snap-marker"/>`,
  centre: (x, y, s) => `<circle cx="${x}" cy="${y}" r="${4.5 * s}" class="snap-marker"/>`,
  intersection: (x, y, s) => `<path d="M${x - 4 * s} ${y - 4 * s}l${8 * s} ${8 * s}M${x + 4 * s} ${y - 4 * s}l${-8 * s} ${8 * s}" class="snap-marker" fill="none"/>`,
  quadrant: (x, y, s) => `<path d="M${x} ${y - 5 * s}L${x + 5 * s} ${y}L${x} ${y + 5 * s}L${x - 5 * s} ${y}z" class="snap-marker"/>`,
  tangent: (x, y, s) => `<circle cx="${x}" cy="${y}" r="${4 * s}" class="snap-marker"/><path d="M${x - 6 * s} ${y - 4 * s}h${12 * s}" class="snap-marker" fill="none"/>`,
  perpendicular: (x, y, s) => `<path d="M${x - 4 * s} ${y - 4 * s}v${8 * s}h${8 * s}M${x - 4 * s} ${y + 1 * s}h${3 * s}v${3 * s}" class="snap-marker" fill="none"/>`,
  parallel: (x, y, s) => `<path d="M${x - 3 * s} ${y + 5 * s}l${4 * s} ${-10 * s}M${x + 1 * s} ${y + 5 * s}l${4 * s} ${-10 * s}" class="snap-marker" fill="none"/>`,
  extension: (x, y, s) => `<path d="M${x - 6 * s} ${y}h${12 * s}" class="snap-marker" fill="none" stroke-dasharray="2 2"/>`,
  nearest: (x, y, s) => `<path d="M${x - 5 * s} ${y + 5 * s}l${10 * s} ${-10 * s}M${x - 5 * s} ${y - 5 * s}l${10 * s} ${10 * s}" class="snap-marker" fill="none" stroke-width="1"/>`,
  angle: (x, y, s) => `<path d="M${x - 5 * s} ${y + 4 * s}h${10 * s}M${x - 5 * s} ${y + 4 * s}l${8 * s} ${-8 * s}" class="snap-marker" fill="none"/>`,
  object: (x, y, s) => `<rect x="${x - 4 * s}" y="${y - 4 * s}" width="${8 * s}" height="${8 * s}" class="snap-marker" stroke-dasharray="2 1.5"/>`,
  grid: (x, y, s) => `<path d="M${x - 3 * s} ${y}h${6 * s}M${x} ${y - 3 * s}v${6 * s}" class="snap-marker" fill="none"/>`,
  pins: (x, y, s) => `<path d="M${x} ${y}c${-3 * s} ${-4 * s} ${-4.5 * s} ${-6 * s} ${-4.5 * s} ${-8 * s}a${4.5 * s} ${4.5 * s} 0 1 1 ${9 * s} 0c0 ${2 * s} ${-1.5 * s} ${4 * s} ${-4.5 * s} ${8 * s}z" class="snap-marker"/>`,
};

export function installSnap(env) {
  const { $, state, boxes, findMap, lonLat, pageSize, overlayScale, drawOverlay, refresh, snapshot, nudge, editAndRemap } = env;
  let cfg = loadSnapSettings();
  let altDown = false;
  let last = null;         // { raw, p, snap, client }
  let lastEvent = null;
  const syncLegacy = () => { state.snap = cfg.master && !!cfg.on.grid && cfg.grid > 0; if (cfg.grid > 0) state.grid = cfg.grid; };
  // The strip owns the settings object; the engine reads the same one.
  const strip = snapStrip($("snap-strip"), { onChange: () => { syncLegacy(); drawOverlay(); } });
  cfg = strip.cfg;
  syncLegacy();

  window.addEventListener("keydown", ev => { if (ev.key === "Alt" && !altDown) { altDown = true; if (lastEvent) replay(); } }, true);
  window.addEventListener("keyup", ev => { if (ev.key === "Alt" && altDown) { altDown = false; if (lastEvent) replay(); } }, true);
  window.addEventListener("blur", () => { altDown = false; });

  const round = v => Math.round(v);
  const active = () => cfg.master && !altDown;
  // Page-space geometry of the objects on the page, without the object being dragged.
  function freshGeo() {
    if (!state.doc) return [];
    const skip = state.drag && state.drag.id ? new Set([state.drag.id]) : new Set();
    return snapGeometry(state.doc, { skip }).concat(pinTargets(state.doc).filter(g => !skip.has(g.id)));
  }

  function anchor() {
    const d = state.draft;
    if (d?.kind === "draw" && (LINE_TOOLS.has(state.tool) || state.tool === "polygon")) return d.a;
    if (state.points?.length && MULTI_TOOLS.has(state.tool)) return state.points.at(-1);
    return null;
  }

  // Called from point(): raw page position in, snapped page position out.
  // Called from point(ev, false): remember the raw cursor so the readout follows it.
  function track(raw, ev) {
    if (!active() || !state.editing) {
      lastEvent = ev || lastEvent;
      last = { raw, p: [round(raw[0]), round(raw[1])], snap: null };
      updateReadout();
    }
  }
  function snap(raw, ev) {
    lastEvent = ev || lastEvent;
    let result = null;
    if (active() && state.doc && state.editing) {
      const radius = 10 / Math.max(overlayScale(), 1e-6);
      const moving = state.drag && ["move", "resize"].includes(state.drag.kind);
      const cfgFor = moving ? { ...cfg, on: { ...cfg.on, angle: false } } : cfg;
      result = pickSnap({ cursor: raw, radius, cfg: cfgFor, geo: freshGeo(), anchor: anchor(), page: pageSize(state.doc) });
    }
    const busy = state.draft || state.drag || state.points?.length;
    if (result && result.type === "grid" && !busy && state.tool === "select") result = null;
    // Integer canvas units on the wire.
    const p = result ? [round(result.p[0]), round(result.p[1])] : [round(raw[0]), round(raw[1])];
    last = { raw, p, snap: result };
    updateReadout();
    return p;
  }

  // ---- readout ----------------------------------------------------------
  const readoutText = $("coord-text");
  const fields = $("coord-fields");
  let mapUnit = "km";
  try { mapUnit = localStorage.getItem("scribe.mapUnit") || "km"; } catch { /* ignore */ }

  function mapAt(p) {
    if (!state.doc) return null;
    const map = findMap(state.doc, state.page);
    if (!map) return null;
    const [x, y] = map[1];
    if (p[0] < x || p[1] < y || p[0] > x + map[2] || p[1] > y + map[3]) return null;
    return map;
  }
  function mode() {
    const d = state.draft, drag = state.drag, t = state.tool;
    if (d?.kind === "draw") {
      if (t === "circle") return { kind: "circle", a: d.a, b: d.b };
      if (BOX_TOOLS.has(t)) return { kind: "box", a: d.a, b: d.b };
      if (LINE_TOOLS.has(t)) return { kind: "line", a: d.a, b: d.b };
    }
    if (state.points?.length && MULTI_TOOLS.has(t) && last) return { kind: "line", a: state.points.at(-1), b: last.p };
    if (drag?.kind === "move" && drag.moved) return { kind: "move", a: drag.origin, b: last?.p || drag.origin, move: true };
    if (drag?.kind === "rot") {
      const hit = env.resolve(state.doc, drag.id);
      let rot = 0;
      if (hit) {
        const [a, b] = env.span(hit.list, hit.index);
        rot = hit.list.slice(a, b).find(op => op[0] === "ROTATE")?.[1] || 0;
      }
      return { kind: "rotate", a: [0, 0], b: [0, 0], angle: (rot / 1024 * 360 + 360) % 360 };
    }
    if (drag?.kind === "resize") return { kind: "box", a: [drag.box.x, drag.box.y], b: [drag.box.x + drag.box.w, drag.box.y + drag.box.h], resize: true };
    return null;
  }
  function readout() {
    if (!last) return "X 0 · Y 0";
    const p = last.p;
    const map = mapAt(p);
    let s = absoluteText(p, map ? lonLat(map, p[0], p[1]) : null);
    const m = mode();
    if (m) s += " · " + relativeText(m.kind === "move" ? "line" : m.kind, m.a, m.b, { km: map ? kmPerUnit(map) : null, unit: mapUnit, angle: m.angle });
    if (last.snap) s += ` · snap: ${last.snap.type}`;
    return s;
  }
  function updateReadout() {
    if (!fields.hidden) return;
    const s = readout();
    if (readoutText.textContent !== s) { readoutText.textContent = s; readoutText.title = s; }
    placeDimLabel();
  }

  // Live dimension label near the cursor.
  let dim = null;
  function placeDimLabel() {
    const m = mode();
    const view = $("view");
    if (!m || !lastEvent || !view) { dim?.remove(); dim = null; return; }
    if (!dim) { dim = document.createElement("div"); dim.className = "dim-label"; view.append(dim); }
    const map = mapAt(last.p);
    dim.textContent = relativeText(m.kind === "move" ? "line" : m.kind, m.a, m.b, { km: map ? kmPerUnit(map) : null, unit: mapUnit, angle: m.angle });
    const r = view.getBoundingClientRect();
    dim.style.left = `${lastEvent.clientX - r.left + view.scrollLeft + 16}px`;
    dim.style.top = `${lastEvent.clientY - r.top + view.scrollTop + 18}px`;
  }

  function replay() {
    // Alt pressed/released without moving: recompute the snap at the last cursor.
    if (!last) return;
    if (state.draft?.kind === "draw") { state.draft.b = snap(last.raw, lastEvent); drawOverlay(); }
  }

  // ---- overlay: snap marker, guides, visible grid ------------------------
  function overlayParts() {
    const parts = [];
    const svg = $("picture").querySelector("svg");
    const w = Number(svg?.getAttribute("width")) || 0, h = Number(svg?.getAttribute("height")) || 0;
    if (cfg.showGrid && cfg.grid > 0 && w) {
      for (let x = 0; x <= w; x += cfg.grid) parts.push(`<line x1="${x}" y1="0" x2="${x}" y2="${h}" class="grid"/>`);
      for (let y = 0; y <= h; y += cfg.grid) parts.push(`<line x1="0" y1="${y}" x2="${w}" y2="${y}" class="grid"/>`);
    }
    const s = 1 / Math.max(overlayScale(), 1e-6);
    if (last?.snap && active() && (state.draft || state.drag || state.points?.length)) {
      const [x, y] = last.snap.p;
      parts.push((MARKER[last.snap.type] || MARKER.endpoint)(x, y, s));
      if (last.snap.guide) parts.push(`<line x1="${last.snap.guide[0][0]}" y1="${last.snap.guide[0][1]}" x2="${last.snap.guide[1][0]}" y2="${last.snap.guide[1][1]}" class="snap-guide"/>`);
    }
    return parts;
  }

  // ---- typed exact values while drawing ---------------------------------
  function fieldsFor(m) {
    if (!m) return null;
    const map = mapAt(last?.p || m.b);
    const len = map ? ` (u, km, mi, nm)` : "";
    if (m.kind === "line") return [["x", "X"], ["y", "Y"], ["dx", "ΔX"], ["dy", "ΔY"], ["len", "L"], ["ang", "∠"]];
    if (m.kind === "box") return [["x", "X"], ["y", "Y"], ["w", "W"], ["h", "H"]];
    if (m.kind === "circle") return [["x", "X"], ["y", "Y"], ["r", "R"]];
    return null;
  }
  function current() {
    const m = mode();
    if (!m) return {};
    const dx = m.b[0] - m.a[0], dy = m.b[1] - m.a[1];
    return { x: m.a[0], y: m.a[1], dx: round(dx), dy: round(dy), len: round(Math.hypot(dx, dy)),
      ang: Math.round(((Math.atan2(-dy, dx) * 180 / Math.PI + 360) % 360) * 10) / 10,
      w: round(Math.abs(dx)), h: round(Math.abs(dy)), r: round(Math.hypot(dx, dy)) };
  }
  function openFields(initial = "") {
    const m = mode();
    const spec = fieldsFor(m);
    if (!spec) return false;
    fields.replaceChildren();
    const cur = current();
    const inputs = [];
    for (const [key, label] of spec) {
      const l = document.createElement("label");
      l.textContent = label;
      const inp = document.createElement("input");
      inp.type = "text";
      inp.inputMode = "decimal";
      inp.dataset.key = key;
      inp.value = cur[key] ?? "";
      inp.setAttribute("aria-label", label.replace(/ \(.*\)/, ""));
      inp.addEventListener("input", () => { inp.dataset.edited = "1"; });
      l.append(inp);
      fields.append(l);
      inputs.push(inp);
    }
    if (mapAt(last?.p || m.b)) {
      const u = document.createElement("select");
      u.setAttribute("aria-label", "Map unit");
      for (const k of ["km", "mi", "nm"]) u.add(new Option(k, k));
      u.value = mapUnit;
      u.onchange = () => { mapUnit = u.value; try { localStorage.setItem("scribe.mapUnit", mapUnit); } catch { /* ignore */ } };
      fields.append(u);
    }
    fields.hidden = false;
    readoutText.hidden = true;
    placeFields();
    fields.onkeydown = ev => {
      ev.stopPropagation();
      if (ev.key === "Enter") { ev.preventDefault(); commitFields(); }
      else if (ev.key === "Escape") { ev.preventDefault(); closeFields(); }
    };
    const target = initial && m.kind === "line" ? inputs.find(i => i.dataset.key === "len") : inputs[0];
    target.focus();
    if (initial) { target.value = initial; target.dataset.edited = "1"; }
    else target.select();
    return true;
  }
  // Float the fields just above the readout, kept inside the window.
  function placeFields() {
    const r = $("coord-readout").getBoundingClientRect();
    const bar = ($("statusbar") || $("coord-readout")).getBoundingClientRect();
    const w = fields.offsetWidth, h = fields.offsetHeight;
    fields.style.left = `${Math.max(4, Math.min(window.innerWidth - w - 4, r.right - w))}px`;
    fields.style.top = `${Math.max(4, Math.min(r.top, bar.top) - h - 6)}px`;
  }
  function closeFields() {
    fields.hidden = true;
    readoutText.hidden = false;
    updateReadout();
    $("view")?.focus?.({ preventScroll: true });
  }
  function readValue(key) {
    const inp = fields.querySelector(`input[data-key="${key}"]`);
    // Only fields the user changed override the drawn geometry.
    if (!inp || inp.value.trim() === "" || !inp.dataset.edited) return null;
    const parsed = parseLength(inp.value);
    if (!parsed) return null;
    const map = mapAt(last?.p || [0, 0]);
    const axis = key === "h" || key === "dy" ? "y" : "x";
    return lengthToUnits(parsed, { km: map ? kmPerUnit(map) : null, axis });
  }
  function commitFields() {
    const m = mode();
    if (!m || m.kind === "move" || m.kind === "rotate") { closeFields(); return; }
    const v = k => readValue(k);
    let a = [...m.a], b = [...m.b];
    const x = v("x"), y = v("y");
    if (x !== null) a[0] = x;
    if (y !== null) a[1] = y;
    if (m.kind === "line") {
      const dx = v("dx"), dy = v("dy"), len = v("len"), ang = v("ang");
      let ddx = b[0] - m.a[0], ddy = b[1] - m.a[1];
      if (len !== null || ang !== null) {
        const L = len !== null ? len : Math.hypot(ddx, ddy);
        const A = (ang !== null ? ang : (Math.atan2(-ddy, ddx) * 180 / Math.PI)) * Math.PI / 180;
        ddx = L * Math.cos(A); ddy = -L * Math.sin(A);
      }
      if (dx !== null) ddx = dx;
      if (dy !== null) ddy = dy;
      b = [round(a[0] + ddx), round(a[1] + ddy)];
    } else if (m.kind === "box") {
      const w = v("w"), h = v("h");
      const sx = m.b[0] >= m.a[0] ? 1 : -1, sy = m.b[1] >= m.a[1] ? 1 : -1;
      b = [a[0] + sx * (w !== null ? Math.abs(w) : Math.abs(m.b[0] - m.a[0])), a[1] + sy * (h !== null ? Math.abs(h) : Math.abs(m.b[1] - m.a[1]))];
    } else if (m.kind === "circle") {
      const r = v("r");
      const ddx = m.b[0] - m.a[0], ddy = m.b[1] - m.a[1];
      const L = Math.hypot(ddx, ddy) || 1;
      const R = r !== null ? Math.abs(r) : L;
      b = [round(a[0] + ddx / L * R), round(a[1] + ddy / L * R)];
    }
    a = [round(a[0]), round(a[1])];
    closeFields();
    if (state.draft?.kind === "draw") {
      state.draft.a = a;
      state.draft.b = b;
      // Commit the shape through the normal pointer-up path, using the typed values.
      env.commitDraw(a, b, state.tool);
    }
  }
  readoutText.addEventListener("click", () => { openFields(); });
  window.addEventListener("keydown", ev => {
    if (!state.editing || !state.draft || state.draft.kind !== "draw") return;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName) || ev.target.isContentEditable) return;
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
    if (/^[0-9]$/.test(ev.key) || ev.key === "-") {
      if (openFields(ev.key)) ev.preventDefault();
    }
  }, true);

  window.addEventListener("pointerup", () => setTimeout(() => updateReadout(), 0));
  window.addEventListener("keydown", ev => { if (ev.key === "Escape") setTimeout(() => updateReadout(), 0); });

  return { cfg, snap, track, overlayParts, updateReadout, isActive: active, get last() { return last; } };
}
