"""Reference orthogonal router for SCHEM nets (informative: connectivity is normative,
the exact wire picture is not; senders that need an exact layout send explicit wires).

Algorithm (deterministic, so every receiver running it draws the same thing):
 * grid = schematic grid steps; part bodies (bbox interior) and other nets' pins are walls,
   label boxes are soft (+3)
 * nets are routed in order of (half-perimeter of the pin bbox, net index)
 * power / ground / label symbols split a net: every other pin joins its nearest such
   symbol, so each ground symbol gets its own short wire (what people draw)
 * inside a net: Prim order. Start from the first pin, repeatedly route the unconnected pin
   nearest (Manhattan) to the tree with A* from all tree points (multi-source)
 * cost: 1 per step, +3 per bend, +12 per crossing of another net (straight through only),
   +0.4 next to another net or a body; leaving / entering a pin must follow its direction
"""
from __future__ import annotations
import heapq
from .schem import simplify

DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]
RAIL_KLASS = ("rail", "label")
CROSS = 12


def _unmetered(_amount):
    pass


class Grid:
    def __init__(self, s, extra_wires=(), label_boxes=(), *, charge=_unmetered):
        self.s = s
        self.charge = charge
        self.block = set()
        self.near = set()
        self.soft = set()
        xs, ys = [], []
        for p in s.parts:
            d = p.sym.build(s.style, p.param)
            x0, y0, x1, y1 = d.bbox()
            a = p.tf(x0, y0); b = p.tf(x1, y1)
            gx0, gx1 = sorted((a[0] / 8 + p.x, b[0] / 8 + p.x))
            gy0, gy1 = sorted((a[1] / 8 + p.y, b[1] / 8 + p.y))
            xs += [gx0, gx1]; ys += [gy0, gy1]
            charge((int(gx1) - int(gx0) + 3) * (int(gy1) - int(gy0) + 3))
            for x in range(int(gx0) - 1, int(gx1) + 2):
                for y in range(int(gy0) - 1, int(gy1) + 2):
                    if gx0 < x < gx1 and gy0 < y < gy1:
                        self.block.add((x, y))
                    elif gx0 - 1 < x < gx1 + 1 and gy0 - 1 < y < gy1 + 1:
                        self.near.add((x, y))
        for (x0, y0, x1, y1) in label_boxes:
            charge(max(0, int(x1) - int(x0) + 1) * max(0, int(y1) - int(y0) + 1))
            for x in range(int(x0), int(x1) + 1):
                for y in range(int(y0), int(y1) + 1):
                    self.soft.add((x, y))
        self.pin_owner = {}
        for i, p in enumerate(s.parts):
            for j in range(len(p.pins())):
                self.pin_owner.setdefault(p.pin_grid(j), set()).add((i, j))
        for pt in self.pin_owner:
            self.block.discard(pt)
        self.bounds = (int(min(xs or [0])) - 4, int(min(ys or [0])) - 4, int(max(xs or [0])) + 4, int(max(ys or [0])) + 4)
        self.node = {}     # pt -> {net: kind}  kind 'h' / 'v' straight, 'x' other
        self.edge = {}     # (p, q) -> net
        for w in extra_wires:
            self.occupy(-1, w)

    def occupy(self, net, pts):
        self.charge(len(pts))
        pts = simplify(pts)
        cells = []
        for a, b in zip(pts, pts[1:]):
            dx = (b[0] > a[0]) - (b[0] < a[0]); dy = (b[1] > a[1]) - (b[1] < a[1])
            self.charge(max(abs(a[0]-b[0]), abs(a[1]-b[1])) + 1)
            x, y = a
            while (x, y) != b:
                nx, ny = x + dx, y + dy
                self.edge[_e((x, y), (nx, ny))] = net
                cells.append(((x, y), "h" if dy == 0 else "v"))
                x, y = nx, ny
            cells.append((b, "h" if dy == 0 else "v"))
        ends = {pts[0], pts[-1]} | set(pts[1:-1])          # bends and ends are 'x'
        for c, k in cells:
            m = self.node.setdefault(c, {})
            old = m.get(net)
            m[net] = "x" if (c in ends or (old and old != k)) else k


