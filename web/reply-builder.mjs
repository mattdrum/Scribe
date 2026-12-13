import { bindHeaderCalls, familyOf } from "./qso-cards.js";
import { formRecordCodec, formRevision } from "./form-record.mjs";
import { checkInputSize } from "./receive-input.mjs";

const AUTHOR = 3; // META key 1, string value.
const normalizeCall = call => (call ?? "").trim().toUpperCase();
const authorChunk = call => ({ type: "r", ops: [["META", [[AUTHOR, call]]]] });

function join(parts) {
  const length = parts.reduce((total, part) => total + part.length, 0);
  checkInputSize(length);
  const bytes = new Uint8Array(length);
  let offset = 0;
  for (const part of parts) {
    bytes.set(part, offset);
    offset += part.length;
  }
  return bytes;
}

export function stampAuthor(api, bytes, call) {
  call = normalizeCall(call);
  if (!call) return bytes;
  const doc = JSON.parse(api.decode_json(bytes));
  if (doc.grammar === 2) {
    // 0.2 carries the sender as the message header From; META AUTHOR is dropped.
    // A signature covers the header, so a signed card keeps its bytes.
    const signed = doc.chunks.some(chunk => chunk.ops?.some(op => op[0] === "SIG"));
    if (signed || doc.msg?.from === call) return bytes;
    // Only the header changes: write the new header and keep every chunk frame verbatim,
    // so received template spellings and their F bindings stay as they were.
    const header = api.encode(JSON.stringify({ ...doc, msg: { ...doc.msg, from: call }, chunks: [] }));
    return join([header, bytes.subarray(JSON.parse(api.inspect(bytes)).header_bytes)]);
  }
  const records = doc.chunks.filter(chunk => chunk.type === "r");
  let found = false;
  const changed = new Map();
  for (const [index, record] of records.entries()) {
    for (const op of record.ops) {
      if (op[0] !== "META") continue;
      op[1] = op[1].filter(row => {
        if (row[0] !== AUTHOR) return true;
        if (found || row[1] !== call) changed.set(index, record);
        if (found) return false;
        found = true;
        row[1] = call;
        return true;
      });
    }
  }
  const signed = records.some(record => record.ops.some(op => op[0] === "SIG"));
  if (!found && !signed) {
    // Receivers read the first META record, so add AUTHOR there when one exists.
    for (const [index, record] of records.entries()) {
      const op = record.ops.find(op => op[0] === "META");
      if (!op) continue;
      op[1].push([AUTHOR, call]);
      changed.set(index, record);
      found = true;
      break;
    }
  }
  if (!found) {
    // Encode only the new frame. The three-byte stream header is version, caps, libset.
    const stream = api.encode(JSON.stringify({ form: "stream", version: 1, caps: 0, libset: 1, chunks: [authorChunk(call)] }));
    return join([bytes, stream.subarray(3)]);
  }
  // A SIG covers the bytes before it, so never rewrite an AUTHOR on a signed card.
  if (!changed.size || signed) return bytes;

  // edit_frame preserves the other operations' wire spellings, including
  // dictionary strings. Copy the header and every untouched frame verbatim.
  const table = JSON.parse(api.inspect(bytes));
  const parts = [];
  let start = 0, offset = table.header_bytes, recordIndex = 0;
  for (const frame of table.chunks) {
    const end = offset + frame.bytes;
    if ((frame.type.charCodeAt(0) & 0x7f) === 0x72) {
      const record = changed.get(recordIndex++);
      if (record) {
        record._editorSources = record.ops.map((_, i) => i);
        parts.push(bytes.subarray(start, offset),
          api.edit_frame(bytes.subarray(offset, end), JSON.stringify(record)));
        start = end;
      }
    }
    offset = end;
  }
  if (recordIndex !== records.length || offset !== bytes.length) throw Error("Incomplete record frame map.");
  return join([...parts, bytes.subarray(start)]);
}

const replyFields = new Set(["reply", "replied_name", "replied_position", "replied_signature", "replied_datetime"]);

function replyFormRecord(api, parent) {
  const codec = formRecordCodec(raw => JSON.parse(api.form_info(raw)));
  for (const chunk of parent.chunks) {
    if (formRevision(chunk) !== 1) continue;
    const record = codec.read(chunk);
    if ([1, 9].includes(record.schema?.id)) return { codec, record };
  }
}

export function replyKind(api, parentBytes) {
  return replyFormRecord(api, JSON.parse(api.decode_json(parentBytes))) ? "form" : "card";
}

function formReply(api, parent, profile, sender) {
  const form = replyFormRecord(api, parent);
  if (!form) return;
  const { codec, record } = form;
  const answers = new Map(record.meta.fields.map(row => [row.id, row.value]));
  const fields = new Map(record.schema.fields.map(field => [field.key, field.id]));
  if (record.schema.id === 9) {
    const station = fields.get("station");
    answers.set(fields.get("to"), answers.get(station)?.trim() || sender);
    const call = normalizeCall(profile.call);
    answers.set(station, call);
    answers.set(fields.get("signature"), profile.name || call);
    for (const key of ["number", "check", "text", "address", "city", "phone", "email", "received_from", "received_at", "sent_to", "sent_at"]) {
      answers.delete(fields.get(key));
    }
  } else {
    for (const key of replyFields) answers.delete(fields.get(key));
    answers.set(fields.get("replied_name"), profile.name);
    answers.set(fields.get("to"), answers.get(fields.get("from")));
    answers.set(fields.get("from"), profile.name);
    const subjectId = fields.get("subject");
    const subject = answers.get(subjectId);
    if (subject && !/^re:/i.test(subject)) answers.set(subjectId, "Re: " + subject);
  }
  const header = parent.canvas || parent.chunks.find(c => c.type === "H") || parent.chunks.find(c => c.type === "T");
  const doc = JSON.parse(api.blank(header?.w ?? 640, header?.h ?? 800));
  doc.chunks.push(codec.write(record, answers));
  return doc;
}

