//! The native shipping core and Python file receiver read the very same PCM16 windows.
#![cfg(not(target_arch = "wasm32"))]
use flate2::read::GzDecoder;
use scribe_core::hf250::{receive_pcm16, Stage, MAX_SAMPLES};
use std::{fs, io::Read, path::Path};

#[test]
fn bounded_hf250_cascade_matches_shared_iq_vectors() {
    let dir =
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../../quill/modem/fixtures/hf250-cascade");
    let vectors: Vec<serde_json::Value> =
        serde_json::from_slice(&fs::read(dir.join("index.json")).unwrap()).unwrap();
    for v in vectors {
        let mut pcm = Vec::new();
        GzDecoder::new(fs::File::open(dir.join(v["file"].as_str().unwrap())).unwrap())
            .take((MAX_SAMPLES as u64) * 4 + 1)
            .read_to_end(&mut pcm)
            .unwrap();
        let wire = v["wire"].as_u64().unwrap() as usize;
        let out = receive_pcm16(&pcm, wire, [1, 1]);
        let stage = match v["stage"].as_str().unwrap() {
            "stock" => Stage::Stock,
            "marker" => Stage::Marker,
            "dd" => Stage::Tracking,
            "rejected" => Stage::Rejected,
            s => panic!("unexpected stage {s}"),
        };
        assert_eq!(out.stage, stage);
        assert_eq!(u64::from(out.attempts), v["attempts"].as_u64().unwrap());
        assert_eq!(out.onset.map(|n| n as u64), v["onset"].as_u64());
        let hex = out
            .bytes
            .map(|x| x.iter().map(|b| format!("{b:02x}")).collect::<String>());
        assert_eq!(hex.as_deref(), v["hex"].as_str());
        if wire == 124 && stage == Stage::Marker {
            assert!(receive_pcm16(&pcm, wire, [2, 3]).bytes.is_none())
        }
    }
}
#[test]
fn reject_invalid_capture_before_acquisition() {
    assert_eq!(receive_pcm16(&[0; 3], 15, [1, 1]).stage, Stage::Window);
    assert_eq!(
        receive_pcm16(&vec![0; 4 * (MAX_SAMPLES + 1)], 124, [1, 1]).attempts,
        0
    );
}
