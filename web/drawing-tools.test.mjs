import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { newDrawingDoc } from "./model.js";
import * as DT from "../app/web/drawing-tools.mjs";

const wasm = new URL("./dist/pkg/scribe_preview_bg.wasm", import.meta.url);
let api = null;
async function core() {
  if (!api && existsSync(wasm)) {
    api = await import("./dist/pkg/scribe_preview.js");
    api.initSync({ module: readFileSync(wasm) });
  }
  return api;
}

function doc(objects) {
  const d = newDrawingDoc(200, 200);
  d.chunks[0].ops = objects.flat();
  return d;
}
const rect = (x, y, w, h) => [["PUSH"], ["TRANSLATE", x, y], ["FILL", 1], ["RECT", [-w / 2, -h / 2], w, h], ["POP"]];
const ids = (...n) => n.map(i => "c0.o" + i);

async function roundTrip(d) {
  const c = await core();
  if (!c) return null;
  const bytes = c.encode(JSON.stringify(d));
  const back = JSON.parse(c.decode_json(bytes));
  return { bytes, back, svg: c.svg(bytes) };
}
const opsOf = back => back.chunks.filter(ch => ch.type === "D").map(ch => ch.ops);

test("mirror and skew emit MATRIX around the selection centre", async () => {
  assert.deepEqual(DT.mirrorOps("h", { x: 10, y: 20, w: 40, h: 20 }), ["MATRIX", -1024, 0, 0, 1024, 60, 0]);
  assert.deepEqual(DT.mirrorOps("v", { x: 10, y: 20, w: 40, h: 20 }), ["MATRIX", 1024, 0, 0, -1024, 0, 60]);
  assert.deepEqual(DT.skewOps("x", 45, { x: 0, y: 0, w: 20, h: 20 }), ["MATRIX", 1024, 0, 1024, 1024, -10, 0]);
  assert.deepEqual(DT.skewOps("y", 45, { x: 0, y: 0, w: 20, h: 20 }), ["MATRIX", 1024, 1024, 0, 1024, 0, -10]);
  const d = doc([rect(60, 40, 20, 10)]);
  const id = DT.applyMatrix(d, ids(0), DT.mirrorOps("h", { x: 50, y: 35, w: 20, h: 10 }));
  assert.equal(id, "c0.o0");
  assert.deepEqual(d.chunks[0].ops[0], ["PUSH"]);
  assert.deepEqual(d.chunks[0].ops.slice(1, 5), DT.placement([60, 40]));
  assert.deepEqual(d.chunks[0].ops[5], ["MATRIX", -1024, 0, 0, 1024, 120, 0]);
  const rt = await roundTrip(d);
  if (rt) {
    assert.deepEqual(opsOf(rt.back)[0][5], ["MATRIX", -1024, 0, 0, 1024, 120, 0]);
    assert.match(rt.svg, /<svg/);
  }
});

test("flip horizontal moves a shape to the mirrored place", async () => {
  const c = await core();
  if (!c) return;
  const d = doc([rect(40, 100, 20, 20)]);
  DT.applyMatrix(d, ids(0), DT.mirrorOps("h", { x: 0, y: 0, w: 200, h: 200 }));
  const svg = c.svg(c.encode(JSON.stringify(d)));
  // centre x 40 mirrored about the card centre 100 lands at 160: the box spans 150..170
  assert.match(svg, /M170 90L150 90L150 110L170 110Z/);
});

test("clip to shape turns the top shape into a CLIP path and release restores the objects", async () => {
  const d = doc([rect(100, 100, 80, 80), rect(100, 100, 30, 30)]);
  const under = JSON.stringify(d.chunks[0].ops.slice(0, 5));
  const id = DT.clipToShape(d, ids(0, 5));
  assert.equal(id, "c0.o0");
  const ops = d.chunks[0].ops;
  assert.equal(ops[0][0], "PUSH");
  assert.ok(ops.some(op => op[0] === "CLIP"));
  assert.ok(ops.some(op => op[0] === "P_MOVE"));
  assert.ok(!ops.some(op => op[0] === "RECT" && op[2] === 30));
  assert.equal(JSON.stringify(ops.slice(ops.findIndex(op => op[0] === "CLIP") + 1, -1)), under);
  assert.ok(DT.isClipGroup(d, "c0.o0"));
  const rt = await roundTrip(d);
  if (rt) {
    assert.ok(opsOf(rt.back)[0].some(op => op[0] === "CLIP"));
    assert.match(rt.svg, /clip/i);
  }
  assert.ok(DT.releaseClip(d, "c0.o0"));
  assert.equal(JSON.stringify(d.chunks[0].ops), under);
});

