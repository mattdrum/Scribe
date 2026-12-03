import types from "./map-types.json" with {type:"json"};

export const mapTypes=types;
export const topographic=types.find(type=>type.key==="topographic");
export function weatherMapType(product) {
  return types.find(type=>type.product===product);
}

export function mapStyle(frame) {
  const [projection,code]=frame.slice(8,10);
  const preset=types.find(type=>type.id===code);
  if(preset)return preset;
  const custom=code>=64 && code<128;
  return {key:custom?"custom":"original",name:custom?"Custom":code>=128?"Unknown map type":"Legacy map",
    projection:custom?projection&3:projection,base:code&63,guides:custom?(projection>>2)&7:0};
}

// A map's coordinates and drawing ops are independent of its style.
export function setMapStyle(frame,key,settings) {
  const preset=types.find(type=>type.key===key);
  if(preset) {
    frame[8]=preset.projection;
    frame[9]=preset.id;
  } else if(key==="custom") {
    frame[8]=settings.projection | (settings.guides<<2);
    frame[9]=64 | settings.base;
  } else throw Error("Choose a known map type or Custom.");
}

// A newly edited copy makes previously untyped frames explicit. The untouched
// received bytes and unknown future type codes remain available for forwarding.
export function typeLegacyFrames(document) {
  function visit(ops) {
    for(const op of ops || []) {
      if(op[0]==="MAPVIEW" && op[9]<64 && op[8]<=2 && (op[9]&15)<=2)
        op[9]|=64;
      if(["SYMDEF","REPEAT","PATTERN"].includes(op[0]))visit(op.at(-1));
    }
  }
  for(const chunk of document.chunks || [])visit(chunk.ops);
}
