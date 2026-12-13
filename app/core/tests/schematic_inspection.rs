use scribe_core::{decode::{decode, Policy}, schem, view::render_doc};
use serde_json::Value;

const QRP: &[u8] = include_bytes!("../../../scribe/samples/schematic/qrp_tx_schem_netlist.sbrd");

#[test]
fn folded_canvas_preserves_drawing_source_index() {
    let sample = decode(QRP, Policy::Reject).unwrap().value;
    let schematic = sample["chunks"].as_array().unwrap().iter()
        .filter_map(|c| c["ops"].as_array()).flatten().find(|op| op[0] == "SCHEM").unwrap();
    let doc = serde_json::json!({"grammar": 2, "canvas": {"w": 400, "h": 300, "bg": 0},
        "chunks": [{"type": "D", "pass": 0, "ops": [schematic]}]});
    let bytes = scribe_core::encode_doc(&doc).unwrap();
    let view = render_doc(&bytes, 0.0, 0);
    assert!(!view.components.is_empty());
    assert!(view.components.iter().all(|part| part["source"] == serde_json::json!([0, 0])));
}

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

#[test]
fn every_deployed_symbol_is_placeable_in_both_drawing_styles() {
    use serde_json::json;
    let palette = schem::editor::palette();
    assert_eq!(palette.as_array().unwrap().len(), 145);
    for iec in [false,true] {
        for symbol in palette.as_array().unwrap() {
            let empty = schem::editor::empty([7,11],8,iec).unwrap();
            let change=json!({"action":"add","type":symbol["id"],"grid":[10,12],"rotation":90,"mirror":true});
            let hex=schem::editor::change(&empty,&change).unwrap();
            let info=schem::inspect(&hex).unwrap();
            assert_eq!(info["parts"][0]["kind"],symbol["name"]);
            assert_eq!(info["parts"][0]["grid"],json!([10,12]));
            assert_eq!(info["parts"][0]["rotation"],90);
            assert_eq!(info["origin"],json!([7,11]));
            assert_eq!(info["step"].as_f64(), Some(8.0));
        }
    }
}

#[test]
fn moving_a_component_in_a_fixed_wire_drawing_keeps_the_original_paths_and_joins_its_pins() {
    use serde_json::json;
    let bytes = include_bytes!("../../../scribe/samples/schematic/qrp_tx_schem_wires.sbrd");
    let doc = decode(bytes, Policy::Reject).unwrap().value;
    let command = doc["chunks"].as_array().unwrap().iter()
        .flat_map(|c| c["ops"].as_array().into_iter().flatten())
        .find(|op| op[0]=="SCHEM").unwrap();
    let hex = command[1]["$hex"].as_str().unwrap();
    let scene=schem::inspect(hex).unwrap();
    assert_eq!(scene["explicitWires"],true);
    let i=scene["parts"].as_array().unwrap().iter().position(|p|p["reference"]=="R1").unwrap();
    let original=schem::net_wires(hex).unwrap();
    let changed=schem::editor::change(hex,&json!({"action":"edit","index":i,"grid":[32,14]})).unwrap();
    let updated=schem::inspect(&changed).unwrap();
    assert_eq!(updated["explicitWires"],true);
    assert_eq!(updated["nets"],scene["nets"]);
    let wires=schem::net_wires(&changed).unwrap();
    assert!(wires.starts_with(&original));
    for pin in updated["parts"][i]["pins"].as_array().unwrap() {
        let end=(pin["grid"][0].as_i64().unwrap(),pin["grid"][1].as_i64().unwrap());
        assert!(wires.iter().any(|w|w.last()==Some(&end)));
    }
}

#[test]
fn document_defined_field_parts_render_and_keep_named_ports() {
    let bytes = include_bytes!("../../../docs/review/map-site/parts.sbrd");
    let scene = render_doc(bytes, 0.0, 0);
    assert!(scene.notices.is_empty(), "{:?}", scene.notices);
    assert_eq!(scene.components.len(), 20);
    let doc = decode(bytes, Policy::Reject).unwrap().value;
    let command = doc["chunks"].as_array().unwrap().iter()
        .filter_map(|chunk| chunk["ops"].as_array()).flatten().find(|op| op[0] == "SCHEM").unwrap();
    let info = schem::inspect(command[1]["$hex"].as_str().unwrap()).unwrap();
    let duplexer = info["parts"].as_array().unwrap().iter()
        .find(|part| part["kind"] == "Pass/reject cavity duplexer").unwrap();
    let pins: Vec<_> = duplexer["pins"].as_array().unwrap().iter()
        .map(|pin| pin["name"].as_str().unwrap()).collect();
    assert_eq!(pins, ["TX", "RX", "ANT"]);
    assert!(scene.svg.contains("Q"), "tag-2 electrode envelopes and tuned branches were drawn");
}
