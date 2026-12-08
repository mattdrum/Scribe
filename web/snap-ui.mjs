// Bottom status-strip snap controls: master toggle plus one icon per snap type.
import { SNAP_TYPES, SNAP_DEFAULTS } from "./snap-engine.mjs";

const KEY = "scribe.snap.v1";
const NS = "http://www.w3.org/2000/svg";
// Marker glyphs: square endpoint, triangle midpoint, circle centre, X intersection, ...
const GLYPH = {
  master: `<path d="M4 2v9a4 4 0 0 0 8 0V2h-3v9a1 1 0 0 1-2 0V2z" fill="currentColor"/><path d="M4 2h3M9 2h3" stroke="#e23" stroke-width="1.6"/>`,
  grid: `<path d="M2 5.5h12M2 10.5h12M5.5 2v12M10.5 2v12" stroke="currentColor" fill="none"/>`,
  endpoint: `<rect x="4" y="4" width="8" height="8" fill="none" stroke="currentColor" stroke-width="1.6"/>`,
  midpoint: `<path d="M8 3.5l5 9H3z" fill="none" stroke="currentColor" stroke-width="1.6"/>`,
  centre: `<circle cx="8" cy="8" r="4.5" fill="none" stroke="currentColor" stroke-width="1.6"/>`,
  intersection: `<path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" stroke-width="1.8"/>`,
  quadrant: `<circle cx="8" cy="8" r="5" fill="none" stroke="currentColor"/><path d="M8 1v3M8 12v3M1 8h3M12 8h3" stroke="currentColor"/>`,
  tangent: `<circle cx="6" cy="9" r="4" fill="none" stroke="currentColor"/><path d="M2 5L14 2" stroke="currentColor"/>`,
  perpendicular: `<path d="M3 13V3M3 13h10" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M3 10h3v3" fill="none" stroke="currentColor"/>`,
  parallel: `<path d="M5 13L9 3M9 13L13 3" stroke="currentColor" stroke-width="1.5"/>`,
  extension: `<path d="M2 12h6" stroke="currentColor" stroke-width="1.6"/><path d="M9 12h5" stroke="currentColor" stroke-dasharray="1.5 1.5"/>`,
  nearest: `<path d="M2 13L14 3" stroke="currentColor"/><path d="M7 8l3 1" stroke="currentColor" stroke-width="2.2"/>`,
  angle: `<path d="M2 13h12M2 13L12 4" fill="none" stroke="currentColor"/><path d="M8 13a6 6 0 0 0-1.7-4.2" fill="none" stroke="currentColor"/>`,
  object: `<rect x="2.5" y="2.5" width="11" height="11" fill="none" stroke="currentColor" stroke-dasharray="2 1.5"/><circle cx="8" cy="8" r="1.4" fill="currentColor"/>`,
  pins: `<path d="M8 14.5C8 14.5 3.5 9.5 3.5 6.5a4.5 4.5 0 0 1 9 0c0 3-4.5 8-4.5 8z" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="8" cy="6.5" r="1.6" fill="currentColor"/>`,
};

export function loadSnapSettings() {
  const cfg = structuredClone(SNAP_DEFAULTS);
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved && typeof saved === "object") {
      if (typeof saved.master === "boolean") cfg.master = saved.master;
      if (Number.isFinite(saved.grid) && saved.grid >= 0) cfg.grid = saved.grid;
      if (typeof saved.showGrid === "boolean") cfg.showGrid = saved.showGrid;
      if (Number.isFinite(saved.angleStep) && saved.angleStep > 0) cfg.angleStep = saved.angleStep;
      for (const [k] of SNAP_TYPES) if (typeof saved.on?.[k] === "boolean") cfg.on[k] = saved.on[k];
    }
  } catch { /* defaults */ }
  return cfg;
}
function save(cfg) { try { localStorage.setItem(KEY, JSON.stringify(cfg)); } catch { /* private mode */ } }

function icon(name) {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = GLYPH[name] || "";
  return svg;
}

