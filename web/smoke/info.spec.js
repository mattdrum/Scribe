import {test,expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {join} from "node:path";

const nativeRoot=fileURLToPath(new URL("../../app/web/",import.meta.url));
test("an offline request reaches an addressed radio gateway and returns a threaded forecast",async({page},info)=>{
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.context().setOffline(true);
  await page.getByText("Request a radio bulletin").click();
  const form=page.locator("#info-form");
  await form.getByLabel("U.S. ZIP code").fill("02108");
  await form.getByLabel("Gateway callsign").fill("W1GW");
  const download=page.waitForEvent("download");
  await form.getByRole("button").click();
  const request=readFileSync(await (await download).path());
  expect(request.length).toBeLessThan(40);
  const output=await page.evaluate(async (bytes)=>{
    const core=await (await import("/core.js")).loadCore();
    const service=await import("/info-service.js");
    const encode=doc=>core.encode(JSON.stringify(doc));
    const raw=new Uint8Array(bytes),request=service.readRequest(raw,encode);
    const example=service.makeRequest(1,"02108","W1GW",encode,Uint8Array.of(0,1,2,3));
    if (Array.from(example.slice(8), b=>b.toString(16).padStart(2,"0")).join("")!=="010001780e4501010001020300083c573147570be0")
      throw Error("Registered request vector changed");
    const bad=raw.slice();bad[bad.length-1]^=1;
    if(service.readRequest(bad,encode)) throw Error("Damaged request was accepted");
    const other=service.makeRequest(1,"02108","W2GW",encode);
    let calls=0;
    const delivered=[];
    const gateway=service.responder({encode,enabled:()=>true,station:()=>"W1GW",notice:msg=>{throw Error(msg);},
      lookup:async()=>{calls++;return {fetched:Date.UTC(2026,11,3),place:"Boston MA 02108",rows:["Friday  |  45 F  |  Rain"]};},
      transmit:async reply=>delivered.push(reply)});
    await gateway.receive(other,"K1ABC");
    await Promise.all([gateway.receive(raw,"K1ABC"),gateway.receive(raw,"K1ABC")]);
    await gateway.receive(delivered[0],"OTHER");
    return {calls,zip:request.zip,notices:JSON.parse(core.receiver_view(delivered[0],0,0,0,1)).notices,reply:Array.from(delivered[0]),doc:JSON.parse(core.decode_json(delivered[0]))};
  },Array.from(request));
  expect(output.calls).toBe(1);
  expect(output.zip).toBe("02108");
  const ref=output.doc.chunks.find(c=>c.type==="p");
  const {createHash}=await import("node:crypto");
  const canonical=Buffer.concat([Buffer.from("SCRIBE-ID1"),Buffer.from([1,1]),request.subarray(11,-2)]);
  const expected=createHash("sha256").update(canonical).digest("hex").slice(0,16);
  expect(output.notices.join(" ")).toContain("Reply to #"+expected);
  expect(output.notices.join(" ")).toContain("ORIGINAL NOT RECEIVED");
  expect(output.notices.join(" ")).not.toContain("INCOMPLETE");
  expect(ref.data.$hex).toBe("1c"+expected+"05"+Buffer.from("K1ABC").toString("hex"));
  await page.locator("#file").setInputFiles({name:"weather-reply.sbrd",mimeType:"application/octet-stream",buffer:Buffer.from(output.reply)});
  await expect(page.locator("#tree")).toContainText("Rain");
  await page.locator("#picture svg").screenshot({path:info.outputPath("weather-reply.png")});
});

test("native FM request controls send, listen, answer and open the returned bulletin",async({page})=>{
  await page.route("**/native/**",async route=>{
    const path=new URL(route.request().url()).pathname.slice(8) || "index.html";
    await route.fulfill({path:join(nativeRoot,path)});
  });
  await page.route("https://www.nasa.gov/news-release/feed/",r=>r.fulfill({contentType:"application/xml",body:
    "<rss><channel><item><title>New science bulletin</title><pubDate>Thu, 03 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>"}));
  await page.addInitScript(()=>{
    window.tx=[];window.rx=[];window.started=0;
    window.__TAURI_INTERNALS__={invoke:async(cmd,args)=>{
      if(cmd==="plugin:scribefm|transmit")window.tx.push(args.documentB64);
      if(cmd==="plugin:scribefm|start_listen")window.started++;
      if(cmd==="plugin:scribefm|poll")return {events:window.rx.splice(0)};
      return null;
    }};
  });
  await page.goto("/native/index.html");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const section=page.getByText("Information requests and automatic replies");
  if(!await section.isVisible()) await page.locator("#mode").click();
  await section.click();
  const form=page.locator("#fm-request");
  await page.locator("#fm-call").fill("K1ABC");
  await form.getByLabel("Product").selectOption("4");
  await form.getByLabel("Gateway callsign").fill("W1GW");
  await form.getByRole("button").click();
  await expect.poll(()=>page.evaluate(()=>window.tx.length)).toBe(1);
  expect(await page.evaluate(()=>window.started)).toBe(1);
  await page.locator("#fm-call").fill("W1GW");
  await page.locator("#fm-responder").check();
  await page.evaluate(()=>window.rx.push({kind:"bulletin",call:"K1ABC",msgId:1,b64:window.tx[0]}));
  await expect.poll(()=>page.evaluate(()=>window.tx.length)).toBe(2);
  await page.evaluate(()=>window.rx.push({kind:"bulletin",call:"W1GW",msgId:1,b64:window.tx[1]}));
  await expect(page.locator("#fm-status")).toContainText("Opened a bulletin");
  await expect(page.locator("#viewport svg")).toBeVisible();
  await expect(page.locator("#fm-rx-log")).toContainText("Reply to K1ABC");
});

test("products keep dates, station positions and bounded offline cache fallbacks",async({page})=>{
  const stamp=new Date().toISOString();
  let down=false;
  await page.route(/^https:\/\/(api\.(weather\.gov|zippopotam\.us)|services\.swpc\.noaa\.gov|earthquake\.usgs\.gov)\//,async r=>{
    if(down)return r.abort();
    const path=new URL(r.request().url()).pathname;
    if(path.endsWith(".txt"))return r.fulfill({body:":Issued: 2026 Dec 03 1230 UTC\nA. NOAA Geomagnetic\n\nKp 3.\n\nRationale: Quiet.\n\nB. NOAA Solar\n\nRationale: Low.\n\nC. NOAA Radio\n\nRationale: R1 possible."});
    if(path.endsWith(".atom"))return r.fulfill({body:'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>M 6.1 earthquake</title><updated>'+stamp+'</updated></entry></feed>'});
    let result;
    if(path.startsWith("/us/"))result={places:[{latitude:"42.36",longitude:"-71.06","place name":"Boston","state abbreviation":"MA"}]};
    else if(path.startsWith("/points/"))result={properties:{gridId:"BOX",gridX:70,gridY:77}};
    else if(path.endsWith("/forecast"))result={properties:{updateTime:stamp,periods:[{name:"Today",endTime:new Date(Date.now()+86400000).toISOString(),temperature:44,temperatureUnit:"F",shortForecast:"Cloudy"}]}};
    else if(path.endsWith("/stations"))result={features:[{properties:{stationIdentifier:"KBOS"},geometry:{coordinates:[-71.01,42.36]}}]};
    else result={properties:{temperature:{value:10,unitCode:"wmoUnit:degC"},timestamp:stamp}};
    return r.fulfill({json:result});
  });
  await page.goto("/");
  const fetchProduct=async(id,now)=>page.evaluate(async({id,now})=>{
    const {information,products}=await import("/info-products.js");
    return information(products.find(p=>p.id===id),"02108",localStorage,now);
  },{id,now});
  expect((await fetchProduct(1)).rows[0]).toContain("44 F");
  const map=await fetchProduct(2);
  expect(map.points[0]).toMatchObject({id:"KBOS",f:50,lat:42.36});
  const mapResult=await page.evaluate(async data=>{
    const {replyDocument,products}=await import("/info-service.js");
    const core=await (await import("/core.js")).loadCore();
    const doc=await replyDocument({product:products[1],canonical:[1,1],zip:"02108",gateway:"W1GW"},"K1ABC",data);
    const raw=core.encode(JSON.stringify(doc));
    return {svg:core.svg(raw),encoded:JSON.parse(core.decode_json(raw))};
  },map);
  expect(mapResult.svg).toContain("<path");
  expect(mapResult.encoded.chunks.at(-1).ops.filter(op=>op[0]==="GEOMARK")).toHaveLength(2);
  expect((await fetchProduct(3)).rows.join(" ")).toContain("R1 possible");
  expect((await fetchProduct(5)).rows[0]).toContain("M 6.1");
  expect((await fetchProduct(6)).rows[0]).toContain("no local news feed configured");
  await page.evaluate(()=>localStorage.setItem("scribe-info-feed","https://earthquake.usgs.gov/test.atom"));
  expect((await fetchProduct(6)).source).toContain("earthquake.usgs.gov");
  down=true;
  expect((await fetchProduct(1)).cached).toBe(true);
  expect((await fetchProduct(2,Date.now()+4*3600000)).unavailable).toBe(true);
});
