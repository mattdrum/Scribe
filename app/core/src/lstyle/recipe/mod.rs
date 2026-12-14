//! Library 17, recipe DSL v1. Expand in local spine coordinates, stage in document coordinates.
use super::{
    geom as g,
    kinds_a::{section, Options},
};
use crate::{
    casts::{f64_i64, f64_u8, f64_usize},
    geom::{self, Mat, Pt, Seg},
    view::{LinePalette, Paint},
};
use g::{Cubic, PictureBudget, Rgba, Spine};
use serde_json::Value;
use std::collections::HashMap;
mod carriers;
mod expr;
mod layers;
mod library;
mod materials;
mod rope;
mod validate;
use expr::*;
use library::{bindings, Node};
pub use library::{catalogue, Library, HASH};
use materials::*;

#[derive(Debug)]
enum Error {
    Invalid,
    Limit(g::StyleLimit),
}
use Error::Invalid;
type Result<T> = std::result::Result<T, Error>;
impl From<g::StyleLimit> for Error {
    fn from(e: g::StyleLimit) -> Self {
        Self::Limit(e)
    }
}
fn limit(name: &str, count: usize, max: usize) -> Result<()> {
    Ok(g::limit(name, count, max)?)
}

pub(crate) struct Path {
    pub segs: Vec<Seg>,
    pub fill: Option<Paint>,
    pub stroke: Option<Paint>,
    pub width: f64,
    pub cap: u8,
}
#[derive(Clone)]
struct Ink {
    fill: Option<Paint>,
    stroke: Option<Paint>,
    width: f64,
    cap: u8,
}
struct Drawing<'a> {
    matrix: Mat,
    zoom: f64,
    line: Rgba,
    mono: bool,
    animated: bool,
    budget: &'a mut PictureBudget,
    paths: Vec<Path>,
    units: usize,
}
impl Drawing<'_> {
    fn add_units(&mut self, count: usize) -> Result<()> {
        self.units = self.units.saturating_add(count);
        limit("units per path", self.units, g::MAX_UNITS)?;
        Ok(self.budget.add_units(count, 0)?)
    }
    fn shade(&self, mut c: Rgba, alpha: f64) -> Rgba {
        c[3] = f64_u8(
            (f64::from(c[3]) * alpha.clamp(0., 1.) * f64::from(self.line[3]) / 255.)
                .round_ties_even(),
        );
        if self.mono {
            super::kinds_b::mono_paint(c, self.line)
        } else {
            c
        }
    }
    fn solid(&self, c: Rgba, alpha: f64) -> Paint {
        let [r, g, b, a] = self.shade(c, alpha);
        Paint::Solid(r, g, b, a)
    }
    fn path(&mut self, segs: Vec<Seg>, ink: &Ink, m: Mat) -> Result<()> {
        let scale = geom::mscale(m);
        if segs.is_empty() || scale == 0. {
            return Ok(());
        }
        let n = segs.iter().fold(0usize, |n, s| {
            n.saturating_add(match s {
                Seg::Z => 0,
                Seg::C(..) => 3,
                Seg::Q(..) => 2,
                _ => 1,
            })
        });
        if !crate::fuel::charge(n.saturating_add(1)) {
            return Err(Error::Limit(g::StyleLimit(crate::fuel::EXHAUSTED.into())));
        }
        if self.animated {
            self.budget.add_animation(0, n)?;
        }
        limit(
            "shapes per picture",
            self.budget
                .shapes
                .saturating_add(self.paths.len())
                .saturating_add(1)
                .saturating_sub(self.units),
            100000,
        )?;
        self.paths.push(Path {
            segs: geom::tf_segs(m, &segs),
            fill: ink.fill.clone(),
            stroke: ink.stroke.clone(),
            width: ink.width * scale,
            cap: ink.cap,
        });
        Ok(())
    }
    fn stroke(&mut self, segs: Vec<Seg>, c: Rgba, width: f64, cap: u8, alpha: f64) -> Result<()> {
        self.path(
            segs,
            &Ink {
                fill: None,
                stroke: Some(self.solid(c, alpha)),
                width,
                cap,
            },
            self.matrix,
        )
    }
    fn fill(&mut self, segs: Vec<Seg>, fill: Paint) -> Result<()> {
        self.path(
            segs,
            &Ink {
                fill: Some(fill),
                stroke: None,
                width: 1.,
                cap: 5,
            },
            self.matrix,
        )
    }
}
fn chain(cs: &[Cubic]) -> Vec<Seg> {
    let mut p = vec![];
    if let Some(c) = cs.first() {
        p.push(Seg::M(c[0]));
    }
    p.extend(cs.iter().map(|&[_, a, b, c]| Seg::C(a, b, c)));
    p
}
fn poly(pts: Vec<Pt>, closed: bool) -> Vec<Seg> {
    let mut points = pts.into_iter();
    let Some(p) = points.next() else {
        return vec![];
    };
    let mut segs = vec![Seg::M(p)];
    segs.extend(points.map(Seg::L));
    if closed {
        segs.push(Seg::Z);
    }
    segs
}
fn ellipse(c: Pt, rx: f64, ry: f64, zoom: f64) -> Result<Vec<Seg>> {
    if rx <= 0. || ry <= 0. {
        return Ok(vec![]);
    }
    let mut segs = chain(&g::arc(c, Pt(rx, ry), 0., 1., zoom)?);
    segs.push(Seg::Z);
    Ok(segs)
}
fn rail(sp: &Spine, d: f64, a: f64, b: f64, zoom: f64) -> Result<Vec<Pt>> {
    if b <= a {
        return Ok(vec![]);
    }
    Ok(g::offset_curve(&section(sp, a, b), g::Offset::Constant(d), zoom, &[])?.points)
}
fn frame(sp: &Spine, s: f64, offset: f64, fixed: bool) -> Mat {
    let (Pt(x, y), Pt(tx, ty)) = sp.at(s);
    let (x, y) = (x - ty * offset, y + tx * offset);
    if fixed {
        [1., 0., 0., 1., x, y]
    } else {
        [tx, ty, -ty, tx, x, y]
    }
}
struct Placement<'a> {
    sp: &'a Spine,
    rec: &'a Node,
    seed: u32,
    kind: u32,
    phase: f64,
    mv: f64,
    nofit: bool,
    lo: f64,
    hi: f64,
    palette: Option<&'a LinePalette>,
}
impl<'a> Placement<'a> {
    fn pos(&self, every: f64, phase: f64) -> Result<Vec<(i64, f64)>> {
        Ok(g::placements(
            self.sp,
            every,
            g::PlacementOptions {
                phase,
                mv: self.mv,
                centered: Some(true),
                nofit: self.nofit,
                ..Default::default()
            },
            None,
        )?)
    }
    fn period(&self, every: f64) -> f64 {
        g::fitted_period(self.sp.length(), every, self.sp.closed(), self.nofit)
    }
    fn unit_env(&self, env: &Env<'a>, k: i64, index: i64, row: i64) -> Result<Env<'a>> {
        let mut rng = g::unit_stream(self.seed, self.kind, index);
        let mut local = env.clone();
        local.insert("k", Val::Integer(i128::from(k)));
        local.insert("row", Val::Integer(i128::from(row)));
        for name in ["r1", "r2", "r3", "r4"] {
            let n = f64::from(rng.next().ok_or(Invalid)?) / 4294967296.;
            local.insert(name, Val::Num(n));
            if name == "r1" {
                local.insert("j", Val::Num(n * 2. - 1.));
            }
        }
        for (role, spec) in self.rec.members("cycles")? {
            let name = spec.text().or_else(|_| spec.word("lib"))?;
            let index = spec
                .get("index")
                .map_or(Ok(Val::Integer(i128::from(k))), |n| n.eval(&local))?;
            let values = cycle(name)?;
            let i = index
                .modulo(Val::Integer(
                    i128::try_from(values.len()).map_err(|_| Invalid)?,
                ))?
                .int()?;
            let c = values
                .get(usize::try_from(i).map_err(|_| Invalid)?)
                .ok_or(Invalid)?;
            let ramp = if c.starts_with('#') {
                derived(hex(c)?)
            } else {
                material(c)?
            };
            let ramp = if self.palette.is_some_and(|p| !p.is_empty()) {
                slots(&format!("{name}.{i}"), ramp, self.palette)
            } else {
                ramp
            };
            local.insert(role, Val::Ramp(ramp));
        }
        Ok(local)
    }
    fn rigid(
        &self,
        draw: &mut Drawing,
        u: &'a Node,
        env: &Env<'a>,
        every: f64,
        row: i64,
    ) -> Result<()> {
        let period = self.period(every);
        let local = |k, s, visible| -> Result<Env<'a>> {
            let mut e = self.unit_env(env, k, k, row)?;
            e.extend([
                ("s", Val::Num(s)),
                ("period", Val::Num(period)),
                ("next_visible", Val::Integer(i128::from(visible))),
            ]);
            bindings(u, "let", &mut e)?;
            Ok(e)
        };
        let place = |draw: &mut Drawing, s, e: &Env<'a>| {
            let anchor = s + u.default("shift", e, 0.)?;
            let m = geom::mul(
                draw.matrix,
                frame(
                    self.sp,
                    anchor,
                    u.default("offset", e, 0.)?,
                    u.word("rot").ok() == Some("fixed"),
                ),
            );
            layers::layers(
                draw,
                &mut u.key("layers")?.arr()?.iter(),
                e,
                m,
                self,
                Some(s),
                None,
            )
        };
        let mut base = env.clone();
        base.insert("row", Val::Integer(i128::from(row)));
        if let Some(at) = u.get("at") {
            draw.add_units(1)?;
            let s = at.n(&base)?;
            if (self.lo..=self.hi).contains(&s) {
                place(draw, s, &local(0, s, false)?)?;
            }
        } else if let Some(step) = u.get("advance") {
            let mut s = u.default("from", &base, 0.)?;
            let end = u.default("until", &base, self.sp.length())?;
            let mut k = 0i64;
            while s < end {
                draw.add_units(1)?;
                let e = local(k, s, false)?;
                let advance = step.n(&e)?;
                if advance <= 0. {
                    return Err(Invalid);
                }
                if s <= self.hi && s + advance >= self.lo {
                    place(draw, s, &e)?;
                }
                s += advance;
                k = k.saturating_add(1);
            }
        } else {
            let pos = self.pos(every, self.phase + u.default("phase", &base, 0.)?)?;
            draw.add_units(pos.len())?;
            let visible = |s: &f64| (self.lo..=self.hi).contains(s);
            let wrap =
                self.sp.closed() && !self.nofit && self.lo == 0. && self.hi == self.sp.length();
            let mut it = pos.into_iter().filter(|(_, s)| visible(s)).peekable();
            while let Some((k, s)) = it.next() {
                place(
                    draw,
                    s,
                    &local(
                        k,
                        s,
                        wrap || it.peek().is_some_and(|&(i, _)| Some(i) == k.checked_add(1)),
                    )?,
                )?;
            }
        }
        Ok(())
    }
    fn units(&self, draw: &mut Drawing, u: &'a Node, e: &Env<'a>) -> Result<()> {
        let every = u.default("every", e, e.get("S").ok_or(Invalid)?.num()?)?;
        let rows = u.get("rows").map_or(Ok(1), |v| v.eval(e)?.int())?;
        if !(1..=1000).contains(&rows) {
            return Err(Invalid);
        }
        if u.word("space").ok() != Some("warp") {
            for row in 0..rows {
                self.rigid(draw, u, e, every, row)?;
            }
            return Ok(());
        }
        let d0 = u.val("d0", e)?;
        let gap = u.val("gap", e)?;
        let height = (u.val("d1", e)? - d0) / rows as f64;
        let p = self.period(every);
        for row in 0..rows {
            let top = d0 + row as f64 * height + gap / 2.;
            let stagger = if row % 2 == 1 {
                u.val("stagger", e)?
            } else {
                0.
            };
            for (k, origin, _, _) in
                g::cycle_spans(self.sp.length(), p, -self.phase - stagger, self.mv)?
            {
                let a = self.lo.max(origin + gap / 2.);
                let b = self.hi.min(origin + p - gap / 2.);
                if b - a < 0.6 || height <= gap {
                    continue;
                }
                draw.add_units(1)?;
                let index = k.wrapping_mul(rows).wrapping_add(row);
                let mut local = self.unit_env(e, k, index, 0)?;
                bindings(u, "let", &mut local)?;
                let mut rng = g::unit_stream(self.seed, self.kind, index).skip(1);
                let mut cell = layers::Cell {
                    a,
                    b,
                    d0: top,
                    d1: top + height - gap,
                    rng: &mut rng,
                };
                layers::layers(
                    draw,
                    &mut u.key("layers")?.arr()?.iter(),
                    &local,
                    draw.matrix,
                    self,
                    None,
                    Some(&mut cell),
                )?;
            }
        }
        Ok(())
    }
}

