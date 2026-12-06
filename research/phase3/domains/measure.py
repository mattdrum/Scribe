#!/usr/bin/env python3
"""Fictional, offline Phase 3 domain vectors. Bench bodies are not SCRIBE allocations."""
import argparse
import json
from pathlib import Path
import sys
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import Chunk, decode, encode
from scribe import format as fmt, lexicon, records as r, tplref


def u(x):
    w = fmt.W()
    w.u(x)
    return bytes(w.b)


def si(x):
    w = fmt.W()
    w.s(x)
    return bytes(w.b)


def lp(b):
    return u(len(b)) + b


def raw(s):
    return lp(s.encode("ascii"))


def stream(doc, expected=None):
    b = encode(doc, file=False)
    assert encode(decode(b), file=False) == b
    if expected is not None:
        assert [op for ch in decode(b) for op in ch.ops] == expected
    return {"stream": len(b), "file": len(encode(doc, file=True)), "hex": b.hex()}


def lex(s):
    ch = lexicon.chunk(lexicon.code_text(s))
    b = stream([ch])
    assert lexicon.render(lexicon.from_chunk(decode(bytes.fromhex(b["hex"]))[0])) == s
    return b


def log_rows():
    fields = [{
        "CALL": c, "QSO_DATE": 20090, "TIME_ON": 60+i, "FREQ": 7074000,
        "MODE": 8, "RST_SENT": "+00", "RST_RCVD": "+01", "STATION_CALLSIGN": "N0SIM",
    } for i, c in enumerate(("SIM01", "SIM02", "SIM03", "SIM04", "SIM05", "SIM06"))]
    ops = [("QSO", r.kv(r.QSO, **row)) for row in fields]
    a5_single = stream([Chunk("r", ops=ops[:1])], ops[:1])
    a5_batch = stream([Chunk("r", ops=ops)], ops)
    rows = [fmt.encode([Chunk("r", ops=[op])], header=False) for op in ops]
    # Use the exact existing A5 bodies, excluding the existing chunk envelope. Add two
    # directional QSL state bits per row in the *bench only* (00 unknown, 01 yes, 10 no).
    actual_ops = []
    for op in ops:
        w = fmt.W()
        fmt.encode_ops([op], w)
        actual_ops.append(bytes(w.b))
    rich = [b"\x09" + payload for payload in actual_ops]
    # Hypothetical in-body version/kind and explicit per-row kind+length.
    single = bytes((1, 0)) + rich[0]
    batch = bytes((1, 1)) + u(len(rich)) + b"".join(bytes((1,)) + lp(x) for x in rich)
    same_adif = [r.adif_text(x) for x in fields]
    original = same_adif[0].replace("<CALL:", "<call:").replace(" <QSO_DATE:", "\n<QSO_DATE:")
    residual = b"" if original == same_adif[0] else lp(original.encode("ascii"))

    def import_view(original_source, canonical):
        return canonical if original_source == canonical else original_source

    assert import_view(original, same_adif[0]) == original
    assert import_view(same_adif[0], same_adif[0]) == same_adif[0]
    # Table-driven semantic oracle: unknown rows inside a framed batch are skipped,
    # without moving the following row's boundary or guessing any trailing bytes.
    framed_rows = [(1, rich[0]), (3, b"unknown"), (1, rich[1])]
    wire_rows = b"".join(bytes((k,)) + lp(v) for k, v in framed_rows)
    rd = fmt.R(wire_rows)
    known = []
    for _ in framed_rows:
        k = rd.u8()
        v = rd.raw(rd.u())
        if k == 1:
            known.append(v)
    assert known == rich[:2] and rd.p == rd.end
    assert fmt.BY_NAME["WPT"][0] == 0xAB and fmt.BY_NAME["ROUTE"][0] == 0xAC
    draw = Chunk("D", ops=[("MOVE", (1, 2))])
    opaque = Chunk("x", ext_id=70, data=single)
    mixed = stream([opaque, draw])
    result = decode(bytes.fromhex(mixed["hex"]))
    assert result[-1].type == "D" and result[-1].ops == draw.ops
    assert result[0].ext_id == 70 and result[0].data == single
    return {"legacy_a5_single": a5_single, "legacy_a5_batch": a5_batch,
            "legacy_a5_individual_bare_chunk_sum": sum(map(len, rows)),
            "source_adif_bytes_single": len(same_adif[0].encode("ascii")),
            "source_adif_bytes_batch": sum(len(x.encode("ascii")) for x in same_adif),
            "source_exact_residual_increment": len(residual),
            "lab_single_body": len(single), "lab_batch_body": len(batch),
            "lab_single_with_exact_residual_body": len(single + residual),
            "lab_opaque_x70_transport_not_layout": mixed,
            "lab_framed_known_unknown_known_hex": wire_rows.hex()}


