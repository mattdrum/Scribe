// Run with --check to verify the checked-in picker data without rewriting it.
import { readFileSync, writeFileSync } from "node:fs";

const file = path => new URL(path, import.meta.url);
const read = path => readFileSync(file(path), "utf8");
const kinds = JSON.parse(read("../spec/v02/linekinds.json"));
const textures = JSON.parse(read("../spec/v02/textures.json"));
const adr = read("../docs/adr/v02-reorganization/v02-12-line-styles.md");
const section = adr.split("## 7. End markers\n")[1].split("\n## ")[0];
const markers = [];
for (const match of section.matchAll(/^\| (\d+) \| ([^|]+) \| (\d+) \| ([^|]+) \|$/gm)) {
  for (const i of [1, 3]) markers.push({ id: Number(match[i]), name: match[i + 1].replace(" (today)", "") });
}
markers.sort((a, b) => a.id - b.id);
if (markers.length !== 34 || markers.some(({ id }, i) => id !== i)) throw Error("Incomplete ADR marker table");

const hatchNames = ["Horizontal", "Vertical", "Forward diagonal", "Backward diagonal", "Cross",
  "Diagonal cross", "Dots", "Angled lines", "Angled cross"];
const catalog = {
  lineKinds: kinds.map(({ id, name, group, also_in, tier, controls, params, ds_marker }) =>
    ({ id, name, group, also_in, tier, controls, params, ds_marker })),
  markers,
  textures: textures.map(({ id, name, category, avg_rgba }) => ({ id, name, category, avg_rgba })),
  hatches: hatchNames.map((name, id) => ({ id, name })),
};

// One record per line keeps catalogue changes easy to review.
const output = "{\n" + Object.entries(catalog).map(([key, rows]) =>
  `  "${key}": [\n${rows.map(row => "    " + JSON.stringify(row)).join(",\n")}\n  ]`).join(",\n") + "\n}\n";
if (process.argv.includes("--check")) {
  if (read("./picker-catalog.json") !== output) throw Error("Run node web/gen-picker-catalog.mjs to update the catalogue");
} else {
  writeFileSync(file("./picker-catalog.json"), output);
}
