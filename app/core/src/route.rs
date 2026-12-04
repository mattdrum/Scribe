//! Orthogonal autorouter. Same costs and pin rules as `scribe/schematic/router.py`:
//! 1 per step, +3 per bend, +12 to cross another net, +0.4 beside a body or another net.
//! Nets route in half-perimeter order. Power and ground symbols each collect their nearest pins.

use std::collections::{BinaryHeap, HashMap, HashSet};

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

fn routable(parts: &[GPart]) -> bool {
    let (mut x0, mut y0, mut x1, mut y1) = (f64::MAX, f64::MAX, f64::MIN, f64::MIN);
    // A renderer-only bound: leave headroom for exact grid steps and
    // offsets in both the float and integer representations.
    const MAX_ABS_GRID: f64 = 4_503_599_627_370_496.0; // 2^52
    for p in parts {
        let (a0, b0, a1, b1) = p.bbox;
        for (x, y) in [(a0, b0), (a1, b1)] {
            if !x.is_finite() || !y.is_finite() || x.abs() > MAX_ABS_GRID || y.abs() > MAX_ABS_GRID {
                return false;
            }
            x0 = x0.min(x);
            x1 = x1.max(x);
            y0 = y0.min(y);
            y1 = y1.max(y);
        }
        for pin in &p.pins {
            let (x, y) = (pin.at.0 as f64, pin.at.1 as f64);
            if x.abs() > MAX_ABS_GRID || y.abs() > MAX_ABS_GRID { return false; }
            x0 = x0.min(x);
            x1 = x1.max(x);
            y0 = y0.min(y);
            y1 = y1.max(y);
        }
    }
    if parts.is_empty() {
        return true;
    }
    let (w, h) = (x1 - x0 + 8.0, y1 - y0 + 8.0);
    w <= MAX_SPAN && h <= MAX_SPAN && w * h <= MAX_AREA
}

pub fn route(parts: &[GPart], nets: &[Vec<(usize, usize)>]) -> Vec<Vec<(i64, i64)>> {
    if !routable(parts) {
        return vec![];
    }
    let mut g = Grid::new(parts);
    let mut budget = MAX_POPS;
    let mut order: Vec<usize> = (0..nets.len()).collect();
    order.sort_by_key(|&k| {
        let pins = &nets[k];
        if pins.is_empty() {
            return (0i64, k);
        }
        let pts: Vec<_> = pins.iter().map(|&(i, j)| parts[i].pins[j].at).collect();
        let hp = pts.iter().map(|p| p.0).max().unwrap() - pts.iter().map(|p| p.0).min().unwrap()
            + pts.iter().map(|p| p.1).max().unwrap() - pts.iter().map(|p| p.1).min().unwrap();
        (hp, k)
    });
    let mut wires = Vec::new();
    for k in order {
        for cluster in clusters(parts, &nets[k]) {
            wires.extend(route_tree(parts, &mut g, &mut budget, k, &cluster));
        }
    }
    wires
}

fn clusters(parts: &[GPart], pins: &[(usize, usize)]) -> Vec<Vec<(usize, usize)>> {
    let rails: Vec<_> = pins.iter().copied().filter(|&(i, _)| parts[i].klass == "rail" || parts[i].klass == "label").collect();
    let others: Vec<_> = pins.iter().copied().filter(|&(i, _)| parts[i].klass != "rail" && parts[i].klass != "label").collect();
    if rails.is_empty() {
        return vec![pins.to_vec()];
    }
    let mut cl: HashMap<(usize, usize), Vec<(usize, usize)>> = rails.iter().copied().map(|r| (r, vec![r])).collect();
    for p in others {
        let a = parts[p.0].pins[p.1].at;
        let r = *rails.iter().min_by_key(|r| {
            let b = parts[r.0].pins[r.1].at;
            (a.0 - b.0).abs() + (a.1 - b.1).abs()
        }).unwrap();
        cl.get_mut(&r).unwrap().push(p);
    }
    rails.into_iter().filter_map(|r| cl.remove(&r).filter(|c| c.len() > 1)).collect()
}

