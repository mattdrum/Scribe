import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { prepareScore } from "../app/web/audio.js";
import { newDrawingDoc } from "./model.js";
import { appendClip, tuneOps, toneOps } from "./audio-picker.mjs";
import { tunes } from "./tune-catalog.mjs";

const wasm = readFileSync(new URL("../app/web/scribe_core.wasm", import.meta.url));
const { instance } = await WebAssembly.instantiate(wasm, {});
const core = instance.exports;
function call(fn, data, ...params) {
  const at = core.scribe_in(data.length);
  new Uint8Array(core.memory.buffer).set(data, at);
  const ptr = fn(data.length, ...params);
  const length = new DataView(core.memory.buffer).getUint32(ptr, true);
  const out = Buffer.from(new Uint8Array(core.memory.buffer, ptr + 4, length));
  if (out.subarray(0, 4).toString() === "ERR:") throw Error(out.toString());
  return out;
}

test("every library clip plays after save and air encoding", () => {
  assert.equal(tunes.length, 100);
  assert.equal(new Set(tunes.map(t => t.id)).size, tunes.length);
  for (const tune of tunes) {
    const doc = newDrawingDoc();
    const ops = tuneOps(tune);
    appendClip(doc, ops);
    const score = prepareScore([ops]);
    assert.ok(score.events.length && score.duration > 0 && !score.limited, tune.title);
    for (const encoder of [core.scribe_encode, core.scribe_encode_for_air]) {
      const bytes = call(encoder, Buffer.from(JSON.stringify(doc)));
      const receiver = JSON.parse(call(core.scribe_app_view, bytes, 0, 0));
      assert.deepEqual(prepareScore(receiver.audio), score, tune.title);
    }
  }
});

test("tempo changes are local to the inserted clip, including non-default tick grids", () => {
  const tune = tunes.find(t => t.tpq === 12);
  const initial = prepareScore([tuneOps(tune)]);
  const slow = prepareScore([tuneOps(tune, tune.tempo / 2)]);
  assert.equal(slow.duration, initial.duration * 2);
  assert.deepEqual(prepareScore([tuneOps(tune)]), initial);
});

test("a tone has its own clock and preserves an earlier clip", () => {
  const doc = newDrawingDoc();
  appendClip(doc, [["TEMPO", 60], ["CW", 0, 20, 700, 180, "73"]]);
  const first = structuredClone(doc.chunks.at(-1));
  appendClip(doc, toneOps(880, 750, 60, 2));
  assert.deepEqual(doc.chunks.at(-2), first);
  assert.ok(doc.caps & 8);
  const bytes = call(core.scribe_encode, Buffer.from(JSON.stringify(doc)));
  const { audio } = JSON.parse(call(core.scribe_app_view, bytes, 0, 0));
  assert.equal(audio.length, 2);
  const [event] = prepareScore([audio[1]]).events;
  assert.equal(event.freq, 880);
  assert.equal(event.dur, 0.75);
  assert.equal(event.type, "triangle");
  assert.ok(event.gain > 0);
});
