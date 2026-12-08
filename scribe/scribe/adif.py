"""ADIF log -> SCRIBE "QSO report" card.

Reads an ADIF 3 log (Ham2K Portable Logger and other loggers export this) and builds a map card:

* one V1 ``QSO`` record (r chunk) per logged contact, with the ADIF fields the V1 key table carries;
  ``GRIDSQUARE`` is the packed Maidenhead value (``records.grid_int``);
* a ``GRID`` record with the packed Maidenhead value of the logging station (``MY_GRIDSQUARE``);
* a line on the built-in land basemap from the station to the centre of each contact's grid square,
  coloured by band (or by mode), with the map auto-zoomed to fit;
* a header naming the station and its activation or park, a legend with per-band or per-mode counts,
  and a callsign label at each contact.

Callsign labels: V1 has no label-box op (the LBOX family is only a proposal), so labels are plain
map text (``MTEXT``: halo, receiver-side collision avoidance). ``labels="box"`` draws a coloured rounded box with ordinary
rectangle and text ops behind ``--labels box`` so the card can switch to LBOX later.
"""
from __future__ import annotations

import datetime as dt
import math
import re
from collections import Counter, OrderedDict
from dataclasses import dataclass, field

from . import maps as M
from . import records as RC
from .builder import Builder
from .maps import MapBuilder
from .textlayout import advance

GRID_RE = re.compile(r"[A-R]{2}(?:[0-9]{2}(?:[A-X]{2}(?:[0-9]{2})?)?)?", re.ASCII | re.I)
FIELD_RE = re.compile(r"<([^:>]+)(?::(\d+)(?::[^>]*)?)?>", re.ASCII)

# ADIF band names -> (low MHz, high MHz) from the ADIF band enumeration (HF/VHF/UHF subset + LF/MF).
BANDS = [
    ("2190m", 0.1357, 0.1378), ("630m", 0.472, 0.479), ("560m", 0.501, 0.504), ("160m", 1.8, 2.0),
    ("80m", 3.5, 4.0), ("60m", 5.06, 5.45), ("40m", 7.0, 7.3), ("30m", 10.1, 10.15),
    ("20m", 14.0, 14.35), ("17m", 18.068, 18.168), ("15m", 21.0, 21.45), ("12m", 24.89, 24.99),
    ("10m", 28.0, 29.7), ("8m", 40.0, 45.0), ("6m", 50.0, 54.0), ("4m", 70.0, 71.0),
    ("2m", 144.0, 148.0), ("1.25m", 222.0, 225.0), ("70cm", 420.0, 450.0), ("33cm", 902.0, 928.0),
    ("23cm", 1240.0, 1300.0),
]
BAND_ORDER = {name: i for i, (name, _lo, _hi) in enumerate(BANDS)}
# Palette sampled from the Ham2K share map (the W4DPZ POTA QSO report conversion).
PALETTE = ["#5888d8", "#67a140", "#b6c848", "#e7eb5f", "#e08a3c", "#c8553d", "#8e6bbf", "#3aa6a0",
           "#d76fa5", "#7a8b99"]

INK = "#1a1a1a"
MUTED = "#3a3a3a"
LINE = "#222222"
PANEL = "#ffffffd8"
PIN_FILL = "#3a5a68"


class AdifError(ValueError):
    pass


# ------------------------------------------------------------------ ADIF parsing
def parse_adif(text: str):
    """-> (header_fields, [record_fields]); field names upper-cased, first occurrence wins
    (Ham2K S2S exports repeat GRIDSQUARE / MY_GRIDSQUARE)."""
    header: dict[str, str] = {}
    records: list[dict[str, str]] = []
    current: dict[str, str] = {}
    # Everything before the first <EOH> is the header, whether or not the file starts with header text.
    in_header = re.search(r"<EOH>", text, re.ASCII | re.I) is not None
    pos = 0
    while True:
        m = FIELD_RE.search(text, pos)
        if not m:
            break
        name = m.group(1).strip().upper()
        if name == "EOH":
            in_header = False
            pos = m.end()
            continue
        if name == "EOR":
            if current:
                records.append(current)
            current = {}
            pos = m.end()
            continue
        if m.group(2) is None:          # a tag without a length: skip it
            pos = m.end()
            continue
        n = int(m.group(2))
        start = m.end()
        # ADIF lengths count bytes; work in characters for the common ASCII case and fall back to bytes.
        raw = text[start:]
        if len(raw.encode("utf-8")) == len(raw):
            value = raw[:n]
            pos = start + n
        else:
            b = raw.encode("utf-8")[:n]
            value = b.decode("utf-8", errors="replace")
            pos = start + len(value)
        target = header if in_header else current
        target.setdefault(name, value.strip())
    if current:
        records.append(current)
    return header, records


