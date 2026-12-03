//! Map labels with MOPT bit 0 move off one another. The search order is fixed.

use scribe_core::encode::encode_doc;
use scribe_core::view::render_doc;
use serde_json::json;

fn doc(flags: u64) -> Vec<u8> {
    let doc = json!({
        "form": "file",
        "version": 1,
        "caps": 65,
        "libset": 1,
        "libs": [],
        "chunks": [{
            "type": "H", "w": 480, "h": 360, "bg": 16777215, "ops": [], "cmode": 0
        }, {
            "type": "D", "pass": 0, "cmode": 0,
            "ops": [
                ["MAPVIEW", [10, 10], 460, 340, 3700000, -8400000, 3500000, -8200000, 0, 0],
                ["MOPT", flags, 0, 0],
                ["MTEXT", 3600000, -8300000, 0, "Alpha"],
                ["MTEXT", 3600000, -8300000, 0, "Bravo"]
            ]
        }]
    });
    encode_doc(&doc).expect("encode")
}

#[test]
fn collision_avoidance_is_deterministic_and_moves_the_second_label() {
    let bytes = doc(1);
    let first = render_doc(&bytes, 0.0, 0);
    let second = render_doc(&bytes, 0.0, 0);
    assert_eq!(first.svg, second.svg);
    let quiet = render_doc(&doc(0), 0.0, 0);
    assert_ne!(first.svg, quiet.svg);
    assert!(first.svg.matches("<path").count() > quiet.svg.matches("<path").count());
}
