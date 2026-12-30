//! Draw XOP 64 dimension items on the most recent 3D view. Geometry follows `scribe.dims`.
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::casts::{f64_usize};
use crate::dims::{self, Item, Off, Opts, Setup};
use crate::geom::{Pt, Seg};
use crate::hershey;
use crate::view::Interp;

pub(crate) fn draw(it: &mut Interp, items: &[Item]) {
    if it.st.hidden { return; }
    if it.st.dim_view.is_none() {
        it.note_once("DIMS_NO_CONTEXT: Dimension annotations require a preceding M3_DRAW in this object.");
        return;
    }
    let mut setup = Setup::new();
    for item in items {
        if !it.spend(1) { break; }
        match item {
            Item::Setup { model, disp, prec, tsize, mult, freq, nosuffix } => {
                setup = Setup { model: *model, disp: *disp, prec: *prec, tsize: *tsize,
                    mult: *mult, freq: *freq, nosuffix: *nosuffix };
            }
            Item::Stop(_) => {
                it.note_once("A dimension block has an item this receiver does not know; the rest of it is skipped. Upgrade recommended.");
                break;
            }
            Item::Param { title, x, y, right, rows } => param(it, &setup, title.as_deref(), *x, *y, *right, rows),
            Item::Lin { a, b, off, opts } => {
                let label = label(it, len3(sub(*b, *a)), setup, opts.as_ref(), "len", "");
                linear(it, &setup, p3(*a), p3(*b), off.as_ref(), &label);
            }
            Item::Chain { axis, base, oaxis, d, gaps, overall, opts } => {
                chain(it, &setup, *axis, *base, *oaxis, *d, gaps, *overall, opts.as_ref());
            }
            Item::Rad { diam, axis, c, r, ang, opts } => {
                radial(it, &setup, *diam, *axis, *c, *r, *ang, opts.as_ref());
            }
            Item::Ang { v, p1, p2, arc, opts } => {
                angular(it, &setup, *v, *p1, *p2, *arc, opts.as_ref());
            }
            Item::Note { anchor, dx, dy, text, flags } => {
                note(it, &setup, *anchor, *dx, *dy, text, *flags);
            }
            Item::Ext(_) => {}
        }
    }
}

const LABEL_NOTICE: &str = "A dimension label exceeds the render limit; label omitted.";

fn label(it: &mut Interp, measure: f64, setup: Setup, opts: Option<&Opts>, kind: &str, prefix: &str) -> String {
    match dims::value_text_admitted(measure, setup, opts, kind, prefix, |n| it.spend(n)) {
        Some(text) => text,
        None => {
            if !crate::fuel::denied() { it.note_once(LABEL_NOTICE); }
            String::new()
        }
    }
}

fn label_size_ok(it: &mut Interp, s: &str) -> bool {
    if s.len() > dims::MAX_DIM_LABEL_BYTES {
        it.note_once(LABEL_NOTICE);
        return false;
    }
    true
}

fn label_width(font: usize, text: &str, size: f64) -> f64 {
    crate::outline::label_width(font, text, size, false)
}

fn p3(p: (i64, i64, i64)) -> (f64, f64, f64) {
    (p.0 as f64, p.1 as f64, p.2 as f64)
}
fn sub(a: (i64, i64, i64), b: (i64, i64, i64)) -> (f64, f64, f64) {
    (i128::from(a.0).saturating_sub(i128::from(b.0)) as f64,
        i128::from(a.1).saturating_sub(i128::from(b.1)) as f64, i128::from(a.2).saturating_sub(i128::from(b.2)) as f64)
}
fn add(a: (f64, f64, f64), b: (f64, f64, f64)) -> (f64, f64, f64) {
    (a.0 + b.0, a.1 + b.1, a.2 + b.2)
}
fn mul(a: (f64, f64, f64), k: f64) -> (f64, f64, f64) {
    (a.0 * k, a.1 * k, a.2 * k)
}
fn len3(a: (f64, f64, f64)) -> f64 {
    (a.0 * a.0 + a.1 * a.1 + a.2 * a.2).sqrt()
}
fn unit3(a: (f64, f64, f64)) -> (f64, f64, f64) {
    let n = len3(a).max(1e-30);
    (a.0 / n, a.1 / n, a.2 / n)
}
const AXES: [(f64, f64, f64); 3] = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)];

