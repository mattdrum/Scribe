use super::*;

#[derive(Clone, Copy)]
pub enum Offset<'a> {
    Constant(f64),
    Profile(&'a dyn Fn(f64) -> f64),
}
impl Offset<'_> {
    fn at(self, s: f64) -> f64 {
        match self {
            Self::Constant(d) => d,
            Self::Profile(f) => f(s),
        }
    }
}

/// Flattened offset plus centreline intervals where crosspieces are clipped.
#[derive(Debug)]
pub struct Rail {
    pub points: Vec<Pt>,
    pub clipped: Vec<(f64, f64)>,
    stations: Vec<f64>, // centreline distance at each joined vertex
}
impl Rail {
    // Split paint on the joined rail. A bevel belongs to the preceding interval.
    pub(crate) fn section(&self, a: f64, b: f64) -> Vec<Pt> {
        let Some(&first) = self.points.first() else {
            return Vec::new();
        };
        let cut = |s: f64| {
            let i = self.stations.partition_point(|&v| v <= s);
            if i == 0 {
                return (first, 1);
            }
            let prev = i.saturating_sub(1);
            let p = *self.points.get(prev).expect("station vertex");
            let lo = *self.stations.get(prev).expect("preceding station");
            if i == self.points.len() || lo == s {
                return (p, i);
            }
            let q = *self.points.get(i).expect("next vertex");
            let hi = *self.stations.get(i).expect("next station");
            (lerp(p, q, (s - lo) / (hi - lo)), i)
        };
        let (start, i) = cut(a);
        let (end, j) = cut(b);
        let mut points = vec![start];
        points.extend_from_slice(self.points.get(i..j).expect("ordered paint cuts"));
        if points.last() != Some(&end) {
            points.push(end);
        }
        points
    }

    pub fn allows_rung(&self, s: f64) -> bool {
        !self.points.is_empty() && !self.clipped.iter().any(|&(a, b)| a <= s && s <= b)
    }
}

struct Edge {
    a: Pt,
    b: Pt,
    direction: Pt,
    s0: f64,
    s1: f64,
    offset: f64,
}

fn sample(
    edges: &mut Vec<Edge>,
    c: Cubic,
    s0: f64,
    s1: f64,
    width: Offset<'_>,
    tol: f64,
    depth: u32,
) -> StyleResult<()> {
    let (d0, d1) = (width.at(s0), width.at(s1));
    let chord = sub(c[3], c[0]);
    let axis = unit(chord);
    // Bound both the backbone's sagitta and the swing of its normal.
    let cos_min = c
        .array_windows()
        .filter(|[p, q]| p != q)
        .map(|&[p, q]| dot(unit(sub(q, p)), axis))
        .reduce(f64::min)
        .unwrap_or(1.0);
    let mut err = flatness(c) + d0.abs().max(d1.abs()) * (1.0 - cos_min);
    if let Offset::Profile(f) = width {
        err += (f((s0 + s1) * 0.5) - (d0 + d1) * 0.5).abs();
    }
    if err > tol {
        if depth == 48 {
            return Err(StyleLimit(
                "Line style rail exhausted coordinate precision.".into(),
            ));
        }
        let (a, b) = split(c, 0.5);
        let mid = s1.min(s0 + spine::integral(a, 0.0, 1.0));
        let next = depth.saturating_add(1);
        sample(edges, a, s0, mid, width, tol, next)?;
        sample(edges, b, mid, s1, width, tol, next)?;
    } else if length(chord) != 0.0 {
        let normal = right(axis);
        let (a, b) = (add(c[0], mul(normal, d0)), add(c[3], mul(normal, d1)));
        limit("rail samples", edges.len().saturating_add(1), MAX_RAIL)?;
        edges.push(Edge {
            a,
            b,
            direction: unit(sub(b, a)),
            s0,
            s1,
            offset: d1,
        });
    }
    Ok(())
}

fn offset_edges(
    spine: &Spine,
    width: Offset<'_>,
    zoom: f64,
    breaks: &[f64],
) -> StyleResult<Vec<Edge>> {
    let tol = tolerance(zoom) * 0.25;
    let mut knots: Vec<_> = breaks
        .iter()
        .copied()
        .filter(|&s| 0.0 < s && s < spine.length())
        .collect();
    knots.sort_by(f64::total_cmp);
    knots.dedup();
    let mut edges = Vec::new();
    let mut s0 = 0.0;
    for (mut c, &end) in spine.cubics().iter().copied().zip(spine.ends()) {
        let mut last_t = 0.0;
        let first = knots.partition_point(|s| *s <= s0);
        for &s in knots.iter().skip(first).take_while(|&&s| s < end) {
            let (_, t) = spine.locate(s);
            let (a, b) = split(c, (t - last_t) / (1.0 - last_t));
            sample(&mut edges, a, s0, s, width, tol, 0)?;
            c = b;
            last_t = t;
            s0 = s;
        }
        sample(&mut edges, c, s0, end, width, tol, 0)?;
        s0 = end;
    }
    if !spine.closed() {
        if let Some(e) = edges.first_mut() {
            e.a = spine.point(0.0, width.at(0.0));
            e.direction = unit(sub(e.b, e.a));
        }
        if let Some(e) = edges.last_mut() {
            e.b = spine.point(spine.length(), width.at(spine.length()));
            e.direction = unit(sub(e.b, e.a));
        }
    }
    Ok(edges)
}

