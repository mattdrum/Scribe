//! Census cartographic boundaries and Gazetteer places, supplied by the receiver.
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
use crate::geom::{ellipse_segs, Pt};
use crate::view::{Interp, Mv};
use std::{io::Read, sync::OnceLock};

type XY = [i32; 2]; // longitude, latitude in 1e-4 degrees
type Region = (String, [i32; 4], XY, Vec<Vec<XY>>);
type Pack = (Vec<Region>, Vec<Region>, Vec<(String, i32, i32)>);

// Label sizes and town spacing are in card/page units, independent of the
// map's geographic zoom, so a zoomed template map and a statewide one stay
// readable. Cities read at about 6–7 page pixels; counties and states keep
// the existing size hierarchy (state > city > county).
const STATE_SIZE: f64 = 7.5;
const COUNTY_SIZE: f64 = 5.5;
const CITY_SIZE: f64 = 6.5;
const TOWN_SPACING: f64 = 17.;

fn pack() -> &'static Pack {
    static PACK: OnceLock<Option<Pack>> = OnceLock::new();
    static EMPTY: Pack = (Vec::new(), Vec::new(), Vec::new());
    PACK.get_or_init(|| {
        let bytes = include_bytes!("../assets/us-context.json.br");
        let mut raw = Vec::new();
        brotli::Decompressor::new(bytes.as_slice(), 16384).read_to_end(&mut raw).ok()?;
        let mut data: Pack = serde_json::from_slice(&raw).ok()?;
        for region in data.0.iter_mut().chain(&mut data.1) {
            for ring in &mut region.3 {
                let (mut last_x, mut last_y) = (0i32, 0i32);
                for [x, y] in ring {
                    last_x = last_x.checked_add(*x)?;
                    last_y = last_y.checked_add(*y)?;
                    *x = last_x;
                    *y = last_y;
                }
            }
        }
        Some(data)
    }).as_ref().unwrap_or(&EMPTY)
}

struct Visible<'a> {
    feature: &'a Region,
    shift: f64,
    bounds: [f64; 4],
}

fn visible(regions: &[Region], bbox: [f64; 4]) -> Vec<Visible<'_>> {
    let mut result = Vec::new();
    for region in regions {
        let [w, s, e, n] = region.1.map(|v| v as f64 / 1e4);
        let shift = ((bbox[0] + bbox[2] - w - e) / 720.).round() * 360.;
        let b = [
            (w + shift).max(bbox[0]),
            s.max(bbox[1]),
            (e + shift).min(bbox[2]),
            n.min(bbox[3]),
        ];
        if b[0] < b[2] && b[1] < b[3] {
            result.push(Visible {
                feature: region,
                shift,
                bounds: b,
            });
        }
    }
    result
}

fn contains(region: &Region, lon: f64, lat: f64) -> bool {
    let (x, y) = (lon * 1e4, lat * 1e4);
    let mut inside = false;
    for ring in &region.3 {
        for &[a, b] in ring.array_windows::<2>() {
            let [ax, ay] = a.map(f64::from);
            let [bx, by] = b.map(f64::from);
            if (ay > y) != (by > y) && x < (bx - ax) * (y - ay) / (by - ay) + ax {
                inside = !inside;
            }
        }
    }
    inside
}