export function snapStrip(host, { onChange }) {
  const cfg = loadSnapSettings();
  const buttons = new Map();
  const changed = () => { save(cfg); paint(); onChange?.(cfg); };
  const master = document.createElement("button");
  master.type = "button";
  master.className = "snap-master";
  master.title = "Snap on/off (hold Alt to bypass)";
  master.setAttribute("aria-label", "Snap on/off");
  master.append(icon("master"));
  master.addEventListener("click", () => { cfg.master = !cfg.master; changed(); });
  host.append(master);
  for (const [key, label] of SNAP_TYPES) {
    const b = document.createElement("button");
    b.type = "button";
    b.title = key === "grid" || key === "angle" ? `Snap: ${label} (right-click for options)` : `Snap: ${label}`;
    b.setAttribute("aria-label", `Snap: ${label}`);
    b.append(icon(key));
    b.addEventListener("click", () => { cfg.on[key] = !cfg.on[key]; changed(); });
    if (key === "grid" || key === "angle") b.addEventListener("contextmenu", ev => { ev.preventDefault(); popover(b, key); });
    buttons.set(key, b);
    host.append(b);
  }
  // A caret lists every snap type, for windows too narrow to show the whole row.
  const more = document.createElement("button");
  more.type = "button";
  more.className = "snap-more";
  more.title = "All snap types";
  more.setAttribute("aria-label", "All snap types");
  more.textContent = "▾";
  more.addEventListener("click", () => popover(more, "all"));
  host.append(more);
  let pop = null;
  function closePop() { pop?.remove(); pop = null; }
  function popover(anchor, key) {
    closePop();
    pop = document.createElement("div");
    pop.className = "snap-pop";
    if (key === "grid") {
      const row = document.createElement("label");
      row.textContent = "Grid";
      const sel = document.createElement("select");
      for (const v of ["Off", "1", "2", "4", "8", "16", "32", "Custom"]) sel.add(new Option(v, v));
      const known = ["0", "1", "2", "4", "8", "16", "32"];
      sel.value = !cfg.on.grid || !cfg.grid ? "Off" : known.includes(String(cfg.grid)) ? String(cfg.grid) : "Custom";
      row.append(sel);
      const custom = document.createElement("label");
      custom.textContent = "Custom";
      const num = document.createElement("input");
      num.type = "number"; num.min = "0.5"; num.step = "0.5"; num.value = cfg.grid || 8;
      custom.append(num);
      custom.hidden = sel.value !== "Custom";
      const show = document.createElement("label");
      const cb = document.createElement("input");
      cb.type = "checkbox"; cb.checked = !!cfg.showGrid;
      show.append(cb, " Show grid");
      sel.onchange = () => {
        custom.hidden = sel.value !== "Custom";
        if (sel.value === "Off") cfg.on.grid = false;
        else { cfg.on.grid = true; cfg.grid = sel.value === "Custom" ? Number(num.value) || 8 : Number(sel.value); }
        changed();
      };
      num.onchange = () => { cfg.grid = Math.max(0.5, Number(num.value) || 8); cfg.on.grid = true; changed(); };
      cb.onchange = () => { cfg.showGrid = cb.checked; changed(); };
      pop.append(row, custom, show);
    } else if (key === "all") {
      const all = document.createElement("div");
      all.className = "snap-all";
      const on = document.createElement("button"); on.type = "button"; on.textContent = "All on";
      const off = document.createElement("button"); off.type = "button"; off.textContent = "All off";
      on.onclick = () => { for (const [k] of SNAP_TYPES) cfg.on[k] = true; cfg.master = true; changed(); popover(anchor, "all"); };
      off.onclick = () => { for (const [k] of SNAP_TYPES) cfg.on[k] = false; changed(); popover(anchor, "all"); };
      all.append(on, off);
      pop.append(all);
      for (const [k, label] of SNAP_TYPES) {
        const row = document.createElement("label");
        const cb = document.createElement("input");
        cb.type = "checkbox"; cb.checked = !!cfg.on[k];
        cb.onchange = () => { cfg.on[k] = cb.checked; changed(); };
        row.append(icon(k), cb, ` ${label}`);
        pop.append(row);
      }
    } else {
      const row = document.createElement("label");
      row.textContent = "Angle step";
      const sel = document.createElement("select");
      for (const v of [5, 10, 15, 22.5, 30, 45, 90]) sel.add(new Option(`${v}°`, String(v)));
      sel.value = String(cfg.angleStep);
      sel.onchange = () => { cfg.angleStep = Number(sel.value); changed(); };
      row.append(sel);
      pop.append(row);
    }
    document.body.append(pop);
    const r = anchor.getBoundingClientRect();
    pop.style.left = `${Math.max(4, r.right - pop.offsetWidth)}px`;
    pop.style.top = `${r.top - pop.offsetHeight - 6}px`;
    setTimeout(() => document.addEventListener("pointerdown", ev => { if (!pop?.contains(ev.target)) closePop(); }, { once: true, capture: true }), 0);
  }
  function paint() {
    master.setAttribute("aria-pressed", String(cfg.master));
    for (const [key, b] of buttons) b.setAttribute("aria-pressed", String(cfg.master && !!cfg.on[key]));
  }
  paint();
  return { cfg };
}
