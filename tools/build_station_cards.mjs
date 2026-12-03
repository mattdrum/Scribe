// Compile the editable layout sources to receiver-side templates. Card files carry only the reference.
import fs from "node:fs";
import { templates, templateDoc } from "../web/templates.js";
const role = ["call", "name", "qth", "tagline", "message"];
const themes = [
  { id: 1, name: "Original", kind: "horizontal" },
  {
    id: 2,
    name: "Coast · gradient",
    kind: "horizontal",
    colors: ["#12384c", "#168276"],
  },
  {
    id: 3,
    name: "Sunset · gradient",
    kind: "vertical",
    colors: ["#382e58", "#b44b63"],
  },
  {
    id: 4,
    name: "Aurora · radial",
    kind: "radial",
    colors: ["#18756c", "#182c51"],
  },
  {
    id: 5,
    name: "Midnight · solid",
    kind: "solid",
    colors: ["#26394c", "#26394c"],
  },
];
const manifest = {
  pack_id: 2,
  version: 1,
  templates: [],
  themes: themes.map((t) => ({ id: t.id, label: t.name })),
  compiled: {},
};
for (const [i, item] of templates.entries()) {
  const tid = i + 1;
  manifest.templates.push({
    id: tid,
    label: item.name,
    fields: role.map((k) => "{" + k + "}"),
    slots: role,
    inputs: item.fields,
    // Available line widths in canvas units, including a gutter before the next column.
    field_widths: item.motif ? [366, 366, 338, 212, 570] : [544, 544, 544, 544, 544],
    default_theme: 1,
  });
  for (const theme of themes) {
    const d = templateDoc(item, role.map((_, i) => "FIELD" + i));
    const h = d.chunks[0],
      header = [],
      [from, to] = theme.colors || item.sky || ["#145653", "#1b2d3a"];
    const color = (slot, hex) => [
      "COLOR",
      slot,
      ...hex
        .slice(1)
        .match(/../g)
        .map((v) => parseInt(v, 16)),
    ];
    header.push(color(20, from), color(21, to));
    const grad =
      theme.kind === "radial"
        ? [
            "RADGRAD",
            28,
            320,
            104,
            330,
            [
              [0, 21],
              [255, 22],
            ],
          ]
        : [
            "LINGRAD",
            28,
            0,
            0,
            theme.kind === "vertical" ? 0 : 640,
            theme.kind === "vertical" ? 210 : 0,
            [
              [0, 21],
              [255, 22],
            ],
          ];
    header.push(grad);
    const ops = d.chunks[1].ops.map((op) => {
      if (op[0] === "TEXT" && /^FIELD\d_*$/.test(op[2]))
        return ["FIELD", op[1], Number(op[2][5])];
      if (["FILL", "STROKE", "TCOLOR"].includes(op[0])) {
        if (item.motif && op[1] === 19)
          return [op[0], theme.kind === "solid" ? 21 : 29];
        if (!item.motif && op[1] === 17)
          return [op[0], op[0] === "FILL" && theme.kind !== "solid" ? 29 : 21];
        if (!item.motif && op[1] === 18) return [op[0], 22];
      }
      return op;
    });
    manifest.compiled[tid + "-" + theme.id] = {
      type: "T",
      tid: tid + 2000,
      w: h.w,
      h: h.h,
      bg: h.bg,
      cmode: 0,
      ops: [...header, ...ops],
    };
  }
}
const path = new URL("../spec/station-cards/library-v1.json", import.meta.url);
const contents = JSON.stringify(manifest) + "\n";
if (process.argv.includes("--check")) {
  if (contents !== fs.readFileSync(path, "utf8")) throw Error("Rebuild the station card library with node tools/build_station_cards.mjs");
} else {
  fs.writeFileSync(path, contents);
}