def weather_and_aprs():
    # Fictional illustrative strings; names are not looked up and no live observations.
    metar = "METAR SIMA 011250Z 12006KT 9999 FEW020 12/08 Q1013"
    metar_alt = metar + "="
    taf = "TAF SIMA 011200Z 0112/0212 12006KT 9999 FM011500 14010KT TEMPO 0116/0118 4000 RA PROB30 0118/0120 2000 RA"
    forecast = "SIMA 2025-01-01T15:00Z to 18:00Z: 12 C; rain possible"
    lat, lon, src = 0.5, 0.5, "SIM01"
    wx = dict(WIND_DIR=120, WIND=6, GUST=9, TEMP=54, RAIN_1H=0, RAIN_24H=0, RAIN_MID=0, HUM=70, BARO=10130)
    wx_text = r.aprs_text(src, lat, lon, "/", "_", wx=wx, path="APRS")
    wx_op = ("APRS", r.e5(lat), r.e5(lon), ord("/"), ord("_"), r.kv(r.APRSX, SRC=src, DST="APRS", **wx))
    wx_doc = stream([Chunk("r", ops=[wx_op])], [wx_op])
    # Time below remains day/minute lexical selectors; no month/year guessed for METAR/TAF.
    met = raw("SIMA") + b"".join(u(x) for x in (1, 770, 120, 6, 9999, 20, 1013)) + si(12) + si(8)
    rd = fmt.R(met)
    station = rd.raw(rd.u()).decode("ascii")
    day, mins, bearing, wind, vis, cloud, qnh = (rd.u() for _ in range(7))
    temperature, dewpoint = rd.s(), rd.s()
    reconstructed_metar = (f"METAR {station} {day:02}{mins // 60:02}{mins % 60:02}Z "
                          f"{bearing:03}{wind:02}KT {vis:04} FEW{cloud:03} "
                          f"{temperature:02}/{dewpoint:02} Q{qnh:04}")
    assert rd.p == rd.end and reconstructed_metar == metar
    # Entries are in explicit source order, with a present mask and missing/unchanged distinguished.
    groups = [(1, 900, 0, 3, (140, 10, 9999, 0)),
              (2, 960, 1080, 4, (0, 0, 4000, 0)),
              (3, 1080, 1200, 4, (0, 0, 2000, 30))]
    taf_body = raw("SIMA") + b"".join(u(v) for v in (1, 720, 1, 720, 2, 720, 120, 6, 9999, len(groups)))
    taf_body += b"".join(lp(b"".join(u(n) for n in (kind, start, end, mask, *vals)) + raw("RA" if kind != 1 else ""))
                         for kind,start,end,mask,vals in groups)
    td = fmt.R(taf_body)
    tsta = td.raw(td.u()).decode("ascii")
    iday,it,bsday,bst,beday,bet,wd,ws,tvis,gn = (td.u() for _ in range(10))
    dayhour = lambda d,m: f"{d:02}{m//60:02}"
    tab = f"TAF {tsta} {dayhour(iday,it)}{it%60:02}Z {dayhour(bsday,bst)}/{dayhour(beday,bet)} {wd:03}{ws:02}KT {tvis:04}"
    for _ in range(gn):
        rr = fmt.R(td.raw(td.u()))
        kind, start, end, mask, gd, gs, gv, probable = (rr.u() for _ in range(8))
        weather = rr.raw(rr.u()).decode("ascii")
        assert rr.p == rr.end
        if kind == 1 and mask == 3:
            tab += f" FM{dayhour(iday,start)}{start%60:02} {gd:03}{gs:02}KT"
        elif kind == 2 and mask == 4:
            tab += f" TEMPO {dayhour(iday,start)}/{dayhour(iday,end)} {gv:04} {weather}"
        elif kind == 3 and mask == 4:
            tab += f" PROB{probable:02} {dayhour(iday,start)}/{dayhour(iday,end)} {gv:04} {weather}"
        else:
            raise AssertionError("disallowed synthetic grouping")
    assert td.p == td.end and tab == taf
    fc = raw("SIMA") + si(54000) + u(10800) + si(12) + raw("rain possible")
    fr = fmt.R(fc)
    fstation = fr.raw(fr.u()).decode("ascii")
    t, d, temp = fr.s(), fr.u(), fr.s()
    fdescription = fr.raw(fr.u()).decode("ascii")
    assert fr.p == fr.end
    assert 0 <= t < t+d < 86400  # This lab fixture covers one known epoch date only.
    as_hm = lambda seconds: f"{seconds//3600:02}:{seconds//60%60:02}"
    canon_fc = f"{fstation} 2025-01-01T{as_hm(t)}Z to {as_hm(t+d)}Z: {temp} C; {fdescription}"
    assert canon_fc == forecast
    rows = {}
    for name, source, canonical, body in (
        ("metar", metar, reconstructed_metar, met),
        ("metar_punctuation_residual", metar_alt, reconstructed_metar, met),
        ("taf_ordered_overrides", taf, tab, taf_body),
        ("forecast_period", forecast, canon_fc, fc),
    ):
        residual = b"" if canonical == source else raw(source)
        assert (source if residual else canonical) == source
        rows[name] = {"text_bytes": len(source), "legacy_ext66_exact": lex(source),
                      "lab_typed_body": len(body), "lab_with_exact_source_residual": len(body + residual),
                      "lab_body_hex": body.hex()}
    assert [g[0] for g in groups] == [1, 2, 3]
    def apply_taf(state, transitions):
        for name, (change, value) in transitions.items():
            if change == "missing":
                state.pop(name, None)
            elif change == "set":
                state[name] = value
            else:
                assert change == "unchanged"
        return state
    assert apply_taf({"visibility": 9999, "gust": 4, "wind": 6},
                     {"visibility": ("set", 0), "gust": ("missing", None),
                      "wind": ("unchanged", None)}) == {"visibility": 0, "wind": 6}
    lexemes = {
        "object": ("SIM01>APRS:;A-SIM    *011250z0030.00N/00030.00E>field", 1),
        "item": ("SIM01>APRS:)A-SIM!0030.00N/00030.00E>field", 2),
        "bulletin": ("SIM01>APRS::BLN1     :exercise only", 3),
        "tombstone": ("SIM01>APRS:;A-SIM    _011250z0030.00N/00030.00E>field", 4),
    }
    by_type = {}
    for name, (source, kind) in lexemes.items():
        body = u(kind) + raw(src) + raw("A-SIM" if kind != 3 else "BLN1")
        if kind == 3:
            body += raw("exercise only")
        else:
            body += si(50000) + si(50000) + raw("field")
            if kind != 2:
                body += raw("011250z")
        by_type[name] = {"literal_source_bytes": len(source), "legacy_ext66_exact": lex(source),
                         "lab_typed_body_bytes": len(body),
                         "lab_typed_plus_verified_literal_residual_bytes": len(body+raw(source)),
                         "lab_body_hex": body.hex()}
    def visible(issue, ttl, now):
        return "time unknown" if issue is None or now is None else "expired" if now >= issue+ttl else "visible"
    assert visible(None, 900, 0) == "time unknown"
    assert visible(0, 900, 899) == "visible" and visible(0, 900, 900) == "expired"
    return {"aprs_a3_weather": wx_doc, "source_aprs_a3_weather_text_bytes": len(wx_text),
            "weather_source": rows, "aprs_lexical_records": by_type}


