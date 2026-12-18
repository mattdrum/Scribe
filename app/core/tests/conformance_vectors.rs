//! The language-neutral conformance vectors in `conformance/` (see its README).
//! For every `NAME.sbrd` the decoded summary must equal `NAME.json`; each expected PNG must have the
//! size the native renderer produces (pixel-level parity with the reference renderer is
//! `app/tools/parity.py`); and no vector may panic or hang the decoder or the renderer.
use scribe_core::{decode, render_doc, DecErr, Policy};
use serde_json::{json, Value};
use std::fs;
use std::path::PathBuf;
use std::sync::mpsc;
use std::time::Duration;

#[path = "support/reviewed_python.rs"]
mod reviewed_python;

fn dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../conformance")
}

/// Runs of four or more of one letter are written `X*n` (same rule as `conformance/build.py`).
fn rle(s: &str) -> String {
    let c: Vec<char> = s.chars().collect();
    let mut out = String::new();
    let mut i = 0;
    while i < c.len() {
        let mut j = i;
        while j < c.len() && c[j] == c[i] {
            j += 1;
        }
        if j - i >= 4 {
            out += &format!("{}*{}", c[i], j - i);
        } else {
            out.extend(&c[i..j]);
        }
        i = j;
    }
    out
}

fn summary(bytes: &[u8], policy: Policy) -> Value {
    match decode(bytes, policy) {
        Err(DecErr::Reject(_)) => json!({"outcome": "reject"}),
        Err(DecErr::Damaged(_)) => json!({"outcome": "damaged"}),
        Ok(d) => {
            let v = &d.value;
            // The editor keeps unknown lower-case chunks so a file saves back unchanged; the reference
            // skips them (SPEC 3.2), so they are not part of the summary.
            let types: String = v["chunks"]
                .as_array()
                .unwrap()
                .iter()
                .map(|c| c["type"].as_str().unwrap())
                .filter(|t| !(t.chars().all(|ch| ch.is_ascii_lowercase()) && !matches!(*t, "u" | "r" | "x" | "p")))
                .collect();
            let und = v["undecodable"].as_array().unwrap().len();
            let warns = !v["warnings"].as_array().unwrap().is_empty();
            json!({
                "outcome": "ok",
                "form": v["form"],
                "version": v["version"],
                "caps": v["caps"],
                "chunk_types": rle(&types),
                "undecodable": und,
                "notices": warns || und > 0,
            })
        }
    }
}

fn png_size(p: &PathBuf) -> (u32, u32) {
    let b = fs::read(p).unwrap();
    assert_eq!(&b[1..4], b"PNG", "{p:?} is not a PNG");
    (u32::from_be_bytes(b[16..20].try_into().unwrap()), u32::from_be_bytes(b[20..24].try_into().unwrap()))
}

fn within(name: &str, f: impl FnOnce() + Send + 'static) {
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)).is_ok());
    });
    match rx.recv_timeout(Duration::from_secs(60)) {
        Ok(true) => {}
        Ok(false) => panic!("{name}: panicked"),
        Err(_) => panic!("{name}: took over 60 s"),
    }
}

#[test]
fn every_vector_decodes_to_its_expected_summary() {
    let mut n = 0;
    for group in ["valid", "invalid", "truncated"] {
        let mut names: Vec<_> = fs::read_dir(dir().join(group)).unwrap().map(|e| e.unwrap().path()).filter(|p| p.extension().map_or(false, |x| x == "sbrd")).collect();
        names.sort();
        for p in names {
            let label = format!("{group}/{}", p.file_stem().unwrap().to_string_lossy());
            let bytes = fs::read(&p).unwrap();
            let expect: Value = serde_json::from_str(&fs::read_to_string(p.with_extension("json")).unwrap()).unwrap();
            assert_eq!(summary(&bytes, Policy::Reject), expect["strict"], "{label}: strict decode");
            assert_eq!(summary(&bytes, Policy::BestEffort), expect["best_effort"], "{label}: best-effort decode");
            let b = bytes.clone();
            within(&label, move || {
                let v = render_doc(&b, 0.0, 0);
                assert!(v.svg.contains("<svg"));
            });
            if let Some(want) = expect.get("render").and_then(|r| r.get("limit_notice")).and_then(|v| v.as_bool()) {
                // SPEC 21 render limits: the viewer must stop and say so (the wording is not compared).
                let v = render_doc(&bytes, 0.0, 0);
                let got = v.notices.iter().any(|n| n.contains("safety limit"));
                assert_eq!(got, want, "{label}: render limit notice; notices were {:?}", v.notices);
            }
            if let Some(png) = expect.get("png").and_then(|v| v.as_str()) {
                let v = render_doc(&bytes, 0.0, 0);
                let (w, h) = png_size(&dir().join(group).join(png));
                assert_eq!((v.width as u32, v.height as u32), (w, h), "{label}: render size vs expected PNG");
            }
            n += 1;
        }
    }
    assert!(n >= 50, "expected the full vector set, found {n}");
}

#[test]
fn reference_pipe_limit() {
    use std::io::{repeat, ErrorKind, Read};
    let exact = reviewed_python::read_summary(repeat(b' ').take(65_536)).unwrap();
    assert_eq!(exact.len(), 65_536);
    for (length, left) in [(65_537, 0), (65_538, 1)] {
        let mut extra = repeat(b' ').take(length);
        let err = reviewed_python::read_summary(&mut extra).unwrap_err();
        assert_eq!(err.kind(), ErrorKind::InvalidData);
        assert_eq!(extra.limit(), left, "stop at the first byte over the limit");
    }
}

/// Compare both policies directly on the same small, reviewed inputs. The
/// individual fixture tests separately pin the expected surviving commands.
#[test]
fn reviewed_python_rust_outcomes() {
    let output = reviewed_python::run("reviewed_outcomes.py", &[]);
    let rows: Vec<Value> = serde_json::from_slice(&output).expect("reference summaries");
    assert_eq!(rows.len(), 12);
    for (i, row) in rows.iter().enumerate() {
        let bytes: Vec<u8> = row["hex"].as_str().unwrap().as_bytes().chunks_exact(2)
            .map(|p| u8::from_str_radix(std::str::from_utf8(p).unwrap(), 16).unwrap())
            .collect();
        for (key, policy) in [("strict", Policy::Reject), ("best_effort", Policy::BestEffort)] {
            // Keep payloads and decoder diagnostics out of CI output.
            assert!(summary(&bytes, policy) == row[key], "reviewed case {i} differs under {key}");
        }
    }
}
