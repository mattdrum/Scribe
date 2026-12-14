#!/usr/bin/env python3
"""Build the starter pack: manifest, compiled pack, previews, contact sheets and the byte-cost tables.

    python tools/build_starter.py            # writes spec/starter/* and samples/starter/*
    python tools/build_starter.py --check    # the committed manifest and pack data match the code (CI)
    python tools/build_starter.py --pack     # only spec/starter (no previews)
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import starter_cost_docs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from scribe import blocks as BL  # noqa: E402
from scribe import templates as T  # noqa: E402
from scribe import themes as TH  # noqa: E402
from scribe import tplref as TR  # noqa: E402
from scribe.asm import disassemble  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.format import decode  # noqa: E402
from trim_samples import encode_sample as encode
from scribe.render import render_png, surface_to_pil  # noqa: E402

SPEC = ROOT / "spec" / "starter"
OUT = ROOT / "samples" / "starter"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(n, bold=False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, n)
    except OSError:
        return ImageFont.load_default()


def build_pack(write=True):
    manifest, compiled = T.build_pack()
    sbtp = SPEC / TR.SBTP_NAME
    tmp = SPEC / "_tmp.sbtp"
    SPEC.mkdir(parents=True, exist_ok=True)
    n = TR.save_sbtp(compiled, tmp, T.PACK_ID)
    data = tmp.read_bytes()
    tmp.unlink()
    manifest["sbtp"] = {"file": TR.SBTP_NAME, "bytes": n, "sha256": hashlib.sha256(data).hexdigest(),
                        "entries": len(compiled)}
    mtxt = json.dumps(manifest, indent=1, sort_keys=False) + "\n"
    if write:
        sbtp.write_bytes(data)
        (SPEC / TR.MANIFEST_NAME).write_text(mtxt)
    return manifest, compiled, data, mtxt


def vectors():
    """known-answer vectors: slot encodings, field formats and template references (spec/starter/vectors.json)"""
    from scribe import slots as SL
    from scribe.format import R
    out = {"slots": [], "fields": [], "tplref": []}
    for name, val in (("call", "K2XYZ"), ("grid", "FN42cd"), ("grid", "FN31"), ("date", "2026-12-02"), ("utc", "1432"),
                      ("band", "20 m"), ("mode", "FT8"), ("mode", "Olivia"), ("rst_s", "599"), ("rst_s", "59"), ("rst_s", "-06"),
                      ("freq", "14.074"), ("freq", "7.0745"), ("power_w", 5), ("qsl_req", "TNX QSL")):
        raw = SL.encode_slots({name: val})
        out["slots"].append({"slot": name, "value": val, "encoded_hex": raw.hex(), "bytes": len(raw),
                             "decoded": SL.decode_slots(R(raw))[0][name]})
    q = [dict(call="W1AW", utc="1432", band="20 m", mode="FT8", rst_s="-06", rst_r="-11")]
    raw = SL.encode_slots({"qsos": q})
    out["slots"].append({"slot": "qsos", "value": q, "encoded_hex": raw.hex(), "bytes": len(raw),
                         "decoded": SL.decode_slots(R(raw))[0]["qsos"]})
    flat = SL.flat({"call": "K2XYZ", "qth": "Newington, CT"})
    for fmt in ("{call}", "{call} {name}", "{name|OM}", "{call}{? - {qth}?}{? - {grid}?}", "{grid}"):
        out["fields"].append({"format": fmt, "slots": {"call": "K2XYZ", "qth": "Newington, CT"}, "expands_to": SL.expand_field(fmt, flat)})
    for name, ref in (
        ("minimal", TR.TplRef(5, None, {}, {"call": "K2XYZ"})),
        ("theme_and_accent", TR.TplRef(1, 7, {"accent": "#e63946"}, {"call": "K2XYZ", "grid": "FN42cd"})),
        ("pota_spot", TR.TplRef(9, None, {}, {"call": "K2XYZ", "their_call": "W1AW", "park_ref": "K-4571", "band": "40 m", "mode": "SSB",
                                             "date": "2026-12-02", "utc": "1432", "rst_s": "59", "rst_r": "57"})),
    ):
        ref.slots = {k: SL.norm(k, v) for k, v in ref.slots.items()}
        raw = TR.encode(ref)
        out["tplref"].append({"name": name, "template": ref.template, "theme": ref.theme, "overrides": ref.overrides,
                              "slots": ref.slots, "payload_hex": raw.hex(), "bytes": len(raw)})
    (SPEC / "vectors.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


def check():
    manifest, compiled, data, mtxt = build_pack(write=False)
    ok = True
    cur_m = SPEC / TR.MANIFEST_NAME
    cur_b = SPEC / TR.SBTP_NAME
    if not cur_m.is_file() or cur_m.read_text() != mtxt:
        print("starter manifest is stale: run tools/build_starter.py")
        ok = False
    if not cur_b.is_file() or cur_b.read_bytes() != data:
        print("starter pack data is stale: run tools/build_starter.py")
        ok = False
    starter_cost_docs.sync(check=True)
    print("starter pack up to date" if ok else "starter pack out of date")
    return 0 if ok else 1


def pil_of(doc, scale=1.0):
    raw = encode(doc, file=True)
    return surface_to_pil(render_png(decode(raw), scale=scale)).convert("RGB"), raw


def sizes_for(key, theme=None, **over):
    ex = T.example(key, **over)
    a = T.fill(key, theme=theme, **ex)
    b = T.fill_ref(key, theme=theme, **ex)
    ra, rb = encode(a, file=True), encode(b, file=True)
    ref = next(c for c in decode(rb) if c.type == "x" and c.ext_id == TR.EXT_ID)
    return len(ra), len(rb), len(ref.data), ex


def grid_sheet(cells, cols, cw, ch, pad=8, title=None, label_h=16):
    rows = (len(cells) + cols - 1) // cols
    th = 30 if title else 0
    W = cols * (cw + pad) + pad
    H = th + rows * (ch + label_h + pad) + pad
    sheet = Image.new("RGB", (W, H), "#f2f2ee")
    d = ImageDraw.Draw(sheet)
    if title:
        d.text((pad, 7), title, fill="#222", font=font(15, True))
    for i, (im, label) in enumerate(cells):
        r, c = divmod(i, cols)
        x = pad + c * (cw + pad)
        y = th + pad + r * (ch + label_h + pad)
        im = im.copy()
        im.thumbnail((cw, ch), Image.LANCZOS)
        sheet.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
        d.text((x, y + ch + 1), label, fill="#333", font=font(10))
    return sheet


def previews():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "templates").mkdir(parents=True)
    (OUT / "blocks").mkdir()
    (OUT / "themes").mkdir()
    for t in T.TEMPLATES.values():
        key = t["key"]
        d = OUT / "templates" / key
        d.mkdir()
        ex = T.example(key)
        a = T.fill(key, **ex)
        if a.starter_warnings:
            print("WARN", key, a.starter_warnings)
        im, raw = pil_of(a)
        (d / f"{key}.sbrd").write_bytes(raw)
        im.save(d / f"{key}.png", optimize=True)
        b = T.fill_ref(key, **ex)
        im2, raw2 = pil_of(b)
        (d / f"{key}.ref.sbrd").write_bytes(raw2)
        if list(im.getdata()) != list(im2.getdata()):
            print("MISMATCH fill vs ref", key)

    # theme swatches: one template under every theme
    th_ims = []
    for thid, th in TH.THEMES.items():
        im, raw = pil_of(T.fill("classic-l", theme=thid, **T.example("classic-l")))
        im.save(OUT / "themes" / f"{th['key']}.png", optimize=True)
        th_ims.append((im, f"{thid} {th['key']}: {th['label']}"))
    grid_sheet(th_ims, 4, 300, 190, title="Themes: classic-l under each of the 14 themes").save(OUT / "themes_sheet.png", optimize=True)

    # combination matrices
    for orient, suffix in (("landscape", "l"), ("portrait", "p")):
        fams = [f for f in T.FAMILIES if f"{f}-{suffix}" in T.TEMPLATES]
        cw, ch = (200, 128) if suffix == "l" else (128, 200)
        lab = 92
        cols = len(TH.THEMES)
        W = lab + cols * (cw + 4) + 4
        H = 44 + len(fams) * (ch + 4) + 4
        mat = Image.new("RGB", (W, H), "#f2f2ee")
        dr = ImageDraw.Draw(mat)
        for j, (thid, th) in enumerate(TH.THEMES.items()):
            dr.text((lab + j * (cw + 4) + 3, 6), f"{thid} {th['key']}", fill="#222", font=font(11, True))
            dr.text((lab + j * (cw + 4) + 3, 22), th["label"][:26], fill="#555", font=font(8))
        for i, fam in enumerate(fams):
            key = f"{fam}-{suffix}"
            y = 44 + i * (ch + 4)
            dr.text((4, y + ch // 2 - 6), fam, fill="#222", font=font(12, True))
            for j, thid in enumerate(TH.THEMES):
                im, _ = pil_of(T.fill(key, theme=thid, **T.example(key)), 0.5)
                im.thumbnail((cw, ch), Image.LANCZOS)
                mat.paste(im, (lab + j * (cw + 4) + 2, y))
        mat.save(OUT / f"matrix_{orient}.png", optimize=True)
        print("matrix", orient, mat.size, flush=True)

    # blocks
    blk_ims = []
    for name, (_fn, (w, h), label, pdef, _s) in BL.BLOCKS.items():
        if name in ("page",):
            continue
        params = {"badge": {"kind": "pota"}, "icon": {"name": "star"}, "frame": {"style": "double"},
                  "panel": {"style": "titled", "title": "PANEL"}, "banner": {"text": "CONFIRMING OUR QSO"},
                  "kv": {"label": "GRID", "fmt": "{grid}"}, "text_line": {"fmt": "{name}  {qth}"}}.get(name, {})
        if name == "qso_table":
            params = {"rows": 3, "src": "list"}
        pad = 10
        th = TH.get(1)
        b = Builder(w + 2 * pad, h + 2 * pad, bg=th["colors"]["paper"])
        ex = T.example("classic-l")
        ex["qsos"] = T.EX_QSOS[:3]
        ctx = BL.place(b, name, pad, pad, w, h, theme=1, slots=ex, **params)
        doc = b.build()
        for c in ctx.chunks:
            doc.append(c)
        im, raw = pil_of(doc, 1.5)
        (OUT / "blocks" / f"{name}.sbrd").write_bytes(raw)
        im.save(OUT / "blocks" / f"{name}.png", optimize=True)
        blk_ims.append((im, f"{name}: {len(raw)} B"))
    grid_sheet(blk_ims, 4, 300, 150, title="Drop-in blocks (parchment theme, example data, bytes as a standalone message)").save(
        OUT / "blocks_sheet.png", optimize=True)

    # block variants: icons, badges, separators, frames, headers
    var = []
    for ic in sorted(BL.ICONS):
        b = Builder(64, 64, bg="#f6edd6")
        BL.place(b, "icon", 4, 4, 56, 56, theme=1, name=ic)
        var.append((pil_of(b.build(), 1.5)[0], f"icon {ic}"))
    for kind in ("pota", "sota", "iota", "sat", "contest", "dx", "meet", "swl", "xmas"):
        b = Builder(86, 104, bg="#f6edd6")
        BL.place(b, "badge", 5, 5, 76, 92, theme=1, kind=kind, slots=T.example("classic-l"), **{})
        var.append((pil_of(b.build(), 1.5)[0], f"badge {kind}"))
    for st in ("line", "double", "dots", "diamonds", "wave", "stars"):
        b = Builder(200, 20, bg="#f6edd6")
        BL.place(b, "separator", 5, 5, 190, 10, theme=1, style=st)
        var.append((pil_of(b.build(), 1.5)[0], f"separator {st}"))
    for st in ("thin", "single", "double", "rounded", "dashed", "corners", "rope", "lights", "stitched", "thick"):
        b = Builder(140, 70, bg="#f6edd6")
        BL.place(b, "frame", 10, 10, 120, 50, theme=1, style=st)
        var.append((pil_of(b.build(), 1.5)[0], f"frame {st}"))
    grid_sheet(var, 8, 130, 100, title="Block variants: icons, badges, separators, frames").save(OUT / "block_variants_sheet.png", optimize=True)


def costs(rows):
    """byte-cost tables (markdown + json)"""
    lines = ["# Starter pack byte costs", "",
             "Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks "
             "that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates "
             "map, QR and equipment list itself). Example data is the gallery's K2XYZ stand-in; bytes are file form, default encoder.", "",
             "| Template | Filled-in | By reference | Slots only | Saved |", "|---|---:|---:|---:|---:|"]
    tot_f = tot_r = 0
    for r in rows:
        lines.append(f"| `{r['key']}` | {r['filled']} | {r['ref']} | {r['slots_only']} | {100 - 100 * r['ref'] // r['filled']}% |")
        tot_f += r["filled"]
        tot_r += r["ref"]
    n = len(rows)
    lines += ["", f"Average over {n} templates: filled-in {tot_f // n} B, by reference {tot_r // n} B "
              f"({100 - 100 * tot_r // tot_f}% smaller).", ""]
    # per theme
    lines += ["## Cost per theme", "",
              "Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, "
              "ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes "
              "for the first palette override + 4 for each further role.", "",
              "| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |", "|---|---:|---:|---:|---:|---:|"]
    per_theme = {}
    for thid, th in TH.THEMES.items():
        fs, rs = [], []
        for t in T.TEMPLATES.values():
            ex = T.example(t["key"])
            fs.append(len(encode(T.fill(t["key"], theme=thid, **ex), file=True)))
            rs.append(len(encode(T.fill_ref(t["key"], theme=thid, **ex), file=True)))
        per_theme[th["key"]] = {"filled_avg": sum(fs) // len(fs), "filled_min": min(fs), "filled_max": max(fs),
                                "ref_avg": sum(rs) // len(rs)}
        lines.append(f"| {th['label']} | {thid} | {sum(fs) // len(fs)} | {min(fs)}-{max(fs)} | {sum(rs) // len(rs)} | 1 |")
        print(f"  theme {th['key']}: filled avg {sum(fs) // len(fs)}, ref avg {sum(rs) // len(rs)}", flush=True)
    # overrides
    ex = T.example("classic-l")
    b0 = len(encode(T.fill_ref("classic-l", **ex), file=True))
    b1 = len(encode(T.fill_ref("classic-l", accent="#e63946", **ex), file=True))
    b2 = len(encode(T.fill_ref("classic-l", theme=3, accent="#e63946", overrides={"head": "#223344"}, **ex), file=True))
    lines += ["", "## Overrides", "",
              f"`classic-l` by reference: default theme {b0} B; with one accent override {b1} B (+{b1 - b0}); "
              f"theme 3 + accent + head override {b2} B (+{b2 - b0}).", ""]
    # combinations
    nt, nth = len(T.TEMPLATES), len(TH.THEMES)
    lines += ["## Combinations", "",
              f"{nt} templates x {nth} themes = **{nt * nth}** ready combinations, before any palette override. Any of the 12 palette roles can "
              f"be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still "
              f"costs the same few bytes by reference.", ""]
    (SPEC / "COSTS.md").write_text("\n".join(lines))
    (SPEC / "costs.json").write_text(json.dumps({"templates": rows, "themes": per_theme, "combinations": nt * nth}, indent=1) + "\n")
    return tot_f // n, tot_r // n


def shipped_costs():
    """Measure the final TPLREF payloads and label the published contact sheet."""
    rows, cells = [], []
    for key in T.TEMPLATES:
        stem = OUT / "templates" / key / key
        filled = stem.with_suffix(".sbrd").stat().st_size
        wire = stem.with_suffix(".ref.sbrd").read_bytes()
        ref = next(c for c in decode(wire) if c.type == "x" and c.ext_id == TR.EXT_ID)
        rows.append(dict(key=key, filled=filled, ref=len(wire), slots_only=len(ref.data)))
        with Image.open(stem.with_suffix(".png")) as image:
            cells.append((image.convert("RGB"), f"{key}  {filled} B / ref {len(wire)} B"))
    grid_sheet(cells, 4, 300, 300, title="SCRIBE starter pack: every template, default theme (filled-in bytes / by-reference bytes)").save(
        OUT / "contact_sheet.png", optimize=True)
    result = costs(rows)
    starter_cost_docs.sync()
    return result


def main():
    if "--shipped-costs" in sys.argv:
        shipped_costs()
        return
    if "--check" in sys.argv:
        sys.exit(check())
    _, compiled, data, _ = build_pack()
    vectors()
    print(f"pack: {len(compiled)} compiled templates, {len(data)} B; manifest {len((SPEC / TR.MANIFEST_NAME).read_bytes())} B")
    import subprocess
    # the dictionary manifest lists the pack's files with their hashes (dictionary id 7); keep it in step
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_manifest.py")], check=True, stdout=subprocess.DEVNULL)
    if "--pack" in sys.argv:
        return
    TR.uninstall(1)
    previews()
    af, ar = shipped_costs()
    print(f"average filled {af} B, by reference {ar} B")


if __name__ == "__main__":
    main()
