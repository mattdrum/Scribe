//! Airtime of one bulletin. A symbol is 180 ms (1440 samples at 8 kHz).

use crate::framing::data_capacity;

pub const SYMBOL_S: f64 = 1440.0 / 8000.0;
pub const CARRIER_HZ: i32 = 1500;
pub const LEAD_DEFAULT_S: f64 = 0.36;
/// Rattlegram symbols after the lead-in, including the closing silence that is the gap.
pub const FRAME_SYMBOLS: u32 = 7;

#[derive(Clone, Debug, PartialEq)]
pub struct Airtime {
    pub data_frames: usize,
    pub parity_frames: usize,
    pub frames: usize,
    pub lead_symbols: u32,
    pub seconds: f64,
}

pub fn lead_symbols(lead_s: f64) -> u32 {
    let n = (lead_s / SYMBOL_S).round();
    if n < 0.0 {
        0
    } else if n > 16.0 {
        16
    } else {
        n as u32
    }
}

pub fn estimate(app_len: usize, mode: u8, parity: u8, lead_s: f64) -> Result<Airtime, String> {
    let cap = data_capacity(mode).ok_or_else(|| format!("unknown mode {mode}"))?;
    if parity > 15 {
        return Err("at most 15 parity frames".into());
    }
    if app_len == 0 {
        return Err("empty bulletin".into());
    }
    let data_frames = app_len.div_ceil(cap);
    if data_frames > 64 {
        return Err("bulletin needs more than 64 data frames; shorten it or use a faster mode".into());
    }
    if data_frames + parity as usize > 255 {
        return Err("too many frames for one Reed-Solomon code".into());
    }
    let frames = data_frames + parity as usize;
    let lead = lead_symbols(lead_s);
    let symbols = lead as usize + FRAME_SYMBOLS as usize * frames;
    Ok(Airtime {
        data_frames,
        parity_frames: parity as usize,
        frames,
        lead_symbols: lead,
        seconds: symbols as f64 * SYMBOL_S,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(bytes: usize, mode: u8, frames: usize, seconds: f64, with_one: f64) {
        let a = estimate(bytes, mode, 0, LEAD_DEFAULT_S).unwrap();
        assert_eq!(a.frames, frames, "{bytes} mode {mode}");
        assert!((a.seconds - seconds).abs() < 0.02, "{} vs {seconds}", a.seconds);
        let b = estimate(bytes, mode, 1, LEAD_DEFAULT_S).unwrap();
        assert!((b.seconds - with_one).abs() < 0.02, "{} vs {with_one}", b.seconds);
    }

    #[test]
    fn matches_the_research_table() {
        // research/fm/results/airtime_rattlegram_framing.md
        row(546, 14, 4, 5.40, 6.66);
        row(546, 15, 5, 6.66, 7.92);
        row(546, 16, 7, 9.18, 10.44);
        row(709, 14, 5, 6.66, 7.92);
        row(709, 15, 6, 7.92, 9.18);
        row(709, 16, 9, 11.70, 12.96);
        row(296, 14, 2, 2.88, 4.14);
        row(296, 15, 3, 4.14, 5.40);
        row(296, 16, 4, 5.40, 6.66);
        row(2048, 14, 13, 16.74, 18.00);
        row(2048, 15, 17, 21.78, 23.04);
        row(2048, 16, 26, 33.12, 34.38);
    }
}
