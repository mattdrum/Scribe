//! Interpreter: SCRIBE ops to an SVG display list. Geometry follows `scribe/render.py`.

#![deny(clippy::indexing_slicing, clippy::arithmetic_side_effects)]
use crate::casts::{f64_i32, f64_u8};
use crate::decode::{self, Policy};
use crate::geom::*;
use crate::fuel;
mod texture_paint;
mod paintfx;
mod line_style;
#[cfg(test)]
mod outline_tests;
use line_style::{LineState, Outline, Selected};
use crate::lstyle::{geom as linegeom, kinds_a, kinds_b, markers};
use paintfx::Pfx;
use texture_paint::{Bounds, TextureBudget};
use crate::{hershey, outline};
use crate::r3d::Scene;
use serde_json::{json, Value};
use std::borrow::Cow;
use std::cell::RefCell;
use std::collections::{HashMap, HashSet};
use std::rc::Rc;
use std::sync::Arc;

pub(crate) type ClipStack = Option<Arc<Clip>>;

/// Shared immutable clip state. A push adds one node, while commands and
/// saved states retain the same geometry without copying it.
pub(crate) struct Clip {
    parent: ClipStack,
    bounds: Bounds,
    geometry: ClipGeometry,
    depth: usize,
}

enum ClipGeometry {
    Path(Vec<Seg>, bool),
    ReceiverText { text: String, matrix: Mat, origin: Pt, em: f64, anchor: &'static str },
}

const MAX_CLIP_DEPTH: usize = 128;
const DEFAULT_CANVAS: (f64, f64) = (640., 96.);
type ObjectResult = Result<(), Cow<'static, str>>;
const BAD_GEOMETRY: &str = "an object has invalid drawing geometry; it is not drawn";
const BAD_SVG_ELEMENT: &str = "an invalid SVG element was omitted; other elements were exported";
const FORM_TEMPLATE_MISMATCH: &str = "Form template is missing or does not match; this form is not drawn.";

const OMITTED_WARNINGS: &str = "Additional warnings omitted.";
const NOTICE_LIMIT: usize = 16;

// Bound the number inspected as well as the number retained. Duplicates
// can consume the inspection budget before the output list fills.
fn append_notices<'a>(out: &mut Vec<String>, source: impl Iterator<Item = &'a String>) {
    for (index, text) in source.take(NOTICE_LIMIT.saturating_add(1)).enumerate() {
        if index == NOTICE_LIMIT || out.len() >= NOTICE_LIMIT {
            out.truncate(NOTICE_LIMIT.saturating_sub(1));
            out.push(OMITTED_WARNINGS.into());
            break;
        }
        let text = notice_text(text);
        if !out.contains(&text) { out.push(text); }
    }
}

fn omission_label(width: f64, size: f64) -> &'static str {
    [OMITTED_WARNINGS, "More...", "..."].into_iter()
        .find(|label| hershey::advance_width(0, label, size) <= width)
        .unwrap_or("+")
}

fn notice_text(s: &str) -> String {
    if let Some((end, _)) = s.char_indices().nth(256) {
        let mut text = s.get(..end).unwrap_or_default().to_owned();
        text.push('…');
        text
    } else {
        s.to_owned()
    }
}

fn finite_path(segs: &[Seg]) -> bool {
    let point = |p: Pt| p.0.is_finite() && p.1.is_finite();
    segs.iter().all(|seg| match *seg {
        Seg::M(p) | Seg::L(p) => point(p),
        Seg::Q(a, b) => point(a) && point(b),
        Seg::C(a, b, c) => point(a) && point(b) && point(c),
        Seg::Z => true,
    })
}

fn finite_paint(paint: &Option<Paint>) -> bool {
    let point = |p: &Pt| p.0.is_finite() && p.1.is_finite();
    match paint {
        Some(Paint::Lin { a, b, stops }) => point(a) && point(b) && stops.iter().all(|(o, _)| o.is_finite()),
        Some(Paint::Focal { c, f, r, stops }) => point(c) && point(f) && r.is_finite() && stops.iter().all(|(o, _)| o.is_finite()),
        Some(Paint::Rad { c, r, stops }) => point(c) && r.is_finite() && stops.iter().all(|(o, _)| o.is_finite()),
        Some(Paint::Hatch { spacing, width, .. }) => spacing.is_finite() && width.is_finite(),
        Some(Paint::Sections(bands)) => bands.iter().all(|(path, paint)| finite_path(path) && finite_paint(paint)),
        _ => true,
    }
}

fn validate_svg_path(c: &Cmd) -> Result<(), &'static str> {
    if finite_path(&c.segs) && c.width.is_finite() && c.dashoff.is_finite()
        && c.dash.iter().all(|d| d.is_finite() && *d >= 0.0)
        && finite_paint(&c.fill) && finite_paint(&c.stroke) { Ok(()) } else { Err(BAD_SVG_ELEMENT) }
}

fn validate_svg_raster(im: &Raster) -> Result<(), &'static str> {
    if [im.x, im.y, im.w, im.h].into_iter().chain(im.m).all(f64::is_finite)
        && im.w > 0.0 && im.h > 0.0 { Ok(()) } else { Err(BAD_SVG_ELEMENT) }
}

fn xml_char(ch: char) -> bool {
    matches!(ch, '\u{9}' | '\u{a}' | '\u{d}' | '\u{20}'..='\u{d7ff}' | '\u{e000}'..='\u{fffd}' | '\u{10000}'..='\u{10ffff}')
}

fn validate_svg_text(t: &Tag) -> Result<(), &'static str> {
    if [t.x, t.y, t.size].into_iter().all(f64::is_finite) && t.size > 0.0
        && t.text.chars().all(xml_char)
        { Ok(()) } else { Err(BAD_SVG_ELEMENT) }
}

#[deny(clippy::arithmetic_side_effects)]
fn groundtrack_timing(op: &[Value]) -> Option<(i64, i64, i64)> {
    let timing = |i: usize| i64::try_from(nu(op.get(i)?)).ok();
    Some((timing(2)?, timing(3)?, timing(4)?))
}

// Derive a finite, non-zero renderer scale without applying arbitrary powers
// to wire-controlled exponents. This is a display bound, not a parser rule.
#[deny(clippy::arithmetic_side_effects)]
fn chart_scale(exponent: i64) -> Option<f64> {
    let exponent = i32::try_from(exponent).ok()?;
    (-308..=308).contains(&exponent).then(|| 10f64.powi(exponent))
}

/// A finite increasing float grid. At large magnitudes addition can round
/// back to the current value; reject that step rather than spinning.
pub(crate) fn map_steps(start: f64, end: f64, step: f64) -> impl Iterator<Item = f64> {
    std::iter::successors((start.is_finite() && end.is_finite()
        && step.is_finite() && step > 0.0).then_some(start), move |&value| {
        let next = value + step;
        (next.is_finite() && next > value).then_some(next)
    }).take_while(move |&value| value <= end)
}

const PAL: [[u8; 3]; 16] = [
    [0, 0, 0], [255, 255, 255], [128, 128, 128], [192, 192, 192], [255, 0, 0], [128, 0, 0],
    [255, 255, 0], [128, 128, 0], [0, 255, 0], [0, 128, 0], [0, 255, 255], [0, 128, 128],
    [0, 0, 255], [0, 0, 128], [255, 0, 255], [128, 0, 128],
];

/// Pre-admit walks used to copy decoded trees into the renderer's indexes.
fn admit_copy(value: &Value, depth: u32) -> bool {
    if depth == 0 || !fuel::charge(1) { return false; }
    match value {
        Value::String(text) => fuel::charge(text.len()),
        Value::Array(values) => values.iter().all(|v| admit_copy(v, depth.saturating_sub(1))),
        Value::Object(values) => values.iter().all(|(k, v)| {
            fuel::charge(k.len()) && admit_copy(v, depth.saturating_sub(1))
        }),
        _ => true,
    }
}

fn nf(v: &Value) -> f64 {
    v.as_f64().unwrap_or(0.0)
}
fn ni(v: &Value) -> i64 {
    v.as_i64().unwrap_or_default()
}
// Starter theme ink roles, selected by contrast against the document paper.
fn schematic_theme_ink(paper: (u8, u8, u8)) -> (u8, u8, u8) {
    fn lum((r, g, b): (u8, u8, u8)) -> f64 {
        let channel = |v: u8| {
            let c = f64::from(v) / 255.0;
            if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) }
        };
        0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
    }
    let l = lum(paper);
    let contrast = |rgb| (lum(rgb).max(l) + 0.05) / (lum(rgb).min(l) + 0.05);
    let light_ink = (27, 39, 51);
    let dark_ink = (230, 237, 243);
    if contrast(dark_ink) > contrast(light_ink) { dark_ink } else { light_ink }
}
fn nu(v: &Value) -> u64 {
    v.as_u64().unwrap_or_default()
}
fn nbyte(v: &Value) -> u8 {
    u8::try_from(nu(v)).unwrap_or_default()
}
fn npt(v: &Value) -> Pt {
    Pt(nf(&v[0]), nf(&v[1]))
}
#[derive(Clone)]
pub enum Slot {
    C(u8, u8, u8, u8),
    Lin { x1: f64, y1: f64, x2: f64, y2: f64, stops: Arc<[(u8, u64)]> },
    Rad { cx: f64, cy: f64, r: f64, stops: Arc<[(u8, u64)]> },
    Conic { cx: i64, cy: i64, start: i64, stops: Arc<[(u8,u64)]> },
    Hatch { style: u8, angle: Option<i64>, spacing: u64, width: u64, fg: u64, bg: u64 },
    Texture { preset: u64, opts: Arc<Value>, admitted: bool },
    Pat { tw: f64, th: f64, ops: Arc<[Value]> },
}

#[derive(Clone, PartialEq)]
pub(crate) enum Paint {
    Focal { c: Pt, f: Pt, r: f64, stops: Vec<(f64, (u8, u8, u8, u8))> },
    Solid(u8, u8, u8, u8),
    Lin { a: Pt, b: Pt, stops: Vec<(f64, (u8, u8, u8, u8))> },
    Rad { c: Pt, r: f64, stops: Vec<(f64, (u8, u8, u8, u8))> },
    Hatch { style: u8, spacing: f64, width: f64, fg: (u8, u8, u8, u8), bg: Option<(u8, u8, u8, u8)> },
    Texture { x: i32, y: i32, w: u32, h: u32, png: Arc<[u8]> },
    Pat(u64),
    Affine(Box<Paint>, Mat),
    Sections(Vec<(Vec<Seg>, Option<Paint>)>),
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
    pub datum: u8,
}

impl Default for MapOpt {
    fn default() -> Self {
        Self { collide: false, halo: true, units: 0, fmt: 0, sphere: false, magnetic: false, date_days: None, datum: 0 }
    }
}

#[derive(Clone)]
pub(crate) struct St {
    pfx: Arc<HashMap<u64, Pfx>>,
    paint_matrix: Option<Mat>,
    pub fill: u64,
    pub stroke: u64,
    stroke_authored: bool,
    pub width: f64,
    pub font: usize,
    pub tsize: f64,
    pub talign: u8,
    pub tcolor: u64,
    pub capjoin: u8,
    pub dash: Arc<[f64]>,
    selected: Option<Selected>,
    marker_row: Option<Selected>,
    line_track: Option<f64>,
    dash_before_style: Option<Arc<[f64]>>,
    pub alpha: f64, // effective paint opacity
    local_alpha: f64,
    object_opacity: f64,
    pub m: Mat,
    pub dashoff: f64,
    pub markers: (u8, u8, f64),
    pub clips: ClipStack,
    pub map: Option<Mv>,
    pub map_outer: ClipStack,
    pub hidden: bool,
    pub rot3: (f64, f64, f64),
    pub dim_view: Option<crate::r3d::AnnotationView>,
    pub mapopt: MapOpt,
    pub lbox: Option<crate::lbox::LBox>,
}

impl St {
    fn fresh() -> Self {
        Self {
            pfx: Arc::default(), paint_matrix: None,
            fill: 0, stroke: 1, stroke_authored: false, width: 2.0, font: 0, tsize: 20.0, talign: 0, tcolor: 1,
            capjoin: 0, dash: Arc::from([]), dash_before_style: None, selected: None, marker_row: None, line_track: None, alpha: 255.0, local_alpha: 255.0, object_opacity: 1.0, m: IDENT, dashoff: 0.0, markers: (0, 0, 0.0),
            clips: None, map: None, map_outer: None, hidden: false, rot3: (0.0, 0.0, 0.0), dim_view: None,
            mapopt: MapOpt::default(),
            lbox: None,
        }
    }
}

struct Cmd {
    styled: Option<Rc<()>>,
    miter_limit: Option<u8>,
    form_title: Option<String>,
    segs: Vec<Seg>,
    fill: Option<Paint>,
    stroke: Option<Paint>,
    width: f64,
    capjoin: u8,
    dash: Arc<[f64]>,
    dashoff: f64,
    evenodd: bool,
    clips: ClipStack,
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
    clips: ClipStack,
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
    /// Attach displayed values to template strokes for tap-to-fill.
    pub field_titles: bool,
}

pub struct Rendered {
    pub extra_fields: Vec<Value>,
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
    pub projections: Vec<Value>,
    pub tiles: Value,
    /// Credits for the receiver-side data this picture used (basemap, tiles). Never drawn into the
    /// picture: the app lists them on its About / Licenses screen (ADR 0006, ADR 0012).
    pub credits: Vec<String>,
    /// Signature check over record chunks. None when the file has no signature.
    pub verified: Option<bool>,
}

const MAX_CMDS: usize = 100_000;
pub(crate) const MAX_STEPS: u64 = 5_000_000;
/// SPEC 21: nested op bodies being executed (USE, REPEAT, PATTERN tiles). Without it a symbol that
/// uses itself overflows the stack long before the step budget runs out.
const MAX_CALL_DEPTH: u32 = 32;
const STEP_LIMIT_NOTE: &str = "this picture is larger than the viewer's safety limit; the rest is not drawn";
/// Most turns one REPEAT may run (SPEC 21).
const MAX_REPEAT_TURNS: u64 = 100_000;

/// Upper bound on the steps `ops` will spend: one per op, and for each REPEAT its turns times
/// (one step per turn plus its body's steps). Saturating, and stops adding once past `cap`, so
/// pricing a hostile card costs no more than reading it. USE bodies are priced as one op here;
/// the runtime step budget still covers them.
fn repeat_cost(ops: &[Value], cap: u64, depth: u32) -> u64 {
    let mut total: u64 = 0;
    for op in ops {
        total = total.saturating_add(1);
        if let Some(a) = op.as_array() {
            if a.first().and_then(Value::as_str) == Some("REPEAT") && depth < MAX_CALL_DEPTH {
                let turns = nu(a.get(1).unwrap_or(&Value::Null)).min(MAX_REPEAT_TURNS);
                let body = a.get(5).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                let per_turn = repeat_cost(body, cap, depth.saturating_add(1)).saturating_add(1);
                total = total.saturating_add(turns.saturating_mul(per_turn));
            }
        }
        if total > cap { return total; }
    }
    total
}

// Scoped to one render, shared by pattern tile interpreters. Use immutable
// operand content rather than an address: symbol slots can be replaced.
const MAX_DIM_PROGRAMS: usize = 4096;
const DIM_CACHE_LIMIT: &str = "dimension cache capacity reached; additional dimensions are not drawn";
type DimProgram = Arc<Vec<crate::dims::Item>>;

#[derive(Default)]
struct DimCache {
    entries: HashMap<String, DimProgram>,
    key_bytes: usize,
}

// Output uses append-only staging except for reference-label suppression,
// which saves the old segment vector by move, not by a deep copy.
type MapLabels = Vec<(f64, f64, f64, f64)>;
type ReferenceText = Vec<([f64; 4], std::ops::Range<usize>)>;
enum ObjectUndo {
    Slot(u64, Option<Slot>),
    Symbol(u64, Option<Arc<[Value]>>),
    Pattern(u64),
    MapLabels(MapLabels, Vec<(String, Pt)>, ReferenceText),
    Suppressed(usize, Vec<Seg>),
}

struct ObjectCheckpoint {
    style_rows: Rc<HashMap<u64, Arc<Value>>>,
    line_state: LineState,
    st: St,
    mark: Option<String>,
    // commands, rasters, tags, links, components, tile plans, attributions,
    // collision boxes, city labels and reference labels.
    lengths: [usize; 11],
    undo: usize,
}

pub(crate) struct LBoxGroup {
    pub body: usize,
    pub suppress: Vec<usize>,
    pub box_: crate::lbox::LBox,
}

/// Optional RGB8 overrides for the built-in line-style material slots.
pub type LinePalette = HashMap<String, [u8; 3]>;

pub(crate) struct Interp {
    line_palette: Rc<LinePalette>,
    recipe_library: Option<Rc<crate::lstyle::recipe::Library>>,
    style_rows: Rc<HashMap<u64, Arc<Value>>>,
    line_state: LineState,
    dimension_cache: Rc<RefCell<DimCache>>,
    object_depth: usize,
    object_failed: bool,
    object_undo: Vec<ObjectUndo>,
    pub(crate) st: St,
    pub(crate) slots: HashMap<u64, Slot>,
    cmds: Vec<Cmd>,
    pub(crate) syms: HashMap<u64, Arc<[Value]>>,
    pub(crate) w: f64,
    pub(crate) h: f64,
    tracks: HashMap<u64, HashMap<u64, (u8, Vec<(f64, f64)>)>>,
    t: f64,
    pub(crate) newest_map_time: Option<i64>,
    pub(crate) wpt: HashMap<u64, Arc<Value>>,
    pub(crate) route: HashMap<u64, Arc<Value>>,
    pub(crate) track: HashMap<u64, Arc<Value>>,
    pub(crate) area: HashMap<u64, Arc<Value>>,
    pub(crate) scene: Scene,
    fields: Option<Vec<Arc<str>>>,
    field_titles: bool,
    pub(crate) notices: Vec<String>,
    incomplete: Vec<String>,
    incomplete_seen: HashSet<String>,
    links: Vec<Value>,
    components: Vec<Value>,
    projections: Vec<Value>,
    page: u32,
    templates: HashMap<(u64, u64), Arc<Value>>,
    layer_flags: HashMap<u64, u64>,
    pub(crate) labels: Vec<(f64, f64, f64, f64)>,
    pub(crate) reference_cities: Vec<(String, Pt)>,
    reference_text: Vec<([f64; 4], std::ops::Range<usize>)>,
    pub(crate) datasets: HashMap<u64, Arc<Value>>,
    pub(crate) orbits: HashMap<u64, Arc<Value>>,
    pub(crate) lbox_group: Option<LBoxGroup>,
    pub(crate) tile_plans: Vec<Value>,
    pub(crate) attributions: Vec<(Mat, Mv, String, ClipStack)>,
    rasters: Vec<Raster>,
    tags: Vec<Tag>,
    mark: Option<String>,
    patterns: HashMap<u64, (f64, f64, Vec<Cmd>)>,
    badge: Option<bool>,
    pub(crate) bg: (u8, u8, u8),
    pub(crate) steps: u64,
    pub(crate) local_maps: bool,
    view_yaw: f64,
    view_pitch: f64,
    view_dist_mul: f64,
    canvas_pfx: Arc<HashMap<u64, Pfx>>,
    texture_budget: Rc<RefCell<TextureBudget>>,
    track_points_left: u64,
    resonance_work_left: u64,
    depth: u32,
    /// Drawing commands already spent by the parent of a pattern-tile interpreter.
    extra_cmds: usize,
}

fn std_syms() -> &'static HashMap<u64, Arc<[Value]>> {
    use std::sync::OnceLock;
    static S: OnceLock<HashMap<u64, Arc<[Value]>>> = OnceLock::new();
    S.get_or_init(|| {
        let v: Value = serde_json::from_str(include_str!("../assets/symbols.json")).unwrap_or(json!({}));
        let mut m = HashMap::new();
        if let Some(o) = v.as_object() {
            for (k, ops) in o {
                if let (Ok(id), Some(arr)) = (k.parse::<u64>(), ops.as_array()) {
                    m.insert(id, Arc::from(arr.as_slice()));
                }
            }
        }
        m
    })
}

impl Interp {
    fn new(t: f64) -> Self {
        crate::maps::set_sphere(false);
        let mut slots = HashMap::new();
        for (i, c) in PAL.iter().enumerate() {
            slots.insert(i as u64, Slot::C(c[0], c[1], c[2], 255));
        }
        Self {
            style_rows: Rc::default(),
            line_palette: Rc::default(),
            recipe_library: None,
            line_state: LineState::default(),
            dimension_cache: Rc::default(),
            object_depth: 0,
            object_failed: false,
            object_undo: Vec::new(),
            st: St::fresh(),
            slots,
            cmds: vec![],
            syms: std_syms().clone(),
            w: 0.0,
            h: 0.0,
            tracks: HashMap::new(),
            t,
            newest_map_time: None,
            wpt: HashMap::new(),
            route: HashMap::new(),
            track: HashMap::new(),
            area: HashMap::new(),
            scene: Scene::new(),
            fields: None,
            field_titles: false,
            notices: vec![],
            incomplete: vec![],
            incomplete_seen: HashSet::new(),
            links: vec![],
            components: vec![], projections: vec![],
            page: 0,
            templates: HashMap::new(),
            layer_flags: HashMap::new(),
            reference_cities: vec![], reference_text: vec![], labels: vec![],
            datasets: HashMap::new(),
            orbits: HashMap::new(),
            lbox_group: None,
            tile_plans: vec![],
            attributions: vec![],
            rasters: vec![],
            tags: vec![],
            mark: None,
            patterns: HashMap::new(),
            badge: None,
            bg: (255, 255, 255),
            steps: 0,
            local_maps: false,
            view_yaw: 0.0,
            view_pitch: 0.0,
            view_dist_mul: 0.0,
            canvas_pfx: Arc::default(),
            texture_budget: Rc::new(RefCell::new(TextureBudget::new(t))),
            track_points_left: 50_000,
            resonance_work_left: crate::track::MAX_RESONANCE_WORK,
            depth: 0,
            extra_cmds: 0,
        }
    }

    fn begin_object(&mut self) -> ObjectCheckpoint {
        self.object_depth = self.object_depth.saturating_add(1);
        ObjectCheckpoint {
            style_rows: Rc::clone(&self.style_rows),
            line_state: self.line_state.clone(),
            st: self.st.clone(), mark: self.mark.clone(),
            lengths: [self.cmds.len(), self.rasters.len(), self.tags.len(),
                      self.links.len(), self.components.len(), self.tile_plans.len(),
                      self.attributions.len(), self.labels.len(), self.reference_cities.len(),
                      self.reference_text.len(), self.projections.len()],
            undo: self.object_undo.len(),
        }
    }

    fn finish_object(&mut self, checkpoint: ObjectCheckpoint, commit: bool) {
        self.object_depth = self.object_depth.saturating_sub(1);
        if !commit {
            while self.object_undo.len() > checkpoint.undo {
                match self.object_undo.pop() {
                    Some(ObjectUndo::Slot(id, old)) => match old {
                        Some(slot) => { self.slots.insert(id, slot); }
                        None => { self.slots.remove(&id); }
                    },
                    Some(ObjectUndo::Symbol(id, old)) => match old {
                        Some(body) => { self.syms.insert(id, body); }
                        None => { self.syms.remove(&id); }
                    },
                    Some(ObjectUndo::Pattern(slot)) => { self.patterns.remove(&slot); }
                    Some(ObjectUndo::MapLabels(labels, cities, refs)) => {
                        self.labels = labels;
                        self.reference_cities = cities;
                        self.reference_text = refs;
                    }
                    Some(ObjectUndo::Suppressed(index, segments)) => {
                        if let Some(cmd) = self.cmds.get_mut(index) { cmd.segs = segments; }
                    }
                    None => break,
                }
            }
            self.style_rows = checkpoint.style_rows;
            self.line_state = checkpoint.line_state;
            self.st = checkpoint.st;
            self.mark = checkpoint.mark;
            let [cmds, rasters, tags, links, components, plans, credits, labels, cities, refs, projections] = checkpoint.lengths;
            self.cmds.truncate(cmds);
            self.rasters.truncate(rasters);
            self.tags.truncate(tags);
            self.links.truncate(links);
            self.components.truncate(components);
            self.projections.truncate(projections);
            self.tile_plans.truncate(plans);
            self.attributions.truncate(credits);
            self.labels.truncate(labels);
            self.reference_cities.truncate(cities);
            self.reference_text.truncate(refs);
        }
        // Nested success records are owned by the enclosing transaction.
        if self.object_depth == 0 { self.object_undo.clear(); }
    }

    fn fail_object(&mut self, note: &str) {
        self.object_failed = true;
        self.note_once(note);
    }

    pub(crate) fn set_slot(&mut self, id: u64, value: Slot) {
        if self.object_depth != 0 && !self.spend(64) { return; }
        let old = self.slots.insert(id, value);
        if self.object_depth != 0 { self.object_undo.push(ObjectUndo::Slot(id, old)); }
    }

