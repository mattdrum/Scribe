// Coordinates in source data and intermediate geometry are [longitude, latitude].
const hour = 3600000;
const service = "https://mapservices.weather.noaa.gov/vector/rest/services/";
const width = 760, height = 350;
const e5 = n => Math.round(n * 100000);
const utc = t => new Date(t).toISOString().slice(0,16).replace("T"," ")+" UTC";
const inchart = ([x,y], b) => x>=b.west && x<=b.east && y>=b.south && y<=b.north;

const styles = {
  COLD:["Cold front","#215ca1"], WARM:["Warm front","#b32626"], STNRY:["Stationary front","#89406d"],
  OCFNT:["Occluded front","#663d94"], TROF:["Trough","#8b561c"], DRY:["Dryline","#866000"],
  pressure:["Sea-level pressure (hPa)","#47565b"], temperature:["Temperature (F)","#a93719"],
  rain:["Rain","#278745"], storms:["Showers / thunderstorms","#c27200"], mixed:["Rain / snow","#b25698"],
  snow:["Snow","#337ac3"], freezing:["Freezing rain possible","#823db6"],
  warning:["Warning boundary","#a82635"],watch:["Watch boundary","#8b4a0a"],
  advisory:["Advisory boundary","#6246a2"],otherAlert:["Alert boundary","#176384"],
};
const frontKeys = ["COLD","WARM","STNRY","OCFNT","TROF","DRY"];
const styleKeys=Object.keys(styles);

async function query(get, layer, options) {
  const params=new URLSearchParams({f:"geojson",where:"1=1",outSR:"4326",...options});
  const result=await get(service+layer+"/query?"+params);
  if (result.type!=="FeatureCollection" || !Array.isArray(result.features) ||
      result.exceededTransferLimit || result.properties?.exceededTransferLimit) throw Error("Incomplete NOAA chart layer");
  return result.features;
}

function frame(grid) {
  const span=3*width/height/Math.cos(grid.lat*Math.PI/180);
  return {west:grid.lon-span,east:grid.lon+span,north:grid.lat+3,south:grid.lat-3};
}

// Clip each segment to the requested region, including those with both endpoints outside it.
function clip(a,b,box) {
  let lo=0,hi=1;
  const dx=b[0]-a[0],dy=b[1]-a[1];
  for(const [p,q] of [[-dx,a[0]-box.west],[dx,box.east-a[0]],[-dy,a[1]-box.south],[dy,box.north-a[1]]]) {
    if(!p && q<0)return null;
    if(p<0)lo=Math.max(lo,q/p);
    if(p>0)hi=Math.min(hi,q/p);
  }
  if(lo>=hi)return null;
  return [[a[0]+lo*dx,a[1]+lo*dy],[a[0]+hi*dx,a[1]+hi*dy]];
}
const key=p=>p.map(v=>Math.round(v*100000)).join(",");
function clipLine(points,box) {
  const paths=[];
  for(let i=1;i<points.length;i++) {
    const segment=clip(points[i-1],points[i],box);
    if(!segment || key(segment[0])===key(segment[1]))continue;
    const last=paths.at(-1);
    if(last && key(last.at(-1))===key(segment[0]))last.push(segment[1]);
    else paths.push(segment);
  }
  return paths;
}

