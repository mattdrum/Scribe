//! Interpreter: SCRIBE ops to an SVG display list. Geometry follows `scribe/render.py`.

use crate::decode::{self, Policy};
use crate::geom::*;
use crate::hershey;
use crate::r3d::Scene;
use serde_json::{json, Value};
use std::collections::HashMap;

const PAL: [[u8; 3]; 16] = [
    [0, 0, 0], [255, 255, 255], [128, 128, 128], [192, 192, 192], [255, 0, 0], [128, 0, 0],
    [255, 255, 0], [128, 128, 0], [0, 255, 0], [0, 128, 0], [0, 255, 255], [0, 128, 128],
    [0, 0, 255], [0, 0, 128], [255, 0, 255], [128, 0, 128],
];

fn nf(v: &Value) -> f64 {
    v.as_f64().unwrap_or(0.0)
}
fn ni(v: &Value) -> i64 {
    v.as_i64().unwrap_or(nf(v) as i64)
}
fn nu(v: &Value) -> u64 {
    v.as_u64().unwrap_or(ni(v) as u64)
}
fn npt(v: &Value) -> Pt {
    Pt(nf(&v[0]), nf(&v[1]))
}
fn pts_of(v: &Value) -> Vec<Pt> {
    v.as_array().map(|a| a.iter().map(npt).collect()).unwrap_or_default()
}

#[derive(Clone)]
pub(crate) enum Slot {
    C(u8, u8, u8, u8),
    Lin { x1: f64, y1: f64, x2: f64, y2: f64, stops: Vec<(u8, u64)> },
    Rad { cx: f64, cy: f64, r: f64, stops: Vec<(u8, u64)> },
    Hatch { style: u8, spacing: f64, width: f64, fg: u64, bg: u64 },
    Pat { tw: f64, th: f64, ops: Vec<Value> },
}

#[derive(Clone)]
pub(crate) enum Paint {
    Solid(u8, u8, u8, u8),
    Lin { a: Pt, b: Pt, stops: Vec<(f64, (u8, u8, u8, u8))> },
    Rad { c: Pt, r: f64, stops: Vec<(f64, (u8, u8, u8, u8))> },
    Hatch { style: u8, spacing: f64, width: f64, fg: (u8, u8, u8, u8), bg: Option<(u8, u8, u8, u8)> },
    Pat(u64),
}

#[derive(Clone)]
pub(crate) struct Mv {
    pub x: f64, pub y: f64, pub w: f64, pub h: f64,
    pub la0: f64, pub lo0: f64, pub la1: f64, pub lo1: f64,
    pub proj: u8,
}

#[derive(Clone)]
pub(crate) struct MapOpt {
    pub collide: bool,
    pub halo: bool,
    pub units: u8,
    pub fmt: u8,
    pub sphere: bool,
    pub magnetic: bool,
    pub date_days: Option<i64>,
}

impl Default for MapOpt {
    fn default() -> Self {
        Self { collide: false, halo: true, units: 0, fmt: 0, sphere: false, magnetic: false, date_days: None }
    }
}

#[derive(Clone)]
pub(crate) struct St {
    pub fill: u64,
    pub stroke: u64,
    pub width: f64,
    pub font: usize,
    pub tsize: f64,
    pub talign: u8,
    pub tcolor: u64,
    pub effects: Value,
    pub capjoin: u8,
    pub dash: Vec<f64>,
    pub alpha: f64,
    pub m: Mat,
    pub dashoff: f64,
    pub markers: (u8, u8, f64),
    pub clips: Vec<(Vec<Seg>, bool)>,
    pub map: Option<Mv>,
    pub map_outer: Vec<(Vec<Seg>, bool)>,
    pub hidden: bool,
    pub rot3: (f64, f64, f64),
    pub mapopt: MapOpt,
}

impl St {
    fn fresh() -> Self {
        Self {
            fill: 0, stroke: 1, width: 2.0, font: 0, tsize: 20.0, talign: 0, tcolor: 1,
            effects:Value::Null, capjoin: 0, dash: vec![], alpha: 255.0, m: IDENT, dashoff: 0.0, markers: (0, 0, 0.0),
            clips: vec![], map: None, map_outer: vec![], hidden: false, rot3: (0.0, 0.0, 0.0),
            mapopt: MapOpt::default(),
        }
    }
}

struct Cmd {
    segs: Vec<Seg>,
    fill: Option<Paint>,
    stroke: Option<Paint>,
    width: f64,
    capjoin: u8,
    dash: Vec<f64>,
    dashoff: f64,
    evenodd: bool,
    clips: Vec<(Vec<Seg>, bool)>,
    cls: Option<String>,
}

struct Raster {
    m: Mat,
    x: f64,
    y: f64,
    w: f64,
    h: f64,
    mime: String,
    data: Vec<u8>,
    clips: Vec<(Vec<Seg>, bool)>,
}

struct Tag {
    x: f64,
    y: f64,
    size: f64,
    text: String,
    fill: String,
    anchor: String,
    cls: Option<String>,
}

/// SVG class of the credit plate and its text (ADR 0012). Shared with the web preview's omit option.
pub const ATTRIBUTION_CLASS: &str = "scribe-attribution";

/// Render options. The default is what the apps use.
#[derive(Clone, Copy, Debug, Default)]
pub struct RenderOpts {
    /// Draw the installed reference map and report tile placements for the app UI.
    pub local_maps: bool,
    /// Paint the basemap and tile credit plates into the picture. Default false: credits are listed
    /// on the app's About screen instead, and returned in `Rendered::credits` either way.
    pub attributions: bool,
    /// Local orbit added to `M3_CAMERA`. Not written into the file.
    pub yaw_add: f64,
    pub pitch_add: f64,
    /// Multiplier on `M3_CAMERA` distance. Zero leaves the file's distance.
    pub distance_mul: f64,
    /// Leave the signature badge out of this render. The live view keeps it.
    pub hide_badge: bool,
}

pub struct Rendered {
    pub svg: String,
    pub width: i32,
    pub height: i32,
    pub notices: Vec<String>,
    pub audio: Value,
    pub gpx: String,
    pub spice: String,
    pub pages: Vec<Value>,
    pub timeline: Value,
    pub links: Value,
    pub components: Vec<Value>,
    pub tiles: Value,
    /// Credits for the receiver-side data this picture used (basemap, tiles). Never drawn into the
    /// picture: the app lists them on its About / Licenses screen (ADR 0006, ADR 0012).
    pub credits: Vec<String>,
    /// Signature check over record chunks. None when the file has no signature.
    pub verified: Option<bool>,
}

const MAX_CMDS: usize = 100_000;
const MAX_STEPS: u64 = 5_000_000;
/// SPEC 21: nested op bodies being executed (USE, REPEAT, PATTERN tiles). Without it a symbol that
/// uses itself overflows the stack long before the step budget runs out.
const MAX_CALL_DEPTH: u32 = 32;

pub(crate) struct Interp {
    pub(crate) st: St,
    pub(crate) slots: HashMap<u64, Slot>,
    cmds: Vec<Cmd>,
    pub(crate) syms: HashMap<u64, Vec<Value>>,
    pub(crate) w: f64,
    pub(crate) h: f64,
    tracks: HashMap<u64, HashMap<u64, (u8, Vec<(f64, f64)>)>>,
    t: f64,
    pub(crate) wpt: HashMap<u64, Value>,
    pub(crate) route: HashMap<u64, Value>,
    pub(crate) track: HashMap<u64, Value>,
    pub(crate) area: HashMap<u64, Value>,
    pub(crate) scene: Scene,
    fields: Vec<String>,
    descriptions:Vec<String>,
    pub(crate) notices: Vec<String>,
    incomplete: Vec<String>,
    links: Vec<Value>,
    components: Vec<Value>,
    page: u32,
    templates: HashMap<u64, Value>,
    layer_flags: HashMap<u64, u64>,
    pub(crate) labels: Vec<(f64, f64, f64, f64)>,
    pub(crate) reference_cities: Vec<(String, Pt)>,
    reference_text: Vec<([f64; 4], std::ops::Range<usize>)>,
    pub(crate) datasets: HashMap<u64, Value>,
    pub(crate) orbits: HashMap<u64, Value>,
    pub(crate) tile_plans: Vec<Value>,
    pub(crate) attributions: Vec<(Mat, Mv, String, Vec<(Vec<Seg>, bool)>)>,
    rasters: Vec<Raster>,
    tags: Vec<Tag>,
    mark: Option<String>,
    patterns: HashMap<u64, (f64, f64, Vec<Cmd>)>,
    badge: Option<bool>,
    pub(crate) d3: Option<((f64, f64, f64), f64, f64, f64)>,
    pub(crate) bg: (u8, u8, u8),
    steps: u64,
    pub(crate) local_maps: bool,
    view_yaw: f64,
    view_pitch: f64,
    view_dist_mul: f64,
    track_points_left: u64,
    depth: u32,
    /// Drawing commands already spent by the parent of a pattern-tile interpreter.
    extra_cmds: usize,
}

fn std_syms() -> &'static HashMap<u64, Vec<Value>> {
    use std::sync::OnceLock;
    static S: OnceLock<HashMap<u64, Vec<Value>>> = OnceLock::new();
    S.get_or_init(|| {
        let v: Value = serde_json::from_str(include_str!("../assets/symbols.json")).unwrap_or(json!({}));
        let mut m = HashMap::new();
        if let Some(o) = v.as_object() {
            for (k, ops) in o {
                if let (Ok(id), Some(arr)) = (k.parse::<u64>(), ops.as_array()) {
                    m.insert(id, arr.clone());
                }
            }
        }
        m
    })
}

impl Interp {
    fn new(t: f64) -> Self {
        let mut slots = HashMap::new();
        for (i, c) in PAL.iter().enumerate() {
            slots.insert(i as u64, Slot::C(c[0], c[1], c[2], 255));
        }
        Self {
            st: St::fresh(),
            slots,
            cmds: vec![],
            syms: std_syms().clone(),
            w: 0.0,
            h: 0.0,
            tracks: HashMap::new(),
            t,
            wpt: HashMap::new(),
            route: HashMap::new(),
            track: HashMap::new(),
            area: HashMap::new(),
            scene: Scene::new(),
            fields: vec![],
            descriptions:vec![], notices: vec![],
            incomplete: vec![],
            links: vec![],
            components: vec![],
            page: 0,
            templates: HashMap::new(),
            layer_flags: HashMap::new(),
            reference_cities: vec![], reference_text: vec![], labels: vec![],
            datasets: HashMap::new(),
            orbits: HashMap::new(),
            tile_plans: vec![],
            attributions: vec![],
            rasters: vec![],
            tags: vec![],
            mark: None,
            patterns: HashMap::new(),
            badge: None,
            d3: None,
            bg: (255, 255, 255),
            steps: 0,
            local_maps: false,
            view_yaw: 0.0,
            view_pitch: 0.0,
            view_dist_mul: 0.0,
            track_points_left: 50_000,
            depth: 0,
            extra_cmds: 0,
        }
    }

    pub(crate) fn note_once(&mut self, s: &str) {
        if !self.incomplete.iter().any(|x| x == s) {
            self.incomplete.push(s.into());
        }
    }

    pub(crate) fn color_of(&self, refer: u64) -> (u8, u8, u8, u8) {
        if refer == 0 {
            return (0, 0, 0, 255);
        }
        match self.slots.get(&(refer - 1)) {
            Some(Slot::C(r, g, b, a)) => (*r, *g, *b, *a),
            _ => (0, 0, 0, 255),
        }
    }

    fn paint(&self, refer: u64, m: Mat, alpha: f64) -> Option<Paint> {
        if refer == 0 {
            return None;
        }
        let s = self.slots.get(&(refer - 1))?;
        let a = alpha / 255.0;
        let ca = |c: (u8, u8, u8, u8)| (c.0, c.1, c.2, (c.3 as f64 * a).round() as u8);
        match s {
            Slot::C(r, g, b, al) => Some(Paint::Solid(ca((*r, *g, *b, *al)).0, ca((*r, *g, *b, *al)).1, ca((*r, *g, *b, *al)).2, ca((*r, *g, *b, *al)).3)),
            Slot::Lin { x1, y1, x2, y2, stops } => {
                let stops = stops.iter().map(|&(o, p)| (o as f64 / 255.0, ca(self.color_of(p)))).collect();
                Some(Paint::Lin { a: apply(m, Pt(*x1, *y1)), b: apply(m, Pt(*x2, *y2)), stops })
            }
            Slot::Rad { cx, cy, r, stops } => {
                let stops = stops.iter().map(|&(o, p)| (o as f64 / 255.0, ca(self.color_of(p)))).collect();
                Some(Paint::Rad { c: apply(m, Pt(*cx, *cy)), r: *r * mscale(m), stops })
            }
            Slot::Hatch { style, spacing, width, fg, bg } => Some(Paint::Hatch {
                style: *style,
                spacing: *spacing,
                width: *width,
                fg: ca(self.color_of(*fg)),
                bg: if *bg == 0 { None } else { Some(ca(self.color_of(*bg))) },
            }),
            Slot::Pat { .. } => Some(Paint::Pat(refer - 1)),
        }
    }

    fn realize_pattern(&mut self, slot: u64) {
        if self.patterns.contains_key(&slot) {
            return;
        }
        let Some(Slot::Pat { tw, th, ops }) = self.slots.get(&slot).cloned() else { return };
        let mut sub = Interp::new(0.0);
        sub.slots.clone_from(&self.slots);
        sub.syms.clone_from(&self.syms);
        sub.w = tw;
        sub.h = th;
        // SPEC 21: a tile shares the render's budgets, so patterns cannot multiply them.
        sub.depth = self.depth + 1;
        sub.steps = self.steps;
        sub.extra_cmds = self.cmds.len() + self.extra_cmds;
        sub.track_points_left = self.track_points_left;
        sub.exec(&ops);
        self.steps = sub.steps;
        self.track_points_left = sub.track_points_left;
        self.extra_cmds += sub.cmds.len();
        for n in sub.incomplete.drain(..) {
            self.note_once(&n);
        }
        self.patterns.insert(slot, (tw, th, sub.cmds));
    }

    /// True once the picture holds more drawing commands than any real card does (the
    /// largest bundled example has under a thousand). Past this, drawing stops and a notice
    /// says so, so a hostile or damaged stream cannot make the viewer run out of memory or time.
    pub(crate) fn over_budget(&mut self) -> bool {
        if self.cmds.len() + self.extra_cmds >= MAX_CMDS {
            self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
            return true;
        }
        false
    }

    pub(crate) fn shape(&mut self, segs: Vec<Seg>, do_fill: bool, do_stroke: bool, evenodd: bool, open: bool) {
        if self.st.hidden || segs.is_empty() || self.over_budget() {
            return;
        }
        let m = self.st.m;
        if do_fill {
            if let Some(Slot::Pat { .. }) = self.slots.get(&self.st.fill.saturating_sub(1)) {
                self.realize_pattern(self.st.fill - 1);
            }
        }
        let fp = if do_fill { self.paint(self.st.fill, m, self.st.alpha) } else { None };
        let sp = if do_stroke { self.paint(self.st.stroke, m, self.st.alpha) } else { None };
        if fp.is_none() && sp.is_none() {
            return;
        }
        let dsegs = tf_segs(m, &segs);
        let width = self.st.width / 2.0 * mscale(m);
        self.cmds.push(Cmd {
            segs: dsegs,
            fill: fp,
            stroke: sp.clone(),
            width,
            capjoin: self.st.capjoin,
            dash: self.st.dash.clone(),
            dashoff: self.st.dashoff,
            evenodd,
            clips: self.st.clips.clone(),
            cls: self.mark.clone(),
        });
        if sp.is_some() && open && (self.st.markers.0 != 0 || self.st.markers.1 != 0) {
            self.markers(&segs);
        }
    }