test("clip paths exist for ellipse, circle, polygon and paths, not for text", () => {
  assert.equal(DT.shapePath([["PUSH"], ["ELLIPSE", [0, 0], 10, 5], ["POP"]]).at(-1)[0], "P_CLOSE");
  assert.equal(DT.shapePath([["CIRCLE", [0, 0], 5]])[0][0], "P_MOVE");
  assert.equal(DT.shapePath([["POLYGON", [[0, 0], [5, 0], [0, 5]]]])[1][0], "P_LINES");
  assert.deepEqual(DT.shapePath([["P_MOVE", [0, 0]], ["P_LINE", [5, 0]], ["P_END", 2]]).at(-1), ["P_CLOSE"]);
  assert.equal(DT.shapePath([["TEXT", [0, 0], "x"]]), null);
});

test("pattern modes emit REPEAT", async () => {
  const body = rect(20, 20, 4, 4);
  assert.deepEqual(DT.patternOp("line", { n: 4, dx: 14, dy: 0 }, body), ["REPEAT", 4, 14, 0, 0, body]);
  assert.deepEqual(DT.patternOp("grid", { rows: 3, cols: 2, dx: 10, dy: 12 }, body),
    ["REPEAT", 3, 0, 12, 0, [["REPEAT", 2, 10, 0, 0, body]]]);
  const circ = DT.patternOp("circular", { n: 4, arc: 360 }, body, [50, 50]);
  assert.deepEqual(circ.slice(0, 5), ["REPEAT", 4, 0, 0, 256]);
  assert.deepEqual(circ[5][0], ["TRANSLATE", -50, -50]);
  const part = DT.patternOp("circular", { n: 3, arc: 90 }, body, [0, 0]);
  assert.equal(part[4], Math.round(45 / 360 * 1024));

  for (const [mode, p] of [["line", { n: 3, dx: 10, dy: 5 }], ["grid", { rows: 2, cols: 2, dx: 10, dy: 10 }], ["circular", { n: 6, arc: 360 }]]) {
    const d = doc([rect(100, 100, 10, 10)]);
    const id = DT.makePattern(d, ids(0), mode, p);
    assert.ok(id);
    const rt = await roundTrip(d);
    if (rt) {
      const flat = JSON.stringify(opsOf(rt.back));
      assert.match(flat, /"REPEAT"/);
      assert.match(rt.svg, /<svg/);
    }
  }
});

test("layers: add, rename, hide, reorder and move the selection", async () => {
  const d = doc([rect(20, 20, 10, 10), rect(60, 60, 10, 10)]);
  assert.equal(DT.layersOf(d).length, 1);
  const ci = DT.addLayer(d);
  assert.equal(DT.layersOf(d).length, 2);
  const top = DT.layersOf(d)[1];
  assert.equal(top.ci, ci);
  assert.equal(top.pass, 1);
  DT.renameLayer(d, 1, "Notes");
  assert.equal(DT.layersOf(d)[1].name, "Notes");
  assert.ok(DT.moveToLayer(d, ["c0.o5"], ci));
  assert.equal(d.chunks[0].ops.length, 5);
  assert.equal(d.chunks[ci].ops.length, 5);
  DT.setLayerHidden(d, 1, true);
  assert.equal(DT.layersOf(d)[1].hidden, true);
  const rt = await roundTrip(d);
  if (rt) {
    assert.deepEqual(rt.back.chunks.filter(ch => ch.type === "D").map(ch => ch.pass), [0, 1]);
    assert.deepEqual(rt.back.canvas.ops.find(op => op[0] === "LAYER"), ["LAYER", 1, 1, "Notes"]);
    const hiddenSvg = rt.svg;
    DT.setLayerHidden(d, 1, false);
    const shown = await roundTrip(d);
    assert.notEqual(hiddenSvg, shown.svg);
    DT.setLayerHidden(d, 1, true);
  }
  assert.ok(DT.reorderLayer(d, ci, 0));
  assert.deepEqual(DT.layersOf(d).map(l => l.pass), [1, 0]);
  const rt2 = await roundTrip(d);
  if (rt2) assert.deepEqual(rt2.back.chunks.filter(ch => ch.type === "D").map(ch => ch.pass), [1, 0]);
});

