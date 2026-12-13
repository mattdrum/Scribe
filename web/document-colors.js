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

export function definedSlots(doc) {
  const map = new Map();
  STANDARD_RGB.forEach(([r, g, b], slot) => {
    map.set(slot, { kind: "standard", slot, r, g, b, a: 255, css: cssOf(r, g, b) });
  });
  walkOps(doc, op => {
    const [n] = op;
    if (n === "COLOR") map.set(op[1], { kind: "COLOR", slot: op[1], r: op[2], g: op[3], b: op[4], a: 255, css: cssOf(op[2], op[3], op[4]) });
    else if (n === "COLORA") map.set(op[1], { kind: "COLORA", slot: op[1], r: op[2], g: op[3], b: op[4], a: op[5], css: cssOf(op[2], op[3], op[4], op[5]) });
    else if (n === "LINGRAD") map.set(op[1], { kind: "LINGRAD", slot: op[1], x1: op[2], y1: op[3], x2: op[4], y2: op[5], stops: op[6] });
    else if (n === "RADGRAD") map.set(op[1], { kind: "RADGRAD", slot: op[1], cx: op[2], cy: op[3], r: op[4], stops: op[5] });
    else if (n === "HATCH" || n === "PATTERN") map.set(op[1], { kind: n, slot: op[1] });
  });
  return map;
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

export function gradientCss(entry, slots) {
  const stops = (entry.stops || []).map(([off, paint]) => {
    const p = slots.get(paint - 1);
    return `${p?.css || "#888"} ${Math.round((off / 255) * 100)}%`;
  }).join(", ");
  if (entry.kind === "RADGRAD") return `radial-gradient(circle, ${stops})`;
  const ang = Math.atan2(entry.x2 - entry.x1, -(entry.y2 - entry.y1)) * (180 / Math.PI);
  return `linear-gradient(${ang}deg, ${stops})`;
}

export function documentSolids(doc) {
  const slots = definedSlots(doc);
  const byRgba = new Map();
  for (const [slot, p] of slots) {
    if (p.kind !== "COLOR" && p.kind !== "COLORA") continue;
    const key = `${p.r},${p.g},${p.b},${p.a}`;
    const prev = byRgba.get(key);
    if (!prev || slot < prev.slot) byRgba.set(key, p);
  }
  return [...byRgba.values()].sort((a, b) => a.slot - b.slot);
}

export function documentGradients(doc) {
  return [...definedSlots(doc).values()].filter(p => p.kind === "LINGRAD" || p.kind === "RADGRAD").sort((a, b) => a.slot - b.slot);
}

export function resolvePaint(doc, n) {
  if (!n) return { none: true, css: "", title: "None" };
  const slots = definedSlots(doc);
  const p = slots.get(n - 1);
  if (!p) return { none: false, css: "#888", title: `Slot ${n - 1}` };
  if (p.kind === "LINGRAD" || p.kind === "RADGRAD") {
    return { none: false, css: gradientCss(p, slots), title: `${p.kind === "LINGRAD" ? "Linear" : "Radial"} gradient · slot ${p.slot}`, gradient: true };
  }
  if (p.kind === "HATCH" || p.kind === "PATTERN") return { none: false, css: "#888", title: `${p.kind} · slot ${p.slot}` };
  const hex = cssOf(p.r, p.g, p.b, 255);
  const name = p.kind === "standard" ? hex : `${hex}${p.a < 255 ? ` / ${p.a}` : ""} · slot ${p.slot}`;
  return { none: false, css: p.css, title: p.kind === "standard" ? undefined : name, hex, a: p.a, slot: p.slot };
}

function nextExtra(used) {
  for (let slot = EXTRA_SLOT_FIRST; slot < 1024; slot++) if (!used.has(slot)) return slot;
  throw Error("No free palette slot left in this card.");
}

// Plan COLOR / COLORA / LINGRAD / RADGRAD ops. Reuses an identical slot
// (including the 16 standard colours). New slots start at 48, never 16–27.
export function planPaints(doc) {
  const slots = definedSlots(doc);
  const used = new Set(slots.keys());
  const ops = [];
  const solid = (r, g, b, a = 255) => {
    const hit = matchSolid(slots, r, g, b, a);
    if (hit != null) return hit + 1;
    const slot = nextExtra(used);
    used.add(slot);
    const op = a < 255 ? ["COLORA", slot, r, g, b, a] : ["COLOR", slot, r, g, b];
    ops.push(op);
    slots.set(slot, { kind: op[0], slot, r, g, b, a, css: cssOf(r, g, b, a) });
    return slot + 1;
  };
  const gradient = (kind, geometry, stops) => {
    const painted = stops.map(s => [s.offset, solid(s.r, s.g, s.b, s.a ?? 255)]);
    const slot = nextExtra(used);
    used.add(slot);
    ops.push(kind === "RADGRAD"
      ? ["RADGRAD", slot, geometry.cx, geometry.cy, geometry.r, painted]
      : ["LINGRAD", slot, geometry.x1, geometry.y1, geometry.x2, geometry.y2, painted]);
    return slot + 1;
  };
  return { solid, gradient, ops: () => ops };
}

export const nextFreeSlot = doc => nextExtra(new Set(definedSlots(doc).keys()));
