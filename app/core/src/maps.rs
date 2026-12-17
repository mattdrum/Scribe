//! Map projections and the map drawing ops used by the ham and SAR samples.
//! Geodesics are Karney / WGS84 via geographiclib (the same library the reference uses).

#![deny(clippy::indexing_slicing, clippy::arithmetic_side_effects)]

use crate::casts::{f64_i64, f64_u8, f64_usize};
use crate::geom::{Pt, Seg};
use crate::hershey;
use crate::view::{Interp, Mv, Slot};
use geographiclib_rs::{DirectGeodesic, Geodesic, InverseGeodesic};
use serde_json::Value;
use std::sync::OnceLock;

const KM_PER_DEG: f64 = 6371.0088 * std::f64::consts::PI / 180.0;
const HALF_KM: f64 = 20003.931;

pub fn is_map(name: &str) -> bool {
    matches!(name, "MOPT" | "MWPT" | "MROUTE" | "MTRACK" | "MAREA" | "MRINGS" | "MLINE" | "MRAY" | "MGRID" | "MSCALE" | "MNORTH" | "MLEGEND" | "MCOORD" | "MTEXT" | "MDECL" | "MLAYER")
}

pub fn ease(ease: u8, keys: &[(f64, f64)], mut t: f64) -> f64 {
    let (Some(&first), Some(&last)) = (keys.first(), keys.last()) else { return 0.0 };
    let cyc = ease & 0x80 != 0;
    let ease = ease & 0x7f;
    if cyc && keys.len() > 1 && t > last.0 {
        let span = last.0 - first.0;
        if span > 0.0 {
            t = first.0 + (t - first.0) % span;
        }
    }
    if t <= first.0 {
        return first.1;
    }
    for w in keys.windows(2) {
        let &[(t0, v0), (t1, v1)] = w else { continue };
        if t <= t1 {
            if ease == 1 || t1 == t0 {
                return v0;
            }
            let mut u = (t - t0) / (t1 - t0);
            if ease == 2 {
                u = u * u * (3.0 - 2.0 * u);
            }
            return v0 + (v1 - v0) * u;
        }
    }
    last.1
}

