import {weatherAlerts} from "./weather-alerts.js";
import {regionalWeather} from "./weather-charts.js";

// Public information products. The optional local news feed is configured at the gateway.
export const products = [
  {id:1, name:"Weekly forecast", source:"National Weather Service", zip:true, hours:12},
  {id:2, name:"Local weather map", source:"NWS station observations", zip:true, hours:3},
  {id:3, name:"HF propagation outlook", source:"NOAA Space Weather Prediction Center", hours:12},
  {id:4, name:"NASA news headlines", source:"NASA news releases (RSS)", hours:24},
  {id:5, name:"Significant earthquakes", source:"USGS significant earthquakes (weekly Atom feed)", hours:6},
  {id:6, name:"Gateway news headlines", source:"Gateway news feed", hours:12},
  {id:7, name:"Regional surface analysis", source:"NOAA WPC / NWS surface observations", zip:true, hours:3},
  {id:8, name:"Regional temperature isotherms", source:"NOAA NWS surface observations", zip:true, hours:3},
  ...[1,2,3].map(day=>({id:8+day,name:"Regional weather forecast - day "+day,
    source:"NOAA WPC national forecast chart",zip:true,hours:12})),
  {id:12,name:"Active NWS alerts",source:"National Weather Service",zip:true,hours:5/60},
];
const hour = 3600000;
const compact = s => String(s ?? "").replace(/\s+/g," ").trim();
function excerpt(value, limit) {
  const text=compact(value);
  if (text.length<=limit) return text;
  const cut=text.slice(0,limit-3);
  return (cut.lastIndexOf(" ")>limit/2 ? cut.slice(0,cut.lastIndexOf(" ")) : cut)+"...";
}
const date = s => Number.isFinite(Date.parse(s)) ? new Date(s).toISOString() : null;

async function get(url, kind = "json") {
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(),12000);
  try {
    const res = await fetch(url, {signal:abort.signal, credentials:"omit", cache:"no-store"});
    if (!res.ok) throw new Error("Source returned HTTP " + res.status);
    return kind === "json" ? await res.json() : await res.text();
  } finally { clearTimeout(timer); }
}

async function zipLocation(zip) {
  const loc = await get("https://api.zippopotam.us/us/"+zip);
  const place = loc.places?.[0];
  if (!place) throw new Error("ZIP location unavailable");
  const lat = Number(place.latitude), lon = Number(place.longitude);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) throw new Error("Missing ZIP coordinates");
  return {lat,lon,place:compact(place["place name"])+" "+place["state abbreviation"]+" "+zip};
}

async function localGrid(location) {
  const {lat,lon}=location;
  const point = await get("https://api.weather.gov/points/"+lat.toFixed(4)+","+lon.toFixed(4));
  const {gridId,gridX,gridY} = point.properties;
  if (!/^[A-Z]{3}$/.test(gridId) || !Number.isInteger(gridX) || !Number.isInteger(gridY))
    throw new Error("No NWS forecast grid");
  return {...location,url:`https://api.weather.gov/gridpoints/${gridId}/${gridX},${gridY}`};
}

async function forecast(grid, now) {
  const {properties:p} = await get(grid.url+"/forecast");
  const rows = p.periods.filter(row => Date.parse(row.endTime)>now).slice(0,14).map(row =>
    [compact(row.name), Number.isFinite(row.temperature) ? row.temperature+" "+row.temperatureUnit : "",
     excerpt(row.shortForecast,160)].filter(Boolean).join("  |  "));
  if (!rows.length || !date(p.updateTime || p.generatedAt)) throw new Error("Forecast unavailable");
  return {place:grid.place, issued:date(p.updateTime || p.generatedAt), rows,
    expires:Date.parse(p.periods.find(row=>Date.parse(row.endTime)>now).endTime)};
}

async function observationMap(grid, now) {
  const stations = await get(grid.url+"/stations");
  const candidates = (stations.features || []).filter(f => /^[A-Z0-9]{3,8}$/.test(f.properties?.stationIdentifier)
    && Array.isArray(f.geometry?.coordinates));
  const points = [];
  for (let i=0; i<Math.min(12,candidates.length) && points.length<6; i+=4) {
    const batch = await Promise.allSettled(candidates.slice(i,i+4).map(async f => {
      const id = f.properties.stationIdentifier, [lon,lat] = f.geometry.coordinates;
      const {properties:p} = await get("https://api.weather.gov/stations/"+id+"/observations/latest");
      const t = p.temperature, stamp = date(p.timestamp);
      if (!stamp || now-Date.parse(stamp)>3*hour || Date.parse(stamp)>now+5*60000 ||
          !Number.isFinite(t?.value) || !["wmoUnit:degC","wmoUnit:degF"].includes(t.unitCode) ||
          !Number.isFinite(lat) || !Number.isFinite(lon)) return null;
      const degrees = t.unitCode.endsWith("degC") ? t.value*9/5+32 : t.value;
      return {id,lat,lon,f:Math.round(degrees),stamp};
    }));
    for (const r of batch) if (r.status==="fulfilled" && r.value) points.push(r.value);
  }
  if (!points.length) throw new Error("No recent station temperatures");
  const mapped = points.slice(0,6);
  return {place:grid.place, center:[grid.lat,grid.lon], points:mapped, rows:mapped.map((p,i)=>
    `${i+1}  ${p.id}  |  ${p.f} F  |  ${p.stamp.slice(11,16)} UTC (${p.stamp.slice(5,10)})`),
    expires:Math.min(...mapped.map(p=>Date.parse(p.stamp)+3*hour))};
}

