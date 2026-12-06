// Accepted and ordinary damaged/incomplete sample objects, shared with Python and WASM.
use serde_json::Value;

fn hex_bytes(s: &str) -> Vec<u8> {
    s.as_bytes().chunks_exact(2)
        .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
        .collect()
}

#[test]
fn native_receipt_and_proposal_parity() {
    let source: Value = serde_json::from_str(include_str!("../../../conformance/security/reference-parity.json")).unwrap();
    for row in source["vectors"].as_array().unwrap() {
        let name = row["name"].as_str().unwrap();
        let wire = hex_bytes(row["hex"].as_str().unwrap());
        let got = scribe_core::refs::inspection_json(&wire, row["transfer_complete"].as_bool().unwrap());
        assert_eq!(got["digest"], row["digest"], "{name}");
        assert_eq!(got["id4"], row["id4"], "{name}");
        if row["digest"].is_null() {
            assert!(got["error"].is_string(), "{name}");
        } else {
            assert!(got["error"].is_null(), "{name}: {}", got["error"]);
            assert_eq!(got["reply4"], format!("00{}", row["id4"].as_str().unwrap()), "{name}");
            assert_eq!(got["annotate4"], format!("40{}", row["id4"].as_str().unwrap()), "{name}");
        }
        let entries = got["entries"].as_array().unwrap();
        let expected = row["entries"].as_array().unwrap();
        assert_eq!(entries.len(), expected.len(), "{name}");
        for (entry, want) in entries.iter().zip(expected) {
            assert_eq!(entry["relation"], want["relation"], "{name}");
            assert_eq!(entry["target"], want["target"], "{name}");
            assert_eq!(entry["kind"] == "proposal", want["proposal"].as_bool().unwrap_or(false), "{name}");
            if want["proposal"] == true {
                assert_eq!(entry["label"], "proposed correction", "{name}");
            }
        }
    }
}

#[test]
fn native_receipt_matches_independent_identity_known_answers() {
    let source: Value =
        serde_json::from_str(include_str!("../../../conformance/security/identity-kat.json"))
            .unwrap();
    let magic = hex_bytes("89534352420d0a1a");
    for row in source["vectors"].as_array().unwrap() {
        let name = row["name"].as_str().unwrap();
        let wire = hex_bytes(row["stream_hex"].as_str().unwrap());
        let wrapped = [magic.as_slice(), &wire].concat();
        for carried in [wire.as_slice(), &wrapped] {
            let got = scribe_core::refs::inspection_json(carried, true);
            assert_eq!(got["error"], Value::Null, "{name}");
            assert_eq!(got["digest"], row["sha256"], "{name}");
            let got = scribe_core::refs::inspection_json(carried, false);
            assert!(got["digest"].is_null(), "{name}: partial transfer");
        }
        let got = scribe_core::refs::inspection_json(&wire[..wire.len() - 1], true);
        assert!(got["digest"].is_null(), "{name}: missing final CRC byte");
    }
}