async function analysis(get, chart, now) {
  const catalog=await get("https://api.weather.gov/products/types/COD");
  const entry=catalog["@graph"]?.filter(p=>p.issuingOffice==="KWBC" && p.wmoCollectiveId==="ASUS02" && /^[\da-f-]{36}$/i.test(p.id))
    .sort((a,b)=>Date.parse(b.issuanceTime)-Date.parse(a.issuanceTime))[0];
  if(!entry)throw Error("Missing WPC analysis");
  const {productText}=await get("https://api.weather.gov/products/"+entry.id);
  const valid=productText.match(/^VALID (\d\d)(\d\d)(\d\d)Z/m);
  if(!valid)throw Error("Missing WPC valid time");
  const year=new Date(entry.issuanceTime).getUTCFullYear();
  const stamp=[year-1,year,year+1].map(y=>Date.UTC(y,+valid[1]-1,+valid[2],+valid[3]))
    .sort((a,b)=>Math.abs(now-a)-Math.abs(now-b))[0];
  if(stamp>now || now-stamp>=9*hour)throw Error("Expired WPC analysis");
  const coord=s=>/^\d{7}$/.test(s) ? [-Number(s.slice(3))/10,Number(s.slice(0,3))/10] : null;
  const records=productText.replaceAll("\r","").replace(/\n[ \t]*(?=\d+(?: |\n|$))/g," ").split("\n");
  if(!records.some(line=>line.startsWith("HIGHS ")) || !records.some(line=>line.startsWith("LOWS ")))throw Error("Incomplete WPC analysis");
  for(const line of records) {
    const [kind,...tokens]=line.trim().split(/\s+/);
    if(kind==="HIGHS" || kind==="LOWS") {
      for(let i=0;i+1<tokens.length;i+=2) {
        const p=coord(tokens[i+1]);
        if(p && inchart(p,chart.box))chart.marks.push({p,label:kind[0]+" "+tokens[i],style:kind==="HIGHS"?"COLD":"WARM"});
      }
    } else if(frontKeys.includes(kind)) {
      for(const points of clipLine(tokens.map(coord).filter(Boolean),chart.box))
        chart.lines.push({style:kind,points,label:{COLD:"Cold",WARM:"Warm",STNRY:"Stationary",OCFNT:"Occluded",TROF:"Trough",DRY:"Dryline"}[kind]});
    }
  }
  return stamp;
}

// Observation support is the convex hull of the reporting network, further limited by
// distance and a local quorum. A station on the far side of a grid line can support
// both neighboring cells. Distance weights taper to zero at the search radius.
function stationHull(stations) {
  const points=stations.map(s=>s.p).sort((a,b)=>a[0]-b[0] || a[1]-b[1]);
  const turn=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  function half(sequence) {
    const result=[];
    for(const p of sequence) {
      while(result.length>=2 && turn(result.at(-2),result.at(-1),p)<=0)result.pop();
      result.push(p);
    }
    result.pop();
    return result;
  }
  const polygon=[...half(points),...half(points.reverse())];
  return p=>polygon.length>=3 && polygon.every((a,i)=>turn(a,polygon[(i+1)%polygon.length],p)>=-1e-9);
}

// Remove points less than one display pixel from a straight chord. Endpoints and
// closed-ring topology are retained so simplification cannot disconnect neighbors.
function simplify(points,box) {
  if(points.length<=3)return points;
  const sx=width/(box.east-box.west),sy=height/(box.north-box.south);
  const keep=new Set([0,points.length-1]);
  const ranges=[[0,points.length-1]];
  while(ranges.length) {
    const [i,j]=ranges.pop(),a=points[i],b=points[j];
    const dx=(b[0]-a[0])*sx,dy=(b[1]-a[1])*sy,den=dx*dx+dy*dy;
    let best=1,split=-1;
    for(let k=i+1;k<j;k++) {
      const x=(points[k][0]-a[0])*sx,y=(points[k][1]-a[1])*sy;
      const t=den?Math.max(0,Math.min(1,(x*dx+y*dy)/den)):0;
      const distance=(x-t*dx)**2+(y-t*dy)**2;
      if(distance>best){best=distance;split=k;}
    }
    if(split!==-1){keep.add(split);ranges.push([i,split],[split,j]);}
  }
  if(points[0]===points.at(-1) && keep.size<4)return points;
  return [...keep].sort((a,b)=>a-b).map(i=>points[i]);
}