fn screen(it: &Interp, p: (f64, f64, f64)) -> (f64, f64) {
    it.st.dim_view.expect("dimension draw requires an active model view").project(p)
}

fn stroke(it: &mut Interp, pts: &[(f64, f64)], width: f64) {
    if pts.len() < 2 {
        return;
    }
    let saved_w = it.st.width;
    let saved_f = it.st.fill;
    it.st.fill = 0;
    it.st.width = (width * 2.0).max(0.5);
    let mut segs = pts.first().map(|&(x, y)| Seg::M(Pt(x, y))).into_iter().collect::<Vec<_>>();
    for p in pts.iter().skip(1) {
        segs.push(Seg::L(Pt(p.0, p.1)));
    }
    it.shape(segs, false, true, false, true);
    it.st.width = saved_w;
    it.st.fill = saved_f;
}

fn fill_poly(it: &mut Interp, pts: &[(f64, f64)]) {
    if pts.len() < 3 {
        return;
    }
    let saved_f = it.st.fill;
    let saved_s = it.st.stroke;
    it.st.fill = it.st.stroke;
    it.st.stroke = 0;
    let mut segs = pts.first().map(|&(x, y)| Seg::M(Pt(x, y))).into_iter().collect::<Vec<_>>();
    for p in pts.iter().skip(1) {
        segs.push(Seg::L(Pt(p.0, p.1)));
    }
    segs.push(Seg::Z);
    it.shape(segs, true, false, false, false);
    it.st.fill = saved_f;
    it.st.stroke = saved_s;
}

fn arrow(it: &mut Interp, tip: (f64, f64), toward: (f64, f64), size: f64) {
    let (dx, dy) = (toward.0 - tip.0, toward.1 - tip.1);
    let n = (dx * dx + dy * dy).sqrt().max(1e-9);
    let (ux, uy) = (dx / n, dy / n);
    let (bx, by) = (tip.0 + ux * size, tip.1 + uy * size);
    let hw = size * 0.28;
    fill_poly(it, &[tip, (bx - uy * hw, by + ux * hw), (bx + uy * hw, by - ux * hw)]);
}

fn text(it: &mut Interp, s: &str, x: f64, y: f64, size: f64, align: u8) {
    if s.is_empty() || !label_size_ok(it, s) || !it.spend(s.len()) {
        return;
    }
    if it.text_face().is_some() {
        let saved = std::mem::replace(&mut it.st.tsize, size);
        it.text_at(x, y, s, Some(align | 4), 1.);
        it.st.tsize = saved;
        return;
    }
    let fid = crate::outline::hershey_fallback_id(it.st.font);
    // Compute work without constructing glyph or stroke vectors. Allocation
    // can proceed only after all of this label's geometry has been admitted.
    let work = s.chars().fold(0usize, |n, ch| {
        let geometry = if hershey::drafted(ch) { 16 } else { hershey::glyph_work(fid, ch) };
        n.saturating_add(geometry.saturating_mul(4).saturating_add(1))
    });
    if !it.spend(work) { return; }
    let saved = it.st.tsize;
    let saved_c = it.st.tcolor;
    it.st.tsize = size;
    // tcolor is already the text paint. text_at notices missing Hershey glyphs, so specials are drawn here.
    let width = label_width(fid, s, size);
    let y = y + size / 2.;
    let mut x = x - if align == 1 { width / 2.0 } else if align == 2 { width } else { 0.0 };
    for (special, run) in hershey::draft_runs(s) {
        if crate::fuel::denied() || it.over_budget() { break; }
        if special {
            for ch in run.chars() {
                mark(it, ch, x, y, size);
                x += size * 0.7;
            }
        } else {
            let (lines, w) = hershey::place(fid, run, x, y, size, 0);
            let saved_f = it.st.fill;
            let saved_s = it.st.stroke;
            let saved_w = it.st.width;
            it.st.fill = 0;
            it.st.stroke = it.st.tcolor;
            it.st.width = (size / 7.0).max(0.6);
            for ln in lines {
                if ln.len() >= 2 {
                    let segs: Vec<Seg> = ln.iter().enumerate().map(|(i, p)| if i == 0 { Seg::M(Pt(p.0, p.1)) } else { Seg::L(Pt(p.0, p.1)) }).collect();
                    it.shape(segs, false, true, false, true);
                }
            }
            it.st.fill = saved_f;
            it.st.stroke = saved_s;
            it.st.width = saved_w;
            x += w;
        }
    }
    it.st.tsize = saved;
    it.st.tcolor = saved_c;
}