thread_local! {
    static PREVIEW_DAY: std::cell::Cell<Option<i64>> = const { std::cell::Cell::new(None) };
    static SPHERE: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

const R_SPHERE_M: f64 = 6_371_008.8;

pub(crate) fn set_sphere(on: bool) {
    SPHERE.with(|c| c.set(on));
}

fn g84() -> Geodesic {
    if SPHERE.with(std::cell::Cell::get) { Geodesic::new(R_SPHERE_M, 0.0) } else { Geodesic::wgs84() }
}

fn e2_now() -> f64 {
    if SPHERE.with(std::cell::Cell::get) { 0.0 } else { let f = 1.0 / 298.257_223_563; f * (2.0 - f) }
}

fn psi(phi: f64) -> f64 {
    let e = e2_now().sqrt();
    phi.tan().asinh() - e * (e * phi.sin()).atanh()
}

fn phi_of(ps: f64) -> f64 {
    let e = e2_now().sqrt();
    let mut phi = 2.0 * ps.exp().atan() - std::f64::consts::FRAC_PI_2;
    for _ in 0..8 {
        phi = (ps + e * (e * phi.sin()).atanh()).tanh().asin();
    }
    phi
}

fn rhumb_points(a: (f64, f64), b: (f64, f64), n: usize) -> Vec<(f64, f64)> {
    let n = n.max(1);
    let (p1, p2) = (a.0.clamp(-89.9999, 89.9999).to_radians(), b.0.clamp(-89.9999, 89.9999).to_radians());
    let dlon = wrap(b.1 - a.1);
    let (s1, s2) = (psi(p1), psi(p2));
    (0..=n)
        .map(|i| {
            let t = i as f64 / n as f64;
            (phi_of(s1 + (s2 - s1) * t).to_degrees(), wrap(a.1 + dlon * t))
        })
        .collect()
}

fn merid(lat: f64) -> f64 {
    let s: f64 = g84().inverse(0.0, 0.0, lat.abs(), 0.0);
    s.copysign(lat)
}

/// (distance km, azimuth degrees) of the constant-bearing line, as Python's Earth.rhumb
fn rhumb(a: (f64, f64), b: (f64, f64)) -> (f64, f64) {
    let (la1, la2) = (a.0.clamp(-89.9999, 89.9999), b.0.clamp(-89.9999, 89.9999));
    let (p1, p2) = (la1.to_radians(), la2.to_radians());
    let dlon = wrap(b.1 - a.1).to_radians();
    let dpsi = psi(p2) - psi(p1);
    let az = dlon.atan2(dpsi);
    let s = if dpsi.abs() < 1e-12 {
        let pm = (p1 + p2) / 2.0;
        let ax = if SPHERE.with(std::cell::Cell::get) { R_SPHERE_M } else { 6_378_137.0 };
        dlon.abs() * ax * pm.cos() / (1.0 - e2_now() * pm.sin().powi(2)).sqrt()
    } else {
        ((merid(la2) - merid(la1)) / az.cos()).abs()
    };
    (s / 1000.0, az.to_degrees().rem_euclid(360.0))
}

fn wrap(lon: f64) -> f64 {
    (lon + 540.0).rem_euclid(360.0) - 180.0
}

pub fn project_aeqd(mv: &Mv, lat: f64, lon: f64) -> Pt {
    let rpx = mv.w.min(mv.h) / 2.0;
    let sc = rpx / (mv.la1.max(1e-6) * KM_PER_DEG);
    let (e, n) = aeqd_km(mv.la0, mv.lo0, lat, lon);
    Pt(mv.x + mv.w / 2.0 + e * sc, mv.y + mv.h / 2.0 - n * sc)
}

fn aeqd_km(lat0: f64, lon0: f64, lat: f64, lon: f64) -> (f64, f64) {
    if (lat - lat0).abs() < 1e-12 && wrap(lon - lon0).abs() < 1e-12 {
        return (0.0, 0.0);
    }
    let g = g84();
    let (s_m, azi, _, _): (f64, f64, f64, f64) = g.inverse(lat0, lon0, lat, lon);
    let a = azi.to_radians();
    let s = s_m / 1000.0;
    (s * a.sin(), s * a.cos())
}

fn dist_km(a: (f64, f64), b: (f64, f64)) -> f64 {
    let g = g84();
    let s: f64 = g.inverse(a.0, a.1, b.0, b.1);
    s / 1000.0
}

fn bearing(a: (f64, f64), b: (f64, f64)) -> f64 {
    let g = g84();
    let (_s, azi, _, _): (f64, f64, f64, f64) = g.inverse(a.0, a.1, b.0, b.1);
    (azi + 360.0) % 360.0
}

fn dest(lat: f64, lon: f64, brg: f64, d_km: f64) -> (f64, f64) {
    let g = g84();
    let (la, lo, _): (f64, f64, f64) = g.direct(lat, lon, brg, d_km * 1000.0);
    (la, wrap(lo))
}

fn gc(a: (f64, f64), b: (f64, f64), n: usize) -> Vec<(f64, f64)> {
    if (a.0 - b.0).abs() < 1e-12 && (a.1 - b.1).abs() < 1e-12 {
        return vec![a, b];
    }
    let g = g84();
    let (s, azi, _, _): (f64, f64, f64, f64) = g.inverse(a.0, a.1, b.0, b.1);
    let n = n.max(1);
    (0..=n)
        .map(|i| {
            let (la, lo, _): (f64, f64, f64) = g.direct(a.0, a.1, azi, s * i as f64 / n as f64);
            (la, wrap(lo))
        })
        .collect()
}

fn ll(v: &Value, i: usize) -> f64 {
    v.get(i).map(|x| x.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5
}

pub fn map_op(it: &mut Interp, name: &str, a: &[Value]) {
    set_sphere(it.st.mapopt.sphere);
    match name {
        "MOPT" => {
            it.st.mapopt.collide = a.get(1).map(|v| v.as_u64().unwrap_or(0) & 1 != 0).unwrap_or(false);
            it.st.mapopt.halo = a.get(1).map(|v| v.as_u64().unwrap_or(0) & 2 == 0).unwrap_or(true);
            it.st.mapopt.units = a.get(2).and_then(|v| v.as_u64()).and_then(|v| u8::try_from(v).ok()).unwrap_or_default();
            it.st.mapopt.fmt = a.get(3).and_then(|v| v.as_u64()).and_then(|v| u8::try_from(v).ok()).unwrap_or_default();
            let ext = a.get(4).and_then(|v| v.as_u64()).unwrap_or(0);
            it.st.mapopt.sphere = ext & 1 != 0;
            it.st.mapopt.magnetic = ext & 2 != 0;
            it.st.mapopt.date_days = a.get(5).and_then(Value::as_i64);
            let datum = a.get(6).and_then(|v| v.as_u64()).unwrap_or(0);
            it.st.mapopt.datum = if datum <= 7 { u8::try_from(datum).unwrap_or(0) } else { 0 };
        }
        "MWPT" => h_wpt(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0), a.get(3).map(|v| v.as_f64().unwrap_or(16.0)).unwrap_or(16.0)),
        "MROUTE" => h_route(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MTRACK" => h_track(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MAREA" => h_area(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0), a.get(3).and_then(|v| v.as_u64()).unwrap_or(0), a.get(4).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MRINGS" => h_rings(it, a),
        "MLINE" => h_line(it, a),
        "MRAY" => h_ray(it, a),
        "MGRID" => h_grid(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(Value::as_u64).unwrap_or(1), a.get(3).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MSCALE" => h_scale(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MNORTH" => h_north(it, a.get(2).map(|v| v.as_f64().unwrap_or(28.0)).unwrap_or(28.0), a.get(1).and_then(|v| v.as_u64()).unwrap_or(3)),
        "MLEGEND" => h_legend(it, a),
        "MCOORD" => h_coord(it, a),
        "MTEXT" => {
            let Some(mv) = it.st.map.clone() else { return };
            let p = it.project(&mv, ll(&Value::Array(a.to_vec()), 1), ll(&Value::Array(a.to_vec()), 2));
            let label = a.last().and_then(|v| v.as_str()).unwrap_or("");
            // Python h_mtext: operand 3 b0 draws a dot of radius 2.2 at the anchor.
            if a.get(3).and_then(|v| v.as_u64()).unwrap_or(0) & 1 != 0 && inside(&mv, p, 2.0) {
                let saved = it.st.clone();
                it.st.fill = it.st.stroke;
                it.shape(crate::geom::ellipse_segs(p.0, p.1, 2.2, 2.2), true, false, false, false);
                it.st = saved;
            }
            if !label.is_empty() {
                let sz = it.st.tsize.clamp(6.0, 12.0);
                if !(name == "MTEXT" && it.map_label_lb(p.0, p.1, label, sz, None)) {
                    place_lines(it, &mv, p, &[label.to_owned()], DEFAULT_ORDER, 12.0, 5.0);
                }
            }
        }
        "MDECL" => h_decl(it, a),
        "MLAYER" => h_layer(it, a),
        _ => {}
    }
}

fn inside(mv: &Mv, p: Pt, margin: f64) -> bool {
    if mv.proj == 2 {
        let r = mv.w.min(mv.h) / 2.0 - margin;
        let c = Pt(mv.x + mv.w / 2.0, mv.y + mv.h / 2.0);
        (p.0 - c.0).hypot(p.1 - c.1) <= r
    } else {
        p.0 >= mv.x + margin && p.0 <= mv.x + mv.w - margin && p.1 >= mv.y + margin && p.1 <= mv.y + mv.h - margin
    }
}

fn h_wpt(it: &mut Interp, wid: u64, flags: u64, size: f64) {
    let Some(mv) = it.st.map.clone() else { return };
    if wid == 0 {
        let len = it.wpt.len();
        let cmp = usize::try_from(len.checked_ilog2().unwrap_or(0)).unwrap_or(usize::MAX);
        if !it.spend(len.saturating_mul(cmp.saturating_add(1))) { return; }
    }
    let mut items: Vec<_> = if wid == 0 { it.wpt.values().cloned().collect() } else { it.wpt.get(&wid).cloned().into_iter().collect() };
    items.sort_by_key(|w| w.get(1).and_then(|v| v.as_u64()).unwrap_or(0));
    for w in items {
        if !it.spend(1) { break; }
        let la = ll(&w, 2);
        let lo = ll(&w, 3);
        let p = it.project(&mv, la, lo);
        if !inside(&mv, p, 2.0) {
            continue;
        }
        let sym = w.get(6).and_then(|v| v.as_u64()).unwrap_or(0);
        // map symbols live at 512 + index
        let sid = if sym < 512 { sym.checked_add(512).unwrap_or(sym) } else { sym };
        if it.st.lbox.as_ref().is_some_and(|b| b.nosym) {
            // the label box replaces the marker symbol
        } else if it.syms.contains_key(&sid) {
            let body = it.syms.get(&sid).cloned().unwrap_or_default();
            let saved = it.st.clone();
            let sc = size / 32.0 * 16.0;
            it.st.m = crate::geom::mul(it.st.m, [sc / 16.0, 0.0, 0.0, sc / 16.0, p.0, p.1]);
            it.exec(&body);
            it.st = saved;
        } else {
            it.shape(crate::geom::ellipse_segs(p.0, p.1, size * 0.18, size * 0.18), true, true, false, false);
        }
        it.reserve_map_box(p.0 - size / 2.0, p.1 - size, size, size);
        let mut lines = Vec::new();
        if flags & 1 != 0 {
            if let Some(n) = w.get(7).and_then(|v| v.as_str()) {
                if !n.is_empty() { lines.push(n.to_string()); }
            }
        }
        if flags & 2 != 0 {
            if let Some(ele) = w.get(4).and_then(|v| v.as_f64()) {
                lines.push(format!("{:.0} m", ele / 10.0));
            }
        }
        // Python h_mwpt: b2 comment, b3 time (UTC HH:MMZ), b4 coordinates in the map format.
        if flags & 4 != 0 {
            if let Some(c) = w.get(8).and_then(|v| v.as_str()) {
                if !c.is_empty() { lines.push(c.to_string()); }
            }
        }
        if flags & 8 != 0 {
            if let Some(t) = w.get(5).and_then(|v| v.as_i64()) {
                lines.push(clock_hm(t));
            }
        }
        if flags & 16 != 0 {
            lines.push(fmt_coord(la, lo, u64::from(it.st.mapopt.fmt)));
        }
        if !lines.is_empty() {
            let text = lines.join(" ");
            let (lax, lay) = (p.0 + size / 2.0 - 5.0, p.1 - if sym == 0 { size * 0.6 } else { 0.0 });
            if !it.map_label_lb(lax, lay, &text, it.st.tsize.clamp(6.0, 14.0), None) {
                place_lines(it, &mv, Pt(lax, lay), &lines, DEFAULT_ORDER, 14.0, 5.0);
            }
        }
    }
}

fn h_route(it: &mut Interp, rid: u64, flags: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let Some(rt) = it.route.get(&rid).cloned() else { return };
    let items = rt.get(4).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
    let mut llpts = Vec::new();
    for itx in items {
        if !it.spend(1) { return; }
        if itx.get(0).and_then(|v| v.as_str()) == Some("w") {
            let id = itx.get(1).and_then(|v| v.as_u64()).unwrap_or(0);
            if let Some(w) = it.wpt.get(&id) {
                llpts.push((ll(w, 2), ll(w, 3)));
            }
        } else {
            llpts.push((ll(itx, 1), ll(itx, 2)));
        }
    }
    if llpts.len() < 2 {
        return;
    }
    let mut line = Vec::new();
    for w in llpts.windows(2) {
        let &[a, b] = w else { continue };
        let seg = if flags & 32 != 0 {
            let n = f64_usize(dist_km(a, b) / 60.0).saturating_add(2);
            let n = n.clamp(2, 96);
            if !it.spend(n) { return; }
            gc(a, b, n)
        } else {
            if !it.spend(2) { return; }
            vec![a, b]
        };
        for (i, q) in seg.into_iter().enumerate() {
            if i == 0 && !line.is_empty() {
                continue;
            }
            line.push(it.project(&mv, q.0, q.1));
        }
    }
    it.shape(it.poly(&line, false), false, true, false, true);
    let px: Vec<Pt> = llpts.iter().map(|&(la, lo)| it.project(&mv, la, lo)).collect();
    // Python _h_mroute: b2 arrows at leg midpoints, b4 numbered circles at the route points.
    if flags & 4 != 0 && !it.in_marker_row() {
        for w in px.windows(2) {
            let [a, b] = w else { continue };
            if !it.spend(1) { break; }
            let mid = ((a.0 + b.0) / 2.0, (a.1 + b.1) / 2.0);
            let (ux, uy) = (b.0 - a.0, b.1 - a.1);
            let l = ux.hypot(uy);
            let l = if l == 0.0 { 1.0 } else { l };
            draw_arrow_sized(it, Pt(mid.0 - ux / l * 6.0, mid.1 - uy / l * 6.0), Pt(mid.0 + ux / l * 4.0, mid.1 + uy / l * 4.0), 7.0);
        }
    }
    if flags & 16 != 0 {
        for (i, p) in px.iter().enumerate() {
            if !it.spend(1) { break; }
            let saved = it.st.clone();
            it.slots_color(236, (255, 255, 255, 255));
            it.st.fill = 237;
            it.st.width = 1.0;
            it.shape(crate::geom::ellipse_segs(p.0, p.1, 6.5, 6.5), true, true, false, false);
            it.st = saved;
            centred_text(it, p.0, p.1 + 3.0, &i.saturating_add(1).to_string(), 8.0);
        }
    }
    let mut total = 0.0;
    if flags & 1 != 0 || flags & 2 != 0 || flags & 8 != 0 {
        for w in llpts.windows(2) {
            let &[a, z] = w else { continue };
            total += dist_km(a, z);
        }
    }
    if flags & 1 != 0 || flags & 2 != 0 {
        for w in llpts.windows(2) {
            let &[a, z] = w else { continue };
            if !it.spend(1) { break; }
            let d = dist_km(a, z);
            let b = bearing(a, z);
            let pa = it.project(&mv, a.0, a.1);
            let pb = it.project(&mv, z.0, z.1);
            let mut parts = Vec::new();
            if flags & 1 != 0 { parts.push(fmt_dist(d, it.st.mapopt.units)); }
            if flags & 2 != 0 { parts.push(format!("{b:03.0}°")); }
            let mid = Pt((pa.0 + pb.0) / 2.0, (pa.1 + pb.1) / 2.0);
            place_lines(it, &mv, mid, &[parts.join("  ")], &["N", "S", "NE", "SW", "NW", "SE", "E", "W"], 10.0, 4.0);
        }
    }
    // Python _h_mroute: b3 "Total <distance>" at the last route point, dark red.
    if flags & 8 != 0 {
        if let Some(end) = px.last() {
            let saved = it.st.clone();
            it.slots_color(235, (120, 20, 20, 255));
            it.st.tcolor = 236;
            place_lines(it, &mv, *end, &[format!("Total {}", fmt_dist(total, it.st.mapopt.units))], &["SE", "E", "S", "NE", "W"], 10.0, 5.0);
            it.st = saved;
        }
    }
}

fn h_track(it: &mut Interp, tid: u64, flags: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let Some(tk) = it.track.get(&tid).cloned() else { return };
    let segs = tk.get(4).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
    let has_e = tk.get(3).and_then(|v| v.as_u64()).unwrap_or(0) & 1 != 0;
    let (mut lo_e, mut hi_e) = (f64::MAX, f64::MIN);
    let (mut first, mut last) = (None, None);
    let (mut distance, mut ascent) = (0.0, 0.0);
    let (mut start, mut end) = (i64::MAX, i64::MIN);
    for sg in segs {
        if let Some(a) = sg.as_array() {
            if !it.spend(a.len().saturating_add(1)) { return; }
            if flags & 4 != 0 {
                for t in a.iter().filter_map(|p| p.get(3).and_then(Value::as_i64)) {
                    start = start.min(t);
                    end = end.max(t);
                }
                for pair in a.windows(2) {
                    let [p, q] = pair else { continue };
                    distance += dist_km((ll(p, 0), ll(p, 1)), (ll(q, 0), ll(q, 1)));
                    if let (Some(a), Some(b)) = (p.get(2).and_then(Value::as_f64), q.get(2).and_then(Value::as_f64)) {
                        ascent += (b - a).max(0.0) / 10.0;
                    }
                }
            }
            first = first.or(a.first());
            last = a.last().or(last);
            for e in a.iter().filter_map(|p| p.get(2).and_then(Value::as_f64)) {
                lo_e = lo_e.min(e);
                hi_e = hi_e.max(e);
            }
        }
    }
    let (Some(first), Some(last)) = (first, last) else { return };
    for sg in segs {
        let Some(sg) = sg.as_array() else { continue };
        if sg.len() < 2 { continue; }
        if !it.spend(sg.len()) { break; }
        if flags & 2 != 0 && has_e && hi_e > lo_e {
            for w in sg.windows(2) {
                let [a, b] = w else { continue };
                let e = (a.get(2).and_then(|v| v.as_f64()).unwrap_or(lo_e) + b.get(2).and_then(|v| v.as_f64()).unwrap_or(lo_e)) / 2.0;
                let t = ((e - lo_e) / (hi_e - lo_e)).clamp(0.0, 1.0);
                let col = ramp(t);
                it.slots_color(239, col);
                let saved = it.st.stroke;
                it.st.stroke = 240;
                let p0 = it.project(&mv, ll(a, 0), ll(a, 1));
                let p1 = it.project(&mv, ll(b, 0), ll(b, 1));
                it.shape(vec![Seg::M(p0), Seg::L(p1)], false, true, false, true);
                it.st.stroke = saved;
            }
        } else {
            let px: Vec<Pt> = sg.iter().map(|p| it.project(&mv, ll(p, 0), ll(p, 1))).collect();
            it.shape(it.poly(&px, false), false, true, false, true);
        }
        // Python _h_mtrack: b3 distance ticks every map unit, with the tick number beside each.
        if flags & 8 != 0 {
            let u = unit_km(it.st.mapopt.units).0;
            let (mut cum, mut k, mut nxt) = (0.0f64, 0usize, u);
            'ticks: for w in sg.windows(2) {
                let [a, b] = w else { continue };
                let d = dist_km((ll(a, 0), ll(a, 1)), (ll(b, 0), ll(b, 1)));
                let p0 = it.project(&mv, ll(a, 0), ll(a, 1));
                let p1 = it.project(&mv, ll(b, 0), ll(b, 1));
                while d.is_finite() && cum + d >= nxt && d > 0.0 {
                    if !it.spend(1) { break 'ticks; }
                    let f = (nxt - cum) / d;
                    let p = (p0.0 + (p1.0 - p0.0) * f, p0.1 + (p1.1 - p0.1) * f);
                    let (dx, dy) = (p1.0 - p0.0, p1.1 - p0.1);
                    let l = dx.hypot(dy);
                    let l = if l == 0.0 { 1.0 } else { l };
                    let (nx, ny) = (-dy / l * 4.5, dx / l * 4.5);
                    it.shape(vec![Seg::M(Pt(p.0 - nx, p.1 - ny)), Seg::L(Pt(p.0 + nx, p.1 + ny))], false, true, false, true);
                    k = k.saturating_add(1);
                    let saved = it.st.talign;
                    it.st.talign = 1;
                    py_label_lines_at(it, p.0 + nx * 1.6, p.1 + ny * 1.6, &k.to_string());
                    it.st.talign = saved;
                    let next_tick = nxt + u;
                    if next_tick <= nxt { break 'ticks; }
                    nxt = next_tick;
                }
                cum += d;
            }
        }
    }
    if flags & 1 != 0 {
        let a = it.project(&mv, ll(first, 0), ll(first, 1));
        let b = it.project(&mv, ll(last, 0), ll(last, 1));
        it.slots_color(238, (40, 170, 70, 255));
        it.slots_color(237, (215, 40, 40, 255));
        let saved = it.st.fill;
        it.st.fill = 239;
        it.shape(crate::geom::ellipse_segs(a.0, a.1, 4.5, 4.5), true, true, false, false);
        it.st.fill = 238;
        it.shape(crate::geom::rrect_segs(b.0 - 4.0, b.1 - 4.0, 8.0, 8.0, 0.0), true, true, false, false);
        it.st.fill = saved;
    }
    if flags & 4 != 0 {
        let b = it.project(&mv, ll(last, 0), ll(last, 1));
        let name = tk.get(2).and_then(|v| v.as_str()).unwrap_or("");
        let mut parts = Vec::new();
        if !name.is_empty() { parts.push(format!("{name}:")); }
        parts.push(fmt_dist(distance, it.st.mapopt.units));
        if has_e {
            parts.push(if it.st.mapopt.units == 1 { format!("+{:.0} ft", ascent * 3.28084) } else { format!("+{ascent:.0} m") });
        }
        if end >= start {
            let t = end.saturating_sub(start);
            parts.push(if t >= 3600 { format!("{}h{:02}m", t / 3600, t % 3600 / 60) } else { format!("{}m{:02}s", t / 60, t % 60) });
        }
        place_lines(it, &mv, b, &[parts.join("  ")], &["E", "SE", "NE", "S", "N", "W"], 10.0, 9.0);
    }
}

fn ramp(t: f64) -> (u8, u8, u8, u8) {
    let stops: [(f64, [u8; 3]); 5] = [(0.0, [40, 70, 170]), (0.35, [40, 160, 150]), (0.6, [150, 200, 60]), (0.8, [240, 170, 40]), (1.0, [215, 40, 40])];
    for w in stops.windows(2) {
        let &[(start, [r0, g0, b0]), (end, [r1, g1, b1])] = w else { continue };
        if t <= end {
            let f = (t - start) / (end - start);
            let mix = |a: u8, b: u8| f64_u8(f64::from(a) + (f64::from(b) - f64::from(a)) * f);
            return (mix(r0, r1), mix(g0, g1), mix(b0, b1), 255);
        }
    }
    (215, 40, 40, 255)
}

fn h_area(it: &mut Interp, aid: u64, flags: u64, rows: u64, cols: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let Some(ar) = it.area.get(&aid).cloned() else { return };
    let rings = ar.get(4).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
    for (i, ring) in rings.iter().enumerate() {
        if !it.spend(ring.as_array().map_or(1, |points| points.len().saturating_add(1))) { break; }
        let Some(ring) = ring.as_array() else { continue };
        let px: Vec<Pt> = ring.iter().map(|p| it.project(&mv, ll(p, 0), ll(p, 1))).collect();
        it.shape(it.poly(&px, true), i == 0, true, false, false);
    }
    let llr: Vec<Vec<(f64, f64)>> = rings.iter().filter_map(Value::as_array).filter(|r| r.len() >= 3)
        .map(|r| r.iter().map(|p| (ll(p, 0), ll(p, 1))).collect()).collect();
    let Some(outer) = llr.first() else { return };
    let pxr: Vec<Vec<Pt>> = llr.iter().map(|r| r.iter().map(|&(la, lo)| it.project(&mv, la, lo)).collect()).collect();
    let Some(outer_px) = pxr.first() else { return };
    let n0 = outer_px.len().max(1) as f64;
    let cen = (outer_px.iter().map(|p| p.0).sum::<f64>() / n0, outer_px.iter().map(|p| p.1).sum::<f64>() / n0);
    let size = it.st.tsize.clamp(6.0, 11.0);
    let grid = rows > 0 && cols > 0;
    // Python _h_marea: sector rows/columns, clipped to the outer ring, with A1-style labels.
    if grid && rows <= 1000 && cols <= 1000 {
        let la_hi = outer.iter().map(|q| q.0).fold(f64::MIN, f64::max);
        let la_lo = outer.iter().map(|q| q.0).fold(f64::MAX, f64::min);
        let lo_lo = outer.iter().map(|q| q.1).fold(f64::MAX, f64::min);
        let lo_hi = outer.iter().map(|q| q.1).fold(f64::MIN, f64::max);
        let saved = it.st.clone();
        it.push_clip(&it.poly(outer_px, true), false);
        it.st.fill = 0;
        it.st.dash = [].into();
        it.st.width = (saved.width / 2.0).max(1.0);
        let samples = 12usize;
        for i in 1..cols {
            if !it.spend(samples + 1) { break; }
            let lon = lo_lo + (lo_hi - lo_lo) * i as f64 / cols as f64;
            let pts: Vec<Pt> = (0..=samples).map(|k| it.project(&mv, la_hi + (la_lo - la_hi) * k as f64 / samples as f64, lon)).collect();
            it.shape(it.poly(&pts, false), false, true, false, true);
        }
        for j in 1..rows {
            if !it.spend(samples + 1) { break; }
            let lat = la_hi + (la_lo - la_hi) * j as f64 / rows as f64;
            let pts: Vec<Pt> = (0..=samples).map(|k| it.project(&mv, lat, lo_lo + (lo_hi - lo_lo) * k as f64 / samples as f64)).collect();
            it.shape(it.poly(&pts, false), false, true, false, true);
        }
        // Charge each containment scan (the whole outer ring) against the work budget before running it,
        // as label placement is charged, and stop the sector labels when the budget runs out.
        let ring_xy: Vec<(f64, f64)> = outer.iter().map(|&(la, lo)| (lo, la)).collect();
        let mut exhausted = false;
        for j in 0..rows {
            if exhausted { break; }
            for i in 0..cols {
                if !it.spend(ring_xy.len().saturating_add(1)) { exhausted = true; break; }
                it.steps = it.steps.saturating_add(ring_xy.len() as u64);
                if it.steps > crate::view::MAX_STEPS {
                    it.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
                    exhausted = true;
                    break;
                }
                let c = (la_hi + (la_lo - la_hi) * (j as f64 + 0.5) / rows as f64, lo_lo + (lo_hi - lo_lo) * (i as f64 + 0.5) / cols as f64);
                if in_ring((c.1, c.0), &ring_xy) {
                    let p = it.project(&mv, c.0, c.1);
                    let letter = char::from_u32(65u32.saturating_add(u32::try_from(i).unwrap_or(0))).unwrap_or('?');
                    it.slots_color(233, (60, 60, 60, 255));
                    it.st.tcolor = 234;
                    centred_text(it, p.0, p.1 + size * 0.35, &format!("{letter}{}", j.saturating_add(1)), size);
                }
            }
        }
        it.st = saved;
    }
    let name_only = flags & 1 != 0 && flags & 6 == 0;
    if name_only {
        if let Some(name) = ar.get(2).and_then(|v| v.as_str()) {
            if let Some(ring) = rings.first().and_then(|r| r.as_array()) {
                if let Some(p0) = ring.first() {
                    let p = it.project(&mv, ll(p0, 0), ll(p0, 1));
                    it.text_at(p.0, p.1 - 12.0, name, Some(1), 1.0);
                }
            }
        }
    }
    // Python _h_marea: b1 area, b2 perimeter, joined with the name.
    if flags & 6 != 0 {
        let mut lines: Vec<String> = Vec::new();
        if flags & 1 != 0 {
            if let Some(name) = ar.get(2).and_then(|v| v.as_str()) {
                if !name.is_empty() { lines.push(name.to_string()); }
            }
        }
        let (u, uname) = unit_km(it.st.mapopt.units);
        let area = ring_stats(outer).1 - llr.iter().skip(1).map(|r| ring_stats(r).1).sum::<f64>();
        let sq = area / (u * u);
        if flags & 2 != 0 {
            let num = if sq < 100.0 { format!("{sq:.1}") } else { thousands(sq) };
            lines.push(format!("{num} sq {uname}"));
        }
        if flags & 4 != 0 {
            lines.push(format!("P {}", fmt_dist(ring_stats(outer).0, it.st.mapopt.units)));
        }
        if !lines.is_empty() {
            let saved = it.st.clone();
            it.slots_color(232, (20, 20, 120, 255));
            it.st.tcolor = 233;
            if grid {
                let top = outer_px.iter().map(|p| p.1).fold(f64::MAX, f64::min);
                place_lines(it, &mv, Pt(cen.0, top), &lines, &["N", "S", "NE", "NW"], 11.0, 3.0);
            } else {
                place_lines(it, &mv, Pt(cen.0, cen.1), &lines, &["C", "N", "S"], 11.0, 0.0);
            }
            it.st = saved;
        }
    }
}

fn h_rings(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let la = a.get(1).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let lo = a.get(2).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let step = a.get(3).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 10.0;
    let count = a.get(4).and_then(|v| v.as_u64()).unwrap_or(0);
    let unit = a.get(5).and_then(|v| v.as_u64()).unwrap_or(0);
    let flags = a.get(6).and_then(|v| v.as_u64()).unwrap_or(0);
    let uk = match unit { 0 => 1.0, 1 => 1.609344, _ => 1.852 };
    let name = match unit { 0 => "km", 1 => "mi", _ => "nm" };
    // Rings past the half-circumference are skipped; a zero step never reaches that, so the count
    // (a stream value) is bounded as well.
    for k in 1..=count.min(1000) {
        if !it.spend(72) { break; }
        let r_km = k as f64 * step * uk;
        if r_km > HALF_KM - 1.0 || it.over_budget() { break; }
        let pts: Vec<Pt> = (0..=360).step_by(3).map(|b| {
            let (y, x) = dest(la, lo, b as f64, r_km);
            it.project(&mv, y, x)
        }).collect();
        it.shape(it.poly(&pts, false), false, true, false, true);
        // Python h_mrings: b0 labels, at the first of these compass points that is inside the frame.
        if flags & 1 != 0 {
            for az in [45.0, 135.0, 315.0, 225.0, 90.0, 0.0, 270.0, 180.0] {
                let (y, x) = dest(la, lo, az, r_km);
                let p = it.project(&mv, y, x);
                if inside(&mv, p, 14.0) {
                    let saved = it.st.clone();
                    it.slots_color(234, (70, 70, 70, 255));
                    it.st.tcolor = 235;
                    it.st.tsize = it.st.tsize.clamp(6.0, 9.0);
                    it.text_at(p.0, p.1 + it.st.tsize * 0.35, &format!("{} {name}", k as f64 * step), Some(1), 1.0);
                    it.st = saved;
                    break;
                }
            }
        }
    }
}

// km per map unit and its label, as the Python renderer's UNIT_KM / UNIT_NAME.
fn unit_km(units: u8) -> (f64, &'static str) {
    match units {
        1 => (1.609344, "mi"),
        2 => (1.852, "nm"),
        _ => (1.0, "km"),
    }
}

/// The browser supplies its local calendar day. Clockless receivers keep the reference date.
pub fn set_preview_day(days: i32) {
    PREVIEW_DAY.with(|d| d.set(Some(i64::from(days))));
}

fn map_year(it: &Interp) -> f64 {
    it.st.mapopt.date_days
        .or_else(|| it.newest_map_time.map(|t| t.div_euclid(86400).saturating_sub(20089)))
        .or_else(|| PREVIEW_DAY.with(std::cell::Cell::get))
        .map(crate::wmm::year_from_days)
        .unwrap_or_else(|| crate::wmm::decimal_year(2026, 12, 2))
}

fn decl_at(it: &Interp, la: f64, lo: f64) -> f64 {
    crate::wmm::declination(la, lo, map_year(it))
}

/// Python mapdraw text_width: degree signs take size * 0.5.
fn py_text_width(s: &str, size: f64) -> f64 {
    let parts: Vec<&str> = s.split('\u{b0}').collect();
    let w: f64 = parts.iter().map(|p| if p.is_empty() { 0.0 } else { crate::hershey::advance_width(0, p, size) }).sum();
    w + size * 0.5 * parts.len().saturating_sub(1) as f64
}

fn py_overlap(a: (f64, f64, f64, f64), b: (f64, f64, f64, f64)) -> f64 {
    let w = a.2.min(b.2) - a.0.max(b.0);
    let h = a.3.min(b.3) - a.1.max(b.1);
    if w > 0.0 && h > 0.0 { w * h } else { 0.0 }
}

type LabelRect = (f64, f64, f64, f64);

/// Return the text bounds and whether collision avoidance displaced the label,
/// or None when the renderer work budget ran out (the label is then not drawn).
fn py_place(it: &mut Interp, mv: &crate::view::Mv, ax: f64, ay: f64, lines: &[String], size: f64, prefer: &[&str], off: f64, skip_blocked: bool) -> Option<(LabelRect, bool)> {
    let wd = lines.iter().map(|l| py_text_width(l, size)).fold(0.0, f64::max);
    let hd = lines.len() as f64 * size * 1.25;
    let pos = |c: &str| -> (f64, f64) {
        match c {
            "E" => (1.0, 0.0), "NE" => (1.0, -1.0), "SE" => (1.0, 1.0), "N" => (0.0, -1.0),
            "S" => (0.0, 1.0), "W" => (-1.0, 0.0), "NW" => (-1.0, -1.0), "SW" => (-1.0, 1.0), _ => (0.0, 0.0),
        }
    };
    let (fx, fy, fw, fh) = (mv.x, mv.y, mv.w, mv.h);
    let mut best: Option<(f64, LabelRect, bool)> = None;
    for (i, c) in prefer.iter().enumerate() {
        let (dx, dy) = pos(c);
        let x0 = ax + if dx > 0.0 { off } else if dx < 0.0 { -off - wd } else { -wd / 2.0 };
        let y0 = ay + if dy > 0.0 { off / 2.0 } else if dy < 0.0 { -hd - off / 2.0 } else { -hd / 2.0 };
        let r = (x0, y0, x0 + wd, y0 + hd);
        // Charge the occupied rectangles examined, as Interp::map_label does, and stop when spent.
        if !it.spend(it.labels.len().saturating_add(1)) { return None; }
        it.steps = it.steps.saturating_add(it.labels.len() as u64);
        if it.steps > crate::view::MAX_STEPS {
            it.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
            return None;
        }
        let mut score: f64 = it.labels.iter().map(|&(a, b, w, h)| py_overlap((r.0, r.1, r.2, r.3), (a, b, a + w, b + h))).sum();
        let ok = if mv.proj == 2 {
            let rr = fw.min(fh) / 2.0 - 1.0;
            [r.0, r.2].iter().all(|&qx| [r.1, r.3].iter().all(|&qy| (qx - (fx + fw / 2.0)).hypot(qy - (fy + fh / 2.0)) <= rr))
        } else {
            fx <= r.0 && r.2 <= fx + fw && fy <= r.1 && r.3 <= fy + fh
        };
        if !ok { score += 1e6 + 1.0; }
        if best.map(|(b, _, _)| score < b).unwrap_or(true) { best = Some((score, r, i != 0)); }
        if !it.st.mapopt.collide || score == 0.0 { break; }
    }
    let (score, rect, moved) = best?;
    if skip_blocked && it.st.mapopt.collide && score > 0.0 { return None; }
    Some((rect, moved))
}

/// Compass candidates ordered by how well they continue the line beyond its end point (Python _outward_order).
fn outward_order(px: &[Pt], anchor: Pt) -> Vec<&str> {
    let k = px.len().saturating_sub(4);
    let q = px.get(k).copied().unwrap_or(anchor);
    let (dx, dy) = (anchor.0 - q.0, anchor.1 - q.1);
    let n = dx.hypot(dy);
    let n = if n == 0.0 { 1.0 } else { n };
    let (dx, dy) = (dx / n, dy / n);
    let cands = [("E", 1.0, 0.0), ("NE", 1.0, -1.0), ("SE", 1.0, 1.0), ("N", 0.0, -1.0), ("S", 0.0, 1.0), ("W", -1.0, 0.0), ("NW", -1.0, -1.0), ("SW", -1.0, 1.0)];
    let key = |c: &(f64, f64)| -(c.0 * dx + c.1 * dy) / c.0.hypot(c.1);
    let mut v: Vec<_> = cands.iter().enumerate().collect();
    v.sort_by(|a, b| key(&(a.1.1, a.1.2)).partial_cmp(&key(&(b.1.1, b.1.2))).unwrap_or(std::cmp::Ordering::Equal).then(a.0.cmp(&b.0)));
    v.into_iter().map(|(_, c)| c.0).collect()
}

/// Draw stacked label lines placed as Python place_label does, at Python's map-label size.
/// Point halfway along the drawn polyline by length, as Python _half_length_point.
fn half_length_point(px: &[Pt]) -> Option<Pt> {
    let segs: Vec<f64> = px.windows(2).map(|w| match w {
        [a, b] => (b.0 - a.0).hypot(b.1 - a.1),
        _ => 0.0,
    }).collect();
    let mut half = segs.iter().sum::<f64>() / 2.0;
    for (w, d) in px.windows(2).zip(segs.iter()) {
        if let [a, b] = w {
            if half <= *d && *d > 0.0 {
                let t = half / d;
                return Some(Pt(a.0 + (b.0 - a.0) * t, a.1 + (b.1 - a.1) * t));
            }
        }
        half -= d;
    }
    px.get(px.len() / 2).copied()
}

const DEFAULT_ORDER: &[&str] = &["E", "NE", "SE", "N", "S", "W", "NW", "SW"];

fn py_label_lines(it: &mut Interp, mv: &crate::view::Mv, anchor: Pt, lines: &[String], prefer: &[&str]) {
    place_lines(it, mv, anchor, lines, prefer, 10.0, 6.0);
}

fn place_lines(it: &mut Interp, mv: &Mv, anchor: Pt, lines: &[String], prefer: &[&str], cap: f64, off: f64) {
    if lines.is_empty() || it.st.hidden { return; }
    let size = it.st.tsize.clamp(6.0, cap);
    let Some((r, moved)) = py_place(it, mv, anchor.0, anchor.1, lines, size, prefer, off, false) else { return; };
    // Point labels normally sit east of their anchor. Connect a displaced
    // block once, at the closest edge, regardless of its number of lines.
    if moved && prefer == DEFAULT_ORDER {
        it.map_leader(anchor, Pt(anchor.0.max(r.0).min(r.2), anchor.1.max(r.1).min(r.3)));
    }
    let saved = (it.st.tsize, it.st.font);
    it.st.font = 0;
    it.st.tsize = size;
    for (i, l) in lines.iter().enumerate() {
        it.map_label_fixed(r.0, r.1 + i as f64 * size * 1.25 + size, l);
    }
    (it.st.tsize, it.st.font) = saved;
    it.reserve_map_box(r.0 - 1.0, r.1 - 1.0, r.2 - r.0 + 2.0, r.3 - r.1 + 2.0);
}


/// Python _fmt_dist: distance in the map units, 2 decimals below 10, 1 below 100, else whole with thousands separators.
fn fmt_dist(d_km: f64, units: u8) -> String {
    let (per, name) = unit_km(units);
    let v = d_km / per;
    if v < 10.0 { format!("{v:.2} {name}") } else if v < 100.0 { format!("{v:.1} {name}") } else { format!("{} {name}", thousands(v)) }
}

fn thousands(v: f64) -> String {
    let digits = format!("{:.0}", v.abs());
    let mut out = String::new();
    for (i, c) in digits.chars().enumerate() {
        if i > 0 && (digits.len().saturating_sub(i)) % 3 == 0 { out.push(','); }
        out.push(c);
    }
    if v < 0.0 && out != "0" { format!("-{out}") } else { out }
}

/// Python _clock: UTC hours and minutes.
fn clock_hm(t: i64) -> String {
    let secs = t.rem_euclid(86_400);
    format!("{:02}:{:02}Z", secs / 3600, (secs % 3600) / 60)
}

/// Python _arrow with a given head size.
fn draw_arrow_sized(it: &mut Interp, p: Pt, q: Pt, size: f64) {
    let ang = (q.1 - p.1).atan2(q.0 - p.0);
    let (ux, uy) = (ang.cos(), ang.sin());
    let a1 = Pt(q.0 - ux * size - uy * size * 0.45, q.1 - uy * size + ux * size * 0.45);
    let b1 = Pt(q.0 - ux * size + uy * size * 0.45, q.1 - uy * size - ux * size * 0.45);
    let saved = it.st.clone();
    it.st.fill = it.st.stroke;
    it.st.width = 0.6;
    it.shape(vec![Seg::M(q), Seg::L(a1), Seg::L(b1), Seg::Z], true, true, false, false);
    it.st = saved;
}

/// Python place_label(..., size=7, prefer=("C",), off=0): the text centred on the anchor.
fn py_label_lines_at(it: &mut Interp, x: f64, y: f64, s: &str) {
    let saved = it.st.tsize;
    it.st.tsize = 7.0;
    it.map_label_fixed(x - py_text_width(s, 7.0) / 2.0, y + 7.0 * 0.35, s);
    it.st.tsize = saved;
}

/// Centred text with its baseline placed so the glyphs sit on (x, y) like Python put_text(..., align=1).
fn centred_text(it: &mut Interp, x: f64, y: f64, s: &str, size: f64) {
    let saved = it.st.clone();
    it.st.tsize = size;
    it.text_at(x, y, s, Some(1), 1.0);
    it.st = saved;
}

/// Geodesic perimeter (km) and area (km^2) of a ring of (lat, lon), as Python maps.ring_perimeter_km / ring_area_km2.
fn ring_stats(ring: &[(f64, f64)]) -> (f64, f64) {
    let g = g84();
    let mut pa = geographiclib_rs::PolygonArea::new(&g, geographiclib_rs::Winding::CounterClockwise);
    for &(la, lo) in ring { pa.add_point(la, lo); }
    let (per, area, _) = pa.compute(true);
    (per / 1000.0, area.abs() / 1e6)
}

/// Python _in_ring on (lon, lat) points.
fn in_ring(pt: (f64, f64), ring: &[(f64, f64)]) -> bool {
    let (x, y) = pt;
    let mut c = false;
    let n = ring.len();
    for i in 0..n {
        let (Some(&(x1, y1)), Some(&(x2, y2))) = (ring.get(i), ring.get(if i.saturating_add(1) < n { i.saturating_add(1) } else { 0 })) else { continue };
        if (y1 > y) != (y2 > y) && x < (x2 - x1) * (y - y1) / (y2 - y1) + x1 { c = !c; }
    }
    c
}

/// Python _arrow: filled head of size 8 at q, pointing away from p.
fn draw_arrow(it: &mut Interp, p: Pt, q: Pt) {
    let ang = (q.1 - p.1).atan2(q.0 - p.0);
    let (ux, uy) = (ang.cos(), ang.sin());
    let a1 = Pt(q.0 - ux * 8.0 - uy * 8.0 * 0.45, q.1 - uy * 8.0 + ux * 8.0 * 0.45);
    let b1 = Pt(q.0 - ux * 8.0 + uy * 8.0 * 0.45, q.1 - uy * 8.0 - ux * 8.0 * 0.45);
    let saved = it.st.clone();
    it.st.fill = it.st.stroke;
    it.st.width = 1.2;
    it.shape(vec![Seg::M(q), Seg::L(a1), Seg::L(b1), Seg::Z], true, true, false, false);
    it.st = saved;
}

/// Point reached from (lat, lon) after d_km along the rhumb line of constant bearing brg:
/// inverse of rhumb(), on the current figure.
fn rhumb_dest(lat: f64, lon: f64, brg: f64, d_km: f64) -> (f64, f64) {
    let a = brg.to_radians();
    let s = d_km * 1000.0;
    let la1 = lat.clamp(-89.9999, 89.9999);
    let ax = if SPHERE.with(std::cell::Cell::get) { R_SPHERE_M } else { 6_378_137.0 };
    if a.cos().abs() < 1e-12 {
        let p = la1.to_radians();
        let par = ax * p.cos() / (1.0 - e2_now() * p.sin().powi(2)).sqrt();
        return (la1, lon + (s * a.sin() / par.max(1e-9)).to_degrees());
    }
    let target = merid(la1) + s * a.cos();
    let (mut lo_b, mut hi_b) = (-89.9999_f64, 89.9999_f64);
    for _ in 0..60 {
        let mid = (lo_b + hi_b) / 2.0;
        if merid(mid) < target { lo_b = mid; } else { hi_b = mid; }
    }
    let la2 = (lo_b + hi_b) / 2.0;
    let dpsi = psi(la2.to_radians()) - psi(la1.to_radians());
    (la2, lon + (dpsi * a.tan()).to_degrees())
}

fn h_line(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let p1 = (a.get(1).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5, a.get(2).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5);
    let p2 = (a.get(3).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5, a.get(4).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5);
    let flags = a.get(5).and_then(|v| v.as_u64()).unwrap_or(0);
    let label = a.get(6).and_then(|v| v.as_str()).unwrap_or("");
    let mode = flags & 3;
    let n = f64_usize(dist_km(p1, p2) / 80.0);
    let pts = match mode {
        0 => vec![p1, p2],
        2 => rhumb_points(p1, p2, n.clamp(8, 180)),
        _ => gc(p1, p2, n.clamp(8, 180)),
    };
    let (line_km, line_brg) = if mode == 2 { rhumb(p1, p2) } else { (dist_km(p1, p2), bearing(p1, p2)) };
    let px: Vec<Pt> = pts.iter().map(|q| it.project(&mv, q.0, q.1)).collect();
    it.shape(it.poly(&px, false), false, true, false, true);
    if flags & 16 != 0 && px.len() > 1 {
        let z = Pt(0.0, 0.0);
        let q = px.get(px.len().saturating_sub(1)).copied().unwrap_or(z);
        let p = px.get(px.len().saturating_sub(2)).copied().unwrap_or(z);
        draw_arrow(it, p, q);
    }
    if let Some(end) = px.last().copied() {
        it.shape(crate::geom::ellipse_segs(end.0, end.1, 3.0, 3.0), true, true, false, false);
        let mut lines: Vec<String> = Vec::new();
        if !label.is_empty() {
            lines.push(label.to_string());
        }
        if flags & 4 != 0 {
            let (per, name) = unit_km(it.st.mapopt.units);
            let d = line_km / per;
            let num = if d < 10.0 { format!("{d:.2}") } else if d < 100.0 { format!("{d:.1}") } else { format!("{d:.0}") };
            lines.push(format!("{num} {name}"));
        }
        if flags & 8 != 0 {
            if flags & 64 != 0 || it.st.mapopt.magnetic {
                let m = (line_brg - decl_at(it, p1.0, p1.1)).rem_euclid(360.0);
                lines.push(format!("{m:03.0}\u{b0}M"));
            } else {
                lines.push(format!("{line_brg:03.0}\u{b0}"));
            }
        }
        let (anchor, pref): (Pt, Vec<&str>) = if flags & 32 != 0 {
            (half_length_point(&px).unwrap_or(end), vec!["N", "S", "NE", "SW"])
        } else {
            (end, outward_order(&px, end))
        };
        py_label_lines(it, &mv, anchor, &lines, &pref);
    }
}

fn h_ray(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let la = a.get(1).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let lo = a.get(2).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let brg = a.get(3).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 10.0;
    let shown = brg;
    let length = a.get(4).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0);
    let unit = a.get(5).and_then(|v| v.as_u64()).unwrap_or(0);
    let label = a.last().and_then(|v| v.as_str()).unwrap_or("");
    let uk = match unit { 0 => 1.0, 1 => 1.609344, _ => 1.852 };
    let l = if length == 0.0 { HALF_KM - 5.0 } else { length * uk };
    let n = f64_usize(l / 60.0);
    let n = n.clamp(16, 240);
    let flags = a.get(6).and_then(|v| v.as_u64()).unwrap_or(0);
    // Python h_mray: a MAGNETIC bearing (flag 64) is drawn along the true one.
    let brg = if flags & 64 != 0 { (brg + decl_at(it, la, lo)).rem_euclid(360.0) } else { brg };
    // Spec: MRAY b0 = great circle, else rhumb.
    let rhumb_ray = flags & 1 == 0;
    let mut pts = Vec::with_capacity(n.saturating_add(1));
    for i in 0..=n {
        let d = l * i as f64 / n as f64;
        let (y, mut x) = if rhumb_ray { rhumb_dest(la, lo, brg, d) } else { dest(la, lo, brg, d) };
        // Joining opposite sides of a rectangular map draws a spurious reverse segment.
        if rhumb_ray && mv.proj == 2 { x = wrap(x); }
        if rhumb_ray && x.abs() > 180.0 {
            pts.push(it.project(&mv, y, 180.0_f64.copysign(x)));
            break;
        }
        pts.push(it.project(&mv, y, x));
    }
    it.shape(it.poly(&pts, false), false, true, false, true);
    let last = pts.iter().rposition(|p| inside(&mv, *p, 10.0)).unwrap_or(0);
    let z = Pt(0.0, 0.0);
    if flags & 16 != 0 && last > 0 {
        let q = pts.get(last).copied().unwrap_or(z);
        let p = pts.get(last.saturating_sub(1)).copied().unwrap_or(z);
        draw_arrow(it, p, q);
    }
    let mut lines: Vec<String> = Vec::new();
    if !label.is_empty() {
        lines.push(label.to_string());
    }
    if flags & 4 != 0 {
        if flags & 64 != 0 {
            lines.push(format!("{shown:03.0}\u{b0}M"));
        } else if it.st.mapopt.magnetic {
            let m = (brg - decl_at(it, la, lo)).rem_euclid(360.0);
            lines.push(format!("{m:03.0}\u{b0}M"));
        } else {
            lines.push(format!("{brg:03.0}\u{b0}"));
        }
    }
    if last > 0 {
        if let Some(anc) = pts.get(last).copied() {
            let pref = outward_order(pts.get(..=last).unwrap_or(&pts), anc);
            py_label_lines(it, &mv, anc, &lines, &pref);
        }
    }
}

fn h_grid(it: &mut Interp, kind: u64, step: u64, flags: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let (la_lo, la_hi, lo_lo, lo_hi) = if mv.proj == 2 {
        (-90.0, 90.0, -180.0, 180.0)
    } else {
        (mv.la0.min(mv.la1), mv.la0.max(mv.la1), mv.lo0.min(mv.lo1), mv.lo0.max(mv.lo1))
    };
    let (dlon, dlat) = if kind == 1 {
        match step { 1 => (20.0, 10.0), 2 => (2.0, 1.0), 3 => (2.0 / 24.0, 1.0 / 24.0), _ => (20.0, 10.0) }
    } else {
        let s = (step as f64 / 100.0).max(0.001);
        (s, s)
    };
    // A damaged extent would loop for ever. Real grids are a few hundred lines at most.
    let (nlon, nlat) = ((lo_hi - lo_lo) / dlon, (la_hi - la_lo) / dlat);
    if !(nlon.is_finite() && nlat.is_finite()) || nlon > 2000.0 || nlat > 2000.0 || nlon * nlat > 100_000.0 {
        it.note_once("a map grid is too fine for this extent and is not drawn");
        return;
    }
    let saved = it.st.clone();
    it.st.fill = 0;
    it.st.width = 1.0;
    if flags & 2 != 0 { it.st.dash = [4.0, 3.0].into(); }
    if flags & 4 == 0 {
        let lon = (lo_lo / dlon).ceil() * dlon;
        for lon in crate::view::map_steps(lon, lo_hi + 1e-9, dlon) {
            if !it.spend(25) { break; }
            let n = 24;
            let pts: Vec<Pt> = (0..=n).map(|k| it.project(&mv, la_lo + (la_hi - la_lo) * k as f64 / n as f64, lon)).collect();
            it.shape(it.poly(&pts, false), false, true, false, true);
        }
        let lat = (la_lo / dlat).ceil() * dlat;
        for lat in crate::view::map_steps(lat, la_hi + 1e-9, dlat) {
            if !it.spend(25) { break; }
            let n = 24;
            let pts: Vec<Pt> = (0..=n).map(|k| it.project(&mv, lat, lo_lo + (lo_hi - lo_lo) * k as f64 / n as f64)).collect();
            it.shape(it.poly(&pts, false), false, true, false, true);
        }
    }
    it.st = saved;
    // Python h_mgrid: lat/lon grids label the left and top edges (degree labels) when labels
    // (bit 0) or labels-only (bit 2) are set, except on azimuthal views.
    if kind != 1 && mv.proj != 2 && (flags & 1 != 0 || flags & 4 != 0) {
        let size = it.st.tsize.clamp(6.0, 9.0);
        let dec = f64_usize((-dlat.log10() - 1e-9).ceil().max(0.0));
        const GREY: u64 = (1 << 40) + 2;
        let prev = it.slots.insert(GREY, crate::view::Slot::C(90, 90, 90, 255));
        let (tc, ts) = (it.st.tcolor, it.st.tsize);
        it.st.tcolor = GREY + 1;
        it.st.tsize = size;
        let lat0 = (la_lo / dlat).ceil() * dlat;
        for lat in crate::view::map_steps(lat0, la_hi + 1e-9, dlat) {
            if !it.spend(1) { break; }
            let p = it.project(&mv, lat, lo_lo);
            if mv.y + 8.0 < p.1 && p.1 < mv.y + mv.h - 4.0 {
                let t = format!("{:.*}\u{b0}{}", dec, lat.abs(), if lat >= 0.0 { "N" } else { "S" });
                it.map_label_fixed(mv.x + 3.0, p.1 - 2.0, &t);
            }
        }
        let lon0 = (lo_lo / dlon).ceil() * dlon;
        for lon in crate::view::map_steps(lon0, lo_hi + 1e-9, dlon) {
            if !it.spend(1) { break; }
            let p = it.project(&mv, la_hi, lon);
            if mv.x + 14.0 < p.0 && p.0 < mv.x + mv.w - 20.0 {
                let t = format!("{:.*}\u{b0}{}", dec, lon.abs(), if lon >= 0.0 { "E" } else { "W" });
                it.map_label_fixed(p.0 + 2.0, mv.y + size + 2.0, &t);
            }
        }
        it.st.tcolor = tc;
        it.st.tsize = ts;
        match prev {
            Some(sl) => { it.slots.insert(GREY, sl); }
            None => { it.slots.remove(&GREY); }
        }
    }
    if kind == 1 && (flags & 1 != 0 || flags & 4 != 0) {
        let chars = match step { 2 => 4, 3 => 6, _ => 2 };
        let lon = (lo_lo / dlon).floor() * dlon;
        for lon in crate::view::map_steps(lon, lo_hi, dlon) {
            if !it.spend(1) { break; }
            let lat = (la_lo / dlat).floor() * dlat;
            for lat in crate::view::map_steps(lat, la_hi, dlat) {
                if !it.spend(1) { break; }
                let (cl, co) = (lat + dlat / 2.0, lon + dlon / 2.0);
                if (-90.0..90.0).contains(&cl) && (-180.0..180.0).contains(&co) {
                    let p = it.project(&mv, cl, co);
                    if inside(&mv, p, 4.0) {
                        let s = maidenhead(cl, co, chars);
                        if !it.spend(s.len()) { return; }
                        let tw = hershey::advance_width(0, &s, it.st.tsize.min(9.0).max(6.0));
                        let p1 = it.project(&mv, cl, co - dlon / 2.0);
                        let p2 = it.project(&mv, cl, co + dlon / 2.0);
                        if (p2.0 - p1.0).hypot(p2.1 - p1.1) < tw + 3.0 { continue; }
                        let size = it.st.tsize.clamp(6.0, 9.0);
                        let Some((r, _)) = py_place(it, &mv, p.0, p.1, std::slice::from_ref(&s), size, &["C"], 0.0, true) else { continue; };
                        const GREY: u64 = (1 << 40) + 2;
                        let prev = it.slots.insert(GREY, Slot::C(90, 90, 90, 255));
                        let saved = (it.st.tsize, it.st.tcolor, it.st.font);
                        (it.st.tsize, it.st.tcolor, it.st.font) = (size, GREY + 1, 0);
                        it.map_label_fixed(r.0, r.1 + size, &s);
                        (it.st.tsize, it.st.tcolor, it.st.font) = saved;
                        if let Some(slot) = prev { it.slots.insert(GREY, slot); } else { it.slots.remove(&GREY); }
                        it.reserve_map_box(r.0 - 1.0, r.1 - 1.0, tw + 2.0, size * 1.25 + 2.0);
                    }
                }
            }
        }
    }
}

fn maidenhead(lat: f64, lon: f64, n: usize) -> String {
    let mut la = lat + 90.0;
    let mut lo = lon + 180.0;
    let mut s = String::new();
    s.push(char::from(b'A'.checked_add(f64_u8(lo / 20.0)).unwrap_or(b'?')));
    s.push(char::from(b'A'.checked_add(f64_u8(la / 10.0)).unwrap_or(b'?')));
    if n <= 2 { return s; }
    lo = lo % 20.0;
    la = la % 10.0;
    s.push(char::from(b'0'.checked_add(f64_u8(lo / 2.0)).unwrap_or(b'?')));
    s.push(char::from(b'0'.checked_add(f64_u8(la)).unwrap_or(b'?')));
    if n <= 4 { return s; }
    lo = (lo % 2.0) * 12.0;
    la = (la % 1.0) * 24.0;
    s.push(char::from(b'a'.checked_add(f64_u8(lo)).unwrap_or(b'?')));
    s.push(char::from(b'a'.checked_add(f64_u8(la)).unwrap_or(b'?')));
    s
}

fn h_scale(it: &mut Interp, corner: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let (per_u, name) = unit_km(it.st.mapopt.units);
    let kpu = if mv.proj == 2 {
        mv.la1 * KM_PER_DEG / (mv.w.min(mv.h) / 2.0)
    } else {
        let lat_c = if mv.proj == 1 {
            let m = |la: f64| (std::f64::consts::FRAC_PI_4 + la.clamp(-85.0, 85.0).to_radians() / 2.0).tan().ln();
            ((m(mv.la0) + m(mv.la1)) / 2.0).sinh().atan().to_degrees()
        } else {
            (mv.la0 + mv.la1) / 2.0
        };
        (mv.lo1 - mv.lo0).abs() * KM_PER_DEG * lat_c.to_radians().cos() / mv.w
    };
    if !kpu.is_finite() || kpu <= 0.0 { return; }
    let target = (mv.w * 0.22 * kpu / per_u).max(1e-6);
    let e = target.log10().floor();
    let nice = [5.0, 2.0, 1.0].iter().map(|m| m * 10f64.powf(e)).find(|v| *v <= target).unwrap_or(10f64.powf(e));
    let (bw, bh) = (nice * per_u / kpu + 24.0, 26.0);
    let bx = if corner == 1 || corner == 3 { mv.x + mv.w - 18.0 - bw } else { mv.x + 18.0 };
    let by = if corner >= 2 { mv.y + 18.0 } else { mv.y + mv.h - 18.0 - bh };
    let (bar, x, y) = (bw - 24.0, bx + 8.0, by + 15.0);
    let saved = it.st.clone();
    const PANEL: u64 = (1 << 40) + 10;
    let colors = [(255,255,255,210), (120,120,120,255), (0,0,0,255), (255,255,255,255), (30,30,30,255)];
    let mut previous = Vec::new();
    for (i, (r,g,b,a)) in colors.into_iter().enumerate() {
        let key = PANEL.saturating_add(i as u64);
        previous.push((key, it.slots.insert(key, Slot::C(r,g,b,a))));
    }
    it.st.fill = PANEL + 1;
    it.st.stroke = PANEL + 2;
    it.st.width = 0.5;
    it.shape(crate::geom::rrect_segs(bx, by, bw, bh, 3.0), true, true, false, false);
    it.st.stroke = PANEL + 3;
    it.st.width = 0.6;
    for (left, fill) in [(x, PANEL + 3), (x + bar / 2.0, PANEL + 4)] {
        it.st.fill = fill;
        it.shape(crate::geom::rrect_segs(left, y, bar / 2.0, 4.0, 0.0), true, true, false, false);
    }
    it.st.font = 0;
    it.st.tcolor = PANEL + 5;
    let mid = (nice / 2.0).to_string();
    let end = format!("{nice} {name}");
    centred_text(it, x, y - 3.0, "0", 8.0);
    if bar >= py_text_width(&mid, 8.0) + py_text_width(&end, 8.0) + 8.0 {
        centred_text(it, x + bar / 2.0, y - 3.0, &mid, 8.0);
    }
    centred_text(it, x + bar, y - 3.0, &end, 8.0);
    it.st = saved;
    for (key, old) in previous {
        if let Some(slot) = old { it.slots.insert(key, slot); } else { it.slots.remove(&key); }
    }
    // Python h_mscale: sphere / datum caption under the bar, size 7, grey (110,110,110).
    const DATUM_NAMES: [&str; 8] = ["WGS84", "NAD83", "NAD27", "ETRS89", "GDA2020", "OSGB36", "ED50", "JGD2011"];
    let datum = usize::from(it.st.mapopt.datum);
    let cap = if it.st.mapopt.sphere {
        "sphere R 6371.0088 km".to_string()
    } else if datum != 0 {
        format!("{} ellipsoid", DATUM_NAMES.get(datum).copied().unwrap_or("WGS84"))
    } else {
        String::new()
    };
    it.reserve_map_box(bx, by, bw, if cap.is_empty() { bh } else { bh + 10.0 });
    if !cap.is_empty() {
        const GREY: u64 = (1 << 40) + 1;
        let prev = it.slots.insert(GREY, crate::view::Slot::C(110, 110, 110, 255));
        let (tc, ts) = (it.st.tcolor, it.st.tsize);
        it.st.tcolor = GREY + 1;
        it.st.tsize = 7.0;
        it.map_label_fixed(bx + 8.0, by + bh + 8.0, &cap);
        it.st.tcolor = tc;
        it.st.tsize = ts;
        match prev {
            Some(sl) => { it.slots.insert(GREY, sl); }
            None => { it.slots.remove(&GREY); }
        }
    }
}

fn h_north(it: &mut Interp, size: f64, corner: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    // Default corner 3 (top-right) keeps the original placement.
    let x = if corner == 0 || corner == 2 { mv.x + 10.0 } else { mv.x + mv.w - size - 10.0 };
    let y = if corner <= 1 { mv.y + mv.h - 10.0 - size - it.st.tsize } else { mv.y + 10.0 };
    it.shape(vec![
        Seg::M(Pt(x + size / 2.0, y + size)),
        Seg::L(Pt(x + size / 2.0, y)),
        Seg::L(Pt(x + size / 2.0 - 5.0, y + 10.0)),
        Seg::M(Pt(x + size / 2.0, y)),
        Seg::L(Pt(x + size / 2.0 + 5.0, y + 10.0)),
    ], false, true, false, true);
    it.reserve_map_box(x, y, size, size + it.st.tsize);
    it.text_at(x + size / 2.0, y + size + it.st.tsize, "N", Some(1), 1.0);
}

fn h_legend(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let entries = a.get(2).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
    // Default corner 1 (bottom-right) keeps the original placement.
    let corner = a.get(1).and_then(|v| v.as_u64()).unwrap_or(1);
    let rows = entries.len() as f64 * 12.0;
    let mut y = if corner >= 2 { mv.y + 14.0 + it.st.tsize } else { mv.y + mv.h - 14.0 - rows };
    let x = if corner == 0 || corner == 2 { mv.x } else { mv.x + mv.w - 150.0 };
    it.reserve_map_box(x, y - it.st.tsize, 150.0, entries.len() as f64 * 12.0 + it.st.tsize);
    let saved = it.st.clone();
    for e in entries {
        if !it.spend(1) { break; }
        let kind = e.get(0).and_then(|v| v.as_u64()).unwrap_or(0);
        let arg = e.get(1).and_then(|v| v.as_u64()).unwrap_or(0);
        let text = e.get(2).and_then(|v| v.as_str()).unwrap_or("");
        let sx = x + 6.0;
        let cy = y - 3.0;
        it.st = saved.clone();
        match kind {
            0 | 4 => {
                it.st.fill = 0;
                it.st.stroke = arg;
                it.st.width = 3.2;
                if kind == 4 { it.st.dash = [4.0, 3.0].into(); }
                it.shape(vec![Seg::M(Pt(sx, cy)), Seg::L(Pt(sx + 20.0, cy))], false, true, false, true);
            }
            1 => {
                it.st.fill = arg;
                it.st.stroke = 1;
                it.st.width = 1.2;
                it.shape(crate::geom::rrect_segs(sx, cy - 5.0, 20.0, 10.0, 0.0), true, true, false, false);
            }
            2 => {
                it.st.fill = arg;
                it.st.stroke = 0;
                it.st.width = 1.6;
                it.shape(crate::geom::ellipse_segs(sx + 10.0, cy, 4.0, 4.0), true, true, false, false);
            }
            _ => {
                let sid = if arg < 512 { arg.saturating_add(512) } else { arg };
                if let Some(body) = it.syms.get(&sid).cloned() {
                    let sc = 13.0 / 32.0;
                    it.st.m = crate::geom::mul(it.st.m, [sc, 0.0, 0.0, sc, sx + 10.0, cy + if arg == 0 { 6.0 } else { 0.0 }]);
                    it.exec(&body);
                } else {
                    it.shape(crate::geom::ellipse_segs(sx + 10.0, cy, 2.3, 2.3), true, true, false, false);
                }
            }
        }
        it.st = saved.clone();
        it.text_at(x + 32.0, y, text, Some(0), 1.0);
        y += 12.0;
    }
    it.st = saved;
}

// The editor writes pins and paths directly into drawing chunks. Collect
// references only to authored geometry, never basemap or symbol artwork.
#[derive(Default)]
pub(crate) struct DrawnGeometry<'a> {
    pins: Vec<&'a Value>,
    tracks: Vec<&'a [Value]>,
}

impl<'a> DrawnGeometry<'a> {
    pub(crate) fn collect(&mut self, ops: &'a [Value]) {
        if !crate::fuel::charge(ops.len()) { return; }
        let mut depth = 0usize;
        // Only map presence matters: coordinates are already WGS84. A nested
        // map view cannot cancel an enclosing one when its group ends.
        let mut first_map_depth = None;
        for op in ops {
            match op.get(0).and_then(Value::as_str) {
                Some("PUSH") => depth = depth.saturating_add(1),
                Some("POP") => {
                    depth = depth.saturating_sub(1);
                    if first_map_depth.is_some_and(|d| d > depth) { first_map_depth = None; }
                }
                Some("MAPVIEW") if first_map_depth.is_none() => first_map_depth = Some(depth),
                Some("GEOMARK") if first_map_depth.is_some() => {
                    if !crate::fuel::charge(16) { return; }
                    self.pins.push(op);
                }
                // Filled areas and closed polygons are not GPS tracks.
                Some("GEOPATH") if first_map_depth.is_some() && op.get(1).and_then(Value::as_u64) == Some(0) => {
                    if let Some(pts) = op.get(2).and_then(|gl| gl.get(1)).and_then(Value::as_array).filter(|p| p.len() >= 2) {
                        if !crate::fuel::charge(32) { return; }
                        self.tracks.push(pts);
                    }
                }
                _ => {}
            }
        }
    }
}

// A geometry export, not a round-trip SCRIBE record serialization. GPX orders
// top-level waypoints, routes, then tracks; each route/track retains point order.
pub(crate) fn gpx(it: &Interp, drawn: &DrawnGeometry<'_>) -> Option<String> {
    use std::{collections::HashMap, fmt::Write};
    fn sorted(records: &HashMap<u64, std::sync::Arc<Value>>) -> Option<Vec<&Value>> {
        let len = records.len();
        let log = usize::try_from(len.checked_ilog2().unwrap_or(0)).ok()?;
        if !crate::fuel::charge(len.saturating_mul(log.saturating_add(1))) { return None; }
        let mut items: Vec<_> = records.values().map(|item| item.as_ref()).collect();
        items.sort_unstable_by_key(|item| item.get(1).and_then(Value::as_u64));
        Some(items)
    }
    fn name(out: &mut String, value: Option<&Value>, tag: &str) -> Option<()> {
        let Some(text) = value.and_then(Value::as_str).filter(|s| !s.is_empty()) else { return Some(()) };
        // Charge the worst-case escaped size before staging. XML cannot represent
        // some valid UTF-8 scalars (e.g. a bare NUL); don't emit invalid XML.
        if !crate::fuel::charge(text.len().saturating_mul(6).saturating_add(1))
            || text.chars().any(|c| !matches!(c, '\t' | '\n' | '\r' | '\u{20}'..='\u{d7ff}' | '\u{e000}'..='\u{fffd}' | '\u{10000}'..='\u{10ffff}')) {
            return None;
        }
        writeln!(out, "<{tag}>{}</{tag}>", xml(text)).ok()
    }
    fn point(out: &mut String, tag: &str, point: &Value, start: usize, prec: Option<&Value>,
             elevation: Option<&Value>, label: Option<&Value>, comment: Option<&Value>) -> Option<()> {
        if !crate::fuel::charge(256) { return None; }
        let prec = prec.and_then(|v| v.get("$prec"));
        let field = |i| prec.and_then(|v| v.get(i)).and_then(Value::as_u64).unwrap_or(0);
        // GPX coordinates are WGS84. Don't silently reinterpret another datum.
        if field(3usize) != 0 { return None; }
        let precision = usize::try_from(field(0)).ok()?.checked_add(5)?;
        let scale = *[1e5, 1e6, 1e7, 1e8].get(precision.checked_sub(5)?)?;
        let lat = point.get(start)?.as_f64()? / scale;
        let lon = point.get(start.checked_add(1)?)?.as_f64()? / scale;
        if !(-90.0..=90.0).contains(&lat) || !(-180.0..=180.0).contains(&lon) { return None; }
        let lon = if lon == 180.0 { -180.0 } else { lon };
        writeln!(out, "<{tag} lat=\"{lat:.precision$}\" lon=\"{lon:.precision$}\">").ok()?;
        if let Some(ele) = elevation.and_then(Value::as_f64) {
            let (unit, digits) = *[(0.1, 1usize), (0.01, 2), (1.0, 0), (0.001, 3)].get(usize::try_from(field(1)).ok()?)?;
            writeln!(out, "<ele>{:.digits$}</ele>", ele * unit).ok()?;
        }
        name(out, label, "name")?;
        name(out, comment, "cmt")?;
        writeln!(out, "</{tag}>").ok()
    }
    if it.wpt.is_empty() && it.route.is_empty() && it.track.is_empty()
        && drawn.pins.is_empty() && drawn.tracks.is_empty() { return None; }
    let mut out = String::from("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gpx version=\"1.1\" creator=\"SCRIBE viewer\" xmlns=\"http://www.topografix.com/GPX/1/1\">\n");
    for w in sorted(&it.wpt)? {
        point(&mut out, "wpt", w, 2, w.get(9), w.get(4), w.get(7), w.get(8))?;
    }
    for pin in &drawn.pins {
        point(&mut out, "wpt", pin, 1, None, None, pin.get(4), None)?;
    }
    for route in sorted(&it.route)? {
        if !crate::fuel::charge(64) { return None; }
        out.push_str("<rte>\n");
        name(&mut out, route.get(2), "name")?;
        for item in route.get(4)?.as_array()? {
            match item.get(0)?.as_str()? {
                "w" => {
                    let w = it.wpt.get(&item.get(1)?.as_u64()?)?;
                    point(&mut out, "rtept", w, 2, w.get(9), w.get(4), w.get(7), None)?;
                }
                "p" => point(&mut out, "rtept", item, 1, route.get(5), None, None, None)?,
                _ => return None,
            }
        }
        out.push_str("</rte>\n");
    }
    for track in sorted(&it.track)? {
        if !crate::fuel::charge(64) { return None; }
        out.push_str("<trk>\n");
        name(&mut out, track.get(2), "name")?;
        for seg in track.get(4)?.as_array()? {
            if !crate::fuel::charge(64) { return None; }
            out.push_str("<trkseg>\n");
            for item in seg.as_array()? {
                point(&mut out, "trkpt", item, 0, track.get(5), item.get(2), None, None)?;
            }
            out.push_str("</trkseg>\n");
        }
        out.push_str("</trk>\n");
    }
    for track in &drawn.tracks {
        if !crate::fuel::charge(64) { return None; }
        out.push_str("<trk>\n<trkseg>\n");
        for item in *track {
            point(&mut out, "trkpt", item, 0, None, None, None, None)?;
        }
        out.push_str("</trkseg>\n</trk>\n");
    }
    out.push_str("</gpx>\n");
    Some(out)
}


// Coordinate text as the Python renderer formats it: 0 DD, 1 DDM, 2 DMS, 3 UTM, 4 MGRS, 5 Maidenhead.

fn utm_wgs84(lat: f64, lon: f64) -> (i64, char, f64, f64) {
    let lon = (lon + 180.0).rem_euclid(360.0) - 180.0;
    let mut z = f64_i64(((lon + 180.0) / 6.0).floor()).saturating_add(1);
    if (56.0..64.0).contains(&lat) && (3.0..12.0).contains(&lon) {
        z = 32;
    } else if (72.0..84.0).contains(&lat) {
        for (zz, lo, hi) in [(31, 0.0, 9.0), (33, 9.0, 21.0), (35, 21.0, 33.0), (37, 33.0, 42.0)] {
            if (lo..hi).contains(&lon) {
                z = zz;
            }
        }
    }
    let z = z.clamp(1, 60);
    let bi = f64_usize(((lat + 80.0) / 8.0).floor().clamp(0.0, 20.0));
    let band = "CDEFGHJKLMNPQRSTUVWXX".chars().nth(bi).unwrap_or('X');
    let (a, f, k0) = (6378137.0_f64, 1.0 / 298.257223563, 0.9996_f64);
    let n = f / (2.0 - f);
    let aa = a / (1.0 + n) * (1.0 + n * n / 4.0 + n.powi(4) / 64.0);
    let al = [n / 2.0 - 2.0 * n * n / 3.0 + 5.0 * n.powi(3) / 16.0 + 41.0 * n.powi(4) / 180.0,
              13.0 * n * n / 48.0 - 3.0 * n.powi(3) / 5.0 + 557.0 * n.powi(4) / 1440.0,
              61.0 * n.powi(3) / 240.0 - 103.0 * n.powi(4) / 140.0,
              49561.0 * n.powi(4) / 161280.0];
    let lon0 = (z.saturating_sub(1)) as f64 * 6.0 - 180.0 + 3.0;
    let phi = lat.to_radians();
    let lam = (lon - lon0).to_radians();
    let e = (f * (2.0 - f)).sqrt();
    let t = (phi.sin().atanh() - e * (e * phi.sin()).atanh()).sinh();
    let xi0 = t.atan2(lam.cos());
    let eta0 = (lam.sin() / (1.0 + t * t).sqrt()).atanh();
    let mut xi = xi0;
    let mut eta = eta0;
    for (j, c) in al.iter().enumerate() {
        let k = 2.0 * (j as f64 + 1.0);
        xi += c * (k * xi0).sin() * (k * eta0).cosh();
        eta += c * (k * xi0).cos() * (k * eta0).sinh();
    }
    let east = 500000.0 + k0 * aa * eta;
    let north = k0 * aa * xi + if lat < 0.0 { 10000000.0 } else { 0.0 };
    (z, band, east, north)
}

pub(crate) fn fmt_coord(lat: f64, lon: f64, fmt: u64) -> String {
    let hemi = |v: f64, pos: char, neg: char| if v < 0.0 { neg } else { pos };
    let ddm = |v: f64, w: usize, pos: char, neg: char| {
        let a = v.abs();
        let mut d = a.floor();
        let mut m = (a - d) * 60.0;
        if (m * 1000.0).round() / 1000.0 >= 60.0 { d += 1.0; m = 0.0; }
        format!("{:0w$}°{:0prec$.3}'{}", f64_i64(d), m, hemi(v, pos, neg), w = w, prec = 6)
    };
    let dms = |v: f64, w: usize, pos: char, neg: char| {
        let a = v.abs();
        let mut d = a.floor();
        let mut m = ((a - d) * 60.0).floor();
        let mut sec = (((a - d) * 60.0 - m) * 60.0 * 10.0).round() / 10.0;
        if sec >= 60.0 { sec = 0.0; m += 1.0; }
        if m >= 60.0 { m = 0.0; d += 1.0; }
        format!("{:0w$}°{:02}'{:04.1}\"{}", f64_i64(d), f64_i64(m), sec, hemi(v, pos, neg), w = w)
    };
    match fmt {
        0 => format!("{:.5}°{} {:.5}°{}", lat.abs(), hemi(lat, 'N', 'S'), lon.abs(), hemi(lon, 'E', 'W')),
        1 => format!("{} {}", ddm(lat, 2, 'N', 'S'), ddm(lon, 3, 'E', 'W')),
        2 => format!("{} {}", dms(lat, 2, 'N', 'S'), dms(lon, 3, 'E', 'W')),
        3 => {
            let (z, b, e, n) = utm_wgs84(lat, lon);
            format!("{}{} {}E {}N", z, b, f64_i64(e.round()), f64_i64(n.round()))
        }
        4 => {
            let (z, b, e, n) = utm_wgs84(lat, lon);
            let cols = ["ABCDEFGH", "JKLMNPQR", "STUVWXYZ"];
            let ci = usize::try_from(z.saturating_sub(1).rem_euclid(3)).unwrap_or(0);
            let col = cols.get(ci).copied().unwrap_or("A").chars()
                .nth(f64_usize((e / 100000.0).floor().clamp(1.0, 8.0) - 1.0)).unwrap_or('A');
            let rows = "ABCDEFGHJKLMNPQRSTUV";
            let ri = (f64_i64((n / 100000.0).floor()).saturating_add(if z % 2 == 0 { 5 } else { 0 })).rem_euclid(20);
            let row = rows.chars().nth(usize::try_from(ri).unwrap_or(0)).unwrap_or('A');
            format!("{}{} {}{} {:05} {:05}", z, b, col, row, f64_i64(e.rem_euclid(100000.0).floor()), f64_i64(n.rem_euclid(100000.0).floor()))
        }
        _ => maidenhead(lat, lon, 6),
    }
}

fn h_coord(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let lat = ll(&Value::Array(a.to_vec()), 1);
    let lon = ll(&Value::Array(a.to_vec()), 2);
    let p = it.project(&mv, lat, lon);
    if !inside(&mv, p, 2.0) {
        return;
    }
    let fmt = a.get(3).and_then(|v| v.as_u64()).unwrap_or(255);
    let flags = a.get(4).and_then(|v| v.as_u64()).unwrap_or(0);
    let label = a.get(5).and_then(|v| v.as_str()).unwrap_or("");
    if flags & 1 != 0 {
        let saved = it.st.clone();
        it.st.fill = 0;
        it.st.width = 1.0;
        it.shape(vec![Seg::M(Pt(p.0 - 5.0, p.1)), Seg::L(Pt(p.0 + 5.0, p.1)), Seg::M(Pt(p.0, p.1 - 5.0)), Seg::L(Pt(p.0, p.1 + 5.0))], false, true, false, true);
        it.st = saved;
    }
    let f = if fmt == 255 { it.st.mapopt.fmt as u64 } else { fmt };
    let coord = fmt_coord(lat, lon, f);
    let mut lines = Vec::new();
    if !label.is_empty() { lines.push(label.to_owned()); }
    lines.push(coord);
    // Choose and reserve one rectangle so collision avoidance cannot split the readout.
    place_lines(it, &mv, p, &lines, DEFAULT_ORDER, 10.0, 5.0);
}

fn h_decl(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let corner = a.get(1).and_then(|v| v.as_u64()).unwrap_or(0);
    let size = a.get(2).and_then(|v| v.as_f64()).unwrap_or(48.0).max(40.0);
    let flags = a.get(3).and_then(|v| v.as_u64()).unwrap_or(0);
    if flags & 1 == 0 {
        return; // spec: MDECL b0 = diagram
    }
    let year = a.get(4).and_then(|v| v.as_i64()).map(crate::wmm::year_from_days).unwrap_or_else(|| map_year(it));
    let la = (mv.la0 + mv.la1) / 2.0;
    let lo = (mv.lo0 + mv.lo1) / 2.0;
    let (d, _, h, _) = crate::wmm::components(la, lo, 0.0, year);
    if !(2025.0..=2030.0).contains(&year) {
        it.note_once(&format!("Magnetic model: outside WMM2025 lifespan (2025-2030); declination may be off"));
    } else if h < 2000.0 {
        it.note_once("Magnetic model: within 2000 nT of the poles: declination unreliable");
    }
    let annual = crate::wmm::annual_change(la, lo, year);
    let conv = if it.st.mapopt.fmt == 3 || it.st.mapopt.fmt == 4 { crate::wmm::utm_convergence(la, lo) } else { 0.0 };
    let mut lines = vec![
        format!("Declination {}", crate::wmm::fmt_decl(d)),
        format!("WMM2025  {year:.2}"),
    ];
    if annual.abs() >= 0.005 && flags & 4 != 0 {
        lines.push(format!("change {:.2} deg/yr {}", annual.abs(), if annual >= 0.0 { "E" } else { "W" }));
    }
    if it.st.mapopt.fmt == 3 || it.st.mapopt.fmt == 4 {
        lines.push(format!("grid conv. {conv:+.2} deg"));
    } else {
        lines.push("grid N = true N".into());
    }
    let tsz = 8.0;
    let bw = (size * 1.6).max(118.0);
    let bh = size + 22.0 + lines.len() as f64 * (tsz + 3.0) + 6.0;
    let margin = 8.0;
    let x = if corner == 0 || corner == 2 { mv.x + margin } else { mv.x + mv.w - margin - bw };
    let y = if corner == 0 || corner == 1 { mv.y + mv.h - margin - bh } else { mv.y + margin };
    let saved = it.st.clone();
    it.st.clips = it.st.map_outer.clone();
    it.slots_color(236, (255, 255, 255, 225));
    it.slots_color(237, (120, 120, 120, 255));
    it.st.fill = 237;
    it.st.stroke = 238;
    it.st.width = 1.0;
    it.shape(crate::geom::rrect_segs(x, y, bw, bh, 4.0), true, true, false, false);
    let (ox, oy) = (x + bw / 2.0, y + 16.0 + size);
    let ray = |deg: f64, len: f64| {
        let a = deg.to_radians();
        crate::geom::Pt(ox + len * a.sin(), oy - len * a.cos())
    };
    it.slots_color(235, (0, 0, 0, 255));
    it.slots_color(234, (200, 40, 40, 255));
    it.st.fill = 0;
    it.st.stroke = 236;
    it.st.width = 1.2;
    let tn = ray(0.0, size);
    it.shape(vec![Seg::M(crate::geom::Pt(ox, oy)), Seg::L(tn)], false, true, false, true);
    it.st.fill = 236;
    it.shape(star(tn.0, tn.1 - 4.0, 5.0), true, true, false, false);
    it.st.tsize = 7.0;
    it.st.tcolor = 236;
    it.st.width = 1.0;
    it.text_at(tn.0 + 8.0, tn.1 + 1.0, "TN", Some(0), 1.0);
    let mn = ray(d, size * 0.95);
    it.st.stroke = 235;
    it.st.fill = 0;
    it.st.width = 1.4;
    it.shape(vec![Seg::M(crate::geom::Pt(ox, oy)), Seg::L(mn)], false, true, false, true);
    it.st.fill = 235;
    it.st.stroke = 235;
    let a = d.to_radians();
    let hx = mn.0 - 7.0 * a.sin() + 3.0 * a.cos();
    let hy = mn.1 + 7.0 * a.cos() + 3.0 * a.sin();
    it.shape(vec![
        Seg::M(mn),
        Seg::L(crate::geom::Pt(hx, hy)),
        Seg::L(crate::geom::Pt(mn.0 - 7.0 * a.sin(), mn.1 + 7.0 * a.cos())),
        Seg::Z,
    ], true, true, false, false);
    it.st.tcolor = 235;
    it.text_at(mn.0 + if d >= 0.0 { 4.0 } else { -15.0 }, mn.1 - 2.0, "MN", Some(0), 1.0);
    let mut ty = oy + 12.0;
    it.st.tsize = tsz;
    it.st.tcolor = 236;
    it.st.width = 1.0;
    for (i, line) in lines.iter().enumerate() {
        if i > 0 {
            it.st.tcolor = 238;
        }
        it.text_at(x + bw / 2.0, ty + tsz - 2.0, line, Some(1), 1.0);
        ty += tsz + 3.0;
    }
    let _ = conv;
    it.st = saved;
}

fn star(x: f64, y: f64, r: f64) -> Vec<Seg> {
    let mut s = Vec::new();
    for i in 0..10 {
        let a = (-90.0 + i as f64 * 36.0).to_radians();
        let rr = if i % 2 == 0 { r } else { r * 0.4 };
        let p = crate::geom::Pt(x + rr * a.cos(), y + rr * a.sin());
        if i == 0 { s.push(Seg::M(p)); } else { s.push(Seg::L(p)); }
    }
    s.push(Seg::Z);
    s
}

pub(crate) const LAND_UNAVAILABLE: &str = "Bundled land layer is unavailable";

pub(crate) fn land_ops() -> Result<&'static [Value], &'static str> {
    static LAND: OnceLock<Result<Vec<Value>, String>> = OnceLock::new();
    land_cached(&LAND)
}

fn land_cached(cache: &OnceLock<Result<Vec<Value>, String>>) -> Result<&[Value], &str> {
    cache.get_or_init(|| crate::fuel::with_bundled_assets(load_bundled_land))
        .as_deref().map_err(String::as_str)
}

fn load_bundled_land() -> Result<Vec<Value>, String> {
    const ASSET: &[u8] = include_bytes!("../../../scribe/lib/ne110_land.sbrd");
    const HEADER: &[u8] = b"\x89SCRB\r\n\x1a\x01\x40\x01";
    // Reviewed dimensions of this pinned Natural Earth rendition. A replacement
    // asset must update these together, not silently cache a decoded prefix.
    const PATHS: usize = 127;
    const POINTS: usize = 4150;
    let frame = ASSET.strip_prefix(HEADER).ok_or("invalid bundled land header")?;
    let mut r = crate::read::R::new(frame);
    if r.u8().map_err(|e| e.0)? != b'D' { return Err("invalid bundled land frame".into()); }
    let body_len = r.size().map_err(|e| e.0)?;
    r.raw(body_len).map_err(|e| e.0)?;
    r.raw(2).map_err(|e| e.0)?;
    if r.more() { return Err("trailing bundled land data".into()); }

    let doc = crate::decode::decode(ASSET, crate::decode::Policy::Reject)
        .map_err(|e| e.to_string())?.value;
    let empty = |key| doc.get(key).and_then(Value::as_array).is_some_and(Vec::is_empty);
    if !empty("warnings") || !empty("undecodable") { return Err("incomplete bundled land decode".into()); }
    let ops = doc.get("chunks").and_then(Value::as_array).and_then(|chunks| match chunks.as_slice() {
        [draw] if draw.get("type").and_then(Value::as_str) == Some("D") => draw.get("ops").and_then(Value::as_array),
        _ => None,
    }).ok_or("missing bundled land paths")?;
    if ops.len() != PATHS { return Err("unexpected bundled land path count".into()); }

    let mut points = 0usize;
    for op in ops {
        let Some([name, flags, coords]) = op.as_array().map(Vec::as_slice) else {
            return Err("invalid bundled land path shape".into());
        };
        let Some([scale, coords]) = coords.as_array().map(Vec::as_slice) else {
            return Err("invalid bundled land geometry".into());
        };
        let coords = coords.as_array().ok_or("missing bundled land coordinates")?;
        if name.as_str() != Some("GEOPATH")
            || flags.as_u64().and_then(|n| u8::try_from(n).ok()).is_none()
            || scale.as_u64().is_none()
            || coords.len() < 3
            || !coords.iter().all(|point| matches!(point.as_array().map(Vec::as_slice),
                Some([x, y]) if x.as_i64().is_some() && y.as_i64().is_some()))
        {
            return Err("invalid bundled land path".into());
        }
        points = points.checked_add(coords.len()).ok_or("bundled land point count overflow")?;
    }
    if points != POINTS { return Err("unexpected bundled land point count".into()); }
    Ok(ops.clone())
}

fn h_layer(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let layer = a.get(1).and_then(|v| v.as_u64()).unwrap_or(0);
    let flags = a.get(2).and_then(|v| v.as_u64()).unwrap_or(0);
    let param = a.get(3).and_then(Value::as_u64).unwrap_or_default();
    let mut la0 = mv.la0.min(mv.la1);
    let mut la1 = mv.la0.max(mv.la1);
    let mut lo0 = mv.lo0.min(mv.lo1);
    let mut lo1 = mv.lo0.max(mv.lo1);
    if flags & 1 != 0 {
        if let Some(boxv) = a.get(4).and_then(|v| v.as_array()) {
            let v = |i: usize| -> f64 { boxv.get(i).and_then(|x: &Value| x.as_f64()).unwrap_or(0.0) / 1e5 };
            la0 = v(0).min(v(2));
            la1 = v(0).max(v(2));
            lo0 = v(1).min(v(3));
            lo1 = v(1).max(v(3));
        }
    }
    if layer == 10 {
        let fips = param;
        if !crate::region::draw(it, fips) {
            it.note_once(&crate::region::notice(fips));
        }
        return;
    }
    let name = match layer {
        1 => "land", 2 => "coast", 3 => "water", 4 => "roads", 5 => "contours",
        6 => "hillshade", 7 => "relief", 8 => "buildings", 9 => "places", _ => "layer",
    };
    if layer == 1 || layer == 2 {
        let Ok(ops) = land_ops() else {
            it.note_once(LAND_UNAVAILABLE);
            return;
        };
        it.slots_color(246, (221, 234, 200, 255));
        it.slots_color(247, (150, 160, 140, 255));
        it.slots_color(233, (70, 110, 150, 255));
        let saved_f = it.st.fill;
        let saved_s = it.st.stroke;
        let saved_w = it.st.width;
        it.st.width = 1.0;
        for op in ops.iter() {
            if op[0].as_str() == Some("GEOPATH") {
                if layer == 1 {
                    it.geopath(u8::try_from(nu(&op[1])).unwrap_or_default(), &op[2], Some((247, 248)));
                } else {
                    it.geopath(u8::try_from(nu(&op[1])).unwrap_or_default(), &op[2], Some((0, 234)));
                }
            }
        }
        it.st.fill = saved_f;
        it.st.stroke = saved_s;
        it.st.width = saved_w;
        return;
    }
    if layer == 5 {
        if mv.proj == 2 {
            it.note_once("Map layer 'contours' is not available on this receiver (no elevation data for a whole-globe view). Upgrade recommended.");
            return;
        }
        let interval = if param > 0 { param as f64 / 10.0 } else { 20.0 };
        match crate::contour::lines(la0, la1, lo0, lo1, interval) {
            None => it.note_once("Map layer 'contours' is not available on this receiver (no DEM tile covers this area). Upgrade recommended."),
            Some(levels) => {
                it.slots_color(232, (196, 150, 100, 255));
                it.slots_color(231, (150, 95, 45, 255));
                let saved = it.st.clone();
                for (level, polys) in levels {
                    let idx = f64_i64((level / interval).round()) % 5 == 0;
                    it.st.fill = 0;
                    it.st.stroke = if idx { 232 } else { 233 };
                    it.st.width = if idx { 2.2 } else { 1.1 };
                    for poly in polys {
                        if !it.spend(poly.len()) { break; }
                        let px: Vec<crate::geom::Pt> = poly.iter().map(|(la, lo)| it.project(&mv, *la, *lo)).collect();
                        if px.len() >= 2 {
                            it.shape(it.poly(&px, false), false, true, false, true);
                        }
                        if idx && flags & 2 != 0 && px.len() > 24 {
                            let k = px.len() / 2;
                            it.st.tsize = 7.0;
                            it.st.tcolor = 232;
                            if let Some(p) = px.get(k) {
                                it.text_at(p.0, p.1, &format!("{level:.0}"), Some(1), 1.0);
                            }
                        }
                    }
                }
                it.st = saved;
            }
        }
        return;
    }
    it.note_once(&format!("Map layer '{name}' is not available on this receiver (no data installed). Upgrade recommended."));
}

fn nu(v: &Value) -> u64 {
    v.as_u64().unwrap_or(0)
}

fn xml(s: &str) -> String {
    s.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;")
}

impl Interp {
    pub(crate) fn slots_color(&mut self, slot: u64, c: (u8, u8, u8, u8)) {
        self.set_slot(slot, Slot::C(c.0, c.1, c.2, c.3));
    }
}


#[cfg(test)]
mod tests {
    use super::*;

    const DOC_HEAD: &str = r##"{"form":"file","version":1,"caps":1,"libset":1,"libs":[],"names":{},"chunks":[{"type":"H","w":400,"h":300,"bg":16777215,"ops":[],"cmode":0},{"type":"D","pass":0,"ops":[["MAPVIEW",[8,8],384,284,4200000,-7200000,3200000,-6200000,0,0],"##;
    fn doc(ops: &str) -> String {
        render_json(&format!("{DOC_HEAD}{ops}]}}]}}"))
    }
    /// Bounding box (min x, max x, min y, max y) of each path, in document order.
    fn path_boxes(svg: &str) -> Vec<(f64, f64, f64, f64)> {
        svg.split("<path d=\"").skip(1).filter_map(|p| {
            let d = p.split('"').next()?;
            let v: Vec<f64> = d.split(|c: char| !(c.is_ascii_digit() || c == '.' || c == '-')).filter(|t| t.parse::<f64>().is_ok()).filter_map(|t| t.parse().ok()).collect();
            let xs: Vec<f64> = v.iter().step_by(2).copied().collect();
            let ys: Vec<f64> = v.iter().skip(1).step_by(2).copied().collect();
            Some((xs.iter().copied().fold(f64::INFINITY, f64::min), xs.iter().copied().fold(f64::NEG_INFINITY, f64::max),
                  ys.iter().copied().fold(f64::INFINITY, f64::min), ys.iter().copied().fold(f64::NEG_INFINITY, f64::max)))
        }).collect()
    }

    #[test]
    fn map_label_halo_matches_python() {
        let on = doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,12,"AB"]"##);
        let off = doc(r##"["MOPT",2,0,0],["MLINE",3500000,-7000000,3800000,-6500000,12,"AB"]"##);
        // Python draws each label line twice (white halo, then ink) unless MOPT flag 2 is set.
        assert!(on.matches("rgba(255,255,255").count() >= 1, "halo path for the label");
        assert!(on.contains("stroke-width=\"3.6\""));
        assert_eq!(off.matches("rgba(255,255,255").count(), 0);
    }

    #[test]
    fn mline_arrow_matches_python() {
        let svg = doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,28,"AB"]"##);
        // Python _arrow for this line: M276.8 121.6 L270.9 128.1 L268 121.6 Z
        assert!(svg.contains("M276.8 121.6L270.948 128.135L268.027 121.554Z"), "{svg}");
        assert!(!doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,12,"AB"]"##).contains("L268.027 121.554Z"));
    }

    #[test]
    fn mline_midpoint_label_matches_python() {
        let end = path_boxes(&doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,12,"AB"]"##));
        let mid = path_boxes(&doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,44,"AB"]"##));
        // End label "AB" starts at 283.3, 81.1; with flag 32 it is centred above the halfway point
        // of the drawn line, at 152.0, 123.7 (both renderers; previously anchored at the end).
        let lab = |b: &Vec<(f64, f64, f64, f64)>| b.get(4).copied().unwrap_or_default();
        let (a_end, a_mid) = (lab(&end), lab(&mid));
        assert!((a_end.0 - 283.3).abs() < 0.15 && (a_end.2 - 81.1).abs() < 0.15, "{a_end:?}");
        assert!((a_mid.0 - 152.0).abs() < 0.15 && (a_mid.2 - 123.7).abs() < 0.15, "{a_mid:?}");
    }

    /// Boxes of the label paths (below the frame, right of x 200) as (min x, min y).
    fn label_starts(svg: &str) -> Vec<(f64, f64)> {
        path_boxes(svg).into_iter().filter(|b| b.0 > 200.0 && b.1 > 60.0 && b.3 < 126.0 && b.1 != 118.6).map(|b| (b.0, b.2)).collect()
    }

    #[test]
    fn mray_bearing_label_and_arrow_match_python() {
        let lab = doc(r##"["MRAY",3650000,-6700000,450,200,0,4,"Ray"]"##);
        let st = label_starts(&lab);
        // Python (rhumb ray, the default): "Ray" at 269.0, 100.0 and "045°" at 268.6, 112.5.
        assert!(st.iter().any(|q| (q.0 - 269.0).abs() < 0.15 && (q.1 - 100.0).abs() < 0.15), "{st:?}");
        assert!(st.iter().any(|q| (q.0 - 268.6).abs() < 0.15 && (q.1 - 112.5).abs() < 0.15), "{st:?}");
        let arrow = doc(r##"["MRAY",3650000,-6700000,450,200,0,16,""]"##);
        assert!(arrow.contains("M261.122 128.01L256.048 135.166L252.401 128.958Z"), "{arrow}");
    }

    #[test]
    fn mline_label_lines_are_stacked_like_python() {
        let st = label_starts(&doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,12,"AB"]"##));
        // Python stacks AB / distance / bearing on baselines 12.5 px apart: tops 81.1, 93.6, 106.1.
        for y in [81.1, 93.6, 106.1] {
            assert!(st.iter().any(|q| (q.1 - y).abs() < 0.15), "{y} {st:?}");
        }
    }

    #[test]
    fn scale_caption_matches_python() {
        let sph = doc(r##"["MOPT",0,0,0,1],["MSCALE",0,0]"##);
        let dat = doc(r##"["MOPT",0,0,0,0,null,2],["MSCALE",0,0]"##);
        let plain = doc(r##"["MSCALE",0,0]"##);
        let cap = |svg: &str| path_boxes(svg).into_iter().find(|b| b.2 > 274.5 && b.0 < 100.0 && b.1 < 200.0);
        let (a, b) = (cap(&sph).unwrap_or_default(), cap(&dat).unwrap_or_default());
        // Python: "sphere R 6371.0088 km" spans 35.0..162.0, top 275.0; "NAD27 ellipsoid" 35.3..113.0, top 274.7.
        assert!((a.0 - 35.0).abs() < 0.15 && (a.1 - 162.0).abs() < 0.15 && (a.2 - 275.0).abs() < 0.15, "{a:?}");
        assert!((b.0 - 35.3).abs() < 0.15 && (b.1 - 113.0).abs() < 0.15 && (b.2 - 274.7).abs() < 0.15, "{b:?}");
        assert!(cap(&plain).is_none());
        assert!(sph.contains("#6e6e6e"));
    }

    #[test]
    fn mray_rhumb_default_matches_python() {
        let rh = doc(r##"["MAPVIEW",[8,8],384,284,6000000,-7000000,2000000,-2000000,0,0],["MRAY",3000000,-6000000,800,3500,0,0,""]"##);
        let gc = doc(r##"["MAPVIEW",[8,8],384,284,6000000,-7000000,2000000,-2000000,0,0],["MRAY",3000000,-6000000,800,3500,0,1,""]"##);
        let end = |svg: &str| path_boxes(svg).into_iter().find(|b| (b.0 - 84.8).abs() < 0.05).unwrap_or_default();
        // Python: the rhumb ray (bit 0 clear, the editor default) has top y 182.09; the great circle 210.48.
        assert!((end(&rh).2 - 182.09).abs() < 0.15, "{:?}", end(&rh));
        assert!((end(&gc).2 - 210.48).abs() < 0.15, "{:?}", end(&gc));
    }

    #[test]
    fn latlon_grid_labels_only_matches_python() {
        let mv = r##"["MAPVIEW",[8,8],384,284,6000000,-7000000,2000000,-2000000,0,0],"##;
        let only = doc(&[mv, r##"["MGRID",0,1000,4]"##].concat());
        let boxes = path_boxes(&only);
        // Python labels-only: no grid lines, first latitude label at 12.3, 210.0 and longitude labels at top y 10.0.
        assert!(!boxes.iter().any(|b| (b.0 - 84.8).abs() < 0.05 && (b.1 - 84.8).abs() < 0.05), "{boxes:?}");
        assert!(boxes.iter().any(|b| (b.0 - 12.3).abs() < 0.15 && (b.2 - 210.0).abs() < 0.15), "{boxes:?}");
        assert!(boxes.iter().any(|b| (b.0 - 88.5).abs() < 0.15 && (b.2 - 10.0).abs() < 0.15), "{boxes:?}");
    }

    #[test]
    fn inspector_controls_change_the_rust_preview_like_python() {
        // Table of inspector controls that changed the Python SVG: (records, add-on off, add-on on).
        let wpts = r##"["WPT",1,4150000,-7080000,120,1788256800,6,"W1AAA","note"],["WPT",2,4180000,-6860000,120,1788256800,6,"W1BBB","note"]"##;
        let route = r##"["WPT",1,3660000,-8400000,null,null,1,"start",""],["WPT",2,3640000,-8350000,null,null,1,"mid",""],["WPT",3,3620000,-8280000,null,null,1,"end",""],["ROUTE",1,"r",0,[["w",1],["w",2],["w",3]]]"##;
        let track = r##"["GTRACK",1,"t",3,[[[3618110,-8272000,4815,1788256800],[3619100,-8271151,5346,1788257610],[3620200,-8270326,5617,1788258510],[3621300,-8271333,5270,1788259410],[3622400,-8271965,5713,1788260310]]]]"##;
        let area = r##"["AREA",1,"sector",0,[[[3622000,-8275000],[3622000,-8265000],[3616000,-8265000],[3616000,-8275000]]]]"##;
        let rows: &[(&str, &str, &str, &str)] = &[
            ("MWPT comment", wpts, r##"["MWPT",0,1,16]"##, r##"["MWPT",0,5,16]"##),
            ("MWPT time", wpts, r##"["MWPT",0,1,16]"##, r##"["MWPT",0,9,16]"##),
            ("MWPT coordinates", wpts, r##"["MWPT",0,1,16]"##, r##"["MWPT",0,17,16]"##),
            ("MROUTE arrows", route, r##"["MROUTE",1,0]"##, r##"["MROUTE",1,4]"##),
            ("MROUTE total", route, r##"["MROUTE",1,0]"##, r##"["MROUTE",1,8]"##),
            ("MROUTE leg numbers", route, r##"["MROUTE",1,0]"##, r##"["MROUTE",1,16]"##),
            ("MTRACK time ticks", track, r##"["MTRACK",1,0]"##, r##"["MTRACK",1,8]"##),
            ("MAREA area", area, r##"["MAREA",1,1,0,0]"##, r##"["MAREA",1,3,0,0]"##),
            ("MAREA perimeter", area, r##"["MAREA",1,1,0,0]"##, r##"["MAREA",1,5,0,0]"##),
            ("MAREA sectors", area, r##"["MAREA",1,0,0,0]"##, r##"["MAREA",1,0,3,3]"##),
            ("MRINGS labels", "", r##"["MRINGS",3700000,-6700000,500,3,0,0]"##, r##"["MRINGS",3700000,-6700000,500,3,0,1]"##),
            ("MTEXT dot", "", r##"["MTEXT",3700000,-6700000,0,"Text"]"##, r##"["MTEXT",3700000,-6700000,1,"Text"]"##),
        ];
        for (name, recs, off, on) in rows {
            let mk = |op: &str| {
                let r = if recs.is_empty() { String::new() } else { format!(r##",{{"type":"r","ops":[{recs}]}}"##) };
                let mv = r##"["MAPVIEW",[8,8],384,284,4250000,-8450000,3550000,-6500000,0,0]"##;
                render_json(&format!(r##"{{"form":"file","version":2,"grammar":2,"caps":97,"libset":1,"libs":[],"chunks":[{{"type":"D","pass":0,"ops":[{mv},{op}]}}{r}]}}"##))
            };
            let (a, b) = (mk(off), mk(on));
            assert_ne!(a, b, "{name}: control does not change the preview");
        }
    }

    #[test]
    fn oversized_sector_grid_stops_at_the_work_budget() {
        let mut ring = Vec::new();
        for k in 0..1500 {
            let a = (k as f64) * std::f64::consts::TAU / 1500.0;
            ring.push(format!("[{},{}]", 3619000 + (2500.0 * a.sin()) as i64, -8270000 + (3500.0 * a.cos()) as i64));
        }
        let recs = format!(r##"["AREA",1,"s",0,[[{}]]]"##, ring.join(","));
        let json = format!(r##"{{"form":"file","version":2,"grammar":2,"caps":97,"libset":1,"libs":[],"chunks":[{{"type":"D","pass":0,"ops":[["MAPVIEW",[8,8],384,284,3624000,-8278000,3614000,-8262000,0,0],["MAREA",1,0,1000,1000]]}},{{"type":"r","ops":[{recs}]}}]}}"##);
        let d: Value = serde_json::from_str(&json).unwrap();
        let bytes = crate::encode::encode_doc(&d).expect("encode");
        let start = std::time::Instant::now();
        let rr = crate::view::render_doc(&bytes, 0.0, 0);
        assert!(rr.notices.iter().any(|n| n.contains("budget") || n.contains("safety limit")), "{:?}", rr.notices);
        assert!(start.elapsed().as_secs() < 20, "sector scan did not stop at the budget");
    }

    #[test]
    fn mdecl_diagram_bit_matches_python() {
        let off = doc(r##"["MDECL",2,48,0]"##);
        let on = doc(r##"["MDECL",2,48,1]"##);
        // Python draws nothing for flags 0 (b0 = diagram clear) and the diagram for flags 1.
        assert_eq!(path_boxes(&off).len(), 2, "{off}");
        assert!(path_boxes(&on).len() > 10);
    }

    #[test]
    fn many_line_labels_stay_within_the_work_budget() {
        let mut ops = String::from(r##"["MOPT",1,0,0]"##);
        for i in 0..1500 {
            let la = 3_300_000 + (i % 20) * 30_000;
            let lo = -7_100_000 + (i / 20) * 25_000;
            ops.push_str(&format!(",{}", format!(r##"["MLINE",{la},{lo},{},{},12,"L{i}"]"##, la + 20_000, lo + 15_000)));
        }
        let start = std::time::Instant::now();
        let d: Value = serde_json::from_str(&format!("{DOC_HEAD}{ops}]}}]}}")).unwrap();
        let bytes = crate::encode::encode_doc(&d).expect("encode");
        let rr = crate::view::render_doc(&bytes, 0.0, 0);
        // 1500 labels make the quadratic overlap scans pass MAX_STEPS, so placement must stop there.
        assert!(rr.notices.iter().any(|n| n.contains("safety limit")), "{:?}", rr.notices);
        let svg = rr.svg;
        assert!(svg.contains("<path"));
        assert!(start.elapsed().as_secs() < 20, "placement did not stop at the budget");
    }

    #[test]
    fn magnetic_bearings_match_python() {
        // Python WMM2025 on 2026-12-02: declination -13.240 at (35N, 70W) and -14.813 at (38N, 65W).
        let plain = doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,12,""]"##);
        let mag = doc(r##"["MLINE",3500000,-7000000,3800000,-6500000,76,""]"##);
        let opt = doc(r##"["MOPT",0,0,0,2],["MLINE",3500000,-7000000,3800000,-6500000,12,""]"##);
        assert_ne!(plain, mag);
        assert_eq!(mag, opt, "flag 64 and MOPT magnetic label the same");
        let d = decl_at_test(35.0, -70.0);
        assert!((d - -13.23968).abs() < 1e-3, "{d}");
        let ray = doc(r##"["MRAY",3650000,-6700000,450,200,0,68,""]"##);
        let ray_true = doc(r##"["MRAY",3650000,-6700000,450,200,0,4,""]"##);
        let boxes = path_boxes(&ray);
        let tboxes = path_boxes(&ray_true);
        let boxes: Vec<_> = boxes.into_iter().skip(1).collect();
        let tboxes: Vec<_> = tboxes.into_iter().skip(1).collect();
        // A magnetic ray is drawn along bearing + declination, so its path differs from the true one.
        assert_ne!(boxes.get(1), tboxes.get(1));
        let d2 = decl_at_test(36.5, -67.0);
        let want: Vec<_> = path_boxes(&doc(&format!(r##"["MRAY",3650000,-6700000,{},200,0,4,""]"##, f64_i64(((45.0 + d2) * 10.0).round())))).into_iter().skip(1).collect();
        let (g, w) = (boxes.get(1).copied().unwrap_or_default(), want.get(1).copied().unwrap_or_default());
        assert!((g.0 - w.0).abs() < 0.2 && (g.1 - w.1).abs() < 0.2 && (g.2 - w.2).abs() < 0.2 && (g.3 - w.3).abs() < 0.2, "{g:?} {w:?}");
    }

    fn decl_at_test(la: f64, lo: f64) -> f64 {
        crate::wmm::declination(la, lo, crate::wmm::decimal_year(2026, 12, 2))
    }

    #[test]
    fn cold_bundled_land_cache_loads_complete_asset_without_spending_request_work() {
        let _request = crate::fuel::Scope::enter();
        let limit = crate::fuel::LIMIT;
        assert!(crate::fuel::charge(limit.checked_sub(1).unwrap()));
        let cold = OnceLock::new();
        let ops = land_cached(&cold).expect("complete pinned land asset");
        assert_eq!(ops.len(), 127);
        assert_eq!(crate::fuel::remaining(), 1);
        assert!(crate::fuel::charge(1));
        assert!(std::ptr::eq(ops, land_cached(&cold).unwrap()));
        assert_eq!(crate::fuel::remaining(), 0);
        assert!(!crate::fuel::charge(1));
    }
    #[test]
    fn coordinate_readout_matches_python_formatter() {
        let cases = [
            ((41.714775, -72.72726), ["41.71478°N 72.72726°W", "41°42.887'N 072°43.636'W", "41°42'53.2\"N 072°43'38.1\"W", "18T 689067E 4620605N", "18T XM 89066 20604", "FN31pr"]),
            ((-33.8688, 151.2093), ["33.86880°S 151.20930°E", "33°52.128'S 151°12.558'E", "33°52'07.7\"S 151°12'33.5\"E", "56H 334369E 6250948N", "56H LH 34368 50948", "QF56od"]),
            ((78.0, -10.0), ["78.00000°N 10.00000°W", "78°00.000'N 010°00.000'W", "78°00'00.0\"N 010°00'00.0\"W", "29X 476791E 8658568N", "29X MG 76791 58567", "IQ58aa"]),
            ((0.0, 0.0001), ["0.00000°N 0.00010°E", "00°00.000'N 000°00.006'E", "00°00'00.0\"N 000°00'00.4\"E", "31N 166033E 0N", "31N AA 66032 00000", "JJ00aa"]),
            ((-0.00001, -179.99999), ["0.00001°S 179.99999°W", "00°00.001'S 179°59.999'W", "00°00'00.0\"S 180°00'00.0\"W", "1M 166023E 9999999N", "1M AV 66022 99998", "AI09ax"]),
            ((42.08588, -71.94921), ["42.08588°N 71.94921°W", "42°05.153'N 071°56.953'W", "42°05'09.2\"N 071°56'57.2\"W", "19T 256071E 4663521N", "19T BG 56071 63521", "FN42ac"]),
        ];
        for ((lat, lon), want) in cases {
            for f in 0..6 {
                assert_eq!(fmt_coord(lat, lon, f), want[f as usize], "{lat},{lon} fmt {f}");
            }
        }
    }

    #[test]
    fn legend_draws_paint_and_symbol_swatches() {
        let doc: Value = serde_json::from_str(r##"{"form":"file","version":1,"caps":1,"libset":1,"libs":[],"names":{},"chunks":[{"type":"H","w":400,"h":300,"bg":16777215,"ops":[],"cmode":0},{"type":"D","pass":0,"ops":[["MAPVIEW",[8,8],624,624,4206250,-7195830,18000000,0,2,2],["MLEGEND",1,[[0,15,"line"],[4,13,"dashed"],[1,5,"area"],[2,9,"point"],[3,0,"pin"],[3,3,"symbol"]]]],"cmode":0}]}"##).unwrap();
        let bytes = crate::encode::encode_doc(&doc).expect("encode legend sample");
        let svg = crate::view::render_doc(&bytes, 0.0, 0).svg;
        // Swatch geometry and stroke widths as the Python renderer draws them.
        assert!(svg.contains(r##"L508 543" fill="none" stroke="#ff00ff" stroke-width="1.6""##), "line swatch");
        assert!(svg.contains(r##"stroke-dasharray="4 3""##), "dashed line swatch");
        assert!(svg.contains(r##"M488 562L508 562L508 572L488 572Z" fill="#ff0000""##), "area swatch");
        assert!(svg.contains("502 579"), "point swatch");
        assert!(svg.matches("<path").count() >= 49, "symbol swatches");
    }

    #[test]
    fn rhumb_line_and_sphere_match_python() {
        let (a, b) = ((40.0, -74.0), (51.5, -0.1));
        set_sphere(false);
        let (d, az) = rhumb(a, b);
        assert!((d - 5861.065383).abs() < 1e-3 && (az - 77.403692).abs() < 1e-5, "{d} {az}");
        let pts = rhumb_points(a, b, 8);
        assert_eq!(pts.len(), 9);
        let mid = pts.get(4).copied().unwrap_or_default();
        assert!((mid.0 - 46.050155).abs() < 1e-5 && (mid.1 - -37.05).abs() < 1e-9, "{mid:?}");
        let e = dist_km(a, b);
        set_sphere(true);
        let s = dist_km(a, b);
        set_sphere(false);
        assert!((e - 5636.723947).abs() < 1e-3 && (s - 5621.816089).abs() < 1e-3, "{e} {s}");
    }

    fn render_json(json: &str) -> String {
        let doc: Value = serde_json::from_str(json).unwrap();
        let bytes = crate::encode::encode_doc(&doc).expect("encode");
        crate::view::render_doc(&bytes, 0.0, 0).svg
    }

    #[test]
    fn sphere_option_does_not_leak_into_next_document() {
        let base = r##"{"form":"file","version":1,"caps":1,"libset":1,"libs":[],"names":{},"chunks":[{"type":"H","w":400,"h":300,"bg":16777215,"ops":[],"cmode":0},{"type":"D","pass":0,"ops":[["MAPVIEW",[8,8],384,284,4200000,-7200000,18000000,0,2,2],MOPT["MLINE",4200000,-7200000,5150000,-10000,5,""]],"cmode":0}]}"##;
        let default_doc = base.replace("MOPT", "");
        let sphere_doc = base.replace("MOPT", r#"["MOPT",0,0,0,1],"#);
        let wgs = render_json(&default_doc);
        let sph = render_json(&sphere_doc);
        assert_ne!(wgs, sph, "sphere must change the projection");
        assert_eq!(render_json(&default_doc), wgs, "default doc after a sphere doc must stay WGS84");
    }

    #[test]
    fn map_units_convert_scale_and_line_labels() {
        assert_eq!(unit_km(1), (1.609344, "mi"));
        assert_eq!(unit_km(2), (1.852, "nm"));
        assert_eq!(unit_km(0), (1.0, "km"));
        let miles = render_json(r##"{"form":"file","version":1,"caps":1,"libset":1,"libs":[],"names":{},"chunks":[{"type":"H","w":400,"h":300,"bg":16777215,"ops":[],"cmode":0},{"type":"D","pass":0,"ops":[["MAPVIEW",[8,8],384,284,4200000,-7200000,3200000,-6200000,0,0],["MOPT",0,1,0],["MSCALE",0,0],["MLINE",3500000,-7000000,3800000,-6500000,4,""]],"cmode":0}]}"##);
        let km = render_json(r##"{"form":"file","version":1,"caps":1,"libset":1,"libs":[],"names":{},"chunks":[{"type":"H","w":400,"h":300,"bg":16777215,"ops":[],"cmode":0},{"type":"D","pass":0,"ops":[["MAPVIEW",[8,8],384,284,4200000,-7200000,3200000,-6200000,0,0],["MOPT",0,1,0],["MSCALE",0,0],["MLINE",3500000,-7000000,3800000,-6500000,4,""]],"cmode":0}]}"##.replace("[\"MOPT\",0,1,0]", "[\"MOPT\",0,0,0]").as_str());
        assert_ne!(miles, km, "mi units change the scale and line labels");
    }

    #[test]
    fn long_rhumb_ray_does_not_double_back_at_the_dateline() {
        for bearing in [900, 2700] {
            let svg = doc(&format!(r#"["MAPVIEW",[8,8],384,284,7000000,-2000000,5000000,2000000,0,0],["MRAY",6000000,0,{bearing},0,0,0,""]"#));
            let boxes = path_boxes(&svg);
            let ray = boxes.iter().find(|b| b.2 == 150.0 && b.3 == 150.0).expect("horizontal ray");
            if bearing == 900 { assert_eq!(ray.0, 200.0); } else { assert_eq!(ray.1, 200.0); }
        }
    }

    #[test]
    fn map_text_and_grid_sizes_are_capped() {
        for (op, cap) in [(r#"["MTEXT",3700000,-6700000,0,"Site"]"#, 12), (r#"["MGRID",1,2,4]"#, 9)] {
            let render = |size| doc(&format!(r#"["TSIZE",{size}],{op}"#));
            assert_eq!(render(24), render(cap));
            assert_ne!(render(6), render(cap));
        }
    }

    #[test]
    fn map_scale_has_two_equal_segments_and_a_padded_panel() {
        let svg = doc(r#"["MSCALE",0,0]"#);
        let boxes = path_boxes(&svg);
        let [_, _, panel, black, white, ..] = boxes.as_slice() else { panic!("{boxes:?}") };
        assert_eq!((panel.0, panel.2, panel.3), (26.0, 248.0, 274.0));
        assert_eq!((black.0, black.2, black.3), (34.0, 263.0, 267.0));
        assert_eq!(black.1, white.0);
        assert!(((white.1 - black.0) * KM_PER_DEG * 37f64.to_radians().cos() * 10.0 / 384.0 - 100.0).abs() < 0.01);
        assert!((white.1 - white.0 - (black.1 - black.0)).abs() < 0.01);
    }

    #[test]
    fn preview_day_only_applies_to_undated_maps() {
        let explicit = doc(r#"["MDECL",2,48,1,1500]"#);
        set_preview_day(1500);
        assert_eq!(doc(r#"["MDECL",2,48,1]"#), explicit);
        set_preview_day(10);
        assert_ne!(doc(r#"["MDECL",2,48,1]"#), explicit);
        assert_eq!(doc(r#"["MOPT",0,0,0,0,1500],["MDECL",2,48,1]"#), explicit);
        PREVIEW_DAY.with(|d| d.set(None));
    }

    #[test]
    fn coordinate_readout_places_both_lines_together() {
        let readout = r#"["MCOORD",3700000,-6700000,0,0,"Site"]"#;
        let render = |size, flags, extra: &str| doc(&format!(r#"["TSIZE",{size}],["MOPT",{flags},0,0],{extra}{readout}"#));
        let plain = render(10, 2, "");
        assert_eq!(plain, render(24, 2, ""));
        assert_eq!(plain, render(24, 3, ""));
        let crowded = render(24, 3, &format!("{readout},"));
        let boxes = path_boxes(&crowded);
        // Two frame paths and two six-path blocks with just one leader.
        let [_, _, east @ .., leader, a, b, c, d, e, f] = boxes.as_slice() else { panic!("{boxes:?}") };
        assert_eq!(leader, &(195.0, 200.0, 150.0, 150.0));
        let west = [*a, *b, *c, *d, *e, *f];
        for block in [east, west.as_slice()] {
            let [title, first, ring, next, _, end] = block else { panic!("{block:?}") };
            assert!((title.0 - first.0).abs() < 0.01);
            assert!((first.3 - title.3 - 12.5).abs() < 0.01);
            assert!((ring.1 - ring.0 - 3.0).abs() < 0.01);
            assert!(next.0 > ring.1 && end.1 < 392.0);
        }
        assert!(boxes.get(2).unwrap().0 > 200.0 && boxes.last().unwrap().1 < 200.0);
    }

}
