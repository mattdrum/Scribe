//! Local, flattened paint operations for the first four built-in families.
use super::geom::*;
use crate::casts::{f64_i32, f64_i64, f64_usize};
use serde_json::Value;
use std::borrow::Cow;
mod families;
mod sections;
mod wave;
pub use sections::stroke_sections;

pub(super) fn defaults(kind: u64) -> Option<&'static [(&'static str, f64)]> {
    include!(concat!(env!("OUT_DIR"), "/kind_defaults.rs"))
}
pub fn supported(kind: u64) -> bool {
    matches!(kind, 0..=11 | 17..=19 | 39..=89)
}
pub(crate) fn is_wave(kind: u64) -> bool {
    matches!(kind,7..=9|40|46..=48|50..=58|79..=89|93|103)
}

#[derive(Default, Clone)]
pub struct Piece {
    pub points: Vec<Pt>,
    pub start: f64,
    pub end: f64,
    pub width: f64,
    pub index: i64,
    pub gap: bool,
    pub filled: bool,
    pub closed: bool,
    pub continues: bool,
    pub ring: bool,
    pub opacity: f64,
    pub material: Option<super::kinds_b::Material>,
    pub start_tangent: Option<Pt>,
    pub end_tangent: Option<Pt>,
}

#[derive(Clone, Copy)]
pub(super) struct Ink {
    pub(super) width: Option<f64>,
    pub(super) material: Option<super::kinds_b::Material>,
    pub(super) weight: f64,
    pub(super) index: i64,
    pub(super) gap: bool,
    pub(super) filled: bool,
    pub(super) closed: bool,
    pub(super) continues: bool,
    pub(super) ring: bool,
    pub(super) opacity: f64,
}
pub(super) const INK: Ink = Ink {
    width: None,
    material: None,
    weight: 1.,
    index: 0,
    gap: false,
    filled: false,
    closed: false,
    continues: false,
    ring: false,
    opacity: 1.,
};

