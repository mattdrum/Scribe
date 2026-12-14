"""Library 17 v1. Expand one recipe into ordered vector paths and paints."""
import ast
import json
import operator
import re
from dataclasses import dataclass
from functools import lru_cache
from itertools import chain, islice
from math import ceil, floor, isfinite, sqrt, tau

from . import linegeom as g, lstyle_colour as colour
from .lstyle import StyleLimit
from .lstyle_kinds_a import KINDS, _section
from .resources import RESOURCE_ROOT

LIBRARY = RESOURCE_ROOT / "spec/v02/lineart-library-17.json"
RECIPE_KINDS = {k for k, row in KINDS.items() if row["tier"] == "recipe"}


class InvalidRecipe(ValueError):
    pass


@lru_cache(maxsize=1)
def library():
    try:
        entries = json.loads(LIBRARY.read_bytes())
        valid = {}
        if isinstance(entries, list):
            for entry in entries:
                try:
                    _validate_entry(entry)
                except (ValueError, SyntaxError, TypeError, ArithmeticError, LookupError, AttributeError, RecursionError):
                    continue
                valid[entry["kind"]] = entry
        return valid
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def pin_canvas(canvas, chunks):
    """Declare the bundle once for a grammar-2 canvas using recipe styles."""
    from .airtrim import _walk
    from .libs import lib_hash
    from .lstyle import row_number

    entries = canvas.get("ops", [])
    if any(tuple(op[:2]) == ("REQLIB", 17) for op in entries):
        return canvas
    recipe_rows, used_rows = set(), set()
    for ops in (entries, *(ch.ops for ch in chunks)):
        for op in _walk(ops):
            if op[0] == "SSTYLE" and op[2].get("kind") in RECIPE_KINDS:
                recipe_rows.add(op[1])
            if op[0] == "LSTYLE":
                if op[1] in RECIPE_KINDS:
                    return dict(canvas, ops=[*entries, ("REQLIB", 17, 1, lib_hash(17))])
                used_rows.add(row_number(op[1]))
    if recipe_rows & used_rows:
        return dict(canvas, ops=[*entries, ("REQLIB", 17, 1, lib_hash(17))])
    return canvas


def number(x):
    if type(x) not in (float, int) or not isfinite(x):
        raise InvalidRecipe("expected a finite number")
    return float(x)


def integer(x):
    if type(x) is int:
        return x
    n = int(number(x))
    if n != x:
        raise InvalidRecipe("expected an integer")
    return n


def _power(x, y):
    # Exact binary decomposition of the exponent. Only multiplies, square
    # roots and a reciprocal, with the same operation order on both receivers.
    num, den = abs(y).as_integer_ratio()
    whole, fraction = divmod(num, den)
    result = 1.
    root = x
    while fraction:
        root = sqrt(root)
        den //= 2
        if fraction >= den:
            result *= root
            fraction -= den
    while whole:
        if whole & 1:
            result *= x
        whole //= 2
        if whole:
            x *= x
    return result if y >= 0 else 1 / result


def _rgba(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?", value):
        raise InvalidRecipe("expected #rrggbb or #rrggbbaa")
    return tuple(bytes.fromhex(value[1:] if len(value) == 9 else value[1:] + "ff"))


def _hex(channels):
    return "#" + bytes(channels).hex()


def mix(a, b, t):
    t = number(t)
    return _hex(max(0, min(255, round(x + (y-x)*t))) for x, y in zip(_rgba(a)[:3], _rgba(b)))


def _mod(x, y):
    divisor = integer(y)
    if divisor <= 0:
        raise InvalidRecipe("expected a positive divisor")
    return integer(x) % divisor


def _alpha(col, a):
    return _hex((*_rgba(col)[:3], floor(max(0., min(1., number(a))) * 255 + .5)))


def _random(seed, kind, index, draw):
    draw = integer(draw)
    if not 1 <= draw <= 256:
        raise InvalidRecipe("random draw outside 1..256")
    stream = g.unit_stream(integer(seed), integer(kind), integer(index))
    return next(islice(stream, draw - 1, None)) / 4294967296.


def _noise(seed, kind, distance, wavelength):
    wavelength = number(wavelength)
    if wavelength <= 0:
        raise InvalidRecipe("noise wavelength must be positive")
    return g.value_noise(integer(seed), integer(kind), number(distance), wavelength)


_OP = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: _power}
_CALL = {"abs": lambda x: abs(number(x)), "min": lambda *x: min(map(number, x)),
         "max": lambda *x: max(map(number, x)), "sqrt": lambda x: sqrt(number(x)),
         "sin": lambda x: g.sin_turn(number(x)/tau), "cos": lambda x: g.cos_turn(number(x)/tau),
         "round": lambda x: round(number(x)), "floor": lambda x: floor(number(x)), "mod": _mod,
         "sel": lambda x, a, b: a if number(x) < 0 else b, "alpha": _alpha, "mix": mix,
         "rand": _random, "noise": _noise}


@lru_cache(maxsize=2048)
def _expression(source):
    if len(source) > 4096:
        raise InvalidRecipe("expression too long")
    node = ast.parse(source, mode="eval").body
    if sum(1 for _ in ast.walk(node)) > 256:
        raise InvalidRecipe("expression too large")
    return node


