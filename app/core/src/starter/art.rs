//! Verified, display-only expansion of the offline Art Studio views.
use super::{charge_slots, decode, expansion_charge, extra_fields, flat_slots, Policy, TplRef, Value};
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet};
use std::sync::OnceLock;

type Key = (u64, u64, bool, u8);
type Replacement = (usize, usize, String, usize);
type View = (usize, usize, String, Vec<Replacement>);
type Expanded = Option<(Vec<Value>, Vec<Value>)>;
type Plan = (Vec<(Vec<String>, Option<usize>)>, Vec<String>);

struct Library {
    plans: Vec<Plan>,
    views: HashMap<Key, View>,
}

fn library() -> &'static Library {
    static LIBRARY: OnceLock<Library> = OnceLock::new();
    LIBRARY.get_or_init(|| {
        let (plans, views): (Vec<Plan>, Vec<(Key, View)>) =
            serde_json::from_str(include_str!(concat!(env!("OUT_DIR"), "/art.json")))
                .expect("build-generated art metadata");
        Library { plans, views: views.into_iter().collect() }
    })
}

// build_art.py has already evaluated the importer's omissions and connectors for
// each presence mask. The private-use markers in this trusted form index values.
fn render(plan: &Plan, slots: &HashMap<String, String>, placed: &mut HashSet<String>) -> Result<String, String> {
    let (fields, forms) = plan;
    let mut mask = 0usize;
    let mut values = Vec::with_capacity(fields.len());
    let whitespace = |c: char| c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c);
    for (i, (names, index)) in fields.iter().enumerate() {
        let mut value = "";
        if let Some((name, raw)) = names.iter().find_map(|n| slots.get(n).map(|v| (n, v))) {
            expansion_charge(raw.len())?;
            // Python str.strip() additionally treats U+001C..U+001F as whitespace.
            value = raw.trim_matches(whitespace);
            if name == "qrp" {
                placed.insert(name.clone());
                value = if value == "1" { "QRP" } else { "" };
            }
            if let Some(index) = index {
                value = value.char_indices().nth(*index)
                    .and_then(|(at, ch)| value.get(at..at.checked_add(ch.len_utf8())?)).unwrap_or("");
            }
            if !value.trim_matches(whitespace).is_empty() { placed.insert(name.clone()); }
        }
        if !value.is_empty() { mask |= 1 << i; }
        values.push(value);
    }
    let form = forms.get(mask).expect("compiled presence mask");
    expansion_charge(form.len())?;
    let mut out = String::new();
    for ch in form.chars() {
        if let Some(value) = (ch as usize).checked_sub(0xe000).and_then(|i| values.get(i)) {
            expansion_charge(value.len())?;
            out.push_str(value);
        } else {
            out.push(ch);
        }
    }
    // Indexed glyphs can select internal whitespace. The formatter strips
    // the rendered piece, including a standalone whitespace glyph.
    out.truncate(out.trim_end_matches(whitespace).len());
    Ok(out)
}

pub(super) fn expand(r: &TplRef) -> Result<Expanded, String> {
    expand_from(r, library(), include_bytes!(concat!(env!("OUT_DIR"), "/art.bin")))
}

fn expand_from(r: &TplRef, lib: &Library, assets: &[u8]) -> Result<Expanded, String> {
    let switch = |key| r.switches.iter().rev().find(|s| s.0 == key).is_some_and(|s| s.1 == 1);
    let anim = switch(13);
    let variant = u8::from(switch(14));
    let style = r.style.expect("art style id");
    let view = [(anim, variant), (anim, 0), (false, variant), (false, 0)].into_iter()
        .filter_map(|(a, v)| lib.views.get(&(style, r.template, a, v)))
        .find(|(start, end, _, _)| start != end);
    let Some((start, end, digest, fields)) = view else { return Ok(None) };
    let Some(asset) = assets.get(*start..*end) else { return Ok(None) };
    expand_asset(r, asset, digest, fields, &lib.plans)
}

