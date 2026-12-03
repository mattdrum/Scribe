//! Bundled Natural Earth basemap (NEB1). Public domain. The stream does not carry it.

use crate::geom::Pt;
use crate::view::Interp;
#[cfg(feature = "bundled-basemap")]
use std::sync::OnceLock;

struct Feat {
    pts: Vec<(i32, i32)>,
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
fn pack() -> &'static Vec<Scale> {
    static P: OnceLock<Vec<Scale>> = OnceLock::new();
    P.get_or_init(|| parse(include_bytes!("../../../scribe/lib/ne_basemap.neb")))
}

/// A pack installed at runtime. When set, it is drawn instead of the compiled-in pack.
/// The browser preview leaves `bundled-basemap` off and installs the bytes after a fetch.
static LOADED: std::sync::Mutex<Option<Vec<Scale>>> = std::sync::Mutex::new(None);

/// Install a Natural Earth `NEB1` pack, or clear it when `bytes` is empty.
pub fn set_basemap(bytes: &[u8]) -> Result<(), String> {
    if bytes.is_empty() {
        *LOADED.lock().unwrap_or_else(|e| e.into_inner()) = None;
        return Ok(());
    }
    if bytes.len() < 6 || &bytes[..4] != b"NEB1" {
        return Err("not a Natural Earth basemap".into());
    }
    let scales = parse(bytes);
    if scales.is_empty() {
        return Err("basemap has no scales".into());
    }
    *LOADED.lock().unwrap_or_else(|e| e.into_inner()) = Some(scales);
    Ok(())
}

fn parse(b: &[u8]) -> Vec<Scale> {
    assert!(b.starts_with(b"NEB1"), "basemap magic");
    let mut p = 4usize;
    let ver = b[p];
    let nscales = b[p + 1] as usize;
    p += 2;
    assert_eq!(ver, 1);
    let mut scales = Vec::with_capacity(crate::read::cap(nscales));
    for _ in 0..nscales {
        let _sid = b[p];
        let span = f32::from_le_bytes(b[p + 1..p + 5].try_into().unwrap());
        p += 5;
        let nlay = b[p] as usize;
        p += 1;
        let mut layers = Vec::with_capacity(crate::read::cap(nlay));
        for _ in 0..nlay {
            let kind = b[p];
            p += 1;
            let count = u32::from_le_bytes(b[p..p + 4].try_into().unwrap()) as usize;
            p += 4;
            let mut lines = Vec::new();
            let mut places = Vec::new();
            if kind == 7 {
                for _ in 0..count {
                    let lat = i32::from_le_bytes(b[p..p + 4].try_into().unwrap());
                    let lon = i32::from_le_bytes(b[p + 4..p + 8].try_into().unwrap());
                    p += 8;
                    let n = b[p] as usize;
                    p += 1;
                    let name = String::from_utf8_lossy(&b[p..p + n]).into_owned();
                    p += n;
                    places.push(Place { lat, lon, name });
                }
            } else {
                for _ in 0..count {
                    let n = u16::from_le_bytes(b[p..p + 2].try_into().unwrap()) as usize;
                    p += 2;
                    let mut pts = Vec::with_capacity(crate::read::cap(n));
                    for _ in 0..n {
                        let lat = i32::from_le_bytes(b[p..p + 4].try_into().unwrap());
                        let lon = i32::from_le_bytes(b[p + 4..p + 8].try_into().unwrap());
                        p += 8;
                        pts.push((lat, lon));
                    }
                    lines.push(Feat { pts });
                }
            }
            layers.push(Layer { kind, lines, places });
        }
        scales.push(Scale { span, layers });
    }
    scales
}

fn hits(pts: &[(i32, i32)], la0: i32, la1: i32, lo0: i32, lo1: i32) -> bool {
    let mut min_la = i32::MAX;
    let mut max_la = i32::MIN;
    let mut min_lo = i32::MAX;
    let mut max_lo = i32::MIN;
    for &(la, lo) in pts {
        min_la = min_la.min(la);
        max_la = max_la.max(la);
        min_lo = min_lo.min(lo);
        max_lo = max_lo.max(lo);
        if la >= la0 && la <= la1 && lo >= lo0 && lo <= lo1 {
            return true;
        }
    }
    !(max_la < la0 || min_la > la1 || max_lo < lo0 || min_lo > lo1)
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
        paint(it, pack());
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
    let la0 = ((mv.la0.min(mv.la1) - 0.5) * 1e5) as i32;
    let la1 = ((mv.la0.max(mv.la1) + 0.5) * 1e5) as i32;
    let lo0 = ((mv.lo0.min(mv.lo1) - 0.5) * 1e5) as i32;
    let lo1 = ((mv.lo0.max(mv.lo1) + 0.5) * 1e5) as i32;
    for layer in &scale.layers {
        if layer.kind == 7 {
            if span > 8.0 {
                continue;
            }
            it.slots_color(249, (40, 40, 40, 255));
            for pl in &layer.places {
                if pl.lat < la0 || pl.lat > la1 || pl.lon < lo0 || pl.lon > lo1 {
                    continue;
                }
                let p = it.project(&mv, pl.lat as f64 / 1e5, pl.lon as f64 / 1e5);
                let saved_f = it.st.fill;
                let saved_s = it.st.stroke;
                it.st.fill = 250;
                it.st.stroke = 0;
                it.shape(crate::geom::ellipse_segs(p.0, p.1, 2.2, 2.2), true, false, false, false);
                it.st.fill = saved_f;
                it.st.stroke = saved_s;
                if span < 4.0 && !pl.name.is_empty() {
                    it.text_at(p.0 + 5.0, p.1 + it.st.tsize / 2.0 - 1.0, &pl.name, Some(0), 1.0);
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
            if !hits(&feat.pts, la0, la1, lo0, lo1) {
                continue;
            }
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
