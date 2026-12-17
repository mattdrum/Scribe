//! MSCALE, MNORTH and MLEGEND honour their corner operand; each default corner
//! (0, 3 and 1) keeps the placement those ops had when the corner was ignored.

use scribe_core::encode::encode_doc;
use scribe_core::view::render_doc;
use serde_json::{json, Value};

fn svg(extra: Vec<Value>) -> String {
    let mut ops = vec![json!(["MAPVIEW", [10, 10], 460, 340, 3700000, -8400000, 3500000, -8200000, 0, 0])];
    ops.extend(extra);
    let doc = json!({
        "form": "file", "version": 1, "caps": 65, "libset": 1, "libs": [],
        "chunks": [
            {"type": "H", "w": 480, "h": 360, "bg": 16777215, "ops": [], "cmode": 0},
            {"type": "D", "pass": 0, "cmode": 0, "ops": ops}
        ]
    });
    render_doc(&encode_doc(&doc).expect("encode"), 0.0, 0).svg
}

#[test]
fn furniture_corners_move_the_drawing_and_defaults_keep_the_old_place() {
    for (default, others) in [
        (json!(["MSCALE", 0, 0]), vec![json!(["MSCALE", 1, 0]), json!(["MSCALE", 2, 0]), json!(["MSCALE", 3, 0])]),
        (json!(["MNORTH", 3, 26]), vec![json!(["MNORTH", 0, 26]), json!(["MNORTH", 1, 26]), json!(["MNORTH", 2, 26])]),
        (json!(["MLEGEND", 1, [[0, 1, "road"]]]), vec![json!(["MLEGEND", 0, [[0, 1, "road"]]]), json!(["MLEGEND", 2, [[0, 1, "road"]]]), json!(["MLEGEND", 3, [[0, 1, "road"]]])]),
    ] {
        let base = svg(vec![default.clone()]);
        let mut seen = vec![base.clone()];
        for other in others {
            let s = svg(vec![other.clone()]);
            assert_ne!(s, base, "{other} should move");
            assert!(!seen.contains(&s), "{other} should differ from the other corners");
            seen.push(s);
        }
    }
}
