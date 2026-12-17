use serde_json::{Value, from_str};
use std::{io::Write, path::Path, process::{Command, Stdio}};

#[test]
fn native_gpx_has_the_f03_ordered_route() {
    let vector: Value = from_str(include_str!("../../../conformance/app/f03-route.json")).unwrap();
    let hex = vector["hex"].as_str().unwrap();
    let bytes: Vec<u8> = hex.as_bytes().chunks(2)
        .map(|chunk| u8::from_str_radix(std::str::from_utf8(chunk).unwrap(), 16).unwrap())
        .collect();
    let gpx = scribe_core::render_doc(&bytes, 0.0, 0).gpx;
    let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut verify = Command::new(std::env::var("SCRIBE_PYTHON").unwrap_or_else(|_| "python3".into()));
    verify.arg(base.join("conformance/app/check_gpx.py")).arg("-");
    if let Some(path) = std::env::var_os("GPX11_XSD") {
        verify.arg("--schema").arg(path);
    }
    let mut child = verify.stdin(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(gpx.as_bytes()).unwrap();
    assert!(child.wait().unwrap().success(), "{gpx}");
}

fn drawn_map(ops: Value) -> Vec<u8> {
    let doc = serde_json::json!({
        "form":"file","version":1,"caps":65,"libset":1,
        "chunks":[
            {"type":"H","w":360,"h":240,"bg":2,"ops":[]},
            {"type":"D","pass":0,"ops":ops}
        ]
    });
    scribe_core::encode_doc(&doc).unwrap()
}

#[test]
fn drawn_path_and_pins_export_in_gpx_order_with_escaped_names() {
    let bytes = drawn_map(serde_json::json!([
        ["MAPVIEW",[10,10],340,220,4300000,-7400000,4100000,-7100000,0,0],
        ["PUSH"],["GEOPATH",0,[0,[[4200000,-7300000],[4200010,-7299980],[4200030,-7299960]]]],["POP"],
        ["PUSH"],["TSIZE",12],["GEOMARK",4200000,-7300000,0,"A & B"],["POP"],
        ["GEOMARK",4200030,-7299960,0,"<end>"]
    ]));
    let gpx = scribe_core::render_doc(&bytes, 0.0, 0).gpx;
    assert_eq!(gpx.matches("<wpt ").count(), 2, "{gpx}");
    assert_eq!(gpx.matches("<trkpt ").count(), 3);
    assert!(gpx.contains("<name>A &amp; B</name>"));
    assert!(gpx.contains("<name>&lt;end&gt;</name>"));
    assert!(gpx.rfind("<wpt ").unwrap() < gpx.find("<trk>").unwrap());
    assert!(gpx.contains("<trkpt lat=\"42.00010\" lon=\"-72.99980\">"));
    assert!(scribe_core::render_doc(&bytes[..bytes.len() - 1], 0.0, 0).gpx.is_empty());
}

#[test]
fn map_scope_and_valid_coordinates_are_required_for_drawn_tracks() {
    for ops in [
        serde_json::json!([
            ["PUSH"],["MAPVIEW",[10,10],340,220,4300000,-7400000,4100000,-7100000,0,0],
            ["GEOPATH",1,[0,[[4200000,-7300000],[4200010,-7299980],[4200030,-7299960]]]],["POP"],
            ["GEOMARK",4200000,-7300000,0,"outside"]
        ]),
        serde_json::json!([
            ["MAPVIEW",[10,10],340,220,4300000,-7400000,4100000,-7100000,0,0],
            ["GEOMARK",4200000,-7300000,0,"start"],
            ["GEOPATH",0,[0,[[4200000,-7300000],[9100000,-7299980]]]]
        ]),
    ] {
        assert!(scribe_core::render_doc(&drawn_map(ops), 0.0, 0).gpx.is_empty());
    }
}

#[test]
fn records_take_precedence_over_an_illustrated_track() {
    use scribe_core::{decode, encode_doc, render_doc, Policy};
    let bytes = drawn_map(serde_json::json!([
        ["MAPVIEW",[10,10],340,220,4300000,-7400000,4100000,-7100000,0,0],
        ["GEOPATH",0,[0,[[4200000,-7300000],[4200010,-7299980]]]]
    ]));
    let mut doc = decode(&bytes, Policy::BestEffort).unwrap().value;
    doc["caps"] = serde_json::json!(97);
    doc["chunks"].as_array_mut().unwrap().push(serde_json::json!({
        "type":"r","ops":[["GTRACK",1,"Recorded",3,[[[4200000,-7300000,1000,1788256800],[4200010,-7299980,1100,1788256810]]]]]
    }));
    let gpx = render_doc(&encode_doc(&doc).unwrap(), 0.0, 0).gpx;
    assert_eq!(gpx.matches("<trk>").count(), 1, "{gpx}");
    assert!(gpx.contains("<name>Recorded</name>"));
}
