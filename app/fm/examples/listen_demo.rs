//! Builds a synthetic FM bulletin transmission (with one data frame lost) and prints the
//! listen activity log a receiver would show, using the real modem and assembler.
//! Usage: cargo run --example listen_demo -- out.pcm   (8 kHz mono s16le)

use scribe_fm::{build_bulletin, Radio, MODE_85};

fn silence(radio: &mut Radio, seconds: f64) {
    let pcm = vec![0i16; (seconds * 8000.0) as usize];
    for chunk in pcm.chunks(1440) {
        radio.feed(chunk, 8000);
    }
}

fn main() {
    let out = std::env::args().nth(1).expect("output pcm path");
    // A small card-sized payload: 4 data frames plus 2 parity frames in mode 16.
    let mut document = b"QSL de W1AW, Newington CT, FN31pr".to_vec();
    document.extend(std::iter::repeat(0x5au8).take(260));
    let bulletin = build_bulletin(&document, "W1AW/P", MODE_85, 2, 9).unwrap();
    let mut radio = Radio::new().unwrap();
    radio.set_callsign("K2XYZ");
    radio.set_input("Simulated input");
    radio.start_listen().unwrap();

    // Lead-in silence, then frames 1, 3, 4 and parity 1 (data frame 2 lost).
    let order = [0usize, 2, 3, 4];
    let mut stream: Vec<i16> = vec![0i16; 8000 * 2];
    for (n, i) in order.iter().enumerate() {
        let pcm = scribe_fm::encode_frames(&[bulletin.frames[*i].clone()], &bulletin.base_call, if n == 0 { 2 } else { 0 }).unwrap();
        stream.extend(pcm);
    }
    // A repeat of frame 3 (duplicate), then trailing silence.
    stream.extend(scribe_fm::encode_frames(&[bulletin.frames[2].clone()], &bulletin.base_call, 0).unwrap());
    stream.extend(vec![0i16; 8000 * 12]);

    let mut bytes = Vec::with_capacity(stream.len() * 2);
    for s in &stream {
        bytes.extend(s.to_le_bytes());
    }
    std::fs::write(&out, bytes).unwrap();

    let start = std::time::Instant::now();
    let _ = start;
    for chunk in stream.chunks(1440) {
        radio.feed(chunk, 8000);
        for ev in radio.take_listen() {
            println!("[{}] {}", ev.kind, ev.text);
        }
    }
    silence(&mut radio, 0.0);
    println!("status: {}", radio.listen_status());
}
