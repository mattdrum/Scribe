// Shared host ingress checks before allocation/copy into the receiver.
export const MAX_INPUT_BYTES = 4194304; // Matches scribe_core and the desktop shell.
export const INPUT_TOO_LARGE = "Input exceeds the SCRIBE receive limit.";

export function checkInputSize(size, limit = MAX_INPUT_BYTES) {
  if (!Number.isSafeInteger(limit) || limit < 0 || !Number.isSafeInteger(size) || size < 0 || size > limit) {
    throw new Error(INPUT_TOO_LARGE);
  }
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
      const next = used + value.byteLength;
      checkInputSize(next, limit);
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

export async function fetchBytes(url, limit = MAX_INPUT_BYTES) {
  return readResponseBytes(await fetch(url), limit);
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

export function boundedCaptureSize(width, height) {
  if (!Number.isSafeInteger(width) || width <= 0 ||
      !Number.isSafeInteger(height) || height <= 0) return null;
  // Limit canvas/device-pixel copies before jsQR sees the data.
  const scale = Math.min(1, 1280 / Math.max(width, height));
  return [Math.max(1, Math.floor(width * scale)), Math.max(1, Math.floor(height * scale))];
}