    fn markers(&mut self, segs: &[Seg]) {
        let (ms, me, size0) = self.st.markers;
        let sc = mscale(self.st.m);
        let size = size0 * sc;
        let pts: Vec<Pt> = tf_segs(self.st.m, segs).into_iter().filter_map(|s| match s {
            Seg::M(p) | Seg::L(p) => Some(p),
            Seg::C(_, _, p) | Seg::Q(_, p) => Some(p),
            Seg::Z => None,
        }).collect();
        if pts.len() < 2 {
            return;
        }
        let mut ends = vec![];
        if ms != 0 {
            let frm = pts.iter().skip(1).find(|p| p.0 != pts[0].0 || p.1 != pts[0].1).copied().unwrap_or(pts[1]);
            ends.push((ms, pts[0], frm));
        }
        if me != 0 {
            let last = *pts.last().unwrap();
            let frm = pts.iter().rev().skip(1).find(|p| p.0 != last.0 || p.1 != last.1).copied().unwrap_or(pts[pts.len() - 2]);
            ends.push((me, last, frm));
        }
        let saved_dash = self.st.dash.clone();
        let saved_cap = self.st.capjoin;
        let saved_markers = self.st.markers;
        self.st.markers = (0, 0, 0.0);
        self.st.dash.clear();
        self.st.capjoin = 5;
        for (style, tip, frm) in ends {
            let (dx, dy) = (tip.0 - frm.0, tip.1 - frm.1);
            let l = (dx * dx + dy * dy).sqrt().max(1.0);
            let (ux, uy) = (dx / l, dy / l);
            let (px, py) = (-uy, ux);
            let segs = if style == 1 || style == 2 {
                let a = Pt(tip.0 - ux * size + px * size * 0.45, tip.1 - uy * size + py * size * 0.45);
                let b = Pt(tip.0 - ux * size - px * size * 0.45, tip.1 - uy * size - py * size * 0.45);
                if style == 1 {
                    vec![Seg::M(tip), Seg::L(a), Seg::L(b), Seg::Z]
                } else {
                    vec![Seg::M(a), Seg::L(tip), Seg::L(b)]
                }
            } else if style == 3 {
                ellipse_segs(tip.0, tip.1, size / 3.0, size / 3.0)
            } else if style == 4 {
                vec![Seg::M(Pt(tip.0 + px * size / 2.0, tip.1 + py * size / 2.0)), Seg::L(Pt(tip.0 - px * size / 2.0, tip.1 - py * size / 2.0))]
            } else if style == 5 {
                let h = size / 2.0;
                vec![
                    Seg::M(tip),
                    Seg::L(Pt(tip.0 - ux * h + px * h / 2.0, tip.1 - uy * h + py * h / 2.0)),
                    Seg::L(Pt(tip.0 - 2.0 * ux * h, tip.1 - 2.0 * uy * h)),
                    Seg::L(Pt(tip.0 - ux * h - px * h / 2.0, tip.1 - uy * h - py * h / 2.0)),
                    Seg::Z,
                ]
            } else {
                vec![]
            };
            if !segs.is_empty() {
                // markers are already in device space; draw with identity
                let saved = self.st.m;
                self.st.m = IDENT;
                let fill = style == 1 || style == 3 || style == 5;
                self.shape(segs, fill, true, false, style == 2 || style == 4);
                self.st.m = saved;
            }
        }
        self.st.dash = saved_dash;
        self.st.capjoin = saved_cap;
        self.st.markers = saved_markers;
    }

    pub(crate) fn text_at(&mut self, x: f64, y: f64, s: &str, talign: Option<u8>, width_mul: f64) {
        if self.st.hidden || s.is_empty() || self.over_budget() {
            return;
        }
        let ta = talign.unwrap_or(self.st.talign);
        let drafted = |ch: char| matches!(ch, '°' | '±' | '⌀' | 'Ω' | 'λ');
        if s.chars().any(|ch| !drafted(ch) && !hershey::has_char(self.st.font.min(19), ch)) {
            self.note_once("a character is outside the Hershey set (drawn with the stroke font where possible)");
        }
        if s.chars().any(drafted) {
            self.mixed_text(x, y, s, ta, width_mul);
            return;
        }
        let (mut lines, width) = hershey::place(self.st.font.min(19), s, x, y, self.st.tsize, ta);
        if let Some(slant)=self.st.effects["slant"].as_f64() {
            for line in &mut lines {for p in line {p.0 -= (p.1-y)*slant/256.;}}
        }
        if let Some(n @ (1|2))=self.st.effects["line"].as_u64() {
            let x1=x-match ta&3 {1=>width/2.,2=>width,_=>0.};
            let yy=y+self.st.tsize*(if n==1 {0.12} else {-0.35});
            lines.push(vec![(x1,yy),(x1+width,yy)]);
        }
        let mut segs = Vec::new();
        for ln in lines {
            if ln.is_empty() {
                continue;
            }
            segs.push(Seg::M(Pt(ln[0].0, ln[0].1)));
            if ln.len() == 1 {
                segs.push(Seg::L(Pt(ln[0].0, ln[0].1)));
            } else {
                for p in ln.iter().skip(1) {
                    segs.push(Seg::L(Pt(p.0, p.1)));
                }
            }
        }
        let saved_fill = self.st.fill;
        let saved_stroke = self.st.stroke;
        let saved_cap = self.st.capjoin;
        let saved_dash = self.st.dash.clone();
        let saved_w = self.st.width;
        self.st.fill = 0;
        self.st.stroke = self.st.tcolor;
        self.st.capjoin = 5;
        self.st.dash.clear();
        self.st.width = (self.st.width * width_mul).max(1.0);
        // text width uses max(width/2, 0.5) * mul in the reference AFTER dividing by 2 in shape.
        // shape does width/2, so to get max(orig/2, 0.5)*mul we set width so that width/2 = max(orig/2, 0.5)*mul
        let target = (saved_w / 2.0).max(0.5) * width_mul;
        self.st.width = target * 2.0;
        let effects=self.st.effects.clone();
        if let Some(v)=effects["shadow"].as_array() {
            let (m,alpha)=(self.st.m,self.st.alpha);
            self.st.m=mul(m,[1.,0.,0.,1.,nf(&v[0]),nf(&v[1])]);
            self.st.alpha*=nf(&v[3])/255.;
            self.st.stroke=nu(&v[2]);
            self.shape(segs.clone(),false,true,false,true);
            self.st.m=m; self.st.alpha=alpha;
        }
        for key in ["halo","outline"] {
            if let Some(v)=effects[key].as_array() {
                self.st.width=2.*(target+nf(&v[0]).min(32.));
                self.st.stroke=nu(&v[1]);
                self.shape(segs.clone(),false,true,false,true);
            }
        }
        self.st.width=2.*target;
        self.st.stroke=self.st.tcolor;
        self.shape(segs, false, true, false, true);
        self.st.fill = saved_fill;
        self.st.stroke = saved_stroke;
        self.st.capjoin = saved_cap;
        self.st.dash = saved_dash;
        self.st.width = saved_w;
    }

    /// Map label. The anchor is the object; `px, py` is where the label sits when collision
    /// avoidance is off (the historical east-of-anchor placement). With `MOPT` bit 0 the receiver
    /// tries E, NE, SE, N, S, W, NW, SW and draws a leader when the label leaves the preferred spot.
    /// The search is fixed, so every receiver that follows it draws the same picture.
    pub(crate) fn map_label(&mut self, anchor_x: f64, anchor_y: f64, text: &str, px: f64, py: f64) {
        if text.is_empty() || self.st.hidden {
            return;
        }
        if !self.st.mapopt.collide {
            self.sender_map_text(px, py, text);
            return;
        }
        let size = self.st.tsize.max(6.0);
        let tw = hershey::place(self.st.font.min(19), text, 0.0, 0.0, size, 0).1.max(8.0);
        let th = size;
        let gap = th * 0.8;
        let frame = self.st.map.clone();
        let dirs = [(1.0, 0.0), (1.0, -1.0), (1.0, 1.0), (0.0, -1.0), (0.0, 1.0), (-1.0, 0.0), (-1.0, -1.0), (-1.0, 1.0)];
        let mut best: Option<(f64, f64, usize, f64)> = None;
        for (i, (dx, dy)) in dirs.iter().enumerate() {
            let lx = anchor_x + dx * (gap + if *dx < 0.0 { tw } else { 0.0 }) + if *dx == 0.0 { -tw / 2.0 } else { 0.0 };
            let ly = anchor_y + dy * (gap + th * 0.5);
            let rect = (lx, ly - th, tw, th);
            let inside = match &frame {
                Some(mv) => rect.0 >= mv.x && rect.1 >= mv.y && rect.0 + rect.2 <= mv.x + mv.w && rect.1 + rect.3 <= mv.y + mv.h,
                None => true,
            };
            // Charge the occupied rectangles examined against the shared renderer budget.
            self.steps = self.steps.saturating_add(self.labels.len() as u64);
            if self.steps > MAX_STEPS {
                self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
                return;
            }
            let overlap = self.label_overlap(rect);
            if inside && overlap <= 0.0 {
                self.commit_label(anchor_x, anchor_y, lx, ly, tw, th, text, i != 0);
                return;
            }
            let score = overlap + if inside { 0.0 } else { 1.0e6 };
            if best.map(|(_, _, _, s)| score < s).unwrap_or(true) {
                best = Some((lx, ly, i, score));
            }
        }
        if let Some((lx, ly, i, _)) = best {
            self.commit_label(anchor_x, anchor_y, lx, ly, tw, th, text, i != 0);
        }
    }

    pub(crate) fn reserve_map_box(&mut self, x: f64, y: f64, w: f64, h: f64) {
        if !self.st.hidden && self.labels.len() < MAX_CMDS {
            self.labels.push((x, y, w, h));
        }
    }

    pub(crate) fn reference_text_start(&self) -> usize {
        self.cmds.len()
    }

    fn text_bounds(&self, (x, y, w, h): (f64, f64, f64, f64)) -> [f64; 4] {
        let points = [Pt(x,y), Pt(x+w,y), Pt(x,y+h), Pt(x+w,y+h)].map(|p| apply(self.st.m, p));
        points.iter().fold([f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY],
            |b,p| [b[0].min(p.0), b[1].min(p.1), b[2].max(p.0), b[3].max(p.1)])
    }

    pub(crate) fn remember_reference_text(&mut self, first: usize, rect: (f64, f64, f64, f64)) {
        self.reference_text.push((self.text_bounds(rect), first..self.cmds.len()));
    }

    fn sender_map_text(&mut self, x: f64, y: f64, text: &str) {
        if !self.reference_text.is_empty() && self.reference_work(self.reference_text.len()) {
            let size = self.st.tsize;
            let width = hershey::place(self.st.font.min(19), text, 0., 0., size, 0).1;
            let bounds = self.text_bounds((x-2., y-size-2., width+4., size+5.));
            for (r, cmds) in &self.reference_text {
                if r[0] < bounds[2] && r[2] > bounds[0] && r[1] < bounds[3] && r[3] > bounds[1] {
                    for index in cmds.clone() { self.cmds[index].segs.clear(); }
                }
            }
        }
        self.text_at(x, y, text, Some(0), 1.0);
    }

    pub(crate) fn reference_work(&mut self, units: usize) -> bool {
        self.steps = self.steps.saturating_add(units as u64);
        if self.steps > MAX_STEPS {
            self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
            return false;
        }
        !self.over_budget()
    }

    pub(crate) fn reference_overlap(&mut self, rect: (f64, f64, f64, f64)) -> bool {
        !self.reference_work(self.labels.len()) || self.label_overlap(rect) > 0.0
    }

    fn label_overlap(&self, rect: (f64, f64, f64, f64)) -> f64 {
        let (x, y, w, h) = rect;
        self.labels.iter().map(|(ax, ay, aw, ah)| {
            let ix = (x + w).min(ax + aw) - x.max(*ax);
            let iy = (y + h).min(ay + ah) - y.max(*ay);
            if ix > 0.0 && iy > 0.0 { ix * iy } else { 0.0 }
        }).sum()
    }

    fn commit_label(&mut self, ax: f64, ay: f64, lx: f64, ly: f64, tw: f64, th: f64, text: &str, leader: bool) {
        if leader {
            let saved_w = self.st.width;
            let saved_s = self.st.stroke;
            self.st.width = 1.0;
            self.st.stroke = self.st.tcolor;
            self.shape(vec![Seg::M(Pt(ax, ay)), Seg::L(Pt(lx, ly))], false, true, false, true);
            self.st.width = saved_w;
            self.st.stroke = saved_s;
        }
        self.sender_map_text(lx, ly, text);
        self.reserve_map_box(lx, ly - th, tw, th);
    }

    /// Hershey runs plus the drafting glyphs the dimension samples use (° ± ⌀ Ω λ).
    fn mixed_text(&mut self, x: f64, y: f64, s: &str, ta: u8, width_mul: f64) {
        let size = self.st.tsize;
        let drafted = |ch: char| matches!(ch, '°' | '±' | '⌀' | 'Ω' | 'λ');
        let mut parts: Vec<(bool, String)> = Vec::new();
        for ch in s.chars() {
            let d = drafted(ch);
            if parts.last().map(|(sp, _)| *sp == d).unwrap_or(false) {
                parts.last_mut().unwrap().1.push(ch);
            } else {
                parts.push((d, ch.to_string()));
            }
        }
        let width_of = |d: bool, t: &str| -> f64 {
            if d { t.chars().count() as f64 * size * 0.7 } else { hershey::place(self.st.font.min(19), t, 0.0, 0.0, size, 0).1 }
        };
        let total: f64 = parts.iter().map(|(d, t)| width_of(*d, t)).sum();
        let ha = ta & 3;
        let mut x = x - if ha == 1 { total / 2.0 } else if ha == 2 { total } else { 0.0 };
        for (d, t) in &parts {
            if *d {
                for ch in t.chars() {
                    let saved_f = self.st.fill;
                    let saved_s = self.st.stroke;
                    self.st.fill = 0;
                    self.st.stroke = self.st.tcolor;
                    self.st.width = (size / 8.0).max(0.8);
                    let r = size * 0.22;
                    if ch == '°' || ch == 'Ω' || ch == '⌀' {
                        self.shape(ellipse_segs(x + r, y - size * 0.55, r, r), false, true, false, false);
                    }
                    if ch == '⌀' || ch == 'λ' {
                        self.shape(vec![Seg::M(Pt(x, y - size * 0.15)), Seg::L(Pt(x + size * 0.45, y - size * 0.7))], false, true, false, true);
                    }
                    if ch == '±' {
                        self.shape(vec![
                            Seg::M(Pt(x + size * 0.22, y - size * 0.7)), Seg::L(Pt(x + size * 0.22, y - size * 0.2)),
                            Seg::M(Pt(x, y - size * 0.45)), Seg::L(Pt(x + size * 0.45, y - size * 0.45)),
                        ], false, true, false, true);
                    }
                    self.st.fill = saved_f;
                    self.st.stroke = saved_s;
                    x += size * 0.7;
                }
            } else {
                self.text_plain(x, y, t, 0, width_mul);
                x += hershey::place(self.st.font.min(19), t, 0.0, 0.0, size, 0).1;
            }
        }
    }

