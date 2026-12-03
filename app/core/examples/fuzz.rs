//! Mutation fuzzer for the native decoder and renderer.
//!
//! `cargo run --release --example fuzz -- SECONDS SEED OUTDIR CORPUS_DIR...`
//!
//! Takes every `.sbrd` under the corpus directories, mutates it (raw byte edits, plus
//! chunk-aware edits that repair the chunk CRC so the damage reaches the parsers), then
//! runs decode (both policies) and render under `catch_unwind`. Panicking inputs are
//! saved to OUTDIR, de-duplicated by panic location. Slow inputs (over 3 s) are saved too.
use scribe_core::read::{crc16, R};
use scribe_core::{decode, render_doc, Policy};
use std::collections::HashMap;
use std::panic::{self, AssertUnwindSafe};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn below(&mut self, n: usize) -> usize {
        if n == 0 { 0 } else { (self.next() % n as u64) as usize }
    }
}

fn walk(dir: &Path, out: &mut Vec<PathBuf>) {
    if let Ok(rd) = std::fs::read_dir(dir) {
        for e in rd.flatten() {
            let p = e.path();
            if p.is_dir() {
                walk(&p, out);
            } else if p.extension().and_then(|x| x.to_str()) == Some("sbrd") {
                out.push(p);
            }
        }
    }
}

/// (offset of header start in body, [(chunk start, payload start, payload end, end incl crc)])
fn layout(data: &[u8]) -> Option<(usize, Vec<(usize, usize, usize, usize)>)> {
    let off = if data.first() == Some(&0x89) { 8 } else { 0 };
    if data.len() <= off { return None; }
    let body = &data[off..];
    let mut r = R::new(body);
    r.u8().ok()?;
    r.u().ok()?;
    let libset = r.u().ok()?;
    if libset == 0 {
        let n = r.u().ok()?;
        for _ in 0..n { r.u().ok()?; r.u().ok()?; r.raw(2).ok()?; }
    }
    let mut chunks = Vec::new();
    while r.more() {
        let s = r.p;
        r.u8().ok()?;
        let n = r.u().ok()? as usize;
        let ps = r.p;
        r.raw(n).ok()?;
        let pe = r.p;
        r.raw(2).ok()?;
        chunks.push((off + s, off + ps, off + pe, off + r.p));
    }
    Some((off, chunks))
}

fn byte_edit(rng: &mut Rng, b: &mut Vec<u8>, lo: usize, hi: usize) {
    if hi <= lo || hi > b.len() { return; }
    let i = lo + rng.below(hi - lo);
    match rng.below(9) {
        0 => b[i] ^= 1 << rng.below(8),
        1 => b[i] = rng.next() as u8,
        2 => b[i] = [0, 1, 0x7f, 0x80, 0xff, 0xfe][rng.below(6)],
        3 => { let v = rng.next() as u8; b.insert(i, v) }
        4 => { b.remove(i); }
        5 => { // varint-ish blow-up
            let n = 1 + rng.below(9);
            for k in 0..n { b.insert(i, if k == n - 1 { 0x7f } else { 0xff }); }
        }
        6 => { let l = (1 + rng.below(16)).min(b.len() - i); let d: Vec<u8> = b[i..i + l].to_vec(); for (k, x) in d.into_iter().enumerate() { b.insert(i + l + k, x) } }
        7 => { let l = (1 + rng.below(32)).min(b.len() - i); b.drain(i..i + l); }
        _ => { b[i] = b[i].wrapping_add(1 + rng.below(3) as u8) }
    }
}

