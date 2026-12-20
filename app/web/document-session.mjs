import { blankTemplateSlots, cleanAirContent, fillDesign, foreignCard, scrubDesign } from "./card-privacy.mjs";
import { libraryMeta, splitMetadata } from "./card-metadata.mjs";
import { dropCustomRecords, formRevision, revisionNotice } from "./form-record.mjs";
// Shared wire-document transaction used by Pages and the packaged browser, desktop and Android shells.
import { clone, resolve, span, sourceOf, linkSource } from "./editor-model.mjs";
import { checkInputSize } from "./receive-input.mjs";

const key = (value) =>
  JSON.stringify(value, (_, v) =>
    v && typeof v === "object" && !Array.isArray(v)
      ? Object.fromEntries(
          Object.keys(v)
            .sort()
            .map((k) => [k, v[k]]),
        )
      : v,
  );
const same = (a, b) => a === b || key(a) === key(b);
export const signatureWarning =
  "Editing invalidates this document’s signature. Keep the received original and create an unsigned edited copy?";

function decode(codec, bytes) {
  try {
    return codec.decode(bytes);
  } catch (error) {
    return { reject: String(error), chunks: [] };
  }
}

function join(parts) {
  const length = parts.reduce((total, bytes) => total + bytes.length, 0);
  checkInputSize(length);
  const result = new Uint8Array(length);
  let offset = 0;
  for (const part of parts) {
    result.set(part, offset);
    offset += part.length;
  }
  return result;
}

function content(doc) {
  // Session labels and decoder notices have no wire representation.
  // cmode and dict_version say how a chunk was stored, not what it draws: a compressed
  // receipt is written back raw by the 0.2 encoder.
  const chunks = doc.chunks.map?.(({ cmode, dict_version, ...rest }) => rest) ?? doc.chunks;
  return [doc.form, doc.version, doc.caps, doc.libset, doc.libs, chunks,
    doc.grammar ?? null,
    // npal counts the palette ops on the wire; the encoder recalculates it.
    doc.canvas ? (({ npal, ...rest }) => rest)(doc.canvas) : doc.canvas ?? null,
    doc.msg ?? null, doc.nocrc ?? null];
}

// Revision 3 has no field-to-op IDs. A single answer may wrap across TEXT
// commands and pages, so preserve the ordered text and page boundaries together.
function responseContent(doc) {
  const rows = [];
  function collect(ops) {
    for (const op of ops) {
      // Position and styling may change; the drawn string itself is the answer.
      if (op[0] === "TEXT") rows.push(op[2]);
      if (["REPEAT", "SYMDEF", "PATTERN"].includes(op[0]) && Array.isArray(op.at(-1)))
        collect(op.at(-1));
    }
  }
  for (const chunk of doc.chunks) {
    if (formRevision(chunk) === 3) rows.push(chunk.data);
    if (chunk.type === "G") rows.push(["page", chunk.page]);
    if (chunk.type === "D") collect(chunk.ops);
  }
  return rows;
}

// Every retained record and page boundary stays in place, and each page keeps its
// existing text strings in their original order. Moving that text or adding new
// text labels is fine; editing, deleting or reordering the locked strings is not.
function keepsResponse(before, after) {
  const structure = rows => rows.filter(row => typeof row !== "string");
  if (!same(structure(before), structure(after))) return false;
  const pages = rows => {
    const out = [[]];
    for (const row of rows) {
      if (typeof row === "string") out.at(-1).push(row);
      else if (Array.isArray(row) && row[0] === "page") out.push([]);
    }
    return out;
  };
  const oldPages = pages(before), newPages = pages(after);
  return oldPages.length === newPages.length && oldPages.every((texts, page) => {
    let i = 0;
    for (const text of newPages[page]) if (i < texts.length && text === texts[i]) i++;
    return i === texts.length;
  });
}

function header(doc) {
  return [doc.form, doc.version, doc.caps, doc.libset, doc.libs];
}

function framePayload(raw, nocrc = false) {
  let i = 1;
  while (raw[i++] & 128) {
    /* length of a receiver-admitted frame */
  }
  return nocrc ? raw.subarray(i) : raw.subarray(i, -2);
}

function crc16(bytes) {
  let crc = 0xffff;
  for (const b of bytes) {
    crc ^= b << 8;
    for (let i = 0; i < 8; i++)
      crc = crc & 0x8000 ? ((crc << 1) ^ 0x1021) & 65535 : (crc << 1) & 65535;
  }
  return crc;
}

