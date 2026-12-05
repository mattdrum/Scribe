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

// Serialize the read and update across tabs. A successful request alone can still be rolled back.
export async function responseShelf(change) {
  const db = await openShelf();
  try {
    return await new Promise((resolve, reject) => {
      const tx = change ? db.transaction("shelf", "readwrite", {durability: "strict"}) : db.transaction("shelf");
      const shelf = tx.objectStore("shelf");
      const get = shelf.get("responses");
      let rows, legacy, failure;
      get.onsuccess = () => {
        try {
          if (get.result === undefined) legacy = localStorage.getItem(LEGACY_KEY);
          rows = rowsFrom(get.result ?? legacy);
          if (change) {
            rows = change(rows);
            shelf.put(serialize(rows), "responses");
          }
        } catch (error) {
          failure = error;
          tx.abort();
        }
      };
      tx.onabort = () => reject(failure || tx.error || Error("Saving the responses was interrupted."));
      tx.oncomplete = () => {
        // Leave the previous app version’s shelf in place until its replacement is durable.
        if (change && legacy) {
          try {
            if (localStorage.getItem(LEGACY_KEY) === legacy) localStorage.removeItem(LEGACY_KEY);
          } catch { /* The committed IndexedDB shelf already contains the imported rows. */ }
        }
        resolve(rows);
      };
    });
  } finally {
    db.close();
  }
}
