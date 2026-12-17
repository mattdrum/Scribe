use scribe_core::encode::{command_sizes_for_grammar, encode_doc_with_options, EncoderOptions};
use scribe_core::{decode, encode_doc, DecErr, Policy};
use serde_json::{json, Value};
use std::{
    fs,
    path::{Path, PathBuf},
};

fn unhex(s: &str) -> Vec<u8> {
    assert_eq!(s.len() % 2, 0);
    s.as_bytes()
        .chunks_exact(2)
        .map(|p| u8::from_str_radix(std::str::from_utf8(p).unwrap(), 16).unwrap())
        .collect()
}

#[test]
fn encoder_vectors() {
    let vectors: Vec<Value> =
        serde_json::from_str(include_str!("../../../spec/vectors/v02-encoder.json")).unwrap();
    for v in vectors {
        let name = v["name"].as_str().unwrap();
        let bytes = unhex(v["hex"].as_str().unwrap());
        if v["ops"].is_null() {
            for policy in [Policy::BestEffort, Policy::Reject] {
                assert!(
                    matches!(decode(&bytes, policy), Err(DecErr::Reject(e))
                    if e == "unknown opcode 0x06 at 0 (reserved; stream invalid)"),
                    "{name}"
                );
            }
            continue;
        }
        let mut doc = v["ops"].clone();
        doc["grammar"] = json!(2);
        doc["nocrc"] = json!(true);
        doc["form"] = json!("stream");
        let out = encode_doc(&doc).unwrap_or_else(|e| panic!("{name}: {e}"));
        assert_eq!(out, bytes, "encode {name}");
        let got = decode(&bytes, Policy::Reject).unwrap().value;
        assert_eq!(got["warnings"], json!([]), "{name}");
        assert_eq!(got["undecodable"], json!([]), "{name}");
        for c in doc["chunks"].as_array_mut().unwrap() {
            c["cmode"] = json!(0);
        }
        assert_eq!(got["chunks"], doc["chunks"], "{name}");
        assert_eq!(got["canvas"], doc["canvas"], "{name}");
        assert_eq!(encode_doc(&got).unwrap(), bytes, "re-encode {name}");
    }
}

#[test]
fn options_apply_inside_bodies_and_sizes_include_shortcuts() {
    let symbol = json!(["USE", 128, [0, 0], 1]);
    let body = json!([["FONT", 2], ["TSIZE", 7], symbol, symbol, symbol]);
    let ops = json!([["SYMDEF", 1, body]]);
    let mut doc = json!({"grammar":2,"form":"stream","nocrc":true,"chunks":[{"type":"D","pass":0,"ops":ops}]});
    for fusion in [false, true] {
        for classes in [false, true] {
            let options = EncoderOptions { fusion, classes };
            let wire = encode_doc_with_options(&doc, options).unwrap();
            let mut expected = unhex(if fusion { "e30207" } else { "17021807" });
            if classes {
                expected.extend(unhex("5a28"));
            }
            expected.extend(
                unhex(if classes {
                    "5900000001"
                } else {
                    "598028000001"
                })
                .repeat(3),
            );
            assert_eq!(&wire[7..], expected);
            assert_eq!(
                decode(&wire, Policy::Reject).unwrap().value["chunks"][0]["ops"],
                ops
            );
            if classes && fusion {
                assert_eq!(
                    command_sizes_for_grammar(&ops, 2).unwrap(),
                    [wire.len() as u32 - 4]
                );
                assert_eq!(
                    command_sizes_for_grammar(&body, 2).unwrap(),
                    [2, 1, 7, 5, 5]
                );
            }
        }
    }
    doc["grammar"] = json!(1);
    assert_eq!(
        encode_doc_with_options(
            &doc,
            EncoderOptions {
                fusion: false,
                classes: false
            }
        )
        .unwrap(),
        encode_doc(&doc).unwrap()
    );
}