    fn text_plain(&mut self, x: f64, y: f64, s: &str, ta: u8, width_mul: f64) {
        let (mut lines, width) = hershey::place(self.st.font.min(19), s, x, y, self.st.tsize, ta);
        if let Some(slant)=self.st.effects["slant"].as_f64() {
            for line in &mut lines {for p in line {p.0 -= (p.1-y)*slant/256.;}}
        }
        if let Some(n @ (1|2))=self.st.effects["line"].as_u64() {
            let x1=x-match ta&3 {1=>width/2.,2=>width,_=>0.};
            let yy=y+self.st.tsize*(if n==1 {0.12} else {-0.35});
            lines.push(vec![(x1,yy),(x1+width,yy)]);
        }
        let mut segs = Vec::new();
        for ln in lines {
            if ln.is_empty() { continue; }
            segs.push(Seg::M(Pt(ln[0].0, ln[0].1)));
            for p in ln.iter().skip(1) { segs.push(Seg::L(Pt(p.0, p.1))); }
            if ln.len() == 1 { segs.push(Seg::L(Pt(ln[0].0, ln[0].1))); }
        }
        let saved_fill = self.st.fill;
        let saved_stroke = self.st.stroke;
        let saved_cap = self.st.capjoin;
        let saved_dash = self.st.dash.clone();
        let saved_w = self.st.width;
        self.st.fill = 0;
        self.st.stroke = self.st.tcolor;
        self.st.capjoin = 5;
        self.st.dash.clear();
        let target = (saved_w / 2.0).max(0.5) * width_mul;
        self.st.width = target * 2.0;
        let effects=self.st.effects.clone();
        if let Some(v)=effects["shadow"].as_array() {
            let (m,alpha)=(self.st.m,self.st.alpha);
            self.st.m=mul(m,[1.,0.,0.,1.,nf(&v[0]),nf(&v[1])]);
            self.st.alpha*=nf(&v[3])/255.;
            self.st.stroke=nu(&v[2]);
            self.shape(segs.clone(),false,true,false,true);
            self.st.m=m; self.st.alpha=alpha;
        }
        for key in ["halo","outline"] {
            if let Some(v)=effects[key].as_array() {
                self.st.width=2.*(target+nf(&v[0]).min(32.));
                self.st.stroke=nu(&v[1]);
                self.shape(segs.clone(),false,true,false,true);
            }
        }
        self.st.width=2.*target;
        self.st.stroke=self.st.tcolor;
        self.shape(segs, false, true, false, true);
        self.st.fill = saved_fill;
        self.st.stroke = saved_stroke;
        self.st.capjoin = saved_cap;
        self.st.dash = saved_dash;
        self.st.width = saved_w;
    }

    pub(crate) fn poly(&self, pts: &[Pt], closed: bool) -> Vec<Seg> {
        if pts.is_empty() {
            return vec![];
        }
        let mut s = vec![Seg::M(pts[0])];
        for p in pts.iter().skip(1) {
            s.push(Seg::L(*p));
        }
        if closed {
            s.push(Seg::Z);
        }
        s
    }

    fn palette(&mut self, op: &Value) {
        let n = op[0].as_str().unwrap_or("");
        let a = op.as_array().unwrap();
        match n {
            "COLOR" => {
                self.slots.insert(nu(&a[1]), Slot::C(nu(&a[2]) as u8, nu(&a[3]) as u8, nu(&a[4]) as u8, 255));
            }
            "COLORA" => {
                self.slots.insert(nu(&a[1]), Slot::C(nu(&a[2]) as u8, nu(&a[3]) as u8, nu(&a[4]) as u8, nu(&a[5]) as u8));
            }
            "LINGRAD" => {
                let stops = a[6].as_array().map(|s| s.iter().map(|p| (nu(&p[0]) as u8, nu(&p[1]))).collect()).unwrap_or_default();
                self.slots.insert(nu(&a[1]), Slot::Lin { x1: nf(&a[2]), y1: nf(&a[3]), x2: nf(&a[4]), y2: nf(&a[5]), stops });
            }
            "RADGRAD" => {
                let stops = a[5].as_array().map(|s| s.iter().map(|p| (nu(&p[0]) as u8, nu(&p[1]))).collect()).unwrap_or_default();
                self.slots.insert(nu(&a[1]), Slot::Rad { cx: nf(&a[2]), cy: nf(&a[3]), r: nf(&a[4]), stops });
            }
            "TEXTURE" => {
                static AVERAGES: std::sync::OnceLock<Value> = std::sync::OnceLock::new();
                let table=AVERAGES.get_or_init(||serde_json::from_str(include_str!("../../../spec/parametric/texture-average-v1.json")).unwrap());
                let id=nu(&a[2]);
                let rgba=table.get(id as usize).and_then(Value::as_array);
                let color=rgba.map(|v|Slot::C(nu(&v[0]) as u8,nu(&v[1]) as u8,nu(&v[2]) as u8,nu(&v[3]) as u8)).unwrap_or(Slot::C(128,128,128,255));
                self.slots.insert(nu(&a[1]),color);
            }
            "HATCH" => {
                self.slots.insert(nu(&a[1]), Slot::Hatch {
                    style: nu(&a[2]) as u8, spacing: nf(&a[3]), width: nf(&a[4]), fg: nu(&a[5]), bg: nu(&a[6]),
                });
            }
            "PATTERN" => {
                let ops = a.get(4).and_then(|v| v.as_array()).cloned().unwrap_or_default();
                self.slots.insert(nu(&a[1]), Slot::Pat { tw: nf(&a[2]), th: nf(&a[3]), ops });
            }
            _ => {}
        }
    }

    pub(crate) fn exec(&mut self, ops: &[Value]) {
        if self.depth >= MAX_CALL_DEPTH {
            self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
            return;
        }
        self.depth += 1;
        self.exec_body(ops);
        self.depth -= 1;
    }

    fn exec_body(&mut self, ops: &[Value]) {
        let mut path: Option<PathState> = None;
        let mut cp = Pt(0.0, 0.0);
        let mut stack: Vec<(St, Pt)> = vec![];
        for op in ops {
            // Nested REPEATs and symbol calls can multiply into billions of steps without
            // drawing anything. A fixed step budget keeps the viewer responsive.
            self.steps += 1;
            if self.steps > MAX_STEPS {
                self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
                break;
            }
            let Some(a) = op.as_array() else { continue };
            let name = a[0].as_str().unwrap_or("");
            match name {
                "NOP" | "END" | "OBJ_END" | "TIMELINE" | "TRACK" => {
                    if name == "TIMELINE" || name == "TRACK" {
                        // recorded in the first pass
                    }
                }
                "FILL" => self.st.fill = nu(&a[1]),
                "STROKE" => self.st.stroke = nu(&a[1]),
                "WIDTH" => self.st.width = nf(&a[1]),
                "FONT" => self.st.font = nu(&a[1]) as usize,
                "TSIZE" => self.st.tsize = nf(&a[1]),
                "TALIGN" => self.st.talign = nu(&a[1]) as u8,
                "TCOLOR" => self.st.tcolor = nu(&a[1]),
                "CAPJOIN" => self.st.capjoin = nu(&a[1]) as u8,
                "DASH" => self.st.dash = a[1].as_array().map(|d| d.iter().map(nf).collect()).unwrap_or_default(),
                "SHIFT" => {}
                "ALPHA" => self.st.alpha = (self.st.alpha * nf(&a[1]) / 255.0).round(),
                "DASHOFF" => self.st.dashoff = nf(&a[1]),
                "MARKERS" => self.st.markers = (nu(&a[1]) as u8, nu(&a[2]) as u8, nf(&a[3])),
                "COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "HATCH" | "PATTERN" | "TEXTURE" => self.palette(op),
                "MOVE" => cp = npt(&a[1]),
                "LINE" => {
                    let p = npt(&a[1]);
                    self.shape(vec![Seg::M(cp), Seg::L(p)], false, true, false, true);
                    cp = p;
                }
                "POLYLINE" | "POLYGON" => {
                    let mut pts = vec![cp];
                    pts.extend(pts_of(&a[1]));
                    let closed = name == "POLYGON";
                    self.shape(self.poly(&pts, closed), closed, true, false, !closed);
                    if let Some(p) = pts.last() {
                        cp = *p;
                    }
                }
                "RECT" | "RRECT" => {
                    let p = npt(&a[1]);
                    let (w, h) = (nf(&a[2]), nf(&a[3]));
                    let r = if name == "RRECT" { nf(&a[4]) } else { 0.0 };
                    self.shape(rrect_segs(p.0, p.1, w, h, r), true, true, false, false);
                    cp = p;
                }
                "CIRCLE" => {
                    let p = npt(&a[1]);
                    let r = nf(&a[2]);
                    self.shape(ellipse_segs(p.0, p.1, r, r), true, true, false, false);
                    cp = p;
                }
                "ELLIPSE" => {
                    let p = npt(&a[1]);
                    self.shape(ellipse_segs(p.0, p.1, nf(&a[2]), nf(&a[3])), true, true, false, false);
                    cp = p;
                }
                "ARC" | "PIE" => {
                    let p = npt(&a[1]);
                    let r = nf(&a[2]);
                    let a0 = nf(&a[3]) / 1024.0 * std::f64::consts::TAU;
                    let a1 = (nf(&a[3]) + nf(&a[4])) / 1024.0 * std::f64::consts::TAU;
                    if name == "ARC" {
                        self.shape(arc_segs(p.0, p.1, r, a0, a1, true), false, true, false, true);
                    } else {
                        let mut s = vec![Seg::M(p)];
                        s.extend(arc_segs(p.0, p.1, r, a0, a1, false));
                        s.push(Seg::Z);
                        self.shape(s, true, true, false, false);
                    }
                    cp = p;
                }
                n if n.starts_with("P_") => {
                    if n == "P_END" {
                        if let Some(path) = path.take() {
                            let fl = nu(&a[1]);
                            let open = !path.segs.iter().any(|s| matches!(s, Seg::Z));
                            self.shape(path.segs, fl & 1 != 0, fl & 2 != 0, fl & 4 != 0, open);
                            cp = path.cp;
                        }
                    } else {
                        if path.is_none() {
                            path = Some(PathState::new(cp));
                        }
                        let path = path.as_mut().unwrap();
                        self.path_op(path, n, a);
                        cp = path.cp;
                    }
                }
                "CLIP" => {
                    if let Some(path) = path.take() {
                        let eo = nu(&a[1]) & 1 != 0;
                        self.st.clips.push((tf_segs(self.st.m, &path.segs), eo));
                        cp = path.cp;
                    }
                }
                "CLIPRECT" => {
                    let p = npt(&a[1]);
                    let segs = rrect_segs(p.0, p.1, nf(&a[2]), nf(&a[3]), 0.0);
                    self.st.clips.push((tf_segs(self.st.m, &segs), false));
                    cp = p;
                }
                "TEXT" => {
                    let p = npt(&a[1]);
                    let s = a[2].as_str().unwrap_or("");
                    self.text_at(p.0, p.1, s, None, 1.0);
                    cp = p;
                }
                "FIELD" => {
                    let p = npt(&a[1]);
                    let id = nu(&a[2]) as usize;
                    let s = self.fields.get(id).cloned().unwrap_or_default();
                    self.text_at(p.0, p.1, &s, None, 1.0);
                    cp = p;
                }
                "TABLE" => {
                    self.table(npt(&a[1]), &a[2]);
                    cp = npt(&a[1]);
                }
                "TEXTPATH" => {
                    if let Some(path) = path.take() {
                        self.text_on_path(&path.segs, nu(&a[1]) as u8, nf(&a[2]), a[3].as_str().unwrap_or(""));
                        cp = path.cp;
                    }
                }
                "QR" => {
                    self.qr(npt(&a[1]), nf(&a[2]).max(1.0), nu(&a[3]) as u8, a.get(4).and_then(|v| v.as_str()).unwrap_or(""));
                    cp = npt(&a[1]);
                }
                "DIAGRAM" => {
                    let p=npt(&a[1]);
                    let lines=crate::encode::hex_bytes(&a[2]).ok().and_then(|b|crate::diagram::summary(&b).ok()).unwrap_or_else(||vec!["[diagram]".into()]);
                    for (i,s) in lines.iter().take(32).enumerate() {
                        self.text_at(p.0,p.1+(i+1) as f64*self.st.tsize,s,Some(0),1.);
                    }
                }
                "MATH" => {
                    let p=npt(&a[1]);
                    let text=a[2]["fallback"].as_str().map(str::to_owned).or_else(||crate::encode::hex_bytes(&a[3]).ok().and_then(|b|crate::mathop::linear(&b).ok())).unwrap_or_else(||"[equation]".into());
                    self.text_at(p.0,p.1,&text,Some(if a[2]["display"]==true {1} else {0}),1.);
                }
                "TFX" => self.st.effects=a[1].clone(),
                "PRIM" => self.widget(nu(&a[1]),npt(&a[2]),&a[3]),
                "CHARTX" => {
                    let opts=&a[2];
                    let (pos,w,h)=if let Some(b)=opts["box"].as_array() {
                        (npt(&b[0]),nf(&b[1]),nf(&b[2]))
                    } else { (Pt(self.w*0.04,self.h*0.04),self.w*0.92,self.h*0.92) };
                    let tmpl=nu(&a[1]);
                    let default=match tmpl { 2|3|26|32|34|39=>1, 5=>3, _=>0 };
                    let kind=opts["kind"].get(0).and_then(Value::as_u64).unwrap_or(default);
                    self.chart(pos,w,h,opts["data"].as_u64().unwrap_or(1),match kind {1=>1,3=>2,_=>0},opts["yaxis"]["unit"].as_u64().unwrap_or(0));
                }
                "CHART" => {
                    self.chart(npt(&a[1]), nf(&a[2]), nf(&a[3]), nu(&a[4]), nu(&a[5]) as u8,0);
                    cp = npt(&a[1]);
                }
                "MAPVIEW" => self.mapview(a),
                "GEOPATH" => self.geopath(nu(&a[1]) as u8, &a[2], None),
                "GEOMARK" => self.geomark(nf(&a[1]), nf(&a[2]), nu(&a[3]), a[4].as_str().unwrap_or("")),
                "GROUNDTRACK" => self.groundtrack(nu(&a[1]), ni(&a[2]), ni(&a[3]), ni(&a[4])),
                "PUSH" => stack.push((self.st.clone(), cp)),
                "POP" => {
                    if let Some((st, p)) = stack.pop() {
                        self.st = st;
                        cp = p;
                    }
                }
                "TRANSLATE" => self.st.m = mul(self.st.m, [1.0, 0.0, 0.0, 1.0, nf(&a[1]), nf(&a[2])]),
                "SCALE" => self.st.m = mul(self.st.m, [nf(&a[1]) / 256.0, 0.0, 0.0, nf(&a[2]) / 256.0, 0.0, 0.0]),
                "ROTATE" => {
                    let t = nf(&a[1]) / 1024.0 * std::f64::consts::TAU;
                    let (c, s) = (t.cos(), t.sin());
                    self.st.m = mul(self.st.m, [c, s, -s, c, 0.0, 0.0]);
                }
                "MATRIX" => {
                    self.st.m = mul(self.st.m, [
                        nf(&a[1]) / 1024.0, nf(&a[2]) / 1024.0, nf(&a[3]) / 1024.0, nf(&a[4]) / 1024.0, nf(&a[5]), nf(&a[6]),
                    ]);
                }
                "SYMDEF" => {
                    if let Some(body) = a[2].as_array() {
                        self.syms.insert(nu(&a[1]), body.clone());
                    }
                }
                "USE" => {
                    let sid = nu(&a[1]);
                    let p = npt(&a[2]);
                    let sc = nf(&a[3]);
                    if let Some(body) = self.syms.get(&sid).cloned() {
                        let saved = self.st.clone();
                        self.st.m = mul(self.st.m, [sc / 16.0, 0.0, 0.0, sc / 16.0, p.0, p.1]);
                        self.exec(&body);
                        self.st = saved;
                    } else if !self.sticker(sid,p,sc) {
                        self.missing_symbol(p.0, p.1, sc, sid);
                    }
                    cp = p;
                }
                "REPEAT" => {
                    let cnt = nu(&a[1]).min(100_000);
                    let (dx, dy, dr) = (nf(&a[2]), nf(&a[3]), nf(&a[4]));
                    let body = a[5].as_array().cloned().unwrap_or_default();
                    for i in 0..cnt {
                        let t = dr * i as f64 / 1024.0 * std::f64::consts::TAU;
                        let (c, s) = (t.cos(), t.sin());
                        let saved = self.st.clone();
                        self.st.m = mul(saved.m, [c, s, -s, c, dx * i as f64, dy * i as f64]);
                        self.exec(&body);
                        self.st = saved;
                    }
                }
                "OBJ" => {
                    let oid = nu(&a[1]);
                    let p = npt(&a[2]);
                    let tick = self.t * 100.0;
                    let val = |prop: u64, d: f64| -> f64 {
                        self.tracks.get(&oid).and_then(|m| m.get(&prop)).map(|(e, k)| crate::maps::ease(*e, k, tick)).unwrap_or(d)
                    };
                    let (tx, ty) = (val(0, 0.0), val(1, 0.0));
                    let rot = val(2, 0.0) / 1024.0 * std::f64::consts::TAU;
                    let sc = val(3, 256.0) / 256.0;
                    let opv = val(4, 255.0);
                    let vis = val(5, 1.0);
                    self.st.rot3.0 += val(6, 0.0);
                    self.st.rot3.1 += val(7, 0.0);
                    self.st.rot3.2 += val(8, 0.0);
                    let (c, s) = (rot.cos(), rot.sin());
                    let mut m = self.st.m;
                    m = mul(m, [1.0, 0.0, 0.0, 1.0, p.0 + tx, p.1 + ty]);
                    m = mul(m, [c * sc, s * sc, -s * sc, c * sc, 0.0, 0.0]);
                    m = mul(m, [1.0, 0.0, 0.0, 1.0, -p.0, -p.1]);
                    self.st.m = m;
                    self.st.alpha = (self.st.alpha * opv.clamp(0.0, 255.0) / 255.0).round();
                    if vis < 0.5 {
                        self.st.hidden = true;
                    }
                    cp = p;
                }
                n if n.starts_with("M3_") => self.m3(n, a),
                "LINK" => {
                    let p = npt(&a[1]);
                    let p1 = apply(self.st.m, Pt(p.0 + nf(&a[2]), p.1 + nf(&a[3])));
                    let p0 = apply(self.st.m, p);
                    self.links.push(json!({"x0": p0.0, "y0": p0.1, "x1": p1.0, "y1": p1.1, "action": nu(&a[4]), "target": a[5].as_str().unwrap_or("")}));
                    cp = p;
                }
                "IMAGE" => {
                    let p = npt(&a[1]);
                    self.image(p, nf(&a[2]), nf(&a[3]), nu(&a[4]) as u8, a.get(5).unwrap_or(&Value::Null));
                    cp = p;
                }
                "XOPM" => self.note_once(&format!("must-understand extension op {}", nu(&a[1]))),
                "XOP" => {
                    if nu(&a[1]) == 64 {
                        crate::dimdraw::draw(self, &hex_of(a.get(2).unwrap_or(&Value::Null)));
                    }
                }
                n if n.starts_with("PRIV_") => {}
                "SCHEM" => {
                    let hex = a.get(1).and_then(|v| v.get("$hex")).and_then(|v| v.as_str()).unwrap_or("");
                    match crate::schem::read(hex) {
                        Ok(scene) => {
                            if !self.st.hidden {
                                let remaining = MAX_CMDS.saturating_sub(self.components.len());
                                let transform_box = |[x0, y0, x1, y1]: [f64; 4]| {
                                    let corners = [Pt(x0,y0), Pt(x1,y0), Pt(x1,y1), Pt(x0,y1)]
                                        .map(|p| apply(self.st.m, p));
                                    [
                                        corners.iter().map(|p| p.0).fold(f64::INFINITY, f64::min),
                                        corners.iter().map(|p| p.1).fold(f64::INFINITY, f64::min),
                                        corners.iter().map(|p| p.0).fold(f64::NEG_INFINITY, f64::max),
                                        corners.iter().map(|p| p.1).fold(f64::NEG_INFINITY, f64::max),
                                    ]
                                };
                                for (i, part) in scene.components.into_iter().take(remaining).enumerate() {
                                    self.components.push(json!({"source": a[1].get("source"), "matrix": self.st.m, "index": i, "reference": part.reference, "kind": part.kind,
                                        "grid": part.grid, "rotation": part.rotation, "mirror": part.mirror,
                                        "value": part.value, "bounds": transform_box(part.bounds),
                                        "labels": part.labels.into_iter().map(transform_box).collect::<Vec<_>>()}));
                                }
                            }
                            let saved = self.st.clone();
                            self.exec(&scene.ops);
                            self.st = saved;
                        }
                        Err(e) => self.note_once(&format!("SCHEM: {e}")),
                    }
                }
                n if crate::maps::is_map(n) => crate::maps::map_op(self, n, a),
                other => self.note_once(&format!("op {other} is not drawn in this build")),
            }
        }
    }

