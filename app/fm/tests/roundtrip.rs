use scribe_fm::*;

fn pcm_f64(pcm: &[i16]) -> Vec<f64> {
    pcm.iter().map(|s| *s as f64 / 32768.0).collect()
}
fn f64_pcm(x: &[f64]) -> Vec<i16> {
    x.iter().map(|s| (s * 32767.0).round().clamp(-32768.0, 32767.0) as i16).collect()
}

fn try_doc(pcm: &[i16]) -> Option<Vec<u8>> {
    let frames = decode_all(pcm).ok()?;
    let mut asm = Assembler::new();
    for fr in frames {
        if let Ok(Some(msg)) = asm.push(&fr.call, fr.mode, &fr.payload) {
            return Some(msg.document);
        }
    }
    None
}

fn bulletin(doc: &[u8]) -> (Bulletin, Vec<i16>) {
    let b = build_bulletin(doc, "K4XYZ/P", MODE_85, 0, 7).unwrap();
    let pcm = encode_frames(&b.frames, &b.base_call, 2).unwrap();
    (b, pcm)
}

#[test]
fn clean_binary_round_trip_and_symbol_count() {
    let mut doc = vec![0u8, 0x00, 0xff, 0x10];
    doc.extend(std::iter::repeat(0u8).take(30));
    doc.extend(b"SCRIBE\x00FM");
    let (b, pcm) = bulletin(&doc);
    let symbols = pcm.len() / SYMBOL_SAMPLES;
    assert_eq!(symbols, 2 + 7 * b.frames.len(), "pcm {} samples", pcm.len());
    assert_eq!(try_doc(&pcm).unwrap(), on_air_document(&doc));
}

#[test]
fn leading_zero_survives() {
    let doc = vec![0u8; 90];
    let (_, pcm) = bulletin(&doc);
    assert_eq!(try_doc(&pcm).unwrap(), doc);
}

#[test]
fn station_card_and_qsl_through_the_channel() {
    let station = std::fs::read(root("samples/gallery/station_card/station_card.sbrd")).unwrap();
    let qsl = std::fs::read(root("samples/starter/templates/classic-l/classic-l.ref.sbrd")).unwrap();
    let cases = [("station_card", station, 7usize, 9.18f64), ("qsl_by_ref", qsl, 4, 5.40)];
    println!("loopback mode 16, lead 0.36 s, parity 0");
    for (name, doc, frames, seconds) in cases {
        let air = estimate(doc.len(), MODE_85, 0, 0.36).unwrap();
        assert_eq!(air.frames, frames, "{name} file-form frame count");
        assert!((air.seconds - seconds).abs() < 0.02, "{name} {}", air.seconds);
        let on_air = application_len(&doc, "/P");
        let sent = estimate(on_air, MODE_85, 0, 0.36).unwrap();
        println!("  {name} file {} B, on air {on_air} B, {:.2} s, {} frames", doc.len(), sent.seconds, sent.frames);
        let (_, pcm) = bulletin(&doc);
        assert_eq!(try_doc(&pcm).as_deref(), Some(on_air_document(&doc)), "{name} clean");
        for (acoustic, snr) in [(false, 20.0), (false, 12.0), (false, 6.0), (true, 30.0), (true, 20.0), (true, 12.0)] {
            let y = fm_channel(
                &pcm_f64(&pcm),
                &ChannelCfg {
                    snr_db: snr,
                    acoustic,
                    ppm: 40.0,
                    cfo_hz: 1.5,
                    seed: 1000 + (snr as u64) * 17 + u64::from(acoustic),
                    drr_db: if acoustic { 20.0 } else { 10.0 },
                    ..ChannelCfg::default()
                },
            );
            let ok = try_doc(&f64_pcm(&y)).as_deref() == Some(on_air_document(&doc));
            println!(
                "  {name:12} {:8} {snr:4.0} dB  {}",
                if acoustic { "acoustic" } else { "cable" },
                if ok { "ok" } else { "FAIL" }
            );
            if (snr >= 20.0 && !acoustic) || (snr >= 30.0 && acoustic) {
                assert!(ok, "{name} should pass at {snr} dB acoustic={acoustic}");
            }
        }
    }
}

fn root(rel: &str) -> std::path::PathBuf {
    std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").join(rel)
}
