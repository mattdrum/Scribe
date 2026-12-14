//! Shared known answers from scribe/tests/test_linegeom.py.
use scribe_core::{geom::Seg, lstyle::geom::*};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::sync::LazyLock;

static KAT: LazyLock<Value> = LazyLock::new(|| {
    serde_json::from_str(include_str!("../../../spec/vectors/lstyle_engine.json")).unwrap()
});

macro_rules! read {
    ($value:expr, $ty:ty) => {
        serde_json::from_value::<$ty>($value.clone()).unwrap()
    };
}

fn rows(v: &Value) -> &[Value] {
    v.as_array().unwrap()
}
fn f(v: &Value) -> f64 {
    v.as_f64().unwrap()
}
fn point(v: &Value) -> Pt {
    let [x, y] = read!(v, [f64; 2]);
    Pt(x, y)
}
fn points(v: &Value) -> Vec<Pt> {
    rows(v).iter().map(point).collect()
}
fn q(x: f64) -> i64 {
    (1024.0 * x.abs() + 0.5).floor().copysign(x) as i64
}

fn spine(v: &Value) -> Spine {
    let cubics = read!(v["cubics"], Vec<[[f64; 2]; 4]>);
    Spine::new(
        cubics
            .into_iter()
            .map(|c| c.map(|[x, y]| Pt(x, y)))
            .collect(),
        false,
        Pt(0.0, 0.0),
    )
}
fn frame(sp: &Spine, s: f64) -> [i64; 4] {
    let (Pt(x, y), Pt(tx, ty)) = sp.at(s);
    [x, y, tx, ty].map(q)
}
fn check_frames(sp: &Spine, v: &Value, scale: f64) {
    for row in rows(&v["frames"]) {
        let [s, x, y, tx, ty] = read!(row, [f64; 5]);
        assert_eq!(
            frame(sp, s * scale).map(|n| n as f64),
            [x, y, tx, ty],
            "{} at {s}",
            v["name"]
        );
    }
}
fn options(v: &Value) -> PlacementOptions {
    PlacementOptions {
        phase: v["phase"].as_f64().unwrap_or_default(),
        mv: v["mv"].as_f64().unwrap_or_default(),
        centered: v["centered"].as_bool(),
        size: v["size"].as_f64().unwrap_or_default(),
        nofit: v["nofit"].as_bool().unwrap_or_default(),
        snap: v["snap"].as_bool().unwrap_or_default(),
    }
}

#[test]
fn trig() {
    for v in rows(&KAT["trig"]) {
        assert_eq!(sin_turn(f(&v["turn"])), f(&v["sin"]));
        assert_eq!(cos_turn(f(&v["turn"])), f(&v["cos"]));
    }
}

#[test]
fn xorshift_and_keyed_streams() {
    for v in rows(&KAT["xorshift32"]) {
        let mut state = read!(v["seed"], u32);
        for expected in read!(v["states"], Vec<u32>) {
            state = xorshift32(state);
            assert_eq!(state, expected);
        }
    }
    for v in rows(&KAT["streams"]) {
        let expected = read!(v["states"], Vec<u32>);
        let stream = unit_stream(
            read!(v["seed"], u32),
            read!(v["kind"], u32),
            read!(v["k"], i64),
        );
        assert_eq!(stream.take(expected.len()).collect::<Vec<_>>(), expected);
    }
}

#[test]
fn noise() {
    for v in rows(&KAT["value_noise"]) {
        assert_eq!(
            value_noise(
                read!(v["seed"], u32),
                read!(v["kind"], u32),
                f(&v["s"]),
                f(&v["wavelength"])
            ),
            f(&v["value"])
        );
    }
    let v = &KAT["linear_noise"];
    let expected: Vec<_> = read!(v["high_bytes"], Vec<u8>)
        .into_iter()
        .map(|b| (f64::from(b) - 127.5) / 127.5)
        .collect();
    let knots = noise_knots(read!(v["seed"], u32), expected.len()).unwrap();
    assert_eq!(knots, expected);
    let samples: Vec<_> = read!(v["s"], Vec<f64>)
        .into_iter()
        .map(|s| lattice_noise(&knots, s, f(&v["wavelength"])))
        .collect();
    assert_eq!(samples, read!(v["values"], Vec<f64>));
}