    fn set_symbol(&mut self, id: u64, value: Arc<[Value]>) {
        if self.object_depth != 0 && !self.spend(64) { return; }
        let old = self.syms.insert(id, value);
        if self.object_depth != 0 { self.object_undo.push(ObjectUndo::Symbol(id, old)); }
    }

    fn reset_map_labels(&mut self) {
        if self.object_depth != 0 && !self.spend(64) { return; }
        let previous = ObjectUndo::MapLabels(std::mem::take(&mut self.labels),
            std::mem::take(&mut self.reference_cities), std::mem::take(&mut self.reference_text));
        if self.object_depth != 0 { self.object_undo.push(previous); }
    }

    fn notice_once(&mut self, message: String) {
        if !self.notices.contains(&message) { self.notices.push(message); }
    }

    pub(crate) fn note_once(&mut self, s: &str) {
        if !self.incomplete_seen.contains(s) {
            self.incomplete_seen.insert(s.into());
            self.incomplete.push(s.into());
        }
    }

    #[deny(clippy::arithmetic_side_effects)]
    fn color_of(&self, refer: u64) -> (u8, u8, u8, u8) {
        let Some(slot) = refer.checked_sub(1) else { return (0, 0, 0, 255) };
        match self.slots.get(&slot) {
            Some(Slot::C(r, g, b, a)) => (*r, *g, *b, *a),
            _ => (0, 0, 0, 255),
        }
    }

