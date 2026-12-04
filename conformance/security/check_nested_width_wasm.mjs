import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const rows = JSON.parse(readFileSync(new URL("./nested-width.json", import.meta.url), "utf8"));
const {instance: {exports: wasm}} = await WebAssembly.instantiate(readFileSync(process.argv[2]));
for (const row of rows) {
  const bytes = Buffer.from(row.wire_hex, "hex");
  const input = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
  const output = wasm.scribe_doc(bytes.length);
  const n = new DataView(wasm.memory.buffer).getUint32(output, true);
  const doc = JSON.parse(Buffer.from(wasm.memory.buffer, output + 4, n).toString());
  assert.equal(doc.reject, null, row.name);
  assert.deepEqual(doc.chunks[1].ops, [
    ["REPEAT", 1, 0, 0, 0, Array.from({length: row.inner_ops}, () => ["NOP"])],
    ["RECT", [1, 1], 2, 2],
  ], row.name);
}
console.log(`Production WASM nested length vectors: ${rows.length} passed.`);
