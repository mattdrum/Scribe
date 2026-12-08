// Coordinate readout formatting and unit-aware length parsing. Pure functions.
import { fmtDeg, latLonToGrid } from "./map-tools.mjs";

export const UNIT_KM = { u: null, km: 1, mi: 1.609344, nm: 1.852 };
const r1 = v => Math.round(v * 10) / 10;
const r0 = v => Math.round(v);

// Page-space angle in degrees, 0° = east, counter-clockwise positive (screen y grows down).
export function angleDeg(dx, dy) {
  let a = Math.atan2(-dy, dx) * 180 / Math.PI;
  if (a < 0) a += 360;
  return a === 0 ? 0 : a;
}

// Kilometres per canvas unit along x and y inside a MAPVIEW op (equirectangular).
export function kmPerUnit(map) {
  if (!map) return null;
  const w = map[2], h = map[3];
  const la0 = map[4] / 1e5, lo0 = map[5] / 1e5, la1 = map[6] / 1e5, lo1 = map[7] / 1e5;
  if (!w || !h) return null;
  const midLat = (la0 + la1) / 2 * Math.PI / 180;
  const ky = Math.abs(la0 - la1) / h * 111.195;
  const kx = Math.abs(lo1 - lo0) / w * 111.195 * Math.cos(midLat);
  return { kx, ky };
}

export function groundDistance(km, unit = "km") {
  const k = UNIT_KM[unit] || 1;
  const v = km / k;
  return `${v < 10 ? r1(v) : r0(v)} ${unit}`;
}

// Parse "12", "12km", "5 mi", "3nm", "120u". Returns { value, unit } or null.
export function parseLength(text) {
  const m = String(text ?? "").trim().match(/^(-?\d+(?:\.\d+)?)\s*(u|km|mi|nm)?$/i);
  if (!m) return null;
  return { value: Number(m[1]), unit: (m[2] || "u").toLowerCase() };
}

// Convert a typed length to integer canvas units. On a map, km/mi/nm use the map scale
// along the given axis. Returns null when the unit needs a map and none is under the cursor.
export function lengthToUnits(parsed, { km, axis = "x" } = {}) {
  if (!parsed) return null;
  if (parsed.unit === "u") return r0(parsed.value);
  if (!km) return null;
  const per = axis === "y" ? km.ky : km.kx;
  if (!(per > 0)) return null;
  return r0(parsed.value * UNIT_KM[parsed.unit] / per);
}

// Absolute readout: canvas X, Y, plus lat/lon and Maidenhead grid over a map.
export function absoluteText(p, geo = null) {
  let s = `X ${r0(p[0])} · Y ${r0(p[1])}`;
  if (geo) s += ` · ${fmtDeg(geo[0] / 1e5, geo[1] / 1e5)} · ${latLonToGrid(geo[0] / 1e5, geo[1] / 1e5)}`;
  return s;
}

// Relative readout while drawing or dragging.
// mode: "line" | "box" | "circle" | "move" | "rotate"
export function relativeText(mode, a, b, { km = null, unit = "km", angle = null } = {}) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const ground = len => km ? ` (${groundDistance(Math.hypot(len[0] * km.kx, len[1] * km.ky), unit)})` : "";
  if (mode === "rotate") return `∠ ${r1(angle ?? 0)}°`;
  if (mode === "box") {
    const w = Math.abs(dx), h = Math.abs(dy);
    return `W ${r0(w)} × H ${r0(h)}${km ? ` (${groundDistance(w * km.kx, unit)} × ${groundDistance(h * km.ky, unit)})` : ""}`;
  }
  const len = Math.hypot(dx, dy);
  if (mode === "circle") return `R ${r0(len)}${ground([[len, 0]])}`;
  const base = `ΔX ${r0(dx)} · ΔY ${r0(dy)} · L ${r0(len)}${ground([dx, dy])}`;
  return `${base} · ∠ ${r1(angleDeg(dx, dy))}°`;
}
