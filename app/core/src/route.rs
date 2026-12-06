//! Orthogonal autorouter. Same costs and pin rules as `scribe/schematic/router.py`:
//! 1 per step, +3 per bend, +12 to cross another net, +0.4 beside a body or another net.
//! Nets route in half-perimeter order. Power and ground symbols each collect their nearest pins.

#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use std::collections::{BinaryHeap, HashMap, HashSet};

type Work<T> = Result<T, &'static str>;

fn spend(n: usize) -> Work<()> {
    if crate::fuel::charge(n) { Ok(()) } else { Err(crate::fuel::EXHAUSTED) }
}

// Charge collection/sorting and the worst-case sift height of heap moves.
fn log_work(n: usize) -> usize {
    usize::try_from(usize::BITS.saturating_sub(n.leading_zeros())).unwrap_or(usize::MAX).saturating_add(1)
}

type Point = (i64, i64);
type PinRef = (usize, usize);
const INVALID_GRID: &str = "invalid schematic routing grid";

fn pin(parts: &[GPart], (i, j): PinRef) -> Work<&GPin> {
    parts.get(i).and_then(|p| p.pins.get(j)).ok_or(INVALID_GRID)
}

// routable() bounds each coordinate before routing; saturation is defensive
// even if an internal caller later relaxes the input bounds.
fn manhattan(a: Point, b: Point) -> i64 {
    i64::try_from(a.0.abs_diff(b.0).saturating_add(a.1.abs_diff(b.1))).unwrap_or(i64::MAX)
}

fn advance((x, y): Point, (dx, dy): Point) -> Work<Point> {
    Ok((x.checked_add(dx).ok_or(INVALID_GRID)?, y.checked_add(dy).ok_or(INVALID_GRID)?))
}

fn stride((ax, ay): Point, (bx, by): Point) -> Work<Point> {
    if ax != bx && ay != by { return Err(INVALID_GRID); }
    let sign = |from: i64, to: i64| match to.cmp(&from) {
        std::cmp::Ordering::Less => -1,
        std::cmp::Ordering::Equal => 0,
        std::cmp::Ordering::Greater => 1,
    };
    Ok((sign(ax, bx), sign(ay, by)))
}

// Directions are the four cardinal indices checked by routable() or
// produced by DIRS enumeration. Opposites differ in bit one.
fn opposite(dir: usize) -> usize { dir ^ 2 }

const DIRS: [(i64, i64); 4] = [(1, 0), (0, 1), (-1, 0), (0, -1)];

pub struct GPin {
    pub at: (i64, i64),
    pub dir: usize,
}

pub struct GPart {
    pub klass: String,
    pub pins: Vec<GPin>,
    /// Symbol bbox in grid units, already rotated: (x0, y0, x1, y1) not sorted.
    pub bbox: (f64, f64, f64, f64),
}

#[derive(Clone, Copy, PartialEq, Eq, Hash)]
struct St(i64, i64, usize, bool);

/// Largest routing area (grid cells) and per-search work the router accepts. A mutated or
/// hostile stream can place parts millions of units apart; routing that would hang the
/// viewer, so such a schematic is drawn without autorouted wires instead.
const MAX_SPAN: f64 = 600.0;
const MAX_AREA: f64 = 120_000.0;
/// Search steps for the whole schematic, shared by every net.
const MAX_POPS: u64 = 4_000_000;

fn routable(parts: &[GPart]) -> Work<bool> {
    let (mut x0, mut y0, mut x1, mut y1) = (f64::MAX, f64::MAX, f64::MIN, f64::MIN);
    // A renderer-only bound: leave headroom for exact grid steps and
    // offsets in both the float and integer representations.
    const MAX_ABS_GRID: f64 = 4_503_599_627_370_496.0; // 2^52
    for p in parts {
        spend(3)?;
        let (a0, b0, a1, b1) = p.bbox;
        for (x, y) in [(a0, b0), (a1, b1)] {
            if !x.is_finite() || !y.is_finite() || x.abs() > MAX_ABS_GRID || y.abs() > MAX_ABS_GRID {
                return Ok(false);
            }
            x0 = x0.min(x);
            x1 = x1.max(x);
            y0 = y0.min(y);
            y1 = y1.max(y);
        }
        for pin in &p.pins {
            spend(1)?;
            let (x, y) = (pin.at.0 as f64, pin.at.1 as f64);
            if x.abs() > MAX_ABS_GRID || y.abs() > MAX_ABS_GRID || pin.dir >= DIRS.len() { return Ok(false); }
            x0 = x0.min(x);
            x1 = x1.max(x);
            y0 = y0.min(y);
            y1 = y1.max(y);
        }
    }
    if parts.is_empty() {
        return Ok(true);
    }
    let (w, h) = (x1 - x0 + 8.0, y1 - y0 + 8.0);
    Ok(w <= MAX_SPAN && h <= MAX_SPAN && w * h <= MAX_AREA)
}

