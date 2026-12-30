//! Every bundled Art Studio view draws without the "outside the Hershey set" notice.

use serde_json::{json, Value};
use std::fs;
use std::path::PathBuf;

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn incomplete(notices: &[String]) -> bool {
    notices.iter().any(|n| n.contains("outside the Hershey set"))
}

#[test]
fn bundled_art_views_draw_without_missing_glyph_notices() {
    let library = root().join("spec/library/art-styles");
    let catalog: Value = serde_json::from_slice(&fs::read(library.join("catalog-v1.json")).unwrap()).unwrap();
    let filled = json!({"call": "K2XYZ", "their_call": "W1AW", "grid": "FN31PR", "name": "DEMO STATION",
        "freq": "14.250", "mode": "SSB", "greeting": "73"});
    let (mut statik, mut animated) = (0, 0);
    let mut bad = Vec::new();
    for style in catalog["styles"].as_array().unwrap() {
        for view in style["views"].as_array().unwrap() {
            let path = view["path"].as_str().unwrap();
            if view["animated"].as_bool() == Some(true) { animated += 1; } else { statik += 1; }
            // The bundled drawing itself, as approved.
            let raw = scribe_core::render_doc(&fs::read(library.join(path)).unwrap(), 0.0, 0);
            if incomplete(&raw.notices) { bad.push(format!("{path} (bundled)")); }
            // The same view expanded from its by-reference card, blank and filled.
            for slots in [json!({}), filled.clone()] {
                let mut spec = json!({"template": view["template_id"], "style": view["style_id"],
                    "lib_version": 2, "slots": slots});
                if view["animated"].as_bool() == Some(true) { spec["switches"] = json!([[13, 1]]); }
                if view["art_variant"].as_u64().unwrap_or(0) != 0 {
                    let mut switches = spec.get("switches").and_then(|v| v.as_array()).cloned().unwrap_or_default();
                    switches.push(json!([14, view["art_variant"]]));
                    spec["switches"] = switches.into();
                }
                let bytes = scribe_core::starter::card(&spec).unwrap_or_else(|e| panic!("{path}: {e}"));
                let drawn = scribe_core::render_doc(&bytes, 0.0, 0);
                if incomplete(&drawn.notices) { bad.push(format!("{path} (reference {slots})")); }
            }
        }
    }
    assert_eq!((statik, animated), (400, 39));
    assert!(bad.is_empty(), "missing-glyph notices: {bad:#?}");
}

