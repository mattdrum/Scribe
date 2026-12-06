use scribe_core::decode::{decode, Policy};
use serde_json::{json, Value};

// Both fixtures are small and bounded: the zero-column case has only one
// row, and the excessive declared size carries no cells.
#[test]
fn rejects_the_table_but_keeps_the_independent_sibling() {
    let cases: Vec<Value> = serde_json::from_str(include_str!(
        "../../../conformance/security/table-admission.json"
    )).unwrap();
    for row in cases {
        let data: Vec<_> = row["wire_hex"].as_str().unwrap().as_bytes().chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();
        let doc = decode(&data, Policy::Reject).expect("good framed sibling survives");
        assert_eq!(doc.value["chunks"].as_array().unwrap().len(), 2, "{}", row["name"]);
        assert_eq!(doc.value["chunks"][1]["pass"], json!(1));
        assert_eq!(doc.value["chunks"][1]["ops"], json!([["NOP"]]));
        let skipped = doc.value["undecodable"].as_array().unwrap();
        assert_eq!(skipped.len(), 1);
        assert_eq!(skipped[0][0], json!("D"));
        assert!(skipped[0][1].as_str().unwrap().ends_with(row["notice"].as_str().unwrap()));
    }
}
