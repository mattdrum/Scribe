//! A REPEAT whose whole expansion cannot fit in the step budget is refused before it runs
//! (implementation-only; the wire format is unchanged). Steward's two cards, from conformance/invalid.
use scribe_core::render_doc;
use std::time::Instant;

fn vector(name: &str) -> Vec<u8> {
    std::fs::read(std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../conformance/invalid").join(name)).unwrap()
}

fn limited(name: &str) -> (bool, std::time::Duration) {
    let bytes = vector(name);
    let start = Instant::now();
    let v = render_doc(&bytes, 0.0, 0);
    eprintln!("{name}: {:?}", start.elapsed());
    (v.notices.iter().any(|n| n.contains("safety limit")), start.elapsed())
}

#[test]
fn four_nested_repeats_are_refused_up_front() {
    let (noted, took) = limited("render_repeat_budget_56b.sbrd");
    assert!(noted, "the refusal must say so");
    assert!(took.as_millis() < 100, "refused in {took:?}");
}

#[test]
fn two_nested_repeats_stop_at_the_drawing_limit() {
    // 10^6 rectangles fit the step budget, so this one runs until the 100 000-command limit and then stops turning.
    let (noted, took) = limited("render_repeat_budget_42b.sbrd");
    assert!(noted, "stopping must say so");
    assert!(took.as_millis() < 2000, "stopped in {took:?}");
}
