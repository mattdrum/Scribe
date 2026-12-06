use scribe_core::{decode::{decode, Policy}, view::render_doc};
use serde_json::json;

#[test]
fn report_f04_retains_page_order_page_contents_and_hotspots() {
    let fixture = include_bytes!("../../../conformance/completeness/f04-multipage.sbrd");
    let parsed = decode(fixture, Policy::Reject).expect("F04 fixture decodes").value;
    let chunks = parsed["chunks"].as_array().unwrap();
    let drawings: Vec<_> = chunks.iter().filter(|c| c["type"] == "D").collect();
    assert_eq!(drawings.len(), 3);
    assert_eq!(drawings[0]["ops"][1][2][3][1], json!(["Paper lamps", "7"]));
    assert_eq!(drawings[1]["ops"][1], json!(["CHART", [20, 52], 330, 125, 3, 0]));
    assert_eq!(drawings[2]["ops"][0], json!(["TEXT", [20, 35], "Dépôt de l’Aurore"]));
    assert_eq!(drawings[2]["ops"][1], json!(["QR", [20, 64], 3, 1, "https://example.invalid/aurora"]));
    assert_eq!(chunks.last().unwrap()["ops"][0][3], json!([["lamps", [7, 8, 12]]]));
    let mut images = Vec::new();
    for (id, target) in [(0, "9"), (9, "4"), (4, "0")] {
        let view = render_doc(fixture, 0.0, id);
        assert_eq!(view.pages, [
            json!({"page": 0, "title": ""}),
            json!({"page": 9, "title": "Chart"}),
            json!({"page": 4, "title": "Notes"}),
        ]);
        assert_eq!(view.links.as_array().unwrap().len(), 1);
        assert_eq!(view.links[0]["action"], 1);
        assert_eq!(view.links[0]["target"], target);
        assert!(!images.contains(&view.svg), "page must differ from every prior page");
        images.push(view.svg);
    }
}
