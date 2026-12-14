import catalog from "./picker-catalog.json" with { type: "json" };
import { newDrawingDoc, pageSize, span } from "./model.js";
import { planPaints } from "./document-colors.js";
import { recentStore, specKey } from "./picker-store.mjs";

// Each named group contains items that can be passed directly to texturePlan or previewDoc.
export function textureGroups() {
  const groups = new Map();
  for (const { id, name, category } of catalog.textures) {
    if (!groups.has(category)) groups.set(category, []);
    groups.get(category).push({ kind: "texture", preset: id, name });
  }
  groups.set("Hatch", catalog.hatches.map(({ id, name }) => ({ kind: "hatch", style: id, name })));
  groups.set("Gradients", ["Linear", "Radial", "Conic"].map(name => ({ kind: name.toLowerCase(), name })));
  return Array.from(groups, ([name, items]) => ({ name, items }));
}

// Inputs are offset in grid subdivisions, clockwise degrees and uniform scale percent.
// sy inherits sx. Object anchoring keeps an active transform attached to the shape.
export function pfxFor(slot, { ox = 0, oy = 0, angleDeg = 0, scalePct = 100, scaleYPct = scalePct } = {}) {
  const x = Math.round(ox), y = Math.round(oy);
  const angle = Math.round(angleDeg * 1024 / 360) % 1024;
  const scale = Math.max(1, Math.round(scalePct * 256 / 100));
  let flags = 0;
  const fields = [];
  if (x || y) { flags |= 1; fields.push(x, y); }
  if (angle) { flags |= 2; fields.push(angle); }
  if (scale !== 256) { flags |= 4; fields.push(scale); }
  const sy = Math.max(1, Math.round(scaleYPct * 256 / 100));
  if (scale !== sy) { flags |= 8; fields.push(sy); }
  return flags ? ["PFX", slot, flags | 16, ...fields] : null;
}

export function transformFromPfx(op) {
  if (!op) return {};
  const flags = op[2], transform = {};
  let i = 3;
  if (flags & 1) { transform.ox = op[i++]; transform.oy = op[i++]; }
  if (flags & 2) transform.angleDeg = (op[i++] & 1023) * 360 / 1024;
  if (flags & 4) transform.scalePct = op[i++] * 100 / 256;
  if (flags & 8) transform.scaleYPct = op[i] * 100 / 256;
  return transform;
}

// Store custom colours by value so Recent and the miniature card can use them in any document.
export function pickerColour(slots, paint, fallback) {
  const p = slots.get(paint - 1);
  if (p?.kind === "standard") return paint;
  if (p?.kind === "COLOR" || p?.kind === "COLORA") return [p.r, p.g, p.b, p.a];
  return catalog.textures.find(t => t.id === p?.preset)?.avg_rgba ?? fallback;
}

export function pickerSpec(slots, paint) {
  const p = slots.get(paint - 1);
  if (!p) return null;
  if (p.kind === "TEXTURE") return { kind: "texture", preset: p.preset, opts: p.opts };
  if (p.kind === "HATCH") return {
    kind: "hatch", style: p.style, spacing: p.spacing, width: p.width, angle: p.angle,
    fg: pickerColour(slots, p.fg, p.fg), bg: pickerColour(slots, p.bg, p.bg),
  };
  const kind = { LINGRAD: "linear", RADGRAD: "radial", CONIC: "conic" }[p.kind];
  if (!kind) return null;
  const geometry = kind === "linear" ? { x1: p.x1, y1: p.y1, x2: p.x2, y2: p.y2 }
    : kind === "radial" ? { cx: p.cx, cy: p.cy, r: p.r } : { cx: p.cx, cy: p.cy, start: p.start };
  return { kind, geometry, stops: p.stops.map(([at, ref]) => [at, pickerColour(slots, ref, ref)]) };
}

