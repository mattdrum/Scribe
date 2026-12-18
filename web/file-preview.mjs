// The first pass over a local drawing runs in a disposable worker. The
// document, accounting and interactive view share one UTF-8 transfer budget.
import { checkInputSize, checkUtf8Size, isEmptyCard } from "./receive-input.mjs";

export const PREVIEW_BYTES = 64 * 1024 * 1024;
export const PREVIEW_MS = 30_000;
const tooLarge = "The drawing preview exceeds the 64 MiB transfer limit.";
const invalid = "The drawing preview returned an invalid response.";
export class PreviewLimitError extends Error {}
const failed = "Could not prepare the drawing preview. Try opening the file again.";

// Use the same first-page camera as clearView(). A document rejection is a
// string from wasm-bindgen. A trap or worker failure must not open a blank card.
export function preparePreview(core, bytes) {
  checkInputSize(bytes.byteLength);
  let remaining = PREVIEW_BYTES;
  function pack(text) {
    if (typeof text !== "string") throw new Error(invalid);
    try {
      remaining -= checkUtf8Size(text, remaining);
    } catch {
      throw new PreviewLimitError(tooLarge);
    }
    return new TextEncoder().encode(text).buffer;
  }
  let text;
  try {
    text = core.decode_json(bytes);
  } catch (error) {
    if (typeof error !== "string") throw error;
    text = JSON.stringify({ reject: error, chunks: [] });
  }
  const doc = pack(text);
  const admitted = core.edit_admitted(bytes);
  if (isEmptyCard(JSON.parse(text), () => admitted)) return { doc, admitted };
  const view = pack(core.receiver_view(bytes, 0, 0, 0, 0, 0, false));
  const account = pack(core.inspect(bytes));
  return { doc, admitted, view, account };
}

export function readPreview(data) {
  if (data?.error === "limit") throw new PreviewLimitError(tooLarge);
  if (data?.error === "failed") throw new Error(failed);
  if (typeof data?.admitted !== "boolean") throw new Error(invalid);
  const { doc, admitted, view, account } = data;
  const empty = view === undefined && account === undefined;
  let remaining = PREVIEW_BYTES;
  for (const buffer of empty ? [doc] : [doc, view, account]) {
    if (!(buffer instanceof ArrayBuffer)) throw new Error(invalid);
    if (buffer.byteLength > remaining) throw new PreviewLimitError(tooLarge);
    remaining -= buffer.byteLength;
  }
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const parse = buffer => JSON.parse(decoder.decode(buffer));
  const decoded = parse(doc);
  if (!decoded || typeof decoded !== "object" || Array.isArray(decoded) ||
      empty !== Boolean(isEmptyCard(decoded, () => admitted))) throw new Error(invalid);
  if (empty) return { doc: decoded, admitted };
  const info = parse(view), inspection = parse(account);
  if (typeof info?.svg !== "string" || !Array.isArray(inspection?.chunks)) throw new Error(invalid);
  return { doc: decoded, admitted, view: info, account: inspection };
}

export async function previewFile(bytes, signal, module) {
  checkInputSize(bytes.byteLength);
  signal.throwIfAborted();
  // Transfer a tight copy. The editor retains the original bytes for saving
  // and signature checks. Never transfer the backing store of a subarray.
  const input = Uint8Array.from(bytes);
  const worker = new Worker(new URL("./file-preview-worker.mjs", import.meta.url), { type: "module" });
  let timer, abort, result;
  try {
    result = await new Promise((resolve, reject) => {
      abort = () => reject(signal.reason);
      signal.addEventListener("abort", abort, { once: true });
      const deadline = performance.now() + PREVIEW_MS;
      const timeout = () => reject(new Error("Drawing preview timed out. Try a smaller file."));
      timer = setTimeout(timeout, PREVIEW_MS);
      worker.onmessage = event => performance.now() >= deadline ? timeout() : resolve(event.data);
      worker.onerror = worker.onmessageerror = () => reject(new Error(failed));
      try {
        worker.postMessage({ input, module }, [input.buffer]);
      } catch (error) {
        // Some WebViews cannot clone a compiled module. Load the bundled
        // module in the same worker, under the original deadline.
        if (!module || error.name !== "DataCloneError") throw error;
        worker.postMessage({ input }, [input.buffer]);
      }
    });
  } finally {
    clearTimeout(timer);
    signal.removeEventListener("abort", abort);
    worker.terminate();
  }
  return readPreview(result);
}
