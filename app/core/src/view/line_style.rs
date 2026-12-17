use super::*;
use kinds_a::{stroke_sections, Options, Piece};
use linegeom::{Spine, StyleLimit, StyleResult};

#[derive(Clone)]
pub(super) struct Selected {
    pub kind: u64,
    pub fields: Arc<Value>,
}
#[derive(Default, Clone)]
pub(super) struct LineState {
    budget: linegeom::PictureBudget,
    moving: Rc<Vec<Selected>>,
}

#[derive(Clone, Copy)]
pub(super) enum Outline {
    Path,
    Rect(Pt, f64, f64, f64),
    Ellipse(Pt, f64, f64),
    Arc {
        center: Pt,
        r: f64,
        start: f64,
        sweep: f64,
        pie: bool,
    },
}
impl Outline {
    fn spines(self, segs: &[Seg], zoom: f64, normalize: bool) -> StyleResult<Vec<Spine>> {
        let spine = match self {
            Self::Path => return Ok(linegeom::path_spines_with_direction(segs, normalize)),
            Self::Rect(Pt(x, y), w, h, r) => linegeom::rect(x, y, w, h, r, zoom)?,
            Self::Ellipse(Pt(x, y), rx, ry) => linegeom::ellipse(x, y, rx, ry, zoom)?,
            Self::Arc {
                center: Pt(x, y),
                r,
                start,
                sweep,
                pie: true,
            } => linegeom::pie(x, y, r, start, sweep, zoom)?,
            Self::Arc {
                center,
                r,
                start,
                sweep,
                ..
            } => Spine::new(
                linegeom::arc(center, Pt(r, r), start, sweep, zoom)?,
                false,
                center,
            ),
        };
        Ok(vec![spine])
    }
}
fn solid([r, g, b, a]: [u8; 4]) -> Paint {
    Paint::Solid(r, g, b, a)
}

fn shade_paint(paint: &mut Paint, colour: &impl Fn([u8; 4]) -> [u8; 4]) {
    match paint {
        Paint::Solid(r, g, b, a) => *paint = solid(colour([*r, *g, *b, *a])),
        Paint::Lin { stops, .. } | Paint::Rad { stops, .. } => {
            for (_, c) in stops {
                *c = colour((*c).into()).into();
            }
        }
        Paint::Affine(inner, _) => shade_paint(inner, colour),
        Paint::Hatch { fg, bg, .. } => {
            *fg = colour((*fg).into()).into();
            *bg = bg.map(|c| colour(c.into()).into());
        }
        _ => {}
    }
}

