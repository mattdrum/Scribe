// Map view helpers: plain-degree formatting, Maidenhead grid, an offline place
// search over the bundled places dictionary, and frame bounds in 1e-5 degrees.
export const E5 = 1e5;
export function fmtDeg(lat, lon) {
  const f = (v, p, n) => `${Math.abs(v).toFixed(4)}°${v >= 0 ? p : n}`;
  return `${f(lat, "N", "S")} ${f(lon, "E", "W")}`;
}
export function gridToLatLon(text) {
  const g = String(text || "").trim().toUpperCase();
  if (!/^[A-R]{2}(\d\d([A-X]{2}(\d\d)?)?)?$/.test(g)) return null;
  let lon = -180 + (g.charCodeAt(0) - 65) * 20, lat = -90 + (g.charCodeAt(1) - 65) * 10;
  let w = 20, h = 10;
  if (g.length >= 4) { lon += Number(g[2]) * 2; lat += Number(g[3]); w = 2; h = 1; }
  if (g.length >= 6) { lon += (g.charCodeAt(4) - 65) * (5 / 60); lat += (g.charCodeAt(5) - 65) * (2.5 / 60); w = 5 / 60; h = 2.5 / 60; }
  if (g.length >= 8) { lon += Number(g[6]) * (0.5 / 60); lat += Number(g[7]) * (0.25 / 60); w = 0.5 / 60; h = 0.25 / 60; }
  return { lat: lat + h / 2, lon: lon + w / 2, spanLat: h, spanLon: w };
}
export function latLonToGrid(lat, lon) {
  let x = lon + 180, y = lat + 90;
  const A = n => String.fromCharCode(65 + n), a = n => String.fromCharCode(97 + n);
  const f1 = A(Math.floor(x / 20)) + A(Math.floor(y / 10));
  x %= 20; y %= 10;
  const f2 = String(Math.floor(x / 2)) + String(Math.floor(y));
  x %= 2; y %= 1;
  return f1 + f2 + a(Math.floor(x * 12)) + a(Math.floor(y * 24));
}
// Bounds [north, west, south, east] in 1e-5° that fit a frame of w×h around a
// centre with the given latitude span, keeping ground aspect (equirectangular).
export function boundsFor(lat, lon, spanLat, w, h) {
  const k = Math.max(0.2, Math.cos(lat * Math.PI / 180));
  const half = Math.min(80, Math.max(0.002, spanLat / 2));
  const halfLon = Math.min(179, half * (w / Math.max(1, h)) / k);
  const n = Math.min(89.9, lat + half), s = Math.max(-89.9, lat - half);
  return [Math.round(n * E5), Math.round((lon - halfLon) * E5), Math.round(s * E5), Math.round((lon + halfLon) * E5)];
}
export function mapCentre(op) {
  return { lat: (op[4] + op[6]) / 2 / E5, lon: (op[5] + op[7]) / 2 / E5, spanLat: Math.abs(op[4] - op[6]) / E5 };
}
// Newington, CT (FN31pr): the approved sample location.
export const DEFAULT_PLACE = { lat: 41.7292, lon: -72.7083, spanLat: 0.12 };
let places;
export async function searchPlaces(query, limit = 8) {
  const q = String(query || "").trim().toLowerCase();
  if (q.length < 2) return [];
  places ||= fetch(new URL("./map-places.json", import.meta.url)).then(r => r.json()).catch(() => []);
  const rows = await places;
  const starts = [], within = [];
  for (const row of rows) {
    const name = row[0].toLowerCase();
    if (name.startsWith(q)) starts.push(row);
    else if (name.includes(q) || `${name} ${row[1].toLowerCase()}`.includes(q)) within.push(row);
    if (starts.length >= limit) break;
  }
  return [...starts, ...within].slice(0, limit).map(([name, qual, lat, lon]) => ({ name, qual, lat, lon }));
}
