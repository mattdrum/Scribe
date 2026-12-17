//! Every sample renders, and the pictures stay close to the reference PNGs.
use scribe_core::render_doc;
use std::fs;
use std::path::PathBuf;
use std::process::Command;

fn roots() -> (PathBuf, PathBuf) {
    let m = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    (m.join("../conformance/goldens"), m.join("../../scribe/samples"))
}

#[test]
fn qsl_only() {
    let (_g, samples) = roots();
    let bytes = fs::read(samples.join("qsl.sbrd")).unwrap();
    let view = render_doc(&bytes, 0.0, 0);
    eprintln!("qsl {}x{} svg {} notices {:?}", view.width, view.height, view.svg.len(), view.notices);
    assert!(view.svg.len() > 100);
}

#[test]
fn every_sample_renders_svg() {
    let (gold, samples) = roots();
    let index: Vec<serde_json::Value> = serde_json::from_str(&fs::read_to_string(gold.join("index.json")).unwrap()).unwrap();
    for ent in index {
        let rel = ent["file"].as_str().unwrap();
        eprintln!("render {rel}");
        let bytes = fs::read(samples.join(rel)).unwrap();
        let view = render_doc(&bytes, 0.0, 0);
        assert!(view.svg.contains("<svg"), "{rel} did not produce svg");
        assert!(view.width > 0 && view.height > 0, "{rel}");
    }
}

/// A Python that can import cairosvg. CI installs that into `python3`. A local
/// venv is used when it is present. Missing Python skips the comparison instead
/// of panicking: the golden PNGs are already in the tree.
fn raster_python() -> Option<String> {
    let mut cands = Vec::new();
    if let Ok(p) = std::env::var("SCRIBE_PYTHON") {
        cands.push(p);
    }
    cands.push("/tmp/scribe-venv/bin/python".into());
    cands.push("python3".into());
    cands.push("python".into());
    for c in cands {
        let ok = Command::new(&c)
            .args(["-c", "import cairosvg"])
            .status()
            .map(|s| s.success())
            .unwrap_or(false);
        if ok {
            return Some(c);
        }
    }
    None
}

fn mae(a: &[u8], b: &[u8]) -> f64 {
    // both RGBA
    let n = (a.len().min(b.len()) / 4) as f64;
    let mut s = 0.0;
    for i in 0..(n as usize) {
        for c in 0..3 {
            s += (a[i * 4 + c] as f64 - b[i * 4 + c] as f64).abs();
        }
    }
    s / (n * 3.0)
}

#[test]
fn pixels_stay_near_the_reference() {
    let (gold, samples) = roots();
    let Some(py) = raster_python() else {
        eprintln!("python3 with cairosvg is not installed; skipping the pixel comparison. The committed golden PNGs are unchanged.");
        return;
    };
    // tolerance is loose on purpose: SVG rasterisation is not Cairo, and a few
    // map/schematic details are still approximate. A blank or wildly wrong
    // picture fails this. QSL (pure 2D) is held tighter.
    let cases = [
        ("qsl.sbrd", 18.0),
        ("p2/tree3d.sbrd", 28.0),
        ("p3/ham.sbrd", 35.0),
        ("p3/sar.sbrd", 40.0),
        ("schematic/qrp_tx_schem_netlist.sbrd", 45.0),
        ("p2/schematic.sbrd", 30.0),
        ("diagram.sbrd", 25.0),
        ("ics213.sbrd", 22.0),
    ];
    for (rel, tol) in cases {
        let png = gold.join(rel.trim_end_matches(".sbrd").to_string() + ".png");
        if !png.exists() {
            continue;
        }
        let bytes = fs::read(samples.join(rel)).unwrap();
        let view = render_doc(&bytes, 0.0, 0);
        let dir = std::env::temp_dir().join("scribe-view-test");
        let _ = fs::create_dir_all(&dir);
        let svg = dir.join(rel.replace('/', "_") + ".svg");
        let out = dir.join(rel.replace('/', "_") + ".png");
        fs::write(&svg, &view.svg).unwrap();
        let status = Command::new(&py)
            .args(["-c", "import cairosvg,sys; cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[2], output_width=int(sys.argv[3]), output_height=int(sys.argv[4]))"])
            .arg(&svg)
            .arg(&out)
            .arg(view.width.to_string())
            .arg(view.height.to_string())
            .status()
            .expect("python");
        assert!(status.success(), "raster {rel}");
        let (ga, gb) = (load_png(&png), load_png(&out));
        let err = mae(&ga, &gb);
        eprintln!("{rel} mae {err:.2} tol {tol} notices {:?}", view.notices);
        assert!(err < tol, "{rel} mae {err:.2} >= {tol}");
    }
}

