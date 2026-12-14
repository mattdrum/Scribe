import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { wrapStyledPrimitive } from "./model.js";
import vectors from "../spec/vectors/paints.json" with { type: "json" };
import { definedSlots, gradientAngle, gradientGeometry, nextFreeSlot, planPaints, resolvePaint } from "./document-colors.js";
import { pickerColour, pickerSpec, transformFromPfx, writeGroupFill, editedTransformPfx, pfxFor, previewDoc, pushRecentTexture, recentTextures, textureGroups, texturePlan } from "./texture-fills.mjs";

const oak = { kind: "texture", preset: 1 };
const docWith = ops => ({ canvas: { w: 64, h: 40, ops } });

test("all presets and hatch styles have selectable entries", () => {
  const groups = textureGroups();
  assert.equal(groups.slice(0, -2).flatMap(g => g.items).length, 127);
  assert.deepEqual(groups.slice(-2).map(g => g.name), ["Hatch", "Gradients"]);
  assert.deepEqual(groups.at(-2).items.map(s => s.style), [0, 1, 2, 3, 4, 5, 6, 7, 8]);
  for (const item of groups.flatMap(g => g.items)) assert.equal(texturePlan(null, item).ops.length, 1);
});

test("default texture emits only a TEXTURE definition, resolves its average and reuses its slot", () => {
  const { ops, slot, pfx } = texturePlan(null, oak);
  assert.deepEqual(ops, [["TEXTURE", 48, 1, {}]]);
  assert.equal(slot, 48);
  assert.equal(pfx, null);
  const doc = docWith(ops);
  assert.equal(nextFreeSlot(doc), 49);
  assert.deepEqual(texturePlan(doc, oak), { ops: [], slot: 48, pfx: null });
  assert.equal(definedSlots(doc).get(48).preset, 1);
  assert.deepEqual(resolvePaint(doc, 49), { none: false, css: "#cea56d", title: "oak · slot 48", texture: { kind: "texture", preset: 1, opts: {} } });
});

test("scale uses one scoped PFX on the raw slot and inherits sy from sx", () => {
  const spec = { ...oak, scalePct: 150 };
  const doc = previewDoc(spec);
  assert.deepEqual(doc.canvas.ops, [["TEXTURE", 48, 1, {}]]);
  assert.deepEqual(doc.chunks[0].ops, [["STROKE", 0], ["FILL", 49], ["PFX", 48, 20, 384], ["RECT", [0, 0], 64, 40]]);
  assert.equal(pfxFor(48, { ox: 0, oy: 0, angleDeg: 360, scalePct: 100 }), null);
  assert.deepEqual(pfxFor(48, { ox: -3, oy: 2, angleDeg: 30 }), ["PFX", 48, 19, -3, 2, 85]);
});

test("a drawing-local definition reserves a slot but cannot supply an earlier object's paint", () => {
  const doc = docWith([["TEXTURE", 48, 1, {}]]);
  doc.chunks = [{ type: "D", ops: [["TEXTURE", 48, 2, {}], ["TEXTURE", 49, 3, {}]] }];
  for (const preset of [1, 2, 3]) {
    assert.deepEqual(texturePlan(doc, { kind: "texture", preset }).ops, [["TEXTURE", 50, preset, {}]]);
  }
});

test("paint matching respects full options, hatch angle and gradient stops", () => {
  const plan = planPaints(null);
  assert.equal(plan.texture(2, { seed: 5, scale: 2 }), 49);
  assert.equal(plan.texture(2, { scale: 2, seed: 5 }), 49);
  assert.equal(plan.texture(2, { seed: 4, scale: 2 }), 50);
  const doc = docWith(plan.ops());
  for (const style of [0, 7, 8]) {
    const hatch = { kind: "hatch", style, fg: 3, bg: 4, spacing: 6, width: 3, angle: 85 };
    const result = texturePlan(doc, hatch);
    assert.deepEqual(result.ops, [["HATCH", result.slot, style, 6, 3, 3, 4, ...(style === 0 ? [] : [85])]]);
    doc.canvas.ops.push(...result.ops);
    assert.deepEqual(texturePlan(doc, hatch), { ops: [], slot: result.slot, pfx: null });
  }
  const stops = [[0, 3], [255, 4]];
  for (const [kind, expected] of [["linear", ["LINGRAD", 0, 20, 64, 20]], ["radial", ["RADGRAD", 32, 20, 20]], ["conic", ["CONIC", 32, 20, 0]]]) {
    const spec = { kind, stroke: 3, fill: 4 };
    const { slot, ops } = texturePlan(doc, spec);
    assert.deepEqual(ops, [[expected[0], slot, ...expected.slice(1), stops]]);
    doc.canvas.ops.push(...ops);
    assert.deepEqual(texturePlan(doc, spec), { slot, ops: [], pfx: null });
    assert.equal(definedSlots(doc).get(slot).kind, expected[0]);
    assert.match(resolvePaint(doc, slot + 1).title, /gradient/);
  }
});