// Replace the fill and its transform at this group depth. Nested objects keep their own paint.
export function writeGroupFill(list, a, b, style, paint, pfx, transformOnly) {
  const slots = new Set([paint - 1]);
  let hasFill = false;
  const effects = [];
  let at = a + 1;
  while (["TRANSLATE", "ROTATE", "SCALE", "MATRIX", "OBJ"].includes(list[at]?.[0])) at++;
  for (let i = at; i < b - 1; i++) {
    const op = list[i];
    if (op[0] === "PUSH") i = span(list, i)[1] - 1;
    else if (op[0] === "PFX") effects.push(i);
    else if (op[0] === "FILL" && !transformOnly) {
      if (op[1] !== style.STROKE) slots.add(op[1] - 1);
      op[1] = paint;
      hasFill = true;
    }
  }
  if (!transformOnly && style.FILL !== style.STROKE) slots.add(style.FILL - 1);
  for (const i of effects.reverse()) if (slots.has(list[i][1])) list.splice(i, 1);
  if (pfx) list.splice(at, 0, pfx.slice());
  if (!hasFill && !transformOnly) list.splice(at, 0, ["FILL", paint]);
}

// slot is the zero-based paint definition/PFX slot. FILL takes slot + 1.
// Hatch and gradient colours may be paint references or portable RGBA arrays.
// Angled hatches take angle in wire units. angleDeg controls PFX independently.
export function texturePlan(doc, spec) {
  const plan = planPaints(doc);
  const ref = colour => Array.isArray(colour) ? plan.solid(...colour) : colour;
  let paint;
  switch (spec.kind) {
    case "texture":
      paint = plan.texture(spec.preset, spec.opts);
      break;
    case "hatch":
      paint = plan.hatch(spec.style, spec.spacing ?? 6, spec.width ?? 2,
        ref(spec.fg ?? spec.stroke ?? 1), ref(spec.bg ?? spec.fill ?? 2), spec.angle ?? 128);
      break;
    case "linear":
    case "radial":
    case "conic": {
      const { w, h } = pageSize(doc ?? {});
      const cx = Math.round(w / 2), cy = Math.round(h / 2);
      const stops = (spec.stops ?? [[0, spec.stroke ?? 1], [255, spec.fill ?? 2]])
        .map(([offset, colour]) => [offset, ref(colour)]);
      if (spec.kind === "conic") {
        paint = plan.conic(spec.geometry ?? { cx, cy }, stops);
      } else if (spec.kind === "radial") {
        paint = plan.gradient("RADGRAD", spec.geometry ?? { cx, cy, r: Math.max(1, Math.round(Math.min(w, h) / 2)) }, stops);
      } else {
        paint = plan.gradient("LINGRAD", spec.geometry ?? { x1: 0, y1: cy, x2: w, y2: cy }, stops);
      }
      break;
    }
    default: throw Error(`Unknown fill kind: ${spec.kind}`);
  }
  const slot = paint - 1;
  return { ops: plan.ops(), slot, pfx: pfxFor(slot, spec) };
}

export const { read: recentTextures, push: pushRecentTexture } =
  recentStore("scribe.picker.recent.texture.v1", spec => specKey(texturePlan(null, spec)));

export function previewDoc(spec, w = 64, h = 40) {
  const doc = newDrawingDoc(w, h);
  const { ops, slot, pfx } = texturePlan(doc, spec);
  doc.canvas.ops = ops;
  doc.canvas.npal = ops.length;
  const drawing = doc.chunks[0].ops;
  drawing.push(["STROKE", 0], ["FILL", slot + 1]);
  if (pfx) drawing.push(pfx);
  drawing.push(["RECT", [0, 0], w, h]);
  return doc;
}

// The PFX a transform edit writes: the edited transform, or a scoped reset (flags 0) when the edit
// returns to identity but an earlier PFX gives this object a transform.
export function editedTransformPfx(paint, pfx, key, value, inherited) {
  const transform = transformFromPfx(pfx);
  if (key === "scalePct") delete transform.scaleYPct;
  return pfxFor(paint - 1, { ...transform, [key]: value }) ?? (inherited ? ["PFX", paint - 1, 0] : null);
}
