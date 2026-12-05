//! Orthogonal autorouter. Same costs and pin rules as `scribe/schematic/router.py`:
//! 1 per step, +3 per bend, +12 to cross another net, +0.4 beside a body or another net.
//! Nets route in half-perimeter order. Power and ground symbols each collect their nearest pins.

use std::collections::{BinaryHeap, HashMap, HashSet};

type Work<T> = Result<T, &'static str>;

fn spend(n: usize) -> Work<()> {
    if crate::fuel::charge(n) { Ok(()) } else { Err(crate::fuel::EXHAUSTED) }
}

// Charge collection/sorting and the worst-case sift height of heap moves.
fn log_work(n: usize) -> usize {
    usize::try_from(usize::BITS.saturating_sub(n.leading_zeros())).unwrap_or(usize::MAX).saturating_add(1)
}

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
            if x.abs() > MAX_ABS_GRID || y.abs() > MAX_ABS_GRID { return Ok(false); }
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
            let Some(pin) = parts.get(i).and_then(|p| p.pins.get(j)) else { return Ok(vec![]) };
            let (x,y) = pin.at;
            bounds = Some(match bounds {
                Some((x0,y0,x1,y1)) => (x0.min(x), y0.min(y), x1.max(x), y1.max(y)),
                None => (x,y,x,y),
            });
        }
        let hp = bounds.map(|(x0,y0,x1,y1)| (x1 - x0) + (y1 - y0)).unwrap_or(0);
        order.push((hp, k));
    }
    order.sort_unstable();
    let mut wires = Vec::new();
    for (_, k) in order {
        for cluster in clusters(parts, &nets[k])? {
            spend(1)?;
            wires.extend(route_tree(parts, &mut g, &mut budget, k, &cluster)?);
        }
    }
    Ok(wires)
}

fn clusters(parts: &[GPart], pins: &[(usize, usize)]) -> Work<Vec<Vec<(usize, usize)>>> {
    spend(pins.len().saturating_mul(3))?;
    let rails: Vec<_> = pins.iter().copied().filter(|&(i, _)| parts[i].klass == "rail" || parts[i].klass == "label").collect();
    let others: Vec<_> = pins.iter().copied().filter(|&(i, _)| parts[i].klass != "rail" && parts[i].klass != "label").collect();
    if rails.is_empty() {
        return Ok(vec![pins.to_vec()]);
    }
    let mut cl: HashMap<(usize, usize), Vec<(usize, usize)>> = rails.iter().copied().map(|r| (r, vec![r])).collect();
    for p in others {
        spend(rails.len().saturating_add(1))?;
        let a = parts[p.0].pins[p.1].at;
        let r = *rails.iter().min_by_key(|r| {
            let b = parts[r.0].pins[r.1].at;
            (a.0 - b.0).abs() + (a.1 - b.1).abs()
        }).unwrap();
        cl.get_mut(&r).unwrap().push(p);
    }
    Ok(rails.into_iter().filter_map(|r| cl.remove(&r).filter(|c| c.len() > 1)).collect())
}