/// Intersect displaced edges. Bevel outer miters longer than 3d and remove
/// edges consumed by inner joins, rejoining the surviving neighbours.
pub fn offset_curve(
    spine: &Spine,
    distance: Offset<'_>,
    zoom: f64,
    breaks: &[f64],
) -> StyleResult<Rail> {
    let mut edges = offset_edges(spine, distance, zoom, breaks)?;
    let mut clipped = Vec::new();
    while !edges.is_empty() {
        let mut starts: Vec<_> = edges.iter().map(|e| e.a).collect();
        let mut ends: Vec<_> = edges.iter().map(|e| e.b).collect();
        let mut zones = Vec::new();
        let previous = edges
            .iter()
            .enumerate()
            .cycle()
            .skip(edges.len().saturating_sub(1));
        for ((i, p), (j, q)) in previous
            .zip(edges.iter().enumerate())
            .skip(usize::from(!spine.closed()))
        {
            let delta = sub(q.a, p.b);
            let turn = cross(p.direction, q.direction);
            if turn.abs() < 1e-14 {
                continue;
            }
            let u = cross(delta, q.direction) / turn;
            let v = cross(delta, p.direction) / turn;
            let meet = add(p.b, mul(p.direction, u));
            let inner = u < 0.0 && v > 0.0;
            if inner || u * u <= 8.0 * p.offset * p.offset {
                *starts.get_mut(j).expect("start of edge j") = meet;
                *ends.get_mut(i).expect("end of edge i") = meet;
            }
            let adjacent = p.s1 == q.s0 || (p.s1 == spine.length() && q.s0 == 0.0);
            if inner && (spine.corners().contains(&q.s0) || !adjacent) {
                zones.extend([(p.s0.max(p.s1 + u), p.s1), (q.s0, q.s1.min(q.s0 + v))]);
            }
        }
        let consumed = starts
            .iter()
            .zip(&ends)
            .zip(&edges)
            .position(|((&a, &b), e)| dot(sub(b, a), e.direction) <= 0.0);
        if let Some(i) = consumed {
            let e = edges.get(i).expect("consumed edge");
            clipped.push((e.s0, e.s1));
            // Preserve the trim where an open endpoint loses its supporting arm.
            if !spine.closed() && edges.len() > 1 {
                if i == 0 {
                    let neighbor = edges.get_mut(1).expect("surviving arm");
                    let start = *starts.get(1).expect("start of surviving arm");
                    let cut = dot(sub(start, neighbor.a), neighbor.direction);
                    let new_s = neighbor.s1.min(neighbor.s0 + cut);
                    clipped.push((neighbor.s0, new_s));
                    neighbor.a = start;
                    neighbor.s0 = new_s;
                } else if i == edges.len().saturating_sub(1) {
                    let prev = i.saturating_sub(1);
                    let neighbor = edges.get_mut(prev).expect("surviving arm");
                    let end = *ends.get(prev).expect("end of surviving arm");
                    let cut = dot(sub(neighbor.b, end), neighbor.direction);
                    let new_s = neighbor.s0.max(neighbor.s1 - cut);
                    clipped.push((new_s, neighbor.s1));
                    neighbor.b = end;
                    neighbor.s1 = new_s;
                }
            }
            edges.remove(i);
            if spine.closed() && edges.len() < 3 {
                return Ok(Rail {
                    points: Vec::new(),
                    stations: Vec::new(),
                    clipped: vec![(0.0, spine.length())],
                });
            }
            continue;
        }
        let mut points = Vec::new();
        let mut stations = Vec::new();
        for ((a, b), edge) in starts.into_iter().zip(ends).zip(edges) {
            if points.last() != Some(&a) {
                points.push(a);
                stations.push(edge.s0);
            }
            points.push(b);
            stations.push(edge.s1);
        }
        if spine.closed() && points.first() != points.last() {
            points.push(*points.first().expect("nonempty rail"));
            stations.push(spine.length());
        }
        limit("rail samples", points.len(), MAX_RAIL)?;
        clipped.extend(zones);
        return Ok(Rail {
            points,
            clipped,
            stations,
        });
    }
    Ok(Rail {
        points: Vec::new(),
        stations: Vec::new(),
        clipped,
    })
}

pub fn ribbon(
    spine: &Spine,
    first: Offset<'_>,
    second: Offset<'_>,
    zoom: f64,
    breaks: &[f64],
) -> StyleResult<Vec<Vec<Pt>>> {
    let mut a = offset_curve(spine, first, zoom, breaks)?.points;
    let mut b = offset_curve(spine, second, zoom, breaks)?.points;
    b.reverse();
    if spine.closed() {
        Ok([a, b].into_iter().filter(|ring| !ring.is_empty()).collect())
    } else if let Some(&start) = a.first().filter(|_| !b.is_empty()) {
        a.extend(b);
        a.push(start);
        Ok(vec![a])
    } else {
        Ok(Vec::new())
    }
}
