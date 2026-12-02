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
        let mut keys = Vec::with_capacity(k2);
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
            ctx2[*k as usize] = Some(i as u16);
        }
        let cum = |row: &[u16]| -> Vec<u32> {
            let mut c = Vec::with_capacity(row.len() + 1);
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