    fn path_op(&mut self, path: &mut PathState, name: &str, a: &[Value]) {
        match name {
            "P_MOVE" => {
                let p = npt(&a[1]);
                if matches!(path.segs.last(), Some(Seg::M(_))) {
                    path.segs.pop();
                }
                path.segs.push(Seg::M(p));
                path.cp = p;
                path.start = p;
                path.last_c = None;
                path.last_q = None;
            }
            "P_LINE" => path.line_to(npt(&a[1])),
            "P_LINES" => {
                for p in pts_of(&a[1]) {
                    path.line_to(p);
                }
            }
            "P_CUBIC" | "P_CUBICS" => {
                let groups: Vec<&Value> = if name == "P_CUBIC" { vec![&a[1]] } else { a[1].as_array().map(|g| g.iter().collect()).unwrap_or_default() };
                for g in groups {
                    path.cubic(npt(&g[0]), npt(&g[1]), npt(&g[2]));
                }
            }
            "P_SCUBIC" | "P_SCUBICS" => {
                let groups: Vec<&Value> = if name == "P_SCUBIC" { vec![&a[1]] } else { a[1].as_array().map(|g| g.iter().collect()).unwrap_or_default() };
                for g in groups {
                    let cp = path.cp;
                    let c1 = if let Some(lc) = path.last_c { Pt(2.0 * cp.0 - lc.0, 2.0 * cp.1 - lc.1) } else { cp };
                    path.cubic(c1, npt(&g[0]), npt(&g[1]));
                }
            }
            "P_QUAD" | "P_QUADS" => {
                let groups: Vec<&Value> = if name == "P_QUAD" { vec![&a[1]] } else { a[1].as_array().map(|g| g.iter().collect()).unwrap_or_default() };
                for g in groups {
                    path.quad(npt(&g[0]), npt(&g[1]));
                }
            }
            "P_TQUAD" | "P_TQUADS" => {
                let ends: Vec<Pt> = if name == "P_TQUAD" { vec![npt(&a[1])] } else { pts_of(&a[1]) };
                for e in ends {
                    let cp = path.cp;
                    let c = if let Some(lq) = path.last_q { Pt(2.0 * cp.0 - lq.0, 2.0 * cp.1 - lq.1) } else { cp };
                    path.quad(c, e);
                }
            }
            "P_CATMULL" | "P_CATMULL_CL" => {
                let closed = name.ends_with("_CL");
                let mut pts = vec![path.cp];
                pts.extend(pts_of(&a[1]));
                let cubs = catmull_to_cubics(&pts, closed);
                for (_, c1, c2, p3) in &cubs {
                    path.cubic(*c1, *c2, *p3);
                }
                if closed {
                    path.segs.push(Seg::Z);
                    path.cp = pts[0];
                }
            }
            "P_BSPLINE" | "P_BSPLINE_CL" => {
                let closed = name.ends_with("_CL");
                let mut pts = vec![path.cp];
                pts.extend(pts_of(&a[1]));
                let cubs = bspline_to_cubics(&pts, closed);
                if closed {
                    if matches!(path.segs.last(), Some(Seg::M(_))) {
                        path.segs.pop();
                    }
                    if let Some((p0, _, _, _)) = cubs.first() {
                        path.segs.push(Seg::M(*p0));
                    }
                }
                for (p0, c1, c2, p3) in &cubs {
                    let _ = p0;
                    path.segs.push(Seg::C(*c1, *c2, *p3));
                    path.cp = *p3;
                    path.last_c = Some(*c2);
                }
                if closed {
                    path.segs.push(Seg::Z);
                    if let Some((p0, _, _, _)) = cubs.first() {
                        path.cp = *p0;
                    }
                }
                path.last_q = None;
            }
            "P_CLOSE" => path.close(),
            _ => {}
        }
    }

    fn table(&mut self, pos: Pt, body: &Value) {
        let flags = nu(&body[0]);
        let colw: Vec<f64> = body[1].as_array().map(|c| c.iter().map(nf).collect()).unwrap_or_default();
        let rowh = nf(&body[2]);
        let cells = body[3].as_array().cloned().unwrap_or_default();
        let w: f64 = colw.iter().sum();
        let nrows = cells.len() as f64;
        if flags & 1 != 0 && self.st.fill != 0 {
            let saved = self.st.stroke;
            self.st.stroke = 0;
            self.shape(rrect_segs(pos.0, pos.1, w, rowh, 0.0), true, false, false, false);
            self.st.stroke = saved;
        }
        if flags & 2 != 0 && self.st.fill != 0 {
            let saved_a = self.st.alpha;
            let saved_s = self.st.stroke;
            self.st.alpha = (self.st.alpha * 70.0 / 255.0).round();
            self.st.stroke = 0;
            let mut r = 1 + (flags & 1);
            while (r as usize) < cells.len() {
                self.shape(rrect_segs(pos.0, pos.1 + r as f64 * rowh, w, rowh, 0.0), true, false, false, false);
                r += 2;
            }
            self.st.alpha = saved_a;
            self.st.stroke = saved_s;
        }
        let hh = rowh * nrows;
        self.shape(rrect_segs(pos.0, pos.1, w, hh, 0.0), false, true, false, false);
        for r in 1..cells.len() {
            let y = pos.1 + r as f64 * rowh;
            self.shape(vec![Seg::M(Pt(pos.0, y)), Seg::L(Pt(pos.0 + w, y))], false, true, false, true);
        }
        let mut x = pos.0;
        for c in colw.iter().take(colw.len().saturating_sub(1)) {
            x += c;
            self.shape(vec![Seg::M(Pt(x, pos.1)), Seg::L(Pt(x, pos.1 + hh))], false, true, false, true);
        }
        let pad = (self.st.tsize * 0.4).max(2.0);
        for (r, row) in cells.iter().enumerate() {
            let mut x = pos.0;
            let Some(row) = row.as_array() else { continue };
            for (c, cellv) in colw.iter().zip(row.iter()) {
                let cell = if cellv.as_array().and_then(|t| t.first()).and_then(|s| s.as_str()) == Some("F") {
                    let id = cellv.as_array().and_then(|t| t.get(1)).map(nu).unwrap_or(0) as usize;
                    self.fields.get(id).cloned().unwrap_or_default()
                } else {
                    cellv.as_str().unwrap_or("").to_string()
                };
                let by = pos.1 + r as f64 * rowh + rowh / 2.0 + self.st.tsize / 2.0;
                let mul = if r == 0 && flags & 1 != 0 { 1.6 } else { 1.0 };
                self.text_at(x + pad, by, &cell, Some(0), mul);
                x += c;
            }
        }
    }

    fn text_on_path(&mut self, segs: &[Seg], align: u8, offset: f64, s: &str) {
        if s.is_empty() {
            return;
        }
        let lines = flatten(segs, 24);
        let pts: Vec<Pt> = lines.into_iter().flatten().collect();
        if pts.len() < 2 {
            return;
        }
        let mut cum = vec![0.0];
        for (p, q) in pts.iter().zip(pts.iter().skip(1)) {
            cum.push(cum.last().unwrap() + ((q.0 - p.0).powi(2) + (q.1 - p.1).powi(2)).sqrt());
        }
        let ltot = *cum.last().unwrap();
        let k = self.st.tsize / hershey::CAP;
        let widths: Vec<f64> = s.chars().map(|ch| hershey::text_layout(self.st.font.min(19), &ch.to_string()).0 * k).collect();
        let wt: f64 = widths.iter().sum();
        let s0 = offset + if align == 0 { 0.0 } else if align == 1 { (ltot - wt) / 2.0 } else { ltot - wt };
        let at = |d: f64| -> (Pt, f64) {
            if d < 0.0 || d > ltot {
                let (p, q, base, e) = if d < 0.0 { (pts[0], pts[1], pts[0], d) } else { (pts[pts.len() - 2], pts[pts.len() - 1], pts[pts.len() - 1], d - ltot) };
                let ang = (q.1 - p.1).atan2(q.0 - p.0);
                return (Pt(base.0 + e * ang.cos(), base.1 + e * ang.sin()), ang);
            }
            for i in 1..cum.len() {
                if cum[i] >= d {
                    let (p, q) = (pts[i - 1], pts[i]);
                    let seg = (cum[i] - cum[i - 1]).max(1e-9);
                    let u = (d - cum[i - 1]) / seg;
                    let ang = (q.1 - p.1).atan2(q.0 - p.0);
                    return (Pt(p.0 + (q.0 - p.0) * u, p.1 + (q.1 - p.1) * u), ang);
                }
            }
            (*pts.last().unwrap(), 0.0)
        };
        let mut out = Vec::new();
        let mut pos = s0;
        for (ch, wch) in s.chars().zip(widths.iter()) {
            let ((cx, cy), ang) = { let (p, a) = at(pos + wch / 2.0); ((p.0, p.1), a) };
            let (ca, sa) = (ang.cos(), ang.sin());
            let (_, strokes) = hershey::text_layout(self.st.font.min(19), &ch.to_string());
            for stroke in strokes {
                if stroke.is_empty() {
                    continue;
                }
                let mut seg = Vec::new();
                for (px, py) in stroke {
                    let (lx, ly) = (px * k - wch / 2.0, py * k);
                    seg.push(Pt(cx + lx * ca - ly * sa, cy + lx * sa + ly * ca));
                }
                out.push(Seg::M(seg[0]));
                for p in seg.iter().skip(1) {
                    out.push(Seg::L(*p));
                }
            }
            pos += wch;
        }
        let saved_cap = self.st.capjoin;
        let saved_dash = self.st.dash.clone();
        let saved_fill = self.st.fill;
        let saved_stroke = self.st.stroke;
        let saved_w = self.st.width;
        self.st.capjoin = 5;
        self.st.dash.clear();
        self.st.fill = 0;
        self.st.stroke = self.st.tcolor;
        let target = (saved_w / 2.0).max(0.5);
        self.st.width = target * 2.0;
        self.shape(out, false, true, false, true);
        self.st.capjoin = saved_cap;
        self.st.dash = saved_dash;
        self.st.fill = saved_fill;
        self.st.stroke = saved_stroke;
        self.st.width = saved_w;
    }