def _date(s):
    s = (s or "").strip()
    if len(s) != 8 or not s.isdigit():
        return None
    try:
        return dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    except ValueError:
        return None


def _minutes(s):
    s = (s or "").strip()
    if len(s) < 4 or not s[:4].isdigit():
        return None
    hh, mm = int(s[:2]), int(s[2:4])
    if hh > 23 or mm > 59:
        return None
    return hh * 60 + mm


def _freq_hz(s):
    try:
        return int(round(float(s) * 1e6))
    except (TypeError, ValueError):
        return None


def band_of(fields) -> str:
    b = (fields.get("BAND") or "").strip().lower()
    if b:
        return b
    hz = _freq_hz(fields.get("FREQ"))
    if hz:
        mhz = hz / 1e6
        for name, lo, hi in BANDS:
            if lo <= mhz <= hi:
                return name
    return "?"


def mode_of(fields) -> str:
    sub = (fields.get("SUBMODE") or "").strip().upper()
    mode = (fields.get("MODE") or "").strip().upper()
    if mode in ("SSB", "") and sub:
        return sub
    return mode or sub or "?"


def valid_grid(g) -> bool:
    g = (g or "").strip()
    return bool(g) and len(g) in (2, 4, 6, 8) and GRID_RE.fullmatch(g) is not None


def grid_centre(g):
    la, lo, _dla, _dlo = M.from_maidenhead(g)
    return la, lo


# ------------------------------------------------------------------ log model
@dataclass
class Contact:
    fields: dict
    call: str
    grid: str | None
    band: str
    mode: str
    when: dt.datetime | None


@dataclass
class Log:
    header: dict
    contacts: list[Contact]
    station: str = ""
    my_grid: str | None = None
    refs: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _refs(fields) -> list[str]:
    out = []
    for key in ("MY_POTA_REF", "MY_SOTA_REF", "MY_WWFF_REF", "MY_SIG_INFO"):
        for part in (fields.get(key) or "").split(","):
            part = part.strip().upper()
            if part and part not in out:
                out.append(part)
    return out


