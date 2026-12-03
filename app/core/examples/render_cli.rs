//! `cargo run --release --example render_cli -- in.sbrd out.svg [t] [page]`
//! Renders one .sbrd with the native core and writes the SVG. Prints `WxH` and any notices.
//! Used by `app/tools/parity.py` to compare against the Python renderer.
use scribe_core::render_doc;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    if a.len() < 3 {
        eprintln!("usage: render_cli in.sbrd out.svg [t_sec] [page]");
        std::process::exit(2);
    }
    let bytes = std::fs::read(&a[1]).expect("read input");
    let t = a.get(3).and_then(|s| s.parse().ok()).unwrap_or(0.0);
    let page = a.get(4).and_then(|s| s.parse().ok()).unwrap_or(0);
    let v = render_doc(&bytes, t, page);
    std::fs::write(&a[2], v.svg.as_bytes()).expect("write svg");
    println!("{}x{}", v.width, v.height);
    for n in &v.notices {
        println!("notice: {n}");
    }
}
