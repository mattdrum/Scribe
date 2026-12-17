// Map add-on tools: MWPT, MROUTE, MTRACK, MAREA, GROUNDTRACK, MRINGS, MLINE, MRAY, MGRID, MTEXT,
import { resolve, effectiveMapIndex } from "./model.js";
// MSCALE, MNORTH, MLEGEND, MDECL, MCOORD, MLAYER and the MOPT display options.

export const E5 = 1e5;
const R2D = 180 / Math.PI, D2R = Math.PI / 180;

export const ADDON_OPS = new Set(["MOPT", "MWPT", "MROUTE", "MTRACK", "MAREA", "MRINGS", "MLINE", "MRAY", "MGRID", "MSCALE", "MNORTH", "MLEGEND", "MCOORD", "MTEXT", "MDECL", "MLAYER", "GROUNDTRACK"]);

// Picker entries, grouped as the design says. place: how the add-on is positioned.
export const PICKER = [
  ["Data", [["MWPT", "Waypoint", "now"], ["MROUTE", "Route", "now"], ["MTRACK", "Track", "now"], ["MAREA", "Area", "now"], ["GROUNDTRACK", "Ground track", "now"]]],
  ["Overlays", [["MRINGS", "Range rings", "point"], ["MLINE", "Line", "drag"], ["MRAY", "Bearing ray", "drag"], ["MGRID", "Grid", "now"], ["MTEXT", "Map text", "point"]]],
  ["Furniture", [["MSCALE", "Scale bar", "now"], ["MNORTH", "North arrow", "now"], ["MLEGEND", "Legend", "now"], ["MDECL", "Declination", "now"], ["MCOORD", "Coordinate readout", "point"], ["MLAYER", "Layer switch", "now"]]],
];

export const NAMES = Object.fromEntries(PICKER.flatMap(([, rows]) => rows.map(([op, name]) => [op, name])).concat([["MOPT", "Map options"]]));

export const CORNERS = [[0, "Bottom left"], [1, "Bottom right"], [2, "Top left"], [3, "Top right"]];
export const UNITS = [[0, "km"], [1, "mi"], [2, "nm"]];
export const FORMATS = [[0, "Decimal degrees"], [1, "Degrees, decimal minutes"], [2, "Degrees, minutes, seconds"], [3, "UTM"], [4, "MGRS"], [5, "Maidenhead"]];
export const BASEMAPS = [[0, "None"], [1, "Street tiles"], [2, "Land"]];
export const PROJECTIONS = [[0, "Equirectangular"], [1, "Web Mercator"], [2, "Azimuthal equidistant"]];
export const LAYERS = [[1, "Land"], [2, "Coast"], [3, "Water"], [4, "Roads"], [5, "Contours"], [6, "Hillshade"], [7, "Relief"], [8, "Buildings"], [9, "Places"]];

const merc = la => Math.log(Math.tan(Math.PI / 4 + Math.max(-85.05, Math.min(85.05, la)) * D2R / 2));
const unmerc = m => (2 * Math.atan(Math.exp(m)) - Math.PI / 2) * R2D;
const wrapLon = lo => ((lo + 540) % 360) - 180;

// A MAPVIEW's placement in its parent coordinates: [x, y, w, h, la0, lo0, la1, lo1, proj].
function mvOf(op) {
  return { x: op[1][0], y: op[1][1], w: op[2], h: op[3], la0: op[4] / E5, lo0: op[5] / E5, la1: op[6] / E5, lo1: op[7] / E5, proj: op[8] || 0 };
}

