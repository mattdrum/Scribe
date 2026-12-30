// Build the static preview into web/dist and, with --parity, compare WASM
// rasters with the native renderer.

import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { cpSync, copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { pickerStyle } from "./art-styles.mjs";
import { stampDist } from "./stamp-assets.mjs";

const web = fileURLToPath(new URL(".", import.meta.url));
const root = join(web, "..");
const dist = join(web, "dist");
const manifest = join(web, "scribe-wasm", "Cargo.toml");
const parity = process.argv.includes("--parity");
const skipTest = process.argv.includes("--skip-test");

const pinned = JSON.parse(readFileSync(join(web, "basemap.json")));
const land = readFileSync(join(root, "scribe/lib/ne_basemap.neb"));
if (land.length !== pinned.bytes || createHash("sha256").update(land).digest("hex") !== pinned.sha256) {
  throw Error("Bundled Natural Earth basemap does not match web/basemap.json");
}

function run(cmd, args) {
  const result = spawnSync(cmd, args, { stdio: "inherit", cwd: root });
  if (result.status !== 0) process.exit(result.status ?? 1);
}

rmSync(dist, { recursive: true, force: true });
mkdirSync(join(dist, "pkg"), { recursive: true });
mkdirSync(join(dist, "samples"), { recursive: true });

if (!skipTest) {
  run("cargo", ["test", "--release", "--manifest-path", manifest, "--lib"]);
}
run("cargo", ["build", "--release", "--manifest-path", manifest, "--bin", "dump_rgba"]);
run("cargo", [
  "rustc", "--release", "--target", "wasm32-unknown-unknown",
  "--manifest-path", manifest, "--lib", "--", "-Clink-arg=--max-memory=536870912",
]);

const target = process.env.CARGO_TARGET_DIR || join(web, "scribe-wasm", "target");
const wasmIn = join(target, "wasm32-unknown-unknown", "release", "scribe_preview.wasm");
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

// Ship the app's Night Field exports with the same relative paths online and offline.
cpSync(join(web, "icons"), join(dist, "icons"), {recursive:true});
cpSync(join(web, "startup"), join(dist, "startup"), {recursive:true});
mkdirSync(join(dist, "media"));
copyFileSync(join(web, "media/scribe-social-wide.png"), join(dist, "media/scribe-social-wide.png"));
copyFileSync(join(web, "media/scribe-quill-lockup.png"), join(dist, "media/scribe-quill-lockup.png"));

const artRoot = join(root, "spec/library/art-styles");
const artCatalog = JSON.parse(readFileSync(join(artRoot, "catalog-v1.json")));
const styles = artCatalog.styles.map(style => pickerStyle(style,
  JSON.parse(readFileSync(join(artRoot, style.field_map.path)))));
writeFileSync(join(dist, "art-catalog.mjs"), "export default " + JSON.stringify(styles) + ";\n");
copyFileSync(join(web, "art-styles.mjs"), join(dist, "art-styles.mjs"));

for (const name of ["index.html", "viewer.html", "editor.html", "licenses.html", "manifest.webmanifest", "favicon.ico", "icon.svg", "apple-touch-icon.png", "basemap.json", "site.css", "app.js", "history-threads.mjs", "audio-picker.mjs", "tune-catalog.mjs", "qso-cards.js", "message-header.mjs", "template-picker.mjs", "send-check.mjs", "reply-builder.mjs", "schematic-inspector.js", "circuit-editor.js", "op-inserter.js", "document-colors.js", "picker-catalog.json", "picker-store.mjs", "line-styles.mjs", "texture-fills.mjs", "style-pickers.mjs", "animation.js", "core.js", "file-preview.mjs", "file-preview-worker.mjs", "editor-session.mjs", "outline-fonts.js", "map-tools.mjs", "map-addons.mjs", "chart-data.mjs", "bar-shapes.mjs", "bar-style.mjs", "bar-dialog.mjs", "table-tools.mjs", "map-places.json", "library-catalog.json", "snap-geometry.mjs", "snap-targets.mjs", "snap-engine.mjs", "editor-snap.mjs", "coord-units.mjs", "snap-ui.mjs"]) {
  copyFileSync(join(web, name), join(dist, name));
}
if (existsSync(join(web, "library-catalog"))) cpSync(join(web, "library-catalog"), join(dist, "library-catalog"), {recursive:true});

const appDist = join(root, "app/web/dist");
mkdirSync(appDist, { recursive: true });
for (const name of ["cty.dat", "cty-LICENSE.txt"]) {
  const source = join(root, "scribe/lib", name);
  copyFileSync(source, join(dist, name));
  copyFileSync(source, join(appDist, name));
}

for (const asset of ["appearance.css", "form-entry.css", "animation-pane.css", "animation-pane.mjs", "appearance.js", "quill-monitor.css", "quill-monitor.mjs", "quill-replay.mjs", "send-review.mjs", "station.mjs", "address-match.mjs", "audio.js", "card-playback.mjs", "button-help.mjs"]) {
  copyFileSync(join(root, "app/web", asset), join(dist, asset));
}
// Examples gallery and custom forms, shared with the app/web Workspace.
cpSync(join(root, "app/web/examples"), join(dist, "examples"), {recursive:true});
for (const name of ["custom-forms.html", "custom-forms.css", "custom-forms.mjs", "custom-form-model.mjs", "form-bulletin.mjs", "response-store.mjs", "card-metadata.mjs", "card-privacy.mjs", "card-bundle.mjs", "saved-library.mjs", "shell.css"]) {
  copyFileSync(join(root, "app/web", name), join(dist, name));
}
copyFileSync(join(root, "app/web/pages.mjs"), join(dist, "pages.mjs"));
for (const name of ["listen-activity.mjs","date-field.mjs","shape-tools.mjs","drawing-tools.mjs","editor-model.mjs","document-session.mjs","form-entry.mjs","form-record.mjs","signature-dialog.mjs","placement-properties.mjs"]) {
  copyFileSync(join(root,"app/web",name),join(dist,name));
}
writeFileSync(join(dist,"model.js"),'export * from "./editor-model.mjs";\n');
copyFileSync(join(root, "app/web/receive-input.mjs"), join(dist, "receive-input.mjs"));
copyFileSync(join(web, "send-choices.mjs"), join(dist, "send-choices.mjs"));
mkdirSync(join(dist, "vendor"));
copyFileSync(join(root, "app/web/vendor/jsQR.js"), join(dist, "vendor/jsQR.js"));
copyFileSync(join(root, "app/web/basemap.js"), join(dist, "basemap.js"));

cpSync(join(root,"app/web/freehand"),join(dist,"freehand"),{recursive:true});
// App-bundled art library (unsigned logos, not V1 symbols) for the Library browser.
cpSync(join(root,"app/web/starter/art"),join(dist,"starter/art"),{recursive:true});
cpSync(join(root, "app/web/radio"), join(dist, "radio"), {recursive: true});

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

// Stamp every local script, stylesheet, import and data fetch with the build hash, then precache.
console.log(`ASSET_VERSION=${stampDist(dist)}`);

// Precache only shipped assets. Optional detail tiles are managed separately.
const files = readdirSync(dist, { recursive: true }).filter(name =>
  name !== "sw.js" && name !== "size.json" && statSync(join(dist, name)).isFile()).sort();
const digest = createHash("sha256");
for (const name of files) digest.update(name).update(readFileSync(join(dist, name)));
const sw = readFileSync(join(web, "sw.js"), "utf8")
  .replace("__SCRIBE_EDITOR_ASSETS__", JSON.stringify(["./", ...files.map(name => "./" + name)]))
  .replace("__SCRIBE_EDITOR_DIGEST__", digest.digest("hex").slice(0, 16));
writeFileSync(join(dist, "sw.js"), sw);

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
  const bin = join(target, "release", "dump_rgba");
  const scratch = join(target, "parity");
  mkdirSync(scratch, { recursive: true });
  for (const id of ["qsl", "diagram", "ics213", "qrp"]) {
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
