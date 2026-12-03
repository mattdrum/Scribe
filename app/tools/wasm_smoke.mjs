// Runs the built WASM core under Node, the way the web viewer calls it.
//
//   node app/tools/wasm_smoke.mjs path/to/scribe_core.wasm [dir-or-file ...]
//
// Defaults to every .sbrd under samples/, scribe/samples/ and app/core/tests/fuzz_regressions/.
// For each file a fresh instance renders it at t=0 and page 0, and the result must be a
// well-formed JSON view with an <svg>. A trap (a Rust panic in WASM is `unreachable`) or an
// out-of-memory fails the file. If app/core/target/release/examples/render_cli exists, the SVG is
// also compared byte for byte with the native renderer.
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const wasmPath = process.argv[2];
if (!wasmPath) { console.error("usage: node wasm_smoke.mjs scribe_core.wasm [paths...]"); process.exit(2); }
const mod = new WebAssembly.Module(fs.readFileSync(wasmPath));
const targets = process.argv.length > 3 ? process.argv.slice(3)
  : ["samples", "scribe/samples", "app/core/tests/fuzz_regressions"].map((p) => path.join(root, p));

function walk(p, out) {
  const st = fs.statSync(p);
  if (st.isDirectory()) for (const e of fs.readdirSync(p).sort()) walk(path.join(p, e), out);
  else if (p.endsWith(".sbrd")) out.push(p);
}
const files = [];
targets.forEach((t) => walk(t, files));

const native = path.join(root, "app/core/target/release/examples/render_cli");
const haveNative = fs.existsSync(native);
let ok = 0, same = 0, differ = [], bad = [];
for (const f of files) {
  const bytes = fs.readFileSync(f);
  try {
    const inst = new WebAssembly.Instance(mod, {});
    const core = inst.exports;
    const mem = () => new Uint8Array(core.memory.buffer);
    core.scribe_extra(0);
    const ip = core.scribe_in(bytes.length);
    mem().set(bytes, ip);
    const out = core.scribe_view(bytes.length, 0.0, 0);
    const len = new DataView(core.memory.buffer).getUint32(out, true);
    const view = JSON.parse(new TextDecoder().decode(mem().subarray(out + 4, out + 4 + len)));
    if (!view.svg.includes("<svg")) throw new Error("no <svg> in the view");
    ok++;
    if (haveNative) {
      const tmp = "/tmp/wasm_smoke.svg";
      execFileSync(native, [f, tmp], { stdio: "ignore", timeout: 60000 });
      if (fs.readFileSync(tmp, "utf8") === view.svg) same++; else differ.push(path.relative(root, f));
    }
  } catch (e) {
    bad.push(`${path.relative(root, f)}: ${String(e.message || e).slice(0, 120)}`);
  }
}
console.log(`${files.length} files: ${ok} rendered in WASM, ${bad.length} failed`);
if (haveNative) console.log(`WASM SVG identical to native: ${same} of ${ok}${differ.length ? "; differs: " + differ.slice(0, 10).join(", ") : ""}`);
bad.forEach((b) => console.log("FAIL", b));
process.exit(bad.length ? 1 : 0);