// Lat/lon (degrees) to the MAPVIEW's own coordinates.
export function project(mapOp, lat, lon) {
  const mv = mvOf(mapOp);
  if (mv.proj === 2) {
    const p1 = lat * D2R, l1 = lon * D2R, p0 = mv.la0 * D2R, l0 = mv.lo0 * D2R;
    const c = Math.acos(Math.max(-1, Math.min(1, Math.sin(p0) * Math.sin(p1) + Math.cos(p0) * Math.cos(p1) * Math.cos(l1 - l0))));
    const az = Math.atan2(Math.sin(l1 - l0) * Math.cos(p1), Math.cos(p0) * Math.sin(p1) - Math.sin(p0) * Math.cos(p1) * Math.cos(l1 - l0));
    const rpx = Math.min(mv.w, mv.h) / 2, k = c / (Math.max(1e-6, mv.la1) * D2R);
    return [mv.x + mv.w / 2 + rpx * k * Math.sin(az), mv.y + mv.h / 2 - rpx * k * Math.cos(az)];
  }
  const px = mv.x + (lon - mv.lo0) / (mv.lo1 - mv.lo0) * mv.w;
  const py = mv.proj === 1
    ? mv.y + (merc(mv.la0) - merc(lat)) / (merc(mv.la0) - merc(mv.la1)) * mv.h
    : mv.y + (mv.la0 - lat) / (mv.la0 - mv.la1) * mv.h;
  return [px, py];
}

// MAPVIEW coordinates to lat/lon (degrees).
export function unproject(mapOp, x, y) {
  const mv = mvOf(mapOp);
  if (mv.proj === 2) {
    const rpx = Math.min(mv.w, mv.h) / 2;
    const dx = x - (mv.x + mv.w / 2), dy = (mv.y + mv.h / 2) - y;
    const k = Math.hypot(dx, dy) / rpx, c = k * Math.max(1e-6, mv.la1) * D2R, az = Math.atan2(dx, dy);
    const p0 = mv.la0 * D2R, l0 = mv.lo0 * D2R;
    const p1 = Math.asin(Math.sin(p0) * Math.cos(c) + Math.cos(p0) * Math.sin(c) * Math.cos(az));
    const l1 = l0 + Math.atan2(Math.sin(az) * Math.sin(c) * Math.cos(p0), Math.cos(c) - Math.sin(p0) * Math.sin(p1));
    return [p1 * R2D, wrapLon(l1 * R2D)];
  }
  const lon = mv.lo0 + (x - mv.x) / mv.w * (mv.lo1 - mv.lo0);
  const lat = mv.proj === 1
    ? unmerc(merc(mv.la0) - (y - mv.y) / mv.h * (merc(mv.la0) - merc(mv.la1)))
    : mv.la0 - (y - mv.y) / mv.h * (mv.la0 - mv.la1);
  return [lat, lon];
}

export const ll = (lat, lon) => [Math.round(lat * E5), Math.round(lon * E5)];

export function mapCentreLL(mapOp) {
  if ((mapOp[8] || 0) === 2) return [mapOp[4] / E5, mapOp[5] / E5];
  return unproject(mapOp, mapOp[1][0] + mapOp[2] / 2, mapOp[1][1] + mapOp[3] / 2);
}

// The MAPVIEW an add-on belongs to: the nearest MAPVIEW before it in the same list.
export function ownerMap(doc, id) {
  const hit = resolve(doc, id);
  if (!hit) return null;
  if (hit.op[0] === "MAPVIEW") return { op: hit.op, index: hit.index, list: hit.list };
  const i = effectiveMapIndex(hit.list, hit.index);
  if (i >= 0) return { op: hit.list[i], index: i, list: hit.list };
  return null;
}

// Where a new add-on goes: after the map and the add-ons that already follow it.
export function insertIndex(list, mapIndex) {
  let i = mapIndex + 1;
  while (i < list.length && ADDON_OPS.has(list[i][0])) i++;
  return i;
}

export function mapAddons(list, mapIndex) {
  const out = [];
  for (let i = mapIndex + 1; i < list.length && ADDON_OPS.has(list[i][0]); i++) out.push(i);
  return out;
}

