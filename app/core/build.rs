// End markers also use catalogue sizes on recipe carriers that fall back to plain strokes.
use serde_json::Value;
use std::{env, fs, path::PathBuf};

#[path = "build_support/python.rs"]
mod python;
#[path = "build_support/outline.rs"]
mod outline;

fn compile_art(out: &std::path::Path) {
    let status = python::command().args(["-B", "build_art.py"]).arg(out)
        .status().expect("launch bundled art compiler");
    assert!(status.success(), "art metadata compiler failed");
}

fn main() {
    use flate2::{write::DeflateEncoder, Compression};
    use sha2::{Digest, Sha256};
    use std::io::Write;
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    println!("cargo:rerun-if-changed=build_support/outline.rs");
    outline::generate(&out);
    if env::var_os("CARGO_FEATURE_BUNDLED_ART").is_some() {
        println!("cargo:rerun-if-changed=../../spec/library/art-styles");
        println!("cargo:rerun-if-changed=../../scribe/scribe/art_template.py");
        println!("cargo:rerun-if-changed=build_art.py");
        println!("cargo:rerun-if-changed=build_support/python.rs");
        println!("cargo:rerun-if-env-changed=SCRIBE_PYTHON");
        compile_art(&out);
    }
    let library = "../../spec/v02/lineart-library-17.json";
    println!("cargo:rerun-if-changed={library}");
    let bytes = fs::read(library).unwrap();
    println!(
        "cargo:rustc-env=LINEART_HASH={:.8}",
        format!("{:x}", Sha256::digest(&bytes))
    );
    // Strip insignificant whitespace without reordering bindings or rounding literals.
    let (mut quoted, mut escaped) = (false, false);
    let compact: Vec<_> = bytes
        .into_iter()
        .filter(|&b| {
            if quoted {
                if !escaped && b == b'"' {
                    quoted = false;
                }
                escaped = !escaped && b == b'\\';
                true
            } else {
                quoted = b == b'"';
                !b.is_ascii_whitespace()
            }
        })
        .collect();
    let mut encoder = DeflateEncoder::new(
        fs::File::create(out.join("lineart.deflate")).unwrap(),
        Compression::best(),
    );
    encoder.write_all(&compact).unwrap();
    encoder.finish().unwrap();
    let catalogue = "../../spec/v02/linekinds.json";
    println!("cargo:rerun-if-changed={catalogue}");
    let rows: Vec<Value> = serde_json::from_slice(&fs::read(catalogue).unwrap()).unwrap();
    let mut cases = String::from("match kind {\n");
    let mut recipes = String::from("match kind {\n");
    for row in rows {
        let id = row.get("id").unwrap().as_u64().unwrap();
        if row.get("tier").and_then(Value::as_str) == Some("recipe") {
            recipes.push_str(&format!(
                "{id} => Some(({}, {})),\n",
                row.get("default_colour_mode").and_then(Value::as_str) == Some("mono"),
                row.get("motion_unit").and_then(Value::as_str) == Some("cyc/s")
            ));
        }
        let mut params = Vec::new();
        for p in row.get("params").unwrap().as_array().unwrap() {
            if let Some(v) = p["default"].as_f64() {
                params.push(format!("({:?}, {v:?})", p["code"].as_str().unwrap()));
            }
        }
        cases.push_str(&format!("{id} => Some(&[{}]),\n", params.join(",")));
    }
    recipes.push_str("_ => None }");
    fs::write(out.join("recipe_kinds.rs"), recipes).unwrap();
    cases.push_str("_ => None }");
    fs::write(
        PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("kind_defaults.rs"),
        cases,
    )
    .unwrap();
}