#[test]
fn spine_frames() {
    for v in rows(&KAT["spines"]) {
        let sp = spine(v);
        assert_eq!(q(sp.length()), q(f(&v["length"])));
        check_frames(&sp, v, 1.0);
    }
    let sp = spine(&KAT["spines"][0]);
    for i in 0..100 {
        let t = f64::from(i) / 100.0;
        let (Pt(x, y), Pt(tx, ty)) = sp.at(3.0 * t + t * t * t);
        assert!((x - (3.0 * t - t * t * t)).abs() < 1e-9);
        assert!((y - 3.0 * t * t).abs() < 1e-9);
        assert!((tx - (1.0 - t * t) / (1.0 + t * t)).abs() < 1e-9);
        assert!((ty - 2.0 * t / (1.0 + t * t)).abs() < 1e-9);
    }
}

#[test]
fn hermite_and_flatten() {
    let value = |t| {
        Pt(
            20.0 * t,
            192.0 * t * t * (1.0 - t) * (1.0 - t) * (2.0 * t - 1.0),
        )
    };
    let slope = |t| {
        Pt(
            20.0,
            192.0
                * (2.0 * t * (1.0 - t) * (1.0 - 2.0 * t) * (2.0 * t - 1.0)
                    + 2.0 * t * t * (1.0 - t) * (1.0 - t)),
        )
    };
    for v in rows(&KAT["flatten"]) {
        let zoom = f(&v["zoom"]);
        let breaks = read!(v["breaks"], Vec<f64>);
        let curves = fit_curve(value, slope, &breaks, zoom).unwrap();
        assert_eq!(curves.len(), read!(v["cubics"], usize));
        let pts = flatten(&curves, zoom, MAX_SAMPLES).unwrap();
        assert_eq!(pts.len(), read!(v["points"], usize));
        let mut hash = Sha256::new();
        for &Pt(x, y) in &pts {
            hash.update(q(x).to_le_bytes());
            hash.update(q(y).to_le_bytes());
        }
        assert_eq!(
            format!("{:x}", hash.finalize()),
            v["points_sha256"].as_str().unwrap()
        );
        assert!(pts.contains(&value(breaks[1])));
        let bound = f(&v["max_units"]).min(f(&v["max_px"]) / zoom);
        for &[Pt(x0, y0), Pt(x1, y1)] in pts.array_windows() {
            for i in 0..=64 {
                let frac = f64::from(i) / 64.0;
                let y = value((x0 + (x1 - x0) * frac) / 20.0).1;
                assert!((y - (y0 + (y1 - y0) * frac)).abs() <= bound);
            }
        }
    }
}

#[test]
fn placement_vectors() {
    for v in rows(&KAT["placements"]) {
        let sp = Spine::polyline(
            &points(&v["path"]),
            v["closed"].as_bool().unwrap_or_default(),
        );
        assert_eq!(
            placements(&sp, f(&v["period"]), options(v), None).unwrap(),
            read!(v["want"], Vec<(i64, f64)>),
            "{}",
            v["name"]
        );
    }
    let v = &KAT["curved_placement"];
    let sp = spine(&KAT["spines"][read!(v["spine"], usize)]);
    let units = placements(&sp, f(&v["period"]), options(v), None).unwrap();
    let expected = read!(v["units"], Vec<(i64, f64, i64, i64, i64, i64)>);
    assert_eq!(units.len(), expected.len());
    for ((k, s), (index, position, x, y, tx, ty)) in units.into_iter().zip(expected) {
        assert_eq!((k, s), (index, position));
        assert_eq!(frame(&sp, s), [x, y, tx, ty]);
    }
}

#[test]
fn ring_and_moving_lattices() {
    let v = &KAT["ring_cycles"];
    let (length, period) = (f(&v["length"]), f(&v["period"]));
    let fitted = fitted_period(length, period, true, false);
    assert_eq!(fitted, f(&v["fitted"]));
    assert_eq!(fitted_period(length, period, true, true), period);
    let spans = cycle_spans(length, fitted, f(&v["phase"]), f(&v["mv"])).unwrap();
    assert_eq!(spans, read!(v["spans"], Vec<CycleSpan>));
    let (first, last) = (spans.first().unwrap(), spans.last().unwrap());
    assert_eq!(first.2 - first.1, last.3 - last.1);

    let v = &KAT["moving_lattice"];
    let (length, period, phase) = (f(&v["length"]), f(&v["period"]), f(&v["phase"]));
    let sp = Spine::polyline(&[Pt(0.0, 0.0), Pt(length, 0.0)], false);
    let tones = read!(v["tones"], Vec<u8>);
    let mut seen = std::collections::HashMap::new();
    for frame in rows(&v["frames"]) {
        let mv = f(&frame["mv"]);
        let opts = PlacementOptions {
            phase,
            mv,
            ..Default::default()
        };
        let mut units = Vec::new();
        for (k, s) in placements(&sp, period, opts, None).unwrap() {
            let color = tone(&tones, k, 0, false).unwrap().unwrap();
            let seed = unit_stream(read!(v["seed"], u32), read!(v["kind"], u32), k)
                .next()
                .unwrap();
            assert_eq!(k as f64, ((s - mv) / period - phase).round_ties_even());
            let identity = (s - mv, color, seed);
            assert_eq!(*seen.entry(k).or_insert(identity), identity);
            units.push((k, s, color, seed));
        }
        assert_eq!(units, read!(frame["units"], Vec<(i64, f64, u8, u32)>));
        let cycles = cycle_spans(length, period, phase, mv).unwrap();
        assert_eq!(cycles, read!(frame["cycles"], Vec<CycleSpan>));
    }
}

