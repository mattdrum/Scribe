// Local application files only. These are not SCRIBE wire records.
export const FILE_CAP = 131072;
export const MAX_FIELDS = 24;
export const PENDING_FORM_KEY = "scribe.pending-local-form";
const FORMAT = "scribe-local-form";
const SCRIBE_MAGIC = [0x89, 0x53, 0x43, 0x52, 0x42, 0x0d, 0x0a, 0x1a];
const idPattern = /^[a-z][a-z0-9_-]{0,31}$/;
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
  requireThat(only(value, ["title", "fields"]) && Array.isArray(value.fields) &&
    value.fields.length > 0 && value.fields.length <= MAX_FIELDS, "A form needs 1–24 fields.");
  const seen = new Set();
  return { title: title(value.title, 100, "form title"), fields: value.fields.map(field => {
    requireThat(only(field, ["id", "label", "type", "required", "options", "allowText"]) &&
      typeof field.type === "string" && has(controls, field.type) && typeof field.required === "boolean", "Unsupported field definition.");
    const fieldId = id(field.id, "Field");
    requireThat(!seen.has(fieldId), `Repeated field key: ${fieldId}.`);
    seen.add(fieldId);
    const base = { id: fieldId, label: title(field.label, 100, "field label"),
      type: field.type, required: field.required };
    const choice = ["many", "one", "combo"].includes(field.type);
    requireThat(choice === has(field, "options") && (field.type === "combo") === has(field, "allowText"),
      "Field settings do not match the control.");
    if (choice) {
      requireThat(Array.isArray(field.options) && field.options.length > 0 &&
        field.options.length <= 16, `${base.label}: provide 1–16 choices.`);
      const keys = new Set();
      base.options = field.options.map(option => {
        requireThat(only(option, ["id", "label"]), "Invalid choice.");
        const key = id(option.id, "Choice");
        requireThat(!keys.has(key), `Repeated choice key: ${key}.`);
        keys.add(key);
        return { id: key, label: title(option.label, 80, "choice label") };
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
        check(typeof v === "string" && v.trim().length > 0 &&
          v.length <= (field.type === "long" ? 2048 : 240) &&
          (field.type === "long" || !/[\r\n]/u.test(v)));
        result[field.id] = v;
        break;
      case "boolean":
        check(typeof v === "boolean");
        result[field.id] = v;
        break;
      case "many":
        check(Array.isArray(v) && v.length <= field.options.length &&
          new Set(v).size === v.length && v.every(isChoice) && (!field.required || v.length > 0));
        result[field.id] = field.options.filter(o => v.includes(o.id)).map(o => o.id);
        break;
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
// A local form file carries its own definition. Null means this is not one:
// a SCRIBE drawing stays a drawing, and its text is never turned back into controls.
export function localFormText(bytes) {
  if (!(bytes instanceof Uint8Array)) return null;
  if (bytes.length >= SCRIBE_MAGIC.length && SCRIBE_MAGIC.every((byte, index) => bytes[index] === byte)) return null;
  let text;
  try { text = new TextDecoder("utf-8", { fatal: true }).decode(bytes); }
  catch { return null; }
  const start = text.trimStart();
  if (!start.startsWith("{")) return null;
  if (!/"format"\s*:\s*"scribe-local-form"/.test(start.slice(0, 512))) return null;
  return text;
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
