//! FFI to the vendored Rattlegram encoder and decoder (8 kHz).

use std::ffi::CString;
use std::os::raw::{c_char, c_int, c_void};

pub const SYMBOL_SAMPLES: usize = 1440;
pub const SAMPLE_RATE: u32 = 8000;

#[repr(C)]
#[derive(Copy, Clone)]
struct ScribeFmMsg {
    mode: i32,
    flips: i32,
    call: [u8; 16],
    payload: [u8; 170],
    length: i32,
}

extern "C" {
    fn scribe_fm_modem_new() -> *mut c_void;
    fn scribe_fm_modem_free(p: *mut c_void);
    fn scribe_fm_reset_rx(p: *mut c_void);
    fn scribe_fm_tx(
        p: *mut c_void,
        payload: *const u8,
        length: c_int,
        call: *const c_char,
        carrier: c_int,
        noise: c_int,
        stock: c_int,
        n_out: *mut c_int,
    ) -> *mut i16;
    fn scribe_fm_free_samples(p: *mut i16);
    fn scribe_fm_rx(
        p: *mut c_void,
        samples: *const i16,
        n: c_int,
        out: *mut ScribeFmMsg,
        max_out: c_int,
    ) -> c_int;
    fn scribe_fm_listen_events(p: *mut c_void, out: *mut ScribeFmListen, max_out: c_int) -> c_int;
}

/// Matches `ScribeFmListen` in cpp/modem_api.cc.
#[repr(C)]
#[derive(Copy, Clone)]
struct ScribeFmListen {
    kind: i32,
    mode: i32,
    call: [u8; 16],
}

/// What the Rattlegram decoder reported while processing audio, besides decoded frames.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ModemListen {
    /// The preamble decoded and its check passed: the decoder is synced to a frame.
    Synced { call: String, mode: u8 },
    /// A sync candidate whose preamble did not decode or failed its check.
    PreambleFailed,
    /// A preamble decoded, but its mode or callsign is not usable.
    PreambleUnsupported,
    /// A Rattlegram ping (preamble mode 0).
    Ping,
    /// A synced frame ended, but its payload did not decode.
    PayloadFailed { call: String },
}

pub struct Modem {
    ptr: *mut c_void,
}

unsafe impl Send for Modem {}

impl Modem {
    pub fn new() -> Result<Self, String> {
        let ptr = unsafe { scribe_fm_modem_new() };
        if ptr.is_null() {
            Err("the modem could not be allocated".into())
        } else {
            Ok(Self { ptr })
        }
    }

    pub fn reset_rx(&mut self) {
        unsafe { scribe_fm_reset_rx(self.ptr) }
    }

    /// `stock` selects Rattlegram's NUL-terminated configure(). Otherwise `length`
    /// is explicit and a 0x00 in the payload is data.
    pub fn encode(&mut self, payload: &[u8], length: usize, call: &str, noise: i32, stock: bool) -> Result<Vec<i16>, String> {
        let mut buf = [0u8; 170];
        let n = length.min(payload.len()).min(170);
        buf[..n].copy_from_slice(&payload[..n]);
        let cs = CString::new(call).map_err(|_| "callsign contains a zero byte".to_string())?;
        let mut n_out: c_int = 0;
        let ptr = unsafe {
            scribe_fm_tx(
                self.ptr,
                buf.as_ptr(),
                n as c_int,
                cs.as_ptr(),
                crate::airtime::CARRIER_HZ,
                noise,
                if stock { 1 } else { 0 },
                &mut n_out,
            )
        };
        if ptr.is_null() || n_out <= 0 {
            return Err("the encoder produced no audio".into());
        }
        let pcm = unsafe { std::slice::from_raw_parts(ptr, n_out as usize) }.to_vec();
        unsafe { scribe_fm_free_samples(ptr) };
        Ok(pcm)
    }

    pub fn push(&mut self, samples: &[i16]) -> Vec<RxFrame> {
        self.drain(samples, false)
    }

    /// Drain the decoder observations queued since the last call.
    pub fn take_listen(&mut self) -> Vec<ModemListen> {
        let mut out = [ScribeFmListen { kind: 0, mode: 0, call: [0; 16] }; 64];
        let n = unsafe { scribe_fm_listen_events(self.ptr, out.as_mut_ptr(), out.len() as c_int) };
        out.iter()
            .take(n.max(0) as usize)
            .filter_map(|e| {
                let end = e.call.iter().position(|c| *c == 0).unwrap_or(e.call.len());
                let call = String::from_utf8_lossy(&e.call[..end]).trim().to_string();
                Some(match e.kind {
                    1 => ModemListen::Synced { call, mode: e.mode as u8 },
                    2 => ModemListen::PreambleFailed,
                    3 => ModemListen::PreambleUnsupported,
                    4 => ModemListen::Ping,
                    5 => ModemListen::PayloadFailed { call },
                    _ => return None,
                })
            })
            .collect()
    }

    pub fn finish(&mut self) -> Vec<RxFrame> {
        let pad = vec![0i16; SYMBOL_SAMPLES * 24];
        self.drain(&pad, true)
    }

    fn drain(&mut self, samples: &[i16], _end: bool) -> Vec<RxFrame> {
        let mut out = [ScribeFmMsg {
            mode: 0,
            flips: 0,
            call: [0; 16],
            payload: [0; 170],
            length: 0,
        }; 8];
        let n = unsafe {
            scribe_fm_rx(
                self.ptr,
                samples.as_ptr(),
                samples.len() as c_int,
                out.as_mut_ptr(),
                out.len() as c_int,
            )
        };
        let mut frames = Vec::new();
        for msg in out.iter().take(n.max(0) as usize) {
            let len = msg.length.max(0) as usize;
            if len == 0 || len > 170 {
                continue;
            }
            let end = msg.call.iter().position(|c| *c == 0).unwrap_or(msg.call.len());
            let call = String::from_utf8_lossy(&msg.call[..end]).trim().to_string();
            frames.push(RxFrame {
                mode: msg.mode as u8,
                flips: msg.flips,
                call,
                payload: msg.payload[..len].to_vec(),
            });
        }
        frames
    }
}

impl Drop for Modem {
    fn drop(&mut self) {
        if !self.ptr.is_null() {
            unsafe { scribe_fm_modem_free(self.ptr) }
        }
    }
}

#[derive(Clone, Debug)]
pub struct RxFrame {
    pub mode: u8,
    pub flips: i32,
    pub call: String,
    pub payload: Vec<u8>,
}

pub fn encode_frames(frames: &[Vec<u8>], call: &str, noise_symbols: i32) -> Result<Vec<i16>, String> {
    let mut modem = Modem::new()?;
    let mut pcm = Vec::new();
    for (i, frame) in frames.iter().enumerate() {
        let noise = if i == 0 { noise_symbols } else { 0 };
        pcm.extend(modem.encode(frame, frame.len(), call, noise, false)?);
    }
    Ok(pcm)
}

pub fn decode_all(pcm: &[i16]) -> Result<Vec<RxFrame>, String> {
    let mut modem = Modem::new()?;
    let mut got = modem.push(pcm);
    got.extend(modem.finish());
    Ok(got)
}