impl Interp {
    #[allow(clippy::too_many_arguments)]
    pub(super) fn styled_shape(
        &mut self,
        selection: Option<&Selected>,
        outline: Outline,
        segs: &[Seg],
        dsegs: &[Seg],
        fill: &Option<Paint>,
        stroke: &Paint,
        evenodd: bool,
        ends: markers::Ends,
        legacy: bool,
    ) -> StyleResult<Option<Vec<markers::Frames>>> {
        let (kind, fields) =
            selection.map_or((0, &Value::Null), |sel| (sel.kind, sel.fields.as_ref()));
        let toggle = fields["params"]
            .get("CM")
            .and_then(Value::as_bool)
            .unwrap_or(false);
        let m = self.st.m;
        let [a, b, c, d, _, _] = m;
        let zoom = ((a + d).hypot(b - c) + (a - d).hypot(b + c)) / 2.;
        let plain = selection.is_none();
        let opts = Options {
            width: self.st.width / 2.,
            zoom: zoom.max(1.),
            seconds: self.t,
            track: self.st.line_track,
            dashoff: self.st.dashoff,
        };
        let sc = mscale(m);
        let packed = fields["capjoin"]
            .as_u64()
            .and_then(|n| u8::try_from(n).ok())
            .unwrap_or(self.st.capjoin);
        let (cap, join) = linegeom::capjoin(packed);
        let packed = cap | (join << 2);
        let recipe_mode = crate::lstyle::recipe::catalogue(kind);
        // Recipes resolve their paints from their own material bindings.
        let decoration = if recipe_mode.is_some() {
            &Value::Null
        } else {
            fields
        };
        // A tone may name a PATTERN slot that no fill has realized yet.
        for refer in decoration["tones"].as_array().into_iter().flatten().map(nu) {
            if let Some(slot) = refer
                .checked_sub(1)
                .filter(|s| matches!(self.slots.get(s), Some(Slot::Pat { .. })))
            {
                self.realize_pattern(slot);
            }
        }
        let tones: Vec<_> = decoration["tones"]
            .as_array()
            .into_iter()
            .flatten()
            .map(|v| self.shape_paint(nu(v), dsegs, opts.width * sc * 2.))
            .collect();
        let rgba = |refer| {
            let (r, g, b, a) = self.color_of(refer);
            [
                r,
                g,
                b,
                f64_u8((f64::from(a) * self.st.alpha / 255.).round_ties_even()),
            ]
        };
        let profile = kinds_a::pairs(decoration, "profile");
        let stops: Vec<_> = decoration["pathgrad"]
            .as_array()
            .into_iter()
            .flatten()
            .map(|p| (nbyte(&p[0]), rgba(nu(&p[1]))))
            .collect();
        let authored = self.st.stroke_authored
            || self.st.stroke != 1
            || !stops.is_empty()
            || !tones.is_empty();
        let mut glow_color = rgba(self.st.stroke);
        glow_color[3] = f64_u8((self.st.alpha * 80. / 255.).floor());
        let gl = &decoration["glow"];
        if let Some(p) = gl[1].as_u64() {
            glow_color = rgba(p);
        }
        let glow = linegeom::glow(0., nbyte(&gl[0]), glow_color, Some(glow_color))?;
        let mut layers: Vec<Vec<Cmd>> = glow.iter().map(|_| Vec::new()).collect();
        let mut main = Vec::new();
        let recipe = if let Some(mode) = recipe_mode {
            let library = match &self.recipe_library {
                Some(lib) => lib.as_ref(),
                None => crate::lstyle::recipe::Library::bundled(),
            };
            Some(library.select(kind, mode)?)
        } else {
            None
        };
        let mut state = self.line_state.clone();
        if let Some(selection) = selection.filter(|selection| {
            opts.seconds != 0.
                && (opts.track.is_some() || fields["motion"].as_i64().unwrap_or(0) != 0)
                && !state.moving.iter().any(|s| {
                    s.kind == selection.kind
                        && (Arc::ptr_eq(&s.fields, &selection.fields)
                            || s.fields.is_null() && fields.is_null())
                })
        }) {
            state.budget.add_animation(1, 0)?;
            Rc::make_mut(&mut state.moving).push(selection.clone());
        }
        let group = Rc::new(());
        let minimum_width = if recipe.is_some() || kinds_b::size_width(kind) {
            0.
        } else {
            0.5
        };
        let cmd = |segs, fill, stroke, width: f64, evenodd| Cmd {
            styled: Some(Rc::clone(&group)),
            miter_limit: Some(3),
            segs,
            fill,
            stroke,
            width: width.max(minimum_width),
            evenodd,
            capjoin: packed,
            dash: Arc::default(),
            dashoff: 0.,
            clips: self.st.clips.clone(),
            cls: self.mark.clone(),
            form_title: None,
        };
        let path = |points: &[Pt], closed| tf_segs(m, &self.poly(points, closed));
        let mut glyphs = Vec::new();
        let mut legacy_frames = Vec::new();
        let mut plain_segs = Vec::new();
        for mut spine in outline.spines(segs, opts.zoom, !plain)? {
            if spine.length() == 0. {
                continue;
            }
            let marked = ends.iter().any(Option::is_some) && !spine.closed();
            let wave = kinds_a::is_wave(kind);
            let drafting = matches!(kind, 61 | 62 | 64);
            if let Some(recipe) = &recipe {
                let insets = if marked {
                    glyphs.extend(markers::paths(&spine, &[], ends, opts.width, opts.zoom)?);
                    ends.map(|end| end.map_or(0., |e| e.inset))
                } else {
                    [0.; 2]
                };
                if legacy && !spine.closed() {
                    legacy_frames.extend(markers::spine_frames(&spine));
                }
                let line = match stroke {
                    Paint::Solid(r, g, b, a) => [*r, *g, *b, *a],
                    _ => {
                        let (r, g, b, _) = self.color_of(self.st.stroke);
                        [r, g, b, f64_u8(self.st.alpha)]
                    }
                };
                let paths = recipe.expand(
                    spine,
                    fields,
                    opts,
                    m,
                    line,
                    self.st.stroke_authored || self.st.stroke != 1,
                    &self.line_palette,
                    &mut state.budget,
                    insets,
                )?;
                for p in paths {
                    let mut c = cmd(p.segs, p.fill, p.stroke, p.width, false);
                    c.capjoin = p.cap;
                    main.push(c);
                }
                continue;
            }
            if marked && !wave {
                glyphs.extend(markers::paths(&spine, &[], ends, opts.width, opts.zoom)?);
                if !drafting {
                    if markers::covered(&spine, ends) {
                        continue;
                    }
                    if plain {
                        spine = markers::trim(spine, ends).expect("carrier is not covered");
                    }
                }
            }
            if plain {
                if let Some(first) = spine.cubics().first() {
                    plain_segs.push(Seg::M(first[0]));
                    plain_segs.extend(spine.cubics().iter().map(|&[_, b, c, d]| Seg::C(b, c, d)));
                    if spine.closed() {
                        plain_segs.push(Seg::Z);
                    }
                }
                continue;
            }
            spine = kinds_a::travel(spine, fields);
            let len = spine.length();
            let base_frames = markers::spine_frames(&spine).filter(|_| legacy && !spine.closed());
            let pieces = if marked && (wave || drafting) {
                let mut pieces =
                    kinds_a::travelled_geometry(kind, spine.clone(), fields, opts, &mut state.budget)?;
                if wave {
                    glyphs.extend(markers::paths(
                        &spine, &pieces, ends, opts.width, opts.zoom,
                    )?);
                    markers::trim_waves(&mut pieces, ends);
                    pieces
                } else {
                    markers::trim_drafting(&spine, pieces, ends, opts.zoom)?
                }
            } else if marked {
                let pieces =
                    kinds_a::travelled_geometry(kind, spine.clone(), fields, opts, &mut state.budget)?;
                markers::trim_pieces(&spine, pieces, ends)
            } else {
                kinds_a::travelled_geometry(kind, spine.clone(), fields, opts, &mut state.budget)?
            };
            if let Some(base) = base_frames {
                legacy_frames.push(markers::frames(base, if wave { &pieces } else { &[] }));
            }
            let piece_paint = |p: &Piece| -> StyleResult<Option<Paint>> {
                let colour = |rgba: [u8; 4]| {
                    let mut col = p.material.map_or(rgba, |mat| {
                        mat.paint(kind, toggle, authored, rgba, &self.line_palette)
                    });
                    col[3] = f64_u8((f64::from(col[3]) * p.opacity).round_ties_even());
                    col
                };
                let mut paint =
                    linegeom::tone(&tones, p.index, Some(stroke.clone()), p.gap)?.flatten();
                if paint.is_some() && !stops.is_empty() {
                    let stops: Vec<_> = stops.iter().map(|&(s, c)| (s, colour(c))).collect();
                    let first = linegeom::pathgrad(&stops, p.start, len, [0; 4])?;
                    let last = linegeom::pathgrad(&stops, p.end, len, [0; 4])?;
                    let (mut a, mut b) = (
                        *p.points.first().expect("drawable piece"),
                        *p.points.last().expect("drawable piece"),
                    );
                    if p.filled && p.start != p.end {
                        // A filled band runs out along one rail and back along
                        // the other, so its ends both sit at the interval start.
                        a = spine.point(p.start, 0.);
                        b = spine.point(p.end, 0.);
                    }
                    if first != last && a != b {
                        return Ok(Some(Paint::Lin {
                            a: apply(m, a),
                            b: apply(m, b),
                            stops: vec![(0., first.into()), (1., last.into())],
                        }));
                    }
                    return Ok(Some(solid(first)));
                }
                if let Some(paint) = &mut paint {
                    if p.material.is_some() || p.opacity != 1. {
                        shade_paint(paint, &colour);
                    }
                }
                Ok(paint)
            };
            for chain in pieces.chunk_by(|_, next| next.continues) {
                let paints = chain
                    .iter()
                    .map(piece_paint)
                    .collect::<StyleResult<Vec<_>>>()?;
                if paints.iter().all(Option::is_none) {
                    continue;
                }
                let widths = chain
                    .iter()
                    .map(|p| {
                        if profile.is_empty() || kinds_b::size_width(kind) {
                            return Ok((p.width, p.width));
                        }
                        let w = |s| {
                            linegeom::width_profile(&profile, s, len, opts.width)
                                .map(|w| w * p.width / opts.width.max(0.5))
                        };
                        Ok((w(p.start)?, w(p.end)?))
                    })
                    .collect::<StyleResult<Vec<_>>>()?;
                if let [p] = chain {
                    let (w0, w1) = *widths.first().unwrap();
                    let w = (w0 + w1) / 2.;
                    let square_dot = !p.filled
                        && p.start == p.end
                        && packed & 3 == 2
                        && p.points.len() >= 2
                        && p
                            .points
                            .first()
                            .is_some_and(|first| p.points.iter().all(|q| q == first));
                    if let (true, Some(&Pt(x, y))) = (square_dot, p.points.first()) {
                        // Cairo strokes no zero-length segment with square caps, so
                        // fill the square the two caps would cover.
                        let (_, Pt(tx, ty)) = spine.at(p.start);
                        let square = |half: f64| {
                            path(
                                &[
                                    Pt(x + (tx - ty) * half, y + (ty + tx) * half),
                                    Pt(x + (tx + ty) * half, y + (ty - tx) * half),
                                    Pt(x - (tx - ty) * half, y - (ty + tx) * half),
                                    Pt(x - (tx + ty) * half, y - (ty - tx) * half),
                                ],
                                true,
                            )
                        };
                        for (layer, &(extra, col)) in layers.iter_mut().zip(&glow) {
                            layer.push(cmd(square((w + extra) / 2.), Some(solid(col)), None, 0., false));
                        }
                        let paint = paints.into_iter().next().flatten();
                        main.push(cmd(square(w / 2.), paint, None, 0., false));
                        continue;
                    }
                    let segs = path(&p.points, p.closed);
                    for (layer, &(extra, col)) in layers.iter_mut().zip(&glow) {
                        layer.push(cmd(
                            segs.clone(),
                            None,
                            Some(solid(col)),
                            ((if p.filled { 0. } else { w }) + extra) * sc,
                            false,
                        ));
                    }
                    let paint = paints.into_iter().next().flatten();
                    let (fill, stroke) = if p.filled {
                        (paint, None)
                    } else {
                        (None, paint)
                    };
                    main.push(cmd(segs, fill, stroke, w * sc, false));
                } else {
                    let sections = |extra| -> StyleResult<Vec<Vec<Seg>>> {
                        Ok(stroke_sections(chain, &widths, extra, packed, opts.zoom)?
                            .into_iter()
                            .map(|p| path(&p, true))
                            .collect())
                    };
                    for (layer, &(extra, col)) in layers.iter_mut().zip(&glow) {
                        layer.push(cmd(
                            sections(extra)?.into_iter().flatten().collect(),
                            Some(solid(col)),
                            None,
                            0.,
                            false,
                        ));
                    }
                    let paint = if paints.array_windows().any(|[a, b]| a != b) {
                        Some(Paint::Sections(
                            sections(4. / opts.zoom)?.into_iter().zip(paints).collect(),
                        ))
                    } else {
                        paints.into_iter().next().flatten()
                    };
                    main.push(cmd(
                        sections(0.)?.into_iter().flatten().collect(),
                        paint,
                        None,
                        0.,
                        false,
                    ));
                }
            }
        }
        let mut staged = Vec::new();
        if fill.is_some() {
            staged.push(cmd(dsegs.to_vec(), fill.clone(), None, 0., evenodd));
        }
        staged.extend(layers.into_iter().flatten());
        staged.extend(main);
        if !plain_segs.is_empty() {
            let mut body = cmd(
                tf_segs(m, &plain_segs),
                None,
                Some(stroke.clone()),
                opts.width * sc,
                false,
            );
            body.miter_limit = Some(10);
            body.dash = self.st.dash.clone();
            body.dashoff = self.st.dashoff;
            body.capjoin = self.st.capjoin;
            staged.push(body);
        }
        for p in glyphs {
            let mut glyph = cmd(
                path(&p.points, p.closed),
                p.filled.then(|| stroke.clone()),
                Some(stroke.clone()),
                (p.width * sc).max(0.5),
                false,
            );
            glyph.capjoin = 5;
            staged.push(glyph);
        }
        if self
            .cmds
            .len()
            .saturating_add(self.extra_cmds)
            .saturating_add(staged.len())
            > MAX_CMDS
        {
            return Err(StyleLimit(
                "Line style shapes per picture exceeds 100000.".into(),
            ));
        }
        let work = staged.iter().fold(0usize, |n, c| {
            let bands = if let Some(Paint::Sections(bands)) = &c.fill {
                bands
                    .iter()
                    .fold(0usize, |n, (path, _)| n.saturating_add(path.len()))
            } else {
                0
            };
            n.saturating_add(c.segs.len())
                .saturating_add(bands)
                .saturating_add(1)
        });
        if !self.spend(work) {
            return Err(StyleLimit(fuel::EXHAUSTED.into()));
        }
        self.line_state = state;
        self.cmds.extend(staged);
        Ok((!plain).then_some(legacy_frames))
    }
}
