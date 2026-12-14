// Picker specs and wire records contain JSON only. Object key order has no wire meaning.
export function specKey(spec) {
  return JSON.stringify(spec, (_, value) => value && typeof value === "object" && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k, value[k]]))
    : value);
}

export function recentStore(key, keyOf = specKey) {
  function read(storage) {
    try {
      const items = JSON.parse(storage.getItem(key));
      return Array.isArray(items) ? items.filter(item => item && typeof item === "object").slice(0, 12) : [];
    } catch {
      return [];
    }
  }
  function push(storage, spec) {
    const id = keyOf(spec);
    const items = [spec, ...read(storage).filter(item => keyOf(item) !== id)].slice(0, 12);
    try { storage.setItem(key, JSON.stringify(items)); } catch { /* Storage can be unavailable. */ }
    return items;
  }
  return { read, push };
}
