//! Bundled Natural Earth basemap (NEB1). Public domain. The stream does not carry it.

#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::casts::{f64_i32};
use crate::geom::Pt;
use crate::view::Interp;
#[cfg(feature = "bundled-basemap")]
use std::sync::OnceLock;

struct Feat {
    pts: Vec<(i32, i32)>,
    bounds: [i32; 4],
}
struct Place {
    lat: i32,
    lon: i32,
    name: String,
}
struct Layer {
    kind: u8,
    lines: Vec<Feat>,
    places: Vec<Place>,
}
struct Scale {
    span: f32,
    layers: Vec<Layer>,
}

#[cfg(feature = "bundled-basemap")]
fn pack() -> Result<&'static [Scale], &'static str> {
    static P: OnceLock<Result<Vec<Scale>, String>> = OnceLock::new();
    pack_cached(&P)
}

#[cfg(feature = "bundled-basemap")]
fn pack_cached(cache: &OnceLock<Result<Vec<Scale>, String>>) -> Result<&[Scale], &str> {
    cache.get_or_init(|| crate::fuel::with_bundled_assets(|| {
        // No caller-provided byte buffer can be used in this trusted scope.
        parse(include_bytes!("../../../scribe/lib/ne_basemap.neb"))
    }))
    .as_deref().map_err(String::as_str)
}

/// A pack installed at runtime. When set, it is drawn instead of the compiled-in pack.
static LOADED: std::sync::Mutex<Option<Vec<Scale>>> = std::sync::Mutex::new(None);

/// Hard cap for a pack fetched at runtime. The published file is about 3.8 MB.
pub const MAX_PACK_BYTES: usize = 8 * 1024 * 1024;
const MAX_SCALES: usize = 8;
const MAX_LAYERS: usize = 64;
const MAX_FEATS: usize = 200_000;

/// Install a Natural Earth `NEB1` pack, or clear it when `bytes` is empty.
/// A bad pack leaves the previous one in place and does not panic.
pub fn set_basemap(bytes: &[u8]) -> Result<(), String> {
    if bytes.is_empty() {
        *LOADED.lock().unwrap_or_else(|e| e.into_inner()) = None;
        return Ok(());
    }
    if bytes.len() > MAX_PACK_BYTES {
        return Err("basemap is larger than the 8 MB limit".into());
    }
    let _request = crate::fuel::Scope::enter();
    let scales = parse(bytes)?;
    if scales.is_empty() {
        return Err("basemap has no scales".into());
    }
    *LOADED.lock().unwrap_or_else(|e| e.into_inner()) = Some(scales);
    Ok(())
}

struct Cur<'a> {
    b: &'a [u8],
    p: usize,
}

impl<'a> Cur<'a> {
    fn rest(&self) -> usize {
        self.b.len().saturating_sub(self.p)
    }
    fn u8(&mut self) -> Result<u8, String> {
        self.array().map(u8::from_le_bytes)
    }
    fn take(&mut self, n: usize) -> Result<&'a [u8], String> {
        let end = self.p.checked_add(n).ok_or("truncated basemap")?;
        let s = self.b.get(self.p..end).ok_or("truncated basemap")?;
        self.p = end;
        Ok(s)
    }
    fn array<const N: usize>(&mut self) -> Result<[u8; N], String> {
        self.take(N)?.try_into().map_err(|_| "truncated basemap".into())
    }
    fn i32(&mut self) -> Result<i32, String> {
        self.array().map(i32::from_le_bytes)
    }
    fn u16(&mut self) -> Result<u16, String> {
        self.array().map(u16::from_le_bytes)
    }
    fn u32(&mut self) -> Result<u32, String> {
        self.array().map(u32::from_le_bytes)
    }
    fn f32(&mut self) -> Result<f32, String> {
        self.array().map(f32::from_le_bytes)
    }
}

