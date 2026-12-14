use scribe_core::encode::command_sizes_for_grammar;
use scribe_core::{
    decode, encode_doc, encode_doc_with_options, encode_for_air, render_doc, EncoderOptions, Policy,
};
use serde_json::{json, Value};

fn vectors() -> Value {
    serde_json::from_str(include_str!("../../../spec/vectors/lstyle_wire.json")).unwrap()
}

fn bytes(hex: &Value) -> Vec<u8> {
    let text = hex.as_str().unwrap();
    assert_eq!(text.len() % 2, 0);
    text.as_bytes()
        .chunks_exact(2)
        .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
        .collect()
}

// All isolated opcode vectors fit in a single-byte D chunk length.
fn framed(hex: &Value) -> Vec<u8> {
    let payload = bytes(hex);
    assert!(payload.len() < 128);
    let mut wire = vec![0x12, 0, b'D', payload.len() as u8];
    wire.extend(payload);
    wire
}

fn card(rows: Value, ops: Value) -> Value {
    json!({"form":"stream", "grammar":2, "nocrc":true,
        "canvas":{"w":64,"h":16,"bg":2,"ops":rows},
        "chunks":[{"type":"D","pass":0,"ops":ops}]})
}

fn received(wire: &[u8]) -> Value {
    let doc = decode(wire, Policy::Reject).unwrap().value;
    assert_eq!(doc["undecodable"], json!([]));
    doc
}

#[test]
fn wire_and_receive_vectors() {
    let vectors = vectors();
    for group in ["wire", "receive"] {
        for case in vectors[group].as_array().unwrap() {
            let name = &case["name"];
            let doc = received(&framed(&case["hex"]));
            assert_eq!(doc["chunks"][0]["ops"], case["ops"], "{name}");
            let warnings = if let Some(note) = case.get("notice") {
                json!([note])
            } else if let Some(code) = case["skipped"].get(0) {
                json!([format!(
                    "Skipped 1 unknown op(s) (0x{:02x}) from a newer core version.",
                    code.as_u64().unwrap()
                )])
            } else {
                json!([])
            };
            assert_eq!(doc["warnings"], warnings, "{name}");
            let canonical = framed(case.get("canonical_hex").unwrap_or(&case["hex"]));
            assert_eq!(encode_doc(&doc).unwrap(), canonical, "{name}");
        }
    }
}

#[test]
fn swatch_and_airtrim_vectors() {
    let vectors = vectors();
    let swatch = &vectors["old_reader"];
    let styled = bytes(&swatch["hex"]);
    let plain = bytes(&swatch["plain_hex"]);
    for wire in [&styled, &plain] {
        // The old-reader fixture spells MOVE and LINE separately.
        let options = EncoderOptions {
            fusion: false,
            ..Default::default()
        };
        assert_eq!(
            &encode_doc_with_options(&received(wire), options).unwrap(),
            wire
        );
    }
    let view = render_doc(&styled, 0.0, 0);
    assert!(view.notices.is_empty());
    // The new reader expands the sine. Both original wire fixtures still round-trip.
    assert_ne!(view.svg, render_doc(&plain, 0.0, 0).svg);
    let mut blank = received(&plain);
    blank["chunks"][0]["ops"] = json!([]);
    assert_ne!(
        view.svg,
        render_doc(&encode_doc(&blank).unwrap(), 0.0, 0).svg
    );

    let trim = &vectors["airtrim"];
    let wire = bytes(&trim["hex"]);
    let doc = received(&wire);
    assert_eq!(encode_doc(&doc).unwrap(), wire);
    let trimmed = bytes(&trim["trimmed_hex"]);
    assert_eq!(encode_for_air(&doc).unwrap(), trimmed);
    assert_eq!(encode_for_air(&received(&trimmed)).unwrap(), trimmed);
}

#[test]
fn zero_selection_is_omitted_before_fusion_and_palette_count() {
    let ops = json!([["FILL", 2], ["LSTYLE", 0], ["STROKE", 3]]);
    let plain = json!([["FILL", 2], ["STROKE", 3]]);
    assert_eq!(command_sizes_for_grammar(&ops, 2).unwrap(), [2, 0, 1]);
    assert_eq!(
        encode_doc(&card(ops.clone(), ops)).unwrap(),
        encode_doc(&card(plain.clone(), plain)).unwrap()
    );
    for op in [
        json!(["SSTYLE", 1, {}]),
        json!(["LSTYLE", 9]),
        json!(["LSTYLE", 0]),
    ] {
        assert!(command_sizes_for_grammar(&json!([op]), 1).is_err());
    }
}

