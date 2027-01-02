//! One-time, archived, unsupported Slice 4 verifier. All files are in a caller-owned scratch dir.
use scribe_core::{decode, render_doc, render_with, render_with_opts, Policy, RenderOpts};
use serde_json::{json, Value};
use std::{error::Error, fs, path::PathBuf};

fn main() -> Result<(), Box<dyn Error>> {
    let dir = PathBuf::from(
        std::env::args_os()
            .nth(1)
            .ok_or("missing scratch directory")?,
    );
    let alpha = fs::read(dir.join("alpha"))?;
    let converted = fs::read(dir.join("converted"))?;
    let old_templates = fs::read(dir.join("old_templates"))?;
    let new_templates = fs::read(dir.join("new_templates"))?;
    let frames: Vec<(f64, u32)> = serde_json::from_slice(&fs::read(dir.join("frames"))?)?;
    let doc = decode(&converted, Policy::BestEffort)
        .map_err(|e| e.to_string())?
        .value;
    let mut changed = Vec::new();
    let owner_unsigned = std::env::args().nth(2).as_deref() == Some("--owner-unsigned");
    let mut signature = None;
    for (i, (time, page)) in frames.into_iter().enumerate() {
        let render = |bytes: &[u8], extra: &[u8]| {
            if extra.is_empty() {
                render_doc(bytes, time, page)
            } else {
                render_with(bytes, extra, time, page)
            }
        };
        let before = render(&alpha, &old_templates);
        let after = render(&converted, &new_templates);
        signature = after.signature.map(|s| s.intact || s.status == scribe_core::SignatureStatus::Partial);
        if before.svg != after.svg {
            fs::write(dir.join(format!("old-{i}.svg")), before.svg)?;
            fs::write(dir.join(format!("new-{i}.svg")), after.svg)?;
            if owner_unsigned {
                let opts = RenderOpts {
                    hide_badge: true,
                    ..Default::default()
                };
                let drawing = render_with_opts(&alpha, &old_templates, time, page, opts);
                fs::write(dir.join(format!("without-badge-{i}.svg")), drawing.svg)?;
            }
            changed.push(i);
        }
    }
    let result: Value = json!({"doc": doc, "changed": changed, "signed_prefixes_intact": signature});
    serde_json::to_writer(std::io::stdout().lock(), &result)?;
    Ok(())
}
