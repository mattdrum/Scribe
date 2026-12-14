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
    vectors::check_with(&cases, |case,bytes,seconds| {
        if case["fields"]["kind"] == 128 {
            // The 7b-3 marker fixtures describe a receiver missing recipe 128.
            let library=scribe_core::lstyle::recipe::Library::from_bytes(b"[]");
            let view=scribe_core::view::render_with_recipe_library(bytes,&[],seconds,0,
                Default::default(),Default::default(),Some(std::rc::Rc::new(library)));
            assert_eq!(view.notices, ["Library mismatch: line-art v1 required, v1 installed. Upgrade recommended. Recipe 128 unavailable. Using plain stroke."]);
            vectors::artwork(&view.svg)
        }else{
            let view=scribe_core::render_doc(bytes,seconds,0);
            assert!(view.notices.is_empty());
            view.svg
        }
    });
}

#[test]
fn inset_keeps_the_dash_phase_of_the_full_path() {
    use scribe_core::{encode_doc, render_doc};
    let svg = |marks: serde_json::Value| {
        let doc = serde_json::json!({"form":"stream","grammar":2,"nocrc":true,
            "canvas":{"w":128,"h":64,"bg":2,"ops":[["SSTYLE",1,{"kind":1,"markers":marks}]]},
            "chunks":[{"type":"D","pass":0,"ops":[["STROKE",1],["WIDTH",3],["LSTYLE",16320],
                ["MOVE",[16,32]],["LINE",[112,32]]]}]});
        render_doc(&encode_doc(&doc).unwrap(), 0.0, 0).svg
    };
    let paths = |svg: &str| -> Vec<String> {
        svg.split(" d=\"").skip(1).map(|s| s[..s.find('"').unwrap()].to_string()).collect()
    };
    let base = paths(&svg(serde_json::json!({"start_type":0,"end_type":0,"mflags":0})));
    let inset = paths(&svg(serde_json::json!({"start_type":1,"end_type":0,"mflags":16,"inset":20})));
    assert!(inset.len() > 3, "{inset:?}");
    assert!(inset[2..inset.len() - 1].iter().all(|d| base.contains(d)), "{inset:?} vs {base:?}");
}

#[test]
fn standalone_markers_attach_to_the_generated_waveform_ends() {
    use scribe_core::{encode_doc, render_doc};
    let doc = serde_json::json!({"form":"stream","grammar":2,"nocrc":true,
        "canvas":{"w":128,"h":64,"bg":2,"ops":[["SSTYLE",1,{"kind":9,"params":{"PH":64}}]]},
        "chunks":[{"type":"D","pass":0,"ops":[["STROKE",1],["WIDTH",3],["LSTYLE",16320],["MARKERS",1,0,16],
            ["MOVE",[16,32]],["LINE",[112,32]]]}]});
    let svg = render_doc(&encode_doc(&doc).unwrap(), 0.0, 0).svg;
    let mut paths = svg.split(" d=\"").skip(2).map(|s| s[..s.find('"').unwrap()].to_string());
    let (wave, head) = (paths.next().unwrap(), paths.last().unwrap());
    let start = |d: &str| d.trim_start_matches('M').split('L').next().unwrap().to_string();
    assert_eq!(start(&wave), start(&head), "{wave} / {head}");
    assert_ne!(start(&wave), "16 32");
    // The Python renderer draws this head from the same frame.
    let tenths = head.replace(|c| c == 'M' || c == 'L' || c == 'Z', " ").split_whitespace()
        .map(|n| (n.parse::<f64>().unwrap() * 10.).round() / 10.).collect::<Vec<_>>();
    assert_eq!(tenths, [16., 28., 32.1, 20.9, 31.9, 35.3]);
}
