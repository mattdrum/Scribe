import assert from "node:assert/strict";
import test from "node:test";
import { crc32, deflateRawSync } from "node:zlib";
import { readCardBundle, writeCardBundle } from "./card-bundle.mjs";

const card = Buffer.from("card data");
const meta = { shared_by: "W1AW", DESC: "Field card" };
const thumb = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRysAAAAASUVORK5CYII=", "base64");
const members = [["card.sbrd", card], ["meta.json", Buffer.from(JSON.stringify(meta))], ["thumb.png", thumb]];
const limit = 4 * 1024 * 1024;

// Independent ZIP fixture using raw deflate and trailing data descriptors.
function deflated(entries, declaredSize = (_, data) => data.length) {
  const files = [], directory = [];
  let offset = 0;
  for (const [name, data] of entries) {
    const packed = deflateRawSync(data);
    const crc = crc32(data);
    const label = Buffer.from(name);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(8, 6);
    local.writeUInt16LE(8, 8);
    local.writeUInt16LE(label.length, 26);
    const descriptor = Buffer.alloc(16);
    descriptor.writeUInt32LE(0x08074b50);
    descriptor.writeUInt32LE(crc, 4);
    descriptor.writeUInt32LE(packed.length, 8);
    descriptor.writeUInt32LE(declaredSize(name, data), 12);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50);
    local.copy(entry, 6, 4, 14);
    entry.writeUInt32LE(crc, 16);
    entry.writeUInt32LE(packed.length, 20);
    entry.writeUInt32LE(declaredSize(name, data), 24);
    entry.writeUInt16LE(label.length, 28);
    entry.writeUInt32LE(offset, 42);
    files.push(local, label, packed, descriptor);
    directory.push(entry, label);
    offset += local.length + label.length + packed.length + descriptor.length;
  }
  const list = Buffer.concat(directory);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50);
  end.writeUInt16LE(entries.length, 8);
  end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(list.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...files, list, end]);
}

async function assertContents(zip) {
  const result = await readCardBundle(zip);
  assert.deepEqual(Buffer.from(result.card), card);
  assert.deepEqual(result.meta, meta);
  assert.deepEqual(Buffer.from(result.thumb), thumb);
}

test("writes and reads a stored ZIP with separate attribution", async () => {
  const zip = writeCardBundle({ card, meta, thumb });
  assert.equal(Buffer.from(zip).readUInt16LE(8), 0);
  await assertContents(zip);
  const largest = new Uint8Array(limit);
  assert.equal((await readCardBundle(writeCardBundle({ card: largest, meta, thumb }))).card.length, limit);
});

test("reads deflate ZIPs with data descriptors and up to eight members", async () => {
  const extra = Array.from({ length: 5 }, (_, i) => [`extra${i}`, Buffer.from("extra")]);
  await assertContents(deflated([...members, ...extra]));
  await assert.rejects(readCardBundle(deflated([...members, ...extra, ["ninth", card]])), /Invalid SCRIBE bundle/);
});

test("bounds advertised and actual inflation and refuses oversized writes", async () => {
  const large = [["card.sbrd", Buffer.alloc(limit + 1)], ...members.slice(1)];
  await assert.rejects(readCardBundle(deflated(large)), /receive limit/);
  await assert.rejects(readCardBundle(deflated(large, (name, data) => Math.min(data.length, limit))), /receive limit/);
  assert.throws(() => writeCardBundle({ card: large[0][1], meta, thumb }), /receive limit/);
});

test("rejects corruption, duplicate names and missing members", async () => {
  const zip = writeCardBundle({ card, meta, thumb });
  zip[30 + "card.sbrd".length] ^= 1;
  await assert.rejects(readCardBundle(zip), /Invalid SCRIBE bundle/);
  await assert.rejects(readCardBundle(zip.subarray(0, -1)), /Invalid SCRIBE bundle/);
  await assert.rejects(readCardBundle(deflated([...members, members[0]])), /Invalid SCRIBE bundle/);
  await assert.rejects(readCardBundle(deflated([...members.slice(0, 2), ["other.png", thumb]])), /Invalid SCRIBE bundle/);
});