function contourLines(stations,box,field,interval) {
  const cols=32,rows=20,cos=Math.cos((box.north+box.south)*Math.PI/360);
  const inside=stationHull(stations);
  const radius=2.5; // about 278 km in the local equirectangular frame
  function sample(p) {
    if(!inside(p))return null;
    let count=0,weighted=0,total=0,exact=null;
    for(const s of stations) {
      const d=Math.hypot((s.p[0]-p[0])*cos,s.p[1]-p[1]);
      if(d>=radius)continue;
      count++;
      if(d<1e-6){exact=s[field];continue;}
      const weight=(1/d-1/radius)**2;
      weighted+=weight*s[field];total+=weight;
    }
    return count>=3?(exact ?? weighted/total):null;
  }
  const dx=(box.east-box.west)/cols,dy=(box.north-box.south)/rows;
  const grid=Array.from({length:rows+1},(_,j)=>Array.from({length:cols+1},(_,i)=>{
    const p=[box.west+i*dx,box.south+j*dy];
    return {p,v:sample(p),id:j*(cols+1)+i};
  }));
  const levels=new Map(),gaps=[];
  let covered=0;
  for(let j=0;j<rows;j++) {
    let gap=null;
    for(let i=0;i<cols;i++) {
      const a=grid[j][i],b=grid[j][i+1],c=grid[j+1][i+1],d=grid[j+1][i];
      if([a,b,c,d].some(n=>n.v===null)) {
        if(!gap){gap=[a.p,c.p];gaps.push(gap);} else gap[1]=c.p;
        continue;
      }
      gap=null;
      covered++;
      for(const tri of [[a,b,c],[a,c,d]]) {
        const values=tri.map(n=>n.v);
        const tie=1e-8;
        const first=Math.ceil((Math.min(...values)-tie)/interval)*interval;
        for(let level=first;level<=Math.max(...values)-tie;level+=interval) {
          // A consistent tie break at exact observations avoids zero-length branches.
          const target=level+tie;
          const edges=[];
          for(let k=0;k<3;k++) {
            const u=tri[k],v=tri[(k+1)%3];
            if((u.v<target)===(v.v<target))continue;
            edges.push(u.id<v.id?[u,v]:[v,u]);
          }
          if(edges.length!==2)continue;
          if(!levels.has(level))levels.set(level,new Map());
          const graph=levels.get(level);
          const nodes=edges.map(([u,v])=>{
            const id=u.id+"/"+v.id;
            if(!graph.has(id)) {
              const f=(target-u.v)/(v.v-u.v);
              graph.set(id,{p:u.p.map((x,k)=>x+f*(v.p[k]-x)),neighbors:[]});
            }
            return graph.get(id);
          });
          nodes[0].neighbors.push(nodes[1]);nodes[1].neighbors.push(nodes[0]);
        }
      }
    }
  }
  const lines=[];
  for(const [level,graph] of levels) {
    const used=new Set();
    // Open contours start at their boundary. Remaining components are closed rings.
    const nodes=[...graph.values()];
    for(const start of [...nodes.filter(n=>n.neighbors.length===1),...nodes]) {
      if(used.has(start))continue;
      const points=[];
      let current=start,previous=null;
      while(current && !used.has(current)) {
        used.add(current);
        points.push(current.p);
        const next=current.neighbors.find(n=>n!==previous);
        previous=current;current=next;
      }
      if(current===start)points.push(start.p);
      if(points.length>=2)lines.push({style:field,level,points:simplify(points,box),
        label:level+(field==="temperature"?" F":" hPa")});
    }
  }
  return {lines,covered,gaps};
}