test("Straight with End None fades to the start RGB and reuses both stop and gradient slots", () => {
  const plan = planPaints(null);
  const geometry = gradientGeometry("LINGRAD", 90, { x: 6, y: 12, w: 20, h: 16 });
  const stops = [{ offset: 0, r: 18, g: 52, b: 86, a: 128 }, { offset: 255, r: 255, g: 255, b: 255, none: true }];
  assert.equal(plan.gradient("LINGRAD", geometry, stops), 51);
  assert.equal(plan.gradient("LINGRAD", geometry, stops), 51);
  assert.deepEqual(plan.ops(), [
    ["COLORA", 48, 18, 52, 86, 128], ["COLORA", 49, 18, 52, 86, 0],
    ["LINGRAD", 50, 6, 20, 26, 20, [[0, 49], [255, 50]]],
  ]);
  const next = planPaints(docWith(plan.ops()));
  assert.equal(next.gradient("LINGRAD", geometry, stops), 51);
  assert.deepEqual(next.ops(), []);
});

test("Sweep uses the clockwise wire angle and Start None uses the end colour", () => {
  const geometry = gradientGeometry("CONIC", 180, { x: 8, y: 4, w: 24, h: 16 });
  const stops = [{ offset: 0, r: 0, g: 0, b: 0, none: true }, { offset: 255, r: 255, g: 0, b: 0 }];
  const plan = planPaints(null);
  assert.equal(plan.gradient("CONIC", geometry, stops), 50);
  assert.deepEqual(plan.ops(), [
    ["COLORA", 48, 255, 0, 0, 0], ["CONIC", 49, 20, 12, 256, [[0, 49], [255, 5]]],
  ]);
  assert.equal(gradientAngle(definedSlots(docWith(plan.ops())).get(49)), 180);
});

test("recent textures cap at 12 and distinguish transforms while deduplicating defaults", () => {
  const data = new Map();
  const storage = { getItem: key => data.get(key), setItem: (key, value) => data.set(key, value) };
  for (let preset = 1; preset <= 13; preset++) pushRecentTexture(storage, { kind: "texture", preset });
  pushRecentTexture(storage, { kind: "texture", preset: 8, scalePct: 100 });
  assert.deepEqual(recentTextures(storage).map(s => s.preset), [8, 13, 12, 11, 10, 9, 7, 6, 5, 4, 3, 2]);
  pushRecentTexture(storage, { kind: "texture", preset: 8, scalePct: 150 });
  assert.deepEqual(recentTextures(storage).slice(0, 2).map(s => s.scalePct), [150, 100]);
  assert.ok(data.has("scribe.picker.recent.texture.v1"));
});

const wasm = new URL("./dist/pkg/scribe_preview_bg.wasm", import.meta.url);
test("scaling a bare rectangle preserves the next line’s start after export", async () => {
  const doc = previewDoc(oak, 120, 120);
  const ops = [["MOVE", [0, 0]], ["RECT", [10, 20], 20, 20], ["LINE", [100, 100]]];
  doc.chunks[0].ops = ops;
  const { slot, pfx } = texturePlan(doc, { ...oak, scalePct: 150 });
  wrapStyledPrimitive(ops, 1, [["FILL", slot + 1], pfx]);
  assert.deepEqual(ops.slice(-2), [["MOVE", [10, 20]], ["LINE", [100, 100]]]);
  if (!existsSync(wasm)) return;
  const api = await import("./dist/pkg/scribe_preview.js");
  api.initSync({ module: readFileSync(wasm) });
  const bytes = api.encode_for_air(JSON.stringify(doc));
  const exported = JSON.parse(api.decode_json(bytes)).chunks[0].ops;
  assert.deepEqual(exported.find(op => op[0] === "PFX"), ["PFX", slot, 20, 384]);
  assert.match(api.svg(bytes), /<path d="M10 20L100 100"/);
});

