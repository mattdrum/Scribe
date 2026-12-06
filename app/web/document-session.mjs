// Shared wire-document transaction used by Pages and the packaged browser, desktop and Android shells.
import { clone, resolve, span } from "./editor-model.mjs";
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
  return [doc.form, doc.version, doc.caps, doc.libset, doc.libs, doc.chunks];
}

function header(doc) {
  return [doc.form, doc.version, doc.caps, doc.libset, doc.libs];
}

function framePayload(raw) {
  let i = 1;
  while (raw[i++] & 128) {
    /* length of a receiver-admitted frame */
  }
  return raw.subarray(i, -2);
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
  const used = new Set(),
    exact = queues(key, used);
  const ids = next.map((c) => {
    const i = exact.get(key(c))?.pop();
    if (i !== undefined) used.add(i);
    return i;
  });
  const types = queues((c) => c.type, used);
  return ids.map((i, j) => i ?? types.get(next[j].type)?.pop());
}

function rewrite(codec, entry, draft) {
  const { bytes, doc } = entry,
    table = codec.account(bytes);
  const originalHeader = bytes.subarray(0, table.header_bytes);
  const start = same(header(doc), header(draft))
    ? originalHeader
    : codec.encode({ ...draft, chunks: [] });
  let offset = table.header_bytes;
  const frames = [],
    pending = [],
    extras = [];
  for (const frame of table.chunks) {
    const raw = bytes.subarray(offset, offset + frame.bytes);
    offset += frame.bytes;
    if (raw.length !== frame.bytes || raw[0] !== frame.type.charCodeAt(0))
      throw Error("Incomplete source frame.");
    if (doc.chunks[frames.length]?.type === String.fromCharCode(raw[0] & 127)) {
      extras.push(pending.splice(0));
      frames.push(raw);
    } else pending.push(raw);
  }
  if (offset !== bytes.length || frames.length !== doc.chunks.length)
    throw Error("Incomplete source frame map.");
  const mapping = matchChunks(doc.chunks, draft.chunks);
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
    return src ? codec.patch(src, c) : encodeOne(c);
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
  for (const [j, c] of draft.chunks.entries()) {
    const i = mapping[j];
    if (i !== undefined) parts.push(...extras[i].splice(0));
    parts.push(templates.get(j) ?? write(c, j));
  }
  for (const extra of extras) parts.push(...extra);
  return join([start, ...parts, ...pending]);
}

export class DocumentSession {
  #codec;
  #entry;
  #original;
  #past = [];
  #future = [];

  constructor(codec, bytes) {
    checkInputSize(bytes.length);
    this.#codec = codec;
    this.#original = Uint8Array.from(bytes);
    this.#entry = {
      bytes: this.#original,
      doc: decode(codec, this.#original),
      selection: null,
    };
  }

  get model() {
    return clone(this.#entry.doc);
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
    if (id !== null && !resolve(this.#entry.doc, id))
      throw Error("Selection is absent.");
    this.#entry = { ...this.#entry, selection: id };
  }

  checkpoint() {
    const entry = this.#entry;
    return () => {
      this.#entry = entry;
    };
  }
  matches(doc) {
    return same(content(this.#entry.doc), content(doc));
  }
  get canUndo() {
    return this.#past.length > 0;
  }
  get canRedo() {
    return this.#future.length > 0;
  }
  get changed() {
    return this.#entry.bytes !== this.#original;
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

  // View-only transforms are rendered as a temporary derivative, outside history.
  preview(doc) {
    if (same(content(doc), content(this.#entry.doc))) return this.encode();
    const draft = clone(doc);
    for (const c of draft.chunks)
      if (c.type === "r")
        c.ops = c.ops.filter((o) => o[0] !== "SIG" && o[0] !== "HASH");
    return rewrite(this.#codec, this.#entry, draft);
  }

  update(
    proposed,
    {
      confirmEdit = (message) => globalThis.confirm(message),
      prepare,
      selection = this.selection,
    } = {},
  ) {
    const old = this.#entry;
    if (same(content(old.doc), content(proposed))) return false;
    if (
      old.doc.reject ||
      old.doc.undecodable?.length ||
      old.doc.version !== 1 ||
      !this.#codec.complete(old.bytes)
    )
      throw Error(
        "This receipt can be saved intact but cannot be edited safely.",
      );
    const draft = clone(proposed);
    if (old.doc.chunks.some((c) => c.ops?.some((op) => op[0] === "SIG"))) {
      if (confirmEdit(signatureWarning) !== true) return false;
      for (const c of draft.chunks)
        if (c.type === "r")
          c.ops = c.ops.filter((op) => op[0] !== "SIG" && op[0] !== "HASH");
    }
    prepare?.(draft);
    const bytes = rewrite(this.#codec, old, draft);
    const doc = decode(this.#codec, bytes);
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
    this.#entry = { bytes, doc, selection };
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

// A projected 3D drawing has its own placement in V1. 2D canvas state does
// not position or rotate it in the receiver.
export function editProjection(target, doc, kind) {
  const draw = target.op;
  if (draw[0] !== "M3_DRAW") throw Error("Select a 3D projection.");
  if (kind === "move") {
    draw[2][0] += 11;
    draw[2][1] += 7;
    return;
  }
  if (kind === "resize") {
    draw[3] = Math.round(draw[3] * 1.5);
    return;
  }
  if (kind === "restyle") {
    draw[4] ^= 1;
    return;
  }
  if (kind === "rotate") {
    const ids = new Set();
    function visit(ops) {
      for (const op of ops || []) {
        if (
          op[0].startsWith("M3_") &&
          !["M3_CAMERA", "M3_LIGHT"].includes(op[0])
        )
          ids.add(op[1]);
        if (op[0] === "M3_PLACE" || op[0] === "M3_REPEAT") ids.add(op[2]);
        if (op[0] === "SYMDEF") visit(op[2]);
        if (op[0] === "REPEAT") visit(op[5]);
      }
    }
    for (const chunk of doc.chunks) visit(chunk.ops);
    let group = 1;
    while (ids.has(group)) group++;
    const placement = [
      "M3_PLACE",
      group,
      draw[1],
      0,
      0,
      0,
      0,
      0,
      96,
      256,
      0,
      0,
    ];
    target.list.splice(target.index, 0, placement);
    draw[1] = group;
    // Keep the projection selected when its private placement is inserted.
    return targetId(target, target.index + 1);
  }
  throw Error("Unknown projection edit.");
}
