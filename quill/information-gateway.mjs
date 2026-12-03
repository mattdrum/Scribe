// QUILL gateway policy for a link delivering complete SCRIBE documents.
import {readRequest, replyDocument, validCall} from "../app/web/info-service.js";
import {information} from "../app/web/info-products.js";

export function attachInformationGateway({link, station, encode, lookup=information, notice=console.warn}) {
  let running=true;
  let pending=0;
  let queue=Promise.resolve();
  const recent=new Map();

  function receive({document,sender}) {
    if(!running || !validCall(sender))return;
    const request=readRequest(document,encode);
    if(!request || request.gateway!==station() || sender===station())return;
    const now=Date.now(),key=sender+"/"+request.key;
    for(const [k,t] of recent)if(now-t>30*60000)recent.delete(k);
    if(recent.has(key) || pending>=8)return;
    recent.set(key,now);
    if(recent.size>512)recent.delete(recent.keys().next().value);
    pending++;
    const active=()=>running && station()===request.gateway;
    queue=queue.then(async()=>{
      if(!active())return;
      const report=await lookup(request.product,request.zip);
      const reply=encode(await replyDocument(request,sender,report));
      if(active())await link.sendDocument({destination:sender,document:reply});
    }).catch(err=>{
      recent.delete(key);
      notice("Reply failed: "+(err.message || err));
    }).finally(()=>{pending--;});
    return queue;
  }

  const unsubscribe=link.onDocument(receive);
  return ()=>{
    running=false;
    recent.clear();
    unsubscribe();
  };
}
