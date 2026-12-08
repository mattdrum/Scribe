// CAD-style object snap geometry. Every function takes and returns page coordinates
// and never touches the document, so nothing here reaches the wire.

const EPS = 1e-9;
export const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
const mul = (a, k) => [a[0] * k, a[1] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1];
const cross = (a, b) => a[0] * b[1] - a[1] * b[0];

// Straight segments. a, b: [x, y].
export function lineLineIntersection(a1, a2, b1, b2, { extendA = false, extendB = false } = {}) {
  const r = sub(a2, a1), s = sub(b2, b1);
  const den = cross(r, s);
  if (Math.abs(den) < EPS) return null;
  const t = cross(sub(b1, a1), s) / den;
  const u = cross(sub(b1, a1), r) / den;
  const inside = v => v >= -EPS && v <= 1 + EPS;
  if ((!extendA && !inside(t)) || (!extendB && !inside(u))) return null;
  return add(a1, mul(r, t));
}

// Circle: { c: [x, y], r }. Returns 0, 1 or 2 points.
export function lineCircleIntersections(a, b, circle, { extend = false } = {}) {
  const d = sub(b, a), f = sub(a, circle.c);
  const A = dot(d, d);
  if (A < EPS) return [];
  const B = 2 * dot(f, d), C = dot(f, f) - circle.r * circle.r;
  const disc = B * B - 4 * A * C;
  if (disc < -EPS) return [];
  const root = Math.sqrt(Math.max(0, disc));
  const out = [];
  for (const t of [(-B - root) / (2 * A), (-B + root) / (2 * A)]) {
    if (!extend && (t < -EPS || t > 1 + EPS)) continue;
    if (out.some(p => dist(p, add(a, mul(d, t))) < 1e-7)) continue;
    out.push(add(a, mul(d, t)));
  }
  return out;
}

export function circleCircleIntersections(c1, c2) {
  const d = dist(c1.c, c2.c);
  if (d < EPS || d > c1.r + c2.r + EPS || d < Math.abs(c1.r - c2.r) - EPS) return [];
  const a = (c1.r * c1.r - c2.r * c2.r + d * d) / (2 * d);
  const h2 = c1.r * c1.r - a * a;
  const p = add(c1.c, mul(sub(c2.c, c1.c), a / d));
  if (h2 <= EPS) return [p];
  const h = Math.sqrt(h2);
  const n = [-(c2.c[1] - c1.c[1]) / d, (c2.c[0] - c1.c[0]) / d];
  return [add(p, mul(n, h)), add(p, mul(n, -h))];
}

// Tangent points on a circle for lines through an outside point.
export function tangentPoints(p, circle) {
  const d = dist(p, circle.c);
  if (d <= circle.r + EPS) return [];
  const base = Math.atan2(p[1] - circle.c[1], p[0] - circle.c[0]);
  // The tangent point is where the circle meets the circle with diameter p-to-centre.
  const off = Math.acos(circle.r / d);
  const delta = Math.acos(Math.max(-1, Math.min(1, circle.r / d)));
  return [base + delta, base - delta].map(t => add(circle.c, [Math.cos(t) * circle.r, Math.sin(t) * circle.r]));
}

// Foot of the perpendicular from p to the line through a and b.
export function perpendicularFoot(p, a, b, { extend = true } = {}) {
  const d = sub(b, a), len2 = dot(d, d);
  if (len2 < EPS) return null;
  let t = dot(sub(p, a), d) / len2;
  if (!extend) t = Math.max(0, Math.min(1, t));
  return add(a, mul(d, t));
}

export function nearestOnSegment(p, a, b) {
  return perpendicularFoot(p, a, b, { extend: false });
}

export function midpoint(a, b) {
  return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
}

// Points on a circle at 0, 90, 180 and 270 degrees (page y grows downward).
export function quadrants(circle) {
  const { c, r } = circle;
  return [[c[0] + r, c[1]], [c[0], c[1] - r], [c[0] - r, c[1]], [c[0], c[1] + r]];
}

// Snap the direction from `from` to `to` onto angle steps (degrees).
export function angleSnap(from, to, stepDeg = 15) {
  const d = sub(to, from), len = Math.hypot(d[0], d[1]);
  if (len < EPS) return to.slice();
  const step = (stepDeg * Math.PI) / 180;
  const a = Math.round(Math.atan2(d[1], d[0]) / step) * step;
  return [from[0] + Math.cos(a) * len, from[1] + Math.sin(a) * len];
}

// Cubic Bézier evaluation and nearest point by sampling plus local refinement.
export function bezierPoint(p0, p1, p2, p3, t) {
  const u = 1 - t;
  return [0, 1].map(i => u * u * u * p0[i] + 3 * u * u * t * p1[i] + 3 * u * t * t * p2[i] + t * t * t * p3[i]);
}
export function nearestOnBezier(p, p0, p1, p2, p3, samples = 32) {
  let best = 0, bestD = Infinity;
  for (let i = 0; i <= samples; i++) {
    const t = i / samples, d = dist(p, bezierPoint(p0, p1, p2, p3, t));
    if (d < bestD) { bestD = d; best = t; }
  }
  let lo = Math.max(0, best - 1 / samples), hi = Math.min(1, best + 1 / samples);
  for (let k = 0; k < 24; k++) {
    const m1 = lo + (hi - lo) / 3, m2 = hi - (hi - lo) / 3;
    if (dist(p, bezierPoint(p0, p1, p2, p3, m1)) < dist(p, bezierPoint(p0, p1, p2, p3, m2))) hi = m2; else lo = m1;
  }
  const t = (lo + hi) / 2;
  return bezierPoint(p0, p1, p2, p3, t);
}