def read_log(text: str, my_grid: str | None = None, station: str | None = None) -> Log:
    header, records = parse_adif(text)
    if not records:
        raise AdifError("no QSO records found in the ADIF input")
    log = Log(header, [])
    grids = Counter()
    stations = Counter()
    refs: list[str] = []
    for f in records:
        call = (f.get("CALL") or "").strip().upper()
        if not call:
            continue
        g = (f.get("GRIDSQUARE") or "").strip()
        if g and not valid_grid(g):
            log.notes.append(f"{call}: GRIDSQUARE {g!r} is not a Maidenhead locator; no line drawn")
            g = ""
        d = _date(f.get("QSO_DATE"))
        t = _minutes(f.get("TIME_ON"))
        when = dt.datetime.combine(d, dt.time(t // 60, t % 60)) if d is not None and t is not None else None
        log.contacts.append(Contact(f, call, g.upper() or None, band_of(f), mode_of(f), when))
        mg = (f.get("MY_GRIDSQUARE") or "").strip().upper()
        if valid_grid(mg):
            grids[mg] += 1
        for key in ("STATION_CALLSIGN", "OPERATOR"):
            s = (f.get(key) or "").strip().upper()
            if s:
                stations[s] += 1
                break
        for r in _refs(f):
            if r not in refs:
                refs.append(r)
    if not log.contacts:
        raise AdifError("no QSO records with a CALL field in the ADIF input")
    if my_grid:
        if not valid_grid(my_grid):
            raise AdifError(f"--my-grid {my_grid!r} is not a Maidenhead locator")
        log.my_grid = my_grid.strip().upper()
    elif grids:
        log.my_grid = grids.most_common(1)[0][0]
        if len(grids) > 1:
            log.notes.append("several MY_GRIDSQUARE values; using the most frequent " + log.my_grid)
    log.station = (station or (stations.most_common(1)[0][0] if stations else "")).strip().upper()
    log.refs = refs
    return log


# ------------------------------------------------------------------ QSO records
def qso_record(c: Contact):
    f = c.fields
    kw = {"CALL": c.call}
    d = _date(f.get("QSO_DATE"))
    if d is not None:
        kw["QSO_DATE"] = (d - dt.date(1970, 1, 1)).days
    t = _minutes(f.get("TIME_ON"))
    if t is not None:
        kw["TIME_ON"] = t
    hz = _freq_hz(f.get("FREQ"))
    if hz:
        kw["FREQ"] = hz
    mode = (f.get("MODE") or "").strip().upper()
    if mode in RC.MODES:
        kw["MODE"] = RC.MODES.index(mode)
    elif mode:
        kw["MODE_STR"] = mode
    for key in ("RST_SENT", "RST_RCVD", "NAME", "QTH", "COMMENT", "STATION_CALLSIGN", "OPERATOR",
                "SUBMODE", "PROP_MODE", "SAT_NAME"):
        v = (f.get(key) or "").strip()
        if v:
            kw[key] = v
    if c.grid:
        kw["GRIDSQUARE"] = RC.grid_int(c.grid)
    pwr = (f.get("TX_PWR") or "").strip()
    try:
        if pwr:
            kw["TX_PWR"] = int(round(float(pwr)))
    except ValueError:
        pass
    toff = _minutes(f.get("TIME_OFF"))
    if toff is not None:
        kw["TIME_OFF"] = toff
    return ("QSO", RC.kv(RC.QSO, **kw))


# ------------------------------------------------------------------ geometry
def merc(lat: float) -> float:
    lat = max(-85.05, min(85.05, lat))
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def inv_merc(m: float) -> float:
    return math.degrees(2 * math.atan(math.exp(m)) - math.pi / 2)


def fit_bounds(points, aspect, pad=0.10, top_extra=0.0, bottom_extra=0.0):
    """Web Mercator bounds (la0, lo0, la1, lo1) with la0/lo0 the north-west corner, fitted to points
    [(lat, lon)] for a frame of the given pixel aspect (w/h). Longitudes are unwrapped across the
    dateline when that gives a smaller span. Fractions are of the fitted span."""
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    lo_min, lo_max = min(lons), max(lons)
    # try the dateline-crossing arrangement: longitudes shifted to [0, 360)
    sl = sorted(l + 360 if l < 0 else l for l in lons)
    if sl[-1] - sl[0] < lo_max - lo_min:
        lo_min, lo_max = sl[0], sl[-1]
    ys = [merc(l) for l in lats]
    y_top, y_bot = max(ys), min(ys)
    # minimum spans so a single point (or a tight cluster) still gets a regional view
    min_dx = math.radians(6)
    dx = max(math.radians(lo_max - lo_min), min_dx)
    dy = max(y_top - y_bot, min_dx)
    cx = math.radians((lo_min + lo_max) / 2)
    cy = (y_top + y_bot) / 2
    dx *= 1 + 2 * pad
    dy *= 1 + 2 * pad
    dy *= 1 + top_extra + bottom_extra
    if dx / dy < aspect:
        dx = dy * aspect
    else:
        dy = dx / aspect
    # shift the centre so the extra top/bottom padding lands where asked
    cy += dy * (top_extra - bottom_extra) / 2   # more room at the top for the header
    la0 = inv_merc(min(cy + dy / 2, merc(85.0)))
    la1 = inv_merc(max(cy - dy / 2, merc(-85.0)))
    lo0 = math.degrees(cx - dx / 2)
    lo1 = math.degrees(cx + dx / 2)
    return la0, lo0, la1, lo1


class Projector:
    def __init__(self, bounds, x, y, w, h):
        self.la0, self.lo0, self.la1, self.lo1 = bounds
        self.x, self.y, self.w, self.h = x, y, w, h

    def lon_in_view(self, lon):
        if lon < self.lo0 and lon + 360 <= self.lo1 + 1e-9:
            return lon + 360
        return lon

    def __call__(self, lat, lon):
        lon = self.lon_in_view(lon)
        px = self.x + (lon - self.lo0) / (self.lo1 - self.lo0) * self.w
        py = self.y + (merc(self.la0) - merc(lat)) / (merc(self.la0) - merc(self.la1)) * self.h
        return px, py


# ------------------------------------------------------------------ labels
def _overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _tw(text, size, font=1):
    return advance(font, text, size, lambda _n: None)


DIRS = {"E": (1, 0), "W": (-1, 0), "N": (0, -1), "S": (0, 1),
        "NE": (0.7071, -0.7071), "NW": (-0.7071, -0.7071), "SE": (0.7071, 0.7071), "SW": (-0.7071, 0.7071)}


def place(anchor, w, h, obstacles, frame, gap=6, outward=None, rings=(0, 1, 2, 3, 4, 5), order=None):
    """Pick a spot for a w x h box near anchor on one of several rings of directions; least overlap wins.
    ``outward``: unit vector (screen coords) pointing away from the station, tried first."""
    ax, ay = anchor
    names = list(order or DIRS)
    if outward is not None:
        ox, oy = outward
        names.sort(key=lambda n: -(DIRS[n][0] * ox + DIRS[n][1] * oy))
    best = None
    rank = 0
    for ring in rings:
        for name in names:
            dx, dy = DIRS[name]
            # distance from the anchor to the box edge along the direction
            reach = (w / 2) * abs(dx) + (h / 2) * abs(dy)
            d = gap + reach + ring * (h + 3)
            cx, cy = ax + dx * d, ay + dy * d
            r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            score = 0.0
            for o in obstacles:
                if o[0] == "rect":
                    score += _overlap(r, o[1])
                else:
                    score += 60.0 * _seg_hits_rect(o[1], o[2], r)
            if r[0] < frame[0] or r[1] < frame[1] or r[2] > frame[2] or r[3] > frame[3]:
                score += 1e6
            score += rank * 0.05
            rank += 1
            if best is None or score < best[0]:
                best = (score, r)
            if score < 1:
                return best[1]
    return best[1]


def _seg_hits_rect(p, q, r):
    """Liang-Barsky segment/rectangle test."""
    x0, y0 = p
    x1, y1 = q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, x0 - r[0]), (dx, r[2] - x0), (-dy, y0 - r[1]), (dy, r[3] - y0)):
        if pp == 0:
            if qq < 0:
                return False
            continue
        t = qq / pp
        if pp < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