fn mutate(rng: &mut Rng, base: &[u8], other: &[u8]) -> Vec<u8> {
    let mut b = base.to_vec();
    let mode = rng.below(10);
    let lay = layout(&b);
    let n = 1 + rng.below(4);
    match (mode, &lay) {
        (0, _) => { for _ in 0..n { let l = b.len(); byte_edit(rng, &mut b, 0, l) } }
        (1, _) => { let cut = rng.below(b.len() + 1); b.truncate(cut); }
        (2, _) => { // splice a random slice from another file
            if !other.is_empty() && !b.is_empty() {
                let i = rng.below(b.len());
                let j = rng.below(other.len());
                let l = rng.below((other.len() - j).min(64) + 1);
                let seg = other[j..j + l].to_vec();
                for (k, x) in seg.into_iter().enumerate() { b.insert(i + k, x) }
            }
        }
        (3, Some((off, _))) => { // header edits
            let hi = (*off + 12).min(b.len());
            let lo = *off;
            for _ in 0..n { byte_edit(rng, &mut b, lo, hi) }
        }
        (4, Some((_, ch))) if !ch.is_empty() => { // swap-in a chunk from elsewhere in the same file
            let (s, _, _, e) = ch[rng.below(ch.len())];
            let seg = b[s..e].to_vec();
            let at = if rng.below(2) == 0 { b.len() } else { ch[rng.below(ch.len())].0 };
            for (k, x) in seg.into_iter().enumerate() { b.insert(at + k, x) }
        }
        (_, Some((_, ch))) if !ch.is_empty() => { // payload edits, length and CRC rebuilt
            let (s, ps, pe, e) = ch[rng.below(ch.len())];
            let mut payload = b[ps..pe].to_vec();
            for _ in 0..n { let l = payload.len(); byte_edit(rng, &mut payload, 0, l) }
            let mut chunk = vec![b[s]];
            let mut v = payload.len() as u64;
            loop { let x = (v & 0x7f) as u8; v >>= 7; if v == 0 { chunk.push(x); break } else { chunk.push(x | 0x80) } }
            chunk.extend_from_slice(&payload);
            let c = crc16(&chunk).to_be_bytes();
            chunk.extend_from_slice(&c);
            b.splice(s..e, chunk);
        }
        _ => { for _ in 0..n { let l = b.len(); byte_edit(rng, &mut b, 0, l) } }
    }
    b
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    if a.len() < 5 {
        eprintln!("usage: fuzz SECONDS SEED OUTDIR CORPUS_DIR...");
        std::process::exit(2);
    }
    let secs: u64 = a[1].parse().unwrap();
    let seed: u64 = a[2].parse().unwrap();
    let outdir = PathBuf::from(&a[3]);
    std::fs::create_dir_all(&outdir).unwrap();
    let mut files = Vec::new();
    for d in &a[4..] { walk(Path::new(d), &mut files); }
    files.sort();
    let corpus: Vec<Vec<u8>> = files.iter().map(|p| std::fs::read(p).unwrap()).collect();
    eprintln!("corpus: {} files", corpus.len());

    let last_panic: Arc<Mutex<String>> = Arc::new(Mutex::new(String::new()));
    {
        let lp = last_panic.clone();
        panic::set_hook(Box::new(move |info| {
            let loc = info.location().map(|l| format!("{}:{}", l.file(), l.line())).unwrap_or_default();
            let msg = if let Some(s) = info.payload().downcast_ref::<&str>() { s.to_string() }
                else if let Some(s) = info.payload().downcast_ref::<String>() { s.clone() } else { String::new() };
            *lp.lock().unwrap() = format!("{loc}: {msg}");
        }));
    }
    // watchdog: any single input running > 30 s is a hang; save it and abort
    let started = Arc::new(AtomicU64::new(0));
    let epoch = Instant::now();
    {
        let started = started.clone();
        let cur = outdir.join("current.bin");
        let hang = outdir.join("HANG.bin");
        std::thread::spawn(move || loop {
            std::thread::sleep(Duration::from_secs(2));
            let s = started.load(Ordering::SeqCst);
            if s != 0 && (epoch.elapsed().as_millis() as u64).saturating_sub(s) > 30_000 {
                let _ = std::fs::copy(&cur, &hang);
                eprintln!("HANG: input running over 30 s, saved to {}", hang.display());
                std::process::exit(99);
            }
        });
    }
    let mut rng = Rng(seed.wrapping_mul(0x9E3779B97F4A7C15) | 1);
    let t0 = Instant::now();
    let mut execs = 0u64;
    let mut uniq: HashMap<String, (usize, PathBuf)> = HashMap::new();
    let mut slow = 0;
    let cur = outdir.join("current.bin");
    while t0.elapsed().as_secs() < secs {
        let bi = rng.below(corpus.len());
        let oi = rng.below(corpus.len());
        let input = mutate(&mut rng, &corpus[bi], &corpus[oi]);
        std::fs::write(&cur, &input).ok();
        started.store(epoch.elapsed().as_millis() as u64 + 1, Ordering::SeqCst);
        let t = if rng.below(2) == 0 { 0.0 } else { (rng.below(20000) as f64) / 1000.0 };
        let page = rng.below(3) as u32;
        let st = Instant::now();
        let res = panic::catch_unwind(AssertUnwindSafe(|| {
            let _ = decode(&input, Policy::Reject);
            let _ = decode(&input, Policy::BestEffort);
            let v = render_doc(&input, t, page);
            assert!(v.svg.contains("<svg"));
        }));
        started.store(0, Ordering::SeqCst);
        execs += 1;
        if st.elapsed() > Duration::from_secs(3) {
            slow += 1;
            let p = outdir.join(format!("slow-{}-{}.sbrd", seed, execs));
            std::fs::write(&p, &input).ok();
            eprintln!("slow ({:?}): {}", st.elapsed(), p.display());
        }
        if res.is_err() {
            let key = last_panic.lock().unwrap().clone();
            let e = uniq.entry(key.clone()).or_insert_with(|| {
                let p = outdir.join(format!("crash-{}-{}.sbrd", seed, execs));
                std::fs::write(&p, &input).ok();
                eprintln!("PANIC {key}\n   saved {}", p.display());
                (0, p)
            });
            e.0 += 1;
        }
    }
    println!("execs {execs} in {:?}; slow {slow}; unique panics {}", t0.elapsed(), uniq.len());
    let mut v: Vec<_> = uniq.into_iter().collect();
    v.sort_by(|a, b| b.1 .0.cmp(&a.1 .0));
    for (k, (n, p)) in v { println!("{n:6}x {k}  -> {}", p.display()); }
}