// Default op for a kind. a and b are [lat, lon] in degrees (b only for drags).
export function defaultOp(kind, mapOp, a, b) {
  const c = a || mapCentreLL(mapOp);
  const [la, lo] = ll(c[0], c[1]);
  switch (kind) {
    case "MWPT": return ["MWPT", 0, 1, 16];
    case "MROUTE": return ["MROUTE", 1, 0];
    case "MTRACK": return ["MTRACK", 1, 0];
    case "MAREA": return ["MAREA", 1, 0, 0, 0];
    case "GROUNDTRACK": return ["GROUNDTRACK", 25544, Math.round(Date.now() / 60000), 90, 60];
    case "MRINGS": return ["MRINGS", la, lo, 10, 3, 0, 1];
    case "MLINE": { const [l2, o2] = ll(b[0], b[1]); return ["MLINE", la, lo, l2, o2, 0, ""]; }
    case "MRAY": {
      const [l2, o2] = [b[0], b[1]];
      const brg = bearing(c[0], c[1], l2, o2), len = distanceKm(c[0], c[1], l2, o2);
      return ["MRAY", la, lo, Math.round(brg * 10) % 3600, Math.max(1, Math.round(len)), 0, 0, ""];
    }
    case "MGRID": return ["MGRID", 0, gridStep(mapOp), 1];
    case "MTEXT": return ["MTEXT", la, lo, 0, "Text"];
    case "MCOORD": return ["MCOORD", la, lo, 255, 0, ""];
    case "MSCALE": return ["MSCALE", 0, 0];
    case "MNORTH": return ["MNORTH", 3, 26];
    case "MLEGEND": return ["MLEGEND", 1, []];
    case "MDECL": return ["MDECL", 2, 48, 1];
    case "MLAYER": return ["MLAYER", 5, 0, 0];
    case "MOPT": return ["MOPT", 0, 0, 0];
  }
  return null;
}

// Lat/lon grid step in 1/100 degree: about ten lines across the longer side, rounded to 1, 2 or 5 x 10^n.
export function gridStep(mapOp) {
  const proj = mapOp[8] || 0;
  const dLat = proj === 2 ? 2 * mapOp[6] / E5 : Math.abs(mapOp[4] - mapOp[6]) / E5;
  const dLon = proj === 2 ? 2 * mapOp[6] / E5 : Math.abs(mapOp[7] - mapOp[5]) / E5;
  const target = Math.max(dLat, dLon) / 10 || 0.01;
  const e = Math.floor(Math.log10(target));
  const base = 10 ** e;
  const nice = [1, 2, 5, 10].map(k => k * base).find(v => v >= target * 0.999) ?? 10 * base;
  // Azimuthal grids enumerate the whole globe, limited to 100,000 cells: (360/s)·(180/s) ≤ 100000.
  const floor = proj === 2 ? 100 : 1;
  return Math.max(floor, Math.round(nice * 100));
}

// Smallest lat/lon grid step (1/100 degree) the inspector allows for this map.
export function minGridStep(mapOp) {
  return (mapOp?.[8] || 0) === 2 ? 1 : 0.01;
}

export function distanceKm(la1, lo1, la2, lo2) {
  const p1 = la1 * D2R, p2 = la2 * D2R, dp = p2 - p1, dl = (lo2 - lo1) * D2R;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 6371.0088 * 2 * Math.asin(Math.min(1, Math.sqrt(h)));
}
export function bearing(la1, lo1, la2, lo2) {
  const p1 = la1 * D2R, p2 = la2 * D2R, dl = (lo2 - lo1) * D2R;
  const y = Math.sin(dl) * Math.cos(p2), x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  return (Math.atan2(y, x) * R2D + 360) % 360;
}

function cornerBox(mapOp, corner, size) {
  const [x, y] = mapOp[1], w = mapOp[2], h = mapOp[3];
  const left = corner === 0 || corner === 2, top = corner >= 2;
  return { x: left ? x + 6 : x + w - 6 - size, y: top ? y + 6 : y + h - 6 - size, w: size, h: size };
}

