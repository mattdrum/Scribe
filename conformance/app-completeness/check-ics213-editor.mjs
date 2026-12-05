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
const make = v => get(w.scribe_form_make(push(Buffer.from(JSON.stringify(v)))));
const read = (b,complete=true) => json(w.scribe_form_read(push(b),complete ? 1 : 0));
const fields={ to:"North Relay", from:"Field Desk", subject:"Battery kits", date:"2024-02-29",
  time:"19:42", message:"Three mock kits staged.\nConfirm by 20:15 UTC.", approved_name:"Shift Lead" };
assert.equal(json(w.scribe_forms_schema()).forms[0].fields[0].key,"incident_name");
const original=make({form:1,fields});
const got=read(original);
assert.deepEqual(got.fields,{...fields,time:"1942Z"});
assert.equal(read(original,false),null);
assert.match(make({form:1,fields:{...fields,date:"2025-02-29"}}).toString(),/^ERR:/);
assert.match(make({form:1,fields:{...fields,approved_signature:"DEMO"}}).toString(),/^ERR:/);
const reply=make({form:1,parent:got.reply4,fields:{reply:"Received.\nExercise only.",replied_name:"North Relay",
  replied_datetime:"2024-03-01T08:05"}});
const gotReply=read(reply);
assert.equal(gotReply.references[0].target,got.reply4.slice(2));
assert.equal(gotReply.fields.replied_datetime,"2024-03-01 0805Z");
assert.equal(json(w.scribe_forms_schema()).forms.length,10);
const log = make({form:2,fields:{name:"North Relay",log:[
  {date:"2026-11-11",time:"19:42",activity:"Staged mock kits."},
  {activity:"Second entry."},
]}});
const logRead=read(log);
assert.equal(logRead.form,2);
assert.equal(logRead.reply4,null);
assert.deepEqual(logRead.fields.log,[
  {date:"2026-11-11",time:"1942Z",activity:"Staged mock kits."},{activity:"Second entry."},
]);
assert.match(make({form:2,parent:got.reply4,fields:{name:"North Relay"}}).toString(),/^ERR:/);
assert.match(make({form:2,fields:{log:[{unknown:"value"}]}}).toString(),/^ERR:/);
assert.match(make({form:2,fields:{log:Array.from({length:65},()=>({activity:"row"}))}}).toString(),/^ERR:/);
const sky = make({form:10,fields:{event:"4",date:"2026-11-11",time:"19:42",
     latlon:"35.12345, -82.12345",wind_mph:"42",wind_basis:"1"}});
const skyRead=read(sky);
assert.deepEqual(skyRead.fields,{event:"Hail",date:"2026-11-11",time:"1942Z",
     latlon:"35.12345, -82.12345",wind_mph:"42",wind_basis:"estimated"});
assert.equal(skyRead.reply4,null);
assert.match(make({form:10,fields:{latlon:"91.0, 0",event:"4"}}).toString(),/^ERR:/);
const medical = make({form:5,fields:{aviation:"1",aid_stations:[{name:"Practice post",paramedics:"0"}]}});
assert.deepEqual(read(medical).fields,{aviation:"No",aid_stations:[{name:"Practice post",paramedics:"Yes"}]});
console.log(JSON.stringify(Object.fromEntries(Object.entries({original,reply,log,sky,medical}).map(([k,b])=>[k,b.toString("hex")]))));
