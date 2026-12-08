//! One radio session: bulletin audio, listen, CW ID, level and waterfall.

use std::collections::VecDeque;
use std::time::{Duration, Instant};

use crate::airtime::{estimate, lead_symbols, Airtime, LEAD_DEFAULT_S};
use crate::cw::{self, CW_MAX_WPM};
use crate::framing::{self, Assembler, Assembled, MODE_85};
use crate::listen::{FrameOutcome, ListenEvent, ListenLog};
use crate::modem::{self, Modem, ModemListen};
use crate::resample::Decimator;

pub const BULLETIN_NAME: &str = "bulletin";
const ID_INTERVAL: Duration = Duration::from_secs(10 * 60);
const MAX_PENDING_EVENTS: usize = 40; // Same ceiling as the desktop viewer log.

#[derive(Clone, Debug)]
pub enum Event {
    Text { call: String, text: String },
    Bulletin { call: String, msg_id: u8, document: Vec<u8>, frames: String },
    Status { text: String },
}

pub struct Radio {
    modem: Modem,
    asm: Assembler,
    decim: Decimator,
    callsign: String,
    cw: bool,
    listening: bool,
    session: bool,
    started: Option<Instant>,
    last_id: Option<Instant>,
    pending: VecDeque<Event>,
    level: f32,
    row: Vec<u8>,
    hist: Vec<f32>,
    frame_line: String,
    msg_id: u8,
    log: ListenLog,
    input: String,
}

impl Radio {
    pub fn new() -> Result<Self, String> {
        Ok(Self {
            modem: Modem::new()?,
            asm: Assembler::new(),
            decim: Decimator::new(),
            callsign: String::new(),
            cw: true,
            listening: false,
            session: false,
            started: None,
            last_id: None,
            pending: VecDeque::new(),
            level: 0.0,
            row: vec![0; 96],
            hist: Vec::new(),
            frame_line: "idle".into(),
            msg_id: 1,
            log: ListenLog::new(),
            input: String::new(),
        })
    }

    pub fn set_callsign(&mut self, call: &str) { self.callsign = call.trim().to_string(); }
    pub fn set_cw(&mut self, on: bool) { self.cw = on; }
    pub fn callsign(&self) -> &str { &self.callsign }
    pub fn listening(&self) -> bool { self.listening }
    pub fn level(&self) -> f32 { self.level }
    pub fn waterfall(&self) -> &[u8] { &self.row }
    pub fn frame_line(&self) -> &str { &self.frame_line }
    /// Name of the audio input, shown in the first activity line.
    pub fn set_input(&mut self, name: &str) {
        self.input = name.trim().to_string();
        let name = self.input.clone();
        self.log.input_opened(&name);
    }
    /// Listen activity lines since the last call, oldest first.
    pub fn take_listen(&mut self) -> Vec<ListenEvent> { self.log.take_events() }
    /// The plain-English listen status line.
    pub fn listen_status(&self) -> &str { self.log.status() }
    /// Progress of the bulletin being received, for the progress bar.
    pub fn listen_progress(&self) -> &crate::listen::ListenProgress { self.log.progress() }

    pub fn airtime(&self, document: &[u8], mode: u8, parity: u8, lead_s: f64) -> Result<Airtime, String> {
        let (_, suffix) = framing::split_callsign(if self.callsign.is_empty() { "N0CALL" } else { &self.callsign })?;
        let n = framing::application_len(document, &suffix);
        // The placeholder callsign is only for the estimate when the field is empty.
        if self.callsign.is_empty() {
            return estimate(framing::application_len(document, ""), mode, parity, lead_s);
        }
        estimate(n, mode, parity, lead_s)
    }

    pub fn bulletin_pcm(&mut self, document: &[u8], mode: u8, parity: u8, lead_s: f64) -> Result<Vec<i16>, String> {
        let mode = if mode == 0 { MODE_85 } else { mode };
        let id = self.msg_id;
        self.msg_id = self.msg_id.wrapping_add(1);
        if self.msg_id == 0 { self.msg_id = 1; }
        let b = framing::build_bulletin(document, &self.callsign, mode, parity, id)?;
        let noise = lead_symbols(if lead_s <= 0.0 { LEAD_DEFAULT_S } else { lead_s }) as i32;
        let pcm = modem::encode_frames(&b.frames, &b.base_call, noise)?;
        self.note_session();
        let air = estimate(framing::application_len(document, &b.suffix), mode, parity, lead_s.max(0.0))?;
        self.queue_event(Event::Status {
            text: format!(
                "Bulletin queued, {:.2} s, {} data frame{} + {} parity, mode {mode}.",
                air.seconds,
                air.data_frames,
                if air.data_frames == 1 { "" } else { "s" },
                air.parity_frames
            ),
        });
        Ok(pcm)
    }

