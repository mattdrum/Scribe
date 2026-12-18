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

// An unsupported version or differing prefix must produce a notice without
// losing the other library, the drawing or the waypoint records.
fn check_mismatches(doc: &Value) {
    for (id, name) in [(5, "schematic"), (10, "map-symbols")] {
        for (field, value) in [(1, json!(99)), (2, json!({"$hex": "0000"}))] {
            let mut draft = doc.clone();
            let pin = draft["libs"]
                .as_array_mut()
                .unwrap()
                .iter_mut()
                .find(|entry| entry[0] == id)
                .unwrap();
            pin[field] = value;
            let bytes = encode_doc(&draft).unwrap();
            let reopened = decode(&bytes, Policy::Reject).unwrap().value;
            assert_eq!(reopened["chunks"], doc["chunks"]);
            let notices = reopened["warnings"].as_array().unwrap();
            assert_eq!(notices.len(), 1);
            assert!(notices[0].as_str().unwrap().contains(name));
        }
    }
}
