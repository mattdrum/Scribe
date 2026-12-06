//! ADR 0006 / 0012: map attribution is receiver metadata, not SVG artwork.
//! The legacy render flag cannot cause the core to paint it.
use scribe_core::{render_doc, render_with_opts, RenderOpts, ATTRIBUTION_CLASS};
use std::path::PathBuf;

fn walk(dir: &std::path::Path, out: &mut Vec<PathBuf>) {
    for e in std::fs::read_dir(dir).unwrap() {
        let p = e.unwrap().path();
        if p.is_dir() {
            walk(&p, out);
        } else if p.extension().and_then(|x| x.to_str()) == Some("sbrd") {
            out.push(p);
        }
    }
}

#[test]
fn credits_are_always_metadata_only() {
    let mut files = Vec::new();
    walk(&PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../scribe/samples"), &mut files);
    files.sort();
    let mut checked = 0;
    for f in files {
        let bytes = std::fs::read(&f).unwrap();
        let v = render_doc(&bytes, 0.0, 0);
        if v.credits.is_empty() {
            assert!(!v.svg.contains(ATTRIBUTION_CLASS));
            continue;
        }
        check(&bytes, &v);
        checked += 1;
    }
    assert!(checked > 0, "no sample map reported basemap credits");
}

fn check(bytes: &[u8], v: &scribe_core::view::Rendered) {
    assert!(!v.svg.contains(ATTRIBUTION_CLASS));
    for c in &v.credits {
        assert!(!v.svg.contains(c.as_str()), "credit text {c:?} is in the default SVG");
    }
    let with = render_with_opts(bytes, &[], 0.0, 0, RenderOpts { attributions: true, ..RenderOpts::default() });
    assert_eq!(with.credits, v.credits);
    assert_eq!(with.svg, v.svg, "the legacy flag must not change the artwork");
    assert!(!with.svg.contains(ATTRIBUTION_CLASS));
}
