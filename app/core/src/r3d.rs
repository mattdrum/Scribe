//! Simple 3D (lathe, extrude, Lambert). Matches `scribe/r3d.py`.
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::{fuel::{charge, Scope}, geom::Pt};

const TAU: f64 = std::f64::consts::TAU;
// Weighted fuel: a visit costs one unit, while staged Vec nodes and vertices
// cost more than arithmetic alone so peak retained geometry stays bounded.
const PRIM_COST: usize = 24;
const VERT_COST: usize = 8;

fn geometry_cost(prims: usize, verts: usize) -> usize {
    prims.saturating_mul(PRIM_COST).saturating_add(verts.saturating_mul(VERT_COST))
}

type V3 = (f64, f64, f64);
type M3 = [[f64; 3]; 3];

#[derive(Clone, Copy)]
pub(crate) struct AnnotationView {
    matrix: M3,
    origin: Pt,
    scale: f64,
    distance: f64,
}

impl AnnotationView {
    pub(crate) fn project(&self, point: V3) -> (f64, f64) {
        let q = mv(self.matrix, point);
        let k = if self.distance == 0.0 { 1.0 } else { self.distance / (self.distance + q.2).max(1e-3) };
        (self.origin.0 + self.scale * q.0 * k, self.origin.1 - self.scale * q.1 * k)
    }
}

fn mm(a: M3, b: M3) -> M3 {
    let [b0, b1, b2] = b;
    a.map(|[x, y, z]| {
        let row = |u, v, w| x * u + y * v + z * w;
        let [u0, u1, u2] = b0;
        let [v0, v1, v2] = b1;
        let [w0, w1, w2] = b2;
        [row(u0, v0, w0), row(u1, v1, w1), row(u2, v2, w2)]
    })
}
fn mv(a: M3, v: V3) -> V3 {
    let [x, y, z] = a.map(|[a, b, c]| a * v.0 + b * v.1 + c * v.2);
    (x, y, z)
}

// One ordered edge per input vertex, including the closing edge. The first
// iterator makes this finite; an empty ring produces no edges.
fn cyclic_edges<T>(points: &[T]) -> impl Iterator<Item = (&T, &T)> {
    points.iter().zip(points.iter().cycle().skip(1))
}

fn rotm(rx: f64, ry: f64, rz: f64) -> M3 {
    let (ax, ay, az) = (rx / 1024.0 * TAU, ry / 1024.0 * TAU, rz / 1024.0 * TAU);
    let (cx, sx, cy, sy, cz, sz) = (ax.cos(), ax.sin(), ay.cos(), ay.sin(), az.cos(), az.sin());
    let rxm = [[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]];
    let rym = [[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]];
    let rzm = [[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]];
    mm(rzm, mm(rym, rxm))
}

struct Xf {
    r: M3,
    s: f64,
    t: V3,
}
impl Xf {
    fn id() -> Self {
        Self { r: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]], s: 1.0, t: (0.0, 0.0, 0.0) }
    }
    fn apply(&self, p: V3) -> V3 {
        let q = mv(self.r, p);
        (q.0 * self.s + self.t.0, q.1 * self.s + self.t.1, q.2 * self.s + self.t.2)
    }
    fn then(&self, outer: &Xf) -> Xf {
        Xf { r: mm(outer.r, self.r), s: self.s * outer.s, t: outer.apply(self.t) }
    }
}

enum Prim {
    Face(Vec<V3>, u64),
    Line(Vec<V3>, u64, f64),
}

pub struct Scene {
    meshes: std::collections::HashMap<u64, Vec<Prim>>,
    /// child, rot, pos, scale, paint, anim obj
    groups: std::collections::HashMap<u64, Vec<(u64, V3, V3, f64, u64, u64)>>,
    pub camera: (f64, f64, f64),
    pub light: (f64, f64, f64),
}

impl Scene {
    pub fn new() -> Self {
        Self {
            meshes: std::collections::HashMap::new(),
            groups: std::collections::HashMap::new(),
            camera: (0.0, 0.0, 0.0),
            light: (-128.0, 96.0, 80.0),
        }
    }

    pub fn lathe(&mut self, id: u64, prof: &[(f64, f64)], seg: usize, flags: u64, paint: u64) {
        self.lathe_from(id, prof, seg, flags, paint, |p| *p);
    }

