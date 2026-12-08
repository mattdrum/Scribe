use wasm_bindgen::prelude::*;
// Keep browser bulletin assembly identical to the desktop receiver (§33).
#[allow(dead_code)]
#[path = "../../fm/src/framing.rs"]
mod framing;
// The same listen activity log as the native apps.
#[path = "../../fm/src/listen.rs"]
mod listen;
use listen::{FrameOutcome, ListenEvent, ListenLog};

#[wasm_bindgen]
#[derive(Default)]
pub struct BulletinReceiver(framing::Assembler);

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
        } else if framing::parse_header(payload, mode).is_some() {
            serde_json::json!({"call":call,"collecting":true})
        } else {
            serde_json::json!({"call":call,"text":framing::rattlegram_text(payload)})
        };
        Ok(event.to_string())
    }
}


fn event_json(events: Vec<ListenEvent>) -> String {
    let list: Vec<serde_json::Value> = events
        .into_iter()
        .map(|e| serde_json::json!({"seq": e.seq, "kind": e.kind, "text": e.text}))
        .collect();
    serde_json::Value::Array(list).to_string()
}

fn progress_json(p: &listen::ListenProgress) -> serde_json::Value {
    serde_json::json!({"state": p.state, "needed": p.needed, "received": p.received, "rebuilt": p.rebuilt, "have": p.have, "slots": p.slots})
}

/// Listen activity for the browser Listen panel. Fed from the receive worker's
/// audio blocks, decoder observations and decoded frames.
#[wasm_bindgen]
pub struct ListenActivity {
    log: ListenLog,
    asm: framing::Assembler,
}

#[wasm_bindgen]
impl ListenActivity {
    #[wasm_bindgen(constructor)]
    pub fn new() -> Self {
        Self { log: ListenLog::new(), asm: framing::Assembler::new() }
    }

    pub fn start(&mut self, input: &str) -> String {
        self.asm = framing::Assembler::new();
        self.log = ListenLog::new();
        self.log.start(input);
        self.snapshot()
    }

    pub fn stop(&mut self, reason: &str) -> String {
        self.log.stop(reason);
        self.snapshot()
    }

    /// 8 kHz mono PCM from the receive worklet.
    pub fn audio(&mut self, pcm: &[i16]) -> String {
        self.log.audio(pcm);
        self.snapshot()
    }

    /// One decoder observation: kind 1 synced, 2 preamble failed, 3 unsupported, 4 ping, 5 payload failed.
    pub fn modem(&mut self, kind: u8, call: &str) -> String {
        match kind {
            1 => self.log.modem_synced(call),
            2 => self.log.preamble_failed(),
            3 => self.log.preamble_unsupported(),
            4 => self.log.ping(),
            5 => self.log.payload_failed(call),
            _ => {}
        }
        self.snapshot()
    }

    /// One decoded frame, run through the same assembler as the receiver.
    pub fn frame(&mut self, call: &str, mode: u8, payload: &[u8]) -> String {
        match self.asm.push(call, mode, payload) {
            Ok(Some(msg)) => {
                let outcome = FrameOutcome::Bulletin { call: &msg.callsign, document_bytes: msg.document.len() };
                self.log.frame(call, mode, payload, outcome);
            }
            Ok(None) => {
                if framing::parse_header(payload, mode).is_some() {
                    self.log.frame(call, mode, payload, FrameOutcome::Collecting);
                } else {
                    let text = framing::rattlegram_text(payload);
                    self.log.frame(call, mode, payload, FrameOutcome::Other { text: text.as_deref() });
                }
            }
            Err(e) => self.log.frame(call, mode, payload, FrameOutcome::Rejected { reason: &e }),
        }
        self.snapshot()
    }

    /// A problem the page saw, such as a card that did not validate.
    pub fn problem(&mut self, text: &str) -> String {
        self.log.problem(text);
        self.snapshot()
    }

    fn snapshot(&mut self) -> String {
        serde_json::json!({"events": serde_json::from_str::<serde_json::Value>(&event_json(self.log.take_events())).unwrap_or_default(), "status": self.log.status(), "progress": progress_json(self.log.progress())}).to_string()
    }
}

#[wasm_bindgen]
pub fn transmit_frames(document: &[u8], call: &str, id: u8) -> Result<String, JsValue> {
    let bulletin = framing::build_bulletin(document, call, 16, 0, id)
        .map_err(|e| JsValue::from_str(&e))?;
    Ok(serde_json::json!({"call": bulletin.base_call, "frames": bulletin.frames}).to_string())
}
