// Presentation smoke test only: the viewer does not implement the receipt-ID store.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";

const source = await readFile(new URL("./identity-kat.json", import.meta.url), "utf8");
const {vectors} = JSON.parse(source);
const {instance: {exports: wasm}} = await WebAssembly.instantiate(await readFile(process.argv[2]));
for (const row of vectors) {
  const bytes = Buffer.from(row.stream_hex, "hex");
  const input = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
  const output = wasm.scribe_doc(bytes.length);
  const n = new DataView(wasm.memory.buffer).getUint32(output, true);
  const doc = JSON.parse(Buffer.from(wasm.memory.buffer, output + 4, n).toString());
  assert.equal(doc.reject, null, row.name);
  assert.deepEqual(doc.chunks.map(chunk => chunk.type), ["H", "D"], row.name);
  assert.deepEqual(doc.chunks[1].ops, [["FILL", 1], ["STROKE", 0], ["RECT", [1, 2], 10, 8]], row.name);
}
console.log(`Fresh viewer WASM parsed ${vectors.length} identity header vectors; digest admission was not tested in WASM.`);