    pub(crate) fn lathe_from<P>(&mut self, id: u64, prof: &[P], seg: usize, flags: u64,
        paint: u64, xy: impl Fn(&P) -> (f64, f64),
    ) -> bool {
        let seg = seg.clamp(3, 720);
        // Prepay generated ring vertices, each candidate quad's four vertices,
        // and possible cap copies before allocating a mesh.
        let quads = prof.len().saturating_sub(1).saturating_mul(seg);
        let caps = match flags & 3 { 0 => 0, 3 => 2, _ => 1 };
        let vertices = prof.len().saturating_mul(seg)
            .saturating_add(quads.saturating_mul(4))
            .saturating_add(seg.saturating_mul(caps));
        if !charge(geometry_cost(prof.len().saturating_add(quads).saturating_add(caps), vertices)) {
            return false;
        }
        let ring = |r: f64, y: f64| -> Vec<V3> {
            (0..seg).map(|k| (r * (TAU * k as f64 / seg as f64).cos(), y, r * (TAU * k as f64 / seg as f64).sin())).collect()
        };
        let rings: Vec<Vec<V3>> = prof.iter().map(&xy).map(|(r, y)| ring(r, y)).collect();
        let mut prims = Vec::new();
        for (a, b) in rings.iter().zip(rings.iter().skip(1)) {
            for ((&a0, &a1), (&b0, &b1)) in cyclic_edges(a).zip(cyclic_edges(b)) {
                let quad = [a0, a1, b1, b0];
                let mut uniq: Vec<V3> = Vec::new();
                for q in quad {
                    if uniq.last().is_none_or(|p| {
                        (q.0 - p.0).abs() > 1e-9
                            || (q.1 - p.1).abs() > 1e-9
                            || (q.2 - p.2).abs() > 1e-9
                    }) {
                        uniq.push(q);
                    }
                }
                if uniq.len() > 1 && uniq.first().zip(uniq.last()).is_some_and(|(a, b)| {
                    (a.0 - b.0).abs() < 1e-9 && (a.1 - b.1).abs() < 1e-9 && (a.2 - b.2).abs() < 1e-9
                }) {
                    uniq.pop();
                }
                if uniq.len() >= 3 {
                    prims.push(Prim::Face(uniq, paint));
                }
            }
        }
        if let Some((_, ring)) = prof.first().zip(rings.first()).filter(|(p, _)| flags & 1 != 0 && xy(p).0 > 0.0) {
            prims.push(Prim::Face(ring.clone(), paint));
        }
        if let Some((_, ring)) = prof.last().zip(rings.last()).filter(|(p, _)| flags & 2 != 0 && xy(p).0 > 0.0) {
            prims.push(Prim::Face(ring.clone(), paint));
        }
        self.meshes.insert(id, prims);
        true
    }

    pub fn extrude(&mut self, id: u64, poly: &[(f64, f64)], depth: f64, paint: u64) {
        self.extrude_from(id, poly, depth, paint, |p| *p);
    }

    pub(crate) fn extrude_from<P>(&mut self, id: u64, poly: &[P], depth: f64, paint: u64,
        xy: impl Fn(&P) -> (f64, f64),
    ) -> bool {
        // Two source faces and one four-vertex side face per profile point.
        if !charge(geometry_cost(poly.len().saturating_add(2), poly.len().saturating_mul(8))) {
            return false;
        }
        let (z0, z1) = (-depth / 2.0, depth / 2.0);
        let front: Vec<V3> = poly.iter().map(&xy).map(|(x, y)| (x, y, z1)).collect();
        let back: Vec<V3> = poly.iter().map(xy).map(|(x, y)| (x, y, z0)).collect();
        // Reserve the face positions; move the source buffers into them once
        // the side faces no longer borrow them.
        let mut prims = vec![Prim::Face(Vec::new(), paint), Prim::Face(Vec::new(), paint)];
        for ((&a0, &a1), (&b0, &b1)) in cyclic_edges(&front).zip(cyclic_edges(&back)) {
            prims.push(Prim::Face(vec![a0, a1, b1, b0], paint));
        }
        let [a, b, ..] = prims.as_mut_slice() else { return false };
        *a = Prim::Face(front, paint);
        *b = Prim::Face(back, paint);
        self.meshes.insert(id, prims);
        true
    }

    pub fn mesh(&mut self, id: u64, paint: u64, verts: &[V3], faces: &[Vec<usize>]) {
        let _ = self.mesh_from(id, paint, verts, faces, |v| Some(*v), |f| Some(f.as_slice()), |i| Some(*i));
    }

