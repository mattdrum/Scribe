// Local application files only. These are not SCRIBE wire records.
export const FILE_CAP = 131072;
export const MAX_FIELDS = 24;
const FORMAT = "scribe-local-form";
const idPattern = /^[a-z][a-z0-9_-]{0,31}$/;
const encoder = new TextEncoder();
const receivedString = text => typeof text === "string" && text.length <= 8192 && encoder.encode(text).length <= 8192;
const controls = Object.freeze({
  text: "Text", long: "Long text", boolean: "Yes / No",
  many: "Multi-select checklist", one: "Single-choice dropdown", combo: "Combo box",
});
export { controls };
const object = value => value && typeof value === "object" && !Array.isArray(value);
const has = (value, key) => Object.hasOwn(value, key);
function requireThat(ok, message) {
  if (!ok) throw new Error(message);
}
function title(value, max, what) {
  requireThat(typeof value === "string" && value.trim().length && value.length <= max &&
    !/[\u0000-\u001f\u007f]/u.test(value), `Invalid ${what} (maximum ${max} characters).`);
  return value;
}
function id(value, what) {
  requireThat(typeof value === "string" && idPattern.test(value), `${what} needs a stable key: a–z, 0–9, _ or -, starting with a letter.`);
  return value;
}
function only(value, keys) {
  return object(value) && Object.keys(value).every(key => keys.includes(key));
}
export function schemaOf(value) {
  // A received schema describes the carried answers. Its labels and choices
  // can exceed the designer's authoring limits, or be empty.
  const received = value?.received === true;
  requireThat(only(value, received ? ["title", "fields", "received"] : ["title", "fields"]) &&
    Array.isArray(value.fields) && (received || value.fields.length > 0) &&
    value.fields.length <= MAX_FIELDS, "A form needs 1–24 fields.");
  function label(text, max, what) {
    if (!received) return title(text, max, what);
    requireThat(receivedString(text), "Invalid received " + what + ".");
    return text;
  }
  const seen = new Set();
  return { ...(received && {received: true}), title: label(value.title, 100, "form title"), fields: value.fields.map(field => {
    requireThat(only(field, ["id", "label", "type", "required", "options", "allowText", "role"]) &&
      typeof field.type === "string" && has(controls, field.type) && typeof field.required === "boolean", "Unsupported field definition.");
    const fieldId = id(field.id, "Field");
    requireThat(!seen.has(fieldId), `Repeated field key: ${fieldId}.`);
    seen.add(fieldId);
    const base = { id: fieldId, label: label(field.label, 100, "field label"),
      type: field.type, required: field.required };
    const role = has(field, "role") ? field.role : 0;
    requireThat(Number.isInteger(role) && role >= 0 && role <= 8, "Unsupported field role.");
    // Omit role 0 to preserve the canonical JSON and hashes of existing designs.
    if (role !== 0) base.role = role;
    const choice = ["many", "one", "combo"].includes(field.type);
    requireThat(choice === has(field, "options") && (field.type === "combo") === has(field, "allowText"),
      "Field settings do not match the control.");
    if (choice) {
      requireThat(Array.isArray(field.options) && (received ||
        (field.options.length > 0 && field.options.length <= 16)), `${base.label}: provide 1–16 choices.`);
      const keys = new Set();
      base.options = field.options.map(option => {
        requireThat(only(option, ["id", "label"]), "Invalid choice.");
        const key = id(option.id, "Choice");
        requireThat(!keys.has(key), `Repeated choice key: ${key}.`);
        keys.add(key);
        return { id: key, label: label(option.label, 80, "choice label") };
      });
    }
    if (field.type === "combo") {
      requireThat(typeof field.allowText === "boolean", "Invalid free-text setting.");
      base.allowText = field.allowText;
    }
    return base;
  }) };
}
export function answersOf(schema, value) {
  requireThat(object(value) && Object.keys(value).every(key => schema.fields.some(field => field.id === key)),
    "An answer uses a key outside this form version.");
  const result = Object.create(null);
  for (const field of schema.fields) {
    const v = value[field.id];
    const present = has(value, field.id);
    const check = ok => requireThat(ok, `Check the answer for “${field.label}”.`);
    if (!present) { check(!field.required); continue; }
    const isChoice = key => field.options.some(option => option.id === key);
    switch (field.type) {
      case "text": case "long":
        check(typeof v === "string" && (schema.received ? receivedString(v) :
          v.trim().length > 0 && v.length <= (field.type === "long" ? 2048 : 240) &&
          (field.type === "long" || !/[\r\n]/u.test(v))));
        result[field.id] = v;
        break;
      case "boolean":
        check(typeof v === "boolean");
        result[field.id] = v;
        break;
      case "many": {
        check(Array.isArray(v) && v.length <= field.options.length && (!field.required || v.length > 0));
        const selected = new Set(v);
        const keys = field.options.filter(o => selected.has(o.id)).map(o => o.id);
        check(keys.length === v.length);
        result[field.id] = keys;
        break;
      }
      case "one":
        check(isChoice(v));
        result[field.id] = v;
        break;
      case "combo":
        check(only(v, ["choice", "text"]) && Object.keys(v).length === 1 &&
          (has(v, "choice") ? isChoice(v.choice) : field.allowText && typeof v.text === "string" &&
            v.text.trim().length > 0 && v.text.length <= 240 && !/[\r\n]/u.test(v.text)));
        result[field.id] = has(v, "choice") ? { choice: v.choice } : { text: v.text };
        break;
    }
  }
  return result;
}
export async function makeForm(schema, answers) {
  const canonical = schemaOf(schema);
  requireThat(globalThis.crypto?.subtle, "Form version hashing requires a secure app context.");
  const digest = await globalThis.crypto.subtle.digest("SHA-256",
    new TextEncoder().encode(JSON.stringify(canonical)));
  const schemaHash = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
  const doc = { format: FORMAT, version: 1, kind: answers === undefined ? "design" : "response",
    schemaHash, schema: canonical };
  if (answers !== undefined) doc.answers = answersOf(canonical, answers);
  return doc;
}
export async function readForm(text) {
  requireThat(typeof text === "string" && text.length <= FILE_CAP &&
    new TextEncoder().encode(text).length <= FILE_CAP, "Local form file is too large.");
  const doc = JSON.parse(text);
  requireThat(only(doc, ["format", "version", "kind", "schemaHash", "schema", "answers"]) &&
    doc.format === FORMAT && doc.version === 1 &&
    (doc.kind === "response" ? has(doc, "answers") : doc.kind === "design" && !has(doc, "answers")),
    "Unsupported local form file.");
  const clean = await makeForm(doc.schema, doc.answers);
  requireThat(clean.schemaHash === doc.schemaHash, "Form definition does not match the saved version.");
  return clean;
}
export const demo = {
  title: "Lantern Ridge exercise survey",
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
