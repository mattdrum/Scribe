import catalog from "./picker-catalog.json" with { type: "json" };
import { newDrawingDoc } from "./model.js";
import { recentStore, specKey } from "./picker-store.mjs";

const groupOrder = ["General", "Drafting and engineering", "Electrical and RF", "Waveforms",
  "Maps and boundaries", "Weather", "Decorative", "Hand-drawn", "Fun"];
const kinds = new Map(catalog.lineKinds.map(entry => [entry.id, entry]));
const distances = new Set(["PS", "PP", "GAP", "WD", "DS"]);
const firstCustom = 16320;
const markerFields = ["start_size", "end_size", "start_offset", "end_offset", "inset"];

export const groups = () => [...groupOrder];
export const kindsOf = group => catalog.lineKinds.filter(k => k.group === group || k.also_in.includes(group));
export const controlsOf = kind => kinds.get(kind)?.controls;
export const sliderToWire = value => Math.round(value * 2);
export const wireToSlider = value => value / 2;

// specs, defaultsOf and SSTYLE params all use wire units. The catalogue retains display units.
export function defaultsOf(kind) {
  return Object.fromEntries((kinds.get(kind)?.params || []).map(({ code, default: value }) =>
    [code, distances.has(code) ? sliderToWire(value) : value]));
}

// Display the renderer's automatic marker size in grid units. Only manual sizes go on the wire.
export function defaultMarkerSize(spec, width) {
  const defaults = defaultsOf(spec.kind);
  const param = kinds.get(spec.kind)?.ds_marker ? "DS" : "PS" in defaults ? "PS" : "GAP";
  const wire = spec.params?.[param] ?? defaults[param];
  return Math.min(63.5, Math.max(2 * width, wire == null ? 4 * width : wireToSlider(wire)));
}

function rowFor(spec) {
  const kind = spec?.kind ?? 0;
  const row = kind ? { kind } : {};
  const defaults = defaultsOf(kind);
  const params = Object.entries(spec?.params || {}).filter(([key, value]) =>
    value != null && value !== defaults[key] && !(key === "CM" && !value));
  if (params.length) row.params = Object.fromEntries(params);

  const markers = spec?.markers || {};
  const record = { start_type: markers.start_type ?? 0, end_type: markers.end_type ?? 0, mflags: (markers.mflags ?? 0) & 96 };
  markerFields.forEach((key, bit) => {
    if (markers[key] == null) return;
    record.mflags |= 1 << bit;
    record[key] = markers[key];
  });
  if (record.start_type || record.end_type || record.mflags) row.markers = record;
  return row;
}

function styleRows(headerOps) {
  const rows = new Map();
  for (const [op, id, row] of headerOps || []) {
    if (op === "SSTYLE" && id >= 1 && id <= 63) rows.set(id, row);
  }
  return rows;
}

export function lineStylePlan(doc, spec) {
  const row = rowFor(spec);
  if (!row.params && !row.markers) return { ops: [], sel: row.kind ?? null };
  const rows = styleRows(doc?.canvas?.ops);
  const key = specKey(row);
  for (const [id, existing] of rows) {
    if (specKey(existing) === key) return { ops: [], sel: firstCustom + id - 1 };
  }
  for (let id = 1; id <= 63; id++) {
    if (!rows.has(id)) return { ops: [["SSTYLE", id, row]], sel: firstCustom + id - 1 };
  }
  throw Error("No free line-style row left in this card.");
}

export function lineStyleRow(operand) {
  return operand >= firstCustom && operand < firstCustom + 63 ? operand - firstCustom + 1 : null;
}

export function specFromOps(headerOps, lstyleOperand) {
  if (lstyleOperand == null || lstyleOperand < firstCustom) return { kind: lstyleOperand ?? 0 };
  const row = styleRows(headerOps).get(lineStyleRow(lstyleOperand));
  if (!row) return null;
  const spec = { kind: row.kind ?? 0 };
  if (row.params) spec.params = structuredClone(row.params);
  if (row.markers) {
    const { mflags, ...markers } = row.markers;
    if (mflags & 96) markers.mflags = mflags & 96;
    spec.markers = markers;
  }
  return spec;
}

export const { read: recentLines, push: pushRecentLine } =
  recentStore("scribe.picker.recent.line.v1", ({ kind, params }) => specKey(rowFor({ kind, params })));

export function previewDoc(spec, w = 96, h = 24) {
  const doc = newDrawingDoc(w, h);
  const { ops, sel } = lineStylePlan(doc, spec);
  doc.canvas.ops = ops;
  doc.canvas.npal = ops.length;
  const y = Math.floor(h / 2), pad = Math.min(6, Math.floor(w / 4));
  const drawing = doc.chunks[0].ops;
  drawing.push(["STROKE", 1], ["WIDTH", spec?.width ?? 2]);
  if (sel != null) drawing.push(["LSTYLE", sel]);
  drawing.push(["MOVE", [pad, y]], ["LINE", [w - pad, y]]);
  return doc;
}
