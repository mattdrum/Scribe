#!/usr/bin/env python3
"""ADR 0017 section D: units registry sheet (units-index.svg/png), units-v1.json, vectors-units.json and the markdown table for the ADR."""
import json, sys
from fractions import Fraction as Fr
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
from units import *
from svgkit import *
import cairosvg

def frs(x): x = Fr(x); return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"
def dec(x, sig=10):
    x = Fr(x)
    if x == 0: return "0"
    s = f"{float(x):.{sig}g}"; return s

# ----------------------------------------------------------------------------- registry json
rows = []
for x in U:
    rows.append(dict(id=x["id"], symbol=x["sym"], name=x["name"], dimension=x["dim"], canonical=CANON[x["dim"]],
                     factor=frs(x["f"]), offset=frs(x["off"]), default_decimals=x["dp"], si_prefixable=x["pref"], note=x["note"],
                     alias_of=({"unit": ALIASES[x["id"]][0], "prefix": ALIASES[x["id"]][1]} if x["id"] in ALIASES else None)))
(HERE / "units-v1.json").write_text(json.dumps(dict(
    note="ADR 0017 section D. canonical = value * factor + offset, exact rationals; pi-v1 = 3141592653589793/10^15; c = 299792458 m/s; m(lambda) (id 46) is the kind-locked wavelength unit: it never converts and frequency never converts to wavelength; times are UTC on the wire with zone tags 0/1/2-106 (offset = (tag-50)*15 min).",
    pi_v1="3141592653589793/1000000000000000", ids_1_25_frozen=True, units=rows,
    systems={str(k): v for k, v in SYSTEMS.items()},
    roles={r: dict(dimension=d, systems={str(s): [dict(unit=i, from_canonical_at_least=frs(t)) for i, t in lst] for s, lst in tab.items()}) for r, (d, tab) in ROLES.items()},
    locales={str(k): v for k, v in LOCALES.items()}), indent=1, ensure_ascii=False))

# ----------------------------------------------------------------------------- viewer matrix
VIEWERS = [("metric · en", 1, 1, -300), ("US · en", 2, 1, -360), ("aviation · en", 3, 1, 0), ("maritime · en", 4, 1, 60), ("metric · de", 1, 2, 60), ("US · fr", 2, 3, 60)]
ZONENOTE = "viewer zones: UTC−5, UTC−6, UTC, UTC+1, UTC+1, UTC+1"
FIX = [  # label, wire value, wire unit, role, extra kwargs
    ("wind 25 kt", 25, 15, "speed", {}), ("temperature −4.5 °C", Fr(-45, 10), 10, "temp", {}), ("pressure 1013.2 hPa", Fr(10132, 10), 17, "baro", {}),
    ("altitude 3048 m", 3048, 11, "altitude", {}), ("distance 120 km", 120, 12, "distance", {}), ("rainfall 12.7 mm", Fr(127, 10), 18, "precip", {}),
    ("climb 2.5 m/s", Fr(5, 2), 47, "vspeed", {}), ("frequency 14.074 MHz (never λ)", 14074000, 1, None, {}), ("band 20 m (λ, kind-locked)", 20, 11, "distance", dict(kind="wavelength")), ("power 1500 W", 1500, 2, None, {}),
    ("dose rate 0.12 µSv/h", Fr(12, 10**8), 79, "doserate", {}), ("QSO count 1234567", 1234567, 21, None, dict(grouping=True)),
    ("RF level −73 dBm", -73, 7, None, dict(unit_override=32)),
    ("LOCKED: 14.074 MHz as kHz", 14074000, 1, None, dict(lock_to=22)), ("LOCKED: distance 74.6 mi as sent", Fr(746, 10), 42, "distance", dict(lock=True)),
]
def cell_conv(row, v):
    lab, val, wu, role, kw = row; kw = dict(kw); _n, sysid, loc, _o = v
    if "lock_to" in kw or lab.startswith("LOCKED"): return False
    return render_info(val, wu, role, sysid, loc, **kw)[1]
