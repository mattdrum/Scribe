import {FILE_CAP} from "./custom-form-model.mjs";

export const LEGACY_KEY = "scribe.local-custom-responses.v1";
const SAVED_MAX = 24;
export const SAVED_CAP = 1024 * 1024;

function rowsFrom(raw) {
  if (!raw) return [];
  if (raw.length > SAVED_CAP) throw new Error("Saved responses exceed the storage limit.");
  const rows = JSON.parse(raw);
  if (!Array.isArray(rows) || rows.length > SAVED_MAX || !rows.every(row =>
    row && typeof row.id === "string" && /^[a-f0-9-]{36}$/u.test(row.id) &&
    typeof row.title === "string" && row.title.length <= 100 &&
    typeof row.updated === "string" && Number.isFinite(Date.parse(row.updated)) &&
    typeof row.data === "string" && row.data.length <= FILE_CAP)) {
    throw new Error("SCRIBE couldn’t read the saved responses. Nothing was deleted.");
  }
  return rows;
}
function serialize(rows) {
  const json = JSON.stringify(rows);
  if (rows.length > SAVED_MAX || new TextEncoder().encode(json).length > SAVED_CAP) {
    throw new Error("Saved responses are full. Remove one you no longer need before saving a new response.");
  }
  return json;
}

function openShelf() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open("scribe.saved-responses", 1);
    request.onupgradeneeded = () => request.result.createObjectStore("shelf");
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  });
}

// The earlier app can still replace its localStorage value at any time. Only it writes
// that key. Checkpoint each observed revision with the same transaction as its import.
function reconcile(stored, legacy, checkpoint, change) {
  const imports = new Map();
  const nextCheckpoint = legacy.map(row => {
    const prior = checkpoint.find(entry => entry.id === row.id);
    if (prior && !prior.pending && prior.updated === row.updated &&
        prior.title === row.title && prior.data === row.data) return prior;

    let target = prior?.target ?? row.id;
    const existing = stored.find(entry => entry.id === target);
    const identical = stored.find(entry => (entry.id === target || entry.id === row.id) && entry.data === row.data);
    if (identical) return {...row, target: identical.id, pending: false};
    // A later save time does not establish which tab had the newer answers.
    if (existing) target = crypto.randomUUID();
    const incoming = target === row.id ? row : {...row, id: target, recovered: true};
    const receipt = {...row, target, pending: true};
    imports.set(incoming, receipt);
    return receipt;
  });

  const combined = [...imports.keys(), ...stored];
  const rows = change ? change(combined) : combined;
  if (!imports.size) return {rows, saved: serialize(rows), checkpoint: nextCheckpoint};

  // A save replaces its row object; unchanged entries retain theirs. Keep committed and
  // explicitly saved rows first. Overflow legacy rows remain searchable from their source.
  const committed = rows.filter(row => !imports.has(row));
  const encoder = new TextEncoder();
  let bytes = encoder.encode(serialize(committed)).length;
  let count = committed.length;
  const pending = new Set();
  for (const [row, receipt] of imports) {
    if (rows.includes(row)) {
      const cost = encoder.encode(JSON.stringify(row)).length + (count ? 1 : 0);
      if (count >= SAVED_MAX || bytes + cost > SAVED_CAP) {
        pending.add(row);
        continue;
      }
      bytes += cost;
      count++;
    }
    // An explicit edit or deletion also consumes this particular legacy revision.
    receipt.pending = false;
  }
  return {
    rows: rows.map(row => pending.has(row) ? {...row, pendingImport: true} : row),
    saved: JSON.stringify(rows.filter(row => !pending.has(row))),
    checkpoint: nextCheckpoint,
  };
}

export async function responseShelf(change) {
  const db = await openShelf();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction("shelf", "readwrite", {durability: "strict"});
      const shelf = tx.objectStore("shelf");
      const previous = shelf.get("legacy-imports");
      const get = shelf.get("responses");
      let result, failure;
      get.onsuccess = () => {
        try {
          const legacy = rowsFrom(localStorage.getItem(LEGACY_KEY));
          const checkpoint = previous.result ?? [];
          result = reconcile(rowsFrom(get.result), legacy, checkpoint, change);
          if (result.saved !== (get.result ?? "[]")) shelf.put(result.saved, "responses");
          if (JSON.stringify(result.checkpoint) !== JSON.stringify(checkpoint))
            shelf.put(result.checkpoint, "legacy-imports");
        } catch (error) {
          failure = error;
          tx.abort();
        }
      };
      tx.onabort = () => reject(failure || tx.error || Error("Saving the responses was interrupted."));
      tx.oncomplete = () => resolve(result.rows);
    });
  } finally {
    db.close();
  }
}
