//! STX1 short-text decoder (library 6). Tables live in `scribe/lib/stx1.bin`.
//! The coder is the 32-bit Witten–Neal–Cleary arithmetic coder, MSB first.

use crate::{fuel, read::ReadError};
use std::cell::Cell;
use flate2::read::ZlibDecoder;
use std::io::Read;
use std::sync::OnceLock;

const NSYM: usize = 97;
const TOP: u64 = (1 << 32) - 1;
const HALF: u64 = 1 << 31;
const QTR: u64 = 1 << 30;
const THREE_QTR: u64 = 3 << 30;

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

#[deny(clippy::arithmetic_side_effects)]
fn cum_of(a: usize, b: usize) -> Option<&'static [u32]> {
    let m = model();
    let context = a.checked_mul(NSYM)?.checked_add(b)?;
    match *m.ctx2.get(context)? {
        Some(i) => m.cum2.get(usize::from(i)).map(Vec::as_slice),
        None => m.cum1.get(b).map(Vec::as_slice),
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
        let cum = cum_of(a, b)?;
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

pub(crate) const ARITH_ERR: &str = "invalid STX1 arithmetic state";
pub(crate) const OUTPUT_ERR: &str = "STX1 expanded text exceeds receive limit";
pub(crate) const MAX_OUTPUT: usize = 1_048_576;
const MAX_STRING: usize = 100_000;

thread_local! {
    static LEFT: Cell<Option<usize>> = const { Cell::new(None) };
}

/// An aggregate, independent of general receive fuel. Nested SCHEM and
/// extension decoding share it; abandoned text does not refund prior output.
pub(crate) struct Scope(bool);

impl Scope {
    pub(crate) fn enter() -> Self {
        LEFT.with(|left| {
            let outer = left.get().is_none();
            if outer { left.set(Some(MAX_OUTPUT)); }
            Self(outer)
        })
    }
}

impl Drop for Scope {
    fn drop(&mut self) {
        if self.0 { LEFT.with(|left| left.set(None)); }
    }
}

fn output() -> bool {
    if fuel::is_bundled_asset() { return true; }
    LEFT.with(|left| match left.get().and_then(|n| n.checked_sub(1)) {
        Some(next) => { left.set(Some(next)); true }
        None => false,
    })
}

fn require(ok: bool, reason: &'static str, error: &mut &'static str) -> Option<()> {
    if !ok {
        *error = reason;
        return None;
    }
    Some(())
}

pub fn decode(data: &[u8]) -> Result<String, ReadError> {
    let _scope = Scope::enter();
    let mut error = ARITH_ERR;
    decode_checked(data, &mut error).ok_or_else(|| ReadError(error.into()))
}

#[deny(clippy::arithmetic_side_effects)]
fn decode_checked(data: &[u8], error: &mut &'static str) -> Option<String> {
    require(fuel::charge(32), fuel::EXHAUSTED, error)?;
    let mut bits = data.iter().copied().flat_map(|by| (0..8).rev().map(move |k| {
        by.checked_shr(k).map(|shifted| shifted & 1)
    }));
    // STX deliberately zero-fills omitted trailing bits.
    let mut take = || bits.next().unwrap_or(Some(0)).map(u64::from);
    let mut v = 0u64;
    for _ in 0..32 {
        v = v.checked_mul(2)?.checked_add(take()?)?;
    }
    let mut lo = 0u64;
    let mut hi = TOP;
    let mut a = 0usize;
    let mut b = 0usize;
    let mut out = String::new();
    loop {
        require(fuel::charge(1), fuel::EXHAUSTED, error)?;
        if lo > v || v > hi || hi > TOP {
            return None;
        }
        let cum = cum_of(a, b)?;
        let tot = u64::from(*cum.last()?);
        let rng = hi.checked_sub(lo)?.checked_add(1)?;
        let target = v.checked_sub(lo)?.checked_add(1)?.checked_mul(tot)?
            .checked_sub(1)?.checked_div(rng)?;
        let mut l = 0usize;
        let mut r = ALPHA.len(); // End-of-text follows the last alphabet symbol.
        while l < r {
            let mid = l.checked_add(r)?.checked_add(1)?.checked_div(2)?;
            if u64::from(*cum.get(mid)?) <= target {
                l = mid;
            } else {
                r = mid.checked_sub(1)?;
            }
        }
        let x = l;
        let upper = u64::from(*cum.get(x.checked_add(1)?)?);
        let lower = u64::from(*cum.get(x)?);
        hi = lo.checked_add(rng.checked_mul(upper)?.checked_div(tot)?)?.checked_sub(1)?;
        lo = lo.checked_add(rng.checked_mul(lower)?.checked_div(tot)?)?;
        if lo > v || v > hi {
            return None;
        }
        loop {
            let offset = if hi < HALF {
                0
            } else if lo >= HALF {
                HALF
            } else if lo >= QTR && hi < THREE_QTR {
                QTR
            } else {
                break;
            };
            require(fuel::charge(1), fuel::EXHAUSTED, error)?;
            lo = lo.checked_sub(offset)?.checked_mul(2)?;
            hi = hi.checked_sub(offset)?.checked_mul(2)?.checked_add(1)?;
            v = v.checked_sub(offset)?.checked_mul(2)?.checked_add(take()?)?;
        }
        if x == ALPHA.len() {
            return Some(out);
        }
        require(out.len() < MAX_STRING && output(), OUTPUT_ERR, error)?;
        out.push(char::from(*ALPHA.get(x)?));
        a = b;
        b = x;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn legitimate_text_roundtrips_across_contexts() {
        for message in [" ", "12345", "CQ CQ TEST", "Hello from SCRIBE!\nSecond line.", "~\n"] {
            let encoded = encode(message).unwrap();
            assert_eq!(decode(&encoded).unwrap(), message);
        }
    }

    #[test]
    fn aggregate_output_limit_from_full_stream_preserves_raw_sibling() {
        use crate::decode::{decode as receive, Policy};
        use serde_json::json;
        let message = "Generator fuel and cots".to_owned();
        let document = json!({"form":"stream", "version":1, "libset":1, "chunks":[
            {"type":"D", "pass":0, "ops":[["TEXT",[0,0],message]]},
            {"type":"D", "pass":1, "ops":[["TEXT",[0,0],message]]},
            {"type":"D", "pass":2, "ops":[["NOP"]]}
        ]});
        let wire = crate::encode_doc(&document).unwrap();
        assert_eq!(receive(&wire, Policy::Reject).unwrap().value["chunks"].as_array().unwrap().len(), 3);
        LEFT.with(|left| left.set(Some(message.len())));
        let _isolated = Scope(true);
        let got = receive(&wire, Policy::Reject).unwrap();
        let chunks = got.value["chunks"].as_array().unwrap();
        assert_eq!(chunks.len(), 2);
        assert_eq!(chunks[0]["pass"], 0);
        assert_eq!(chunks[1]["pass"], 2);
        assert!(got.value["warnings"].as_array().unwrap().iter()
            .any(|warning| warning.as_str().is_some_and(|text| text.contains(OUTPUT_ERR))));
    }

    #[test]
    fn unicode_text_cannot_alias_a_short_text_symbol() {
        assert!(codable("A\n"));
        assert_eq!(decode(&encode("A\n").unwrap()).unwrap(), "A\n");
        // A non-ASCII character is not an STX1 symbol even if its low byte
        // would match the bundled ASCII alphabet. Keep it as raw UTF-8.
        assert!(!codable("Ł"));
        assert_eq!(encode("Ł"), None);
    }
}
