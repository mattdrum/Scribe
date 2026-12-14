import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import vectors from "../spec/vectors/lstyle_wire.json" with { type: "json" };
import { controlsOf, defaultMarkerSize, defaultsOf, groups, kindsOf, lineStylePlan, previewDoc, pushRecentLine,
  recentLines, keepRowsUsedElsewhere, sliderToWire, specFromOps, wireToSlider, writeObjectLineStyle } from "./line-styles.mjs";

const docWith = ops => ({ canvas: { ops } });
const vector = name => vectors.wire.find(v => v.name === name);
const custom = { kind: 9, params: { PS: 12, PP: 40 } };

test("groups include secondary memberships, and controls map sliders to wire defaults", () => {
  assert.equal(groups()[0], "General");
  assert.equal(groups().length, 9);
  assert.ok(kindsOf("Maps and boundaries").some(k => k.id === 1));
  assert.equal(controlsOf(6).size, "GAP");
  assert.equal(controlsOf(77).size, "DS");
  assert.equal(controlsOf(3).width, "none");
  assert.equal(defaultsOf(6).GAP, sliderToWire(4.5));
  assert.equal(wireToSlider(9), 4.5);
});

test("automatic marker size follows DS, PS, GAP or width in grid units", () => {
  assert.equal(defaultMarkerSize({ kind: 77, params: { DS: 18, PS: 40 } }, 1), 9);
  assert.equal(defaultMarkerSize({ kind: 9, params: { PS: 20 } }, 1), 10);
  assert.equal(defaultMarkerSize({ kind: 6 }, 1), 4.5);
  assert.equal(defaultMarkerSize({ kind: 9 }, 3), 6);
  assert.equal(defaultMarkerSize({ kind: 0 }, 24), 63.5);
});

test("solid, default built-in and recipe allocate no row", () => {
  assert.deepEqual(lineStylePlan(null, { kind: 0 }), { ops: [], sel: null });
  for (const [kind, name] of [[9, "default_sine"], [150, "default_recipe_150"]]) {
    const spec = { kind, params: defaultsOf(kind), markers: { start_type: 0, end_type: 0 } };
    const { ops, sel } = lineStylePlan(null, spec);
    assert.deepEqual(ops, []);
    assert.deepEqual([["LSTYLE", sel]], vector(name).ops);
    assert.deepEqual(specFromOps([], sel), { kind });
  }
});

test("changed PS allocates one row, eliding explicit defaults", () => {
  const spec = { kind: 9, params: { ...defaultsOf(9), PS: 12 } };
  const { ops, sel } = lineStylePlan(null, spec);
  assert.deepEqual(ops, [["SSTYLE", 1, { kind: 9, params: { PS: 12 } }]]);
  assert.equal(sel, 16320);
  assert.deepEqual(specFromOps(ops, sel), ops[0][2]);
  const plan = lineStylePlan(null, custom);
  assert.deepEqual([...plan.ops, ["LSTYLE", plan.sel]], vector("custom_sine").ops);
});

test("selection and reuse use the latest row definition regardless of JSON field order", () => {
  const ops = [["SSTYLE", 2, { params: { PP: 40, PS: 12 }, kind: 9 }]];
  assert.deepEqual(lineStylePlan(docWith(ops), custom), { ops: [], sel: 16321 });
  ops.push(["SSTYLE", 2, { kind: 3 }]);
  assert.deepEqual(specFromOps(ops, 16321), { kind: 3 });
  assert.equal(lineStylePlan(docWith(ops), custom).sel, 16320);
});

test("all 63 occupied rows still allow reuse and report exhaustion for a new style", () => {
  const doc = docWith(Array.from({ length: 63 }, (_, i) => ["SSTYLE", i + 1, { kind: 9, params: { PS: i + 1 } }]));
  assert.deepEqual(lineStylePlan(doc, { kind: 9, params: { PS: 63 } }), { ops: [], sel: 16382 });
  assert.throws(() => lineStylePlan(doc, custom), { message: "No free line-style row left in this card." });
});

test("marker sizes set independent presence bits and sync back to the picker", () => {
  const spec = { kind: 0, markers: { start_type: 1, end_type: 33, end_size: 12 } };
  const { ops, sel } = lineStylePlan(null, spec);
  assert.deepEqual(ops[0][2].markers, { start_type: 1, end_type: 33, mflags: 2, end_size: 12 });
  assert.deepEqual(specFromOps(ops, sel), spec);
});

