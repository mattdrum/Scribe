import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import initBulletin, { BulletinReceiver, transmit_frames } from "../../app/web/radio/bulletin.js";
import { prepareScore, previewDuration, previewFps, scheduleScore } from "../../app/web/audio.js";
import { checkFmFrame } from "../../app/web/radio/receiver.js";
import { checkTileImage } from "../../app/web/basemap.js";
import { MAX_REASSEMBLY_PARTS, addBoundedBytes, cacheExampleCatalog, checkPartCount, checkPartIndex, boundedCaptureSize, prefixInputBytes, checkBase64Size, checkUtf8Size, readBase64Bytes, readFileBytes, readResponseBytes } from "../../app/web/receive-input.mjs";

const value = Uint8Array.of(1, 2, 3);
assert.deepEqual(readBase64Bytes("AQID", 3), value);
assert.deepEqual(readBase64Bytes("AQID\n", 3), value);
assert.throws(() => readBase64Bytes("AQID", 2), /receive limit/);
// FM adds the eight-byte SCRB file prefix after opening a bare stream.
assert.doesNotThrow(() => checkBase64Size("AQID", 11 - 8));
assert.throws(() => checkBase64Size("AQID", 10 - 8), /receive limit/);

assert.equal(checkUtf8Size("é🙂", 6), 6);
assert.throws(() => checkUtf8Size("é🙂", 5), /receive limit/);

let opened = false;
await assert.rejects(readFileBytes({ size: 4, arrayBuffer() { opened = true; } }, 3), /receive limit/);
assert.equal(opened, false);
assert.deepEqual(await readFileBytes(new Blob([value]), 3), value);

function response(parts, length) {
  let index = 0;
  return new Response(new ReadableStream({ pull(controller) {
    if (index === parts.length) controller.close();
    else controller.enqueue(parts[index++]);
  } }), { headers: length == null ? {} : { "Content-Length": length } });
}
assert.deepEqual(await readResponseBytes(response([value.subarray(0, 1), value.subarray(1)]), 3), value);
await assert.rejects(readResponseBytes(response([value, value.subarray(0, 1)]), 3), /receive limit/);
await assert.rejects(readResponseBytes(response([value], "4"), 3), /receive limit/);
console.log("Host ingress: file, base64, and streamed response size checks passed.");

assert.doesNotThrow(() => checkPartCount(MAX_REASSEMBLY_PARTS));
assert.throws(() => checkPartCount(MAX_REASSEMBLY_PARTS + 1), /part count/);
assert.doesNotThrow(() => checkPartIndex(1, 2));
assert.throws(() => checkPartIndex(2, 2), /part index/);
assert.equal(addBoundedBytes(2, 3, 5), 5);
assert.throws(() => addBoundedBytes(2, 3, 4), /receive limit/);
checkFmFrame({ call: "N0SIM", mode: 16, payload: value });
assert.throws(() => checkFmFrame({ call: "N0SIM", mode: 16, payload: new Uint8Array(171) }), /receive limit/);

// Exercise the checked-in WASM transport with a small, ordinary multipart
// document. Frame generation is in memory; no audio or radio is involved.
await initBulletin({ module_or_path: await readFile(new URL("../../app/web/radio/bulletin_bg.wasm", import.meta.url)) });
const document = Uint8Array.from({ length: 100 }, (_, index) => index);
const { frames } = JSON.parse(transmit_frames(document, "N0SIM", 7));
assert.equal(frames.length, 2);
const collector = new BulletinReceiver();
try {
  const first = Uint8Array.from(frames[0]);
  const last = Uint8Array.from(frames[1]);
  assert.equal(JSON.parse(collector.frame("N0SIM", 16, first)).collecting, true);
  assert.equal(JSON.parse(collector.frame("N0SIM", 16, first)).collecting, true);
  const competing = JSON.parse(transmit_frames(new Uint8Array(170), "N0SIM", 7)).frames;
  assert.equal(competing.length, 3);
  assert.throws(() => collector.frame("N0SIM", 16, Uint8Array.from(competing[0])), /conflicting bulletin frame geometry/);
  assert.deepEqual(JSON.parse(collector.frame("N0SIM", 16, last)).document, Array.from(document));
} finally {
  collector.free();
}

