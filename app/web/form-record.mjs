// Dictionary-4 data entry. The receiver identifies each revision-1 field's
// original extent. Editing one answer copies all other fields verbatim.
import { checkInputSize, checkUtf8Size } from "./receive-input.mjs";

const textEncoder = new TextEncoder();
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const present = (value) =>
  Array.isArray(value) ? value.length > 0 : value != null && value !== "";

function uint(n) {
  let v = BigInt(n);
  if (v < 0n || v > 0xffffffffffffffffn)
    throw Error("Form value is out of range.");
  const bytes = [];
  do {
    const low = Number(v & 127n);
    v >>= 7n;
    bytes.push(low + (v ? 128 : 0));
  } while (v);
  return Uint8Array.from(bytes);
}
function join(parts) {
  const size = parts.reduce((s, p) => s + p.length, 0);
  checkInputSize(size);
  const bytes = new Uint8Array(size);
  let pos = 0;
  for (const p of parts) {
    bytes.set(p, pos);
    pos += p.length;
  }
  return bytes;
}
function valueBytes(type, text, enums) {
  // Exact typed values use the dictionary representation. Revision 1 also
  // defines a literal escape for every scalar, including dates and places.
  if (type === "int" && /^(0|[1-9]\d{0,17})$/.test(text))
    return uint(BigInt(text) << 1n);
  if (type.startsWith("enum:")) {
    const i = enums[type.slice(5)]?.indexOf(text) ?? -1;
    if (i >= 0) return uint(i * 2);
  }
  checkUtf8Size(text);
  const utf8 = textEncoder.encode(text);
  return join([type === "text" ? [0] : [1, 0], uint(utf8.length * 2), utf8]);
}
function fieldBytes(field, answer, enums) {
  const parts = [uint(field.id)];
  if (field.type !== "table")
    return join([...parts, valueBytes(field.type, answer, enums)]);
  parts.push(uint(answer.length));
  for (const row of answer) {
    let mask = 0n;
    const cells = [];
    field.cols.forEach((col, i) => {
      if (!present(row[i])) return;
      mask |= 1n << BigInt(i);
      cells.push(valueBytes(col.type, row[i], enums));
    });
    parts.push(uint(mask), ...cells);
  }
  return join(parts);
}
function recordBytes(schema, enums, answers, original, info) {
  const fields = new Map(schema.fields.map((f) => [f.id, f]));
  const rows = [];
  const existing = new Set();
  for (const row of info?.fields ?? []) {
    if (existing.has(row.id))
      throw Error(
        "This form has repeated field IDs. Save the received original.",
      );
    existing.add(row.id);
    const answer = answers.get(row.id);
    if (same(answer, row.value)) rows.push(original.subarray(row.from, row.to));
    else if (present(answer))
      rows.push(fieldBytes(fields.get(row.id), answer, enums));
  }
  for (const field of schema.fields) {
    if (!existing.has(field.id) && present(answers.get(field.id)))
      rows.push(fieldBytes(field, answers.get(field.id), enums));
  }
  const prefix = info
    ? original.subarray(0, info.countAt)
    : join([[1, 0], uint(schema.id)]);
  return join([
    prefix,
    uint(rows.length),
    ...rows,
    info ? original.subarray(info.end) : [],
  ]);
}
export function fromHex(data) {
  if (typeof data !== "string" || data.length % 2)
    throw Error("Invalid form data.");
  checkInputSize(data.length / 2);
  if (!/^[0-9a-f]*$/i.test(data)) throw Error("Invalid form data.");
  const bytes = new Uint8Array(data.length / 2);
  for (let i = 0; i < bytes.length; i++)
    bytes[i] = parseInt(data.slice(i * 2, i * 2 + 2), 16);
  return bytes;
}
export const hex = (bytes) =>
  Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");

export const FORM_CAP = 262144;
export function formChunk(bytes) {
  return { type: "x", ext_id: 68, ops: [], cmode: 0, data: { $hex: hex(bytes) } };
}