# Six deterministic, non-normative scaled-integer bench schemas. Values are exact inputs,
# deliberately include zero and missing, and never come from external stations.
SCHEMAS = [
    ("wx-basic", (120, 6, 120, 10130), ("wind_deg", "wind_kt", "temp_dC", "pressure_dhPa")),
    ("wx-full", (120, 6, 9, 120, 10130, 72, 0, 0), ("wind_deg", "wind_kt", "gust_kt", "temp_dC", "pressure_dhPa", "rh_pct", "rain_1h_dm", "rain_24h_dm")),
    ("HAB", (50000, 50000, 30000, -160, 3700), ("lat_e5", "lon_e5", "alt_m", "temp_dC", "voltage_mV")),
    ("power", (12500, 1200, 3000, 2600), ("voltage_mV", "load_mA", "pv_mA", "capacity_mAh")),
    ("heartbeat", (600, 0, 1), ("uptime_s", "fault_count", "state")),
    ("station-status", (1, 0, 300, 4), ("state", "fault_count", "queue_bytes", "power_W")),
]


def values(mask, row, base=None):
    return b"".join(si(v if base is None else v - (base[i] if base[i] is not None else 0))
                    for i, v in enumerate(row) if mask & (1 << i))


def key(schema, seq, at, slots):
    mask = sum(1 << i for i, v in enumerate(slots) if v is not None)
    return b"\x00" + u(schema) + u(1) + raw("SIM01") + u(1) + u(seq) + si(at) + u(mask) + values(mask, slots)


