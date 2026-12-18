// Shared host ingress checks before allocation/copy into the receiver.
export const MAX_INPUT_BYTES = 4194304; // Matches scribe_core and the desktop shell.
export const FILE_MAGIC = Uint8Array.of(137, 83, 67, 82, 66, 13, 10, 26);
export const hasFileMagic = bytes => FILE_MAGIC.every((byte, i) => bytes[i] === byte);
export const MAX_REASSEMBLY_PARTS = 4096;
export const INPUT_TOO_LARGE = "Input exceeds the SCRIBE receive limit.";

// A trap (including an allocator abort) may leave Rust state half updated.
// Stop all subsequent top-level calls into this instance, even cached ones.
// Ordinary decode errors remain recoverable on the same instance.
export function guardRenderer(exports) {
  const api = { ...exports };
  let stopped;
  function run(operation, args) {
    if (stopped) throw stopped;
    try {
      return operation(...args);
    } catch (error) {
      if (!(error instanceof WebAssembly.RuntimeError)) throw error;
      stopped = new Error("Renderer stopped. Reload Scribe to try again.", { cause: error });
      throw stopped;
    }
  }
  // Keep constructors (e.g. GifWriter) and the memory export usable as such.
  const traps = {
    apply: (...args) => run(Reflect.apply, args),
    construct: (...args) => run(Reflect.construct, args),
  };
  for (const [key, value] of Object.entries(api)) {
    if (typeof value === "function") api[key] = new Proxy(value, traps);
  }
  return Object.freeze(api);
}

export function isEmptyCard(doc, admitted) {
  return !doc || doc.reject || doc.version === undefined ||
    (!doc.canvas && !doc.msg && !doc.chunks?.length && !admitted());
}