pub fn route(parts: &[GPart], nets: &[Vec<(usize, usize)>]) -> Vec<Vec<(i64, i64)>> {
    let _scope = crate::fuel::Scope::enter();
    route_metered(parts, nets).unwrap_or_default()
}

pub(crate) fn route_metered(parts: &[GPart], nets: &[Vec<(usize, usize)>]) -> Work<Vec<Vec<(i64, i64)>>> {
    if !routable(parts)? {
        return Ok(vec![]);
    }
    let mut g = Grid::new(parts)?;
    let mut budget = MAX_POPS;
    let mut order = Vec::new();
    // Cache the half-perimeter once; sorting must not re-scan the entire net in each comparison.
    spend(nets.len().saturating_mul(log_work(nets.len())).saturating_mul(4))?;
    for (k, pins) in nets.iter().enumerate() {
        let mut bounds: Option<(i64, i64, i64, i64)> = None;
        spend(pins.len())?;
        for &(i,j) in pins {
            let pin = pin(parts, (i, j))?;
            let (x,y) = pin.at;
            bounds = Some(match bounds {
                Some((x0,y0,x1,y1)) => (x0.min(x), y0.min(y), x1.max(x), y1.max(y)),
                None => (x,y,x,y),
            });
        }
        let hp = bounds.map(|(x0,y0,x1,y1)| manhattan((x0, y0), (x1, y1))).unwrap_or(0);
        order.push((hp, k));
    }
    order.sort_unstable();
    let mut wires = Vec::new();
    for (_, k) in order {
        for cluster in clusters(parts, nets.get(k).ok_or(INVALID_GRID)?)? {
            spend(1)?;
            wires.extend(route_tree(parts, &mut g, &mut budget, k, &cluster)?);
        }
    }
    Ok(wires)
}

fn clusters(parts: &[GPart], pins: &[(usize, usize)]) -> Work<Vec<Vec<(usize, usize)>>> {
    spend(pins.len().saturating_mul(3))?;
    let mut rails = Vec::new();
    let mut others = Vec::new();
    for &p in pins {
        let part = parts.get(p.0).ok_or(INVALID_GRID)?;
        if matches!(part.klass.as_str(), "rail" | "label") {
            rails.push((p, pin(parts, p)?.at));
        } else {
            others.push((p, pin(parts, p)?.at));
        }
    }
    if rails.is_empty() {
        return Ok(vec![pins.to_vec()]);
    }
    let mut cl: HashMap<(usize, usize), Vec<(usize, usize)>> = rails.iter().map(|&(r, _)| (r, vec![r])).collect();
    for (p, a) in others {
        spend(rails.len().saturating_add(1))?;
        let &(r, _) = rails.iter().min_by_key(|&(_, b)| manhattan(a, *b)).ok_or(INVALID_GRID)?;
        cl.get_mut(&r).ok_or(INVALID_GRID)?.push(p);
    }
    Ok(rails.into_iter().filter_map(|(r, _)| cl.remove(&r).filter(|c| c.len() > 1)).collect())
}

