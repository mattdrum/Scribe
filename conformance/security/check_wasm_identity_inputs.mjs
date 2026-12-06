// Test the packaged viewer presentation and receipt ABI against independent carried-byte answers.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";

const source = await readFile(new URL("./identity-kat.json", import.meta.url), "utf8");
const {vectors} = JSON.parse(source);
const {instance: {exports: wasm}} = await WebAssembly.instantiate(await readFile(process.argv[2]));
const magic = Buffer.from("89534352420d0a1a", "hex");
function call(bytes, invoke) {
  const input = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
  const output = invoke(bytes.length);
  const n = new DataView(wasm.memory.buffer).getUint32(output, true);
  return JSON.parse(Buffer.from(wasm.memory.buffer, output + 4, n).toString());
}
for (const row of vectors) {
  const bytes = Buffer.from(row.stream_hex, "hex");
  const doc = call(bytes, wasm.scribe_doc);
  assert.equal(doc.reject, null, row.name);
  assert.deepEqual(doc.chunks.map(chunk => chunk.type), ["H", "D"], row.name);
  assert.deepEqual(doc.chunks[1].ops, [["FILL", 1], ["STROKE", 0], ["RECT", [1, 2], 10, 8]], row.name);
  for (const carried of [bytes, Buffer.concat([magic, bytes])]) {
    const got = call(carried, n => wasm.scribe_refs(n, 1));
    assert.equal(got.error, null, row.name);
    assert.equal(got.digest, row.sha256, row.name);
    assert.equal(call(carried, n => wasm.scribe_refs(n, 0)).digest, null, row.name + ": partial transfer");
  }
  assert.equal(call(bytes.subarray(0, -1), n => wasm.scribe_refs(n, 1)).digest, null,
    row.name + ": missing final CRC byte");
}
console.log(`Fresh viewer WASM validated ${vectors.length} independent identity answers and partial/truncated admission.`);
