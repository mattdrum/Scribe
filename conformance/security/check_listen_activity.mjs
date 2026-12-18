// Listen activity: feed a synthetic FM bulletin transmission (4 data + 2 parity frames,
// data frame 2 lost, then a repeated frame) through the browser modem (fm.wasm) and the
// shared listen log (bulletin.wasm), and check the plain-English activity lines.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import initBulletin, { ListenActivity, transmit_frames } from "../../app/web/radio/bulletin.js";

const root = new URL("../../", import.meta.url);
await initBulletin({ module_or_path: readFileSync(new URL("app/web/radio/bulletin_bg.wasm", root)) });
const wasi = { fd_close: () => 8, fd_seek: () => 8, fd_write: () => 8 };
const { instance } = await WebAssembly.instantiate(readFileSync(new URL("app/web/radio/fm.wasm", root)), { wasi_snapshot_preview1: wasi });
const api = instance.exports;
api._initialize();
assert.equal(typeof api.scribe_fm_listen_events, "function", "fm.wasm exports the listen observations");

const document = new TextEncoder().encode("QSL de W1AW, Newington CT, FN31pr" + "x".repeat(260));
const packet = JSON.parse(transmit_frames(document, "W1AW/P", 9));
assert.equal(packet.frames.length, 4, "no parity in the browser transmit path");

// Encode each frame separately so one data frame can be dropped.
const modem = api.scribe_fm_modem_new();
const payload = api.malloc(170), call = api.malloc(16), length = api.malloc(4);
new Uint8Array(api.memory.buffer, call, 16).set(new TextEncoder().encode(packet.call + "\0"));
function encode(frame, lead) {
  new Uint8Array(api.memory.buffer, payload, 170).set(frame);
  const raw = api.scribe_fm_tx(modem, payload, frame.length, call, 1500, lead, 0, length);
  const n = new DataView(api.memory.buffer).getInt32(length, true);
  const pcm = new Int16Array(api.memory.buffer, raw, n).slice();
  api.scribe_fm_free_samples(raw);
  return pcm;
}
const silence = n => new Int16Array(n);
const stream = [silence(8000)];
for (const [n, i] of [0, 2, 3, 2].entries()) stream.push(encode(Uint8Array.from(packet.frames[i]), n === 0 ? 2 : 0));
stream.push(silence(8000 * 11));

const rx = api.scribe_fm_modem_new();
const pcmPtr = api.malloc(1440 * 2), msg = api.malloc(200), listenPtr = api.malloc(64 * 24);
const log = new ListenActivity();
const lines = [];
const progress = [];
function collect(json) {
  const out = JSON.parse(json);
  if (out.progress) {
    const p = out.progress;
    const line = `${p.state} ${p.received}+${p.rebuilt}/${p.needed} have ${p.have} [${p.slots.join(",")}]`;
    if (progress[progress.length - 1] !== line) progress.push(line);
  }
  for (const e of out.events) lines.push(e.text);
  return out.status;
}
let status = collect(log.start("Simulated input"));
for (const block of stream) {
  for (let at = 0; at < block.length; at += 1440) {
    const chunk = block.subarray(at, at + 1440);
    status = collect(log.audio(chunk)) || status;
    new Int16Array(api.memory.buffer, pcmPtr, 1440).set(chunk);
    const decoded = api.scribe_fm_rx(rx, pcmPtr, chunk.length, msg, 1);
    const memory = new DataView(api.memory.buffer);
    const heard = api.scribe_fm_listen_events(rx, listenPtr, 64);
    const bytes = new Uint8Array(api.memory.buffer);
    const callAt = p => new TextDecoder().decode(bytes.slice(p + 8, p + 24)).split("\0")[0].trim();
    for (let i = 0; i < heard; i++) {
      const kind = memory.getInt32(listenPtr + i * 24, true);
      status = collect(log.modem(kind, callAt(listenPtr + i * 24))) || status;
    }
    if (decoded) {
      const size = memory.getInt32(msg + 196, true);
      const mode = memory.getInt32(msg, true);
      const frame = bytes.slice(msg + 24, msg + 24 + size);
      status = collect(log.frame(callAt(msg), mode, frame)) || status;
    }
  }
}
console.log(lines.map(l => "  " + l).join("\n"));
assert.deepEqual(lines, [
  "Listening on Simulated input.",
  "Audio input is silent.",
  "Audio level ok.",
  "Synced to a frame from W1AW.",
  "Received part 1 of 4 from W1AW.",
  "Collecting from W1AW: 1 of 4 frames, 3 to go.",
  "Synced to a frame from W1AW.",
  "Received part 3 of 4 from W1AW.",
  "1 missing (part 2), no parity to repair.",
  "Collecting from W1AW: 2 of 4 frames, 2 to go.",
  "Synced to a frame from W1AW.",
  "Received part 4 of 4 from W1AW.",
  "Collecting from W1AW: 3 of 4 frames, 1 to go.",
  "Synced to a frame from W1AW.",
  "Received part 3 of 4 from W1AW. Duplicate ignored.",
  "Audio input is silent.",
  "No signal yet.",
]);
console.log(progress.map(l => "  progress: " + l).join("\n"));
assert.deepEqual(progress, [
  "listening 0+0/0 have 0 []",
  "receiving 1+0/4 have 1 [received,missing,missing,missing]",
  "receiving 2+0/4 have 2 [received,missing,received,missing]",
  "receiving 3+0/4 have 3 [received,missing,received,received]",
]);
console.log("Listen activity: browser modem observations, activity lines and progress passed.");

// Check the linked maximum on a fresh, disposable instance. grow() takes
// 64 KiB pages. Reaching the ceiling is allowed and crossing it must fail.
const { instance: fresh } = await WebAssembly.instantiate(
  readFileSync(new URL("app/web/radio/fm.wasm", root)), { wasi_snapshot_preview1: wasi });
const limit = 8 * 1024 * 1024;
const memory = fresh.exports.memory;
const pageSize = 65536;
assert.ok(api.memory.buffer.byteLength <= limit);
memory.grow((limit - memory.buffer.byteLength) / pageSize);
assert.equal(memory.buffer.byteLength, limit);
assert.throws(() => memory.grow(1), RangeError);
assert.equal(memory.buffer.byteLength, limit);
console.log("FM modem linear memory: ordinary run " + api.memory.buffer.byteLength + " bytes, maximum " + limit + " bytes.");
