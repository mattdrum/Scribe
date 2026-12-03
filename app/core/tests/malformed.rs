//! Damaged and hostile input must never panic, hang, or run out of memory.
//! `tests/fuzz_regressions/` holds inputs a fuzzer found that once did. A small fixed-seed
//! mutation pass over the bundled samples repeats the idea on every test run; the long runs are
//! `examples/fuzz.rs` and `tools/fuzz_decoder.py`.
use scribe_core::{decode, render_doc, Policy};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::time::Duration;

fn walk(dir: &Path, out: &mut Vec<PathBuf>) {
    for e in fs::read_dir(dir).unwrap() {
        let p = e.unwrap().path();
        if p.is_dir() {
            walk(&p, out);
        } else if p.extension().and_then(|x| x.to_str()) == Some("sbrd") {
            out.push(p);
        }
    }
}

/// Decode (both policies) and render, on a helper thread so a hang fails the test instead of
/// stalling it. A panic on the thread comes back as a failure with the input's name.
fn survive(name: &str, bytes: Vec<u8>) {
    let (tx, rx) = mpsc::channel();
    let n = name.to_string();
    std::thread::spawn(move || {
        let r = std::panic::catch_unwind(|| {
            let _ = decode(&bytes, Policy::Reject);
            let _ = decode(&bytes, Policy::BestEffort);
            for (t, page) in [(0.0, 0), (3.7, 1), (12.0, 2)] {
                let v = render_doc(&bytes, t, page);
                assert!(v.svg.contains("<svg"));
            }
        });
        let _ = tx.send(r.is_ok());
        let _ = n;
    });
    match rx.recv_timeout(Duration::from_secs(60)) {
        Ok(true) => {}
        Ok(false) => panic!("{name}: panicked on damaged input"),
        Err(_) => panic!("{name}: did not finish in 60 s (hang or runaway allocation)"),
    }
}

#[test]
fn fuzz_regressions_stay_fixed() {
    let dir = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("tests/fuzz_regressions");
    let mut files = Vec::new();
    walk(&dir, &mut files);
    assert!(files.len() >= 10, "regression inputs are missing");
    for f in files {
        survive(&f.display().to_string(), fs::read(&f).unwrap());
    }
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn below(&mut self, n: usize) -> usize {
        (self.next() % n.max(1) as u64) as usize
    }
}

#[test]
fn truncated_and_flipped_samples_do_not_crash() {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../scribe/samples");
    let mut files = Vec::new();
    walk(&root, &mut files);
    files.sort();
    let mut rng = Rng(0x5eed_5eed_1234_5678);
    let mut runs = 0;
    for f in files {
        let b = fs::read(&f).unwrap();
        if b.len() > 40_000 {
            continue;
        }
        let name = f.display().to_string();
        // a prefix at a random cut, and three copies with a few bytes changed
        survive(&name, b[..rng.below(b.len() + 1)].to_vec());
        for _ in 0..3 {
            let mut m = b.clone();
            for _ in 0..1 + rng.below(4) {
                let i = rng.below(m.len());
                m[i] = match rng.below(4) {
                    0 => 0xff,
                    1 => 0,
                    2 => m[i] ^ (1 << rng.below(8)),
                    _ => rng.next() as u8,
                };
            }
            survive(&name, m);
            runs += 1;
        }
    }
    assert!(runs > 30);
}
