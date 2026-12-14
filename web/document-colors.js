import catalog from "./picker-catalog.json" with { type: "json" };
import { specKey } from "./picker-store.mjs";

// Palette helpers for the colour pop-up. Slots 0–15 are the standard V1
// palette; 16–27 are theme role slots on compiled templates; 28–47 are
// template shades and gradients; sender-defined colours start at 48.
export const STANDARD_RGB = [
  [0, 0, 0], [255, 255, 255], [128, 128, 128], [192, 192, 192],
  [255, 0, 0], [128, 0, 0], [255, 255, 0], [128, 128, 0],
  [0, 255, 0], [0, 128, 0], [0, 255, 255], [0, 128, 128],
  [0, 0, 255], [0, 0, 128], [255, 0, 255], [128, 0, 128],
];
export const ROLE_SLOT_FIRST = 16, ROLE_SLOT_LAST = 27, EXTRA_SLOT_FIRST = 48;

export function cssOf(r, g, b, a = 255) {
  const hex = n => n.toString(16).padStart(2, "0");
  if (a >= 255) return `#${hex(r)}${hex(g)}${hex(b)}`;
  return `rgba(${r}, ${g}, ${b}, ${(a / 255).toFixed(3)})`;
}

export function parseHex(text) {
  const s = String(text || "").trim().replace(/^#/, "");
  if (![3, 4, 6, 8].includes(s.length) || /[^0-9a-f]/i.test(s)) return null;
  const expand = s.length <= 4 ? [...s].map(c => c + c).join("") : s;
  const n = i => parseInt(expand.slice(i, i + 2), 16);
  return { r: n(0), g: n(2), b: n(4), a: expand.length === 8 ? n(6) : 255 };
}

export function isTemplateCard(doc) {
  return (doc?.chunks || []).some(c => c.type === "T" || (c.type === "x" && c.ext_id === 67));
}

function walkOps(doc, fn) {
  const walk = ops => {
    for (const op of ops || []) {
      if (!Array.isArray(op) || typeof op[0] !== "string") continue;
      fn(op);
      for (const arg of op.slice(1)) {
        if (Array.isArray(arg) && Array.isArray(arg[0]) && typeof arg[0][0] === "string") walk(arg);
      }
    }
  };
  walk(doc?.canvas?.ops);
  for (const chunk of doc?.chunks || []) walk(chunk.ops);
}

function collectSlots(doc, definitions) {
  const map = new Map();
  const headerOps = definitions && new Set(doc?.canvas?.ops ?? doc?.chunks?.find(c => c.type === "H")?.ops);
  STANDARD_RGB.forEach(([r, g, b], slot) => {
    map.set(slot, { kind: "standard", slot, r, g, b, a: 255, css: cssOf(r, g, b) });
  });
  walkOps(doc, op => {
    const [n] = op;
    if (n === "COLOR") map.set(op[1], { kind: "COLOR", slot: op[1], r: op[2], g: op[3], b: op[4], a: 255, css: cssOf(op[2], op[3], op[4]) });
    else if (n === "COLORA") map.set(op[1], { kind: "COLORA", slot: op[1], r: op[2], g: op[3], b: op[4], a: op[5], css: cssOf(op[2], op[3], op[4], op[5]) });
    else if (n === "LINGRAD") map.set(op[1], { kind: "LINGRAD", slot: op[1], x1: op[2], y1: op[3], x2: op[4], y2: op[5], stops: op[6] });
    else if (n === "RADGRAD") map.set(op[1], { kind: "RADGRAD", slot: op[1], cx: op[2], cy: op[3], r: op[4], stops: op[5] });
    else if (n === "CONIC") map.set(op[1], { kind: n, slot: op[1], cx: op[2], cy: op[3], start: op[4], stops: op[5] });
    else if (n === "TEXTURE") {
      const texture = catalog.textures.find(t => t.id === op[2]);
      const css = texture ? cssOf(...texture.avg_rgba) : "#888";
      map.set(op[1], { kind: n, slot: op[1], preset: op[2], opts: op[3], name: texture?.name, css });
    } else if (n === "HATCH") {
      const [, slot, style, spacing, width, fg, bg, angle] = op;
      map.set(slot, { kind: n, slot, style, spacing, width, fg, bg, angle });
    } else if (n === "PATTERN") map.set(op[1], { kind: n, slot: op[1] });
    else return;
    // A picker may apply before any drawing op. Only an unshadowed header
    // definition can be reused independently of the object's position.
    if (definitions) {
      const fields = [n, ...op.slice(2)];
      if (headerOps.has(op)) definitions.set(op[1], fields);
      else if (definitions.has(op[1]) && specKey(definitions.get(op[1])) !== specKey(fields)) definitions.delete(op[1]);
    }
  });
  return map;
}

export function definedSlots(doc) {
  return collectSlots(doc);
}

export function matchSolid(slots, r, g, b, a) {
  let found = null;
  for (const [slot, p] of slots) {
    if (p.r === r && p.g === g && p.b === b && (p.a ?? 255) === a && (p.kind === "standard" || p.kind === "COLOR" || p.kind === "COLORA")) {
      if (found == null || slot < found) found = slot;
    }
  }
  return found;
}

export function gradientAngle(entry) {
  if (entry.kind === "CONIC") return (90 + (entry.start & 1023) * 360 / 1024) % 360;
  if (entry.kind === "RADGRAD") return 90;
  return (Math.atan2(entry.x2 - entry.x1, entry.y1 - entry.y2) * 180 / Math.PI + 360) % 360;
}

export function gradientGeometry(kind, angle, { x = 0, y = 0, w, h }) {
  const mx = x + w / 2, my = y + h / 2;
  const cx = Math.round(mx), cy = Math.round(my);
  if (kind === "RADGRAD") return { cx, cy, r: Math.max(4, Math.round(Math.min(w, h) / 2)) };
  if (kind === "CONIC") return { cx, cy, start: Math.round((angle - 90) * 1024 / 360) & 1023 };
  const radians = (angle - 90) * Math.PI / 180;
  const dx = Math.cos(radians), dy = Math.sin(radians);
  const half = (Math.abs(dx) * w + Math.abs(dy) * h) / 2;
  return { x1: Math.round(mx - half * dx), y1: Math.round(my - half * dy),
    x2: Math.round(mx + half * dx), y2: Math.round(my + half * dy) };
}

// Picker stops carry RGBA. Texture presets can pass wire [offset, paint] pairs.
function gradientStops(stops) {
  return stops.map((s, i) => {
    if (!s.none) return s;
    const other = i === 0 ? stops.at(-1) : stops[0];
    const { r, g, b } = other.none ? stops[0] : other;
    return { ...s, r, g, b, a: 0 };
  });
}

export function gradientCss(entry, slots) {
  const stops = gradientStops(entry.stops || []).map(s => {
    const [offset, css] = Array.isArray(s) ? [s[0], slots.get(s[1] - 1)?.css || "#888"]
      : [s.offset, cssOf(s.r, s.g, s.b, s.a)];
    return `${css} ${offset * 100 / 255}%`;
  }).join(", ");
  if (entry.kind === "RADGRAD") return `radial-gradient(circle, ${stops})`;
  if (entry.kind === "CONIC") return `conic-gradient(from ${gradientAngle(entry)}deg, ${stops})`;
  return `linear-gradient(${gradientAngle(entry)}deg, ${stops})`;
}

export function documentSolids(doc, slots = definedSlots(doc)) {
  const byRgba = new Map();
  for (const [slot, p] of slots) {
    if (p.kind !== "COLOR" && p.kind !== "COLORA") continue;
    const key = `${p.r},${p.g},${p.b},${p.a}`;
    const prev = byRgba.get(key);
    if (!prev || slot < prev.slot) byRgba.set(key, p);
  }
  return [...byRgba.values()].sort((a, b) => a.slot - b.slot);
}

export function resolvePaint(doc, n, slots) {
  if (!n) return { none: true, css: "", title: "None" };
  slots ??= definedSlots(doc);
  const p = slots.get(n - 1);
  if (!p) return { none: false, css: "#888", title: `Slot ${n - 1}` };
  if (p.kind === "TEXTURE") return {
    none: false, css: p.css, title: `${p.name ?? "Texture"} · slot ${p.slot}`,
    texture: { kind: "texture", preset: p.preset, opts: p.opts },
  };
  const gradient = { LINGRAD: "Linear", RADGRAD: "Radial", CONIC: "Conic" }[p.kind];
  if (gradient) return { none: false, css: gradientCss(p, slots), title: `${gradient} gradient · slot ${p.slot}`, gradient: true };
  if (p.kind === "HATCH" || p.kind === "PATTERN") return { none: false, css: "#888", title: `${p.kind} · slot ${p.slot}`, patterned: true };
  const hex = cssOf(p.r, p.g, p.b, 255);
  const name = p.kind === "standard" ? hex : `${hex}${p.a < 255 ? ` / ${p.a}` : ""} · slot ${p.slot}`;
  return { none: false, css: p.css, title: p.kind === "standard" ? undefined : name, hex, a: p.a, slot: p.slot };
}

function nextExtra(used) {
  for (let slot = EXTRA_SLOT_FIRST; slot < 1024; slot++) if (!used.has(slot)) return slot;
  throw Error("No free palette slot left in this card.");
}

// All paint constructors return FILL/STROKE references (slot + 1).
export function planPaints(doc) {
  const definitions = new Map();
  const slots = collectSlots(doc, definitions);
  const used = new Set(slots.keys());
  const reusable = new Map([...slots].filter(([slot, p]) => p.kind === "standard" || definitions.has(slot)));
  const ops = [];
  const solid = (r, g, b, a = 255) => {
    const hit = matchSolid(reusable, r, g, b, a);
    if (hit != null) return hit + 1;
    const slot = nextExtra(used);
    used.add(slot);
    const op = a < 255 ? ["COLORA", slot, r, g, b, a] : ["COLOR", slot, r, g, b];
    ops.push(op);
    reusable.set(slot, { kind: op[0], slot, r, g, b, a });
    return slot + 1;
  };
  const define = definition => {
    const key = specKey(definition);
    for (const [slot, existing] of definitions) {
      if (existing[0] === definition[0] && specKey(existing) === key) return slot + 1;
    }
    const slot = nextExtra(used);
    used.add(slot);
    definitions.set(slot, definition);
    ops.push([definition[0], slot, ...definition.slice(1)]);
    return slot + 1;
  };
  const paintStops = stops => gradientStops(stops).map(s => Array.isArray(s) ? s : [s.offset, solid(s.r, s.g, s.b, s.a)]);
  const gradient = (kind, geometry, stops) => {
    const painted = paintStops(stops);
    if (kind === "CONIC") return define([kind, geometry.cx, geometry.cy, geometry.start ?? 0, painted]);
    const fields = kind === "RADGRAD"
      ? ["RADGRAD", geometry.cx, geometry.cy, geometry.r, painted]
      : ["LINGRAD", geometry.x1, geometry.y1, geometry.x2, geometry.y2, painted];
    return define(fields);
  };
  const conic = (geometry, stops) => gradient("CONIC", geometry, stops);
  const texture = (preset, opts = {}) => define(["TEXTURE", preset, opts]);
  const hatch = (style, spacing, width, fg, bg, angle = 0) =>
    define(["HATCH", style, spacing, width, fg, bg, ...([7, 8].includes(style) ? [angle] : [])]);
  return { solid, gradient, conic, texture, hatch, ops: () => ops };
}

export const nextFreeSlot = doc => nextExtra(new Set(definedSlots(doc).keys()));
