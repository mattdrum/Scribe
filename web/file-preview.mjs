// A disposable worker prepares the first view of an incoming drawing.
// All transferred buffers share one budget, including any bundle design.
import { checkInputSize, checkUtf8Size, isEmptyCard } from "./receive-input.mjs";
import { MAX_BUNDLE_BYTES } from "./card-bundle.mjs";

export const PREVIEW_BYTES = 64 * 1024 * 1024;
export const PREVIEW_MS = 30_000;
const tooLarge = "The drawing preview exceeds the 64 MiB transfer limit.";
const invalid = "The drawing preview returned an invalid response.";
export class PreviewLimitError extends Error {}
const failed = "Could not prepare the drawing preview. Try opening the file again.";

// Use the same first-page camera as clearView(). A document rejection is a
// string from wasm-bindgen. A trap or worker failure must not open a blank card.
export function preparePreview(core, bytes, bundleMeta) {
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
  // The host already has plain drawing bytes. For bundles it needs the
  // scrubbed card and selected metadata, never an archive or thumbnail.
  const result = {};
  if (bundleMeta !== undefined) {
    remaining -= bytes.byteLength;
    result.card = Uint8Array.from(bytes).buffer;
    result.meta = pack(JSON.stringify(bundleMeta));
    checkInputSize(result.meta.byteLength);
  }
  let text;
  try {
    text = core.decode_json(bytes);
  } catch (error) {
    if (typeof error !== "string") throw error;
    text = JSON.stringify({ reject: error, chunks: [] });
  }
  result.doc = pack(text);
  result.admitted = core.edit_admitted(bytes);
  if (!isEmptyCard(JSON.parse(text), () => result.admitted)) {
    result.view = pack(core.receiver_view(bytes, 0, 0, 0, 0, 0, false));
    result.account = pack(core.inspect(bytes));
  }
  return result;
}

export function readPreview(data, bundle = false) {
  if (data?.error === "limit") throw new PreviewLimitError(tooLarge);
  if (data?.error === "bundle") throw new Error("Invalid SCRIBE bundle.");
  if (data?.error === "failed") throw new Error(failed);
  if (typeof data?.admitted !== "boolean") throw new Error(invalid);
  const { doc, admitted, view, account, card, meta } = data;
  const empty = view === undefined && account === undefined;
  const buffers = empty ? [doc] : [doc, view, account];
  if (bundle) {
    if (!card?.byteLength || !meta?.byteLength) throw new Error(invalid);
    checkInputSize(card.byteLength);
    checkInputSize(meta.byteLength);
    buffers.push(card, meta);
  } else if (card !== undefined || meta !== undefined) {
    throw new Error(invalid);
  }
  let remaining = PREVIEW_BYTES;
  for (const buffer of buffers) {
    if (!(buffer instanceof ArrayBuffer)) throw new Error(invalid);
    if (buffer.byteLength > remaining) throw new PreviewLimitError(tooLarge);
    remaining -= buffer.byteLength;
  }
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const parse = buffer => JSON.parse(decoder.decode(buffer));
  const decoded = parse(doc);
  if (!decoded || typeof decoded !== "object" || Array.isArray(decoded) ||
      empty !== Boolean(isEmptyCard(decoded, () => admitted))) throw new Error(invalid);
  const result = { doc: decoded, admitted };
  if (bundle) {
    result.meta = parse(meta);
    if (typeof result.meta?.shared_by !== "string") throw new Error(invalid);
    result.card = new Uint8Array(card);
  }
  if (!empty) {
    result.view = parse(view);
    result.account = parse(account);
    if (typeof result.view?.svg !== "string" || !Array.isArray(result.account?.chunks)) throw new Error(invalid);
  }
  return result;
}

export async function previewFile(bytes, signal, module, bundle = false, trustedKeys = "{}") {
  checkInputSize(bytes.byteLength, bundle ? MAX_BUNDLE_BYTES : undefined);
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
        worker.postMessage({ input, module, bundle, trustedKeys }, [input.buffer]);
      } catch (error) {
        // Some WebViews cannot clone a compiled module. Load the bundled
        // module in the same worker, under the original deadline.
        if (!module || error.name !== "DataCloneError") throw error;
        worker.postMessage({ input, bundle, trustedKeys }, [input.buffer]);
      }
    });
  } finally {
    clearTimeout(timer);
    signal.removeEventListener("abort", abort);
    worker.terminate();
  }
  return readPreview(result, bundle);
}