fn parse(b: &[u8]) -> Result<Vec<Scale>, String> {
    if b.len() > MAX_PACK_BYTES {
        return Err("basemap is larger than the 8 MB limit".into());
    }
    if !crate::fuel::charge(b.len()) { return Err(crate::fuel::EXHAUSTED.into()); }
    if b.len() < 6 || !b.starts_with(b"NEB1") {
        return Err("not a Natural Earth basemap".into());
    }
    let mut c = Cur { b, p: 4 };
    let ver = c.u8()?;
    if ver != 1 {
        return Err(format!("basemap version {ver} is not supported"));
    }
    let nscales = c.u8()? as usize;
    if nscales == 0 || nscales > MAX_SCALES {
        return Err("basemap scale count is out of range".into());
    }
    let mut scales = Vec::with_capacity(crate::read::cap(nscales));
    let mut feats = 0usize;
    for _ in 0..nscales {
        let _sid = c.u8()?;
        let span = c.f32()?;
        if !span.is_finite() || span < 0.0 {
            return Err("basemap scale span is not usable".into());
        }
        let nlay = c.u8()? as usize;
        if nlay > MAX_LAYERS {
            return Err("basemap has too many layers".into());
        }
        let mut layers = Vec::with_capacity(crate::read::cap(nlay));
        for _ in 0..nlay {
            let kind = c.u8()?;
            let count = usize::try_from(c.u32()?).map_err(|_| "layer count overflows usize")?;
            feats = feats.checked_add(count).filter(|&total| total <= MAX_FEATS)
                .ok_or("basemap has too many features")?;
            let mut lines = Vec::new();
            let mut places = Vec::new();
            if kind == 7 {
                places.reserve(count);
                for _ in 0..count {
                    let lat = c.i32()?;
                    let lon = c.i32()?;
                    let n = c.u8()? as usize;
                    let name = String::from_utf8_lossy(c.take(n)?).into_owned();
                    places.push(Place { lat, lon, name });
                }
            } else {
                lines.reserve(count);
                for _ in 0..count {
                    let n = c.u16()? as usize;
                    if n > 0 && c.rest() / 8 < n {
                        return Err("truncated basemap".into());
                    }
                    let mut pts = Vec::with_capacity(crate::read::cap(n));
                    for _ in 0..n {
                        pts.push((c.i32()?, c.i32()?));
                    }
                    let mut bounds = [i32::MAX, i32::MIN, i32::MAX, i32::MIN];
                    for &(lat, lon) in &pts {
                        bounds = [bounds[0].min(lat), bounds[1].max(lat), bounds[2].min(lon), bounds[3].max(lon)];
                    }
                    lines.push(Feat { pts, bounds });
                }
            }
            layers.push(Layer { kind, lines, places });
        }
        scales.push(Scale { span, layers });
    }
    Ok(scales)
}

pub fn draw(it: &mut Interp) {
    let loaded = LOADED.lock().unwrap_or_else(|e| e.into_inner());
    if let Some(scales) = loaded.as_ref() {
        paint(it, scales);
        return;
    }
    drop(loaded);
    #[cfg(feature = "bundled-basemap")]
    {
        match pack() {
            Ok(scales) => paint(it, scales),
            Err(_) => it.note_once("bundled Natural Earth basemap is unavailable"),
        }
    }
}

