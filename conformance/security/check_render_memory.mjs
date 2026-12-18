// Run after the Pages build. Check the actual optimized and packaged binaries.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as preview from "../../web/dist/pkg/scribe_preview.js";
import { boundedCore } from "../../web/dist/core.js";
import { preparePreview, readPreview } from "../../web/dist/file-preview.mjs";
import { guardRenderer } from "../../app/web/receive-input.mjs";

const read = path => readFileSync(new URL("../../" + path, import.meta.url));
const samples = JSON.parse(read("web/samples.json"));
const charts = JSON.parse(read("conformance/app/chart-cards.json"));
const cards = [
  ...samples.map(({id, path}) => [id, read(path)]),
  ...charts.map(({name, hex}) => [name, Buffer.from(hex, "hex")]),
];
const { instance } = await WebAssembly.instantiate(read("app/web/scribe_core.wasm"));
const viewer = guardRenderer(instance.exports);
const pages = preview.initSync({ module: read("web/dist/pkg/scribe_preview_bg.wasm") });

const workerApi = guardRenderer(boundedCore(preview));

function view(bytes) {
  const input = viewer.scribe_in(bytes.length);
  assert.ok(input);
  new Uint8Array(viewer.memory.buffer, input, bytes.length).set(bytes);
  const output = viewer.scribe_app_view(bytes.length, 0, 0);
  const buffer = viewer.memory.buffer;
  const length = new DataView(buffer).getUint32(output, true);
  return JSON.parse(Buffer.from(buffer, output + 4, length).toString());
}

for (const [name, bytes] of cards) {
  const result = view(bytes);
  assert.match(result.svg, /<svg\b/, name);
  // Exercise the same response budget as the disposable file worker. This
  // instance stays alive for the subsequent linear-memory check.
  const message = preparePreview(workerApi, bytes);
  const { view: first, account } = readPreview(message);
  assert.match(first.svg, /<svg\b/, name);
  assert.equal(account.bytes, bytes.byteLength, name);
  const transfer = message.doc.byteLength + message.view.byteLength + message.account.byteLength;
  const frame = preview.render_full(bytes);
  try {
    const rgba = frame.rgba;
    assert.ok(rgba.length > 0, name);
    assert.equal(rgba.length, 4 * frame.width * frame.height, name);
    console.log(name, "SVG bytes", Buffer.byteLength(result.svg), "RGBA bytes", rgba.length,
      "file preview bytes", transfer, "viewer memory", viewer.memory.buffer.byteLength, "Pages memory", pages.memory.buffer.byteLength);
  } finally {
    frame.free();
  }
}

// These test instances are finished. Grow only their address spaces and do
// not call Rust again. This also catches a maximum lost during optimization.
const limit = 512 * 1024 * 1024;
for (const [name, { memory }] of [["viewer", viewer], ["Pages", pages]]) {
  const used = memory.buffer.byteLength;
  assert.ok(used <= limit, name);
  memory.grow((limit - used) / 65536);
  assert.equal(memory.buffer.byteLength, limit, name);
  assert.throws(() => memory.grow(1), RangeError, name);
  assert.equal(memory.buffer.byteLength, limit, name);
}