fn mark(it: &mut Interp, ch: char, x: f64, y: f64, size: f64) {
    let saved_f = it.st.fill;
    let saved_s = it.st.stroke;
    let saved_w = it.st.width;
    it.st.fill = 0;
    it.st.stroke = it.st.tcolor;
    it.st.width = (size / 8.0).max(0.6);
    let r = size * 0.28;
    match ch {
        '°' => it.shape(crate::geom::ellipse_segs(x + r, y - size * 0.55, r * 0.7, r * 0.7), false, true, false, false),
        '±' => stroke(it, &[(x + size * 0.35, y - size * 0.7), (x + size * 0.35, y - size * 0.15), (x + size * 0.08, y - size * 0.42), (x + size * 0.62, y - size * 0.42)], it.st.width),
        '⌀' => {
            it.shape(crate::geom::ellipse_segs(x + size * 0.35, y - size * 0.35, r, r), false, true, false, false);
            stroke(it, &[(x + size * 0.1, y - size * 0.1), (x + size * 0.6, y - size * 0.6)], it.st.width);
        }
        'λ' => stroke(it, &[(x + size * 0.08, y - size * 0.7), (x + size * 0.55, y), (x + size * 0.35, y - size * 0.35), (x + size * 0.08, y)], it.st.width),
        'Ω' => it.shape(crate::geom::ellipse_segs(x + size * 0.35, y - size * 0.4, r, r), false, true, false, false),
        _ => {}
    }
    it.st.fill = saved_f;
    it.st.stroke = saved_s;
    it.st.width = saved_w;
}

