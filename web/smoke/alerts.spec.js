import {test,expect} from "@playwright/test";

const time=Date.UTC(2026,11,3,17);
const point={lat:32.5,lon:-93.9,place:"Test LA 71009"};
const zoneURL="https://api.weather.gov/zones/county/LAC017";
const missingURL="https://api.weather.gov/zones/forecast/LAZ001";
const square=(w,s,e,n)=>[[w,s],[e,s],[e,n],[w,n],[w,s]];
const polygon={type:"MultiPolygon",coordinates:[
  [square(-94,32.4,-93.7,32.6),square(-93.85,32.5,-93.8,32.55)],
  [square(-93.6,32.7,-93.5,32.8)]]};
function feature(id,overrides={},geometry=polygon) {
  return {type:"Feature",id:"https://api.weather.gov/alerts/"+id,geometry,properties:{
    id,status:"Actual",messageType:"Alert",event:"Flash Flood Warning",severity:"Severe",
    senderName:"NWS Test Office",sent:new Date(time-60000).toISOString(),
    expires:new Date(time+3600000).toISOString(),areaDesc:"Test county",
    instruction:"Move to higher ground.",affectedZones:[zoneURL],...overrides}};
}

test("alert maps preserve issued rings, resolve zones once and distinguish partial boundaries",async({page})=>{
  await page.goto("/");
  const features=[feature("old"),feature("updated",{messageType:"Update",references:[{identifier:"old"}]}),
    feature("expired",{expires:new Date(time-1000).toISOString()}),feature("exercise",{status:"Exercise"}),
    feature("ended",{ends:new Date(time-1000).toISOString()}),feature("gone"),feature("cancel",{messageType:"Cancel",references:[{identifier:"gone"}]}),
    feature("watch",{event:"Flood Watch",severity:"Moderate",affectedZones:[zoneURL,missingURL]},null),
    feature("advisory",{event:"Wind Advisory",severity:"Minor"},null),
    feature("nomap",{event:"Wind Advisory",severity:"Minor",affectedZones:[missingURL]},null)];
  const data=await page.evaluate(async({point,time,features,polygon,zoneURL,missingURL})=>{
    const {weatherAlerts}=await import("/weather-alerts.js");
    const calls=[];
    const result=await weatherAlerts(async url=>{
      calls.push(url);
      if(url.includes("/alerts/active?"))return {type:"FeatureCollection",features};
      if(url===zoneURL)return {type:"Feature",geometry:polygon};
      if(url===missingURL)throw Error("Zone service unavailable");
      throw Error("Unexpected URL "+url);
    },point,time);
    const core=await (await import("/core.js")).loadCore();
    const {makeRequest,readRequest,replyDocument}=await import("/info-service.js");
    const encode=d=>core.encode(JSON.stringify(d)),req=readRequest(makeRequest(12,"71009","W1GW",encode),encode);
    const raw=encode(await replyDocument(req,"K1ABC",{...result,fetched:time}));
    const ops=JSON.parse(core.decode_json(raw)).chunks.at(-1).ops;
    return {calls,alerts:result.alerts.map(a=>({event:a.event,boundary:a.boundary,lines:a.chart?.lines.length})),
      mapTypes:ops.filter(op=>op[0]==="MAPVIEW").map(op=>op[9]),
      references:ops.filter(op=>op[0]==="MLAYER"),
      filled:ops.filter(op=>op[0]==="GEOPATH" && op[1]===3).length,
      hasHole:ops.some(op=>op[0]==="GEOPATH" && op[1]===0 && op[2][1].some(p=>p[0]===3255000 && p[1]===-9385000)),
      text:ops.filter(op=>op[0]==="TEXT").map(op=>op[2]).join(" ")};
  },{time,point,features,polygon,zoneURL,missingURL});
  expect(data.calls.filter(u=>u===zoneURL)).toHaveLength(1);
  expect(data.calls.filter(u=>u===missingURL)).toHaveLength(1);
  expect(data.alerts.map(a=>a.event)).toEqual(["Flash Flood Warning","Flood Watch","Wind Advisory","Wind Advisory"]);
  expect(data.alerts[0].lines).toBe(3);
  expect(data.alerts[1].boundary).toContain("1 of 2");
  expect(data.alerts[2].boundary).toContain("county / zone");
  expect(data.alerts[3].boundary).toBe("Boundary unavailable.");
  expect(data.hasHole).toBe(true);
  expect(data.filled).toBe(6);
  expect(data.references).toEqual([]);
  expect(data.mapTypes).toEqual([242,242,242]);
  expect(data.text).toContain("Move to higher ground.");
});

test("ZIP preview opens an alert map and refuses expired alerts and cached all-clears",async({page})=>{
  let outage=false,features=[feature("active",{ends:new Date(time+120000).toISOString()})];
  await page.clock.setFixedTime(new Date(time));
  await page.route("https://api.zippopotam.us/us/71009",r=>r.fulfill({json:{places:[{
    latitude:String(point.lat),longitude:String(point.lon),"place name":"Blanchard","state abbreviation":"LA"}]}}));
  await page.route("https://api.weather.gov/alerts/**",r=>outage?r.abort():r.fulfill({json:{type:"FeatureCollection",features}}));
  await page.goto("/");
  await page.getByText("Request a radio bulletin").click();
  const form=page.locator("#info-form");
  await form.getByLabel("Product").selectOption("12");
  await form.getByLabel("U.S. ZIP code").fill("71009");
  await form.getByRole("button",{name:"Preview reply online"}).click();
  await expect(page.locator("#info-status")).toHaveText("Reply preview opened.",{timeout:25000});
  await expect(page.locator("#tree")).toContainText("Flash Flood Warning");
  await expect(page.locator("#tree")).toContainText("GEOPATH");
  const load=stamp=>page.evaluate(async now=>{
    const {information,products}=await import("/info-products.js");
    return information(products.find(p=>p.id===12),"71009",localStorage,now);
  },stamp);
  outage=true;
  expect((await load(time+60000)).cached).toBe(true);
  expect((await load(time+120000)).unavailable).toBe(true);
  outage=false;
  features=[];
  expect((await load(time+125000)).rows[0]).toContain("no active alerts");
  outage=true;
  expect((await load(time+126000)).unavailable).toBe(true);
});