// Match exact frames first, then changed frames of the same type in receipt order.
// Even reordered frames retain their original encoding. Opaque frames are anchored to their neighbour.
function matchChunks(old, next) {
  const queues = (key, used) => {
    const groups = new Map();
    for (let i = old.length - 1; i >= 0; i--) {
      if (used.has(i)) continue;
      const k = key(old[i]);
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(i);
    }
    return groups;
  };
  const positions = new Map(old.map((c, i) => [c, i]));
  const used = new Set();
  const ids = next.map((c) => {
    const i = positions.get(sourceOf(c));
    if (i === undefined || used.has(i) || old[i].type !== c.type)
      return undefined;
    used.add(i);
    return i;
  });
  const exact = queues(key, used);
  next.forEach((c, j) => {
    if (ids[j] !== undefined) return;
    const i = exact.get(key(c))?.pop();
    if (i !== undefined) {
      ids[j] = i;
      used.add(i);
    }
  });
  const types = queues((c) => c.type, used);
  return ids.map((i, j) => i ?? types.get(next[j].type)?.pop());
}

function body(op) {
  return op[0] === "SYMDEF" ? op[2] : op[0] === "REPEAT" ? op[5] : undefined;
}

// Retain the identity of coincident/equal siblings with different wire spellings.
function sourceOrder(before, after) {
  const ids = new Map(before.map((op, i) => [op, i]));
  return after.map((op) => {
    const index = ids.get(sourceOf(op));
    if (index === undefined) return null;
    const children = body(op),
      received = body(before[index]);
    return children && received
      ? [index, sourceOrder(received, children)]
      : index;
  });
}

function bindReadback(working, received) {
  if (
    !working ||
    typeof working !== "object" ||
    !received ||
    typeof received !== "object"
  )
    return;
  linkSource(working, received);
  for (const k of Object.keys(working)) bindReadback(working[k], received[k]);
}

// Receipts bind each F to the CRC of its template's logical payload. Re-encoding a
// changed T gives the new CRC; F chunks that carried the previous CRC follow it.
function refreshTemplateBindings(codec, doc, draft) {
  const mapping = matchChunks(doc.chunks, draft.chunks);
  for (const [j, c] of draft.chunks.entries()) {
    if (c.type !== "T") continue;
    const before = doc.chunks[mapping[j]];
    // Even a logically unchanged T can re-encode with a different spelling (fused opcodes),
    // so always refresh its checksum; an identical re-encoding keeps the same value.
    const one = codec.encode({ ...draft, chunks: [c] });
    const prev = before?.tcrc;
    c.tcrc = crc16(framePayload(one.subarray(codec.account(one).header_bytes), draft.nocrc === true));
    if (before && prev !== c.tcrc)
      for (const f of draft.chunks) {
        if (f.type !== "F" || f.tid !== before.tid) continue;
        if (f.tcrc === c.tcrc)
          throw Error(
            "The edited template checksum collides with an unrelated form.",
          );
        if (f.tcrc === prev) f.tcrc = c.tcrc;
      }
  }
}