test("recent line specs move to the front, deduplicate effective parameters and cap at 12", () => {
  const data = new Map();
  const storage = { getItem: key => data.get(key), setItem: (key, value) => data.set(key, value) };
  for (let kind = 1; kind <= 13; kind++) pushRecentLine(storage, { kind });
  pushRecentLine(storage, { kind: 4, params: defaultsOf(4) });
  assert.deepEqual(recentLines(storage).map(s => s.kind), [4, 13, 12, 11, 10, 9, 8, 7, 6, 5, 3, 2]);
  const marked = { kind: 4, markers: { end_type: 33 } };
  pushRecentLine(storage, marked);
  assert.deepEqual(recentLines(storage).filter(s => s.kind === 4), [marked]);
  assert.ok(data.has("scribe.picker.recent.line.v1"));
});

const wasm = new URL("./dist/pkg/scribe_preview_bg.wasm", import.meta.url);
test("styling the first of two bare lines restores the stroke and pen for the second", async () => {
  const ops = [["MOVE", [10, 20]], ["LINE", [50, 20]], ["LINE", [75, 40]]];
  writeObjectLineStyle(ops, 1, 9, { DASH: [], DASHOFF: 0, MARKERS: [0, 0, 14] });
  assert.deepEqual(ops, [["MOVE", [10, 20]], ["PUSH"], ["LSTYLE", 9], ["LINE", [50, 20]],
    ["POP"], ["MOVE", [50, 20]], ["LINE", [75, 40]]]);
  if (existsSync(wasm)) {
    const api = await import("./dist/pkg/scribe_preview.js");
    api.initSync({ module: readFileSync(wasm) });
    const doc = previewDoc({ kind: 0 }, 120, 80);
    doc.chunks[0].ops = ops;
    const svg = api.svg(api.encode_for_air(JSON.stringify(doc)));
    assert.doesNotMatch(svg, /d="M10 20L50 20"/);
    assert.match(svg, /d="M50 20L75 40"/);
  }
});

test("wasm round-trips preview styles at their vector byte costs", { skip: !existsSync(wasm) && "build web/dist/pkg first" }, async () => {
  const api = await import("./dist/pkg/scribe_preview.js");
  api.initSync({ module: readFileSync(wasm) });
  const encode = doc => api.encode(JSON.stringify(doc));
  const base = encode(previewDoc({ kind: 0 }));
  for (const [spec, name] of [[{ kind: 9 }, "default_sine"], [{ kind: 150 }, "default_recipe_150"], [custom, "custom_sine"]]) {
    const doc = previewDoc(spec);
    const bytes = encode(doc);
    const decoded = JSON.parse(api.decode_json(bytes));
    let libraryBytes = 0;
    if (spec.kind === 150) {
      const [pin] = decoded.canvas.ops;
      assert.deepEqual(pin.slice(0, 3), ["REQLIB", 17, 1]);
      const pinnedBase = previewDoc({ kind: 0 });
      pinnedBase.canvas.ops.push(pin);
      libraryBytes = encode(pinnedBase).length - base.length;
      assert.equal(libraryBytes, 7);
      assert.deepEqual(decoded.canvas.ops, [pin]);
    } else {
      assert.deepEqual(decoded.canvas.ops, doc.canvas.ops);
    }
    assert.equal(bytes.length - base.length - libraryBytes, vector(name).hex.length / 2);
    assert.deepEqual(decoded.chunks[0].ops, doc.chunks[0].ops);
    assert.deepEqual(encode(decoded), bytes);
  }
});

test("style rows selected inside a PATTERN tile are kept", () => {
  const own = ["LSTYLE", 16321];
  const tile = ["PATTERN", 53, 8, 8, [["LSTYLE", 16321], ["LINE", [4, 4]]]];
  assert.deepEqual([...keepRowsUsedElsewhere([tile], new Set([own]), new Set([2]))], []);
  assert.deepEqual([...keepRowsUsedElsewhere([["LSTYLE", 16322]], new Set([own]), new Set([2]))], [2]);
});

test("a full card can reuse the selected object's replaceable row", () => {
  const header = Array.from({ length: 63 }, (_, i) => ["SSTYLE", i + 1, { kind: 9, params: { PS: i + 1 } }]);
  const spec = { kind: 9, params: { PS: 5, PP: 40 } };
  assert.throws(() => lineStylePlan(docWith(header), spec), { message: "No free line-style row left in this card." });
  const retained = header.filter(op => op[0] !== "SSTYLE" || op[1] !== 5);
  assert.deepEqual(lineStylePlan(docWith(retained), spec), { ops: [["SSTYLE", 5, { kind: 9, params: { PS: 5, PP: 40 } }]], sel: 16324 });
});
