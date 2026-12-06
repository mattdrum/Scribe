import assert from "node:assert/strict";
import test from "node:test";
import { localFormText, makeForm, readForm } from "./custom-form-model.mjs";

const title = "Harbor Watch";
const versionA = {
  title,
  fields: [
    { id: "ready", label: "Ready to relay?", type: "boolean", required: true },
    { id: "resources", label: "Resources available", type: "many", required: false,
      options: [{ id: "battery", label: "Battery" }, { id: "antenna", label: "Spare antenna" }] },
    { id: "sector", label: "Exercise sector", type: "one", required: true,
      options: [{ id: "north", label: "North" }, { id: "south", label: "South" }] },
    { id: "station", label: "Relay point", type: "combo", required: false, allowText: true,
      options: [{ id: "ridge", label: "Lantern Ridge" }, { id: "creek", label: "Paper Creek" }] },
    { id: "notes", label: "Exercise notes", type: "long", required: false },
  ],
};
const versionB = {
  title,
  fields: [
    { id: "ready", label: "Ready to relay?", type: "boolean", required: true },
    { id: "dispatch", label: "Dispatch log", type: "text", required: false },
  ],
};
const answers = {
  ready: false,
  resources: ["battery", "antenna"],
  sector: "south",
  station: { text: "Café 水" },
  notes: "Fictional relay café\n第二行 stays\nLast line",
};

test("two forms with one title stay distinct versions and round-trip their controls", async () => {
  const first = await makeForm(versionA, answers);
  const second = await makeForm(versionB, { ready: true, dispatch: "Team Birch" });
  assert.equal(first.schema.title, second.schema.title);
  assert.notEqual(first.schemaHash, second.schemaHash);
  const opened = await readForm(JSON.stringify(first, null, 2) + "\n");
  assert.equal(opened.schemaHash, first.schemaHash);
  assert.deepEqual(opened.schema.fields.map(field => field.label), versionA.fields.map(field => field.label));
  assert.deepEqual(JSON.parse(JSON.stringify(opened.answers)), answers);
  assert.equal(opened.schema.fields.some(field => field.label === "Dispatch log"), false);
});

test("a hash from another version with the same title is rejected", async () => {
  const first = await makeForm(versionA, answers);
  const second = await makeForm(versionB);
  const mismatched = { ...first, schemaHash: second.schemaHash };
  await assert.rejects(readForm(JSON.stringify(mismatched)), /does not match the saved version/);
  const unknown = { ...first, version: 2 };
  await assert.rejects(readForm(JSON.stringify(unknown)), /Unsupported local form file/);
});

test("a SCRIBE drawing is not treated as an editable form", async () => {
  const first = await makeForm(versionA, answers);
  const json = new TextEncoder().encode(JSON.stringify(first));
  assert.equal(typeof localFormText(json), "string");
  const drawing = new Uint8Array([0x89, 0x53, 0x43, 0x52, 0x42, 0x0d, 0x0a, 0x1a, ...json]);
  assert.equal(localFormText(drawing), null);
  assert.equal(localFormText(new TextEncoder().encode("not a form")), null);
  const broken = new TextEncoder().encode('{"format":"scribe-local-form"');
  assert.equal(typeof localFormText(broken), "string");
  await assert.rejects(readForm(localFormText(broken)), SyntaxError);
});