def cell(row, v):
    lab, val, wu, role, kw = row; kw = dict(kw); name, sysid, loc, _off = v
    if "lock_to" in kw:
        t = kw.pop("lock_to"); x = convert(val, wu, t); return fmt_number(x, BY_ID[t]["dp"], loc) + " " + BY_ID[t]["sym"] if False else fmt_number(x, 0, loc) + " " + BY_ID[t]["sym"]
    return render(val, wu, role, sysid, loc, **kw)
MATRIX = [[cell(r, v) for v in VIEWERS] for r in FIX]
CONV = [[cell_conv(r, v) for v in VIEWERS] for r in FIX]
H12 = [False, True, False, False, False, False]
def trow(label, **kw):
    out = []
    for (vn, sysid, loc, off), h12 in zip(VIEWERS, H12):
        k2 = dict(kw); order = {1: 1, 2: 3, 3: 4, 4: 4}[sysid] if loc == 1 else 2
        out.append(render_time(872, k2.pop("date", None), k2.pop("tag", 0), off, h12, k2.pop("lock", False), order, loc))
    return (label, [t for t, _ in out], [c for _, c in out])
dates = [trow("time sent 14:32 UTC (untagged)"), trow("same, datetime (date 2026-11-28)", date=2523),
         trow("time tagged UTC (sender said so)", tag=1), trow("time tagged UTC−5 (sender's zone)", tag=zone_code(-300)), trow("time locked", lock=True)]
LOCK_PREFIX_NOTE = "LOCKED rows ignore the viewer's unit system and prefix scaling; digits still follow the locale."

W = 1264; PAD = 14
body = [text(PAD, 32, "ADR 0017 §D  Scientific units: registry, auto-conversion and localisation", 22, "#111", weight="bold"),
        text(PAD, 52, "Wire values are canonical (SI, or the unit the type declares). Each column is a different viewer reading the same bytes; the reference renderer is units.py (Fractions, half away from zero).", 12, "#444")]
y = 70
body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="26" fill="#1d3557"/>' + text(PAD + 8, y + 18, "Same card, six viewers (switch 11 unit system · switch 13 number format)", 14, "#fff", weight="bold")); y += 36
cw = [210] + [165] * 6
x0 = PAD
hdr = [("sent as", 0)] + [(v[0], i + 1) for i, v in enumerate(VIEWERS)]
xx = x0
body.append(f'<rect x="{x0}" y="{y}" width="{sum(cw)}" height="22" fill="#eef2f7"/>')
for (h, i), w_ in zip(hdr, cw): body.append(text(xx + 6, y + 15, h, 11, "#111", weight="bold")); xx += w_
y += 22
for r, (row, cells) in enumerate(zip(FIX, MATRIX)):
    locked = row[0].startswith("LOCKED")
    body.append(f'<rect x="{x0}" y="{y}" width="{sum(cw)}" height="20" fill="{"#fff4d6" if locked else ("#f9fafb" if r%2 else "#fff")}"/>')
    xx = x0; body.append(text(xx + 6, y + 14, row[0], 10.5, "#333")); xx += cw[0]
    for ci_, (c, w_) in enumerate(zip(cells, cw[1:])): body.append(text(xx + 6, y + 14, c, 11.5, "#111", weight="bold") + (f'<circle cx="{xx+w_-8}" cy="{y+10}" r="3" fill="#d97706"/>' if CONV[r][ci_] else "")); xx += w_
    y += 20
for lab, cs, flags in dates:
    body.append(f'<rect x="{x0}" y="{y}" width="{sum(cw)}" height="20" fill="#f1f8f1"/>'); xx = x0; body.append(text(xx + 6, y + 14, lab, 10.5, "#333")); xx += cw[0]
    for c, f, w_ in zip(cs, flags, cw[1:]): body.append(text(xx + 6, y + 14, c, 9.5 if len(c) > 18 else 11.5, "#111", weight="bold") + (f'<circle cx="{xx+w_-8}" cy="{y+5}" r="3" fill="#d97706"/>' if f else "")); xx += w_
    y += 20