async function observed(get,chart,field,now) {
  const b=chart.box;
  const features=await query(get,"obs/surface_obs/MapServer/50",{outFields:"timeobs,temperature,sealevelpress,stationname",
    geometry:[b.west-4,b.south-3,b.east+4,b.north+3].join(","),inSR:"4326",geometryType:"esriGeometryEnvelope"});
  const stations=new Map();
  for(const {properties:r,geometry} of features) {
    if(!r || !Number.isFinite(r.timeobs) || r.timeobs>now || now-r.timeobs>=3*hour || geometry?.type!=="Point")continue;
    const value=field==="temperature"?r.temperature:r.sealevelpress;
    const [low,high]=field==="temperature"?[-120,150]:[850,1100];
    if(!Number.isFinite(value) || value<low || value>high)continue;
    if(stations.get(r.stationname)?.time>=r.timeobs)continue;
    stations.set(r.stationname,{p:geometry.coordinates,[field]:value,time:r.timeobs});
  }
  const used=[...stations.values()];
  const result=contourLines(used,b,field,field==="temperature"?5:4);
  if(!result.covered)throw Error("Insufficient recent station coverage");
  chart.lines.push(...result.lines);
  if(field==="temperature")chart.gaps=result.gaps;
  return {count:used.length,first:Math.min(...used.map(s=>s.time)),last:Math.max(...used.map(s=>s.time)),contours:result.lines.length};
}

// Clip each source ring to the chart rectangle in geographic coordinates.
function clipRing(source,box) {
  let ring=source;
  for(const [axis,edge,side] of [[0,box.west,1],[0,box.east,-1],[1,box.south,1],[1,box.north,-1]]) {
    const input=ring;
    ring=[];
    if(!input.length)break;
    let prev=input.at(-1);
    for(const p of input) {
      const inside=(p[axis]-edge)*side>=0;
      if(inside!==((prev[axis]-edge)*side>=0)) {
        const t=(edge-prev[axis])/(p[axis]-prev[axis]);
        ring.push(prev.map((v,i)=>i===axis?edge:v+t*(p[i]-v)));
      }
      if(inside)ring.push(p);
      prev=p;
    }
  }
  return ring.filter((p,i)=>key(p)!==key(ring[(i+ring.length-1)%ring.length]));
}
function signedArea(ring) {
  return ring.reduce((sum,p,i)=>{
    const q=ring[(i+1)%ring.length];
    return sum+p[0]*q[1]-q[0]*p[1];
  },0)/2;
}
function weatherAreas(chart,regions) {
  for(const {style,polygons} of regions)for(const polygon of polygons) {
    const outer=clipRing(polygon[0],chart.box);
    const area=signedArea(outer);
    if(outer.length<3 || Math.abs(area)<1e-6)continue;
    const points=[...outer,outer[0]];
    for(const hole of polygon.slice(1)) {
      const ring=clipRing(hole,chart.box), innerArea=signedArea(ring);
      if(ring.length<3 || Math.abs(innerArea)<1e-6)continue;
      // A retraced, unstroked bridge lets one filled GEOPATH retain the interior hole.
      if(Math.sign(innerArea)===Math.sign(area))ring.reverse();
      points.push(...ring,ring[0],outer[0]);
    }
    chart.areas.push({style,points});
  }
}
// Fit the issued geometry and the ZIP reference point into one north-up map.
export function alertBoundaryChart(grid,polygons,style,zoneBased) {
  const center=[grid.lon,grid.lat], cos=Math.max(.05,Math.cos(grid.lat*Math.PI/180));
  let west=grid.lon,east=west,south=grid.lat,north=south;
  const local=polygons.map(poly=>poly.map(ring=>ring.map(([lon,lat])=>{
    const x=grid.lon+((lon-grid.lon+540)%360)-180;
    west=Math.min(west,x);east=Math.max(east,x);south=Math.min(south,lat);north=Math.max(north,lat);
    return [x,lat];
  })));
  const h=Math.max(.06,(north-south)*1.12,(east-west)*cos*height/width*1.12);
  const w=h*width/height/cos, x=(west+east)/2,y=(south+north)/2;
  const box={west:x-w/2,east:x+w/2,north:y+h/2,south:y-h/2};
  const chart={box,center,areas:[],marks:[],lines:[],precision:zoneBased?3:0};
  for(const polygon of local) {
    const rings=polygon.map(ring=>{
      ring[ring.length-1]=ring[0];
      return zoneBased?simplify(ring,box):ring;
    });
    weatherAreas(chart,[{style,polygons:[rings]}]);
    for(const points of rings)chart.lines.push({style,points});
  }
  return chart;
}

