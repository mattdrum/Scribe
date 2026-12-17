//! Exact Python vector gates. Rasterize the actual core SVG with Cairo,
//! the scan converter used to author the RGBA known answers.
use scribe_core::{
    lstyle::{
        geom::*,
        kinds_a::{geometry, Options},
    },
    render_doc,
};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    io::Write,
    process::{Command, Stdio},
};

fn vectors() -> Value {
    serde_json::from_str(include_str!("../../../spec/vectors/lstyle_kinds_a.json")).unwrap()
}
fn cases(v: &Value) -> impl Iterator<Item = &Value> {
    v["groups"]
        .as_object()
        .unwrap()
        .values()
        .chain([&v["cases"]])
        .flat_map(|g| g.as_array().unwrap())
}
fn point(v: &Value) -> Pt {
    Pt(v[0].as_f64().unwrap(), v[1].as_f64().unwrap())
}
fn spine(ops: &Value) -> Spine {
    let p = point(&ops[0][1]);
    let n = |i| ops[0].get(i).and_then(Value::as_f64).unwrap();
    match ops[0][0].as_str().unwrap() {
        "RECT" => rect(p.0, p.1, n(2usize), n(3), 0., 1.).unwrap(),
        "CIRCLE" => circle(p.0, p.1, n(2), 1.).unwrap(),
        _ if ops[1][0] == "POLYGON" => {
            let points = std::iter::once(p)
                .chain(ops[1][1].as_array().unwrap().iter().map(point))
                .collect::<Vec<_>>();
            Spine::polyline(&points, true)
        }
        _ => {
            let c = &ops[1][1];
            Spine::new(
                vec![[p, point(&c[0]), point(&c[1]), point(&c[2])]],
                false,
                p,
            )
        }
    }
}
#[test]
fn flattened_points_match_python() {
    let v = vectors();
    let mut failures = vec![];
    for c in cases(&v) {
        let sp = spine(&v["shapes"][c["shape"].as_str().unwrap()]);
        let options = Options {
            width: 1.5,
            seconds: c["seconds"].as_f64().unwrap_or(0.),
            ..Options::default()
        };
        let pieces = geometry(
            c["kind"].as_u64().unwrap(),
            sp,
            &c["fields"],
            options,
            &mut PictureBudget::default(),
        )
        .unwrap();
        let mut h = Sha256::new();
        for p in pieces {
            h.update(u32::try_from(p.points.len()).unwrap().to_le_bytes());
            for Pt(x, y) in p.points {
                for n in [x, y] {
                    h.update(((n * 1024.).round() as i64).to_le_bytes());
                }
            }
        }
        if format!("{:x}", h.finalize()) != c["points_sha256"] {
            failures.push(&c["name"]);
        }
    }
    assert!(failures.is_empty(), "point hashes differ for {failures:?}");
}
#[test]
fn rendered_cards_match_python_rgba() {
    let v = vectors();
    let mut svgs = vec![];
    let mut expected = vec![];
    for c in cases(&v) {
        let hex = c["card_hex"].as_str().unwrap();
        let bytes = (0..hex.len())
            .step_by(2)
            .map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap())
            .collect::<Vec<_>>();
        let view = render_doc(&bytes, c["seconds"].as_f64().unwrap_or(0.), 0);
        assert!(view.notices.is_empty(), "{}: {:?}", c["name"], view.notices);
        svgs.push(view.svg);
        expected.push((&c["name"], c["rgba_sha256"].as_str().unwrap()));
    }
    let python = std::env::var("SCRIBE_PYTHON").unwrap_or_else(|_| "python3".into());
    let mut child = Command::new(python)
        .arg(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/tests/support/lstyle_rgba.py"
        ))
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .expect("Python with CairoSVG and Pillow");
    child
        .stdin
        .take()
        .unwrap()
        .write_all(&serde_json::to_vec(&svgs).unwrap())
        .unwrap();
    let out = child.wait_with_output().unwrap();
    assert!(out.status.success());
    let hashes = String::from_utf8(out.stdout).unwrap();
    assert_eq!(hashes.lines().count(), expected.len());
    let failures: Vec<_> = expected
        .iter()
        .zip(hashes.lines())
        .filter(|((_, want), got)| want != got)
        .map(|((name, _), _)| name)
        .collect();
    assert!(failures.is_empty(), "RGBA hashes differ for {failures:?}");
}

