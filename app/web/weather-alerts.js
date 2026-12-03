// The active feed is already spatially filtered by NWS to the ZIP reference point.
import {alertBoundaryChart} from "./weather-charts.js";

const api="https://api.weather.gov";
const zoneURL=/^https:\/\/api\.weather\.gov\/zones\/(?:county|forecast|fire|land|marine|public|coastal|offshore)\/[A-Z]{2}[CZ]\d{3}$/;
const severity=["Extreme","Severe","Moderate","Minor","Unknown"];
const utc=t=>new Date(t).toISOString().slice(0,16).replace("T"," ")+" UTC";
const clean=s=>typeof s==="string"?s.replace(/\s+/g," ").trim():"";

function polygons(geometry) {
  const parts=geometry?.type==="Polygon"?[geometry.coordinates]:
    geometry?.type==="MultiPolygon"?geometry.coordinates:null;
  if(!Array.isArray(parts) || !parts.length || !parts.every(poly=>Array.isArray(poly) && poly.length &&
    poly.every(r=>Array.isArray(r) && r.length>=4 && r.every(p=>Array.isArray(p) &&
      Number.isFinite(p[0]) && Math.abs(p[0])<=180 && Number.isFinite(p[1]) && Math.abs(p[1])<=90) &&
      r[0][0]===r.at(-1)[0] && r[0][1]===r.at(-1)[1])) )return [];
  return parts;
}

async function activeMessages(get,point,now) {
  let url=api+"/alerts/active?point="+point+"&status=actual";
  const pages=new Set(),messages=new Map(),replaced=new Set();
  while(url) {
    if(pages.has(url) || pages.size>=8)throw Error("Incomplete alert feed");
    pages.add(url);
    const feed=await get(url);
    if(feed.type!=="FeatureCollection" || !Array.isArray(feed.features))throw Error("Invalid NWS alert feed");
    for(const f of feed.features) {
      const p=f?.properties;
      if(!p || !p.status)throw Error("Incomplete NWS alert");
      if(p.status!=="Actual")continue;
      const id=p.id || f.id;
      if(!id || !Number.isFinite(Date.parse(p.sent)))throw Error("Missing alert identity or issue time");
      if(p.messageType==="Update" || p.messageType==="Cancel") {
        for(const ref of p.references || [])for(const key of [ref.identifier,ref["@id"]])if(key)replaced.add(key);
      }
      if(p.messageType==="Cancel")continue;
      if(!["Alert","Update"].includes(p.messageType))continue;
      if(!p.event || !Number.isFinite(Date.parse(p.expires)))throw Error("Incomplete active alert");
      const end=Math.min(Date.parse(p.expires),Number.isFinite(Date.parse(p.ends))?Date.parse(p.ends):Infinity);
      if(end<=now)continue;
      messages.set(id,{f,p,end});
    }
    const next=feed.pagination?.next;
    if(next) {
      const parsed=new URL(next);
      if(parsed.origin!==api || parsed.pathname!=="/alerts/active" || parsed.username || parsed.password)
        throw Error("Invalid alert feed continuation");
    }
    url=next;
  }
  const rank=p=>severity.includes(p.severity)?severity.indexOf(p.severity):severity.length;
  return [...messages.values()].filter(({f,p})=>![p.id,f.id].some(id=>replaced.has(id)))
    .sort((a,b)=>rank(a.p)-rank(b.p) || Date.parse(b.p.sent)-Date.parse(a.p.sent));
}

export async function weatherAlerts(get,grid,now) {
  const point=grid.lat.toFixed(4)+","+grid.lon.toFixed(4);
  const messages=await activeMessages(get,point,now);
  const reports=[],zoneCache=new Map();
  let pointInfo;
  for(const {f,p} of messages) {
    let shapes=polygons(f.geometry), boundary="NWS-issued alert polygon";
    if(!shapes.length) {
      boundary="Boundary unavailable.";
      if(f.geometry==null && Array.isArray(p.affectedZones) && p.affectedZones.length) {
        const zones=[...new Set(p.affectedZones)];
        let urls=zones.filter(url=>typeof url==="string" && zoneURL.test(url));
        // Widespread alerts can name hundreds of zones. In that case show the affected
        // zones NWS identifies for this point and state the geographic scope explicitly.
        if(urls.length>32) {
          pointInfo??=await get(api+"/points/"+point).catch(()=>({}));
          const local=pointInfo.properties || {};
          urls=urls.filter(url=>[local.forecastZone,local.county,local.fireWeatherZone].includes(url));
        }
        let mapped=0;
        for(let i=0;i<urls.length;i+=4) {
          const batch=await Promise.all(urls.slice(i,i+4).map(url=>{
            if(!zoneCache.has(url))zoneCache.set(url,get(url).then(zone=>polygons(zone.geometry)).catch(()=>[]));
            return zoneCache.get(url);
          }));
          for(const parts of batch)if(parts.length){shapes.push(...parts);mapped++;}
        }
        boundary=mapped===zones.length?"Official NWS county / zone boundaries":
          mapped?"Partial boundary. Mapped "+mapped+" of "+zones.length+" listed zones.":"Zone boundaries unavailable.";
      }
    }
    const style=/\bwarning\b/i.test(p.event)?"warning":/\bwatch\b/i.test(p.event)?"watch":
      /\badvisory\b/i.test(p.event)?"advisory":"otherAlert";
    const chart=shapes.length?alertBoundaryChart(grid,shapes,style,f.geometry==null):null;
    reports.push({event:p.event,severity:p.severity || "Unknown",sender:clean(p.senderName) || "National Weather Service",
      sent:utc(Date.parse(p.sent)),expires:utc(Date.parse(p.expires)),
      onset:Number.isFinite(Date.parse(p.onset))?utc(Date.parse(p.onset)):null,
      ends:Number.isFinite(Date.parse(p.ends))?utc(Date.parse(p.ends)):null,
      area:clean(p.areaDesc),instruction:clean(p.instruction),summary:clean(p.description) || clean(p.headline),
      boundary:chart?boundary:"Boundary unavailable.",chart});
  }
  const rows=reports.length?[]:["NWS listed no active alerts for this ZIP reference point at "+utc(now)+"."];
  return {place:grid.place,alerts:reports,rows,expires:Math.min(now+5*60000,...messages.map(m=>m.end))};
}
