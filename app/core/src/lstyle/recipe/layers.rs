use super::*;
pub(super) struct Cell<'a> {
    pub a: f64,
    pub b: f64,
    pub d0: f64,
    pub d1: f64,
    pub rng: &'a mut dyn Iterator<Item = u32>,
}
type Stops = Vec<(f64, (u8, u8, u8, u8))>;
pub(super) fn stops(draw: &Drawing, spec: &Node, e: &Env, alpha: f64) -> Result<Stops> {
    let mut stops = vec![];
    let mut prev = 0.;
    for stop in spec.key("stops")?.arr()? {
        let [t, c] = stop.arr()? else {
            return Err(Invalid);
        };
        let t = t.n(e)?;
        if !(prev..=1.).contains(&t) {
            return Err(Invalid);
        }
        prev = t;
        stops.push((t, draw.shade(c.eval(e)?.colour()?, alpha).into()));
    }
    if stops.is_empty() {
        Err(Invalid)
    } else {
        Ok(stops)
    }
}
fn paint(
    draw: &Drawing,
    spec: &Node,
    e: &Env,
    sp: &Spine,
    cell: Option<&Cell>,
    m: Mat,
    alpha: f64,
) -> Result<Option<Paint>> {
    if matches!(spec, Node::Null) {
        return Ok(None);
    }
    if let Node::Object(items) = spec {
        let [(kind, grad)] = items.as_slice() else {
            return Err(Invalid);
        };
        let stops = stops(draw, grad, e, alpha)?;
        let p = match kind.as_str() {
            "linear" => Paint::Lin {
                a: grad.key("p0")?.pair(e)?,
                b: grad.key("p1")?.pair(e)?,
                stops,
            },
            "radial" => {
                let c = grad.key("c")?.pair(e)?;
                let f = grad.get("f").map_or(Ok(c), |p| p.pair(e))?;
                Paint::Focal {
                    c,
                    r: grad.val("r", e)?,
                    f,
                    stops,
                }
            }
            "across" => {
                let cell = cell.ok_or(Invalid)?;
                let mid = (cell.a + cell.b) / 2.;
                Paint::Lin {
                    a: sp.point(mid, cell.d0),
                    b: sp.point(mid, cell.d1),
                    stops,
                }
            }
            _ => return Err(Invalid),
        };
        Ok(Some(Paint::Affine(Box::new(p), m)))
    } else {
        Ok(Some(draw.solid(spec.eval(e)?.colour()?, alpha)))
    }
}
fn path(spec: &Node, e: &Env) -> Result<Vec<Seg>> {
    let mut out = vec![];
    for cmd in spec.key("path")?.arr()? {
        let (op, args) = cmd.arr()?.split_first().ok_or(Invalid)?;
        let pt = |x: &Node, y: &Node| -> Result<Pt> { Ok(Pt(x.n(e)?, y.n(e)?)) };
        out.push(match (op.text()?, args) {
            ("M", [x, y]) => Seg::M(pt(x, y)?),
            ("L", [x, y]) => Seg::L(pt(x, y)?),
            ("C", [x, y, a, b, c, d]) => Seg::C(pt(x, y)?, pt(a, b)?, pt(c, d)?),
            ("Z", []) => Seg::Z,
            _ => return Err(Invalid),
        });
    }
    Ok(out)
}
#[allow(clippy::too_many_arguments)]
pub(super) fn layers<'a>(
    draw: &mut Drawing,
    items: &mut dyn Iterator<Item = &'a Node>,
    env: &Env<'a>,
    matrix: Mat,
    p: &Placement<'a>,
    anchor: Option<f64>,
    mut cell: Option<&mut Cell>,
) -> Result<()> {
    for layer in items {
        if layer.default("when", env, 1.)? == 0. {
            continue;
        }
        let val = |k| layer.val(k, env);
        if let Some(group) = layer.get("group") {
            let Pt(x, y) = group
                .get("translate")
                .map_or(Ok(Pt(0., 0.)), |n| n.pair(env))?;
            let Pt(sx, sy) = group.get("scale").map_or(Ok(Pt(1., 1.)), |n| n.pair(env))?;
            let turns = group.default("rotate", env, 0.)? / 360.;
            let (c, s) = if turns != 0. {
                (g::cos_turn(turns), g::sin_turn(turns))
            } else {
                (1., 0.)
            };
            let parent = if group.get("shift").is_some() || group.get("offset").is_some() {
                let s = anchor.ok_or(Invalid)? + group.default("shift", env, 0.)?;
                geom::mul(
                    draw.matrix,
                    frame(p.sp, s, group.default("offset", env, 0.)?, false),
                )
            } else {
                matrix
            };
            let mut origin = geom::mul(parent, [1., 0., 0., 1., x, y]);
            if group.word("rot").ok() == Some("fixed") {
                let [a, b, c, d, _, _] = draw.matrix;
                origin = [a, b, c, d, origin[4], origin[5]];
            }
            let m = geom::mul(origin, [c * sx, s * sx, -s * sy, c * sy, 0., 0.]);
            let mut local;
            let env = if layer.get("let").is_some() {
                local = env.clone();
                bindings(layer, "let", &mut local)?;
                &local
            } else {
                env
            };
            let children = layer.key("layers")?.arr()?;
            if layer.flag("sort") {
                let mut order = children
                    .iter()
                    .map(|v| Ok((v.default("order", env, 0.)?, v)))
                    .collect::<Result<Vec<_>>>()?;
                order.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap_or(std::cmp::Ordering::Equal));
                layers(
                    draw,
                    &mut order.into_iter().map(|(_, v)| v),
                    env,
                    m,
                    p,
                    anchor,
                    cell.as_deref_mut(),
                )?;
            } else {
                layers(
                    draw,
                    &mut children.iter(),
                    env,
                    m,
                    p,
                    anchor,
                    cell.as_deref_mut(),
                )?;
            }
            continue;
        }
        let shape = layer.word("shape")?;
        if shape == "rail" {
            p.rail_stroke(draw, layer, env, anchor.ok_or(Invalid)?)?;
            continue;
        }
        let alpha = layer.default("alpha", env, 1.)?;
        let fill = match layer.get("fill") {
            Some(v) => paint(draw, v, env, p.sp, cell.as_deref(), matrix, alpha)?,
            None => None,
        };
        let stroke = layer
            .get("stroke")
            .filter(|n| !matches!(n, Node::Null))
            .map(|c| -> Result<Paint> { Ok(draw.solid(c.eval(env)?.colour()?, alpha)) })
            .transpose()?;
        let cap = match layer.get("cap") {
            Some(n) => u8::try_from(n.literal_int()?).map_err(|_| Invalid)?,
            None if matches!(shape, "line" | "polyline") => 1,
            None => 5,
        };
        let mut ink = Ink {
            fill,
            stroke,
            width: layer.default("w", env, 1.)?,
            cap,
        };
        let mut m = matrix;
        let segs = match shape {
            "circle" | "ellipse" => {
                let (rx, ry) = if shape == "circle" {
                    let r = val("r")?;
                    (r, r)
                } else {
                    (val("rx")?, val("ry")?)
                };
                ellipse(Pt(val("x")?, val("y")?), rx, ry, draw.zoom)?
            }
            "rect" => {
                let rect = g::rect(
                    val("x")?,
                    val("y")?,
                    val("w2")?,
                    val("h")?,
                    layer.default("r", env, 0.)?,
                    draw.zoom,
                )?;
                let mut segs = chain(rect.cubics());
                if !segs.is_empty() {
                    segs.push(Seg::Z);
                }
                segs
            }
            "line" => {
                ink.fill = None;
                poly(
                    vec![Pt(val("x1")?, val("y1")?), Pt(val("x2")?, val("y2")?)],
                    false,
                )
            }
            "polyline" => {
                ink.fill = None;
                poly(
                    layer
                        .key("pts")?
                        .arr()?
                        .iter()
                        .map(|v| v.pair(env))
                        .collect::<Result<_>>()?,
                    false,
                )
            }
            "spine_line" => {
                ink.fill = None;
                m = draw.matrix;
                let anchor = anchor.ok_or(Invalid)?;
                let mut pts = vec![];
                for pt in layer.key("pts")?.arr()? {
                    let [a, x, y] = pt.arr()? else {
                        return Err(Invalid);
                    };
                    let (Pt(px, py), Pt(tx, ty)) = p.sp.at(anchor + a.n(env)?);
                    let (x, y) = (x.n(env)?, y.n(env)?);
                    pts.push(Pt(px + x * tx - y * ty, py + x * ty + y * tx));
                }
                poly(pts, false)
            }
            "path" => path(layer, env)?,
            "cell" => {
                let c = cell.as_deref().ok_or(Invalid)?;
                let mut pts = rail(p.sp, c.d0, c.a, c.b, draw.zoom)?;
                pts.extend(rail(p.sp, c.d1, c.a, c.b, draw.zoom)?.into_iter().rev());
                poly(pts, true)
            }
            "cell_edge" => {
                let c = cell.as_deref().ok_or(Invalid)?;
                let inset = val("in")?;
                ink.fill = None;
                ink.cap = 4;
                poly(
                    rail(p.sp, c.d0 + val("d")?, c.a + inset, c.b - inset, draw.zoom)?,
                    false,
                )
            }
            "speckle" => {
                let c = cell.as_deref_mut().ok_or(Invalid)?;
                let n = layer.key("n")?.eval(env)?.int()?;
                limit(
                    "speckles per cell",
                    usize::try_from(n).unwrap_or(0),
                    g::MAX_UNITS,
                )?;
                let r = val("r")?;
                for _ in 0..n {
                    let s =
                        c.a + f64::from(c.rng.next().ok_or(Invalid)?) / 4294967296. * (c.b - c.a);
                    let d = c.d0
                        + f64::from(c.rng.next().ok_or(Invalid)?) / 4294967296. * (c.d1 - c.d0);
                    draw.path(ellipse(p.sp.point(s, d), r, r, draw.zoom)?, &ink, m)?;
                }
                continue;
            }
            _ => return Err(Invalid),
        };
        draw.path(segs, &ink, m)?;
    }
    Ok(())
}