def delta(schema, base_seq, seq, at, base, slots, boot=1):
    present = sum(1 << i for i, v in enumerate(slots) if v is not None)
    changed = sum(1 << i for i, v in enumerate(slots) if v is not None and v != base[i])
    return b"\x01" + u(schema) + u(1) + raw("SIM01") + u(boot) + u(seq) + si(at) + u(base_seq) + u(present) + u(changed) + values(changed, slots, base)


def read_telem(b, bases, n):
    rd = fmt.R(b)
    mode, schema, version = rd.u8(), rd.u(), rd.u()
    station = rd.raw(rd.u()).decode("ascii")
    boot, seq, at = rd.u(), rd.u(), rd.s()
    scope = (schema, version, station, boot)
    if mode == 0:
        base, present = None, rd.u()
        changed = present
    elif mode == 1:
        base_seq, present, changed = rd.u(), rd.u(), rd.u()
        base = bases.get((scope, base_seq))
        if base is None:
            return "incomplete", None
    else:
        return "unsupported", None
    if present >= 1 << n or changed & ~present:
        return "invalid", None
    row = tuple(((rd.s() + (0 if base is None or base[i] is None else base[i])) if changed & (1 << i)
                 else (base[i] if base is not None else None)) if present & (1 << i) else None for i in range(n))
    assert rd.p == rd.end
    if mode == 0:
        bases[(scope, seq)] = row
    return "complete", row


