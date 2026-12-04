//! STX1 short-text decoder (library 6). Tables live in `scribe/lib/stx1.bin`.
//! The coder is the 32-bit Witten–Neal–Cleary arithmetic coder, MSB first.

use flate2::read::ZlibDecoder;
use std::io::Read;
use std::sync::OnceLock;

const NSYM: usize = 97;
const TOP: u64 = (1 << 32) - 1;
const HALF: u64 = 1 << 31;
const QTR: u64 = 1 << 30;

struct Model {
    /// context (a * NSYM + b) -> order-2 table index
    ctx2: Vec<Option<u16>>,
    cum1: Vec<Vec<u32>>,
    cum2: Vec<Vec<u32>>,
}

fn model() -> &'static Model {
    static M: OnceLock<Model> = OnceLock::new();
    M.get_or_init(|| {
        let raw_z = include_bytes!("../../../scribe/lib/stx1.bin");
        let mut z = ZlibDecoder::new(&raw_z[..]);
        let mut raw = Vec::new();
        z.read_to_end(&mut raw).expect("stx1 dictionary");
        assert!(raw.starts_with(b"STX1"), "stx1 magic");
        let nsym = u16::from_le_bytes([raw[4], raw[5]]) as usize;
        let k2 = u16::from_le_bytes([raw[6], raw[7]]) as usize;
        assert_eq!(nsym, NSYM);
        let mut off = 8;
        let mut keys = Vec::with_capacity(crate::read::cap(k2));
        for _ in 0..k2 {
            keys.push(u16::from_le_bytes([raw[off], raw[off + 1]]));
            off += 2;
        }
        let mut t1 = vec![0u16; nsym * nsym];
        for i in 0..t1.len() {
            t1[i] = u16::from_le_bytes([raw[off], raw[off + 1]]);
            off += 2;
        }
        let mut t2 = vec![0u16; k2 * nsym];
        for i in 0..t2.len() {
            t2[i] = u16::from_le_bytes([raw[off], raw[off + 1]]);
            off += 2;
        }
        let mut ctx2 = vec![None; nsym * nsym];
        for (i, k) in keys.iter().enumerate() {
            ctx2[*k as usize] = Some(u16::try_from(i).expect("the bundled table count is u16"));
        }
        let cum = |row: &[u16]| -> Vec<u32> {
            let mut c = Vec::with_capacity(crate::read::cap(row.len() + 1));
            c.push(0);
            let mut s = 0u32;
            for &v in row {
                s += v as u32;
                c.push(s);
            }
            c
        };
        let cum1 = (0..nsym).map(|b| cum(&t1[b * nsym..(b + 1) * nsym])).collect();
        let cum2 = (0..k2).map(|i| cum(&t2[i * nsym..(i + 1) * nsym])).collect();
        Model { ctx2, cum1, cum2 }
    })
}

fn cum_of(a: usize, b: usize) -> &'static [u32] {
    let m = model();
    match m.ctx2[a * NSYM + b] {
        Some(i) => &m.cum2[i as usize],
        None => &m.cum1[b],
    }
}

const ALPHA: &[u8] = b" !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~\n";

pub fn codable(s: &str) -> bool {
    s.bytes().all(|c| ALPHA.contains(&c))
}

/// STX1 encode. Trailing zero bytes are dropped, matching `textcode.encode`.
pub fn encode(s: &str) -> Option<Vec<u8>> {
    if s.is_empty() || !codable(s) {
        return None;
    }
    let mut syms = Vec::new();
    for b in s.bytes() {
        let i = ALPHA.iter().position(|&a| a == b)?;
        syms.push(i);
    }
    syms.push(NSYM - 1);
    let mut lo = 0u64;
    let mut hi = TOP;
    let mut pending = 0usize;
    let mut bits = Vec::new();
    let out_bit = |bit: u8, pending: &mut usize, bits: &mut Vec<u8>| {
        bits.push(bit);
        for _ in 0..*pending {
            bits.push(1 - bit);
        }
        *pending = 0;
    };
    let mut a = 0usize;
    let mut b = 0usize;
    for &x in &syms {
        let cum = cum_of(a, b);
        let tot = *cum.last().unwrap() as u64;
        let rng = hi - lo + 1;
        hi = lo + rng * cum[x + 1] as u64 / tot - 1;
        lo += rng * cum[x] as u64 / tot;
        loop {
            if hi < HALF {
                out_bit(0, &mut pending, &mut bits);
            } else if lo >= HALF {
                out_bit(1, &mut pending, &mut bits);
                lo -= HALF;
                hi -= HALF;
            } else if lo >= QTR && hi < HALF + QTR {
                pending += 1;
                lo -= QTR;
                hi -= QTR;
            } else {
                break;
            }
            lo *= 2;
            hi = hi * 2 + 1;
        }
        a = b;
        b = x;
    }
    pending += 1;
    out_bit(if lo < QTR { 0 } else { 1 }, &mut pending, &mut bits);
    while bits.len() % 8 != 0 {
        bits.push(0);
    }
    let mut by = Vec::new();
    for chunk in bits.chunks(8) {
        let mut v = 0u8;
        for bt in chunk {
            v = (v << 1) | bt;
        }
        by.push(v);
    }
    while by.last() == Some(&0) {
        by.pop();
    }
    Some(by)
}

pub fn decode(data: &[u8]) -> String {
    let mut bits = data.iter().copied().flat_map(|by| (0..8).rev().map(move |k| (by >> k) & 1));
    let mut take = || bits.next().unwrap_or(0) as u64;
    let mut v = 0u64;
    for _ in 0..32 {
        v = (v << 1) | take();
    }
    let mut lo = 0u64;
    let mut hi = TOP;
    let mut a = 0usize; // space
    let mut b = 0usize;
    // space is index 0
    let mut out = String::new();
    for _ in 0..100_000 {
        let cum = cum_of(a, b);
        let tot = *cum.last().unwrap() as u64;
        let rng = hi - lo + 1;
        let target = ((v - lo + 1) * tot - 1) / rng;
        let mut l = 0usize;
        let mut r = NSYM - 1;
        while l < r {
            let mid = (l + r + 1) / 2;
            if (cum[mid] as u64) <= target {
                l = mid;
            } else {
                r = mid - 1;
            }
        }
        let x = l;
        hi = lo + rng * cum[x + 1] as u64 / tot - 1;
        lo += rng * cum[x] as u64 / tot;
        loop {
            if hi < HALF {
            } else if lo >= HALF {
                lo -= HALF;
                hi -= HALF;
                v -= HALF;
            } else if lo >= QTR && hi < HALF + QTR {
                lo -= QTR;
                hi -= QTR;
                v -= QTR;
            } else {
                break;
            }
            lo *= 2;
            hi = hi * 2 + 1;
            v = v * 2 + take();
        }
        if x == NSYM - 1 {
            break;
        }
        out.push(ALPHA[x] as char);
        a = b;
        b = x;
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unicode_text_cannot_alias_a_short_text_symbol() {
        assert!(codable("A\n"));
        assert_eq!(decode(&encode("A\n").unwrap()), "A\n");
        // A non-ASCII character is not an STX1 symbol even if its low byte
        // would match the bundled ASCII alphabet. Keep it as raw UTF-8.
        assert!(!codable("Ł"));
        assert_eq!(encode("Ł"), None);
    }
}
