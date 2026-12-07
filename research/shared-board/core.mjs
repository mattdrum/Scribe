// Standalone adapter to the packaged core and the shared editor transaction.
import { DocumentSession } from "./document-session.mjs";
import { checkInputSize } from "./receive-input.mjs";

const decodeText = new TextDecoder();
const encodeText = new TextEncoder();
export const unhex = (s) =>
  Uint8Array.from(s.match(/../g) || [], (b) => parseInt(b, 16));

export async function openEngine() {
  const { instance } = await WebAssembly.instantiateStreaming(
    fetch("./scribe_core.wasm"),
    {},
  );
  const core = instance.exports;
  function input(bytes) {
    checkInputSize(bytes.length);
    const p = core.scribe_in(bytes.length);
    new Uint8Array(core.memory.buffer).set(bytes, p);
    return bytes.length;
  }
  function take(p) {
    const n = new DataView(core.memory.buffer).getUint32(p, true);
    const out = new Uint8Array(core.memory.buffer, p + 4, n).slice();
    if (decodeText.decode(out.subarray(0, 4)) === "ERR:")
      throw Error(decodeText.decode(out));
    return out;
  }
  const json = (p) => JSON.parse(decodeText.decode(take(p)));
  const encode = (doc) =>
    take(core.scribe_encode(input(encodeText.encode(JSON.stringify(doc)))));
  const codec = {
    decode: (b) => json(core.scribe_doc(input(b))),
    encode,
    complete: (b) => !!json(core.scribe_refs(input(b), 1)).digest,
    account(b) {
      const rows = json(core.scribe_frame_table(input(b)));
      return {
        header_bytes: b.length - rows.reduce((n, r) => n + r[1], 0),
        chunks: rows.map(([type, bytes]) => ({ type, bytes })),
      };
    },
    patch(raw, chunk) {
      const payload = encodeText.encode(JSON.stringify(chunk));
      const bytes = new Uint8Array(raw.length + payload.length);
      bytes.set(raw);
      bytes.set(payload, raw.length);
      return take(core.scribe_edit_frame(input(bytes), raw.length));
    },
  };
  return {
    session: (bytes) => new DocumentSession(codec, bytes),
    admit(row) {
      const bytes = unhex(row.hex);
      const refs = json(core.scribe_refs(input(bytes), 1));
      if (
        refs.digest?.slice(0, 16) !== row.id ||
        refs.entries.length !== row.refs.length ||
        refs.entries.some(
          (e, i) =>
            e.relation !== row.refs[i].rel || e.target !== row.refs[i].id,
        )
      )
        throw Error(
          "Receipt identity or references disagree with the shared reader",
        );
      const session = new DocumentSession(codec, bytes);
      return { ...row, bytes: session.original(), doc: session.model };
    },
    svg(doc) {
      core.scribe_extra(0);
      return json(core.scribe_app_view(input(encode(doc)), 0, 0)).svg;
    },
  };
}