# ------------------------------------------------------------------ card
def _duration(contacts):
    ts = sorted(c.when for c in contacts if c.when is not None)
    if len(ts) < 2:
        return None
    return ts[0], ts[-1]


def _fmt_dur(delta: dt.timedelta) -> str:
    mins = int(delta.total_seconds() // 60)
    h, m = divmod(mins, 60)
    return f"{h}h {m}m" if h else f"{m}m"


def _plural(n, word="QSO"):
    return f"{n} {word}" + ("" if n == 1 else "s")


def legend_groups(contacts, by="band"):
    key = (lambda c: c.band) if by == "band" else (lambda c: c.mode)
    counts = Counter(key(c) for c in contacts)
    if by == "band":
        order = sorted(counts, key=lambda k: (BAND_ORDER.get(k, 99), k))
    else:
        order = sorted(counts, key=lambda k: (-counts[k], k))
    return OrderedDict((k, counts[k]) for k in order)


def header_lines(log: Log, title=None, subtitle=None):
    if title is None:
        parts = [p for p in (log.station, " at ".join(log.refs)) if p]
        title = " at ".join(parts) if len(parts) == 2 else (parts[0] if parts else "QSO report")
    n = len(log.contacts)
    dur = _duration(log.contacts)
    right = _plural(n)
    if dur:
        right += " in " + _fmt_dur(dur[1] - dur[0])
    stamp = ""
    if dur:
        end = dur[1]
        stamp = f"{end:%H:%M}z {end:%b} {end.day}, {end.year}"
    return title, subtitle, right, stamp


def build_card(log: Log, *, legend="band", labels="plain", title=None, subtitle=None, size=(1024, 1024),
               records=True) -> Builder:
    if legend not in ("band", "mode"):
        raise ValueError("legend must be 'band' or 'mode'")
    if labels not in ("plain", "box"):
        raise ValueError("labels must be 'plain' or 'box'")
    W, H = size
    home = grid_centre(log.my_grid) if log.my_grid else None

    groups = legend_groups(log.contacts, legend)
    colour = {k: PALETTE[i % len(PALETTE)] for i, k in enumerate(groups)}
    gkey = (lambda c: c.band) if legend == "band" else (lambda c: c.mode)

    # endpoints: one per distinct (call, grid) so repeated contacts share a label
    endpoints = OrderedDict()
    for c in log.contacts:
        if not c.grid:
            continue
        endpoints.setdefault((c.call, c.grid), []).append(c)

    pts = [grid_centre(g) for _call, g in endpoints]
    if home:
        pts.append(home)
    if not pts:
        pts = [(20.0, -40.0), (55.0, 10.0)]
    top_extra = 0.16 if H >= W * 0.6 else 0.22
    bounds = fit_bounds(pts, W / H, pad=0.08, top_extra=top_extra, bottom_extra=0.06)
    proj = Projector(bounds, 0, 0, W, H)

    b = Builder(W, H, bg="#d6e8f6")
    m = MapBuilder(b)
    la0, lo0, la1, lo1 = bounds
    # longitudes beyond 180 are fine for the linear x mapping; the basemap clips to drawn features
    m.view(0, 0, W, H, bounds=(la0, lo0, la1, lo1), proj="mercator", basemap="land", frame=False)
    m.opt(avoid_collisions=True, halo=True, units="km")

    if records:
        if log.my_grid:
            b.record("GRID", *RC.grid_pack(log.my_grid))
        for c in log.contacts:
            b.record(*qso_record(c))

    obstacles = []
    if home:
        hx, hy = proj(*home)
        obstacles.append(("rect", (hx - 12 * (W / 1024), hy - 12 * (W / 1024), hx + 12 * (W / 1024), hy + 12 * (W / 1024))))
    # lines, grouped by legend key so the stroke changes rarely
    if home:
        hlat, hlon = home
        hlon_v = proj.lon_in_view(hlon)
        for k in groups:
            b.style(stroke=LINE if len(groups) == 1 else colour[k], width=1.15, fill=None)
            for (call, g), cs in endpoints.items():
                if gkey(cs[0]) != k and not any(gkey(c) == k for c in cs):
                    continue
                clat, clon = grid_centre(g)
                clon_v = proj.lon_in_view(clon)
                m.line((hlat, hlon_v), (clat, clon_v), mode="straight")

    scale = W / 1024
    label_size = max(9, round(11 * scale))

    # header band
    t, sub, right, stamp = header_lines(log, title, subtitle)
    band_h = round((96 if sub else 84) * scale)
    fade = b.lingrad(0, 0, 0, band_h, [(0.0, "#ffffffc8"), (0.72, "#ffffff96"), (1.0, "#ffffff00")])
    b.rect(0, 0, W, band_h, fill=fade, stroke=None)
    b.text(28 * scale, 44 * scale, t, font=1, size=round(26 * scale), align="l", tcolor=INK,
           fill=None, stroke=None, width=2)
    if sub:
        b.text(28 * scale, 70 * scale, sub, font=0, size=round(14 * scale), align="l", tcolor=MUTED,
               fill=None, stroke=None, width=1)
    b.text(W - 28 * scale, 44 * scale, right, font=1, size=round(22 * scale), align="r", tcolor=INK,
           fill=None, stroke=None, width=2)
    if stamp:
        b.text(W - 28 * scale, 70 * scale, stamp, font=0, size=round(14 * scale), align="r", tcolor=MUTED,
               fill=None, stroke=None, width=1)
    obstacles.append(("rect", (0, 0, W, band_h * 0.8)))

    # legend
    rows = [(k, n) for k, n in groups.items()]
    rowh = 24 * scale
    lw = 168 * scale
    lh = len(rows) * rowh + 14 * scale
    lx, ly = 22 * scale, H - lh - 30 * scale
    b.rect(lx, ly, lw, lh, r=14 * scale, fill=PANEL, stroke=None)
    for i, (k, n) in enumerate(rows):
        yy = ly + 7 * scale + rowh * (i + 0.68)
        b.text(lx + 16 * scale, yy, k, font=1, size=round(13 * scale), align="l", tcolor=INK,
               fill=None, stroke=None, width=1)
        b.circle(lx + 66 * scale, yy - 4 * scale, 5.5 * scale, fill=colour[k], stroke="#1c1c1c", width=0.8)
        b.text(lx + 80 * scale, yy, f"{n} Q" + ("" if n == 1 else "s"), font=0, size=round(13 * scale),
               align="l", tcolor=INK, fill=None, stroke=None, width=1)
    obstacles.append(("rect", (lx, ly, lx + lw, ly + lh)))

    # endpoints of every drawn line, for label obstacles
    segments = []
    if home:
        for (call, g) in endpoints:
            segments.append((proj(*home), proj(*grid_centre(g))))

    # callsign labels: furthest contacts first so the crowded centre keeps the near spots
    frame = (4, 4, W - 4, H - 4)
    items = list(endpoints.items())
    if home:
        hp = proj(*home)
        items.sort(key=lambda it: -math.hypot(*(a - b_ for a, b_ in zip(proj(*grid_centre(it[0][1])), hp))))
    for (call, g), cs in items:
        clat, clon = grid_centre(g)
        px, py = proj(clat, clon)
        k = Counter(gkey(c) for c in cs).most_common(1)[0][0]
        col = colour[k]
        outward = None
        if home:
            hx, hy = proj(*home)
            d = math.hypot(px - hx, py - hy)
            if d > 1:
                outward = ((px - hx) / d, (py - hy) / d)
        obstacles_here = obstacles + [("seg", a, b_) for a, b_ in segments
                                      if math.hypot(b_[0] - px, b_[1] - py) > 0.5]
        if labels == "box":
            pad_x, pad_y = 5.5 * scale, 3.2 * scale
            w = _tw(call, label_size) + pad_x * 2
            h = label_size + pad_y * 2
            r = place((px, py), w, h, obstacles_here, frame, gap=3 * scale, outward=outward)
            obstacles.append(("rect", r))
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            if math.hypot(cx - px, cy - py) > max(w, h) * 0.9:
                b.line(px, py, cx, cy, stroke="#1c1c1c", width=0.7, fill=None)
            b.rect(r[0], r[1], w, h, r=h / 2, fill=col, stroke="#1c1c1c", width=1)
            b.text(cx, cy + label_size * 0.37, call, font=1, size=label_size, align="c", tcolor="#ffffff",
                   fill=None, stroke=None, width=1)
        else:
            w = _tw(call, label_size, 0)
            h = label_size * 1.2
            r = place((px, py), w, h, obstacles_here, frame, gap=4 * scale, outward=outward)
            obstacles.append(("rect", r))
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            if math.hypot(cx - px, cy - py) > w * 0.5 + h * 1.6:
                b.line(px, py, cx, cy, stroke="#555555", width=0.6, fill=None)
            b.text(cx, cy + label_size * 0.36, call, font=0, size=label_size, align="c", tcolor=INK,
                   fill=None, stroke=None, width=1)

    # station marker on top
    if home:
        hx, hy = proj(*home)
        b.circle(hx, hy, 10 * scale, fill=PIN_FILL, stroke="#142226", width=1.3)
        b.circle(hx, hy, 7 * scale, fill="#eef3f5", stroke=None)
        b.path(hx, hy + 5.2 * scale, fill=PIN_FILL, stroke=None).line(hx - 4.0 * scale, hy - 1.6 * scale).line(
            hx + 4.0 * scale, hy - 1.6 * scale).close().end()
        b.circle(hx, hy - 2.4 * scale, 3.1 * scale, fill=PIN_FILL, stroke=None)
        b.circle(hx, hy - 2.4 * scale, 1.3 * scale, fill="#eef3f5", stroke=None)
    return b


def card_bytes(log: Log, **kw) -> bytes:
    from .format import encode
    return encode(build_card(log, **kw).build(), file=True)