export function dropCustomRecords(doc) {
  if (!doc.chunks.some(c => formRevision(c) === 3)) return;
  doc.chunks = doc.chunks.filter(c => formRevision(c) !== 3);
  if (!doc.chunks.some(c => c.type === "x" && c.ext_id === 68))
    doc.caps = Number(BigInt(doc.caps) & ~BigInt(FORM_CAP));
}

// Unknown revisions stay opaque on all hosts.
export function formRevision(chunk) {
  if (chunk?.type !== "x" || chunk.ext_id !== 68) return null;
  const tag = chunk.data?.$hex?.slice(0, 2);
  return /^[a-f0-9]{2}$/i.test(tag) ? parseInt(tag, 16) : null;
}
export function revisionNotice(revision) {
  if (revision === 3) return "Filled form · read-only";
  return "Form record revision " + revision + " · newer version · read-only";
}
export function readCustomForm(chunk, inspect) {
  if (formRevision(chunk) !== 3 || chunk.data.$hex.length > 65536 * 2) return null;
  return inspect(fromHex(chunk.data.$hex));
}

export function customReplyRecipient(parent, inspect) {
  for (const chunk of parent.chunks) {
    const form = readCustomForm(chunk, inspect);
    if (!form) continue;
    const call = role => {
      const value = form.fields.find(field => field.role === role)?.value;
      const text = typeof value === "string" ? value.trim().toUpperCase() : "";
      return /^[A-Z0-9/]+$/u.test(text) ? text : "";
    };
    return call(1) || call(2) || (parent.msg?.from ?? "").trim().toUpperCase();
  }
}

export function exportCustomForm({title, fields}, format) {
  if (format === "json") {
    const rows = fields.map(({label, role, type, value}) => ({label, role, type, value}));
    return JSON.stringify({title, fields: rows}, null, 2) + "\n";
  }
  const row = cells => cells.map(cell => {
    const text = String(cell);
    return /[",\r\n]/u.test(text) ? '"' + text.replaceAll('"', '""') + '"' : text;
  }).join(",") + "\r\n";
  return row(fields.map(f => f.label)) +
    row(fields.map(f => Array.isArray(f.value) ? f.value.join("; ") : f.value));
}

export function formRecordCodec(inspect) {
  let catalog;
  const dictionary = () => (catalog ??= inspect(new Uint8Array()));
  return {
    dictionary,
    create(id) {
      return {
        revision: 1,
        schema: dictionary().forms.find((f) => f.id === id),
        original: null,
        meta: null,
      };
    },
    read(chunk) {
      const revision = formRevision(chunk);
      if (revision === 3) return {revision, readOnly: true, custom: readCustomForm(chunk, inspect),
        message: "Unreadable form record"};
      if (revision > 1)
        return { revision, readOnly: true, message: revisionNotice(revision) };
      const original = fromHex(chunk.data.$hex),
        meta = original.length ? inspect(original) : null;
      const schema = dictionary().forms.find((f) => f.code === meta?.code);
      if (!schema)
        return {
          revision,
          readOnly: true,
          message:
            "The receiver cannot read this form. Its original bytes are retained.",
        };
      return { revision, schema, original, meta };
    },
    write(record, answers) {
      if (record.revision !== 1 || record.readOnly)
        throw Error(record.message ?? "Read-only form record.");
      const wire = recordBytes(
        record.schema,
        dictionary().enums,
        answers,
        record.original,
        record.meta,
      );
      const reopened = inspect(wire);
      if (reopened?.code !== record.schema.code)
        throw Error("The receiver could not reopen the form.");
      const fields = new Map(reopened.fields.map((r) => [r.id, r.value]));
      for (const [id, v] of answers)
        if (present(v) && !same(fields.get(id), v))
          throw Error("The receiver could not reopen a field.");
      return formChunk(wire);
    },
  };
}
