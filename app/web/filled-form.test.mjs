import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DocumentSession } from "./document-session.mjs";
import { responseDrawing } from "./form-bulletin.mjs";
import { formRecordCodec, formRevision } from "./form-record.mjs";

const read = path => readFileSync(new URL(path, import.meta.url));
const { instance } = await WebAssembly.instantiate(read("./scribe_core.wasm"), {});
const core = instance.exports;
function invoke(fn, input, ...args) {
  const bytes = input instanceof Uint8Array ? input : Buffer.from(JSON.stringify(input));
  const ptr = core.scribe_in(bytes.length);
  new Uint8Array(core.memory.buffer).set(bytes, ptr);
  const start = fn(bytes.length, ...args);
  const length = new DataView(core.memory.buffer).getUint32(start, true);
  const out = new Uint8Array(core.memory.buffer, start + 4, length).slice();
  if (Buffer.from(out.subarray(0, 4)).toString() === "ERR:") throw Error(Buffer.from(out).toString());
  return out;
}
const json = (...args) => JSON.parse(Buffer.from(invoke(...args)).toString());
const codec = {
  complete: () => true,
  decode: bytes => json(core.scribe_doc, bytes),
  encode: doc => invoke(core.scribe_encode, doc),
  encodeForAir: doc => invoke(core.scribe_encode_for_air, doc),
  readStarter: hex => json(core.scribe_starter_read, Buffer.from(hex)),
  cardOf: spec => invoke(core.scribe_card, spec),
  formInfo: bytes => json(core.scribe_form_info, bytes),
};
function response(include = true, subject = "Road closed") {
  const schema = { title: "Relay", fields: [{ id: "subject", type: "text", label: "Subject" }] };
  const doc = responseDrawing({ schema, answers: { subject } },
    include ? record => invoke(core.scribe_encode_custom_form, record, true) : null);
  return new DocumentSession(codec, codec.encode(doc));
}

function sessionWithReference(payload) {
  const doc = codec.decode(codec.cardOf({ template: 40, style: 96, lib_version: 2, slots: {} }));
  doc.chunks.find(c => c.ext_id === 67).data.$hex = payload;
  return new DocumentSession(codec, codec.encode(doc));
}

const referenceHex = bytes => codec.decode(bytes).chunks.find(c => c.ext_id === 67).data.$hex;

for (const payload of ["78022860020d0040818080808080801000", "78022860020d0040ffffffffffffffffff0100"]) {
  test(`profile fill forwards the exact received switch in ${payload}`, () => {
    const session = sessionWithReference(payload);
    const air = session.airBytes("K2XYZ", { call: "K2XYZ", grid: "FN31PR" });
    assert.ok(air);
    assert.equal(referenceHex(air), payload);
  });
}

test("profile fill preserves editable explicit default switches", () => {
  const payload = "78022848020d000e0000";
  const session = sessionWithReference(payload);
  assert.equal(referenceHex(session.airBytes()), payload);
  const filled = codec.readStarter(referenceHex(session.airBytes("", { grid: "FN31PR" })));
  assert.equal(filled.slots.grid.toUpperCase(), "FN31PR");
  assert.deepEqual(filled.switches, [[13, 0], [14, 0]]);
});

test("new response drawings use the default paper paint reference", () => {
  assert.equal(response().model.canvas.bg, 0);
});

test("Designer cannot overwrite or remove a filled answer or its record", () => {
  const session = response();
  const original = session.encode();
  for (const edit of [
    (ops, i) => { ops[i][2] = "Road open"; },
    (ops, i) => ops.splice(i, 1),
    (_ops, _i, draft) => { draft.chunks = draft.chunks.filter(c => formRevision(c) !== 3); },
  ]) {
    const draft = session.model;
    const ops = draft.chunks.find(c => c.type === "D").ops;
    edit(ops, ops.findIndex(op => op[2] === "Road closed"), draft);
    assert.throws(() => session.update(draft), /Custom forms/);
    assert.deepEqual(session.encode(), original);
    assert.equal(session.undo(), false);
  }
});

test("non-text artwork keeps the record on save, send, undo and redo", () => {
  const session = response();
  const draft = session.model;
  const record = draft.chunks.find(c => formRevision(c) === 3).data;
  draft.chunks.find(c => c.type === "D").ops.push(["LINE", [40, 120]]);
  assert.ok(session.update(draft));
  assert.ok(session.undo());
  assert.ok(session.redo());
  for (const bytes of [session.encode(), session.designBytes({ blankStation: true }), session.airBytes("K2XYZ")]) {
    const doc = codec.decode(bytes);
    assert.deepEqual(doc.chunks.find(c => formRevision(c) === 3)?.data, record);
  }
});

