import { test } from "node:test";
import assert from "node:assert/strict";
import {
  lineLineIntersection, lineCircleIntersections, circleCircleIntersections, tangentPoints,
  perpendicularFoot, midpoint, quadrants, angleSnap, nearestOnBezier,
} from "./snap-geometry.mjs";

const near = (a, b, eps = 1e-6) => assert.ok(Math.hypot(a[0] - b[0], a[1] - b[1]) < eps, `${a} != ${b}`);

test("line-line intersection", () => {
  near(lineLineIntersection([0, 0], [10, 10], [0, 10], [10, 0]), [5, 5]);
  assert.equal(lineLineIntersection([0, 0], [1, 1], [5, 0], [6, 1]), null, "segments do not meet");
  near(lineLineIntersection([0, 0], [1, 1], [5, 0], [6, 1], { extendA: true, extendB: true }) ?? [0, 0], [0, 0]);
  near(lineLineIntersection([0, 0], [2, 0], [5, -1], [5, 1], { extendA: true }), [5, 0]);
  assert.equal(lineLineIntersection([0, 0], [2, 0], [0, 1], [2, 1]), null, "parallel");
});

test("line-circle and circle-circle intersections", () => {
  const c = { c: [0, 0], r: 5 };
  const pts = lineCircleIntersections([-10, 0], [10, 0], c).sort((a, b) => a[0] - b[0]);
  assert.equal(pts.length, 2); near(pts[0], [-5, 0]); near(pts[1], [5, 0]);
  assert.equal(lineCircleIntersections([6, -10], [6, 10], c).length, 0);
  assert.equal(lineCircleIntersections([5, -10], [5, 10], c).length, 1, "tangent line");
  const two = circleCircleIntersections({ c: [0, 0], r: 5 }, { c: [8, 0], r: 5 }).sort((a, b) => a[1] - b[1]);
  assert.equal(two.length, 2); near(two[0], [4, -3]); near(two[1], [4, 3]);
  assert.equal(circleCircleIntersections({ c: [0, 0], r: 1 }, { c: [5, 0], r: 1 }).length, 0);
});

test("tangent points from an outside point", () => {
  const c = { c: [0, 0], r: 3 };
  const pts = tangentPoints([5, 0], c);
  assert.equal(pts.length, 2);
  for (const t of pts) {
    assert.ok(Math.abs(Math.hypot(...t) - 3) < 1e-9);
    const radius = t, line = [t[0] - 5, t[1]];
    assert.ok(Math.abs(radius[0] * line[0] + radius[1] * line[1]) < 1e-6, "radius perpendicular to tangent");
  }
  assert.equal(tangentPoints([1, 0], c).length, 0, "inside the circle");
});

test("perpendicular foot, midpoint, quadrants, angle snap", () => {
  near(perpendicularFoot([3, 4], [0, 0], [10, 0]), [3, 0]);
  near(perpendicularFoot([12, 4], [0, 0], [10, 0], { extend: false }), [10, 0]);
  near(midpoint([0, 0], [4, 6]), [2, 3]);
  const q = quadrants({ c: [1, 1], r: 2 });
  near(q[0], [3, 1]); near(q[1], [1, -1]);
  near(angleSnap([0, 0], [10, 1], 15), [Math.hypot(10, 1), 0]);
  const a = angleSnap([0, 0], [10, 9], 15);
  assert.ok(Math.abs((Math.atan2(a[1], a[0]) * 180) / Math.PI - 45) < 1e-9);
});

test("nearest point on a cubic Bézier", () => {
  near(nearestOnBezier([5, 3], [0, 0], [3, 0], [7, 0], [10, 0]), [5, 0], 1e-4);
});