#[test]
fn fallback_uses_only_stroke_width_and_base_dash() {
    let cases = [
        (json!([]), 150, json!([])),
        (json!([]), 200, json!([])),
        (json!([]), 16320, json!([])),
        (json!([]), 12, json!([6, 6])),
        (
            json!([["SSTYLE",1,{"kind":200,"dash":[3,2],"tones":[11,5],
            "markers":{"start_type":200,"end_type":201,"mflags":0},"valmap":[3,[[0,5]]]}]]),
            16320,
            json!([3, 2]),
        ),
    ];
    for (rows, kind, dash) in cases {
        let drawing = |op: Value| {
            json!([
                ["STROKE", 5],
                ["WIDTH", 6],
                op,
                ["MOVE", [2, 8]],
                ["LINE", [62, 8]]
            ])
        };
        let styled = encode_doc(&card(rows, drawing(json!(["LSTYLE", kind])))).unwrap();
        let plain = encode_doc(&card(json!([]), drawing(json!(["DASH", dash])))).unwrap();
        let view = render_doc(&styled, 0.0, 0);
        assert!(view.notices.is_empty());
        assert_eq!(view.svg, render_doc(&plain, 0.0, 0).svg, "{kind}");
    }
}

#[test]
fn nested_rows_share_stream_limit_and_airtrim_preserves_notices() {
    let rows: Vec<_> = (1..=62)
        .map(|row| json!(["SSTYLE",row,{"kind":9}]))
        .collect();
    let mut doc = card(json!(rows), json!([["SYMDEF", 1, [["SSTYLE", 63, {}]]]]));
    doc["chunks"]
        .as_array_mut()
        .unwrap()
        .push(json!({"type":"D","pass":0,"ops":[["SSTYLE",1,{}],["END"]]}));
    for wire in [encode_doc(&doc).unwrap(), encode_for_air(&doc).unwrap()] {
        let got = received(&wire);
        assert_eq!(
            got["warnings"],
            json!(["Line style row limit exceeded. Extra rows are ignored."])
        );
        assert_eq!(got["chunks"][1]["ops"], json!([["END"]]));
        assert_eq!(got["canvas"]["ops"], doc["canvas"]["ops"]);
    }
    let unused = json!(["SSTYLE",1,{"dash":vec![1;17]}]);
    let doc = card(json!([unused]), json!([["END"]]));
    assert_eq!(
        received(&encode_for_air(&doc).unwrap())["warnings"],
        json!(["Line style dash exceeds 16 entries. Row ignored."])
    );

    let doc = card(
        json!([["SSTYLE",1,{"kind":9}]]),
        json!([["REPEAT", 2, 3, 4, 0, [["SSTYLE", 2, {}], ["LSTYLE", 16320]]]]),
    );
    let got = received(&encode_for_air(&doc).unwrap());
    assert_eq!(got["canvas"]["ops"], doc["canvas"]["ops"]);
    assert_eq!(got["chunks"][0]["ops"][0][5], json!([["LSTYLE", 16320]]));
}

#[test]
fn invalid_fields_and_ambiguous_omissions_are_diagnosed() {
    for fields in [
        json!({"bit16":1}),
        json!({"params":{"bit16":1}}),
        json!({"markers":{"start_type":1,"end_type":1,"mflags":128}}),
        json!({"geometry":[8],"closed":[4,0]}),
    ] {
        assert!(encode_doc(&card(json!([["SSTYLE", 1, fields]]), json!([]))).is_err());
    }
}

#[test]
fn trim_keeps_unused_style_bytes_in_a_bound_template() {
    let mut doc = json!({"form":"stream","grammar":2,"nocrc":true,"chunks":[
        {"type":"T","tid":3,"w":64,"h":16,"bg":2,
         "ops":[["SSTYLE",1,{"kind":9}],["MOVE",[2,8]],["LINE",[62,8]]]}
    ]});
    let template = received(&encode_doc(&doc).unwrap());
    let binding = &template["chunks"][0]["tcrc"];
    doc["chunks"]
        .as_array_mut()
        .unwrap()
        .push(json!({"type":"F","tid":3,"tcrc":binding,"values":[]}));
    let wire = encode_doc(&doc).unwrap();
    assert_eq!(encode_for_air(&doc).unwrap(), wire);
    assert!(render_doc(&wire, 0.0, 0).notices.is_empty());
}

#[test]
fn native_template_rebinds_when_fusion_is_off() {
    let template = json!({"type":"T","tid":3,"w":64,"h":16,"bg":2,
        "ops":[["SSTYLE",1,{"kind":9}],["MOVE",[2,8]],["LINE",[62,8]]]});
    let fused = received(&encode_doc(&json!({"form":"stream","grammar":2,"nocrc":true,"chunks":[template.clone()]})).unwrap());
    let binding = fused["chunks"][0]["tcrc"].clone();
    let doc = json!({"form":"stream","grammar":2,"nocrc":true,"chunks":[
        template, {"type":"F","tid":3,"tcrc":binding,"values":[]}]});
    let options = EncoderOptions { fusion: false, ..EncoderOptions::default() };
    let got = received(&encode_doc_with_options(&doc, options).unwrap());
    let chunks = got["chunks"].as_array().unwrap();
    let t = chunks.iter().find(|c| c["type"] == "T").unwrap();
    let f = chunks.iter().find(|c| c["type"] == "F").unwrap();
    assert_ne!(f["tcrc"], binding);
    assert_eq!(f["tcrc"], t["tcrc"]);
}
