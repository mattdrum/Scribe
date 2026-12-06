import assert from "node:assert/strict";
import { corpus } from "./corpus.mjs";
import { codecs } from "./codecs.mjs";
import { DocumentSession } from "./document-session.mjs";

const totals = {};
for (const [host, codec] of Object.entries(codecs)) {
  const count = {
    receipts: 0,
    models: 0,
    opaque: 0,
    byteIdentical: 0,
    plainCodecIdentical: 0,
    plainCodecDifferent: 0,
    plainCodecRejected: 0,
  };
  for (const { path, bytes } of corpus()) {
    const forbidden=()=>assert.fail(host+" plain authoring path called on an untouched receipt: "+path);
    const session = new DocumentSession({...codec, encode:forbidden, patch:forbidden}, bytes);
    const model = session.model;
    if (model.reject || model.version === undefined) count.opaque++;
    else count.models++;
    count.receipts++;
    assert.deepEqual(Buffer.from(session.encode()), Buffer.from(bytes), host + " " + path);
    count.byteIdentical++;
    try {
      if (Buffer.from(codec.encode(model)).equals(bytes)) count.plainCodecIdentical++;
      else count.plainCodecDifferent++;
    } catch {
      count.plainCodecRejected++;
    }
  }
  totals[host] = count;
}
console.log(JSON.stringify(totals, null, 2));