test("wasm round-trips previews, a 5-byte texture definition and 6-byte scale transform", { skip: !existsSync(wasm) && "build web/dist/pkg first" }, async () => {
  const api = await import("./dist/pkg/scribe_preview.js");
  api.initSync({ module: readFileSync(wasm) });
  const encode = doc => api.encode(JSON.stringify(doc));
  const plain = previewDoc(oak);
  plain.canvas.ops = [];
  plain.canvas.npal = 0;
  plain.chunks[0].ops[1] = ["FILL", 1];
  const base = encode(plain).length;
  for (const [spec, delta] of [[oak, 5], [{ ...oak, scalePct: 150 }, 11]]) {
    const doc = previewDoc(spec);
    const bytes = encode(doc);
    assert.equal(bytes.length - base, delta);
    const decoded = JSON.parse(api.decode_json(bytes));
    assert.deepEqual(decoded.canvas.ops, doc.canvas.ops);
    assert.deepEqual(decoded.chunks[0].ops, doc.chunks[0].ops);
    assert.deepEqual(encode(decoded), bytes);
  }
  for (const [name, spec] of [
    ["hatch-7-30", { kind: "hatch", style: 7, spacing: 6, width: 3, fg: 3, bg: 4, angle: 85 }],
    ["conic-2", { kind: "conic", geometry: { cx: 7, cy: 9, start: -173 }, stroke: 3, fill: 4 }],
  ]) {
    const vector = vectors.swatches_16x16_rgba8.find(v => v.name === name);
    const doc = JSON.parse(api.decode_json(Buffer.from(vector.card_hex, "hex")));
    assert.deepEqual(texturePlan(doc, spec), { slot: 16, ops: [], pfx: null });
  }
});

test("selected fill transforms survive slider edits and stay inside their group", () => {
  const slot = 48;
  const imported = ["PFX", slot, 31, -2, 7, 512, 384, 192];
  const transform = transformFromPfx(imported);
  assert.deepEqual(transform, { ox: -2, oy: 7, angleDeg: 180, scalePct: 150, scaleYPct: 75 });
  const nested = [["PUSH"], imported, ["RECT", [1, 1], 4, 4], ["POP"]];
  const rect = ["RECT", [0, 0], 8, 8], fill = ["FILL", 49], translate = ["TRANSLATE", 3, 4];
  const ops = [["PUSH"], translate, fill, imported, rect, ...nested, ["POP"]];
  const style = { FILL: 49, STROKE: 1 };
  const rotated = pfxFor(slot, { ...transform, angleDeg: 90 });
  writeGroupFill(ops, 0, ops.length, style, 49, rotated, true);
  assert.deepEqual(ops, [["PUSH"], translate, rotated, fill, rect, ...nested, ["POP"]]);
  writeGroupFill(ops, 0, ops.length, style, 49, null, true);
  assert.deepEqual(ops, [["PUSH"], translate, fill, rect, ...nested, ["POP"]]);
  writeGroupFill(ops, 0, ops.length, style, 49, rotated, true);
  writeGroupFill(ops, 0, ops.length, style, 2, null, false);
  assert.deepEqual(ops, [["PUSH"], translate, ["FILL", 2], rect, ...nested, ["POP"]]);
});

test("selected hatch and gradient colours render in a preview and survive recall on another card", () => {
  const doc = docWith([["COLORA", 72, 20, 30, 40, 128]]);
  for (const item of [{ kind: "hatch", style: 7 }, { kind: "linear" }, { kind: "radial" }, { kind: "conic" }]) {
    const paint = texturePlan(doc, { ...item, stroke: 73, fill: 2 });
    doc.canvas.ops.push(...paint.ops);
    const slots = definedSlots(doc);
    const spec = pickerSpec(slots, paint.slot + 1);
    assert.deepEqual(texturePlan(doc, spec), { slot: paint.slot, ops: [], pfx: null });
    assert.deepEqual(previewDoc(spec).canvas.ops[0], ["COLORA", 48, 20, 30, 40, 128]);
    assert.equal(pickerColour(slots, paint.slot + 1, 2), 2);
  }
});

test("resetting sliders to identity clears a transform inherited from an earlier PFX", () => {
  const inherited = ["PFX", 48, 20, 384];
  assert.deepEqual(editedTransformPfx(49, inherited, "scalePct", 100, inherited), ["PFX", 48, 0]);
  assert.equal(editedTransformPfx(49, null, "scalePct", 100, undefined), null);
  assert.deepEqual(editedTransformPfx(49, inherited, "scalePct", 125, inherited), ["PFX", 48, 20, 320]);
  const ops = [["PUSH"], ["FILL", 49], ["RECT", [0, 0], 8, 8], ["POP"]];
  writeGroupFill(ops, 0, ops.length, { FILL: 49, STROKE: 1 }, 49, ["PFX", 48, 0], true);
  assert.deepEqual(ops, [["PUSH"], ["PFX", 48, 0], ["FILL", 49], ["RECT", [0, 0], 8, 8], ["POP"]]);
});