#[test]
fn palette_and_drawing_have_independent_page_plans_and_pens() {
    let symbol = json!(["USE", 128, [4, 2], 1]);
    let palette = json!([symbol, symbol, symbol]);
    let drawing = json!([symbol, symbol]);
    let doc = json!({"grammar":2,"form":"stream","nocrc":true,"canvas":{"w":8,"h":8,"bg":0,"ops":palette},
        "chunks":[{"type":"D","pass":0,"ops":drawing}]});
    let wire = encode_doc(&doc).unwrap();
    // Three uses pay for CLASS in the header. The two drawing uses tie on page zero.
    assert_eq!(wire, unhex("5200080800045a28590008040159000000015900000001440c598028080401598028000001"));
    let got = decode(&wire, Policy::Reject).unwrap().value;
    assert_eq!(got["canvas"]["npal"], 4);
    assert_eq!(got["canvas"]["ops"], palette);
    assert_eq!(got["chunks"][0]["ops"], drawing);
    assert_eq!(encode_doc(&got).unwrap(), wire);
}

#[test]
fn overflowing_page_arithmetic_discards_only_its_chunk() {
    for payload in [
        "5affffffffffffffffff015900000001",
        "5affffffffffffffff7f598001000001",
    ] {
        let payload = unhex(payload);
        let mut wire = vec![0x12, 0, b'D', payload.len() as u8];
        wire.extend(payload);
        wire.extend([b'D', 1, 1]);
        let got = decode(&wire, Policy::Reject).unwrap().value;
        assert_eq!(got["chunks"].as_array().unwrap().len(), 1);
        assert_eq!(got["chunks"][0]["ops"], json!([["END"]]));
        assert!(got["undecodable"][0][1]
            .as_str()
            .unwrap()
            .contains("arithmetic"));
    }
}

// Exercise the public codec against each entry of the published numbering plan.
#[allow(dead_code)]
#[path = "../src/v02_tables.rs"]
mod tables;

fn uleb(mut n: u64) -> Vec<u8> {
    let mut out = Vec::new();
    while n >= 128 {
        out.push((n & 127) as u8 | 128);
        n >>= 7;
    }
    out.push(n as u8);
    out
}

fn schem_stream(body: &[u8]) -> Vec<u8> {
    let mut payload = vec![0xc8];
    payload.extend(uleb(body.len() as u64));
    payload.extend(body);
    let mut stream = vec![0x12, 0, b'D'];
    stream.extend(uleb(payload.len() as u64));
    stream.extend(payload);
    stream
}

fn schem_doc(body: &[u8]) -> Value {
    let hex = scribe_core::read::hex_encode(body);
    json!({"form":"stream","grammar":2,"nocrc":true,
        "chunks":[{"type":"D","pass":0,"ops":[["SCHEM",{"$hex":hex}]]}]})
}

fn assert_schem_decodes(wire: &[u8], doc: &Value) {
    let got = decode(wire, Policy::Reject).unwrap().value;
    assert_eq!(got["undecodable"], json!([]));
    assert_eq!(got["warnings"], json!([]));
    assert_eq!(got["chunks"][0]["ops"], doc["chunks"][0]["ops"]);
}

#[test]
fn every_legacy_schem_type_has_the_expected_wire_spelling() {
    for (legacy, &wire) in tables::SCHEM_WIRE_OF_LEGACY.iter().enumerate() {
        let default = tables::SCHEM_HOT_DVK.get(usize::from(wire)).copied();
        let vk = default.unwrap_or(0);
        for mirror in [false, true] {
            let o = (vk << 3) | if mirror { 4 } else { 0 };
            let mut tail = Vec::new();
            if legacy == 85 {
                // Eight dictionary-coded pin names on the standard IC.
                tail.extend([1; 8]);
            }
            if vk & 1 != 0 {
                tail.push(15); // Numeric value.
            }
            if vk & 2 != 0 {
                tail.push(1); // Dictionary text.
            }
            let mut alpha = unhex("00000800141401");
            alpha.extend(uleb(legacy as u64));
            alpha.extend([o, 14, 15]);
            alpha.extend(&tail);
            let doc = schem_doc(&alpha);

            let mut long = uleb(wire.into());
            long.extend([o, 14, 15]);
            let mut v2 = unhex("00000810141401");
            if default.is_some() && !mirror {
                v2.extend([0x80 | wire as u8, 0x78]);
            } else {
                v2.push(31);
                v2.extend(&long);
            }
            v2.extend(&tail);
            let expected = schem_stream(&v2);
            assert_eq!(
                encode_doc(&doc).unwrap(),
                expected,
                "type {legacy}, mirror {mirror}"
            );
            assert_schem_decodes(&expected, &doc);

            // Even the hot types can be spelled long, with or without COMPACT.
            for compact in [false, true] {
                let mut body = vec![0, 0, 8, if compact { 16 } else { 0 }, 20, 20, 1];
                if compact {
                    body.push(31);
                }
                body.extend(&long);
                body.extend(&tail);
                assert_schem_decodes(&schem_stream(&body), &doc);
            }
        }
    }
}

