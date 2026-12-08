//! Listen activity: plain-English events drawn from what the FM bulletin receiver
//! really observes. Observation only; nothing here changes receiving or the wire.
//!
//! Shared by the native apps (`session.rs`) and the browser (`app/fm-browser`).
//! Timestamps are added by the UI when it shows an event.

use std::collections::VecDeque;

use crate::framing::{parse_header, rattlegram_text};

/// One activity-log line.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ListenEvent {
    pub seq: u64,
    pub kind: &'static str,
    pub text: String,
    /// Audio-level changes are thinned first when the log is full.
    pub audio: bool,
}

/// Progress of the bulletin being received, for the progress bar under the status line.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ListenProgress {
    /// "idle" (not listening), "listening" (no bulletin in progress),
    /// "receiving" (a bulletin is partly received) or "complete" (card received).
    pub state: &'static str,
    /// Data frames needed (k). 0 when no bulletin is known.
    pub needed: usize,
    /// Data-frame slots (1..k) received directly.
    pub received: usize,
    /// Data-frame slots rebuilt from parity.
    pub rebuilt: usize,
    /// Distinct frames held for this bulletin, data and parity.
    pub have: usize,
    /// One entry per data-frame slot: "missing", "received" or "rebuilt".
    pub slots: Vec<&'static str>,
}

impl Default for ListenProgress {
    fn default() -> Self {
        Self { state: "idle", needed: 0, received: 0, rebuilt: 0, have: 0, slots: Vec::new() }
    }
}

/// Log lines kept for the activity list.
pub const MAX_LOG: usize = 50;
const MAX_TRACKED: usize = 8; // Same ceiling as open bulletins in the assembler.
const MAX_DONE: usize = 16;
const MAX_AUDIO_EVENTS: usize = 25; // Half the log, so frame events are not pushed out by level changes.
/// Audio is judged once per this much 8 kHz audio.
const LEVEL_WINDOW: usize = 4000; // 0.5 s
/// Consecutive windows before a new audio level is reported.
const LEVEL_HOLD: u8 = 2;
/// 8 kHz samples without a decoder sync before "no signal yet" is reported (10 s).
const NO_SIGNAL_SAMPLES: u64 = 80_000;
/// Peak at or above this (of full scale) counts as clipping.
const CLIP_PEAK: f32 = 0.98;
/// Window RMS below this (about -40 dBFS) counts as low.
const LOW_RMS: f32 = 0.01;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Audio {
    Silent,
    Low,
    Ok,
    Clipping,
}

#[derive(Clone)]
struct Tracked {
    call: String,
    msg_id: u8,
    mode: u8,
    count: usize,
    parity: usize,
    seen: Vec<bool>,
    gap: usize,
}

#[derive(Clone)]
struct Done {
    call: String,
    msg_id: u8,
}

