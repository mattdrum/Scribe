//! Fixed legacy CHART files and an editor-exported drawing for issue #155.
use scribe_core::{decode, encode_doc, render_doc, Policy};
use serde::Deserialize;
use sha2::{Digest, Sha256};

#[derive(Deserialize)]
struct Card {
    name: String,
    hex: String,
    bytes: usize,
    rust_svg: String,
}

#[test]
fn chart_cards_keep_bytes_and_rendering() {
    let cards: Vec<Card> =
        serde_json::from_str(include_str!("../../../conformance/app/chart-cards.json")).unwrap();
    assert_eq!(cards.len(), 3);
    for card in cards {
        assert_eq!(card.hex.len(), 2 * card.bytes);
        let wire: Vec<u8> = card
            .hex
            .as_bytes()
            .chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();
        let doc = decode(&wire, Policy::Reject).unwrap();
        for field in ["warnings", "undecodable"] {
            assert_eq!(doc.value[field], serde_json::json!([]), "{}", card.name);
        }
        assert_eq!(encode_doc(&doc.value).unwrap(), wire, "{}", card.name);
        let view = render_doc(&wire, 0.0, 0);
        assert!(view.notices.is_empty(), "{}: {:?}", card.name, view.notices);
        assert_eq!(
            format!("{:x}", Sha256::digest(view.svg.as_bytes())),
            card.rust_svg,
            "{}",
            card.name
        );
    }
}
