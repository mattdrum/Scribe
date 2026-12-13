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
fn palette_and_drawing_share_the_page_plan_and_pen() {
    let ops = json!([
        ["USE", 128, [4, 2], 1],
        ["USE", 128, [4, 2], 1],
        ["USE", 128, [4, 2], 1]
    ]);
    // Inline palette accepted by Slice 1. Its first base op expands to CLASS and USE on the wire.
    let doc = json!({"grammar":2,"form":"stream","nocrc":true,"canvas":{"w":8,"h":8,"bg":0,"npal":1},
        "chunks":[{"type":"D","pass":0,"ops":ops}]});
    let wire = encode_doc(&doc).unwrap();
    assert_eq!(
        wire,
        unhex("52000808000244115a28590008040159000000015900000001")
    );
    let got = decode(&wire, Policy::Reject).unwrap().value;
    assert_eq!(got["canvas"]["npal"], 2);
    assert_eq!(got["canvas"]["ops"], json!([ops[0]]));
    assert_eq!(got["chunks"][0]["ops"], json!([ops[1], ops[2]]));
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

fn round_trip(bytes: &[u8]) -> Result<bool, String> {
    let mut doc = decode(bytes, Policy::BestEffort)
        .map_err(|e| e.to_string())?
        .value;
    if doc["grammar"] == 2 {
        return Ok(false);
    }
    doc["grammar"] = json!(2);
    let chunks = doc["chunks"].as_array_mut().unwrap();
    if let Some(i) = chunks.iter().position(|c| c["type"] == "H") {
        let canvas = chunks.remove(i);
        if !canvas["ops"].as_array().unwrap().is_empty()
            && !chunks.iter().any(|c| c["type"] == "D" && c["pass"] == 0)
        {
            // A palette-only alpha canvas needs a pass-zero carrier in grammar 2.
            chunks.insert(i, json!({"type":"D","pass":0,"ops":[]}));
        }
        doc["canvas"] = canvas;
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
    Ok(true)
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
    let mut failures = Vec::new();
    let mut already_v02 = Vec::new();
    for file in &files {
        let path = file.strip_prefix(&root).unwrap().display();
        match round_trip(&fs::read(file).unwrap()) {
            Ok(true) => passed += 1,
            Ok(false) => already_v02.push(path.to_string()),
            Err(e) => failures.push(format!("{path}: {e}")),
        }
    }
    eprintln!(
        "{passed}/{} samples passed; already grammar 2: {already_v02:?}; {} failures",
        files.len(),
        failures.len()
    );
    assert!(passed > 0 && failures.is_empty(), "{}", failures.join("\n"));
}
