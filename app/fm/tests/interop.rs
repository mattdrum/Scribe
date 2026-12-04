//! Vectors against the rg-harness CLI, which calls Rattlegram's own configure().

use std::io::Write;
use std::process::{Command, Stdio};

use scribe_fm::*;

fn harness() -> &'static str {
    env!("RG_HARNESS")
}

fn rg_tx(payload: &[u8], call: &str, noise: i32) -> Vec<i16> {
    let mut child = Command::new(harness())
        .args(["tx", call, &noise.to_string()])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .expect("rg-harness");
    child.stdin.take().unwrap().write_all(payload).unwrap();
    let out = child.wait_with_output().unwrap();
    assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
    assert_eq!(out.stdout.len() % 2, 0);
    out.stdout.chunks(2).map(|c| i16::from_le_bytes([c[0], c[1]])).collect()
}

fn rg_rx(pcm: &[i16]) -> Vec<(String, i32, i32, Vec<u8>)> {
    let mut bytes = Vec::with_capacity(pcm.len() * 2);
    for s in pcm {
        bytes.extend_from_slice(&s.to_le_bytes());
    }
    let mut child = Command::new(harness())
        .arg("rx")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    child.stdin.take().unwrap().write_all(&bytes).unwrap();
    let out = child.wait_with_output().unwrap();
    assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
    let mut msgs = Vec::new();
    for line in String::from_utf8_lossy(&out.stdout).lines() {
        let mut parts = line.split_whitespace();
        let call = parts.next().unwrap_or("").trim().to_string();
        let mode: i32 = parts.next().unwrap_or("0").parse().unwrap_or(0);
        let flips: i32 = parts.next().unwrap_or("-1").parse().unwrap_or(-1);
        let hex = parts.next().unwrap_or("");
        if flips < 0 || hex.len() < 2 {
            continue;
        }
        let raw = hex_to(&hex);
        msgs.push((call, mode, flips, raw));
    }
    msgs
}

fn hex_to(s: &str) -> Vec<u8> {
    (0..s.len() / 2).map(|i| u8::from_str_radix(&s[i * 2..i * 2 + 2], 16).unwrap()).collect()
}

fn cstr(payload: &[u8]) -> String {
    let n = payload.iter().position(|b| *b == 0).unwrap_or(payload.len());
    String::from_utf8_lossy(&payload[..n]).into_owned()
}

#[test]
fn text_vectors_match_the_harness() {
    let vectors = ["Hello from SCRIBE", "K4XYZ de test", "73"];
    for text in vectors {
        let mut ours = Modem::new().unwrap();
        let pcm = ours.encode(text.as_bytes(), text.len(), "K4XYZ", 2, true).unwrap();
        let harness = rg_tx(text.as_bytes(), "K4XYZ", 2);
        let mut padded = pcm.clone();
        padded.extend(std::iter::repeat(0).take(SYMBOL_SAMPLES));
        assert_eq!(padded, harness, "stock text audio differs for {text:?}");

        let back = rg_rx(&padded);
        assert!(!back.is_empty(), "harness did not decode our text {text:?}");
        assert_eq!(cstr(&back[0].3), text);
        assert_eq!(back[0].0.trim(), "K4XYZ");

        let ours_rx = decode_all(&harness).unwrap();
        assert!(!ours_rx.is_empty(), "we did not decode harness text {text:?}");
        assert_eq!(cstr(&ours_rx[0].payload), text);
        assert_eq!(ours_rx[0].call.trim(), "K4XYZ");
    }
}

#[test]
fn binary_with_zeros_decodes_in_the_harness() {
    let mut payload = vec![0u8; 85];
    payload[0] = 0x00;
    payload[1] = 0xA5;
    payload[4] = 0x00;
    payload[10] = 0xff;
    payload[84] = 0x11;
    let mut modem = Modem::new().unwrap();
    // Explicit length: mode 16 even though the first byte is zero.
    let pcm = modem.encode(&payload, 85, "K4XYZ", 2, false).unwrap();
    let mut padded = pcm;
    padded.extend(std::iter::repeat(0).take(SYMBOL_SAMPLES * 4));
    let back = rg_rx(&padded);
    assert!(!back.is_empty(), "harness did not decode a binary frame");
    assert_eq!(back[0].1, 16, "mode");
    assert_eq!(&back[0].3[..85], &payload[..]);
    let again = decode_all(&padded).unwrap();
    assert_eq!(again[0].payload, payload);
}