fn route_tree(parts: &[GPart], g: &mut Grid, budget: &mut u64, net: usize, pins: &[(usize, usize)]) -> Work<Vec<Vec<(i64, i64)>>> {
    let mut pts: HashMap<(i64, i64), (usize, usize)> = HashMap::new();
    let mut order = Vec::new();
    for &(i, j) in pins {
        spend(1)?;
        let at = pin(parts, (i, j))?.at;
        if let std::collections::hash_map::Entry::Vacant(e) = pts.entry(at) {
            e.insert((i, j));
            order.push(at);
        }
    }
    if order.len() < 2 {
        return Ok(vec![]);
    }
    let mut tree_pins: HashSet<(i64, i64)> = HashSet::new();
    let (&first, rest) = order.split_first().ok_or(INVALID_GRID)?;
    tree_pins.insert(first);
    let mut tree_wire: HashSet<(i64, i64)> = HashSet::new();
    let mut todo: Vec<(i64, i64)> = rest.to_vec();
    let mut wires = Vec::new();
    let pdir = |pt: Point| Ok(pin(parts, *pts.get(&pt).ok_or(INVALID_GRID)?)?.dir);
    while !todo.is_empty() {
        // Hash iteration visits capacity, including holes left by pin removal.
        let scan = tree_pins.capacity().saturating_add(tree_wire.capacity());
        spend(scan.saturating_mul(2))?;
        let tset: HashSet<(i64, i64)> = tree_pins.union(&tree_wire).copied().collect();
        spend(todo.len().saturating_mul(tset.capacity().saturating_add(1)))?;
        let (idx, _) = todo.iter().enumerate().min_by_key(|&(i, &q)| {
            let d = tset.iter().map(|&t| manhattan(q, t)).min().unwrap_or(i64::MAX);
            (d, i)
        }).ok_or(INVALID_GRID)?;
        let nxt = todo.remove(idx);
        let mut sources: HashMap<(i64, i64), Option<usize>> = HashMap::new();
        for p in &tree_pins {
            sources.insert(*p, Some(pdir(*p)?));
        }
        for p in &tree_wire {
            sources.entry(*p).or_insert(None);
        }
        let tdir = opposite(pdir(nxt)?);
        let path = match astar(g, budget, net, &sources, nxt, tdir)? {
            Some(path) => path,
            None => {
                spend(tset.capacity())?;
                let a = *tset.iter().min_by_key(|&&t| manhattan(nxt, t)).ok_or(INVALID_GRID)?;
                vec![a, (nxt.0, a.1), nxt]
            }
        };
        spend(path.len())?;
        let path = simplify(&path);
        g.occupy(net, &path)?;
        spend(path.len())?;
        wires.push(path.clone());
        tree_pins.insert(nxt);
        for w in path.windows(2) {
            let &[a, b] = w else { return Err(INVALID_GRID) };
            let (dx, dy) = stride(a, b)?;
            let (mut x, mut y) = a;
            while (x, y) != b {
                spend(1)?;
                tree_wire.insert((x, y));
                (x, y) = advance((x, y), (dx, dy))?;
            }
            tree_wire.insert(b);
        }
        spend(tree_pins.capacity())?;
        for p in &tree_pins {
            tree_wire.remove(p);
        }
    }
    Ok(wires)
}

struct Grid {
    block: HashSet<(i64, i64)>,
    near: HashSet<(i64, i64)>,
    pin_owner: HashSet<(i64, i64)>,
    bounds: (i64, i64, i64, i64),
    node: HashMap<(i64, i64), HashMap<usize, u8>>,
    edge: HashMap<((i64, i64), (i64, i64)), usize>,
}

impl Grid {
    fn new(parts: &[GPart]) -> Work<Self> {
        let mut block = HashSet::new();
        let mut near = HashSet::new();
        let mut xs = Vec::new();
        let mut ys = Vec::new();
        let mut pin_owner = HashSet::new();
        for p in parts {
            spend(10)?;
            let (a0, b0, a1, b1) = p.bbox;
            let (gx0, gx1) = if a0 <= a1 { (a0, a1) } else { (a1, a0) };
            let (gy0, gy1) = if b0 <= b1 { (b0, b1) } else { (b1, b0) };
            xs.extend([gx0, gx1]);
            ys.extend([gy0, gy1]);
            let x_from = crate::casts::f64_i64(gx0).saturating_sub(1);
            let x_to = crate::casts::f64_i64(gx1).saturating_add(1);
            let y_from = crate::casts::f64_i64(gy0).saturating_sub(1);
            let y_to = crate::casts::f64_i64(gy1).saturating_add(1);
            for x in x_from..=x_to {
                for y in y_from..=y_to {
                    spend(1)?;
                    if gx0 < x as f64 && (x as f64) < gx1 && gy0 < y as f64 && (y as f64) < gy1 {
                        block.insert((x, y));
                    } else if gx0 - 1.0 < x as f64 && (x as f64) < gx1 + 1.0 && gy0 - 1.0 < y as f64 && (y as f64) < gy1 + 1.0 {
                        near.insert((x, y));
                    }
                }
            }
            for pin in &p.pins {
                spend(1)?;
                pin_owner.insert(pin.at);
            }
        }
        spend(pin_owner.capacity())?;
        for pt in &pin_owner {
            block.remove(pt);
        }
        let bounds = (
            crate::casts::f64_i64(xs.iter().cloned().fold(0.0, f64::min)).saturating_sub(4),
            crate::casts::f64_i64(ys.iter().cloned().fold(0.0, f64::min)).saturating_sub(4),
            crate::casts::f64_i64(xs.iter().cloned().fold(0.0, f64::max)).saturating_add(4),
            crate::casts::f64_i64(ys.iter().cloned().fold(0.0, f64::max)).saturating_add(4),
        );
        Ok(Self { block, near, pin_owner, bounds, node: HashMap::new(), edge: HashMap::new() })
    }

