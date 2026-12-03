use wasm_bindgen::prelude::*;
// Keep browser bulletin assembly identical to the desktop receiver (§33).
#[allow(dead_code)]
#[path = "../../fm/src/framing.rs"]
mod fm_framing;

#[wasm_bindgen]
#[derive(Default)]
pub struct BulletinReceiver(fm_framing::Assembler);

#[wasm_bindgen]
impl BulletinReceiver {
    #[wasm_bindgen(constructor)]
    pub fn new() -> Self {
        Self::default()
    }

    pub fn frame(&mut self, call: &str, mode: u8, payload: &[u8]) -> Result<String, JsValue> {
        let result = self.0.push(call, mode, payload).map_err(|e| JsValue::from_str(&e))?;
        let event = if let Some(msg) = result {
            serde_json::json!({"call":msg.callsign, "document":msg.document})
        } else if fm_framing::parse_header(payload, mode).is_some() {
            serde_json::json!({"call":call,"collecting":true})
        } else {
            serde_json::json!({"call":call,"text":fm_framing::rattlegram_text(payload)})
        };
        Ok(event.to_string())
    }
}


#[wasm_bindgen]
pub fn transmit_frames(document: &[u8], call: &str, id: u8) -> Result<String, JsValue> {
    let bulletin = fm_framing::build_bulletin(document, call, 16, 0, id)
        .map_err(|e| JsValue::from_str(&e))?;
    Ok(serde_json::json!({"call": bulletin.base_call, "frames": bulletin.frames}).to_string())
}
