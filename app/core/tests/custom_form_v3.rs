use scribe_core::{decode, encode_custom_form, encode_doc, form_editor_info, read::crc16, render_doc, Policy};
use serde_json::{json, Value};

fn vectors() -> Value {
    serde_json::from_str(include_str!("../../../spec/vectors/custom-form-v3.json")).unwrap()
}

fn hex(s: &Value) -> Vec<u8> {
    let digits = s.as_str().unwrap().as_bytes();
    assert_eq!(digits.len() % 2, 0);
    digits.chunks_exact(2)
        .map(|p| u8::from_str_radix(std::str::from_utf8(p).unwrap(), 16).unwrap())
        .collect()
}

#[test]
fn both_wire_directions() {
    for case in vectors()["valid"].as_array().unwrap() {
        let wire = hex(&case["hex"]);
        let form = &case["form"];
        assert_eq!(form_editor_info(&wire), *form, "{}", case["name"]);
        assert_eq!(encode_custom_form(form, !form["schema_hash"].is_null()).unwrap(), wire);
        if let Some(schema) = case.get("schema_hex") {
            assert_eq!(json!(crc16(&hex(schema))), form["schema_hash"]);
        }
    }
}

#[test]
fn malformed_records() {
    for case in vectors()["invalid"].as_array().unwrap() {
        assert!(form_editor_info(&hex(&case["hex"])).is_null(), "{}", case["name"]);
    }
}

#[test]
fn drawing_survives_skipped_form() {
    let data = vectors();
    let case = &data["valid"][0];
    let wire = hex(&case["stream_hex"]);
    let doc = decode(&wire, Policy::Reject).unwrap();
    assert_eq!(doc.value["chunks"][0]["data"]["$hex"], case["hex"]);
    assert_eq!(encode_doc(&doc.value).unwrap(), wire);
    let drawing = render_doc(&hex(&case["drawing_hex"]), 0.0, 0);
    assert!(drawing.svg.contains("M8 120L31 120L31 135L8 135Z"));
    let received = render_doc(&wire, 0.0, 0);
    assert_eq!(received.svg, drawing.svg);
    assert_eq!(received.notices, drawing.notices);
}

#[test]
fn hash_excludes_answers_and_includes_role() {
    let mut form = vectors()["valid"][1]["form"].clone();
    for f in form["fields"].as_array_mut().unwrap() {
        f["value"] = match f["type"].as_u64().unwrap() {
            3 => json!(true),
            5 => json!([]),
            _ => json!("changed"),
        };
    }
    let hash = |f: &Value| form_editor_info(&encode_custom_form(f, true).unwrap())["schema_hash"].clone();
    assert_eq!(hash(&form), form["schema_hash"]);
    form["fields"][0]["role"] = json!(255);
    assert_ne!(hash(&form), form["schema_hash"]);
}

#[test]
fn field_count_and_default_role() {
    let field = json!({"id":"", "label":"", "type":3, "value":false});
    let mut form = json!({"title":"", "fields":vec![field.clone(); 256]});
    let decoded = form_editor_info(&encode_custom_form(&form, false).unwrap());
    let fields = decoded["fields"].as_array().unwrap();
    assert_eq!(fields.len(), 256);
    assert!(fields.iter().all(|f| f["role"] == 0));
    form["fields"].as_array_mut().unwrap().push(field);
    assert!(encode_custom_form(&form, false).is_err());
}

#[test]
fn byte_limits() {
    let mut choices = vec!["é".repeat(4096); 7];
    choices.push("é".repeat(4080));
    let mut form = json!({"title":"", "fields":[{"id":"", "label":"", "role":0, "type":5, "value":choices}]});
    let mut wire = encode_custom_form(&form, false).unwrap();
    assert_eq!(wire.len(), 65_536);
    assert_eq!(form_editor_info(&wire)["fields"], form["fields"]);
    wire.push(0);
    assert!(form_editor_info(&wire).is_null());
    form["fields"][0]["value"][7] = json!("é".repeat(4080) + "x");
    assert!(encode_custom_form(&form, false).is_err());
    assert!(encode_custom_form(&json!({"title":"é".repeat(4096) + "x", "fields":[]}), false).is_err());
    let mut raw = hex(&json!("0300828001")); // raw string header for 8193 bytes
    raw.extend([b'x'; 8193]);
    raw.push(0);
    assert!(form_editor_info(&raw).is_null());
    let packed = scribe_core::stx::encode(&" ".repeat(8193)).unwrap();
    let mut header = packed.len() * 2 + 1;
    let mut coded = vec![3, 0];
    while header >= 128 {
        coded.push(u8::try_from(header & 127).unwrap() | 128);
        header >>= 7;
    }
    coded.push(u8::try_from(header).unwrap());
    coded.extend(packed);
    coded.push(0);
    assert!(form_editor_info(&coded).is_null());
}

#[test]
fn invalid_authored_fields() {
    for (typ, value, role) in [
        (0, json!(""), 0), (1, json!(0), 0), (3, json!(1), 0), (5, json!("One"), 0),
        (5, json!(["One", false]), 0), (6, json!(""), 256), (2, json!(""), -1),
    ] {
        let form = json!({"title":"", "fields":[{"id":"", "label":"", "type":typ, "role":role, "value":value}]});
        assert!(encode_custom_form(&form, false).is_err());
    }
}