    fn missing_symbol(&mut self, x: f64, y: f64, sc: f64, sid: u64) {
        let saved = self.st.clone();
        self.st.m = mul(self.st.m, [sc / 16.0, 0.0, 0.0, sc / 16.0, x, y]);
        self.st.capjoin = 5;
        self.st.dash.clear();
        self.st.fill = 0;
        self.st.stroke = 0;
        // orange via a temporary slot
        self.slots.insert(250, Slot::C(200, 80, 0, 255));
        self.st.stroke = 251;
        self.st.width = 3.0;
        let bx = vec![
            Seg::M(Pt(-8.0, -8.0)), Seg::L(Pt(8.0, -8.0)), Seg::L(Pt(8.0, 8.0)), Seg::L(Pt(-8.0, 8.0)), Seg::Z,
            Seg::M(Pt(-8.0, -8.0)), Seg::L(Pt(8.0, 8.0)), Seg::M(Pt(8.0, -8.0)), Seg::L(Pt(-8.0, 8.0)),
        ];
        self.shape(bx, false, true, false, true);
        self.st.tsize = 5.0;
        self.st.tcolor = 251;
        self.st.width = 1.0;
        self.text_at(0.0, 14.0, &sid.to_string(), Some(1), 1.0);
        let slots_keep = self.slots.clone();
        self.st = saved;
        self.slots = slots_keep;
    }

    fn qr(&mut self, p: Pt, module: f64, ecc: u8, data: &str) {
        use qrcode::{Color, EcLevel, QrCode};
        let level = match ecc & 3 {
            0 => EcLevel::L,
            1 => EcLevel::M,
            2 => EcLevel::Q,
            _ => EcLevel::H,
        };
        let Ok(code) = QrCode::with_error_correction_level(data.as_bytes(), level) else {
            self.note_once("QR data could not be encoded");
            return;
        };
        let n = code.width();
        let dark = if self.st.fill == 0 { 1 } else { self.st.fill };
        let saved = self.st.fill;
        self.st.fill = 2;
        self.st.stroke = 0;
        self.shape(rrect_segs(p.0 - 4.0 * module, p.1 - 4.0 * module, (n as f64 + 8.0) * module, (n as f64 + 8.0) * module, 0.0), true, false, false, false);
        self.st.fill = dark;
        let mut segs = Vec::new();
        for r in 0..n {
            let mut c = 0;
            while c < n {
                if code[(c, r)] == Color::Dark {
                    let mut c1 = c;
                    while c1 < n && code[(c1, r)] == Color::Dark {
                        c1 += 1;
                    }
                    segs.extend(rrect_segs(p.0 + c as f64 * module, p.1 + r as f64 * module, (c1 - c) as f64 * module, module, 0.0));
                    c = c1;
                } else {
                    c += 1;
                }
            }
        }
        self.shape(segs, true, false, false, false);
        self.st.fill = saved;
    }

    fn widget(&mut self, kind:u64, p:Pt, opts:&Value) {
        let saved=self.st.clone();
        let angle=opts["rot"].as_f64().unwrap_or(0.0)*std::f64::consts::TAU/1024.0;
        let (s,c)=angle.sin_cos();
        self.st.m=mul(self.st.m,[c,s,-s,c,p.0,p.1]);
        let w=opts["size"].get(0).and_then(Value::as_f64).or_else(||opts["size"].as_f64()).unwrap_or(64.0);
        let h=opts["size"].get(1).and_then(Value::as_f64).unwrap_or(w);
        if matches!(kind,2|3|5|6) {
            let r=w.min(h)/2.0;
            let pt=|t:f64,k:f64| Pt(w/2.0+t.sin()*r*k,h/2.0-t.cos()*r*k);
            self.shape(ellipse_segs(w/2.0,h/2.0,r,r),false,true,false,false);
            let count=opts["points"].as_u64().unwrap_or(if kind==6 {12} else {16}).clamp(1,64);
            for i in 0..count {
                let t=std::f64::consts::TAU*i as f64/count as f64;
                self.shape(vec![Seg::M(pt(t,0.85)),Seg::L(pt(t,1.0))],false,true,false,true);
            }
            let t=match kind {
                6=>nf(&opts["time"])*std::f64::consts::TAU/720.0,
                5=>{
                    let lo=opts["minimum"].as_f64().unwrap_or(0.0);
                    let hi=opts["maximum"].as_f64().unwrap_or(100.);
                    ((opts["value"].as_f64().unwrap_or(lo)-lo)/(hi-lo).max(1.)-0.5)*std::f64::consts::PI
                },
                _=>0.
            };
            self.shape(vec![Seg::M(pt(0.,0.)),Seg::L(pt(t,0.8))],false,true,false,true);
            if kind==6 {
                self.shape(vec![Seg::M(pt(0.,0.)),Seg::L(pt(t*12.,0.95))],false,true,false,true);
            }
        } else {
            self.shape(rrect_segs(0.,0.,w,h,nf(&opts["radius"])),false,true,false,false);
            if kind==14 {self.shape(rrect_segs(0.,0.,w*nf(&opts["value"]).clamp(0.,100.)/100.,h,0.),true,true,false,false);}
            let label=format!("PRIM {kind}");
            self.text_at(w/2.,h*0.65,opts["text"].as_str().unwrap_or(&label),Some(1),1.);
        }
        self.st=saved;
    }

    fn chart(&mut self, pos: Pt, w: f64, h: f64, did: u64, style: u8, unit:u64) {
        let Some(ds) = self.datasets.get(&did).cloned() else { return };
        let attrs = ds.get(2).and_then(|v| v.as_array()).cloned().unwrap_or_default();
        let series = ds.get(3).and_then(|v| v.as_array()).cloned().unwrap_or_default();
        let attr = |key: u64| attrs.iter().find(|p| nu(&p[0]) == key);
        let yexp = 10f64.powi(attr(10).map(|p| ni(&p[1]) as i32).unwrap_or(0));
        let mut vals = Vec::new();
        let mut parsed: Vec<(String, Vec<f64>)> = Vec::new();
        for s in &series {
            let name = s.get(0).and_then(|v| v.as_str()).unwrap_or("").to_string();
            let vs: Vec<f64> = s.get(1).and_then(|v| v.as_array()).map(|a| a.iter().map(nf).collect()).unwrap_or_default();
            for v in &vs {
                vals.push(*v * yexp);
            }
            parsed.push((name, vs));
        }
        if vals.is_empty() || w <= 0.0 || h <= 0.0 {
            return;
        }
        let mut lo = vals.iter().cloned().fold(f64::MAX, f64::min);
        let mut hi = vals.iter().cloned().fold(f64::MIN, f64::max);
        if style & 15 == 1 {
            lo = lo.min(0.0);
        }
        if hi == lo {
            hi = lo + 1.0;
        }
        let n = parsed.iter().map(|(_, s)| s.len()).max().unwrap_or(1).max(1);
        let (x, y) = (pos.0, pos.1);
        let saved = self.st.clone();
        self.st.fill = 0;
        self.st.stroke = 1;
        self.st.width = 2.0;
        self.shape(rrect_segs(x, y, w, h, 0.0), false, true, false, false);
        let tsize = (h / 12.0).clamp(6.0, 10.0);
        self.st.tsize = tsize;
        self.st.tcolor = 1;
        self.st.width = 1.0;
        if style & 16 != 0 {
            self.st.stroke = 4;
            self.st.width = 1.0;
            for i in 1..4 {
                let gy = y + h * i as f64 / 4.0;
                self.shape(vec![Seg::M(Pt(x, gy)), Seg::L(Pt(x + w, gy))], false, true, false, true);
            }
            self.st.stroke = 1;
        }
        let label=|v| match crate::units::symbol(unit) {Some(s)=>format!("{} {s}",format_g(v)),None=>format_g(v)};
        self.text_at(x - 2.0, y + tsize, &label(hi), Some(2), 1.0);
        self.text_at(x - 2.0, y + h, &label(lo), Some(2), 1.0);
        if let Some(title) = attr(1).and_then(|p| p[1].as_str()) {
            if !title.is_empty() {
                self.st.tsize = tsize + 2.0;
                self.text_at(x + w / 2.0, y - 4.0, title, Some(1), 1.0);
                self.st.tsize = tsize;
            }
        }
        if let Some(xlabel) = attr(3).and_then(|p| p[1].as_str()) {
            if !xlabel.is_empty() {
                self.text_at(x + w / 2.0, y + h + tsize + 3.0, xlabel, Some(1), 1.0);
            }
        }
        let colors: [(u8, u8, u8); 6] = [(31, 119, 180), (214, 39, 40), (44, 160, 44), (255, 127, 14), (148, 103, 189), (140, 86, 75)];
        let x_of = |i: usize| {
            if style & 15 == 1 {
                x + w * (i as f64 + 0.5) / n as f64
            } else {
                x + w * i as f64 / (n as f64 - 1.0).max(1.0)
            }
        };
        let y_of = |v: f64| y + h - (v - lo) / (hi - lo) * h;
        for (si, (name, s)) in parsed.iter().enumerate() {
            let col = colors[si % colors.len()];
            self.slots.insert(220 + si as u64, Slot::C(col.0, col.1, col.2, 255));
            let paint = 221 + si as u64;
            if style & 15 == 1 {
                let bw = w / n as f64 / (parsed.len() as f64 + 1.0);
                self.st.fill = paint;
                self.st.stroke = 0;
                for (i, v) in s.iter().enumerate() {
                    let bx = x_of(i) - w / n as f64 / 2.0 + bw * (si as f64 + 0.5);
                    let top = y_of(v * yexp);
                    self.shape(rrect_segs(bx, top, bw, y_of(lo) - top, 0.0), true, false, false, false);
                }
            } else if style & 15 == 2 {
                self.st.fill = paint;
                self.st.stroke = 0;
                for (i, v) in s.iter().enumerate() {
                    let p = Pt(x_of(i), y_of(v * yexp));
                    self.shape(ellipse_segs(p.0, p.1, 1.6, 1.6), true, false, false, false);
                }
            } else {
                let pts: Vec<Pt> = s.iter().enumerate().map(|(i, v)| Pt(x_of(i), y_of(v * yexp))).collect();
                if pts.len() >= 2 {
                    let mut segs = vec![Seg::M(pts[0])];
                    segs.extend(pts.iter().skip(1).map(|p| Seg::L(*p)));
                    self.st.fill = 0;
                    self.st.stroke = paint;
                    self.st.width = 2.4;
                    self.st.capjoin = 5;
                    self.st.dash.clear();
                    self.shape(segs, false, true, false, true);
                }
            }
            self.st.fill = paint;
            self.st.stroke = 0;
            self.st.width = 1.0;
            self.shape(rrect_segs(x + 4.0, y + 4.0 + si as f64 * (tsize + 3.0), 8.0, tsize - 2.0, 0.0), true, false, false, false);
            self.st.tsize = tsize;
            self.st.tcolor = 1;
            self.text_at(x + 15.0, y + 2.0 + (si as f64 + 1.0) * (tsize + 3.0) - 3.0, name, Some(0), 1.0);
        }
        let slots = self.slots.clone();
        self.st = saved;
        self.slots = slots;
    }

    fn groundtrack(&mut self, oid: u64, start: i64, dur: i64, step: i64) {
        let Some(orb) = self.orbits.get(&oid).cloned() else { return };
        // SGP4 is slow. A real pass is a few hundred points; cap the points one picture may ask for.
        let want = (dur.max(0) as f64 * 60.0 / step.max(1) as f64) as u64 + 1;
        if want > self.track_points_left || want > 20_000 {
            self.note_once("a satellite ground track asks for more points than the viewer computes; it is not drawn");
            return;
        }
        self.track_points_left -= want;
        let tr = crate::track::ground_track(&orb, start, dur, step);
        let Some(mv) = self.st.map.clone() else { return };
        let mut segs = Vec::new();
        let mut prev: Option<f64> = None;
        for (la, lo) in &tr {
            let p = self.project(&mv, *la, *lo);
            if prev.is_none_or(|q| (lo - q).abs() > 180.0) {
                segs.push(Seg::M(p));
            } else {
                segs.push(Seg::L(p));
            }
            prev = Some(*lo);
        }
        self.shape(segs, false, true, false, true);
        if let Some((la, lo)) = tr.first() {
            let p = self.project(&mv, *la, *lo);
            let saved = self.st.fill;
            self.st.fill = if self.st.stroke == 0 { 1 } else { self.st.stroke };
            self.shape(ellipse_segs(p.0, p.1, 3.5, 3.5), true, true, false, false);
            self.st.fill = saved;
            let name = orb.as_array().and_then(|a| a.last()).and_then(|v| v.as_str()).unwrap_or("");
            if !name.is_empty() {
                self.text_at(p.0 + 6.0, p.1 - 4.0, name, Some(0), 1.0);
            }
        }
    }

    fn image(&mut self, p: Pt, w: f64, h: f64, codec: u8, data: &Value) {
        if self.st.hidden || w <= 0.0 || h <= 0.0 {
            return;
        }
        let bytes = hex_of(data);
        if bytes.is_empty() {
            return;
        }
        let mime = match codec {
            2 => "image/jpeg",
            3 => "image/webp",
            4 => "image/avif",
            _ => "image/png",
        };
        self.rasters.push(Raster {
            m: self.st.m,
            x: p.0,
            y: p.1,
            w,
            h,
            mime: mime.into(),
            data: bytes,
            clips: self.st.clips.clone(),
        });
    }