/// What the assembler did with one decoded frame.
pub enum FrameOutcome<'a> {
    /// A bulletin completed. `call` is the full callsign including any suffix.
    Bulletin { call: &'a str, document_bytes: usize },
    /// A bulletin frame that did not complete a bulletin.
    Collecting,
    /// Not a bulletin. `text` is the Rattlegram text when the payload is text.
    Other { text: Option<&'a str> },
    /// The assembler rejected the frame (conflicting geometry or limits).
    Rejected { reason: &'a str },
}

pub struct ListenLog {
    listening: bool,
    input: String,
    events: VecDeque<ListenEvent>,
    audio_events: usize,
    seq: u64,
    status: String,
    status_dirty: bool,
    // audio level
    window_samples: usize,
    window_sq: f64,
    window_peak: f32,
    candidate: Option<Audio>,
    candidate_runs: u8,
    reported: Option<Audio>,
    // signal
    collecting: bool,
    card_shown: bool,
    bar: ListenProgress,
    samples_seen: u64,
    last_sync_at: Option<u64>,
    no_signal_reported: bool,
    tracked: Vec<Tracked>,
    done: VecDeque<Done>,
}

impl Default for ListenLog {
    fn default() -> Self {
        Self::new()
    }
}

impl ListenLog {
    pub fn new() -> Self {
        Self {
            listening: false,
            input: String::new(),
            events: VecDeque::new(),
            audio_events: 0,
            seq: 0,
            status: String::new(),
            status_dirty: false,
            window_samples: 0,
            window_sq: 0.0,
            window_peak: 0.0,
            candidate: None,
            candidate_runs: 0,
            reported: None,
            samples_seen: 0,
            last_sync_at: None,
            no_signal_reported: false,
            collecting: false,
            card_shown: false,
            bar: ListenProgress::default(),
            tracked: Vec::new(),
            done: VecDeque::new(),
        }
    }

    pub fn start(&mut self, input: &str) {
        let keep_seq = self.seq;
        *self = Self::new();
        self.seq = keep_seq;
        self.listening = true;
        self.bar = ListenProgress { state: "listening", ..ListenProgress::default() };
        self.input = input.trim().to_string();
        let text = if self.input.is_empty() {
            "Listening.".to_string()
        } else {
            format!("Listening on {}.", self.input)
        };
        self.push("start", text.clone(), false);
        self.set_status(text);
    }

    /// The input opened after listening started (desktop opens it on its audio thread).
    pub fn input_opened(&mut self, name: &str) {
        let name = name.trim();
        if !self.listening || name.is_empty() || self.input == name {
            return;
        }
        self.input = name.to_string();
        let text = format!("Listening on {name}.");
        self.push("start", text.clone(), false);
        self.set_status(text);
    }

    pub fn stop(&mut self, reason: &str) {
        if !self.listening {
            return;
        }
        self.listening = false;
        self.bar = ListenProgress { state: "idle", ..ListenProgress::default() };
        let text = if reason.trim().is_empty() { "Listening stopped.".to_string() } else { reason.trim().to_string() };
        self.push("stop", text.clone(), false);
        self.set_status(text);
    }

    pub fn listening(&self) -> bool {
        self.listening
    }

    /// Decoded-audio level for one block of 8 kHz samples.
    pub fn audio(&mut self, pcm: &[i16]) {
        if !self.listening || pcm.is_empty() {
            return;
        }
        for s in pcm {
            let x = *s as f32 / 32768.0;
            self.window_sq += (x as f64) * (x as f64);
            self.window_peak = self.window_peak.max(x.abs());
            self.window_samples += 1;
            self.samples_seen += 1;
            if self.window_samples >= LEVEL_WINDOW {
                let rms = (self.window_sq / self.window_samples as f64).sqrt() as f32;
                let band = if self.window_peak >= CLIP_PEAK {
                    Audio::Clipping
                } else if self.window_peak == 0.0 {
                    Audio::Silent
                } else if rms < LOW_RMS {
                    Audio::Low
                } else {
                    Audio::Ok
                };
                self.window_samples = 0;
                self.window_sq = 0.0;
                self.window_peak = 0.0;
                self.judge_audio(band);
            }
        }
        self.check_no_signal();
    }

    fn judge_audio(&mut self, band: Audio) {
        if self.candidate == Some(band) {
            self.candidate_runs = self.candidate_runs.saturating_add(1);
        } else {
            self.candidate = Some(band);
            self.candidate_runs = 1;
        }
        if self.candidate_runs < LEVEL_HOLD || self.reported == Some(band) {
            return;
        }
        self.reported = Some(band);
        let text = match band {
            Audio::Silent => "Audio input is silent.",
            Audio::Low => "Audio level low.",
            Audio::Ok => "Audio level ok.",
            Audio::Clipping => "Audio level clipping.",
        };
        self.push("audio", text.into(), true);
    }

    fn check_no_signal(&mut self) {
        if self.no_signal_reported {
            return;
        }
        let since = self.samples_seen - self.last_sync_at.unwrap_or(0);
        if since >= NO_SIGNAL_SAMPLES {
            self.no_signal_reported = true;
            self.push("no_signal", "No signal yet.".into(), false);
            let idle = !self.collecting && !self.card_shown;
            if self.tracked.is_empty() && idle {
                self.set_status("Listening, no signal yet.".into());
            }
        }
    }

    /// Decoder observations from `Modem::take_listen`.
    pub fn modem_synced(&mut self, call: &str) {
        if !self.listening {
            return;
        }
        self.last_sync_at = Some(self.samples_seen);
        self.no_signal_reported = false;
        let call = call.trim();
        let text = if call.is_empty() {
            "Synced to a frame.".to_string()
        } else {
            format!("Synced to a frame from {call}.")
        };
        self.push("sync", text.clone(), false);
        if !self.collecting && !self.card_shown {
            self.set_status(text);
        }
    }

    pub fn preamble_failed(&mut self) {
        if self.listening {
            self.push("preamble_failed", "Sync candidate found, but its preamble check failed.".into(), false);
        }
    }

    pub fn preamble_unsupported(&mut self) {
        if self.listening {
            self.push("preamble_unsupported", "Preamble decoded, but its mode or callsign is not supported.".into(), false);
        }
    }

    pub fn ping(&mut self) {
        if self.listening {
            self.push("ping", "Rattlegram ping received.".into(), false);
        }
    }

    pub fn payload_failed(&mut self, call: &str) {
        if !self.listening {
            return;
        }
        let call = call.trim();
        let text = if call.is_empty() {
            "Frame did not decode, discarded.".to_string()
        } else {
            format!("Frame from {call} did not decode, discarded.")
        };
        self.push("payload_failed", text, false);
    }

    /// One decoded frame, with what the assembler did with it.
    pub fn frame(&mut self, base_call: &str, mode: u8, payload: &[u8], outcome: FrameOutcome) {
        if !self.listening {
            return;
        }
        let base = base_call.trim();
        let Some(h) = parse_header(payload, mode) else {
            match outcome {
                FrameOutcome::Other { text: Some(text) } => {
                    let n = text.len();
                    self.push("text", format!("Received Rattlegram text from {base} ({n} byte{}).", plural(n)), false);
                }
                FrameOutcome::Other { text: None } if !payload.is_empty() && rattlegram_text(payload).is_none() => {
                    self.push("undecoded", format!("Frame from {base} is not text or a bulletin."), false);
                }
                FrameOutcome::Rejected { reason } => {
                    self.push("rejected", format!("Frame from {base} rejected: {reason}."), false);
                }
                _ => {}
            }
            return;
        };
        let count = usize::from(h.count);
        let parity = usize::from(h.parity);
        let total = count + parity;
        let index = usize::from(h.index);
        let who = if base.is_empty() { "unknown station".to_string() } else { base.to_string() };
        let part = if index < count {
            if count == 1 && parity == 0 {
                format!("Received the only frame of a bulletin from {who}.")
            } else {
                format!("Received part {} of {count} from {who}.", index + 1)
            }
        } else {
            format!("Received parity frame {} of {parity} from {who}.", index - count + 1)
        };

        if let FrameOutcome::Rejected { reason } = outcome {
            self.push("rejected", format!("{part} Rejected: {reason}."), false);
            return;
        }

        let done = self.done.iter().any(|d| d.call == base && d.msg_id == h.msg_id);
        let slot = self.tracked.iter().position(|t| t.call == base && t.msg_id == h.msg_id);
        if done && slot.is_none() && !matches!(outcome, FrameOutcome::Bulletin { .. }) {
            self.push("duplicate", format!("{part} Duplicate ignored; that bulletin was already received."), false);
            return;
        }
        let pos = match slot {
            Some(i) => i,
            None => {
                if self.tracked.len() >= MAX_TRACKED {
                    self.tracked.remove(0);
                }
                self.tracked.push(Tracked {
                    call: base.to_string(),
                    msg_id: h.msg_id,
                    mode,
                    count,
                    parity,
                    seen: vec![false; total],
                    gap: 0,
                });
                self.tracked.len() - 1
            }
        };
        let t = &mut self.tracked[pos];
        if t.mode != mode || t.count != count || t.parity != parity {
            // The assembler reports the conflict as Rejected; nothing more to say.
            return;
        }
        let duplicate = index < t.seen.len() && t.seen[index];
        if index < t.seen.len() {
            t.seen[index] = true;
        }
        if duplicate {
            self.push("duplicate", format!("{part} Duplicate ignored."), false);
            if !matches!(outcome, FrameOutcome::Bulletin { .. }) {
                return;
            }
        } else {
            self.push("part", part, false);
        }

        if let FrameOutcome::Bulletin { call, document_bytes } = outcome {
            let t = self.tracked.remove(pos);
            let missing: Vec<usize> = (0..t.count).filter(|i| !t.seen.get(*i).copied().unwrap_or(false)).collect();
            self.bar = ListenProgress {
                state: "complete",
                needed: t.count,
                received: t.count - missing.len(),
                rebuilt: missing.len(),
                have: t.seen.iter().filter(|s| **s).count().max(t.count),
                slots: (0..t.count).map(|i| if missing.contains(&i) { "rebuilt" } else { "received" }).collect(),
            };
            let full = if call.trim().is_empty() { who.clone() } else { call.trim().to_string() };
            if !missing.is_empty() {
                let list = missing.iter().map(|i| (i + 1).to_string()).collect::<Vec<_>>().join(", ");
                let used = t.seen[t.count..].iter().filter(|s| **s).count();
                self.push(
                    "parity_used",
                    format!(
                        "Reassembling: parity rebuilt {} missing data frame{} (part {list}) using {used} parity frame{}.",
                        missing.len(),
                        plural(missing.len()),
                        plural(used)
                    ),
                    false,
                );
            } else {
                self.push("reassembling", "Reassembling the bulletin.".into(), false);
            }
            let text = format!(
                "Card received from {full}, {} byte{}.",
                document_bytes,
                plural(document_bytes)
            );
            self.push("card", text.clone(), false);
            self.set_status(text);
            if self.done.len() >= MAX_DONE {
                self.done.pop_front();
            }
            self.done.push_back(Done { call: base.to_string(), msg_id: h.msg_id });
            self.collecting = !self.tracked.is_empty();
            self.card_shown = true;
            return;
        }

        let t = &mut self.tracked[pos];
        let highest = t.seen.iter().rposition(|s| *s).unwrap_or(0);
        let skipped: Vec<usize> = (0..t.count.min(highest)).filter(|i| !t.seen[*i]).collect();
        if skipped.len() != t.gap {
            t.gap = skipped.len();
            if !skipped.is_empty() {
                let list = skipped.iter().map(|i| (i + 1).to_string()).collect::<Vec<_>>().join(", ");
                let n = skipped.len();
                let text = if t.parity == 0 {
                    format!("{n} missing (part {list}), no parity to repair.")
                } else {
                    format!("{n} missing (part {list}), waiting for parity.")
                };
                self.push("missing", text, false);
            }
        }
        let t = &self.tracked[pos];
        let have = t.seen.iter().filter(|s| **s).count();
        let need = t.count.saturating_sub(have);
        let progress = format!("{have} of {} frames", t.count);
        let text = if need == 0 {
            format!("Collecting from {who}: {progress}.")
        } else if t.parity == 0 {
            format!("Collecting from {who}: {progress}, {need} to go.")
        } else {
            format!("Collecting from {who}: {progress}, need {need} more of {total}.")
        };
        let data_seen = (0..t.count).filter(|i| t.seen[*i]).count();
        self.bar = ListenProgress {
            state: "receiving",
            needed: t.count,
            received: data_seen,
            rebuilt: 0,
            have: t.seen.iter().filter(|s| **s).count(),
            slots: (0..t.count).map(|i| if t.seen[i] { "received" } else { "missing" }).collect(),
        };
        self.push("progress", text, false);
        self.collecting = true;
        self.card_shown = false;
        self.set_status(format!("Receiving a bulletin from {who}: {progress}."));
    }

    /// A problem the app saw with a received frame, such as a card that did not validate.
    pub fn problem(&mut self, text: &str) {
        self.push("problem", text.trim().to_string(), false);
    }

    /// Events since the last call, oldest first.
    pub fn take_events(&mut self) -> Vec<ListenEvent> {
        let out: Vec<ListenEvent> = self.events.drain(..).collect();
        self.audio_events = 0;
        out
    }

    /// The current status line if it changed since the last call.
    pub fn take_status(&mut self) -> Option<String> {
        if self.status_dirty {
            self.status_dirty = false;
            Some(self.status.clone())
        } else {
            None
        }
    }

    pub fn status(&self) -> &str {
        &self.status
    }

    pub fn progress(&self) -> &ListenProgress {
        &self.bar
    }

    fn set_status(&mut self, text: String) {
        if self.status != text {
            self.status = text;
            self.status_dirty = true;
        }
    }

    fn push(&mut self, kind: &'static str, text: String, audio: bool) {
        self.seq += 1;
        self.events.push_back(ListenEvent { seq: self.seq, kind, text, audio });
        if audio {
            self.audio_events += 1;
        }
        // Keep the newest events; drop the oldest audio-level change first.
        while self.events.len() > MAX_LOG {
            let victim = if self.audio_events > MAX_AUDIO_EVENTS {
                self.events.iter().position(|e| e.audio)
            } else {
                None
            };
            let i = victim.unwrap_or(0);
            if self.events[i].audio {
                self.audio_events -= 1;
            }
            self.events.remove(i);
        }
    }
}

fn plural(n: usize) -> &'static str {
    if n == 1 { "" } else { "s" }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::framing::{build_bulletin, Assembler, MODE_85};

    fn texts(log: &mut ListenLog) -> Vec<String> {
        log.take_events().into_iter().map(|e| e.text).collect()
    }

    fn feed(log: &mut ListenLog, asm: &mut Assembler, call: &str, frame: &[u8]) {
        match asm.push(call, MODE_85, frame) {
            Ok(Some(msg)) => log.frame(call, MODE_85, frame, FrameOutcome::Bulletin { call: &msg.callsign, document_bytes: msg.document.len() }),
            Ok(None) => log.frame(call, MODE_85, frame, FrameOutcome::Collecting),
            Err(e) => log.frame(call, MODE_85, frame, FrameOutcome::Rejected { reason: &e }),
        }
    }

    #[test]
    fn synthetic_receive_with_loss_duplicate_and_parity() {
        let document = vec![7u8; 300]; // 4 data frames in mode 16
        let b = build_bulletin(&document, "W1AW/P", MODE_85, 2, 9).unwrap();
        assert_eq!(b.data_frames, 4);
        let mut log = ListenLog::new();
        let mut asm = Assembler::new();
        log.start("Test input");
        log.audio(&vec![0i16; 8000]);
        log.modem_synced("W1AW");
        feed(&mut log, &mut asm, "W1AW", &b.frames[0]);
        feed(&mut log, &mut asm, "W1AW", &b.frames[0]);
        log.payload_failed("W1AW");
        feed(&mut log, &mut asm, "W1AW", &b.frames[2]);
        feed(&mut log, &mut asm, "W1AW", &b.frames[3]);
        feed(&mut log, &mut asm, "W1AW", &b.frames[4]);
        assert_eq!(texts(&mut log), vec![
            "Listening on Test input.",
            "Audio input is silent.",
            "Synced to a frame from W1AW.",
            "Received part 1 of 4 from W1AW.",
            "Collecting from W1AW: 1 of 4 frames, need 3 more of 6.",
            "Received part 1 of 4 from W1AW. Duplicate ignored.",
            "Frame from W1AW did not decode, discarded.",
            "Received part 3 of 4 from W1AW.",
            "1 missing (part 2), waiting for parity.",
            "Collecting from W1AW: 2 of 4 frames, need 2 more of 6.",
            "Received part 4 of 4 from W1AW.",
            "Collecting from W1AW: 3 of 4 frames, need 1 more of 6.",
            "Received parity frame 1 of 2 from W1AW.",
            "Reassembling: parity rebuilt 1 missing data frame (part 2) using 1 parity frame.",
            "Card received from W1AW/P, 300 bytes.",
        ]);
        assert_eq!(log.status(), "Card received from W1AW/P, 300 bytes.");
        feed(&mut log, &mut asm, "W1AW", &b.frames[5]);
        assert_eq!(texts(&mut log), vec!["Received parity frame 2 of 2 from W1AW. Duplicate ignored; that bulletin was already received."]);
        log.stop("");
        assert_eq!(texts(&mut log), vec!["Listening stopped."]);
    }

    #[test]
    fn audio_levels_no_signal_and_no_parity_gap() {
        let mut log = ListenLog::new();
        log.start("");
        log.audio(&vec![60i16; 8000]); // about -55 dBFS
        log.audio(&vec![12000i16; 8000]);
        log.audio(&vec![32767i16; 8000]);
        log.audio(&vec![1000i16; 64_000]);
        let b = build_bulletin(&[1u8; 200], "K2XYZ", MODE_85, 0, 3).unwrap();
        let mut asm = Assembler::new();
        feed(&mut log, &mut asm, "K2XYZ", &b.frames[2]);
        assert_eq!(texts(&mut log), vec![
            "Listening.",
            "Audio level low.",
            "Audio level ok.",
            "Audio level clipping.",
            "Audio level ok.",
            "No signal yet.",
            "Received part 3 of 3 from K2XYZ.",
            "2 missing (part 1, 2), no parity to repair.",
            "Collecting from K2XYZ: 1 of 3 frames, 2 to go.",
        ]);
        assert_eq!(log.status(), "Receiving a bulletin from K2XYZ: 1 of 3 frames.");
    }

    #[test]
    fn log_is_capped() {
        let mut log = ListenLog::new();
        log.start("");
        for _ in 0..80 {
            log.preamble_failed();
        }
        assert_eq!(log.take_events().len(), MAX_LOG);
    }
}

#[cfg(test)]
mod progress_tests {
    use super::*;
    use crate::framing::{build_bulletin, Assembler, MODE_85};

    fn feed(log: &mut ListenLog, asm: &mut Assembler, call: &str, frame: &[u8]) {
        match asm.push(call, MODE_85, frame) {
            Ok(Some(msg)) => log.frame(call, MODE_85, frame, FrameOutcome::Bulletin { call: &msg.callsign, document_bytes: msg.document.len() }),
            Ok(None) => log.frame(call, MODE_85, frame, FrameOutcome::Collecting),
            Err(e) => log.frame(call, MODE_85, frame, FrameOutcome::Rejected { reason: &e }),
        }
    }

    #[test]
    fn progress_follows_frames_and_marks_parity_rebuilds() {
        let b = build_bulletin(&vec![7u8; 300], "W1AW/P", MODE_85, 2, 9).unwrap();
        assert_eq!(b.data_frames, 4);
        let mut log = ListenLog::new();
        let mut asm = Assembler::new();
        assert_eq!(log.progress().state, "idle");
        log.start("Test input");
        assert_eq!(log.progress().state, "listening");
        feed(&mut log, &mut asm, "W1AW", &b.frames[0]);
        feed(&mut log, &mut asm, "W1AW", &b.frames[2]);
        let p = log.progress().clone();
        assert_eq!((p.state, p.needed, p.received, p.have), ("receiving", 4, 2, 2));
        assert_eq!(p.slots, vec!["received", "missing", "received", "missing"]);
        feed(&mut log, &mut asm, "W1AW", &b.frames[3]);
        feed(&mut log, &mut asm, "W1AW", &b.frames[4]);
        let p = log.progress().clone();
        assert_eq!((p.state, p.needed, p.received, p.rebuilt), ("complete", 4, 3, 1));
        assert_eq!(p.slots, vec!["received", "rebuilt", "received", "received"]);
        log.stop("");
        assert_eq!(log.progress().state, "idle");
    }
}
