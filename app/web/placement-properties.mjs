// Shared inspector for placed symbols and 3D projections.
import { resolve, span } from "./editor-model.mjs";

function placement(doc, id) {
  const target = resolve(doc, id);
  if (!target) return null;
  if (["M3_DRAW", "USE"].includes(target.op[0])) return target;
  if (target.op[0] !== "PUSH") return null;
  const [a, b] = span(target.list, target.index);
  const ops = target.list
    .slice(a, b)
    .filter((op) => ["M3_DRAW", "USE"].includes(op[0]));
  return ops.length === 1
    ? { ...target, op: ops[0], index: target.list.indexOf(ops[0]) }
    : null;
}
function inheritedWidth(list, index) {
  let width = 1;
  const saved = [];
  for (const op of list.slice(0, index)) {
    if (op[0] === "WIDTH") width = op[1];
    if (op[0] === "PUSH") saved.push(width);
    if (op[0] === "POP" && saved.length) width = saved.pop();
  }
  return width;
}
function setWidth(node, width) {
  const { list, index } = node;
  if (list[index - 1]?.[0] === "WIDTH" && list[index + 1]?.[0] === "POP") {
    list[index - 1][1] = width;
    return 0;
  }
  list.splice(index, 1, ["PUSH"], ["WIDTH", width], node.op, ["POP"]);
  return 2;
}
export function placementInspector(host, doc, id, apply) {
  const target = placement(doc, id);
  if (!target) return false;
  const op = target.op;
  function field(label, value, write, { min = 0, max = 65535, step = 1 } = {}) {
    const box = document.createElement("input");
    box.type = "number";
    box.min = min;
    box.max = max;
    box.step = step;
    box.value = value;
    box.required = true;
    const row = document.createElement("label");
    row.textContent = label;
    row.append(box);
    host.append(row);
    box.onchange = () => {
      if (box.reportValidity() && box.valueAsNumber !== value)
        apply(() => write(box.valueAsNumber));
    };
  }
  const heading = document.createElement("h3");
  heading.textContent = op[0] === "USE" ? "Symbol placement" : "3D projection";
  host.append(heading);
  if (op[0] === "USE") {
    field(
      "Symbol size (%)",
      (op[3] * 100) / 16,
      (v) => {
        op[3] = Math.round((v * 16) / 100);
      },
      { min: 6.25, step: 6.25 },
    );
    field(
      "Stroke weight (grid units)",
      inheritedWidth(target.list, target.index) / 2,
      (v) => setWidth(target, Math.round(v * 2)),
      { step: 0.5 },
    );
    return true;
  }
  field(
    "Centre X",
    op[2][0],
    (v) => {
      op[2][0] = v;
    },
    { min: -65535 },
  );
  field(
    "Centre Y",
    op[2][1],
    (v) => {
      op[2][1] = v;
    },
    { min: -65535 },
  );
  field(
    "Projection size (%)",
    (op[3] * 100) / 16,
    (v) => {
      op[3] = Math.round((v * 16) / 100);
    },
    { min: 6.25, step: 6.25 },
  );
  const shade = document.createElement("input");
  shade.type = "checkbox";
  shade.checked = Boolean(op[4] & 1);
  const row = document.createElement("label");
  row.append(shade, " Light faces");
  host.append(row);
  shade.onchange = () =>
    apply(() => {
      op[4] = (op[4] & ~1) | Number(shade.checked);
    });
  // Only edit the definition that the receiver uses at this placement.
  let mesh;
  for (const chunk of doc.chunks) {
    for (const candidate of chunk.ops ?? []) {
      if (candidate === op) break;
      if (
        candidate[1] === op[1] &&
        [
          "M3_MESH",
          "M3_WIRE",
          "M3_EXTRUDE",
          "M3_LATHE",
          "M3_PLACE",
          "M3_REPEAT",
        ].includes(candidate[0])
      )
        mesh = candidate;
    }
    if (chunk.ops?.includes(op)) break;
  }
  if (mesh?.[0] === "M3_MESH") {
    field("Mesh paint", mesh[2], (v) => {
      mesh[2] = v;
    });
    const picker = document.createElement("input");
    picker.type = "number";
    picker.min = 1;
    picker.max = mesh[3].length;
    picker.step = 1;
    picker.value = 1;
    const row = document.createElement("label");
    row.append("Vertex ", picker);
    host.append(row);
    const values = document.createElement("div");
    host.append(values);
    const show = () => {
      if (!picker.reportValidity()) return;
      values.replaceChildren();
      const p = mesh[3][picker.valueAsNumber - 1];
      if (!p) return;
      for (const [i, axis] of ["X", "Y", "Z"].entries()) {
        field(
          "Vertex " + axis,
          p[i],
          (v) => {
            p[i] = v;
          },
          { min: -65535 },
        );
        values.append(host.lastChild);
      }
    };
    picker.onchange = show;
    show();
  }
  return true;
}
