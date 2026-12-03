//! Installed flag artwork. Private USE IDs keep their original meaning without this pack's pin.
use serde_json::{json, Value};
use std::{collections::HashMap, io::Read, sync::{Arc, Mutex, OnceLock}};

pub fn pin() -> Value { json!(["REQLIB",13,1,{"$hex":"44a29b42"}]) }

const STATE_FIRST: u64 = 20710;
const STATE_LAST: u64 = 20760;
pub fn state_pin() -> Value { json!(["REQLIB",15,1,{"$hex":"6f9449b1"}]) }

pub fn is_state(id: u64) -> bool { (STATE_FIRST..=STATE_LAST).contains(&id) }

type Body = Arc<Vec<Value>>;

fn inflate(bytes: &[u8]) -> Vec<u8> {
    let mut raw = Vec::new();
    brotli::Decompressor::new(bytes, 4096).read_to_end(&mut raw).expect("installed flags");
    raw
}

fn countries() -> &'static HashMap<u64, Body> {
    static FLAGS: OnceLock<HashMap<u64, Body>> = OnceLock::new();
    FLAGS.get_or_init(|| {
        let bytes = include_bytes!("../../../scribe/lib/flags-v1.json.br");
        let bodies: HashMap<u64,Vec<Value>> = serde_json::from_slice(&inflate(bytes)).expect("flag symbols");
        bodies.into_iter().map(|(id, body)| (id, Arc::new(body))).collect()
    })
}

fn known(id: u64) -> bool {
    is_state(id) || ((20000..=20708).contains(&id) && countries().contains_key(&id))
}

pub fn symbol(id: u64, country_pin: bool, state_pin: bool) -> Option<Body> {
    if !is_state(id) {
        return (country_pin && (20000..=20708).contains(&id)).then(|| countries().get(&id).cloned()).flatten();
    }
    if !state_pin { return None; }
    // Keep just the last state's detailed artwork hot while the editor repaints it.
    static CACHE: Mutex<Option<(u64, Body)>> = Mutex::new(None);
    let mut cache = CACHE.lock().expect("state flag cache");
    if let Some((cached, body)) = cache.as_ref() {
        if *cached == id { return Some(body.clone()); }
    }
    let bytes = include_bytes!("../../../scribe/lib/us-state-flags-v1.pack");
    let i = (id - STATE_FIRST) as usize * 4;
    let offset = |i| u32::from_le_bytes(bytes[i..i+4].try_into().unwrap()) as usize;
    let raw = inflate(&bytes[offset(i)..offset(i+4)]);
    let body = Arc::new(serde_json::from_slice(&raw).expect("state flag symbol"));
    *cache = Some((id, Arc::clone(&body)));
    Some(body)
}

// The theme namespace encodes a shared flag variant without repeating the layout.
const BASE: u64 = 1_000_000;
const FADE: u64 = 10_000_000;

#[derive(Clone,Copy)]
pub struct Background { pub flag:u64, pub start:u64, pub end:u64, pub direction:u64 }

pub fn theme(base:u64, bg:Background) -> Option<u64> {
    if base>=32 || bg.start>255 || bg.end>255 || bg.direction>3 || !known(bg.flag) {return None;}
    let offset=bg.flag-20000;
    Some(if bg.direction==0 {
        BASE+(offset*256+bg.start)*32+base
    } else {
        FADE+((((offset*3+bg.direction-1)*256+bg.end)*256+bg.start)*32)+base
    })
}
pub fn parts(theme:u64) -> (u64,Option<Background>) {
    let (base,bg) = if let Some(n)=theme.checked_sub(FADE) {
        let d=n/32/256/256;
        (n%32,Background{flag:20000+d/3,start:n/32%256,end:n/32/256%256,direction:1+d%3})
    } else if let Some(n)=theme.checked_sub(BASE) {
        (n%32,Background{flag:20000+n/8192,start:n/32%256,end:n/32%256,direction:0})
    } else {return (theme,None);};
    if known(bg.flag) {(base,Some(bg))} else {(theme,None)}
}

const EFFECT_BASE:u64=268435456;
pub fn effect_pin()->Value {json!(["REQLIB",14,1,{"$hex":"9c41dffe"}])}
pub fn effect_parts(id:u64)->Option<(u64,u64,bool)> {
    let n=id.checked_sub(EFFECT_BASE)?;
    (n/131072<=65535).then_some((n/131072,n%65536,(n/65536)%2==1))
}
fn backdrop_ops(w:u64,h:u64,bg:Background)->Vec<Value>{
    // These three slots are local to this installed template.
    let mut ops=vec![json!(["COLORA",61,255,255,255,bg.start])];
    let slot=if bg.direction==0 || bg.start==bg.end {61} else {
        ops.push(json!(["COLORA",62,255,255,255,bg.end]));
        let stops=json!([[0,62],[255,63]]);
        ops.push(match bg.direction {
            1=>json!(["LINGRAD",63,-24,0,24,0,stops]),
            2=>json!(["LINGRAD",63,0,-16,0,16,stops]),
            _=>json!(["RADGRAD",63,0,0,29,stops])
        });
        63
    };
    let id=EFFECT_BASE+bg.flag*131072+slot;
    ops.push(json!(["USE",id,[w/2,h/2],(w/3).min(h/2)]));
    ops
}
pub fn backdrop(t:&mut Value,pack:u64,bg:Background) {
    let (w,h)=(t["w"].as_u64().unwrap(),t["h"].as_u64().unwrap());
    let ops=t["ops"].as_array_mut().unwrap();
    let palette=|op:&Value|matches!(op[0].as_str(),Some("COLOR"|"COLORA"|"LINGRAD"|"RADGRAD"|"HATCH"|"PATTERN"));
    let start=ops.iter().position(|op|!palette(op)).unwrap_or(0);
    let mut at=start;
    if pack==1 {
        // Starter themes draw the canvas and inset paper before the ornaments.
        for (i,op) in ops.iter().enumerate().skip(start).take(12) {
            if op[0]=="RECT" && op[2].as_u64().unwrap_or(0)*100>=w*85 && op[3].as_u64().unwrap_or(0)*100>=h*85 {at=i+1;}
        }
    } else if ops.get(start).is_some_and(|op|op[0]=="PUSH") {
        // Station banners are the first isolated shape.
        at=ops.iter().enumerate().skip(start).find(|(_,op)|op[0]=="POP").map_or(start,|(i,_)|i+1);
    }
    ops.splice(at..at,backdrop_ops(w,h,bg));
}