test("release clip after a flip keeps the MATRIX and balanced groups", () => {
  const d = doc([rect(100, 100, 80, 80), rect(100, 100, 30, 30)]);
  const under = JSON.stringify(d.chunks[0].ops.slice(0, 5));
  DT.clipToShape(d, ids(0, 5));
  DT.applyMatrix(d, ["c0.o0"], DT.mirrorOps("h", { x: 60, y: 60, w: 80, h: 80 }));
  const flipped = d.chunks[0].ops;
  assert.equal(flipped[5][0], "MATRIX");
  assert.ok(DT.isClipGroup(d, "c0.o0"));
  assert.ok(DT.releaseClip(d, "c0.o0"));
  const ops = d.chunks[0].ops;
  assert.deepEqual(ops[0], ["PUSH"]);
  assert.equal(ops[5][0], "MATRIX");
  assert.deepEqual(ops.at(-1), ["POP"]);
  assert.equal(ops.filter(op => op[0] === "PUSH").length, ops.filter(op => op[0] === "POP").length);
  assert.ok(!ops.some(op => op[0] === "CLIP"));
  assert.equal(JSON.stringify(ops.slice(6, -1)), under);
});

test("an applied pattern is a selectable group whose bounds cover every copy", async () => {
  const { boxes, hitStack, resolve } = await import("./model.js");
  const expect = {
    line: { x: 95, y: 95, w: 50, h: 30 },
    grid: { x: 95, y: 95, w: 30, h: 30 },
  };
  for (const [mode, p] of [["line", { n: 3, dx: 20, dy: 10 }], ["grid", { rows: 2, cols: 2, dx: 20, dy: 20 }]]) {
    const d = doc([rect(100, 100, 10, 10)]);
    const id = DT.makePattern(d, ids(0), mode, p);
    assert.equal(id, "c0.o0");
    assert.equal(resolve(d, id).op[0], "PUSH");
    assert.equal(d.chunks[0].ops[5][0], "REPEAT");
    const box = boxes(d).get(id);
    for (const k of ["x", "y", "w", "h"]) assert.ok(Math.abs(box[k] - expect[mode][k]) < 0.01, mode + " " + k + " " + box[k]);
    // a click on the last copy selects the pattern
    const last = mode === "line" ? [140, 120] : [120, 120];
    assert.ok(hitStack(d, last[0], last[1], new Set(), 0).includes(id), mode);
  }
});

test("objects on a hidden layer are skipped by canvas hit-testing", async () => {
  const { hitStack, hitsIn } = await import("./model.js");
  const d = doc([rect(40, 40, 20, 20)]);
  const ci = DT.addLayer(d);
  d.chunks[ci].ops = rect(140, 40, 20, 20);
  assert.ok(hitStack(d, 140, 40, new Set(), 0).length > 0);
  DT.setLayerHidden(d, 1, true);
  assert.deepEqual(hitStack(d, 140, 40, new Set(), 0), []);
  assert.ok(hitStack(d, 40, 40, new Set(), 0).length > 0);
  assert.ok(!hitsIn(d, 0, 0, 200, 200).some(id => id.startsWith("c" + ci + ".")));
  assert.ok(hitsIn(d, 0, 0, 200, 200).includes("c0.o0"));
});

test("nudging a clip group moves the clip path and its content together", async () => {
  const { nudge } = await import("./model.js");
  const d = doc([rect(100, 100, 80, 80), rect(100, 100, 30, 30)]);
  const id = DT.clipToShape(d, ids(0, 5));
  assert.deepEqual(d.chunks[0].ops.slice(1, 5), DT.placement([100, 100]));
  nudge(d, [id], 10, 5);
  const ops = d.chunks[0].ops;
  assert.deepEqual(ops[1], ["TRANSLATE", 110, 105]);
  assert.deepEqual(ops.find(op => op[0] === "P_MOVE"), ["P_MOVE", [85, 85]]);
  const rt = await roundTrip(d);
  if (rt) assert.match(rt.svg, /M95 90L125 90L125 120L95 120Z/);
  // release keeps the placement
  assert.ok(DT.releaseClip(d, id));
  assert.deepEqual(d.chunks[0].ops[1], ["TRANSLATE", 110, 105]);
});