#[test]
fn motion_and_frame_time() {
    for v in rows(&KAT["motion"]) {
        let m = motion(
            read!(v["speed"], Option<i32>).unwrap_or_default(),
            v["seconds"].as_f64().unwrap_or_default(),
            v["animate"].as_bool().unwrap_or_default(),
            v["period"].as_f64().unwrap_or(1.0),
            v["cycles"].as_bool().unwrap_or_default(),
            read!(v["ac"], Option<u32>).unwrap_or_default(),
            v["track"].as_f64(),
        )
        .unwrap();
        assert_eq!(
            (m.mv, m.direction, m.both_markers),
            read!(v["want"], (f64, i8, bool)),
            "{}",
            v["name"]
        );
    }
    let mut frames: Vec<_> = (0..1000)
        .map(|i| frame_time(f64::from(i) / 1000.0))
        .collect();
    frames.dedup();
    assert_eq!(
        frames,
        (0..30).map(|i| f64::from(i) / 30.0).collect::<Vec<_>>()
    );
}

fn outline(v: &Value) -> Spine {
    let a = &v["args"];
    match v["shape"].as_str().unwrap() {
        "rect" => rect(
            f(&a[0]),
            f(&a[1]),
            f(&a[2]),
            f(&a[3]),
            a[4].as_f64().unwrap_or_default(),
            1.0,
        )
        .unwrap(),
        "circle" => circle(f(&a[0]), f(&a[1]), f(&a[2]), 1.0).unwrap(),
        "ellipse" => ellipse(f(&a[0]), f(&a[1]), f(&a[2]), f(&a[3]), 1.0).unwrap(),
        "pie" => pie(f(&a[0]), f(&a[1]), f(&a[2]), f(&a[3]), f(&a[4]), 1.0).unwrap(),
        "polygon" => Spine::polyline(&points(a), true),
        "path" => {
            let segments: Vec<_> = rows(a)
                .iter()
                .map(|row| match row[0].as_str().unwrap() {
                    "M" => Seg::M(point(&row[1])),
                    "L" => Seg::L(point(&row[1])),
                    "Z" => Seg::Z,
                    "Q" => Seg::Q(point(&row[1]), point(&row[2])),
                    "C" => Seg::C(point(&row[1]), point(&row[2]), point(&row[3])),
                    op => panic!("unexpected segment {op}"),
                })
                .collect();
            let [sp]: [Spine; 1] = path_spines(&segments).try_into().unwrap();
            sp
        }
        shape => panic!("unexpected shape {shape}"),
    }
}
#[test]
fn closed_outlines() {
    for v in rows(&KAT["outlines"]) {
        let sp = outline(v).travel(v["reverse"].as_bool().unwrap(), f(&v["start"]));
        assert!(sp.closed());
        assert_eq!(sp.clockwise(), v["clockwise"].as_bool().unwrap());
        assert_eq!(q(sp.length()), read!(v["length1024"], i64));
        check_frames(&sp, v, sp.length());
        assert_eq!(sp.at(0.0), sp.at(sp.length()));
    }
}

#[test]
fn rails() {
    for v in rows(&KAT["rails"]) {
        let sp = Spine::polyline(&points(&v["points"]), v["closed"].as_bool().unwrap());
        let rail = offset_curve(&sp, Offset::Constant(f(&v["offset"])), 1.0, &[]).unwrap();
        let xy: Vec<_> = rail.points.iter().map(|&Pt(x, y)| [q(x), q(y)]).collect();
        assert_eq!(xy, read!(v["xy1024"], Vec<[i64; 2]>));
        for (s, allowed) in read!(v["rungs"], Vec<(f64, bool)>) {
            assert_eq!(rail.allows_rung(s), allowed);
        }
    }
}

