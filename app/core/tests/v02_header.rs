//! Independent byte vectors for the Slice 1 framing. The receive-* vectors
//! include ignored, malformed or out-of-canonical-order entries.
use scribe_core::{decode, decode_with_options, encode_doc, refs, Policy};
use serde_json::{json, Value};

fn unhex(s: &str) -> Vec<u8> {
    assert_eq!(s.len() % 2, 0);
    s.as_bytes()
        .chunks_exact(2)
        .map(|b| u8::from_str_radix(std::str::from_utf8(b).unwrap(), 16).unwrap())
        .collect()
}

#[test]
fn header_vectors() {
    let vectors: Vec<Value> =
        serde_json::from_str(include_str!("../../../spec/vectors/v02-header.json")).unwrap();
    for v in vectors {
        let name = v["name"].as_str().unwrap();
        let bytes = unhex(v["hex"].as_str().unwrap());
        let expect = &v["expect"];
        if name == "message-id2" {
            let digest = refs::inspect(&bytes, true).unwrap().digest;
            assert_eq!(&digest[..8], unhex(expect.as_str().unwrap()), "{name}");
            let doc = decode(&bytes, Policy::Reject).unwrap();
            assert_eq!(encode_doc(&doc.value).unwrap(), bytes, "{name}");
        } else if let Some(error) = expect.as_str() {
            let result = decode_with_options(&bytes, Policy::Reject, name == "reject-alpha");
            assert_eq!(result.err().expect(name).to_string(), error, "{name}");
        } else {
            let mut expected = json!({"version":expect["grammar"].as_u64().unwrap_or(1),
                "form":"stream","libset":1,"libs":[],"caps":0,"chunks":[],
                "reject":null,"warnings":[],"undecodable":[]});
            expected
                .as_object_mut()
                .unwrap()
                .extend(expect.as_object().unwrap().clone());
            let doc = decode(&bytes, Policy::Reject).unwrap_or_else(|e| panic!("{name}: {e}"));
            assert_eq!(doc.value, expected, "{name}");
            if let Some(slots) = v.get("render_slots") {
                let card = scribe_core::starter::card(&json!({"template":5,"slots":slots})).unwrap();
                let explicit = decode(&card, Policy::Reject).unwrap().value["chunks"][1].clone();
                let plain = encode_doc(&json!({"grammar":2, "chunks":[explicit]})).unwrap();
                assert_eq!(scribe_core::render_doc(&bytes, 0.0, 0).svg,
                           scribe_core::render_doc(&plain, 0.0, 0).svg, "{name}");
                if name == "tplref-header-calls" {
                    let payload = expected["chunks"][0]["data"]["$hex"].as_str().unwrap();
                    assert_eq!(scribe_core::starter::read_card(payload).unwrap()["slots"], json!({}));
                    let mut authored = expected.clone();
                    authored["chunks"][0] = explicit;
                    let default = decode(&encode_doc(&authored).unwrap(), Policy::Reject).unwrap();
                    assert_eq!(default.value["chunks"][0]["data"], authored["chunks"][0]["data"]);
                    assert_eq!(scribe_core::encode_for_air(&authored).unwrap(), bytes);
                }
            }
            if name.ends_with("bad-header-crc") {
                let error = refs::inspect(&bytes, true).unwrap_err();
                assert_eq!(error.0, expected["warnings"][0].as_str().unwrap(), "{name}");
            }
            if name == "canvas-nocrc" {
                let mut checked = doc.value.clone();
                checked["nocrc"] = json!(false);
                assert_eq!(
                    refs::inspect(&encode_doc(&checked).unwrap(), true).unwrap().digest,
                    refs::inspect(&bytes, true).unwrap().digest
                );
            }
            if name == "receive-compressed-canvas" {
                let raw = encode_doc(&doc.value).unwrap();
                expected["chunks"][0]["cmode"] = json!(0);
                assert_eq!(decode(&raw, Policy::Reject).unwrap().value, expected);
            }
            if !name.starts_with("receive-") {
                assert_eq!(encode_doc(&expected).unwrap(), bytes, "encode {name}");
            }
        }
    }
}

#[test]
fn folded_canvas_renders_and_migrates_logical_h() {
    let chunks = json!([
        {"type":"H","w":80,"h":60,"bg":125,"ops":[["COLOR",125,22,33,44]]},
        {"type":"D","pass":0,"ops":[["WIDTH",5]]},
        {"type":"D","pass":3,"ops":[["END"]]}
    ]);
    let mut doc = json!({"form":"stream","chunks":chunks,"libset":1});
    let alpha = encode_doc(&doc).unwrap();
    let expected = scribe_core::render_doc(&alpha, 0.0, 0);
    doc["grammar"] = json!(2);
    let bytes = encode_doc(&doc).unwrap();
    let view = scribe_core::render_doc(&bytes, 0.0, 0);
    assert_eq!((view.width, view.height), (80, 60));
    assert_eq!(view.svg, expected.svg);
    assert_eq!(
        scribe_core::encode::chunk_account(&bytes),
        [('D', 6), ('L', 6)]
    );
}

#[test]
fn receipt_identity_uses_only_protected_fields_and_carried_frames() {
    let mut doc = json!({"grammar":2,"form":"stream","canvas":{"w":20,"h":16,"bg":0,
        "ops":[["COLOR",1,2,3,4]]},"msg":{"from":"K2XYZ"},"chunks":[
        {"type":"r","ops":[["NOP"]]}]});
    let wire = encode_doc(&doc).unwrap();
    let digest = refs::inspect(&wire, true).unwrap().digest;
    assert_eq!(refs::reply_info_json(&wire)["sender"], "K2XYZ");
    let start = scribe_core::sig::r_chunk_starts(&wire)[0];
    // Change a COLOR operand without repairing the header checksum. The r survives,
    // and the receipt scanner refuses identity for the damaged object.
    let mut damaged = wire.clone();
    damaged[10] ^= 1;
    assert_eq!(
        decode(&damaged, Policy::Reject).unwrap().value["chunks"][0]["type"],
        "r"
    );
    assert!(refs::inspect(&damaged, true).is_err());
    assert_eq!(start, wire.len() - 5);
    doc["nocrc"] = json!(true);
    doc["lite"] = json!(true);
    doc["caps"] = json!(256);
    doc["form"] = json!("file");
    let wire = encode_doc(&doc).unwrap();
    assert_eq!(refs::inspect(&wire, true).unwrap().digest, digest);
    assert_eq!(scribe_core::sig::r_chunk_starts(&wire), [start - 1]);
    doc["msg"]["from"] = json!("W1AW");
    assert_ne!(
        refs::inspect(&encode_doc(&doc).unwrap(), true)
            .unwrap()
            .digest,
        digest
    );
}

#[test]
fn message_limit_includes_framing_and_file_policy_reads_magic() {
    let mut doc = json!({"grammar":2,"msg":{"subject":"a".repeat(2045)},"chunks":[]});
    let wire = encode_doc(&doc).unwrap();
    assert_eq!(
        decode(&wire, Policy::Reject).unwrap().value["msg"],
        doc["msg"]
    );
    doc["msg"]["subject"] = json!("a".repeat(2046));
    assert!(encode_doc(&doc).is_err());
    let file = encode_doc(&json!({"chunks":[]})).unwrap();
    assert_eq!(
        decode_with_options(&file, Policy::BestEffort, true)
            .err()
            .unwrap()
            .to_string(),
        "old format (0.1)"
    );
}
