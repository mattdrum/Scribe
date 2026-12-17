import fs from "node:fs";
import assert from "node:assert/strict";

const binary = process.argv[2] ?? "app/web/scribe_core.wasm";
const { instance: { exports: core } } = await WebAssembly.instantiate(fs.readFileSync(binary), {});

function decode(bytes) {
  const input = core.scribe_in(bytes.length);
  assert.notEqual(input, 0);
  new Uint8Array(core.memory.buffer, input, bytes.length).set(bytes);
  const output = core.scribe_doc(bytes.length);
  const n = new DataView(core.memory.buffer, output, 4).getUint32(0, true);
  return JSON.parse(new TextDecoder().decode(new Uint8Array(core.memory.buffer, output + 4, n)));
}

const boundary = core.scribe_input_max();
assert.equal(boundary, 4194304);
for (const reserve of [core.scribe_in, core.scribe_extra, core.scribe_region]) {
  assert.notEqual(reserve(1), 0);
  assert.notEqual(reserve(boundary), 0);
  assert.equal(reserve(boundary + 1), 0);
  assert.notEqual(reserve(1), 0);
}

const vectors = JSON.parse(fs.readFileSync(new URL("./table-admission.json", import.meta.url), "utf8"));
for (const test of vectors) {
  const doc = decode(Buffer.from(test.wire_hex, "hex"));
  assert.equal(doc.chunks.length, 2, test.name);
  assert.equal(doc.chunks[1].pass, 1, test.name);
  assert.deepEqual(doc.chunks[1].ops, [["NOP"]], test.name);
  assert.equal(doc.undecodable.length, 1, test.name);
  assert.equal(doc.undecodable[0][0], "D", test.name);
  assert.ok(doc.undecodable[0][1].endsWith(test.notice), test.name);
}
console.log("Shared TABLE admission, sibling retention and WASM input cap passed.");

const safeFailures = JSON.parse(fs.readFileSync(new URL("./receive-admission.json", import.meta.url), "utf8"));
for (const test of safeFailures) {
  const doc = decode(Buffer.from(test.wire_hex, "hex"));
  assert.equal(doc.chunks.length, 1, test.name);
  assert.deepEqual(doc.chunks[0].ops, [["NOP"]], test.name);
  assert.equal(doc.undecodable.length, 1, test.name);
  assert.match(doc.undecodable[0][1], /could not be decompressed/, test.name);
}

const { spawnSync } = await import("node:child_process");
const { fileURLToPath } = await import("node:url");
const generator = fileURLToPath(new URL("./make_receive_smoke.py", import.meta.url));
const normal = spawnSync(process.env.SCRIBE_PYTHON || "python3", [generator]);
assert.equal(normal.status, 0, normal.stderr?.toString());
const normalDoc = decode(normal.stdout);
assert.deepEqual(normalDoc.undecodable, []);
const draws = normalDoc.chunks.filter(chunk => chunk.type === "D");
assert.equal(draws.length, 2);
assert.equal(draws[0].ops[0][0], "TABLE");
assert.equal(draws[1].ops[0][0], "TABLE");
assert.equal(draws[1].ops[1][5][0][0], "REPEAT");
