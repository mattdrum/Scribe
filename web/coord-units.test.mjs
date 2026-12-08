import test from "node:test";
import assert from "node:assert/strict";
import { absoluteText, relativeText, kmPerUnit, parseLength, lengthToUnits, angleDeg } from "./coord-units.mjs";

// Newington, CT area, FN31: map frame 640×400 covering a small box.
const map = ["MAPVIEW", [0, 0], 640, 400, 4180000, -7290000, 4160000, -7260000, 0, 0];

test("absolute readout shows canvas units, and lat/lon plus grid over a map", () => {
  assert.equal(absoluteText([12.4, 33.6]), "X 12 · Y 34");
  const s = absoluteText([320, 200], [4170000, -7275000]);
  assert.match(s, /^X 320 · Y 200 · 41\.7000°N 72\.7500°W · FN31/);
});

test("relative readout: line dX dY length angle, box W×H, circle radius, rotation", () => {
  assert.equal(relativeText("line", [0, 0], [30, -40]), "ΔX 30 · ΔY -40 · L 50 · ∠ 53.1°");
  assert.equal(relativeText("box", [10, 10], [-20, 50]), "W 30 × H 40");
  assert.equal(relativeText("circle", [0, 0], [0, 25]), "R 25");
  assert.equal(relativeText("rotate", [0, 0], [0, 0], { angle: 45 }), "∠ 45°");
  assert.equal(Math.round(angleDeg(10, 0)), 0);
});

test("unit-aware lengths: km, mi, nm over a map; plain units otherwise", () => {
  const km = kmPerUnit(map);
  // 0.2° of latitude over 400 units ≈ 22.24 km / 400 ≈ 0.0556 km per unit.
  assert.ok(Math.abs(km.ky - 0.2 * 111.195 / 400) < 1e-9);
  assert.deepEqual(parseLength("5 mi"), { value: 5, unit: "mi" });
  assert.deepEqual(parseLength("-12"), { value: -12, unit: "u" });
  assert.equal(parseLength("abc"), null);
  assert.equal(lengthToUnits(parseLength("40"), { km }), 40);
  assert.equal(lengthToUnits(parseLength("1km"), {}), null);
  const one = lengthToUnits(parseLength("1km"), { km, axis: "y" });
  assert.equal(one, Math.round(1 / km.ky));
  const nm = lengthToUnits(parseLength("1nm"), { km, axis: "y" });
  assert.equal(nm, Math.round(1.852 / km.ky));
  assert.match(relativeText("line", [0, 0], [100, 0], { km, unit: "mi" }), /\(.* mi\)/);
});
