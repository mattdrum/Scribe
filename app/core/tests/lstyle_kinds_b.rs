#[path = "support/lstyle_vectors.rs"]
mod vectors;
use scribe_core::lstyle::{
    geom::{add, dot, length, mul, sub, tolerance, PictureBudget, Pt, Spine},
    kinds_a::Options,
    kinds_b::geometry,
};
use serde_json::Value;

#[test]
fn remaining_builtins_match_python() {
    let v: Value =
        serde_json::from_str(include_str!("../../../spec/vectors/lstyle_kinds_b.json")).unwrap();
    let cases = v["groups"]
        .as_object()
        .unwrap()
        .values()
        .chain([&v["cases"]])
        .flat_map(|group| group.as_array().unwrap())
        .collect::<Vec<_>>();
    assert_eq!(cases.len(), 166);
    for case in &cases {
        if case["invariant"] == "width_independent" {
            let default = v["groups"]
                .as_object()
                .unwrap()
                .values()
                .flat_map(|g| g.as_array().unwrap())
                .find(|c| c["kind"] == case["kind"])
                .unwrap();
            assert_ne!(
                case["width"].as_u64().unwrap(),
                default["width"].as_u64().unwrap_or(3)
            );
            for hash in ["points_sha256", "rgba_sha256"] {
                assert_eq!(case[hash], default[hash]);
            }
        }
    }
    vectors::check(&cases);
}

#[test]
fn torn_backing_follows_the_curve_normal() {
    let v: Value =
        serde_json::from_str(include_str!("../../../spec/vectors/lstyle_kinds_b.json")).unwrap();
    let case = v["cases"]
        .as_array()
        .unwrap()
        .iter()
        .find(|c| c.get("inner_depth").is_some())
        .unwrap();
    let ops = &v["shapes"][case["shape"].as_str().unwrap()];
    let pt = |v: &Value| Pt(v[0].as_f64().unwrap(), v[1].as_f64().unwrap());
    let start = pt(&ops[0][1]);
    let controls = &ops[1][1];
    let sp = Spine::new(
        vec![[start, pt(&controls[0]), pt(&controls[1]), pt(&controls[2])]],
        false,
        start,
    );
    let pieces = geometry(
        113,
        sp.clone(),
        &case["fields"],
        Options {
            width: 1.5,
            ..Options::default()
        },
        &mut PictureBudget::default(),
    )
    .unwrap();
    let [band, edge, _fibres] = pieces.as_slice() else {
        panic!("expected band, edge and fibres")
    };
    assert!(band.filled && band.closed && band.points.starts_with(&edge.points));
    let backing = &band.points[edge.points.len()..];
    let depth = case["inner_depth"].as_f64().unwrap();
    for i in 0..=512 {
        let p = sp.point(sp.length() * f64::from(i) / 512., -depth);
        let distance = backing
            .array_windows()
            .map(|&[a, b]| {
                let d = sub(b, a);
                let t = (dot(sub(p, a), d) / dot(d, d).max(1e-24)).clamp(0., 1.);
                length(sub(p, add(a, mul(d, t))))
            })
            .fold(f64::INFINITY, f64::min);
        assert!(
            distance <= tolerance(1.),
            "backing deviates by {distance} at sample {i}"
        );
    }
}

#[test]
fn section_endpoints_that_differ_by_roundoff_are_merged() {
    use scribe_core::lstyle::kinds_a::{stroke_sections, Piece};
    let piece = |a: f64, b: f64, continues| Piece {
        points: vec![Pt(a, 0.), Pt(b, 0.)],
        start: a,
        end: b,
        width: 8.,
        continues,
        opacity: 1.,
        ..Piece::default()
    };
    let chain = [piece(0., 50., false), piece(50. - 1e-13, 100., true)];
    let polygons = stroke_sections(&chain, &[(8., 8.), (8., 8.)], 0., 0, 1.).unwrap();
    let least = polygons.iter().flatten().map(|p| p.1.abs()).fold(f64::MAX, f64::min);
    assert!(least > 3.99, "centreline collapse: {least}");
}

#[test]
fn closed_road_gradient_uses_the_travelled_origin_and_direction() {
    use scribe_core::{encode::encode_doc, render_doc};
    use serde_json::json;
    for (closed, axis) in [
        (json!([1]), [16., 16., 16., 21.]),
        (json!([4, 20]), [36., 16., 41., 16.]),
        (json!([5, 20]), [16., 36., 16., 41.]),
    ] {
        let doc = json!({"form":"file","version":2,"grammar":2,"caps":1,"libset":1,"libs":[],
            "chunks":[{"type":"H","w":128,"h":96,"bg":2,"ops":[],"cmode":0},
                      {"type":"D","pass":0,"cmode":0,"ops":[["STROKE",1],["WIDTH",3],
                      ["SSTYLE",1,{"kind":116,"closed":closed,"pathgrad":[[0,3],[255,5]]}],
                      ["LSTYLE",16320],["RECT",[16,16],96,64]]}]});
        let svg = render_doc(&encode_doc(&doc).unwrap(), 0., 0).svg;
        let gradient = svg
            .split("<linearGradient ")
            .nth(1)
            .unwrap()
            .split('>')
            .next()
            .unwrap();
        for (key, expected) in ["x1", "y1", "x2", "y2"].into_iter().zip(axis) {
            let (_, value) = gradient.split_once(&format!("{key}=\"")).unwrap();
            let actual = value.split('"').next().unwrap().parse::<f64>().unwrap();
            assert!((actual - expected).abs() < 1e-8, "{gradient}");
        }
    }
}