fn outlines(it: &mut Interp, mv: &Mv, regions: &[Visible], bbox: [f64; 4], state: bool) {
    it.st.stroke = if state { 212 } else { 211 };
    it.st.width = if state { 3.1 } else { 1.45 };
    for region in regions {
        for ring in &region.feature.3 {
            if !it.reference_work(ring.len()) {
                return;
            }
            let mut path = Vec::new();
            for &[a, b] in ring.array_windows::<2>() {
                let x0 = f64::from(a[0]) / 1e4 + region.shift;
                let y0 = f64::from(a[1]) / 1e4;
                let x1 = f64::from(b[0]) / 1e4 + region.shift;
                let y1 = f64::from(b[1]) / 1e4;
                if x0.max(x1) < bbox[0]
                    || x0.min(x1) > bbox[2]
                    || y0.max(y1) < bbox[1]
                    || y0.min(y1) > bbox[3]
                {
                    if path.len() > 1 {
                        it.shape(it.poly(&path, false), false, true, false, true);
                    }
                    path.clear();
                    continue;
                }
                if path.is_empty() {
                    path.push(it.project(mv, y0, x0));
                }
                let p = it.project(mv, y1, x1);
                let prev = path.last().unwrap();
                if (p.0 - prev.0).hypot(p.1 - prev.1) > 0.8 {
                    path.push(p);
                }
            }
            if path.len() > 1 {
                it.shape(it.poly(&path, false), false, true, false, true);
            }
        }
    }
}

#[derive(Clone, Copy)]
enum Kind {
    State,
    County,
    City,
}

fn label(it: &mut Interp, frame: [f64; 4], p: Pt, name: &str, kind: Kind) -> bool {
    let (size, ink) = match kind {
        Kind::State => (STATE_SIZE, 212),
        Kind::County => (COUNTY_SIZE, 214),
        Kind::City => (CITY_SIZE, 215),
    };
    if !it.spend(name.len()) { return false; }
    let tw = crate::hershey::advance_width(0, name, size);
    let choices = match kind {
        Kind::City => [
            (p.0 + 4., p.1 - 2.),
            (p.0 + 4., p.1 + size + 2.),
            (p.0 - tw - 4., p.1 - 2.),
            (p.0 - tw - 4., p.1 + size + 2.),
        ],
        _ => [(p.0 - tw / 2., p.1 + size / 2.); 4],
    };
    for (x, y) in choices {
        let rect = (x - 3., y - size - 3., tw + 6., size + 6.);
        if rect.0 < frame[0] + 2.
            || rect.1 < frame[1] + 2.
            || rect.0 + rect.2 > frame[2] - 2.
            || rect.1 + rect.3 > frame[3] - 2.
            || it.reference_overlap(rect)
        {
            continue;
        }
        if matches!(kind, Kind::City) {
            it.st.fill = 215;
            it.st.stroke = 213;
            it.st.width = 1.6;
            it.shape(ellipse_segs(p.0, p.1, 2.2, 2.2), true, true, false, false);
            it.reserve_map_box(p.0 - 3., p.1 - 3., 6., 6.);
        }
        it.st.font = 0;
        it.st.width = 1.9;
        it.st.tsize = size;
        it.st.tcolor = 213;
        let start = it.reference_text_start();
        it.text_at(x, y, name, Some(0), 2.5);
        it.st.tcolor = ink;
        it.text_at(x, y, name, Some(0), 1.);
        it.remember_reference_text(start, rect);
        it.reserve_map_box(rect.0, rect.1, rect.2, rect.3);
        return true;
    }
    false
}

fn region_labels(
    it: &mut Interp,
    mv: &Mv,
    frame: [f64; 4],
    regions: &mut [Visible],
    kind: Kind,
    limit: usize,
) {
    let area = |v: &Visible| (v.bounds[2] - v.bounds[0]) * (v.bounds[3] - v.bounds[1]);
    regions.sort_by(|a, b| area(b).total_cmp(&area(a)));
    let mut count = 0usize;
    for region in regions {
        let [w, s, e, n] = region.bounds;
        let [ax, ay] = region.feature.2;
        let anchor = (f64::from(ax) / 1e4 + region.shift, f64::from(ay) / 1e4);
        let candidates = [
            anchor,
            ((w + e) / 2., (n + s) / 2.),
            (w + (e - w) * 0.5, s + (n - s) * 0.78),
            (w + (e - w) * 0.27, s + (n - s) * 0.7),
            (w + (e - w) * 0.73, s + (n - s) * 0.7),
            (w + (e - w) * 0.4, s + (n - s) * 0.28),
            (w + (e - w) * 0.72, s + (n - s) * 0.3),
        ];
        let name = if matches!(kind, Kind::State) {
            region.feature.0.to_uppercase()
        } else {
            region.feature.0.clone()
        };
        for (x, y) in candidates {
            if x < w || x > e || y < s || y > n {
                continue;
            }
            if !it.reference_work(region.feature.3.iter().map(Vec::len).fold(0usize, usize::saturating_add)) {
                return;
            }
            if contains(region.feature, x - region.shift, y)
                && label(it, frame, it.project(mv, y, x), &name, kind)
            {
                count = count.saturating_add(1);
                break;
            }
        }
        if count >= limit {
            break;
        }
    }
}