fn expand_asset(r: &TplRef, asset: &[u8], digest: &str, fields: &[Replacement], plans: &[Plan])
    -> Result<Expanded, String>
{
    expansion_charge(asset.len())?;
    if asset.is_empty() || format!("{:x}", Sha256::digest(asset)) != digest { return Ok(None); }
    let decoded = decode::decode(asset, Policy::Reject);
    if crate::fuel::denied() { return Err(crate::fuel::EXHAUSTED.into()); }
    let Ok(mut doc) = decoded else { return Ok(None) };
    if !doc.complete_parse || !doc.value.get("warnings").and_then(Value::as_array).is_some_and(Vec::is_empty) {
        return Ok(None);
    }
    let Some(Value::Array(mut chunks)) = doc.value.get_mut("chunks").map(Value::take) else { return Ok(None) };
    charge_slots(&r.slots, 1)?;
    let flat = flat_slots(&r.slots);
    let mut placed = HashSet::new();
    let mut replacements = Vec::with_capacity(fields.len());
    for (ci, oi, demo, id) in fields {
        let op = chunks.get(*ci).and_then(|c| c.get("ops")).and_then(|ops| ops.get(*oi));
        let Some(op) = op else { return Ok(None) };
        if op.get(0).and_then(Value::as_str) != Some("TEXT") || op.get(2).and_then(Value::as_str) != Some(demo) {
            return Ok(None);
        }
        let Some(plan) = plans.get(*id) else { return Ok(None) };
        replacements.push((*ci, *oi, render(plan, &flat, &mut placed)?));
    }
    // All indices refer to the original op lists. Compact only after applying every edit.
    for (ci, oi, text) in replacements {
        let op = chunks.get_mut(ci).and_then(|c| c.get_mut("ops")).and_then(|ops| ops.get_mut(oi))
            .expect("verified TEXT position");
        if text.is_empty() {
            *op = Value::Null;
        } else {
            op[2] = Value::String(text);
        }
    }
    for ops in chunks.iter_mut().filter_map(|c| c.get_mut("ops").and_then(Value::as_array_mut)) {
        ops.retain(|op| !op.is_null());
    }
    let extras = extra_fields(r, |name| placed.contains(name))?;
    Ok(Some((chunks, extras)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_variant_assets_try_remaining_catalog_entries() {
        let _scope = crate::fuel::Scope::enter();
        let r = super::super::decode_ref(&[0x78, 2, 40, 96, 2, 13, 1, 14, 1, 0]).unwrap();
        let lib = library();
        let mut partial = Library { plans: lib.plans.clone(), views: lib.views.clone() };
        let assets = include_bytes!(concat!(env!("OUT_DIR"), "/art.bin"));
        for (animated, variant) in [(true, 1), (true, 0), (false, 1), (false, 0)] {
            let key = (96, 40, animated, variant);
            let (start, end, digest, fields) = &lib.views[&key];
            let expected = expand_asset(&r, &assets[*start..*end], digest, fields, &lib.plans).unwrap().unwrap();
            assert_eq!(expand_from(&r, &partial, assets).unwrap(), Some(expected));
            partial.views.get_mut(&key).unwrap().3.last_mut().unwrap().2 = "stale".into();
            assert!(expand_from(&r, &partial, assets).unwrap().is_none());
            let view = partial.views.get_mut(&key).unwrap();
            view.1 = view.0; // Catalog entry retained, no bytes for this file.
        }
        assert!(expand_from(&r, &partial, assets).unwrap().is_none());
    }

    #[test]
    fn damaged_art_and_stale_mappings_discard_the_entire_view() {
        let _scope = crate::fuel::Scope::enter();
        let r = super::super::decode_ref(&[0x58, 2, 40, 32, 0]).unwrap();
        let lib = library();
        let (_, _, digest, entries) = &lib.views[&(32, 40, false, 0)];
        let asset = include_bytes!("../../../../spec/library/art-styles/01/cq-L.sbrd");
        assert!(expand_asset(&r, b"damaged", digest, entries, &lib.plans).unwrap().is_none());
        let mut stale = entries.clone();
        stale.last_mut().unwrap().2 = "stale".into();
        assert!(expand_asset(&r, asset, digest, &stale, &lib.plans).unwrap().is_none());
        assert!(crate::fuel::charge(crate::fuel::remaining()));
        assert_eq!(expand(&r).unwrap_err(), crate::fuel::EXHAUSTED);
    }
}
