//! Dimension labels must match `scribe.dims.labels` on the vectors and the gallery models.
use scribe_core::decode::{decode, Policy};
use scribe_core::dims;
use std::fs;

fn xop64(bytes: &[u8]) -> Vec<Vec<serde_json::Value>> {
    let doc = decode(bytes, Policy::BestEffort).unwrap();
    let mut out = Vec::new();
    for c in doc.value["chunks"].as_array().unwrap() {
        for op in c["ops"].as_array().unwrap_or(&vec![]) {
            if op.get(0).and_then(|v| v.as_str()) == Some("XOP") && op.get(1).and_then(|v| v.as_u64()) == Some(64) {
                let hex = op.get(2).and_then(|v| v.get("$hex")).and_then(|v| v.as_str()).unwrap_or("");
                let raw: Vec<u8> = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap()).collect();
                out.push(dims::labels(&raw));
            }
        }
    }
    out
}

#[test]
fn labels_match_the_python_reference() {
    let gold: serde_json::Value = serde_json::from_str(include_str!("dim_labels.json")).unwrap();
    let vectors: serde_json::Value = serde_json::from_str(&fs::read_to_string("../../spec/vectors/vectors.json").unwrap()).unwrap();
    for name in ["dims_linear", "dims_all"] {
        let row = vectors.as_array().unwrap().iter().find(|v| v["name"] == name).unwrap();
        let raw = hex_bytes(row["hex"].as_str().unwrap());
        let got = xop64(&raw);
        let want = gold[name].as_array().unwrap();
        assert_eq!(got.len(), 1, "{name}");
        assert_eq!(&got[0], want, "{name}\n got {:?}\n want {:?}", got[0], want);
    }
    let files = gold["files"].as_object().unwrap();
    for (rel, want) in files {
        let bytes = fs::read(format!("../../samples/gallery/{rel}")).unwrap();
        let got = xop64(&bytes);
        assert_eq!(&serde_json::json!(got), want, "{rel}");
    }
}

fn hex_bytes(s: &str) -> Vec<u8> {
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap()).collect()
}
