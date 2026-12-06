use scribe_core::decode::{decode, Policy};
use serde_json::{json, Value};

#[test]
fn empty_compressed_frame_is_local_and_leaves_sibling() {
    let cases: Vec<Value> = serde_json::from_str(include_str!(
        "../../../conformance/security/receive-admission.json"
    )).unwrap();
    for case in cases {
        let bytes: Vec<u8> = case["wire_hex"].as_str().unwrap().as_bytes().chunks_exact(2)
            .map(|p| u8::from_str_radix(std::str::from_utf8(p).unwrap(), 16).unwrap()).collect();
        let doc = decode(&bytes, Policy::Reject).unwrap().value;
        assert_eq!(doc["chunks"].as_array().unwrap().len(), 1);
        assert_eq!(doc["chunks"][0]["ops"], json!([["NOP"]]));
        assert_eq!(doc["undecodable"].as_array().unwrap().len(), 1);
        assert!(doc["undecodable"][0][1].as_str().unwrap().contains("could not be decompressed"));
    }
}

#[test]
fn generated_ordinary_tables_and_repeat_decode() {
    let python = std::env::var_os("SCRIBE_PYTHON").unwrap_or_else(|| "python3".into());
    let output = std::process::Command::new(python)
        .arg(concat!(env!("CARGO_MANIFEST_DIR"), "/../../conformance/security/make_receive_smoke.py"))
        .output().expect("run the shared Python smoke generator");
    assert!(output.status.success(), "{}", String::from_utf8_lossy(&output.stderr));
    let doc = decode(&output.stdout, Policy::Reject).expect("decode generated stream").value;
    assert_eq!(doc["undecodable"], json!([]));
    let drawings = doc["chunks"].as_array().unwrap().iter()
        .filter(|chunk| chunk["type"] == "D").collect::<Vec<_>>();
    assert_eq!(drawings.len(), 2);
    assert_eq!(drawings[0]["ops"][0][0], "TABLE");
    assert_eq!(drawings[1]["ops"][0][0], "TABLE");
    assert_eq!(drawings[1]["ops"][1][5][0][0], "REPEAT");
}
