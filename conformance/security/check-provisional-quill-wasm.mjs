import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const {instance:{exports: w}}=await WebAssembly.instantiate(readFileSync(process.argv[2]));
const docs=JSON.parse(readFileSync(new URL("../../docs/review/quill-qsl-wp0/provisional-vectors.json",import.meta.url),"utf8"));
function exchange(buf, fn) {
  const ptr=w.scribe_in(buf.length);
  assert.ok(ptr);
  new Uint8Array(w.memory.buffer,ptr,buf.length).set(buf);
  const dest=fn(buf.length);
  assert.ok(dest);
  const n=new DataView(w.memory.buffer).getUint32(dest,true);
  return Buffer.from(new Uint8Array(w.memory.buffer,dest+4,n));
}
for(const row of docs) {
  assert.equal(row.status,"provisional-not-a-registry");
  const doc={version:1,caps:0,libset:1,chunks:[{type:"H",w:640,h:408,bg:1,ops:[]},
    {type:"x",ext_id:67,data:{$hex:row.reference_hex}},
    {type:"D",pass:0,ops:[["TEXT",[15,30],"Independent sibling"]]}]};
  const b=exchange(Buffer.from(JSON.stringify(doc)),w.scribe_encode);
  const view=JSON.parse(exchange(b,n=>w.scribe_view(n,0,0)));
  assert.ok(view.svg.startsWith("<svg"),row.name);
  assert.ok(view.notices.includes("Shown with the default style."),row.name);
  const extras=view.extra_fields;
  assert.ok(extras.some(f=>f.id===208 && f.value===(row.fictional.quill_variant==="HF"?"1":"2")),row.name);
  assert.ok(extras.some(f=>f.id===8 && f.value==="36"),row.name);
  const control = {...doc, chunks:doc.chunks.slice(0,2)};
  const controlBytes = exchange(Buffer.from(JSON.stringify(control)), w.scribe_encode);
  const controlView = JSON.parse(exchange(controlBytes,n=>w.scribe_view(n,0,0)));
  const countPaths = s => (s.match(/<path\b/g)||[]).length;
  assert.ok(countPaths(view.svg) > countPaths(controlView.svg), "the independent drawing must survive");
}
console.log("Production WASM: two provisional QUILL cards fall back without assigning IDs.");
