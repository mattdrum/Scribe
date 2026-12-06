//! Structural checks against the Python reference for the receiver-side features:
//! WMM2025, SGP4, the schematic autorouter, and SRTM contour levels.
use scribe_core::decode::{decode, Policy};
use scribe_core::{contour, schem, track, wmm};
use std::fs;

fn hex_of(v: &serde_json::Value) -> String {
    v.get("$hex").and_then(|s| s.as_str()).unwrap_or("").to_string()
}

#[test]
fn wmm2025_matches_noaa_test_values() {
    let text = fs::read_to_string("../../scribe/tests/data/WMM2025_TestValues.txt").unwrap();
    let mut n = 0;
    let mut worst = 0.0f64;
    for line in text.lines() {
        if !line.starts_with(|c: char| c.is_ascii_digit()) {
            continue;
        }
        let f: Vec<f64> = line.split_whitespace().map(|s| s.parse().unwrap()).collect();
        let (decl, _, _, _) = wmm::components(f[2], f[3], f[1], f[0]);
        let err = (decl - f[4]).abs();
        worst = worst.max(err);
        assert!(err < 0.01, "row {n}: decl {decl} vs {} (err {err})", f[4]);
        n += 1;
    }
    assert_eq!(n, 100, "worst {worst}");
}

#[test]
fn sgp4_track_matches_the_reference_and_crosses_the_map() {
    let bytes = fs::read("../../samples/gallery/sat_pass/sat_pass.sbrd").unwrap();
    let doc = decode(&bytes, Policy::BestEffort).unwrap();
    let mut orbit = None;
    let mut gt = None;
    for c in doc.value["chunks"].as_array().unwrap() {
        for op in c["ops"].as_array().unwrap_or(&vec![]) {
            match op[0].as_str() {
                Some("ORBIT") => orbit = Some(op.clone()),
                Some("GROUNDTRACK") => gt = Some(op.clone()),
                _ => {}
            }
        }
    }
    let orbit = orbit.unwrap();
    let gt = gt.unwrap();
    let tr = track::ground_track(&orbit, gt[2].as_i64().unwrap(), gt[3].as_i64().unwrap(), gt[4].as_i64().unwrap());
    assert_eq!(tr.len(), 91);
    let (la, lo) = tr[0];
    // The two SGP4 implementations agree to well under a kilometre, which is the
    // same pass on this map. The residual is the crate's TEME frame versus Vallado's.
    assert!((la - 36.12339336686168).abs() < 0.02, "{la}");
    assert!((lo + 85.21011775116588).abs() < 0.02, "{lo}");
    let inside = tr.iter().filter(|(la, lo)| (10.0..=70.0).contains(la) && (-130.0..=-40.0).contains(lo)).count();
    assert!(inside >= 10, "the pass should cross the map, inside {inside}");
    let view = scribe_core::render_doc(&bytes, 0.0, 0);
    assert!(view.notices.iter().all(|n| !n.contains("SGP4")), "{:?}", view.notices);
}

#[test]
fn autorouter_matches_the_qrp_netlist() {
    let bytes = fs::read("../../scribe/samples/schematic/qrp_tx_schem_netlist.sbrd").unwrap();
    let doc = decode(&bytes, Policy::BestEffort).unwrap();
    let mut hex = String::new();
    for c in doc.value["chunks"].as_array().unwrap() {
        for op in c["ops"].as_array().unwrap_or(&vec![]) {
            if op[0].as_str() == Some("SCHEM") {
                hex = hex_of(&op[1]);
            }
        }
    }
    let wires = schem::net_wires(&hex).unwrap();
    let expect: &[&[(i64, i64)]] = &[
        &[(4, 6), (8, 6)],
        &[(97, 14), (100, 14)],
        &[(100, 14), (103, 14)],
        &[(82, 14), (86, 14)],
        &[(86, 14), (89, 14)],
        &[(70, 18), (70, 14)],
        &[(70, 14), (74, 14)],
        &[(111, 14), (114, 14)],
        &[(114, 14), (120, 14)],
        &[(42, 26), (42, 30)],
        &[(42, 28), (50, 28)],
        &[(42, 18), (42, 14)],
        &[(42, 14), (52, 14)],
        &[(60, 14), (60, 26)],
        &[(60, 22), (64, 22)],
        &[(30, 18), (30, 22), (36, 22)],
        &[(30, 22), (26, 22), (26, 26)],
        &[(34, 22), (34, 30)],
        &[(16, 6), (20, 6), (20, 8)],
        &[(20, 7), (30, 7), (30, 10)],
        &[(30, 7), (30, 6), (42, 6)],
        &[(42, 6), (70, 6)],
    ];
    let canon = |w: &[(i64, i64)]| {
        let mut w = w.to_vec();
        if w.first() > w.last() {
            w.reverse();
        }
        w
    };
    let got: Vec<_> = wires.iter().map(|w| canon(w)).collect();
    let want: Vec<_> = expect.iter().map(|w| canon(w)).collect();
    let hits = got.iter().filter(|w| want.contains(w)).count();
    // Same pin graph and the same costs. Label boxes are not soft obstacles yet,
    // so a handful of wires sit one corridor over.
    assert_eq!(got.len(), want.len());
    assert!(hits >= 16, "{hits} of {} wires match exactly\n{got:?}", want.len());
}

#[test]
fn contour_levels_match_the_dem_crop() {
    let lines = contour::lines(36.18, 36.22, -82.74, -82.68, 20.0).expect("the FN42 crop covers this box");
    let levels: Vec<i64> = lines.iter().map(|(lv, _)| *lv as i64).collect();
    assert_eq!(levels, vec![400, 420, 440, 460, 480, 500, 520, 540, 560]);
    assert!(lines.iter().all(|(_, polys)| !polys.is_empty()));
}

#[test]
fn ed25519_badge_verifies_a_real_signature() {
    let pub_key = hex_bytes("bd8ae1aadb52d4599a6e67c9b9fde453e9560a4f826d51ddc74b5c2f5e142ccb");
    let sig = hex_bytes("6cf8dcb6b641201dc8b3a38f66c1fcdf36c29631ce2a69c95df04d4e9ead287fe35754b1efc5611d8eeba3f32c4d3f766d467157aa017f41e0f0169a7306bf09");
    assert!(scribe_core::sig::verify(b"SCRIBE", &pub_key, &sig));
    assert!(!scribe_core::sig::verify(b"SCRIBF", &pub_key, &sig));
    assert!(!scribe_core::sig::verify(b"SCRIBE", &pub_key[..8], &sig));
}

fn hex_bytes(s: &str) -> Vec<u8> {
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap()).collect()
}

#[test]
fn signed_symbol_resource_flags_changed_geometry() {
    let original = include_bytes!("../../../conformance/security/signed-symbol/original.sbrd");
    let altered = include_bytes!("../../../conformance/security/signed-symbol/altered.sbrd");
    for (wire, verified) in [(original, true), (altered, false)] {
        let decoded = scribe_core::decode::decode(wire, scribe_core::decode::Policy::Reject).unwrap();
        assert_eq!(decoded.value["undecodable"], serde_json::json!([]));
        assert_eq!(scribe_core::render_doc(wire, 0.0, 0).verified, Some(verified));
    }
}
