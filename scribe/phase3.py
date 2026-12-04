"""Phase-3 (mapping) outputs and measurements -> samples/p3/*, results.json['maps']."""
import gzip
import json
import re
from pathlib import Path

import zstandard as zstd
from PIL import Image

import samples3 as S3
from scribe import format as F, maps
from scribe.render import render_png, surface_to_pil
from measure import LINKS, fmt_t

ROOT = Path(__file__).parent
OUT = ROOT / "samples" / "p3"
OUT.mkdir(parents=True, exist_ok=True)


def zs(b):
    return len(zstd.ZstdCompressor(level=19, write_checksum=False, write_content_size=False,
                                   write_dict_id=False).compress(b))


def gz(b):
    return len(gzip.compress(b, 9, mtime=0))


def mini(xml):
    return re.sub(r">\s+<", "><", xml).strip().encode()


def rec_ops(doc):
    return [op for c in doc if c.type == "r" for op in c.ops]


def sizes(doc):
    return {"raw": len(F.encode(doc)), "robust": len(F.encode(doc, compress="robust")),
            "dict": len(F.encode(doc, compress="dict"))}


def _sar_records(prec, pts):
    """the SAR scenario's records (9 waypoints, a route, an area, the 540-point track) at one precision"""
    b = S3.Builder(100, 100)
    m = S3.MapBuilder(b, precision=prec)
    ids = {}
    for name, sym, n, e, ele, cmt in S3.SAR_WAYPOINTS:
        lat, lon = S3.d(n, e)
        ids[name] = m.waypoint(lat, lon, name, sym, ele_m=ele, time=S3.T0 + 1800, comment=cmt)
    m.route([ids[n] for n in S3.ROUTE], "Team 3 route")
    m.area(S3.AREA_RING, "SEARCH AREA 1")
    m.track(pts, "Team 2 GPS")
    return b.build(include=("H", "r"))


def precision_costs():
    """Byte cost per precision level. The track is regenerated *unrounded* (what a receiver with cm-level fixes
    would log); GPS noise is 2 m (1 sigma), so the finer levels spend their bits on real noise, which is the
    honest worst case. Real RTK tracks are smoother and cost less at the fine levels."""
    pts = S3.synth_track(digits=None)
    out = {"track_points": len(pts), "levels": {}, "coordinate_only": {}, "elevation_only": {}, "time_only": {}}
    for name, pr in (("standard", maps.PREC_STANDARD), ("fine", maps.PREC_FINE), ("survey", maps.PREC_SURVEY)):
        doc = _sar_records(pr, pts)
        tb = S3.Builder(100, 100)
        S3.MapBuilder(tb, precision=pr).track(pts, "t")
        tdoc = tb.build(include=("H", "r"))
        out["levels"][name] = {
            "coord_unit_m": round(pr.coord_m, 4), "ele_unit_m": maps.ELE_UNIT_M[pr.ele], "time_unit_s": maps.TIME_UNIT_S[pr.time],
            "sar_records": sizes(doc), "track_only": sizes(tdoc),
            "track_bytes_per_point": round(len(F.encode(tdoc, compress="robust")) / len(pts), 2)}
    base = out["levels"]["standard"]["track_only"]["raw"]
    for name in out["levels"]:
        lv = out["levels"][name]
        lv["track_vs_standard_pct"] = round(100 * (lv["track_only"]["raw"] / base - 1), 1)
    for lvl in range(4):
        tb = S3.Builder(100, 100)
        S3.MapBuilder(tb, precision=maps.Prec(lvl, 0, 0)).track(pts, "t")
        out["coordinate_only"][f"{maps.COORD_UNIT_DEG[lvl]:g} deg ({maps.Prec(lvl).coord_m:.3g} m)"] = len(F.encode(tb.build(include=("H", "r"))))
    for lvl in range(4):
        tb = S3.Builder(100, 100)
        S3.MapBuilder(tb, precision=maps.Prec(0, lvl, 0)).track(pts, "t")
        out["elevation_only"][f"{maps.ELE_UNIT_M[lvl]:g} m"] = len(F.encode(tb.build(include=("H", "r"))))
    for lvl in range(4):
        tb = S3.Builder(100, 100)
        S3.MapBuilder(tb, precision=maps.Prec(0, 0, lvl)).track(pts, "t")
        out["time_only"][f"{maps.TIME_UNIT_S[lvl]:g} s"] = len(F.encode(tb.build(include=("H", "r"))))
    # the precision byte itself: one waypoint at each level
    one = {}
    for name, pr in (("standard", maps.PREC_STANDARD), ("fine", maps.PREC_FINE), ("survey", maps.PREC_SURVEY),
                     ("survey+NAD83", maps.Prec(2, 3, 3, 1))):
        tb = S3.Builder(100, 100)
        S3.MapBuilder(tb, precision=pr).waypoint(36.1917123, -82.7000123, "A", ele_m=512.345, time=S3.T0)
        one[name] = len(F.encode(tb.build(include=("H", "r"))))
    out["one_waypoint"] = one
    return out