    #[deny(clippy::arithmetic_side_effects)]
    fn paint(&self, refer: u64, m: Mat, alpha: f64) -> Option<Paint> {
        let slot = refer.checked_sub(1)?;
        let s = self.slots.get(&slot)?;
        let a = alpha / 255.0;
        let ca = |c: (u8, u8, u8, u8)| (c.0, c.1, c.2, f64_u8((f64::from(c.3) * a).round()));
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
            Slot::Hatch { style, spacing, width, fg, bg, .. } => Some(Paint::Hatch {
                style: *style,
                spacing: *spacing as f64,
                width: *width as f64,
                fg: ca(self.color_of(*fg)),
                bg: if *bg == 0 { None } else { Some(ca(self.color_of(*bg))) },
            }),
            Slot::Pat { .. } => Some(Paint::Pat(slot)),
            Slot::Texture { .. } | Slot::Conic { .. } => None, // resolved against the path bounds in shape_paint
        }
    }

    #[deny(clippy::arithmetic_side_effects)]
    fn realize_pattern(&mut self, slot: u64) {
        if self.patterns.contains_key(&slot) {
            return;
        }
        let Some(Slot::Pat { tw, th, ops }) = self.slots.get(&slot).cloned() else { return };
        let mut sub = Interp::new(0.0);
        if !self.spend(self.slots.len().saturating_add(self.syms.len())) { return; }
        sub.style_rows = Rc::clone(&self.style_rows);
        sub.recipe_library = self.recipe_library.clone();
        sub.line_palette = Rc::clone(&self.line_palette);
        sub.line_state = self.line_state.clone();
        sub.dimension_cache = Rc::clone(&self.dimension_cache);
        sub.texture_budget = Rc::clone(&self.texture_budget);
        sub.slots.clone_from(&self.slots);
        sub.syms.clone_from(&self.syms);
        sub.w = tw;
        sub.h = th;
        // SPEC 21: a tile shares the render's budgets, so patterns cannot multiply them.
        sub.depth = self.depth.saturating_add(1);
        sub.steps = self.steps;
        sub.extra_cmds = self.cmds.len().saturating_add(self.extra_cmds);
        sub.track_points_left = self.track_points_left;
        sub.resonance_work_left = self.resonance_work_left;
        sub.exec(&ops);
        self.steps = sub.steps;
        self.track_points_left = sub.track_points_left;
        self.resonance_work_left = sub.resonance_work_left;
        self.extra_cmds = self.extra_cmds.saturating_add(sub.cmds.len());
        for notice in sub.notices.drain(..) { self.notice_once(notice); }
        for n in sub.incomplete.drain(..) {
            self.note_once(&n);
        }
        if fuel::denied() { return; }
        if self.object_depth != 0 {
            if !self.spend(8) { return; }
            self.object_undo.push(ObjectUndo::Pattern(slot));
        }
        self.style_rows = sub.style_rows;
        self.line_state = sub.line_state;
        self.patterns.insert(slot, (tw, th, sub.cmds));
    }

    /// True once the picture holds more drawing commands than any real card does (the
    /// largest bundled example has under a thousand). Past this, drawing stops and a notice
    /// says so, so a hostile or damaged stream cannot make the viewer run out of memory or time.
    #[deny(clippy::arithmetic_side_effects)]
    pub(crate) fn over_budget(&mut self) -> bool {
        if self.cmds.len().saturating_add(self.extra_cmds) >= MAX_CMDS {
            self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
            return true;
        }
        false
    }

    #[deny(clippy::arithmetic_side_effects)]
    pub(crate) fn shape(&mut self, segs: Vec<Seg>, do_fill: bool, do_stroke: bool, evenodd: bool, open: bool) {
        self.shape_outline(segs, do_fill, do_stroke, evenodd, open, Outline::Path);
    }

    fn shape_outline(&mut self, segs: Vec<Seg>, do_fill: bool, do_stroke: bool, evenodd: bool, open: bool, outline: Outline) {
        if self.st.hidden || segs.is_empty() || self.over_budget() {
            return;
        }
        let m = self.st.m;
        let transformed_stroke = do_stroke && self.st.stroke.checked_sub(1).is_some_and(|s| self.st.pfx.contains_key(&s));
        for refer in [do_fill.then_some(self.st.fill), transformed_stroke.then_some(self.st.stroke)].into_iter().flatten() {
            if let Some(slot) = refer.checked_sub(1).filter(|s| matches!(self.slots.get(s), Some(Slot::Pat { .. }))) {
                self.realize_pattern(slot);
            }
        }
        let paint_work = |refer: u64| match refer.checked_sub(1).and_then(|slot| self.slots.get(&slot)) {
            Some(Slot::Lin { stops, .. } | Slot::Rad { stops, .. }) => stops.len(),
            _ => 0,
        };
        // Admit both staging and final serialization of each committed path.
        let work = segs.len().saturating_mul(2)
            .saturating_add(if do_fill { paint_work(self.st.fill) } else { 0 })
            .saturating_add(if do_stroke { paint_work(self.st.stroke) } else { 0 })
            .saturating_add(self.st.dash.len());
        if !self.spend(work) { return; }
        let defined = |refer: u64| refer.checked_sub(1).is_some_and(|slot| self.slots.contains_key(&slot));
        if !(do_fill && defined(self.st.fill) || do_stroke && defined(self.st.stroke)) { return; }
        let dsegs = tf_segs(m, &segs);
        let width = if do_stroke { self.st.width / 2.0 * mscale(m) } else { 0. };
        if !finite_path(&dsegs) || !width.is_finite() {
            self.fail_object(BAD_GEOMETRY);
            return;
        }
        let fp = if do_fill { self.shape_paint(self.st.fill, &dsegs, 0.0) } else { None };
        // SVG's default miter limit is four half-widths.
        let pad = if capjoin(self.st.capjoin).1 == "miter" { 2.0 } else { 1.0 };
        let sp = if do_stroke { self.shape_paint(self.st.stroke, &dsegs, width.max(0.5) * pad) } else { None };
        if fp.is_none() && sp.is_none() { return; }
        if !finite_paint(&fp) || !finite_paint(&sp) {
            self.fail_object(BAD_GEOMETRY);
            return;
        }
        let ends = self.st.marker_row.as_ref().filter(|_| open)
            .map_or([None; 2], |row| markers::ends(row.kind, &row.fields, self.st.width / 2.));
        let marked = ends.iter().any(Option::is_some);
        let legacy = open && self.st.marker_row.is_none() && (self.st.markers.0 != 0 || self.st.markers.1 != 0);
        if let Some(stroke) = sp.as_ref() {
            if let Some(selection) = self.st.selected.clone() {
                match self.styled_shape(Some(&selection), outline, &segs, &dsegs, &fp, stroke, evenodd, ends, legacy) {
                    Ok(frames) => {
                        if legacy {
                            match frames {
                                // Standalone markers follow the generated endpoint frames.
                                Some(frames) => for f in frames { self.marker_frames(f); },
                                None => self.markers(&segs),
                            }
                        }
                        return;
                    }
                    Err(limit) => {
                        if crate::lstyle::recipe::catalogue(selection.kind).is_some() {
                            self.notice_once(limit.0);
                        } else { self.note_once(&limit.0); }
                        if fuel::denied() { return; }
                    }
                }
            }
            if marked {
                match self.styled_shape(None, outline, &segs, &dsegs, &fp, stroke, evenodd, ends, false) {
                    Ok(_) => return,
                    Err(limit) => {
                        self.note_once(&limit.0);
                        if fuel::denied() { return; }
                    }
                }
            }
        }
        let has_stroke = sp.is_some();
        self.cmds.push(Cmd {
            styled: None,
            miter_limit: None,
            form_title: None,
            segs: dsegs,
            fill: fp,
            stroke: sp,
            width,
            capjoin: self.st.capjoin,
            dash: self.st.dash.clone(),
            dashoff: self.st.dashoff,
            evenodd,
            clips: self.st.clips.clone(),
            cls: self.mark.clone(),
        });
        if has_stroke && open && self.st.marker_row.is_none() && (self.st.markers.0 != 0 || self.st.markers.1 != 0) {
            self.markers(&segs);
        }
    }

    pub(crate) fn push_clip(&mut self, segs: &[Seg], evenodd: bool) {
        let depth = self.st.clips.as_ref().map_or(1, |clip| clip.depth.saturating_add(1));
        if depth > MAX_CLIP_DEPTH || !self.spend(segs.len().saturating_mul(2).saturating_add(1)) {
            // Do not present dependent geometry with a less restrictive clip.
            self.st.hidden = true;
            self.note_once("the clip exceeds the viewer's render limit; its contents are not drawn");
            return;
        }
        let segs = tf_segs(self.st.m, segs);
        if !finite_path(&segs) {
            self.st.hidden = true; // do not draw dependents outside a rejected clip
            self.fail_object(BAD_GEOMETRY);
            return;
        }
        self.st.clips = Some(Arc::new(Clip {
            bounds: Bounds::path(&segs, 0.0).clipped(self.st.clips.as_deref()),
            parent: self.st.clips.clone(),
            geometry: ClipGeometry::Path(segs, evenodd),
            depth,
        }));
    }

    fn markers(&mut self, segs: &[Seg]) {
        let (ms, me, _) = self.st.markers;
        let scans = usize::from(ms != 0).saturating_add(usize::from(me != 0));
        if !self.spend(segs.len().saturating_mul(scans)) { return; }
        let m = self.st.m;
        let endpoint = |s: &Seg| match *s {
            Seg::M(p) | Seg::L(p) | Seg::C(_, _, p) | Seg::Q(_, p) => Some(apply(m, p)),
            Seg::Z => None,
        };
        let find_end = |style, pts: &mut dyn Iterator<Item = Pt>| {
            let first = pts.next()?;
            let second = pts.next()?;
            let frm = std::iter::once(second).chain(pts)
                .find(|p| p.0 != first.0 || p.1 != first.1).unwrap_or(second);
            Some((style, first, frm))
        };
        let ends = [
            (ms != 0).then(|| find_end(ms, &mut segs.iter().filter_map(endpoint))).flatten(),
            (me != 0).then(|| find_end(me, &mut segs.iter().rev().filter_map(endpoint))).flatten(),
        ];
        let ends = ends.map(|e| e.map(|(style, tip, frm)| {
            let (dx, dy) = (tip.0 - frm.0, tip.1 - frm.1);
            let l = (dx * dx + dy * dy).sqrt().max(1.0);
            (style, tip, dx / l, dy / l)
        }));
        self.draw_markers(ends.to_vec());
    }

    /// Standalone markers on the generated endpoint frames (tip and inward tangent in user space).
    fn marker_frames(&mut self, frames: markers::Frames) {
        let (ms, me, _) = self.st.markers;
        let m = self.st.m;
        let ends = [ms, me].into_iter().zip(frames).map(|(style, (tip, inward))| {
            if style == 0 {
                return None;
            }
            let dx = -(m[0] * inward.0 + m[2] * inward.1);
            let dy = -(m[1] * inward.0 + m[3] * inward.1);
            let l = dx.hypot(dy);
            let l = if l == 0. { 1. } else { l };
            Some((style, apply(m, tip), dx / l, dy / l))
        }).collect::<Vec<_>>();
        self.draw_markers(ends);
    }

    fn draw_markers(&mut self, ends: Vec<Option<(u8, Pt, f64, f64)>>) {
        let (_, _, size0) = self.st.markers;
        let size = size0 * mscale(self.st.m);
        let saved_dash = self.st.dash.clone();
        let saved_cap = self.st.capjoin;
        let saved_style = self.st.selected.take();
        let saved_markers = self.st.markers;
        self.st.markers = (0, 0, 0.0);
        self.st.dash = Arc::from([]);
        self.st.capjoin = 5;
        for (style, tip, ux, uy) in ends.into_iter().flatten() {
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
        self.st.selected = saved_style;
    }

    pub(crate) fn text_at(&mut self, x: f64, y: f64, s: &str, talign: Option<u8>, width_mul: f64) {
        self.draw_text(x, y, s, talign, width_mul, false);
    }

    fn draw_text(&mut self, x: f64, y: f64, s: &str, talign: Option<u8>, width_mul: f64, map_label: bool) {
        let style = self.st.selected.take();
        let marker_row = self.st.marker_row.take();
        let markers = std::mem::take(&mut self.st.markers);
        self.text_at_inner(x, y, s, talign, width_mul, map_label);
        self.st.markers = markers;
        self.st.selected = style;
        self.st.marker_row = marker_row;
    }

    fn text_at_inner(&mut self, x: f64, y: f64, s: &str, talign: Option<u8>, width_mul: f64, map_label: bool) {
        if self.st.hidden || s.is_empty() || self.over_budget() {
            return;
        }
        if !self.spend(s.len().saturating_mul(8)) { return; }
        let first = self.cmds.len();
        let ta = talign.unwrap_or(self.st.talign);
        let fid = self.st.font;
        if let Some(face) = self.text_face() {
            if !face.charge_work(s, |units| self.spend(units)) { return; }
            let (segs, missing) = face.layout_run(s, x, y, self.st.tsize, ta);
            self.fill_text(segs);
            self.st.font = 0;
            for &(ch, Pt(gx, gy)) in missing.iter().filter(|(ch, _)| hershey::has_char(0, *ch)) {
                if fuel::denied() || self.over_budget() { break; }
                self.text_plain(gx, gy, ch.encode_utf8(&mut [0; 4]), 0, 1.);
            }
            for (ch, Pt(gx, gy)) in missing.into_iter().filter(|(ch, _)| !hershey::has_char(0, *ch)) {
                if fuel::denied() || self.over_budget() { break; }
                self.receiver_text(gx, gy, ch.encode_utf8(&mut [0; 4]), 0);
            }
        } else {
            self.st.font = outline::hershey_fallback_id(fid);
            if fid >= 20 && s.chars().any(|ch| !hershey::drafted(ch) && !hershey::has_char(self.st.font, ch)) {
                self.receiver_text(x, y, s, ta);
            } else {
                self.stroke_text(x, y, s, ta, width_mul, map_label);
            }
        }
        self.st.font = fid;
        self.title_template_text(first, s);
    }

    pub(crate) fn text_face(&mut self) -> Option<&'static outline::OutlineFace> {
        let face = outline::resolve(self.st.font);
        if self.st.font >= 20 && face.is_none() {
            let note = if cfg!(feature = "bundled-outline-fonts") {
                "Drawn with the built-in stroke font (the requested outline face is not bundled)."
            } else {
                "Drawn with the built-in stroke font (Lite receivers use Hershey only)."
            };
            self.notice_once(note.into());
        }
        face
    }

    // Use the receiver's font only for code points outside the pinned tables.
    // A text clip lets the existing path pipeline apply every paint, page-space
    // clip, template title and display-list ordering to the native glyphs.
    fn receiver_text(&mut self, x: f64, y: f64, text: &str, ta: u8) {
        let size = self.st.tsize;
        let em = size / 0.72;
        let y = y + match (ta >> 2) & 3 { 1 => size / 2., 2 => size, _ => 0. };
        let matrix = self.st.m;
        let Some(inverse) = invert(matrix).filter(|m| m.iter().all(|v| v.is_finite())) else {
            self.fail_object(BAD_GEOMETRY); return;
        };
        if !x.is_finite() || !y.is_finite() || !em.is_finite() || em <= 0. {
            self.fail_object(BAD_GEOMETRY); return;
        }
        if !self.spend(text.len().saturating_mul(6).saturating_add(8)) { return; }
        // XML cannot represent NUL (Cairo also strips it) or other XML controls.
        let text: String = text.chars().filter(|&ch| xml_char(ch)).collect();
        if text.is_empty() { return; }
        let anchor = match ta & 3 { 1 => "middle", 2 => "end", _ => "start" };
        let (w, h) = if self.w == 0. { DEFAULT_CANVAS } else { (self.w, self.h) };
        let page = rrect_segs(0., 0., w, h, 0.);
        let parent = self.st.clips.clone();
        self.st.clips = Some(Arc::new(Clip {
            depth: parent.as_ref().map_or(1, |c| c.depth.saturating_add(1)),
            bounds: Bounds::path(&page, 0.).clipped(parent.as_deref()),
            parent: parent.clone(),
            geometry: ClipGeometry::ReceiverText { text, matrix, origin: Pt(x,y), em, anchor },
        }));
        self.fill_text(tf_segs(inverse, &page));
        self.st.clips = parent;
    }

    fn fill_text(&mut self, segs: Vec<Seg>) {
        if segs.is_empty() { return; }
        let fill = std::mem::replace(&mut self.st.fill, self.st.tcolor);
        let stroke = std::mem::replace(&mut self.st.stroke, 0);
        self.shape(segs, true, false, false, false);
        self.st.fill = fill;
        self.st.stroke = stroke;
    }

    fn stroke_text(&mut self, x: f64, y: f64, s: &str, ta: u8, width_mul: f64, map_label: bool) {
        let drafted = hershey::drafted;
        if s.chars().any(|ch| !drafted(ch) && !hershey::has_char(self.st.font, ch)) {
            self.note_once("a character is outside the Hershey set (drawn with the stroke font where possible)");
        }
        if s.chars().any(drafted) {
            self.mixed_text(x, y, s, ta, width_mul, map_label);
        } else {
            self.text_plain(x, y, s, ta, width_mul);
        }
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
        if !self.spend(text.len().saturating_mul(8)) { return; }
        let size = self.st.tsize.max(6.0);
        let tw = outline::label_width(self.st.font, text, self.st.tsize, true).max(8.0);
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
            if !self.spend(self.labels.len().saturating_add(1)) { return; }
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

    /// True while a legend row draws its sample marker (Python st["marker_row"]).
    pub(crate) fn in_marker_row(&self) -> bool { self.st.marker_row.is_some() }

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

    /// Map text at a fixed position (with the map halo), without collision placement.
    pub(crate) fn map_label_fixed(&mut self, x: f64, y: f64, text: &str) {
        if !text.is_empty() && !self.st.hidden {
            self.sender_map_text(x, y, text);
        }
    }

    fn sender_map_text(&mut self, x: f64, y: f64, text: &str) {
        if !self.reference_text.is_empty() && self.reference_work(self.reference_text.len()) && self.spend(text.len()) {
            let size = self.st.tsize;
            let width = outline::label_width(self.st.font, text, size, true);
            let bounds = self.text_bounds((x-2., y-size-2., width+4., size+5.));
            for (r, cmds) in &self.reference_text {
                if r[0] < bounds[2] && r[2] > bounds[0] && r[1] < bounds[3] && r[3] > bounds[1] {
                    for index in cmds.clone() {
                        if let Some(cmd) = self.cmds.get_mut(index) {
                            let old = std::mem::take(&mut cmd.segs);
                            if !old.is_empty() && self.object_depth != 0 {
                                self.object_undo.push(ObjectUndo::Suppressed(index, old));
                            }
                        }
                    }
                }
            }
        }
        if self.st.mapopt.halo && self.st.map.is_some() {
            // Python put_text: a white halo (alpha 225) at 3.6x the text stroke, under map labels.
            const HALO: u64 = 1 << 40;
            let prev = self.slots.insert(HALO, Slot::C(255, 255, 255, 225));
            let (tc, w) = (self.st.tcolor, self.st.width);
            self.st.tcolor = HALO + 1;
            self.st.width = w * 3.6;
            self.draw_text(x, y, text, Some(0), 1.0, true);
            self.st.tcolor = tc;
            self.st.width = w;
            match prev {
                Some(s) => { self.slots.insert(HALO, s); }
                None => { self.slots.remove(&HALO); }
            }
        }
        self.draw_text(x, y, text, Some(0), 1.0, true);
    }

    pub(crate) fn reference_work(&mut self, units: usize) -> bool {
        self.steps = self.steps.saturating_add(units as u64);
        if self.steps > MAX_STEPS {
            self.note_once(STEP_LIMIT_NOTE);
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

    pub(crate) fn map_leader(&mut self, anchor: Pt, target: Pt) {
        let saved_w = self.st.width;
        let saved_s = self.st.stroke;
        self.st.width = 1.0;
        self.st.stroke = self.st.tcolor;
        self.shape(vec![Seg::M(anchor), Seg::L(target)], false, true, false, true);
        self.st.width = saved_w;
        self.st.stroke = saved_s;
    }

    fn commit_label(&mut self, ax: f64, ay: f64, lx: f64, ly: f64, tw: f64, th: f64, text: &str, leader: bool) {
        if leader {
            self.map_leader(Pt(ax, ay), Pt(lx, ly));
        }
        self.sender_map_text(lx, ly, text);
        self.reserve_map_box(lx, ly - th, tw, th);
    }

    /// Hershey runs plus the drafting glyphs the dimension samples use (° ± ⌀ Ω λ).
    fn mixed_text(&mut self, x: f64, y: f64, s: &str, ta: u8, width_mul: f64, map_label: bool) {
        let size = self.st.tsize;
        let advance = |ch| hershey::draft_advance(ch, size, map_label);
        let total = outline::label_width(self.st.font, s, size, map_label);
        let ha = ta & 3;
        let mut x = x - if ha == 1 { total / 2.0 } else if ha == 2 { total } else { 0.0 };
        let y = y + match (ta >> 2) & 3 { 1 => size / 2., 2 => size, _ => 0. };
        for (drafted, t) in hershey::draft_runs(s) {
            if fuel::denied() || self.over_budget() { break; }
            if drafted {
                for ch in t.chars() {
                    if fuel::denied() || self.over_budget() { return; }
                    if map_label && ch == '°' {
                        let r = size * 0.15;
                        let stroke = self.st.stroke;
                        self.st.stroke = self.st.tcolor;
                        self.shape(ellipse_segs(x + size * 0.25, y - size * 0.8, r, r), false, true, false, false);
                        self.st.stroke = stroke;
                        x += advance(ch);
                        continue;
                    }
                    let saved_f = self.st.fill;
                    let saved_s = self.st.stroke;
                    self.st.fill = 0;
                    self.st.stroke = self.st.tcolor;
                    let saved_w = self.st.width;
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
                    self.st.width = saved_w;
                    x += advance(ch);
                }
            } else {
                self.text_plain(x, y, t, 0, width_mul);
                x += hershey::advance_width(self.st.font, t, size);
            }
        }
    }

    // Template lettering is path geometry. Keep its value on the painted paths
    // so a receiver can associate a tap with the corresponding entry field.
    fn title_template_text(&mut self, first: usize, text: &str) {
        if !self.field_titles || self.fields.is_none() || !text.chars().all(xml_char) { return; }
        let paths = self.cmds.len().saturating_sub(first);
        if !self.spend(paths.saturating_mul(text.len()).saturating_mul(6)) { return; }
        for cmd in self.cmds.iter_mut().skip(first) {
            cmd.form_title = Some(text.to_owned());
        }
    }

    fn text_plain(&mut self, x: f64, y: f64, s: &str, ta: u8, width_mul: f64) {
        let fid = self.st.font;
        if !hershey::admit_strokes(fid, s, |units| self.spend(units)) { return; }
        let (lines, _) = hershey::place(fid, s, x, y, self.st.tsize, ta);
        let mut segs = Vec::new();
        for ln in lines {
            let Some((&(x0, y0), rest)) = ln.split_first() else { continue };
            segs.push(Seg::M(Pt(x0, y0)));
            for &(x, y) in rest { segs.push(Seg::L(Pt(x, y))); }
            if rest.is_empty() { segs.push(Seg::L(Pt(x0, y0))); }
        }
        let saved_fill = self.st.fill;
        let saved_stroke = self.st.stroke;
        let saved_cap = self.st.capjoin;
        let saved_dash = self.st.dash.clone();
        let saved_w = self.st.width;
        self.st.fill = 0;
        self.st.stroke = self.st.tcolor;
        self.st.capjoin = 5;
        self.st.dash = Arc::from([]);
        let target = (saved_w / 2.0).max(0.5) * width_mul;
        self.st.width = target * 2.0;
        self.shape(segs, false, true, false, true);
        self.st.fill = saved_fill;
        self.st.stroke = saved_stroke;
        self.st.capjoin = saved_cap;
        self.st.dash = saved_dash;
        self.st.width = saved_w;
    }

    pub(crate) fn poly(&self, pts: &[Pt], closed: bool) -> Vec<Seg> {
        let Some((&first, rest)) = pts.split_first() else { return vec![] };
        let mut s = vec![Seg::M(first)];
        for p in rest {
            s.push(Seg::L(*p));
        }
        if closed {
            s.push(Seg::Z);
        }
        s
    }

    fn field_text(&self, id: u64) -> Option<Arc<str>> {
        self.fields.as_ref()?.get(usize::try_from(id).ok()?).cloned()
    }

    fn gradient_stops(&mut self, value: &Value) -> Option<Arc<[(u8, u64)]>> {
        let stops = value.as_array().map(Vec::as_slice).unwrap_or_default();
        if !stops.is_empty() && !self.spend(stops.len()) { return None; }
        Some(stops.iter().map(|p| (nbyte(&p[0]), nu(&p[1]))).collect())
    }

    fn base_dash(kind: u64) -> Arc<[f64]> {
        crate::lstyle::base_dash(kind).iter().copied().map(f64::from).collect()
    }

    fn select_style(&mut self, kind: u64) {
        if let Some(dash) = self.st.dash_before_style.take() { self.st.dash = dash; }
        self.st.selected = None;
        self.st.marker_row = None;
        if kind == 0 { return; }
        let row = crate::lstyle::row_number(kind);
        let fields = row.and_then(|r| self.style_rows.get(&r)).cloned();
        let selected = if row.is_some() { fields.as_deref().map_or(0, |f| nu(&f["kind"])) } else { kind };
        let dash = fields.as_deref().and_then(|f| f["dash"].as_array())
            .map_or_else(|| Self::base_dash(selected), |d| d.iter().map(nf).collect());
        self.st.dash_before_style = Some(std::mem::replace(&mut self.st.dash, dash));
        if (row.is_none() || fields.is_some())
            && fields.as_ref().is_none_or(|f| f.get("unknown_mask").is_none() && f.get("unknown_pmask").is_none()) {
            let selection = Selected { kind: selected, fields: fields.unwrap_or_else(|| Arc::new(Value::Null)) };
            if selection.fields.get("markers").is_some() { self.st.marker_row = Some(selection.clone()); }
            if kinds_a::supported(selected) || kinds_b::supported(selected) || crate::lstyle::recipe::catalogue(selected).is_some() { self.st.selected = Some(selection); }
        }
    }

    fn palette(&mut self, op: &Value) {
        let Some(a) = op.as_array() else { return };
        let n = a.first().and_then(Value::as_str).unwrap_or("");
        match n {
            "COLOR" => {
                self.set_slot(nu(a.get(1).unwrap_or(&Value::Null)), Slot::C(nbyte(a.get(2).unwrap_or(&Value::Null)), nbyte(a.get(3).unwrap_or(&Value::Null)), nbyte(a.get(4).unwrap_or(&Value::Null)), 255));
            }
            "COLORA" => {
                self.set_slot(nu(a.get(1).unwrap_or(&Value::Null)), Slot::C(nbyte(a.get(2).unwrap_or(&Value::Null)), nbyte(a.get(3).unwrap_or(&Value::Null)), nbyte(a.get(4).unwrap_or(&Value::Null)), nbyte(a.get(5).unwrap_or(&Value::Null))));
            }
            "LINGRAD" => {
                let Some(stops) = self.gradient_stops(a.get(6).unwrap_or(&Value::Null)) else { return };
                self.set_slot(nu(a.get(1).unwrap_or(&Value::Null)), Slot::Lin { x1: nf(a.get(2).unwrap_or(&Value::Null)), y1: nf(a.get(3).unwrap_or(&Value::Null)), x2: nf(a.get(4).unwrap_or(&Value::Null)), y2: nf(a.get(5).unwrap_or(&Value::Null)), stops });
            }
            "RADGRAD" => {
                let Some(stops) = self.gradient_stops(a.get(5).unwrap_or(&Value::Null)) else { return };
                self.set_slot(nu(a.get(1).unwrap_or(&Value::Null)), Slot::Rad { cx: nf(a.get(2).unwrap_or(&Value::Null)), cy: nf(a.get(3).unwrap_or(&Value::Null)), r: nf(a.get(4).unwrap_or(&Value::Null)), stops });
            }
            "SSTYLE" => {
                Rc::make_mut(&mut self.style_rows).insert(nu(&op[1]), Arc::new(op[2].clone()));
            }
            "PFX" => self.define_pfx(op),
            "CONIC" => {
                let stops = op[5].as_array().map(Vec::as_slice).unwrap_or_default();
                if stops.len() > 16 { self.note_once("Conic stop limit exceeded. Using the first 16 stops."); }
                let stops = stops.iter().take(16).map(|p| (nbyte(&p[0]),nu(&p[1]))).collect();
                self.set_slot(nu(&op[1]), Slot::Conic {cx: op[2].as_i64().unwrap_or(0), cy: op[3].as_i64().unwrap_or(0),
                    start: op[4].as_i64().unwrap_or(0), stops});
            }
            "TEXTURE" => self.define_texture(op),
            "HATCH" => {
                self.set_slot(nu(a.get(1).unwrap_or(&Value::Null)), Slot::Hatch {
                    angle: a.get(7).and_then(Value::as_i64), style: nbyte(a.get(2).unwrap_or(&Value::Null)), spacing: nu(a.get(3).unwrap_or(&Value::Null)), width: nu(a.get(4).unwrap_or(&Value::Null)), fg: nu(a.get(5).unwrap_or(&Value::Null)), bg: nu(a.get(6).unwrap_or(&Value::Null)),
                });
            }
            "PATTERN" => {
                let body = a.get(4).unwrap_or(&Value::Null);
                if !admit_copy(body, 128) { self.note_once(fuel::EXHAUSTED); return; }
                let ops = body.as_array().map(|ops| texture_paint::copy_body(ops)).unwrap_or_default();
                self.set_slot(nu(a.get(1).unwrap_or(&Value::Null)), Slot::Pat { tw: nf(a.get(2).unwrap_or(&Value::Null)), th: nf(a.get(3).unwrap_or(&Value::Null)), ops });
            }
            _ => {}
        }
    }

    #[deny(clippy::arithmetic_side_effects)]
    pub(crate) fn exec(&mut self, ops: &[Value]) {
        if self.depth >= MAX_CALL_DEPTH {
            self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
            return;
        }
        let depth = self.depth;
        self.depth = depth.saturating_add(1);
        self.exec_body(ops);
        self.depth = depth;
    }

    #[deny(clippy::arithmetic_side_effects)]
    pub(crate) fn spend(&mut self, units: usize) -> bool {
        if !fuel::charge(units) {
            self.note_once(fuel::EXHAUSTED);
            return false;
        }
        true
    }

    fn admit_op(&mut self) -> bool {
        if !self.spend(1) { return false; }
        self.steps = self.steps.saturating_add(1);
        if self.steps > MAX_STEPS {
            self.note_once("this picture is larger than the viewer's safety limit; the rest is not drawn");
            return false;
        }
        true
    }

    fn dimension_program(&mut self, value: &Value) -> Option<DimProgram> {
        if self.st.hidden { return None; }
        let s = value.get("$hex").and_then(Value::as_str).or_else(|| value.as_str())?;
        if s.len() > fuel::MAX_INPUT_BYTES.saturating_mul(2) {
            self.note_once(DIM_CACHE_LIMIT);
            return None;
        }
        // Prepay the borrowed lookup (hash and possible equality scan).
        if !self.spend(s.len().saturating_mul(2).saturating_add(1)) { return None; }
        let cache = Rc::clone(&self.dimension_cache);
        let mut cache = cache.borrow_mut();
        if let Some(program) = cache.entries.get(s) {
            return Some(Arc::clone(program));
        }
        let bytes = cache.key_bytes.saturating_add(s.len());
        if cache.entries.len() >= MAX_DIM_PROGRAMS || bytes > fuel::MAX_INPUT_BYTES.saturating_mul(2) {
            self.note_once(DIM_CACHE_LIMIT);
            return None;
        }
        // Prepay the entire conversion, retained key and cache-entry storage
        // before converting or copying, even if the decoder stops early.
        let staging = s.len().saturating_mul(3).saturating_add(64);
        if !self.spend(staging) { return None; }
        let program = Arc::new(crate::dims::decode(&hex_of(s)));
        cache.key_bytes = bytes;
        cache.entries.insert(s.to_owned(), Arc::clone(&program));
        Some(program)
    }

    fn exec_body(&mut self, ops: &[Value]) {
        let mut path: Option<PathState> = None;
        let mut cp = Pt(0.0, 0.0);
        let mut stack: Vec<(St, Pt)> = vec![];
        let lb_saved = self.lbox_group.take();
        let lb_saved_state = self.st.lbox.take();   // SYMDEF/PATTERN/REPEAT bodies and new chunks start with LBOX off
        let lb_body = ops.as_ptr() as usize;
        for (lb_i, op) in ops.iter().enumerate() {
            // Nested REPEATs and symbol calls can multiply into billions of steps without
            // drawing anything. A fixed step budget keeps the viewer responsive.
            if !self.admit_op() {
                break;
            }
            let Some(a) = op.as_array() else {
                self.note_once("an invalid drawing object was omitted");
                continue;
            };
            let operands = a.iter().skip(1).fold(0usize, |n, value| {
                n.saturating_add(value.as_array().map(Vec::len)
                    .or_else(|| value.as_str().map(str::len)).unwrap_or(0))
            });
            if operands != 0 && !fuel::charge(operands) {
                self.note_once(fuel::EXHAUSTED);
                break;
            }
            let Some(name) = a.first().and_then(Value::as_str) else {
                self.note_once("an invalid drawing object was omitted");
                continue;
            };
            // The Result boundary is local to one object, including objects
            // visited inside symbols, patterns and repeats. No panic recovery.
            let checkpoint = self.begin_object();
            let previous_failure = std::mem::replace(&mut self.object_failed, false);
            let previous_pen = cp;
            let mut render_object = || -> ObjectResult {
            self.lbox_before_op(ops, lb_i, lb_body);
            match name {
                "OBJ_END" => { self.st.dim_view = None; self.st.line_track = None; }
                "NOP" | "END" | "TIMELINE" | "TRACK" => {
                    if name == "TIMELINE" || name == "TRACK" {
                        // recorded in the first pass
                    }
                }
                "FILL" => self.st.fill = nu(a.get(1).unwrap_or(&Value::Null)),
                "STROKE" => {
                    self.st.stroke = nu(a.get(1).unwrap_or(&Value::Null));
                    self.st.stroke_authored = true;
                }
                "WIDTH" => self.st.width = nf(a.get(1).unwrap_or(&Value::Null)),
                "FONT" => self.st.font = usize::try_from(nu(a.get(1).unwrap_or(&Value::Null))).unwrap_or(usize::MAX),
                "TSIZE" => self.st.tsize = nf(a.get(1).unwrap_or(&Value::Null)),
                "TALIGN" => self.st.talign = nbyte(a.get(1).unwrap_or(&Value::Null)),
                "TCOLOR" => self.st.tcolor = nu(a.get(1).unwrap_or(&Value::Null)),
                "CAPJOIN" => self.st.capjoin = nbyte(a.get(1).unwrap_or(&Value::Null)),
                "LSTYLE" => self.select_style(nu(&op[1])),
                "DASH" => {
                    self.st.dash_before_style = None;
                    if let Some(selection) = &mut self.st.selected {
                        Arc::make_mut(&mut selection.fields)["dash"] = op[1].clone();
                    }
                    self.st.dash = op[1].as_array().map(|d| d.iter().map(nf).collect()).unwrap_or_default();
                }
                "SHIFT" => {}
                "ALPHA" => {
                    self.st.local_alpha = nf(a.get(1).unwrap_or(&Value::Null));
                    self.st.alpha = (self.st.local_alpha * self.st.object_opacity).floor();
                }
                "DASHOFF" => self.st.dashoff = nf(a.get(1).unwrap_or(&Value::Null)),
                "MARKERS" => { self.st.marker_row = None; self.st.markers = (nbyte(a.get(1).unwrap_or(&Value::Null)), nbyte(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null))); }
                "SSTYLE" | "COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "CONIC" | "PFX" | "HATCH" | "PATTERN" | "TEXTURE" => self.palette(op),
                "MOVE" => cp = npt(a.get(1).unwrap_or(&Value::Null)),
                "LINE" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    self.shape(vec![Seg::M(cp), Seg::L(p)], false, true, false, true);
                    cp = p;
                }
                "POLYLINE" | "POLYGON" => {
                    // exec_body has already debited the input point count.
                    let points = a.get(1).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                    let mut segments = vec![Seg::M(cp)];
                    segments.extend(points.iter().map(|point| {
                        cp = npt(point);
                        Seg::L(cp)
                    }));
                    let closed = name == "POLYGON";
                    if closed { segments.push(Seg::Z); }
                    self.shape(segments, closed, true, false, !closed);
                }
                "RECT" | "RRECT" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    let (w, h) = (nf(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null)));
                    let r = if name == "RRECT" { nf(a.get(4).unwrap_or(&Value::Null)) } else { 0.0 };
                    self.shape_outline(rrect_segs(p.0, p.1, w, h, r), true, true, false, false, Outline::Rect(Pt(p.0, p.1), w, h, r));
                    cp = p;
                }
                "CIRCLE" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    let r = nf(a.get(2).unwrap_or(&Value::Null));
                    self.shape_outline(ellipse_segs(p.0, p.1, r, r), true, true, false, false, Outline::Ellipse(Pt(p.0, p.1), r, r));
                    cp = p;
                }
                "ELLIPSE" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    let (rx, ry) = (nf(&op[2]), nf(&op[3]));
                    self.shape_outline(ellipse_segs(p.0, p.1, rx, ry), true, true, false, false, Outline::Ellipse(Pt(p.0, p.1), rx, ry));
                    cp = p;
                }
                "ARC" | "PIE" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    let r = nf(a.get(2).unwrap_or(&Value::Null));
                    let a0 = nf(a.get(3).unwrap_or(&Value::Null)) / 1024.0 * std::f64::consts::TAU;
                    let a1 = (nf(a.get(3).unwrap_or(&Value::Null)) + nf(a.get(4).unwrap_or(&Value::Null))) / 1024.0 * std::f64::consts::TAU;
                    let arcs = f64_i32(((a1 - a0).abs() / std::f64::consts::FRAC_PI_2).ceil().clamp(1.0, 64.0));
                    let generated = usize::try_from(arcs).unwrap_or_default()
                        .saturating_add(if name == "ARC" { 1 } else { 3 });
                    if !self.spend(generated) { return Err(fuel::EXHAUSTED.into()); }
                    let outline = Outline::Arc { center: Pt(p.0, p.1), r, start: nf(&op[3]) / 1024., sweep: nf(&op[4]) / 1024., pie: name == "PIE" };
                    if name == "ARC" {
                        self.shape_outline(arc_segs(p.0, p.1, r, a0, a1, true), false, true, false, true, outline);
                    } else {
                        let mut s = vec![Seg::M(p)];
                        s.extend(arc_segs(p.0, p.1, r, a0, a1, false));
                        s.push(Seg::Z);
                        self.shape_outline(s, true, true, false, false, outline);
                    }
                    cp = p;
                }
                n if n.starts_with("P_") => {
                    if n == "P_END" {
                        if let Some(path) = path.take() {
                            let fl = nu(a.get(1).unwrap_or(&Value::Null));
                            let open = if self.st.marker_row.is_some() {
                                path.segs.split(|s| matches!(s, Seg::M(_)))
                                    .any(|sub| !sub.is_empty() && !matches!(sub.last(), Some(Seg::Z)))
                            } else {
                                !path.segs.iter().any(|s| matches!(s, Seg::Z))
                            };
                            self.shape(path.segs, fl & 1 != 0, fl & 2 != 0, fl & 4 != 0, open);
                            cp = path.cp;
                        }
                    } else {
                        let path = path.get_or_insert_with(|| PathState::new(cp));
                        self.path_op(path, n, a)?;
                        cp = path.cp;
                    }
                }
                "CLIP" => {
                    if let Some(path) = path.take() {
                        let eo = nu(a.get(1).unwrap_or(&Value::Null)) & 1 != 0;
                        self.push_clip(&path.segs, eo);
                        cp = path.cp;
                    }
                }
                "CLIPRECT" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    let segs = rrect_segs(p.0, p.1, nf(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null)), 0.0);
                    self.push_clip(&segs, false);
                    cp = p;
                }
                "TEXT" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    let s = a.get(2).unwrap_or(&Value::Null).as_str().unwrap_or("");
                    let lb = self.lbox_for(lb_body, lb_i);
                    self.lbox_text(p.0, p.1, s, lb.as_ref().map(|x| x.0.clone()), lb.as_ref().is_some_and(|x| x.1));
                    cp = p;
                }
                "FIELD" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    if self.fields.is_none() {
                        self.note_once("Form field outside a matched template; field not drawn.");
                    } else if let Some(text) = self.field_text(nu(a.get(2).unwrap_or(&Value::Null))) {
                        let lb = self.lbox_for(lb_body, lb_i);
                        self.lbox_text(p.0, p.1, &text, lb.as_ref().map(|x| x.0.clone()), lb.as_ref().is_some_and(|x| x.1));
                    }
                    cp = p;
                }
                "TABLE" => {
                    self.table(npt(a.get(1).unwrap_or(&Value::Null)), a.get(2).unwrap_or(&Value::Null));
                    cp = npt(a.get(1).unwrap_or(&Value::Null));
                }
                "TEXTPATH" => {
                    if let Some(path) = path.take() {
                        self.text_on_path(&path.segs, nbyte(a.get(1).unwrap_or(&Value::Null)), nf(a.get(2).unwrap_or(&Value::Null)), a.get(3).unwrap_or(&Value::Null).as_str().unwrap_or(""));
                        cp = path.cp;
                    }
                }
                "QR" => {
                    self.qr(npt(a.get(1).unwrap_or(&Value::Null)), nf(a.get(2).unwrap_or(&Value::Null)).max(1.0), nbyte(a.get(3).unwrap_or(&Value::Null)), a.get(4).and_then(|v| v.as_str()).unwrap_or(""));
                    cp = npt(a.get(1).unwrap_or(&Value::Null));
                }
                "CHART" => {
                    self.chart(npt(a.get(1).unwrap_or(&Value::Null)), nf(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null)), nu(a.get(4).unwrap_or(&Value::Null)), nbyte(a.get(5).unwrap_or(&Value::Null)));
                    cp = npt(a.get(1).unwrap_or(&Value::Null));
                }
                "MAPVIEW" => self.mapview(a),
                "GEOPATH" => self.geopath(nbyte(a.get(1).unwrap_or(&Value::Null)), a.get(2).unwrap_or(&Value::Null), None),
                "GEOMARK" => self.geomark(nf(a.get(1).unwrap_or(&Value::Null)), nf(a.get(2).unwrap_or(&Value::Null)), nu(a.get(3).unwrap_or(&Value::Null)), a.get(4).unwrap_or(&Value::Null).as_str().unwrap_or("")),
                "GROUNDTRACK" => {
                    let Some((start, dur, step)) = groundtrack_timing(a) else {
                        return Err("a satellite ground track has out-of-range timing; it is not drawn".into());
                    };
                    self.groundtrack(nu(a.get(1).unwrap_or(&Value::Null)), start, dur, step);
                }
                "PUSH" => stack.push((self.st.clone(), cp)),
                "POP" => {
                    if let Some((st, p)) = stack.pop() {
                        self.st = st;
                        cp = p;
                    }
                }
                "TRANSLATE" => self.st.concat([1.0, 0.0, 0.0, 1.0, nf(a.get(1).unwrap_or(&Value::Null)), nf(a.get(2).unwrap_or(&Value::Null))], None),
                "SCALE" => self.st.concat([nf(a.get(1).unwrap_or(&Value::Null)) / 256.0, 0.0, 0.0, nf(a.get(2).unwrap_or(&Value::Null)) / 256.0, 0.0, 0.0], None),
                "ROTATE" => {
                    let t = nf(a.get(1).unwrap_or(&Value::Null)) / 1024.0 * std::f64::consts::TAU;
                    let (c, s) = (t.cos(), t.sin());
                    self.st.concat([c, s, -s, c, 0.0, 0.0], a.get(1).and_then(Value::as_i64));
                }
                "MATRIX" => {
                    self.st.concat([
                        nf(a.get(1).unwrap_or(&Value::Null)) / 1024.0, nf(a.get(2).unwrap_or(&Value::Null)) / 1024.0, nf(a.get(3).unwrap_or(&Value::Null)) / 1024.0, nf(a.get(4).unwrap_or(&Value::Null)) / 1024.0, nf(a.get(5).unwrap_or(&Value::Null)), nf(a.get(6).unwrap_or(&Value::Null)),
                    ], None);
                }
                "SYMDEF" => {
                    let body = a.get(2).unwrap_or(&Value::Null);
                    if !admit_copy(body, 128) { return Err(fuel::EXHAUSTED.into()); }
                    if let Some(body) = body.as_array() {
                        self.set_symbol(nu(a.get(1).unwrap_or(&Value::Null)), texture_paint::copy_body(body));
                    }
                }
                "USE" => {
                    let sid = nu(a.get(1).unwrap_or(&Value::Null));
                    let p = npt(a.get(2).unwrap_or(&Value::Null));
                    let sc = nf(a.get(3).unwrap_or(&Value::Null));
                    if let Some(body) = self.syms.get(&sid).cloned() {
                        let saved = self.st.clone();
                        self.st.concat([sc / 16.0, 0.0, 0.0, sc / 16.0, p.0, p.1], None);
                        self.exec(&body);
                        self.st = saved;
                    } else {
                        self.missing_symbol(p.0, p.1, sc, sid);
                    }
                    cp = p;
                }
                "REPEAT" => {
                    let cnt = nu(a.get(1).unwrap_or(&Value::Null)).min(100_000);
                    let (dx, dy, dr) = (nf(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null)), nf(a.get(4).unwrap_or(&Value::Null)));
                    let body = a.get(5).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                    // Price the whole expansion first. One that cannot fit in what is left of the
                    // step budget is refused now instead of being run until the budget gives out.
                    let remaining = MAX_STEPS.saturating_sub(self.steps);
                    let priced = cnt.saturating_mul(repeat_cost(body, remaining, self.depth.saturating_add(1)).saturating_add(1));
                    let cnt = if priced > remaining {
                        self.note_once(STEP_LIMIT_NOTE);
                        0
                    } else { cnt };
                    for i in 0..cnt {
                        // Once the picture holds MAX_CMDS commands nothing more is drawn, so stop turning.
                        if self.over_budget() || !self.admit_op() || self.depth >= MAX_CALL_DEPTH { break; }
                        let t = dr * i as f64 / 1024.0 * std::f64::consts::TAU;
                        let (c, s) = (t.cos(), t.sin());
                        let saved = self.st.clone();
                        let angle = op[4].as_i64().unwrap_or(0).wrapping_mul(i64::try_from(i).unwrap());
                        self.st.concat([c, s, -s, c, dx * i as f64, dy * i as f64], Some(angle));
                        self.exec(body);
                        self.st = saved;
                    }
                }
                "OBJ" => {
                    self.st.dim_view = None;
                    let oid = nu(a.get(1).unwrap_or(&Value::Null));
                    let p = npt(a.get(2).unwrap_or(&Value::Null));
                    let key_work = self.tracks.get(&oid).map_or(0, |props| {
                        (0..=9).filter_map(|n| props.get(&n)).fold(0usize, |n, (_, keys)| n.saturating_add(keys.len()))
                    });
                    if !self.spend(key_work) { return Err(fuel::EXHAUSTED.into()); }
                    let tick = self.t * 100.0;
                    let val = |prop: u64, d: f64| -> f64 {
                        self.tracks.get(&oid).and_then(|m| m.get(&prop)).map(|(e, k)| crate::maps::ease(*e, k, tick)).unwrap_or(d)
                    };
                    let (tx, ty) = (val(0, 0.0), val(1, 0.0));
                    let turn = val(2, 0.0);
                    let rot = turn / 1024.0 * std::f64::consts::TAU;
                    let sc = val(3, 256.0) / 256.0;
                    let opv = val(4, 255.0);
                    let vis = val(5, 1.0);
                    self.st.rot3.0 += val(6, 0.0);
                    self.st.rot3.1 += val(7, 0.0);
                    self.st.rot3.2 += val(8, 0.0);
                    self.st.line_track = self.tracks.get(&oid).and_then(|m| m.get(&9)).map(|(e, k)| crate::maps::ease(*e, k, tick));
                    let (c, s) = (rot.cos(), rot.sin());
                    let mut m = self.st.m;
                    m = mul(m, [1.0, 0.0, 0.0, 1.0, p.0 + tx, p.1 + ty]);
                    m = mul(m, [c * sc, s * sc, -s * sc, c * sc, 0.0, 0.0]);
                    m = mul(m, [1.0, 0.0, 0.0, 1.0, -p.0, -p.1]);
                    if self.st.paint_matrix.is_some() || rot != 0.0 {
                        let pm = mul(self.st.paint_matrix.unwrap_or(self.st.m), [1.0,0.0,0.0,1.0,p.0+tx,p.1+ty]);
                        let angle = crate::casts::f64_i64(turn.round_ties_even());
                        let ps = crate::texture::sin(angle) as f64 * sc / 32768.0;
                        let pc = crate::texture::sin(angle.wrapping_add(256)) as f64 * sc / 32768.0;
                        let pm = mul(pm, [pc,ps,-ps,pc,0.0,0.0]);
                        self.st.paint_matrix = Some(mul(pm,[1.0,0.0,0.0,1.0,-p.0,-p.1]));
                    }
                    self.st.m = m;
                    self.st.object_opacity *= opv.clamp(0.0, 255.0) / 255.0;
                    self.st.alpha = (self.st.local_alpha * self.st.object_opacity).floor();
                    if vis < 0.5 {
                        self.st.hidden = true;
                    }
                    cp = p;
                }
                n if n.starts_with("M3_") => self.m3(n, a)?,
                "LINK" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    let p1 = apply(self.st.m, Pt(p.0 + nf(a.get(2).unwrap_or(&Value::Null)), p.1 + nf(a.get(3).unwrap_or(&Value::Null))));
                    let p0 = apply(self.st.m, p);
                    self.links.push(json!({"x0": p0.0, "y0": p0.1, "x1": p1.0, "y1": p1.1, "action": nu(a.get(4).unwrap_or(&Value::Null)), "target": a.get(5).unwrap_or(&Value::Null).as_str().unwrap_or("")}));
                    cp = p;
                }
                "IMAGE" => {
                    let p = npt(a.get(1).unwrap_or(&Value::Null));
                    self.image(p, nf(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null)), nbyte(a.get(4).unwrap_or(&Value::Null)), a.get(5).unwrap_or(&Value::Null));
                    cp = p;
                }
                "XOPM" => self.note_once(&format!("must-understand extension op {}", nu(a.get(1).unwrap_or(&Value::Null)))),
                "XOP" => {
                    if !self.st.hidden && nu(a.get(1).unwrap_or(&Value::Null)) == 64 {
                        if let Some(program) = self.dimension_program(a.get(2).unwrap_or(&Value::Null)) {
                            crate::dimdraw::draw(self, &program);
                        }
                    }
                }
                n if n.starts_with("PRIV_") => {}
                "SCHEM" => {
                    let hex = a.get(1).and_then(|v| v.get("$hex")).and_then(|v| v.as_str()).unwrap_or("");
                    let custom_slot_zero = !matches!(self.slots.get(&0), Some(Slot::C(0, 0, 0, 255)));
                    let stroke = self.st.stroke;
                    let selected = if stroke > 1 || (stroke == 1 && custom_slot_zero) {
                        stroke
                    } else {
                        self.st.tcolor
                    };
                    let use_theme = selected == 0 || (selected == 1 && !custom_slot_zero);
                    let ink = if use_theme { u64::MAX } else { selected };
                    match crate::schem::read_with_ink(hex, ink, self.st.font) {
                        Ok(scene) => {
                            if !self.st.hidden {
                                let remaining = MAX_CMDS.saturating_sub(self.components.len());
                                let matrix = self.st.m;
                                let transform_box = |[x0, y0, x1, y1]: [f64; 4]| {
                                    let corners = [Pt(x0,y0), Pt(x1,y0), Pt(x1,y1), Pt(x0,y1)]
                                        .map(|p| apply(matrix, p));
                                    [
                                        corners.iter().map(|p| p.0).fold(f64::INFINITY, f64::min),
                                        corners.iter().map(|p| p.1).fold(f64::INFINITY, f64::min),
                                        corners.iter().map(|p| p.0).fold(f64::NEG_INFINITY, f64::max),
                                        corners.iter().map(|p| p.1).fold(f64::NEG_INFINITY, f64::max),
                                    ]
                                };
                                for (i, part) in scene.components.into_iter().take(remaining).enumerate() {
                                    let work = part.labels.len().saturating_add(1)
                                        .saturating_add(part.reference.len()).saturating_add(part.kind.len())
                                        .saturating_add(part.value.len());
                                    if !self.spend(work) { break; }
                                    self.components.push(json!({"source": a.get(1).unwrap_or(&Value::Null).get("source"), "matrix": self.st.m, "index": i, "reference": part.reference, "kind": part.kind,
                                        "grid": part.grid, "rotation": part.rotation, "mirror": part.mirror,
                                        "value": part.value, "bounds": transform_box(part.bounds),
                                        "labels": part.labels.into_iter().map(transform_box).collect::<Vec<_>>()}));
                                }
                            }
                            let saved = self.st.clone();
                            // Scope the fallback to this expansion, including nested schematic ops.
                            let slot = u64::MAX - 1;
                            let previous = if use_theme {
                                let (r, g, b) = schematic_theme_ink(self.bg);
                                self.slots.insert(slot, Slot::C(r, g, b, 255))
                            } else { None };
                            if self.st.tcolor == 1 && !custom_slot_zero { self.st.tcolor = ink; }
                            self.exec(&scene.ops);
                            if use_theme {
                                if let Some(original) = previous { self.slots.insert(slot, original); }
                                else { self.slots.remove(&slot); }
                            }
                            self.st = saved;
                        }
                        Err(e) => return Err(format!("SCHEM: {e}").into()),
                    }
                }
                n if crate::maps::is_map(n) => crate::maps::map_op(self, n, a),
                other => return Err(format!("op {other} is not drawn in this build").into()),
            }
            Ok(())
            };
            let outcome = render_object();
            if fuel::denied() {
                // Exhaustion is render-wide; never turn it into an object omission.
                self.object_failed = previous_failure;
                self.finish_object(checkpoint, false);
                self.note_once(fuel::EXHAUSTED);
                break;
            }
            if let Err(notice) = &outcome {
                self.note_once(notice);
            }
            if !self.st.m.into_iter().all(f64::is_finite) {
                self.fail_object(BAD_GEOMETRY);
            }
            let commit = outcome.is_ok() && !self.object_failed;
            self.object_failed = previous_failure;
            self.finish_object(checkpoint, commit);
            if !commit {
                cp = previous_pen;
                if name.starts_with("P_") || matches!(name, "CLIP" | "TEXTPATH") {
                    path = None;
                }
            }
        }
        self.lbox_group = lb_saved;
        self.st.lbox = lb_saved_state;
    }

    fn path_op(&mut self, path: &mut PathState, name: &str, a: &[Value]) -> ObjectResult {
        match name {
            "P_MOVE" => {
                let p = npt(a.get(1).unwrap_or(&Value::Null));
                if matches!(path.segs.last(), Some(Seg::M(_))) {
                    path.segs.pop();
                }
                path.segs.push(Seg::M(p));
                path.cp = p;
                path.start = p;
                path.last_c = None;
                path.last_q = None;
            }
            "P_LINE" => path.line_to(npt(a.get(1).unwrap_or(&Value::Null))),
            "P_LINES" => {
                let points = a.get(1).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                for p in points.iter().map(npt) {
                    path.line_to(p);
                }
            }
            "P_CUBIC" | "P_CUBICS" => {
                let value = a.get(1).unwrap_or(&Value::Null);
                let groups = if name == "P_CUBIC" { std::slice::from_ref(value) }
                    else { value.as_array().map(Vec::as_slice).unwrap_or_default() };
                for g in groups {
                    path.cubic(npt(&g[0]), npt(&g[1]), npt(&g[2]));
                }
            }
            "P_SCUBIC" | "P_SCUBICS" => {
                let value = a.get(1).unwrap_or(&Value::Null);
                let groups = if name == "P_SCUBIC" { std::slice::from_ref(value) }
                    else { value.as_array().map(Vec::as_slice).unwrap_or_default() };
                for g in groups {
                    let cp = path.cp;
                    let c1 = if let Some(lc) = path.last_c { Pt(2.0 * cp.0 - lc.0, 2.0 * cp.1 - lc.1) } else { cp };
                    path.cubic(c1, npt(&g[0]), npt(&g[1]));
                }
            }
            "P_QUAD" | "P_QUADS" => {
                let value = a.get(1).unwrap_or(&Value::Null);
                let groups = if name == "P_QUAD" { std::slice::from_ref(value) }
                    else { value.as_array().map(Vec::as_slice).unwrap_or_default() };
                for g in groups {
                    path.quad(npt(&g[0]), npt(&g[1]));
                }
            }
            "P_TQUAD" | "P_TQUADS" => {
                let value = a.get(1).unwrap_or(&Value::Null);
                let ends = if name == "P_TQUAD" { std::slice::from_ref(value) }
                    else { value.as_array().map(Vec::as_slice).unwrap_or_default() };
                for e in ends.iter().map(npt) {
                    let cp = path.cp;
                    let c = if let Some(lq) = path.last_q { Pt(2.0 * cp.0 - lq.0, 2.0 * cp.1 - lq.1) } else { cp };
                    path.quad(c, e);
                }
            }
            "P_CATMULL" | "P_CATMULL_CL" => {
                let closed = name.ends_with("_CL");
                let points = a.get(1).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                // Prepay the source point staging and spline/path expansion.
                if !self.spend(points.len().saturating_add(1).saturating_mul(4)) { return Err(fuel::EXHAUSTED.into()); }
                let pts: Vec<_> = std::iter::once(path.cp).chain(points.iter().map(npt)).collect();
                let cubs = catmull_to_cubics(&pts, closed);
                for (_, c1, c2, p3) in &cubs {
                    path.cubic(*c1, *c2, *p3);
                }
                if closed {
                    path.segs.push(Seg::Z);
                    if let Some(&first) = pts.first() { path.cp = first; }
                }
            }
            "P_BSPLINE" | "P_BSPLINE_CL" => {
                let closed = name.ends_with("_CL");
                let points = a.get(1).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                // Prepay the source point staging and spline/path expansion.
                if !self.spend(points.len().saturating_add(1).saturating_mul(4)) { return Err(fuel::EXHAUSTED.into()); }
                let pts: Vec<_> = std::iter::once(path.cp).chain(points.iter().map(npt)).collect();
                let cubs = bspline_to_cubics(&pts, closed);
                if cubs.is_empty() {
                    return Err("a B-spline has too few control points; it is not drawn".into());
                }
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
        Ok(())
    }

    fn table(&mut self, pos: Pt, body: &Value) {
        let flags = nu(&body[0]);
        let colw = body[1].as_array().map(Vec::as_slice).unwrap_or_default();
        let rowh = nf(&body[2]);
        let cells = body[3].as_array().map(Vec::as_slice).unwrap_or_default();
        // Pay before the width sum and grid/stripe scans. Individual cell
        // visits and the eventual text/geometry expansions charge separately.
        if !self.spend(cells.len().saturating_mul(3).saturating_add(colw.len().saturating_mul(2))) { return; }
        let w: f64 = colw.iter().map(nf).sum();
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
            let mut r = if flags & 1 == 0 { 1usize } else { 2 };
            while r < cells.len() {
                if !self.spend(1) { break; }
                self.shape(rrect_segs(pos.0, pos.1 + r as f64 * rowh, w, rowh, 0.0), true, false, false, false);
                let Some(next) = r.checked_add(2) else { break };
                r = next;
            }
            self.st.alpha = saved_a;
            self.st.stroke = saved_s;
        }
        let hh = rowh * nrows;
        self.shape(rrect_segs(pos.0, pos.1, w, hh, 0.0), false, true, false, false);
        for r in 1..cells.len() {
            if !self.spend(1) { return; }
            let y = pos.1 + r as f64 * rowh;
            self.shape(vec![Seg::M(Pt(pos.0, y)), Seg::L(Pt(pos.0 + w, y))], false, true, false, true);
        }
        let mut x = pos.0;
        for c in colw.iter().take(colw.len().saturating_sub(1)) {
            if !self.spend(1) { return; }
            x += nf(c);
            self.shape(vec![Seg::M(Pt(x, pos.1)), Seg::L(Pt(x, pos.1 + hh))], false, true, false, true);
        }
        let pad = (self.st.tsize * 0.4).max(2.0);
        for (r, row) in cells.iter().enumerate() {
            let mut x = pos.0;
            let Some(row) = row.as_array() else { continue };
            for (c, cellv) in colw.iter().zip(row.iter()) {
                if !self.spend(1) { return; }
                let is_field = cellv.get(0).and_then(Value::as_str) == Some("F");
                if is_field && self.fields.is_none() {
                    self.fail_object("Form field outside a matched template; field not drawn.");
                    return;
                }
                let field = is_field.then(|| self.field_text(nu(&cellv[1]))).flatten();
                let cell = if is_field { field.as_deref().unwrap_or("") } else { cellv.as_str().unwrap_or("") };
                let by = pos.1 + r as f64 * rowh + rowh / 2.0 + self.st.tsize / 2.0;
                let mul = if r == 0 && flags & 1 != 0 { 1.6 } else { 1.0 };
                self.text_at(x + pad, by, cell, Some(0), mul);
                if fuel::denied() { return; }
                x += nf(c);
            }
        }
    }

    fn text_on_path(&mut self, segs: &[Seg], align: u8, offset: f64, s: &str) {
        let style = self.st.selected.take();
        let markers = std::mem::take(&mut self.st.markers);
        let marker_row = self.st.marker_row.take();
        self.text_on_path_inner(segs, align, offset, s);
        self.st.marker_row = marker_row;
        self.st.markers = markers;
        self.st.selected = style;
    }

    fn text_on_path_inner(&mut self, segs: &[Seg], align: u8, offset: f64, s: &str) {
        if self.st.hidden || s.is_empty() || self.over_budget() { return; }
        if !self.spend(segs.len().saturating_mul(24)) { return; }
        let lines = flatten(segs, 24);
        let point_count = lines.iter().fold(0usize, |n, line| n.saturating_add(line.len()));
        // Flattened-point staging, the arc-length array, and glyph searches.
        if !self.spend(point_count.saturating_mul(s.len().saturating_add(2))) { return; }
        let pts: Vec<Pt> = lines.into_iter().flatten().collect();
        let [first, second, ..] = pts.as_slice() else { return };
        let [.., before_last, last] = pts.as_slice() else { return };
        let mut cum = vec![0.0];
        for (p, q) in pts.iter().zip(pts.iter().skip(1)) {
            let distance = cum.last().copied().unwrap_or_default() + (q.0 - p.0).hypot(q.1 - p.1);
            if !distance.is_finite() { self.fail_object(BAD_GEOMETRY); return; }
            cum.push(distance);
        }
        let ltot = *cum.last().unwrap();
        let size = self.st.tsize;
        let k = size / hershey::CAP;
        let face = self.text_face();
        let fid = if face.is_some() { 0 } else { outline::hershey_fallback_id(self.st.font) };
        if face.is_some_and(|face| !face.charge_work(s, |units| self.spend(units))) { return; }
        let widths: Vec<f64> = s.chars().map(|ch| match face {
            Some(face) => face.char_width(ch, size),
            None => hershey::advance_width(fid, ch.encode_utf8(&mut [0; 4]), size),
        }).collect();
        let wt: f64 = widths.iter().sum();
        let s0 = offset + if align == 0 { 0.0 } else if align == 1 { (ltot - wt) / 2.0 } else { ltot - wt };
        if !wt.is_finite() || !s0.is_finite() { self.fail_object(BAD_GEOMETRY); return; }
        let at = |d: f64| -> (Pt, f64) {
            if d < 0.0 || d > ltot {
                let (p, q, base, e) = if d < 0.0 {
                    (first, second, first, d)
                } else {
                    (before_last, last, last, d - ltot)
                };
                let ang = (q.1 - p.1).atan2(q.0 - p.0);
                return (Pt(base.0 + e * ang.cos(), base.1 + e * ang.sin()), ang);
            }
            for ((p, q), (start, end)) in pts.iter().zip(pts.iter().skip(1))
                .zip(cum.iter().zip(cum.iter().skip(1)))
            {
                if *end >= d {
                    let seg = if end == start { 1. } else { end - start };
                    let u = (d - start) / seg;
                    let ang = (q.1 - p.1).atan2(q.0 - p.0);
                    return (Pt(p.0 + (q.0 - p.0) * u, p.1 + (q.1 - p.1) * u), ang);
                }
            }
            (*last, 0.0)
        };
        let mut out = Vec::new();
        let mut filled = Vec::new();
        let mut pos = s0;
        for (ch, wch) in s.chars().zip(widths.iter()) {
            let ((cx, cy), ang) = { let (p, a) = at(pos + wch / 2.0); ((p.0, p.1), a) };
            pos += wch;
            if let Some((face, id)) = face.and_then(|face| face.glyph(ch).map(|id| (face, id))) {
                face.glyph_at(id, Pt(cx, cy), size, ang, &mut filled);
                continue;
            }
            let (ca, sa) = (ang.cos(), ang.sin());
            if !self.spend(hershey::glyph_work(fid, ch).saturating_mul(4)) { return; }
            let (_, strokes) = hershey::text_layout(fid, &ch.to_string());
            for stroke in strokes {
                if stroke.is_empty() {
                    continue;
                }
                let mut seg = Vec::new();
                for (px, py) in stroke {
                    let (lx, ly) = (px * k - wch / 2.0, py * k);
                    seg.push(Pt(cx + lx * ca - ly * sa, cy + lx * sa + ly * ca));
                }
                let Some((&first, rest)) = seg.split_first() else { continue };
                out.push(Seg::M(first));
                if rest.is_empty() { out.push(Seg::L(first)); }
                for p in rest {
                    out.push(Seg::L(*p));
                }
            }
        }
        self.fill_text(filled);
        let saved_cap = self.st.capjoin;
        let saved_dash = self.st.dash.clone();
        let saved_fill = self.st.fill;
        let saved_stroke = self.st.stroke;
        let saved_w = self.st.width;
        self.st.capjoin = 5;
        self.st.dash = Arc::from([]);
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
        self.st.dash = Arc::from([]);
        self.st.fill = 0;
        self.st.stroke = 0;
        // orange via a temporary slot
        self.set_slot(250, Slot::C(200, 80, 0, 255));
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
        self.st = saved;
    }

    fn qr(&mut self, p: Pt, module: f64, ecc: u8, data: &str) {
        use qrcode::{Color, EcLevel, QrCode};
        let level = match ecc & 3 {
            0 => EcLevel::L,
            1 => EcLevel::M,
            2 => EcLevel::Q,
            _ => EcLevel::H,
        };
        if data.len() > 7089 || !self.spend(data.len().saturating_mul(16)) { return; }
        let Ok(code) = QrCode::with_error_correction_level(data.as_bytes(), level) else {
            self.note_once("QR data could not be encoded");
            return;
        };
        let n = code.width();
        if !self.spend(n.saturating_mul(n)) { return; }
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
                        let Some(next) = c1.checked_add(1) else { break };
                        c1 = next;
                    }
                    let Some(count) = c1.checked_sub(c).filter(|&count| count > 0) else { break };
                    segs.extend(rrect_segs(p.0 + c as f64 * module, p.1 + r as f64 * module, count as f64 * module, module, 0.0));
                    c = c1;
                } else {
                    let Some(next) = c.checked_add(1) else { break };
                    c = next;
                }
            }
        }
        self.shape(segs, true, false, false, false);
        self.st.fill = saved;
    }

    fn chart(&mut self, pos: Pt, w: f64, h: f64, did: u64, style: u8) {
        let Some(ds) = self.datasets.get(&did).cloned() else { return };
        let attrs = ds.get(2).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
        let series = ds.get(3).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
        if !self.spend(attrs.len().saturating_mul(12).saturating_add(series.len())) { return; }
        let attr = |key: u64| attrs.iter().find(|p| nu(&p[0]) == key);
        const SCALE_NOTE: &str = "a chart has an out-of-range numeric scale; it is not drawn";
        let Some(yexp) = chart_scale(attr(10).map(|p| ni(&p[1])).unwrap_or_default()) else {
            self.note_once(SCALE_NOTE);
            return;
        };
        let mut vals = Vec::new();
        let mut parsed: Vec<(String, Vec<f64>)> = Vec::new();
        for s in series {
            let name = s.get(0).and_then(Value::as_str).unwrap_or("");
            let values = s.get(1).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
            if !self.spend(values.len().saturating_mul(3).saturating_add(name.len())) { return; }
            let name = name.to_string();
            let vs: Vec<f64> = values.iter().map(nf).collect();
            for v in &vs {
                let scaled = *v * yexp;
                if !scaled.is_finite() {
                    self.note_once(SCALE_NOTE);
                    return;
                }
                vals.push(scaled);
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
            hi = lo + 1.0_f64.max(lo.abs() * f64::EPSILON);
        }
        if !(hi - lo).is_finite() || hi <= lo {
            self.note_once(SCALE_NOTE);
            return;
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
        self.text_at(x - 2.0, y + tsize, &format_g(hi), Some(2), 1.0);
        self.text_at(x - 2.0, y + h, &format_g(lo), Some(2), 1.0);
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
        for ((si, (name, s)), col) in parsed.iter().enumerate().zip(colors.iter().copied().cycle()) {
            let Ok(series) = u64::try_from(si) else { break };
            let (Some(slot), Some(paint)) = (220u64.checked_add(series), 221u64.checked_add(series)) else { break };
            self.set_slot(slot, Slot::C(col.0, col.1, col.2, 255));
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
                if let [first, second, rest @ ..] = pts.as_slice() {
                    let mut segs = vec![Seg::M(*first), Seg::L(*second)];
                    segs.extend(rest.iter().copied().map(Seg::L));
                    self.st.fill = 0;
                    self.st.stroke = paint;
                    self.st.width = 2.4;
                    self.st.capjoin = 5;
                    self.st.dash = Arc::from([]);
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
        self.st = saved;
    }

    #[deny(clippy::arithmetic_side_effects)]
    fn admit_groundtrack(&mut self, orb: &Value, start: i64, dur: i64, step: i64) -> Option<Vec<(f64, f64)>> {
        // SGP4 is slow. A real pass is a few hundred points; cap the points one picture may ask for.
        let want = crate::track::point_count(dur, step);
        let Some(left) = self.track_points_left.checked_sub(want).filter(|_| want <= 20_000) else {
            self.note_once("a satellite ground track asks for more points than the viewer computes; it is not drawn");
            return None;
        };
        let Some(tr) = crate::track::ground_track_metered(orb, start, dur, step, &mut self.resonance_work_left) else {
            self.note_once("a satellite ground track exceeds the viewer's resonance work limit; it is not drawn");
            return None;
        };
        self.track_points_left = left;
        Some(tr)
    }

    fn groundtrack(&mut self, oid: u64, start: i64, dur: i64, step: i64) {
        let Some(orb) = self.orbits.get(&oid).cloned() else { return };
        let Some(tr) = self.admit_groundtrack(&orb, start, dur, step) else { return };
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
        let Some((mime, bytes)) = self.raster_admit(codec, data) else {
            self.note_once(crate::raster::NOTICE);
            if !self.over_budget() && self.spend(16) {
                let mut segs = rrect_segs(p.0, p.1, w, h, 0.0);
                segs.extend([Seg::M(p), Seg::L(Pt(p.0 + w, p.1 + h)),
                    Seg::M(Pt(p.0 + w, p.1)), Seg::L(Pt(p.0, p.1 + h))]);
                self.cmds.push(Cmd {
                    styled: None,
                    miter_limit: None,
                    form_title: None,
                    segs: tf_segs(self.st.m, &segs),
                    fill: None,
                    stroke: Some(Paint::Solid(88, 88, 88, 255)),
                    width: 1.0,
                    capjoin: 0,
                    dash: Arc::new([]),
                    dashoff: 0.0,
                    evenodd: false,
                    clips: self.st.clips.clone(),
                    cls: None,
                });
            }
            return;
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

    #[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
    fn raster_admit(&mut self, codec: u8, data: &Value) -> Option<(&'static str, Vec<u8>)> {
        use crate::raster;
        let mime = raster::mime(codec)?;
        let raw = data.get("$hex").and_then(Value::as_str).or_else(|| data.as_str())?;
        let count = raw.len().checked_div(2)?;
        if !raw.len().is_multiple_of(2) || count == 0 || count > raster::MAX_BYTES ||
            raw.len().checked_add(raster::FALLBACK_RESERVE)? > crate::fuel::remaining() ||
            !self.spend(raw.len()) {
            return None;
        }
        let (pairs, _) = raw.as_bytes().as_chunks::<2>();
        let nibble = |b| u8::try_from(char::from(b).to_digit(16)?).ok();
        let bytes = pairs.iter().map(|&[a,b]| Some((nibble(a)? << 4) | nibble(b)?))
            .collect::<Option<Vec<_>>>()?;
        let pixels = crate::fuel::remaining().saturating_sub(raster::FALLBACK_RESERVE);
        let limit = u32::try_from(pixels).unwrap_or(u32::MAX);
        let (w,h) = raster::dimensions(codec, &bytes, limit)?;
        self.spend(usize::try_from(w.checked_mul(h)?).ok()?).then_some((mime, bytes))
    }

    fn mapview(&mut self, a: &[Value]) {
        let p = npt(a.get(1).unwrap_or(&Value::Null));
        let (w, h) = (nf(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null)));
        let mv = Mv {
            x: p.0, y: p.1, w, h,
            la0: nf(a.get(4).unwrap_or(&Value::Null)) / 1e5, lo0: nf(a.get(5).unwrap_or(&Value::Null)) / 1e5, la1: nf(a.get(6).unwrap_or(&Value::Null)) / 1e5, lo1: nf(a.get(7).unwrap_or(&Value::Null)) / 1e5,
            proj: nbyte(a.get(8).unwrap_or(&Value::Null)),
        };
        let basemap = nu(a.get(9).unwrap_or(&Value::Null));
        let merc_lat = |lat: f64| lat.clamp(-85.05, 85.05);
        let valid_extent = match mv.proj {
            0 => mv.la0 != mv.la1 && mv.lo0 != mv.lo1,
            1 => merc_lat(mv.la0) != merc_lat(mv.la1) && mv.lo0 != mv.lo1,
            2 => mv.la1 > 0.,
            _ => false,
        };
        if !(mv.w > 0.0 && mv.h > 0.0 && valid_extent) {
            self.fail_object("Map with an invalid extent is not drawn.");
            return;
        }
        self.reset_map_labels();
        if fuel::denied() { return; }
        self.st.map = Some(mv.clone());
        self.st.map_outer = self.st.clips.clone();
        let frame = if mv.proj == 2 {
            ellipse_segs(p.0 + w / 2.0, p.1 + h / 2.0, w.min(h) / 2.0, w.min(h) / 2.0)
        } else {
            rrect_segs(p.0, p.1, w, h, 0.0)
        };
        self.push_clip(&frame, false);
        if self.object_failed || fuel::denied() { return; }
        let bm = basemap & 15;
        let interactive = self.local_maps && !self.st.hidden;
        if interactive && !self.spend(self.slots.len()) { return; }
        let saved = interactive.then(|| (self.mark.clone(), self.st.clone(), self.slots.clone()));
        if interactive {
            self.mark = Some(format!("map-base-{}", self.tile_plans.len()));
        }
        if interactive || bm == 2 || (mv.proj == 2 && bm == 0) {
            let saved_f = self.st.fill;
            let saved_s = self.st.stroke;
            self.set_slot(248, Slot::C(if interactive || bm == 2 { 214 } else { 246 }, if interactive || bm == 2 { 232 } else { 244 }, if interactive || bm == 2 { 246 } else { 236 }, 255));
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
            if let Some(plan) = plan.as_object_mut() { plan.insert("matrix".into(), json!(self.st.m)); }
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
        let Ok(ops) = crate::maps::land_ops() else {
            self.note_once(crate::maps::LAND_UNAVAILABLE);
            return;
        };
        let saved_f = self.st.fill;
        let saved_s = self.st.stroke;
        let saved_w = self.st.width;
        self.set_slot(246, Slot::C(221, 234, 200, 255));
        self.set_slot(247, Slot::C(150, 160, 140, 255));
        self.st.fill = 247;
        self.st.stroke = 248;
        self.st.width = 1.0;
        for op in ops {
            if op[0].as_str() == Some("GEOPATH") {
                self.geopath(nbyte(&op[1]), &op[2], Some((247, 248)));
            }
        }
        self.st.fill = saved_f;
        self.st.stroke = saved_s;
        self.st.width = saved_w;
    }

    pub(crate) fn geopath(&mut self, flags: u8, gl: &Value, paint: Option<(u64, u64)>) {
        let Some(mv) = self.st.map.clone() else { return };
        let pts = gl.get(1).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
        if !self.spend(pts.len()) { return; }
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
        if self.st.lbox.as_ref().is_some_and(|b| b.nosym) {
            // the label box replaces the marker symbol
        } else if sym != 0 && self.syms.contains_key(&sym) {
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
            if !self.map_label_lb(p.0, p.1, label, self.st.tsize, Some(Pt(p.0 + 5.0, py))) {
                self.map_label(p.0, p.1, label, p.0 + 5.0, py);
            }
        }
    }

    pub(crate) fn project(&self, mv: &Mv, lat: f64, lon: f64) -> Pt {
        if mv.proj == 2 {
            crate::maps::set_sphere(self.st.mapopt.sphere);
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
            let lon = (mv.lo0.min(mv.lo1) / step).ceil() * step;
            let hi = mv.lo0.max(mv.lo1);
            for lon in map_steps(lon, hi + 1e-6, step) {
                if !self.spend(2) { break; }
                let a = self.project(mv, mv.la0, lon);
                let b = self.project(mv, mv.la1, lon);
                self.shape(vec![Seg::M(a), Seg::L(b)], false, true, false, true);
            }
            let lat = (mv.la1.min(mv.la0) / step).ceil() * step;
            let top = mv.la0.max(mv.la1);
            for lat in map_steps(lat, top + 1e-6, step) {
                if !self.spend(2) { break; }
                let a = self.project(mv, lat, mv.lo0);
                let b = self.project(mv, lat, mv.lo1);
                self.shape(vec![Seg::M(a), Seg::L(b)], false, true, false, true);
            }
        }
        self.st = saved;
    }

    fn osm_placeholders(&mut self, mv: &Mv) {
        if !self.spend(1) { return; }
        let saved = self.st.clone();
        let saved_mark = self.mark.replace("tileph".into());
        let saved_slot = self.slots.insert(244, Slot::C(236, 236, 232, 255));
        self.st.fill = 245;
        self.st.stroke = 0;
        self.st.dash = Arc::from([]);
        self.shape(rrect_segs(mv.x, mv.y, mv.w, mv.h, 0.0), true, false, false, false);
        let span = (mv.lo1 - mv.lo0).abs().max(1e-6);
        let z = f64_i32((360.0 * mv.w / (span * 128.0)).log2().round().clamp(0.0, 18.0));
        let n = 2f64.powi(z);
        let tx = |lon: f64| (lon + 180.0) / 360.0 * n;
        let ty = |lat: f64| {
            let lat = lat.clamp(-85.05, 85.05);
            (1.0 - (std::f64::consts::FRAC_PI_4 + lat.to_radians() / 2.0).tan().ln() / std::f64::consts::PI) / 2.0 * n
        };
        self.st.fill = 0;
        self.st.stroke = 4;
        self.st.width = 1.0;
        self.st.dash = Arc::from([3.0, 3.0]);
        self.st.tsize = 7.0;
        self.st.tcolor = 3;
        let i0 = f64_i32(tx(mv.lo0.min(mv.lo1).clamp(-180.0, 180.0)).floor());
        let i1 = f64_i32(tx(mv.lo0.max(mv.lo1).clamp(-180.0, 180.0)).floor());
        let j0 = f64_i32(ty(mv.la0.max(mv.la1)).floor());
        let j1 = f64_i32(ty(mv.la0.min(mv.la1)).floor());
        // placeholders for at most a 12 x 12 block of tiles; a plan never names more than 40
        let i1 = i1.min(i0.saturating_add(11));
        let (j0, j1) = (j0.min(j1), j0.max(j1).min(j0.min(j1).saturating_add(11)));
        'tiles: for i in i0..=i1 {
            for j in j0..=j1 {
                if !self.spend(1) { break 'tiles; }
                let lon_a = i as f64 / n * 360.0 - 180.0;
                let Some(next_i) = i.checked_add(1) else { continue };
                let lon_b = f64::from(next_i) / n * 360.0 - 180.0;
                let lat_a = (std::f64::consts::PI * (1.0 - 2.0 * j as f64 / n)).sinh().atan().to_degrees();
                let Some(next_j) = j.checked_add(1) else { continue };
                let lat_b = (std::f64::consts::PI * (1.0 - 2.0 * f64::from(next_j) / n)).sinh().atan().to_degrees();
                let p = self.project(mv, lat_a, lon_a);
                let q = self.project(mv, lat_b, lon_b);
                self.shape(rrect_segs(p.0.min(q.0), p.1.min(q.1), (q.0 - p.0).abs(), (q.1 - p.1).abs(), 0.0), false, true, false, false);
                let (cx, cy) = ((p.0 + q.0) / 2.0, (p.1 + q.1) / 2.0);
                self.text_at(cx, cy - 2.0, &format!("OSM {z}/{i}/{j}"), Some(1), 1.0);
                self.text_at(cx, cy + 8.0, "placeholder: tile not cached", Some(1), 1.0);
            }
        }
        self.mark = saved_mark;
        self.st = saved;
        if let Some(slot) = saved_slot {
            self.slots.insert(244, slot);
        } else {
            self.slots.remove(&244);
        }
    }

    /// Paints the credit plates. Only when `RenderOpts::attributions` asks for it: by default the apps
    /// omit them and list the credits on their About screen (ADR 0006, ADR 0012). Every element drawn
    /// here carries the class `scribe-attribution`, so a caller can also find and drop it structurally.
    fn paint_attributions(&mut self) {
        let attrs = std::mem::take(&mut self.attributions);
        let mut seen = std::collections::HashSet::new();
        for (m, mv, text, clips) in attrs {
            if !self.spend(text.len().saturating_add(1)) { break; }
            if !seen.insert(text.clone()) {
                continue;
            }
            let size = 6.5;
            let tw = (text.chars().count() as f64 * size * 0.46 + 8.0).min(mv.w - 6.0).max(12.0);
            let checkpoint = self.begin_object();
            let previous_failure = std::mem::replace(&mut self.object_failed, false);
            let saved = self.st.clone();
            self.st.m = m;
            self.st.clips = clips;
            self.set_slot(241, Slot::C(255, 255, 255, 215));
            self.st.fill = 242;
            self.st.stroke = 0;
            let mark = self.mark.replace(ATTRIBUTION_CLASS.into());
            self.shape(rrect_segs(mv.x + mv.w - tw - 2.0, mv.y + mv.h - size - 6.0, tw, size + 5.0, 0.0), true, false, false, false);
            self.mark = mark;
            let origin = apply(m, Pt(mv.x + mv.w - tw + 2.0, mv.y + mv.h - 4.0));
            self.tags.push(Tag { x: origin.0, y: origin.1, size, text, fill: "#333".into(), anchor: "start".into(), cls: Some(ATTRIBUTION_CLASS.into()) });
            self.st = saved;
            let commit = !fuel::denied() && !self.object_failed;
            self.object_failed = previous_failure;
            self.finish_object(checkpoint, commit);
            if fuel::denied() { break; }
        }
    }

    fn paint_badge(&mut self) {
        let Some(ok) = self.badge else { return };
        let label = if ok { "verified" } else { "unverified" };
        let (r, g, b) = if ok { (20u8, 110, 50) } else { (140, 40, 20) };
        self.set_slot(239, Slot::C(255, 255, 255, 230));
        self.set_slot(240, Slot::C(r, g, b, 255));
        let saved = self.st.clone();
        self.st.m = IDENT;
        self.st.clips = None;
        self.st.fill = 241;
        self.st.stroke = 0;
        self.st.width = 1.0;
        let w = 78.0;
        self.shape(rrect_segs(self.w - w - 8.0, self.h - 22.0, w, 16.0, 3.0), true, false, false, false);
        self.st.tcolor = 2;
        self.st.tsize = 8.0;
        self.st.width = 1.2;
        self.text_at(self.w - w / 2.0 - 8.0, self.h - 10.0, label, Some(1), 1.0);
        self.st = saved;
    }

    fn m3(&mut self, name: &str, a: &[Value]) -> ObjectResult {
        match name {
            "M3_LATHE" | "M3_EXTRUDE" => {
                let id = nu(a.get(1).unwrap_or(&Value::Null));
                let flags = nu(a.get(3).unwrap_or(&Value::Null));
                let paint = nu(a.get(4).unwrap_or(&Value::Null));
                let profile = a.get(5).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                if name == "M3_LATHE" && profile.is_empty() {
                    return Err("a lathe profile has no points; it is not drawn".into());
                }
                let xy = |point: &Value| { let Pt(x, y) = npt(point); (x, y) };
                let admitted = if name == "M3_LATHE" {
                    self.scene.lathe_from(id, profile, usize::try_from(nu(a.get(2).unwrap_or(&Value::Null))).unwrap_or(usize::MAX), flags, paint, xy)
                } else {
                    self.scene.extrude_from(id, profile, nf(a.get(2).unwrap_or(&Value::Null)), paint, xy)
                };
                if !admitted { return Err(fuel::EXHAUSTED.into()); }
            }
            "M3_MESH" => {
                let array = |i| a.get(i).and_then(Value::as_array).map(Vec::as_slice);
                let verts = array(3).ok_or("invalid mesh vertices")?;
                let faces = array(4).ok_or("invalid mesh faces")?;
                self.scene.mesh_from(nu(a.get(1).unwrap_or(&Value::Null)), nu(a.get(2).unwrap_or(&Value::Null)),
                    verts, faces, |v| Some((v.get(0)?.as_f64()?, v.get(1)?.as_f64()?, v.get(2)?.as_f64()?)),
                    |f| f.as_array().map(Vec::as_slice), |i| usize::try_from(i.as_u64()?).ok())?;
            }
            "M3_WIRE" => {
                let id = nu(a.get(1).unwrap_or(&Value::Null));
                let paint = nu(a.get(2).unwrap_or(&Value::Null));
                let width = nf(a.get(3).unwrap_or(&Value::Null));
                let lines = a.get(4).and_then(Value::as_array).map(Vec::as_slice).unwrap_or_default();
                if !self.scene.wire_from(id, paint, width, lines,
                    |line| line.as_array().map(Vec::as_slice).unwrap_or_default(),
                    |p| (nf(&p[0]), nf(&p[1]), nf(&p[2])),
                ) {
                    self.note_once(fuel::EXHAUSTED);
                }
            }
            "M3_PLACE" => {
                let gid = nu(a.get(1).unwrap_or(&Value::Null));
                let child = nu(a.get(2).unwrap_or(&Value::Null));
                let pos = (nf(a.get(3).unwrap_or(&Value::Null)), nf(a.get(4).unwrap_or(&Value::Null)), nf(a.get(5).unwrap_or(&Value::Null)));
                let rot = (nf(a.get(6).unwrap_or(&Value::Null)), nf(a.get(7).unwrap_or(&Value::Null)), nf(a.get(8).unwrap_or(&Value::Null)));
                let sc = nf(a.get(9).unwrap_or(&Value::Null)) / 256.0;
                let paint = nu(a.get(10).unwrap_or(&Value::Null));
                let anim = nu(a.get(11).unwrap_or(&Value::Null));
                self.scene.place(gid, child, rot, pos, sc, paint, anim);
            }
            "M3_REPEAT" => {
                let gid = nu(a.get(1).unwrap_or(&Value::Null));
                let child = nu(a.get(2).unwrap_or(&Value::Null));
                let cnt = nu(a.get(3).unwrap_or(&Value::Null)).min(10_000);
                let (tx, ty, tz) = (nf(a.get(4).unwrap_or(&Value::Null)), nf(a.get(5).unwrap_or(&Value::Null)), nf(a.get(6).unwrap_or(&Value::Null)));
                let (rx, ry, rz) = (nf(a.get(7).unwrap_or(&Value::Null)), nf(a.get(8).unwrap_or(&Value::Null)), nf(a.get(9).unwrap_or(&Value::Null)));
                let paint = nu(a.get(10).unwrap_or(&Value::Null));
                let next_steps = self.steps.saturating_add(cnt);
                if next_steps > MAX_STEPS {
                    return Err("this picture is larger than the viewer's safety limit; the rest is not drawn".into());
                }
                if !self.spend(usize::try_from(cnt).unwrap_or(usize::MAX))
                    || !self.scene.place_repeat(gid, child, cnt, (rx, ry, rz), (tx, ty, tz), paint)
                {
                    return Err(fuel::EXHAUSTED.into());
                }
                self.steps = next_steps;
            }
            "M3_CAMERA" => {
                let dist = nf(a.get(3).unwrap_or(&Value::Null));
                let dist = if self.view_dist_mul > 0.0 { dist * self.view_dist_mul } else { dist };
                self.scene.camera = (nf(a.get(1).unwrap_or(&Value::Null)) + self.view_yaw, nf(a.get(2).unwrap_or(&Value::Null)) + self.view_pitch, dist);
            }
            "M3_LIGHT" => self.scene.light = (nf(a.get(1).unwrap_or(&Value::Null)), nf(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null))),
            "M3_DRAW" => self.draw3d(nu(a.get(1).unwrap_or(&Value::Null)), npt(a.get(2).unwrap_or(&Value::Null)), nf(a.get(3).unwrap_or(&Value::Null)), nu(a.get(4).unwrap_or(&Value::Null)), a.get(5).and_then(Value::as_str)),
            "MORPH" | "PMORPH" => {}
            _ => return Err(format!("{name} is not drawn in this build").into()),
        }
        Ok(())
    }

    fn draw3d(&mut self, gid: u64, pos: Pt, sc16: f64, mode: u64, source: Option<&str>) {
        self.st.dim_view = None;
        if self.st.hidden {
            return;
        }
        let sc16 = if self.scene.camera.2 == 0.0 && self.view_dist_mul > 0.0 { sc16 / self.view_dist_mul } else { sc16 };
        self.st.dim_view = Some(self.scene.annotation_view(self.st.rot3, pos, sc16 / 16.0));
        let tick = self.t * 100.0;
        let tracks = &self.tracks;
        let prims = self.scene.project(gid, self.st.rot3, |oid| {
            let val = |p: u64| tracks.get(&oid).and_then(|m| m.get(&p)).map(|(e, keys)| {
                if fuel::charge(keys.len()) { crate::maps::ease(*e, keys, tick) } else { 0.0 }
            }).unwrap_or(0.0);
            (val(6), val(7), val(8))
        }, pos.0, pos.1, sc16 / 16.0);
        let alpha = self.st.alpha / 255.0;
        let mut bounds = [f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY];
        for (face, pts, paint, extra, _) in prims {
            let col = self.color_of(paint);
            let [first, second, rest @ ..] = pts.as_slice() else { continue };
            // This is segment construction; shape() independently debits its transform.
            if !self.spend(pts.len().saturating_add(usize::from(face))) { break; }
            for pt in &pts {
                bounds = [bounds[0].min(pt.0),bounds[1].min(pt.1),bounds[2].max(pt.0),bounds[3].max(pt.1)];
            }
            let mut segs = vec![Seg::M(*first), Seg::L(*second)];
            segs.extend(rest.iter().copied().map(Seg::L));
            if face {
                segs.push(Seg::Z);
                let sh = if mode & 1 != 0 { extra } else { 1.0 };
                let fc = (f64_u8(f64::from(col.0) * sh), f64_u8(f64::from(col.1) * sh), f64_u8(f64::from(col.2) * sh), f64_u8(f64::from(col.3) * alpha));
                let ec = (f64_u8(f64::from(col.0) * sh * 0.55), f64_u8(f64::from(col.1) * sh * 0.55), f64_u8(f64::from(col.2) * sh * 0.55), f64_u8(255.0 * alpha));
                let saved = self.st.clone();
                self.st.m = IDENT;
                self.st.capjoin = 5;
                self.st.dash = Arc::from([]);
                self.set_slot(240, Slot::C(fc.0, fc.1, fc.2, fc.3));
                self.set_slot(241, Slot::C(ec.0, ec.1, ec.2, ec.3));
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
                self.st = saved;
            } else {
                let saved = self.st.clone();
                self.st.m = IDENT;
                self.st.capjoin = 5;
                self.st.dash = Arc::from([]);
                self.set_slot(240, Slot::C(col.0, col.1, col.2, f64_u8(f64::from(col.3) * alpha)));
                self.st.fill = 0;
                self.st.stroke = 241;
                self.st.width = (extra).max(1.0);
                self.shape(segs, false, true, false, true);
                self.st = saved;
            }
        }
        if let Some(source) = source.filter(|_| bounds.iter().all(|x| x.is_finite()) && self.projections.len() < MAX_CMDS) {
            self.projections.push(json!({"source":source,"bounds":bounds}));
        }
    }

    fn banner(&mut self, lines: &[String]) {
        if lines.is_empty() {
            return;
        }
        let saved = self.st.clone();
        self.st = St::fresh();
        self.st.clips = None;
        let tsize = 9.0;
        let pad = 6.0;
        let gap = 4.0;
        self.st.tsize = tsize;
        let max_w = (self.w - pad * 2.0).max(40.0);
        let mut wrapped = Vec::new();
        let space = hershey::advance_width(0, " ", tsize);
        for msg in lines.iter().take(NOTICE_LIMIT) {
            let msg = if msg == OMITTED_WARNINGS { omission_label(max_w, tsize) } else { msg.as_str() };
            let end = msg.char_indices().nth(256).map_or(msg.len(), |(byte, _)| byte);
            let msg = msg.get(..end).unwrap_or_default();
            let Some((mut rows, omitted)) = hershey::wrap_lines(
                msg, max_w, 8usize.saturating_sub(wrapped.len()), space,
                |word| hershey::advance_width(0, word, tsize), |units| self.spend(units),
            ) else { self.st = saved; return; };
            wrapped.append(&mut rows);
            if omitted {
                if let Some(line) = wrapped.last_mut() { *line = omission_label(max_w, tsize).into(); }
                break;
            }
        }
        if wrapped.is_empty() {
            self.st = saved;
            return;
        }
        let bar_h = pad * 2.0 + wrapped.len() as f64 * tsize + (wrapped.len().saturating_sub(1) as f64) * gap;
        self.set_slot(242, Slot::C(140, 28, 8, 230));
        self.st.fill = 243;
        self.st.stroke = 0;
        self.shape(rrect_segs(0.0, 0.0, self.w, bar_h, 0.0), true, false, false, false);
        self.st.tcolor = 0;
        self.set_slot(243, Slot::C(255, 245, 230, 255));
        self.st.tcolor = 244;
        self.st.width = 1.5;
        let mut y = pad + tsize;
        for msg in &wrapped {
            self.text_at(pad, y, msg, Some(0), 1.0);
            y += tsize + gap;
        }
        self.st = saved;
    }
}

/// Emit a clip node only once. All pointers stay valid until serialization ends:
/// the display list owns every referenced node and each node owns its parents.
fn clip_def(clip: &Clip, ids: &mut HashMap<*const Clip, usize>, defs: &mut String) -> usize {
    let key = std::ptr::from_ref(clip);
    if let Some(&id) = ids.get(&key) { return id; }
    let extra = clip.parent.as_deref().map_or_else(String::new, |parent| {
        let id = clip_def(parent, ids, defs);
        format!(" clip-path=\"url(#c{id})\"")
    });
    let id = ids.len();
    let shape = match &clip.geometry {
        ClipGeometry::Path(segs, evenodd) => {
            let rule = if *evenodd { "evenodd" } else { "nonzero" };
            format!(r#"<path d="{}" clip-rule="{rule}"/>"#, path_d(segs))
        }
        ClipGeometry::ReceiverText { text, matrix, origin: Pt(x,y), em, anchor } => {
            let matrix = matrix.map(|v| v.to_string()).join(" ");
            format!(r#"<text transform="matrix({matrix})" x="{x}" y="{y}" font-family="Noto Sans CJK JP, sans-serif" font-size="{em}" text-anchor="{anchor}" xml:space="preserve">{}</text>"#, xml_escape(text))
        }
    };
    defs.push_str(&format!(r#"<clipPath id="c{id}"{extra}>{shape}</clipPath>"#));
    ids.insert(key, id);
    id
}

fn to_svg(w: i32, h: i32, cmds: &[Cmd], patterns: &HashMap<u64, (f64, f64, Vec<Cmd>)>, rasters: &[Raster], tags: &[Tag]) -> (String, Option<&'static str>) {
    let mut notice = None;
    let mut defs = String::new();
    let mut gid = 0u32;
    let mut clip_ids = HashMap::new();
    for (slot, (tw, th, cmds)) in patterns {
        if ![*tw, *th].into_iter().all(|d| d.is_finite() && d > 0.0) {
            notice = Some(BAD_SVG_ELEMENT);
            continue;
        }
        let inner = svg_paths(cmds, &mut defs, &mut gid, &mut clip_ids, &mut notice);
        defs.push_str(&format!(
            "<pattern id=\"pat{slot}\" width=\"{}\" height=\"{}\" patternUnits=\"userSpaceOnUse\">{inner}</pattern>",
            fmt(*tw), fmt(*th)
        ));
    }
    let body = svg_paths(cmds, &mut defs, &mut gid, &mut clip_ids, &mut notice);
    let mut under = String::new();
    for (i, im) in rasters.iter().enumerate() {
        if let Err(reason) = validate_svg_raster(im) {
            notice = Some(reason);
            continue;
        }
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
        if let Err(reason) = validate_svg_text(t) {
            notice = Some(reason);
            continue;
        }
        let class = t.cls.as_ref().map(|s| format!(" class=\"{s}\"")).unwrap_or_default();
        over.push_str(&format!(
            "<text x=\"{}\" y=\"{}\" font-family=\"sans-serif\" font-size=\"{}\" fill=\"{}\" text-anchor=\"{}\"{class}>{}</text>",
            fmt(t.x), fmt(t.y), fmt(t.size), t.fill, t.anchor, xml_escape(&t.text)
        ));
    }
    (format!(
        "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"{w}\" height=\"{h}\" viewBox=\"0 0 {w} {h}\"><rect width=\"100%\" height=\"100%\" fill=\"#fff\"/><defs>{defs}</defs>{under}{body}{over}</svg>"
    ), notice)
}

/// A styled shape composites its overlapping rails, glow and ink on a single
/// transparent group, as in the reference receiver's object recording.
fn svg_paths(
    cmds: &[Cmd],
    defs: &mut String,
    gid: &mut u32,
    clip_ids: &mut HashMap<*const Clip, usize>,
    notice: &mut Option<&'static str>,
) -> String {
    let mut out = String::new();
    for group in cmds.chunk_by(|a, b| match (&a.styled, &b.styled) {
        (Some(a), Some(b)) => Rc::ptr_eq(a, b),
        (None, None) => true,
        _ => false,
    }) {
        let isolated = group.first().is_some_and(|c| c.styled.is_some());
        if isolated {
            out.push_str("<g style=\"isolation:isolate\">");
        }
        for c in group {
            if c.segs.is_empty() {
                continue;
            }
            if let Err(reason) = validate_svg_path(c) {
                *notice = Some(reason);
                continue;
            }
            let clip_attr = c.clips.as_deref().map_or_else(String::new, |clip| {
                let id = clip_def(clip, clip_ids, defs);
                format!(" clip-path=\"url(#c{id})\"")
            });
            out.push_str(&svg_cmd(c, defs, gid, &clip_attr));
        }
        if isolated {
            out.push_str("</g>");
        }
    }
    out
}

fn svg_cmd(c: &Cmd, defs: &mut String, gid: &mut u32, clip_attr: &str) -> String {
    let number = if c.styled.is_some() {
        |v: f64| v.to_string()
    } else {
        fmt
    };
    let colour = if c.styled.is_some() { rgba_full_precision } else { rgba };
    let miter = c.miter_limit.map_or_else(String::new, |limit| format!(" stroke-miterlimit=\"{limit}\""));
    if let Some(Paint::Sections(bands)) = &c.fill {
        let id = *gid;
        *gid = gid.saturating_add(1);
        defs.push_str(&format!(
            "<clipPath id=\"ls{id}\"><path d=\"{}\"/></clipPath>",
            path_numbers(&c.segs, number)
        ));
        let mut out = format!("<g{clip_attr}><g clip-path=\"url(#ls{id})\">");
        for (path, paint) in bands {
            let ink = paint_attr(paint, defs, gid, true, number, colour);
            out.push_str(&format!(
                "<path d=\"{}\"{ink} shape-rendering=\"crispEdges\"/>",
                path_numbers(path, number)
            ));
        }
        out.push_str("</g></g>");
        return out;
    }
    let fill = paint_attr(&c.fill, defs, gid, true, number, colour);
    let stroke = paint_attr(&c.stroke, defs, gid, false, number, colour);
    let (cap, join) = capjoin(c.capjoin);
    let dash = if c.dash.is_empty() {
        String::new()
    } else {
        format!(
            " stroke-dasharray=\"{}\" stroke-dashoffset=\"{}\"",
            c.dash.iter().map(|d| fmt(*d)).collect::<Vec<_>>().join(" "),
            fmt(c.dashoff)
        )
    };
    let rule = if c.evenodd {
        " fill-rule=\"evenodd\""
    } else {
        ""
    };
    let sw = if c.stroke.is_some() {
        format!(" stroke-width=\"{}\"", number(if c.styled.is_some() { c.width } else { c.width.max(0.5) }))
    } else {
        String::new()
    };
    let class = c
        .cls
        .as_ref()
        .map(|s| format!(" class=\"{s}\""))
        .unwrap_or_default();
    let end = c.form_title.as_ref().map_or_else(
        || "/>".to_owned(),
        |text| {
            format!(
                "><title class=\"scribe-form-text\">{}</title></path>",
                xml_escape(text)
            )
        },
    );
    format!("<path d=\"{}\"{fill}{stroke}{sw}{miter} stroke-linecap=\"{cap}\" stroke-linejoin=\"{join}\"{dash}{rule}{clip_attr}{class}{end}", path_numbers(&c.segs, number))
}

fn fmt(v: f64) -> String {
    if v.abs() < 1e-6 { return "0".into(); }
    let s = format!("{v:.3}");
    s.trim_end_matches('0').trim_end_matches('.').to_string()
}

fn path_d(segs: &[Seg]) -> String { path_numbers(segs, fmt) }

fn path_numbers(segs: &[Seg], fmt: fn(f64) -> String) -> String {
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

fn rgba_full_precision(c: (u8,u8,u8,u8)) -> String {
    if c.3 == 255 { rgba(c) } else { format!("rgba({},{},{},{})",c.0,c.1,c.2,f64::from(c.3)/255.) }
}

fn paint_attr(p: &Option<Paint>, defs: &mut String, gid: &mut u32, fill: bool, number: fn(f64) -> String, colour: fn((u8,u8,u8,u8)) -> String) -> String {
    let attr = if fill { "fill" } else { "stroke" };
    let (p, matrix) = match p {
        Some(Paint::Affine(inner, m)) => (Some(inner.as_ref()), Some(m)),
        _ => (p.as_ref(), None),
    };
    let transform = |name| matrix.map_or_else(String::new, |m| {
        let values = m.map(|v| v.to_string()).join(" ");
        format!(" {name}=\"matrix({values})\"")
    });
    match p {
        None => format!(" {attr}=\"none\""),
        Some(Paint::Solid(r, g, b, a)) => format!(" {attr}=\"{}\"", colour((*r, *g, *b, *a))),
        Some(Paint::Lin { a, b, stops }) => {
            let id = format!("g{gid}");
            let Some(next) = gid.checked_add(1) else { return format!(" {attr}=\"none\"") };
            *gid = next;
            let mut st = String::new();
            for (o, c) in stops {
                st.push_str(&format!("<stop offset=\"{}\" stop-color=\"{}\"/>", number(*o), colour(*c)));
            }
            defs.push_str(&format!(
                "<linearGradient id=\"{id}\" gradientUnits=\"userSpaceOnUse\"{} x1=\"{}\" y1=\"{}\" x2=\"{}\" y2=\"{}\">{st}</linearGradient>",
                transform("gradientTransform"), number(a.0), number(a.1), number(b.0), number(b.1)
            ));
            format!(" {attr}=\"url(#{id})\"")
        }
        Some(Paint::Rad { c, r, stops } | Paint::Focal { c, r, stops, .. }) => {
            let focus = if let Some(Paint::Focal { f, .. }) = p { format!(" fx=\"{}\" fy=\"{}\"", number(f.0), number(f.1)) } else { String::new() };
            let id = format!("g{gid}");
            let Some(next) = gid.checked_add(1) else { return format!(" {attr}=\"none\"") };
            *gid = next;
            let mut st = String::new();
            for (o, col) in stops {
                st.push_str(&format!("<stop offset=\"{}\" stop-color=\"{}\"/>", number(*o), colour(*col)));
            }
            defs.push_str(&format!(
                "<radialGradient id=\"{id}\" gradientUnits=\"userSpaceOnUse\"{} cx=\"{}\" cy=\"{}\" r=\"{}\"{focus}>{st}</radialGradient>",
                transform("gradientTransform"), number(c.0), number(c.1), number((*r).max(0.01))
            ));
            format!(" {attr}=\"url(#{id})\"")
        }
        Some(Paint::Hatch { style, spacing, width, fg, bg }) => {
            let id = format!("g{gid}");
            let Some(next) = gid.checked_add(1) else { return format!(" {attr}=\"none\"") };
            *gid = next;
            let sp = spacing.max(2.0);
            let sw = (width / 2.0).max(0.4);
            let bg = bg.map(rgba).unwrap_or_else(|| "none".into());
            let fg = rgba(*fg);
            let lines = match style {
                1 => format!("<path d=\"M{} 0 V{}\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", fmt(sp / 2.0), fmt(sp)),
                2 => format!("<path d=\"M0 {sp} L{sp} 0 M-{sp} {sp} L{sp} -{sp} M0 {s2} L{s2} 0\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", sp = fmt(sp), s2 = fmt(sp * 2.0)),
                3 => format!("<path d=\"M0 0 L{sp} {sp}\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", sp = fmt(sp)),
                7..=255 => String::new(),
                _ => format!("<path d=\"M0 {} H{}\" stroke=\"{fg}\" stroke-width=\"{sw}\"/>", fmt(sp / 2.0), fmt(sp)),
            };
            defs.push_str(&format!(
                "<pattern id=\"{id}\" width=\"{sp}\" height=\"{sp}\" patternUnits=\"userSpaceOnUse\"><rect width=\"{sp}\" height=\"{sp}\" fill=\"{bg}\"/>{lines}</pattern>",
                sp = fmt(sp)
            ));
            format!(" {attr}=\"url(#{id})\"")
        }
        Some(Paint::Texture { x, y, w, h, png }) => {
            let id = format!("g{gid}");
            *gid = gid.saturating_add(1);
            let data = b64(png);
            defs.push_str(&format!(r#"<pattern id="{id}" x="{x}" y="{y}" width="{w}" height="{h}" patternUnits="userSpaceOnUse" viewBox="0 0 {w} {h}"><image width="{w}" height="{h}" image-rendering="pixelated" href="data:image/png;base64,{data}"/></pattern>"#));
            format!(" {attr}=\"url(#{id})\"")
        }
        Some(Paint::Sections(_)) => unreachable!("emitted with its silhouette"),
        Some(Paint::Affine(..)) => unreachable!("affine paint unwrapped above"),
        Some(Paint::Pat(slot)) if matrix.is_some() => {
            let id = format!("g{gid}");
            *gid = gid.saturating_add(1);
            let transform = transform("patternTransform");
            defs.push_str(&format!(r##"<pattern id="{id}" href="#pat{slot}"{transform}/>"##));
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
        let Some((&first, rest)) = chunk.split_first() else { continue };
        let second = rest.first().copied();
        let third = rest.get(1).copied();
        let n = u32::from_be_bytes([0, first, second.unwrap_or_default(), third.unwrap_or_default()]);
        let symbol = |value| usize::try_from(value).ok()
            .and_then(|i| T.get(i)).copied().map(char::from).unwrap_or('=');
        out.push(symbol((n >> 18) & 63));
        out.push(symbol((n >> 12) & 63));
        out.push(if second.is_some() { symbol((n >> 6) & 63) } else { '=' });
        out.push(if third.is_some() { symbol(n & 63) } else { '=' });
    }
    out
}

#[deny(clippy::arithmetic_side_effects)]
fn hex_of(s: &str) -> Vec<u8> {
    let nibble = |byte| char::from(byte).to_digit(16)
        .and_then(|v| u8::try_from(v).ok()).unwrap_or_default();
    let (pairs, _) = s.as_bytes().as_chunks::<2>();
    pairs.iter().map(|&[a, b]| (nibble(a) << 4) | nibble(b)).collect()
}

fn format_g(v: f64) -> String {
    let s = format!("{v:.6}");
    let s = s.trim_end_matches('0').trim_end_matches('.');
    if s.is_empty() { "0".into() } else { s.into() }
}

#[deny(clippy::arithmetic_side_effects)]
pub fn render_doc(bytes: &[u8], t_sec: f64, page: u32) -> Rendered {
    render_with(bytes, &[], t_sec, page)
}

/// `extra` is another SCRIBE document whose template (`T`) chunks are used when this
/// message only carries field values. A receiver caches templates; the viewer does too.
#[deny(clippy::arithmetic_side_effects)]
pub fn render_with(bytes: &[u8], extra: &[u8], t_sec: f64, page: u32) -> Rendered {
    render_with_opts(bytes, extra, t_sec, page, RenderOpts::default())
}

#[deny(clippy::arithmetic_side_effects)]
fn tag_sources(ops: &mut [Value], chunk: usize, ordinal: &mut usize, parent: &str) {
    for (index, op) in ops.iter_mut().enumerate() {
        if !fuel::charge(1) { return; }
        match op[0].as_str() {
            Some("M3_DRAW") => {
                if let Some(args) = op.as_array_mut() { args.push(json!(format!("{parent}{index}"))); }
            }
            Some("SCHEM") => {
                if let Some(obj) = op.get_mut(1).and_then(Value::as_object_mut) {
                    obj.insert("source".into(), json!([chunk, *ordinal]));
                }
                *ordinal = ordinal.saturating_add(1);
            }
            Some(kind @ ("SYMDEF" | "REPEAT")) => {
                let body_index = if kind == "SYMDEF" { 2 } else { 5 };
                if let Some(body) = op[body_index].as_array_mut() { tag_sources(body, chunk, ordinal, &format!("{parent}{index}.b")); }
            }
            _ => {}
        }
    }
}

// SPICE supports one standalone SCHEM in a drawing chunk. Containers can
// place a body zero, one, or multiple times; do not export a guessed subset.
// Scan the admitted document, not the selected page or the rendered scene.
fn scan_spice<'a>(ops: &'a [Value], standalone: bool, depth: u32, found: &mut Option<&'a str>) -> Option<()> {
    if depth >= decode::MAX_NEST_DEPTH { return None; }
    for op in ops {
        if !fuel::charge(1) { return None; }
        let body_at = match op.get(0).and_then(Value::as_str) {
            Some("SCHEM") => {
                if !standalone || found.is_some() { return None; }
                *found = Some(op.get(1)?.get("$hex")?.as_str()?);
                continue;
            }
            // The current decoder's three length-delimited drawing-op operands.
            Some("SYMDEF") => 2,
            Some("REPEAT") => 5,
            Some("PATTERN") => 4,
            _ => continue,
        };
        scan_spice(op.get(body_at)?.as_array()?, false, depth.saturating_add(1), found)?;
    }
    Some(())
}

fn standalone_spice(chunks: &[Value]) -> Option<&str> {
    let mut found = None;
    for c in chunks {
        if !fuel::charge(1) { return None; }
        if let Some(ops) = c.get("ops").and_then(Value::as_array) {
            scan_spice(ops, c.get("type").and_then(Value::as_str) == Some("D"), 0, &mut found)?;
        }
    }
    found
}

// Signatures cover the original stream bytes before the record chunk holding SIG.
fn signature_badge(bytes: &[u8], chunks: &[Value]) -> Option<bool> {
    let record_chunks = || chunks.iter().filter(|c| c.get("type").and_then(Value::as_str) == Some("r"));
    let has_sig = |op: &Value| op.get(0).and_then(Value::as_str) == Some("SIG");
    let mut saw_sig = false;
    let mut parsed_count = 0usize;
    for c in record_chunks() {
        parsed_count = parsed_count.saturating_add(1);
        if let Some(ops) = c.get("ops").and_then(Value::as_array) {
            for op in ops {
                if !fuel::charge(1) { return saw_sig.then_some(false); }
                saw_sig |= has_sig(op);
            }
        }
    }
    if !saw_sig { return None; }

    // Losing/skipping a record chunk must not shift later signatures onto a
    // different signed prefix. An incomplete scan cannot authorize a badge.
    let Some(starts) = crate::sig::scan_record_starts(bytes, true) else { return Some(false) };
    if parsed_count != starts.len() { return Some(false); }
    let mut verifier = crate::sig::StreamVerifier::new(bytes);
    for (c, start) in record_chunks().zip(starts) {
        let Some(ops) = c.get("ops").and_then(Value::as_array) else { continue };
        for op in ops {
            if !fuel::charge(1) { return Some(false); }
            if !has_sig(op) { continue; }
            let parse = |index, hex_len| {
                op.get(index).and_then(|v: &Value| v.get("$hex").or(Some(v)))
                    .and_then(Value::as_str).filter(|hex| hex.len() == hex_len)
            };
            let Some(key) = parse(3, 64).and_then(|s| fixed_hex::<32>(s)) else { return Some(false) };
            let Some(sig) = parse(4, 128).and_then(|s| fixed_hex::<64>(s)) else { return Some(false) };
            if op.get(1).and_then(Value::as_u64) != Some(1) || !verifier.verify(start, key, sig) {
                return Some(false);
            }
        }
    }
    Some(true)
}

fn fixed_hex<const N: usize>(s: &str) -> Option<[u8; N]> {
    let (pairs, remainder) = s.as_bytes().as_chunks::<2>();
    if !remainder.is_empty() || pairs.len() != N { return None; }
    let nibble = |byte| u8::try_from(char::from(byte).to_digit(16)?).ok();
    let mut out = [0; N];
    for (byte, &[a, b]) in out.iter_mut().zip(pairs) {
        *byte = (nibble(a)? << 4) | nibble(b)?;
    }
    Some(out)
}

pub fn render_with_opts(bytes: &[u8], extra: &[u8], t_sec: f64, page: u32, opts: RenderOpts) -> Rendered {
    render_with_line_palette(bytes, extra, t_sec, page, opts, LinePalette::new())
}

/// Render with overrides such as `copper.base` or `kind.34.7b2fa0`.
#[deny(clippy::arithmetic_side_effects)]
pub fn render_with_line_palette(
    bytes: &[u8], extra: &[u8], t_sec: f64, page: u32, opts: RenderOpts, palette: LinePalette,
) -> Rendered {
    render_with_recipe_library(bytes, extra, t_sec, page, opts, palette, None)
}

/// Render using a receiver-specific library, or the embedded library when omitted.
pub fn render_with_recipe_library(
    bytes: &[u8], extra: &[u8], t_sec: f64, page: u32, opts: RenderOpts, palette: LinePalette,
    library: Option<Rc<crate::lstyle::recipe::Library>>,
) -> Rendered {
    let _fuel = fuel::Scope::enter();
    let (mut doc, complete_parse) = match decode::decode(bytes, Policy::BestEffort) {
        Ok(d) => (d.value, d.complete_parse),
        Err(e) => {
            return Rendered {
                svg: format!("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"420\" height=\"80\"><text x=\"8\" y=\"28\" font-family=\"sans-serif\" font-size=\"14\">{e}</text></svg>"),
                extra_fields: Vec::new(), width: 420, height: 80, notices: vec![e.to_string()], audio: json!([]), gpx: String::new(),
                spice: String::new(), pages: vec![], timeline: Value::Null, links: json!([]), components: vec![], projections: vec![], tiles: json!([]),                 credits: vec![],
                verified: None,
            };
        }
    };
    // Never advertise complete geometry from records skipped during decoding.
    let mut complete_geography = complete_parse;
    let mut it = Interp::new(t_sec);
    it.line_palette = Rc::new(palette);
    it.recipe_library = library;
    it.scene.camera.0 += opts.yaw_add;
    it.scene.camera.1 += opts.pitch_add;
    it.local_maps = opts.local_maps;
    it.field_titles = opts.field_titles;
    it.view_yaw = opts.yaw_add;
    it.view_pitch = opts.pitch_add;
    it.view_dist_mul = opts.distance_mul;
    let mut audio = Vec::new();
    let mut timeline = Value::Null;
    let mut form_template_mismatch = false;
    let mut pages = vec![json!({"page": 0, "title": ""})];
    let mut chunks = doc.get_mut("chunks").map(Value::take).and_then(|value| match value {
        Value::Array(chunks) => Some(chunks),
        _ => None,
    }).unwrap_or_default();
    // Tag received chunk indices before inserting the folded canvas or expanding templates.
    for (ci, chunk) in chunks.iter_mut().enumerate() {
        if !fuel::charge(1) { break; }
        if let Some(ops) = chunk.get_mut("ops").and_then(Value::as_array_mut) {
            tag_sources(ops, ci, &mut 0, &format!("c{ci}.o"));
        }
    }
    if let Some(mut canvas) = doc.get_mut("canvas").map(Value::take) {
        if let Some(fields) = canvas.as_object_mut() {
            fields.insert("type".into(), json!("H"));
            chunks.insert(0, canvas);
        }
    }
    let mut extra_notices = Vec::new();
    let extra_fields = if fuel::denied() { Vec::new() } else {
        crate::starter::expand_with_message(&mut chunks, &mut extra_notices, doc.get("msg").unwrap_or(&Value::Null))
    };
    if !extra.is_empty() && fuel::charge(chunks.len()) {
        if let Ok(mut ex) = decode::decode(extra, Policy::BestEffort) {
            let have: HashSet<(u64, u64)> = chunks.iter()
                .filter(|c| c["type"].as_str() == Some("T"))
                .filter_map(template_binding)
                .collect();
            if let Some(Value::Array(more)) = ex.value.get_mut("chunks").map(Value::take) {
                let mut templates = Vec::new();
                for c in more {
                    if !fuel::charge(1) { break; }
                    if c.get("type").and_then(Value::as_str) == Some("T")
                        && template_binding(&c).is_some_and(|binding| !have.contains(&binding)) {
                        templates.push(c);
                    }
                }
                if fuel::charge(templates.len().saturating_add(chunks.len())) {
                    templates.reverse(); // Same precedence as prepending each entry.
                    templates.append(&mut chunks);
                    chunks = templates;
                }
            }
        }
    }
    for c in &chunks {
        if !fuel::charge(1) { break; }
        match c["type"].as_str().unwrap_or("") {
            "A" => {
                for op in c["ops"].as_array().map(Vec::as_slice).unwrap_or_default() {
                    if !fuel::charge(1) { break; }
                    match op[0].as_str().unwrap_or("") {
                        "TIMELINE" => {
                            if let Some(ms) = decode::timeline_ms(nu(&op[1])) {
                                timeline = json!({"duration_ms": ms, "fps": nu(&op[2]), "loop": nu(&op[3]) != 0});
                            }
                        }
                        "TRACK" => {
                            if !fuel::charge(op[4].as_array().map_or(0, Vec::len)) { break; }
                            let keys = op[4].as_array().map(|k| k.iter().map(|p| (nf(&p[0]), nf(&p[1]))).collect()).unwrap_or_default();
                            it.tracks.entry(nu(&op[1])).or_default().insert(nu(&op[2]), (nbyte(&op[3]), keys));
                        }
                        _ => {}
                    }
                }
            }
            "r" => {
                for op in c["ops"].as_array().map(Vec::as_slice).unwrap_or_default() {
                    if !fuel::charge(1) { break; }
                    let kind = op[0].as_str().unwrap_or("");
                    let target = match kind {
                        "WPT" => &mut it.wpt,
                        "ROUTE" => &mut it.route,
                        "GTRACK" => &mut it.track,
                        "AREA" => &mut it.area,
                        "DATASET" => &mut it.datasets,
                        "ORBIT" => &mut it.orbits,
                        _ => continue,
                    };
                    if !admit_copy(op, 128) { break; }
                    // Collect the receiver date fallback once, not on every magnetic bearing.
                    let timestamp = match kind {
                        "WPT" => op.get(5).and_then(Value::as_i64),
                        "GTRACK" => op.get(4).and_then(Value::as_array).into_iter().flatten()
                            .filter_map(Value::as_array).flatten()
                            .filter_map(|p| p.get(3).and_then(Value::as_i64)).filter(|t| *t != 0).max(),
                        _ => None,
                    };
                    it.newest_map_time = it.newest_map_time.max(timestamp.filter(|t| *t != 0));
                    if target.insert(nu(&op[1]), Arc::new(op.clone())).is_some()
                        && matches!(kind, "WPT" | "ROUTE" | "GTRACK") {
                        complete_geography = false;
                    }
                }
            }
            "u" => {
                if !admit_copy(&c["ops"], 128) { break; }
                audio.push(c["ops"].clone());
            }
            "G" => pages.push(json!({"page": nu(&c["page"]), "title": c["title"].as_str().unwrap_or("")})),
            "T" => {
                if let Some(binding) = template_binding(c) {
                    if !admit_copy(c, 128) { break; }
                    it.templates.insert(binding, Arc::new(c.clone()));
                }
            }
            "H" => {
                for op in c["ops"].as_array().map(Vec::as_slice).unwrap_or_default() {
                    if !fuel::charge(1) { break; }
                    if op[0].as_str() == Some("LAYER") {
                        it.layer_flags.insert(nu(&op[1]), nu(&op[2]));
                    }
                }
            }
            _ => {}
        }
    }
    if let Some(ws) = doc.get("warnings").and_then(Value::as_array) {
        for w in ws {
            if let Some(s) = w.as_str() {
                it.notices.push(s.to_string());
            }
        }
    }
    let mut cur_page = 0u64;
    let mut reference_notices = Vec::new();
    let mut boxed_forms = Vec::new();
    // Records take precedence: a map can illustrate the same route with
    // drawing ops. Fall back to visible geometry on the requested page.
    let export_drawing = complete_geography && doc.get("caps").is_some_and(|caps| nu(caps) & 64 != 0)
        && it.wpt.is_empty() && it.route.is_empty() && it.track.is_empty();
    let mut drawn = crate::maps::DrawnGeometry::default();
    for c in &chunks {
        if !fuel::charge(1) { break; }
        it.texture_budget.borrow_mut().ops.clear();
        it.texture_budget.borrow_mut().pfx_ops.clear();
        let t = c["type"].as_str().unwrap_or("");
        if t == "G" {
            cur_page = nu(&c["page"]);
            continue;
        }
        if t == "p" {
            // Preview labels are inert. The independent validated REF API gates
            // authoring targets; this view neither applies edits nor grants IDs.
            if let Some(encoded) = c.get("data").and_then(|d| d.get("$hex")).and_then(Value::as_str) {
                reference_notices.extend(crate::refs::reference_notices_hex(encoded));
            }
            continue;
        }
        if t == "x" {
            // Form records render after the draw chunks, like the Python interpreter.
            // Their opaque data remains untouched for preserve and editing paths.
            match nu(&c["ext_id"]) {
                65..=67 => {}
                68 => {
                    // Revision 3 accompanies an independent drawing and has no display box.
                    if c.get("data").and_then(|d| d.get("$hex")).and_then(Value::as_str)
                        .is_some_and(|hex| hex.starts_with("03")) { continue; }
                    if !fuel::charge(1) { break; }
                    boxed_forms.push(c);
                }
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
        let pass_visible = |pass| cur_page == u64::from(page)
            && it.layer_flags.get(&pass).copied().unwrap_or(0) & 1 == 0;
        if t == "D" && !pass_visible(nu(&c["pass"])) {
            continue;
        }
        let visible = c["art_canvas"] != true || pass_visible(0);
        if t == "H" {
            it.begin_canvas(nf(&c["w"]), nf(&c["h"]), visible.then(|| nu(&c["bg"])),
                            c["ops"].as_array().map(Vec::as_slice).unwrap_or_default());
        } else if t == "S" {
            it.exec(c["ops"].as_array().unwrap_or(&vec![]));
        } else if t == "T" {
            // cached
        } else if t == "D" {
            it.st = St::fresh();
            it.st.pfx = Arc::clone(&it.canvas_pfx);
            let ops = c["ops"].as_array().map(Vec::as_slice).unwrap_or_default();
            it.exec(ops);
            if export_drawing { drawn.collect(ops); }
        } else if t == "F" {
            let Some(tmpl) = template_binding(c).and_then(|binding| it.templates.get(&binding)).cloned() else {
                form_template_mismatch = true;
                continue;
            };
            let field = |name| tmpl.get(name).unwrap_or(&Value::Null);
            let ops = field("ops").as_array().map(Vec::as_slice).unwrap_or_default();
            if visible {
                if !admit_copy(&c["values"], 128) { break; }
                it.fields = Some(c["values"].as_array().map(|v| v.iter().map(|s| Arc::from(s.as_str().unwrap_or(""))).collect()).unwrap_or_default());
            }
            it.begin_canvas(nf(field("w")), nf(field("h")), visible.then(|| nu(field("bg"))), ops);
            if visible { it.exec(ops); }
            // The template owns these values, even when an object rolled back
            // or work was refused. No subsequent chunk can read them.
            it.fields = None;
        }
    }
    if it.w == 0.0 {
        (it.w, it.h) = DEFAULT_CANVAS;
    }
    for c in boxed_forms {
        if !fuel::charge(1) { break; }
        let data = c.get("data").and_then(|v| v.get("$hex")).and_then(Value::as_str).unwrap_or_default();
        if !fuel::charge(data.len()) { break; }
        let checkpoint = it.begin_object();
        let old = std::mem::replace(&mut it.object_failed, false);
        match crate::forms::decode(&hex_of(data)) {
            Ok(form) => {
                if it.draw_boxed_form(&form).is_err() && !fuel::denied() {
                    it.fail_object(crate::forms::UNAVAILABLE);
                }
            }
            Err(()) if !fuel::denied() => it.fail_object(crate::forms::UNAVAILABLE),
            Err(()) => {}
        }
        let commit = !fuel::denied() && !it.object_failed;
        it.finish_object(checkpoint, commit);
        it.object_failed = old;
    }
    if !fuel::denied() { it.badge = signature_badge(bytes, &chunks); }
    // ADR 0006 / 0012: credits are listed by the app, not painted on the card.
    let mut credits: Vec<String> = Vec::new();
    let mut credited = HashSet::new();
    for (_, _, text, _) in &it.attributions {
        if !fuel::charge(text.len().saturating_add(1)) { break; }
        if credited.insert(text) {
            credits.push(text.clone());
        }
    }
    if opts.attributions && !fuel::denied() {
        it.paint_attributions();
    }
    if !opts.hide_badge && !fuel::denied() {
        let checkpoint = it.begin_object();
        it.mark = Some("scribe-verification".into());
        it.paint_badge();
        it.mark = None;
        it.finish_object(checkpoint, !fuel::denied() && !it.object_failed);
    }
    if fuel::denied() { it.note_once(fuel::EXHAUSTED); }
    let mut notices = Vec::new();
    if form_template_mismatch {
        notices.push(FORM_TEMPLATE_MISMATCH.into());
    }
    if !it.incomplete.is_empty() {
        let mut summary = String::from("INCOMPLETE: ");
        for (idx, text) in it.incomplete.iter().take(8).enumerate() {
            if idx != 0 { summary.push_str(", "); }
            summary.push_str(&notice_text(text));
        }
        let more = it.incomplete.len().saturating_sub(8);
        if more != 0 { summary.push_str(&format!(", and {more} more")); }
        notices.push(notice_text(&summary));
    }
    // Cap ordinary banner input before cloning and deduplicating. Verified
    // reference entries remain a separate list, appended after the banner.
    append_notices(&mut notices, it.notices.iter().chain(extra_notices.iter()));
    if !notices.is_empty() && !fuel::denied() {
        let checkpoint = it.begin_object();
        it.mark = Some("scribe-notice".into());
        it.banner(&notices);
        it.mark = None;
        it.finish_object(checkpoint, !fuel::denied() && !it.object_failed);
    }
    let w = crate::casts::viewport_pixels(it.w);
    let h = crate::casts::viewport_pixels(it.h);
    // Preserve every reference entry already admitted, in order.
    notices.extend(reference_notices);
    let gpx = if fuel::denied() || !complete_geography {
        String::new()
    } else {
        crate::maps::gpx(&it, &drawn).unwrap_or_default()
    };
    let spice = if complete_parse && !fuel::denied() && notices.is_empty() {
        standalone_spice(&chunks).and_then(|hex| {
            if crate::refs::inspect(bytes, true).is_err() || !fuel::charge(hex.len()) {
                None
            } else {
                crate::schem::spice(hex)
            }
        }).unwrap_or_default()
    } else {
        String::new()
    };
    // Flush committed elements only. Finalization cannot run any more draw
    // opcodes. The fixed-size notice is intentionally available with zero fuel.
    let (mut svg, svg_notice) = to_svg(w, h, &it.cmds, &it.patterns, &it.rasters, &it.tags);
    notices.extend(svg_notice.map(str::to_owned));
    if fuel::denied() {
        if !notices.iter().any(|n| n.contains(fuel::EXHAUSTED)) {
            notices.push(fuel::EXHAUSTED.into());
        }
        if let Some(end) = svg.rfind("</svg>") {
            svg.insert_str(end, r##"<text class="scribe-notice" x="6" y="14" font-family="sans-serif" font-size="12" fill="#8c1c08">INCOMPLETE: receive work budget exhausted</text>"##);
        }
    }
    Rendered {
        svg, width: w, height: h, notices, extra_fields, audio: Value::Array(audio), gpx, spice,
        pages, timeline, links: Value::Array(it.links), components: it.components, projections: it.projections, tiles: Value::Array(it.tile_plans),
        credits,
        verified: it.badge,
    }
}

impl Interp {
    fn begin_canvas(&mut self, w: f64, h: f64, bg: Option<u64>, ops: &[Value]) {
        if !self.spend(1) { return; }
        let checkpoint = self.begin_object();
        let previous_failure = std::mem::replace(&mut self.object_failed, false);
        let old_dimensions = (self.w, self.h, self.bg);
        if bg.is_some() || self.w == 0.0 {
            self.w = w;
            self.h = h;
        }
        self.st.pfx = Arc::clone(&self.canvas_pfx);
        for op in ops {
            if !self.spend(1) { break; }
            let n = op[0].as_str().unwrap_or("");
            if n == "REQLIB" && op[1].as_u64() == Some(17) {
                let hash = self.recipe_library.as_ref().map_or(crate::lstyle::recipe::HASH, |lib| lib.hash.as_str());
                let ver = nu(&op[2]);
                let notice = if ver != 1 {
                    Some(format!("Library mismatch: line-art v{ver} required, v1 installed. Upgrade recommended."))
                } else if op[3].get("$hex").and_then(Value::as_str) != Some(hash) {
                    Some("Library mismatch: line-art v1 (sender hash differs from local v1). Upgrade recommended.".into())
                } else { None };
                if let Some(msg) = notice { self.notice_once(msg); }
            }
            if matches!(n, "SSTYLE" | "COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "CONIC" | "PFX" | "HATCH" | "PATTERN" | "TEXTURE") {
                self.palette(op);
            }
        }
        self.canvas_pfx = Arc::clone(&self.st.pfx);
        self.st = St::fresh();
        self.st.pfx = Arc::clone(&self.canvas_pfx);
        if let Some(bg) = bg {
            // Paint 0 is "none", so the paper stays the default white; a missing slot reads as white too.
            self.bg = {
                let slot = bg.checked_sub(1);
                match slot.and_then(|slot| self.slots.get(&slot)) {
                    Some(Slot::C(r, g, b, _)) => (*r, *g, *b),
                    Some(_) => { let (r, g, b, _) = self.color_of(bg); (r, g, b) }
                    None => (255, 255, 255),
                }
            };
            // Probe the slot map without materializing a second gradient. shape()
            // charges and resolves the background paint only when it is emitted.
            if !fuel::denied() && bg.checked_sub(1).is_some_and(|slot| self.slots.contains_key(&slot)) {
                let saved = self.st.fill;
                self.st.fill = bg;
                self.st.stroke = 0;
                self.shape(rrect_segs(0.0, 0.0, w, h, 0.0), true, false, false, false);
                self.st.fill = saved;
            }
        }
        let commit = !fuel::denied() && !self.object_failed;
        self.object_failed = previous_failure;
        self.finish_object(checkpoint, commit);
        if !commit { (self.w, self.h, self.bg) = old_dimensions; }
    }
}

#[cfg(test)]
mod numeric_render_tests {
    use super::*;

    #[test]
    fn duplicate_warnings_do_not_hide_omission_or_displace_required_notices() {
        let messages = vec!["same".to_owned(); 20];
        let mut notices = vec![FORM_TEMPLATE_MISMATCH.to_owned()];
        append_notices(&mut notices, messages.iter());
        assert_eq!(notices, [FORM_TEMPLATE_MISMATCH, "same", OMITTED_WARNINGS]);
        let mut regular = Vec::new();
        append_notices(&mut regular, messages.iter().take(NOTICE_LIMIT));
        assert_eq!(regular, ["same"]);
        assert_eq!(omission_label(600., 9.), OMITTED_WARNINGS);
        let compact = omission_label(40., 9.);
        assert!(hershey::advance_width(0, compact, 9.) <= 40.);
    }

    #[test]
    fn dimensions_require_a_model_draw_in_the_current_object() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        let op = json!(["XOP", 64, {"$hex":"01000000140000"}]);
        i.exec(&[op.clone(), op.clone()]);
        assert!(i.cmds.is_empty());
        assert_eq!(i.incomplete.iter().filter(|n| n.contains("DIMS_NO_CONTEXT")).count(), 1);
        i.exec(&[json!(["M3_DRAW", 1, [50, 50], 16, 0]), json!(["PUSH"]), json!(["OBJ", 2, [0, 0]]), op.clone()]);
        assert!(i.cmds.is_empty());
        i.exec(&[json!(["M3_DRAW", 1, [50, 50], 16, 0]), op]);
        assert!(!i.cmds.is_empty());
    }

    #[test]
    fn dimension_program_is_lazy_and_reuses_parsed_items() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        let value = json!({"$hex":"000000"}); // ordinary dimension SETUP
        let op = json!(["XOP", 64, value.clone()]);
        i.st.hidden = true;
        i.exec(std::slice::from_ref(&op));
        assert!(i.dimension_cache.borrow().entries.is_empty());

        i.st.hidden = false;
        i.exec(std::slice::from_ref(&op));
        let first = i.dimension_program(&value).unwrap();
        let before = fuel::remaining();
        let second = i.dimension_program(&value).unwrap();
        assert!(Arc::ptr_eq(&first, &second));
        assert_eq!(before.saturating_sub(fuel::remaining()), 13);
        assert_eq!(i.dimension_cache.borrow().entries.len(), 1);
    }

    #[test]
    fn dimension_program_refused_before_conversion_if_staging_unfunded() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        assert!(fuel::charge(fuel::LIMIT.saturating_sub(20)));
        i.exec(&[json!(["XOP", 64, {"$hex":"000000"}])]);
        assert_eq!(fuel::remaining(), 0);
        assert!(i.dimension_cache.borrow().entries.is_empty());
        assert!(i.incomplete.iter().any(|s| s == fuel::EXHAUSTED));
    }

    #[test]
    fn field_render_shares_storage_and_refuses_unfunded_text() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.fields = Some(vec![Arc::from("ordinary field text")]);
        let same_text = i.field_text(0).unwrap();
        assert!(Arc::ptr_eq(i.fields.as_ref().unwrap().first().unwrap(), &same_text));
        assert!(fuel::charge(fuel::LIMIT.saturating_sub(4)));
        i.exec(&[json!(["FIELD", [10, 10], 0])]);
        assert_eq!(fuel::remaining(), 0);
        assert!(i.cmds.is_empty());
        assert!(i.incomplete.iter().any(|s| s == fuel::EXHAUSTED));
    }

    #[test]
    fn remaining_table_visits_refuse_and_roll_back_at_exact_zero() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.st.stroke = 0; // Grid geometry itself emits no shape.
        i.st.fill = 0;
        let table = json!(["TABLE", [10, 10], [0, [12], 10, [[""], [""]]]]);
        assert!(fuel::charge(fuel::LIMIT.saturating_sub(9))); // one dispatch, 8 table preflight
        i.exec(&[table]);
        assert_eq!(fuel::remaining(), 0);
        assert!(fuel::denied());
        assert!(i.cmds.is_empty());
        assert!(i.incomplete.iter().any(|s| s == fuel::EXHAUSTED));
    }

    #[test]
    fn table_refuses_unfunded_grid_before_emitting_shapes() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        assert!(fuel::charge(fuel::LIMIT.saturating_sub(3)));
        i.table(Pt(10.0, 10.0), &json!([0, [12, 12], 10, [["a", "b"]]]));
        assert_eq!(fuel::remaining(), 0);
        assert!(i.cmds.is_empty());
    }

    #[test]
    fn canvas_refuses_unfunded_gradient_before_palette_insert() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        assert!(fuel::charge(fuel::LIMIT.saturating_sub(2)));
        i.begin_canvas(30.0, 20.0, Some(101), &[json!(["LINGRAD", 100, 0, 0, 10, 10, [[0, 1], [255, 2]]])]);
        assert_eq!(fuel::remaining(), 0);
        assert!(!i.slots.contains_key(&100));
        assert!(i.cmds.is_empty());
    }

    #[test]
    fn osm_restores_only_temporary_slot_and_marker_on_fuel_exhaustion() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.slots.insert(244, Slot::C(1, 2, 3, 255));
        i.mark = Some("kept".into());
        let slots = i.slots.len();
        assert!(fuel::charge(fuel::LIMIT.saturating_sub(1)));
        let mv = Mv { x: 0.0, y: 0.0, w: 40.0, h: 30.0, la0: 5.0, lo0: 0.0, la1: 0.0, lo1: 5.0, proj: 0 };
        i.osm_placeholders(&mv);
        assert_eq!(fuel::remaining(), 0);
        assert_eq!(i.slots.len(), slots);
        assert!(matches!(i.slots.get(&244), Some(Slot::C(1, 2, 3, 255))));
        assert_eq!(i.mark.as_deref(), Some("kept"));
        assert!(i.cmds.is_empty());
    }

    #[test]
    fn timeline_milliseconds_stay_exact_in_browser_metadata() {
        let last = ((1u64 << 53) - 1) / 10;
        assert_eq!(decode::timeline_ms(125), Some(1250));
        assert_eq!(decode::timeline_ms(last), Some(last * 10));
        assert_eq!(decode::timeline_ms(last + 1), None);
    }

    #[test]
    fn object_checkpoint_restores_map_style_palette_and_staged_output() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.exec(&[json!(["MAPVIEW", [0, 0], 40, 25, 2000000, 0, 1000000, 900000, 0, 32])]);
        let previous = i.st.map.as_ref().map(|map| map.la0);
        let previous_clip = i.st.clips.clone();
        let checkpoint = i.begin_object();
        i.st.fill = 2;
        i.st.m = [1.0, 0.0, 0.0, 1.0, 20.0, 20.0];
        i.set_slot(77, Slot::C(1, 2, 3, 255));
        i.exec(&[json!(["RECT", [0, 0], 5, 5])]);
        assert!(!i.cmds.is_empty());
        i.finish_object(checkpoint, false);
        assert_eq!(i.st.map.as_ref().map(|map| map.la0), previous);
        assert!(Arc::ptr_eq(i.st.clips.as_ref().unwrap(), previous_clip.as_ref().unwrap()));
        assert_eq!(i.st.fill, 0);
        assert_eq!(i.st.m, IDENT);
        assert!(!i.slots.contains_key(&77));
        assert!(i.cmds.is_empty());
    }

    #[test]
    fn denied_object_does_not_commit_or_dispatch_later_styles() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.exec(&[json!(["LINE", [5, 5]])]);
        assert_eq!(i.cmds.len(), 1);
        assert!(fuel::charge(fuel::remaining().saturating_sub(100)));
        i.exec(&[json!(["MAPVIEW", [0, 0], 20, 20, 2000000, 0, 1000000, 900000, 0, 2]),
                 json!(["FILL", 4]), json!(["LINE", [8, 8]])]);
        assert!(fuel::denied());
        assert!(i.st.map.is_none() && i.st.clips.is_none());
        assert_eq!(i.st.fill, 0);
        assert_eq!(i.cmds.len(), 1);
        assert!(i.incomplete.iter().any(|text| text == fuel::EXHAUSTED));
    }

    #[test]
    fn degenerate_map_does_not_install_a_clip_or_block_a_sibling() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.exec(&[
            json!(["MAPVIEW", [0, 0], 40, 25, 2000000, 0, 2000000, 900000, 0, 17]),
            json!(["STROKE", 1]),
            json!(["LINE", [28, 50]]),
        ]);
        assert!(i.st.map.is_none());
        assert!(i.st.clips.is_none());
        assert_eq!(i.cmds.len(), 1);
        assert!(i.incomplete.iter().any(|note| note == "Map with an invalid extent is not drawn."));
    }

    #[test]
    fn chart_scale_preserves_normal_telemetry_exponents() {
        assert_eq!(chart_scale(-2), Some(0.01));
        assert_eq!(chart_scale(2), Some(100.0));
        assert!(chart_scale(308).is_some_and(f64::is_finite));
        assert_eq!(chart_scale(309), None);
    }

    #[test]
    fn no_op_spline_and_empty_lathe_do_not_block_sibling_geometry() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.exec(&[
            json!(["P_BSPLINE_CL", []]),
            json!(["P_END", 2]),
            json!(["M3_LATHE", 1, 12, 1, 0, []]),
            json!(["MOVE", [1, 2]]),
            json!(["LINE", [3, 4]]),
        ]);
        assert!(i.incomplete.iter().any(|n| n.contains("B-spline")));
        assert!(i.incomplete.iter().any(|n| n.contains("lathe profile")));
        let (svg, notice) = to_svg(40, 40, &i.cmds, &i.patterns, &i.rasters, &i.tags);
        assert!(svg.contains("M1 2L3 4"));
        assert_eq!(notice, None);
    }

    #[test]
    fn svg_element_error_keeps_following_elements() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        i.exec(&[json!(["MOVE", [1, 2]]), json!(["LINE", [3, 4]])]);
        let invalid = Tag { x: 0.0, y: 3.0, size: 0.0, text: "zero size".into(),
            fill: "#333".into(), anchor: "start".into(), cls: None };
        let valid = Tag { x: 1.0, y: 2.0, size: 6.0, text: "sibling".into(),
            fill: "#333".into(), anchor: "start".into(), cls: None };
        let (svg, notice) = to_svg(40, 40, &i.cmds, &i.patterns, &i.rasters, &[invalid, valid]);
        assert_eq!(notice, Some(BAD_SVG_ELEMENT));
        assert!(svg.contains("M1 2L3 4") && svg.contains("sibling") && !svg.contains("zero size"));
    }

    #[test]
    fn svg_reuses_nested_clips_across_shapes() {
        let _fuel = fuel::Scope::enter();
        let mut i = Interp::new(0.0);
        let outline = rrect_segs(0.0, 0.0, 40.0, 40.0, 0.0);
        i.push_clip(&outline, false);
        let outer = i.st.clips.clone();
        i.push_clip(&rrect_segs(5.0, 5.0, 35.0, 35.0, 0.0), true);
        let inner = i.st.clips.clone();
        for x in [7.0, 17.0] {
            i.shape(rrect_segs(x, 7.0, 5.0, 5.0, 0.0), false, true, false, false);
        }
        i.st.clips = outer;
        i.shape(outline, false, true, false, false);
        assert!(Arc::ptr_eq(
            inner.as_ref().unwrap(),
            i.cmds.first().unwrap().clips.as_ref().unwrap(),
        ));
        let (svg, notice) = to_svg(40, 40, &i.cmds, &i.patterns, &i.rasters, &i.tags);
        assert_eq!(notice, None);
        assert_eq!(svg.matches("<clipPath ").count(), 2);
        assert_eq!(svg.matches("clip-path=\"url(#c1)\"").count(), 2);
    }

    #[test]
    fn finite_map_steps_preserve_increasing_positions() {
        assert_eq!(map_steps(-2.0, 2.0, 1.0).collect::<Vec<_>>(), [-2.0, -1.0, 0.0, 1.0, 2.0]);
        assert_eq!(map_steps(10.0, 11.0, 0.5).count(), 3);
    }

    #[test]
    fn numeric_view_operands_keep_wire_integer_domains() {
        assert_eq!(nu(&json!(u64::MAX)), u64::MAX);
        assert_eq!(ni(&json!(i64::MIN)), i64::MIN);
        assert_eq!(nu(&json!(-1)), 0);
        assert_eq!(ni(&json!(u64::MAX)), 0);
        assert_eq!(nbyte(&json!(u8::MAX)), u8::MAX);
        assert_eq!(nbyte(&json!(u16::from(u8::MAX) + 1)), 0);
    }
}


#[cfg(test)]
mod raster_receive_tests {
    use super::*;

    #[test]
    fn exact_source_pixels_admit_and_one_less_omits_with_placeholder() {
        let image = include_bytes!("../../../conformance/security/raster/tiny.png");
        let raw: String = image.iter().map(|b| format!("{b:02x}")).collect();
        let raw_bytes = raw.len();
        let value = json!({"$hex": raw});
        for (pixels, accepted) in [(6_usize, true), (5, false)] {
            let _scope = crate::fuel::Scope::enter();
            let work = raw_bytes.saturating_add(crate::raster::FALLBACK_RESERVE).saturating_add(pixels);
            assert!(crate::fuel::charge(crate::fuel::LIMIT.saturating_sub(work)));
            let mut it = Interp::new(0.0);
            it.image(Pt(1.0, 1.0), 10.0, 10.0, 1, &value);
            assert_eq!(!it.rasters.is_empty(), accepted);
            assert_eq!(it.cmds.is_empty(), accepted);
            assert_eq!(it.incomplete.is_empty(), accepted);
        }
    }
}


fn template_binding(chunk: &Value) -> Option<(u64, u64)> {
    Some((chunk.get("tid")?.as_u64()?, chunk.get("tcrc")?.as_u64()?))
}

impl Interp {
    fn form_rect(&mut self, x: f64, y: f64, w: f64, h: f64, background: Option<(u8, u8, u8)>, rule: bool) {
        if !self.spend(8) { return; }
        self.cmds.push(Cmd {
            styled: None,
            miter_limit: None,
            form_title: None,
            segs: rrect_segs(x, y, w, h, 0.0),
            fill: background.map(|(r, g, b)| Paint::Solid(r, g, b, 255)),
            stroke: rule.then_some(Paint::Solid(29, 53, 87, 255)),
            width: 0.6, capjoin: 0, dash: Arc::from([]), dashoff: 0.0,
            evenodd: false, clips: None, cls: Some("scribe-form-grid".into()),
        });
    }

    fn form_text(&mut self, x: f64, y: f64, s: &str, size: f64, color: (u8, u8, u8), max: f64, width: Option<f64>) {
        if s.is_empty() || !self.spend(s.len().saturating_mul(16).saturating_add(20)) { return; }
        let missing = |ch| ch != '°' && !hershey::has_char(0, ch);
        let has_missing = s.chars().any(missing);
        let fallback;
        let displayed = if has_missing {
            self.note_once("A form field contains unsupported glyphs shown as question marks; original form bytes retained.");
            fallback = s.chars().map(|ch| if missing(ch) { '?' } else { ch }).collect::<String>();
            &fallback
        } else { s };
        let measured = if has_missing { None } else { width };
        let measured = measured.unwrap_or_else(|| hershey::advance_width(0, displayed, size));
        // Both viewers (including fontless resvg) get genuine stroke paths.
        // The title carries the exact line content for accessibility and fixtures.
        const WIDTH_NOTE: &str = "Form text omitted: too wide to fit; original form bytes retained.";
        let fit = max - 0.5; // Leave room for the form's half-unit stroke.
        let size = if fit <= 0.0 {
            self.note_once(WIDTH_NOTE);
            return;
        } else if measured > fit {
            let scaled = size * fit / measured;
            if scaled < 3.0 {
                self.note_once(WIDTH_NOTE);
                return;
            }
            scaled
        } else { size };
        if !hershey::admit_strokes(0, displayed, |units| self.spend(units)) { return; }
        let (lines, _) = hershey::place(0, displayed, x, y, size, 0);
        let mut segs = Vec::new();
        for ln in lines {
            // Some glyph ink can extend beyond its nominal advance.
            if ln.iter().any(|&(px, _)| px > x + fit) {
                self.note_once(WIDTH_NOTE);
                return;
            }
            let Some((&(x0, y0), rest)) = ln.split_first() else { continue };
            segs.push(Seg::M(Pt(x0, y0)));
            if rest.is_empty() { segs.push(Seg::L(Pt(x0, y0))); }
            for &(x, y) in rest { segs.push(Seg::L(Pt(x, y))); }
        }
        if segs.is_empty() { return; }
        // XML-forbidden controls must not escape the renderer boundary.
        let form_title = Some(if s.chars().all(xml_char) { s.to_owned() } else { displayed.to_owned() });
        let (r, g, b) = color;
        self.cmds.push(Cmd {
            styled: None,
            miter_limit: None,
            form_title, segs, fill: None, stroke: Some(Paint::Solid(r, g, b, 255)),
            width: 0.5, capjoin: 5, dash: Arc::from([]), dashoff: 0.0,
            evenodd: false, clips: None, cls: Some("scribe-form-strokes".into()),
        });
    }

    fn draw_boxed_form(&mut self, form: &crate::forms::Record) -> Result<(), ()> {
        use crate::forms::{Field, Words, OMITTED, UNBOXED};
        let Some(bounds) = form.bounds else { self.note_once(UNBOXED); return Ok(()); };
        let [x, top, w, h] = bounds.map(f64::from);
        let w = w.min(self.w - x);
        let h = h.min(self.h - top);
        if w < 24.0 || h < 16.0 {
            self.note_once("Form body not shown: its display box is outside the visible page; original form bytes retained.");
            return Ok(());
        }
        if !self.spend(form.fields.len().saturating_mul(64)) { return Err(()); }
        let prepared = form.fields.iter().map(|(label, value)| match value {
            Field::Text(v) => Ok((hershey::advance_width(0, label, 0.9), Some(Words::new(v)?))),
            Field::Table(_, _) => Ok((0.0, None)),
        }).collect::<Result<Vec<_>, ()>>()?;
        let unit = prepared.iter().map(|(w, _)| *w).fold(0.0, f64::max);
        let label_w = |s: f64| (unit * s + 14.0).min(w * 0.34);
        let height = |size: f64| -> Result<f64, ()> {
            let col = (w - label_w(size) - 12.0) / (size * 1.1);
            let mut total = size * 2.4;
            for ((_, field), (_, words)) in form.fields.iter().zip(&prepared) {
                if !fuel::charge(1) { return Err(()); }
                match (field, words) {
                    (Field::Text(_), Some(words)) => {
                        let (lines, _) = words.walk(col, |_, _| {})?;
                        total += size * (1.8 * f64::from(u32::try_from(lines.max(1)).map_err(|_| ())?) + 0.6);
                    }
                    (Field::Table(_, rows), _) =>
                        total += size * 1.9 * f64::from(u32::try_from(rows.len().saturating_add(2)).map_err(|_| ())?),
                    _ => return Err(()),
                }
            }
            Ok(total)
        };
        let mut sizes = vec![12.0];
        while let Some(&last) = sizes.last().filter(|v| **v > 4.0) { sizes.push(last * 0.94); }
        let (mut low, mut high) = (0usize, sizes.len().saturating_sub(1));
        while low < high {
            let m = low.saturating_add(high.saturating_sub(low) / 2);
            if height(*sizes.get(m).ok_or(())?)? <= h { high = m; }
            else { low = m.saturating_add(1); }
        }
        let size = *sizes.get(low).ok_or(())?;
        let lw = label_w(size);
        if !self.spend(form.title.len().saturating_mul(3).saturating_add(form.code.len())) { return Err(()); }
        let title = form.title.to_uppercase();
        let head = if title.contains(&form.code.to_uppercase()) { title } else { format!("{}  {title}", form.code) };
        self.form_rect(x, top, w, size * 2.2, Some((29, 53, 87)), false);
        self.form_text(x + 8.0, top + size * 1.55, &head, size * 1.25, (255, 255, 255), w - 16.0, None);
        let mut y = top + size * 2.4;
        let bottom = top + h;
        for (i, ((label, field), (label_width, words))) in form.fields.iter().zip(&prepared).enumerate() {
            if !self.spend(1) { return Err(()); }
            if y + size * 1.55 > bottom {
                self.note_once("Some form fields are outside the display box; original form bytes retained.");
                break;
            }
            match (field, words) {
                (Field::Text(_), Some(words)) => {
                    let mut lines = Vec::new();
                    let (count, omitted) = words.walk((w - lw - 12.0) / (size * 1.1), |s, width| lines.push((s, Some(width))))?;
                    let rows = f64::from(u32::try_from(count.max(1)).map_err(|_| ())?);
                    let rh = size * (1.8 * rows + 0.6);
                    let color = if i.is_multiple_of(2) { (247, 241, 227) } else { (255, 255, 255) };
                    self.form_rect(x, y, w, rh.min(bottom - y), Some(color), true);
                    self.form_text(x + 6.0, y + size * 1.45, label, size * 0.9, (122, 46, 14), lw - 10.0, Some(label_width * size));
                    let yy = y + size * 1.55;
                    let visible = lines.iter().enumerate().take_while(|(j, _)| {
                        u32::try_from(*j).is_ok_and(|j| yy + f64::from(j) * size * 1.8 <= bottom)
                    }).count();
                    if omitted || visible < count {
                        self.note_once(OMITTED);
                        if let Some(line) = lines.get_mut(visible.saturating_sub(1)) {
                            *line = (OMITTED, None);
                        }
                    }
                    for (j, (line, width)) in lines.into_iter().take(visible).enumerate() {
                        if !self.spend(1) { return Err(()); }
                        let yline = yy + f64::from(u32::try_from(j).map_err(|_| ())?) * size * 1.8;
                        self.form_text(x + lw, yline, line, size * 1.1,
                            if width.is_some() { (26, 26, 26) } else { (122, 46, 14) }, w - lw - 8.0,
                            width.map(|v| v * size * 1.1));
                    }
                    y += rh;
                }
                (Field::Table(cols, rows), _) => {
                    if !self.spend(cols.len().saturating_mul(rows.len()).saturating_add(cols.len())) { return Err(()); }
                    let selected: Vec<_> = cols.iter().enumerate().filter_map(|(i, title)| {
                        let len = rows.iter().filter_map(|r| r.get(i)?.as_ref()).map(|c| c.len().min(60)).max()?;
                        Some((i, *title, len.max(title.len().min(12))))
                    }).collect();
                    let sum = selected.iter().fold(0usize, |n, (_, _, len)| n.saturating_add(*len)).max(1);
                    let sum = f64::from(u32::try_from(sum).map_err(|_| ())?);
                    self.form_text(x + 6.0, y + size * 1.3, label, size, (122, 46, 14), w - 12.0, None);
                    y += size * 1.9;
                    for row in std::iter::once(None).chain(rows.iter().map(Some)) {
                        if !self.spend(1) { return Err(()); }
                        if y + size * 1.35 > bottom {
                            self.note_once("Some form table rows are outside the display box; original form bytes retained.");
                            break;
                        }
                        let mut xx = x;
                        for &(i, title, len) in &selected {
                            if !self.spend(1) { return Err(()); }
                            let wc = w * f64::from(u32::try_from(len).map_err(|_| ())?) / sum;
                            let bg = row.is_none().then_some((247, 241, 227));
                            let value = row.map(|r| r.get(i).and_then(Option::as_deref).unwrap_or_default()).unwrap_or(title);
                            self.form_rect(xx, y, wc, (size * 1.9).min(bottom - y), bg, true);
                            self.form_text(xx + 3.0, y + size * 1.35, value,
                                if row.is_none() { size * 0.85 } else { size }, if row.is_none() { (122, 46, 14) } else { (26, 26, 26) },
                                wc - 6.0, None);
                            xx += wc;
                        }
                        y += size * 1.9;
                    }
                }
                _ => return Err(()),
            }
        }
        Ok(())
    }
}

// ------------------------------------------------------------------ LBOX label boxes
impl Interp {
    fn lbox_payload(&mut self, a: &[Value]) -> Option<Vec<u8>> {
        let v = a.get(2)?;
        let s = v.get("$hex").and_then(Value::as_str).or_else(|| v.as_str())?;
        self.spend(s.len()).then(|| hex_of(s))
    }

    fn lbox_is(op: &Value) -> bool {
        op.as_array().is_some_and(|a| a.first().and_then(Value::as_str) == Some("XOP")
            && a.get(1).and_then(Value::as_u64) == Some(crate::lbox::EXT_ID))
    }

    fn lbox_label_op(name: &str) -> bool {
        matches!(name, "TEXT" | "FIELD" | "MTEXT" | "GEOMARK" | "MWPT")
    }

    fn lbox_state_op(name: &str) -> bool {
        matches!(name, "FILL" | "STROKE" | "WIDTH" | "FONT" | "TSIZE" | "TALIGN" | "TCOLOR" | "CAPJOIN" | "DASH"
            | "SHIFT" | "ALPHA" | "MARKERS" | "DASHOFF" | "LSTYLE" | "SSTYLE" | "COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "CONIC" | "PFX" | "HATCH" | "TEXTURE"
            | "PUSH" | "POP" | "TRANSLATE" | "SCALE" | "ROTATE" | "MATRIX" | "NOP")
    }

    pub(crate) fn lbox_before_op(&mut self, ops: &[Value], i: usize, body: usize) {
        let Some(op) = ops.get(i) else { return };
        let name = op.as_array().and_then(|a| a.first()).and_then(Value::as_str).unwrap_or("");
        if let Some(g) = &self.lbox_group {
            if g.body == body && !g.suppress.contains(&i)
                && (Self::lbox_is(op) || (!Self::lbox_label_op(name) && !Self::lbox_state_op(name)))
            {
                self.lbox_group = None;
            }
        }
        if !Self::lbox_is(op) {
            return;
        }
        let a = op.as_array().unwrap();
        let Some(bytes) = self.lbox_payload(a) else { return };
        let Some(b) = crate::lbox::decode(&bytes) else { return };
        self.lbox_group = None;
        if b.once.is_some() {
            self.lbox_start_group(ops, i, body, b);
        } else {
            self.st.lbox = if b.active() { Some(b) } else { None };
        }
    }

    fn lbox_start_group(&mut self, ops: &[Value], i: usize, body: usize, b: crate::lbox::LBox) {
        let mut runs: Vec<(f64, f64, f64, f64, f64, u8)> = vec![];
        let mut members = vec![];
        let mut first: Option<(St, Pt)> = None;
        let mut cur = self.st.clone();
        let mut stack: Vec<St> = vec![];
        let mut left = b.once.unwrap_or(0);
        let mut j = i.saturating_add(1);
        while j < ops.len() && left > 0 {
            if !self.spend(1) { return; }
            let Some(op) = ops.get(j) else { break };
            j = j.saturating_add(1);
            let Some(a) = op.as_array() else { break };
            let name = a.first().and_then(Value::as_str).unwrap_or("");
            if Self::lbox_is(op) {
                break;
            }
            if name == "TEXT" || name == "FIELD" {
                left = left.saturating_sub(1);
                members.push(j.saturating_sub(1));
                let p = npt(a.get(1).unwrap_or(&Value::Null));
                let field = (name == "FIELD").then(|| self.field_text(nu(a.get(2).unwrap_or(&Value::Null)))).flatten();
                let text = if name == "TEXT" { a.get(2).and_then(Value::as_str).unwrap_or("") }
                    else { field.as_deref().unwrap_or("") };
                if !self.spend(text.len()) { return; }
                if text.is_empty() {
                    continue;
                }
                if first.is_none() {
                    first = Some((cur.clone(), Pt(p.0, p.1)));
                }
                // transform into the first label's user space
                let base = first.as_ref().unwrap().0.m;
                let mut q = apply(cur.m, Pt(p.0, p.1));
                if let Some(inv) = invert(base) {
                    q = apply(inv, q);
                }
                let w = outline::label_width(cur.font, text, cur.tsize, false);
                let e = crate::lbox::text_extent(q.0, q.1, w, cur.tsize, cur.talign);
                runs.push((e.0, e.1, e.2, e.3, cur.tsize, cur.talign));
                continue;
            }
            if matches!(name, "MTEXT" | "GEOMARK" | "MWPT") {
                left = left.saturating_sub(1);
                members.push(j.saturating_sub(1));
                continue;
            }
            if Self::lbox_state_op(name) {
                // Charge the extra state retained by lookahead equally on native and wasm.
                if name == "PUSH" && !self.spend(512) { return; }
                lbox_apply_state(&mut cur, &mut stack, name, a);
                continue;
            }
            break;
        }
        self.lbox_group = Some(LBoxGroup { body, suppress: members, box_: b.clone() });
        if runs.is_empty() {
            return;
        }
        let (fst, fpt) = first.unwrap();
        let saved = std::mem::replace(&mut self.st, fst);
        self.lbox_draw_box(&b, &runs, (fpt.0, fpt.1), None);
        self.st = saved;
    }

    pub(crate) fn lbox_for(&self, body: usize, i: usize) -> Option<(crate::lbox::LBox, bool)> {
        if let Some(g) = &self.lbox_group {
            if g.body == body && g.suppress.contains(&i) {
                return Some((g.box_.clone(), true));
            }
        }
        self.st.lbox.clone().map(|b| (b, false))
    }

    fn lbox_text(&mut self, x: f64, y: f64, s: &str, b: Option<crate::lbox::LBox>, grouped: bool) {
        if let Some(b) = b {
            if !s.is_empty() && !self.st.hidden && !grouped {
                if !self.spend(s.len()) { return; }
                let w = outline::label_width(self.st.font, s, self.st.tsize, false);
                let e = crate::lbox::text_extent(x, y, w, self.st.tsize, self.st.talign);
                self.lbox_draw_box(&b, &[(e.0, e.1, e.2, e.3, self.st.tsize, self.st.talign)], (x, y), None);
            }
            let ink = self.lbox_ink(&b);
            let saved = self.st.tcolor;
            if let Some(k) = ink {
                self.st.tcolor = k;
            }
            self.text_at(x, y, s, None, 1.0);
            self.st.tcolor = saved;
            return;
        }
        self.text_at(x, y, s, None, 1.0);
    }

    pub(crate) fn lbox_ink(&self, b: &crate::lbox::LBox) -> Option<u64> {
        if let Some(p) = b.inkpaint {
            return Some(p);
        }
        if !b.ink || self.st.fill == 0 {
            return None;
        }
        let Some(slot_ix) = self.st.fill.checked_sub(1) else { return None };
        match self.slots.get(&slot_ix) {
            Some(Slot::C(r, g, bl, a)) => {
                let alpha = f64::from(*a) * self.st.alpha / 255.0;
                let k = crate::lbox::ink_colour((*r, *g, *bl, crate::casts::f64_u8(alpha.round())))?;
                if k == (0, 0, 0) {
                    return Some(1);
                }
                if k == (255, 255, 255) {
                    return Some(2);
                }
                for (idx, slot) in &self.slots {
                    if let Slot::C(r2, g2, b2, 255) = slot {
                        if (*r2, *g2, *b2) == k {
                            return Some(idx.saturating_add(1));
                        }
                    }
                }
                None
            }
            _ => None,
        }
    }

    pub(crate) fn lbox_draw_box(&mut self, b: &crate::lbox::LBox, runs: &[(f64, f64, f64, f64, f64, u8)], anchor: (f64, f64), target_abs: Option<(f64, f64)>) {
        let target = target_abs.or_else(|| b.target.map(|t| (anchor.0 + t.0 as f64, anchor.1 + t.1 as f64)));
        let mut g = crate::lbox::layout(runs, b, 1.0);
        if g.shape == 6 {
            if let Some(t) = target {
                let cx = (g.box_.0 + g.box_.2) / 2.0;
                let d = if t.0 >= cx { 1.0 } else { -1.0 };
                g = crate::lbox::layout(runs, b, d);
            }
        }
        if g.shape == 0 {
            return;
        }
        if let Some(path) = crate::lbox::outline(&g, b) {
            self.shape(path, true, true, false, false);
        }
        if b.shape != 6 {
            match crate::lbox::pointer(&g, b, target) {
                Some(crate::lbox::Pointer::Tail(t)) => {
                    let tri: Vec<Seg> = t.first().map(|a| Seg::M(*a)).into_iter().chain(t.iter().skip(1).map(|q| Seg::L(*q))).chain([Seg::Z]).collect();
                    self.shape(tri, true, true, false, false);
                }
                Some(crate::lbox::Pointer::Line(p)) => {
                    let s: Vec<Seg> = p.first().map(|a| Seg::M(*a)).into_iter().chain(p.iter().skip(1).map(|q| Seg::L(*q))).collect();
                    self.shape(s, false, true, false, true);
                }
                None => {}
            }
        }
        if let Some((icx, icy, isz, sid)) = g.icon {
            if let Some(body) = self.syms.get(&sid).cloned() {
                let saved = self.st.clone();
                let sc = isz / 32.0;
                self.st.m = mul(self.st.m, [sc, 0.0, 0.0, sc, icx, icy]);
                let ink = self.lbox_ink(b);
                if let Some(k) = ink {
                    self.st.stroke = k;
                }
                self.st.lbox = None;
                self.exec(&body);
                self.st = saved;
            }
        }
    }
}

fn invert(m: Mat) -> Option<Mat> {
    let [a, b, c, d, e, f] = m;
    let det = a * d - b * c;
    if det == 0.0 || !det.is_finite() {
        return None;
    }
    Some([d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det])
}

fn lbox_apply_state(st: &mut St, stack: &mut Vec<St>, name: &str, a: &[Value]) {
    let v = |k: usize| a.get(k).unwrap_or(&Value::Null);
    match name {
        "FILL" => st.fill = nu(v(1)),
        "STROKE" => {
            st.stroke = nu(v(1));
            st.stroke_authored = true;
        }
        "WIDTH" => st.width = nf(v(1)),
        "FONT" => st.font = usize::try_from(nu(v(1))).unwrap_or(usize::MAX),
        "TSIZE" => st.tsize = nf(v(1)),
        "TALIGN" => st.talign = nbyte(v(1)),
        "TCOLOR" => st.tcolor = nu(v(1)),
        "PUSH" => stack.push(st.clone()),
        "POP" => {
            if let Some(s) = stack.pop() {
                *st = s;
            }
        }
        "TRANSLATE" => st.m = mul(st.m, [1.0, 0.0, 0.0, 1.0, nf(v(1)), nf(v(2))]),
        "SCALE" => st.m = mul(st.m, [nf(v(1)) / 256.0, 0.0, 0.0, nf(v(2)) / 256.0, 0.0, 0.0]),
        "ROTATE" => {
            let t = nf(v(1)) / 1024.0 * 2.0 * std::f64::consts::PI;
            st.m = mul(st.m, [t.cos(), t.sin(), -t.sin(), t.cos(), 0.0, 0.0]);
        }
        "MATRIX" => st.m = mul(st.m, [nf(v(1)) / 1024.0, nf(v(2)) / 1024.0, nf(v(3)) / 1024.0, nf(v(4)) / 1024.0, nf(v(5)), nf(v(6))]),
        _ => {}
    }
}

impl Interp {
    /// Boxed map label (ADR 6, map anchoring). True when a label box is active and the label was drawn.
    /// `fixed`: the text sits at that point when the anchor is 0 (GEOMARK); otherwise the box is the extent
    /// for the fixed candidate search (MTEXT, MWPT).
    pub(crate) fn map_label_lb(&mut self, ax: f64, ay: f64, text: &str, size: f64, fixed: Option<Pt>) -> bool {
        let Some(b) = self.st.lbox.clone().filter(|b| b.active()) else { return false };
        if text.is_empty() || self.st.hidden {
            return true;
        }
        if !self.spend(text.len().saturating_mul(8)) { return true; }
        let size = size.max(6.0);
        let tw = outline::label_width(self.st.font, text, size, false);
        let probe = crate::lbox::layout(&[(0.0, 0.0, tw, size, size, 0)], &b, 1.0);
        let (m_l, m_t) = (-probe.box_.0, -probe.box_.1);
        let (bw, bh) = (probe.box_.2 - probe.box_.0, probe.box_.3 - probe.box_.1);
        let off = if b.anchor != 0 { 5.0_f64.max(0.4 * size) } else { 5.0 };
        const DIRS: [(f64, f64); 9] = [(0.0, 0.0), (1.0, 0.0), (1.0, -1.0), (0.0, -1.0), (-1.0, -1.0), (-1.0, 0.0), (-1.0, 1.0), (0.0, 1.0), (1.0, 1.0)];
        let frame = self.st.map.clone();
        let mut best: Option<((f64, f64, f64, f64), f64)> = None;
        if let (Some(f), 0) = (fixed, b.anchor) {
            let mut r = (f.0 - m_l, f.1 - size - m_t, bw, bh);
            if let Some(o) = b.offset { r.0 += o.0 as f64; r.1 += o.1 as f64; }
            best = Some((r, 0.0));
        } else {
            let order: Vec<usize> = if b.anchor != 0 { vec![usize::from(b.anchor).saturating_sub(1)] } else { vec![1, 2, 8, 3, 7, 5, 4, 6] };
            for i in order {
                let (dx, dy) = DIRS.get(i).copied().unwrap_or((0.0, 0.0));
                if !self.spend(self.labels.len().saturating_add(1)) { return true; }
                let mut bx = ax + if dx > 0.0 { off } else if dx < 0.0 { -off - bw } else { -bw / 2.0 };
                let mut by = ay + if dy > 0.0 { off / 2.0 } else if dy < 0.0 { -bh - off / 2.0 } else { -bh / 2.0 };
                if let Some(o) = b.offset {
                    bx += o.0 as f64;
                    by += o.1 as f64;
                }
                let rect = (bx, by, bw, bh);
                let inside = frame.as_ref().is_none_or(|mv| rect.0 >= mv.x && rect.1 >= mv.y && rect.0 + rect.2 <= mv.x + mv.w && rect.1 + rect.3 <= mv.y + mv.h);
                let overlap = if self.st.mapopt.collide { self.label_overlap(rect) } else { 0.0 };
                if (inside && overlap <= 0.0) || b.anchor != 0 || !self.st.mapopt.collide {
                    best = Some((rect, 0.0));
                    break;
                }
                let score = overlap + if inside { 0.0 } else { 1.0e6 };
                if best.is_none_or(|(_, s)| score < s) {
                    best = Some((rect, score));
                }
            }
        }
        let Some(((bx, by, bw, bh), _)) = best else { return true };
        let (tx, ty) = (bx + m_l, by + m_t + size);
        let moved = b.offset.is_some() || (bx + bw / 2.0 - ax).hypot(by + bh / 2.0 - ay) > bh * 1.5;
        let saved_size = self.st.tsize;
        self.st.tsize = size;
        self.lbox_draw_box(&b, &[(tx, ty - size, tx + tw, ty, size, 0)], (ax, ay), if moved && b.pointer != 0 { Some((ax, ay)) } else { None });
        let ink = self.lbox_ink(&b);
        let saved_c = self.st.tcolor;
        if let Some(k) = ink { self.st.tcolor = k; }
        self.text_at(tx, ty, text, Some(0), 1.0);
        self.st.tcolor = saved_c;
        self.st.tsize = saved_size;
        self.reserve_map_box(bx - 1.0, by - 1.0, bw + 2.0, bh + 2.0);
        true
    }
}