function rewrite(codec, entry, draft, airFrames) {
  const { bytes, doc } = entry;
  // Grammar 2 has no alpha frame layout (canvas in the stream header, no pass byte on the
  // first drawing chunk, compressed frames), so write the whole edited document again.
  if (draft.grammar === 2 || doc.grammar === 2) {
    refreshTemplateBindings(codec, doc, draft);
    return codec.encode(draft);
  }
  const table = codec.account(bytes);
  const originalHeader = bytes.subarray(0, table.header_bytes);
  const start = airFrames?.header ?? (same(header(doc), header(draft))
    ? originalHeader
    : codec.encode({ ...draft, chunks: [] }));
  let offset = table.header_bytes;
  const frames = [],
    pending = [],
    extras = [];
  for (const frame of table.chunks) {
    const raw = bytes.subarray(offset, offset + frame.bytes);
    offset += frame.bytes;
    if (raw.length !== frame.bytes || (raw[0] & 127) !== frame.type.charCodeAt(0))
      throw Error("Incomplete source frame.");
    if (doc.chunks[frames.length]?.type === String.fromCharCode(raw[0] & 127)) {
      extras.push(pending.splice(0));
      frames.push(raw);
    } else pending.push(raw);
  }
  if (offset !== bytes.length || frames.length !== doc.chunks.length)
    throw Error("Incomplete source frame map.");
  const mapping = matchChunks(doc.chunks, draft.chunks);
  const destinations = new Map(mapping.map((source, dest) => [source, dest]));
  for (const [i, original] of doc.chunks.entries()) {
    const revision = formRevision(original);
    if (revision === 3 && !destinations.has(i)) continue;
    if (revision > 1 && !same(original, draft.chunks[destinations.get(i)]))
      throw Error(revisionNotice(revision));
  }
  const encodeOne = (c) =>
    codec
      .encode({
        ...draft,
        form: "stream",
        caps: 0,
        libset: 1,
        libs: [],
        chunks: [c],
      })
      .subarray(3);
  const parts = [];
  function write(c, j) {
    const i = mapping[j],
      src = frames[i],
      before = doc.chunks[i];
    if (src && same(before, c)) return src;
    c.cmode = 0;
    delete c.dict_version;
    if (!src) return airFrames?.chunks[j] ?? encodeOne(c);
    const changes =
      c.ops && before.ops
        ? { ...c, _editorSources: sourceOrder(before.ops, c.ops) }
        : c;
    return codec.patch(src, changes);
  }
  // F may precede its T. Compute changed T checksums before writing any F.
  const templates = new Map();
  for (const [j, c] of draft.chunks.entries()) {
    if (c.type !== "T") continue;
    const before = doc.chunks[mapping[j]];
    if (before && same(before, c)) continue;
    const raw = write(c, j),
      prev = before?.tcrc;
    c.tcrc = crc16(framePayload(raw));
    templates.set(j, raw);
    if (before && prev !== c.tcrc)
      for (const f of draft.chunks) {
        if (f.type !== "F" || f.tid !== before.tid) continue;
        if (f.tcrc === c.tcrc)
          throw Error(
            "The edited template checksum collides with an unrelated form.",
          );
        if (f.tcrc === prev) f.tcrc = c.tcrc;
      }
  }
  const surviving = new Set(mapping);
  let orphaned = [];
  extras.forEach((extra, i) => {
    if (!surviving.has(i)) {
      orphaned.push(...extra);
      extras[i] = [];
    } else if (orphaned.length) {
      extras[i] = orphaned.concat(extra);
      orphaned = [];
    }
  });
  for (const [j, c] of draft.chunks.entries()) {
    const i = mapping[j];
    if (i !== undefined) parts.push(...extras[i].splice(0));
    parts.push(templates.get(j) ?? write(c, j));
  }
  return join([start, ...parts, ...orphaned, ...pending]);
}

export class DocumentSession {
  #codec;
  #entry;
  #original;
  #originalDoc;
  #originalDesign;
  #originalSigned;
  #originalMeta;
  #scrubbed = false;
  #past = [];
  #future = [];

  constructor(codec, bytes, companion) {
    checkInputSize(bytes.length);
    this.#codec = codec;
    this.#original = Uint8Array.from(bytes);
    this.#originalDoc = decode(codec, this.#original);
    const { design, meta, signed } = splitMetadata(this.#originalDoc);
    this.#originalSigned = signed;
    this.#originalDesign = design;
    this.#originalMeta = { ...meta, ...libraryMeta(companion) };
    this.#entry = {
      design, meta: this.#originalMeta,
      bytes: this.#original,
      doc: this.#originalDoc,
      selection: null,
    };
  }

