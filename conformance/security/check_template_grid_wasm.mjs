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
  assert.equal(doc.chunks.find(c => c.type === "x" && c.ext_id === 67).data.$hex, hex, name);
  const view = JSON.parse(exchange(card, n => wasm.scribe_view(n, 0, 0)));
  assert.ok(view.svg.includes("<path"), name);
  assert.ok(view.notices.every(note => !note.includes("could not be read")), name);
}
console.log(`Production WASM optional TPLREF headers: ${headers.length} passed.`);

function viewReference(hex) {
  const doc = {version: 1, caps: 0, libset: 1, form: "file", chunks: [
    {type: "H", w: 640, h: 408, bg: 0, ops: []},
    {type: "x", ext_id: 67, cmode: 0, data: {$hex: hex}, ops: []},
  ]};
  const card = exchange(Buffer.from(JSON.stringify(doc)), wasm.scribe_encode);
  assert.equal(JSON.parse(exchange(card, wasm.scribe_doc)).chunks.find(c => c.type === "x" && c.ext_id === 67).data.$hex, hex);
  return JSON.parse(exchange(card, n => wasm.scribe_view(n, 0, 0)));
}

for (const [hex, damaged] of [["48001b00", true], ["080102ae050304feaa4c05", false]]) {
  const view = viewReference(hex);
  assert.equal(view.notices.some(message => message.includes("could not be read")), damaged, hex);
}

const fallbacks = JSON.parse(readFileSync(new URL("../../spec/library/receiver-fallback-vectors.json", import.meta.url)));
for (const {name, hex, extras, note} of fallbacks) {
  const view = viewReference(hex);
  assert.ok(view.svg.includes("<path"), name);
  assert.deepEqual(view.extra_fields.map(({id, label, value}) => [id, label, value]), extras, name);
  if (note) assert.ok(view.notices.some(message => message.includes(note)), name);
  else assert.deepEqual(view.notices, [], name);
}
console.log(`Production WASM receiver fallbacks: ${fallbacks.length} passed.`);

// Unknown templates add a marked warning banner over the selected drawing.
function artwork(svg) {
  return svg.replace(/<path\b[^>]* class="scribe-notice"[^>]*\/>/g, "");
}

const families = JSON.parse(readFileSync(new URL("../../spec/library/family-fallback-vectors.json", import.meta.url)));
for (const {name, hex, template, style} of families) {
  const actual = viewReference(hex);
  // A global spare with non-QSL slots uses the generic label/value drawing.
  const id = template ?? 240;
  const idBytes = id < 128 ? [id] : [(id & 127) | 128, id >> 7];
  const header = style ? [0x18, ...idBytes, style] : [0x08, ...idBytes];
  const direct = viewReference(Buffer.from([...header, 1, 0x4c, 5]).toString("hex"));
  assert.ok(actual.notices.some(message => message.includes("default layout")), name);
  assert.equal(artwork(actual.svg), artwork(direct.svg), name);
  assert.deepEqual(actual.extra_fields, direct.extra_fields, name);
}
console.log(`Production WASM family fallback vectors: ${families.length} passed.`);
