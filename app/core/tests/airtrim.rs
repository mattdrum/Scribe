use scribe_core::{decode, encode_doc, encode_for_air, render_doc, Policy};
use serde_json::{json, Value};

fn trimmed(chunks: Value, canvas: Value) -> Value {
    let doc = json!({"grammar":2, "chunks":chunks, "canvas":canvas});
    let out = encode_for_air(&doc).unwrap();
    let before = encode_doc(&doc).unwrap();
    assert!(out.len() < before.len());
    assert_eq!(render_doc(&out, 0.0, 0).svg, render_doc(&before, 0.0, 0).svg);
    let got = decode(&out, Policy::Reject).unwrap().value;
    assert_eq!(got["undecodable"], json!([]));
    got
}

#[test]
fn slots_and_template_canvas() {
    // Short list with a carried grid and no name in the conditional field.
    for reference in ["0805410400", "0005010400"] {
        let ch = json!({"type":"x", "ext_id":67, "data":{"$hex":reference}});
        let got = trimmed(json!([ch]), json!({"w":640,"h":408,"bg":0,"ops":[]}));
        assert!(got.get("canvas").is_none());
        assert_eq!(got["chunks"][0]["data"]["$hex"], "080500");
    }
}

#[test]
fn palette_and_state() {
    let canvas = json!({"w":32,"h":32,"bg":0,"ops":[["COLOR",16,1,2,3],["COLOR",17,12,34,56]]});
    let draw = json!({"type":"D","pass":0,"ops":[["STROKE",1],["FILL",18],["FILL",18],["RECT",[1,1],20,20]]});
    let got = trimmed(json!([draw]), canvas);
    assert_eq!(got["canvas"]["ops"], json!([["COLOR", 16, 12, 34, 56]]));
    assert_eq!(got["chunks"][0]["ops"], json!([["FILL", 17], ["RECT", [1, 1], 20, 20]]));
}

#[test]
fn duplicate_grid() {
    let records = json!({"type":"r","ops":[["GRID",5956993,6],["VCARD",[[20,47655950]]]]});
    let got = trimmed(json!([records]), json!({"w":32,"h":32,"bg":0,"ops":[]}));
    assert_eq!(got["chunks"][0]["ops"], json!([["VCARD", [[20, 47655950]]]]));
}

#[test]
fn nested_palette_dependencies_and_opaque_barriers() {
    let palette = json!([
        ["COLOR", 16, 255, 0, 0],
        ["COLOR", 17, 32, 64, 96],
        ["PATTERN", 18, 4, 4, [["USE", 1, [0, 0], 16]]]
    ]);
    let mut body = json!([["FILL", 18], ["RECT", [0, 0], 4, 4]]);
    for opaque in [false, true] {
        if opaque {
            body.as_array_mut().unwrap().push(json!(["XOP",99,{"$hex":"11"}]));
        }
        let symbols = json!({"type":"S","ops":[["SYMDEF",1,body],["SYMDEF",2,[["XOP",99,{"$hex":"11"}]]]]});
        let draw = json!({"type":"D","pass":0,"ops":[["FILL",19],["FILL",19],["RECT",[0,0],32,32]]});
        let doc = json!({"grammar":2,"canvas":{"w":32,"h":32,"bg":0,"ops":palette},"chunks":[symbols,draw]});
        let bytes = encode_for_air(&doc).unwrap();
        let original = encode_doc(&doc).unwrap();
        assert!(bytes.len() < original.len());
        let got = decode(&bytes, Policy::Reject).unwrap().value;
        assert_eq!(encode_for_air(&got).unwrap(), bytes);
        if opaque {
            assert_eq!(got["canvas"]["ops"], palette);
            assert_eq!(got["chunks"][0]["ops"][0][2][0], json!(["FILL", 18]));
        } else {
            assert_eq!(
                got["canvas"]["ops"],
                json!([["COLOR", 16, 32, 64, 96], ["PATTERN", 17, 4, 4, [["USE", 1, [0, 0], 16]]]])
            );
            assert_eq!(got["chunks"][0]["ops"][0][2][0], json!(["FILL", 17]));
        }
        // SVG pattern IDs include the slot number, which may be compacted.
        let svg = render_doc(&bytes, 0., 0).svg;
        let before = render_doc(&original, 0., 0).svg;
        let expected = if opaque { before } else { before.replace("pat18", "pat17") };
        assert_eq!(svg, expected);
    }
}

#[test]
fn deep_and_cyclic_symbols() {
    let mut defs: Vec<Value> = (0..12).map(|id| json!(["SYMDEF", id, [["USE", id + 1, [0, 0], 16]]])).collect();
    defs.push(json!(["SYMDEF", 12, [["STROKE", 18], ["LINE", [20, 20]], ["USE", 1, [0, 0], 16]]]));
    let canvas = json!({"w":32,"h":32,"bg":0,"ops":[["COLOR",16,1,2,3],["COLOR",17,180,60,0]]});
    let got = trimmed(json!([{"type":"S","ops":defs},{"type":"D","pass":0,"ops":[["USE",0,[0,0],16]]}]), canvas);
    assert_eq!(got["canvas"]["ops"], json!([["COLOR", 16, 180, 60, 0]]));
    assert_eq!(got["chunks"][0]["ops"][12][2][0], json!(["STROKE", 17]));
}

#[test]
fn inherited_state_and_visible_grid() {
    // The symbol resets the caller's width. Its inner repeat starts with that width.
    let symbol = json!([
        "SYMDEF",
        1,
        [
            ["WIDTH", 2],
            ["WIDTH", 2],
            ["REPEAT", 1, 0, 0, 0, [["PUSH"], ["WIDTH", 6], ["POP"], ["WIDTH", 2], ["TEXT", [4, 24], "FN31pr"]]]
        ]
    ]);
    let mut art = json!({"type":"D","pass":0,"ops":[["WIDTH",8],["PUSH"],["ALPHA",0],["POP"],
        ["USE",1,[1,0],16],["WIDTH",8]]});
    let grid = json!(["GRID", (10331 * 24 + 15) * 24 + 17, 6]);
    let short = json!(["GRID", 10331, 4]);
    let records = json!({"type":"r","ops":[short,grid]});
    let canvas = json!({"w":180,"h":52,"bg":0,"ops":[["LAYER",1,1,""]]});
    let barrier = json!({"type":"D","pass":0,"ops":[["WIDTH",8],["XOP",99,{"$hex":""}],["WIDTH",8],["WIDTH",8]]});
    let got = trimmed(json!([barrier]), canvas.clone());
    assert_eq!(got["chunks"][0]["ops"], json!([["WIDTH",8],["XOP",99,{"$hex":""}],["WIDTH",8]]));
    for pass in [0, 1] {
        art["pass"] = json!(pass);
        let got = trimmed(json!([records,{"type":"S","ops":[symbol]},art]), canvas.clone());
        let expected = if pass == 0 { json!([short]) } else { json!([short, grid]) };
        assert_eq!(got["chunks"][0]["ops"], expected);
        assert_eq!(
            got["chunks"][1]["ops"][0][2][1][5],
            json!([["PUSH"], ["WIDTH", 6], ["POP"], ["TEXT", [4, 24], "FN31pr"]])
        );
    }
}
