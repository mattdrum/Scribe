use scribe_core::decode::{decode, Policy};
use serde_json::{json, Value};

#[test]
fn shared_nested_body_boundaries() {
    let rows: Vec<Value> = serde_json::from_str(include_str!("../../../conformance/security/nested-width.json")).unwrap();
    for row in rows {
        let hex = row["wire_hex"].as_str().unwrap();
        let data: Vec<_> = hex.as_bytes().chunks_exact(2)
            .map(|x| u8::from_str_radix(std::str::from_utf8(x).unwrap(), 16).unwrap())
            .collect();
        let n = usize::try_from(row["inner_ops"].as_u64().unwrap()).unwrap();
        let decoded = decode(&data, Policy::Reject).expect("valid nested fixture");
        assert_eq!(decoded.value["chunks"][1]["ops"], json!([
            ["REPEAT", 1, 0, 0, 0, vec![json!(["NOP"]); n]],
            ["RECT", [1, 1], 2, 2],
        ]), "{}", row["name"]);
    }
}