def telemetry():
    result = {}
    for k, (name, initial, labels) in enumerate(SCHEMAS, 1):
        samples = [initial]
        for i in range(1, 8):
            a = list(initial)
            a[0] += i
            if i == 2:
                a[1] = None
            if i == 3:
                a[1] = 0
            samples.append(tuple(a))
        keys = [key(k, i, 900+i*10, row) for i,row in enumerate(samples)]
        ds = [keys[0]] + [delta(k, 0, i, 900+i*10, samples[0], row) for i,row in enumerate(samples[1:], 1)]
        n = len(initial)
        for i, b in enumerate(keys):
            assert read_telem(b, {}, n) == ("complete", samples[i])
        bases = {}
        for i in (0, 1, 3, 4, 5, 6, 7):  # missing middle does not poison later rows
            assert read_telem(ds[i], bases, n) == ("complete", samples[i])
        assert read_telem(ds[2], bases, n) == ("complete", samples[2])
        assert read_telem(ds[7], {}, n) == ("incomplete", None)
        other_boot = delta(k, 0, 7, 970, samples[0], samples[7], boot=2)
        assert read_telem(other_boot, bases, n) == ("incomplete", None)
        bases.clear()  # an approved expiry policy would evict the entire base context
        assert read_telem(ds[7], bases, n) == ("incomplete", None)
        assert read_telem(keys[0], bases, n) == ("complete", samples[0])
        assert read_telem(ds[3], bases, n)[1][1] == 0
        # Candidate independent regular block: full owned keyframe + framed rows and gap bitmap.
        # Use keyframe-relative encoded data for each retained sample; diagnostic framing is
        # included so this is a conservative complete cost (no mandatory fields elided).
        keep = (0, 1, 3, 4, 5, 6, 7)
        batch = u(len(samples)) + u(10) + bytes((sum(1 << i for i in keep),)) + b"".join(lp(ds[i]) for i in keep)
        rd, batch_bases = fmt.R(batch), {}
        assert (rd.u(), rd.u(), rd.u8()) == (8, 10, 0xfb)
        for i in keep:
            assert read_telem(rd.raw(rd.u()), batch_bases, n) == ("complete", samples[i])
        assert rd.p == rd.end

        # Existing A7 is a scalar chart carrier, not a schema/session baseline.
        # Measure equivalent first scalar value/time samples only; not other fields.
        data = ("DATASET", k, r.kv(r.DATA,TITLE=name, X0=900, DX=10), [(labels[0], [row[0] for row in samples])])
        a7 = stream([Chunk("r", ops=[data])])
        schema_bytes = json.dumps(labels, separators=(",",":")).encode("ascii")
        result[name] = {
            "legacy_a7_one_scalar_chart": a7,
            "lab_key_bytes": len(keys[0]),
            "lab_key_ieee_f32_body_same_exact_integer_values":
                len(keys[0]) - sum(len(si(x)) for x in initial) +
                len(b"".join(struct.pack(">f", x) for x in initial)),
            "lab_other_boot_delta_hex": other_boot.hex(),
            "lab_all_key_body_sum": sum(map(len, keys)),
            "lab_key_delta_body_sum": sum(map(len, ds)),
            "lab_batch_7_of_8_body": len(batch),
            "lab_batch_matched_7_unbatched_body": sum(len(ds[i]) for i in keep),
            "lab_cold_schema_bytes_plus_32B_pin": len(schema_bytes)+32,
            "lab_key_hex": keys[0].hex(), "lab_missing_field_hex": ds[2].hex(),
            "lab_zero_field_hex": ds[3].hex(), "lab_independent_batch_hex": batch.hex(),
            "late_join_before_next_base": "incomplete", "dropped_middle": "later observations complete",
        }
    pack = tplref.load_pack(ROOT / "spec" / "starter")
    profile = tplref.TplRef(215, slots={"call":"N0SIM","power_w":15})
    coarse = tplref.TplRef(215, slots={"call":"N0SIM","power_w":15,"grid":"AA00aa"})
    def carry(p):
        wd = stream([tplref.chunk(p)])
        received = tplref.find(decode(bytes.fromhex(wd["hex"])))[0]
        assert received.template == p.template and received.slots == p.slots
        return wd
    default, opt_in = carry(profile), carry(coarse)
    assert "grid" not in profile.slots and "qth" not in profile.slots
    heartbeat = result["heartbeat"]
    assert heartbeat["lab_key_hex"] != heartbeat["lab_zero_field_hex"]
    assert default == carry(profile)
    result["station215_keyed_slot_controls"] = {"legacy_ext67_location_omitted": default,
       "legacy_ext67_explicit_fictional_grid": opt_in, "main_pack_compiled": 215 in pack.templates}
    return result