def _e(a, b):
    return (a, b) if a < b else (b, a)


_POPS = [0]
MAX_POPS = 4_000_000     # search steps for one schematic; same budget as the Rust core
MAX_SPAN, MAX_AREA = 600, 120_000


def astar(g, net, sources, target, tdir, src_dirs):
    """sources: {pt: forced_dir_index or None}; target pin pt, must be entered moving tdir"""
    x0, y0, x1, y1 = g.bounds
    tx, ty = target
    pq, best, prev = [], {}, {}
    g.charge(4 * len(sources))
    for pt, fd in sources.items():
        for di in ([fd] if fd is not None else range(4)):
            st = (pt, di, True)   # di = preferred exit direction
            best[st] = 0
            heapq.heappush(pq, (abs(pt[0] - tx) + abs(pt[1] - ty), 0, pt, di, True))
            prev[st] = None
    while pq:
        g.charge(1 + len(pq).bit_length())
        _POPS[0] += 1
        if _POPS[0] > MAX_POPS:
            return None, None
        f, c, pt, di, fresh = heapq.heappop(pq)
        st = (pt, di, fresh)
        if best.get(st, 1e18) < c:
            continue
        if pt == target and not fresh:
            path = [pt]; k = prev[st]
            while k is not None:
                g.charge(1)
                path.append(k[0]); k = prev[k]
            return path[::-1], c
        g.charge(len(g.node.get(pt, {})))
        other = {n: k for n, k in g.node.get(pt, {}).items() if n != net}
        for ndi, (dx, dy) in enumerate(DIRS):
            bend = 0
            if fresh:
                if pt in g.pin_owner:
                    if ndi == (di + 2) % 4:
                        continue              # never back into the body
                    bend = 0 if ndi == di else 3
                elif ndi != di:
                    continue
            else:
                if ndi == (di + 2) % 4:
                    continue
                if other and ndi != di:
                    continue          # crossing: straight through only
            nxt = (pt[0] + dx, pt[1] + dy)
            if not (x0 <= nxt[0] <= x1 and y0 <= nxt[1] <= y1):
                continue
            if nxt in g.block:
                continue
            if g.edge.get(_e(pt, nxt), net) != net:
                continue
            if nxt in g.pin_owner and nxt != target:
                continue
            if nxt in sources:
                continue
            on = {n: k for n, k in g.node.get(nxt, {}).items() if n != net}
            cost = 1
            if on:
                if nxt == target or any(k == "x" for k in on.values()):
                    continue
                straight = "h" if dy == 0 else "v"
                if any(k == straight for k in on.values()):
                    continue
                cost += CROSS
            if nxt == target:
                if ndi == (tdir + 2) % 4:
                    continue                  # would arrive from inside the body
                if ndi != tdir:
                    cost += 2
            if not fresh and ndi != di:
                cost += 3
            cost += bend
            if nxt in g.near:
                cost += 0.4
            if nxt in g.soft:
                cost += 3
            for ex, ey in DIRS:
                nb = g.node.get((nxt[0] + ex, nxt[1] + ey))
                if nb and any(n != net for n in nb):
                    cost += 0.4
                    break
            nc = c + cost
            ns = (nxt, ndi, False)
            if nc < best.get(ns, 1e18):
                best[ns] = nc; prev[ns] = st
                heapq.heappush(pq, (nc + abs(nxt[0] - tx) + abs(nxt[1] - ty), nc, nxt, ndi, False))
    return None, None


