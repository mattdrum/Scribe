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
        let wire = unhex(&card.hex);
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

fn unhex(hex: &str) -> Vec<u8> {
    hex.as_bytes()
        .chunks_exact(2)
        .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
        .collect()
}

#[test]
fn unknown_chart_frame_reports_omission_and_resumes_in_same_drawing() {
    #[derive(Deserialize)]
    struct Sample {
        hex: String,
        fallback: String,
        notice: String,
    }
    let case: Sample =
        serde_json::from_str(include_str!("../../../conformance/app/chart-skip.json")).unwrap();
    let cards: Vec<Card> =
        serde_json::from_str(include_str!("../../../conformance/app/chart-cards.json")).unwrap();
    let classic = cards.iter().find(|c| c.name == case.fallback).unwrap();
    let wire = unhex(&case.hex);
    for policy in [Policy::Reject, Policy::BestEffort] {
        let doc = decode(&wire, policy).unwrap();
        assert_eq!(doc.value["warnings"], serde_json::json!([case.notice]));
        assert_eq!(doc.value["undecodable"], serde_json::json!([]));
        assert_eq!(encode_doc(&doc.value).unwrap(), unhex(&classic.hex));
    }
    assert_eq!(render_doc(&wire, 0.0, 0).notices, [case.notice]);
}
