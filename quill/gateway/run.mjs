// QUILL's document-level gateway. A link adapter supplies complete received messages on
// stdin and takes addressed replies from stdout. Diagnostics go to stderr.
import {readFileSync,writeFileSync,renameSync} from "node:fs";
import {createInterface} from "node:readline";
import {parseArgs} from "node:util";
import {DOMParser} from "@xmldom/xmldom";
import {attachInformationGateway} from "../information-gateway.mjs";
import {feedAddress,information} from "../../app/web/info-products.js";
import {validCall} from "../../app/web/info-service.js";

const {values}=parseArgs({options:{callsign:{type:"string"},feed:{type:"string"},cache:{type:"string"}}});
const station=(values.callsign || "").trim().toUpperCase();
if(!validCall(station))throw Error("Supply the gateway callsign with --callsign.");
const feed=feedAddress(values.feed);
globalThis.DOMParser=DOMParser;
let cache=null;
if(values.cache) {
  try {cache=readFileSync(values.cache,"utf8");}
  catch(error) {if(error.code!=="ENOENT")throw error;}
}
const storage={
  getItem(key){return key==="scribe-info-feed"?feed:cache;},
  setItem(key,value){
    cache=value;
    if(values.cache) {
      const temp=values.cache+"."+process.pid+".tmp";
      writeFileSync(temp,value,{mode:0o600});
      renameSync(temp,values.cache);
    }
  }
};

const {instance}=await WebAssembly.instantiate(readFileSync(new URL("../../app/web/scribe_core.wasm",import.meta.url)));
const core=instance.exports;
function encode(doc) {
  const input=new TextEncoder().encode(JSON.stringify(doc));
  const ptr=core.scribe_in(input.length);
  new Uint8Array(core.memory.buffer).set(input,ptr);
  const result=core.scribe_encode(input.length);
  const size=new DataView(core.memory.buffer).getUint32(result,true);
  const bytes=new Uint8Array(core.memory.buffer,result+4,size).slice();
  if(new TextDecoder().decode(bytes.subarray(0,4))==="ERR:")throw Error(new TextDecoder().decode(bytes));
  return bytes;
}
let receive;
const link={
  onDocument(callback){receive=callback;return ()=>{receive=null;};},
  async sendDocument({destination,document}){
    const line=JSON.stringify({destination,document:Buffer.from(document).toString("base64")});
    await new Promise((resolve,reject)=>process.stdout.write(line+"\n",err=>err?reject(err):resolve()));
  }
};
const stop=attachInformationGateway({link,station:()=>station,encode,
  lookup:(product,zip)=>information(product,zip,storage),notice:msg=>console.error(msg)});
try {
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})) {
    try {
      const {sender,document}=JSON.parse(line);
      if(typeof document!=="string" || document.length>80)continue;
      await receive({sender,document:Buffer.from(document,"base64")});
    } catch(error) {console.error(error.message);}
  }
} finally {stop();}