// Selection bounds of an add-on in its parent coordinates, or null.
export function addonBox(op, mapOp) {
  if (!mapOp) return null;
  const pt = (la, lo, r = 8) => { const [x, y] = project(mapOp, la / E5, lo / E5); return { x: x - r, y: y - r, w: 2 * r, h: 2 * r }; };
  const frame = () => ({ x: mapOp[1][0], y: mapOp[1][1], w: mapOp[2], h: mapOp[3] });
  switch (op[0]) {
    case "MRINGS": case "MTEXT": case "MCOORD": return pt(op[1], op[2]);
    case "MRAY": return pt(op[1], op[2]);
    case "MLINE": {
      const a = project(mapOp, op[1] / E5, op[2] / E5), b = project(mapOp, op[3] / E5, op[4] / E5);
      return { x: Math.min(a[0], b[0]) - 4, y: Math.min(a[1], b[1]) - 4, w: Math.abs(a[0] - b[0]) + 8, h: Math.abs(a[1] - b[1]) + 8 };
    }
    case "MGRID": case "MWPT": case "MROUTE": case "MTRACK": case "MAREA": case "GROUNDTRACK": case "MOPT": case "MLAYER": return frame();
    case "MSCALE": return cornerBox(mapOp, op[1] || 0, 70);
    case "MNORTH": return cornerBox(mapOp, op[1] ?? 3, (op[2] || 28) + 12);
    case "MLEGEND": return cornerBox(mapOp, op[1] || 0, 80);
    case "MDECL": return cornerBox(mapOp, op[1] || 0, Math.max(40, op[2] || 48));
  }
  return null;
}

// Move an add-on by (dx, dy) canvas units. Returns true when it moved.
export function moveAddon(op, mapOp, dx, dy) {
  if (!mapOp) return false;
  const shift = (i) => {
    const [x, y] = project(mapOp, op[i] / E5, op[i + 1] / E5);
    const [la, lo] = unproject(mapOp, x + dx, y + dy);
    [op[i], op[i + 1]] = ll(la, lo);
  };
  if (["MRINGS", "MRAY", "MTEXT", "MCOORD"].includes(op[0])) { shift(1); return true; }
  if (op[0] === "MLINE") { shift(1); shift(3); return true; }
  if (["MSCALE", "MNORTH", "MLEGEND", "MDECL"].includes(op[0])) {
    // Snap furniture to the corner nearest the moved box centre.
    const b = addonBox(op, mapOp);
    const cx = b.x + b.w / 2 + dx, cy = b.y + b.h / 2 + dy;
    const right = cx > mapOp[1][0] + mapOp[2] / 2, top = cy < mapOp[1][1] + mapOp[3] / 2;
    op[1] = (top ? 2 : 0) + (right ? 1 : 0);
    return true;
  }
  return false;
}

// Region helpers: MAPVIEW bounds [n, w, s, e] in 1e-5 degrees.
export function regionFromDrag(mapOp, p, q) {
  if ((mapOp[8] || 0) === 2) {
    // Azimuthal: operands are centre lat, centre lon, radius (1e-5 degrees) and unused.
    const [la, lo] = unproject(mapOp, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2);
    const rpx = Math.min(mapOp[2], mapOp[3]) / 2;
    const half = Math.max(Math.abs(q[0] - p[0]), Math.abs(q[1] - p[1])) / 2;
    const radius = Math.max(1, Math.round(half / rpx * mapOp[6]));
    return [Math.round(la * E5), Math.round(lo * E5), radius, 0];
  }
  const a = unproject(mapOp, p[0], p[1]), b = unproject(mapOp, q[0], q[1]);
  return [Math.round(Math.max(a[0], b[0]) * E5), Math.round(Math.min(a[1], b[1]) * E5), Math.round(Math.min(a[0], b[0]) * E5), Math.round(Math.max(a[1], b[1]) * E5)];
}

