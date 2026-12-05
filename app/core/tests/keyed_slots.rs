use scribe_core::keyed_slots::{decode, encode, Field, Value};
use scribe_core::read::R;
use serde_json::Value as Json;

fn unhex(s: &str) -> Vec<u8> {
    s.as_bytes()
        .chunks_exact(2)
        .map(|b| u8::from_str_radix(std::str::from_utf8(b).unwrap(), 16).unwrap())
        .collect()
}

#[test]
fn keyed_wire_vectors() {
    let tests: Json = serde_json::from_str(include_str!(
        "../../../spec/library/keyed-wire-vectors.json"
    ))
    .unwrap();
    for case in tests.as_array().unwrap() {
        let defs = case["fields"].as_array().unwrap();
        let blobs: Vec<Vec<u8>> = defs
            .iter()
            .map(|f| {
                let v = &f["value"];
                unhex(v.as_str().or_else(|| v["hex"].as_str()).unwrap_or(""))
            })
            .collect();
        let fields: Vec<Field> = defs
            .iter()
            .zip(&blobs)
            .map(|(f, data)| {
                let v = &f["value"];
                let value = match f["wire_class"].as_u64().unwrap() {
                    0 => Value::Unsigned(v.as_u64().unwrap()),
                    1 => Value::Signed(v.as_i64().unwrap()),
                    2 => Value::Bytes(data),
                    3 => Value::Typed {
                        type_id: v["type_id"].as_u64().unwrap(),
                        version: v["version"].as_u64().unwrap(),
                        payload: data,
                    },
                    _ => panic!("unexpected test wire class"),
                };
                Field {
                    slot_id: f["slot_id"].as_u64().unwrap(),
                    value,
                }
            })
            .collect();
        let expected = unhex(case["slots_hex"].as_str().unwrap());
        assert_eq!(encode(&fields).unwrap(), expected, "{}", case["name"]);
        scribe_core::read::with_receive_scope(|| {
            let mut reader = R::new(&expected);
            assert_eq!(decode(&mut reader).unwrap(), fields);
            assert!(!reader.more());
        });
    }
}
