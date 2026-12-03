// Build the static preview into web/dist and, with --parity, compare WASM
// rasters with the native renderer.

import { brotliDecompressSync } from "node:zlib";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const web = fileURLToPath(new URL(".", import.meta.url));
const root = join(web, "..");
const dist = join(web, "dist");
const manifest = join(web, "scribe-wasm", "Cargo.toml");
const parity = process.argv.includes("--parity");
const skipTest = process.argv.includes("--skip-test");

function run(cmd, args) {
  const result = spawnSync(cmd, args, { stdio: "inherit", cwd: root });
  if (result.status !== 0) process.exit(result.status ?? 1);
}

rmSync(dist, { recursive: true, force: true });
mkdirSync(join(dist, "pkg"), { recursive: true });
mkdirSync(join(dist, "samples"), { recursive: true });

if (!skipTest) {
  run("node", ["tools/build_station_cards.mjs", "--check"]);
  run("cargo", ["test", "--release", "--manifest-path", manifest, "--lib"]);
}
run("cargo", ["build", "--release", "--manifest-path", manifest, "--bin", "dump_rgba"]);
run("cargo", [
  "build", "--release", "--target", "wasm32-unknown-unknown",
  "--manifest-path", manifest, "--lib",
]);

await import("./build-radio.mjs");

const wasmIn = join(web, "scribe-wasm", "target", "wasm32-unknown-unknown", "release", "scribe_preview.wasm");
run("wasm-bindgen", ["--target", "web", "--out-dir", join(dist, "pkg"), wasmIn]);

const bg = join(dist, "pkg", "scribe_preview_bg.wasm");
const opt = join(dist, "pkg", "scribe_preview_bg.opt.wasm");
const optimized = spawnSync("wasm-opt", [
  "-Oz",
  "--enable-sign-ext",
  "--enable-bulk-memory",
  "--enable-nontrapping-float-to-int",
  "--enable-multivalue",
  "--enable-reference-types",
  "--enable-simd",
  "-o", opt,
  bg,
], { stdio: "inherit" });
if (optimized.status === 0) {
  copyFileSync(opt, bg);
  rmSync(opt);
} else {
  console.warn("wasm-opt not applied");
}
for (const name of readdirSync(join(dist, "pkg"))) {
  if (name.endsWith(".d.ts") || name === "package.json") rmSync(join(dist, "pkg", name));
}

for (const name of ["index.html", "viewer.html", "editor.html", "licenses.html", "basemap.json", "site.css", "app.js", "symbol-search.js", "model.js", "audio.js", "animation.js", "core.js", "receiver.js", "rx-worker.js", "rx-worklet.js", "maps.js", "library.json", "flags.json", "state-flags.json", "card-maker.js", "card-records.js", "fills.js", "scripture.js"]) {
  copyFileSync(join(web, name), join(dist, name));
}

for (const name of ["map-types.js","map-types.json","map-controls.js","info-service.js","info-products.js","weather-charts.js","weather-alerts.js"])
  copyFileSync(join(root,"app/web",name),join(dist,name));

const station = brotliDecompressSync(readFileSync(join(root,"scribe/lib/station-v1.json.br")));
const stationHash = createHash("sha256").update(station).digest("hex").slice(0,8);
const stationCatalog = Object.entries(JSON.parse(station).catalog).map(([id, item]) =>
  ({...item, id: Number(id), requires: item.legacy ? [12,1,"c98690d3"] : [16,1,stationHash]}));
writeFileSync(join(dist,"station-library.json"),JSON.stringify(stationCatalog));

copyFileSync(join(root,"scribe/lib/link-prefixes-v1.json"),join(dist,"link-prefixes-v1.json"));
copyFileSync(join(root,"scribe/lib/flags-LICENSE.txt"),join(dist,"flags-LICENSE.txt"));

const dictionaries = JSON.parse(readFileSync(join(root, "spec/dictionaries/manifest.json")));
const editions = dictionaries.dictionaries.filter(entry => ["kjv","web"].includes(entry.name)).map(entry => {
  const version = entry.versions.find(v => v.version === 1);
  const file = entry.name+"-v1.json";
  copyFileSync(join(root,version.path),join(dist,file));
  return {id:entry.dict_ids[0], name:entry.name.toUpperCase(), file, size:version.size, sha256:version.sha256};
});
writeFileSync(join(dist,"scripture-manifest.js"),"export const editions = "+JSON.stringify(editions)+";\n");
copyFileSync(join(root, "scribe/lib/ne_basemap.neb"), join(dist, "ne_basemap.neb"));
copyFileSync(join(root, "app/fm/NOTICE"), join(dist, "FM-NOTICE.txt"));
const catalog = JSON.parse(readFileSync(join(web, "samples.json"), "utf8"));
const published = catalog.map((item) => {
  const src = join(root, item.path);
  const file = `samples/${item.id}.sbrd`;
  copyFileSync(src, join(dist, file));
  return {
    id: item.id,
    title: item.title,
    about: item.about,
    file,
    bytes: statSync(src).size,
    landing: Boolean(item.landing),
  };
});
writeFileSync(join(dist, "samples", "catalog.json"), JSON.stringify(published, null, 2));

const raw = statSync(bg).size;
const gzip = spawnSync("gzip", ["-c", bg], { maxBuffer: 32 * 1024 * 1024 });
if (gzip.status !== 0) {
  console.error(gzip.error || "gzip failed");
  process.exit(gzip.status ?? 1);
}
const size = { raw, gzip: gzip.stdout.length };
writeFileSync(join(dist, "size.json"), JSON.stringify(size));
console.log(`WASM_BYTES=${size.raw} WASM_GZIP=${size.gzip}`);

if (parity) {
  const bin = join(web, "scribe-wasm", "target", "release", "dump_rgba");
  const scratch = join(web, "scribe-wasm", "target", "parity");
  mkdirSync(scratch, { recursive: true });
  for (const id of ["qsl", "diagram", "ics213", "qrp", "shared-radio-symbols-example", "received-example", "canada-cq-example", "station-chain", "summit-qso", "pico-parts", "weather-map-reply", "regional-surface", "regional-isotherms", "regional-forecast", "flash-flood-warning", "wind-advisory-zone"]) {
    const sbrd = join(dist, "samples", `${id}.sbrd`);
    const native = join(scratch, `${id}.native.rgba`);
    const wasmf = join(scratch, `${id}.wasm.rgba`);
    const nativeSvg = join(scratch, `${id}.native.svg`);
    const wasmSvg = join(scratch, `${id}.wasm.svg`);
    run(bin, ["--svg", sbrd, nativeSvg]);
    run(bin, [sbrd, native]);
    run("node", [join(web, "parity.mjs"), wasmf, sbrd, wasmSvg]);
    run("node", [join(web, "parity.mjs"), "cmp", native, wasmf, id]);
    const a = readFileSync(nativeSvg);
    const b = readFileSync(wasmSvg);
    if (!a.equals(b)) {
      console.error(`svg differs for ${id}: ${a.length} vs ${b.length}`);
      process.exit(1);
    }
    console.log(`svg identical ${id}`);
  }
}