function replyLooks(api, parent) {
  const { templates } = JSON.parse(api.starter_palette());
  let spec;
  for (const chunk of parent.chunks) {
    if (chunk.type !== "x" || chunk.ext_id !== 67) continue;
    try {
      spec = bindHeaderCalls(JSON.parse(api.starter_read(chunk.data.$hex)), parent.msg);
      break;
    } catch { /* An unrecognized pack cannot supply a reply template. */ }
  }
  const addressed = templates.filter(t => t.slots.includes("call") && t.slots.includes("their_call"));
  const source = templates.find(t => t.id === spec?.template);
  const family = source && familyOf(source);
  const original = addressed.includes(source) ? source : undefined;
  const families = original ? [family] : ["classic", "minimal"];
  const contact = normalizeCall(spec?.slots?.their_call);
  const cq = Boolean(spec) && (!contact || contact === "CQ");
  const custom = !parent.chunks.some(c => c.type === "x" && c.ext_id === 67) && !replyFormRecord(api, parent);
  return { spec, original, family, custom, cq, layouts: custom || cq ? addressed : addressed.filter(t => families.includes(familyOf(t))) };
}

export function replyTemplates(api, parentBytes) {
  return replyLooks(api, JSON.parse(api.decode_json(parentBytes))).layouts.map(t => t.id);
}

function customReplyLayout(layouts, defaults, starred) {
  return layouts.find(t => String(t.id) === String(defaults[familyOf(t)]))
    ?? layouts.find(t => starred.includes(familyOf(t)))
    ?? layouts.find(t => familyOf(t) === "classic");
}

export function defaultReplyTemplate(api, parentBytes, { defaults = {}, starred = [] } = {}) {
  const parent = JSON.parse(api.decode_json(parentBytes));
  const { spec, family, layouts, custom, cq } = replyLooks(api, parent);
  if (custom || cq) return customReplyLayout(layouts, defaults, starred)?.id;
  if (!spec) {
    if (defaults.ics213 === "qsl" && replyFormRecord(api, parent)?.record.schema.id === 1) return layouts[0]?.id;
    return;
  }
  const id = defaults[family];
  const preferred = layouts.find(t => t.id === id || String(t.id) === id);
  return (preferred ?? layouts.find(t => starred.includes(familyOf(t))))?.id;
}

export async function chooseReplyLook({ api, parentBytes, picker, current }) {
  const allowedIds = replyTemplates(api, parentBytes);
  if (allowedIds.length <= 1) return allowedIds[0] ?? null;
  return new Promise(resolve => picker.open({
    allowedIds, current, onUse: ({ layout }) => resolve(layout.id), onCancel: () => resolve(null),
  }));
}

function starterReply(api, layout, { spec, original, cq }, sender, profile, report) {
  if (!layout) throw Error("Reply template is unavailable.");
  const parent = spec?.slots ?? {};
  const values = {
    call: normalizeCall(profile.call), name: profile.name, grid: profile.grid,
    their_call: cq ? sender : parent.call || sender, their_name: parent.name, their_grid: parent.grid,
    rst_s: typeof report === "string" ? report : undefined, rst_r: parent.rst_s,
    qth: parent.qth, park_ref: parent.park_ref, summit_ref: parent.summit_ref, venue: parent.venue,
    date: parent.date, utc: parent.utc, band: parent.band, mode: parent.mode, freq: parent.freq,
  };
  const slots = Object.fromEntries(layout.slots.filter(key => values[key] != null && values[key] !== "")
    .map(key => [key, values[key]]));
  const bytes = api.starter_card(JSON.stringify({ ...(original && spec), template: layout.id, slots, by_ref: true }));
  return JSON.parse(api.decode_json(bytes));
}

export function buildReply(api, parentBytes, info, profile, { template, report, starred = [], relation = "reply" } = {}) {
  if (info.error || !info.reply_ref) throw Error(info.error || "Missing parent reply reference.");
  const parent = JSON.parse(api.decode_json(parentBytes));
  const looks = replyLooks(api, parent);
  const { spec, original, layouts } = looks;
  const layout = template !== undefined ? layouts.find(t => t.id === template)
    : looks.custom || looks.cq ? customReplyLayout(layouts, profile.replies ?? {}, starred) : original ?? layouts[0];
  if (template !== undefined && !layout) throw Error("Reply template is not valid for this card.");
  const sender = info.sender || spec?.slots?.call;
  const form = !spec && template === undefined && formReply(api, parent, profile, sender);
  const doc = form || starterReply(api, layout, looks, sender, profile, report);
  const ref = info.reply_ref;
  // The top three bits of the first REF byte encode the relation.
  const refHex = relation === "ack" ? (parseInt(ref.slice(0, 2), 16) | 0x80).toString(16) + ref.slice(2) : ref;
  doc.chunks.splice(1, 0, { type: "p", data: { $hex: refHex } });
  const call = normalizeCall(profile.call);
  if (call) {
    doc.caps |= 32; // Records capability on the new card.
    doc.chunks.push(authorChunk(call));
  }
  return { bytes: api.encode(JSON.stringify(doc)), name: (info.sender || "card") + "-reply" };
}
