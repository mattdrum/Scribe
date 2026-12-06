import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const {wire, invalid_text} = JSON.parse(readFileSync(new URL("./template-grid.json", import.meta.url), "utf8"));
const {instance: {exports: wasm}} = await WebAssembly.instantiate(readFileSync(process.argv[2]));

function exchange(bytes, operation) {
  const input = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
  const output = operation(bytes.length);
  const n = new DataView(wasm.memory.buffer).getUint32(output, true);
  return Buffer.from(new Uint8Array(wasm.memory.buffer, output + 4, n));
}

function card(slots) {
  const spec = {template: 1, by_ref: true, slots};
  return exchange(Buffer.from(JSON.stringify(spec)), wasm.scribe_card);
}

function view(bytes) {
  return JSON.parse(exchange(bytes, n => wasm.scribe_view(n, 0, 0)));
}

const empty = card({});
const doc = JSON.parse(exchange(empty, wasm.scribe_doc));
const reference = doc.chunks.find(chunk => chunk.type === "x" && chunk.ext_id === 67);
const drawings = new Set([view(empty).svg]);
for (const {grid, input = grid, slots_hex} of wire) {
  const hex = "0801" + slots_hex;
  reference.data.$hex = hex;
  const received = view(exchange(Buffer.from(JSON.stringify(doc)), wasm.scribe_encode));
  if (grid === null) {
    assert.ok(received.notices.some(note => note.includes("template grid is outside its defined range")), hex);
    continue;
  }
  assert.deepEqual(received.notices, [], grid);
  assert.ok(received.svg.startsWith("<svg") && !drawings.has(received.svg), grid);
  drawings.add(received.svg);
  const authored = JSON.parse(exchange(card({grid: input}), wasm.scribe_doc));
  assert.equal(authored.chunks.find(c => c.type === "x" && c.ext_id === 67).data.$hex, hex, grid);
}
for (const grid of invalid_text) {
  assert.match(card({grid}).toString(), /^ERR:.*grid/, grid);
}
console.log(`Production WASM template grids: ${wire.length} wire vectors and ${invalid_text.length} malformed inputs passed.`);

const headers = JSON.parse(readFileSync(new URL("../../spec/library/tplref-header-vectors.json", import.meta.url)));
for (const {name, spec, hex} of headers) {
  const card = exchange(Buffer.from(JSON.stringify(spec)), wasm.scribe_card);
  const doc = JSON.parse(exchange(card, wasm.scribe_doc));
  assert.equal(doc.chunks[1].data.$hex, hex, name);
  const view = JSON.parse(exchange(card, n => wasm.scribe_view(n, 0, 0)));
  assert.ok(view.svg.includes("<path"), name);
  assert.ok(view.notices.every(note => !note.includes("could not be read")), name);
}
console.log(`Production WASM optional TPLREF headers: ${headers.length} passed.`);

for (const [hex, damaged] of [["48001b00", true], ["080102ae050304feaa4c05", false]]) {
  const doc = {version: 1, caps: 0, libset: 1, form: "file", chunks: [
    {type: "H", w: 640, h: 408, bg: 0, ops: []},
    {type: "x", ext_id: 67, cmode: 0, data: {$hex: hex}, ops: []},
  ]};
  const card = exchange(Buffer.from(JSON.stringify(doc)), wasm.scribe_encode);
  assert.equal(JSON.parse(exchange(card, wasm.scribe_doc)).chunks[1].data.$hex, hex);
  const view = JSON.parse(exchange(card, n => wasm.scribe_view(n, 0, 0)));
  assert.equal(view.notices.some(message => message.includes("could not be read")), damaged, hex);
}
