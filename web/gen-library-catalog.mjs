// Library index from the SCRIBE symbol catalog (v2). Writes a compact index of the
// rows that draw today (library-catalog.json) and, per tab, the planned rows
// (library-catalog/planned-<tab>.json), which stay hidden while showPlanned is false.
// Usage: node gen-library-catalog.mjs [path/to/scribe-symbol-catalog-v2.json] [--planned]
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const writePlanned = args.includes("--planned");
const src = args.find(a => !a.startsWith("--")) || "/workspace/scribe-catalog-v2/scribe-symbol-catalog-v2.json";
const cat = JSON.parse(readFileSync(src, "utf8"));
const clean = s => String(s).replace(/\s*\([^)]*\)\s*$/, "").trim();
// Library 10 symbols (and future map-family rows) live on the Map tab.
const MAP_TABS = new Set(["map", "ems", "wx", "naut", "avia"]);
const drawable = e => e.existing && e.route === "USE" && Number.isInteger(e.legacy_id);
const tabs = [], planned = {};
for (const tab of cat.tabs) {
  const rows = cat.entries.filter(e => e.tab_id === tab.id);
  const groups = new Map();
  for (const e of rows.filter(drawable)) {
    const name = clean(e.subgroup);
    if (!groups.has(name)) groups.set(name, []);
    const words = [...new Set((e.keywords || []).filter(k => !e.display_name.toLowerCase().includes(k)))].join(" ");
    groups.get(name).push([e.legacy_id, e.display_name, words, e.legacy_library === 10 || (!e.legacy_library && MAP_TABS.has(tab.id)) ? "map" : "symbols"]);
  }
  const later = rows.filter(e => !drawable(e) && e.route !== "SCHEM");
  if (later.length) {
    planned[tab.id] = later.length;
    if (writePlanned) {
      const byGroup = {};
      for (const e of later) (byGroup[clean(e.subgroup)] ||= []).push([e.key, e.display_name, e.route, e.tier]);
      mkdirSync(join(here, "library-catalog"), { recursive: true });
      writeFileSync(join(here, "library-catalog", `planned-${tab.id}.json`), JSON.stringify(byGroup));
    }
  }
  if (groups.size) tabs.push({ id: tab.id, name: tab.name, groups: [...groups].map(([name, items]) => ({ name, items })) });
}
const schem = {};
for (const e of cat.entries) if (e.existing && e.route === "SCHEM" && Number.isInteger(e.legacy_id)) schem[e.legacy_id] = [clean(e.subgroup), e.display_name];
const out = { v: 2, source: cat.meta?.name || "SCRIBE symbol catalog", showPlanned: writePlanned, tabs, schem, planned };
writeFileSync(join(here, "library-catalog.json"), JSON.stringify(out));
const n = tabs.reduce((a, t) => a + t.groups.reduce((b, g) => b + g.items.length, 0), 0);
console.log(`${n} drawable symbols in ${tabs.length} tabs; ${Object.keys(schem).length} schematic types; planned rows hidden: ${Object.values(planned).reduce((a, b) => a + b, 0)}`);
