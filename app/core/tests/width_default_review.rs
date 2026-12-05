//! Review 0064 R64-02 pins current output separately from the approved migration.
//! Replace the oracle with "candidate" only in the renderer implementation PR.
use scribe_core::render_doc;
use serde_json::Value;

#[test]
fn historical_width_render_matches_the_pinned_baseline() {
    let row: Value = serde_json::from_str(include_str!(
        "../../../conformance/review/width-default-r64-02.json"
    )).unwrap();
    let wire: Vec<u8> = row["stream_hex"].as_str().unwrap().as_bytes().chunks_exact(2)
        .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
        .collect();
    let out = render_doc(&wire, 0.0, 0);
    assert!(out.notices.is_empty(), "{:?}", out.notices);
    let paths: Vec<_> = out.svg.split("<path ").skip(1).filter(|path| {
        path.split_once("/>").is_some_and(|(element, _)| element.contains("stroke-width="))
    }).collect();
    let strokes = row["strokes"].as_array().unwrap();
    assert_eq!(paths.len(), strokes.len());
    for (path, stroke) in paths.into_iter().zip(strokes) {
        let y = stroke["y"].as_u64().unwrap();
        assert!(path.starts_with(&format!("d=\"M3 {y}L25 {y}\"")), "{path}");
        let (width, _) = path.split_once("stroke-width=\"").unwrap().1.split_once('"').unwrap();
        assert_eq!(width.parse::<f64>().unwrap(), stroke["baseline"].as_f64().unwrap(),
                   "{}", stroke["rule"]);
    }
}
