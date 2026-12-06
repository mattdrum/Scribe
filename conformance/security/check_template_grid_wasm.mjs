import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const rows = JSON.parse(readFileSync(new URL("./template-grid.json", import.meta.url), "utf8"));
const {instance: {exports: wasm}} = await WebAssembly.instantiate(readFileSync(process.argv[2]));

function exchange(bytes, operation) {
  const input = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
  const output = operation(bytes.length);
  const n = new DataView(wasm.memory.buffer).getUint32(output, true);
  return Buffer.from(new Uint8Array(wasm.memory.buffer, output + 4, n));
}

// Ordinary by-reference cards exercise the shipped authoring and viewer ABIs.
const valid = rows.filter(row => row.grid !== null);
const outputs = new Set();
function render(grid) {
  const spec = {template: 1, by_ref: true, slots: grid ? {grid} : {}};
  const card = exchange(Buffer.from(JSON.stringify(spec)), wasm.scribe_card);
  const view = JSON.parse(exchange(card, n => wasm.scribe_view(n, 0, 0)).toString());
  assert.deepEqual(view.notices, [], grid);
  assert.ok(view.svg.startsWith("<svg"), grid);
  return view.svg;
}
outputs.add(render(null));
for (const {grid} of valid) {
  const svg = render(grid);
  assert.ok(!outputs.has(svg), `grid did not render distinctly: ${grid}`);
  outputs.add(svg);
}
console.log(`Production WASM template grid boundary cards: ${valid.length} passed.`);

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

function viewReference(hex) {
  const doc = {version: 1, caps: 0, libset: 1, form: "file", chunks: [
    {type: "H", w: 640, h: 408, bg: 0, ops: []},
    {type: "x", ext_id: 67, cmode: 0, data: {$hex: hex}, ops: []},
  ]};
  const card = exchange(Buffer.from(JSON.stringify(doc)), wasm.scribe_encode);
  assert.equal(JSON.parse(exchange(card, wasm.scribe_doc)).chunks[1].data.$hex, hex);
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