test("a rectangle with CAPJOIN can be used as a clip", () => {
  const top = [["PUSH"], ["TRANSLATE", 100, 100], ["CAPJOIN", 5], ["FILL", 1], ["RECT", [-15, -15], 30, 30], ["POP"]];
  const d = doc([rect(100, 100, 80, 80), top]);
  assert.equal(DT.clipToShape(d, ids(0, 5)), "c0.o0");
  assert.ok(d.chunks[0].ops.some(op => op[0] === "CLIP"));
});

test("nested 100x100 grids are bounded quickly and exactly", async () => {
  const { boxes } = await import("./model.js");
  const { newDrawingDoc } = await import("./model.js");
  const grid = ["REPEAT", 100, 0, 5, 0, [["REPEAT", 100, 5, 0, 0, rect(10, 10, 2, 2)]]];
  const d = newDrawingDoc(800, 800);
  d.chunks[0].ops = [["PUSH"], ["TRANSLATE", 0, 0], grid, ["POP"], ["PUSH"], ["TRANSLATE", 0, 0], grid, ["POP"]];
  const t = performance.now();
  const b = boxes(d);
  assert.ok(performance.now() - t < 50);
  assert.deepEqual(b.get("c0.o0"), { x: 9, y: 9, w: 503, h: 503 });
});

test("a shape flipped with Flip H can still be used as a clip", () => {
  const d = doc([rect(100, 100, 80, 80), rect(100, 100, 30, 30)]);
  const flipped = DT.applyMatrix(d, ["c0.o5"], DT.mirrorOps("h", { x: 85, y: 85, w: 30, h: 30 }));
  assert.ok(flipped);
  assert.equal(DT.clipToShape(d, ["c0.o0", flipped]), "c0.o0");
  assert.ok(d.chunks[0].ops.some(op => op[0] === "CLIP"));
});

test("moving a selection from two layers keeps their stacking order", () => {
  const d = doc([rect(20, 20, 10, 10), rect(60, 60, 10, 10)]);
  const l1 = DT.addLayer(d);
  assert.ok(DT.moveToLayer(d, ["c0.o5"], l1));
  const l2 = DT.addLayer(d);
  const lower = d.chunks[0].ops.find(op => op[0] === "TRANSLATE")[1];
  const upper = d.chunks[l1].ops.find(op => op[0] === "TRANSLATE")[1];
  assert.ok(DT.moveToLayer(d, ["c" + l1 + ".o0", "c0.o0"], l2));
  assert.deepEqual(d.chunks[l2].ops.filter(op => op[0] === "TRANSLATE").map(op => op[1]), [lower, upper]);
});

test("fallback bounds of a rotated repeat cover copies stretched by a non-uniform scale", async () => {
  const { boxes } = await import("./model.js");
  const d = newDrawingDoc(800, 2400);
  d.chunks[0].ops = [["PUSH"], ["SCALE", 256, 2560],
    ["REPEAT", 10000, 0, 0, 1, [["PUSH"], ["RECT", [0, 0], 1, 1], ["POP"]]],
    ["REPEAT", 4, 0, 0, 256, [["PUSH"], ["RECT", [95, -5], 10, 10], ["POP"]]],
    ["POP"]];
  const rep = [...boxes(d)].filter(([id]) => /^c0\.o\d+$/.test(id)).map(([, b]) => b);
  assert.ok(rep.some(b => b.y + b.h >= 1050), JSON.stringify(rep));
});

// Tool groups respond to move, rotate and resize as a whole.
async function groupControls(d, id, turned) {
  const M = await import("./model.js");
  const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 0.01, msg + " " + a + " vs " + b);
  const box = () => M.boxes(d).get(id);
  let b0 = box();
  M.nudge(d, [id], 10, 5);
  let b1 = box();
  near(b1.x, b0.x + 10, "move x"); near(b1.y, b0.y + 5, "move y");
  near(b1.w, b0.w, "move w"); near(b1.h, b0.h, "move h");
  M.setRotate(d, id, 256);
  const b2 = box();
  near(b2.x + b2.w / 2, b1.x + b1.w / 2, "rotate keeps centre x");
  near(b2.y + b2.h / 2, b1.y + b1.h / 2, "rotate keeps centre y");
  near(b2.w, turned ? b1.h : b1.w, "rotate w"); near(b2.h, turned ? b1.w : b1.h, "rotate h");
  M.setRotate(d, id, 0);
  b1 = box();
  M.scaleSelection(d, id, 2, 3);
  const b3 = box();
  near(b3.w, b1.w * 2, "resize w"); near(b3.h, b1.h * 3, "resize h");
  near(b3.x + b3.w / 2, b1.x + b1.w / 2, "resize keeps centre x");
  near(b3.y + b3.h / 2, b1.y + b1.h / 2, "resize keeps centre y");
}

