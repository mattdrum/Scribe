#[path = "support/lstyle_vectors.rs"]
mod vectors;
use serde_json::Value;

#[test]
fn colour_modes_match_python() {
    let data: Value =
        serde_json::from_str(include_str!("../../../spec/vectors/lstyle_colour.json")).unwrap();
    let cases: Vec<_> = data["kinds"]
        .as_array()
        .unwrap()
        .iter()
        .flat_map(|kind| {
            ["default", "cm"].map(|mode| {
                let mut case = kind[mode].clone();
                case["name"] = format!("kind {} {mode}", kind["kind"]).into();
                case["points_sha256"] = kind["points_sha256"].clone();
                case
            })
        })
        .collect();
    assert_eq!(cases.len(), 262);
    vectors::check(&cases.iter().collect::<Vec<_>>());
}

#[test]
fn palette_override_reaches_the_ramp_and_its_blended_layers() {
    use scribe_core::{render_with_line_palette, LinePalette, RenderOpts};

    let data: Value =
        serde_json::from_str(include_str!("../../../spec/vectors/lstyle_colour.json")).unwrap();
    let copper = data["kinds"]
        .as_array()
        .unwrap()
        .iter()
        .find(|kind| kind["kind"] == 160)
        .unwrap();
    let render = |mode: &str, palette| {
        let hex = copper[mode]["card_hex"].as_str().unwrap();
        let bytes: Vec<_> = hex
            .as_bytes()
            .chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();
        let view = render_with_line_palette(&bytes, &[], 0., 0, RenderOpts::default(), palette);
        assert!(view.notices.is_empty());
        view.svg
    };
    let palette = LinePalette::from([("copper.base".into(), [12, 165, 97])]);
    let colour = render("default", palette.clone());
    assert!(colour.contains("stroke=\"#0ca561\""));
    assert!(colour.contains("stroke=\"#537e40\""));
    assert!(colour.contains("stroke=\"#5e3212\""));
    assert_eq!(render("cm", palette), render("cm", LinePalette::new()));
}