# conversion indicator row: count of converted fields per viewer (the badge the viewer must show)
body.append(f'<rect x="{x0}" y="{y}" width="{sum(cw)}" height="22" fill="#fff4d6" stroke="#e2c27a"/>'); xx = x0; body.append(text(xx + 6, y + 15, "indicator on the card (normative)", 10.5, "#333", weight="bold")); xx += cw[0]
for vi, w_ in zip(range(len(VIEWERS)), cw[1:]):
    nf = sum(1 for r in range(len(FIX)) if CONV[r][vi]) + sum(1 for _, _, fl in dates if fl[vi])
    body.append(f'<rect x="{xx+6}" y="{y+3}" width="{w_-18}" height="16" rx="8" fill="{"#d97706" if nf else "#9ca3af"}"/>' + text(xx + 14, y + 15, ("↺ %d converted" % nf) if nf else "nothing converted", 9.5, "#fff", weight="bold")); xx += w_
y += 26
y += 4
body.append(text(PAD, y + 12, "Orange dot = this value was converted for this viewer (the card shows the ↺ badge; one tap prints every original below; the wire is never changed). " + ZONENOTE + ".", 10, "#9a5b00")); y += 18
# show original: US viewer
y += 4; body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="26" fill="#1d3557"/>' + text(PAD + 8, y + 18, "‘Show original’ for the US · en viewer: every converted field reverts to exactly what was sent (recomputed from the wire)", 14, "#fff", weight="bold")); y += 34
vi = 1; k = 0
for r_, row in enumerate(FIX):
    lab, val, wu, role, kw = row
    if lab.startswith("LOCKED") or not CONV[r_][vi]: continue
    s_, c_, o_ = render_info(val, wu, role, VIEWERS[vi][1], VIEWERS[vi][2], **dict(kw))
    xx = PAD + (k % 3) * 418; yy = y + (k // 3) * 24
    body.append(f'<rect x="{xx}" y="{yy}" width="410" height="20" fill="#f9fafb" stroke="#e5e7eb"/>' + text(xx + 6, yy + 14, s_, 11.5, "#111", weight="bold") + text(xx + 130, yy + 14, "↺", 12, "#d97706", weight="bold") + text(xx + 150, yy + 14, o_, 11.5, "#333") + text(xx + 300, yy + 14, lab.split(" ")[0], 9.5, "#888")); k += 1
t_, _c = render_time(872, None, 0, VIEWERS[vi][3], True)
xx = PAD + (k % 3) * 418; yy = y + (k // 3) * 24
body.append(f'<rect x="{xx}" y="{yy}" width="410" height="20" fill="#f9fafb" stroke="#e5e7eb"/>' + text(xx + 6, yy + 14, t_, 11.5, "#111", weight="bold") + text(xx + 130, yy + 14, "↺", 12, "#d97706", weight="bold") + text(xx + 150, yy + 14, "14:32Z", 11.5, "#333") + text(xx + 300, yy + 14, "time", 9.5, "#888")); k += 1
y += ((k + 2) // 3) * 24 + 10
body.append(text(PAD, y + 12, LOCK_PREFIX_NOTE + "  Date order and 12 h/24 h come from switches 12 and 14.  1,234,567 groups as 1,234,567 · 1.234.567 · 1 234 567.", 10, "#555")); y += 26
# number formats strip
body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="26" fill="#1d3557"/>' + text(PAD + 8, y + 18, "Number formats (switch 13) applied to 1234567.5 and −0.5", 14, "#fff", weight="bold")); y += 34
for k, L in LOCALES.items():
    xx = PAD + (k - 1) * 178
    body.append(f'<rect x="{xx}" y="{y}" width="170" height="52" fill="#f6f8fa" stroke="#d0d7de"/>' + text(xx + 6, y + 14, f"{k}  {L['tag']}  (dec '{L['dec']}')", 10, "#555") +
                text(xx + 6, y + 31, fmt_number(Fr(12345675, 10), 1, k, True), 13, "#111", weight="bold") + text(xx + 6, y + 46, fmt_number(Fr(-1, 2), 1, k) + "   " + fmt_date(2523, 2, k), 10, "#555"))
y += 70
# registry table in two columns
body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="26" fill="#1d3557"/>' + text(PAD + 8, y + 18, "Unit registry v1: ids 1–89 assigned (1–25 frozen from §A.5), 90–127 reserved core, 128–255 lock flag, 256+ library", 14, "#fff", weight="bold")); y += 32
colw = (W - 2 * PAD) // 2; half = (len(U) + 1) // 2
def hdrrow(xx, yy):
    s = f'<rect x="{xx}" y="{yy}" width="{colw-8}" height="18" fill="#eef2f7"/>'
    for t, dx in (("id", 4), ("sym", 32), ("name", 90), ("dim", 250), ("1 unit =", 320), ("dp", 440), ("SI pfx", 466)): s += text(xx + dx, yy + 13, t, 9.5, "#111", weight="bold")
    return s
for c in (0, 1): body.append(hdrrow(PAD + c * colw, y))
y2 = y + 18
for i, x in enumerate(U):
    c, r = divmod(i, half) if False else ((0, i) if i < half else (1, i - half)); xx = PAD + c * colw; yy = y2 + r * 15
    if r % 2: body.append(f'<rect x="{xx}" y="{yy}" width="{colw-8}" height="15" fill="#f9fafb"/>')
    can = CANON[x["dim"]]
    if x["off"] != 0: eq = f"{dec(x['f'], 6)}·v {'+' if x['off']>0 else '−'} {dec(abs(x['off']), 8)} {can}"
    else: eq = f"{dec(x['f'], 9)} {can}"
    new = x["id"] > 25
    body.append(text(xx + 4, yy + 11, str(x["id"]), 9, "#b3261e" if new else "#555", weight="bold") + text(xx + 32, yy + 11, x["sym"], 9.5, "#111", weight="bold") + text(xx + 90, yy + 11, x["name"][:30], 9, "#222") +
                text(xx + 250, yy + 11, x["dim"], 8.5, "#555") + text(xx + 320, yy + 11, eq[:30], 8.5, "#333") + text(xx + 440, yy + 11, str(x["dp"]), 9, "#555") + text(xx + 470, yy + 11, "yes" if x["pref"] else ("alias" if x["id"] in ALIASES else ""), 8.5, "#555"))
y = y2 + half * 15 + 14
body.append(text(PAD, y, "Red ids are new in this ADR. “alias” = a legacy or common pre-scaled id (base unit + fixed prefix); every other prefix is handled by auto-scaling (SI pfx = yes).", 10, "#555")); y += 14
svg = svg_doc(W, y + 8, "".join(body))
(HERE / "units-index.svg").write_text(svg); cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "units-index.png"))
(HERE / "index-units.json").write_text(json.dumps([dict(file="units-index.svg", section="units", id=x["id"], symbol=x["sym"], name=x["name"], dimension=x["dim"]) for x in U], indent=1, ensure_ascii=False))

# ----------------------------------------------------------------------------- conformance vectors
V = []
def vec(name, **kw): V.append(dict(name=name, **kw))
for (v, a, b) in [(32, 37, 36), (0, 10, 37), (100, 10, 37), (-40, 10, 37), (-40, 37, 10), (25, 15, 49), (25, 15, 48), (1, 15, 47), (Fr(10132, 10), 17, 54), (Fr(2992, 100), 54, 17), (1, 56, 52), (1, 42, 43), (1, 43, 11), (3048, 11, 45), (1, 62, 25), (180, 25, 59), (1, 85, 84), (1, 82, 81), (1, 76, 75), (1, 78, 77), (-73, 7, 32), (-73, 7, 30), (0, 29, 8), (Fr(5, 2), 47, 50)]:
    r = convert(v, a, b); vec("conv_exact", value=frs(v), from_unit=a, to_unit=b, exact=frs(r), approx=dec(r, 12))
for x, dp in [(Fr(1, 2), 0), (Fr(-1, 2), 0), (Fr(5, 2), 0), (Fr(-5, 2), 0), (Fr(1005, 1000), 2), (Fr(-1005, 1000), 2), (Fr(999949, 1000), 1), (Fr(999950, 1000), 1), (Fr(1, 3), 4), (Fr(2, 3), 0), (Fr(0), 1), (Fr(-1, 20), 1)]:
    vec("round_half_away", value=frs(x), decimals=dp, scaled_integer=rha(x, dp))
for x in [Fr(99995, 100), Fr(999950, 1000), Fr(1, 10 ** 7), Fr(999, 1)]:
    xs, p, e = autoprefix(x * 1, 1); vec("autoprefix", value_in_base=frs(x), decimals=1, prefix=p, exponent=e, mantissa=frs(xs))
for lab, val, wu, role, kw in FIX:
    if lab.startswith("LOCKED"): continue
    for (vn, sysid, loc, _off) in VIEWERS:
        s_, conv_, orig_ = render_info(val, wu, role, sysid, loc, **kw)
        vec("render", label=lab, wire_value=frs(val), wire_unit=wu, role=role, system=sysid, locale=loc, flags={k: (v_ if not isinstance(v_, Fr) else frs(v_)) for k, v_ in kw.items()}, expect=s_, converted=conv_, original=orig_)
vec("render_lock", label="freq locked", wire_value="14074000", wire_unit=1, system=2, locale=2, lock=True, expect=render(14074000, 1, None, 2, 2, lock=True))
vec("render_lock", label="distance locked to mi", wire_value="373/5", wire_unit=42, role="distance", system=1, locale=1, lock=True, expect=render(Fr(746, 10), 42, "distance", 1, 1, lock=True))
for k in LOCALES: vec("number_format", locale=k, value="12345675/10", decimals=1, grouping=True, expect=fmt_number(Fr(12345675, 10), 1, k, True))
for d in (0, 1, 59, 365, 366, 2523, 2556, 3000): vec("date", days_since_2020=d, iso=fmt_date(d, 1), dmy=fmt_date(d, 2, 2), mdy=fmt_date(d, 3), dmon=fmt_date(d, 4))
for m in (0, 32, 720, 872, 1439): vec("utc_time", minutes=m, h24=fmt_utc(m), h12=fmt_utc(m, True))
for d10 in (0, 100, 300, 301, 500, 995, 999, -300, -1000): 
    mw = dbm_to_mw_x1e9(d10); vec("dbm_to_mw", dbm_tenths=d10, milliwatts_x1e9=frs(mw), approx_mw=dec(mw / 10**9, 10))
vec("pow10_table", note="sha256 of the 100 table entries as 8-byte big-endian integers", entries=100, first=POW[0], last=POW[99])
vec("unknown_unit", unit_id=120, expect="value shown with the DATASET UNIT string, else no unit; a one-line notice; the unit is kept")
vec("dimension_mismatch", from_unit=42, to_unit=15, expect="no conversion; value shown as sent; notice")
vec("log_axis_affine", note="°C→°F on a log axis: axis falls back to the sent unit (offset units cannot be log-scaled)")
vec("wavelength_locked", wire_value="20", wire_unit=11, kind="wavelength", system=2, expect=render(20, 11, "distance", 2, 1, kind="wavelength"), note="the 20 m band never becomes 65.6 ft")
vec("wavelength_unit46", wire_value="20", wire_unit=46, system=2, expect=render(20, 46, None, 2, 1), note="id 46 is kind-locked in every system and in every locale")
vec("freq_never_wavelength", from_unit=23, to_unit=46, expect="no conversion in either direction (dimension mismatch); a frequency is never shown as a wavelength")
vec("wavelength_no_convert", from_unit=46, to_unit=11, expect="rejected: WL has no conversions, not even to metres (the value is already metres)")
for lab, val, wu, role, kw in FIX:
    if lab.startswith("LOCKED"): continue
    v_ = val; vec("lossless_roundtrip", label=lab, wire_value=frs(v_), wire_unit=wu, note="convert(convert(v, a, b), b, a) == v exactly for every unit pair in the same dimension; so 'show original' never depends on the rounded text") if False else None
for (v_, a_, b_) in [(Fr(-45, 10), 10, 37), (25, 15, 49), (Fr(10132, 10), 17, 54), (3048, 11, 40), (120, 12, 42), (Fr(127, 10), 18, 39), (-73, 7, 32), (Fr(12, 10**8), 79, 80)]:
    vec("lossless_roundtrip", wire_value=frs(v_), from_unit=a_, via_unit=b_, back_exact=convert(convert(v_, a_, b_), b_, a_) == Fr(v_), original=original_text(v_, a_), note="the original is recomputed from the wire value, never from the rounded display")
for (vn, sysid, loc, off) in VIEWERS:
    n = sum(1 for lab, val, wu, role, kw in FIX if not lab.startswith("LOCKED") and render_info(val, wu, role, sysid, loc, **kw)[1])
    t_ = 1 if off else 0
    vec("indicator_count", viewer=vn, system=sysid, locale=loc, viewer_offset_min=off, converted_units=n, converted_times_for_untagged_time=t_, indicator_shown=(n + t_) > 0)
# time vectors: untagged / tagged / locked / day shift / half-hour zones / 12 h
for (m, dd, tag, off, h12, lock) in [(872, None, 0, -300, False, False), (872, 2523, 0, -300, False, False), (872, None, 1, -300, False, False), (872, None, zone_code(-300), 0, False, False), (872, None, 0, -300, False, True),
                                      (30, None, 0, -300, False, False), (30, 2523, 0, -300, False, False), (1400, None, 0, 120, False, False), (1400, 2523, 0, 120, False, False), (872, None, 0, 330, True, False),
                                      (872, None, 0, -210, False, False), (0, None, 0, 0, False, False), (872, None, 0, 0, True, False), (872, None, zone_code(330), -300, False, False), (1439, 2523, 0, 840, False, False)]:
    t_, c_ = render_time(m, dd, tag, off, h12, lock)
    vec("time_render", utc_minutes=m, date_days_since_2020=dd, zone_tag=tag, locked=lock, viewer_offset_min=off, h12=h12, expect=t_, converted=c_)
for off in (-720, -300, 0, 330, 840): vec("zone_code", offset_min=off, code=zone_code(off), label=zone_label(off))
vec("time_original", utc_minutes=872, expect="14:32Z", note="show original always prints the sent UTC time with Z (or the sender's tagged zone)")
(HERE / "vectors-units.json").write_text(json.dumps(dict(note="ADR 0017 section D: expected values from units.py (Fraction arithmetic). Rust and Python must match exactly.", count=len(V), vectors=V), indent=1, ensure_ascii=False))
print("units sheet", W, y + 8, "vectors", len(V))

# ----------------------------------------------------------------------------- markdown table for the ADR
md = ["| id | symbol | name | dimension | 1 unit = (canonical) | dp | prefix |", "|---:|---|---|---|---|---:|---|"]
for x in U:
    can = CANON[x["dim"]]
    if x["off"] != 0: eq = f"{frs(x['f'])}·v {'+' if x['off']>0 else '−'} {frs(abs(x['off']))} {can}"
    else: eq = f"{frs(x['f'])} {can}"
    md.append(f"| {x['id']} | {x['sym']} | {x['name']} | {x['dim']} | {eq} | {x['dp']} | {'yes' if x['pref'] else ('alias' if x['id'] in ALIASES else '')} |")
Path("/tmp/units_table.md").write_text("\n".join(md))
