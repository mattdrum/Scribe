import assert from "node:assert/strict";
import { checkBase64Size, checkUtf8Size, readBase64Bytes, readFileBytes, readResponseBytes } from "../../app/web/receive-input.mjs";

const value = Uint8Array.of(1, 2, 3);
assert.deepEqual(readBase64Bytes("AQID", 3), value);
assert.deepEqual(readBase64Bytes("AQID\n", 3), value);
assert.throws(() => readBase64Bytes("AQID", 2), /receive limit/);
// FM adds the eight-byte SCRB file prefix after opening a bare stream.
assert.doesNotThrow(() => checkBase64Size("AQID", 11 - 8));
assert.throws(() => checkBase64Size("AQID", 10 - 8), /receive limit/);

assert.equal(checkUtf8Size("é🙂", 6), 6);
assert.throws(() => checkUtf8Size("é🙂", 5), /receive limit/);

let opened = false;
await assert.rejects(readFileBytes({ size: 4, arrayBuffer() { opened = true; } }, 3), /receive limit/);
assert.equal(opened, false);
assert.deepEqual(await readFileBytes(new Blob([value]), 3), value);

function response(parts, length) {
  let index = 0;
  return new Response(new ReadableStream({ pull(controller) {
    if (index === parts.length) controller.close();
    else controller.enqueue(parts[index++]);
  } }), { headers: length == null ? {} : { "Content-Length": length } });
}
assert.deepEqual(await readResponseBytes(response([value.subarray(0, 1), value.subarray(1)]), 3), value);
await assert.rejects(readResponseBytes(response([value, value.subarray(0, 1)]), 3), /receive limit/);
await assert.rejects(readResponseBytes(response([value], "4"), 3), /receive limit/);
console.log("Host ingress: file, base64, and streamed response size checks passed.");
