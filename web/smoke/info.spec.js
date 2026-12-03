import {test,expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {join} from "node:path";

const nativeRoot=fileURLToPath(new URL("../../app/web/",import.meta.url));
test("an offline request reaches an addressed radio gateway and returns a threaded forecast",async({page},info)=>{
  await page.route("**/quill/information-gateway.mjs",route=>route.fulfill({contentType:"text/javascript",
    body:readFileSync(join(nativeRoot,"../../quill/information-gateway.mjs"),"utf8").replaceAll("../app/web/","/")}));
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.context().setOffline(true);
  await page.getByText("Request a radio bulletin").click();
  const form=page.locator("#info-form");
  await form.getByLabel("U.S. ZIP code").fill("02108");
  await form.getByLabel("Gateway callsign").fill("W1GW");
  const download=page.waitForEvent("download");
  await form.getByRole("button",{name:"Save request"}).click();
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
    const {attachInformationGateway}=await import("/quill/information-gateway.mjs");
    let receive;
    const link={onDocument:fn=>{receive=fn;return ()=>{receive=null;};},
      sendDocument:async({document,destination})=>{if(destination!=="K1ABC")throw Error("Wrong reply destination");delivered.push(document);}};
    const stop=attachInformationGateway({encode,station:()=>"W1GW",link,
      lookup:async()=>{calls++;return {fetched:Date.UTC(2026,11,3),place:"Boston MA 02108",rows:["Friday  |  45 F  |  Rain"]};}});
    await receive({document:other,sender:"K1ABC"});
    await Promise.all([receive({document:raw,sender:"K1ABC"}),receive({document:raw,sender:"K1ABC"})]);
    await receive({document:delivered[0],sender:"W1GW"});
    stop();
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

test("saving a request in the native editor leaves the modem idle",async({page})=>{
  await page.route("**/native/**",async route=>{
    const path=new URL(route.request().url()).pathname.slice(8) || "index.html";
    await route.fulfill({path:join(nativeRoot,path)});
  });
  await page.addInitScript(()=>{
    window.radioCalls=[];
    window.__TAURI_INTERNALS__={invoke:async(cmd)=>{window.radioCalls.push(cmd);return null;}};
  });
  await page.goto("/native/index.html");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const section=page.getByText("Information request templates");
  if(!await section.isVisible())await page.locator("#mode").click();
  await section.click();
  const form=page.locator("#info-form");
  await form.getByLabel("Product").selectOption("7");
  await form.getByLabel("U.S. ZIP code").fill("02108");
  await form.getByLabel("Gateway callsign").fill("W1GW");
  const download=page.waitForEvent("download");
  await form.getByRole("button",{name:"Save request"}).click();
  expect(readFileSync(await (await download).path()).length).toBe(29);
  expect(await page.evaluate(()=>window.radioCalls.filter(cmd=>/start_listen|transmit/.test(cmd)))).toEqual([]);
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

test("regional charts keep analysis, interpolated observations and forecast polygons distinct",async({page})=>{
  await page.goto("/");
  const result=await page.evaluate(async()=>{
    const {regionalWeather}=await import("/weather-charts.js");
    const {products}=await import("/info-products.js");
    const {replyDocument}=await import("/info-service.js");
    const core=await (await import("/core.js")).loadCore();
    const now=Date.UTC(2026,11,3,17),grid={lat:40,lon:-95,place:"Regional test"};
    const features=[];
    for(let y=35;y<=45;y++)for(let x=-108;x<=-82;x++)features.push({geometry:{type:"Point",coordinates:[x,y]},
      properties:{stationname:x+"/"+y,timeobs:now-3600000,temperature:(y-35)*4,sealevelpress:1000+(y-35)*2}});
    const ring=(x0,y0,x1,y1)=>[[x0,y0],[x0,y1],[x1,y1],[x1,y0],[x0,y0]];
    const fetchSource=async url=>{
      if(url.endsWith("/types/COD"))return {"@graph":[{wmoCollectiveId:"ASUS02",issuingOffice:"KWBC",
        issuanceTime:new Date(now).toISOString(),id:"00000000-0000-4000-8000-000000000001"}]};
      if(url.includes("/products/"))return {productText:"VALID 120315Z\nHIGHS 1020 4050950\nLOWS 996 3950930\nCOLD 4001100\n4000800\n"};
      if(url.includes("/surface_obs/"))return {type:"FeatureCollection",features};
      const layer=Number(url.match(/MapServer\/(\d+)/)[1]);
      const wet=layer%12===4;
      return {type:"FeatureCollection",features:wet?[{properties:{idp_filedate:now-3600000,
        popupconte:"Valid through: Fri Morning Dec 04 2026<br>"},geometry:{type:"Polygon",
          coordinates:[ring(-108,35,-82,45),ring(-96,39,-94,41)]}}]:[]};
    };
    const results=[];
    for(const id of [7,8,9,10,11]) {
      const product=products.find(p=>p.id===id);
      const data=await regionalWeather(fetchSource,product,grid,now);
      const req={product,canonical:[1,1],zip:"50309",gateway:"W1GW"};
      const raw=core.encode(JSON.stringify(await replyDocument(req,"K1ABC",{...data,fetched:now})));
      const ops=JSON.parse(core.decode_json(raw)).chunks.at(-1).ops;
      results.push({id,marks:data.chart.marks.map(m=>m.label),lines:data.chart.lines.map(l=>l.label),
        area:data.chart.areas[0],box:data.chart.box,paths:ops.filter(op=>op[0]==="GEOPATH").map(op=>op[1])});
    }
    const stale=async url=>url.includes("/surface_obs/")?{type:"FeatureCollection",
      features:features.map(f=>({...f,properties:{...f.properties,timeobs:now-4*3600000}}))}:fetchSource(url);
    let noStale=false;
    try{await regionalWeather(stale,products.find(p=>p.id===8),grid,now);}catch{noStale=true;}
    return {results,noStale};
  });
  expect(result.noStale).toBe(true);
  expect(result.results[0].marks).toEqual(["H 1020","L 996"]);
  expect(result.results[0].lines).toContain("Cold");
  expect(result.results[0].lines).toContain("1012 hPa");
  expect(result.results[1].lines).toContain("20 F");
  for(const forecast of result.results.slice(2)){
    expect(forecast.paths).toContain(3);
    expect(forecast.area.points).toContainEqual([-96,39]);
    for(const [x,y] of forecast.area.points) {
      expect(x).toBeGreaterThanOrEqual(forecast.box.west);
      expect(y).toBeLessThanOrEqual(forecast.box.north);
    }
  }
});

test("previewing a regional forecast uses the web controls and opens a readable reply",async({page})=>{
  const now=Date.UTC(2026,11,3,17);
  await page.clock.setFixedTime(new Date(now));
  await page.route("https://api.zippopotam.us/us/50309",r=>r.fulfill({json:{places:[{
    latitude:"41.59",longitude:"-93.62","place name":"Des Moines","state abbreviation":"IA"}]}}));
  await page.route("https://mapservices.weather.noaa.gov/**",r=>r.fulfill({json:{type:"FeatureCollection",
    features:r.request().url().includes("/4/query")?[{properties:{idp_filedate:now-3600000,
      popupconte:"Valid through: Fri Morning Dec 04 2026<br>"},geometry:{type:"Polygon",
        coordinates:[[[-97,40],[-91,40],[-94,44],[-97,40]]]}}]:[]}}));
  await page.goto("/");
  await page.getByText("Request a radio bulletin").click();
  const form=page.locator("#info-form");
  await form.getByLabel("Product").selectOption("9");
  await form.getByLabel("U.S. ZIP code").fill("50309");
  await form.getByRole("button",{name:"Preview reply online"}).click();
  await expect(page.locator("#info-status")).toHaveText("Reply preview opened.",{timeout:25000});
  await expect(page.locator("#tree")).toContainText("Shading follows the WPC");
  await expect(page.locator("#picture svg")).toBeVisible();

  let finish,started;
  const fetching=new Promise(resolve=>{started=resolve;});
  const release=new Promise(resolve=>{finish=resolve;});
  await page.route("https://api.zippopotam.us/us/50309",async route=>{
    started();
    await release;
    await route.fallback();
  });
  await form.getByRole("button",{name:"Preview reply online"}).click();
  await fetching;
  await page.locator("#file").setInputFiles({name:"qsl-test.sbrd",mimeType:"application/octet-stream",
    buffer:readFileSync(join(nativeRoot,"../../scribe/samples/qsl.sbrd"))});
  await expect(page.locator("#name")).toContainText("qsl-test");
  const download=page.waitForEvent("download");
  finish();
  expect((await download).suggestedFilename()).toBe("bulletin-preview.sbrd");
  await expect(page.locator("#name")).toContainText("qsl-test");
});

test("isotherms form edge-to-edge paths and closed rings, with explicit gaps for missing coverage",async({page})=>{
  await page.goto("/");
  const result=await page.evaluate(async()=>{
    const {regionalWeather}=await import("/weather-charts.js");
    const {readRequest,makeRequest,replyDocument}=await import("/info-service.js");
    const core=await (await import("/core.js")).loadCore(),encode=doc=>core.encode(JSON.stringify(doc));
    const req=readRequest(makeRequest(8,"50309","W1GW",encode),encode);
    const now=Date.now(),grid={lat:40,lon:-95,place:"Test stations"};
    async function chart(value,omit=()=>false){
      const features=[];
      for(let x=-109;x<=-81;x++)for(let y=34;y<=46;y++){
        if(omit(x,y))continue;
        features.push({geometry:{type:"Point",coordinates:[x,y]},properties:{
          stationname:x+"/"+y,timeobs:now-60000,temperature:value(x,y)}});
      }
      return regionalWeather(async()=>({type:"FeatureCollection",features}),req.product,grid,now);
    }
    const ramp=await chart((x,y)=>50+4*(y-40));
    const peak=await chart((x,y)=>40+25*Math.exp(-((x+95)**2/5+(y-40)**2/2)));
    const gap=await chart((x,y)=>50+4*(y-40),x=>Math.abs(x+95)<4);
    async function geometry(product){
      const raw=encode(await replyDocument(req,"K1ABC",{...product,fetched:now}));
      return JSON.parse(core.decode_json(raw)).chunks.at(-1).ops;
    }
    const paths=(await geometry(ramp)).filter(op=>op[0]==="GEOPATH").map(op=>op[2][1]);
    const edge=p=>{
      const b=ramp.chart.box,[lat,lon]=p.map(v=>v/100000);
      return Math.min(Math.abs(lat-b.north),Math.abs(lat-b.south),Math.abs(lon-b.east),Math.abs(lon-b.west))<.002;
    };
    const rings=peak.chart.lines.filter(l=>l.level===50);
    return {zeroGaps:ramp.chart.gaps.length,through:ramp.chart.lines.filter(l=>l.level===50).length,
      continuous:paths.every(p=>edge(p[0]) && edge(p.at(-1))),
      rings:rings.length,closed:rings.every(l=>l.points[0].every((v,i)=>v===l.points.at(-1)[i])),
      hatched:(await geometry(gap)).some(op=>op[0]==="HATCH"),
      bridges:gap.chart.lines.some(l=>l.points.some(p=>p[0]<-96) && l.points.some(p=>p[0]>-94))};
  });
  expect(result).toEqual({zeroGaps:0,through:1,continuous:true,rings:1,closed:true,hatched:true,bridges:false});
});
