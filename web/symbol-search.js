// Keep punctuation optional for part numbers, callsigns and common model aliases.
const searchKeys = new WeakMap();
export function searchTerms(value) {
  return value.toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "")
    .split(/\s+/).map(word => word.replace(/[^\p{L}\p{N}]/gu, "")).filter(Boolean);
}

export function matchesSymbol(item, terms) {
  if (!terms.length) return true;
  if (!searchKeys.has(item)) {
    const fields = [item.name, item.folder, item.code, item.description, ...(item.aliases || [])];
    searchKeys.set(item, fields.map(field => searchTerms(field || "").join("")).join(" "));
  }
  return terms.every(term => searchKeys.get(item).includes(term));
}
