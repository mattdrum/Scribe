//! In-payload framing for a SCRIBE bulletin. Normative text: SPEC §33.
//!
//! Rattlegram already carries the base callsign in the preamble. These five
//! bytes sit at the front of each Rattlegram payload and are published so the
//! bulletin is not an obscured code.

use reed_solomon_erasure::galois_8::ReedSolomon;

pub const DATA_HEADER: usize = 5;
pub const MODE_85: u8 = 16;
pub const MODE_FAST: u8 = 15;
pub const MODE_170: u8 = 14;
const MAGIC: u8 = 0xA0;
const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";

pub fn mode_capacity(mode: u8) -> Option<usize> {
    match mode {
        MODE_170 => Some(170),
        MODE_FAST => Some(128),
        MODE_85 => Some(85),
        _ => None,
    }
}

pub fn data_capacity(mode: u8) -> Option<usize> {
    mode_capacity(mode).map(|n| n - DATA_HEADER)
}

pub fn on_air_document(bytes: &[u8]) -> &[u8] {
    if bytes.starts_with(FILE_MAGIC) {
        &bytes[FILE_MAGIC.len()..]
    } else {
        bytes
    }
}

/// `(base callsign for the preamble, suffix including the slash)`.
pub fn split_callsign(full: &str) -> Result<(String, String), String> {
    let full = full.trim();
    if full.is_empty() {
        return Err("A callsign is required.".into());
    }
    let (base, suffix) = match full.split_once('/') {
        Some((b, s)) => (b, format!("/{s}")),
        None => (full, String::new()),
    };
    if suffix.len() > 16 {
        return Err("The callsign suffix is longer than 16 bytes.".into());
    }
    let mut out = String::new();
    for ch in base.chars() {
        if out.chars().count() == 9 {
            break;
        }
        if ch.is_ascii_alphanumeric() || ch == ' ' {
            out.push(ch.to_ascii_uppercase());
        } else {
            return Err(format!("'{ch}' cannot go in the Rattlegram preamble. Put a suffix such as /P after the callsign."));
        }
    }
    let out = out.trim().to_string();
    if out.is_empty() {
        return Err("A callsign is required.".into());
    }
    Ok((out, suffix.to_ascii_uppercase()))
}

