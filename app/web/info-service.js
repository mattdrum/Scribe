// Version 1 uses one small request chunk. Replies use regular drawing and REF chunks.
import {products, information} from "./info-products.js";
export {products};
const ascii = new TextEncoder();
const hex = bytes => Array.from(bytes,b=>b.toString(16).padStart(2,"0")).join("");
const validCall = call => typeof call==="string" && /^[A-Z0-9]{1,9}(?:\/[A-Z0-9]{1,15})?$/.test(call);
const doc = chunks => ({version:1,form:"file",caps:0,libset:1,libs:[],chunks});

export function makeRequest(id, zip, gateway, encode, nonce=crypto.getRandomValues(new Uint8Array(4))) {
  const product = products.find(p=>p.id===id);
  gateway = gateway.trim().toUpperCase();
  if (!validCall(gateway)) throw Error("Enter the gateway callsign (up to nine letters or digits, with an optional suffix).");
  if (!product || (product.zip && !/^\d{5}$/.test(zip))) throw Error("Enter a five-digit U.S. ZIP code.");
  const bytes = [1,id,...nonce];
  if (product.zip) {
    const n=Number(zip);
    bytes.push(n>>16,(n>>8)&255,n&255);
  }
  bytes.push(...ascii.encode(gateway));
  return encode(doc([{type:"x",ext_id:69,data:{$hex:hex(bytes)}}]));
}

function stream(bytes) {
  const magic=[137,83,67,82,66,13,10,26];
  return magic.every((n,i)=>bytes[i]===n) ? bytes.subarray(8) : bytes;
}

export function readRequest(bytes, encode) {
  const s=stream(bytes);
  // Only the canonical single-chunk request can trigger a transmission.
  if (s.length<15 || s.length>48 || s[0]!==1 || s[1]!==0 || s[2]!==1 || s[3]!==120 ||
      s[4]!==s.length-7 || s[5]!==69 || s[6]!==1) return null;
  const product=products.find(p=>p.id===s[7]);
  if (!product) return null;
  const nonce=s.subarray(8,12);
  const zip=product.zip ? String(s[12]*65536+s[13]*256+s[14]).padStart(5,"0") : "";
  const gateway=String.fromCharCode(...s.subarray(product.zip?15:12,-2));
  if (!validCall(gateway) || (product.zip && zip.length!==5)) return null;
  const expected=stream(makeRequest(product.id,zip,gateway,encode,nonce));
  return expected.length===s.length && s.every((b,i)=>b===expected[i]) ?
    {product,zip,gateway,key:hex(s),canonical:[1,1,...s.subarray(3,-2)]} : null;
}

function wrap(value, limit) {
  const lines=[];
  let line="";
  for (const word of String(value).replace(/\s+/g," ").trim().split(" ")) {
    if (line && line.length+1+word.length>limit) {lines.push(line);line="";}
    // Bound individual source tokens as well as the number of headline/forecast rows.
    for(let i=0;i<word.length;i+=limit) {
      const piece=word.slice(i,i+limit);
      if (i) {lines.push(line);line="";}
      line+=(line?" ":"")+piece;
    }
  }
  if(line)lines.push(line);
  return lines;
}

