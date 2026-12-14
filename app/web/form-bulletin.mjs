import { FILE_CAP, readForm } from "./custom-form-model.mjs";
import { FORM_CAP, formChunk } from "./form-record.mjs";

const HANDOFF = "scribe.reviewed-form.v1";
const REVIEW_PREFIX = HANDOFF + ".";

// Each form keeps its own review in this tab. A failed write leaves earlier reviews intact.
export function stageResponse(doc, savedId, token = crypto.randomUUID(), includeRecord = true) {
  const data = JSON.stringify(doc);
  if (new TextEncoder().encode(data).length > FILE_CAP) throw Error("Shorten some answers before preparing this response.");
  try {
    sessionStorage.setItem(REVIEW_PREFIX + token, JSON.stringify({token, savedId, data, includeRecord, updated: Date.now()}));
  } catch {
    throw Error("Couldn’t keep this review in tab storage. Your answers are still here. Save in SCRIBE to keep them on this device.");
  }
  return token;
}

function reviewAt(key) {
  const raw = sessionStorage.getItem(key);
  try { return JSON.parse(raw); } catch { return null; }
}

export function reviewedForms() {
  const rows = new Map();
  for (const key of Object.keys(sessionStorage)) {
    if (key !== HANDOFF && !key.startsWith(REVIEW_PREFIX)) continue;
    const row = reviewAt(key);
    if (typeof row?.token === "string" && (key === REVIEW_PREFIX + row.token ||
      (key === HANDOFF && !rows.has(row.token)))) rows.set(row.token, row);
  }
  return [...rows.values()].sort((a, b) => (b.updated || 0) - (a.updated || 0));
}

export function removeReview(token) {
  if (reviewAt(HANDOFF)?.token === token) sessionStorage.removeItem(HANDOFF);
  sessionStorage.removeItem(REVIEW_PREFIX + token);
}

export async function stagedResponse(token) {
  const row = reviewAt(REVIEW_PREFIX + token) ?? reviewAt(HANDOFF);
  if (!row || row.token !== token) throw Error("This response review has expired. Reopen the form.");
  const doc = await readForm(row.data);
  if (doc.kind !== "response") throw Error("Choose a completed response.");
  return {doc, savedId: row.savedId ?? token, includeRecord: row.includeRecord !== false};
}

const wireTypes = {text: 1, long: 2, boolean: 3, one: 4, many: 5, combo: 6};

function shownValue(field, answer) {
  if (answer === undefined) return undefined;
  const label = id => field.options.find(option => option.id === id).label;
  if (field.type === "many") return answer.map(label);
  if (field.type === "one") return label(answer);
  if (field.type === "combo") return answer.text ?? label(answer.choice);
  return answer;
}

function valueLines(value) {
  if (value === undefined) return ["Not answered"];
  if (Array.isArray(value)) return value.length ? value : ["None selected"];
  if (typeof value === "boolean") return [value ? "Yes" : "No"];
  return [value];
}

export function answerLines(field, answer) {
  return valueLines(shownValue(field, answer));
}

function wrap(text, length) {
  const lines = [];
  for (const paragraph of text.split(/\r\n|[\r\n]/u)) {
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

export function responseDrawing({schema, answers}, encodeCustomForm) {
  const width = 500, height = 640;
  const chunks = [{type: "H", w: width, h: height, bg: 0xffffff, ops: [], cmode: 0}];
  let ops, y, page = 0;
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
      ops.push(["TEXT", [20 + indent, y], line]);
      y += size + 8;
    }
  }
  newPage();
  print(schema.title, 18);
  y += 8;
  const fields = [];
  for (const field of schema.fields) {
    if (y > height - 68) newPage();
    print(field.label, 14);
    const value = shownValue(field, answers[field.id]);
    for (const line of valueLines(value)) print(line, 13, 10);
    // Revision 3 has no null value. Preserve an absent answer separately from false or [].
    if (value !== undefined) fields.push({id: field.id, label: field.label,
      role: field.role ?? 0, type: wireTypes[field.type], value});
    y += 8;
  }
  let caps = 1 | (page > 1 ? 512 : 0);
  if (encodeCustomForm) {
    chunks.push(formChunk(encodeCustomForm({title: schema.title, fields})));
    caps |= FORM_CAP;
  }
  return {form: "file", grammar: 2, version: 2, libset: 1, caps, libs: [], chunks};
}
