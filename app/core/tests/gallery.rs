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
                    || n.contains("Core version");
                if !ok {
                    bad.push(format!("{}: {n}", f.path().display()));
                }
            }
        }
    }
    assert!(bad.is_empty(), "unexpected notices:\n{}", bad.join("\n"));
}

#[test]
fn received_field_only_cards_match_their_gallery_render_offline() {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
    for (fields_path, template_path) in [
        ("samples/gallery/qsl_fields/qsl_fields", "samples/gallery/qsl_template/qsl_template"),
        ("samples/gallery/winlink_fields/winlink_fields", "samples/gallery/winlink_template/winlink_template"),
        ("scribe/samples/qsl_fields", "scribe/samples/qsl_template"),
        ("scribe/samples/ics213_fields", "scribe/samples/ics213_template"),
        ("samples/refs/correction/report", "samples/refs/correction/template"),
    ] {
        let read = |path: &str| fs::read(root.join(path).with_extension("sbrd")).unwrap();
        let fields = read(fields_path);
        let expected = scribe_core::render_with(&fields, &read(template_path), 0.0, 0);
        assert!(expected.notices.is_empty(), "{fields_path}: {:?}", expected.notices);
        for bytes in [&fields[..], &fields[8..]] { // saved file and on-air stream
            let received = render_doc(bytes, 0.0, 0);
            assert!(received.notices.is_empty(), "{fields_path}: {:?}", received.notices);
            assert_eq!(received.svg, expected.svg, "{fields_path}");
            assert!(received.svg.contains("<path"), "{fields_path}: empty drawing");
        }
    }
}

#[test]
fn a_reused_template_id_requires_the_matching_payload_checksum() {
    use scribe_core::{encode::encode_doc, render_with};
    let read = |id: &str| fs::read(gallery().join(id).join(format!("{id}.sbrd"))).unwrap();
    let fields = read("qsl_fields");
    let definition = read("qsl_template");
    let mut layout = decode(&definition, Policy::Reject).unwrap().value;
    let template = layout["chunks"].as_array_mut().unwrap().iter_mut().find(|c| c["type"] == "T").unwrap();
    template["w"] = 999.into();
    let different = encode_doc(&layout).unwrap();
    let expected = render_with(&fields, &definition, 0.0, 0);
    assert_eq!(render_with(&fields, &different, 0.0, 0).svg, expected.svg);

    let mut doc = decode(&fields, Policy::Reject).unwrap().value;
    doc["chunks"][0]["tcrc"] = 0.into();
    let stale = encode_doc(&doc).unwrap();
    let view = render_with(&stale, &definition, 0.0, 0);
    assert!(view.notices.iter().any(|n| n.contains("template 7") && n.contains("0000")));
    assert_ne!(view.svg, expected.svg);
}

#[test]
fn old_zero_checksum_files_need_an_unambiguous_inline_layout() {
    use scribe_core::encode_doc;
    let read = |id: &str| {
        let bytes = fs::read(gallery().join(id).join(format!("{id}.sbrd"))).unwrap();
        decode(&bytes, Policy::Reject).unwrap().value
    };
    let layout = read("qsl_template");
    let template = layout["chunks"].as_array().unwrap().iter().find(|c| c["type"] == "T").unwrap();
    let mut doc = read("qsl_fields");
    let expected = render_doc(&encode_doc(&doc).unwrap(), 0.0, 0);
    doc["chunks"][0]["tcrc"] = 0.into();
    doc["chunks"].as_array_mut().unwrap().insert(0, template.clone());
    let legacy = render_doc(&encode_doc(&doc).unwrap(), 0.0, 0);
    assert!(legacy.notices.is_empty());
    assert_eq!(legacy.svg, expected.svg);

    let mut other = template.clone();
    other["w"] = 999.into();
    doc["chunks"].as_array_mut().unwrap().insert(0, other);
    assert!(render_doc(&encode_doc(&doc).unwrap(), 0.0, 0).notices.iter().any(|n| n.contains("template 7")));
}