def main():
    R = {}
    # -------- demo maps
    docs = {}
    for name, fn in (("sar", S3.sar_map), ("ham", S3.ham_map)):
        b = fn()
        doc = b.build()
        by = F.encode(doc)
        (OUT / f"{name}.sbrd").write_bytes(F.as_file(by))
        render_png(F.decode(by), str(OUT / f"{name}.png"), scale=1.5)
        docs[name] = doc
        full = sizes(doc)
        recdoc = fn().build(include=("H", "r"))
        R[name] = {"full": full, "records_only": sizes(recdoc), "png": f"samples/p3/{name}.png"}

    # Compare label placement on the same map, using the receiver for both views.
    crowded = S3.ham_map(avoid_collisions=False).build()
    before = surface_to_pil(render_png(crowded, scale=1.5)).convert("RGB")
    with Image.open(OUT / "ham.png") as after:
        comparison = Image.new("RGB", (before.width + 10 + after.width, after.height), "white")
        comparison.paste(before, (0, 0))
        comparison.paste(after, (before.width + 10, 0))
        comparison.save(OUT / "ham_before_after.png")

    # same scenario with the track simplified to 5 m
    b5 = S3.sar_map(simplify_m=5.0, elev_res_m=1.0)
    R["sar_dp5"] = {"records_only": sizes(b5.build(include=("H", "r"))), "full": sizes(b5.build())}
    # -------- SAR data as GPX / KML
    ops = rec_ops(docs["sar"])

    def e6(records, orig_track):
        """Baseline GPX records at 1e-6 deg: waypoints/routes/areas from the e5 values, the track from the
        original (unquantised) 6-decimal points, so GPX gets real digits rather than padded zeros."""
        out = []
        for r in records:
            if r[0] == "WPT":
                out.append((r[0], r[1], r[2] * 10, r[3] * 10, *r[4:]))
            elif r[0] == "ROUTE":
                out.append((*r[:4], [it if it[0] == "w" else ("p", it[1] * 10, it[2] * 10) for it in r[4]], *r[5:]))
            elif r[0] == "GTRACK":
                sg = [(round(p[0] * 1e6), round(p[1] * 1e6), round(p[2] * 10), int(p[3])) for p in orig_track]
                out.append((*r[:4], [sg]))
            else:
                out.append(r)
        return out
    gx = maps.gpx_export(e6(ops, S3.synth_track()), precision=6, unit=1e6)
    gm = mini(gx)
    gp = gx.encode()
    (OUT / "sar.gpx").write_text(gx)
    km = maps.kml_export(ops)
    (OUT / "sar.kml").write_text(km)
    rec = R["sar"]["records_only"]
    R["sar"]["gpx"] = {"pretty": len(gp), "minified": len(gm), "gzip": gz(gm), "zstd19": zs(gm),
                       "pretty_gzip": gz(gp), "pretty_zstd19": zs(gp)}
    R["sar"]["kml"] = {"pretty": len(km.encode()), "zstd19": zs(mini(km))}
    R["sar"]["ratio_vs_gpx_zstd"] = round(R["sar"]["gpx"]["zstd19"] / rec["robust"], 2)

    # -------- track-only comparison (540 pts)
    pts = S3.synth_track()
    T = {}
    for label, kw in (("full (1e-5 deg, 0.1 m ele)", {}), ("ele 1 m", {"elev_res_m": 1.0}),
                      ("DP 2 m", {"simplify_m": 2.0, "elev_res_m": 1.0}),
                      ("DP 5 m", {"simplify_m": 5.0, "elev_res_m": 1.0}),
                      ("DP 10 m", {"simplify_m": 10.0, "elev_res_m": 1.0}),
                      ("DP 25 m", {"simplify_m": 25.0, "elev_res_m": 1.0})):
        b = S3.Builder(100, 100)
        m = S3.MapBuilder(b)
        m.track(pts, "t", **kw)
        doc = b.build(include=("H", "r"))
        kept = maps.simplify_dp(pts, kw["simplify_m"]) if "simplify_m" in kw else pts
        base = [(round(p[0] * 1e6), round(p[1] * 1e6), round(p[2] * 10), int(p[3])) for p in kept]
        gp = maps.gpx_export([("GTRACK", 1, "t", 3, [base])], precision=6, unit=1e6)
        T[label] = {"points": len(kept), "scribe_raw": len(F.encode(doc)),
                    "scribe_robust": len(F.encode(doc, compress="robust")),
                    "gpx_min": len(mini(gp)), "gpx_gzip": gz(mini(gp)), "gpx_zstd19": zs(mini(gp))}
        if "simplify_m" in kw:
            T[label]["max_dev_m"] = round(maps.max_deviation_m(pts, kept), 2)
    R["track"] = T

    # -------- precision levels (SPEC 15.8): byte cost on the SAR data, GPS-grade noise, unquantised source
    R["precision"] = precision_costs()

    # -------- airtime
    pay = {"SCRIBE SAR map (full, robust)": R["sar"]["full"]["robust"],
           "SCRIBE SAR records only": R["sar"]["records_only"]["robust"],
           "GPX+zstd (SAR data)": R["sar"]["gpx"]["zstd19"], "GPX (min)": R["sar"]["gpx"]["minified"],
           "SCRIBE ham map (full, robust)": R["ham"]["full"]["robust"]}
    A = {}
    for n, t, o, *_ in LINKS:
        if n.split()[0] in ("JS8Call", "FSQ", "AX.25", "VARA", "KG-STV"):
            A[n] = {k: f"{fmt_t(v / t)} / {fmt_t(v / o)}" for k, v in pay.items()}
    R["airtime"] = {"payload_B": pay, "links": A}

    json.dump(R, open(OUT / "maps_results.json", "w"), indent=1)
    rj = ROOT / "results.json"
    if rj.exists():
        all_ = json.load(open(rj)); all_["maps"] = R
        json.dump(all_, open(rj, "w"), indent=1, default=str)
    return R


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ("sar", "ham", "track")}, indent=1))