    fn mapview(&mut self, a: &[Value]) {
        let p = npt(&a[1]);
        let (w, h) = (nf(&a[2]), nf(&a[3]));
        let mv = Mv {
            x: p.0, y: p.1, w, h,
            la0: nf(&a[4]) / 1e5, lo0: nf(&a[5]) / 1e5, la1: nf(&a[6]) / 1e5, lo1: nf(&a[7]) / 1e5,
            proj: nu(&a[8]) as u8,
        };
        let basemap = nu(&a[9]);
        self.labels.clear();
        self.reference_cities.clear();
        self.reference_text.clear();
        self.st.map = Some(mv.clone());
        self.st.map_outer = self.st.clips.clone();
        let frame = if mv.proj == 2 {
            ellipse_segs(p.0 + w / 2.0, p.1 + h / 2.0, w.min(h) / 2.0, w.min(h) / 2.0)
        } else {
            rrect_segs(p.0, p.1, w, h, 0.0)
        };
        let clip = (tf_segs(self.st.m, &frame), false);
        self.st.clips.push(clip);
        let bm = basemap & 15;
        let valid_extent = match mv.proj {
            0 | 1 => mv.la0 != mv.la1 && mv.lo0 != mv.lo1,
            2 => mv.la1 > 0.,
            _ => false,
        };
        let interactive = self.local_maps && !self.st.hidden && mv.w > 0. && mv.h > 0. && valid_extent;
        let saved = interactive.then(|| (self.mark.clone(), self.st.clone(), self.slots.clone()));
        if interactive {
            self.mark = Some(format!("map-base-{}", self.tile_plans.len()));
        }
        if interactive || bm == 2 || (mv.proj == 2 && bm == 0) {
            let saved_f = self.st.fill;
            let saved_s = self.st.stroke;
            self.slots.insert(248, Slot::C(if interactive || bm == 2 { 214 } else { 246 }, if interactive || bm == 2 { 232 } else { 244 }, if interactive || bm == 2 { 246 } else { 236 }, 255));
            self.st.fill = 249;
            self.st.stroke = 0;
            self.shape(frame.clone(), true, false, false, false);
            self.st.fill = saved_f;
            self.st.stroke = saved_s;
        }
        if let Some((mark, state, slots)) = saved {
            crate::nebase::draw(self);
            let bbox = [mv.lo0.min(mv.lo1), mv.la0.min(mv.la1), mv.lo0.max(mv.lo1), mv.la0.max(mv.la1)];
            self.mark = Some(format!("map-guides-{}", self.tile_plans.len()));
            crate::map_context::draw(self, &mv, bbox);
            let mut plan = crate::tiles::plan(&mv, "usgs-topo");
            plan["matrix"] = json!(self.st.m);
            self.tile_plans.push(plan);
            self.mark = mark;
            self.st = state;
            self.slots = slots;
            self.labels.clear();
        } else if bm == 2 {
            crate::nebase::draw(self);
        } else if bm == 1 {
            // The receiver chooses the source. Tests and an offline shell keep the labelled
            // placeholders; the web shell fetches `tiles` and covers those placeholders.
            let plan = crate::tiles::plan(&mv, "usgs-topo");
            if let Some(credit) = plan.get("credit").and_then(|v| v.as_str()) {
                self.attributions.push((self.st.m, mv.clone(), credit.to_string(), self.st.clips.clone()));
            }
            self.tile_plans.push(plan);
            self.osm_placeholders(&mv);
        }
        if basemap & 16 != 0 {
            self.graticule(&mv);
        }
        if basemap & 32 == 0 {
            let saved_f = self.st.fill;
            self.st.fill = 0;
            self.shape(frame, false, true, false, false);
            self.st.fill = saved_f;
        }
    }

    fn land(&mut self) {
        let ops = land_ops();
        let saved_f = self.st.fill;
        let saved_s = self.st.stroke;
        let saved_w = self.st.width;
        self.slots.insert(246, Slot::C(221, 234, 200, 255));
        self.slots.insert(247, Slot::C(150, 160, 140, 255));
        self.st.fill = 247;
        self.st.stroke = 248;
        self.st.width = 1.0;
        for op in ops {
            if op[0].as_str() == Some("GEOPATH") {
                self.geopath(nu(&op[1]) as u8, &op[2], Some((247, 248)));
            }
        }
        self.st.fill = saved_f;
        self.st.stroke = saved_s;
        self.st.width = saved_w;
    }

    pub(crate) fn geopath(&mut self, flags: u8, gl: &Value, paint: Option<(u64, u64)>) {
        let Some(mv) = self.st.map.clone() else { return };
        let pts = gl.get(1).and_then(|v| v.as_array()).cloned().unwrap_or_default();
        let dp: Vec<Pt> = pts.iter().map(|p| self.project(&mv, nf(&p[0]) / 1e5, nf(&p[1]) / 1e5)).collect();
        if dp.len() < 2 {
            return;
        }
        let closed = flags & 1 != 0;
        if let Some((f, s)) = paint {
            let saved_f = self.st.fill;
            let saved_s = self.st.stroke;
            self.st.fill = f;
            self.st.stroke = s;
            self.shape(self.poly(&dp, closed), true, true, false, !closed);
            self.st.fill = saved_f;
            self.st.stroke = saved_s;
        } else {
            self.shape(self.poly(&dp, closed), flags & 2 != 0, true, false, !closed);
        }
    }

    pub(crate) fn geomark(&mut self, lat: f64, lon: f64, sym: u64, label: &str) {
        let Some(mv) = self.st.map.clone() else { return };
        let p = self.project(&mv, lat / 1e5, lon / 1e5);
        if sym != 0 && self.syms.contains_key(&sym) {
            let body = self.syms.get(&sym).cloned().unwrap();
            let saved = self.st.clone();
            self.st.m = mul(self.st.m, [0.25, 0.0, 0.0, 0.25, p.0, p.1]);
            self.exec(&body);
            self.st = saved;
        } else {
            let saved_f = self.st.fill;
            self.st.fill = if self.st.stroke == 0 { 1 } else { self.st.stroke };
            self.shape(ellipse_segs(p.0, p.1, 2.5, 2.5), true, true, false, false);
            self.st.fill = saved_f;
        }
        self.reserve_map_box(p.0 - 4.0, p.1 - 4.0, 8.0, 8.0);
        if !label.is_empty() {
            let py = p.1 + self.st.tsize / 2.0 - 1.0;
            self.map_label(p.0, p.1, label, p.0 + 5.0, py);
        }
    }

    pub(crate) fn project(&self, mv: &Mv, lat: f64, lon: f64) -> Pt {
        if mv.proj == 2 {
            crate::maps::project_aeqd(mv, lat, lon)
        } else {
            let px = mv.x + (lon - mv.lo0) / (mv.lo1 - mv.lo0) * mv.w;
            let py = if mv.proj == 1 {
                let m = |la: f64| (std::f64::consts::FRAC_PI_4 + la.to_radians().clamp(-85.05_f64.to_radians(), 85.05_f64.to_radians()) / 2.0).tan().ln();
                mv.y + (m(mv.la0) - m(lat)) / (m(mv.la0) - m(mv.la1)) * mv.h
            } else {
                mv.y + (mv.la0 - lat) / (mv.la0 - mv.la1) * mv.h
            };
            Pt(px, py)
        }
    }

    fn graticule(&mut self, mv: &Mv) {
        let span = (mv.lo1 - mv.lo0).abs().max((mv.la0 - mv.la1).abs());
        let step = if span > 60.0 { 30.0 } else if span > 15.0 { 10.0 } else { 1.0 };
        let saved = self.st.clone();
        self.st.fill = 0;
        self.st.stroke = 4;
        self.st.width = 1.0;
        // A damaged extent (NaN, or hundreds of thousands of degrees) would loop for ever.
        if span.is_finite() && span / step > 400.0 {
            self.st = saved;
            return;
        }
        if mv.proj != 2 && span.is_finite() {
            let mut lon = (mv.lo0.min(mv.lo1) / step).ceil() * step;
            let hi = mv.lo0.max(mv.lo1);
            while lon <= hi + 1e-6 {
                let a = self.project(mv, mv.la0, lon);
                let b = self.project(mv, mv.la1, lon);
                self.shape(vec![Seg::M(a), Seg::L(b)], false, true, false, true);
                lon += step;
            }
            let mut lat = (mv.la1.min(mv.la0) / step).ceil() * step;
            let top = mv.la0.max(mv.la1);
            while lat <= top + 1e-6 {
                let a = self.project(mv, lat, mv.lo0);
                let b = self.project(mv, lat, mv.lo1);
                self.shape(vec![Seg::M(a), Seg::L(b)], false, true, false, true);
                lat += step;
            }
        }
        self.st = saved;
    }

    fn osm_placeholders(&mut self, mv: &Mv) {
        let saved = self.st.clone();
        let slots = self.slots.clone();
        self.mark = Some("tileph".into());
        self.slots.insert(244, Slot::C(236, 236, 232, 255));
        self.st.fill = 245;
        self.st.stroke = 0;
        self.st.dash.clear();
        self.shape(rrect_segs(mv.x, mv.y, mv.w, mv.h, 0.0), true, false, false, false);
        let span = (mv.lo1 - mv.lo0).abs().max(1e-6);
        let z = (360.0 * mv.w / (span * 128.0)).log2().round().clamp(0.0, 18.0) as i32;
        let n = 2f64.powi(z);
        let tx = |lon: f64| (lon + 180.0) / 360.0 * n;
        let ty = |lat: f64| {
            let lat = lat.clamp(-85.05, 85.05);
            (1.0 - (std::f64::consts::FRAC_PI_4 + lat.to_radians() / 2.0).tan().ln() / std::f64::consts::PI) / 2.0 * n
        };
        self.st.fill = 0;
        self.st.stroke = 4;
        self.st.width = 1.0;
        self.st.dash = vec![3.0, 3.0];
        self.st.tsize = 7.0;
        self.st.tcolor = 3;
        let i0 = tx(mv.lo0.min(mv.lo1).clamp(-180.0, 180.0)).floor() as i32;
        let i1 = tx(mv.lo0.max(mv.lo1).clamp(-180.0, 180.0)).floor() as i32;
        let j0 = ty(mv.la0.max(mv.la1)).floor() as i32;
        let j1 = ty(mv.la0.min(mv.la1)).floor() as i32;
        // placeholders for at most a 12 x 12 block of tiles; a plan never names more than 40
        let i1 = i1.min(i0.saturating_add(11));
        let (j0, j1) = (j0.min(j1), j0.max(j1).min(j0.min(j1).saturating_add(11)));
        for i in i0..=i1 {
            for j in j0..=j1 {
                let lon_a = i as f64 / n * 360.0 - 180.0;
                let lon_b = (i + 1) as f64 / n * 360.0 - 180.0;
                let lat_a = (std::f64::consts::PI * (1.0 - 2.0 * j as f64 / n)).sinh().atan().to_degrees();
                let lat_b = (std::f64::consts::PI * (1.0 - 2.0 * (j + 1) as f64 / n)).sinh().atan().to_degrees();
                let p = self.project(mv, lat_a, lon_a);
                let q = self.project(mv, lat_b, lon_b);
                self.shape(rrect_segs(p.0.min(q.0), p.1.min(q.1), (q.0 - p.0).abs(), (q.1 - p.1).abs(), 0.0), false, true, false, false);
                let (cx, cy) = ((p.0 + q.0) / 2.0, (p.1 + q.1) / 2.0);
                self.text_at(cx, cy - 2.0, &format!("OSM {z}/{i}/{j}"), Some(1), 1.0);
                self.text_at(cx, cy + 8.0, "placeholder: tile not cached", Some(1), 1.0);
            }
        }
        self.mark = None;
        self.st = saved;
        self.slots = slots;
    }

    /// Paints the credit plates. Only when `RenderOpts::attributions` asks for it: by default the apps
    /// omit them and list the credits on their About screen (ADR 0006, ADR 0012). Every element drawn
    /// here carries the class `scribe-attribution`, so a caller can also find and drop it structurally.
    fn paint_attributions(&mut self) {
        let attrs = self.attributions.clone();
        let mut seen = std::collections::HashSet::new();
        for (m, mv, text, clips) in attrs {
            if !seen.insert(text.clone()) {
                continue;
            }
            let size = 6.5;
            let tw = (text.chars().count() as f64 * size * 0.46 + 8.0).min(mv.w - 6.0).max(12.0);
            let saved = self.st.clone();
            self.st.m = m;
            self.st.clips = clips;
            self.slots.insert(241, Slot::C(255, 255, 255, 215));
            self.st.fill = 242;
            self.st.stroke = 0;
            let mark = self.mark.replace(ATTRIBUTION_CLASS.into());
            self.shape(rrect_segs(mv.x + mv.w - tw - 2.0, mv.y + mv.h - size - 6.0, tw, size + 5.0, 0.0), true, false, false, false);
            self.mark = mark;
            let origin = apply(m, Pt(mv.x + mv.w - tw + 2.0, mv.y + mv.h - 4.0));
            self.tags.push(Tag { x: origin.0, y: origin.1, size, text, fill: "#333".into(), anchor: "start".into(), cls: Some(ATTRIBUTION_CLASS.into()) });
            let slots = self.slots.clone();
            self.st = saved;
            self.slots = slots;
        }
    }

    fn paint_badge(&mut self) {
        let Some(ok) = self.badge else { return };
        let label = if ok { "verified" } else { "unverified" };
        let (r, g, b) = if ok { (20u8, 110, 50) } else { (140, 40, 20) };
        self.slots.insert(239, Slot::C(255, 255, 255, 230));
        self.slots.insert(240, Slot::C(r, g, b, 255));
        let saved = self.st.clone();
        self.st.m = IDENT;
        self.st.clips.clear();
        self.st.fill = 241;
        self.st.stroke = 0;
        self.st.width = 1.0;
        let w = 78.0;
        self.shape(rrect_segs(self.w - w - 8.0, self.h - 22.0, w, 16.0, 3.0), true, false, false, false);
        self.st.tcolor = 2;
        self.st.tsize = 8.0;
        self.st.width = 1.2;
        self.text_at(self.w - w / 2.0 - 8.0, self.h - 10.0, label, Some(1), 1.0);
        let slots = self.slots.clone();
        self.st = saved;
        self.slots = slots;
    }

    fn m3(&mut self, name: &str, a: &[Value]) {
        match name {
            "M3_LATHE" | "M3_EXTRUDE" => {
                let id = nu(&a[1]);
                let seg_or_depth = nf(&a[2]);
                let flags = nu(&a[3]);
                let paint = nu(&a[4]);
                let prof = pts_of(&a[5]);
                if name == "M3_LATHE" {
                    let p: Vec<(f64, f64)> = prof.iter().map(|p| (p.0, p.1)).collect();
                    self.scene.lathe(id, &p, seg_or_depth as usize, flags, paint);
                } else {
                    let p: Vec<(f64, f64)> = prof.iter().map(|p| (p.0, p.1)).collect();
                    self.scene.extrude(id, &p, seg_or_depth, paint);
                }
            }
            "M3_MESH" => self.note_once("M3_MESH is accepted; complex meshes draw when vertices parse"),
            "M3_WIRE" => {
                let id = nu(&a[1]);
                let paint = nu(&a[2]);
                let width = nf(&a[3]);
                let lines = a[4].as_array().cloned().unwrap_or_default();
                let lines: Vec<Vec<(f64, f64, f64)>> = lines.iter().map(|ln| {
                    ln.as_array().unwrap_or(&vec![]).iter().map(|p| (nf(&p[0]), nf(&p[1]), nf(&p[2]))).collect()
                }).collect();
                self.scene.wire(id, paint, width, &lines);
            }
            "M3_PLACE" => {
                let gid = nu(&a[1]);
                let child = nu(&a[2]);
                let pos = (nf(&a[3]), nf(&a[4]), nf(&a[5]));
                let rot = (nf(&a[6]), nf(&a[7]), nf(&a[8]));
                let sc = nf(&a[9]) / 256.0;
                let paint = nu(&a[10]);
                let anim = nu(&a[11]);
                self.scene.place(gid, child, rot, pos, sc, paint, anim);
            }
            "M3_REPEAT" => {
                let gid = nu(&a[1]);
                let child = nu(&a[2]);
                let cnt = nu(&a[3]).min(10_000);
                let (tx, ty, tz) = (nf(&a[4]), nf(&a[5]), nf(&a[6]));
                let (rx, ry, rz) = (nf(&a[7]), nf(&a[8]), nf(&a[9]));
                let paint = nu(&a[10]);
                for i in 0..cnt {
                    let i = i as f64;
                    self.scene.place(gid, child, (rx * i, ry * i, rz * i), (tx * i, ty * i, tz * i), 1.0, paint, 0);
                }
            }
            "M3_CAMERA" => {
                let dist = nf(&a[3]);
                let dist = if self.view_dist_mul > 0.0 { dist * self.view_dist_mul } else { dist };
                self.scene.camera = (nf(&a[1]) + self.view_yaw, nf(&a[2]) + self.view_pitch, dist);
            }
            "M3_LIGHT" => self.scene.light = (nf(&a[1]), nf(&a[2]), nf(&a[3])),
            "M3_DRAW" => self.draw3d(nu(&a[1]), npt(&a[2]), nf(&a[3]), nu(&a[4])),
            _ => self.note_once(&format!("{name} is not drawn in this build")),
        }
    }