test("a clip group moves, rotates and resizes with its clip path and content together", async () => {
  const M = await import("./model.js");
  const d = doc([rect(100, 100, 60, 40), rect(100, 100, 80, 80)]);
  const id = DT.clipToShape(d, ids(0, 5));
  const parts = () => {
    const all = M.boxes(d);
    const path = [...all].find(([k]) => M.resolve(d, k)?.op[0] === "P_LINES")[1];
    const content = [...all].find(([k]) => /^c0\.o0\.b\d+$/.test(k) && M.resolve(d, k)?.op[0] === "PUSH")[1];
    return [path, content];
  };
  const ratio = () => { const [p, c] = parts(); return [c.w / p.w, c.h / p.h, (c.x - p.x) / p.w, (c.y - p.y) / p.h]; };
  const r0 = ratio();
  await groupControls(d, id, false);
  ratio().forEach((v, i) => assert.ok(Math.abs(v - r0[i]) < 0.01, "clip path and content stay together " + i));
});

test("a pattern group moves, rotates and resizes as a whole", async () => {
  const d = doc([rect(100, 100, 10, 10)]);
  const id = DT.makePattern(d, ids(0), "line", { n: 3, dx: 20, dy: 0 });
  await groupControls(d, id, true);
});

test("a Mirror/Skew wrapper moves, rotates and resizes as a whole", async () => {
  const d = doc([rect(100, 100, 20, 10)]);
  const id = DT.applyMatrix(d, ids(0), DT.mirrorOps("h", { x: 90, y: 95, w: 20, h: 10 }));
  await groupControls(d, id, true);
});

test("a pattern or clip inside an ordinary group resizes and rotates with the group", async () => {
  const M = await import("./model.js");
  const near = (a, b, msg) => assert.ok(Math.abs(a - b) <= 1, msg + " " + a + " vs " + b);
  for (const kind of ["pattern", "clip"]) {
    const d = kind === "pattern"
      ? doc([rect(100, 100, 10, 10), rect(180, 100, 10, 10)])
      : doc([rect(100, 100, 60, 40), rect(100, 100, 80, 80), rect(180, 100, 10, 10)]);
    const inner = kind === "pattern" ? DT.makePattern(d, ids(0), "line", { n: 3, dx: 20, dy: 0 }) : DT.clipToShape(d, ids(0, 5));
    assert.ok(inner, kind);
    const sibling = "c0.o" + d.chunks[0].ops.findIndex((op, i) => op[0] === "PUSH" && i > 0 && d.chunks[0].ops[i + 1]?.[1] === 180);
    const gid = M.groupIds(d, [inner, sibling]);
    assert.ok(gid, kind);
    // Nested ids shift when the placement is inserted, so look children up by position each time.
    const kids = () => [...M.boxes(d)].filter(([k]) => /^c0\.o\d+\.b\d+$/.test(k) && M.resolve(d, k)?.op[0] === "PUSH").map(([, v]) => v).sort((p, q) => p.x - q.x);
    const box = () => M.boxes(d).get(gid);
    const b0 = box(), [i0, s0] = kids();
    M.scaleSelection(d, gid, 2, 2);
    const b1 = box(), [i1, s1] = kids();
    near(b1.w, b0.w * 2, kind + " group w"); near(b1.h, b0.h * 2, kind + " group h");
    near(i1.w, i0.w * 2, kind + " inner w"); near(s1.w, s0.w * 2, kind + " sibling w");
    near(b1.x + b1.w / 2, b0.x + b0.w / 2, kind + " resize centre x");
    M.setRotate(d, gid, 256);
    const b2 = box();
    near(b2.w, b1.h, kind + " rotate w"); near(b2.h, b1.w, kind + " rotate h");
    near(b2.x + b2.w / 2, b1.x + b1.w / 2, kind + " rotate centre x");
    near(b2.y + b2.h / 2, b1.y + b1.h / 2, kind + " rotate centre y");
  }
});