test("picture-only forms remain editable", () => {
  const session = response(false);
  const draft = session.model;
  draft.chunks.find(c => c.type === "D").ops.find(op => op[2] === "Road closed")[2] = "Road open";
  assert.ok(session.update(draft));
});

test("ICS 213 renders its subject directly from the edited dictionary record", () => {
  const session = new DocumentSession(codec, read("../../samples/gallery/ics213_form/ics213_form.sbrd"));
  const forms = formRecordCodec(codec.formInfo);
  const draft = session.model;
  const index = draft.chunks.findIndex(c => formRevision(c) === 1);
  const record = forms.read(draft.chunks[index]);
  const answers = new Map(record.meta.fields.map(f => [f.id, f.value]));
  const subject = record.schema.fields.find(f => f.key === "subject").id;
  answers.set(subject, "Road closed");
  draft.chunks[index] = forms.write(record, answers);
  assert.ok(session.update(draft));
  const view = json(core.scribe_app_view, session.encode(), 0, 0);
  assert.match(view.svg, /Road closed/);
});

test("wrapped answers on later pages are protected too", () => {
  const session = response(true, "Bridge inspection ".repeat(60));
  const draft = session.model;
  const page = draft.chunks.findIndex(c => c.type === "G");
  assert.ok(page > 0);
  const next = draft.chunks.slice(page + 1).find(c => c.type === "D");
  next.ops.find(op => op[0] === "TEXT")[2] = "Open";
  assert.throws(() => session.update(draft), /Custom forms/);
});

test("privacy scrubbing creates an unbound copy and preserves the foreign original", () => {
  const session = response();
  const original = session.encode();
  session.startDesign(session.model, { scrub: true, confirmEdit: () => true });
  assert.ok(session.scrubbed);
  assert.ok(!session.model.chunks.some(c => formRevision(c) === 3));
  assert.deepEqual(session.original(), original);
  assert.equal(session.undo(), false);
});

test("filled form text can move and gain new labels, but its strings stay locked", () => {
  const textOps = draft => draft.chunks.filter(c => c.type === "D").flatMap(c => c.ops).filter(op => op[0] === "TEXT");

  // (b) moving answer text is allowed
  let session = response();
  let draft = session.model;
  const moved = textOps(draft).find(op => op[2] === "Road closed");
  moved[1] = [moved[1][0] + 15, moved[1][1] + 10];
  assert.ok(session.update(draft));
  assert.deepEqual(textOps(session.model).find(op => op[2] === "Road closed")[1], moved[1]);

  // (c) adding a new text label is allowed, before and after the answers
  session = response();
  draft = session.model;
  const ops = draft.chunks.find(c => c.type === "D").ops;
  ops.push(["TEXT", [20, 300], "Received by K2XYZ"]);
  ops.splice(ops.findIndex(op => op[0] === "TEXT"), 0, ["TEXT", [20, 12], "Exercise"]);
  assert.ok(session.update(draft));
  assert.ok(textOps(session.model).some(op => op[2] === "Received by K2XYZ"));

  // (a) changing, deleting or reordering the locked strings is still blocked
  for (const edit of [
    ops => { ops.find(op => op[2] === "Road closed")[2] = "Road open"; },
    ops => { ops.find(op => op[2] === "Road closed")[1] = [45, 90]; ops.find(op => op[2] === "Road closed")[2] = "Road open"; },
    ops => { ops.splice(ops.findIndex(op => op[2] === "Road closed"), 1); },
    ops => {
      const a = ops.findIndex(op => op[2] === "Subject"), b = ops.findIndex(op => op[2] === "Road closed");
      [ops[a][2], ops[b][2]] = [ops[b][2], ops[a][2]];
    },
  ]) {
    session = response();
    const original = session.encode();
    draft = session.model;
    edit(draft.chunks.find(c => c.type === "D").ops);
    assert.throws(() => session.update(draft), /Custom forms/);
    assert.deepEqual(session.encode(), original);
  }
});

test("locked text moved onto another page is still blocked", () => {
  const session = response(true, "Bridge inspection ".repeat(60));
  const draft = session.model;
  const draws = draft.chunks.filter(c => c.type === "D");
  const i = draws[0].ops.findIndex(op => op[0] === "TEXT" && op[2] === "inspection Bridge");
  const [op] = draws[0].ops.splice(i, 1);
  draws[1].ops.push(op);
  assert.throws(() => session.update(draft), /Custom forms/);
});
