//! External report F01. Verify visible field content, not just a successful SVG response.
use scribe_core::{decode, encode_doc, render_doc, Policy};
use serde_json::Value;

#[test]
fn typed_field_report_qualifies_only_when_labels_and_values_draw() {
    let vectors: Vec<Value> = serde_json::from_str(include_str!(
        "../../../conformance/app-completeness/typed-form.json"
    )).unwrap();
    for vector in vectors {
        let name = vector["name"].as_str().unwrap();
        let bytes: Vec<u8> = vector["file_hex"].as_str().unwrap().as_bytes().chunks_exact(2)
            .map(|p| u8::from_str_radix(std::str::from_utf8(p).unwrap(), 16).unwrap()).collect();
        let render = render_doc(&bytes, 0.0, 0);
        let painted: Vec<_> = render.svg.split("class=\"scribe-form-text\"").skip(1).map(|s|
            s.split_once('>').unwrap().1.split_once("</title>").unwrap().0
        ).collect();
        let content = painted.join(" ");
        for expected in vector["expected"].as_array().unwrap() {
            assert!(content.contains(expected.as_str().unwrap()), "{name}: expected {expected}; got {painted:?}");
        }
        for absent in vector["absent"].as_array().into_iter().flatten() {
            assert!(!content.contains(absent.as_str().unwrap()), "{name}: unexpected {absent}");
        }
        if let Some(notice) = vector["width_notice"].as_str() {
            assert!(render.notices.iter().any(|n| n.contains(notice)), "{name}: {:?}", render.notices);
        }
        if let Some(notice) = vector["notice"].as_str() {
            assert!(render.notices.iter().any(|n| n.contains(notice)), "{name}: {:?}", render.notices);
            assert!(painted.is_empty());
        }
        if name == "field-report" {
            let first = painted.iter().position(|t| t.starts_with("All mock kits")).unwrap();
            let second = painted.iter().position(|t| t.starts_with("The third yellow")).unwrap();
            let approval = painted.iter().position(|t| *t == "8. Approved by: Name").unwrap();
            assert!(first < second && second + 1 < approval, "must wrap following the explicit break");
        }
        let doc = decode(&bytes, Policy::BestEffort).unwrap();
        assert_eq!(encode_doc(&doc.value).unwrap(), bytes, "{name}");
    }
}
