// All points are in document grid units. Quantize controls before judging fit.
export const add = (a, b) => [a[0] + b[0], a[1] + b[1]],
  sub = (a, b) => [a[0] - b[0], a[1] - b[1]],
  mul = (p, s) => [p[0] * s, p[1] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1],
  len = (p) => Math.hypot(...p);
export const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]),
  grid = (p) => p.map(Math.round);
const unit = (p) => mul(p, 1 / (len(p) || 1)),
  mix = (a, b, t) => add(mul(a, 1 - t), mul(b, t));
export function segmentSq(p, a, b) {
  const x = b[0] - a[0],
    y = b[1] - a[1],
    d = x * x + y * y;
  const t = d
    ? Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / d))
    : 0;
  return (p[0] - a[0] - t * x) ** 2 + (p[1] - a[1] - t * y) ** 2;
}
export function clean(points) {
  return points.filter((p, i) => !i || dist(p, points[i - 1]) > 1e-6);
}
export function resample(p, n) {
  const lengths = [0];
  for (let i = 1; i < p.length; i++)
    lengths.push(lengths.at(-1) + dist(p[i], p[i - 1]));
  let j = 1;
  return Array.from({ length: n }, (_, i) => {
    const t = (lengths.at(-1) * i) / (n - 1);
    while (j < p.length - 1 && lengths[j] < t) j++;
    return mix(
      p[j - 1],
      p[j],
      (t - lengths[j - 1]) / (lengths[j] - lengths[j - 1] || 1),
    );
  });
}
export function simplify(p, t, method) {
  if (p.length < 3) return p;
  if (method === "VW") {
    const q = p.slice(),
      bound = t * t;
    while (q.length > 2) {
      let at = 0,
        best = Infinity;
      for (let i = 1; i < q.length - 1; i++) {
        const a = sub(q[i], q[i - 1]),
          b = sub(q[i + 1], q[i - 1]),
          area = Math.abs(a[0] * b[1] - a[1] * b[0]) / 2;
        if (area < best) {
          best = area;
          at = i;
        }
      }
      if (best > bound) break;
      q.splice(at, 1);
    }
    return q;
  }
  const keep = new Set([0, p.length - 1]),
    stack = [[0, p.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let best = t * t,
      cut;
    for (let i = a + 1; i < b; i++) {
      const d = segmentSq(p[i], p[a], p[b]);
      if (d > best) {
        best = d;
        cut = i;
      }
    }
    if (cut !== undefined) {
      keep.add(cut);
      stack.push([a, cut], [cut, b]);
    }
  }
  return [...keep].sort((a, b) => a - b).map((i) => p[i]);
}
const cubic = (q, t) =>
  mix(
    mix(mix(q[0], q[1], t), mix(q[1], q[2], t), t),
    mix(mix(q[1], q[2], t), mix(q[2], q[3], t), t),
    t,
  );
function leastSquares(p, u, left, right) {
  const a = p[0],
    z = p.at(-1);
  let aa = 0,
    ab = 0,
    bb = 0,
    xa = 0,
    xb = 0;
  for (let i = 0; i < p.length; i++) {
    const t = u[i],
      v = 1 - t,
      b1 = 3 * v * v * t,
      b2 = 3 * v * t * t;
    const x = mul(left, b1),
      y = mul(right, b2),
      r = sub(p[i], add(mul(a, v * v * v + b1), mul(z, t * t * t + b2)));
    aa += dot(x, x);
    ab += dot(x, y);
    bb += dot(y, y);
    xa += dot(x, r);
    xb += dot(y, r);
  }
  const det = aa * bb - ab * ab,
    chord = dist(a, z);
  let l = (xa * bb - xb * ab) / det,
    r = (aa * xb - ab * xa) / det;
  if (!(l > 0.000001 * chord && r > 0.000001 * chord)) l = r = chord / 3;
  return [a, add(a, mul(left, l)), add(z, mul(right, r)), z];
}
// Schneider: chord-length parameters, two tangent-constrained handles,
// Newton reparameterization, recursive splitting at maximum squared error.
export function schneider(p, error) {
  const result = [];
  function fit(q, left, right) {
    if (q.length === 2) {
      const d = dist(...q) / 3;
      result.push([
        q[0],
        add(q[0], mul(left, d)),
        add(q[1], mul(right, d)),
        q[1],
      ]);
      return;
    }
    let u = [0];
    for (let i = 1; i < q.length; i++) u.push(u.at(-1) + dist(q[i], q[i - 1]));
    u = u.map((t) => t / (u.at(-1) || 1));
    let split = 1;
    for (let attempt = 0; attempt < 4; attempt++) {
      const c = leastSquares(q, u, left, right);
      let worst = -1;
      for (let i = 1; i < q.length - 1; i++) {
        const d = dist(q[i], cubic(c, u[i]));
        if (d > worst) {
          worst = d;
          split = i;
        }
      }
      if (worst <= error) {
        result.push(c);
        return;
      }
      if (worst > 4 * error) break;
      const next = u.map((t, i) => {
        if (!i || i === q.length - 1) return t;
        const v = 1 - t;
        const d = mul(
          add(
            add(mul(sub(c[1], c[0]), v * v), mul(sub(c[2], c[1]), 2 * v * t)),
            mul(sub(c[3], c[2]), t * t),
          ),
          3,
        );
        const dd = mul(
          mix(
            add(sub(c[2], mul(c[1], 2)), c[0]),
            add(sub(c[3], mul(c[2], 2)), c[1]),
            t,
          ),
          6,
        );
        const residual = sub(cubic(c, t), q[i]);
        const denom = dot(d, d) + dot(residual, dd);
        return denom ? t - dot(residual, d) / denom : t;
      });
      if (next.some((t, i) => i && !(t > next[i - 1] && t <= 1))) break;
      u = next;
    }
    const middle = unit(sub(q[split - 1], q[split + 1]));
    fit(q.slice(0, split + 1), left, middle);
    fit(q.slice(split), mul(middle, -1), right);
  }
  fit(p, unit(sub(p[1], p[0])), unit(sub(p.at(-2), p.at(-1))));
  return result;
}
function flatten(c, out) {
  if (
    Math.max(segmentSq(c[1], c[0], c[3]), segmentSq(c[2], c[0], c[3])) <=
    0.04 ** 2
  ) {
    out.push(c[3]);
    return;
  }
  const a = mix(c[0], c[1], 0.5),
    b = mix(c[1], c[2], 0.5),
    d = mix(c[2], c[3], 0.5),
    e = mix(a, b, 0.5),
    f = mix(b, d, 0.5),
    m = mix(e, f, 0.5);
  flatten([c[0], a, e, m], out);
  flatten([m, f, d, c[3]], out);
}
function flattenAll(curves) {
  const out = [curves[0][0]];
  for (const c of curves) flatten(c, out);
  return out;
}
export function spline(ctrl, closed) {
  const q = closed
    ? [...ctrl, ...ctrl.slice(0, 3)]
    : [ctrl[0], ctrl[0], ...ctrl, ctrl.at(-1), ctrl.at(-1)];
  const c = [];
  for (let i = 0; i < q.length - 3; i++) {
    const [a, b, d, e] = q.slice(i, i + 4);
    c.push([
      mul(add(add(a, mul(b, 4)), d), 1 / 6),
      mix(b, d, 1 / 3),
      mix(b, d, 2 / 3),
      mul(add(add(b, mul(d, 4)), e), 1 / 6),
    ]);
  }
  return c;
}
// Bound continuous, symmetric curve deviation using sampled point-to-segment
// distance, the 1-Lipschitz distance function, and cubic subdivision flatness.
function metrics(raw, line, tolerance, flat = 0.04) {
  let max = 0,
    sum = 0,
    count = 0,
    halfStep = 0;
  const step = Math.min(0.8, tolerance * 0.35);
  for (const [from, to] of [
    [raw, line],
    [line, raw],
  ]) {
    for (let i = 1; i < from.length; i++) {
      const a = from[i - 1],
        b = from[i],
        d = dist(a, b),
        n = Math.max(1, Math.ceil(d / step));
      halfStep = Math.max(halfStep, d / n / 2);
      for (let j = 0; j <= n; j++) {
        const p = mix(a, b, j / n);
        let best = Infinity;
        for (let k = 1; k < to.length; k++) {
          best = Math.min(best, segmentSq(p, to[k - 1], to[k]));
          if (best === 0) break;
        }
        max = Math.max(max, best);
        sum += best;
        count++;
      }
    }
  }
  return {
    max: Math.sqrt(max),
    bound: Math.sqrt(max) + halfStep + flat,
    rms: Math.sqrt(sum / count),
  };
}
function curveOps(curves, closed, tangentBudget) {
  const rounded = curves.map((c) => c.map(grid)),
    ops = [["P_MOVE", rounded[0][0]]];
  let previous = null;
  for (const c of rounded) {
    const reflected = previous ? sub(mul(c[0], 2), previous) : null;
    const a = sub(c[1], c[0]),
      b = reflected && sub(reflected, c[0]);
    const smooth =
      reflected &&
      (dist(reflected, c[1]) === 0 ||
        (dot(unit(a), unit(b)) > 0.98 &&
          dist(reflected, c[1]) <= tangentBudget));
    const code = smooth ? "P_SCUBICS" : "P_CUBICS";
    if (smooth) c[1] = reflected;
    if (ops.at(-1)[0] !== code) ops.push([code, []]);
    ops.at(-1)[1].push(smooth ? c.slice(2) : c.slice(1));
    previous = c[2];
  }
  if (closed) ops.push(["P_CLOSE"]);
  return { ops, curves: rounded };
}
export function wrap(paths, closed) {
  return [
    ["PUSH"],
    ["FILL", closed ? 1 : 0],
    ["STROKE", 1],
    ...paths.flat(),
    ["P_END", closed ? 7 : 2],
    ["POP"],
  ];
}
export function polyPath(p, closed) {
  return [
    ["P_MOVE", grid(p[0])],
    ["P_LINES", p.slice(1).map(grid)],
    ...(closed ? [["P_CLOSE"]] : []),
  ];
}
export function fitStroke(
  input,
  { tolerance = 2, closed = false, method = "RDP", size },
) {
  let raw = clean(input);
  if (raw.length < 2) throw Error("Draw a longer stroke.");
  if (closed && dist(raw[0], raw.at(-1)) > 0) raw = [...raw, raw[0]];
  if (raw.length > 4096)
    throw Error("This study supports 4,096 samples per stroke.");
  const softened = raw.map((p, i) => {
    if (!i || i === raw.length - 1) return p;
    const d = sub(mix(raw[i - 1], raw[i + 1], 0.5), p);
    return add(p, mul(d, Math.min(0.32, (tolerance * 0.2) / (len(d) || 1))));
  });
  const simple = simplify(softened, tolerance * 0.5, method),
    candidates = [];
  function tryFit(family, ops, curves) {
    if (!curves.length) return;
    const line = flattenAll(curves);
    const err = metrics(raw, line, tolerance);
    if (err.bound <= tolerance)
      candidates.push({
        family,
        ops,
        line,
        ...err,
        bytes: size(wrap([ops], closed)),
      });
  }
  for (const e of [tolerance * 0.6, tolerance * 0.28]) {
    const p = clean(simple);
    if (p.length < 2) continue;
    const curves = schneider(p, e);
    for (const tangent of [0, tolerance * 0.6]) {
      const c = curveOps(curves, closed, tangent);
      tryFit("Cubic", c.ops, c.curves);
    }
  }
  for (const n of [4, 6, 8, 12, 18, 28, 42]) {
    const knots = resample(softened, closed ? n + 1 : n);
    if (closed) knots.pop();
    // Invert the local uniform-spline smoothing approximately, then score the actual V1 spline.
    const ctrl = knots.map((p, i) => {
      if (!closed && (!i || i === n - 1)) return grid(p);
      return grid(
        add(
          p,
          mul(
            sub(mul(p, 2), add(knots[(i + n - 1) % n], knots[(i + 1) % n])),
            1 / 6,
          ),
        ),
      );
    });
    tryFit(
      "B-spline",
      [
        ["P_MOVE", ctrl[0]],
        [closed ? "P_BSPLINE_CL" : "P_BSPLINE", ctrl.slice(1)],
      ],
      spline(ctrl, closed),
    );
  }
  // Repeated spline knots can preserve corners with short zero deltas on the wire.
  const vertices = clean(simple.map(grid));
  if (closed && vertices.length > 1 && dist(vertices[0], vertices.at(-1)) === 0)
    vertices.pop();
  if (vertices.length >= 3)
    for (const repeats of [2, 3]) {
      const controls = [];
      for (let i = 0; i < vertices.length; i++) {
        const p = vertices[i],
          a = vertices[(i + vertices.length - 1) % vertices.length],
          b = vertices[(i + 1) % vertices.length];
        const corner =
          (closed || (i > 0 && i < vertices.length - 1)) &&
          dot(unit(sub(p, a)), unit(sub(b, p))) < 0.95;
        for (let j = 0; j < (corner ? repeats : 1); j++) controls.push(p);
      }
      tryFit(
        "B-spline",
        [
          ["P_MOVE", controls[0]],
          [closed ? "P_BSPLINE_CL" : "P_BSPLINE", controls.slice(1)],
        ],
        spline(controls, closed),
      );
    }
  // Straight cubics provide an exact, quantized fallback for sharp corners.
  if (!candidates.length) {
    const q = simplify(
      raw,
      Math.max(0.01, (tolerance - 0.75) * 0.5),
      "RDP",
    ).map(grid);
    const c = curveOps(
      q.slice(1).map((b, i) => [q[i], q[i], b, b]),
      closed,
      0,
    );
    tryFit("Cubic", c.ops, c.curves);
  }
  candidates.sort((a, b) => a.bytes - b.bytes || a.bound - b.bound);
  return {
    best: candidates[0] || null,
    simple,
    rawBytes: size(wrap([polyPath(raw, closed)], closed)),
    simpleBytes: size(wrap([polyPath(simple, closed)], closed)),
    candidates,
  };
}