    fn occupy(&mut self, net: usize, pts: &[(i64, i64)]) -> Work<()> {
        spend(pts.len().saturating_mul(2))?;
        let pts = simplify(pts);
        if pts.len() < 2 {
            return Ok(());
        }
        let mut cells = Vec::new();
        for w in pts.windows(2) {
            let &[a, b] = w else { return Err(INVALID_GRID) };
            let (dx, dy) = stride(a, b)?;
            let kind = if dy == 0 { b'h' } else { b'v' };
            let (mut x, mut y) = a;
            while (x, y) != b {
                spend(2)?;
                let nxt = advance((x, y), (dx, dy))?;
                self.edge.insert(ekey((x, y), nxt), net);
                cells.push(((x, y), kind));
                x = nxt.0;
                y = nxt.1;
            }
            cells.push((b, kind));
        }
        let ends: HashSet<Point> = pts.into_iter().collect();
        for (c, k) in cells {
            let m = self.node.entry(c).or_default();
            let old = m.get(&net).copied();
            m.insert(net, if ends.contains(&c) || old.is_some_and(|o| o != k) { b'x' } else { k });
        }
        Ok(())
    }
}

fn ekey(a: (i64, i64), b: (i64, i64)) -> ((i64, i64), (i64, i64)) {
    if a <= b { (a, b) } else { (b, a) }
}

fn simplify(pts: &[Point]) -> Vec<Point> {
    let Some((&first, rest)) = pts.split_first() else { return vec![] };
    let mut out = vec![first];
    for &q in rest {
        if out.last().copied() == Some(q) { continue; }
        if let [.., a, b] = out.as_mut_slice() {
            if (a.0 == b.0 && b.0 == q.0) || (a.1 == b.1 && b.1 == q.1) {
                *b = q;
                continue;
            }
        }
        out.push(q);
    }
    out
}

#[derive(PartialEq)]
struct Item {
    f: i64,
    c: i64,
    pt: (i64, i64),
    di: usize,
    fresh: bool,
    seq: u64,
}
impl Eq for Item {}
impl PartialOrd for Item {
    fn partial_cmp(&self, o: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(o))
    }
}
impl Ord for Item {
    fn cmp(&self, o: &Self) -> std::cmp::Ordering {
        o.f.cmp(&self.f).then(o.seq.cmp(&self.seq))
    }
}