#[test]
fn hot_parts_escape_for_each_disallowed_orientation_field_or_value_kind() {
    for (o, tail) in [(2, ""), (4, ""), (32, "18"), (128, "01"), (8, "0f")] {
        let mut alpha = unhex("0000080008080108");
        alpha.extend([o, 0, 0]);
        alpha.extend(unhex(tail));
        let mut body = unhex("000008100808011f00");
        body.extend([o, 0, 0]);
        body.extend(unhex(tail));
        let doc = schem_doc(&alpha);
        let bytes = schem_stream(&body);
        assert_eq!(encode_doc(&doc).unwrap(), bytes);
        assert_schem_decodes(&bytes, &doc);
    }
}

#[test]
fn noext_reconstructs_part_and_explicit_wire_extents() {
    // Rotated unknown part at (10,5) reaches x=11.5, and the wire reaches y=20.
    let wire = schem_stream(&unhex("06030831011f910101140a0105000028"));
    let alpha = unhex("060308800d1501910101140a0105000028");
    let doc = schem_doc(&alpha);
    assert_schem_decodes(&wire, &doc);
    assert_eq!(
        encode_doc(&doc).unwrap(),
        schem_stream(&unhex("060308110d15011f910101140a0105000028"))
    );
    assert_schem_decodes(
        &schem_stream(&unhex("0000082000")),
        &schem_doc(&unhex("00000800010100")),
    );
}

#[test]
fn noext_keeps_single_cells_on_large_grids() {
    let x = (1_u64 << 53) + 1;
    let mut body = unhex("000001210001040000"); // NOEXT, one horizontal wire from (0, 0)
    body.extend(uleb(x << 1));
    let mut alpha = unhex("00000180");
    alpha.extend(uleb(x + 1));
    alpha.extend(unhex("010001040000"));
    alpha.extend(uleb(x << 1));
    assert_schem_decodes(&schem_stream(&body), &schem_doc(&alpha));
}

#[test]
fn v2_preserves_unsigned_extents_through_rendering() {
    let mut alpha = unhex("00000800");
    let mut body = unhex("00000810");
    for bytes in [&mut alpha, &mut body] {
        bytes.extend(uleb(u64::MAX));
        bytes.extend(uleb(1 << 63));
        bytes.push(0);
    }
    let doc = schem_doc(&alpha);
    let wire = schem_stream(&body);
    assert_eq!(encode_doc(&doc).unwrap(), wire);
    assert_schem_decodes(&wire, &doc);
    assert!(
        scribe_core::schem::expand(doc["chunks"][0]["ops"][0][1]["$hex"].as_str().unwrap()).is_ok()
    );

    // Keep the existing alpha stream admission rule for the same logical bytes.
    let mut legacy = doc;
    legacy["grammar"] = json!(1);
    let got = decode(&encode_doc(&legacy).unwrap(), Policy::Reject)
        .unwrap()
        .value;
    assert!(got["undecodable"][0][1]
        .as_str()
        .unwrap()
        .contains("integer does not fit"));
}

#[test]
fn v2_canonicalizes_header_varints_and_preserves_part_tail_bytes() {
    // Overlong origin, step, extent, count and numeric value in an alpha body.
    let alpha = unhex("80008000880000880088008100000800008f00");
    let canonical = schem_doc(&unhex("00000800080801000800008f00"));
    let wire = schem_stream(&unhex("0000081008080182008f00"));
    assert_eq!(encode_doc(&schem_doc(&alpha)).unwrap(), wire);
    assert_schem_decodes(&wire, &canonical);
    let overlong_wire = schem_stream(&unhex("800080008800900088008800810082008f00"));
    assert_schem_decodes(&overlong_wire, &canonical);
}

