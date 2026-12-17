import { test } from "node:test";
import assert from "node:assert/strict";
import { newDrawingDoc, objectOps, reflowText, textFlow } from "./model.js";

function drawing(runs) {
  const doc = newDrawingDoc();
  doc.chunks[0].ops = objectOps(200, 50, 0, [["TSIZE", 14], ["TALIGN", 5], ...runs]);
  return doc;
}

test("narrow frames split long words at grapheme boundaries and restore the source", () => {
  const source = "K2XYZ  e\u0301tude";
  const doc = drawing([["TEXT", [0, 0], source]]);
  assert.ok(reflowText(doc, "c0.o0", { width: 12 }));
  const lines = () => doc.chunks[0].ops.filter(op => op[0] === "TEXT").map(op => op[2]);
  assert.equal(lines().join(""), source);
  assert.ok(lines().includes("e\u0301"));
  assert.equal(textFlow(doc.chunks[0].ops).width, 12);
  assert.ok(reflowText(doc, "c0.o0", { width: 300 }));
  assert.deepEqual(lines(), [source]);
});

test("independent labels, manual breaks and composite drawings are never flattened", () => {
  const one = ["TEXT", [0, 0], "Top"];
  for (const runs of [[one, ["TEXT", [0, 22], "Bottom"]], [one, ["RECT", [0, 0], 5, 5]], [["TEXT", [0, 0], "two\nlines"]]]) {
    const doc = drawing(runs), before = structuredClone(doc);
    assert.equal(reflowText(doc, "c0.o0", { width: 10 }), false);
    assert.deepEqual(doc, before);
  }
});