#[test]
fn failed_style_leaves_room_for_the_fallback_and_next_shape() {
    let line = Spine::polyline(&[Pt(0., 0.), Pt(4., 0.)], false);
    let mut budget = PictureBudget {
        shapes: 99_999,
        ..Default::default()
    };
    let options = Options::default();
    // Both rails are generated before the picture shape limit is checked.
    assert!(geometry(6, line.clone(), &Value::Null, options, &mut budget).is_err());
    assert_eq!(budget.shapes, 99_999);
    assert_eq!(
        geometry(0, line, &Value::Null, options, &mut budget)
            .unwrap()
            .len(),
        1
    );
    assert_eq!(budget.shapes, 100_000);
}

#[test]
fn tones_realize_pattern_slots_not_used_as_fill() {
    let doc = serde_json::json!({"form":"stream","grammar":2,"nocrc":true,
        "canvas":{"w":64,"h":16,"bg":2,"ops":[
            ["PATTERN", 18, 4, 4, [["USE", 1, [0, 0], 16]]],
            ["SSTYLE", 1, {"kind": 4, "tones": [19, 3]}]]},
        "chunks":[{"type":"D","pass":0,"ops":[["LSTYLE",16320],["MOVE",[2,8]],["LINE",[62,8]]]}]});
    let wire = scribe_core::encode_doc(&doc).unwrap();
    let svg = render_doc(&wire, 0.0, 0).svg;
    let mut rest = svg.as_str();
    let mut used = 0;
    while let Some(i) = rest.find("url(#") {
        rest = &rest[i + 5..];
        let id = &rest[..rest.find(')').unwrap()];
        assert!(svg.contains(&format!("id=\"{id}\"")), "undefined paint {id}");
        used += 1;
    }
    assert!(used > 0, "tone pattern not referenced: {svg}");
}

#[test]
fn textpath_glyphs_ignore_the_selected_line_style() {
    let make = |style: bool| {
        let mut ops = vec![serde_json::json!(["TSIZE", 8]), serde_json::json!(["STROKE", 16]),
            serde_json::json!(["P_MOVE", [4, 20]]), serde_json::json!(["P_LINE", [60, 20]])];
        if style { ops.insert(2, serde_json::json!(["LSTYLE", 9])); }
        ops.push(serde_json::json!(["TEXTPATH", 0, 0, "abc"]));
        ops.push(serde_json::json!(["P_END", 0]));
        let doc = serde_json::json!({"form":"stream","grammar":2,"nocrc":true,
            "canvas":{"w":64,"h":32,"bg":2,"ops":[]},
            "chunks":[{"type":"D","pass":0,"ops":ops}]});
        render_doc(&scribe_core::encode_doc(&doc).unwrap(), 0.0, 0).svg
    };
    let (styled, plain) = (make(true), make(false));
    let glyphs = |svg: &str| svg.to_string();
    assert!(plain.contains("<path"), "no glyphs: {plain}");
    assert_eq!(glyphs(&styled), glyphs(&plain));
}

#[test]
fn paint_splits_keep_both_miters_at_a_corner() {
    let sp = Spine::polyline(&[Pt(0., 0.), Pt(128., 0.), Pt(128., 127.)], false);
    for fields in [
        serde_json::json!({"pathgrad": [[0,3],[128,4],[255,5]]}),
        serde_json::json!({"profile": [[0,8],[128,9],[255,8]]}),
    ] {
        let pieces = geometry(
            6,
            sp.clone(),
            &fields,
            Options::default(),
            &mut PictureBudget::default(),
        )
        .unwrap();
        for (index, join) in [(0, Pt(130.25, -2.25)), (1, Pt(125.75, 2.25))] {
            let before = pieces
                .iter()
                .find(|p| p.index == index && p.end == 128.)
                .unwrap();
            let after = pieces
                .iter()
                .find(|p| p.index == index && p.start == 128.)
                .unwrap();
            assert_eq!(before.points.last(), Some(&join));
            assert_eq!(after.points.first(), Some(&join));
        }
    }
}
