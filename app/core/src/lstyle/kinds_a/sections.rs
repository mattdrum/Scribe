use super::*;

fn arc_normals(a: Pt, b: Pt, r: f64, tol: f64, out: &mut Vec<Pt>) -> StyleResult<()> {
    let mid = unit(add(a, b));
    if r * (1. - dot(a, mid)) <= tol || [a, b, Pt(0., 0.)].contains(&mid) {
        if out.len() >= MAX_SAMPLES {
            return Err(StyleLimit(
                "Line style round join exceeds the sample budget.".into(),
            ));
        }
        if !crate::fuel::charge(1) {
            return Err(StyleLimit(crate::fuel::EXHAUSTED.into()));
        }
        out.push(b);
    } else {
        arc_normals(a, mid, r, tol, out)?;
        arc_normals(mid, b, r, tol, out)?;
    }
    Ok(())
}

fn cap_points(
    p: Pt,
    r: f64,
    normal: Pt,
    direction: f64,
    cap: u8,
    tol: f64,
) -> StyleResult<Vec<Pt>> {
    let a = mul(normal, direction);
    let b = mul(right(a), -1.);
    let c = mul(a, -1.);
    let mut ns = Vec::new();
    match cap {
        1 => {
            ns.push(a);
            arc_normals(a, b, r, tol, &mut ns)?;
            arc_normals(b, c, r, tol, &mut ns)?;
        }
        2 => ns.extend([add(a, b), add(c, b)]),
        _ => {}
    }
    Ok(ns.into_iter().map(|n| add(p, mul(n, r))).collect())
}

/// Taper polygons share their complete cross-section at each paint boundary.
pub fn stroke_sections(
    chain: &[Piece],
    widths: &[(f64, f64)],
    extra: f64,
    packed: u8,
    zoom: f64,
) -> StyleResult<Vec<Vec<Pt>>> {
    let mut points = Vec::new();
    let mut radii = Vec::new();
    let mut ends = Vec::new();
    for (piece, &(w0, w1)) in chain.iter().zip(widths) {
        let lengths: Vec<_> = piece
            .points
            .array_windows()
            .map(|&[p, q]| length(sub(q, p)))
            .collect();
        let len: f64 = lengths.iter().sum();
        let mut walked = 0.;
        for (&p, step) in piece.points.iter().zip(std::iter::once(0.).chain(lengths)) {
            walked += step;
            if points.last().is_none_or(|&q| length(sub(p, q)) > 1e-9) {
                points.push(p);
                let w = if len != 0. {
                    w0 + (w1 - w0) * (walked / len)
                } else {
                    w0
                };
                radii.push((w + extra) / 2.);
            }
        }
        ends.push(points.len().saturating_sub(1));
    }
    if points.len() < 2 {
        return Ok(vec![vec![]; chain.len()]);
    }
    let ring = chain.first().is_some_and(|p| p.ring);
    let (cap, join) = capjoin(packed);
    let tol = tolerance(zoom) / 2.;
    let normals: Vec<_> = points
        .array_windows()
        .map(|&[p, q]| right(unit(sub(q, p))))
        .collect();
    let first = *normals.first().unwrap();
    let last = *normals.last().unwrap();
    let edges = |sign| {
        points
            .iter()
            .zip(&radii)
            .zip(std::iter::once(if ring { last } else { first }).chain(normals.iter().copied()))
            .zip(
                normals
                    .iter()
                    .copied()
                    .chain([if ring { first } else { last }]),
            )
            .map(|(((&p, &r), a), b)| {
                let axis = unit(add(a, b));
                let cosine = dot(axis, b);
                let mut directions = Vec::new();
                if sign * cross(a, b) < 0. && (join != 0 || cosine < 1. / 3.) {
                    directions.push(a);
                    if join == 1 {
                        arc_normals(a, b, r, tol, &mut directions)?;
                    } else {
                        directions.push(b);
                    }
                } else {
                    directions.push(mul(axis, 1. / cosine.max(1. / 3.)));
                }
                Ok(directions
                    .into_iter()
                    .map(|n| add(p, mul(n, sign * r)))
                    .collect::<Vec<_>>())
            })
            .collect::<StyleResult<Vec<_>>>()
    };
    let (left, right) = (edges(-1.)?, edges(1.)?);
    let cap = if ring { 0 } else { cap };
    let side = |edges: &[Vec<Pt>], start: usize, end: usize| {
        edges
            .get(start)
            .and_then(|e| e.last())
            .into_iter()
            .copied()
            .chain(
                edges
                    .get(start.saturating_add(1)..=end)
                    .unwrap_or_default()
                    .iter()
                    .flatten()
                    .copied(),
            )
            .collect::<Vec<_>>()
    };
    let mut start = 0;
    let mut polygons = Vec::new();
    for (j, &end) in ends.iter().enumerate() {
        let mut polygon = side(&right, start, end);
        if j.saturating_add(1) == ends.len() {
            polygon.extend(cap_points(
                *points.last().unwrap(),
                *radii.last().unwrap(),
                last,
                1.,
                cap,
                tol,
            )?);
        }
        polygon.extend(side(&left, start, end).into_iter().rev());
        if j == 0 {
            polygon.extend(cap_points(
                *points.first().unwrap(),
                *radii.first().unwrap(),
                first,
                -1.,
                cap,
                tol,
            )?);
        }
        polygons.push(polygon);
        start = end;
    }
    Ok(polygons)
}