fn linear(it: &mut Interp, setup: &Setup, a: (f64, f64, f64), b: (f64, f64, f64), off: Option<&Off>, label: &str) {
    let vec = match off {
        None => (0.0, 0.0, 0.0),
        Some(Off::Axis(ax, d)) => mul(axis_vec(*ax), *d as f64),
        Some(Off::Vec(x, y, z)) => (*x as f64, *y as f64, *z as f64),
    };
    let (a2, b2) = (add(a, vec), add(b, vec));
    let (a, b, a2s, b2s) = (screen(it, a), screen(it, b), screen(it, a2), screen(it, b2));
    let ts = setup.text_size();
    if vec != (0.0, 0.0, 0.0) {
        for (p0, p1) in [(a, a2s), (b, b2s)] {
            let (dx, dy) = (p1.0 - p0.0, p1.1 - p0.1);
            let n = (dx * dx + dy * dy).sqrt();
            if n > 1.0 {
                let (ux, uy) = (dx / n, dy / n);
                stroke(it, &[(p0.0 + ux * 1.5, p0.1 + uy * 1.5), (p1.0 + ux * 2.5, p1.1 + uy * 2.5)], 0.45);
            }
        }
    }
    let (dx, dy) = (b2s.0 - a2s.0, b2s.1 - a2s.1);
    let n = (dx * dx + dy * dy).sqrt();
    if n < 0.5 {
        return;
    }
    let (ux, uy) = (dx / n, dy / n);
    let l = ts * 0.75;
    if n >= 2.4 * l {
        stroke(it, &[a2s, b2s], 0.55);
        arrow(it, a2s, b2s, l);
        arrow(it, b2s, a2s, l);
    } else {
        stroke(it, &[(a2s.0 - ux * 2.5 * l, a2s.1 - uy * 2.5 * l), (b2s.0 + ux * 2.5 * l, b2s.1 + uy * 2.5 * l)], 0.55);
        arrow(it, a2s, (a2s.0 - ux, a2s.1 - uy), l);
        arrow(it, b2s, (b2s.0 + ux, b2s.1 + uy), l);
    }
    let mut ang = dy.atan2(dx);
    if ang > std::f64::consts::FRAC_PI_2 || ang <= -std::f64::consts::FRAC_PI_2 {
        ang += std::f64::consts::PI;
    }
    let (mx, my) = ((a2s.0 + b2s.0) / 2.0, (a2s.1 + b2s.1) / 2.0);
    let up = (ang.sin(), -ang.cos());
    let g = ts * 0.75 + 0.8;
    let saved = it.st.m;
    let (sin, cos) = ang.sin_cos();
    it.st.m = crate::geom::mul(saved, [cos, sin, -sin, cos, mx + up.0 * g, my + up.1 * g]);
    text(it, label, 0., 0., ts, 1);
    it.st.m = saved;
}

/// An axis code outside 0..=2 (damaged stream) reads as the x axis rather than panicking.
fn axis_vec(a: u8) -> (f64, f64, f64) {
    AXES.get(usize::from(a)).copied().unwrap_or((1., 0., 0.))
}

fn chain(it: &mut Interp, setup: &Setup, axis: u8, base: (i64, i64, i64), oaxis: u8, d: i64, gaps: &[i64], overall: bool, opts: Option<&Opts>) {
    if !it.spend(gaps.len().saturating_add(1)) { return; }
    let mut pts = vec![p3(base)];
    for g in gaps {
        let last = *pts.last().unwrap();
        pts.push(add(last, mul(axis_vec(axis), *g as f64)));
    }
    let off = Off::Axis(oaxis, d);
    for &[a, b] in pts.array_windows::<2>() {
        if !it.spend(1) { return; }
        let label = label(it, len3(sub_f(b, a)), *setup, opts, "len", "");
        linear(it, setup, a, b, Some(&off), &label);
    }
    if overall && pts.len() > 2 {
        let Some(offset) = d.checked_mul(2) else { return; };
        let off2 = Off::Axis(oaxis, offset);
        let (Some(&first), Some(&last)) = (pts.first(), pts.last()) else { return };
        let label = label(it, len3(sub_f(last, first)), *setup, opts, "len", "");
        linear(it, setup, first, last, Some(&off2), &label);
    }
}

fn sub_f(a: (f64, f64, f64), b: (f64, f64, f64)) -> (f64, f64, f64) {
    (a.0 - b.0, a.1 - b.1, a.2 - b.2)
}

