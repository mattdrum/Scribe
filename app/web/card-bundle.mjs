import { checkInputSize, readResponseBytes } from "./receive-input.mjs";

const maxMembers = 8;
// Allow classic ZIP names, extra fields and comments in addition to member data.
export const MAX_BUNDLE_BYTES = 35 * 1024 * 1024;
const local = 0x04034b50, central = 0x02014b50, end = 0x06054b50;
const encoder = new TextEncoder();
const decoder = new TextDecoder("utf-8", { fatal: true });
const required = ["card.sbrd", "meta.json", "thumb.png"];
const pngMagic = Uint8Array.of(137, 80, 78, 71, 13, 10, 26, 10);
const viewOf = bytes => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
const invalid = () => new Error("Invalid SCRIBE bundle.");
const isPng = bytes => pngMagic.every((byte, index) => bytes[index] === byte);
export const isBundleName = name => /\.scribe-bundle$/i.test(name);

const crcTable = Uint32Array.from({ length: 256 }, (_, value) => {
  for (let bit = 0; bit < 8; bit++) value = (value >>> 1) ^ (value & 1 ? 0xedb88320 : 0);
  return value;
});
function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) crc = (crc >>> 8) ^ crcTable[(crc ^ byte) & 255];
  return (crc ^ 0xffffffff) >>> 0;
}

export function writeCardBundle({ card, meta = {}, thumb }) {
  const members = [card, encoder.encode(JSON.stringify(meta)), thumb];
  for (const bytes of members) checkInputSize(bytes.length);
  if (!card.length || !isPng(thumb)) throw invalid();

  const names = required.map(name => encoder.encode(name));
  const namesLength = names.reduce((sum, name) => sum + name.length, 0);
  const directory = 30 * members.length + namesLength + members.reduce((sum, bytes) => sum + bytes.length, 0);
  const directorySize = 46 * members.length + namesLength;
  const zip = new Uint8Array(directory + directorySize + 22);
  const view = viewOf(zip);
  const u16 = (i, n) => view.setUint16(i, n, true);
  const u32 = (i, n) => view.setUint32(i, n, true);
  let at = 0, entry = directory;
  for (const [index, bytes] of members.entries()) {
    const name = names[index], crc = crc32(bytes);
    u32(at, local);
    u16(at + 4, 20);
    u16(at + 12, 33); // DOS date 1980-01-01
    u32(at + 14, crc);
    u32(at + 18, bytes.length);
    u32(at + 22, bytes.length);
    u16(at + 26, name.length);
    zip.set(name, at + 30);
    zip.set(bytes, at + 30 + name.length);

    u32(entry, central);
    u16(entry + 4, 20);
    zip.set(zip.subarray(at + 4, at + 28), entry + 6);
    u32(entry + 42, at);
    zip.set(name, entry + 46);
    at += 30 + name.length + bytes.length;
    entry += 46 + name.length;
  }
  u32(entry, end);
  u16(entry + 8, members.length);
  u16(entry + 10, members.length);
  u32(entry + 12, directorySize);
  u32(entry + 16, directory);
  return zip;
}

export async function readCardBundle(zip) {
  checkInputSize(zip.length, MAX_BUNDLE_BYTES);
  const view = viewOf(zip);
  const u16 = i => view.getUint16(i, true);
  const u32 = i => view.getUint32(i, true);
  if (zip.length < 22 || u32(0) !== local) throw invalid();
  let tail = zip.length - 22;
  const first = Math.max(0, tail - 65535);
  while (tail >= first && (u32(tail) !== end || tail + 22 + u16(tail + 20) !== zip.length)) tail--;
  if (tail < first) throw invalid();
  const count = u16(tail + 10), directory = u32(tail + 16);
  if (count < required.length || count > maxMembers || u32(tail + 4) || u16(tail + 8) !== count ||
      directory + u32(tail + 12) !== tail) throw invalid();

  const members = new Map();
  let entry = directory;
  for (let i = 0; i < count; i++) {
    if (entry + 46 > tail || u32(entry) !== central || u16(entry + 34)) throw invalid();
    const flags = u16(entry + 8), method = u16(entry + 10), crc = u32(entry + 16);
    const packed = u32(entry + 20), size = u32(entry + 24), nameSize = u16(entry + 28);
    const offset = u32(entry + 42), next = entry + 46 + nameSize + u16(entry + 30) + u16(entry + 32);
    checkInputSize(size);
    if (next > tail || !nameSize || flags & ~0x080e || ![0, 8].includes(method) ||
        (method === 0 && packed !== size) || offset + 30 > directory || u32(offset) !== local ||
        u16(offset + 6) !== flags || u16(offset + 8) !== method || u16(offset + 26) !== nameSize) throw invalid();
    if (!(flags & 8) && (u32(offset + 14) !== crc || u32(offset + 18) !== packed || u32(offset + 22) !== size)) throw invalid();

    const start = offset + 30 + nameSize + u16(offset + 28), finish = start + packed;
    if (finish > directory || [...members.values()].some(member => offset < member.finish && member.offset < finish)) throw invalid();
    const nameBytes = zip.subarray(entry + 46, entry + 46 + nameSize);
    if (!nameBytes.every((byte, index) => byte === zip[offset + 30 + index])) throw invalid();
    const name = decoder.decode(nameBytes);
    if (members.has(name)) throw invalid();
    members.set(name, { method, size, crc, offset, start, finish });
    entry = next;
  }
  if (entry !== tail || !required.every(name => members.has(name))) throw invalid();

  for (const member of members.values()) {
    const { method, size, crc, start, finish } = member;
    let bytes = zip.subarray(start, finish);
    if (method === 8) {
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
      bytes = await readResponseBytes(new Response(stream), size);
    }
    if (bytes.length !== size || crc32(bytes) !== crc) throw invalid();
    member.bytes = bytes;
  }
  const card = members.get("card.sbrd").bytes, thumb = members.get("thumb.png").bytes;
  const meta = JSON.parse(decoder.decode(members.get("meta.json").bytes));
  if (!card.length || !isPng(thumb) || !meta || typeof meta !== "object" || Array.isArray(meta)) throw invalid();
  return { card, meta, thumb };
}
