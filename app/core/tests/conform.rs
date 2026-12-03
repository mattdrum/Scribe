//! Structural equality of decoded documents against the Python reference goldens.
use scribe_core::{decode, reject_reason, Policy};
use serde_json::Value;
use std::fs;
use std::path::PathBuf;

fn roots() -> (PathBuf, PathBuf) {
    let manifest = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    (manifest.join("../conformance/goldens"), manifest.join("../../scribe/samples"))
}

#[test]
fn every_sample_matches_the_reference_op_list() {
    let (gold, samples) = roots();
    let index: Vec<Value> = serde_json::from_str(&fs::read_to_string(gold.join("index.json")).unwrap()).unwrap();
    let mut n = 0;
    for ent in index {
        let rel = ent["file"].as_str().unwrap();
        let bytes = fs::read(samples.join(rel)).unwrap_or_else(|e| panic!("{rel}: {e}"));
        let doc = decode(&bytes, Policy::BestEffort).unwrap_or_else(|e| panic!("{rel}: {e}"));
        let mut got = doc.value;
        // The editor keeps unknown lower-case chunks so a file saves back unchanged; the reference
        // skips them (SPEC 3.2).
        if let Some(cs) = got["chunks"].as_array_mut() {
            cs.retain(|c| !c["type"].as_str().map_or(false, |t| t.chars().all(|ch| ch.is_ascii_lowercase()) && !matches!(t, "u" | "r" | "x" | "p")));
        }
        let reason = reject_reason(&bytes);
        got["reject"] = match reason {
            Some(s) => Value::String(s),
            None => Value::Null,
        };
        let expect: Value = serde_json::from_str(
            &fs::read_to_string(gold.join(rel.trim_end_matches(".sbrd").to_string() + ".json")).unwrap(),
        )
        .unwrap();
        assert_eq!(got, expect, "structural mismatch in {rel}");
        n += 1;
    }
    assert!(n >= 30, "expected every sample, got {n}");
}