fn astar(g: &Grid, budget: &mut u64, net: usize, sources: &HashMap<(i64, i64), Option<usize>>, target: (i64, i64), tdir: usize) -> Work<Option<Vec<(i64, i64)>>> {
    let (x0, y0, x1, y1) = g.bounds;
    let mut pq = BinaryHeap::new();
    let mut best: HashMap<St, i64> = HashMap::new();
    let mut prev: HashMap<St, Option<St>> = HashMap::new();
    let mut seq = 0u64;
    spend(sources.capacity().saturating_add(sources.len().saturating_mul(log_work(sources.len())).saturating_mul(4)))?;
    let mut srcs: Vec<_> = sources.iter().collect();
    srcs.sort_by_key(|(pt, fd)| (pt.0, pt.1, fd.unwrap_or(9)));
    for (pt, fd) in srcs {
        let dirs: Vec<usize> = match fd {
            Some(d) => vec![*d],
            None => vec![0, 1, 2, 3],
        };
        for di in dirs {
            let st = St(pt.0, pt.1, di, true);
            best.insert(st, 0);
            prev.insert(st, None);
            let h = manhattan(*pt, target);
            spend(log_work(pq.len()))?;
            pq.push(Item { f: h.saturating_mul(10), c: 0, pt: *pt, di, fresh: true, seq });
            seq = seq.checked_add(1).ok_or(INVALID_GRID)?;
        }
    }
    while !pq.is_empty() {
        spend(log_work(pq.len()))?;
        let Some(Item { c, pt, di, fresh, .. }) = pq.pop() else { break };
        let Some(left) = budget.checked_sub(1) else { return Ok(None) };
        *budget = left;
        let st = St(pt.0, pt.1, di, fresh);
        if best.get(&st).copied().unwrap_or(i64::MAX) < c {
            continue;
        }
        if pt == target && !fresh {
            let mut path = vec![pt];
            let mut k = prev.get(&st).copied().flatten();
            while let Some(s) = k {
                spend(2)?;
                path.push((s.0, s.1));
                k = prev.get(&s).copied().flatten();
            }
            path.reverse();
            return Ok(Some(path));
        }
        let has_foreign = |m: &HashMap<usize, u8>| m.len() > usize::from(m.contains_key(&net));
        let other = g.node.get(&pt).is_some_and(has_foreign);
        for (ndi, (dx, dy)) in DIRS.into_iter().enumerate() {
            spend(1)?;
            let mut bend = 0i64;
            if fresh {
                if g.pin_owner.contains(&pt) {
                    if ndi == opposite(di) {
                        continue;
                    }
                    bend = if ndi == di { 0 } else { 30 };
                } else if ndi != di {
                    continue;
                }
            } else {
                if ndi == opposite(di) {
                    continue;
                }
                if other && ndi != di {
                    continue;
                }
            }
            let nxt = advance(pt, (dx, dy))?;
            if nxt.0 < x0 || nxt.0 > x1 || nxt.1 < y0 || nxt.1 > y1 {
                continue;
            }
            if g.block.contains(&nxt) {
                continue;
            }
            if g.edge.get(&ekey(pt, nxt)).copied().unwrap_or(net) != net {
                continue;
            }
            if g.pin_owner.contains(&nxt) && nxt != target {
                continue;
            }
            if sources.contains_key(&nxt) {
                continue;
            }
            let on = g.node.get(&nxt);
            let mut cost = 10i64;
            if let Some(m) = on {
                spend(m.capacity().saturating_mul(3))?;
                let foreign: Vec<u8> = m.iter().filter(|(n, _)| **n != net).map(|(_, k)| *k).collect();
                if !foreign.is_empty() {
                    if nxt == target || foreign.contains(&b'x') {
                        continue;
                    }
                    let straight = if dy == 0 { b'h' } else { b'v' };
                    if foreign.contains(&straight) {
                        continue;
                    }
                    cost = cost.saturating_add(120);
                }
            }
            if nxt == target {
                if ndi == opposite(tdir) {
                    continue;
                }
                if ndi != tdir {
                    cost = cost.saturating_add(20);
                }
            }
            if !fresh && ndi != di {
                cost = cost.saturating_add(30);
            }
            cost = cost.saturating_add(bend);
            if g.near.contains(&nxt) {
                cost = cost.saturating_add(4);
            }
            for (ex, ey) in DIRS {
                spend(1)?;
                if let Some(nb) = g.node.get(&advance(nxt, (ex, ey))?) {
                    if has_foreign(nb) {
                        cost = cost.saturating_add(4);
                        break;
                    }
                }
            }
            let nc = c.saturating_add(cost);
            let ns = St(nxt.0, nxt.1, ndi, false);
            if nc < best.get(&ns).copied().unwrap_or(i64::MAX) {
                best.insert(ns, nc);
                prev.insert(ns, Some(st));
                let h = manhattan(nxt, target);
                spend(log_work(pq.len()))?;
                pq.push(Item { f: nc.saturating_add(h.saturating_mul(10)), c: nc, pt: nxt, di: ndi, fresh: false, seq });
                seq = seq.checked_add(1).ok_or(INVALID_GRID)?;
            }
        }
    }
    Ok(None)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normal_route_requires_remaining_work() {
        let parts = [
            GPart { klass: "part".into(), pins: vec![GPin { at: (0, 0), dir: 0 }], bbox: (-1.0, -1.0, 0.0, 1.0) },
            GPart { klass: "part".into(), pins: vec![GPin { at: (4, 0), dir: 2 }], bbox: (4.0, -1.0, 5.0, 1.0) },
        ];
        let nets = [vec![(0, 0), (1, 0)]];
        let _scope = crate::fuel::Scope::enter();
        let wires = route_metered(&parts, &nets).unwrap();
        assert_eq!(wires, vec![vec![(0, 0), (4, 0)]]);
        assert!(crate::fuel::charge(crate::fuel::remaining()));
        assert_eq!(route_metered(&parts, &nets), Err(crate::fuel::EXHAUSTED));
    }
}