#[derive(Clone, Copy)]
pub struct Options {
    pub width: f64,
    pub zoom: f64,
    pub seconds: f64,
    pub track: Option<f64>,
    pub dashoff: f64,
}
impl Default for Options {
    fn default() -> Self {
        Self {
            width: 1.,
            zoom: 1.,
            seconds: 0.,
            track: None,
            dashoff: 0.,
        }
    }
}
pub(crate) fn pairs(fields: &Value, key: &str) -> Vec<(u8, f64)> {
    fields[key]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|p| Some((u8::try_from(p[0].as_u64()?).ok()?, p[1].as_f64()?)))
        .collect()
}
pub(crate) fn section(sp: &Spine, a: f64, b: f64) -> Cow<'_, Spine> {
    if a <= 0. && b >= sp.length() {
        return Cow::Borrowed(sp);
    }
    let (i, t) = sp.locate(a);
    let (j, u) = if b < sp.length() {
        sp.locate(b)
    } else {
        (sp.cubics().len().saturating_sub(1), 1.)
    };
    let mut cs = sp.cubics().get(i..=j).unwrap_or_default().to_vec();
    if u < 1. {
        if let Some(c) = cs.last_mut() {
            *c = split(*c, u).0;
        }
    }
    if t != 0. {
        if let Some(c) = cs.first_mut() {
            *c = split(*c, if i == j { t / u } else { t }).1;
        }
    }
    Cow::Owned(Spine::new(cs, false, sp.at(a).0))
}
pub(super) struct Drawing<'a> {
    pub(super) kind: u64,
    pub(super) sp: Spine,
    pub(super) fields: &'a Value,
    pub(super) opts: Options,
    params: Vec<(&'static str, f64)>,
    pub(super) ps: f64,
    pub(super) pp: f64,
    pub(super) gap: f64,
    pub(super) phase: f64,
    pub(super) nofit: bool,
    pub(super) mv: f64,
    pub(super) breaks: Vec<f64>,
    profile: Vec<(u8, f64)>,
    pub(super) pieces: Vec<Piece>,
    count: usize,
    pub(super) budget: &'a mut PictureBudget,
}
impl Drawing<'_> {
    pub(super) fn param(&self, key: &str) -> f64 {
        self.params
            .iter()
            .find(|(k, _)| *k == key)
            .map_or(0., |p| p.1)
    }
    pub(super) fn emit(&mut self, points: Vec<Pt>, a: f64, b: f64, ink: Ink) -> StyleResult<()> {
        if points.len() < 2 {
            return Ok(());
        }
        self.count = self.count.saturating_add(points.len());
        if !crate::fuel::charge(points.len().saturating_add(1)) {
            return Err(StyleLimit(crate::fuel::EXHAUSTED.into()));
        }
        self.pieces.push(Piece {
            points,
            start: a,
            end: b,
            width: ink.width.unwrap_or(self.opts.width * ink.weight),
            material: ink
                .material
                .or_else(|| super::kinds_b::legacy_material(self.kind)),
            start_tangent: None,
            end_tangent: None,
            index: ink.index,
            closed: ink.closed,
            filled: ink.filled,
            gap: ink.gap,
            continues: ink.continues,
            ring: ink.ring,
            opacity: ink.opacity,
        });
        Ok(())
    }
    fn interiors(&self, a: f64, b: f64) -> &[f64] {
        self.breaks
            .get(self.breaks.partition_point(|&s| s <= a)..self.breaks.partition_point(|&s| s < b))
            .unwrap_or_default()
    }
    pub(super) fn rail(&mut self, d: f64, a: f64, b: f64, ink: Ink) -> StyleResult<Option<Rail>> {
        if a >= b {
            return Ok(None);
        }
        let sub = section(&self.sp, a, b);
        let ring = sub.closed();
        let rail = if d != 0. {
            Some(offset_curve(
                &sub,
                Offset::Constant(d),
                self.opts.zoom,
                &[],
            )?)
        } else {
            None
        };
        let cuts = self.interiors(a, b);
        if cuts.is_empty() {
            let points = if let Some(r) = &rail {
                r.points.clone()
            } else {
                flatten(sub.cubics(), self.opts.zoom, MAX_SAMPLES)?
            };
            self.emit(
                points,
                a,
                b,
                Ink {
                    closed: ring,
                    ..ink
                },
            )?;
        } else {
            let mut lo = a;
            // Own the split positions while emitting into this drawing.
            let boundaries = cuts.to_vec();
            for hi in boundaries.into_iter().chain([b]) {
                let points = if let Some(r) = &rail {
                    r.section(lo - a, hi - a)
                } else {
                    flatten(section(&self.sp, lo, hi).cubics(), self.opts.zoom, MAX_SAMPLES)?
                };
                self.emit(
                    points,
                    lo,
                    hi,
                    Ink {
                        continues: lo > a,
                        ring,
                        ..ink
                    },
                )?;
                lo = hi;
            }
        }
        Ok(rail)
    }
    pub(super) fn units(&mut self, size: f64) -> StyleResult<Vec<(i64, f64)>> {
        placements(
            &self.sp,
            self.pp,
            PlacementOptions {
                phase: self.phase,
                mv: self.mv,
                size,
                nofit: self.nofit,
                snap: true,
                centered: None,
            },
            Some(self.budget),
        )
    }
    pub(super) fn glyph(
        &mut self,
        s: f64,
        shape: &[(f64, f64)],
        size: f64,
        ink: Ink,
    ) -> StyleResult<()> {
        let (Pt(x, y), Pt(tx, ty)) = self.sp.at(s);
        self.emit(
            shape
                .iter()
                .map(|&(a, b)| Pt(x + size * (tx * a - ty * b), y + size * (ty * a + tx * b)))
                .collect(),
            s,
            s,
            Ink {
                closed: ink.filled,
                ..ink
            },
        )
    }
    fn dot(&mut self, s: f64, diameter: f64, index: i64) -> StyleResult<()> {
        if diameter > 0. {
            let Pt(x, y) = self.sp.point(s, 0.);
            let c = circle(x, y, diameter / 2., self.opts.zoom)?;
            self.emit(
                flatten(c.cubics(), self.opts.zoom, MAX_SAMPLES)?,
                s,
                s,
                Ink {
                    index,
                    filled: true,
                    closed: true,
                    ..INK
                },
            )?;
        }
        Ok(())
    }
}

pub fn geometry(
    kind: u64,
    sp: Spine,
    fields: &Value,
    opts: Options,
    budget: &mut PictureBudget,
) -> StyleResult<Vec<Piece>> {
    travelled_geometry(kind, travel(sp, fields), fields, opts, budget)
}

pub(crate) fn travel(sp: Spine, fields: &Value) -> Spine {
    let closed = &fields["closed"];
    let flags = closed[0].as_u64().unwrap_or(0);
    sp.travel(flags & 1 != 0, closed[1].as_f64().unwrap_or(0.))
}