def route(s, nets=None, extra_wires=(), label_boxes=(), *, charge=_unmetered):
    """-> (wires, warnings). nets: list of (name, [(part, pin)])"""
    nets = s.nets if nets is None else nets
    charge(len(s.parts) + len(nets) + sum(len(pins) for _, pins in nets))
    pts = [p.pin_grid(j) for p in s.parts for j in range(len(p.pins()))] + [(p.x, p.y) for p in s.parts]
    if pts:
        w = max(x for x, _ in pts) - min(x for x, _ in pts) + 8
        h = max(y for _, y in pts) - min(y for _, y in pts) + 8
        if w > MAX_SPAN or h > MAX_SPAN or w * h > MAX_AREA:
            return [], [f"schematic spans {w}x{h} grid cells: too large to autoroute, drawn without wires"]
    _POPS[0] = 0
    g = Grid(s, extra_wires, label_boxes, charge=charge)
    wires, warn = [], []

    def hpwl(pins):
        pts = [s.parts[i].pin_grid(j) for i, j in pins]
        return max(p[0] for p in pts) - min(p[0] for p in pts) + max(p[1] for p in pts) - min(p[1] for p in pts)
    order = sorted(range(len(nets)), key=lambda k: (hpwl(nets[k][1]) if nets[k][1] else 0, k))
    for k in order:
        name, pins = nets[k]
        for cluster in _clusters(s, pins, charge):
            ws = _route_tree(s, g, k, cluster, warn)
            wires += ws
    return wires, warn


def _clusters(s, pins, charge=_unmetered):
    rails = [p for p in pins if s.parts[p[0]].sym.klass in RAIL_KLASS]
    others = [p for p in pins if s.parts[p[0]].sym.klass not in RAIL_KLASS]
    if not rails:
        return [pins]
    charge(len(rails) * len(others))
    cl = {r: [r] for r in rails}
    for p in others:
        a = s.parts[p[0]].pin_grid(p[1])

        def dist(r):
            b = s.parts[r[0]].pin_grid(r[1])
            return abs(a[0] - b[0]) + abs(a[1] - b[1])
        cl[min(rails, key=dist)].append(p)
    return [c for c in cl.values() if len(c) > 1]


def _route_tree(s, g, net, pins, warn):
    pts = {}
    for i, j in pins:
        pts.setdefault(s.parts[i].pin_grid(j), (i, j))
    order = list(pts)
    if len(order) < 2:
        return []
    tree_pins = {order[0]}
    tree_wire_pts = set()
    todo = order[1:]
    wires = []

    def pdir(pt):
        i, j = pts[pt]
        return DIRS.index(s.parts[i].pin_dir(j))
    while todo:
        g.charge(len(todo) * (len(todo) + len(tree_pins) + len(tree_wire_pts)))
        tset = tree_pins | tree_wire_pts
        nxt = min(todo, key=lambda q: (min(abs(q[0] - t[0]) + abs(q[1] - t[1]) for t in tset), todo.index(q)))
        todo.remove(nxt)
        sources = {p: pdir(p) for p in tree_pins}
        for p in tree_wire_pts:
            if p not in sources:
                sources[p] = None
        tdir = (pdir(nxt) + 2) % 4
        path, c = astar(g, net, sources, nxt, tdir, None)
        if path is None:
            warn.append(f"net {net}: no route to {nxt}; drawn direct")
            a = min(tset, key=lambda t: abs(nxt[0] - t[0]) + abs(nxt[1] - t[1]))
            path = [a, (nxt[0], a[1]), nxt]
        path = simplify(path)
        wires.append(path)
        g.occupy(net, path)
        tree_pins.add(nxt)
        for a, b in zip(path, path[1:]):
            dx = (b[0] > a[0]) - (b[0] < a[0]); dy = (b[1] > a[1]) - (b[1] < a[1])
            x, y = a
            while (x, y) != b:
                tree_wire_pts.add((x, y)); x += dx; y += dy
            tree_wire_pts.add(b)
        tree_wire_pts -= tree_pins
    return wires
