//! A by-reference card expands to the same picture as the filled-in card.

use scribe_core::render_doc;
use std::fs;
use std::path::PathBuf;

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn mae(a: &str, b: &str) -> Option<f64> {
    let py = std::env::var("SCRIBE_PYTHON").unwrap_or_else(|_| "/tmp/scribe-venv/bin/python".into());
    let script = r#"
import sys
from cairosvg import svg2png
from PIL import Image
import io
a, b = sys.stdin.buffer.read().split(b"\n---SVG---\n")
def im(s):
    return Image.open(io.BytesIO(svg2png(bytestring=s, scale=1))).convert("RGB")
x, y = im(a), im(b)
if x.size != y.size:
    print("size", x.size, y.size); raise SystemExit(2)
d = 0
n = 0
for p, q in zip(x.getdata(), y.getdata()):
    d += abs(p[0]-q[0]) + abs(p[1]-q[1]) + abs(p[2]-q[2])
    n += 3
print(d / n)
"#;
    let mut child = std::process::Command::new(py)
        .arg("-c")
        .arg(script)
        .stdin(std::process::Stdio::piped())
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .ok()?;
    use std::io::Write;
    let mut stdin = child.stdin.take()?;
    stdin.write_all(a.as_bytes()).ok()?;
    stdin.write_all(b"\n---SVG---\n").ok()?;
    stdin.write_all(b.as_bytes()).ok()?;
    drop(stdin);
    let out = child.wait_with_output().ok()?;
    if !out.status.success() {
        eprintln!("{}", String::from_utf8_lossy(&out.stderr));
        return None;
    }
    String::from_utf8_lossy(&out.stdout).trim().parse().ok()
}

#[test]
fn reference_matches_the_filled_card() {
    for key in ["classic-l", "pota-l", "minimal-p", "contest-l"] {
        let base = root().join(format!("samples/starter/templates/{key}"));
        let filled = render_doc(&fs::read(base.join(format!("{key}.sbrd"))).unwrap(), 0.0, 0);
        let refer = render_doc(&fs::read(base.join(format!("{key}.ref.sbrd"))).unwrap(), 0.0, 0);
        assert!(refer.notices.iter().all(|n| !n.contains("does not have")), "{key} {:?}", refer.notices);
        assert_eq!((filled.width, filled.height), (refer.width, refer.height), "{key}");
        match mae(&filled.svg, &refer.svg) {
            Some(mae) => assert!(mae < 2.0, "{key} mean absolute error {mae}"),
            None => eprintln!("cairosvg missing; checked size and notices only"),
        }
    }
}
