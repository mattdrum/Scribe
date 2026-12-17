use sha2::{Digest, Sha256};
#[path = "support/lstyle_vectors.rs"]
mod vectors;
use scribe_core::{decode, lstyle::recipe::Library, render_doc, view::render_with_recipe_library};
use serde_json::{json, Value};
use std::rc::Rc;

#[test]
fn library_17_matches_python() {
    let v: Value =
        serde_json::from_str(include_str!("../../../spec/vectors/lstyle_recipes.json")).unwrap();
    let cases: Vec<_> = v["groups"]
        .as_object()
        .unwrap()
        .values()
        .flat_map(|g| g.as_array().unwrap())
        .chain(v["cases"].as_array().unwrap())
        .collect();
    assert_eq!(cases.len(), 73);
    let mut svgs = vec![];
    let mut points = vec![];
    for &case in &cases {
        let bytes = vectors::bytes(case);
        let mut doc = decode::decode(&bytes, decode::Policy::Reject)
            .unwrap()
            .value;
        assert!(doc["warnings"].as_array().is_none_or(Vec::is_empty));
        let ops = doc["canvas"]["ops"].as_array_mut().unwrap();
        assert_eq!(
            ops.pop().unwrap(),
            json!(["REQLIB",17,1,{"$hex":v["library_hash"]}])
        );
        assert_eq!(
            scribe_core::encode_doc(&doc).unwrap(),
            bytes,
            "{}",
            case["name"]
        );
        let seconds = case["seconds"].as_f64().unwrap_or(0.);
        let view = if let Some(problem) = case["library_entry"].as_str() {
            let mut entry: Value = serde_json::from_str(include_str!(
                "../../../spec/line-styles/recipes/128-Christmas-lights.json"
            ))
            .unwrap();
            let entries = match problem {
                "missing" => json!([]),
                "too_new" => {
                    entry["v"] = json!(2);
                    json!([entry])
                }
                "unparseable" => {
                    entry["let"] = json!({"bad":"("});
                    json!([entry])
                }
                _ => panic!("unexpected fixture"),
            };
            let lib = Library::from_bytes(&serde_json::to_vec(&entries).unwrap());
            render_with_recipe_library(
                &bytes,
                &[],
                seconds,
                0,
                Default::default(),
                Default::default(),
                Some(Rc::new(lib)),
            )
        } else {
            render_doc(&bytes, seconds, 0)
        };
        assert_eq!(
            json!(view.notices),
            case.get("notices").cloned().unwrap_or(json!([])),
            "{}",
            case["name"]
        );
        let svg = vectors::artwork(&view.svg);
        if contours_hash(&svg) != case["points_sha256"] {
            points.push(&case["name"]);
        }
        svgs.push(svg);
    }
    let pixels = vectors::pixel_mismatches(&cases, svgs);
    assert!(
        points.is_empty() && pixels.is_empty(),
        "point mismatches {points:?}\nRGBA mismatches {pixels:?}"
    );
}

fn contours_hash(svg: &str) -> String {
    use scribe_core::lstyle::geom::{flatten, Pt, MAX_SAMPLES};
    let mut h = Sha256::new();
    let mut flush = |points: &mut Vec<Pt>| {
        if points.is_empty() {
            return;
        }
        h.update(u32::try_from(points.len()).unwrap().to_le_bytes());
        for Pt(x, y) in points.drain(..) {
            for n in [x, y] {
                h.update(((n * 1024.).round() as i64).to_le_bytes());
            }
        }
    };
    for path in svg.split("<path d=\"").skip(2) {
        let mut d = path.split('"').next().unwrap();
        let mut points = vec![];
        while let Some(op) = d.chars().next() {
            d = &d[1..];
            let i = d.find(['M', 'L', 'C', 'Z']).unwrap_or(d.len());
            let (args, tail) = d.split_at(i);
            d = tail;
            let v = args
                .split_whitespace()
                .map(|v| v.parse::<f64>().unwrap())
                .collect::<Vec<_>>();
            match (op, &v[..]) {
                ('M', [x, y]) => {
                    flush(&mut points);
                    points.push(Pt(*x, *y));
                }
                ('L', [x, y]) => points.push(Pt(*x, *y)),
                ('C', [a, b, c, e, x, y]) => {
                    let start = *points.last().unwrap();
                    let pts = flatten(
                        &[[start, Pt(*a, *b), Pt(*c, *e), Pt(*x, *y)]],
                        1.,
                        MAX_SAMPLES,
                    )
                    .unwrap();
                    points.extend(pts.into_iter().skip(1));
                }
                ('Z', []) => flush(&mut points),
                _ => panic!("malformed SVG contour"),
            }
        }
        flush(&mut points);
    }
    format!("{:x}", h.finalize())
}

#[test]
fn entry_failure_discards_all_subpaths_and_preserves_the_sender_pin() {
    let mut doc = json!({"grammar":2, "form":"stream", "nocrc":true,
        "canvas":{"w":64,"h":32,"bg":2,"ops":[["REQLIB",17,2,{"$hex":"01234567"}]]},
        "chunks":[{"type":"D","pass":0,"ops":[["WIDTH",7],["STROKE",5],["LSTYLE",128],
        ["MOVE",[2,8]],["P_LINE",[42,8]],["P_MOVE",[2,24]],["P_LINE",[26,24]],["P_END",2]]}]});
    let bytes = scribe_core::encode_doc(&doc).unwrap();
    let decoded = decode(&bytes, decode::Policy::Reject).unwrap().value;
    assert_eq!(decoded["canvas"]["ops"], doc["canvas"]["ops"]);
    let healthy = render_doc(&bytes, 0., 0);
    assert_eq!(
        healthy.notices,
        ["Library mismatch: line-art v2 required, v1 installed. Upgrade recommended."]
    );
    // The first subpath expands successfully. Evaluation fails only on the second.
    let local = Library::from_bytes(
        br##"[{"kind":128,"v":1,"name":"partial","tier":"recipe","controls":{},
        "carrier":[{"type":"stroke","d":0,"stroke":"#ff0000","w":"1/(round(L)-24)"}]}]"##,
    );
    let fallback = render_with_recipe_library(
        &bytes,
        &[],
        0.,
        0,
        Default::default(),
        Default::default(),
        Some(Rc::new(local)),
    );
    assert_eq!(fallback.notices,[healthy.notices[0].as_str(),"Library mismatch: line-art v1 required, v1 installed. Upgrade recommended. Recipe 128 unavailable. Using plain stroke."]);
    doc["chunks"][0]["ops"][2] = json!(["LSTYLE", 0]);
    doc["canvas"]["ops"] = json!([]);
    let plain = render_doc(&scribe_core::encode_doc(&doc).unwrap(), 0., 0);
    assert_eq!(vectors::artwork(&fallback.svg), plain.svg);
    assert_ne!(vectors::artwork(&healthy.svg), plain.svg);
}
