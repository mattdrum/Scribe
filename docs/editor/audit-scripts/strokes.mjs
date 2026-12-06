// Compare receiver pixels as well as SVG references: a dangling paint URL
// changes the markup while leaving the stroke invisible.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { codecs, pages } from "./codecs.mjs";
import { witnesses } from "./witnesses.mjs";
import { blankDoc, clone } from "../../../web/model.js";

function pixels(bytes) {
  const frame = pages.render(bytes);
  try {
    return createHash("sha256").update(frame.rgba).digest("hex");
  } finally {
    frame.free();
  }
}
const w = witnesses(),
  visible = {};
for (const [name, c] of w) {
  try {
    visible[name] = pixels(c.bytes) !== pixels(c.base);
  } catch {
    visible[name] = null;
  }
}
const doc = blankDoc(164, 110);
doc.chunks[0].bg = 2;
const draw = (ops) => {
  const d = clone(doc);
  d.chunks[1].ops = ops;
  return codecs.Pages.encode(d);
};
const stroke = [
  ["MOVE", [14, 90]],
  [
    "POLYLINE",
    [
      [14, 90],
      [64, 18],
      [130, 88],
    ],
  ],
];
const variants = {};
for (const [name, values, make] of [
  ["cap and join", [0, 1, 2, 4, 5, 6, 8, 9, 10], (i) => [["WIDTH", 16], ["CAPJOIN", i], ...stroke]],
  ["start marker", [0, 1, 2, 3, 4, 5], (i) => [["MARKERS", i, 0, 9], ...stroke]],
  ["end marker", [0, 1, 2, 3, 4, 5], (i) => [["MARKERS", 0, i, 9], ...stroke]],
  ["width", [1, 2, 4, 8, 16], (i) => [["WIDTH", i], ...stroke]],
  ["dash", [[], [8, 4], [1, 4], [8, 4, 1, 4], [14, 4], [3, 2, 5, 4]], (v) => [["DASH", v], ...stroke]],
  [
    "hatch",
    [0, 1, 2, 3, 4, 5, 6],
    (i) => [["HATCH", 20, i, 8, 3, 1, 2], ["STROKE", 21], ["WIDTH", 20], ...stroke],
  ],
]) {
  const hashes = values.map((v) => pixels(draw(make(v))));
  variants[name] = {
    cases: values.length,
    distinct: new Set(hashes).size,
    groups: values.map((_, i) => hashes.indexOf(hashes[i])),
  };
}
const examples = {
  "connector geometry": [
    [
      ["MOVE", [12, 12]],
      ["LINE", [140, 80]],
    ],
    [
      [
        "POLYLINE",
        [
          [12, 12],
          [140, 12],
          [140, 80],
        ],
      ],
    ],
    [
      ["P_MOVE", [12, 12]],
      [
        "P_CUBIC",
        [
          [40, 100],
          [120, 10],
          [140, 80],
        ],
      ],
      ["P_END", 2],
    ],
  ],
  "text path alignment and offset": [
    [0, 0],
    [1, 0],
    [2, 0],
    [1, 8],
  ].map(([a, o]) => [
    ["P_MOVE", [18, 84]],
    [
      "P_LINES",
      [
        [84, 28],
        [148, 84],
      ],
    ],
    ["TEXTPATH", a, o, "W1QTH"],
  ]),
  "dash phase": [0, 3, 7].map((i) => [["DASH", [10, 6]], ["DASHOFF", i], ...stroke]),
  "map line modes": [0, 1, 2].map((i) => [
    ["MAPVIEW", [5, 4], 150, 100, 8500000, -17000000, -8500000, 17000000, 0, 0],
    ["MLINE", 5500000, -12000000, -1000000, 11000000, i, ""],
  ]),
};
for (const [name, documents] of Object.entries(examples)) {
  const hashes = documents.map((ops) => pixels(draw(ops)));
  variants[name] = { cases: hashes.length, distinct: new Set(hashes).size };
}
const table = w.get("TABLE"),
  tableDoc = codecs.Pages.decode(table.bytes);
const [tci, , toi] = table.path;
tableDoc.chunks[tci].ops.splice(toi, 0, ["STROKE", 5]);
variants.tableStrokeChanges = pixels(table.bytes) !== pixels(codecs.Pages.encode(tableDoc));
const packed = (n) =>
  pages.command_sizes(
    JSON.stringify([
      ["P_MOVE", [0, 0]],
      ["P_TQUADS", Array.from({ length: n }, (_, i) => [2 * (i + 1), i % 2 ? 0 : 2])],
    ]),
  )[1];
assert.equal(packed(9) - packed(8), 1);
const over = pages.command_sizes(
  JSON.stringify([
    ["P_MOVE", [0, 0]],
    [
      "P_TQUADS",
      [
        [32, 32],
        [64, 64],
      ],
    ],
  ]),
)[1];
const pattern = w.get("PATTERN");
const svg = pages.svg(pattern.bytes);

const d = codecs.Pages.decode(pattern.bytes);
d.chunks[1].ops = [];
const patternVisible = pixels(pattern.bytes) !== pixels(codecs.Pages.encode(d));
const paintDefinition = svg.includes('id="pat20"');
const schematic = JSON.parse(pages.schematic_palette());
const groups = new Set(schematic.map((part) => part.group));
console.log(
  JSON.stringify(
    {
      visible,
      variants,
      waveBytes: [packed(8), packed(9)],
      outsideNibbleBytes: over,
      pattern: { url: svg.includes("url(#pat20)"), paintDefinition, patternVisible },
      schematic: {
        count: schematic.length,
        groups: [...groups].sort(),
        rails: schematic.filter((p) => /rail|bus/i.test(p.name)).map((p) => p.name),
        bus: schematic.some((p) => /bus/i.test(p.name)),
      },
    },
    null,
    2,
  ),
);