    pub(crate) fn mesh_from<V, F, I>(&mut self, id: u64, paint: u64, verts: &[V], faces: &[F],
        vertex: impl Fn(&V) -> Option<V3>, indices: impl Fn(&F) -> Option<&[I]>,
        index: impl Fn(&I) -> Option<usize>) -> Result<(), String> {
        if !charge(geometry_cost(faces.len(), verts.len())) { return Err(crate::fuel::EXHAUSTED.into()); }
        let mut prims = Vec::new();
        for face in faces {
            let face = indices(face).ok_or("invalid mesh face")?;
            if !charge(geometry_cost(0, face.len())) { return Err(crate::fuel::EXHAUSTED.into()); }
            if face.len() < 3 { return Err("mesh face needs three vertices".into()); }
            let points = face.iter().map(|i| index(i).and_then(|i| verts.get(i)).and_then(&vertex))
                .collect::<Option<Vec<_>>>().ok_or("invalid mesh vertex reference")?;
            prims.push(Prim::Face(points, paint));
        }
        self.meshes.insert(id, prims);
        Ok(())
    }

    pub fn wire(&mut self, id: u64, paint: u64, width: f64, lines: &[Vec<V3>]) {
        self.wire_from(id, paint, width, lines, Vec::as_slice, |vertex| *vertex);
    }

    /// The line-count charge covers the borrowed metadata pass. Debit all
    /// vertices before reading coordinates or allocating any line geometry.
    /// Conversion writes directly into the final mesh, so there is no second
    /// staging copy or second geometry debit when the caller supplies wire data.
    pub(crate) fn wire_from<L, P>(
        &mut self, id: u64, paint: u64, width: f64, lines: &[L],
        vertices: impl Fn(&L) -> &[P], mut convert: impl FnMut(&P) -> V3,
    ) -> bool {
        if !charge(geometry_cost(lines.len(), 0)) {
            return false;
        }
        let count = lines.iter().fold(0usize, |n, line| n.saturating_add(vertices(line).len()));
        if count != 0 && !charge(geometry_cost(0, count)) {
            return false;
        }
        let prims = lines.iter().map(|line| {
            Prim::Line(vertices(line).iter().map(&mut convert).collect(), paint, width)
        }).collect();
        self.meshes.insert(id, prims);
        true
    }

    pub fn place(&mut self, gid: u64, child: u64, rot: V3, pos: V3, scale: f64, paint: u64, anim: u64) -> bool {
        if !charge(PRIM_COST) {
            return false;
        }
        self.groups.entry(gid).or_default().push((child, rot, pos, scale, paint, anim));
        true
    }

    // One received repeat is one atomic placement batch. Reserve every
    // placement before publishing any of them.
    pub(crate) fn place_repeat(&mut self, gid: u64, child: u64, count: u64,
        step_rot: V3, step_pos: V3, paint: u64,
    ) -> bool {
        let Ok(count_usize) = usize::try_from(count) else { return false; };
        if !charge(count_usize.saturating_mul(PRIM_COST)) { return false; }
        if count != 0 {
            self.groups.entry(gid).or_default().extend((0..count).map(|index| {
                let i = index as f64;
                (child,
                 (step_rot.0 * i, step_rot.1 * i, step_rot.2 * i),
                 (step_pos.0 * i, step_pos.1 * i, step_pos.2 * i), 1.0, paint, 0)
            }));
        }
        true
    }

    /// Model point to screen, using the same camera as `project`. `root` is the draw's rotation.
    pub(crate) fn annotation_view(&self, root: V3, origin: Pt, scale: f64) -> AnnotationView {
        let (yaw, pitch, distance) = self.camera;
        let matrix = mm(mm(rotm(pitch, 0.0, 0.0), rotm(0.0, -yaw, 0.0)), rotm(root.0, root.1, root.2));
        AnnotationView { matrix, origin, scale, distance }
    }

    pub fn project_point(&self, root: V3, p: V3, cx: f64, cy: f64, scale: f64) -> (f64, f64) {
        self.annotation_view(root, Pt(cx, cy), scale).project(p)
    }