fn unavailable(kind: u64) -> g::StyleLimit {
    g::StyleLimit(format!("Library mismatch: line-art v1 required, v1 installed. Upgrade recommended. Recipe {kind} unavailable. Using plain stroke."))
}
pub(crate) struct Recipe<'a> {
    entry: &'a Node,
    kind: u64,
    mono_default: bool,
    cycles: bool,
}
impl Library {
    pub(crate) fn select(
        &self,
        kind: u64,
        (mono_default, cycles): (bool, bool),
    ) -> g::StyleResult<Recipe<'_>> {
        Ok(Recipe {
            entry: self.entries.get(&kind).ok_or_else(|| unavailable(kind))?,
            kind,
            mono_default,
            cycles,
        })
    }
}
impl Recipe<'_> {
    #[allow(clippy::too_many_arguments)]
    pub(crate) fn expand(
        &self,
        spine: Spine,
        fields: &Value,
        opt: Options,
        matrix: Mat,
        line: Rgba,
        authored: bool,
        palette: &LinePalette,
        budget: &mut PictureBudget,
        insets: [f64; 2],
    ) -> g::StyleResult<Vec<Path>> {
        let run = || -> Result<Vec<Path>> {
            let rec = self.entry;
            let params = &fields["params"];
            let ctl = rec.key("controls")?;
            let mono = self.mono_default ^ params["CM"].as_bool().unwrap_or(false);
            let palette = (!mono).then_some(palette);
            let mut env = Env::new();
            for (key, name) in [("PS", "P"), ("PP", "S"), ("GAP", "GAP")] {
                let value = params[key].as_f64().or_else(|| {
                    if key == "PP" {
                        fields["geometry"].get(1).and_then(Value::as_f64)
                    } else {
                        None
                    }
                });
                let value = match value {
                    Some(v) => v / 2.,
                    None => ctl.default(key, &env, 1.)?,
                };
                env.insert(name, Val::Num(value));
            }
            let seed = match params["SD"].as_u64() {
                Some(n) => Val::Integer(i128::from(n)),
                None => ctl.get("SD").map_or(Ok(Val::Integer(0)), Node::number)?,
            };
            let kind = u32::try_from(self.kind).map_err(|_| Invalid)?;
            env.extend([
                ("W", Val::Num(opt.width)),
                ("SD", seed),
                ("KIND", Val::Integer(i128::from(kind))),
            ]);
            for (name, spec) in rec.members("ramps")? {
                let lib = spec.text().or_else(|_| spec.word("lib"))?;
                let mut ramp = material(lib)?;
                if spec.flag("accent") {
                    if authored && !mono {
                        let [r, g, b, _] = line;
                        env.insert(name, Val::Ramp(derived([r, g, b, 255])));
                        continue;
                    }
                    ramp = derived(slots(lib, ramp, palette)[2]);
                }
                env.insert(name, Val::Ramp(slots(lib, ramp, palette)));
            }
            let flags = fields["closed"].get(0).and_then(Value::as_u64).unwrap_or(0);
            let sp = spine.travel(
                flags & 1 != 0,
                fields["closed"]
                    .get(1)
                    .and_then(Value::as_f64)
                    .unwrap_or(0.),
            );
            let [lo, inset] = insets;
            let hi = sp.length() - inset;
            if hi <= lo {
                return Ok(vec![]);
            }
            let nofit = flags & 2 != 0;
            let period = g::fitted_period(
                sp.length(),
                env.get("S").ok_or(Invalid)?.num()?,
                sp.closed(),
                nofit,
            );
            let phase = params["PH"].as_f64().unwrap_or(0.) / 256.;
            let speed = crate::casts::f64_i32(fields["motion"].as_f64().unwrap_or(0.));
            let mv = g::motion_with_ac(
                speed,
                g::frame_time(opt.seconds),
                opt.seconds != 0.,
                period,
                self.cycles,
                fields["ac"].as_u64().unwrap_or(0),
                opt.track,
            )?
            .mv;
            let centre = if period != 0. && !sp.closed() {
                (sp.length() - ((sp.length() / period).floor().max(1.) - 1.) * period) / 2.
            } else {
                period / 2.
            };
            for (k, v) in [
                ("L", sp.length()),
                ("mv", mv),
                ("phase", phase),
                ("period", period),
                ("origin", centre + phase * period + mv),
            ] {
                env.insert(k, Val::Num(v));
            }
            bindings(rec, "let", &mut env)?;
            let placement = Placement {
                sp: &sp,
                rec,
                seed: seed.word()?,
                kind,
                phase,
                mv,
                nofit,
                lo,
                hi,
                palette,
            };
            let mut draw = Drawing {
                matrix,
                zoom: opt.zoom,
                line,
                mono,
                animated: opt.seconds != 0. && (speed != 0 || opt.track.is_some()),
                budget,
                paths: vec![],
                units: 0,
            };
            for cr in rec.items("carrier")? {
                placement.carrier(&mut draw, cr, &env)?;
            }
            for u in rec.items("units")? {
                placement.units(&mut draw, u, &env)?;
            }
            for cr in rec.items("carrier_top")? {
                placement.carrier(&mut draw, cr, &env)?;
            }
            draw.budget.shapes = draw
                .budget
                .shapes
                .saturating_add(draw.paths.len().saturating_sub(draw.units));
            Ok(draw.paths)
        };
        run().map_err(|e| match e {
            Error::Limit(e) => e,
            Invalid => unavailable(self.kind),
        })
    }
}