const scope = "https://example.test/viewer/";
const cat = JSON.stringify([{file: "card.sbrd", thumb: "small.png"}, {file: "card.sbrd"}]);
const files = new Map([
  ["catalog.json", cat],
  ["card.sbrd", Uint8Array.of(1, 2, 3)],
  ["small.png", Uint8Array.of(4, 5)],
]);
const fetcher = async (url, options) => {
  assert.equal(options.redirect, "error");
  const file = files.get(url.replace(scope + "examples/", ""));
  assert.notEqual(file, undefined);
  return new Response(file, { headers: {"Content-Type": "application/octet-stream"} });
};
const saved = new Map();
const cache = { async put(url, data) { saved.set(url, await data.arrayBuffer()); } };
await cacheExampleCatalog(cache, scope, {fetcher, totalLimit: cat.length + 5});
assert.equal(saved.size, 3); // Duplicate card URL charged and cached once.
assert.equal(saved.get(scope + "examples/card.sbrd").byteLength, 3);
saved.clear();
await assert.rejects(
  cacheExampleCatalog(cache, scope, {fetcher, totalLimit: cat.length + 4}), /receive limit/,
);
assert.equal(saved.size, 2); // Over-budget file never handed to cache.put.
assert.equal(saved.has(scope + "examples/small.png"), false);
saved.clear();
await assert.rejects(
  cacheExampleCatalog(cache, scope, {fetcher, fileLimit: cat.length - 1}), /receive limit/,
);
assert.equal(saved.size, 0);
console.log("Host ingress: multipart guard, radio bridge and bounded offline catalog passed.");

// Only bounded, ordinary fixtures; assertions also exercise the framing/capture admission policy.
const magic = Uint8Array.of(137, 83, 67, 82, 66, 13, 10, 26);
assert.deepEqual(prefixInputBytes(magic, value, 11), Uint8Array.of(...magic, ...value));
assert.throws(() => prefixInputBytes(magic, value, 10), /receive limit/);
assert.deepEqual(boundedCaptureSize(640, 480), [640, 480]);
assert.deepEqual(boundedCaptureSize(1920, 1080), [1280, 720]);
assert.deepEqual(boundedCaptureSize(1080, 1920), [720, 1280]);
assert.equal(boundedCaptureSize(0, 1080), null);

const tiles = {
  "image/png": "iVBORw0KGgoAAAANSUhEUgAAAAIAAAADCAIAAAA2iEnWAAAAFElEQVR42mNkZudmYGBgYmBgQFAAAdsAGxjWdyUAAAAASUVORK5CYII=",
  "image/jpeg": "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAADAAIDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAf/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFAEBAAAAAAAAAAAAAAAAAAAAAv/EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAMAwEAAhEDEQA/AIKAYv/Z",
  "image/webp": "UklGRioAAABXRUJQVlA4IB4AAABwAQCdASoCAAMAAUAmJZwCdAFAAAD+/PiqFLMAAAA=",
};
for (const [type, tile] of Object.entries(tiles)) {
  assert.doesNotThrow(() => checkTileImage(Buffer.from(tile, "base64"), type));
}
assert.throws(() => checkTileImage(Buffer.from(tiles["image/png"], "base64"), "image/jpeg"), /map tile/);
console.log("Host ingress: framed bytes, QR capture, and ordinary static map tile formats passed.");

// Two ordinary clips, then exercise independent local host preview limits.
const notes = [["TEMPO", 120], ["TPQ", 4], ["TONE", 0, 440, 4, 255, 0]];
const score = prepareScore([notes, [["START", 100], ...notes]]);
assert.equal(score.duration, 1.5);
assert.deepEqual(score.events.map(event => event.start), [0, 1]);
const one = prepareScore([notes, notes], null, { maxEvents: 1 });
assert.equal(one.events.length, 1);
assert.equal(one.limited, true);
const short = prepareScore([notes], null, { maxSeconds: 0.25 });
assert.equal(short.events.length, 0);
assert.equal(short.limited, true);
const tiny = prepareScore([notes], null, { maxWork: 2 });
assert.equal(tiny.events.length, 0);
assert.equal(tiny.limited, true);
const linked = prepareScore([[["START_KEY", 7, 0, 1], ...notes]],
  { chunks: [{ type: "A", ops: [["TRACK", 7, 0, 0, [[0], [45]]]] }] });
assert.equal(linked.events[0].start, 0.45);
const starts = [];
const param = { setValueAtTime() {}, exponentialRampToValueAtTime() {}, linearRampToValueAtTime() {} };
scheduleScore(score, {
  createOscillator: () => ({ connect() {}, stop() {}, frequency: param, start(t) { starts.push(t); } }),
  createGain: () => ({ connect() {}, gain: param }),
}, 2);
assert.deepEqual(starts, [2, 3]);
assert.equal(previewFps(144), 24);
assert.equal(previewFps(10), 10);
assert.equal(previewDuration(Infinity), 0);
assert.equal(previewDuration(601), 600);
console.log("Host preview: bounded score planning, audio scheduling, and timeline rate passed.");