#[test]
fn packed_rc_filter_preserves_rendering_inspection_and_spice() {
    let fixtures: Vec<Value> = serde_json::from_str(include_str!(
        "../../../conformance/app-completeness/spice.json"
    ))
    .unwrap();
    let rc = fixtures
        .iter()
        .find(|row| row["name"] == "rc-filter")
        .unwrap();
    let alpha = unhex(rc["hex"].as_str().unwrap());
    let mut doc = decode(&alpha, Policy::Reject).unwrap().value;
    let canvas = doc["chunks"].as_array_mut().unwrap().remove(0);
    assert_eq!(canvas["type"], "H");
    doc["canvas"] = canvas;
    doc["grammar"] = json!(2);
    let v2 = encode_doc(&doc).unwrap();
    let before = scribe_core::render_doc(&alpha, 0.0, 0);
    let after = scribe_core::render_doc(&v2, 0.0, 0);
    assert!(after.notices.is_empty(), "{:?}", after.notices);
    assert_eq!(after.svg, before.svg);
    assert!(before.spice.contains("R1 IN OUT"));
    assert_eq!(after.spice, before.spice);
    assert_eq!(after.components.len(), 3);
    assert_eq!(after.components.len(), before.components.len());
    for (a, b) in before.components.iter().zip(&after.components) {
        for field in [
            "reference",
            "kind",
            "value",
            "grid",
            "rotation",
            "bounds",
            "labels",
        ] {
            assert_eq!(a[field], b[field], "{field}");
        }
    }
}

#[test]
fn unknown_schem_symbols_keep_the_alpha_placeholder() {
    for wire in [
        145,
        tables::SCHEM_WIRE_ASSIGNED - 1,
        tables::SCHEM_WIRE_ASSIGNED,
        1023,
    ] {
        let mut body = unhex("000008100808011f");
        body.extend(uleb(wire.into()));
        body.extend([0, 4, 6]);
        let got = decode(&schem_stream(&body), Policy::Reject).unwrap().value;
        let hex = got["chunks"][0]["ops"][0][1]["$hex"].as_str().unwrap();
        let info = scribe_core::schem::inspect(hex).unwrap();
        assert_eq!(info["parts"][0]["reference"], "U1");
        assert_eq!(info["parts"][0]["grid"], json!([2, 3]));
        assert!(scribe_core::schem::expand(hex).unwrap().contains(&json!([
            "RECT",
            [-16, -12],
            32,
            24
        ])));
    }
}

#[test]
fn reserved_schem_escape_heads_are_invalid() {
    for high in 1..8 {
        let mut body = unhex("00000810080801");
        body.extend([(high << 5) | 31, 0, 0, 0, 0]);
        let mut wire = schem_stream(&body);
        wire.extend([b'D', 1, 1]);
        let got = decode(&wire, Policy::Reject).unwrap().value;
        assert!(got["undecodable"][0][1]
            .as_str()
            .unwrap()
            .contains("reserved SCHEM ESC"));
        assert_eq!(got["chunks"][0]["ops"], json!([["END"]]));
    }
}

fn walk(dir: &Path, files: &mut Vec<PathBuf>) {
    for entry in fs::read_dir(dir).unwrap() {
        let path = entry.unwrap().path();
        if path.is_dir() {
            walk(&path, files);
        } else if path.extension().is_some_and(|e| e == "sbrd") {
            files.push(path);
        }
    }
}

fn count_schem(value: &Value) -> usize {
    match value {
        Value::Array(a) if a.first().is_some_and(|name| name == "SCHEM") => 1,
        Value::Array(a) => a.iter().map(count_schem).sum(),
        Value::Object(o) => o.values().map(count_schem).sum(),
        _ => 0,
    }
}

