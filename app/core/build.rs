// Compile only the receiver's parameter defaults from the shared catalogue.
use serde_json::Value;
use std::{env, fs, path::PathBuf};

fn main() {
    let catalogue = "../../spec/v02/linekinds.json";
    println!("cargo:rerun-if-changed={catalogue}");
    let rows: Vec<Value> = serde_json::from_slice(&fs::read(catalogue).unwrap()).unwrap();
    let mut cases = String::from("match kind {\n");
    for row in rows {
        let id = row.get("id").unwrap().as_u64().unwrap();
        if row.get("tier").and_then(Value::as_str) != Some("builtin")
            || id >= 160
            || !matches!(
                row.get("group").unwrap().as_str(),
                Some("General" | "Drafting and engineering" | "Electrical and RF" | "Waveforms")
            )
        {
            continue;
        }
        let mut params = Vec::new();
        for p in row.get("params").unwrap().as_array().unwrap() {
            if let Some(v) = p["default"].as_f64() {
                params.push(format!("({:?}, {v:?})", p["code"].as_str().unwrap()));
            }
        }
        cases.push_str(&format!("{id} => Some(&[{}]),\n", params.join(",")));
    }
    cases.push_str("_ => None }");
    fs::write(
        PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("kind_defaults.rs"),
        cases,
    )
    .unwrap();
}