fn route_tree(parts: &[GPart], g: &mut Grid, budget: &mut u64, net: usize, pins: &[(usize, usize)]) -> Work<Vec<Vec<(i64, i64)>>> {
    let mut pts: HashMap<(i64, i64), (usize, usize)> = HashMap::new();
    let mut order = Vec::new();
    for &(i, j) in pins {
        spend(1)?;
        let at = parts[i].pins[j].at;
        if let std::collections::hash_map::Entry::Vacant(e) = pts.entry(at) {
            e.insert((i, j));
            order.push(at);
        }
    }
    if order.len() < 2 {
        return Ok(vec![]);
    }
    let mut tree_pins: HashSet<(i64, i64)> = HashSet::new();
    tree_pins.insert(order[0]);
    let mut tree_wire: HashSet<(i64, i64)> = HashSet::new();
    let mut todo: Vec<(i64, i64)> = order[1..].to_vec();
    let mut wires = Vec::new();
    let pdir = |pt: (i64, i64)| parts[pts[&pt].0].pins[pts[&pt].1].dir;
    while !todo.is_empty() {
        // Hash iteration visits capacity, including holes left by pin removal.
        let scan = tree_pins.capacity().saturating_add(tree_wire.capacity());
        spend(scan.saturating_mul(2))?;
        let tset: HashSet<(i64, i64)> = tree_pins.union(&tree_wire).copied().collect();
        spend(todo.len().saturating_mul(tset.capacity().saturating_add(1)))?;
        let idx = (0..todo.len()).min_by_key(|&i| {
            let q = todo[i];
            let d = tset.iter().map(|t| (q.0 - t.0).abs() + (q.1 - t.1).abs()).min().unwrap();
            (d, i)
        }).unwrap();
        let nxt = todo.remove(idx);
        let mut sources: HashMap<(i64, i64), Option<usize>> = HashMap::new();
        for p in &tree_pins {
            sources.insert(*p, Some(pdir(*p)));
        }
        for p in &tree_wire {
            sources.entry(*p).or_insert(None);
        }
        let tdir = (pdir(nxt) + 2) % 4;
        let path = match astar(g, budget, net, &sources, nxt, tdir)? {
            Some(path) => path,
            None => {
                spend(tset.capacity())?;
                let a = *tset.iter().min_by_key(|t| (nxt.0 - t.0).abs() + (nxt.1 - t.1).abs()).unwrap();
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
            let (a, b) = (w[0], w[1]);
            let dx = (b.0 > a.0) as i64 - (b.0 < a.0) as i64;
            let dy = (b.1 > a.1) as i64 - (b.1 < a.1) as i64;
            let (mut x, mut y) = a;
            while (x, y) != b {
                spend(1)?;
                tree_wire.insert((x, y));
                x += dx;
                y += dy;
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
            let x_from = crate::casts::f64_i64(gx0) - 1;
            let x_to = crate::casts::f64_i64(gx1) + 1;
            let y_from = crate::casts::f64_i64(gy0) - 1;
            let y_to = crate::casts::f64_i64(gy1) + 1;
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
            crate::casts::f64_i64(xs.iter().cloned().fold(0.0, f64::min)) - 4,
            crate::casts::f64_i64(ys.iter().cloned().fold(0.0, f64::min)) - 4,
            crate::casts::f64_i64(xs.iter().cloned().fold(0.0, f64::max)) + 4,
            crate::casts::f64_i64(ys.iter().cloned().fold(0.0, f64::max)) + 4,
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
            let (a, b) = (w[0], w[1]);
            let dx = (b.0 > a.0) as i64 - (b.0 < a.0) as i64;
            let dy = (b.1 > a.1) as i64 - (b.1 < a.1) as i64;
            let kind = if dy == 0 { b'h' } else { b'v' };
            let (mut x, mut y) = a;
            while (x, y) != b {
                spend(2)?;
                let nxt = (x + dx, y + dy);
                self.edge.insert(ekey((x, y), nxt), net);
                cells.push(((x, y), kind));
                x = nxt.0;
                y = nxt.1;
            }
            cells.push((b, kind));
        }
        let mut ends: HashSet<(i64, i64)> = HashSet::new();
        ends.insert(pts[0]);
        ends.insert(*pts.last().unwrap());
        for p in &pts[1..pts.len() - 1] {
            ends.insert(*p);
        }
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

fn simplify(pts: &[(i64, i64)]) -> Vec<(i64, i64)> {
    if pts.is_empty() {
        return vec![];
    }
    let mut out = vec![pts[0]];
    for q in pts.iter().skip(1) {
        if *q == *out.last().unwrap() {
            continue;
        }
        if out.len() >= 2 {
            let a = out[out.len() - 2];
            let b = *out.last().unwrap();
            if (a.0 == b.0 && b.0 == q.0) || (a.1 == b.1 && b.1 == q.1) {
                *out.last_mut().unwrap() = *q;
                continue;
            }
        }
        out.push(*q);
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
            let h = (pt.0 - target.0).abs() + (pt.1 - target.1).abs();
            spend(log_work(pq.len()))?;
            pq.push(Item { f: h * 10, c: 0, pt: *pt, di: di, fresh: true, seq });
            seq += 1;
        }
    }
    while !pq.is_empty() {
        spend(log_work(pq.len()))?;
        let Some(Item { c, pt, di, fresh, .. }) = pq.pop() else { break };
        if *budget == 0 {
            return Ok(None);
        }
        *budget -= 1;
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
        for ndi in 0..4 {
            spend(1)?;
            let (dx, dy) = DIRS[ndi];
            let mut bend = 0i64;
            if fresh {
                if g.pin_owner.contains(&pt) {
                    if ndi == (di + 2) % 4 {
                        continue;
                    }
                    bend = if ndi == di { 0 } else { 30 };
                } else if ndi != di {
                    continue;
                }
            } else {
                if ndi == (di + 2) % 4 {
                    continue;
                }
                if other && ndi != di {
                    continue;
                }
            }
            let nxt = (pt.0 + dx, pt.1 + dy);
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
                    if nxt == target || foreign.iter().any(|k| *k == b'x') {
                        continue;
                    }
                    let straight = if dy == 0 { b'h' } else { b'v' };
                    if foreign.iter().any(|k| *k == straight) {
                        continue;
                    }
                    cost += 120;
                }
            }
            if nxt == target {
                if ndi == (tdir + 2) % 4 {
                    continue;
                }
                if ndi != tdir {
                    cost += 20;
                }
            }
            if !fresh && ndi != di {
                cost += 30;
            }
            cost += bend;
            if g.near.contains(&nxt) {
                cost += 4;
            }
            for (ex, ey) in DIRS {
                spend(1)?;
                if let Some(nb) = g.node.get(&(nxt.0 + ex, nxt.1 + ey)) {
                    if has_foreign(nb) {
                        cost += 4;
                        break;
                    }
                }
            }
            let nc = c + cost;
            let ns = St(nxt.0, nxt.1, ndi, false);
            if nc < best.get(&ns).copied().unwrap_or(i64::MAX) {
                best.insert(ns, nc);
                prev.insert(ns, Some(st));
                let h = (nxt.0 - target.0).abs() + (nxt.1 - target.1).abs();
                spend(log_work(pq.len()))?;
                pq.push(Item { f: nc + h * 10, c: nc, pt: nxt, di: ndi, fresh: false, seq });
                seq += 1;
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