export async function replyDocument(request, caller, data) {
  if (!validCall(caller)) throw Error("Invalid requesting callsign");
  const {product,zip}=request;
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256",
    new Uint8Array([...ascii.encode("SCRIBE-ID1"),...request.canonical])));
  const ref=[0x1c,...digest.slice(0,8),caller.length,...ascii.encode(caller)];
  // The origin field needs at least three characters; shorter identifiers remain on the address line.
  const reference=caller.length>=3?ref:[0x18,...digest.slice(0,8)];
  const ops=[["FONT",1],["WIDTH",2],["TSIZE",24],["TCOLOR",2],["FILL",14],["STROKE",0],
    ["RECT",[0,0],800,81],["TEXT",[20,65],product.name],["TSIZE",15],["TCOLOR",1]];
  // Standalone viewers may draw their missing-parent notice in the top 34 pixels.
  let y=110;
  function lines(value) {
    for (const text of wrap(value,68)) {
      ops.push(["TEXT",[20,y],text]); y+=22;
    }
  }
  lines("To "+caller+"  /  "+request.gateway+(data.place?"  /  "+data.place:zip?"  /  ZIP "+zip:""));
  lines(data.source || product.source);
  const stamp = new Date(data.fetched).toISOString().slice(0,16).replace("T"," ")+" UTC";
  lines((data.unavailable?"Attempted ":data.cached?"Cached copy fetched ":"Fetched ")+stamp);
  if (data.issued) lines("Issued "+data.issued);
  if (data.points) {
    const lats=[data.center[0],...data.points.map(p=>p.lat)];
    const midLon=data.center[1];
    const localLon=lon=>midLon+((lon-midLon+540)%360)-180;
    const lons=[midLon,...data.points.map(p=>localLon(p.lon))];
    const midLat=(Math.min(...lats)+Math.max(...lats))/2;
    const centerLon=(Math.min(...lons)+Math.max(...lons))/2;
    const lonScale=Math.max(.1,Math.cos(midLat*Math.PI/180));
    const height=Math.max(.14,(Math.max(...lats)-Math.min(...lats))*1.35,
      (Math.max(...lons)-Math.min(...lons))*lonScale*255/760*1.35);
    const width=height*760/255/lonScale;
    const e5=n=>Math.round(n*1e5);
    ops.push(["PUSH"],["TCOLOR",0],["MAPVIEW",[20,y],760,255,e5(midLat+height/2),e5(centerLon-width/2),
      e5(midLat-height/2),e5(centerLon+width/2),0,18],["MOPT",1,1,0],
      ["TSIZE",14],["STROKE",14],["TCOLOR",14],["GEOMARK",e5(data.center[0]),e5(midLon),0,"ZIP "+zip]);
    data.points.forEach((p,i)=>ops.push(["GEOMARK",e5(p.lat),e5(localLon(p.lon)),0,(i+1)+" / "+p.f+"F"]));
    ops.push(["MSCALE",0,0],["MNORTH",3,22]);
    ops.push(["POP"]);y+=285;
    lines("Station temperatures (F)  /  observation time (UTC)");
  }
  for(const row of data.rows) { lines(row); y+=5; }
  const result=doc([{type:"H",w:800,h:y+12,bg:2,ops:[]},
    {type:"p",data:{$hex:hex(reference)}},{type:"D",pass:0,ops}]);
  result.caps=data.points?65:1;
  return result;
}

export function requestFields(host) {
  const service=host.querySelector("[name=product]"),zip=host.querySelector("[name=zip]");
  for(const p of products) service.add(new Option(p.name,String(p.id)));
  function update(){
    const local=products.find(p=>p.id===Number(service.value)).zip;
    zip.disabled=!local;zip.required=Boolean(local);zip.parentNode.hidden=!local;
  }
  service.onchange=update; update();
  return encode=>makeRequest(Number(service.value),zip.value,host.querySelector("[name=gateway]").value,encode);
}

export function showRequest(form, request) {
  form.querySelector("[name=product]").value=String(request.product.id);
  form.querySelector("[name=product]").onchange();
  form.querySelector("[name=zip]").value=request.zip;
  form.querySelector("[name=gateway]").value=request.gateway;
  form.closest("details").open=true;
}

// Queue directed requests, suppress repeats (the modem's one-byte frame ID wraps),
// and check the session again after network I/O before handing a reply to the radio.
export function responder({encode,enabled,station,transmit,notice,lookup=information}) {
  const recent=new Map();
  let pending=0,queue=Promise.resolve(),generation=0;
  return {
    stop(){generation++;recent.clear();},
    receive(bytes,caller) {
      if (!enabled() || !validCall(caller)) return;
      const request=readRequest(bytes,encode);
      if (!request || request.gateway!==station() || caller===station()) return;
      const now=Date.now(),key=caller+"/"+request.key;
      for(const [k,t] of recent) if(now-t>30*60000) recent.delete(k);
      if(recent.has(key) || pending>=8) return;
      recent.set(key,now);
      if(recent.size>512)recent.delete(recent.keys().next().value);
      pending++;
      const epoch=generation;
      const active=()=>enabled() && generation===epoch && station()===request.gateway;
      queue=queue.then(async()=>{
        if (!active()) return;
        const report=await lookup(request.product,request.zip);
        const reply=encode(await replyDocument(request,caller,report));
        if (active()) await transmit(reply,caller);
      }).catch(err=>{recent.delete(key);notice("Reply failed: "+(err.message || err));}).finally(()=>{pending--;});
      return queue;
    },
  };
}