fn radial(it: &mut Interp, setup: &Setup, diam: bool, axis: u8, c: (i64, i64, i64), r: u64, ang: u8, opts: Option<&Opts>) {
    let plane = match axis.checked_rem(3) {
        Some(1) => (2, 0),
        Some(2) => (0, 1),
        _ => (1, 2),
    };
    let th = ang as f64 / 256.0 * std::f64::consts::TAU;
    let dirv = add(mul(axis_vec(plane.0), th.cos()), mul(axis_vec(plane.1), th.sin()));
    let c = p3(c);
    let p1 = add(c, mul(dirv, r as f64));
    let p2 = add(c, mul(dirv, -(r as f64)));
    let (cs, p1s, p2s) = (screen(it, c), screen(it, p1), screen(it, p2));
    let ts = setup.text_size();
    let l = ts * 0.75;
    let label = label(it, if diam { 2.0 * r as f64 } else { r as f64 },
                      *setup, opts, "len", if diam { "⌀" } else { "R" });
    let (dx, dy) = (p1s.0 - cs.0, p1s.1 - cs.1);
    let mut n = (dx * dx + dy * dy).sqrt();
    let (mut dx, mut dy) = (dx, dy);
    if n < 1e-6 {
        dx = 0.7;
        dy = -0.7;
        n = 1.0;
    }
    let (ux, uy) = (dx / n, dy / n);
    let sr = n;
    let tail = if sr >= 2.6 * l {
        stroke(it, &[p2s, p1s], 0.55);
        arrow(it, p1s, cs, l);
        if diam {
            arrow(it, p2s, cs, l);
        }
        (p1s.0 + ux * ts * 0.9, p1s.1 + uy * ts * 0.9)
    } else {
        let tail = (p1s.0 + ux * ts * 2.2, p1s.1 + uy * ts * 2.2);
        stroke(it, &[tail, p1s], 0.55);
        arrow(it, p1s, tail, l);
        tail
    };
    let right = ux >= 0.0;
    let shelf = (tail.0 + if right { ts * 0.8 } else { -ts * 0.8 }, tail.1);
    stroke(it, &[tail, shelf], 0.55);
    text(it, &label, tail.0 + if right { ts * 0.9 } else { -ts * 0.9 }, tail.1, ts, if right { 0 } else { 2 });
}

fn angular(it: &mut Interp, setup: &Setup, v: (i64, i64, i64), p1: (i64, i64, i64), p2: (i64, i64, i64), arc: u64, opts: Option<&Opts>) {
    let v = p3(v);
    let a = sub_f(p3(p1), v);
    let b = sub_f(p3(p2), v);
    let (la, lb) = (len3(a), len3(b));
    if la < 1e-9 || lb < 1e-9 {
        return;
    }
    let ua = unit3(a);
    let cosang = (ua.0 * unit3(b).0 + ua.1 * unit3(b).1 + ua.2 * unit3(b).2).clamp(-1.0, 1.0);
    let theta = cosang.acos();
    let ub = unit3(b);
    let e = (ub.0 - ua.0 * cosang, ub.1 - ua.1 * cosang, ub.2 - ua.2 * cosang);
    if len3(e) < 1e-9 {
        return;
    }
    let ue = unit3(e);
    let radius = if arc == 0 { 0.6 * la.min(lb) } else { arc as f64 };
    let n = f64_usize((theta / (6.0_f64).to_radians()).max(8.0));
    let arcp: Vec<(f64, f64)> = (0..=n)
        .map(|i| {
            let t = theta * i as f64 / n as f64;
            screen(it, add(v, add(mul(ua, radius * t.cos()), mul(ue, radius * t.sin()))))
        })
        .collect();
    let vs = screen(it, v);
    for arm in [p3(p1), p3(p2)] {
        let tip = add(v, mul(unit3(sub_f(arm, v)), radius * 1.12));
        stroke(it, &[vs, screen(it, tip)], 0.45);
    }
    stroke(it, &arcp, 0.55);
    let l = setup.text_size() * 0.75;
    if let [first, second, ..] = arcp.as_slice() {
        arrow(it, *first, *second, l);
    }
    if let [.., penultimate, last] = arcp.as_slice() {
        arrow(it, *last, *penultimate, l);
    }
    let Some(&mid) = arcp.get(arcp.len() >> 1) else { return };
    let (dx, dy) = (mid.0 - vs.0, mid.1 - vs.1);
    let nrm = (dx * dx + dy * dy).sqrt().max(1e-9);
    let label = label(it, theta.to_degrees(), *setup, opts, "ang", "");
    let ts = setup.text_size();
    if !it.spend(label.len()) { return; }
    let offset = ts * 0.9 + label_width(it.st.font, &label, ts) * 0.5 * (dx / nrm).abs();
    text(it, &label, mid.0 + dx / nrm * offset, mid.1 + dy / nrm * ts * 0.9, ts, 1);
}