async function outlook(get,chart,day,now) {
  const layers=[[4,"rain"],[3,"storms"],[6,"snow"],[5,"mixed"],[10,"freezing"]];
  const issues=[],validities=new Set();
  const regions=await Promise.all(layers.map(async([base,style])=>{
    const features=await query(get,"outlooks/natl_fcst_wx_chart/MapServer/"+(base+12*(day-1)),{
      outFields:"idp_filedate,popupconte",maxAllowableOffset:"0.08",geometryPrecision:"2"});
    const polygons=[];
    for(const {geometry,properties} of features) {
      if(!Number.isFinite(properties?.idp_filedate) || now-properties.idp_filedate>=36*hour || properties.idp_filedate>now+hour)
        throw Error("Stale WPC forecast");
      const valid=properties.popupconte?.match(/Valid through:\s*([^<]+)/i)?.[1]?.trim();
      if(!valid)throw Error("Missing WPC forecast validity");
      validities.add(valid);issues.push(properties.idp_filedate);
      if(geometry?.type==="Polygon")polygons.push(geometry.coordinates);
      else if(geometry?.type==="MultiPolygon")polygons.push(...geometry.coordinates);
      else if(geometry)throw Error("Unrecognized WPC forecast geometry");
    }
    return {style,polygons};
  }));
  if(validities.size!==1 || !issues.length)throw Error("Inconsistent WPC forecast validity");
  const [valid]=validities;
  const through=valid.match(/([A-Z][a-z]{2}) (\d{1,2}) (\d{4})$/);
  if(!through)throw Error("Unknown WPC forecast date");
  // WPC national day charts run to 12 UTC on the stated morning.
  const expires=Date.parse(through[1]+" "+through[2]+" "+through[3]+" 12:00:00 GMT");
  if(!Number.isFinite(expires) || expires<=now)throw Error("Expired WPC forecast");
  weatherAreas(chart,regions);
  return {issued:utc(Math.max(...issues)),expires,rows:["Forecast valid through "+valid+" (12 UTC).",
    "Shading follows the WPC forecast polygons.",
    ...(chart.areas.length?[]:["No listed precipitation area intersects this region."])]};
}

export async function regionalWeather(get,product,grid,now) {
  if(grid.lat<24 || grid.lat>50 || grid.lon < -125 || grid.lon > -66)
    return {place:grid.place,unavailable:true,rows:["This regional chart covers the contiguous United States."]};
  const chart={box:frame(grid),center:[grid.lon,grid.lat],lines:[],marks:[],areas:[]};
  let data;
  if(product.id===7) {
    const stamp=await analysis(get,chart,now);
    const rows=["WPC surface analysis valid "+utc(stamp)+". Front positions and pressure centers are analyzed."];
    let expires=stamp+9*hour;
    try {
      const obs=await observed(get,chart,"pressure",now);
      rows.push("4 hPa isobars interpolated from "+obs.count+" stations, "+utc(obs.first)+" to "+utc(obs.last)+".");
      expires=Math.min(expires,obs.first+3*hour);
    } catch { rows.push("Isobars unavailable. Regional pressure coverage is insufficient or the station source is offline."); }
    data={rows,expires};
  } else if(product.id===8) {
    const obs=await observed(get,chart,"temperature",now);
    data={rows:["5 F isotherms interpolated from "+obs.count+" reporting stations.",
      "Observations from "+utc(obs.first)+" to "+utc(obs.last)+".",
      ...(!obs.contours?["No 5 F contour crosses the supported area."]:[]),
      ...(chart.gaps.length?["Hatching marks insufficient observation coverage."]:[])],expires:obs.first+3*hour};
  } else data=await outlook(get,chart,product.id-8,now);
  return {...data,place:grid.place,chart};
}

