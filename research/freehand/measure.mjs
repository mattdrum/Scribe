import { readFileSync, writeFileSync } from "node:fs";
import { benchmark } from "../../app/web/freehand/bench.mjs";
const {
  instance: { exports: w },
} = await WebAssembly.instantiate(
  readFileSync(new URL("../../app/web/scribe_core.wasm", import.meta.url)),
);
export function encode(doc) {
  const b = new TextEncoder().encode(JSON.stringify(doc)),
    p = w.scribe_in(b.length);
  new Uint8Array(w.memory.buffer).set(b, p);
  const out = w.scribe_encode(b.length),
    size = new DataView(w.memory.buffer).getUint32(out, true);
  const bytes = new Uint8Array(w.memory.buffer, out + 4, size).slice();
  if (new TextDecoder().decode(bytes.subarray(0, 4)) === "ERR:")
    throw Error(new TextDecoder().decode(bytes));
  return bytes;
}
if (process.argv[2]) {
  const human = JSON.parse(
    readFileSync(
      new URL(
        "../../app/web/freehand/gesture-evaluation.json",
        import.meta.url,
      ),
    ),
  );
  const report = await benchmark(encode, human);
  report.agent =
    "Node " +
    process.version +
    " / " +
    process.platform +
    " " +
    process.arch +
    " / packaged SCRIBE WASM";
  writeFileSync(process.argv[2], JSON.stringify(report, null, 2) + "\n");
  console.log(
    report.strokes.map((r) => [r.name, r.method, r.fittedBytes, r.snapped]),
  );
}
