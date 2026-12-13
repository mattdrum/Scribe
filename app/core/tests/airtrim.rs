use scribe_core::{decode, encode_doc, encode_for_air, render_doc, Policy};
use serde_json::{json, Value};

fn trimmed(chunks: Value, canvas: Value) -> Value {
    let doc = json!({"grammar":2, "chunks":chunks, "canvas":canvas});
    let out = encode_for_air(&doc).unwrap();
    let before = encode_doc(&doc).unwrap();
    assert!(out.len() < before.len());
    assert_eq!(render_doc(&out, 0.0, 0).svg, render_doc(&before, 0.0, 0).svg);
    let got = decode(&out, Policy::Reject).unwrap().value;
    assert_eq!(got["undecodable"], json!([]));
    got
}

#[test]
fn slots_and_template_canvas() {
    // Short list with a carried grid and no name in the conditional field.
    for reference in ["0805410400", "0005010400"] {
        let ch = json!({"type":"x", "ext_id":67, "data":{"$hex":reference}});
        let got = trimmed(json!([ch]), json!({"w":640,"h":408,"bg":0,"ops":[]}));
        assert!(got.get("canvas").is_none());
        assert_eq!(got["chunks"][0]["data"]["$hex"], "080500");
    }
}

#[test]
fn palette_and_state() {
    let canvas = json!({"w":32,"h":32,"bg":0,"ops":[["COLOR",16,1,2,3],["COLOR",17,12,34,56]]});
    let draw = json!({"type":"D","pass":0,"ops":[["STROKE",1],["FILL",18],["FILL",18],["RECT",[1,1],20,20]]});
    let got = trimmed(json!([draw]), canvas);
    assert_eq!(got["canvas"]["ops"], json!([["COLOR", 16, 12, 34, 56]]));
    assert_eq!(got["chunks"][0]["ops"], json!([["FILL", 17], ["RECT", [1, 1], 20, 20]]));
}

#[test]
fn duplicate_grid() {
    let records = json!({"type":"r","ops":[["GRID",5956993,6],["VCARD",[[20,47655950]]]]});
    let got = trimmed(json!([records]), json!({"w":32,"h":32,"bg":0,"ops":[]}));
    assert_eq!(got["chunks"][0]["ops"], json!([["VCARD", [[20, 47655950]]]]));
}
