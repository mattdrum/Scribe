//! Every bundled gallery example decodes. Rendering must not fail; a partial
//! picture comes back with a mismatch notice instead of an error.
use scribe_core::{decode, render_doc, Policy};
use std::fs;
use std::path::PathBuf;

fn gallery() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../samples/gallery")
}

#[test]
fn every_bundled_example_decodes_and_renders() {
    let root = gallery();
    let mut n = 0;
    let mut paths = Vec::new();
    for ent in fs::read_dir(&root).unwrap() {
        let ent = ent.unwrap();
        if !ent.path().is_dir() {
            continue;
        }
        for f in fs::read_dir(ent.path()).unwrap() {
            let f = f.unwrap();
            if f.path().extension().and_then(|e| e.to_str()) == Some("sbrd") {
                paths.push(f.path());
            }
        }
    }
    paths.sort();
    assert!(paths.len() >= 59, "expected the gallery's 59 samples, found {}", paths.len());
    for path in &paths {
        let bytes = fs::read(path).unwrap();
        let doc = decode(&bytes, Policy::BestEffort).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
        assert_eq!(doc.value["form"], "file", "{}", path.display());
        assert!(doc.value["chunks"].as_array().is_some());
        let view = render_doc(&bytes, 0.0, 0);
        assert!(view.svg.contains("<svg"), "{}", path.display());
        assert!(view.width > 0 && view.height > 0);
        n += 1;
    }
    assert_eq!(n, paths.len());
}

/// A notice is allowed only when the stream really asks for something this
/// receiver cannot have: a newer library, a core-version skew, or a map layer
/// with no installed data. Everything else has to draw.
#[test]
fn gallery_notices_are_only_real_mismatches() {
    let root = gallery();
    let mut bad = Vec::new();
    for ent in fs::read_dir(&root).unwrap() {
        let ent = ent.unwrap();
        if !ent.path().is_dir() {
            continue;
        }
        for f in fs::read_dir(ent.path()).unwrap() {
            let f = f.unwrap();
            if f.path().extension().and_then(|e| e.to_str()) != Some("sbrd") {
                continue;
            }
            let bytes = fs::read(f.path()).unwrap();
            let view = render_doc(&bytes, 0.0, 0);
            for n in &view.notices {
                let ok = n.contains("version")
                    || n.contains("library")
                    || n.contains("not available on this receiver")
                    || n.contains("Upgrade recommended")
                    || n.contains("template")
                    || n.contains("Core version");
                if !ok {
                    bad.push(format!("{}: {n}", f.path().display()));
                }
            }
        }
    }
    assert!(bad.is_empty(), "unexpected notices:\n{}", bad.join("\n"));
}
