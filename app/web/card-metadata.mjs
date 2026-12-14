import { readFileBytes, MAX_INPUT_BYTES } from "./receive-input.mjs";

// META keys use the wire type bit. The message header owns TITLE, AUTHOR and CREATED.
const libraryKeys = new Map([[7, "DESC"], [9, "LICENSE"], [11, "LANG"], [13, "SOFTWARE"],
  [14, "SERIAL"], [17, "URL"], [19, "KEYWORDS"]]);

export function libraryMeta(value) {
  const meta = {};
  for (const [id, key] of libraryKeys) {
    const field = value?.[key];
    if (key === "SOFTWARE" && field === "locally edited") continue;
    if (id & 1 ? typeof field === "string" : Number.isSafeInteger(field)) meta[key] = field;
  }
  return meta;
}

// Keep the decoded receipt intact for identity, frame-preserving edits and exact saves.
export function splitMetadata(doc) {
  const meta = {};
  let signed = false;
  function strip(ops) {
    let result;
    for (let i = 0; i < (ops?.length ?? 0); i++) {
      let op = ops[i];
      if (op[0] === "SIG" || op[0] === "HASH") signed = true;
      if (op[0] === "META") {
        result ??= ops.slice(0, i);
        for (const [id, value] of op[1]) {
          const key = libraryKeys.get(id);
          if (key && !(key === "SOFTWARE" && value === "locally edited")) meta[key] = value;
        }
        continue;
      }
      if (op[0] === "SYMDEF" || op[0] === "PATTERN" || op[0] === "REPEAT") {
        const body = strip(op.at(-1));
        if (body !== op.at(-1)) {
          result ??= ops.slice(0, i);
          op = [...op.slice(0, -1), body];
        }
      }
      result?.push(op);
    }
    return result ?? ops;
  }
  let design = doc;
  if (doc.canvas) {
    const ops = strip(doc.canvas.ops);
    if (ops !== doc.canvas.ops) design = { ...doc, canvas: { ...doc.canvas, ops } };
  }
  let chunks;
  for (const [i, chunk] of (doc.chunks || []).entries()) {
    const ops = strip(chunk.ops);
    if (ops === chunk.ops) { chunks?.push(chunk); continue; }
    chunks ??= doc.chunks.slice(0, i);
    if (ops.length || chunk.type !== "r") chunks.push({ ...chunk, ops });
  }
  if (chunks) design = { ...design, chunks };
  return { design, meta, signed };
}

async function digest(bytes) {
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  return Array.from(hash, b => b.toString(16).padStart(2, "0")).join("");
}

export function cardFile(files) {
  return Array.from(files).find(file => !file.name.toLowerCase().endsWith(".json"));
}

export async function readCompanion(files, name, bytes) {
  const file = Array.from(files).find(file => file.name === name + ".meta.json");
  if (!file) return {};
  try {
    const data = JSON.parse(new TextDecoder().decode(await readFileBytes(file)));
    if (data.sha256 === await digest(bytes)) return libraryMeta(data.meta);
  } catch { /* An absent or unreadable companion leaves the card usable. */ }
  return {};
}

// write returns false on cancellation and may return the actual chosen filename.
export async function saveCardFiles(name, bytes, metadata, write) {
  const meta = libraryMeta(metadata);
  let companion;
  if (Object.keys(meta).length) {
    const body = JSON.stringify({ sha256: await digest(bytes), meta });
    companion = new TextEncoder().encode(body);
    if (companion.length > MAX_INPUT_BYTES) throw Error("Metadata exceeds the file size limit.");
  }
  const chosen = await write(name, bytes, "application/vnd.scribe");
  if (chosen === false) return false;
  if (companion) {
    const filename = typeof chosen === "string" ? chosen : name;
    let saved;
    try { saved = await write(filename + ".meta.json", companion, "application/json"); }
    catch (cause) { throw Error("Metadata save incomplete.", { cause }); }
    if (saved === false) throw Error("Metadata save incomplete.");
  }
  return true;
}
