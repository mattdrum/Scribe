import test from "node:test";
import assert from "node:assert/strict";
import { boxes, objectOps } from "./model.js";

function labelsOf(doc, page = 0, hidden = new Set()) {
  const labels = [];
  boxes(doc, { labels, page, hidden });
  return labels;
}

test("a grouped field uses its Designer name and follows its transform without changing the drawing", () => {
  const doc = { names: { "c0.o0": "Destination" }, chunks: [{ type: "D",
    ops: objectOps(72, 54, 0, [["TSIZE", 16], ["TALIGN", 5], ["FIELD", [2, 4], 3]]) }] };
  const before = structuredClone(doc);
  assert.deepEqual(labelsOf(doc), [{
    label: "Destination", x: 2, y: 4, align: 5, size: 16, matrix: [1, 0, 0, 1, 72, 54],
  }]);
  assert.deepEqual(labelsOf(doc, 0, new Set(["c0.o0"])), []);
  assert.deepEqual(doc, before);
});

test("table labels use headers or adjacent captions and skip populated bindings", () => {
  const doc = { chunks: [{ type: "T", tid: 1, tcrc: 12, ops: [
    ["TABLE", [0, 10], [1, [90, 90], 30, [["Call", "UTC"], [["F", 0], ["F", 1]]]]],
    ["TABLE", [0, 80], [0, [90, 90], 30, [["Subject", ["F", 2]]]]],
    ["FIELD", [20, 120], 3],
  ] }, { type: "F", tid: 1, tcrc: 12, values: ["W1AW", "", ""] }] };
  assert.deepEqual(labelsOf(doc).map(row => row.label), ["UTC", "Subject", "Unnamed field"]);
  doc.chunks[1].tcrc++;
  assert.deepEqual(labelsOf(doc).map(row => row.label), ["Call", "UTC", "Subject", "Unnamed field"]);
});

test("page changes and hidden layers limit the overlay", () => {
  const doc = { chunks: [{type: "G", page: 3}, {type: "D", ops: [["FIELD", [1, 2], 0]]}] };
  assert.deepEqual(labelsOf(doc), []);
  assert.deepEqual(labelsOf(doc, 3, new Set([1])), []);
  assert.equal(labelsOf(doc, 3)[0].label, "Unnamed field");
});
