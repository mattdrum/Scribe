import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const cases = JSON.parse(readFileSync(new URL("./typed-form.json", import.meta.url), "utf8"));
const {instance: {exports: wasm}} = await WebAssembly.instantiate(readFileSync(process.argv[2]));

for (const row of cases) {
  const bytes = Buffer.from(row.file_hex, "hex");
  const input = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
  const output = wasm.scribe_view(bytes.length, 0, 0);
  const len = new DataView(wasm.memory.buffer).getUint32(output, true);
  const view = JSON.parse(Buffer.from(new Uint8Array(wasm.memory.buffer, output + 4, len)));
  const form = [...view.svg.matchAll(/class="scribe-form-text"[^>]*>(.*?)<\/title>/gs)].map(m => m[1]);
  const joined = form.join(" ");
  for (const expected of row.expected) assert.ok(joined.includes(expected), `${row.name}: missing ${expected}`);
  for (const absent of row.absent ?? []) assert.ok(!joined.includes(absent), `${row.name}: unexpected ${absent}`);
  if (row.width_notice) assert.ok(view.notices.some(n => n.includes(row.width_notice)), row.name);
  if (row.notice) {
    assert.deepEqual(form, []);
    assert.ok(view.notices.some(n => n.includes(row.notice)), row.name);
  }
  if (row.name === "field-report") {
    const first = form.findIndex(t => t.startsWith("All mock kits"));
    const second = form.findIndex(t => t.startsWith("The third yellow"));
    const approval = form.indexOf("8. Approved by: Name");
    assert.ok(first >= 0 && first < second && second + 1 < approval, "explicit line break and automatic wrapping");
  }
}
console.log(`Typed form content in production WASM: ${cases.length} passed.`);
