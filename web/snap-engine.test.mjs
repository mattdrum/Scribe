import test from "node:test";
import assert from "node:assert/strict";
import { pickSnap, SNAP_DEFAULTS } from "./snap-engine.mjs";

const cfg = (over = {}) => ({ ...structuredClone(SNAP_DEFAULTS), ...over, on: { ...SNAP_DEFAULTS.on, ...(over.on || {}) } });
const geo = [
  { id: "l1", kind: "line", pts: [[100, 100], [200, 100]] },
  { id: "l2", kind: "line", pts: [[150, 50], [150, 150]] },
  { id: "c1", kind: "circle", circle: { c: [300, 300], r: 40 } },
];

test("endpoint wins over grid near a line end", () => {
  const s = pickSnap({ cursor: [203, 102], radius: 10, cfg: cfg(), geo });
  assert.equal(s.type, "endpoint");
  assert.deepEqual(s.p, [200, 100]);
});

test("intersection of two crossing lines", () => {
  const s = pickSnap({ cursor: [152, 97], radius: 10, cfg: cfg(), geo });
  assert.equal(s.type, "intersection");
  assert.deepEqual(s.p, [150, 100]);
});

test("midpoint of a segment", () => {
  const s = pickSnap({ cursor: [147, 103], radius: 10, cfg: cfg({ on: { endpoint: false } }), geo: [geo[0]] });
  assert.equal(s.type, "midpoint");
  assert.deepEqual(s.p, [150, 100]);
});

test("centre of a circle; tangent from an anchor when enabled", () => {
  const s = pickSnap({ cursor: [302, 303], radius: 10, cfg: cfg(), geo });
  assert.equal(s.type, "centre");
  const t = pickSnap({ cursor: [267, 277], radius: 8, cfg: cfg({ on: { tangent: true } }), geo: [geo[2]], anchor: [300, 200] });
  assert.equal(t.type, "tangent");
  assert.ok(Math.abs(Math.hypot(t.p[0] - 300, t.p[1] - 300) - 40) < 1e-6);
});

test("perpendicular foot from the anchor; grid fallback; master off", () => {
  const p = pickSnap({ cursor: [120, 103], radius: 8, cfg: cfg({ on: { perpendicular: true, endpoint: false, midpoint: false, grid: false, intersection: false } }), geo: [geo[0]], anchor: [120, 20] });
  assert.equal(p.type, "perpendicular");
  assert.deepEqual(p.p.map(Math.round), [120, 100]);
  const g = pickSnap({ cursor: [501, 403], radius: 10, cfg: cfg(), geo: [] });
  assert.equal(g.type, "grid");
  assert.deepEqual(g.p, [504, 400]);
  assert.equal(pickSnap({ cursor: [203, 102], radius: 10, cfg: cfg({ master: false }), geo }), null);
});