#[test]
fn paint() {
    for v in rows(&KAT["tones"]) {
        let tones = read!(v["tones"], Vec<u8>);
        let actual: Vec<_> = read!(v["indices"], Vec<i64>)
            .into_iter()
            .map(|i| tone(&tones, i, read!(v["stroke"], u8), read!(v["gap"], bool)).unwrap())
            .collect();
        assert_eq!(actual, read!(v["want"], Vec<Option<u8>>));
    }
    let v = &KAT["pathgrad"];
    let sp = Spine::polyline(&points(&v["path"]), false);
    let stops = read!(v["stops"], Vec<(u8, Rgba)>);
    for (s, expected) in read!(v["samples"], Vec<(f64, Rgba)>) {
        assert_eq!(pathgrad(&stops, s, sp.length(), [0; 4]).unwrap(), expected);
    }
    for [packed, cap, join] in read!(KAT["capjoin"], Vec<[u8; 3]>) {
        assert_eq!(capjoin(packed), (cap, join));
    }
    for v in rows(&KAT["profile"]) {
        let stops = read!(v["stops"], Vec<(u8, f64)>);
        let actual: Vec<_> = read!(v["s"], Vec<f64>)
            .into_iter()
            .map(|s| width_profile(&stops, s, f(&v["length"]), f(&v["width"])).unwrap())
            .collect();
        assert_eq!(actual, read!(v["want"], Vec<f64>));
    }
    for v in rows(&KAT["glow"]) {
        let actual = glow(
            f(&v["width"]),
            read!(v["radius"], u8),
            read!(v["stroke"], Rgba),
            read!(v["paint"], Option<Rgba>),
        )
        .unwrap();
        assert_eq!(actual, read!(v["want"], Vec<(f64, Rgba)>));
        assert!(actual.len() <= 2);
    }
}

#[test]
fn compound_seams_and_sides() {
    let [ring, open]: [Spine; 2] = path_spines(&[
        Seg::M(Pt(0.0, 0.0)),
        Seg::L(Pt(0.0, 4.0)),
        Seg::L(Pt(3.0, 0.0)),
        Seg::Z,
        Seg::M(Pt(50.0, 3.0)),
        Seg::L(Pt(40.0, 3.0)),
    ])
    .try_into()
    .unwrap();
    assert_eq!(ring.at(0.0), (Pt(0.0, 0.0), Pt(1.0, 0.0)));
    assert_eq!(open.at(0.0), (Pt(50.0, 3.0), Pt(-1.0, 0.0)));
    assert!(!open.closed());
    assert_eq!(ring.side_signs(5, 0), [-1]);
    assert_eq!(ring.side_signs(2, 0), [-1, 1]);
    assert_eq!(ring.side_signs(3, -3), [1]);
    assert_eq!(ring.side_signs(6, 0), [1]);
    assert_eq!(ring.travel(true, 0.0).side_signs(5, 0), [1]);
}

#[test]
fn ribbons_and_profile_offsets() {
    let sp = Spine::polyline(&[Pt(0.0, 0.0), Pt(10.0, 0.0), Pt(10.0, 10.0)], false);
    let Pt(nx, ny) = sp.miter_normal(10.0);
    assert_eq!((q(nx), q(ny)), (-1024, 1024));
    let band = ribbon(&sp, Offset::Constant(-2.0), Offset::Constant(2.0), 1.0, &[]).unwrap();
    assert_eq!(
        band,
        [vec![
            Pt(0.0, -2.0),
            Pt(12.0, -2.0),
            Pt(12.0, 10.0),
            Pt(8.0, 10.0),
            Pt(8.0, 2.0),
            Pt(0.0, 2.0),
            Pt(0.0, -2.0)
        ]]
    );
    let sp = rect(1.0, 1.0, 8.0, 6.0, 0.0, 1.0).unwrap();
    let rings = ribbon(&sp, Offset::Constant(-1.0), Offset::Constant(1.0), 1.0, &[]).unwrap();
    assert_eq!(
        rings,
        [
            vec![
                Pt(0.0, 0.0),
                Pt(10.0, 0.0),
                Pt(10.0, 8.0),
                Pt(0.0, 8.0),
                Pt(0.0, 0.0)
            ],
            vec![
                Pt(2.0, 2.0),
                Pt(2.0, 6.0),
                Pt(8.0, 6.0),
                Pt(8.0, 2.0),
                Pt(2.0, 2.0)
            ]
        ]
    );
    let profile = |s| width_profile(&[(0, 2.0), (102, 8.0), (255, 2.0)], s, 10.0, 1.0).unwrap();
    let line = Spine::polyline(&[Pt(0.0, 0.0), Pt(10.0, 0.0)], false);
    let rail = offset_curve(&line, Offset::Profile(&profile), 1.0, &[4.0]).unwrap();
    let xy: Vec<_> = rail.points.iter().map(|&Pt(x, y)| (q(x), q(y))).collect();
    assert_eq!(xy, [(0, 1024), (4096, 4096), (10240, 1024)]);
    let sp = circle(1.0, 2.0, 8.0, 1.0).unwrap();
    assert!(offset_curve(&sp, Offset::Constant(12.0), 1.0, &[])
        .unwrap()
        .points
        .is_empty());
    for p in offset_curve(&sp, Offset::Constant(2.0), 8.0, &[])
        .unwrap()
        .points
    {
        assert!((length(sub(p, Pt(1.0, 2.0))) - 6.0).abs() <= 0.2 / 8.0);
    }
}