fn route_tree(parts: &[GPart], g: &mut Grid, budget: &mut u64, net: usize, pins: &[(usize, usize)]) -> Vec<Vec<(i64, i64)>> {
    let mut pts: HashMap<(i64, i64), (usize, usize)> = HashMap::new();
    let mut order = Vec::new();
    for &(i, j) in pins {
        let at = parts[i].pins[j].at;
        if let std::collections::hash_map::Entry::Vacant(e) = pts.entry(at) {
            e.insert((i, j));
            order.push(at);
        }
    }
    if order.len() < 2 {
        return vec![];
    }
    let mut tree_pins: HashSet<(i64, i64)> = HashSet::new();
    tree_pins.insert(order[0]);
    let mut tree_wire: HashSet<(i64, i64)> = HashSet::new();
    let mut todo: Vec<(i64, i64)> = order[1..].to_vec();
    let mut wires = Vec::new();
    let pdir = |pt: (i64, i64)| parts[pts[&pt].0].pins[pts[&pt].1].dir;
    while !todo.is_empty() {
        let tset: HashSet<(i64, i64)> = tree_pins.union(&tree_wire).copied().collect();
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
        let path = astar(g, budget, net, &sources, nxt, tdir).unwrap_or_else(|| {
            let a = *tset.iter().min_by_key(|t| (nxt.0 - t.0).abs() + (nxt.1 - t.1).abs()).unwrap();
            vec![a, (nxt.0, a.1), nxt]
        });
        let path = simplify(&path);
        g.occupy(net, &path);
        wires.push(path.clone());
        tree_pins.insert(nxt);
        for w in path.windows(2) {
            let (a, b) = (w[0], w[1]);
            let dx = (b.0 > a.0) as i64 - (b.0 < a.0) as i64;
            let dy = (b.1 > a.1) as i64 - (b.1 < a.1) as i64;
            let (mut x, mut y) = a;
            while (x, y) != b {
                tree_wire.insert((x, y));
                x += dx;
                y += dy;
            }
            tree_wire.insert(b);
        }
        for p in &tree_pins {
            tree_wire.remove(p);
        }
    }
    wires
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
    fn new(parts: &[GPart]) -> Self {
        let mut block = HashSet::new();
        let mut near = HashSet::new();
        let mut xs = Vec::new();
        let mut ys = Vec::new();
        let mut pin_owner = HashSet::new();
        for p in parts {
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
                    if gx0 < x as f64 && (x as f64) < gx1 && gy0 < y as f64 && (y as f64) < gy1 {
                        block.insert((x, y));
                    } else if gx0 - 1.0 < x as f64 && (x as f64) < gx1 + 1.0 && gy0 - 1.0 < y as f64 && (y as f64) < gy1 + 1.0 {
                        near.insert((x, y));
                    }
                }
            }
            for pin in &p.pins {
                pin_owner.insert(pin.at);
            }
        }
        for pt in &pin_owner {
            block.remove(pt);
        }
        let bounds = (
            crate::casts::f64_i64(xs.iter().cloned().fold(0.0, f64::min)) - 4,
            crate::casts::f64_i64(ys.iter().cloned().fold(0.0, f64::min)) - 4,
            crate::casts::f64_i64(xs.iter().cloned().fold(0.0, f64::max)) + 4,
            crate::casts::f64_i64(ys.iter().cloned().fold(0.0, f64::max)) + 4,
        );
        Self { block, near, pin_owner, bounds, node: HashMap::new(), edge: HashMap::new() }
    }

    fn occupy(&mut self, net: usize, pts: &[(i64, i64)]) {
        let pts = simplify(pts);
        if pts.len() < 2 {
            return;
        }
        let mut cells = Vec::new();
        for w in pts.windows(2) {
            let (a, b) = (w[0], w[1]);
            let dx = (b.0 > a.0) as i64 - (b.0 < a.0) as i64;
            let dy = (b.1 > a.1) as i64 - (b.1 < a.1) as i64;
            let kind = if dy == 0 { b'h' } else { b'v' };
            let (mut x, mut y) = a;
            while (x, y) != b {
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

fn astar(g: &Grid, budget: &mut u64, net: usize, sources: &HashMap<(i64, i64), Option<usize>>, target: (i64, i64), tdir: usize) -> Option<Vec<(i64, i64)>> {
    let (x0, y0, x1, y1) = g.bounds;
    let mut pq = BinaryHeap::new();
    let mut best: HashMap<St, i64> = HashMap::new();
    let mut prev: HashMap<St, Option<St>> = HashMap::new();
    let mut seq = 0u64;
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
            pq.push(Item { f: h * 10, c: 0, pt: *pt, di: di, fresh: true, seq });
            seq += 1;
        }
    }
    while let Some(Item { c, pt, di, fresh, .. }) = pq.pop() {
        if *budget == 0 {
            return None;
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
                path.push((s.0, s.1));
                k = prev.get(&s).copied().flatten();
            }
            path.reverse();
            return Some(path);
        }
        let other = g.node.get(&pt).map(|m| m.iter().any(|(n, _)| *n != net)).unwrap_or(false);
        for ndi in 0..4 {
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
                if let Some(nb) = g.node.get(&(nxt.0 + ex, nxt.1 + ey)) {
                    if nb.keys().any(|n| *n != net) {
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
                pq.push(Item { f: nc + h * 10, c: nc, pt: nxt, di: ndi, fresh: false, seq });
                seq += 1;
            }
        }
    }
    None
}