fn paint(it: &mut Interp, scales: &[Scale]) {
    if scales.is_empty() {
        return;
    }
    let Some(mv) = it.st.map.clone() else { return };
    let span = if mv.proj == 2 {
        (mv.la1 - 0.0).abs() * 2.0
    } else {
        (mv.la0 - mv.la1).abs().max((mv.lo0 - mv.lo1).abs())
    };
    let scale = scales.iter().find(|s| span <= s.span as f64).unwrap_or(scales.last().unwrap());
    // An azimuthal map encodes a center and an angular radius, not opposite corners.
    let (south, north, west, east) = if it.local_maps && mv.proj == 2 {
        (mv.la0 - mv.la1, mv.la0 + mv.la1, -180., 180.)
    } else {
        (mv.la0.min(mv.la1), mv.la0.max(mv.la1), mv.lo0.min(mv.lo1), mv.lo0.max(mv.lo1))
    };
    let la0 = f64_i32((south - 0.5) * 1e5);
    let la1 = f64_i32((north + 0.5) * 1e5);
    let lo0 = f64_i32((west - 0.5) * 1e5);
    let lo1 = f64_i32((east + 0.5) * 1e5);
    for layer in &scale.layers {
        if it.local_maps && !it.reference_work(layer.lines.len().saturating_add(layer.places.len())) { return; }
        if layer.kind == 7 {
            if !it.local_maps && span > 8.0 {
                continue;
            }
            it.slots_color(249, (40, 40, 40, 255));
            for pl in &layer.places {
                if it.local_maps && it.labels.len() >= 18 { break; }
                if pl.lat < la0 || pl.lat > la1 || pl.lon < lo0 || pl.lon > lo1 {
                    continue;
                }
                let p = it.project(&mv, pl.lat as f64 / 1e5, pl.lon as f64 / 1e5);
                if it.local_maps {
                    // Same card/page units as map_context city labels (about 6–7 px).
                    let size = 6.5;
                    if !it.spend(pl.name.len()) { return; }
                    let width = crate::outline::label_width(it.st.font, &pl.name, size, false);
                    let rect = (p.0 + 3., p.1 - size, width + 4., size + 4.);
                    if it.labels.len() >= 18 || rect.0 < mv.x || rect.1 < mv.y ||
                        rect.0 + rect.2 > mv.x + mv.w || rect.1 + rect.3 > mv.y + mv.h ||
                        it.reference_overlap(rect) { continue; }
                    it.st.tsize = size;
                    it.st.tcolor = 250;
                    it.reserve_map_box(rect.0, rect.1, rect.2, rect.3);
                }
                let saved_f = it.st.fill;
                let saved_s = it.st.stroke;
                it.st.fill = 250;
                it.st.stroke = 0;
                it.shape(crate::geom::ellipse_segs(p.0, p.1, 2.2, 2.2), true, false, false, false);
                it.st.fill = saved_f;
                it.st.stroke = saved_s;
                if (it.local_maps || span < 4.0) && !pl.name.is_empty() {
                    let start = it.reference_text_start();
                    let x = p.0 + 5.;
                    let y = p.1 + it.st.tsize / 2. - 1.;
                    it.text_at(x, y, &pl.name, Some(0), 1.0);
                    if it.local_maps {
                        let size = it.st.tsize;
                        if !it.spend(pl.name.len()) { return; }
                        let width = crate::outline::label_width(it.st.font, &pl.name, size, false);
                        it.remember_reference_text(start, (x-2., y-size-2., width+4., size+5.));
                        it.reference_cities.push((pl.name.clone(), p));
                    }
                }
            }
            continue;
        }
        let (closed, fill, stroke) = match layer.kind {
            1 => (true, 247u64, 248u64),
            2 => (false, 0, 233),
            3 => (false, 0, 232),
            4 => (false, 0, 231),
            5 => (true, 245, 244),
            6 => (false, 0, 243),
            _ => continue,
        };
        // palette slots: paint ref = slot index. geopath uses the numbers as fill/stroke ids
        // which index slots[id-1]. Match the colours the Python renderer uses.
        it.slots_color(246, (221, 234, 200, 255));
        it.slots_color(247, (150, 160, 140, 255));
        it.slots_color(232, (70, 110, 150, 255));
        it.slots_color(231, (70, 70, 70, 255));
        it.slots_color(230, (150, 150, 150, 255));
        it.slots_color(244, (186, 214, 232, 255));
        it.slots_color(243, (120, 160, 190, 255));
        it.slots_color(242, (70, 130, 180, 255));
        let stroke_id = match layer.kind {
            1 => 248,
            2 => 233,
            3 => 232,
            4 => 231,
            5 => 244,
            6 => 243,
            _ => stroke,
        };
        let fill_id = match layer.kind {
            1 => 247,
            5 => 245,
            _ => fill,
        };
        let saved_w = it.st.width;
        it.st.width = match layer.kind {
            1 => 0.6,
            2 => 0.8,
            3 => 0.7,
            4 => 0.4,
            5 => 0.4,
            _ => 0.6,
        };
        for feat in &layer.lines {
            let [south, north, west, east] = feat.bounds;
            if north < la0 || south > la1 || east < lo0 || west > lo1 {
                continue;
            }
            if it.local_maps && !it.reference_work(feat.pts.len()) { return; }
            let dp: Vec<Pt> = feat.pts.iter().map(|&(la, lo)| it.project(&mv, la as f64 / 1e5, lo as f64 / 1e5)).collect();
            if dp.len() < 2 {
                continue;
            }
            let saved_f = it.st.fill;
            let saved_s = it.st.stroke;
            it.st.fill = fill_id;
            it.st.stroke = stroke_id;
            it.shape(it.poly(&dp, closed), fill_id != 0, stroke_id != 0, false, !closed);
            it.st.fill = saved_f;
            it.st.stroke = saved_s;
        }
        it.st.width = saved_w;
    }
    it.attributions.push((it.st.m, mv, "Natural Earth (public domain)".into(), it.st.clips.clone()));
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tiny() -> Vec<u8> {
        let mut b = b"NEB1".to_vec();
        b.push(1);
        b.push(1);
        b.push(0);
        b.extend_from_slice(&10f32.to_le_bytes());
        b.push(1);
        b.push(1);
        b.extend_from_slice(&1u32.to_le_bytes());
        b.extend_from_slice(&2u16.to_le_bytes());
        for n in [1i32, 2, 3, 4] {
            b.extend_from_slice(&n.to_le_bytes());
        }
        b
    }

    #[cfg(feature = "bundled-basemap")]
    #[test]
    fn cold_bundled_cache_does_not_renegotiate_receive_fuel() {
        let _request = crate::fuel::Scope::enter();
        assert!(crate::fuel::charge(crate::fuel::LIMIT));
        let cold = OnceLock::new();
        let scales = pack_cached(&cold).expect("complete pinned basemap with empty receive budget");
        assert!(!scales.is_empty());
        assert!(std::ptr::eq(scales, pack_cached(&cold).unwrap()));
        assert_eq!(crate::fuel::remaining(), 0);
        assert_eq!(set_basemap(&tiny()).unwrap_err(), crate::fuel::EXHAUSTED);
    }

    #[test]
    fn tiny_pack_parses() {
        let scales = parse(&tiny()).unwrap();
        assert_eq!(scales.len(), 1);
        assert_eq!(scales[0].layers[0].lines[0].pts, vec![(1, 2), (3, 4)]);
    }

    #[test]
    fn bad_packs_do_not_panic() {
        let mut huge_count = b"NEB1\x01\x01\x00".to_vec();
        huge_count.extend_from_slice(&1f32.to_le_bytes());
        huge_count.push(1);
        huge_count.push(1);
        huge_count.extend_from_slice(&50_000_000u32.to_le_bytes());
        let cases = [
            &b""[..],
            b"NOPE",
            b"NEB1",
            b"NEB1\x02\x01",
            huge_count.as_slice(),
            &[0u8; 64][..],
        ];
        for c in cases {
            let caught = std::panic::catch_unwind(|| parse(c));
            assert!(caught.is_ok(), "parser panicked");
            assert!(caught.unwrap().is_err());
            let caught = std::panic::catch_unwind(|| set_basemap(c));
            assert!(caught.is_ok(), "set_basemap panicked");
            assert!(caught.unwrap().is_err() || c.is_empty());
        }
        let mut cut = tiny();
        cut.pop();
        assert!(parse(&cut).is_err());
    }

    #[test]
    fn oversized_pack_is_rejected() {
        let b = vec![0u8; MAX_PACK_BYTES + 1];
        match parse(&b) {
            Err(e) => assert!(e.contains("8 MB"), "{e}"),
            Ok(_) => panic!("oversized pack was accepted"),
        }
        match set_basemap(&b) {
            Err(e) => assert!(e.contains("8 MB"), "{e}"),
            Ok(_) => panic!("oversized pack was installed"),
        }
    }

    #[test]
    fn prefixes_of_the_published_pack_do_not_panic() {
        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scribe/lib/ne_basemap.neb");
        let all = std::fs::read(&path).expect("neb");
        assert!(parse(&all).is_ok(), "the published pack should parse");
        for n in [0usize, 1, 4, 5, 6, 8, 16, 64, 256, 1024, 4096, all.len() / 2, all.len() - 1] {
            let caught = std::panic::catch_unwind(|| parse(&all[..n]));
            assert!(caught.is_ok(), "prefix {n} panicked");
            assert!(caught.unwrap().is_err(), "prefix {n} was accepted");
        }
    }
}