export function emptyCardView() {
  const width = 800, height = 500;
  return {
    width, height, notices: [],
    svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><rect width="100%" height="100%" fill="#fff"/></svg>`,
  };
}

export function checkInputSize(size, limit = MAX_INPUT_BYTES) {
  if (!Number.isSafeInteger(limit) || limit < 0 || !Number.isSafeInteger(size) || size < 0 || size > limit) {
    throw new Error(INPUT_TOO_LARGE);
  }
}

// A stricter transport-specific limit may be layered on top of this ceiling.
export function checkPartCount(count, max = MAX_REASSEMBLY_PARTS) {
  if (!Number.isSafeInteger(max) || max < 1 || !Number.isSafeInteger(count) ||
      count < 1 || count > Math.min(max, MAX_REASSEMBLY_PARTS)) {
    throw new Error("Invalid receive part count.");
  }
}

export function checkPartIndex(index, count, max = MAX_REASSEMBLY_PARTS) {
  checkPartCount(count, max);
  if (!Number.isSafeInteger(index) || index < 0 || index >= count) {
    throw new Error("Invalid receive part index.");
  }
}

export function addBoundedBytes(used, bytes, limit = MAX_INPUT_BYTES) {
  checkInputSize(used, limit);
  checkInputSize(bytes, limit - used);
  return used + bytes;
}

// Count UTF-8 bytes without allocating a second string or encoding buffer.
export function checkUtf8Size(text, limit = MAX_INPUT_BYTES) {
  if (typeof text !== "string") throw new Error("Expected a text input string.");
  checkInputSize(text.length, limit);
  let bytes = 0;
  for (const char of text) {
    const point = char.codePointAt(0);
    bytes += point <= 0x7f ? 1 : point <= 0x7ff ? 2 : point <= 0xffff ? 3 : 4;
    checkInputSize(bytes, limit);
  }
  return bytes;
}

export async function readFileBytes(file, limit = MAX_INPUT_BYTES) {
  checkInputSize(file.size, limit);
  const bytes = new Uint8Array(await file.arrayBuffer());
  checkInputSize(bytes.byteLength, limit);
  return bytes;
}

export function checkBase64Size(text, limit = MAX_INPUT_BYTES) {
  if (typeof text !== "string") throw new Error("Expected a base64 input string.");
  // Reject before trim/atob can allocate another copy of an oversized paste.
  const maxEncoded = Math.ceil(limit / 3) * 4;
  checkInputSize(text.length, maxEncoded + 4096); // Allow bounded line wrapping.
  let count = 0, padding = 0;
  for (const c of text) {
    if (" \t\n\f\r".includes(c)) continue; // atob's ASCII whitespace.
    count++;
    if (c === "=") padding++;
  }
  checkInputSize(count, maxEncoded);
  checkInputSize(Math.floor(count * 3 / 4) - padding, limit);
}

export function readBase64Bytes(text, limit = MAX_INPUT_BYTES) {
  checkBase64Size(text, limit);
  return Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
}

export async function readResponseBytes(response, limit = MAX_INPUT_BYTES) {
  if (!response.ok) throw new Error("HTTP " + response.status);
  const length = response.headers.get("Content-Length");
  if (length !== null) {
    try {
      checkInputSize(Number(length), limit);
    } catch (err) {
      if (response.body) void response.body.cancel().catch(() => {});
      throw err;
    }
  }
  if (!response.body) throw new Error("Could not read a bounded response stream.");
  const reader = response.body.getReader();
  let buffer = new Uint8Array(0), used = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) return buffer.subarray(0, used);
      const next = addBoundedBytes(used, value.byteLength, limit);
      if (next > buffer.byteLength) {
        const larger = new Uint8Array(Math.min(limit, Math.max(next, buffer.byteLength * 2, 4096)));
        larger.set(buffer.subarray(0, used));
        buffer = larger;
      }
      buffer.set(value, used);
      used = next;
    }
  } catch (err) {
    void reader.cancel().catch(() => {});
    throw err;
  } finally {
    reader.releaseLock();
  }
}

export async function fetchBytes(url, limit = MAX_INPUT_BYTES, signal) {
  return readResponseBytes(await fetch(url, { cache: "no-cache", signal }), limit);
}

export async function fetchJson(url) {
  return JSON.parse(new TextDecoder().decode(await fetchBytes(url)));
}

// Account for the framing prefix before building an application-owned copy.
export function prefixInputBytes(prefix, payload, limit = MAX_INPUT_BYTES) {
  checkInputSize(prefix.length, limit);
  checkInputSize(payload.length, limit - prefix.length);
  const bytes = new Uint8Array(prefix.length + payload.length);
  bytes.set(prefix);
  bytes.set(payload, prefix.length);
  return bytes;
}

// The offline catalog is a bundle of independent files, not one SCRIBE document.
// Use the normal 4 MiB ceiling for each file and an independent 8 MiB bundle cap.
export const MAX_CATALOG_CACHE_BYTES = 2 * MAX_INPUT_BYTES;
const MAX_CATALOG_ENTRIES = 1024;

export function checkExampleCatalog(catalog) {
  if (!Array.isArray(catalog) || catalog.length > MAX_CATALOG_ENTRIES) {
    throw new Error("Invalid example catalog.");
  }
  return catalog;
}

export async function cacheExampleCatalog(cache, scope, {
  fetcher = fetch, fileLimit = MAX_INPUT_BYTES, totalLimit = MAX_CATALOG_CACHE_BYTES,
} = {}) {
  checkInputSize(fileLimit);
  checkInputSize(totalLimit, MAX_CATALOG_CACHE_BYTES);
  const root = new URL("./examples/", scope);
  let used = 0;
  async function read(url) {
    const response = await fetcher(url.href, { redirect: "error", cache: "reload" });
    if (response.status !== 200) {
      if (response.body) void response.body.cancel().catch(() => {});
      throw new Error("HTTP " + response.status);
    }
    const bytes = await readResponseBytes(response, Math.min(fileLimit, totalLimit - used));
    used = addBoundedBytes(used, bytes.byteLength, totalLimit);
    return [bytes, response.headers.get("Content-Type")];
  }
  async function put(url, bytes, type) {
    // Do not retain stale Content-Encoding/Length after Fetch decoded the body.
    await cache.put(url.href, new Response(bytes, {
      headers: type ? { "Content-Type": type } : undefined,
    }));
  }

  const catalogUrl = new URL("catalog.json", root);
  const [catalogBytes, catalogType] = await read(catalogUrl);
  const catalog = checkExampleCatalog(JSON.parse(new TextDecoder().decode(catalogBytes)));
  const urls = new Set();
  for (const item of catalog) {
    for (const key of ["file", "template", "thumb"]) {
      const path = item?.[key];
      if (key !== "file" && path == null) continue;
      if (typeof path !== "string" || path.length > 512 ||
          path.split("/").some(part => !/^[A-Za-z0-9_.-]+$/.test(part) || part === "." || part === "..")) {
        throw new Error("Invalid example catalog path.");
      }
      const url = new URL(path, root);
      if (url.href !== catalogUrl.href) urls.add(url.href);
    }
  }
  const count = urls.size + 1; // Includes the catalog itself.
  checkPartCount(count);
  // Stage only one body at a time, and admit it before creating a cache response.
  // A failed install discards this version's cache; the previous worker stays active.
  await put(catalogUrl, catalogBytes, catalogType);
  let index = 1;
  for (const href of urls) {
    checkPartIndex(index++, count);
    const url = new URL(href);
    await put(url, ...await read(url));
  }
}

export function boundedCaptureSize(width, height) {
  if (!Number.isSafeInteger(width) || width <= 0 ||
      !Number.isSafeInteger(height) || height <= 0) return null;
  // Limit canvas/device-pixel copies before jsQR sees the data.
  const scale = Math.min(1, 1280 / Math.max(width, height));
  return [Math.max(1, Math.floor(width * scale)), Math.max(1, Math.floor(height * scale))];
}

// Both viewers read jsQR's raw bytes, including non-UTF-8 file content.
export async function scanQrCamera(video, signal, accept = () => true) {
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 960 } },
  });
  let timer;
  try {
    if (signal.aborted) return null;
    video.srcObject = stream;
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    return await new Promise((resolve, reject) => {
      signal.addEventListener("abort", () => resolve(null), { once: true });
      timer = setInterval(() => {
        try {
          if (video.readyState < 2) return;
          const size = boundedCaptureSize(video.videoWidth, video.videoHeight);
          if (!size) return;
          const [width, height] = size;
          if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width;
            canvas.height = height;
          }
          ctx.drawImage(video, 0, 0, width, height);
          const image = ctx.getImageData(0, 0, width, height);
          const bytes = window.jsQR(image.data, width, height)?.binaryData;
          if (bytes?.length && accept(bytes)) resolve(Uint8Array.from(bytes));
        } catch (error) { reject(error); }
      }, 250);
    });
  } finally {
    clearInterval(timer);
    stream.getTracks().forEach(track => track.stop());
    if (video.srcObject === stream) video.srcObject = null;
  }
}
