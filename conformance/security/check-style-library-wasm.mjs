import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const {instance: {exports: w}} = await WebAssembly.instantiate(readFileSync(process.argv[2]));
function exchange(input, call) {
  const p = w.scribe_in(input.length);
  new Uint8Array(w.memory.buffer, p, input.length).set(input);
  const result = call(input.length);
  const n = new DataView(w.memory.buffer).getUint32(result, true);
  return Buffer.from(new Uint8Array(w.memory.buffer, result + 4, n));
}
const read = filename => JSON.parse(readFileSync(new URL("../../spec/library/" + filename, import.meta.url), "utf8"));
const pairs = read("alias-resolution-vectors.json");
assert.equal(pairs.length, 26);
for (const row of pairs) {
  const base = {template:row.alias, slots:{call:"W1QTH"}};
  const make = spec => exchange(Buffer.from(JSON.stringify(spec)), w.scribe_card);
  const render = spec => {
    const output = JSON.parse(exchange(make(spec), n=>w.scribe_view(n,0,0)));
    assert.deepEqual(output.notices, [], row.name);
    assert.ok(output.svg.startsWith("<svg"),row.name);
    return output.svg;
  };
  assert.equal(render(base),render({...base, template:row.schema, style:row.style, switches:row.switches}),row.name);
}
const postcard = read("style-theme-vector.json");
const bytes = exchange(Buffer.from(JSON.stringify({template:postcard.template, style:postcard.style, theme:postcard.theme, slots:postcard.slots})),w.scribe_card);
const view = JSON.parse(exchange(bytes,n=>w.scribe_view(n,0,0)));
assert.ok(view.svg.startsWith("<svg"));
assert.deepEqual(view.notices, []);
console.log("Production WASM: 26 alias pairs and postcard passed.");
