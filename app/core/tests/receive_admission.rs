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
