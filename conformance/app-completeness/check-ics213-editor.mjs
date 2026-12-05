import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const {instance:{exports: w}}=await WebAssembly.instantiate(readFileSync(process.argv[2]));
function push(raw) {
  const ptr=w.scribe_in(raw.length);
  assert.ok(ptr);
  new Uint8Array(w.memory.buffer,ptr,raw.length).set(raw);
  return raw.length;
}
function get(ptr) {
  const n=new DataView(w.memory.buffer).getUint32(ptr,true);
  return Buffer.from(new Uint8Array(w.memory.buffer,ptr+4,n));
}
const json = ptr => JSON.parse(get(ptr));
const make = v => get(w.scribe_ics213_make(push(Buffer.from(JSON.stringify(v)))));
const read = (b,complete=true) => json(w.scribe_ics213_read(push(b),complete ? 1 : 0));
const fields={ to:"North Relay", from:"Field Desk", subject:"Battery kits", date:"2024-02-29",
  time:"19:42", message:"Three mock kits staged.\nConfirm by 20:15 UTC.", approved_name:"Shift Lead" };
assert.equal(json(w.scribe_ics213_schema()).fields[0].key,"incident_name");
const original=make({fields});
const got=read(original);
assert.deepEqual(got.fields,{...fields,time:"1942Z"});
assert.equal(read(original,false),null);
assert.match(make({fields:{...fields,date:"2025-02-29"}}).toString(),/^ERR:/);
assert.match(make({fields:{...fields,approved_signature:"DEMO"}}).toString(),/^ERR:/);
const reply=make({parent:got.reply4,fields:{reply:"Received.\nExercise only.",replied_name:"North Relay",
  replied_datetime:"2024-03-01T08:05"}});
const gotReply=read(reply);
assert.equal(gotReply.references[0].target,got.reply4.slice(2));
assert.equal(gotReply.fields.replied_datetime,"2024-03-01 0805Z");
console.log(JSON.stringify({original:original.toString("hex"),reply:reply.toString("hex")}));