  get model() {
    return clone(this.#entry.design);
  }
  get originalMeta() {
    return { ...this.#originalMeta };
  }
  get meta() {
    return { ...this.#entry.meta };
  }
  // Local design saves keep library metadata in the companion.
  designBytes({ blankStation = false } = {}) {
    const entry = this.#entry;
    // Only reusable starter designs have station slots to blank. A filled
    // response saved after an artwork edit still needs its attached answers.
    if (blankStation && !this.signed && entry.design.chunks.some(c =>
      c.type === "x" && c.ext_id === 67)) {
      const draft = this.model;
      blankTemplateSlots(draft, this.#codec);
      dropCustomRecords(draft);
      if (!this.matches(draft)) return rewrite(this.#codec, entry, draft);
    }
    if (entry.design === entry.doc || this.#originalSigned) return this.encode();
    entry.designBytes ??= rewrite(this.#codec, entry, clone(entry.design));
    return entry.designBytes.slice();
  }
  // Cache by transaction, station profile and outgoing header. A changed field, undo or new receipt
  // selects its own entry. Transport code only reads the returned snapshot.
  airBytes(call = "", profile, header) {
    const entry = this.#entry;
    call = call.trim().toUpperCase();
    const binding = JSON.stringify([profile?.call, profile?.name, profile?.qth, profile?.grid, header]);
    if (entry.air?.call === call && entry.air.binding === binding) return entry.air.bytes;
    let bytes = null;
    try { bytes = this.#airSnapshot(call, profile, header); }
    catch { /* An unencodable derivative cannot be transmitted. Exact save remains available. */ }
    entry.air = { call, binding, bytes };
    return bytes;
  }

  #airSnapshot(call, profile, header) {
    const entry = this.#entry;
    if (this.signed) {
      // A retained integrity record on an edited receipt no longer covers its content.
      return entry.bytes === this.#original ? entry.bytes.slice() : null;
    }
    if (!this.#codec.complete(entry.bytes)) return null;
    const draft = this.model;
    fillDesign(draft, profile, this.#codec);
    cleanAirContent(draft, call, header, this.#codec.subjectDrawn);
    draft.form = "file"; // FM removes the file envelope when building its frames.
    // The alpha frame writer below needs the original T/F bindings to patch
    // opaque frames. Canonicalize a separate copy for WASM in that case.
    const hasForms = draft.chunks.some(chunk => chunk.type === "F");
    const canonical = draft.grammar !== 2 && hasForms ? clone(draft) : draft;
    if (hasForms) refreshTemplateBindings(this.#codec, entry.doc, canonical);
    let bytes = this.#codec.encodeForAir(canonical);
    if (draft.grammar !== 2) {
      const table = this.#codec.account(bytes);
      let offset = table.header_bytes;
      const header = bytes.subarray(0, offset);
      const chunks = table.chunks.map(frame => {
        const start = offset;
        offset += frame.bytes;
        return bytes.subarray(start, offset);
      });
      bytes = rewrite(this.#codec, entry, draft, {header, chunks});
    }
    checkInputSize(bytes.length);
    return bytes;
  }
  get selection() {
    return this.#entry.selection;
  }
  original() {
    return this.#original.slice();
  }
  encode() {
    return this.#entry.bytes.slice();
  }

  select(id) {
    if (id !== null && !resolve(this.#entry.design, id))
      throw Error("Selection is absent.");
    this.#entry = { ...this.#entry, selection: id };
  }

  remember(context) {
    this.#entry = { ...this.#entry, context };
  }
  get context() {
    return this.#entry.context;
  }
  matches(doc) {
    return same(content(this.#entry.design), content(doc));
  }
  get signed() {
    const entry = this.#entry;
    if (entry.bytes === this.#original) return this.#originalSigned;
    return entry.signed ??= splitMetadata(entry.doc).signed;
  }
  get canUndo() {
    return this.#past.length > 0;
  }
  get canRedo() {
    return this.#future.length > 0;
  }
  get changed() {
    return this.#entry.bytes !== this.#original || !same(this.#entry.meta, this.#originalMeta);
  }

  get scrubbed() { return this.#scrubbed; }

  needsScrub(received, call) {
    return !this.#scrubbed && foreignCard(this.#entry.design, received, call);
  }

  // Start an editable derivative. The original remains available, outside its undo history.
  startDesign(proposed, { scrub, confirmEdit }) {
    if (scrub) scrubDesign(proposed, this.#codec);
    const applied = this.update(proposed, { scrub, confirmEdit, selection: null });
    if (applied && scrub) {
      this.#scrubbed = true;
      this.#past = [];
      this.#future = [];
    }
    return applied;
  }

  command(change, confirmEdit) {
    const draft = this.model,
      target = resolve(draft, this.selection);
    if (!target) throw Error("Select an object first.");
    target.id = this.selection;
    const next = change(target, draft);
    return this.update(draft, {
      confirmEdit,
      selection: next === undefined ? this.selection : next,
    });
  }

  // A standalone T defines a cached layout. The receiver paints its canvas
  // only when a matching F is present. Supply that binding on a private copy.
  get standaloneTemplate() {
    const { chunks } = this.#entry.design;
    return chunks.length === 1 && chunks[0].type === "T";
  }

  templatePreview() {
    if (!this.standaloneTemplate) return null;
    const draft = this.model;
    const { tid, tcrc } = draft.chunks[0];
    draft.chunks.push({ type: "F", tid, tcrc, values: [], ops: [], cmode: 0 });
    try {
      return this.preview(draft);
    } catch {
      // A readable template can exceed the encoder limit with the extra frame.
      return null;
    }
  }

  // View-only transforms are rendered as a temporary derivative, outside history.
  preview(doc) {
    if (this.matches(doc)) return this.encode();
    const draft = clone(doc);
    for (const c of draft.chunks)
      if (c.type === "r")
        c.ops = c.ops.filter((o) => o[0] !== "SIG" && o[0] !== "HASH");
    return rewrite(this.#codec, this.#entry, draft);
  }

  // confirmEdit must return a boolean synchronously. Await confirmUnsignedEdit()
  // in the shell first, then pass () => approved. A Promise counts as Cancel.
  update(
    proposed,
    {
      confirmEdit = (message) => globalThis.confirm(message),
      prepare, scrub = false,
      selection = this.selection,
    } = {},
  ) {
    const old = this.#entry;
    if (!scrub && this.matches(proposed)) return false;
    if (
      old.doc.reject ||
      old.doc.undecodable?.length ||
      ![1, 2].includes(old.doc.version) ||
      !this.#codec.complete(old.bytes)
    )
      throw Error(
        "This receipt can be saved intact but cannot be edited safely.",
      );
    const { design: draft, meta: inserted } = splitMetadata(clone(proposed));
    const meta = scrub ? {} : { ...old.meta, ...inserted };
    if (this.signed) {
      if (confirmEdit(signatureWarning) !== true) return false;
      for (const c of draft.chunks)
        if (c.type === "r")
          c.ops = c.ops.filter((op) => op[0] !== "SIG" && op[0] !== "HASH");
    }
    prepare?.(draft);
    // Privacy scrubbing deliberately creates an unbound drawing from a
    // foreign card. Ordinary edits must never silently strip the answers.
    if (!scrub && old.design.chunks.some(c => formRevision(c) === 3) &&
        !keepsResponse(responseContent(old.design), responseContent(draft))) {
      throw Error("Filled form text is locked. Reopen in Custom forms to change answers.");
    }
    const restored = !scrub && !this.#scrubbed && same(content(draft), content(this.#originalDesign)) && same(meta, this.#originalMeta);
    const bytes = restored ? this.#original : rewrite(this.#codec, old, draft);
    const doc = restored ? this.#originalDesign : decode(this.#codec, bytes);
    if (doc.reject || !same(content(doc), content(draft))) {
      function mismatch(left, right, path) {
        if (same(left, right)) return "";
        if (
          left &&
          right &&
          typeof left === "object" &&
          typeof right === "object"
        ) {
          for (const k of new Set([
            ...Object.keys(left),
            ...Object.keys(right),
          ])) {
            const diff = mismatch(left[k], right[k], path + "." + k);
            if (diff) return diff;
          }
        }
        return path;
      }
      throw Error(
        "Edited objects failed receiver readback at " +
          mismatch(content(draft), content(doc), "document"),
      );
    }
    this.#past.push(old);
    if (this.#past.length > 80) this.#past.shift();
    this.#future = [];
    this.#entry = { bytes, doc: restored ? this.#originalDoc : doc, design: doc, meta, selection };
    if (same(content(proposed), content(doc)))
      bindReadback(proposed.chunks, doc.chunks);
    return true;
  }

  undo() {
    if (!this.#past.length) return false;
    this.#future.push(this.#entry);
    this.#entry = this.#past.pop();
    return true;
  }

  redo() {
    if (!this.#future.length) return false;
    this.#past.push(this.#entry);
    this.#entry = this.#future.pop();
    return true;
  }
}

// An object can own a whole path, map scene, schematic, or nested drawing.
// Scope a transform/style once. Local coordinates and unknown child ops survive.
function targetId(target, index) {
  const delta = index - target.index;
  return target.id.replace(
    /([ob])(\d+)$/,
    (_, prefix, n) => prefix + (Number(n) + delta),
  );
}

function objectRange(list, index) {
  const name = list[index][0];
  if (name === "OBJ") {
    let depth = 0;
    for (let end = index; end < list.length; end++) {
      if (list[end][0] === "OBJ") depth++;
      if (list[end][0] === "OBJ_END" && --depth === 0) return [index, end + 1];
    }
    throw Error("Unpaired animation object.");
  }
  let start = index;
  if (["P_END", "CLIP", "TEXTPATH"].includes(name)) {
    while (
      start > 0 &&
      list[start - 1][0].startsWith("P_") &&
      list[start - 1][0] !== "P_END"
    )
      start--;
  }
  if (name === "CLIP" || name === "CLIPRECT") {
    let depth = 0;
    let end = index + 1;
    for (; end < list.length; end++) {
      if (list[end][0] === "POP" && depth === 0) break;
      if (list[end][0] === "PUSH") depth++;
      if (list[end][0] === "POP") depth--;
    }
    return [start, end];
  }
  return start === index ? span(list, index) : [start, index + 1];
}
export function transform(target, stateOp) {
  const [first, end] = objectRange(target.list, target.index);
  const body = target.list.slice(first, end);
  target.list.splice(first, end - first, ["PUSH"], stateOp, ...body, ["POP"]);
  if (first !== target.index) return targetId(target, first);
}
export function remove(target) {
  const [first, end] = objectRange(target.list, target.index);
  target.list.splice(first, end - first);
  return null;
}