def tier2():
    # This is a fabricated TLE, not imported satellite data.
    op = ("ORBIT", 99099, 25, 150000000, 510000, 200000, 1500, 300000, 2200000, 1500000000,
          1, 123, 0, 0, 3, -5, 10, "25001A", "SIM-ORBIT")
    tle = r.tle_unpack(op)
    assert r.tle_pack(*tle) == op
    assert all(len(x) == 69 for x in tle[1:])
    orbit = stream([Chunk("r", ops=[op])], [op])
    ground = ("GROUNDTRACK", 0, 28928160, 4, 60)
    orbit_track = stream([Chunk("r", ops=[op]), Chunk("D", ops=[ground])])
    track = r.ground_track(op, 28928160, 4, 60)
    assert len(track) == 5
    precision = {}
    for bits in (16,24):
        step = (1 << bits) - 1
        raw_points = b""
        worst = 0.0
        for lat, lon in track:
            for angle, bound in ((lat, 90),(lon,180)):
                n = round((angle + bound) * step / (2*bound))
                raw_points += n.to_bytes(bits//8, "big")
                worst = max(worst, abs(angle - (2*bound*n/step-bound)))
        precision[str(bits)] = {"sampled_axes_body": len(raw_points),
                                 "max_abs_quantization_deg_same_python_model": round(worst, 9),
                                 "lab_axes_hex": raw_points.hex()}
    # The registry names template 69, but pack 1 has no compiled visual template for it.
    tpl = tplref.TplRef(69)
    tplwire = stream([tplref.chunk(tpl)])
    template_known = 69 in tplref.load_pack(ROOT / "spec" / "starter").templates
    assert not template_known
    rows = [(f"SIM0{i+1}", 7074000+i*200, -10+i, 60+i) for i in range(6)]
    common = raw("SIM-REPORTER") + raw("SIM-RECEIVER") + u(120) + raw("FT8")
    body = [raw(c) + u(f) + si(snr) + u(t) for c,f,snr,t in rows]
    single = [common + b for b in body]
    batch = common + u(len(body)) + b"".join(lp(b) for b in body)
    weather_source = "SIM-SENSOR 2025-01-01T00:00Z: Kp 3; forecast; uncertainty unknown"
    measured = (0, 3, None) # time, Kp, uncertainty
    typed_wx = [u(1), raw("SIM-SENSOR"), si(measured[0]), u(1), u(measured[1]), u(1)]
    return {"legacy_orbit": orbit, "legacy_orbit_groundtrack": orbit_track,
            "synthetic_tle_lines_bytes": sum(map(len, tle[1:])), "track_samples": len(track),
            "axes_precision": precision,
            "legacy_ext67_empty_template69_placeholder_only": tplwire,
            "main_pack_has_compiled_template69": template_known,
            "lab_spot_single_min_max_body": [min(map(len,single)),max(map(len,single))],
            "lab_spot_six_individual_body_sum": sum(map(len,single)),
            "lab_spot_six_shared_batch_body": len(batch), "lab_spot_batch_hex": batch.hex(),
            "legacy_spacewx_inert_text": lex(weather_source),
            "lab_spacewx_scalar_body": sum(map(len,typed_wx)),
            "matrix": "not encoded or measured; defer pending data/rights/scope",
            "orbit_compare": "one native SGP4 implementation; no independent propagation/rights qualification"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare against checked in exact JSON")
    args = parser.parse_args()
    out = {
        "declared_baseline": "8f76abfec1c27b409e74d3259644c4fde3b1384c",
        "note": "Legacy_* values use stock main codecs; lab_* are isolated, not V1 allocations; no RF bytes measured.",
        "P3-LOGBOOK": log_rows(), "P3-WEATHER-APRS": weather_and_aprs(),
        "P3-TELEM-SERIES": telemetry(), "P3-TIER2": tier2(),
    }
    data = json.dumps(out, indent=2, sort_keys=True) + "\n"
    if args.check:
        assert (HERE/"vectors.json").read_text() == data, "domain vectors differ"
        print("Phase 3 domain vectors match.")
    else:
        print(data, end="")


if __name__ == "__main__":
    main()
