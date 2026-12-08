// Compact offline place index for the Map view tool, built from the bundled
// places dictionary (dictionary 3: Natural Earth countries and subdivisions,
// Census counties, airports). Rows: [name, qualifier, lat, lon].
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dict = JSON.parse(readFileSync(join(root, "spec/places/places-v1.json"), "utf8"));
const round = v => Math.round(v * 1e4) / 1e4;
const rows = [];
for (const [cat, code, name, qual, lat, lon, extra] of dict.entries) {
  if (cat === 4) continue;
  if (cat === 2 && !/large_airport|medium_airport/.test(extra)) continue;
  const iata = /iata=([A-Z0-9]{3})/.exec(extra)?.[1];
  const q = cat === 0 ? "" : cat === 2 ? [iata, qual].filter(Boolean).join(" · ") : qual;
  rows.push([name, q, round(lat), round(lon)]);
}
writeFileSync(join(root, "web/map-places.json"), JSON.stringify(rows));
console.log(rows.length, "places");
