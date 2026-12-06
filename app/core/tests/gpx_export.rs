use serde_json::{Value, from_str};
use std::{io::Write, path::Path, process::{Command, Stdio}};

#[test]
fn native_gpx_has_the_f03_ordered_route() {
    let vector: Value = from_str(include_str!("../../../conformance/app/f03-route.json")).unwrap();
    let hex = vector["hex"].as_str().unwrap();
    let bytes: Vec<u8> = hex.as_bytes().chunks(2)
        .map(|chunk| u8::from_str_radix(std::str::from_utf8(chunk).unwrap(), 16).unwrap())
        .collect();
    let gpx = scribe_core::render_doc(&bytes, 0.0, 0).gpx;
    let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut verify = Command::new(std::env::var("SCRIBE_PYTHON").unwrap_or_else(|_| "python3".into()));
    verify.arg(base.join("conformance/app/check_gpx.py")).arg("-");
    if let Some(path) = std::env::var_os("GPX11_XSD") {
        verify.arg("--schema").arg(path);
    }
    let mut child = verify.stdin(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(gpx.as_bytes()).unwrap();
    assert!(child.wait().unwrap().success(), "{gpx}");
}
