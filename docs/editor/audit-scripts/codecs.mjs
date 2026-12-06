import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { readFileSync } from "node:fs";
import * as pages from "../../../web/dist/pkg/scribe_preview.js";
import { checkInputSize } from "../../../app/web/receive-input.mjs";

pages.initSync({
  module: readFileSync(new URL("../../../web/dist/pkg/scribe_preview_bg.wasm", import.meta.url)),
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
const account = (bytes) => JSON.parse(pages.inspect(bytes));
const dictionary = fileURLToPath(new URL("../../../scribe/dict/scribe_std_4k.zdict", import.meta.url));
const shared = {
  account,
  complete(bytes) {
    return Boolean(JSON.parse(text.decode(invoke((n) => app.scribe_refs(n, 1), bytes))).id4);
  },
  inflatePayload(payload, chunk) {
    // This proof adapter is called only on admitted frames. The production core
    // already owns the dictionary, header decoding and these §21 expansion limits.
    const mode = chunk.cmode;
    if (
      payload[0] !== mode ||
      ![1, 2].includes(mode) ||
      (mode === 2 && (payload[1] !== 1 || chunk.dict_version !== 1))
    ) {
      throw Error("Unsupported compression header.");
    }
    const frame = payload.subarray(mode === 2 ? 2 : 1);
    const bound = Math.min(1 << 20, Math.max(64 << 10, 64 * frame.length));
    return execFileSync("zstd", ["-dcq", "-M1MB", ...(mode === 2 ? ["-D", dictionary] : [])], {
      input: frame,
      maxBuffer: bound,
    });
  },
};
export const codecs = {
  Pages: {
    decode: (bytes) => JSON.parse(pages.decode_json(bytes)),
    encode: (doc) => pages.encode(JSON.stringify(doc)),
    ...shared,
  },
  App: {
    decode: (bytes) => JSON.parse(text.decode(invoke(app.scribe_doc, bytes))),
    encode(doc) {
      const bytes = invoke(app.scribe_encode, new TextEncoder().encode(JSON.stringify(doc)));
      if (text.decode(bytes.subarray(0, 4)) === "ERR:") throw Error(text.decode(bytes));
      return bytes;
    },
    ...shared,
  },
};
export { pages };
