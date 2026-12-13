export const REQUIRED_FORM_FIELDS = { 1: ["message"] };

export function requiredFields(source) {
  switch (source.kind) {
    case "template":
      if (!source.slots.includes("call") || !source.slots.includes("their_call")) return [];
      return source.slots.filter(name => name === "call" || name === "their_call");
    case "form": {
      const id = source.form === "General Message" ? 1 : source.form;
      if (!Object.hasOwn(REQUIRED_FORM_FIELDS, id)) return [];
      const required = REQUIRED_FORM_FIELDS[id];
      const names = source.fields?.map(field => field.key ?? field.id) ?? required;
      return names.filter(name => required.includes(name));
    }
    case "custom":
      return source.fields.filter(field => field.required === true).map(field => field.id);
    default:
      return [];
  }
}

function isEmpty(value) {
  if (value === undefined || value === null) return true;
  if (typeof value === "string") return value.trim() === "";
  return Array.isArray(value) && value.every(isEmpty);
}

export function emptyRequired(fields, required) {
  const names = new Set(required);
  return fields.filter(field => names.has(field.name) && isEmpty(field.value))
    .map(field => field.name);
}
