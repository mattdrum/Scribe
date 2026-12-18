// Select a V1 receipt and a control for each registry item. The browser runner
// opens both as files. Catalog documents stay in memory and are never published.
import { readFileSync } from "node:fs";
import { blankDoc, clone, dimHex, objectOps } from "../../../web/model.js";
import { codecs } from "./codecs.mjs";
import { corpus } from "./corpus.mjs";

export const registry = [
  ...readFileSync("spec/appendix-opcodes.md", "utf8").matchAll(
    /^\| `(0x\w\w)` \| `(\w+)` \| `([^`]+)` \|/gm,
  ),
].map(([, hex, name, fields]) => ({ hex, name, fields }));
const caps = [
  ...readFileSync("spec/registry.md", "utf8")
    .split("## Capability bits")[1]
    .split("Class by position")[0]
    .matchAll(/^\| (\d+) \| ([^|]+) \|/gm),
].map(([, bit, name]) => [Number(bit), name.trim()]);
export const capNames = new Map(caps);
const line = [
  ["MOVE", [40, 60]],
  ["LINE", [120, 96]],
];
const rect = ["RECT", [48, 48], 80, 48];
const text = ["TEXT", [64, 100], "W1QTH"];
const points = [
  [48, 48],
  [80, 96],
  [136, 48],
  [152, 104],
];
const head = [["P_MOVE", [36, 64]]],
  end = [["P_END", 2]];
const metadata = { type: "r", cmode: 0, ops: [["META", [[13, "locally edited"]]]] };
export function symbol75() {
  const doc = blankDoc();
  // Reproduce the audited Pages file, including its original paper field.
  doc.chunks[0].bg = 0xffffff;
  doc.chunks.splice(1, 0, {
    type: "S",
    cmode: 0,
    ops: [
      [
        "SYMDEF",
        1,
        [
          ["STROKE", 1],
          ["FILL", 0],
          ["WIDTH", 2],
          ["ELLIPSE", [0, 0], 64, 48],
        ],
      ],
    ],
  });
  doc.chunks[2].ops = objectOps(224, 176, 0, [["USE", 1, [0, 0], 16]]);
  doc.chunks.push(clone(metadata));
  return doc;
}
function one(ops) {
  const doc = blankDoc(256, 192);
  doc.chunks[0].bg = 2;
  doc.chunks[1].ops = ops;
  return doc;
}
export function witnesses() {
  const cases = new Map();
  function add(name, doc, control, path, source) {
    if (cases.has(name)) return;
    const bytes = codecs.Pages.encode(doc);
    const base = codecs.Pages.encode(control);
    cases.set(name, { name, bytes, base, path, source });
  }
  function draw(op, before = [], after = []) {
    add(
      op[0],
      one([...before, op, ...after]),
      one([...before, ...after]),
      [1, "ops", before.length],
      "synthetic",
    );
  }
  for (const op of [
    ["NOP"],
    ["END"],
    ["LAYER", 0, 0, "Drawing"],
    ["REQLIB", 2, 1, { $hex: "00000000" }],
    ["XOP", 64, { $hex: dimHex([40, 60], [140, 80]) }],
    ["XOPM", 91, { $hex: "01" }],
  ])
    draw(op, [], line);
  for (const op of [
    ["FILL", 5],
    ["STROKE", 5],
    ["WIDTH", 10],
    ["CAPJOIN", 5],
    ["DASH", [8, 5]],
    ["ALPHA", 100],
    ["MARKERS", 1, 5, 8],
    ["DASHOFF", 3],
  ]) {
    draw(op, op[0] === "DASHOFF" ? [["DASH", [8, 5]]] : [], [["POLYLINE", points], rect]);
  }
  for (const op of [
    ["FONT", 4],
    ["TSIZE", 32],
    ["TALIGN", 1],
    ["TCOLOR", 5],
  ])
    draw(op, [], [text]);
  draw(["SHIFT", 1], [], [["POLYLINE", points]]);
  for (const op of [
    ["COLOR", 20, 30, 120, 50],
    ["COLORA", 20, 30, 120, 50, 128],
    [
      "LINGRAD",
      20,
      40,
      60,
      120,
      96,
      [
        [0, 5],
        [255, 13],
      ],
    ],
    [
      "RADGRAD",
      20,
      75,
      75,
      40,
      [
        [0, 5],
        [255, 13],
      ],
    ],
    ["HATCH", 20, 4, 8, 2, 5, 2],
    [
      "PATTERN",
      20,
      8,
      8,
      [
        ["FILL", 5],
        ["RECT", [0, 0], 4, 4],
      ],
    ],
  ]) {
    const base = one([["STROKE", 21], ["WIDTH", 12], ...line]);
    const doc = clone(base);
    doc.chunks[0].ops = [op];
    add(op[0], doc, base, [0, "ops", 0], "synthetic stroke");
  }
  for (const op of [
    ["MOVE", [48, 72]],
    ["LINE", [120, 96]],
    ["POLYLINE", points],
    ["POLYGON", points],
    rect,
    ["RRECT", [48, 48], 80, 48, 12],
    ["CIRCLE", [80, 72], 24],
    ["ELLIPSE", [96, 72], 32, 16],
    ["ARC", [96, 80], 32, 0, 300],
    ["PIE", [96, 80], 32, 0, 300],
  ]) {
    draw(op, op[0] === "LINE" ? [line[0]] : [], op[0] === "MOVE" ? [line[1]] : []);
  }
  draw(["CLIPRECT", [48, 50], 20, 32], [], [rect]);
  draw(["CLIP", 0], [...head, ["P_LINES", points], ["P_CLOSE"]], [rect]);
  draw(head[0], [], [["P_LINES", points], ...end]);
  const cubic = [
      [48, 20],
      [98, 120],
      [160, 64],
    ],
    pair = [
      [64, 30],
      [120, 80],
    ];
  for (const op of [
    ["P_LINE", [140, 72]],
    ["P_LINES", points],
    ["P_CUBIC", cubic],
    ["P_CUBICS", [cubic]],
    ["P_SCUBIC", pair],
    ["P_SCUBICS", [pair]],
    ["P_QUAD", pair],
    ["P_QUADS", [pair]],
    ["P_TQUAD", [160, 104]],
    [
      "P_TQUADS",
      [
        [130, 110],
        [150, 90],
        [170, 110],
      ],
    ],
    ...["P_CATMULL", "P_CATMULL_CL", "P_BSPLINE", "P_BSPLINE_CL"].map((n) => [n, points]),
  ]) {
    draw(op, op[0].startsWith("P_T") ? [...head, ["P_QUAD", pair]] : head, end);
  }
  draw(["P_CLOSE"], [...head, ["P_LINES", points]], end);
  draw(end[0], [...head, ["P_LINES", points]]);
  draw(text);
  draw(["TEXTPATH", 0, 1, "W1QTH"], [...head, ["P_LINES", points]]);
  draw(["QR", [32, 32], 2, 1, "W1QTH"]);
  draw(["LINK", [32, 32], 48, 32, 1, "0"], [], [rect]);
  for (const op of [
    ["TRANSLATE", 20, 10],
    ["ROTATE", 32],
    ["SCALE", 160, 192],
    ["MATRIX", 256, 0, 64, 256, 0, 0],
  ])
    draw(op, [["PUSH"]], [rect, ["POP"]]);
  add(
    "PUSH",
    one([["PUSH"], ["TRANSLATE", 32, 0], rect, ["POP"], rect]),
    one([["TRANSLATE", 32, 0], rect, rect]),
    [1, "ops", 0],
    "paired scope",
  );
  draw(["POP"], [["PUSH"], ["TRANSLATE", 32, 0], rect], [rect]);
  draw(["REPEAT", 3, 24, 0, 16, [rect]]);
  draw(["OBJ", 1, [80, 80]], [], [rect, ["OBJ_END"]]);
  draw(["OBJ_END"], [["OBJ", 1, [80, 80]], rect], [rect]);
  for (let i = 240; i < 256; i++)
    draw(["PRIV_" + i.toString(16).toUpperCase(), { $hex: "0112" }], [], [rect]);
  const field = one([]);
  field.chunks = [
    field.chunks[0],
    { type: "T", cmode: 0, tid: 3, w: 256, h: 192, bg: 2, ops: [["FIELD", [48, 72], 0]] },
  ];
  field.chunks[1] = codecs.Pages.decode(codecs.Pages.encode(field)).chunks[1];
  field.chunks.push({ type: "F", cmode: 0, tid: 3, tcrc: field.chunks[1].tcrc, values: ["W1QTH"] });
  const noField = clone(field);
  noField.chunks[1].ops = [];
  noField.chunks[1].tcrc = noField.chunks[2].tcrc = codecs.Pages.decode(codecs.Pages.encode({...noField,chunks:[noField.chunks[1]]})).chunks[0].tcrc;
  add("FIELD", field, noField, [1, "ops", 0], "synthetic filled template");
  add(
    "chunk T",
    field,
    { ...field, chunks: field.chunks.filter((c) => c.type !== "T") },
    [1],
    "synthetic filled template",
  );
  add(
    "chunk F",
    field,
    { ...field, chunks: field.chunks.filter((c) => c.type !== "F") },
    [2],
    "synthetic filled template",
  );
  const starter = JSON.parse(readFileSync("spec/starter/vectors.json", "utf8")).tplref[0];
  const ref = one([]);
  ref.chunks.push({ type: "x", ext_id: 67, cmode: 0, data: { $hex: starter.payload_hex } });
  for (const key of ["ext 67", "chunk x"]) add(key, ref, one([]), [2], "registered starter reference");
  const sy = symbol75(),
    noSymbol = clone(sy);
  noSymbol.chunks[1].ops = [];
  add("SYMDEF", sy, noSymbol, [1, "ops", 0], "75-byte ellipse");
  const noInstance = clone(sy);
  noInstance.chunks[2].ops.splice(3, 1);
  add("USE", sy, noInstance, [2, "ops", 3], "75-byte ellipse");

  // Prefer short, admitted published catalog examples for the remaining object types.
  const map = {
    path: "synthetic map",
    bytes: Buffer.from(readFileSync(new URL("./fixtures/map.hex", import.meta.url), "utf8").trim(), "hex"),
  };
  const examples = [...corpus()]
    .filter((e) => /^(samples\/|scribe\/samples\/|app\/web\/examples\/|spec\/)/.test(e.path))
    .sort((a, b) => a.bytes.length - b.bytes.length);
  for (const { path: source, bytes } of [map, ...examples]) {
    let doc;
    try {
      doc = codecs.Pages.decode(bytes);
      if (doc.reject || doc.undecodable?.length) continue;
      codecs.Pages.encode(doc);
    } catch {
      continue;
    }
    for (const [ci, chunk] of doc.chunks.entries()) {
      if (!cases.has("chunk " + chunk.type)) {
        const control = clone(doc);
        control.chunks.splice(ci, 1);
        add("chunk " + chunk.type, doc, control, [ci], source);
      }
      for (const [oi, op] of (chunk.ops || []).entries()) {
        const names = [op[0]];
        if (op[0] === "XOP" && op[1] === 64) names.push("ext 64");
        for (const n of names) {
          if (cases.has(n)) continue;
          const control = clone(doc);
          control.chunks[ci].ops.splice(oi, 1);
          add(n, doc, control, [ci, "ops", oi], source);
        }
      }
      if (chunk.type === "x") {
        const control = clone(doc);
        control.chunks.splice(ci, 1);
        add("ext " + chunk.ext_id, doc, control, [ci], source);
      }
    }
  }
  add("chunk S", sy, { ...sy, chunks: sy.chunks.filter((c) => c.type !== "S") }, [1], "75-byte ellipse");
  const empty = one([rect]);
  const mandatory = clone(empty);
  mandatory.chunks.push({ type: "X", ext_id: 91, data: { $hex: "01" }, cmode: 0 });
  add("chunk X", mandatory, empty, [2], "unrecognized mandatory extension");
  for (const op of [
    ["TPQ", 8],
    ["TONE", 0, 440, 4, 160, 0],
    ["WAIT", 10],
    ["START", 10],
    ["VOLUME", 64],
  ]) {
    const audio = one([rect]);
    audio.chunks.push({ type: "u", cmode: 0, ops: [op, ["TONE", 1, 660, 4, 160, 0]] });
    const control = clone(audio);
    control.chunks[2].ops.shift();
    add(op[0], audio, control, [2, "ops", 0], "synthetic local sound");
  }
  const hash = one([rect]);
  hash.chunks.push({ type: "r", cmode: 0, ops: [["HASH", 1, 0, { $hex: "fedcba98" }]] });
  add("HASH", hash, empty, [2, "ops", 0], "illustrative digest record");
  draw(
    [
      "M3_MESH",
      1,
      5,
      [
        [0, 0, 0],
        [18, 0, 0],
        [0, 18, 5],
      ],
      [[0, 1, 2]],
    ],
    [],
    [["M3_DRAW", 1, [80, 80], 256, 3]],
  );
  cases.delete("chunk Q"); // Unknown mandatory test input, outside the named chunk registry.
  for (const [bit, name] of caps) {
    const off = one([rect]);
    off.caps = 0;
    const on = clone(off);
    on.caps = bit;
    add("cap " + name, on, off, [], "isolated header mask " + bit);
  }
  return cases;
}
