// Synthetic coordinates in a fictional 320 × 200 document. No traced personal signature.
function sketch(nodes, steps = 8, noise = 0.7) {
  const points = [];
  nodes.slice(1).forEach((p, i) => {
    for (let j = 0; j < steps; j++) {
      const f = j / steps,
        k = i * steps + j,
        scale = Math.sin(f * Math.PI) * noise;
      points.push([
        nodes[i][0] * (1 - f) + p[0] * f + scale * Math.sin(k * 1.77),
        nodes[i][1] * (1 - f) + p[1] * f + scale * Math.cos(k * 1.09),
      ]);
    }
  });
  return [...points, nodes.at(-1)];
}
function loop(n, fn) {
  const p = Array.from({ length: n }, (_, i) => fn((i * 2 * Math.PI) / n, i));
  return [...p, p[0]];
}
export const corpus = [
  {
    name: "K2XYZ fictional signature",
    closed: false,
    points: sketch(
      [
        [26, 125],
        [43, 65],
        [35, 107],
        [64, 75],
        [39, 103],
        [71, 126],
        [88, 92],
        [108, 86],
        [88, 119],
        [114, 112],
        [128, 89],
        [143, 113],
        [151, 85],
        [163, 106],
        [197, 85],
        [171, 117],
        [216, 107],
      ],
      5,
    ),
  },
  {
    name: "Arrow",
    closed: false,
    points: sketch(
      [
        [31, 145],
        [228, 63],
        [193, 58],
        [228, 63],
        [212, 91],
      ],
      13,
    ),
  },
  {
    name: "Circle",
    closed: true,
    points: loop(82, (t, i) => [
      147 + (55 + 0.5 * Math.cos(i)) * Math.cos(t),
      97 + (55 + 0.4 * Math.sin(i)) * Math.sin(t),
    ]),
  },
  {
    name: "Filled freehand blob",
    closed: true,
    points: loop(94, (t) => [
      145 + (66 + 10 * Math.sin(3 * t)) * Math.cos(t),
      101 + (47 + 9 * Math.cos(3 * t + 0.5)) * Math.sin(t),
    ]),
  },
  {
    name: "Lantern map outline",
    closed: true,
    points: sketch(
      [
        [40, 112],
        [62, 80],
        [95, 83],
        [110, 64],
        [133, 71],
        [155, 42],
        [180, 52],
        [185, 74],
        [224, 78],
        [216, 111],
        [232, 133],
        [198, 141],
        [169, 129],
        [144, 150],
        [111, 134],
        [79, 145],
        [76, 128],
        [40, 112],
      ],
      5,
      1.2,
    ),
  },
];
