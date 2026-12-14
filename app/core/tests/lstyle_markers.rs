#[path = "support/lstyle_vectors.rs"]
mod vectors;
use serde_json::Value;
#[test]
fn end_markers_and_their_carriers_match_python() {
    let v: Value =
        serde_json::from_str(include_str!("../../../spec/vectors/lstyle_markers.json")).unwrap();
    let cases = ["catalogue", "cases"]
        .into_iter()
        .flat_map(|key| v[key].as_array().unwrap())
        .collect::<Vec<_>>();
    assert_eq!(cases.len(), 114);
    vectors::check(&cases);
}