    fn draw3d(&mut self, gid: u64, pos: Pt, sc16: f64, mode: u64) {
        self.d3 = None;
        if self.st.hidden {
            return;
        }
        let sc16 = if self.scene.camera.2 == 0.0 && self.view_dist_mul > 0.0 { sc16 / self.view_dist_mul } else { sc16 };
        self.d3 = Some((self.st.rot3, pos.0, pos.1, sc16 / 16.0));
        let tick = self.t * 100.0;
        let tracks = &self.tracks;
        let prims = self.scene.project(gid, self.st.rot3, |oid| {
            let val = |p: u64| tracks.get(&oid).and_then(|m| m.get(&p)).map(|(e, k)| crate::maps::ease(*e, k, tick)).unwrap_or(0.0);
            (val(6), val(7), val(8))
        }, pos.0, pos.1, sc16 / 16.0);
        let alpha = self.st.alpha / 255.0;
        for (face, pts, paint, extra, _) in prims {
            let col = self.color_of(paint);
            if pts.len() < 2 {
                continue;
            }
            let mut segs = vec![Seg::M(pts[0])];
            for p in pts.iter().skip(1) {
                segs.push(Seg::L(*p));
            }
            if face {
                segs.push(Seg::Z);
                let sh = if mode & 1 != 0 { extra } else { 1.0 };
                let fc = ( (col.0 as f64 * sh) as u8, (col.1 as f64 * sh) as u8, (col.2 as f64 * sh) as u8, (col.3 as f64 * alpha) as u8 );
                let ec = ( (col.0 as f64 * sh * 0.55) as u8, (col.1 as f64 * sh * 0.55) as u8, (col.2 as f64 * sh * 0.55) as u8, (255.0 * alpha) as u8 );
                let saved = self.st.clone();
                self.st.m = IDENT;
                self.st.capjoin = 5;
                self.st.dash.clear();
                self.slots.insert(240, Slot::C(fc.0, fc.1, fc.2, fc.3));
                self.slots.insert(241, Slot::C(ec.0, ec.1, ec.2, ec.3));
                if mode & 1 != 0 {
                    self.st.fill = 241;
                    self.st.stroke = if mode & 2 != 0 { 242 } else { 241 };
                    self.st.width = if mode & 2 != 0 { 0.8 } else { 0.6 };
                    self.shape(segs, true, true, false, false);
                } else {
                    self.st.fill = 0;
                    self.st.stroke = 242;
                    self.st.width = 1.2;
                    self.shape(segs, false, true, false, true);
                }
                let slots = self.slots.clone();
                self.st = saved;
                self.slots = slots;
            } else {
                let saved = self.st.clone();
                self.st.m = IDENT;
                self.st.capjoin = 5;
                self.st.dash.clear();
                self.slots.insert(240, Slot::C(col.0, col.1, col.2, (col.3 as f64 * alpha) as u8));
                self.st.fill = 0;
                self.st.stroke = 241;
                self.st.width = (extra).max(1.0);
                self.shape(segs, false, true, false, true);
                let slots = self.slots.clone();
                self.st = saved;
                self.slots = slots;
            }
        }
    }

    fn banner(&mut self, lines: &[String]) {
        if lines.is_empty() {
            return;
        }
        let saved = self.st.clone();
        self.st = St::fresh();
        self.st.clips.clear();
        let tsize = 9.0;
        let pad = 6.0;
        let gap = 4.0;
        self.st.tsize = tsize;
        let max_w = (self.w - pad * 2.0).max(40.0);
        let mut wrapped = Vec::new();
        for msg in lines {
            let mut cur = String::new();
            for w in msg.split_whitespace() {
                let trial = if cur.is_empty() { w.to_string() } else { format!("{cur} {w}") };
                let (_, tw) = hershey::place(0, &trial, 0.0, 0.0, tsize, 0);
                if tw > max_w && !cur.is_empty() {
                    wrapped.push(std::mem::take(&mut cur));
                    cur = w.to_string();
                } else {
                    cur = trial;
                }
            }
            if !cur.is_empty() {
                wrapped.push(cur);
            }
        }
        if wrapped.is_empty() {
            self.st = saved;
            return;
        }
        let bar_h = pad * 2.0 + wrapped.len() as f64 * tsize + (wrapped.len().saturating_sub(1) as f64) * gap;
        self.slots.insert(242, Slot::C(140, 28, 8, 230));
        self.st.fill = 243;
        self.st.stroke = 0;
        self.shape(rrect_segs(0.0, 0.0, self.w, bar_h, 0.0), true, false, false, false);
        self.st.tcolor = 0;
        self.slots.insert(243, Slot::C(255, 245, 230, 255));
        self.st.tcolor = 244;
        self.st.width = 1.5;
        let mut y = pad + tsize;
        for msg in &wrapped {
            self.text_at(pad, y, msg, Some(0), 1.0);
            y += tsize + gap;
        }
        let slots = self.slots.clone();
        self.st = saved;
        self.slots = slots;
    }
}

pub(crate) fn land_ops() -> &'static Vec<Value> {
    use std::sync::OnceLock;
    static L: OnceLock<Vec<Value>> = OnceLock::new();
    L.get_or_init(|| {
        let bytes = include_bytes!("../../../scribe/lib/ne110_land.sbrd");
        let doc = decode::decode(bytes, Policy::BestEffort).map(|d| d.value).unwrap_or(json!({}));
        let mut ops = Vec::new();
        if let Some(chunks) = doc["chunks"].as_array() {
            for c in chunks {
                if let Some(o) = c["ops"].as_array() {
                    for op in o {
                        if op[0].as_str() == Some("GEOPATH") {
                            ops.push(op.clone());
                        }
                    }
                }
            }
        }
        ops
    })
}

fn to_svg(w: i32, h: i32, cmds: &[Cmd], patterns: &HashMap<u64, (f64, f64, Vec<Cmd>)>, rasters: &[Raster], tags: &[Tag]) -> String {
    let mut defs = String::new();
    let mut body = String::new();
    let mut gid = 0u32;
    for (slot, (tw, th, cmds)) in patterns {
        let mut inner = String::new();
        for c in cmds {
            let fill = paint_attr(&c.fill, &mut defs, &mut gid, true, patterns);
            let stroke = paint_attr(&c.stroke, &mut defs, &mut gid, false, patterns);
            let (cap, join) = capjoin(c.capjoin);
            let sw = if c.stroke.is_some() { format!(" stroke-width=\"{}\"", fmt(c.width.max(0.5))) } else { String::new() };
            inner.push_str(&format!("<path d=\"{}\"{fill}{stroke}{sw} stroke-linecap=\"{cap}\" stroke-linejoin=\"{join}\"/>", path_d(&c.segs)));
        }
        defs.push_str(&format!(
            "<pattern id=\"pat{slot}\" width=\"{}\" height=\"{}\" patternUnits=\"userSpaceOnUse\">{inner}</pattern>",
            fmt(*tw), fmt(*th)
        ));
    }
    let mut cid = 0u32;
    for c in cmds {
        if c.segs.is_empty() { continue; }
        let mut clip_attr = String::new();
        if !c.clips.is_empty() {
            // one clip path per stacked clip, nested via clip-path
            let mut prev = String::new();
            for (segs, eo) in &c.clips {
                let id = format!("c{cid}");
                cid += 1;
                let rule = if *eo { "evenodd" } else { "nonzero" };
                let extra = if prev.is_empty() { String::new() } else { format!(" clip-path=\"url(#{prev})\"") };
                defs.push_str(&format!("<clipPath id=\"{id}\"{extra}><path d=\"{}\" clip-rule=\"{rule}\"/></clipPath>", path_d(segs)));
                prev = id;
            }
            clip_attr = format!(" clip-path=\"url(#{prev})\"");
        }
        let fill = paint_attr(&c.fill, &mut defs, &mut gid, true, patterns);
        let stroke = paint_attr(&c.stroke, &mut defs, &mut gid, false, patterns);
        let (cap, join) = capjoin(c.capjoin);
        let dash = if c.dash.is_empty() { String::new() } else { format!(" stroke-dasharray=\"{}\" stroke-dashoffset=\"{}\"", c.dash.iter().map(|d| fmt(*d)).collect::<Vec<_>>().join(" "), fmt(c.dashoff)) };
        let rule = if c.evenodd { " fill-rule=\"evenodd\"" } else { "" };
        let sw = if c.stroke.is_some() { format!(" stroke-width=\"{}\"", fmt(c.width.max(0.5))) } else { String::new() };
        let class = c.cls.as_ref().map(|s| format!(" class=\"{s}\"")).unwrap_or_default();
        body.push_str(&format!("<path d=\"{}\"{fill}{stroke}{sw} stroke-linecap=\"{cap}\" stroke-linejoin=\"{join}\"{dash}{rule}{clip_attr}{class}/>", path_d(&c.segs)));
    }
    let mut under = String::new();
    for (i, im) in rasters.iter().enumerate() {
        let b64 = b64(&im.data);
        let (a, b, c, d, e, f) = (im.m[0], im.m[1], im.m[2], im.m[3], im.m[4], im.m[5]);
        under.push_str(&format!(
            "<image transform=\"matrix({} {} {} {} {} {})\" x=\"{}\" y=\"{}\" width=\"{}\" height=\"{}\" href=\"data:{};base64,{b64}\"/>",
            fmt(a), fmt(b), fmt(c), fmt(d), fmt(e), fmt(f), fmt(im.x), fmt(im.y), fmt(im.w), fmt(im.h), im.mime
        ));
        let _ = i;
    }
    let mut over = String::new();
    for t in tags {
        let class = t.cls.as_ref().map(|s| format!(" class=\"{s}\"")).unwrap_or_default();
        over.push_str(&format!(
            "<text x=\"{}\" y=\"{}\" font-family=\"sans-serif\" font-size=\"{}\" fill=\"{}\" text-anchor=\"{}\"{class}>{}</text>",
            fmt(t.x), fmt(t.y), fmt(t.size), t.fill, t.anchor, xml_escape(&t.text)
        ));
    }
    format!(
        "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"{w}\" height=\"{h}\" viewBox=\"0 0 {w} {h}\"><rect width=\"100%\" height=\"100%\" fill=\"#fff\"/><defs>{defs}</defs>{under}{body}{over}</svg>"
    )
}

fn fmt(v: f64) -> String {
    if v.abs() < 1e-6 { return "0".into(); }
    let s = format!("{v:.3}");
    s.trim_end_matches('0').trim_end_matches('.').to_string()
}

fn path_d(segs: &[Seg]) -> String {
    let mut s = String::new();
    for seg in segs {
        match *seg {
            Seg::M(p) => s.push_str(&format!("M{} {}", fmt(p.0), fmt(p.1))),
            Seg::L(p) => s.push_str(&format!("L{} {}", fmt(p.0), fmt(p.1))),
            Seg::C(a, b, c) => s.push_str(&format!("C{} {} {} {} {} {}", fmt(a.0), fmt(a.1), fmt(b.0), fmt(b.1), fmt(c.0), fmt(c.1))),
            Seg::Q(a, b) => s.push_str(&format!("Q{} {} {} {}", fmt(a.0), fmt(a.1), fmt(b.0), fmt(b.1))),
            Seg::Z => s.push('Z'),
        }
    }
    s
}

fn capjoin(v: u8) -> (&'static str, &'static str) {
    let cap = match v & 3 { 1 => "round", 2 => "square", _ => "butt" };
    let join = match (v >> 2) & 3 { 1 => "round", 2 => "bevel", _ => "miter" };
    (cap, join)
}

fn rgba(c: (u8, u8, u8, u8)) -> String {
    if c.3 == 255 {
        format!("#{:02x}{:02x}{:02x}", c.0, c.1, c.2)
    } else {
        format!("rgba({},{},{},{:.4})", c.0, c.1, c.2, c.3 as f64 / 255.0)
    }
}

fn paint_attr(p: &Option<Paint>, defs: &mut String, gid: &mut u32, fill: bool, patterns: &HashMap<u64, (f64, f64, Vec<Cmd>)>) -> String {
    let attr = if fill { "fill" } else { "stroke" };
    match p {
        None => format!(" {attr}=\"none\""),
        Some(Paint::Solid(r, g, b, a)) => format!(" {attr}=\"{}\"", rgba((*r, *g, *b, *a))),
        Some(Paint::Lin { a, b, stops }) => {
            let id = format!("g{gid}");
            *gid += 1;
            let mut st = String::new();
            for (o, c) in stops {
                st.push_str(&format!("<stop offset=\"{}\" stop-color=\"{}\"/>", fmt(*o), rgba(*c)));
            }
            defs.push_str(&format!(
                "<linearGradient id=\"{id}\" gradientUnits=\"userSpaceOnUse\" x1=\"{}\" y1=\"{}\" x2=\"{}\" y2=\"{}\">{st}</linearGradient>",
                fmt(a.0), fmt(a.1), fmt(b.0), fmt(b.1)
            ));
            format!(" {attr}=\"url(#{id})\"")
        }
        Some(Paint::Rad { c, r, stops }) => {
            let id = format!("g{gid}");
            *gid += 1;
            let mut st = String::new();
            for (o, col) in stops {
                st.push_str(&format!("<stop offset=\"{}\" stop-color=\"{}\"/>", fmt(*o), rgba(*col)));
            }
            defs.push_str(&format!(
                "<radialGradient id=\"{id}\" gradientUnits=\"userSpaceOnUse\" cx=\"{}\" cy=\"{}\" r=\"{}\">{st}</radialGradient>",
                fmt(c.0), fmt(c.1), fmt((*r).max(0.01))
            ));
            format!(" {attr}=\"url(#{id})\"")
        }
        Some(Paint::Hatch { style, spacing, width, fg, bg }) => {
            let id = format!("g{gid}");
            *gid += 1;
            let sp = spacing.max(2.0);
            let sw = (width / 2.0).max(0.4);
            let bg = bg.map(rgba).unwrap_or_else(|| "none".into());
            let fg = rgba(*fg);
            let lines = match style {
                1 => format!("<path d=\"M{} 0 V{}\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", fmt(sp / 2.0), fmt(sp)),
                2 => format!("<path d=\"M0 {sp} L{sp} 0 M-{sp} {sp} L{sp} -{sp} M0 {s2} L{s2} 0\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", sp = fmt(sp), s2 = fmt(sp * 2.0)),
                3 => format!("<path d=\"M0 0 L{sp} {sp}\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", sp = fmt(sp)),
                _ => format!("<path d=\"M0 {} H{}\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", fmt(sp / 2.0), fmt(sp)),
            };
            defs.push_str(&format!(
                "<pattern id=\"{id}\" width=\"{sp}\" height=\"{sp}\" patternUnits=\"userSpaceOnUse\"><rect width=\"{sp}\" height=\"{sp}\" fill=\"{bg}\"/>{lines}</pattern>",
                sp = fmt(sp)
            ));
            format!(" {attr}=\"url(#{id})\"")
        }
        Some(Paint::Pat(slot)) => format!(" {attr}=\"url(#pat{slot})\""),
    }
}

