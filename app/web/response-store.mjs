import {FILE_CAP, makeForm} from "./custom-form-model.mjs";

// The tab hands over one receipt. Its history entry keeps the answers on reload
// and Back, without adding an unreviewed receipt to the send or response shelf.
const RECEIVED_KEY = "scribe.received-form.v3";
export function receivedFormUrl(form) {
  const token = crypto.randomUUID();
  sessionStorage.setItem(RECEIVED_KEY, JSON.stringify({token, form}));
  return "custom-forms.html?received=" + token;
}

export function openReceivedResponse(token) {
  let receipt = history.state?.receivedForm;
  if (receipt?.token !== token) {
    receipt = JSON.parse(sessionStorage.getItem(RECEIVED_KEY));
    if (receipt?.token !== token) throw Error("Reopen the received card.");
    history.replaceState({...history.state, receivedForm: receipt}, "");
    sessionStorage.removeItem(RECEIVED_KEY);
  }
  return receivedResponse(receipt.form);
}

// Revision 3 carries selected labels, without option keys or unselected choices.
export function receivedResponse({title, fields}) {
  const answers = Object.create(null);
  const ids = new Set(fields.map(field => field.id));
  const used = new Set();
  let next = 0;
  const localFields = fields.map(({id, label, role, type, value}) => {
    if (!/^[a-z][a-z0-9_-]{0,31}$/u.test(id) || used.has(id)) {
      do { id = "field" + ++next; } while (ids.has(id));
    }
    used.add(id);
    const field = {id, label, required: false,
      type: ["text", "long", "boolean", "one", "many", "combo"][type - 1]};
    if (role >= 1 && role <= 8) field.role = role;
    if (type >= 4) {
      const labels = type === 5 ? value : [value];
      field.options = labels.map((label, i) => ({id: "option" + (i + 1), label}));
      if (type === 5) answers[id] = field.options.map(option => option.id);
      if (type === 4) answers[id] = field.options[0].id;
      if (type === 6) {
        field.allowText = true;
        answers[id] = {choice: field.options[0].id};
      }
    } else answers[id] = value;
    return field;
  });
  return makeForm({received: true, title, fields: localFields}, answers);
}

export const LEGACY_KEY = "scribe.local-custom-responses.v1";
const SAVED_MAX = 24;
export const SAVED_CAP = 1024 * 1024;
const HISTORY_MAX = 256;

function rowsFrom(raw) {
  if (raw == null) return [];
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

function revisionKey(row) {
  return JSON.stringify([row.id, row.updated, row.title, row.data]);
}

async function fingerprint(key) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(key));
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
}

// Compact evicted fingerprints in a fixed 8 KiB Bloom filter. A negative match
// is definitive. A possible match only needs review for saves at or before the
// latest evicted timestamp; it never authorizes automatic restoration.
function bitPositions(hash) {
  return [0, 4, 8].map(start => parseInt(hash.slice(start, start + 4), 16));
}
function possiblyRetired(history, hash, time) {
  return history.bits && time <= history.through &&
    bitPositions(hash).every(bit => history.bits[bit >>> 3] & (1 << (bit & 7)));
}
function retireRevisions(history, leaving, hashes) {
  if (!leaving.length) return history;
  const entries = new Map(history.entries);
  for (const row of leaving) {
    const hash = hashes.get(revisionKey(row));
    const time = Date.parse(row.updated);
    if (!possiblyRetired(history, hash, time)) entries.set(hash, time);
  }
  let {bits, through} = history;
  const overflow = entries.size - HISTORY_MAX;
  if (overflow > 0) {
    bits ??= new Uint8Array(8192);
    const oldest = [...entries].sort((a, b) => a[1] - b[1]).slice(0, overflow);
    for (const [hash, time] of oldest) {
      for (const bit of bitPositions(hash)) bits[bit >>> 3] |= 1 << (bit & 7);
      through = Math.max(through ?? -Infinity, time);
      entries.delete(hash);
    }
  }
  return {entries: [...entries], bits, through};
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
  return (await responseShelfWithWarning(change)).rows;
}

// Hash outside IndexedDB transactions. If either app changed the inputs while hashing,
// read them again in the write transaction before invoking the caller's edit.
export async function responseShelfWithWarning(change) {
  const db = await openShelf();
  try {
    let hashes = new Map();
    for (;;) {
      const result = await updateShelf(db, change, hashes);
      if (!result.needed) return result;
      hashes = new Map(await Promise.all([...result.needed].map(async key => [key, await fingerprint(key)])));
    }
  } finally {
    db.close();
  }
}

function updateShelf(db, change, hashes) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction("shelf", "readwrite", {durability: "strict"});
    const shelf = tx.objectStore("shelf");
    const previous = shelf.get("legacy-imports");
    const retired = shelf.get("legacy-history");
    const get = shelf.get("responses");
    let result, failure;
    get.onsuccess = () => {
      try {
        const stored = rowsFrom(get.result);
        let legacy;
        try {
          legacy = rowsFrom(localStorage.getItem(LEGACY_KEY));
        } catch {
          // An unreadable snapshot says nothing about earlier imports or deletions.
          const rows = change ? change(stored) : stored;
          if (change) shelf.put(serialize(rows), "responses");
          result = {rows, warning: "SCRIBE couldn’t recover saved responses from the earlier app."};
          return;
        }

        const checkpoint = previous.result ?? [];
        const history = retired.result ?? {entries: [], bits: null, through: null};
        const liveKeys = new Set(legacy.map(revisionKey));
        const leaving = checkpoint.filter(row => !row.pending && !liveKeys.has(revisionKey(row)));
        const needed = new Set(leaving.map(revisionKey));
        if (retired.result || leaving.length) for (const key of liveKeys) needed.add(key);
        if ([...needed].some(key => !hashes.has(key))) {
          result = {needed};
          return;
        }

        const archive = retireRevisions(history, leaving, hashes);
        const known = new Map(archive.entries);
        let warning = "";
        const candidates = legacy.filter(row => {
          const key = revisionKey(row);
          const hash = hashes.get(key);
          if (known.has(hash)) return false;
          if (!possiblyRetired(archive, hash, Date.parse(row.updated)) ||
              checkpoint.some(entry => revisionKey(entry) === key)) return true;
          warning = "Older saves may have been deleted here. Open them in the earlier app to review or export them.";
          return false;
        });
        const merged = reconcile(stored, candidates, checkpoint, change);
        if (merged.saved !== (get.result ?? "[]")) shelf.put(merged.saved, "responses");
        if (JSON.stringify(merged.checkpoint) !== JSON.stringify(checkpoint))
          shelf.put(merged.checkpoint, "legacy-imports");
        if (leaving.length) shelf.put(archive, "legacy-history");
        result = {rows: merged.rows, warning};
      } catch (error) {
        failure = error;
        tx.abort();
      }
    };
    tx.onabort = () => reject(failure || tx.error || Error("Saving the responses was interrupted."));
    tx.oncomplete = () => resolve(result);
  });
}