    pub fn text_pcm(&mut self, text: &str, lead_s: f64) -> Result<Vec<i16>, String> {
        if text.as_bytes().contains(&0) {
            return Err("Rattlegram text stops at the first zero byte.".into());
        }
        if text.len() > 170 {
            return Err("Rattlegram text is at most 170 bytes.".into());
        }
        let (base, _) = framing::split_callsign(&self.callsign)?;
        let noise = lead_symbols(if lead_s <= 0.0 { LEAD_DEFAULT_S } else { lead_s }) as i32;
        let mut modem = Modem::new()?;
        let pcm = modem.encode(text.as_bytes(), text.len(), &base, noise, true)?;
        self.note_session();
        self.queue_event(Event::Status { text: "Rattlegram text queued.".into() });
        Ok(pcm)
    }

    pub fn level_pcm(&self, lead_s: f64) -> Vec<i16> {
        cw::level_tone(lead_symbols(if lead_s <= 0.0 { LEAD_DEFAULT_S } else { lead_s }))
    }

    pub fn start_listen(&mut self) -> Result<(), String> {
        if self.callsign.trim().is_empty() {
            return Err("Enter your callsign before listening. It is sent with every frame and in the CW ID.".into());
        }
        framing::split_callsign(&self.callsign)?;
        #[cfg(target_os = "android")]
        {
            self.input = "the phone microphone".into();
        }
        self.listening = true;
        self.note_session();
        self.frame_line = "listening".into();
        let input = self.input.clone();
        self.log.start(&input);
        self.queue_event(Event::Status { text: "Listening. Hold the phone against the radio speaker.".into() });
        Ok(())
    }

    pub fn stop_listen(&mut self) {
        self.stop_listen_because("");
    }

    pub fn stop_listen_because(&mut self, reason: &str) {
        self.log.stop(reason);
        self.listening = false;
        self.frame_line = "idle".into();
    }

    /// CW ID for the end of the session, if the toggle is on.
    pub fn end_session_pcm(&mut self) -> Option<Vec<i16>> {
        self.log.stop("");
        self.listening = false;
        self.session = false;
        self.started = None;
        self.frame_line = "session ended".into();
        self.keyed_id()
    }

    /// Periodic identification while a session is open.
    pub fn cw_if_due(&mut self) -> Option<Vec<i16>> {
        if !self.cw || !self.session || self.callsign.trim().is_empty() {
            return None;
        }
        let anchor = self.last_id.or(self.started);
        if let Some(t) = anchor {
            if t.elapsed() >= ID_INTERVAL {
                return self.keyed_id();
            }
        }
        None
    }

    fn keyed_id(&mut self) -> Option<Vec<i16>> {
        if !self.cw || self.callsign.trim().is_empty() {
            return None;
        }
        if let Some(t) = self.last_id {
            if t.elapsed() < Duration::from_secs(20) {
                return None;
            }
        }
        self.last_id = Some(Instant::now());
        Some(cw::mcw(&self.callsign, CW_MAX_WPM, modem::SAMPLE_RATE))
    }

    pub fn feed(&mut self, samples: &[i16], rate: u32) {
        if samples.is_empty() {
            return;
        }
        let pcm = self.decim.push(samples, rate);
        self.level = level_of(&pcm);
        self.waterfall_of(&pcm);
        if !self.listening {
            return;
        }
        self.log.audio(&pcm);
        let frames = self.modem.push(&pcm);
        for heard in self.modem.take_listen() {
            match heard {
                ModemListen::Synced { call, .. } => self.log.modem_synced(&call),
                ModemListen::PreambleFailed => self.log.preamble_failed(),
                ModemListen::PreambleUnsupported => self.log.preamble_unsupported(),
                ModemListen::Ping => self.log.ping(),
                ModemListen::PayloadFailed { call } => self.log.payload_failed(&call),
            }
        }
        self.ingest(frames);
    }

    pub fn take_events(&mut self) -> Vec<Event> {
        self.pending.drain(..).collect()
    }

    fn queue_event(&mut self, event: Event) {
        // A stalled UI cannot allow capture callbacks to grow the queue.
        if self.pending.len() >= MAX_PENDING_EVENTS {
            self.pending.pop_front();
        }
        self.pending.push_back(event);
    }

    pub fn note(&mut self, text: impl Into<String>) {
        self.queue_event(Event::Status { text: text.into() });
    }

    fn note_session(&mut self) {
        if !self.session {
            self.session = true;
            self.started = Some(Instant::now());
        }
    }

