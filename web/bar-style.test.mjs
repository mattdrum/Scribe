import test from "node:test";
import assert from "node:assert/strict";
import { decodeBarStyle, encodeBarStyle, MAX_STYLE_BYTES } from "./bar-style.mjs";

const series = [{ name: "Private series", vals: [1234, 5678] }, { name: "Second", vals: [9876] }];
const settings = {
  min: 0, max: 10000, step: 2500, grid: false, legend: true, ascii: true,
  colours: [[1, 2, 3], [222, 111, 55]],
  labels: new Map([
    [1, { caption: "A–B\nNext", annotations: ["label · 2", ""] }],
    [0, { caption: "", annotations: ["", "first"] }],
  ]),
};
const bytes = encodeBarStyle(series, settings, 1);

test("styles preserve typed text and series order independently of names or samples", () => {
  const data = JSON.parse(new TextDecoder().decode(bytes));
  assert.deepEqual(data.seriesLengths, [2, 1]);
  assert.deepEqual(data.colours, ["#010203", "#de6f37"]);
  assert.deepEqual(data.labels.map(l => l.point), [2, 1]);
  assert.doesNotMatch(JSON.stringify(data), /Private series|Second|1234|5678|9876/);
  const changed = [{ vals: [7, 9] }, { vals: [11] }];
  const loaded = decodeBarStyle(bytes, changed);
  assert.deepEqual(loaded, { ...settings, point: 1 });
  assert.deepEqual(encodeBarStyle(changed, loaded, loaded.point), bytes);
  assert.throws(() => decodeBarStyle(bytes, changed.reverse()), /same number/);
});

test("only supported controls and distinct in-range label rows can be loaded", () => {
  const valid = JSON.parse(new TextDecoder().decode(bytes));
  const [label] = valid.labels;
  for (const override of [
    { type: "other" }, { version: 2 }, { point: 0 }, { point: 3 }, { point: 1.5 },
    { grid: 1 }, { ascii: "false" }, { legend: null }, { min: "0" }, { max: null }, { step: [] },
    { colours: ["#abcdef"] }, { colours: ["red", "#222222"] }, { colours: ["#ffffff00", "#123456"] },
    { labels: [null] }, { labels: [label, label] }, { labels: [{ ...label, point: 3 }] },
    { labels: [{ ...label, caption: "x".repeat(257) }] },
    { labels: [{ ...label, annotations: ["x"] }] },
    { labels: [{ ...label, annotations: ["1\n2", ""] }] },
  ]) {
    const data = new TextEncoder().encode(JSON.stringify({ ...valid, ...override }));
    assert.throws(() => decodeBarStyle(data, series), /valid Scribe/);
  }
  assert.throws(() => decodeBarStyle(new Uint8Array([255]), series), /valid Scribe/);
  assert.throws(() => decodeBarStyle(new Uint8Array(MAX_STYLE_BYTES + 1), series), /valid Scribe/);
});
