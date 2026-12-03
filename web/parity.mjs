// Pixel parity against the native dump_rgba output.
//   node parity.mjs <out.rgba> <in.sbrd> [out.svg]
//   node parity.mjs cmp <native.rgba> <wasm.rgba> [label]

import { readFileSync, writeFileSync } from "node:fs";

function fail(msg) {
  console.error(msg);
  process.exit(1);
}

if (process.argv[2] === "cmp") {
  const a = readFileSync(process.argv[3]);
  const b = readFileSync(process.argv[4]);
  const label = process.argv[5] || "";
  if (a.length < 8 || a.length !== b.length) fail(`${label} length ${a.length} vs ${b.length}`);
  const width = a.readUInt32LE(0);
  const height = a.readUInt32LE(4);
  const bw = b.readUInt32LE(0);
  const bh = b.readUInt32LE(4);
  if (width !== bw || height !== bh) fail(`${label} size ${width}x${height} vs ${bw}x${bh}`);
  let diffs = 0;
  let sum = 0;
  let max = 0;
  for (let i = 8; i < a.length; i++) {
    const d = Math.abs(a[i] - b[i]);
    if (d) {
      diffs++;
      sum += d;
      if (d > max) max = d;
    }
  }
  const pixels = width * height;
  if (diffs === 0) {
    console.log(`identical ${label} ${width}x${height} ${pixels} px`);
    process.exit(0);
  }
  const mae = sum / (pixels * 4);
  console.log(`differ ${label}: ${diffs} bytes, max ${max}, mae ${mae.toFixed(4)}`);
  process.exit(1);
}

const outPath = process.argv[2];
const inPath = process.argv[3];
const svgPath = process.argv[4];
if (!outPath || !inPath) fail("usage: node parity.mjs <out.rgba> <in.sbrd> [out.svg]");

const mod = await import(new URL("./dist/pkg/scribe_preview.js", import.meta.url).href);
mod.initSync({ module: readFileSync(new URL("./dist/pkg/scribe_preview_bg.wasm", import.meta.url)) });
const bytes = readFileSync(inPath);
const frame = mod.render_full(bytes);
const header = Buffer.alloc(8);
header.writeUInt32LE(frame.width, 0);
header.writeUInt32LE(frame.height, 4);
writeFileSync(outPath, Buffer.concat([header, Buffer.from(frame.rgba)]));
if (svgPath) writeFileSync(svgPath, mod.svg(bytes));
console.log(`wasm ${inPath} ${frame.width}x${frame.height}`);