    pub fn project<F: Fn(u64) -> V3>(
        &self,
        gid: u64,
        root_rot: V3,
        anim: F,
        cx: f64,
        cy: f64,
        scale: f64,
    ) -> Vec<(bool, Vec<Pt>, u64, f64, f64)> {
        let _scope = Scope::enter(); // Reuse the receive scope, or bound direct library callers.
        let root = Xf { r: rotm(root_rot.0, root_rot.1, root_rot.2), s: 1.0, t: (0.0, 0.0, 0.0) };
        let mut prims = Vec::new();
        if !self.flatten(gid, &root, 0, &anim, 0, &mut prims) {
            return Vec::new();
        }
        let (yaw, pitch, dist) = self.camera;
        let v = mm(rotm(pitch, 0.0, 0.0), rotm(0.0, -yaw, 0.0));
        let (ly, lp, amb) = self.light;
        let l = mv(mm(rotm(lp, 0.0, 0.0), rotm(0.0, ly, 0.0)), (0.0, 0.0, -1.0));
        let amb = amb / 255.0;
        let mut out = Vec::new();
        for p in prims {
            // Camera transform, screen points, z sum, and optional face normal.
            if !charge(geometry_cost(1, p.1.len().saturating_mul(2))) {
                return Vec::new();
            }
            let vp: Vec<V3> = p.1.iter().map(|q| mv(v, *q)).collect();
            let scr: Vec<Pt> = if dist != 0.0 {
                vp.iter()
                    .map(|q| {
                        let d = (dist + q.2).max(1e-3);
                        Pt(cx + scale * q.0 * dist / d, cy - scale * q.1 * dist / d)
                    })
                    .collect()
            } else {
                vp.iter().map(|q| Pt(cx + scale * q.0, cy - scale * q.1)).collect()
            };
            let z = vp.iter().map(|q| q.2).sum::<f64>() / vp.len() as f64;
            match p.0 {
                true => {
                    let mut n = normal(&vp);
                    if n.2 > 0.0 {
                        n = (-n.0, -n.1, -n.2);
                    }
                    let lam = (n.0 * l.0 + n.1 * l.1 + n.2 * l.2).max(0.0);
                    out.push((true, scr, p.2, amb + (1.0 - amb) * lam, z));
                }
                false => out.push((false, scr, p.2, p.3, z)),
            }
        }
        // Account for the sort and its temporary allocation, not just writes
        // to the output. The logarithm comes from the bit length.
        let levels = usize::try_from(usize::BITS.saturating_sub(out.len().leading_zeros()))
            .expect("pointer bit width fits usize");
        if !charge(out.len().saturating_mul(levels)) {
            return Vec::new();
        }
        let key = |x: f64| if x.is_nan() { f64::NEG_INFINITY } else { x };
        out.sort_by(|a, b| key(b.4).partial_cmp(&key(a.4)).unwrap_or(std::cmp::Ordering::Equal));
        out
    }

    fn flatten<F: Fn(u64) -> V3>(
        &self,
        gid: u64,
        xf: &Xf,
        paint_ovr: u64,
        anim: &F,
        depth: usize,
        out: &mut Vec<(bool, Vec<V3>, u64, f64)>,
    ) -> bool {
        // Every visit costs work, even for missing IDs, empty groups and
        // branches beyond the depth ceiling. A primitive count alone cannot
        // meter those branches.
        if !charge(1) {
            return false;
        }
        if depth > 16 {
            return true;
        }
        if let Some(mesh) = self.meshes.get(&gid) {
            for p in mesh {
                let (face, vs, paint, width) = match p {
                    Prim::Face(vs, paint) => (true, vs, *paint, 0.0),
                    Prim::Line(vs, paint, width) => (false, vs, *paint, *width),
                };
                if !charge(geometry_cost(1, vs.len())) {
                    return false;
                }
                out.push((face, vs.iter().map(|v| xf.apply(*v)).collect(),
                    if paint_ovr != 0 { paint_ovr } else { paint }, width));
            }
        }
        if let Some(ch) = self.groups.get(&gid) {
            for (child, rot, pos, sc, paint, aobj) in ch {
                if !charge(1) {
                    return false;
                }
                let mut r = *rot;
                if *aobj != 0 {
                    let ex = anim(*aobj);
                    r = (r.0 + ex.0, r.1 + ex.1, r.2 + ex.2);
                }
                let local = Xf { r: rotm(r.0, r.1, r.2), s: *sc, t: *pos };
                if !self.flatten(*child, &local.then(xf),
                    if *paint != 0 { *paint } else { paint_ovr }, anim, depth.saturating_add(1), out) {
                    return false;
                }
            }
        }
        true
    }
}