fn round_trip(bytes: &[u8]) -> Result<Option<usize>, String> {
    let mut doc = decode(bytes, Policy::BestEffort)
        .map_err(|e| e.to_string())?
        .value;
    if doc["grammar"] == 2 {
        return Ok(None);
    }
    doc["grammar"] = json!(2);
    let chunks = doc["chunks"].as_array_mut().unwrap();
    if let Some(i) = chunks.iter().position(|c| c["type"] == "H") {
        doc["canvas"] = chunks.remove(i);
    }
    let wire = encode_doc(&doc)?;
    let got = decode(&wire, Policy::BestEffort)
        .map_err(|e| e.to_string())?
        .value;
    if got["grammar"] != 2 || got["undecodable"] != json!([]) {
        return Err(format!(
            "grammar {} undecodable {}",
            got["grammar"], got["undecodable"]
        ));
    }
    for field in ["w", "h", "bg", "ops"] {
        if got["canvas"][field] != doc["canvas"][field] {
            return Err(format!("canvas {field} differs"));
        }
    }
    let before = doc["chunks"].as_array().unwrap();
    let after = got["chunks"].as_array().unwrap();
    if before.len() != after.len() {
        return Err(format!("{} chunks became {}", before.len(), after.len()));
    }
    for (i, (a, b)) in before.iter().zip(after).enumerate() {
        for key in ["type", "pass", "ops"] {
            if a[key] != b[key] {
                return Err(format!("chunk {i} {} {key} differs", a["type"]));
            }
        }
    }
    Ok(Some(
        count_schem(&doc["chunks"]) + count_schem(&doc["canvas"]),
    ))
}

/// A grammar-2 sample: encode it again and decode; canvas and chunk ops must survive.
fn round_trip_v02(bytes: &[u8]) -> Result<usize, String> {
    let doc = decode(bytes, Policy::BestEffort)
        .map_err(|e| e.to_string())?
        .value;
    let wire = encode_doc(&doc)?;
    let got = decode(&wire, Policy::BestEffort)
        .map_err(|e| e.to_string())?
        .value;
    if got["grammar"] != 2 || got["undecodable"] != json!([]) {
        return Err(format!(
            "grammar {} undecodable {}",
            got["grammar"], got["undecodable"]
        ));
    }
    if doc["canvas"].is_object() {
        for field in ["w", "h", "bg", "ops"] {
            if got["canvas"][field] != doc["canvas"][field] {
                return Err(format!("canvas {field} differs"));
            }
        }
    }
    let before = doc["chunks"].as_array().unwrap();
    let after = got["chunks"].as_array().unwrap();
    if before.len() != after.len() {
        return Err(format!("{} chunks became {}", before.len(), after.len()));
    }
    for (i, (a, b)) in before.iter().zip(after).enumerate() {
        for key in ["type", "pass", "ops"] {
            if a[key] != b[key] {
                return Err(format!("chunk {i} {} {key} differs", a["type"]));
            }
        }
    }
    Ok(count_schem(&doc["chunks"]) + count_schem(&doc["canvas"]))
}

#[test]
fn every_convertible_sample_round_trips() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut files = Vec::new();
    for dir in ["samples", "scribe/samples"] {
        walk(&root.join(dir), &mut files);
    }
    files.sort();
    let mut passed = 0;
    let mut schem_cards = 0;
    let mut schem_ops = 0;
    let mut failures = Vec::new();
    let mut already_v02 = Vec::new();
    for file in &files {
        let path = file.strip_prefix(&root).unwrap().display();
        match round_trip(&fs::read(file).unwrap()) {
            Ok(Some(n)) => {
                passed += 1;
                schem_cards += usize::from(n > 0);
                schem_ops += n;
            }
            Ok(None) => {
                // Slice 5 converted every sample to grammar 2: check the 0.2 round trip instead.
                match round_trip_v02(&fs::read(file).unwrap()) {
                    Ok(n) => {
                        passed += 1;
                        schem_cards += usize::from(n > 0);
                        schem_ops += n;
                    }
                    Err(e) => failures.push(format!("{path}: {e}")),
                }
                already_v02.push(path.to_string());
            }
            Err(e) => failures.push(format!("{path}: {e}")),
        }
    }
    eprintln!(
        "{passed}/{} samples passed, including {schem_ops} SCHEM ops on {schem_cards} cards; already grammar 2: {already_v02:?}; {} failures",
        files.len(),
        failures.len()
    );
    assert!(
        schem_cards > 0 && failures.is_empty(),
        "{}",
        failures.join("\n")
    );
}
