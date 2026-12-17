import { designSlots } from "./station.mjs";
import { libraryMeta } from "./card-metadata.mjs";
import { FILE_CAP } from "./custom-form-model.mjs";

export const KEY = "scribe.local-custom-forms.v1";
export const LIB_MAX = 24;
export const LIB_CAP = 768 * 1024;
export const PRESETS = "scribe.card-presets.v1";
export function libraryEntries() {
  const raw = localStorage.getItem(KEY);
  if (!raw) return [];
  if (raw.length > LIB_CAP) throw new Error("Local form library exceeds its storage cap.");
  const rows = JSON.parse(raw);
  if (!Array.isArray(rows) || rows.length > LIB_MAX || !rows.every(row =>
    row && typeof row.title === "string" && typeof row.tags === "string" &&
    typeof row.favorite === "boolean" && /^[a-f0-9]{64}$/u.test(row.hash) &&
    typeof row.data === "string" && row.data.length <= FILE_CAP)) {
    throw new Error("Local form library is unreadable. Open a downloaded design to recover it.");
  }
  return rows.map(row => ({...row, meta: libraryMeta(row.meta ?? {KEYWORDS: row.tags || undefined})}));
}
export function formMetadata(hash) {
  // A staged response can still open when local library storage is unavailable.
  try { return libraryEntries().find(row => row.hash === hash)?.meta; }
  catch { return undefined; }
}
export function savedSetups() {
  const rows = JSON.parse(localStorage.getItem(PRESETS) || "[]");
  if (!Array.isArray(rows) || rows.length > 48 || rows.some(row =>
    !row || typeof row.id !== "string" || typeof row.name !== "string" || !row.spec?.slots)) {
    throw Error("The saved template setups could not be read.");
  }
  let migrated = false;
  for (const {spec} of rows) {
    const slots = designSlots(spec.slots);
    if (Object.keys(slots).length === Object.keys(spec.slots).length) continue;
    spec.slots = slots;
    migrated = true;
  }
  if (migrated) localStorage.setItem(PRESETS, JSON.stringify(rows));
  return rows.map(row => ({...row, meta: libraryMeta(row.meta)}));
}