def ev(expr, env):
    """Evaluate a v1 expression; the host never executes recipe source."""
    def visit(n):
        if isinstance(n, ast.Constant):
            if isinstance(n.value, str):
                _rgba(n.value)
                return n.value
            return number(n.value)
        if isinstance(n, ast.Name):
            return env[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _OP:
            return number(_OP[type(n.op)](number(visit(n.left)), number(visit(n.right))))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            x = number(visit(n.operand))
            return -x if isinstance(n.op, ast.USub) else x
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
            ramp, i = env[n.value.id], integer(visit(n.slice))
            if isinstance(ramp, tuple) and 0 <= i < len(ramp):
                return ramp[i]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            return _CALL[n.func.id](*(visit(arg) for arg in n.args))
        raise InvalidRecipe("unsupported expression")
    try:
        if not isinstance(expr, str):
            return number(expr)
        if expr.startswith("#"):
            _rgba(expr)
            return expr
        return visit(_expression(expr))
    except (ArithmeticError, LookupError, TypeError, ValueError, SyntaxError, RecursionError) as exc:
        raise InvalidRecipe(f"invalid expression {expr!r}") from exc


RAMPS = {
    "bamboo": ("#43541a", "#7d9232", "#adc455", "#d3e48a", "#f0f7c4"),
    "stone": ("#3c3a36", "#6a665f", "#938e85", "#b7b2a8", "#dedad2"),
    "dirt": ("#5a4326", "#8a6a3c", "#b99461", "#d6b987", "#efdcb4"),
    "cactus": ("#1f4a32", "#2f6b46", "#46905b", "#78b985", "#c4e6c6"),
    "sea": ("#0e3b5c", "#1c6a94", "#2f94c0", "#6cc3e3", "#d6f3fb"),
    "quilt": ("#3a2a52", "#614589", "#8a63c4", "#b39ad9", "#e8e0f3"),
    "wire_green": ("#173a1c", "#235a2b", "#2f7a3a", "#4a9a55", "#9fd3a6"),
    "brick": ("#4f2119", "#86402e", "#b4573f", "#cf7656", "#eba98b"),
    "mortar": ("#6e6860", "#a39d92", "#c9c3b8", "#e1ddd3", "#f4f1ea"),
    "rope": ("#5a3f1c", "#8d6a38", "#c19a5b", "#e1c488", "#f6e8c3"),
    "dark": ('#101216', '#23262d', '#3a3e47', '#5b6070', '#9097a3'),
    "ginger": ('#5c3414', '#8e4f1f', '#b8742e', '#d99a52', '#f1c58a'),
    "paper": ('#9a9690', '#cfcbc2', '#f1eee6', '#fbfaf6', '#ffffff'),
    "green": ('#1e4a22', '#2f6e36', '#3f8a45', '#69b06c', '#b5dcb3'),
    "leaf": ('#1d5a24', '#2f8334', '#4aa447', '#7cc765', '#c4eea6'),
    "ice": ('#3a78a6', '#78b4dc', '#b2dbf2', '#dcf0fb', '#ffffff'),
    "mud": ('#3a2f26', '#5a4a3c', '#7a6552', '#9a8670', '#bca98f'),
    "wood": ('#5a3a1c', '#8f6234', '#c39560', '#dfba8a', '#f3dcb8'),
    "gold": ('#7a5a08', '#b8870d', '#e0ad1e', '#f4cf5c', '#fff3bd'),
    "silver": ('#4d565f', '#8a949e', '#c3cad1', '#e8ecef', '#ffffff'),
    "copper": ('#5e3212', '#99561f', '#c47a35', '#e6a869', '#fde6c4'),
    "heart_red": ('#571212', '#921d1d', '#d02a2a', '#e07575', '#f6d4d4'),
    "star_gold": ('#614d00', '#a28100', '#e8b800', '#f0d159', '#faf1cc'),
    "ribbon_pink": ('#5e243c', '#9d3c64', '#e0568f', '#eb91b6', '#f9dde9'),
    'steel': ('#2f343b', '#5f6670', '#8f97a2', '#c3c9d1', '#ffffff'),
    'popcorn': ('#b99a52', '#e3cf93', '#f6ecc6', '#fffaea', '#ffffff'),
    'bark': ('#3a2514', '#5d3d22', '#7d5632', '#a37a4c', '#cba579'),
    'grass': ('#2d6a2c', '#468c3f', '#6aae56', '#8fcb74', '#c6ecaa'),
    'bill': ('#2a4a2c', '#4d7a4f', '#86ad7e', '#bcd5ae', '#e9f2dc'),
    'cloud': ('#8aa0b8', '#bccbdd', '#e6eef7', '#f8fbff', '#ffffff'),
    "candy_red": ("#5b1012", "#971f1f", "#d8262c", "#e57376", "#f7d4d5"),
}
CYCLES = {
    "flag": ("#d02a2a", "#f2c200", "#2a6fd6", "#2e9e44", "#e0568f"),
    "paper": ("#e0302a", "#2e9e44", "#f2c200", "#2a6fd6"),
    "candy": ("#e0302a", "#2a8fd6", "#f2c200", "#2e9e44", "#e0568f"),
    "coin": ("gold", "silver", "copper"),
    "bulb": ("#e0302a", "#f2c200", "#2e9e44", "#2a6fd6", "#e0701c"),
    "petal": ('#e0568f', '#f2c200', '#b06ad8', '#f28c28', '#e0302a'),
    "party": ('#e0302a', '#2a6fd6', '#f2c200', '#2e9e44', '#e0568f', '#7b2fa0'),
    "fish": ('#3d7fbf', '#f29e4c', '#4fae8a', '#d9625c'),
    "gem": ('#d0203c', '#2a5fd6', '#1f9a5a', '#8a3fc0', '#f0b020', '#cfe6f5'),
    "shell": ('#f2b8b0', '#f0e2c6', '#f29a52', '#d9b7e0'),
    "autumn": ('#c8321e', '#e8821c', '#e0b422', '#9a5a22', '#b83a1e'),
    'note': ('#1b1f2a', '#6a2c91', '#1b1f2a', '#b0306a'),
    'fletch': ('#d02a2a', '#2a6fd6', '#f2c200', '#2e9e44'),
    'feather': ('#f4efe6', '#a8744a', '#3d87c4', '#c43a3a', '#4a4a52'),
    'pebble': ('#8d8a84', '#a89c8a', '#6f7580', '#b4a58e', '#7c6f64', '#9ba3a5'),
}
ROLES = ("outline", "shade", "base", "light", "specular")


def ramp_from(base):
    return (mix(base, "#000000", .58), mix(base, "#000000", .3), base,
            mix(base, "#ffffff", .35), mix(base, "#ffffff", .8))


def _slots(name, ramp, palette):
    return tuple(_hex(palette[f"{name}.{role}"]) if f"{name}.{role}" in palette else col
                 for role, col in zip(ROLES, ramp))


def _validate_entry(entry):
    """Parse all branches, including layers which a short path may never place."""
    if (type(entry["kind"]) is not int or type(entry["v"]) is not int or entry["v"] != 1
            or entry["tier"] != "recipe" or not isinstance(entry["name"], str)
            or not isinstance(entry["controls"], dict)):
        raise InvalidRecipe("invalid recipe header")
    names = {"P", "W", "S", "GAP", "SD", "KIND"}
    def expr(value):
        if not isinstance(value, str):
            number(value)
        elif value.startswith("#"):
            _rgba(value)
        else:
            for node in ast.walk(_expression(value)):
                if isinstance(node, ast.Name):
                    if node.id not in names and node.id not in _CALL:
                        raise InvalidRecipe("unknown name")
                elif isinstance(node, ast.Call):
                    if not isinstance(node.func, ast.Name) or node.func.id not in _CALL or node.keywords:
                        raise InvalidRecipe("unknown call")
                elif isinstance(node, ast.Constant):
                    if isinstance(node.value, str):
                        _rgba(node.value)
                    else:
                        number(node.value)
                elif not isinstance(node, (ast.Load, ast.UnaryOp, ast.UAdd, ast.USub, ast.Subscript,
                                           ast.BinOp, *tuple(_OP))):
                    raise InvalidRecipe("unsupported expression")

    def bindings(spec):
        for name, value in spec.items():
            expr(value)
            names.add(name)

    def pair(point):
        x, y = point
        expr(x)
        expr(y)

    def rail(spec):
        for key in ("start", "end", "w", "stroke", "alpha", "step"):
            if key in spec:
                expr(spec[key])
        outer = names.copy()
        names.update(("t", "u", "mv"))
        bindings(spec.get("sample", {}))
        expr(spec["d"])
        names.clear()
        names.update(outer)

    def layers(items, warped, ordered=False):
        for layer in items:
            if ordered:
                expr(layer.get("order", 0))
            if "when" in layer:
                expr(layer["when"])
            if layer.get("shape") == "rail":
                if warped:
                    raise InvalidRecipe("rail requires a rigid unit")
                rail(layer)
                continue
            if "group" in layer:
                group = layer["group"]
                pair(group.get("translate", [0, 0]))
                expr(group.get("rotate", 0))
                pair(group.get("scale", [1, 1]))
                if "shift" in group or "offset" in group:
                    if warped:
                        raise InvalidRecipe("spine frame requires a rigid unit")
                    expr(group.get("shift", 0))
                    expr(group.get("offset", 0))
                if group.get("rot", "local") not in ("local", "fixed"):
                    raise InvalidRecipe("unknown group frame")
                outer = names.copy()
                bindings(layer.get("let", {}))
                layers(layer["layers"], warped, layer.get("sort", False))
                names.clear()
                names.update(outer)
                continue
            shape = layer["shape"]
            keys = {"circle": "x y r", "ellipse": "x y rx ry", "rect": "x y w2 h",
                    "line": "x1 y1 x2 y2", "polyline": "", "path": "", "cell": "",
                    "cell_edge": "d in", "speckle": "n r", "spine_line": ""}[shape]
            if not warped and shape in ("cell", "cell_edge", "speckle"):
                raise InvalidRecipe("requires a warped cell")
            for key in keys.split():
                expr(layer[key])
            for key in ("w", "alpha", "r", "stroke"):
                if layer.get(key) is not None:
                    expr(layer[key])
            if shape == "polyline":
                for p in layer["pts"]:
                    pair(p)
            if shape == "spine_line":
                if warped:
                    raise InvalidRecipe("spine_line requires a rigid unit")
                for a, x, y in layer["pts"]:
                    for value in (a, x, y):
                        expr(value)
            if shape == "path":
                if not layer["path"] or layer["path"][0][0] != "M":
                    raise InvalidRecipe("path must start with M")
                for cmd, *args in layer["path"]:
                    if len(args) != {"M": 2, "L": 2, "C": 6, "Z": 0}[cmd]:
                        raise InvalidRecipe("invalid path command")
                    for x in args:
                        expr(x)
            fill = layer.get("fill")
            if isinstance(fill, dict):
                (kind, grad), = fill.items()
                for key in {"linear": ["p0", "p1"], "radial": ["c"], "across": []}[kind]:
                    pair(grad[key])
                if kind == "radial":
                    expr(grad["r"])
                    if "f" in grad:
                        pair(grad["f"])
                if kind == "across" and not warped:
                    raise InvalidRecipe("requires a warped cell")
                for stop in grad["stops"]:
                    pair(stop)
            elif fill is not None:
                expr(fill)

    for name, spec in entry.get("ramps", {}).items():
        if (spec["lib"] if isinstance(spec, dict) else spec) not in RAMPS:
            raise InvalidRecipe("unknown ramp")
        names.add(name)
    names.update(("L", "origin", "period", "mv", "phase"))
    bindings(entry.get("let", {}))
    for cr in [*entry.get("carrier", []), *entry.get("carrier_top", [])]:
        if cr["type"] == "stroke":
            rail(cr)
            continue
        if cr["type"] == "ribbon":
            outer = names.copy()
            names.add("t")
            expr(cr["d0"])
            expr(cr["d1"])
            names.clear()
            names.update(outer)
            expr(cr["step"])
            pair(cr["gradient"])
            for stop in cr["stops"]:
                pair(stop)
            continue
        if cr["type"] == "stripe":
            for key in ("every", "dx", "d0", "d1", "w", "fill"):
                expr(cr[key])
            expr(cr.get("alpha", 1))
            expr(cr.get("shift", 0))
            continue
        keys = {"sag": "depth w ramp", "edges": "stroke w", "rope3": "pitch w ramp",
                "band": "d0 d1 fill"}[cr["type"]]
        for key in keys.split():
            expr(cr[key])
        if cr["type"] == "band":
            expr(cr.get("alpha", 1))
        if cr["type"] == "rope3":
            for key in ("amplitude", "phase"):
                if key in cr:
                    expr(cr[key])
        if cr["type"] == "edges":
            for value in cr["d"]:
                expr(value)
    if entry.get("detours"):
        detour, = entry["detours"]
        if detour["curve"] != "overhand":
            raise InvalidRecipe("unknown detour")
        expr(detour["every"])
        expr(detour["size"])
    base = names.copy()
    for u in entry.get("units", []):
        names = base.copy()
        expr(u.get("every", "S"))
        space = u.get("space", "rigid")
        if space not in ("warp", "rigid") or u.get("rot", "tangent") not in ("tangent", "fixed"):
            raise InvalidRecipe("unknown placement")
        if space == "warp":
            integer(u["rows"])
            number(u["stagger"])
            for key in ("d0", "d1", "gap"):
                expr(u[key])
        if space == "rigid":
            expr(u.get("rows", 1))
            names.add("row")
            for key in ("at", "from", "until", "phase"):
                if key in u:
                    expr(u[key])
        names.update(("j", "k"))
        names.update(("r1", "r2", "r3", "r4"))
        for role, cycle in entry.get("cycles", {}).items():
            if isinstance(cycle, dict):
                expr(cycle.get("index", "k"))
                cycle = cycle["lib"]
            if cycle not in CYCLES:
                raise InvalidRecipe("unknown cycle")
            names.add(role)
        if space == "rigid":
            names.update(("s", "L", "period", "next_visible"))
        bindings(u.get("let", {}))
        if space == "rigid":
            for key in ("shift", "offset", "advance"):
                expr(u.get(key, 0))
        layers(u["layers"], space == "warp")


@dataclass
class Cell:
    spine: g.Spine
    a: float
    b: float
    d0: float
    d1: float
    random: object


def _poly(pts, closed=False):
    if not pts:
        return []
    path = [("M", pts[0]), *(("L", p) for p in pts[1:])]
    if closed:
        path.append(("Z",))
    return path


class Drawing:
    def __init__(self, matrix, zoom, line, mono, budget, charge, animated):
        self.matrix, self.zoom, self.line = matrix, zoom, line
        self.mono = mono
        self.budget, self.charge, self.animated = budget, charge, animated
        self.paths = []
        self.units = 0

    def add_units(self, count):
        self.units += count
        g._limit("units per path", self.units, g.MAX_UNITS)
        self.budget.add_units(count)

    def paint(self, value, matrix, alpha):
        def rgba(col):
            r, g_, b, a = _rgba(col)
            col = (r, g_, b, round(a * alpha * self.line[3] / 255))
            return colour.mono(col, self.line) if self.mono else col

        if value is None:
            return None
        if isinstance(value, str):
            return ("solid", rgba(value))
        *geom, stops = value
        stops = [(t, rgba(c)) for t, c in stops]
        return ("affine", (*geom, stops), matrix)

    def ellipse(self, x, y, rx, ry):
        if rx <= 0 or ry <= 0:
            return []
        return _chain(g._arc(x, y, rx, ry, 0, 1, self.zoom)) + [("Z",)]

    def path(self, segs, fill=None, stroke=None, width=1., cap=5, alpha=1., matrix=None):
        from . import render
        if not segs:
            return
        matrix = self.matrix if matrix is None else matrix
        scale = render.mscale(matrix)
        if not scale:
            return
        count = sum(len(seg)-1 for seg in segs)
        if self.charge and not self.charge(count + 1):
            raise StyleLimit("Line style exceeds drawing budget.")
        if self.animated:
            self.budget.add_animation(vertices=count)
        # Units already count as one shape each; charge the actual path count
        # separately at the end of the expansion.
        g._limit("shapes per picture", self.budget.shapes + len(self.paths) + 1 - self.units, 100000)
        alpha = max(0., min(1., number(alpha)))
        self.paths.append((render.tf_segs(matrix, segs), self.paint(fill, matrix, alpha),
                           self.paint(stroke, matrix, alpha), number(width)*scale, integer(cap)))


def _rail(sp, d, a, b, zoom):
    if b <= a:
        return []
    section = _section(sp, a, b)
    return g.offset_curve(section, d, zoom).points


def _paint(spec, env, cell):
    if spec is None or isinstance(spec, str):
        return ev(spec, env) if spec is not None else None
    (kind, grad), = spec.items()
    def point(key):
        x, y = grad[key]
        return number(ev(x, env)), number(ev(y, env))
    stops = [(number(ev(t, env)), ev(c, env)) for t, c in grad["stops"]]
    if not stops or not 0 <= stops[0][0] <= stops[-1][0] <= 1 or any(
            a[0] > b[0] for a, b in zip(stops, stops[1:])):
        raise InvalidRecipe("invalid gradient stops")
    if kind == "linear":
        return ("lin", point("p0"), point("p1"), stops)
    if kind == "radial":
        c = point("c")
        return ("focal", c, number(ev(grad["r"], env)), point("f") if "f" in grad else c, stops)
    if kind == "across" and cell:
        mid = (cell.a + cell.b)/2
        return ("lin", cell.spine.point(mid, cell.d0), cell.spine.point(mid, cell.d1), stops)
    raise InvalidRecipe("invalid gradient")


def _rail_stroke(draw, spec, env, spine, anchor, lo, hi, mv):
    def value(key, default):
        return number(ev(spec.get(key, default), env))

    a, b = anchor + value("start", 0), anchor + value("end", spine.length)
    if b <= a:
        return
    width = value("w", 1)
    if width <= 0:
        return
    step = value("step", 8)
    if step <= 0:
        raise InvalidRecipe("rail step must be positive")

    def displacement(s):
        local = dict(env, t=s, u=(s-a)/(b-a), mv=mv)
        if "sample" in spec:
            local = _bindings(local, spec["sample"])
        return number(ev(spec["d"], local))

    # Unwrap the clipped interval at a ring seam and retain the original phase.
    ranges = [(lo, hi)]
    if spine.closed:
        first, last = floor(a/spine.length), ceil(b/spine.length)
        g._limit("rail turns", last-first, g.MAX_UNITS)
        ranges = ((lo+i*spine.length, hi+i*spine.length) for i in range(first, last))
    for left, right in ranges:
        start, end = max(a, left), min(b, right)
        if end <= start:
            continue
        local_start = start-left+lo
        local_end = min(spine.length, end-left+lo)
        if local_end <= local_start:
            continue
        if spine.corners:
            section = _section(spine, local_start, local_end)
            rail = g.offset_curve(section, lambda s: displacement(s+start), draw.zoom)
            segs = _poly(rail.points)
        else:
            segs = _chain(_fit(lambda s: spine.point(s, displacement(s)), start, end, step, draw.zoom))
        draw.path(segs, stroke=ev(spec["stroke"], env), width=width, cap=spec.get("cap", 4),
                  alpha=value("alpha", 1))


def _bindings(env, bindings):
    local = env.copy()
    for name, value in bindings.items():
        local[name] = ev(value, local)
    return local


def _layers(draw, layers, env, matrix, cell=None, rail=None):
    from . import render
    for layer in layers:
        def val(key, default=None):
            return number(ev(layer.get(key, default), env))
        if not val("when", 1):
            continue
        if layer.get("shape") == "rail" and rail:
            _rail_stroke(draw, layer, env, *rail)
            continue
        if "group" in layer:
            group = layer["group"]
            x, y = (number(ev(n, env)) for n in group.get("translate", (0, 0)))
            turns = number(ev(group.get("rotate", 0), env))/360
            c, s = (g.cos_turn(turns), g.sin_turn(turns)) if turns else (1., 0.)
            sx, sy = (number(ev(n, env)) for n in group.get("scale", (1, 1)))
            parent = matrix
            if rail and ("shift" in group or "offset" in group):
                spine, anchor, *_ = rail
                anchor += number(ev(group.get("shift", 0), env))
                offset = number(ev(group.get("offset", 0), env))
                px, py, tx, ty = spine.at(anchor)
                parent = render.mul(draw.matrix, (tx, ty, -ty, tx, px-ty*offset, py+tx*offset))
            origin = render.mul(parent, (1, 0, 0, 1, x, y))
            if group.get("rot") == "fixed":
                origin = (*draw.matrix[:4], *origin[4:])
            transform = (c*sx, s*sx, -s*sy, c*sy, 0, 0)
            local = _bindings(env, layer["let"]) if "let" in layer else env
            children = layer["layers"]
            if layer.get("sort"):
                children = sorted(children, key=lambda item: number(ev(item.get("order", 0), local)))
            _layers(draw, children, local, render.mul(origin, transform), cell, rail)
            continue
        shape = layer["shape"]
        fill = _paint(layer.get("fill"), env, cell)
        stroke = ev(layer["stroke"], env) if layer.get("stroke") is not None else None
        cap = layer.get("cap", 1 if shape in ("line", "polyline") else 5)
        style = dict(fill=fill, stroke=stroke, width=val("w", 1), cap=cap,
                     alpha=val("alpha", 1), matrix=matrix)
        if shape in ("circle", "ellipse"):
            rx, ry = (val("r"),)*2 if shape == "circle" else (val("rx"), val("ry"))
            segs = draw.ellipse(val("x"), val("y"), rx, ry)
        elif shape == "rect":
            rect = g.rect(val("x"), val("y"), val("w2"), val("h"), val("r", 0), draw.zoom)
            segs = _chain(rect.cubics) + [("Z",)] if rect.cubics else []
        elif shape == "line":
            segs = _poly([(val("x1"), val("y1")), (val("x2"), val("y2"))])
            style["fill"] = None
        elif shape == "polyline":
            segs = _poly([(number(ev(x, env)), number(ev(y, env))) for x, y in layer["pts"]])
            style["fill"] = None
        elif shape == "spine_line" and rail:
            spine, anchor, *_ = rail
            points = []
            for point in layer["pts"]:
                a, x, y = (number(ev(value, env)) for value in point)
                px, py, tx, ty = spine.at(anchor + a)
                points.append((px + x*tx - y*ty, py + x*ty + y*tx))
            segs = _poly(points)
            style.update(fill=None, matrix=draw.matrix)
        elif shape == "path":
            segs = []
            for cmd, *args in layer["path"]:
                if len(args) != {"M": 2, "L": 2, "C": 6, "Z": 0}[cmd]:
                    raise InvalidRecipe("invalid path command")
                pts = [(number(ev(x, env)), number(ev(y, env))) for x, y in zip(args[::2], args[1::2])]
                segs.append((cmd, *pts))
            if not segs or segs[0][0] != "M":
                raise InvalidRecipe("path must start with M")
        elif cell and shape == "cell":
            left, right = (_rail(cell.spine, d, cell.a, cell.b, draw.zoom) for d in (cell.d0, cell.d1))
            segs = _poly(left + right[::-1], True)
        elif cell and shape == "cell_edge":
            inset = val("in")
            segs = _poly(_rail(cell.spine, cell.d0 + val("d"), cell.a+inset, cell.b-inset, draw.zoom))
            style.update(fill=None, cap=4)
        elif cell and shape == "speckle":
            n = integer(val("n"))
            g._limit("speckles per cell", n, g.MAX_UNITS)
            for _ in range(n):
                s = cell.a + next(cell.random)*(cell.b-cell.a)
                d = cell.d0 + next(cell.random)*(cell.d1-cell.d0)
                draw.path(draw.ellipse(*cell.spine.point(s, d), val("r"), val("r")), **style)
            continue
        else:
            raise InvalidRecipe(f"unsupported layer {shape}")
        draw.path(segs, **style)


def _fit(fn, a, b, step, zoom):
    """Fit a parametric interval with one-sided derivatives at the ends."""
    n = max(1, ceil(abs(b-a)/step))
    g._limit("fit intervals", n, g.MAX_SAMPLES)
    lo, hi = min(a, b), max(a, b)
    def slope(t):
        x, y = max(lo, t-.001), min(hi, t+.001)
        return g.mul(g.sub(fn(y), fn(x)), 1/(y-x))
    if hi == lo:
        return []
    knots = [lo + (hi-lo)*i/n for i in range(n)] + [hi]
    cs = g.fit_curve(fn, slope, knots, zoom)
    return cs if a < b else [c[::-1] for c in reversed(cs)]


def _chain(cs):
    return [("M", cs[0][0]), *(("C", *c[1:]) for c in cs)] if cs else []


# Ordered crossings of the normalized overhand curve in its three-piece
# parameter. The shape scales uniformly, so these do not depend on size.
_OVER = (.8029468670, 1.1091441463, 1.4776729484, 1.8461913373)


def _overhand(size):
    half = 2.05*size
    scale = size/2.6
    t0, eps = 1.445, .30
    def body(t):
        return (-scale*(g.sin_turn(t/tau) + 2*g.sin_turn(2*t/tau)),
                scale*.62*(g.cos_turn(t/tau) - 2*g.cos_turn(2*t/tau)))
    baseline = body(t0)[1]
    def arc(t):
        x, y = body(t)
        return x, y-baseline
    a, b = t0+eps, t0+tau-eps
    h = half*.55
    def handle(t):
        return g.mul(g.unit(g.sub(arc(t+.0001), arc(t-.0001))), h)
    entry = ((-half, 0.), (-half+h, 0.), g.sub(arc(a), handle(a)), arc(a))
    exit_ = (arc(b), g.add(arc(b), handle(b)), (half-h, 0.), (half, 0.))
    def curve(u):
        if u <= 1:
            return g.bezier(entry, u)
        if u <= 2:
            return arc(a+(u-1)*(tau-2*eps))
        return g.bezier(exit_, u-2)
    return curve, half


def _warp_point(sp):
    """Blend each corner's miter correction over its incident cubic arms."""
    if not sp.corners:
        return sp.point
    corrections = {}
    for index, c in enumerate(sp.cubics):
        start = sp.ends[index-1] if index else 0.
        end = sp.ends[index]
        left = sp.miter_normal(start)
        right = sp.miter_normal(end)
        corrections[index] = (start, end, g.sub(left, g.right(g.tangent(c, 0))),
                               g.sub(right, g.right(g.tangent(c, 1))))
    def point(s, d):
        s = s % sp.length if sp.closed else max(0., min(s, sp.length))
        i, t = sp._locate(s)
        a, b, left, right = corrections[i]
        normal = g.add(g.right(g.tangent(sp.cubics[i], t)), g.lerp(left, right, (s-a)/(b-a)))
        return g.add(g.bezier(sp.cubics[i], t), g.mul(normal, d))
    return point


def _knotted(sp, size, positions, alternate, zoom):
    if size <= 0 or not positions:
        return sp, []
    curve, half = _overhand(size)
    warp = _warp_point(sp)
    cs, marks = [], []
    # Crossing distances in the local knot, on the reference 300-chord table.
    samples = [curve(i/100) for i in range(301)]
    arc = [0.]
    for left, right in zip(samples, samples[1:]):
        arc.append(arc[-1] + g.length(g.sub(right, left)))
    seam = positions[0][1]-half if sp.closed else 0.
    cur = seam
    for k, s in positions:
        if not sp.closed and not (0 < s-half and s+half < sp.length):
            continue
        flip = -1 if alternate and k % 2 else 1
        # Wide adjacent knots have a returning tail between them.
        cs.extend(_fit(sp.point, cur, s-half, 12, zoom))
        start = len(cs)
        def warped(u):
            x, y = curve(u)
            return warp(s+x, y*flip)
        for a, b in ((0., 1.), (1., 2.), (2., 3.)):
            cs.extend(_fit(warped, a, b, .5, max(zoom, 5)))
        marks.append((start, flip))
        cur = s+half
        g._limit("knot cubics", len(cs), g.MAX_SAMPLES)
    if not marks:
        return sp, []
    cs.extend(_fit(sp.point, cur, seam+sp.length, 12, zoom))
    comp = g.Spine(cs, sp.closed)
    distances = [0., *comp.ends]
    return comp, [(distances[i], distances[i]+arc[-1],
                   [distances[i]+arc[round(100*u)] for u in _OVER], flip)
                  for i, flip in marks]


def _strand(draw, point, a, b, offset, width, ramp, front, pitch, phase, amplitude):
    # All seven tube layers share the same longitudinal samples. Bound the
    # chord error of both outer offsets before accepting an interval.
    inner = width-2*max(.25, width*.1)
    layers = [(0., width, ramp[0])]
    for i in range(6):
        t = i/5
        w = max(.05, inner*(1-.84*t))
        shade = 3*t
        j = min(2, int(shade))
        layers.append((-(inner-w)*.31, w, mix(ramp[1+j], ramp[2+j], shade-j)))

    def sample(s):
        x, y, tx, ty = point(s)
        d = offset(s)
        return (x-ty*d, y+tx*d), (-ty, tx)

    def at(frame, d):
        return g.add(frame[0], g.mul(frame[1], d))

    last = sample(b)
    frames = [sample(a)]
    tolerance = g.tolerance(draw.zoom)*.5
    def visit(lo, hi, left, right, depth):
        mid = (lo+hi)/2
        centre = sample(mid)
        if depth < 18 and any(g.length(g.sub(at(centre, d), g.lerp(at(left, d), at(right, d), .5))) > tolerance
                              for d in (0., layers[-1][0])):
            visit(lo, mid, left, centre, depth+1)
            visit(mid, hi, centre, right, depth+1)
        else:
            g._limit("strand vertices", len(frames)+1, g.MAX_SAMPLES)
            frames.append(right)
    # A half sine may have an inflection at its midpoint.
    mid = (a+b)/2
    centre = sample(mid)
    visit(a, mid, frames[0], centre, 0)
    visit(mid, b, centre, last, 0)
    for d, w, col in layers:
        draw.path(_poly([at(f, d) for f in frames]), stroke=col, width=w)
    if front:
        gap = width*.5
        count = max(0, ceil((b-a-gap*.9)/gap))
        g._limit("rope grooves", count, g.MAX_SAMPLES)
        for i in range(count):
            s = a+gap*(.6+i)
            slope = amplitude*tau/pitch*g.cos_turn(phase(s))
            dx = gap*.9/sqrt(slope*slope+1)
            d = offset(s)
            points = []
            for sign in (-1, 1):
                x, y, tx, ty = point(s+sign*dx*slope)
                points.append((x-ty*(d+sign*dx), y+tx*(d+sign*dx)))
            draw.path(_poly(points), stroke=ramp[0], width=.26, cap=4, alpha=.5)


def _rope(draw, sp, ramp, width, pitch, mv, knots, size, amplitude=None):
    if width <= 0 or pitch <= 0:
        return
    mv %= pitch
    point = lru_cache(maxsize=16384)(sp.at)
    sw = width/1.85
    if amplitude is None:
        amplitude = (width-sw)/2
    def strands(start, end):
        for front in (False, True):
            for j in range(3):
                for k, origin, lo, hi in g.cycle_spans(end-start, pitch/2, 2*j/3-.5, mv-start):
                    if (k % 2 == 1) != front or hi-lo <= .001:
                        continue
                    def phase(s):
                        return (s-mv)/pitch+j/3
                    _strand(draw, point, start+lo, start+hi, lambda s: amplitude*g.sin_turn(phase(s)),
                            sw, ramp, front, pitch, phase, amplitude)
    for a, b, _, flip in knots:
        x, y = sp.point((a+b)/2, -flip*size*.55)
        center, r = (x+.4, y+.6), size*1.1
        draw.path(draw.ellipse(*center, r, r), fill=("rad", center, r, [(0, "#00000040"), (1, "#00000000")]))
    strands(0., sp.length)
    for a, b, crossings, _ in knots:
        for s in crossings:
            lo, hi = max(a, s-width*1.15), min(b, s+width*1.15)
            draw.path(_chain(_section(sp, lo, hi).cubics), stroke="#000000", width=width+1, alpha=.30)
            strands(max(0., a-1, s-width), min(sp.length, b+1, s+width))


def _stripes(draw, sp, spec, env, lo, hi, phase, mv, nofit):
    """Sweep a diagonal strip, clipping its ends in distance/offset space."""
    every, dx, d0, d1, width = (number(ev(spec[key], env)) for key in ("every", "dx", "d0", "d1", "w"))
    period = g.fitted_period(sp.length, every, sp.closed, nofit)
    if period <= 0 or width <= 0 or d0 == d1:
        return
    # Width is perpendicular to the diagonal in the unwarped plane.
    half = width * sqrt(1 + (dx/(d1-d0))**2) / 2
    reach = abs(dx) + half
    fill = ev(spec["fill"], env)
    alpha = number(ev(spec.get("alpha", 1), env))
    point = _warp_point(sp)

    def clip(poly, boundary, sign):
        result = []
        a = poly[-1]
        for b in poly:
            inside_a, inside_b = sign*(a[0]-boundary) >= 0, sign*(b[0]-boundary) >= 0
            if inside_a != inside_b:
                f = (boundary-a[0])/(b[0]-a[0])
                result.append((boundary, a[1]+(b[1]-a[1])*f))
            if inside_b:
                result.append(b)
            a = b
        return result

    shift = number(ev(spec.get("shift", 0), env))
    spans = g.cycle_spans(hi-lo+2*reach, period, -phase, mv+shift+reach-lo)
    for _, origin, _, _ in spans:
        a = origin+lo-reach
        b = a+dx
        poly = clip([(a-half, d0), (a+half, d0), (b+half, d1), (b-half, d1)], lo, 1)
        poly = clip(poly, hi, -1) if poly else []
        if len(poly) < 3:
            continue
        draw.add_units(1)
        segs = []
        for (x, y), (x1, y1) in zip(poly, poly[1:]+poly[:1]):
            if (x, y) != (x1, y1):
                curve = _fit(lambda t: point(x+(x1-x)*t, y+(y1-y)*t), 0., 1.,
                             min(1., 8/max(8., abs(x1-x))), draw.zoom)
                segs.extend(_chain(curve)[int(bool(segs)):])
        if segs:
            draw.path(segs+[("Z",)], fill=fill, alpha=alpha)


def _expand(draw, sp, rec, env, seed, phase, mv, nofit, palette, lo, hi):
    from . import render
    def positions(every):
        return g.placements(sp, every, phase, mv, centered=True, nofit=nofit)

    def unit_env(k, index, row=0):
        rng = (v / 4294967296. for v in g.unit_stream(seed, rec["kind"], index))
        draws = [next(rng) for _ in range(4)]
        local = dict(env, k=k, j=draws[0]*2-1, row=row)
        local.update((f"r{i}", value) for i, value in enumerate(draws, 1))
        for role, name in rec.get("cycles", {}).items():
            index = k
            if isinstance(name, dict):
                index = integer(ev(name.get("index", "k"), local))
                name = name["lib"]
            cycle = CYCLES[name]
            i = index % len(cycle)
            base = RAMPS[cycle[i]] if cycle[i] in RAMPS else ramp_from(cycle[i])
            local[role] = _slots(f"{name}.{i}", base, palette)
        return local, chain(draws[1:], rng)

    def carrier(cr):
        def val(key):
            return number(ev(cr[key], env))
        kind = cr["type"]
        if kind == "stroke":
            _rail_stroke(draw, cr, env, sp, 0, lo, hi, mv)
        elif kind == "ribbon":
            step = val("step")
            if step <= 0:
                raise InvalidRecipe("ribbon step must be positive")
            point = _warp_point(sp)
            def edge(key):
                return _fit(lambda t: point(t, number(ev(cr[key], dict(env, t=t)))),
                            lo, hi, step, draw.zoom)
            top, bottom = edge("d0"), edge("d1")
            reverse = [tuple(reversed(c)) for c in reversed(bottom)]
            cell = Cell(sp, lo, hi, *(number(ev(d, env)) for d in cr["gradient"]), None)
            paint = _paint({"across": {"stops": cr["stops"]}}, env, cell)
            draw.path(_chain(top) + [("L", reverse[0][0])] + _chain(reverse)[1:] + [("Z",)], fill=paint)
        elif kind == "stripe":
            _stripes(draw, sp, cr, env, lo, hi, phase, mv, nofit)
        elif kind == "band":
            pts = [_rail(sp, val(key), lo, hi, draw.zoom) for key in ("d0", "d1")]
            draw.path(_poly(pts[0]+pts[1][::-1], True), fill=ev(cr["fill"], env), alpha=number(ev(cr.get("alpha", 1), env)))
        elif kind == "edges":
            for d in cr["d"]:
                draw.path(_poly(_rail(sp, number(ev(d, env)), lo, hi, draw.zoom)),
                          stroke=ev(cr["stroke"], env), width=val("w"), cap=4)
        elif kind == "sag":
            supports = [s for _, s in positions(env["S"])]
            anchors = set(supports)
            pts = sorted({0., *anchors, sp.length})
            w, depth, ramp = val("w"), val("depth"), env[cr["ramp"]]
            for a, b in zip(pts, pts[1:]):
                both = a in anchors and b in anchors
                if sp.closed and supports and not both:
                    a = supports[-1]-sp.length if a == 0 else a
                    b = supports[0]+sp.length if b == sp.length else b
                    both = True
                start, end = max(lo, a), min(hi, b)
                if end <= start:
                    continue
                for off, col, width, alpha in ((0, ramp[1], w, 1), (-w*.25, ramp[3], w*.3, .7)):
                    def displacement(s):
                        u = (s-a)/(b-a)
                        return off + (depth*4*u*(1-u) if both else 0)
                    if sp.corners:
                        section = _section(sp, start, end)
                        rail = g.offset_curve(section, lambda t: displacement(t+start), draw.zoom)
                        segs = _poly(rail.points)
                    else:
                        def sag(s):
                            return sp.point(s, displacement(s))
                        segs = _chain(_fit(sag, start, end, 8, draw.zoom))
                    draw.path(segs, stroke=col, width=width, alpha=alpha)
        elif kind == "rope3":
            body = _section(sp, lo, hi)
            knots, size = [], 0.
            detours = rec.get("detours", [])
            if detours:
                detour, = detours
                if detour["curve"] != "overhand":
                    raise InvalidRecipe("unknown detour")
                size = number(ev(detour["size"], env))
                pos = [(k, s-lo) for k, s in positions(number(ev(detour["every"], env)))]
                draw.add_units(len(pos))
                body, knots = _knotted(body, size, pos, detour.get("alternate", False), draw.zoom)
            pitch = val("pitch")
            shift = val("phase")*pitch if "phase" in cr else 0.
            _rope(draw, body, env[cr["ramp"]], val("w"), pitch, mv-lo+shift, knots, size,
                  val("amplitude") if "amplitude" in cr else None)
        else:
            raise InvalidRecipe("unknown carrier")

    period = g.fitted_period(sp.length, env["S"], sp.closed, nofit)
    centre = period/2
    if period and not sp.closed:
        centre = (sp.length - (max(1, floor(sp.length/period))-1)*period)/2
    env.update(L=sp.length, mv=mv, phase=phase, period=period, origin=centre+phase*period+mv)
    env = _bindings(env, rec.get("let", {}))

    def rigid_units(u, every, row):
        base = dict(env, row=row)
        period = g.fitted_period(sp.length, every, sp.closed, nofit)
        def environment(k, s, next_visible=False):
            local, _ = unit_env(k, k, row)
            local.update(s=s, period=period, next_visible=int(next_visible))
            return _bindings(local, u["let"]) if "let" in u else local

        def place(s, local):
            anchor = s + number(ev(u.get("shift", 0), local))
            x, y, tx, ty = sp.at(anchor)
            offset = number(ev(u.get("offset", 0), local))
            x, y = x-ty*offset, y+tx*offset
            if u.get("rot") == "fixed":
                tx, ty = 1., 0.
            matrix = render.mul(draw.matrix, (tx, ty, -ty, tx, x, y))
            _layers(draw, u["layers"], local, matrix, rail=(sp, s, lo, hi, mv))

        if "at" in u:
            draw.add_units(1)
            s = number(ev(u["at"], base))
            if lo <= s <= hi:
                place(s, environment(0, s))
        elif "advance" in u:
            s = number(ev(u.get("from", 0), base))
            end = number(ev(u.get("until", "L"), base))
            k = 0
            while s < end:
                draw.add_units(1)
                local = environment(k, s)
                advance = number(ev(u["advance"], local))
                if advance <= 0:
                    raise InvalidRecipe("advance must be positive")
                if s <= hi and s+advance >= lo:
                    place(s, local)
                s += advance
                k += 1
        else:
            pos = g.placements(sp, every, phase + number(ev(u.get("phase", 0), base)),
                               mv, centered=True, nofit=nofit)
            draw.add_units(len(pos))
            visible = {k for k, s in pos if lo <= s <= hi}
            wrap = sp.closed and not nofit and lo == 0 and hi == sp.length
            for k, s in pos:
                if k in visible:
                    place(s, environment(k, s, k+1 in visible or wrap))

    for cr in rec.get("carrier", []):
        carrier(cr)
    for u in rec.get("units", []):
        every = number(ev(u.get("every", "S"), env))
        space = u.get("space", "rigid")
        if space == "rigid":
            rows = integer(ev(u.get("rows", 1), env))
            if not 1 <= rows <= g.MAX_UNITS:
                raise InvalidRecipe("invalid row count")
            for row in range(rows):
                rigid_units(u, every, row)
        elif space == "warp":
            rows = integer(u["rows"])
            if not 1 <= rows <= g.MAX_UNITS:
                raise InvalidRecipe("invalid row count")
            d0, d1, gap = (number(ev(u[key], env)) for key in ("d0", "d1", "gap"))
            period = g.fitted_period(sp.length, every, sp.closed, nofit)
            height = (d1-d0)/rows
            for row in range(rows):
                top = d0+row*height+gap/2
                stagger = number(u["stagger"]) if row % 2 else 0.
                for k, origin, _, _ in g.cycle_spans(sp.length, period, -phase-stagger, mv):
                    a, b = max(lo, origin+gap/2), min(hi, origin+period-gap/2)
                    if b-a < .6 or height <= gap:
                        continue
                    draw.add_units(1)
                    env_k, rng = unit_env(k, k*rows+row)
                    env_k = _bindings(env_k, u["let"]) if "let" in u else env_k
                    cell = Cell(sp, a, b, top, top+height-gap, rng)
                    _layers(draw, u["layers"], env_k, draw.matrix, cell)
        else:
            raise InvalidRecipe("unknown placement")
    for cr in rec.get("carrier_top", []):
        carrier(cr)


def draw_recipe(spine, rec, fields=None, width=1., zoom=1., *, matrix=(1, 0, 0, 1, 0, 0),
                seconds=0., track=None, line=(0, 0, 0, 255), authored=False,
                palette=None, budget=None, charge=None, insets=(0., 0.)):
    """Return staged (segments, fill, stroke, transformed width, capjoin) draws.

    fields uses SSTYLE wire units. A caller rendering several subpaths stages
    their paths and budget together, then commits the entire shape.
    """
    fields = fields or {}
    try:
        if type(rec["v"]) is not int or rec["v"] != 1 or rec["tier"] != "recipe" or not any(
                rec.get(key) for key in ("units", "carrier", "carrier_top")):
            raise InvalidRecipe("unsupported entry")
        ctl = rec["controls"].copy()
        params = fields.get("params", {})
        for key in ("PS", "PP", "SD", "GAP"):
            if key in params:
                ctl[key] = params[key] if key == "SD" else params[key]/2
        if "geometry" in fields and "PP" not in params:
            ctl["PP"] = fields["geometry"][1]/2
        flags, *start = fields.get("closed", (0,))
        sp = spine.travel(flags & 1, start[0] if start else 0)
        lo, hi = insets[0], sp.length-insets[1]
        if hi <= lo:
            return []
        env = dict(W=number(width), P=number(ctl.get("PS", 1)), S=number(ctl.get("PP", 1)),
                   GAP=number(ctl.get("GAP", 1)), SD=integer(ctl.get("SD", 0)), KIND=rec["kind"])
        mono = (KINDS[rec["kind"]]["default_colour_mode"] == "mono") != bool(params.get("CM"))
        palette = {} if mono else (palette or {})
        for name, spec in rec.get("ramps", {}).items():
            lib = spec["lib"] if isinstance(spec, dict) else spec
            ramp = RAMPS[lib]
            if isinstance(spec, dict) and spec.get("accent"):
                if authored and not mono:
                    env[name] = ramp_from(_hex(line[:3]))
                    continue
                base = _hex(palette[f"{lib}.base"]) if f"{lib}.base" in palette else ramp[2]
                ramp = ramp_from(base)
            env[name] = _slots(lib, ramp, palette)
        nofit = bool(flags & 2)
        mv = g.motion(fields.get("motion", 0), g.frame_time(seconds), animate=bool(seconds),
                      period=g.fitted_period(sp.length, env["S"], sp.closed, nofit),
                      cycles=KINDS[rec["kind"]]["motion_unit"] == "cyc/s",
                      ac=fields.get("ac", 0), track=track).mv
        draw = Drawing(matrix, zoom, line, mono, budget or g.PictureBudget(), charge,
                       seconds and (fields.get("motion") or track is not None))
        _expand(draw, sp, rec, env, integer(ctl.get("SD", 0)), params.get("PH", 0)/256,
                mv, nofit, palette, lo, hi)
        draw.budget.shapes += max(0, len(draw.paths)-draw.units)
        return draw.paths
    except (StyleLimit, InvalidRecipe):
        raise
    except (ValueError, TypeError, ArithmeticError, LookupError, AttributeError, RecursionError) as exc:
        raise InvalidRecipe("unreadable entry") from exc