fn note(it: &mut Interp, setup: &Setup, anchor: (i64, i64, i64), dx: i64, dy: i64, text_s: &str, flags: u8) {
    let a = screen(it, p3(anchor));
    let t = (a.0 + dx as f64, a.1 + dy as f64);
    let ts = setup.text_size();
    let right = dx < 0;
    if flags & 2 == 0 {
        let shelf = (t.0 + if right { ts * 0.6 } else { -ts * 0.6 }, t.1);
        stroke(it, &[a, shelf, t], 0.5);
        if flags & 1 != 0 {
            arrow(it, a, shelf, ts * 0.75);
        }
    }
    text(it, text_s, t.0 + if right { -ts * 0.3 } else { ts * 0.3 }, t.1, ts, if right { 2 } else { 0 });
}

fn param(it: &mut Interp, setup: &Setup, title: Option<&str>, x: u64, y: u64, right: bool, rows: &[(crate::dims::ParamKey, crate::dims::ParamVal)]) {
    let ts = setup.text_size() * 0.9;
    let title = title.filter(|s| label_size_ok(it, s));
    if !it.spend(rows.len().saturating_add(title.map_or(0, str::len))) { return; }
    let mut valid_row = |(k, v): &&(dims::ParamKey, dims::ParamVal)| {
        let key = match k { dims::ParamKey::Custom(s) => s, dims::ParamKey::Id(_) => "" };
        let value = match v { dims::ParamVal::Text(s) => s, dims::ParamVal::Num(_) => "" };
        label_size_ok(it, key) && label_size_ok(it, value)
    };
    let rows: Vec<_> = rows.iter().filter(&mut valid_row).collect();
    let bytes = rows.iter().fold(0usize, |bytes, (k, v)| {
        let key = match k { dims::ParamKey::Custom(s) => s.len(), dims::ParamKey::Id(_) => 0 };
        let value = match v { dims::ParamVal::Text(s) => s.len(), dims::ParamVal::Num(_) => 0 };
        bytes.saturating_add(key).saturating_add(value)
    });
    if !it.spend(bytes) { return; }
    let rows: Vec<(String, String)> = rows.iter().map(|(k, v)| match k {
        crate::dims::ParamKey::Custom(s) => (s.clone(), match v { crate::dims::ParamVal::Text(t) => t.clone(), crate::dims::ParamVal::Num(n) => n.to_string() }),
        crate::dims::ParamKey::Id(id) => dims::param_text(*id, v),
    }).collect();
    let lw = rows.iter().map(|(a, _)| label_width(it.st.font, a, ts)).fold(0.0, f64::max);
    let vw = rows.iter().map(|(_, b)| label_width(it.st.font, b, ts)).fold(0.0, f64::max);
    let pad = ts * 0.5;
    let rh = ts * 1.6;
    let mut w = lw + vw + pad * 3.0;
    if let Some(title) = title {
        w = w.max(label_width(it.st.font, title, ts) + pad * 2.0);
    }
    let h = rh * (rows.len() as f64 + if title.is_some() { 1.0 } else { 0.0 }) + pad * 0.4;
    let x = x as f64;
    let mut y = y as f64;
    let x0 = if right { x - w } else { x };
    let saved_f = it.st.fill;
    it.st.fill = 0;
    stroke(it, &[(x0, y), (x0 + w, y), (x0 + w, y + h), (x0, y + h), (x0, y)], 0.6);
    y += pad * 0.2;
    if let Some(title) = title {
        text(it, title, x0 + w / 2.0, y + rh / 2.0, ts, 1);
        y += rh;
        stroke(it, &[(x0, y), (x0 + w, y)], 0.5);
    }
    for (a, b) in &rows {
        text(it, a, x0 + pad, y + rh / 2.0, ts, 0);
        text(it, b, x0 + w - pad, y + rh / 2.0, ts, 2);
        y += rh;
    }
    it.st.fill = saved_f;
}
