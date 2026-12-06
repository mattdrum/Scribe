import { readFileSync } from "node:fs";
import * as pages from "../../../web/dist/pkg/scribe_preview.js";
import { checkInputSize } from "../../../app/web/receive-input.mjs";

pages.initSync({
  module: readFileSync(
    new URL("../../../web/dist/pkg/scribe_preview_bg.wasm", import.meta.url),
  ),
});
const { instance } = await WebAssembly.instantiate(
  readFileSync(new URL("../../../app/web/scribe_core.wasm", import.meta.url)),
);
const app = instance.exports;
const text = new TextDecoder();
function invoke(fn, bytes) {
  checkInputSize(bytes.length, app.scribe_input_max());
  const ptr = app.scribe_in(bytes.length);
  if (!ptr && bytes.length) throw Error("Input allocation failed.");
  new Uint8Array(app.memory.buffer).set(bytes, ptr);
  const out = fn(bytes.length);
  const len = new DataView(app.memory.buffer).getUint32(out, true);
  return new Uint8Array(app.memory.buffer, out + 4, len).slice();
}
function appInput(bytes) {
  checkInputSize(bytes.length, app.scribe_input_max());
  const ptr = app.scribe_in(bytes.length);
  new Uint8Array(app.memory.buffer).set(bytes, ptr);
  return bytes.length;
}
const account = (bytes) => JSON.parse(pages.inspect(bytes));
export const codecs = {
  Pages: {
    decode: (bytes) => JSON.parse(pages.decode_json(bytes)),
    encode: (doc) => pages.encode(JSON.stringify(doc)),
    account,
    complete: (bytes) => pages.edit_admitted(bytes),
    patch: (raw, chunk) => pages.edit_frame(raw, JSON.stringify(chunk)),
  },
  App: {
    decode: (bytes) => JSON.parse(text.decode(invoke(app.scribe_doc, bytes))),
    encode(doc) {
      const bytes = invoke(
        app.scribe_encode,
        new TextEncoder().encode(JSON.stringify(doc)),
      );
      if (text.decode(bytes.subarray(0, 4)) === "ERR:")
        throw Error(text.decode(bytes));
      return bytes;
    },
    account(bytes) {
      const rows = JSON.parse(
        text.decode(invoke(app.scribe_frame_table, bytes)),
      );
      return {
        header_bytes:
          bytes.length - rows.reduce((sum, [, len]) => sum + len, 0),
        chunks: rows.map(([type, bytes]) => ({ type, bytes })),
      };
    },
    complete: (bytes) => Boolean(app.scribe_edit_admitted(appInput(bytes))),
    patch(raw, chunk) {
      const payload = Buffer.concat([raw, Buffer.from(JSON.stringify(chunk))]);
      const bytes = invoke(
        (n) => app.scribe_edit_frame(n, raw.length),
        payload,
      );
      if (text.decode(bytes.subarray(0, 4)) === "ERR:")
        throw Error(text.decode(bytes));
      return bytes;
    },
  },
};
export { pages };
