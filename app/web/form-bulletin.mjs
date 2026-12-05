import { FILE_CAP, readForm } from "./custom-form-model.mjs";

const HANDOFF = "scribe.reviewed-form.v1";

// This handoff stays in the current tab. Keep the editable response until a later review replaces it.
export function stageResponse(doc, savedId) {
  const token = crypto.randomUUID();
  const data = JSON.stringify(doc);
  if (new TextEncoder().encode(data).length > FILE_CAP) throw Error("Shorten some answers before preparing this response.");
  sessionStorage.setItem(HANDOFF, JSON.stringify({token, savedId, data}));
  return token;
}
export async function stagedResponse(token) {
  const row = JSON.parse(sessionStorage.getItem(HANDOFF) || "null");
  if (!row || row.token !== token) throw Error("This response review has expired. Reopen the form.");
  const doc = await readForm(row.data);
  if (doc.kind !== "response") throw Error("Choose a completed response.");
  return {doc, savedId: row.savedId};
}

export function answerLines(field, answer) {
  if (answer === undefined) return ["Not answered"];
  if (field.type === "boolean") return [answer ? "Yes" : "No"];
  const label = id => field.options.find(option => option.id === id).label;
  if (field.type === "many") return answer.length ? answer.map(label) : ["None selected"];
  if (field.type === "one") return [label(answer)];
  if (field.type === "combo") return [answer.text ?? label(answer.choice)];
  return [answer];
}

// Keep ordinary text compact. The bundled stroke font has a limited character set, so render
// international text with the sender's fonts into an ordinary PNG drawing operation.
function textOp(text, x, y, size) {
  if (/^[ -~]*$/u.test(text)) return ["TEXT", [x, y], text];
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  ctx.font = size * 2 + "px sans-serif";
  canvas.width = Math.ceil(ctx.measureText(text).width) + 6;
  canvas.height = size * 4;
  ctx.font = size * 2 + "px sans-serif";
  ctx.fillStyle = "#172e25";
  ctx.fillText(text, 2, size * 2 + 3);
  const raw = atob(canvas.toDataURL("image/png").split(",")[1]);
  const hex = Array.from(raw, char => char.charCodeAt(0).toString(16).padStart(2, "0")).join("");
  return ["IMAGE", [x, y - size - 2], Math.ceil(canvas.width / 2), size * 2, 1, {$hex: hex}];
}

function wrap(text, length) {
  const lines = [];
  for (const paragraph of text.replace(/\t/gu, "    ").split(/\r\n|[\r\n]/u)) {
    let chars = Array.from(paragraph);
    while (chars.length > length) {
      const space = chars.lastIndexOf(" ", length);
      const cut = space > 0 ? space : length;
      lines.push(chars.slice(0, cut).join(""));
      chars = chars.slice(space > 0 ? cut + 1 : cut);
    }
    lines.push(chars.join(""));
  }
  return lines;
}

export function responseDrawing({schema, answers}) {
  const width = 500, height = 640;
  const chunks = [{type: "H", w: width, h: height, bg: 0xffffff, ops: [], cmode: 0}];
  let ops, y, page = 0, rasterHex = 0;
  function newPage() {
    if (page) chunks.push({type: "G", page, title: "Continued", ops: [], cmode: 0});
    page++;
    ops = [["FONT", 1], ["TCOLOR", 1]];
    chunks.push({type: "D", pass: 0, ops, cmode: 0});
    y = 28;
  }
  function print(text, size, indent = 0) {
    ops.push(["TSIZE", size]);
    for (const line of wrap(text, Math.floor((width - 48 - indent) / (1.22 * size)))) {
      if (y > height - 26) { newPage(); ops.push(["TSIZE", size]); }
      if (line.length) {
        const op = textOp(line, 20 + indent, y, size);
        if (op[0] === "IMAGE") {
          rasterHex += op[5].$hex.length;
          if (rasterHex > 1024 * 1024) throw Error("This response needs too much image data for a radio document. Shorten the answers or save the response locally.");
        }
        ops.push(op);
      }
      y += size + 8;
    }
  }
  newPage();
  print(schema.title, 18);
  y += 8;
  for (const field of schema.fields) {
    if (y > height - 68) newPage();
    print(field.label, 14);
    for (const value of answerLines(field, answers[field.id])) print(value, 13, 10);
    y += 8;
  }
  return {form: "file", version: 1, libset: 1, caps: 1 | (page > 1 ? 512 : 0) | (rasterHex ? 128 : 0), libs: [], chunks};
}
