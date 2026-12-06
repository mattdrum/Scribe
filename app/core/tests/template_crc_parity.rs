use scribe_core::{decode::{decode, Policy}, view::render_doc};
use serde_json::Value;

const MISMATCH: &str = "Form template is missing or does not match; this form is not drawn.";

#[test]
fn received_template_crc_and_fill_binding() {
    let suite: Value = serde_json::from_str(include_str!(
        "../../../conformance/security/template-crc-parity.json"
    )).unwrap();
    for row in suite["vectors"].as_array().unwrap() {
        let name = row["name"].as_str().unwrap();
        let hex = row["hex"].as_str().unwrap();
        let wire: Vec<u8> = hex.as_bytes().chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();
        let doc = decode(&wire, Policy::Reject).unwrap();
        let template = doc.value["chunks"].as_array().unwrap().iter()
            .find(|chunk| chunk["type"] == "T").unwrap();
        assert_eq!(template["tcrc"], row["received_tcrc"], "{name}");

        let authored = scribe_core::encode::encode_doc(&doc.value);
        if name == "stale-template-with-same-tid" {
            assert_eq!(authored.unwrap(), wire, "{name}");
        } else {
            assert!(authored.unwrap_err().contains("form binding"), "{name}");
        }
        let rendered = render_doc(&wire, 0.0, 0);
        let matched = row["match"].as_bool().unwrap();
        assert_eq!(rendered.notices.iter().any(|n| n.contains(MISMATCH)), !matched, "{name}");
        let links = rendered.links.as_array().unwrap();
        assert!(links.iter().any(|entry| entry["target"] == "https://example.invalid/Sibling"), "{name}");
        assert_eq!(links.iter().any(|entry| entry["target"] == "https://example.invalid/Template-label"), matched, "{name}");
        assert!(!links.iter().any(|entry| entry["target"] == "https://example.invalid/Obsolete-label"), "{name}");
    }
}

#[test]
fn form_values_do_not_escape_their_template_call() {
    let wires: Vec<String> = serde_json::from_str(include_str!(
        "../../../conformance/security/form-field-scope.json"
    )).unwrap();
    let views: Vec<_> = wires.iter().map(|hex| {
        let wire: Vec<u8> = hex.as_bytes().chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();
        let view = render_doc(&wire, 0.0, 0);
        assert!(view.notices.iter().any(|notice| notice.contains("Form field outside a matched template")));
        assert_eq!(view.links[0]["target"], "https://example.invalid/Sibling");
        view.svg
    }).collect();
    // Moving only the two out-of-scope objects must change no pixels.
    assert_eq!(views[0], views[1]);
}