// Place conventional teeth and semicircles along the WPC path in its published order.
// Positive cross-track is left of the directed path in geographic (north-up) space.
function frontSymbols(ops,line,b,y,paint) {
  const xy=([lon,lat])=>[20+width*(lon-b.west)/(b.east-b.west),y+height*(b.north-lat)/(b.north-b.south)];
  let next=18,offset=0,index=0;
  for(let i=1;i<line.points.length;i++) {
    const a=xy(line.points[i-1]),c=xy(line.points[i]);
    const dx=c[0]-a[0],dy=c[1]-a[1],length=Math.hypot(dx,dy);
    while(next<offset+length) {
      const fraction=(next-offset)/length;
      const x=Math.round(a[0]+dx*fraction),cy=Math.round(a[1]+dy*fraction);
      const stationary=line.style==="STNRY";
      const warm=line.style==="WARM" || ((stationary || line.style==="OCFNT") && index%2===1);
      const color=stationary?(warm?"WARM":"COLD"):line.style;
      if(x>27 && x<20+width-7 && cy>y+7 && cy<y+height-7) {
        const angle=Math.round(Math.atan2(dy,dx)*512/Math.PI)+(stationary && warm?512:0);
        ops.push(["PUSH"],["TRANSLATE",x,cy],["ROTATE",angle],["STROKE",0],["FILL",paint(color)],
          ["USE",warm?2:1,[0,0],16],["POP"]);
      }
      index++;next+=42;
    }
    offset+=length;
  }
}

