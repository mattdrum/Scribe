// Geometric templates; no learned weights or user recordings in the recognizer.
// $P uses an arclength-resampled, normalized cloud and bidirectional greedy assignment.
import { dist, grid } from "./fit.mjs";
const ring = (p) => [...p, p[0]],
  circle = Array.from({ length: 49 }, (_, i) => [
    Math.cos((i * Math.PI) / 24),
    Math.sin((i * Math.PI) / 24),
  ]);
const corners = [
  [-1, -1],
  [1, -1],
  [1, 1],
  [-1, 1],
];
const rounded = [];
for (let k = 0; k < 4; k++) {
  const sx = [1, 1, -1, -1][k],
    sy = [-1, 1, 1, -1][k];
  for (let i = 0; i <= 5; i++) {
    const a = ((k - 1 + i / 5) * Math.PI) / 2;
    rounded.push([
      sx * 0.65 + 0.35 * Math.cos(a),
      sy * 0.65 + 0.35 * Math.sin(a),
    ]);
  }
}
const star = Array.from({ length: 10 }, (_, i) => {
  const a = (i * Math.PI) / 5 - Math.PI / 2,
    r = i % 2 ? 0.42 : 1;
  return [Math.cos(a) * r, Math.sin(a) * r];
});
const uStar = Array.from({ length: 5 }, (_, i) => {
  const a = (4 * i * Math.PI) / 5 - Math.PI / 2;
  return [Math.cos(a), Math.sin(a)];
});
const oval = (x, y, r) => circle.map(([a, b]) => [x + r * a, y + r * b]);
export const templates = [
  [
    "Line",
    [
      [
        [-1, 0],
        [1, 0],
      ],
    ],
  ],
  [
    "Arrow",
    [
      [
        [-1, 0],
        [1, 0],
        [0.55, -0.35],
        [1, 0],
        [0.55, 0.35],
      ],
    ],
  ],
  [
    "Double arrow",
    [
      [
        [-0.55, -0.35],
        [-1, 0],
        [-0.55, 0.35],
        [-1, 0],
        [1, 0],
        [0.55, -0.35],
        [1, 0],
        [0.55, 0.35],
      ],
    ],
  ],
  ["Ellipse", [circle]],
  ["Rectangle", [ring(corners)]],
  ["Rounded box", [ring(rounded)]],
  [
    "Triangle",
    [
      ring([
        [0, -1],
        [1, 1],
        [-1, 1],
      ]),
    ],
  ],
  [
    "Check",
    [
      [
        [-1, 0],
        [-0.4, 0.7],
        [1, -0.85],
      ],
    ],
  ],
  [
    "X",
    [
      [
        [-1, -1],
        [1, 1],
      ],
      [
        [-1, 1],
        [1, -1],
      ],
    ],
  ],
  ["Star", [ring(star)]],
  ["Star", [ring(uStar)]],
  [
    "Tent",
    [
      ring([
        [0, -13],
        [14, 12],
        [-14, 12],
      ]),
      ring([
        [0, 0],
        [5, 12],
        [-5, 12],
      ]),
    ],
    533,
  ],
  [
    "Radio",
    [
      ring([
        [-30, -16],
        [30, -16],
        [30, 16],
        [-30, 16],
      ]),
      oval(-15, 0, 8),
      ring([
        [2, -8],
        [24, -8],
        [24, 0],
        [2, 0],
      ]),
      oval(8, 8, 2),
      oval(18, 8, 2),
    ],
    131,
  ],
  [
    "Flag",
    [
      [
        [-8, -15],
        [-8, 15],
      ],
      ring([
        [-8, -15],
        [12, -8],
        [-8, -1],
      ]),
    ],
    513,
  ],
  [
    "First aid",
    [
      ring([
        [-4, -13],
        [4, -13],
        [4, -4],
        [13, -4],
        [13, 4],
        [4, 4],
        [4, 13],
        [-4, 13],
        [-4, 4],
        [-13, 4],
        [-13, -4],
        [-4, -4],
      ]),
    ],
    529,
  ],
  [
    "Radio beacon",
    [
      [
        [0, -12],
        [0, 13],
      ],
      [
        [0, -12],
        [-8, -4],
      ],
      [
        [0, -12],
        [8, -4],
      ],
      [
        [-6, 13],
        [6, 13],
      ],
    ],
    538,
  ],
];
function bounds(pts) {
  let x = Infinity,
    y = Infinity,
    X = -Infinity,
    Y = -Infinity;
  for (const p of pts) {
    x = Math.min(x, p[0]);
    y = Math.min(y, p[1]);
    X = Math.max(X, p[0]);
    Y = Math.max(Y, p[1]);
  }
  return { x, y, w: X - x, h: Y - y, cx: (x + X) / 2, cy: (y + Y) / 2 };
}
function samples(parts, count = 32) {
  const edges = [];
  let total = 0;
  for (const path of parts)
    for (let i = 1; i < path.length; i++) {
      const d = dist(path[i - 1], path[i]);
      if (d) {
        edges.push([path[i - 1], path[i], total, d]);
        total += d;
      }
    }
  if (!edges.length) return [];
  let j = 0;
  return Array.from({ length: count }, (_, i) => {
    const t = (total * i) / (count - 1);
    while (j < edges.length - 1 && t > edges[j][2] + edges[j][3]) j++;
    const [a, b, s, d] = edges[j],
      f = (t - s) / d;
    return [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])];
  });
}
function norm(p) {
  const b = bounds(p),
    s = Math.max(b.w, b.h, 1e-8),
    cx = p.reduce((a, v) => a + v[0], 0) / p.length,
    cy = p.reduce((a, v) => a + v[1], 0) / p.length;
  return p.map((v) => [(v[0] - cx) / s, (v[1] - cy) / s]);
}
const rotate = (p, a) => [
  p[0] * Math.cos(a) - p[1] * Math.sin(a),
  p[0] * Math.sin(a) + p[1] * Math.cos(a),
];
function greedy(a, b, start) {
  const used = new Uint8Array(b.length);
  let sum = 0;
  for (let k = 0; k < a.length; k++) {
    const p = a[(start + k) % a.length];
    let best = Infinity,
      at = 0;
    for (let j = 0; j < b.length; j++)
      if (!used[j]) {
        const d = (p[0] - b[j][0]) ** 2 + (p[1] - b[j][1]) ** 2;
        if (d < best) {
          best = d;
          at = j;
        }
      }
    used[at] = 1;
    sum += (1 - k / a.length) * Math.sqrt(best);
  }
  return sum / ((a.length + 1) / 2);
}
function rough(a, b) {
  let sum = 0;
  for (const p of a) {
    let d = Infinity;
    for (const q of b) d = Math.min(d, (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2);
    sum += d;
  }
  return sum / a.length;
}
const prepared = templates.map(([name, parts, id]) => ({
  name,
  parts,
  id,
  box: bounds(parts.flat()),
  cloud: samples(parts),
}));
export function recognize(strokes, filled = false) {
  const input = samples(strokes);
  if (!input.length) return null;
  const pts = norm(input),
    best = new Map(),
    ib = bounds(input);
  const diagonal = Math.hypot(ib.w, ib.h);
  const closure = dist(input[0], input.at(-1)) / diagonal;
  const length = (parts) =>
    parts.reduce(
      (sum, line) =>
        sum + line.slice(1).reduce((n, p, i) => n + dist(p, line[i]), 0),
      0,
    );
  const inkLength = length(strokes);
  for (let step = 0; step < 24; step++) {
    const angle = (step * Math.PI) / 12,
      rot = input.map((p) => rotate(p, -angle)),
      box = bounds(rot);
    for (const t of prepared) {
      const { name, id } = t,
        stretch = [
          "Rectangle",
          "Rounded box",
          "Ellipse",
          "Triangle",
          "Check",
        ].includes(name);
      if (
        [
          "Ellipse",
          "Rectangle",
          "Rounded box",
          "Triangle",
          "Star",
          "First aid",
        ].includes(name) &&
        (strokes.length !== 1 || closure > 0.25)
      )
        continue;
      if (name === "Check" && (closure < 0.48 || strokes.length !== 1))
        continue;
      if (
        ["Flag", "Radio beacon"].includes(name) &&
        strokes.length !== t.parts.length
      )
        continue;
      if (stretch && Math.min(box.w, box.h) < Math.max(box.w, box.h) * 0.16)
        continue;
      if (name === "Line" && box.h > box.w * 0.13) continue;
      if (["Arrow", "Double arrow"].includes(name) && box.w < box.h) continue;
      const sx = stretch
        ? box.w / t.box.w
        : Math.max(box.w, box.h) / Math.max(t.box.w, t.box.h);
      const sy = stretch ? box.h / t.box.h : sx;
      if (!Number.isFinite(sx + sy)) continue;
      const convert = (p) =>
        rotate(
          [box.cx + (p[0] - t.box.cx) * sx, box.cy + (p[1] - t.box.cy) * sy],
          angle,
        );
      const candidateParts = t.parts.map((part) => part.map(convert));
      const ratio = inkLength / length(candidateParts);
      if (ratio < 0.7 || ratio > 1.38) continue;
      const cand = norm(samples(candidateParts)),
        r = rough(pts, cand) + rough(cand, pts);
      const old = best.get(name);
      if (!old || r < old.r)
        best.set(name, { ...t, angle, box, sx, sy, convert, cand, r });
    }
  }
  const finalists = [...best.values()].sort((a, b) => a.r - b.r).slice(0, 6);
  for (const c of finalists) {
    c.score = Infinity;
    for (
      let start = 0;
      start < pts.length;
      start += Math.floor(Math.sqrt(pts.length))
    ) {
      c.score = Math.min(
        c.score,
        greedy(pts, c.cand, start),
        greedy(c.cand, pts, start),
      );
    }
  }
  finalists.sort((a, b) => a.score - b.score);
  const c = finalists[0];
  if (!c) return null;
  const { name, id, angle, box, convert } = c,
    parts = c.parts.map((line) => line.map((p) => grid(convert(p))));
  let ops = [["PUSH"], ["STROKE", 1], ["FILL", filled ? 1 : 0]],
    label = name;
  if (id) {
    const anchor = grid(convert([0, 0]));
    ops.push(
      ["TRANSLATE", ...anchor],
      ["ROTATE", Math.round((angle * 1024) / (2 * Math.PI))],
      ["USE", id, [0, 0], Math.max(1, Math.round(c.sx * 16))],
    );
  } else if (["Ellipse", "Rectangle", "Rounded box"].includes(name)) {
    const center = grid(rotate([box.cx, box.cy], angle)),
      w = Math.max(1, Math.round(box.w)),
      h = Math.max(1, Math.round(box.h));
    ops.push(
      ["TRANSLATE", ...center],
      ["ROTATE", Math.round((angle * 1024) / (2 * Math.PI))],
    );
    if (name === "Ellipse") {
      const rx = Math.max(1, Math.round(w / 2)),
        ry = Math.max(1, Math.round(h / 2));
      if (Math.abs(rx - ry) / Math.max(rx, ry) < 0.09) {
        label = "Circle";
        ops.push(["CIRCLE", [0, 0], Math.round((rx + ry) / 2)]);
      } else ops.push(["ELLIPSE", [0, 0], rx, ry]);
    } else {
      const r = [
        name === "Rectangle" ? "RECT" : "RRECT",
        [-Math.round(w / 2), -Math.round(h / 2)],
        w,
        h,
      ];
      if (name === "Rounded box")
        r.push(Math.max(1, Math.round(Math.min(w, h) * 0.175)));
      ops.push(r);
    }
  } else if (name === "Line" || name.includes("arrow") || name === "Arrow") {
    if (name !== "Line")
      ops.push([
        "MARKERS",
        name === "Double arrow" ? 1 : 0,
        1,
        Math.max(4, Math.round(box.w * 0.17)),
      ]);
    ops.push(["MOVE", grid(convert([-1, 0]))], ["LINE", grid(convert([1, 0]))]);
  } else if (["Triangle", "Star"].includes(name))
    ops.push(["POLYGON", parts[0].slice(0, -1)]);
  else
    for (const line of parts)
      ops.push(["MOVE", line[0]], ["POLYLINE", line.slice(1)]);
  ops.push(["POP"]);
  // Rectangle/rounded box and circle/ellipse are intentional near-neighbours.
  const runner = finalists.find(
    (x) =>
      x.name !== name &&
      ![name, x.name].every((n) => ["Rectangle", "Rounded box"].includes(n)),
  );
  const margin = (runner?.score ?? 1) - c.score;
  return {
    label,
    ops,
    id,
    score: c.score,
    margin,
    offered: c.score < (id ? 0.055 : 0.075) && margin > 0.008,
    parts,
  };
}
