// Exercise the shipping browser ABI. Only compact observations cross back to pytest.
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
const {instance: {exports: wasm}} = await WebAssembly.instantiate(readFileSync(process.argv[2]));
const cases = JSON.parse(readFileSync(0, "utf8"));
const results = [];
for (const [op, hex] of cases) {
  const bytes = Buffer.from(hex, "hex");
  const p = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, p, bytes.length).set(bytes);
  if (op === "admit") {
    results.push(Boolean(wasm.scribe_edit_admitted(bytes.length)));
    continue;
  }
  const out = (op === "view" || op === "recovery") ? wasm.scribe_view(bytes.length, 0, 0)
    : op === "dim" ? wasm.scribe_dim_move(bytes.length, 1, 1) : wasm.scribe_doc(bytes.length);
  const size = new DataView(wasm.memory.buffer).getUint32(out, true);
  const raw = Buffer.from(wasm.memory.buffer, out + 4, size);
  if (op === "dim") results.push(raw.toString("hex"));
  else if (op === "recovery") results.push(JSON.parse(raw).card_recovery);
  else if (op === "view") {
    const {svg, notices} = JSON.parse(raw);
    results.push([createHash("sha256").update(svg).digest("hex"), notices]);
  } else results.push(JSON.parse(raw));
}
process.stdout.write(JSON.stringify(results));