export function drawWeatherChart(ops,y,chart) {
  const b=chart.box;
  ops.push(["PUSH"],["TCOLOR",0],["MAPVIEW",[20,y],width,height,e5(b.north),e5(b.west),e5(b.south),e5(b.east),0,18],
    ["MOPT",1,1,0],["MLAYER",11,0,0],["TSIZE",11]);
  const paint=style=>41+styleKeys.indexOf(style);
  const used=new Set([...chart.areas,...chart.lines,...chart.marks].map(f=>f.style));
  if(used.has("STNRY")){used.add("WARM");used.add("COLD");}
  for(const name of used) {
    const hex=styles[name][1];
    ops.push(["COLOR",paint(name)-1,...[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16))]);
  }
  ops.push(["PUSH"],["ALPHA",118],["STROKE",0]);
  const precision=chart.precision ?? 8, step=2**precision;
  const chain=points=>[precision,points.map(([lon,lat])=>[Math.round(e5(lat)/step)*step,Math.round(e5(lon)/step)*step])];
  for(const area of chart.areas)
    ops.push(["FILL",paint(area.style)],["GEOPATH",3,chain(area.points)]);
  if(chart.gaps?.length) {
    ops.push(["HATCH",60,2,8,2,1,0],["FILL",61]);
    for(const [[w,s],[e,n]] of chart.gaps)
      ops.push(["GEOPATH",3,chain([[w,s],[e,s],[e,n],[w,n]])]);
  }
  ops.push(["POP"],["FILL",0]);
  const decorated=new Set(["COLD","WARM","STNRY","OCFNT"]);
  if(chart.lines.some(line=>decorated.has(line.style))) {
    ops.push(["SYMDEF",1,[["POLYGON",[[-5,0],[0,-7],[5,0]]]]],
      ["SYMDEF",2,[["POLYGON",[[-6,0],[-5,-3],[-3,-5],[0,-6],[3,-5],[5,-3],[6,0]]]]]);
  }
  const temperatureColors=new Map();
  const levelColors=["#34356e","#443d88","#554597","#4e58a1","#3a6b9a","#227d8c",
    "#167d79","#437d56","#776c26","#a15420","#b03e27","#a73243","#963752"];
  function linePaint(line) {
    if(line.style!=="temperature")return paint(line.style);
    const index=Math.max(0,Math.min(levelColors.length-1,Math.round((line.level-15)/5)));
    const slot=70+index;
    if(!temperatureColors.has(slot)) {
      const hex=levelColors[index];
      ops.push(["COLOR",slot,...[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16))]);
      temperatureColors.set(slot,true);
    }
    return slot+1;
  }
  const labels=new Map();
  for(const line of chart.lines) {
    ops.push(["STROKE",linePaint(line)],["WIDTH",frontKeys.includes(line.style)?5:line.style==="temperature"?4:2],["GEOPATH",0,chain(line.points)]);
    if(decorated.has(line.style))frontSymbols(ops,line,b,y,paint);
    if(line.label && !frontKeys.includes(line.style)) {
      const lengths=line.points.slice(1).map((p,i)=>Math.hypot(
        width*(p[0]-line.points[i][0])/(b.east-b.west),height*(p[1]-line.points[i][1])/(b.north-b.south)));
      const length=lengths.reduce((sum,n)=>sum+n,0);
      let half=length/2,mid=line.points[0];
      for(let i=0;i<lengths.length;i++) {
        if(half<=lengths[i] && lengths[i]>0) {
          mid=line.points[i].map((v,k)=>v+(line.points[i+1][k]-v)*half/lengths[i]);
          break;
        }
        half-=lengths[i];
      }
      if(!labels.has(line.label))labels.set(line.label,[]);
      labels.get(line.label).push({line,mid,length});
    }
  }
  function mark(p,text,color) {
    ops.push(["TCOLOR",color],["STROKE",color],["GEOMARK",e5(p[1]),e5(p[0]),0,text]);
  }
  ops.push(["STROKE",1],["TCOLOR",1],["MNORTH",3,18]);
  const frontLegend=frontKeys.filter(kind=>chart.lines.some(line=>line.style===kind));
  if(!frontLegend.length)ops.push(["MSCALE",0,0]);
  for(const m of chart.marks)mark(m.p,m.label,paint(m.style));
  mark(chart.center,"ZIP",1);
  for(const group of labels.values()) {
    group.sort((a,b)=>b.length-a.length);
    for(const [i,item] of group.entries())
      if(i===0 || item.length>78)mark(item.mid,item.line.label,linePaint(item.line));
  }
  ops.push(["MLAYER",11,2,1],["POP"]);
  const legendY=y+height+24;
  const entries=[...frontLegend,...new Set(chart.areas.map(a=>a.style))];
  entries.forEach((name,i)=>{
    const col=i%2, row=Math.floor(i/2);
    const x=20+col*370,baseline=legendY+row*22;
    ops.push(["FILL",paint(name)],["STROKE",0]);
    if(frontKeys.includes(name)) {
      ops.push(["RECT",[x,baseline-5],30,2]);
      if(decorated.has(name)) {
        const warm=name==="WARM" || name==="STNRY";
        ops.push(["FILL",paint(name==="STNRY"?"COLD":name)],["USE",name==="WARM"?2:1,[x+8,baseline-4],16],
          ["FILL",paint(name==="STNRY"?"WARM":name)]);
        if(name==="STNRY")ops.push(["PUSH"],["TRANSLATE",x+22,baseline-4],["ROTATE",512],["USE",2,[0,0],16],["POP"]);
        else ops.push(["USE",warm || name==="OCFNT"?2:1,[x+22,baseline-4],16]);
      }
    } else ops.push(["RECT",[x,baseline-12],24,12]);
    ops.push(["TEXT",[x+39,baseline],styles[name][0]]);
  });
  return legendY+Math.ceil(entries.length/2)*22+8;
}