pub(crate) fn travelled_geometry(
    kind: u64,
    sp: Spine,
    fields: &Value,
    opts: Options,
    budget: &mut PictureBudget,
) -> StyleResult<Vec<Piece>> {
    let len = sp.length();
    if len == 0. {
        return Ok(vec![]);
    }
    if !supported(kind) && !super::kinds_b::supported(kind) {
        return Err(StyleLimit("Unsupported line style.".into()));
    }
    let closed = &fields["closed"];
    let wire = &fields["params"];
    let legacy_geometry = &fields["geometry"];
    let flags = closed[0].as_u64().unwrap_or(0);
    let mut params = defaults(kind)
        .ok_or_else(|| StyleLimit("Unsupported line style.".into()))?
        .to_vec();
    for (key, val) in &mut params {
        let legacy = match *key {
            "GAP" => legacy_geometry[0].as_f64(),
            "PP" => legacy_geometry[1].as_f64(),
            _ => None,
        };
        if let Some(n) = wire[*key].as_f64().or(legacy) {
            *val = if matches!(*key, "PS" | "PP" | "GAP" | "WD" | "DS") {
                n / 2.
            } else {
                n
            };
        }
    }
    let p = |key: &str| params.iter().find(|(k, _)| *k == key).map_or(0., |p| p.1);
    let (ps, mut pp, gap) = (p("PS"), p("PP"), p("GAP"));
    let phase = wire["PH"].as_f64().unwrap_or(0.) / 256.;
    let cycles = wire["CY"].as_f64().unwrap_or(0.);
    let mut nofit = flags & 2 != 0;
    if (is_wave(kind) || matches!(kind, 110 | 112 | 113)) && cycles != 0. {
        pp = len / cycles;
    }
    if kind == 57 && pp != 0. && (cycles != 0. || sp.closed() && !nofit) {
        let ratio = p("RT").max(1.) / 16.;
        let effective = if ratio == 1. {
            len
        } else {
            len * (ratio - 1.).ln_1p() / (ratio - 1.)
        };
        pp = effective
            / if cycles != 0. {
                cycles
            } else {
                (effective / pp + 0.5).floor().max(1.)
            };
        nofit = true;
    }
    let mv = motion(
        f64_i32(fields["motion"].as_f64().unwrap_or(0.)),
        frame_time(opts.seconds),
        opts.seconds != 0.,
        fitted_period(len, pp, sp.closed(), nofit),
        is_wave(kind) || matches!(kind, 110 | 112 | 113),
        u32::try_from(fields["ac"].as_u64().unwrap_or(0)).unwrap_or_default(),
        opts.track,
    )?
    .mv;
    let profile = pairs(fields, "profile");
    let mut breaks = Vec::new();
    for key in ["pathgrad", "profile"] {
        let mut stops = pairs(fields, key);
        stops.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.total_cmp(&b.1)));
        for &[(a, v), (b, w)] in stops.array_windows() {
            let (a, b) = (f64::from(a), f64::from(b));
            let n = f64_usize(
                (if key == "profile" {
                    (w - v).abs() * 4.
                } else {
                    (b - a) / 4.
                })
                .ceil(),
            )
            .max(1);
            if n > MAX_SAMPLES {
                return Err(StyleLimit(
                    "Line style width profile exceeds the sample budget.".into(),
                ));
            }
            breaks.extend(
                (0..=n)
                    .map(|i| (a + (b - a) * i as f64 / n as f64) * len / 255.)
                    .filter(|&s| s > 0. && s < len),
            );
        }
    }
    breaks.sort_by(f64::total_cmp);
    breaks.dedup();
    let before = budget.units;
    let mut staged = budget.clone();
    let mut d = Drawing {
        kind,
        sp,
        fields,
        opts,
        params,
        ps,
        pp,
        gap,
        phase,
        nofit,
        mv,
        breaks,
        profile,
        pieces: vec![],
        count: 0,
        budget: &mut staged,
    };
    if super::kinds_b::supported(kind) {
        d.build_b()?;
    } else {
        d.build()?;
    }
    let extra = d
        .pieces
        .len()
        .saturating_sub(d.budget.units.saturating_sub(before));
    d.budget.shapes = d.budget.shapes.saturating_add(extra);
    if d.budget.shapes > 100000 {
        return Err(StyleLimit(
            "Line style shapes per picture exceeds 100000.".into(),
        ));
    }
    if opts.seconds != 0. && (opts.track.is_some() || fields["motion"].as_i64().unwrap_or(0) != 0) {
        d.budget.add_animation(0, d.count)?;
    }
    let pieces = d.pieces;
    *budget = staged;
    Ok(pieces)
}
