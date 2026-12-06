import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const root = new URL("../../", import.meta.url);
const study = new URL("docs/review/wp1/resubmit/", root);
const bytes = readFileSync(new URL("app/web/scribe_core.wasm", root));
const { instance: { exports: w } } = await WebAssembly.instantiate(bytes);
const rows = JSON.parse(readFileSync(new URL("measurements.json", study), "utf8"));
let count = 0;
for (const row of rows) {
  if (!row.file) continue;
  const src = readFileSync(new URL(row.file, study));
  assert.equal(src.length, row.bytes, row.file);
  const ptr = w.scribe_in(src.length);
  assert.ok(ptr, row.file);
  new Uint8Array(w.memory.buffer, ptr, src.length).set(src);
  const out = w.scribe_view(src.length, 0, 0);
  assert.ok(out, row.file);
  const length = new DataView(w.memory.buffer).getUint32(out, true);
  const view = JSON.parse(new TextDecoder().decode(new Uint8Array(w.memory.buffer, out + 4, length)));
  assert.ok(view.svg.startsWith("<svg"), row.file);
  assert.ok((view.svg.match(/<path\b/g) || []).length >= 10, row.file);
  assert.deepEqual(view.notices, [], row.file);
  count++;
}
assert.equal(count, 16);
console.log("Packaged WASM drew all 16 WP1 review sources without a notice.");