fn normal(pts: &[V3]) -> V3 {
    let mut n = (0.0, 0.0, 0.0);
    for (&(x0, y0, z0), &(x1, y1, z1)) in cyclic_edges(pts) {
        n.0 += (y0 - y1) * (z0 + z1);
        n.1 += (z0 - z1) * (x0 + x1);
        n.2 += (x0 - x1) * (y0 + y1);
    }
    let l = (n.0 * n.0 + n.1 * n.1 + n.2 * n.2).sqrt().max(1.0);
    (n.0 / l, n.1 / l, n.2 / l)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fuel::{remaining, LIMIT};

    #[test]
    fn closed_edges_keep_winding_and_close_the_ring() {
        let empty: [i32; 0] = [];
        assert_eq!(cyclic_edges(&empty).count(), 0);
        let edges: Vec<_> = cyclic_edges(&[1, 2, 3]).map(|(&a, &b)| (a, b)).collect();
        assert_eq!(edges, [(1, 2), (2, 3), (3, 1)]);
        let mut scene = Scene::new();
        let rot = (0.0, 0.0, 0.0);
        scene.extrude(1, &[(0.0, 0.0), (8.0, 0.0), (0.0, 8.0)], 2.0, 7);
        assert_eq!(scene.project(1, rot, |_| rot, 0.0, 0.0, 1.0).len(), 5);
        scene.lathe(2, &[(1.0, 0.0), (1.0, 8.0)], 4, 3, 7);
        assert_eq!(scene.project(2, rot, |_| rot, 0.0, 0.0, 1.0).len(), 6);
    }

    #[test]
    fn profile_construction_denies_unfunded_work_before_conversion() {
        let _scope = Scope::enter();
        let mut scene = Scene::new();
        let profile = [(1.0, 0.0), (1.0, 8.0)];
        let visits = std::cell::Cell::new(0usize);
        let convert = |p: &(f64, f64)| {
            visits.set(visits.get().saturating_add(1));
            *p
        };
        assert!(charge(LIMIT.saturating_sub(1)));
        assert!(!scene.lathe_from(1, &profile, 4, 3, 7, convert));
        assert!(!scene.extrude_from(2, &profile, 2.0, 7, convert));
        assert_eq!(visits.get(), 0);
        assert!(scene.meshes.is_empty());
    }

    #[test]
    fn wire_debits_all_vertices_before_conversion_and_only_once() {
        let mut scene = Scene::new();
        let lines = [vec![(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)], vec![(2.0, 0.0, 0.0)]];
        let cost = geometry_cost(lines.len(), 3);
        {
            let _scope = Scope::enter();
            assert!(charge(LIMIT.saturating_sub(cost.saturating_sub(1))));
            let mut visits = 0usize;
            assert!(!scene.wire_from(1, 7, 1.0, &lines, Vec::as_slice, |p| {
                visits = visits.saturating_add(1);
                *p
            }));
            assert_eq!(visits, 0);
            assert!(!scene.meshes.contains_key(&1));
        }
        {
            let _scope = Scope::enter();
            assert!(charge(LIMIT.saturating_sub(cost)));
            let mut visits = 0usize;
            assert!(scene.wire_from(1, 7, 1.0, &lines, Vec::as_slice, |p| {
                visits = visits.saturating_add(1);
                *p
            }));
            assert_eq!(visits, 3);
            assert_eq!(remaining(), 0);
            assert_eq!(scene.meshes.get(&1).map(Vec::len), Some(2));
        }
    }

    #[test]
    fn typed_triangle_and_empty_visit_consume_request_fuel() {
        let mut scene = Scene::new();
        let zero = (0.0, 0.0, 0.0);
        scene.mesh(1, 7, &[zero, (8.0, 0.0, 0.0), (0.0, 8.0, 0.0)], &[vec![0, 1, 2]]);
        assert!(scene.place(2, 1, zero, zero, 1.0, 0, 0));
        {
            let _scope = Scope::enter();
            assert!(scene.project(3, zero, |_| zero, 0.0, 0.0, 1.0).is_empty());
            assert_eq!(remaining(), LIMIT.saturating_sub(1));
            let points = scene.project(2, zero, |_| zero, 0.0, 0.0, 1.0);
            let [(_, vertices, paint, _, _)] = points.as_slice() else {
                panic!("one projected face expected");
            };
            assert_eq!(vertices.len(), 3);
            assert_eq!(*paint, 7);
        }
        {
            let _scope = Scope::enter();
            assert!(charge(LIMIT.saturating_sub(1)));
            assert!(scene.project(2, zero, |_| zero, 0.0, 0.0, 1.0).is_empty());
            assert!(!scene.place(2, 1, zero, zero, 1.0, 0, 0));
        }
    }
}
