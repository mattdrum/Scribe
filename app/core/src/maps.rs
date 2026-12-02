//! Map projections and the map drawing ops used by the ham and SAR samples.
//! Geodesics are Karney / WGS84 via geographiclib (the same library the reference uses).

use crate::geom::{Pt, Seg};
use crate::hershey;
use crate::view::{Interp, Mv, Slot};
use geographiclib_rs::{DirectGeodesic, Geodesic, InverseGeodesic};
use serde_json::Value;

const KM_PER_DEG: f64 = 6371.0088 * std::f64::consts::PI / 180.0;
const HALF_KM: f64 = 20003.931;

pub fn is_map(name: &str) -> bool {
    matches!(name, "MOPT" | "MWPT" | "MROUTE" | "MTRACK" | "MAREA" | "MRINGS" | "MLINE" | "MRAY" | "MGRID" | "MSCALE" | "MNORTH" | "MLEGEND" | "MCOORD" | "MTEXT" | "MDECL" | "MLAYER")
}

pub fn ease(ease: u8, keys: &[(f64, f64)], mut t: f64) -> f64 {
    if keys.is_empty() {
        return 0.0;
    }
    let cyc = ease & 0x80 != 0;
    let ease = ease & 0x7f;
    if cyc && keys.len() > 1 && t > keys.last().unwrap().0 {
        let span = keys.last().unwrap().0 - keys[0].0;
        if span > 0.0 {
            t = keys[0].0 + (t - keys[0].0) % span;
        }
    }
    if t <= keys[0].0 {
        return keys[0].1;
    }
    for w in keys.windows(2) {
        let ((t0, v0), (t1, v1)) = (w[0], w[1]);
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
    keys.last().unwrap().1
}

fn g84() -> Geodesic {
    Geodesic::wgs84()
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
    match name {
        "MOPT" => {
            it.st.mapopt.collide = a.get(1).map(|v| v.as_u64().unwrap_or(0) & 1 != 0).unwrap_or(false);
            it.st.mapopt.halo = a.get(1).map(|v| v.as_u64().unwrap_or(0) & 2 == 0).unwrap_or(true);
            it.st.mapopt.units = a.get(2).and_then(|v| v.as_u64()).unwrap_or(0) as u8;
            it.st.mapopt.fmt = a.get(3).and_then(|v| v.as_u64()).unwrap_or(0) as u8;
        }
        "MWPT" => h_wpt(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0), a.get(3).map(|v| v.as_f64().unwrap_or(16.0)).unwrap_or(16.0)),
        "MROUTE" => h_route(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MTRACK" => h_track(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MAREA" => h_area(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).and_then(|v| v.as_u64()).unwrap_or(0), a.get(3).and_then(|v| v.as_u64()).unwrap_or(0), a.get(4).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MRINGS" => h_rings(it, a),
        "MLINE" => h_line(it, a),
        "MRAY" => h_ray(it, a),
        "MGRID" => h_grid(it, a.get(1).and_then(|v| v.as_u64()).unwrap_or(0), a.get(2).map(|v| v.as_f64().unwrap_or(1.0)).unwrap_or(1.0), a.get(3).and_then(|v| v.as_u64()).unwrap_or(0)),
        "MSCALE" => h_scale(it),
        "MNORTH" => h_north(it, a.get(2).map(|v| v.as_f64().unwrap_or(28.0)).unwrap_or(28.0)),
        "MLEGEND" => h_legend(it, a),
        "MCOORD" | "MTEXT" => {
            let Some(mv) = it.st.map.clone() else { return };
            let p = it.project(&mv, ll(&Value::Array(a.to_vec()), 1), ll(&Value::Array(a.to_vec()), 2));
            let label = a.last().and_then(|v| v.as_str()).unwrap_or("");
            if !label.is_empty() {
                it.text_at(p.0 + 4.0, p.1, label, Some(0), 1.0);
            }
        }
        "MDECL" => it.note_once("magnetic declination (WMM2025) is not computed in this viewer build"),
        "MLAYER" => it.note_once("a map layer (contours or tiles) is not installed in this viewer build; the grid still draws"),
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
    let mut items: Vec<Value> = if wid == 0 { it.wpt.values().cloned().collect() } else { it.wpt.get(&wid).cloned().into_iter().collect() };
    items.sort_by_key(|w| w.get(1).and_then(|v| v.as_u64()).unwrap_or(0));
    for w in items {
        let la = ll(&w, 2);
        let lo = ll(&w, 3);
        let p = it.project(&mv, la, lo);
        if !inside(&mv, p, 2.0) {
            continue;
        }
        let sym = w.get(6).and_then(|v| v.as_u64()).unwrap_or(0);
        // map symbols live at 512 + index
        let sid = if sym < 512 { 512 + sym } else { sym };
        if it.syms.contains_key(&sid) {
            let body = it.syms.get(&sid).cloned().unwrap_or_default();
            let saved = it.st.clone();
            let sc = size / 32.0 * 16.0;
            it.st.m = crate::geom::mul(it.st.m, [sc / 16.0, 0.0, 0.0, sc / 16.0, p.0, p.1]);
            it.exec(&body);
            it.st = saved;
        } else {
            it.shape(crate::geom::ellipse_segs(p.0, p.1, size * 0.18, size * 0.18), true, true, false, false);
        }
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
        if !lines.is_empty() {
            it.text_at(p.0 + size * 0.45, p.1 - 2.0, &lines.join(" "), Some(0), 1.0);
        }
    }
}

fn h_route(it: &mut Interp, rid: u64, flags: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let Some(rt) = it.route.get(&rid).cloned() else { return };
    let items = rt.get(4).and_then(|v| v.as_array()).cloned().unwrap_or_default();
    let mut llpts = Vec::new();
    for itx in &items {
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
        let seg = if flags & 32 != 0 {
            let n = (dist_km(w[0], w[1]) / 60.0) as usize + 2;
            gc(w[0], w[1], n.clamp(2, 96))
        } else {
            vec![w[0], w[1]]
        };
        for (i, q) in seg.into_iter().enumerate() {
            if i == 0 && !line.is_empty() {
                continue;
            }
            line.push(it.project(&mv, q.0, q.1));
        }
    }
    it.shape(it.poly(&line, false), false, true, false, true);
    if flags & 1 != 0 || flags & 2 != 0 {
        for w in llpts.windows(2) {
            let d = dist_km(w[0], w[1]);
            let b = bearing(w[0], w[1]);
            let pa = it.project(&mv, w[0].0, w[0].1);
            let pb = it.project(&mv, w[1].0, w[1].1);
            let mut parts = Vec::new();
            if flags & 1 != 0 { parts.push(format!("{d:.1} km")); }
            if flags & 2 != 0 { parts.push(format!("{b:03.0}°")); }
            it.text_at((pa.0 + pb.0) / 2.0, (pa.1 + pb.1) / 2.0 - 8.0, &parts.join(" "), Some(1), 1.0);
        }
    }
}

fn h_track(it: &mut Interp, tid: u64, flags: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let Some(tk) = it.track.get(&tid).cloned() else { return };
    let segs = tk.get(4).and_then(|v| v.as_array()).cloned().unwrap_or_default();
    let has_e = tk.get(3).and_then(|v| v.as_u64()).unwrap_or(0) & 1 != 0;
    let mut allp: Vec<Value> = Vec::new();
    for sg in &segs {
        if let Some(a) = sg.as_array() { allp.extend(a.iter().cloned()); }
    }
    if allp.is_empty() {
        return;
    }
    let elevs: Vec<f64> = allp.iter().filter_map(|p| p.get(2).and_then(|v| v.as_f64())).collect();
    let (lo_e, hi_e) = elevs.iter().fold((f64::MAX, f64::MIN), |(a, b), e| (a.min(*e), b.max(*e)));
    for sg in &segs {
        let Some(sg) = sg.as_array() else { continue };
        if sg.len() < 2 { continue; }
        if flags & 2 != 0 && has_e && hi_e > lo_e {
            for w in sg.windows(2) {
                let e = (w[0].get(2).and_then(|v| v.as_f64()).unwrap_or(lo_e) + w[1].get(2).and_then(|v| v.as_f64()).unwrap_or(lo_e)) / 2.0;
                let t = ((e - lo_e) / (hi_e - lo_e)).clamp(0.0, 1.0);
                let col = ramp(t);
                it.slots_color(239, col);
                let saved = it.st.stroke;
                it.st.stroke = 240;
                let p0 = it.project(&mv, ll(&w[0], 0), ll(&w[0], 1));
                let p1 = it.project(&mv, ll(&w[1], 0), ll(&w[1], 1));
                it.shape(vec![Seg::M(p0), Seg::L(p1)], false, true, false, true);
                it.st.stroke = saved;
            }
        } else {
            let px: Vec<Pt> = sg.iter().map(|p| it.project(&mv, ll(p, 0), ll(p, 1))).collect();
            it.shape(it.poly(&px, false), false, true, false, true);
        }
    }
    if flags & 1 != 0 {
        let a = it.project(&mv, ll(&allp[0], 0), ll(&allp[0], 1));
        let b = it.project(&mv, ll(allp.last().unwrap(), 0), ll(allp.last().unwrap(), 1));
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
        let b = it.project(&mv, ll(allp.last().unwrap(), 0), ll(allp.last().unwrap(), 1));
        let name = tk.get(2).and_then(|v| v.as_str()).unwrap_or("");
        it.text_at(b.0 + 8.0, b.1, name, Some(0), 1.0);
    }
}

fn ramp(t: f64) -> (u8, u8, u8, u8) {
    let stops: [(f64, [u8; 3]); 5] = [(0.0, [40, 70, 170]), (0.35, [40, 160, 150]), (0.6, [150, 200, 60]), (0.8, [240, 170, 40]), (1.0, [215, 40, 40])];
    for w in stops.windows(2) {
        if t <= w[1].0 {
            let f = (t - w[0].0) / (w[1].0 - w[0].0);
            let mix = |i: usize| (w[0].1[i] as f64 + (w[1].1[i] as f64 - w[0].1[i] as f64) * f) as u8;
            return (mix(0), mix(1), mix(2), 255);
        }
    }
    (215, 40, 40, 255)
}

fn h_area(it: &mut Interp, aid: u64, flags: u64, rows: u64, cols: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let Some(ar) = it.area.get(&aid).cloned() else { return };
    let rings = ar.get(4).and_then(|v| v.as_array()).cloned().unwrap_or_default();
    for (i, ring) in rings.iter().enumerate() {
        let Some(ring) = ring.as_array() else { continue };
        let px: Vec<Pt> = ring.iter().map(|p| it.project(&mv, ll(p, 0), ll(p, 1))).collect();
        it.shape(it.poly(&px, true), i == 0, true, false, false);
    }
    if flags & 1 != 0 {
        if let Some(name) = ar.get(2).and_then(|v| v.as_str()) {
            if let Some(ring) = rings.first().and_then(|r| r.as_array()) {
                if let Some(p0) = ring.first() {
                    let p = it.project(&mv, ll(p0, 0), ll(p0, 1));
                    it.text_at(p.0, p.1 - 12.0, name, Some(1), 1.0);
                }
            }
        }
    }
    let _ = (rows, cols);
}

fn h_rings(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let la = a.get(1).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let lo = a.get(2).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let step = a.get(3).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 10.0;
    let count = a.get(4).and_then(|v| v.as_u64()).unwrap_or(0);
    let unit = a.get(5).and_then(|v| v.as_u64()).unwrap_or(0);
    let uk = [1.0, 1.609344, 1.852][unit.min(2) as usize];
    let name = ["km", "mi", "nm"][unit.min(2) as usize];
    for k in 1..=count {
        let r_km = k as f64 * step * uk;
        if r_km > HALF_KM - 1.0 { break; }
        let pts: Vec<Pt> = (0..=360).step_by(3).map(|b| {
            let (y, x) = dest(la, lo, b as f64, r_km);
            it.project(&mv, y, x)
        }).collect();
        it.shape(it.poly(&pts, false), false, true, false, true);
        let (y, x) = dest(la, lo, 45.0, r_km);
        let p = it.project(&mv, y, x);
        if inside(&mv, p, 8.0) {
            it.text_at(p.0, p.1, &format!("{} {name}", k as f64 * step), Some(1), 1.0);
        }
    }
}

fn h_line(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let p1 = (a.get(1).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5, a.get(2).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5);
    let p2 = (a.get(3).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5, a.get(4).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5);
    let flags = a.get(5).and_then(|v| v.as_u64()).unwrap_or(0);
    let label = a.get(6).and_then(|v| v.as_str()).unwrap_or("");
    let mode = flags & 3;
    let n = (dist_km(p1, p2) / 80.0) as usize;
    let pts = if mode == 0 { vec![p1, p2] } else { gc(p1, p2, n.clamp(8, 180)) };
    let px: Vec<Pt> = pts.iter().map(|q| it.project(&mv, q.0, q.1)).collect();
    it.shape(it.poly(&px, false), false, true, false, true);
    if let Some(end) = px.last() {
        it.shape(crate::geom::ellipse_segs(end.0, end.1, 3.0, 3.0), true, true, false, false);
        let mut text = label.to_string();
        if flags & 4 != 0 {
            text = format!("{text} {:.0} km", dist_km(p1, p2));
        }
        if flags & 8 != 0 {
            text = format!("{text} {:03.0}°", bearing(p1, p2));
        }
        if !text.is_empty() {
            it.text_at(end.0 + 6.0, end.1 - 4.0, text.trim(), Some(0), 1.0);
        }
    }
}

fn h_ray(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let la = a.get(1).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let lo = a.get(2).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 1e5;
    let brg = a.get(3).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0) / 10.0;
    let length = a.get(4).map(|v| v.as_f64().unwrap_or(0.0)).unwrap_or(0.0);
    let unit = a.get(5).and_then(|v| v.as_u64()).unwrap_or(0);
    let label = a.last().and_then(|v| v.as_str()).unwrap_or("");
    let uk = [1.0, 1.609344, 1.852][unit.min(2) as usize];
    let l = if length == 0.0 { HALF_KM - 5.0 } else { length * uk };
    let n = (l / 60.0) as usize;
    let n = n.clamp(16, 240);
    let pts: Vec<Pt> = (0..=n).map(|i| {
        let (y, x) = dest(la, lo, brg, l * i as f64 / n as f64);
        it.project(&mv, y, x)
    }).collect();
    it.shape(it.poly(&pts, false), false, true, false, true);
    if !label.is_empty() {
        if let Some(p) = pts.iter().rev().find(|p| inside(&mv, **p, 10.0)) {
            it.text_at(p.0 + 6.0, p.1, label, Some(0), 1.0);
        }
    }
}

fn h_grid(it: &mut Interp, kind: u64, step: f64, flags: u64) {
    let Some(mv) = it.st.map.clone() else { return };
    let (la_lo, la_hi, lo_lo, lo_hi) = if mv.proj == 2 {
        (-90.0, 90.0, -180.0, 180.0)
    } else {
        (mv.la0.min(mv.la1), mv.la0.max(mv.la1), mv.lo0.min(mv.lo1), mv.lo0.max(mv.lo1))
    };
    let (dlon, dlat) = if kind == 1 {
        match step as i64 { 1 => (20.0, 10.0), 2 => (2.0, 1.0), 3 => (2.0 / 24.0, 1.0 / 24.0), _ => (20.0, 10.0) }
    } else {
        let s = (step / 100.0).max(0.001);
        (s, s)
    };
    let saved = it.st.clone();
    it.st.fill = 0;
    it.st.width = 1.0;
    if flags & 2 != 0 { it.st.dash = vec![4.0, 3.0]; }
    if flags & 4 == 0 {
        let mut lon = (lo_lo / dlon).ceil() * dlon;
        while lon <= lo_hi + 1e-9 {
            let n = 24;
            let pts: Vec<Pt> = (0..=n).map(|k| it.project(&mv, la_lo + (la_hi - la_lo) * k as f64 / n as f64, lon)).collect();
            it.shape(it.poly(&pts, false), false, true, false, true);
            lon += dlon;
        }
        let mut lat = (la_lo / dlat).ceil() * dlat;
        while lat <= la_hi + 1e-9 {
            let n = 24;
            let pts: Vec<Pt> = (0..=n).map(|k| it.project(&mv, lat, lo_lo + (lo_hi - lo_lo) * k as f64 / n as f64)).collect();
            it.shape(it.poly(&pts, false), false, true, false, true);
            lat += dlat;
        }
    }
    it.st = saved;
    if kind == 1 && (flags & 1 != 0 || flags & 4 != 0) {
        let chars = match step as i64 { 1 => 2, 2 => 4, _ => 6 };
        let mut lon = (lo_lo / dlon).floor() * dlon;
        while lon <= lo_hi {
            let mut lat = (la_lo / dlat).floor() * dlat;
            while lat <= la_hi {
                let (cl, co) = (lat + dlat / 2.0, lon + dlon / 2.0);
                if (-90.0..90.0).contains(&cl) && (-180.0..180.0).contains(&co) {
                    let p = it.project(&mv, cl, co);
                    if inside(&mv, p, 4.0) {
                        let s = maidenhead(cl, co, chars);
                        let (_, tw) = hershey::place(0, &s, 0.0, 0.0, it.st.tsize.min(9.0).max(6.0), 0);
                        let p1 = it.project(&mv, cl, co - dlon / 2.0);
                        let p2 = it.project(&mv, cl, co + dlon / 2.0);
                        if (p2.0 - p1.0).abs() > tw + 3.0 {
                            let saved = it.st.tsize;
                            it.st.tsize = saved.min(9.0).max(6.0);
                            it.text_at(p.0, p.1 + it.st.tsize * 0.35, &s, Some(1), 1.0);
                            it.st.tsize = saved;
                        }
                    }
                }
                lat += dlat;
            }
            lon += dlon;
        }
    }
}

fn maidenhead(lat: f64, lon: f64, n: usize) -> String {
    let mut la = lat + 90.0;
    let mut lo = lon + 180.0;
    let mut s = String::new();
    s.push((b'A' + (lo / 20.0) as u8) as char);
    s.push((b'A' + (la / 10.0) as u8) as char);
    if n <= 2 { return s; }
    lo = lo % 20.0;
    la = la % 10.0;
    s.push((b'0' + (lo / 2.0) as u8) as char);
    s.push((b'0' + la as u8) as char);
    if n <= 4 { return s; }
    lo = (lo % 2.0) * 12.0;
    la = (la % 1.0) * 24.0;
    s.push((b'a' + lo as u8) as char);
    s.push((b'a' + la as u8) as char);
    s
}

fn h_scale(it: &mut Interp) {
    let Some(mv) = it.st.map.clone() else { return };
    let km = if mv.proj == 2 {
        mv.la1 * KM_PER_DEG / (mv.w.min(mv.h) / 2.0)
    } else {
        let lat_c = (mv.la0 + mv.la1) / 2.0;
        (mv.lo1 - mv.lo0).abs() * KM_PER_DEG * lat_c.to_radians().cos() / mv.w
    };
    let px = (40.0 / km).clamp(30.0, mv.w * 0.35);
    let x = mv.x + 16.0;
    let y = mv.y + mv.h - 18.0;
    let saved = it.st.clone();
    it.st.fill = 0;
    it.st.width = 2.0;
    it.shape(vec![Seg::M(Pt(x, y)), Seg::L(Pt(x + px, y)), Seg::M(Pt(x, y - 4.0)), Seg::L(Pt(x, y + 4.0)), Seg::M(Pt(x + px, y - 4.0)), Seg::L(Pt(x + px, y + 4.0))], false, true, false, true);
    it.st = saved;
    it.text_at(x, y - 4.0, &format!("{:.0} km", px * km), Some(0), 1.0);
}

fn h_north(it: &mut Interp, size: f64) {
    let Some(mv) = it.st.map.clone() else { return };
    let x = mv.x + mv.w - size - 10.0;
    let y = mv.y + 10.0;
    it.shape(vec![
        Seg::M(Pt(x + size / 2.0, y + size)),
        Seg::L(Pt(x + size / 2.0, y)),
        Seg::L(Pt(x + size / 2.0 - 5.0, y + 10.0)),
        Seg::M(Pt(x + size / 2.0, y)),
        Seg::L(Pt(x + size / 2.0 + 5.0, y + 10.0)),
    ], false, true, false, true);
    it.text_at(x + size / 2.0, y + size + it.st.tsize, "N", Some(1), 1.0);
}

fn h_legend(it: &mut Interp, a: &[Value]) {
    let Some(mv) = it.st.map.clone() else { return };
    let entries = a.get(2).and_then(|v| v.as_array()).cloned().unwrap_or_default();
    let mut y = mv.y + mv.h - 14.0 - entries.len() as f64 * 12.0;
    let x = mv.x + mv.w - 150.0;
    for e in &entries {
        let text = e.get(2).and_then(|v| v.as_str()).unwrap_or("");
        it.text_at(x, y, text, Some(0), 1.0);
        y += 12.0;
    }
}

pub(crate) fn gpx(it: &Interp) -> String {
    let mut s = String::from("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gpx version=\"1.1\" creator=\"SCRIBE viewer\">\n");
    let mut ids: Vec<u64> = it.wpt.keys().copied().collect();
    ids.sort();
    for id in ids {
        let w = &it.wpt[&id];
        let name = w.get(7).and_then(|v| v.as_str()).unwrap_or("");
        s.push_str(&format!("<wpt lat=\"{:.5}\" lon=\"{:.5}\"><name>{}</name></wpt>\n", ll(w, 2), ll(w, 3), xml(name)));
    }
    for (_id, tk) in &it.track {
        s.push_str("<trk><trkseg>\n");
        if let Some(segs) = tk.get(4).and_then(|v| v.as_array()) {
            for sg in segs {
                if let Some(sg) = sg.as_array() {
                    for p in sg {
                        s.push_str(&format!("<trkpt lat=\"{:.5}\" lon=\"{:.5}\"/>\n", ll(p, 0), ll(p, 1)));
                    }
                }
            }
        }
        s.push_str("</trkseg></trk>\n");
    }
    s.push_str("</gpx>\n");
    s
}

fn xml(s: &str) -> String {
    s.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;")
}

impl Interp {
    pub(crate) fn slots_color(&mut self, slot: u64, c: (u8, u8, u8, u8)) {
        self.slots.insert(slot, Slot::C(c.0, c.1, c.2, c.3));
    }
}
