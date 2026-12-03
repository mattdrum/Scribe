//! Pinned station artwork. Resolve an equipment ID only when the drawing uses it.
use serde_json::{json, Value};
use std::{io::Read, sync::OnceLock};

pub fn pin() -> Value {
    json!(["REQLIB", 16, 1, {"$hex":"6db123db"}])
}

pub fn symbol(id: u64) -> Option<Vec<Value>> {
    if !(653..=732).contains(&id) && !(32768..=46113).contains(&id) {
        return None;
    }
    static PACK: OnceLock<Value> = OnceLock::new();
    let pack = PACK.get_or_init(|| {
        let compressed = include_bytes!("../../../scribe/lib/station-v1.json.br");
        let mut raw = Vec::new();
        brotli::Decompressor::new(&compressed[..], 4096)
            .read_to_end(&mut raw).expect("installed station pack");
        let mut pack: Value = serde_json::from_slice(&raw).expect("station symbols");
        pack.as_object_mut().unwrap().remove("catalog");
        pack
    });
    let key = id.to_string();
    if let Some(body) = pack["draw"][&key].as_array() {
        return Some(body.clone());
    }
    let model = pack["models"].get(&key)?;
    let base = model[0].as_u64()?.to_string();
    let mut body = pack["draw"][base].as_array()?.clone();
    body.extend_from_slice(model[1].as_array()?);
    Some(body)
}