    fn ingest(&mut self, frames: Vec<modem::RxFrame>) {
        for fr in frames {
            match self.asm.push(&fr.call, fr.mode, &fr.payload) {
                Ok(Some(msg)) => {
                    let outcome = FrameOutcome::Bulletin { call: &msg.callsign, document_bytes: msg.document.len() };
                    self.log.frame(&fr.call, fr.mode, &fr.payload, outcome);
                    self.got_bulletin(msg);
                }
                Ok(None) => {
                    if framing::parse_header(&fr.payload, fr.mode).is_some() {
                        self.log.frame(&fr.call, fr.mode, &fr.payload, FrameOutcome::Collecting);
                        self.frame_line = format!("frame from {} (collecting)", fr.call);
                    } else if let Some(text) = framing::rattlegram_text(&fr.payload) {
                        self.log.frame(&fr.call, fr.mode, &fr.payload, FrameOutcome::Other { text: Some(&text) });
                        self.queue_event(Event::Text { call: fr.call, text });
                    } else if !fr.payload.is_empty() {
                        self.log.frame(&fr.call, fr.mode, &fr.payload, FrameOutcome::Other { text: None });
                        self.queue_event(Event::Status {
                            text: format!("Frame from {} did not decode as text or a bulletin.", fr.call),
                        });
                    }
                }
                Err(e) => {
                    self.log.frame(&fr.call, fr.mode, &fr.payload, FrameOutcome::Rejected { reason: &e });
                    self.queue_event(Event::Status { text: e })
                }
            }
        }
    }

    fn got_bulletin(&mut self, msg: Assembled) {
        self.frame_line = format!("bulletin {}/{} complete", msg.data_frames, msg.data_frames);
        self.queue_event(Event::Bulletin {
            call: msg.callsign,
            msg_id: msg.msg_id,
            document: msg.document,
            frames: format!("{}/{}", msg.data_frames, msg.data_frames + msg.parity_frames),
        });
    }

    fn waterfall_of(&mut self, pcm: &[i16]) {
        for s in pcm {
            self.hist.push(*s as f32 / 32768.0);
        }
        if self.hist.len() < 256 {
            return;
        }
        let start = self.hist.len() - 256;
        self.row = spectrum(&self.hist[start..]);
        if self.hist.len() > 4096 {
            self.hist.drain(0..self.hist.len() - 1024);
        }
    }
}

fn level_of(pcm: &[i16]) -> f32 {
    if pcm.is_empty() {
        return 0.0;
    }
    let mut acc = 0.0f64;
    for s in pcm {
        let x = *s as f64 / 32768.0;
        acc += x * x;
    }
    let rms = (acc / pcm.len() as f64).sqrt();
    (rms * 4.0).clamp(0.0, 1.0) as f32
}

fn spectrum(x: &[f32]) -> Vec<u8> {
    let n = 256;
    let mut re = vec![0.0f32; n];
    let mut im = vec![0.0f32; n];
    for i in 0..n {
        let w = 0.5 - 0.5 * (2.0 * std::f64::consts::PI * i as f64 / (n as f64 - 1.0)).cos();
        re[i] = x[i] * w as f32;
    }
    fft(&mut re, &mut im);
    let mut row = vec![0u8; 96];
    for (k, bin) in row.iter_mut().enumerate() {
        let m = (re[k] * re[k] + im[k] * im[k]).sqrt();
        let db = 20.0 * (m.max(1e-8)).log10();
        let t = ((db + 60.0) / 50.0).clamp(0.0, 1.0);
        *bin = (t * 255.0) as u8;
    }
    row
}

fn fft(re: &mut [f32], im: &mut [f32]) {
    let n = re.len();
    let mut j = 0;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 {
            j ^= bit;
            bit >>= 1;
        }
        j ^= bit;
        if i < j {
            re.swap(i, j);
            im.swap(i, j);
        }
    }
    let mut len = 2;
    while len <= n {
        let ang = -2.0 * std::f64::consts::PI / len as f64;
        let wlen_re = ang.cos() as f32;
        let wlen_im = ang.sin() as f32;
        let mut i = 0;
        while i < n {
            let mut wr = 1.0f32;
            let mut wi = 0.0f32;
            for k in 0..len / 2 {
                let u_re = re[i + k];
                let u_im = im[i + k];
                let v_re = re[i + k + len / 2] * wr - im[i + k + len / 2] * wi;
                let v_im = re[i + k + len / 2] * wi + im[i + k + len / 2] * wr;
                re[i + k] = u_re + v_re;
                im[i + k] = u_im + v_im;
                re[i + k + len / 2] = u_re - v_re;
                im[i + k + len / 2] = u_im - v_im;
                let nr = wr * wlen_re - wi * wlen_im;
                wi = wr * wlen_im + wi * wlen_re;
                wr = nr;
            }
            i += len;
        }
        len <<= 1;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pending_queue_keeps_only_latest_events_until_polled() {
        let mut radio = Radio::new().unwrap();
        for i in 0..MAX_PENDING_EVENTS + 2 {
            radio.note(i.to_string());
        }
        let entries = radio.take_events();
        assert_eq!(entries.len(), MAX_PENDING_EVENTS);
        assert!(matches!(entries.first(), Some(Event::Status { text }) if text == "2"));
        assert!(matches!(entries.last(), Some(Event::Status { text }) if text == "41"));
        assert!(radio.take_events().is_empty());
    }
}
