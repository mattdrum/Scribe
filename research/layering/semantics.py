"""Phase 1c research: typed semantic model lowered to an inert SVG display list.

Examples are fictional, constructed IR; this module neither defines nor decodes
wire bytes. This is not a general-purpose SVG, TeX, weather or map parser.

Member contract: samples() -> tuple[Scene, ...]; Scene.key/title/fields/ops/requires.
render(scene, installed_tables=(), known_semantics=True) -> (ladder rung, SVG).
python semantics.py OUTPUT_DIR materializes full and generic sample goldens.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
from html import escape
from pathlib import Path
import sys
import textwrap


@dataclass(frozen=True)
class Value:
    kind: str
    data: object


@dataclass(frozen=True)
class Scene:
    key: str
    title: str
    fields: tuple
    ops: tuple = ()
    requires: tuple = ()
    alt: str = ""
    media_summary: str = ""


def V(kind, *args):
    return Value(kind, args[0] if len(args) == 1 else args)


def F(label, kind, *args):
    return label, V(kind, *args)


def fixed(q):
    q = Fraction(q)
    sign = "-" if q < 0 else ""
    q = abs(q)
    for digits in range(7):
        scaled = q * 10**digits
        if scaled.denominator == 1:
            i = scaled.numerator
            if digits == 0:
                return sign + str(i)
            return f"{sign}{i // 10**digits}.{i % 10**digits:0{digits}d}"
    return sign + f"{q.numerator}/{q.denominator}"


def describe(v):
    d = v.data
    if v.kind in ("text", "ident"):
        return d
    if v.kind == "number":
        q, unit = d
        return fixed(q) + (f" unit#{unit}" if type(unit) is int else ((" " + unit) if unit else ""))
    if v.kind == "position":
        lat, lon, grid = d
        return f"{fixed(lat)}°, {fixed(lon)}°" + (f" ({grid})" if grid else "")
    if v.kind == "time":
        return datetime.fromtimestamp(d, timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
    if v.kind == "duration":
        return f"{d} s"
    if v.kind == "enum":
        return f"code {d}"
    if v.kind == "reference":
        return "ref " + d.hex()
    if v.kind == "list":
        return "; ".join(describe(x) for x in d)
    if v.kind == "table":
        return " / ".join(" · ".join(describe(x) for x in row) for row in d)
    return "[uninterpreted field]"


# L1-like operations only: text, line, stroke path, fill polygon, rectangle.
# All layout rectangles/labels are created at display time, not put on the wire.
def note(x, y, value, size=14):
    return ("text", x, y, size, value)


def line(x, y, a, b):
    return ("line", x, y, a, b)


def box(x, y, w, h):
    return ("rect", x, y, w, h)


def path(points):
    return ("polyline", tuple(points))


def poly(points):
    return ("polygon", tuple(points))


def table_ops(fields, top=50):
    out = []
    for label, v in fields:
        lines = textwrap.wrap(describe(v), width=57, break_long_words=True) or [""]
        out.append(note(16, top, label))
        for i, content in enumerate(lines):
            out.append(note(175, top, content))
            top += 18
        out.append(line(18, top - 10, 607, top - 10))
    return tuple(out)


def _xy(points):
    return " ".join(f"{a},{b}" for a, b in points)


def _draw(op):
    t, *a = op
    if t == "text":
        x, y, size, value = a
        # Control characters are represented as visible escapes, not interpreted.
        value = "".join(c if ord(c) >= 32 else f"\\u{ord(c):04X}" for c in value)
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="#101820">{escape(value)}</text>'
    if t == "line":
        x, y, x2, y2 = a
        return f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" />'
    if t == "rect":
        x, y, w, h = a
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#eaf1f6" />'
    if t in ("polyline", "polygon"):
        fill = "#83aac0" if t == "polygon" else "none"
        return f'<{t} points="{_xy(a[0])}" fill="{fill}" />'
    raise ValueError("not a research L1 operation")


def render(scene, installed_tables=(), known_semantics=True):
    """Only a matching semantic table permits the specialized rendering.

    installed_tables entries stand for already validated table identities; this
    mock does not validate table content. Field names are available if known
    locally or carried inline; unnamed values show ordinal only. Reference bytes
    are inert. Opaque media takes the summary rung, never passive playback.
    """
    if known_semantics and not set(scene.requires).issubset(installed_tables):
        rung = 2
        body = (note(16, 46, "Incomplete: semantic table unavailable"),) + table_ops(scene.fields, 67)
    elif known_semantics and scene.ops:
        rung, body = 1, scene.ops
    elif scene.fields:
        rung = 3
        fields = tuple((label or f"Field {i}", v) for i, (label, v) in enumerate(scene.fields, 1))
        if not known_semantics:
            fields = tuple((f"Field {i}", v) for i, (_, v) in enumerate(fields, 1))
        body = table_ops(fields)
    elif scene.media_summary:
        rung, body = 4, (note(16, 50, scene.media_summary),)
    elif scene.alt:
        rung, body = 5, (note(16, 50, scene.alt),)
    else:
        rung, body = 6, (note(16, 50, f"Unsupported object {scene.key}"),)
    title = scene.title if known_semantics else f"Unknown object {scene.key}"
    height = max(178, max((op[2] for op in body if op[0] == "text"), default=50) + 26)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 630 {height}" '
        'role="img" font-family="sans-serif" stroke="#39546b" stroke-width="1">\n'
        f'<title>{escape(title)}</title>\n'
        f'<rect width="630" height="{height}" fill="#ffffff" />\n'
        + "\n".join(_draw(op) for op in (note(16, 24, title, 19),) + body)
        + "\n</svg>\n"
    )
    return rung, svg


def record(key, title, *fields, requires=()):
    return Scene(key, title, fields, table_ops(fields), requires)


def labeled_plot(key, title, label, unit, series, extra=()):
    """Deterministic integer coordinates, regular axis, explicit gap splitting."""
    rows = tuple((V("number", i, ""), V("number", q, unit) if q is not None else V("text", "NA"))
                 for i, q in enumerate(series))
    fields = (F("Quantity", "text", label), F("Series", "table", rows)) + extra
    present = [v for v in series if v is not None]
    if not present:
        return record(key, title, *fields)
    lo, hi = min(present), max(present)
    ops = [line(43, 125, 274, 125), line(43, 125, 43, 54),
           note(46, 44, f"{label} ({unit})"), note(289, 65, "High: " + fixed(hi)),
           note(289, 85, "Low: " + fixed(lo)), note(43, 146, "Sample index →")]
    group = []
    for i, v in enumerate(series + (None,)):
        if v is None:
            if len(group) > 1:
                ops.append(path(group))
            group = []
        else:
            x = 44 + (i * 220) // max(1, len(series)-1)
            y = 123 - round(65 * Fraction(v-lo, hi-lo)) if lo != hi else 91
            group.append((x,y))
            ops.append(box(x-2, y-2, 4, 4))
    return Scene(key, title, fields, tuple(ops) + table_ops(extra, 173))



def _projection(points):
    """Local equirectangular preview in exact research-grid units; not geodesic."""
    # points are (lat, lon); never reuse old extent between different objects.
    lats, lons = zip(*points)
    low_lat, low_lon = min(lats), min(lons)
    d_lat = max(lats) - low_lat or 1
    d_lon = max(lons) - low_lon or 1
    return tuple((32 + round(282 * Fraction(lon-low_lon, d_lon)),
                  126 - round(74 * Fraction(lat-low_lat, d_lat)))
                 for lat, lon in points)


def map_scene(track, waypoint, when):
    info = F("Track", "table", tuple((V("position", a, b, ""),) for a,b in track))
    wp = F("Waypoint", "position", *waypoint, "")
    *grid, (x,y) = _projection(track + (waypoint,))
    ops = (box(16, 36, 320, 109), path(grid),
           poly(((x-6,y),(x,y-6),(x+6,y),(x,y+6))),
           note(352, 55, "Waypoint: " + describe(wp[1])),
           note(16, 166, "Fictional track · local axes, no basemap"))
    return Scene("maps", "Track and waypoint", (wp, when, info), ops)


def weather_graphic(front, pressure, where):
    plotted = _projection(front)
    ops = [box(16, 37, 343, 102), path(plotted)]
    for (x, y), (a, b) in zip(plotted, plotted[1:]):
        # Non-normative side-of-front marker; exact semantics require a style/
        # orientation rule in the future mapping, not a second wire geometry.
        m, n = (x+a)//2, (y+b)//2
        ops.append(poly(((m-4,n+2),(m,n-7),(m+4,n-2))))
    ops += [note(368, 58, "L " + describe(pressure[1])),
            note(16, 162, "Cold front (local preview)")]
    fields = (F("Feature", "enum", 1), pressure, where,
              F("Front track", "table", tuple((V("position", a, b, ""),) for a,b in front)))
    return Scene("weather-graphics", "Synthetic front and low", fields, tuple(ops))


def fraction_scene(parts, latex):
    a, b, den = parts
    fields = (F("Source", "text", latex),
              F("AST operands", "list", tuple(V("number", q, "") for q in parts)))
    if den == 0:
        return Scene("math", "Fraction", fields, alt="Undefined fraction")
    numerator = f"{a} + {b}"
    end_bar = 61 + 9 * len(numerator)
    ops = (note(16, 64, "x ="), note(63, 55, numerator, 17),
           line(57,60,end_bar,60), note(76, 82, str(den), 17),
           note(end_bar+10, 64, "= " + fixed(Fraction(a+b, den))))
    return Scene("math", "Fraction", fields, ops)


def graph_scene(nodes, edges):
    fields = (F("Nodes", "list", tuple(V("text", n) for n in nodes)),
              F("Edges", "table", tuple((V("text", a), V("text", b)) for a,b in edges)))
    xpos = {n: 24 + i*151 for i,n in enumerate(nodes)}
    ops = []
    for a,b in edges:
        x,z = xpos[a]+100,xpos[b]
        ops += [line(x,69,z,69), poly(((z,69),(z-8,65),(z-8,73)))]
    for n in nodes:
        x = xpos[n]
        ops += [box(x,49,100,40), note(x+10,74,n)]
    return Scene("diagrams", "Dispatch graph", fields, tuple(ops))


def samples():
    p = (Fraction(75, 2), Fraction(-225, 2), "")
    ts = 1767225600
    ident = F("Station", "ident", "N0SIM")
    when = F("At", "time", ts)
    where = F("Position", "position", *p)
    sample_ref = F("Source object", "reference", bytes.fromhex("1234567890abcdef"))
    tri = (F("Patient", "ident", "SIM-P07"), F("Priority", "enum", 2),
           F("Breaths", "number", 27, "/min"), F("Pulse", "number", 112, "/min"),
           F("Capillary refill", "duration", 2), F("Mental status", "text", "Follows prompts"),
           where, when, F("Destination", "text", "Exercise tent"))
    track = tuple((p[0] + Fraction(a,100), p[1] + Fraction(b,100))
                  for a,b in ((1,0),(9,6),(4,15),(16,21),(12,28)))
    front = tuple((p[0] + Fraction(a,100), p[1] + Fraction(b,100))
                  for a,b in ((5,0),(12,5),(9,10),(16,17),(14,26)))
    return (
        record("records", "QSO record (exercise)", ident, when, where,
               F("Frequency", "number", 7078000, "Hz"), F("Mode", "enum", 2), sample_ref),
        map_scene(track, (p[0]+Fraction(7,100),p[1]+Fraction(12,100)), when),
        labeled_plot("charts", "Sample chart", "Delivered units", "count", (0, 3, 5, None, 7, 11)),
        record("forms", "ICS exercise message", F("From", "ident", "N0SIM"),
               F("To", "text", "Exercise desk"), F("Message", "text", "Two kits ready & waiting."),
               when, sample_ref),
        fraction_scene((3,5,2), r"\frac{3+5}{2}"),
        graph_scene(("Intake","Dispatch"), (("Intake","Dispatch"),)),
        labeled_plot("telem-wx", "TELEM weather", "Air temperature", "°C",
                     tuple(map(Fraction, ("8.4","8.0","7.5","8.1"))), (ident, when)),
        labeled_plot("telem-hab", "TELEM HAB exercise", "Altitude", "m",
                     (120,367,852,1050,960), (where, F("Satellites", "number", 8, "count"))),
        labeled_plot("telem-power", "TELEM power", "Voltage", "V",
                     tuple(map(Fraction, ("12.7","12.4","12.1","12.0"))),
                     (F("Battery", "number", 64, "%"),)),
        record("metar", "METAR structural example", F("Station code", "ident", "ZZZZ"),
               when, F("Wind direction", "number", 270, "°"), F("Wind speed", "number", 12, "kt"),
               F("Visibility", "number", 6000, "m"), F("Cloud", "enum", 3),
               F("Temperature", "number", 9, "°C"), F("Dewpoint", "number", 4, "°C"),
               F("Altimeter", "number", 1005, "hPa"), F("Remarks", "text", "SYNTHETIC EXERCISE"),
               requires=("metar-v1",)),
        record("taf", "TAF structural example", F("Station code", "ident", "ZZZZ"), when,
               F("Change groups", "table", (tuple(V("text", x) for x in ("FM","BECMG","TEMPO","PROB")),)),
               F("Text residual", "text", "SYNTHETIC EXERCISE"), requires=("metar-v1",)),
        record("forecast", "Forecast example", when, F("Duration", "duration", 21600),
               F("High", "number", 13, "°C"), F("Low", "number", 6, "°C"),
               F("PoP", "number", 70, "%"), F("Hazard", "enum", 7), where),
        weather_graphic(front, F("Center pressure", "number", 1005, "hPa"), where),
        record("station", "Station profile (exercise)", ident,
               F("Services", "list", (V("enum", 1), V("enum", 7))),
               F("Backup runtime", "duration", 21600), F("Antenna", "text", "Portable dipole"), sample_ref),
        record("aprs", "APRS-like object (exercise)", F("Object", "ident", "SIM-BUOY"),
               F("Owner", "ident", "N0SIM"), where, F("TTL", "duration", 1800),
               F("State", "text", "Live")),
        record("triage", "Triage exercise, not a real patient", *tri, requires=("triage-v1",)),
    )



def legacy_records():
    """A0–A8 representative typed fields; A9/AA are opaque integrity metadata.

    This checks presentation of values after adaptation, not the incumbent
    binary parse, field-by-field conformance, or signature verification.
    """
    stamp = 1767225600
    ident = F("Identifier", "ident", "N0SIM")
    position = F("Position", "position", Fraction(185, 5), Fraction(-561, 5), "")
    records = (
        record("a0-meta", "Metadata", F("Title", "text", "Exercise bulletin"), ident,
               F("Created", "time", stamp), F("Serial", "number", 17, "")),
        record("a1-geo", "Geographic point", position, F("Elevation", "number", 1000, "m"),
               F("Note", "text", "Fictional point")),
        record("a2-grid", "Maidenhead grid", F("Grid", "position", Fraction(1,100),
                                             Fraction(1,100), "JJ00aa")),
        record("a3-aprs", "APRS record", ident, position, F("Symbol", "enum", 17),
               F("Air temperature", "number", 48, "°F"),
               F("Hourly rain", "number", Fraction(4,100), "in")),
        record("a4-vcard", "Contact card", F("Name", "text", "Example Operator"),
               F("Organization", "text", "Fictional Radio Club"), ident),
        record("a5-qso", "Contact log", ident, F("Time", "time", stamp),
               F("Frequency", "number", 7078000, "Hz"), F("Mode code", "enum", 2)),
        record("a6-sched", "Schedule", F("Entries", "table", ((
            V("time", stamp), V("duration", 900), V("text", "Exercise"), ),))),
        labeled_plot("a7-dataset", "Dataset", "Counts", "count", (3,4,8)),
        record("a8-orbit", "Orbit record (exercise; no pass prediction)",
               F("Object", "ident", "SIM-ORB"), F("Inclination", "number", Fraction(515,10), "°"),
               F("Eccentricity", "number", Fraction(41,100000), ""),
               F("Mean motion", "number", Fraction(154,10), "rev/day")),
        Scene("a9-hash", "Checksum", (), media_summary="Integrity metadata: hash; no trust inferred"),
        Scene("aa-sig", "Signature", (), media_summary="Signature metadata; not verified"),
    )
    return records


def write_goldens(output):
    output.mkdir(parents=True, exist_ok=True)
    for scene in samples():
        for name, result in (
            ("full", render(scene, scene.requires)),
            ("generic", render(scene, known_semantics=False)),
            ("no-table", render(scene)),
        ):
            if name == "no-table" and not scene.requires:
                continue
            rung, svg = result
            (output / f"{scene.key}-{name}-r{rung}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python semantics.py OUTPUT_DIR")
    write_goldens(Path(sys.argv[1]))
