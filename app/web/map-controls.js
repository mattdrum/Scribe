import {mapStyle,mapTypes,setMapStyle,topographic} from "./map-types.js";

// Both editors use the same controls and encoded settings.
export function mapControls(host,apply) {
  host.innerHTML=`<summary>Map type and settings</summary>
    <div data-frames><label>Map frame <select name="mapFrame"></select></label></div>
    <label>Map type <select name="mapType"></select></label>
    <fieldset data-custom hidden disabled><legend>Custom map settings</legend>
      <label>Basemap <select name="base"><option value="0">None</option><option value="2">Natural Earth</option><option value="1">USGS topographic</option><option value="3">USGS aerial imagery</option><option value="4">OpenStreetMap</option><option value="5">OpenTopoMap</option></select></label>
      <label>Projection <select name="projection"><option value="0">Equirectangular</option><option value="1">Web Mercator</option><option value="2" hidden>Azimuthal equidistant</option></select></label>
      <label><input type="checkbox" name="grid"> Latitude and longitude grid</label>
      <label><input type="checkbox" name="border"> Frame border</label>
      <label><input type="checkbox" name="states"> State lines and labels</label>
      <label><input type="checkbox" name="counties"> County lines and labels</label>
      <label><input type="checkbox" name="cities"> Cities and towns</label>
    </fieldset><button type="button" data-apply></button><p role="status"></p>`;
  const get=name=>host.querySelector('[name="'+name+'"]');
  const picker=get("mapFrame"),choice=get("mapType"),custom=host.querySelector("[data-custom]");
  const button=host.querySelector("button"),status=host.querySelector('[role="status"]');
  let frames=[],doc,editable=false;
  const current=()=>frames[Number(picker.value) || 0];
  function controls(){
    custom.hidden=choice.value!=="custom";
    custom.disabled=custom.hidden || !editable;
    choice.disabled=!editable;
    button.disabled=!editable || choice.value==="original";
  }
  function show(){
    const frame=current(),style=frame?mapStyle(frame):topographic;
    choice.replaceChildren();
    const entries=mapTypes.filter(type=>!type.product || type.key===style.key);
    if(style.key==="original")entries.unshift(style);
    // An azimuthal frame stores a centre and radius in place of rectangular bounds.
    for(const entry of entries.filter(t=>style.projection!==2 || t.key===style.key))
      choice.add(new Option(entry.name,entry.key));
    choice.add(new Option("Custom","custom")); choice.value=style.key;
    get("base").value=String(style.base&15);
    for(const option of get("projection").options)option.disabled=option.hidden=(style.projection===2)!==(option.value==="2");
    get("projection").value=String(style.projection);
    get("grid").checked=Boolean(style.base&16);get("border").checked=!(style.base&32);
    for(const [i,name] of ["states","counties","cities"].entries())get(name).checked=Boolean(style.guides&(1<<i));
    button.textContent=frame?"Apply map type":"Add map";
    controls();
  }
  picker.onchange=show;
  choice.onchange=controls;
  button.onclick=()=>{
    if(!editable || choice.value==="original")return;
    const settings={projection:Number(get("projection").value),
      base:Number(get("base").value) | (get("grid").checked?16:0) | (get("border").checked?0:32),
      guides:Number(get("states").checked) | (Number(get("counties").checked)<<1) | (Number(get("cities").checked)<<2)};
    apply(current(),frame=>setMapStyle(frame,choice.value,settings));
  };
  return (document,canEdit)=>{
    const same=doc===document,previous=Number(picker.value)||0;
    doc=document;editable=Boolean(document && canEdit);
    frames=(document?.chunks || []).filter(c=>c.type==="D").flatMap(c=>(c.ops || []).filter(op=>op[0]==="MAPVIEW"));
    picker.replaceChildren(...frames.map((frame,i)=>new Option((i+1)+" · "+mapStyle(frame).name,String(i))));
    picker.selectedIndex=same?Math.min(previous,frames.length-1):0;
    host.querySelector("[data-frames]").hidden=frames.length<2;
    const typeOnly=!frames.length && document?.chunks?.find(c=>c.type==="x" && c.ext_id===70);
    const bulletin=typeOnly && mapTypes.find(t=>t.id===parseInt(typeOnly.data?.$hex,16));
    if(bulletin){
      choice.replaceChildren(new Option(bulletin.name,bulletin.key));
      choice.disabled=true;custom.hidden=custom.disabled=true;button.hidden=true;
      status.textContent="This reply identifies the map type and contains no map geometry.";
      return;
    }
    button.hidden=false;
    status.textContent=editable?"":"Open the drawing in the editor to change its map.";
    show();
  };
}