fn notice<T>(r: StyleResult<T>, expected: &str) {
    assert_eq!(
        r.err().expect("expected receiver limit").to_string(),
        format!("Line style {expected}.")
    );
}

#[test]
fn receiver_limits() {
    let sp = Spine::polyline(&[Pt(0.0, 0.0), Pt(1001.0, 0.0)], false);
    notice(
        placements(&sp, 1.0, Default::default(), None),
        "units per path exceeds 1000",
    );
    notice(
        cycle_spans(2000.1, 1.0, 0.0, 0.0),
        "cycles per path exceeds 2000",
    );
    notice(waveform_samples(2001.0, 1), "cycles per path exceeds 2000");
    notice(
        waveform_samples(1.0, 20001),
        "waveform samples exceeds 20000",
    );
    notice(noise_knots(7, 4097), "noise knots exceeds 4096");
    notice(tone(&[0; 9], 0, 0, false), "tone paints exceeds 8");
    notice(
        width_profile(&[(0, 0.0); 17], 1.0, 2.0, 3.0),
        "paint/profile stops exceeds 16",
    );
    notice(
        glow(2.0, 65, [0, 0, 0, 255], None),
        "glow radius exceeds 64",
    );
    notice(
        motion(-2048, 2.0, false, 1.0, false, 0, None),
        "absolute speed exceeds 2047",
    );
    notice(
        flatten(
            &[[Pt(0.0, 0.0), Pt(1.0, 2.0), Pt(3.0, 4.0), Pt(2.0, 2.0)]],
            1.0,
            2,
        ),
        "flattened vertices exceeds 2",
    );
    notice(
        offset_curve(
            &circle(0.0, 0.0, 100.0, 1.0).unwrap(),
            Offset::Constant(1.0),
            1000.0,
            &[],
        ),
        "rail samples exceeds 1000",
    );
    notice(
        PictureBudget::default().add_units(1, 257),
        "symbol unit body exceeds 256",
    );
    notice(
        PictureBudget {
            operations: 5000000,
            ..Default::default()
        }
        .add_units(1, 1),
        "expanded operations exceeds 5000000",
    );
    notice(
        PictureBudget {
            shapes: 100000,
            ..Default::default()
        }
        .add_units(1, 0),
        "shapes per picture exceeds 100000",
    );
}

#[test]
fn budget_recovery() {
    let mut budget = PictureBudget {
        units: 19999,
        ..Default::default()
    };
    let sp = Spine::polyline(&[Pt(0.0, 0.0), Pt(10.0, 0.0)], false);
    notice(
        placements(&sp, 10.0, Default::default(), Some(&mut budget)),
        "units per picture exceeds 20000",
    );
    assert_eq!((budget.units, budget.shapes), (19999, 0));
    assert_eq!(
        placements(&sp, 11.0, Default::default(), Some(&mut budget)).unwrap(),
        [(0, 0.0)]
    );
    budget.add_animation(64, 49999).unwrap();
    notice(budget.add_animation(1, 1), "animated styles exceeds 64");
    budget.add_animation(0, 1).unwrap();
    notice(
        budget.add_animation(0, 1),
        "animated vertices exceeds 50000",
    );
    assert_eq!(
        (budget.animated_styles, budget.animated_vertices),
        (64, 50000)
    );
    assert_eq!(waveform_samples(2000.0, 0).unwrap(), 16000);
    assert_eq!(waveform_samples(2000.0, 20000).unwrap(), 20000);
}
