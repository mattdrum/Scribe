use super::*;
use serde_json::json;
use sha2::{Digest, Sha256};

fn vectors() -> Value {
    serde_json::from_str(include_str!("../../../../spec/vectors/textures.json")).unwrap()
}

#[test]
fn integer_known_answers() {
    let v = vectors();
    for kat in v["hash_kat"].as_array().unwrap() {
        let arg = |i: usize| kat["args"][i].as_i64().unwrap();
        let word = u32::try_from(arg(0) & 0xffff_ffff).unwrap();
        assert_eq!(json!(field::lowbias(word)), kat["lowbias32"]);
        assert_eq!(json!(field::hash(arg(0), arg(1), arg(2), arg(3))), kat["H"]);
    }
    assert_eq!(field::SIN.len(), 1024);
    let mut digest = Sha256::new();
    for entry in field::SIN.iter() {
        digest.update(entry.to_le_bytes());
    }
    assert_eq!(
        format!("{:x}", digest.finalize()),
        v["sin1024_i32le_sha256"]
    );
    let rot = &v["rotation_q16"];
    for case in rot["angles"].as_array().unwrap() {
        for (p, want) in rot["points"]
            .as_array()
            .unwrap()
            .iter()
            .zip(case["xy"].as_array().unwrap())
        {
            assert_eq!(
                json!(field::rotate(
                    p[0].as_i64().unwrap(),
                    p[1].as_i64().unwrap(),
                    case["angle"].as_i64().unwrap()
                )),
                *want
            );
        }
    }
    let t = &v["tiling_kat"];
    for case in t["cases"].as_array().unwrap() {
        let r = row(case["id"].as_u64().unwrap(), &Value::Null).unwrap();
        let bits: String = t["points_q16"]
            .as_array()
            .unwrap()
            .iter()
            .map(|p| {
                if field::tiling(
                    p[0].as_i64().unwrap(),
                    p[1].as_i64().unwrap(),
                    r["layers"][0]["P"]["kind"].as_str().unwrap(),
                    t["lw_q16"].as_i64().unwrap(),
                ) {
                    '1'
                } else {
                    '0'
                }
            })
            .collect();
        assert_eq!(bits, case["covered"]);
    }
}

#[test]
fn every_python_rgba_swatch() {
    let v = vectors();
    let presets = v["presets"].as_array().unwrap();
    assert_eq!(presets.len(), 127);
    for (i, case) in presets.iter().enumerate() {
        assert_eq!(case["id"], i + 1);
    }
    for case in presets
        .iter()
        .chain([&v["seeded_stipple"], &v["tiling_kat"]["swatch"]])
    {
        let id = case["id"].as_u64().unwrap();
        let tex = Texture::new(row(id, case).unwrap(), case, &[], 0);
        let origin =
            |i: usize| i32::try_from(case["pixel_origin"][i].as_i64().unwrap_or(0)).unwrap();
        let mut digest = Sha256::new();
        for y in 0..16 {
            for x in 0..16 {
                digest.update(tex.pixel(x + origin(0), y + origin(1)).0);
            }
        }
        assert_eq!(
            format!("{:x}", digest.finalize()),
            case["sha256"],
            "preset {id}"
        );
    }
}

#[test]
fn grammar_two_wire_frames() {
    use crate::decode::{decode, read_ops, Policy, SkippedOps};
    use crate::encode::{encode_doc, parse_hex};
    use crate::read::R;

    for case in vectors()["wire"].as_array().unwrap() {
        let op = &case["op"];
        let frame = parse_hex(case["hex"].as_str().unwrap()).unwrap();
        let doc = json!({"grammar":2,"form":"stream","nocrc":true,
            "canvas":{"w":16,"h":16,"bg":0,"ops":[op]},
            "chunks":[{"type":"D","pass":0,"cmode":0,"ops":[["STROKE",0],["FILL",op[1].as_u64().unwrap()+1],["RECT",[0,0],16,16]]}]});
        let bytes = encode_doc(&doc).unwrap();
        assert!(bytes.windows(frame.len()).any(|w| w == frame));
        let got = decode(&bytes, Policy::Reject).unwrap().value;
        assert_eq!(got["canvas"]["ops"], json!([op]));
        assert_eq!(encode_doc(&got).unwrap(), bytes);
        assert!(crate::render_doc(&bytes, 0.0, 0)
            .svg
            .contains("data:image/png"));
    }

    let _scope = crate::fuel::Scope::enter();
    let read = |bytes: &[u8], version| {
        read_ops(
            &mut R::new(bytes),
            bytes.len(),
            version,
            &mut SkippedOps::default(),
            &mut 0,
            None,
        )
    };
    let extended = parse_hex("26061001810207ab01").unwrap();
    assert_eq!(
        read(&extended, 2).unwrap(),
        json!([["TEXTURE",16,1,{"seed":7}],["END"]])
            .as_array()
            .unwrap()
            .clone()
    );
    assert!(read(&extended, 1).is_err());
    for bad in [
        "26041001100001",
        "26041001100401",
        "2605100120030101",
        "26041001048001",
    ] {
        assert_eq!(
            read(&parse_hex(bad).unwrap(), 2).unwrap(),
            vec![json!(["END"])]
        );
    }
}

#[test]
fn extreme_motion_and_scale_stay_integer() {
    for id in 1..=127 {
        let opts =
            json!({"motion":i64::MIN,"angle":i64::MAX,"seed":u64::MAX,"scale":3,"amount":255});
        let row = row(id, &opts).unwrap();
        let tex = Texture::new(row, &opts, &[], i64::MIN);
        tex.pixel(i32::MAX, i32::MAX);
        let opts = json!({"motion":i64::MAX,"scale":u64::MAX,"amount":0});
        Texture::new(row, &opts, &[], i64::MAX).pixel(i32::MAX, i32::MAX);
    }
}