async function spaceWeather() {
  const txt = await get("https://services.swpc.noaa.gov/text/3-day-forecast.txt","text");
  const issued = txt.match(/^:Issued:\s*(.+)$/m)?.[1]?.trim();
  // SWPC separates each section's observation, forecast and rationale with blank lines.
  const sections = txt.replaceAll("\r","").split(/^[ABC]\. NOAA .+$/m).slice(1);
  if (!issued || sections.length!==3) throw new Error("Unrecognized SWPC bulletin");
  const rows = sections.map((section,i) => {
    const paras = section.trim().split(/\n\s*\n/);
    const outlook = paras.find(p => p.startsWith("Rationale:"));
    if (!outlook) throw new Error("Missing SWPC outlook");
    return ["Geomagnetic","Solar radiation","Radio blackout"][i]+"  |  "+excerpt(outlook.slice(10),480);
  });
  rows.unshift(compact(sections[0].trim().split(/\n\s*\n/)[0]));
  return {issued,rows};
}

export function feedAddress(value) {
  if (!value?.trim()) return "";
  const url=new URL(value.trim());
  if (url.protocol!=="https:" || url.username || url.password) throw Error("Enter a public HTTPS RSS or Atom feed address.");
  url.hash="";
  return url.href;
}

async function headlines(product, customFeed) {
  const url = product.id===6 ? customFeed : product.id===4 ? "https://www.nasa.gov/news-release/feed/" :
    "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.atom";
  const xml = new DOMParser().parseFromString(await get(url,"text"),"application/xml");
  const root=xml.documentElement.localName, rss=root==="rss";
  if (xml.getElementsByTagName("parsererror").length || (!rss && root!=="feed")) throw new Error("Unrecognized feed");
  const entries = Array.from(xml.getElementsByTagNameNS("*",rss?"item":"entry")).slice(0,6);
  const rows = entries.map(entry => {
    const title = excerpt(entry.getElementsByTagNameNS("*","title")[0]?.textContent,240);
    const stamp = date(entry.getElementsByTagNameNS("*",rss?"pubDate":"updated")[0]?.textContent);
    return title && [stamp?.slice(0,10),title].filter(Boolean).join("  |  ");
  }).filter(Boolean);
  if (!rows.length && (product.id!==5 || entries.length)) throw new Error("Feed contained no readable headlines");
  const result={rows:rows.length ? rows : ["No significant earthquakes listed in the weekly feed."]};
  if (product.id===6) {
    const container=rss ? xml.getElementsByTagName("channel")[0] : xml.documentElement;
    const title=excerpt(Array.from(container.childNodes).find(el=>el.localName==="title")?.textContent,80);
    result.source=[title,new URL(url).hostname].filter(Boolean).join(" / ");
  }
  return result;
}

// Cache complete products so every value and its original observation time stay together.
export async function information(product, zip, storage = localStorage, now = Date.now()) {
  let customFeed="";
  if (product.id===6) {
    try {customFeed=feedAddress(storage.getItem("scribe-info-feed"));} catch {}
    if (!customFeed) return {fetched:now,unavailable:true,rows:["This gateway has no local news feed configured."]};
  }
  const key = product.id+"/"+(customFeed || zip || "")+([7,8].includes(product.id)?"/contours-v2":"");
  let cache = [];
  try { const v=JSON.parse(storage.getItem("scribe-info-v1")); if (Array.isArray(v)) cache=v; } catch {}
  try {
    const location = product.zip ? await zipLocation(zip) : null;
    const grid = product.id===1 || product.id===2 ? await localGrid(location) : location;
    const data = product.id===12 ? await weatherAlerts(get,location,now) : product.id>=7 ? await regionalWeather(get,product,grid,now) : product.id===1 ? await forecast(grid,now) : product.id===2 ? await observationMap(grid,now) :
      product.id===3 ? await spaceWeather() : await headlines(product,customFeed);
    const result = {...data, fetched:now};
    if(result.unavailable)return result;
    try { storage.setItem("scribe-info-v1",JSON.stringify([[key,result],...cache.filter(r=>r[0]!==key)].slice(0,32))); } catch {}
    return result;
  } catch {
    const prior = cache.find(r=>r?.[0]===key)?.[1];
    if (prior && (product.id!==12 || prior.alerts?.length) && now>=prior.fetched && now-prior.fetched<product.hours*hour && (!prior.expires || now<prior.expires))
      return {...prior,cached:true};
    return {fetched:now, unavailable:true, rows:["Source unavailable. No usable cached report. Please request again later."]};
  }
}
