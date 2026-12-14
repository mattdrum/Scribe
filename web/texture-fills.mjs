import catalog from "./picker-catalog.json" with { type: "json" };
import { newDrawingDoc, pageSize } from "./model.js";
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
export function pfxFor(slot, { ox = 0, oy = 0, angleDeg = 0, scalePct = 100 } = {}) {
  const x = Math.round(ox), y = Math.round(oy);
  const angle = Math.round(angleDeg * 1024 / 360) % 1024;
  const scale = Math.max(1, Math.round(scalePct * 256 / 100));
  let flags = 0;
  const fields = [];
  if (x || y) { flags |= 1; fields.push(x, y); }
  if (angle) { flags |= 2; fields.push(angle); }
  if (scale !== 256) { flags |= 4; fields.push(scale); }
  return flags ? ["PFX", slot, flags | 16, ...fields] : null;
}

// slot is the zero-based paint definition/PFX slot. FILL takes slot + 1.
// Hatch fg/bg and gradient stroke/fill are already FILL/STROKE paint references.
// Angled hatches take angle in wire units. angleDeg controls PFX independently.
export function texturePlan(doc, spec) {
  const plan = planPaints(doc);
  let paint;
  switch (spec.kind) {
    case "texture":
      paint = plan.texture(spec.preset, spec.opts);
      break;
    case "hatch":
      paint = plan.hatch(spec.style, spec.spacing ?? 6, spec.width ?? 2,
        spec.fg ?? spec.stroke ?? 1, spec.bg ?? spec.fill ?? 2, spec.angle ?? 128);
      break;
    case "linear":
    case "radial":
    case "conic": {
      const { w, h } = pageSize(doc ?? {});
      const cx = Math.round(w / 2), cy = Math.round(h / 2);
      const stops = spec.stops ?? [[0, spec.stroke ?? 1], [255, spec.fill ?? 2]];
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
