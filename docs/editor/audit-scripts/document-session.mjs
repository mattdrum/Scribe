// Phase 0 executable boundary. Both hosts supply their existing SCRIBE codec.
import { clone, resolve, span } from "../../../web/model.js";
import { checkInputSize } from "../../../app/web/receive-input.mjs";

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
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

function payloadOf(frame) {
  let i = 1;
  while (i < frame.length - 2 && frame[i++] & 128) {
    /* validated frame length */
  }
  return frame.subarray(i, -2);
}

function unpacked(chunk) {
  const copy = { ...chunk, cmode: 0 };
  delete copy.dict_version;
  return copy;
}

// Called only on an edit. The receiver owns admission and payload parsing.
// Preserve frame order, compression, spelling and unregistered ancillary chunks.
function rewrite(codec, entry, draft) {
  const { doc, bytes } = entry;
  const table = codec.account(bytes);
  const parts = [bytes.subarray(0, table.header_bytes)];
  let offset = table.header_bytes;
  let ci = 0;
  for (const frame of table.chunks) {
    const raw = bytes.subarray(offset, offset + frame.bytes);
    offset += frame.bytes;
    if (raw.length !== frame.bytes || raw[0] !== frame.type.charCodeAt(0)) {
      throw Error("The received framing is incomplete.");
    }
    const before = doc.chunks[ci];
    if (before?.type !== String.fromCharCode(raw[0] & 127)) {
      parts.push(raw);
      continue;
    }
    const after = draft.chunks[ci++];
    if (same(before, after)) {
      parts.push(raw);
      continue;
    }
    const bare = { ...doc, form: "stream", caps: 0, libset: 1, libs: [] };
    const pack = (chunk) => codec.encode({ ...bare, chunks: [chunk] }).subarray(3);
    // A parser may skip part of a future operation or a trailing body. Never
    // replace such a frame with a lossy reconstruction of the understood fields.
    const compressed = Boolean(raw[0] & 128);
    const check = pack(unpacked(before));
    const actual = compressed ? codec.inflatePayload(payloadOf(raw), before) : raw;
    const expected = compressed ? payloadOf(check) : check;
    if (expected.length !== actual.length || !actual.every((v, i) => v === expected[i])) {
      throw Error("This frame cannot be rewritten losslessly by the current codec.");
    }
    if (compressed) {
      after.cmode = 0;
      delete after.dict_version;
    }
    parts.push(pack(after));
  }
  if (ci !== doc.chunks.length || offset !== bytes.length) throw Error("Incomplete chunk map.");
  return join(parts);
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
    this.#entry = { bytes: this.#original, doc: decode(codec, this.#original), selection: null };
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
    if (id !== null && !resolve(this.#entry.doc, id)) throw Error("Selection is absent.");
    this.#entry = { ...this.#entry, selection: id };
  }

  command(change, confirmEdit = (message) => globalThis.confirm(message)) {
    const old = this.#entry;
    if (
      old.doc.reject ||
      old.doc.undecodable?.length ||
      old.doc.version !== 1 ||
      !this.#codec.complete(old.bytes)
    ) {
      throw Error("This receipt can be saved intact but cannot be edited safely.");
    }
    const draft = clone(old.doc);
    const target = resolve(draft, old.selection);
    if (!target) throw Error("Select an object first.");
    target.id = old.selection;
    const nextSelection = change(target, draft);
    if (same(old.doc, draft)) return false;
    const signed = old.doc.chunks.some((c) => c.ops?.some((op) => op[0] === "SIG"));
    if (signed) {
      if (confirmEdit(signatureWarning) !== true) return false;
      for (const c of draft.chunks) {
        if (c.type === "r") c.ops = c.ops.filter((op) => op[0] !== "SIG" && op[0] !== "HASH");
      }
    }
    if (target.chunk.type === "T") {
      const previous = target.chunk.tcrc;
      const template = { ...draft, chunks: [target.chunk] };
      target.chunk.tcrc = this.#codec.decode(this.#codec.encode(template)).chunks[0].tcrc;
      for (const values of draft.chunks) {
        if (values.type === "F" && values.tid === target.chunk.tid && values.tcrc === previous) {
          values.tcrc = target.chunk.tcrc;
        }
      }
    }
    const bytes = rewrite(this.#codec, old, draft);
    const doc = decode(this.#codec, bytes);
    if (doc.reject || !same(doc, draft)) throw Error("Edited objects failed receiver readback.");
    this.#past.push(old);
    if (this.#past.length > 80) this.#past.shift();
    this.#future = [];
    this.#entry = { bytes, doc, selection: nextSelection === undefined ? old.selection : nextSelection };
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
  return target.id.replace(/([ob])(\d+)$/, (_, prefix, n) => prefix + (Number(n) + delta));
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
    while (start > 0 && list[start - 1][0].startsWith("P_") && list[start - 1][0] !== "P_END") start--;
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
        if (op[0].startsWith("M3_") && !["M3_CAMERA", "M3_LIGHT"].includes(op[0])) ids.add(op[1]);
        if (op[0] === "M3_PLACE" || op[0] === "M3_REPEAT") ids.add(op[2]);
        if (op[0] === "SYMDEF") visit(op[2]);
        if (op[0] === "REPEAT") visit(op[5]);
      }
    }
    for (const chunk of doc.chunks) visit(chunk.ops);
    let group = 1;
    while (ids.has(group)) group++;
    const placement = ["M3_PLACE", group, draw[1], 0, 0, 0, 0, 0, 96, 256, 0, 0];
    target.list.splice(target.index, 0, placement);
    draw[1] = group;
    // Keep the projection selected when its private placement is inserted.
    return targetId(target, target.index + 1);
  }
  throw Error("Unknown projection edit.");
}