export function panRegion(start, mapOp, dx, dy) {
  const [n, w, s, e] = start;
  const dLon = dx / mapOp[2] * (e - w), dLat = dy / mapOp[3] * (n - s);
  return [Math.round(n + dLat), Math.round(w - dLon), Math.round(s + dLat), Math.round(e - dLon)];
}

// Scale the region about its centre (factor > 1 zooms out).
export function zoomRegion(start, factor, mapOp) {
  if (mapOp && (mapOp[8] || 0) === 2) return [start[0], start[1], Math.max(1, Math.round(start[2] * factor)), start[3]];
  const [n, w, s, e] = start;
  const cla = (n + s) / 2, clo = (w + e) / 2, hla = (n - s) / 2 * factor, hlo = (e - w) / 2 * factor;
  return [Math.round(cla + hla), Math.round(clo - hlo), Math.round(cla - hla), Math.round(clo + hlo)];
}

// Bounds after the parent transform m (editor-model measure hook).
export function addonBoxTransformed(op, mapOp, m) {
  const b = addonBox(op, mapOp);
  if (!b || !m) return b;
  const pts = [[b.x, b.y], [b.x + b.w, b.y], [b.x, b.y + b.h], [b.x + b.w, b.y + b.h]].map(([x, y]) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]]);
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  return { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
}

// True when a map at ops[mapIndex] would inherit nondefault options from an earlier map
// in the same drawing-state scope (MOPT persists across maps; PUSH saves and POP restores state).
function nondefaultMopt(m) { return !!m && (m.length > 4 || !!m[1] || !!m[2] || !!m[3]); }

// Effective inherited state before ops[target] in this list, starting from inherited.
function inheritsIn(ops, target, inherited) {
  let current = inherited;
  const stack = [];
  for (let i = 0; i < ops.length; i++) {
    const op = ops[i];
    if (i === target) return current;
    if (op[0] === "PUSH") {
      stack.push(current);
      let depth = 1, j = i + 1;
      while (j < ops.length && depth) { if (ops[j][0] === "PUSH") depth++; else if (ops[j][0] === "POP") depth--; j++; }
      const end = depth ? ops.length : j - 1;
      if (target < end) return inheritsIn(ops.slice(i + 1, end), target - i - 1, current);
      i = end;
      current = stack.pop();
    } else if (op[0] === "MAPVIEW") {
      current = nondefaultMopt(ops[i + 1]?.[0] === "MOPT" ? ops[i + 1] : null);
    }
  }
  return current;
}

export function mapInheritsOptions(chunkOps, mapOp) {
  const find = (list) => {
    for (let i = 0; i < list.length; i++) if (list[i] === mapOp) return i;
    return -1;
  };
  const scan = (list, inherited) => {
    const i = find(list);
    if (i >= 0) return inheritsIn(list, i, inherited);
    return null;
  };
  // Search this list and nested groups.
  const search = (list, inherited) => {
    const direct = scan(list, inherited);
    if (direct !== null) return direct;
    let current = inherited;
    const stack = [];
    for (let i = 0; i < list.length; i++) {
      const op = list[i];
      if (op[0] === "PUSH") {
        stack.push(current);
        let depth = 1, j = i + 1;
        while (j < list.length && depth) { if (list[j][0] === "PUSH") depth++; else if (list[j][0] === "POP") depth--; j++; }
        const end = depth ? list.length : j - 1;
        const r = search(list.slice(i + 1, end), current);
        if (r !== null) return r;
        i = end;
        current = stack.pop();
      } else if (op[0] === "MAPVIEW") {
        current = nondefaultMopt(list[i + 1]?.[0] === "MOPT" ? list[i + 1] : null);
      }
    }
    return null;
  };
  return !!search(chunkOps, false);
}
