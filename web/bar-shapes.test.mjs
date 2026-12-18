import test from "node:test";
import assert from "node:assert/strict";
import { barCard, barPieces, defaultBarAxis } from "./bar-shapes.mjs";

const chart = ["CHART", [-300, -150], 600, 300, 7, 17];
const one = vals => [{ name: "Reports", vals }];
const measure = (text, size) => text.length * size * 0.8;
const layout = (series, options = {}, frame = chart) =>
  barPieces(frame, { series }, {
    ...defaultBarAxis(series), grid: true, legend: false, labels: new Map(),
    colours: [[21, 125, 129], [188, 77, 33]], ...options,
  }, (r, g, b) => r + g + b, measure);
const commands = (pieces, name) => pieces.filter(p => p.at(-1)[0] === name).map(p => p.at(-1));
const texts = pieces => commands(pieces, "TEXT").map(op => op[2]);

test("chart-only copies use local coordinates, visible labels and a fresh palette", () => {
  const series = one([1, 3]);
  const options = {
    ...defaultBarAxis(series), grid: true, legend: false, labels: new Map(),
    colours: [[21, 125, 129]], dark: true,
  };
  const paper = { slot: 90, r: 21, g: 35, b: 49, a: 255 };
  const doc = barCard(chart, { series }, options, paper, measure);
  const [header, drawing] = doc.chunks;
  assert.deepEqual(doc.chunks.map(c => c.type), ["H", "D"]);
  assert.equal(header.bg, 49);
  assert.deepEqual(header.ops, [["COLOR", 48, 21, 35, 49], ["COLOR", 49, 21, 125, 129]]);
  assert.deepEqual(drawing.ops.filter(op => op[0] === "FILL"), [["FILL", 50]]);
  assert.ok(drawing.ops.some(op => op[0] === "TCOLOR" && op[1] === 2));
  assert.ok(!JSON.stringify(doc).includes("Reports")); // Hidden legend.
  for (const [name, pos] of drawing.ops) if (["MOVE", "LINE", "RECT", "TEXT"].includes(name)) {
    assert.ok(pos[0] >= 0 && pos[0] <= header.w && pos[1] >= 0 && pos[1] <= header.h);
  }
  const plain = barCard(chart, { series }, { ...options, dark: false }, { kind: "PATTERN" }, measure);
  assert.equal(plain.chunks[0].bg, 0);
  assert.deepEqual(plain.chunks[0].ops, [["COLOR", 48, 21, 125, 129]]);
});

test("22 bars have a fixed range, full ticks, a highlighted peak label and two caption lines", () => {
  const series = one([4,6,5,8,12,10,13,9,7,5,8,14,18,16,21,24,29,19,13,12,7,9]);
  const before = structuredClone(series);
  const labels = new Map([[16, { caption: "Nov 27\nPeak day", annotations: ["29 reports, Nov. 27"] }]]);
  assert.deepEqual(defaultBarAxis(series), { min: 0, max: 30, step: 10 });
  const pieces = layout(series, { labels });
  const bars = commands(pieces, "RECT");
  assert.equal(bars.length, 22);
  assert.equal(bars[16][3], Math.max(...bars.map(b => b[3])));
  assert.deepEqual(texts(pieces), ["0", "10", "20", "30", "29 reports, Nov. 27", "Nov 27", "Peak day"]);
  assert.equal(commands(pieces, "LINE").length - commands(layout(series, { grid: false }), "LINE").length, 3);
  const [, tip, first, second] = commands(pieces, "TEXT").slice(-4).map(op => op[1]);
  assert.ok(tip[1] < bars[16][1][1]);
  assert.equal(first[0], second[0]);
  assert.ok(second[1] > first[1]);
  assert.equal(bars[0][3] + bars[0][1][1], bars[16][3] + bars[16][1][1]);
  assert.deepEqual(series, before);
});

test("decimal ticks, series paints, legend, zero and negative bars", () => {
  const series = [...one([0.3, -0.1, 0]), { name: "Other", vals: [0.1, 0.2, -0.2] }];
  const pieces = layout(series, { min: -0.2, max: 0.3, step: 0.1, legend: true });
  assert.deepEqual(texts(pieces), ["-0.2", "-0.1", "0", "0.1", "0.2", "0.3", "Reports", "Other"]);
  const bars = commands(pieces, "RECT");
  assert.equal(bars.length, 7); // Five non-zero bars and two legend swatches.
  assert.equal(bars[0][1][1] + bars[0][3], bars[1][1][1]);
  assert.deepEqual(pieces.filter(p => p.at(-1)[0] === "RECT").map(p => p[1][1]), [275,275,298,298,298,275,298]);
  assert.equal(commands(layout(one([0])), "RECT").length, 0);
  assert.equal(defaultBarAxis(one([-2, -5])).max, 0);
});

test("invalid ranges, missing marks, excess text and collisions are rejected before conversion", () => {
  const series = one([1, 2]);
  const check = (options, expected) => assert.throws(() => layout(series, options), expected);
  for (const step of [0, -1, Infinity, null]) check({ step }, /positive/);
  check({ min: 1 }, /zero/);
  check({ max: 1 }, /all data/);
  check({ min: 0, max: 4, step: 1.5 }, /evenly/);
  check({ min: 0, max: 64, step: 1 }, /64 ticks/);
  const label = (caption, annotations = [], index = 0) => ({ labels: new Map([[index, { caption, annotations }]]) });
  check(label("x\ny\nz"), /two lines/);
  check(label("x", [], 2), /existing point/);
  check(label("", ["", "absent"]), /bar with a value/);
  check(label("a".repeat(2050)), /UTF-8/);
  check(label("a".repeat(100)), /overlap/);
  check({ labels: new Map([0, 1].map(i => [i, { caption: "Nearby caption".repeat(3), annotations: [] }])) }, /overlap/);
  assert.throws(() => layout(one([])), /values/);
  assert.throws(() => layout(one(Array(1025).fill(1))), /too large/);
  assert.throws(() => layout(series, {}, ["CHART", [0, 0], 8, 12, 1, 17]), /Enlarge/);
});

test("64 tick labels and 64 captions fit a large frame, excess labels fail", () => {
  const frame = ["CHART", [0, 0], 3000, 2400, 7, 17];
  const series = one(Array(65).fill(42));
  const labels = new Map(Array.from({ length: 64 }, (_, i) => [i, { caption: String(i), annotations: [] }]));
  const options = { min: 0, max: 63, step: 1, labels };
  assert.equal(texts(layout(series, options, frame)).length, 128);
  labels.set(64, { caption: "64", annotations: [] });
  assert.throws(() => layout(series, options, frame), /64 X captions/);
});

test("negative annotations go below the tip, optional substitutions leave the label source unchanged", () => {
  const labels = new Map([[0, { caption: "A–B", annotations: ["Low · -4"] }]]);
  const pieces = layout(one([-4]), { labels, dark: true, ascii: true });
  const [, [, y], , height] = commands(pieces, "RECT")[0];
  const note = pieces.find(p => p.at(-1)[2] === "Low . -4");
  assert.ok(note.at(-1)[1][1] > y + height);
  assert.deepEqual(note.at(-2), ["TCOLOR", 2]);
  assert.ok(texts(pieces).includes("A-B"));
  assert.equal(labels.get(0).caption, "A–B");
});
