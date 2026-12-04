use scribe_core::{decode::{decode, Policy}, schem, view::render_doc};
use serde_json::Value;

const QRP: &[u8] = include_bytes!("../../../scribe/samples/schematic/qrp_tx_schem_netlist.sbrd");

#[test]
fn qrp_parts_and_rendered_labels_match_reference_values() {
    let doc = decode(QRP, Policy::Reject).unwrap().value;
    let command = doc["chunks"].as_array().unwrap().iter()
        .filter_map(|c| c["ops"].as_array()).flatten().find(|op| op[0] == "SCHEM").unwrap();
    let hex = command[1]["$hex"].as_str().unwrap();
    let expected: Vec<[String; 3]> = serde_json::from_str(include_str!("qrp-labels.json")).unwrap();
    let view = render_doc(QRP, 0.0, 0);
    let ops = schem::expand(hex).unwrap();
    let texts: Vec<_> = ops.iter().filter(|op| op[0] == "TEXT").map(|op| op[2].as_str().unwrap()).collect();
    assert_eq!(expected.len(), view.components.len());
    for (part, [reference, kind, value]) in view.components.iter().zip(expected) {
        assert_eq!(part["reference"], reference);
        assert_eq!(part["kind"], kind);
        // Native labels explicitly show farads. The reference uses the capacitor symbol for the unit.
        let label = if kind == "capacitor" { format!("{value}F") } else { value };
        assert_eq!(part["value"], label);
        if !reference.is_empty() {
            assert!(texts.contains(&reference.as_str()));
            assert!(label.is_empty() || texts.contains(&label.as_str()));
        }
    }
    let info: Value = schem::inspect(hex).unwrap();
    assert_eq!(info["nets"].as_array().unwrap().len(), 10);
    assert!(!texts.iter().any(|s| s.contains('?')));
}