pub fn application_len(document: &[u8], suffix: &str) -> usize {
    1 + suffix.len() + on_air_document(document).len()
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct FrameHeader {
    pub msg_id: u8,
    pub index: u8,
    pub count: u8,
    pub parity: u8,
    pub last_len: u8,
}

#[derive(Clone, Debug)]
pub struct Bulletin {
    pub frames: Vec<Vec<u8>>,
    pub base_call: String,
    pub suffix: String,
    pub msg_id: u8,
    pub data_frames: usize,
    pub parity_frames: usize,
}

pub fn build_bulletin(
    document: &[u8],
    callsign: &str,
    mode: u8,
    parity: u8,
    msg_id: u8,
) -> Result<Bulletin, String> {
    let (base_call, suffix) = split_callsign(callsign)?;
    let cap = data_capacity(mode).ok_or_else(|| format!("unknown mode {mode}"))?;
    let mode_len = mode_capacity(mode).unwrap();
    let doc = on_air_document(document);
    let mut app = Vec::with_capacity(1 + suffix.len() + doc.len());
    app.push(suffix.len() as u8);
    app.extend_from_slice(suffix.as_bytes());
    app.extend_from_slice(doc);
    if app.is_empty() {
        return Err("empty bulletin".into());
    }
    let k = app.len().div_ceil(cap);
    if k == 0 || k > 64 {
        return Err("bulletin needs more than 64 data frames".into());
    }
    if parity > 15 || k + parity as usize > 255 {
        return Err("too many parity frames".into());
    }
    let last_len = {
        let rem = app.len() % cap;
        if rem == 0 { cap } else { rem }
    };
    if last_len > 255 {
        return Err("frame longer than the length byte".into());
    }
    let mut bodies = vec![vec![0u8; cap]; k];
    for (i, chunk) in app.chunks(cap).enumerate() {
        bodies[i][..chunk.len()].copy_from_slice(chunk);
    }
    if parity > 0 {
        let rs = ReedSolomon::new(k, parity as usize).map_err(|e| e.to_string())?;
        let mut shards: Vec<Vec<u8>> = bodies.clone();
        for _ in 0..parity {
            shards.push(vec![0u8; cap]);
        }
        rs.encode(&mut shards).map_err(|e| e.to_string())?;
        bodies = shards;
    }
    let count = k as u8;
    let mut frames = Vec::with_capacity(bodies.len());
    for (index, body) in bodies.iter().enumerate() {
        let mut frame = vec![0u8; mode_len];
        write_header(
            &mut frame,
            &FrameHeader {
                msg_id,
                index: index as u8,
                count,
                parity,
                last_len: last_len as u8,
            },
        );
        frame[DATA_HEADER..].copy_from_slice(body);
        frames.push(frame);
    }
    Ok(Bulletin {
        frames,
        base_call,
        suffix,
        msg_id,
        data_frames: k,
        parity_frames: parity as usize,
    })
}

fn write_header(frame: &mut [u8], h: &FrameHeader) {
    frame[0] = h.msg_id;
    frame[1] = h.index;
    frame[2] = h.count;
    frame[3] = MAGIC | (h.parity & 0x0f);
    frame[4] = h.last_len;
}

pub fn parse_header(payload: &[u8], mode: u8) -> Option<FrameHeader> {
    let cap = data_capacity(mode)?;
    let need = mode_capacity(mode)?;
    if payload.len() < need {
        return None;
    }
    let parity = payload[3];
    if parity & 0xf0 != MAGIC || parity & 0x0f > 15 {
        return None;
    }
    let h = FrameHeader {
        msg_id: payload[0],
        index: payload[1],
        count: payload[2],
        parity: parity & 0x0f,
        last_len: payload[4],
    };
    if h.count == 0 || h.count > 64 {
        return None;
    }
    let total = h.count as usize + h.parity as usize;
    if total == 0 || total > 255 || h.index as usize >= total {
        return None;
    }
    if h.last_len == 0 || h.last_len as usize > cap {
        return None;
    }
    Some(h)
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Assembled {
    pub callsign: String,
    pub base_call: String,
    pub suffix: String,
    pub document: Vec<u8>,
    pub msg_id: u8,
    pub data_frames: u8,
    pub parity_frames: u8,
}

#[derive(Clone)]
struct Partial {
    header: FrameHeader,
    mode: u8,
    base_call: String,
    bodies: Vec<Option<Vec<u8>>>,
}

#[derive(Default)]
pub struct Assembler {
    open: Vec<Partial>,
}

impl Assembler {
    pub fn new() -> Self {
        Self { open: Vec::new() }
    }

    /// Feed one Rattlegram payload. A finished bulletin is returned when enough
    /// frames have arrived. Anything that is not our header is `None` from this
    /// function; the caller still has the raw payload for the text log.
    pub fn push(&mut self, base_call: &str, mode: u8, payload: &[u8]) -> Result<Option<Assembled>, String> {
        let Some(h) = parse_header(payload, mode) else {
            return Ok(None);
        };
        let cap = data_capacity(mode).unwrap();
        let body = payload[DATA_HEADER..DATA_HEADER + cap].to_vec();
        let call = base_call.trim().to_string();
        let slot = self.open.iter().position(|p| {
            p.mode == mode
                && p.base_call == call
                && p.header.msg_id == h.msg_id
                && p.header.count == h.count
                && p.header.parity == h.parity
        });
        let partial = if let Some(i) = slot {
            &mut self.open[i]
        } else {
            if self.open.len() >= 8 {
                self.open.remove(0);
            }
            let total = h.count as usize + h.parity as usize;
            self.open.push(Partial {
                header: h.clone(),
                mode,
                base_call: call.clone(),
                bodies: vec![None; total],
            });
            self.open.last_mut().unwrap()
        };
        let idx = h.index as usize;
        if partial.bodies[idx].is_none() {
            partial.bodies[idx] = Some(body);
        }
        partial.header.last_len = h.last_len;
        if !recoverable(partial) {
            return Ok(None);
        }
        let done = partial.clone();
        self.open.retain(|p| {
            !(p.mode == done.mode && p.base_call == done.base_call && p.header.msg_id == done.header.msg_id)
        });
        Ok(Some(finish(done)?))
    }
}

fn recoverable(p: &Partial) -> bool {
    let k = p.header.count as usize;
    let have_data = p.bodies[..k].iter().all(|b| b.is_some());
    if have_data {
        return true;
    }
    if p.header.parity == 0 {
        return false;
    }
    p.bodies.iter().filter(|b| b.is_some()).count() >= k
}

fn finish(p: Partial) -> Result<Assembled, String> {
    let k = p.header.count as usize;
    let m = p.header.parity as usize;
    let cap = data_capacity(p.mode).unwrap();
    let mut data: Vec<Vec<u8>> = Vec::with_capacity(k);
    if p.bodies[..k].iter().all(|b| b.is_some()) {
        data.extend(p.bodies[..k].iter().map(|b| b.clone().unwrap()));
    } else {
        let rs = ReedSolomon::new(k, m).map_err(|e| e.to_string())?;
        let mut shards: Vec<Option<Vec<u8>>> = p.bodies.into_iter().collect();
        rs.reconstruct(&mut shards).map_err(|e| e.to_string())?;
        data.extend(shards.into_iter().take(k).map(|s| s.unwrap()));
    }
    let mut app = Vec::new();
    for (i, body) in data.iter().enumerate() {
        if i + 1 == k {
            let n = p.header.last_len as usize;
            if n > body.len() {
                return Err("last frame length past the frame".into());
            }
            app.extend_from_slice(&body[..n]);
        } else {
            app.extend_from_slice(body);
        }
    }
    let _ = cap;
    if app.is_empty() {
        return Err("empty application".into());
    }
    let sl = app[0] as usize;
    if sl > 16 || 1 + sl > app.len() {
        return Err("suffix length in the bulletin is not valid".into());
    }
    let suffix = String::from_utf8_lossy(&app[1..1 + sl]).into_owned();
    let document = app[1 + sl..].to_vec();
    let callsign = format!("{}{suffix}", p.base_call.trim());
    Ok(Assembled {
        callsign,
        base_call: p.base_call,
        suffix,
        document,
        msg_id: p.header.msg_id,
        data_frames: p.header.count,
        parity_frames: p.header.parity,
    })
}

/// A Rattlegram text payload: bytes up to the first 0x00, when they are text.
pub fn rattlegram_text(payload: &[u8]) -> Option<String> {
    let n = payload.iter().position(|b| *b == 0).unwrap_or(payload.len());
    if n == 0 {
        return None;
    }
    let s = std::str::from_utf8(&payload[..n]).ok()?;
    if s.chars().any(|c| c.is_control() && c != '\n' && c != '\r' && c != '\t') {
        return None;
    }
    Some(s.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn suffix_stays_out_of_the_preamble() {
        let (base, suffix) = split_callsign("k4xyz/p").unwrap();
        assert_eq!(base, "K4XYZ");
        assert_eq!(suffix, "/P");
        assert!(split_callsign("K4XYZ/PORTABLE-EXTRA").is_err() || split_callsign("K4XYZ/THIS-IS-WAY-TOO-LONG").is_err());
    }

    #[test]
    fn round_trip_with_a_missing_frame() {
        let doc = b"\x89SCRB\r\n\x1a\x01binary\x00payload";
        // Make it long enough for several mode-16 frames, with interior zeros.
        let mut big = doc.to_vec();
        big.extend(std::iter::repeat(0u8).take(40));
        big.extend(b"tail");
        let b = build_bulletin(&big, "K4XYZ/P", MODE_85, 1, 0x3C).unwrap();
        assert!(b.frames.len() >= 2);
        assert_eq!(b.base_call, "K4XYZ");
        let mut asm = Assembler::new();
        let mut got = None;
        for (i, frame) in b.frames.iter().enumerate() {
            if i == 0 {
                continue; // lose the first data frame; parity must cover it
            }
            got = asm.push("K4XYZ", MODE_85, frame).unwrap();
        }
        let msg = got.expect("parity frame recovers the missing data frame");
        assert_eq!(msg.document, on_air_document(&big));
        assert_eq!(msg.suffix, "/P");
        assert_eq!(msg.callsign, "K4XYZ/P");
    }

    #[test]
    fn text_is_not_a_header() {
        let mut p = vec![0u8; 85];
        let s = b"Hello from the other app";
        p[..s.len()].copy_from_slice(s);
        assert!(parse_header(&p, MODE_85).is_none());
        assert_eq!(rattlegram_text(&p).as_deref(), Some("Hello from the other app"));
    }
}
