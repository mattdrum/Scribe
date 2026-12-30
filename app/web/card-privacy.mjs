import { fillDesignSlots } from "./station.mjs";
import { dropCustomRecords, formRecordCodec, formRevision, fromHex, hex } from "./form-record.mjs";

// VCARD's wire keys include the value type bit.
const NOTE = 17, CALL = 19, GRID = 20;

function packedGrid(text) {
  if (!/^[A-R]{2}\d{2}(?:[A-X]{2})?$/i.test(text ?? "")) return;
  let value = 0;
  for (const [i, char] of [...text.toUpperCase()].entries()) {
    const digit = i === 2 || i === 3;
    value = value * (digit ? 10 : i < 2 ? 18 : 24) + char.charCodeAt(0) - (digit ? 48 : 65);
  }
  return value * 8 + text.length;
}

// The session supplies a private working copy with inline META already split out.
export function cleanAirContent(doc, call, header, subjectDrawn) {
  if (doc.grammar === 2 && header) {
    const msg = doc.msg ??= {};
    delete msg.from;
    for (const key of ["to", "loc", "priority", "time"]) {
      if (header[key] === undefined) delete msg[key];
      else msg[key] = header[key];
    }
  }
  if (doc.grammar === 2 && call) (doc.msg ??= {}).from = call;
  if (doc.msg) {
    delete doc.msg.subject;
    if (doc.msg.unknown) {
      doc.msg.unknown = doc.msg.unknown.filter(entry => entry.tag !== 48 && !(header && entry.tag === 34));
      if (!doc.msg.unknown.length) delete doc.msg.unknown;
    }
    if (doc.grammar === 2 && header?.subject && !subjectDrawn(doc, header.subject)) doc.msg.subject = header.subject;
    if (!Object.keys(doc.msg).length) delete doc.msg;
  }
  const from = doc.msg?.from?.trim().toUpperCase();
  const grid = packedGrid(doc.msg?.loc?.grid);
  function clean(ops) {
    return ops.filter(op => {
      if (op[0] === "VCARD") {
        op[1] = op[1].filter(([key, value]) =>
          key !== NOTE && !(key === CALL && from && value.trim().toUpperCase() === from) &&
          !(key === GRID && value === grid));
        return op[1].length > 0;
      }
      if (["SYMDEF", "PATTERN", "REPEAT"].includes(op[0])) op[op.length - 1] = clean(op.at(-1));
      return true;
    });
  }
  if (doc.canvas?.ops) doc.canvas.ops = clean(doc.canvas.ops);
  doc.chunks = doc.chunks.filter(chunk => {
    if (!chunk.ops?.length) return true;
    chunk.ops = clean(chunk.ops);
    return chunk.type !== "r" || chunk.ops.length > 0;
  });
}

const formRoles = new Set(["to", "from", "call", "subject", "date", "time", "station",
  "operator_call", "operator_name", "name", "signature", "prepared_call", "prepared_name",
  "prepared_signature", "approved_name", "approved_signature", "replied_name", "replied_signature",
  "replied_datetime", "prepared_datetime", "precedence", "place", "time_filed", "who",
  "where", "latlon", "location", "location_other", "prepared_position", "replied_position", "approved_position",
  "address", "city", "phone", "email", "received_from", "received_at", "sent_to", "sent_at"]);

export function foreignCard(doc, received, call = "") {
  const from = doc.msg?.from?.trim().toUpperCase();
  return received || Boolean(from && from !== call.trim().toUpperCase());
}

export function blankTemplateSlots(doc, codec) {
  for (const chunk of doc.chunks) {
    if (chunk.type === "x" && chunk.ext_id === 67)
      chunk.data.$hex = hex(codec.unbindStation(fromHex(chunk.data.$hex)));
  }
}

// Work on a decoded copy. Keep all user-drawn text, map geometry and unbound answers.
export function scrubDesign(doc, codec) {
  delete doc.msg;
  doc.caps = Number(BigInt(doc.caps) & ~(1024n | 16384n)); // SIG/HASH and REF
  blankTemplateSlots(doc, codec);
  dropCustomRecords(doc);
  function scrubOps(ops, cardRecords) {
    return ops.filter(op => {
      if (["REF", "SIG", "HASH", "META", "VCARD"].includes(op[0])) return false;
      if (cardRecords && ["GRID", "GEO"].includes(op[0])) return false;
      if (["SYMDEF", "PATTERN", "REPEAT"].includes(op[0]))
        op[op.length - 1] = scrubOps(op.at(-1), false);
      return true;
    });
  }
  if (doc.canvas?.ops) doc.canvas.ops = scrubOps(doc.canvas.ops, false);
  const form = formRecordCodec(codec.formInfo);
  doc.chunks = doc.chunks.filter(chunk => {
    if (chunk.type === "p") return false;
    if (formRevision(chunk) === 1) {
      const record = form.read(chunk);
      if (record.schema) {
        const roles = new Set(record.schema.fields.filter(f => formRoles.has(f.key)).map(f => f.id));
        const answers = new Map(record.meta.fields.filter(f => !roles.has(f.id)).map(f => [f.id, f.value]));
        if (answers.size !== record.meta.fields.length) chunk.data = form.write(record, answers).data;
      }
    }
    if (chunk.ops) chunk.ops = scrubOps(chunk.ops, chunk.type === "r");
    return chunk.type !== "r" || chunk.ops.length > 0;
  });
}

// A compact local design still has semantic slots. Fill a send copy and leave the stored bytes alone.
export function fillDesign(doc, profile, codec) {
  if (!profile || doc.msg?.from || doc.msg?.to?.length) return;
  for (const chunk of doc.chunks) {
    if (chunk.type !== "x" || chunk.ext_id !== 67) continue;
    const spec = codec.readStarter(chunk.data.$hex);
    if (!spec) continue;
    const slots = fillDesignSlots(spec.slots, profile);
    if (Object.keys(slots).length === Object.keys(spec.slots).length) continue;
    const referenceData = form => codec.decode(codec.cardOf(form)).chunks.find(c => c.type === "x" && c.ext_id === 67).data;
    if (spec.received_switches) {
      // JavaScript may round a switch that passed the core's lossless read check.
      try {
        if (referenceData(spec).$hex !== chunk.data.$hex) continue;
      } catch { continue; }
    }
    chunk.data = referenceData({ ...spec, slots, by_ref: true });
  }
}