fn load_png(path: &std::path::Path) -> Vec<u8> {
    let f = fs::File::open(path).unwrap();
    let dec = png::Decoder::new(f);
    let mut r = dec.read_info().unwrap();
    let mut buf = vec![0; r.output_buffer_size()];
    let info = r.next_frame(&mut buf).unwrap();
    buf.truncate(info.buffer_size());
    // expand to rgba
    match info.color_type {
        png::ColorType::Rgba => buf,
        png::ColorType::Rgb => {
            let mut o = Vec::with_capacity(buf.len() / 3 * 4);
            for c in buf.chunks(3) {
                o.extend_from_slice(&[c[0], c[1], c[2], 255]);
            }
            o
        }
        _ => buf,
    }
}

#[test]
fn gradient_colora_transparent_blue_end() {
    use scribe_core::encode_doc;
    use serde_json::json;

    let python = raster_python().expect("gradient pixel test requires CairoSVG");
    let raster = r#"
import io, sys
from cairosvg import svg2png
from PIL import Image
png = svg2png(bytestring=sys.argv[1].encode())
sys.stdout.buffer.write(Image.open(io.BytesIO(png)).convert("RGB").tobytes())
"#;
    // Short plateaus let pixel centres reach both exact stop colours, even at the conic seam.
    let stops = json!([[8, 17], [247, 18]]);
    for (gradient, samples) in [
        (json!(["LINGRAD", 18, 32, 32, 96, 32, stops]), [(32, 32), (64, 32), (96, 32)]),
        (json!(["RADGRAD", 18, 32, 32, 64, stops]), [(32, 32), (64, 32), (96, 32)]),
        (json!(["CONIC", 18, 64, 32, 0, stops]), [(116, 35), (12, 32), (116, 28)]),
    ] {
        // Sample against black and white to check both the blue channel and the opacity.
        for (bg, middle, end) in [(1, [0, 0, 128], [0, 0, 0]), (2, [128, 128, 255], [255; 3])] {
            let doc = json!({
                "grammar": 2, "canvas": {"w": 128, "h": 64, "bg": bg, "ops": [
                    ["COLOR", 16, 0, 0, 255], ["COLORA", 17, 0, 0, 255, 0], gradient
                ]},
                "chunks": [{"type": "D", "pass": 0, "ops": [
                    ["STROKE", 0], ["FILL", 19], ["RECT", [0, 0], 128, 64]
                ]}]
            });
            let view = render_doc(&encode_doc(&doc).unwrap(), 0.0, 0);
            assert!(view.notices.is_empty(), "{:?}", view.notices);
            let out = Command::new(&python).args(["-c", raster, &view.svg]).output().unwrap();
            assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
            let [first, half, last] = samples.map(|(x, y): (usize, usize)| {
                let i = 3 * (y * 128 + x);
                &out.stdout[i..i + 3]
            });
            assert_eq!(first, [0, 0, 255], "{gradient} on background {bg}");
            assert!(half.iter().zip(middle).all(|(v, m)| v.abs_diff(m) <= 3),
                    "{gradient} on background {bg}: midpoint {half:?}, expected {middle:?}");
            assert_eq!(last, end, "{gradient} on background {bg}");
        }
    }
}

#[test]
fn scoped_alpha_vectors() {
    let cases: Vec<serde_json::Value> =
        serde_json::from_str(include_str!("../../../spec/vectors/alpha-scopes.json")).unwrap();
    for case in cases {
        let bytes: Vec<u8> = case["hex"].as_str().unwrap().as_bytes().chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();
        let svg = render_doc(&bytes, 0.0, 0).svg;
        let fills: Vec<_> = svg.split(" fill=\"").skip(1)
            .map(|s| s.split('"').next().unwrap())
            .filter(|s| *s == "#000000" || s.starts_with("rgba(0,0,0,"))
            .collect();
        let expected: Vec<_> = case["expected_alpha"].as_array().unwrap().iter()
            .map(|n| match n.as_u64().unwrap() {
                255 => "#000000".to_owned(),
                alpha => format!("rgba(0,0,0,{:.4})", alpha as f64 / 255.0),
            })
            .collect();
        assert_eq!(fills, expected, "{}: {svg}", case["name"]);
    }
}
