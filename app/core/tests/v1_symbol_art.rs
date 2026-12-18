//! Frozen v1 symbol cards for the library 5 and 10 compatibility plan.
use scribe_core::{decode, encode_doc, render_doc, Policy};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

#[test]
fn v1_symbols_keep_their_bytes_and_rendering() {
    let fixture: Value =
        serde_json::from_str(include_str!("../../../conformance/app/v1-symbols.json")).unwrap();
    let cards = fixture["cards"].as_array().unwrap();
    assert_eq!(cards.len(), 8);
    for card in cards {
        let theme = card["theme"].as_str().unwrap();
        let hex = card["hex"].as_str().unwrap();
        assert_eq!(hex.len() % 2, 0);
        let wire: Vec<u8> = hex
            .as_bytes()
            .chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();
        let doc = decode(&wire, Policy::Reject).expect("valid v1 symbol references");
        assert_eq!(doc.value["libset"], card["libset"]);
        assert_eq!(doc.value["grammar"].as_u64().unwrap_or(1), card["grammar"]);
        assert_eq!(encode_doc(&doc.value).unwrap(), wire, "{theme} round trip");

        if card["libset"] == 0 {
            check_mismatches(&doc.value);
        }
        let view = render_doc(&wire, 0.0, 0);
        assert!(view.notices.is_empty(), "{:?}", view.notices);
        assert_eq!((view.width, view.height), (900, 320));
        assert_eq!(
            format!("{:x}", Sha256::digest(view.svg.as_bytes())),
            fixture["svg_sha256"][theme],
            "{theme} paper, grammar {}, library set {}",
            card["grammar"],
            card["libset"]
        );
    }
}

// A read and save must preserve the sender's explicit pins, even when the
// installed artwork is the only available fallback.
fn check_mismatches(doc: &Value) {
    let cases: Vec<Vec<(u8, u8, String)>> = serde_json::from_str(include_str!(
        "../../../conformance/app/v1-symbol-fallbacks.json"
    ))
    .unwrap();
    for pins in cases {
        let mut draft = doc.clone();
        for (id, version, prefix) in &pins {
            let pin = draft["libs"]
                .as_array_mut()
                .unwrap()
                .iter_mut()
                .find(|entry| entry[0] == *id)
                .unwrap();
            *pin = json!([id, version, {"$hex": prefix}]);
        }
        let bytes = encode_doc(&draft).unwrap();
        let reopened = decode(&bytes, Policy::Reject).unwrap().value;
        assert_eq!(reopened["chunks"], doc["chunks"]);
        assert_eq!(reopened["libs"], draft["libs"]);
        assert_eq!(encode_doc(&reopened).unwrap(), bytes);
        let notices = reopened["warnings"].as_array().unwrap();
        assert_eq!(notices.len(), pins.len());
        for (id, version, _) in pins {
            let name = match id {
                5 => "schematic",
                10 => "map-symbols",
                _ => panic!("unexpected library {id}"),
            };
            let reason = if version == 99 {
                "v99 required"
            } else {
                "hash differs"
            };
            assert!(notices.iter().any(|notice| {
                let text = notice.as_str().unwrap();
                text.contains(name) && text.contains(reason)
            }));
        }
        assert_eq!(
            json!(render_doc(&bytes, 0.0, 0).notices),
            reopened["warnings"]
        );
    }
}
