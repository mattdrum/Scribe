//! Check the paths emitted by the receiver and rasterize its standalone SVG.
use scribe_core::render_doc;
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    io::Write,
    process::{Command, Stdio},
};

fn points_hash(svg: &str) -> String {
    let mut h = Sha256::new();
    // These cards contain only absolute paths. The first path paints the canvas.
    for path in svg.split("<path d=\"").skip(2) {
        let d = path.split('"').next().unwrap();
        let coords = d
            .split(['M', 'L', 'C', 'Q', 'Z', ' '])
            .filter(|v| !v.is_empty())
            .map(|v| v.parse::<f64>().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(coords.len() % 2, 0);
        h.update(u32::try_from(coords.len() / 2).unwrap().to_le_bytes());
        for n in coords {
            h.update(((n * 1024.).round() as i64).to_le_bytes());
        }
    }
    format!("{:x}", h.finalize())
}

pub fn check(cases: &[&Value]) {
    check_with(cases, |_, bytes, seconds| {
        let view = render_doc(bytes, seconds, 0);
        assert!(view.notices.is_empty(), "{:?}", view.notices);
        view.svg
    })
}
pub fn check_with(cases: &[&Value], render: impl Fn(&Value, &[u8], f64) -> String) {
    let mut svgs = vec![];
    let mut points = vec![];
    for &case in cases {
        let bytes = bytes(case);
        let svg = render(case, &bytes, case["seconds"].as_f64().unwrap_or(0.));
        if points_hash(&svg) != case["points_sha256"] {
            points.push(&case["name"]);
        }
        svgs.push(svg);
    }
    let pixels = pixel_mismatches(cases, svgs);
    assert!(
        points.is_empty() && pixels.is_empty(),
        "point mismatches {points:?}\nRGBA mismatches {pixels:?}"
    );
}

pub fn bytes(case: &Value) -> Vec<u8> {
    case["card_hex"]
        .as_str()
        .unwrap()
        .as_bytes()
        .chunks_exact(2)
        .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
        .collect::<Vec<_>>()
}
pub fn pixel_mismatches<'a>(cases: &[&'a Value], svgs: Vec<String>) -> Vec<&'a Value> {
    let python = std::env::var("SCRIBE_PYTHON").unwrap_or_else(|_| "python3".into());
    let mut child = Command::new(python)
        .arg(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/tests/support/lstyle_rgba.py"
        ))
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(&serde_json::to_vec(&svgs).unwrap())
        .unwrap();
    let out = child.wait_with_output().unwrap();
    assert!(out.status.success());
    let hashes = String::from_utf8(out.stdout).unwrap();
    assert_eq!(hashes.lines().count(), cases.len());
    cases
        .iter()
        .zip(hashes.lines())
        .filter(|(c, h)| c["rgba_sha256"] != *h)
        .map(|(c, _)| &c["name"])
        .collect::<Vec<_>>()
}

// Notices have their own assertions. Omit only paths marked by the receiver's banner.
pub fn artwork(svg: &str) -> String {
    let mut out = String::new();
    let mut rest = svg;
    while let Some((before, path)) = rest.split_once("<path ") {
        out.push_str(before);
        let (attrs, tail) = path.split_once("/>").unwrap();
        if !attrs.contains("class=\"scribe-notice\"") {
            out.push_str("<path ");
            out.push_str(attrs);
            out.push_str("/>");
        }
        rest = tail;
    }
    out.push_str(rest);
    out
}
