//! Decode then encode must reproduce the file bytes, and match the Python encoder.

use scribe_core::{decode, encode_doc, Policy};
use serde_json::Value;
use std::fs;
use std::path::Path;

fn walk(dir: &Path, out: &mut Vec<std::path::PathBuf>) {
    let Ok(rd) = fs::read_dir(dir) else { return };
    for e in rd.flatten() {
        let p = e.path();
        if p.is_dir() {
            walk(&p, out);
        } else if p.extension().and_then(|s| s.to_str()) == Some("sbrd") {
            out.push(p);
        }
    }
}

#[test]
fn samples_round_trip() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut files = Vec::new();
    walk(&root.join("scribe/samples"), &mut files);
    walk(&root.join("samples/gallery"), &mut files);
    assert!(files.len() > 50, "found {}", files.len());
    let mut bad = Vec::new();
    for p in &files {
        let bytes = fs::read(p).unwrap();
        let doc = match decode(&bytes, Policy::BestEffort) {
            Ok(d) => d,
            Err(e) => {
                bad.push(format!("{} decode {e}", p.display()));
                continue;
            }
        };
        match encode_doc(&doc.value) {
            Ok(out) if out == bytes => {}
            // Python tools ship samples with robust compression; the 0.2 reference writer emits raw
            // frames, so a compressed sample re-encodes to different (larger) bytes. It still has to
            // decode to the same document, and re-encoding that must be stable.
            Ok(out) if compressed_round_trip_ok(&bytes, &out) => {}
            Ok(out) => {
                let mut i = 0;
                while i < out.len() && i < bytes.len() && out[i] == bytes[i] {
                    i += 1;
                }
                bad.push(format!(
                    "{} {} vs {} first diff at {i}",
                    p.display(),
                    bytes.len(),
                    out.len()
                ));
            }
            Err(e) => bad.push(format!("{} encode {e}", p.display())),
        }
    }
    assert!(bad.is_empty(), "{} failures\n{}", bad.len(), bad.join("\n"));
}

fn hex_bytes(v: &Value) -> Option<Vec<u8>> {
    let s = v.get("$hex")?.as_str()?;
    if s.len() % 2 != 0 { return None; }
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).ok()).collect()
}

/// Moving a dimension by zero keeps the payload, so labels stay a pure function of the geometry.
#[test]
fn dimension_payloads_reencode() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut files = Vec::new();
    walk(&root.join("scribe/samples"), &mut files);
    walk(&root.join("samples/gallery"), &mut files);
    let mut n = 0;
    for p in &files {
        let bytes = fs::read(p).unwrap();
        let doc = decode(&bytes, Policy::BestEffort).unwrap();
        for c in doc.value["chunks"].as_array().unwrap() {
            for op in c["ops"].as_array().unwrap_or(&vec![]) {
                if op[0].as_str() != Some("XOP") || op.get(1).and_then(|v| v.as_u64()) != Some(64) {
                    continue;
                }
                let raw = hex_bytes(&op[2]).expect("xop hex");
                let same = scribe_core::dims::translate(&raw, 0, 0);
                assert_eq!(same, raw, "{}", p.display());
                let moved = scribe_core::dims::translate(&raw, 3, -2);
                let back = scribe_core::dims::translate(&moved, -3, 2);
                assert_eq!(back, raw, "round trip {}", p.display());
                n += 1;
            }
        }
    }
    assert!(n > 0, "no dimension payloads");
}

fn python_bin() -> Option<String> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scribe");
    for c in [std::env::var("SCRIBE_PYTHON").ok(), Some("/tmp/scribe-venv/bin/python".into()), Some("python3".into())]
        .into_iter()
        .flatten()
    {
        let ok = std::process::Command::new(&c)
            .arg("-c")
            .arg("import scribe")
            .env("PYTHONPATH", &root)
            .status()
            .map(|s| s.success())
            .unwrap_or(false);
        if ok {
            return Some(c);
        }
    }
    None
}

/// The Rust encoder of the document Python keeps (known chunk types) matches `scribe.format.encode`.
#[test]
fn matches_python_encoder() {
    let Some(py) = python_bin() else {
        eprintln!("python scribe package not available; skipping encoder conformance");
        return;
    };
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut files = Vec::new();
    walk(&root.join("scribe/samples"), &mut files);
    walk(&root.join("samples/gallery"), &mut files);
    let script = r#"
import sys
from scribe import format as F
b = open(sys.argv[1], "rb").read()
doc = F.decode(b, policy="best-effort")
sys.stdout.buffer.write(F.encode(doc, file=True))
"#;
    let known = ["H", "D", "S", "T", "F", "A", "G", "X", "u", "r", "x", "p"];
    let mut bad = Vec::new();
    for p in &files {
        let out = std::process::Command::new(&py)
            .arg("-c")
            .arg(script)
            .arg(p)
            .env("PYTHONPATH", root.join("scribe"))
            .output()
            .expect("python");
        if !out.status.success() {
            bad.push(format!("{} python {}", p.display(), String::from_utf8_lossy(&out.stderr)));
            continue;
        }
        let bytes = fs::read(p).unwrap();
        let doc = decode(&bytes, Policy::BestEffort).unwrap();
        let mut filtered = doc.value.clone();
        if let Some(chunks) = filtered["chunks"].as_array() {
            let keep: Vec<_> = chunks
                .iter()
                .filter(|c| {
                    let t = c["type"].as_str().unwrap_or("");
                    // Alpha: Python keeps unknown critical chunks and drops unknown ancillary ones.
                    // Grammar 2: Python keeps the unknown ancillary ones as placeholders too.
                    filtered["grammar"] == 2
                        || known.contains(&t)
                        || t.chars().next().map(|ch| ch.is_ascii_uppercase()).unwrap_or(false)
                })
                .cloned()
                .collect();
            filtered["chunks"] = serde_json::Value::Array(keep);
        }
        match encode_doc(&filtered) {
            Ok(enc) if enc == out.stdout => {}
            Ok(enc) => bad.push(format!(
                "{} rust {} python {}",
                p.display(),
                enc.len(),
                out.stdout.len()
            )),
            Err(e) => bad.push(format!("{} {e}", p.display())),
        }
    }
    assert!(bad.is_empty(), "{} failures\n{}", bad.len(), bad.join("\n"));
}

/// True when the input holds a compressed chunk and its raw re-encoding decodes to the same
/// document apart from the compression flags, and encoding that again gives the same bytes back.
fn compressed_round_trip_ok(bytes: &[u8], out: &[u8]) -> bool {
    let strip = |v: &Value| -> Value {
        let mut v = v.clone();
        if let Some(cs) = v["chunks"].as_array_mut() {
            for c in cs {
                if let Some(o) = c.as_object_mut() {
                    o.remove("cmode");
                    o.remove("dict_version");
                }
            }
        }
        v
    };
    let Ok(a) = decode(bytes, Policy::BestEffort) else { return false };
    let compressed = a.value["chunks"]
        .as_array()
        .is_some_and(|cs| cs.iter().any(|c| c["cmode"].as_u64().unwrap_or(0) != 0));
    if !compressed {
        return false;
    }
    let Ok(b) = decode(out, Policy::BestEffort) else { return false };
    if strip(&a.value) != strip(&b.value) {
        return false;
    }
    encode_doc(&b.value).is_ok_and(|again| again == out)
}