fn xml_escape(s: &str) -> String {
    s.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;")
}

fn b64(data: &[u8]) -> String {
    const T: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::new();
    for chunk in data.chunks(3) {
        let mut n = (chunk[0] as u32) << 16;
        if chunk.len() > 1 { n |= (chunk[1] as u32) << 8; }
        if chunk.len() > 2 { n |= chunk[2] as u32; }
        out.push(T[((n >> 18) & 63) as usize] as char);
        out.push(T[((n >> 12) & 63) as usize] as char);
        out.push(if chunk.len() > 1 { T[((n >> 6) & 63) as usize] as char } else { '=' });
        out.push(if chunk.len() > 2 { T[(n & 63) as usize] as char } else { '=' });
    }
    out
}

fn hex_of(v: &Value) -> Vec<u8> {
    let s = v.get("$hex").and_then(|x| x.as_str()).or_else(|| v.as_str()).unwrap_or("");
    let bytes = s.as_bytes();
    let mut out = Vec::with_capacity(bytes.len() / 2);
    let mut i = 0;
    while i + 1 < bytes.len() {
        let h = |c: u8| match c {
            b'0'..=b'9' => c - b'0',
            b'a'..=b'f' => c - b'a' + 10,
            b'A'..=b'F' => c - b'A' + 10,
            _ => 0,
        };
        out.push((h(bytes[i]) << 4) | h(bytes[i + 1]));
        i += 2;
    }
    out
}

fn format_g(v: f64) -> String {
    let s = format!("{v:.6}");
    let s = s.trim_end_matches('0').trim_end_matches('.');
    if s.is_empty() { "0".into() } else { s.into() }
}

pub fn render_doc(bytes: &[u8], t_sec: f64, page: u32) -> Rendered {
    render_with(bytes, &[], t_sec, page)
}

/// `extra` is another SCRIBE document whose template (`T`) chunks are used when this
/// message only carries field values. A receiver caches templates; the viewer does too.
pub fn render_with(bytes: &[u8], extra: &[u8], t_sec: f64, page: u32) -> Rendered {
    render_with_opts(bytes, extra, t_sec, page, RenderOpts::default())
}

fn tag_schematics(ops: &mut [Value], chunk: usize, ordinal: &mut usize) {
    for op in ops {
        match op[0].as_str() {
            Some("SCHEM") => {
                if op[1].is_object() { op[1]["source"] = json!([chunk, *ordinal]); }
                *ordinal += 1;
            }
            Some(kind @ ("SYMDEF" | "REPEAT")) => {
                let index = if kind == "SYMDEF" { 2 } else { 5 };
                if let Some(body) = op[index].as_array_mut() { tag_schematics(body, chunk, ordinal); }
            }
            _ => {}
        }
    }
}

pub fn render_with_opts(bytes: &[u8], extra: &[u8], t_sec: f64, page: u32, opts: RenderOpts) -> Rendered {
    let doc = match decode::decode(bytes, Policy::BestEffort) {
        Ok(d) => d.value,
        Err(e) => {
            return Rendered {
                svg: format!("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"420\" height=\"80\"><text x=\"8\" y=\"28\" font-family=\"sans-serif\" font-size=\"14\">{e}</text></svg>"),
                width: 420, height: 80, notices: vec![e.to_string()], audio: json!([]), gpx: String::new(),
                spice: String::new(), pages: vec![], timeline: Value::Null, links: json!([]), components: vec![], tiles: json!([]),                 credits: vec![],
                verified: None,
            };
        }
    };
    let mut it = Interp::new(t_sec);
    it.scene.camera.0 += opts.yaw_add;
    it.scene.camera.1 += opts.pitch_add;
    it.local_maps = opts.local_maps;
    it.view_yaw = opts.yaw_add;
    it.view_pitch = opts.pitch_add;
    it.view_dist_mul = opts.distance_mul;
    let mut audio = Vec::new();
    let mut timeline = Value::Null;
    let mut pages = vec![json!({"page": 0, "title": ""})];
    let mut chunks = doc["chunks"].as_array().cloned().unwrap_or_default();
    // Attach source addresses to the renderer's private copy before templates
    // expand. Symbol calls and repeats carry these addresses into each placement.
    for (ci, chunk) in chunks.iter_mut().enumerate() {
        if let Some(ops) = chunk.get_mut("ops").and_then(Value::as_array_mut) {
            tag_schematics(ops, ci, &mut 0);
        }
    }
    let mut extra_notices = Vec::new();
    crate::starter::expand(&mut chunks, &mut extra_notices);
    if !extra.is_empty() {
        if let Ok(ex) = decode::decode(extra, Policy::BestEffort) {
            let have: std::collections::HashSet<u64> = chunks.iter().filter(|c| c["type"].as_str() == Some("T")).map(|c| nu(&c["tid"])).collect();
            if let Some(more) = ex.value["chunks"].as_array() {
                for c in more.iter().filter(|c| c["type"].as_str() == Some("T") && !have.contains(&nu(&c["tid"]))) {
                    chunks.insert(0, c.clone());
                }
            }
        }
    }
    for c in &chunks {
        match c["type"].as_str().unwrap_or("") {
            "A" => {
                for op in c["ops"].as_array().unwrap_or(&vec![]) {
                    match op[0].as_str().unwrap_or("") {
                        "TIMELINE" => timeline = json!({"duration_ms": nu(&op[1]) * 10, "fps": nu(&op[2]), "loop": nu(&op[3]) != 0}),
                        "TRACK" => {
                            let keys = op[4].as_array().map(|k| k.iter().map(|p| (nf(&p[0]), nf(&p[1]))).collect()).unwrap_or_default();
                            it.tracks.entry(nu(&op[1])).or_default().insert(nu(&op[2]), (nu(&op[3]) as u8, keys));
                        }
                        _ => {}
                    }
                }
            }
            "r" => {
                for op in c["ops"].as_array().unwrap_or(&vec![]) {
                    let n = op[0].as_str().unwrap_or("");
                    let id = nu(&op[1]);
                    match n {
                        "WPT" => { it.wpt.insert(id, op.clone()); }
                        "ROUTE" => { it.route.insert(id, op.clone()); }
                        "GTRACK" => { it.track.insert(id, op.clone()); }
                        "AREA" => { it.area.insert(id, op.clone()); }
                        "DATASET" => { it.datasets.insert(id, op.clone()); }
                        "ORBIT" => { it.orbits.insert(id, op.clone()); }
                        _ => {}
                    }
                }
            }
            "u" => audio.push(c["ops"].clone()),
            "G" => pages.push(json!({"page": nu(&c["page"]), "title": c["title"].as_str().unwrap_or("")})),
            "T" => { it.templates.insert(nu(&c["tid"]), c.clone()); }
            "H" => {
                for op in c["ops"].as_array().unwrap_or(&vec![]) {
                    if op[0].as_str() == Some("LAYER") {
                        it.layer_flags.insert(nu(&op[1]), nu(&op[2]));
                    }
                }
            }
            _ => {}
        }
    }
    if let Some(ws) = doc["warnings"].as_array() {
        for w in ws {
            if let Some(s) = w.as_str() {
                it.notices.push(s.to_string());
            }
        }
    }
    let mut cur_page = 0u32;
    for c in &chunks {
        let t = c["type"].as_str().unwrap_or("");
        if t == "G" {
            cur_page = nu(&c["page"]) as u32;
            continue;
        }
        if t == "p" {
            // REF (SPEC 28): this message points at another one. Threads, quotes and the parent's
            // map under an annotation are drawn by the Python reference only for now.
            it.note_once("this message refers to another message (reply, annotation or similar). This viewer shows it on its own, without the thread or the parent's map");
            continue;
        }
        if t == "x" {
            // Data extensions. 65 (equipment), 66 (lexicon) and 67 (template reference) are used by
            // the slot and template machinery. Form records (68) are drawn by the Python reference
            // only for now: say so instead of showing a silently blank page.
            match nu(&c["ext_id"]) {
                65..=67 => {}
                68 => it.note_once("this message carries a form record (ext 68) that this viewer cannot draw yet. Upgrade recommended"),
                n => it.note_once(&format!("this message carries data extension {n} that this viewer does not know. Upgrade recommended")),
            }
            continue;
        }
        if t != "H" && t != "S" && t != "T" && t != "D" && t != "F" && t != "X" {
            continue;
        }
        if t == "X" {
            it.note_once(&format!("chunk 'X' ext {}", nu(&c["ext_id"])));
            continue;
        }
        if t == "D" && cur_page != page {
            continue;
        }
        if t == "D" {
            let pass = nu(&c["pass"]);
            if it.layer_flags.get(&pass).copied().unwrap_or(0) & 1 != 0 {
                continue;
            }
        }
        if t == "H" || t == "F" || t == "T" && false {
            // header canvas from H, or from F's template
        }
        if t == "H" {
            it.begin_canvas(nf(&c["w"]), nf(&c["h"]), nu(&c["bg"]), c["ops"].as_array().unwrap_or(&vec![]));
        } else if t == "S" {
            it.exec(c["ops"].as_array().unwrap_or(&vec![]));
        } else if t == "T" {
            // cached
        } else if t == "D" {
            if let Some(ops)=c["ops"].as_array() {
                if ops.iter().any(|op|matches!(op[0].as_str(),Some("ALT"|"MATH"|"CHARTX"|"DIAGRAM"|"PRIM"))) {
                    it.descriptions.extend(crate::access::descriptions(ops));
                }
            }
            it.st = St::fresh();
            if let Some(mv) = it.st.map.clone() { let _ = mv; }
            it.exec(c["ops"].as_array().unwrap_or(&vec![]));
        } else if t == "F" {
            let tid = nu(&c["tid"]);
            let Some(tmpl) = it.templates.get(&tid).cloned() else {
                it.note_once(&format!("template {tid} is not in this message"));
                continue;
            };
            it.fields = c["values"].as_array().map(|v| v.iter().map(|s| s.as_str().unwrap_or("").to_string()).collect()).unwrap_or_default();
            it.begin_canvas(nf(&tmpl["w"]), nf(&tmpl["h"]), nu(&tmpl["bg"]), tmpl["ops"].as_array().unwrap_or(&vec![]));
            it.exec(tmpl["ops"].as_array().unwrap_or(&vec![]));
        }
    }
    if it.w == 0.0 {
        it.w = 640.0;
        it.h = 96.0;
    }
    // Signatures cover the stream bytes before the r chunk that holds them.
    {
        let starts = crate::sig::r_chunk_starts(bytes);
        let stream = if bytes.len() >= 8 && &bytes[..8] == b"\x89SCRB\r\n\x1a" { &bytes[8..] } else { bytes };
        let mut ri = 0usize;
        let mut any = false;
        let mut ok_all = true;
        for c in &chunks {
            if c["type"].as_str() != Some("r") {
                continue;
            }
            let start = starts.get(ri).copied();
            ri += 1;
            let Some(start) = start else { continue };
            for op in c["ops"].as_array().unwrap_or(&vec![]) {
                if op.get(0).and_then(|v| v.as_str()) != Some("SIG") {
                    continue;
                }
                any = true;
                let key = hex_of(op.get(3).unwrap_or(&Value::Null));
                let sigb = hex_of(op.get(4).unwrap_or(&Value::Null));
                if !crate::sig::verify(&stream[..start], &key, &sigb) {
                    ok_all = false;
                }
            }
        }
        if any {
            it.badge = Some(ok_all);
        }
    }
    // ADR 0006 / 0012: credits are listed by the app, not painted on the card.
    let mut credits: Vec<String> = Vec::new();
    for (_, _, text, _) in &it.attributions {
        if !credits.contains(text) {
            credits.push(text.clone());
        }
    }
    if opts.attributions {
        it.paint_attributions();
    }
    if !opts.hide_badge {
        it.mark = Some("scribe-verification".into());
        it.paint_badge();
        it.mark = None;
    }
    let mut notices = it.notices.clone();
    notices.extend(extra_notices);
    if !it.incomplete.is_empty() {
        notices.push(format!("INCOMPLETE: {}", it.incomplete.join(", ")));
    }
    // dedup
    let mut seen = std::collections::HashSet::new();
    notices.retain(|n| seen.insert(n.clone()));
    if !notices.is_empty() {
        it.mark = Some("scribe-notice".into());
        it.banner(&notices);
        it.mark = None;
    }
    let w = it.w.round().max(1.0) as i32;
    let h = it.h.round().max(1.0) as i32;
    let mut svg = to_svg(w, h, &it.cmds, &it.patterns, &it.rasters, &it.tags);
    if !it.descriptions.is_empty() {
        if let Some(pos)=svg.find('>') {
            svg.insert_str(pos+1,&format!("<desc>{}</desc>",xml_escape(&it.descriptions.join("\n"))));
        }
    }
    let gpx = crate::maps::gpx(&it);
    let mut spice = String::new();
    for c in &chunks {
        if let Some(ops) = c["ops"].as_array() {
            for op in ops {
                if op.get(0).and_then(|v| v.as_str()) == Some("SCHEM") {
                    if let Some(hex) = op.get(1).and_then(|v| v.get("$hex")).and_then(|v| v.as_str()) {
                        spice.push_str(&crate::schem::spice(hex));
                    }
                }
            }
        }
    }
    Rendered {
        svg, width: w, height: h, notices, audio: Value::Array(audio), gpx, spice,
        pages, timeline, links: Value::Array(it.links), components: it.components, tiles: Value::Array(it.tile_plans),
        credits,
        verified: it.badge,
    }
}

impl Interp {
    fn begin_canvas(&mut self, w: f64, h: f64, bg: u64, ops: &[Value]) {
        self.w = w;
        self.h = h;
        for op in ops {
            let n = op[0].as_str().unwrap_or("");
            if matches!(n, "COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "HATCH" | "PATTERN" | "TEXTURE") {
                self.palette(op);
            }
        }
        self.bg = {
            let (r, g, b, _) = self.color_of(bg);
            (r, g, b)
        };
        self.st = St::fresh();
        if let Some(p) = self.paint(bg, IDENT, 255.0) {
            // draw background through a temporary fill
            let saved = self.st.fill;
            // paint() needs a slot; bg is a paint ref. Put the resolved paint by drawing a rect
            // using the bg ref directly.
            self.st.fill = bg;
            self.st.stroke = 0;
            let _ = p;
            self.shape(rrect_segs(0.0, 0.0, w, h, 0.0), true, false, false, false);
            self.st.fill = saved;
        }
    }
}