pub(crate) fn draw(it: &mut Interp, mv: &Mv, bbox: [f64; 4]) {
    if mv.proj > 1 || bbox[0] >= bbox[2] || bbox[1] >= bbox[3] {
        return;
    }
    let data = pack();
    if !it.reference_work(data.0.len().saturating_add(data.1.len()).saturating_add(data.2.len())) {
        return;
    }
    let mut states = visible(&data.0, bbox);
    let mut counties = visible(&data.1, bbox);
    if states.is_empty() && counties.is_empty() {
        return;
    }
    let prev = it.st.clone();
    let slots = it.slots.clone();
    let a = it.project(mv, bbox[3], bbox[0]);
    let b = it.project(mv, bbox[1], bbox[2]);
    let frame = [a.0.min(b.0), a.1.min(b.1), a.0.max(b.0), a.1.max(b.1)];
    let clip = crate::geom::rrect_segs(
        frame[0],
        frame[1],
        frame[2] - frame[0],
        frame[3] - frame[1],
        0.,
    );
    it.push_clip(&clip, false);
    it.st.fill = 0;
    it.st.dash = [].into();
    it.slots_color(210, (130, 137, 136, 155));
    it.slots_color(211, (72, 78, 102, 255));
    it.slots_color(212, (255, 255, 248, 235));
    it.slots_color(213, (77, 83, 81, 255));
    it.slots_color(214, (39, 50, 54, 255));
    let show_counties = bbox[2] - bbox[0] < 40.;
    if show_counties {
        outlines(it, mv, &counties, bbox, false);
    }
    outlines(it, mv, &states, bbox, true);
    region_labels(it, mv, frame, &mut states, Kind::State, 8);

    // Reserve space for the larger cities before choosing county and smaller town labels.
    let mut towns = Vec::new();
    for (name, x, y) in &data.2 {
        let mut lon = f64::from(*x) / 1e4;
        let lat = f64::from(*y) / 1e4;
        lon += ((0.5 * (bbox[0] + bbox[2]) - lon) / 360.).round() * 360.;
        if lon >= bbox[0] && lon <= bbox[2] && lat >= bbox[1] && lat <= bbox[3] {
            towns.push((name, it.project(mv, lat, lon)));
        }
    }
    let mut count = 0usize;
    let mut placed = Vec::new();
    for (index, (name, p)) in towns.iter().enumerate() {
        if index == 4 && show_counties {
            region_labels(it, mv, frame, &mut counties, Kind::County, 8);
        }
        if it.reference_cities.iter().any(|(city, q)| city.eq_ignore_ascii_case(name)
            && (p.0-q.0).hypot(p.1-q.1) < 16.) { continue; }
        if count >= 16 {
            break;
        }
        if placed
            .iter()
            .any(|q: &Pt| (q.0 - p.0).hypot(q.1 - p.1) < TOWN_SPACING)
        {
            continue;
        }
        if label(it, frame, *p, name, Kind::City) {
            count = count.saturating_add(1);
            placed.push(*p);
        }
    }
    if towns.len() <= 4 && show_counties {
        region_labels(it, mv, frame, &mut counties, Kind::County, 8);
    }
    it.attributions.push((
        prev.m,
        mv.clone(),
        "U.S. Census Bureau cartographic boundaries and Gazetteer places (public domain)".into(),
        prev.clips.clone(),
    ));
    it.st = prev;
    it.slots = slots;
}
