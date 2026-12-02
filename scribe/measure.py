"""Builds all samples, renders them, measures encodings and computes airtime.
Writes samples/*.png, results.md, results.json and comparison_chart.png."""
import gzip
import io
import json
import math
import random
import zlib
from pathlib import Path

import brotli
import numpy as np
import zstandard as zstd
from PIL import Image

import samples_gen as S
from scribe import format as F
from scribe.format import encode, decode, Chunk
from scribe.render import render_png, surface_to_pil
from scribe.svgio import to_svg, compile_svg
import spline_bench

OUT = Path(__file__).parent
SAMP = OUT / "samples"
SAMP.mkdir(exist_ok=True)

# ------------------------------------------------------------------ compressors
def deflate(b):
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    return c.compress(b) + c.flush()


def br(b):
    return brotli.compress(b, quality=11, lgwin=16)


def zs(b, d=None):
    p = zstd.ZstdCompressor(level=19, dict_data=d, write_checksum=False,
                            write_content_size=False, write_dict_id=False)
    return p.compress(b)


def zs_rt(b, d):
    c = zs(b, d)
    dd = zstd.ZstdDecompressor(dict_data=d)
    assert dd.decompressobj().decompress(c) == b
    return c


# ------------------------------------------------------------------ corpus
def diagram_variant(rng):
    s = S.DIAGRAM_SVG
    for old, choices in [("HF RIG", ["HF RIG", "IC-7300", "FT-991A", "K3S", "TS-590"]),
                         ("PC / SCRIBE", ["PC / SCRIBE", "LAPTOP", "RPi 5", "TABLET"]),
                         ("13.8 V PSU", ["13.8 V PSU", "LiFePO4 BATT", "SOLAR + BATT"]),
                         ("DIPOLE", ["DIPOLE", "EFHW", "VERTICAL", "LOOP"]),
                         ("#90caf9", ["#90caf9", "#a5d6a7", "#ffcc80", "#ce93d8"]),
                         ("STATION BLOCK DIAGRAM", ["STATION BLOCK DIAGRAM", "PORTABLE SETUP", "EOC STATION 2"])]:
        s = s.replace(old, rng.choice(choices))
    for k in ("40", "255", "470"):
        s = s.replace(f'x="{k}"', f'x="{int(k) + rng.randint(-15, 15)}"', 1)
    return s


def corpus(n=150, seed=1000):
    fams = {"qsl": [], "ics213": [], "map": [], "anim": [], "diagram": []}
    for i in range(n):
        rng = random.Random(seed + i)
        fams["qsl"].append(encode(S.qsl(rng).build(include=("H", "S", "D", "A"))))
        fams["ics213"].append(encode(S.ics213(rng).build(include=("H", "S", "D", "A"))))
        fams["map"].append(encode(S.mapsketch(rng).build()))
        b = S.animation(rng)
        fams["anim"].append(encode(b.build()))
        fams["diagram"].append(encode(compile_svg(diagram_variant(rng))))
    # template field messages
    fams["fields"] = []
    qb, ib = S.qsl(), S.ics213()
    for i in range(n):
        rng = random.Random(seed + 5000 + i)
        fams["fields"].append(encode([qb.fields_chunk(1, S.qsl_fields(rng, False))]))
        fams["fields"].append(encode([ib.fields_chunk(2, S.ics_values(rng, False))]))
    return fams


def train(samples, size):
    return zstd.train_dictionary(size, samples, level=19)


# ------------------------------------------------------------------ raster
def psnr(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    mse = ((a - b) ** 2).mean()
    return 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)


def raster_sizes(img):
    out = {}
    def enc(fmt, **kw):
        bio = io.BytesIO(); img.save(bio, fmt, **kw); return bio.getvalue()
    def dec(data):
        return Image.open(io.BytesIO(data)).convert("RGB")
    out["PNG"] = (len(enc("PNG", optimize=True)), 99.0)
    q8 = img.quantize(64, dither=Image.Dither.NONE)
    bio = io.BytesIO(); q8.save(bio, "PNG", optimize=True)
    out["PNG-8 (64 col)"] = (len(bio.getvalue()), psnr(img, q8.convert("RGB")))
    for q in (60, 30):
        d = enc("JPEG", quality=q, optimize=True, subsampling=2)
        out[f"JPEG q{q}"] = (len(d), psnr(img, dec(d)))
    for q in (60, 30):
        d = enc("WEBP", quality=q, method=6)
        out[f"WebP q{q}"] = (len(d), psnr(img, dec(d)))
    for q in (40, 20):
        d = enc("AVIF", quality=q, speed=2)
        out[f"AVIF q{q}"] = (len(d), psnr(img, dec(d)))
    return out


def render_img(doc, size, t=0.0, templates=None):
    return surface_to_pil(render_png(doc, size=size, t=t, templates=templates))


# ------------------------------------------------------------------ links
# (name, typical B/s, optimistic B/s, note, source ids)
LINKS = [
    ("JS8Call Normal (text, base64 payload)", 0.8, 1.1, "15 s frames, ~16-22 chars/frame x 6 bit; est.", ["js8"]),
    ("FSQ 3 / 6 baud (base64 payload)", 2.25, 4.5, "30 / 60 WPM x 6 bit/char; est.", ["fsq"]),
    ("ARDOP 2000 (ARQ)", 28, 171, "sim: MPG 10 dB / WGN 20 dB", ["wlsim", "ardop"]),
    ("AX.25 1200 AFSK (connected)", 57, 83, "measured PACLEN128/MAXFRAME2 / sim", ["wb2osz", "wlsim"]),
    ("KG-STV MSK 1200 (FEC / no FEC)", 75, 150, "1200 bd MSK; conv. code ~halves", ["kgstv"]),
    ("D-STAR DV slow data", 60, 119, "~950 bps max; typical est.", ["dstar"]),
    ("VARA HF 500", 108, 172, "sim: MPG 10 dB / WGN 20 dB", ["wlsim", "vara"]),
    ("AX.25 9600 G3RUH", 125, 1015, "TARPN maxframe1 / AX.25 v2.2 big window", ["tarpn", "wb2osz"]),
    ("PACTOR 3", 167, 312, "sim: MPG 10 dB / WGN 20 dB", ["wlsim"]),
    ("VARA HF 2300", 200, 683, "sim: MPG 10 dB / WGN 20 dB (peak lvl16 881)", ["wlsim", "vara"]),
    ("HamDRM/EasyPal (B-16QAM / A-64QAM)", 242, 795, "2320 bps -20% lead-in / 6360 bps", ["dsstv", "easypal"]),
    ("PACTOR 4", 367, 510, "sim: MPG 10 dB / WGN 20 dB", ["wlsim"]),
    ("M17 packet (4FSK 9600)", 562, 625, ">4.5 kbps net / 5 kbps", ["m17"]),
    ("VARA FM wide", 1000, 2667, "sim: 15 dB v3 / 40 dB v4", ["wlsim"]),
]
SSTV = [("Robot 36", 36, "320x240"), ("Martin M2", 58, "320x256"), ("Robot 72", 72, "320x240"),
        ("PD90", 90, "320x256"), ("Scottie S1", 110, "320x256"), ("Martin M1", 114, "320x256"),
        ("PD120", 126, "640x496"), ("PD180", 187, "640x496"), ("PD290", 289, "800x616")]
SOURCES = {
    "sstv": "https://en.wikipedia.org/wiki/Slow-scan_television (mode table; PD timings from G4IJE)",
    "wlsim": "https://winlink.org/sites/default/files/a_winlink_digital_mode_performance_comparison_based_on_the_ionis_sim_hf_vhf_channel_simulator_-_july_5_2020_0.pdf (N5TW, net bytes/min after FEC+ARQ)",
    "vara": "https://www.sigidwiki.com/wiki/VARA_HF (speed level table)",
    "ardop": "https://winlink.org/sites/default/files/downloads/_ardop_specification.pdf",
    "wb2osz": "https://raw.githubusercontent.com/wb2osz/direwolf/master/doc/Why-is-9600-only-twice-as-fast-as-1200.pdf",
    "tarpn": "https://tarpn.net/t/nino-tnc/n9600a/n9600a_info.html",
    "dsstv": "https://sstv-handbook.com/download/sstv_10.pdf (HamDRM rate table 10.2, RDFT table 10.1)",
    "easypal": "https://groups.google.com/g/aus.radio.amateur.digital/c/qBqkHeF0rpU (EasyPal default B/2.5k/16QAM)",
    "kgstv": "https://www.sigidwiki.com/images/7/73/KG-STV_Readme.pdf",
    "m17": "https://spec.m17project.org/files/M17_spec.pdf",
    "dstar": "https://www.qsl.net/k/kb9mwr/projects/dv/dstar/Slow%20Data.pdf",
    "js8": "https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html",
    "fsq": "https://www.qsl.net/zl1bpu/MFSK/FSQweb.htm",
}


def fmt_t(s):
    if s < 0.1:
        return "<0.1s"
    if s < 1:
        return f"{s:.1f}s"
    if s < 120:
        return f"{s:.0f}s"
    if s < 7200:
        return f"{s / 60:.1f}m"
    return f"{s / 3600:.1f}h"


def main():
    R = {"samples": {}}
    print("building corpus...")
    fams = corpus()
    all_train = [x for v in fams.values() for x in v]
    dicts = {sz: train(all_train, sz) for sz in (2048, 4096, 8192)}
    D = dicts[4096]
    loo = {}
    for fam in ("qsl", "ics213", "map", "anim", "diagram"):
        loo[fam] = train([x for k, v in fams.items() if k not in (fam, "fields") for x in v], 4096)
    Path(OUT / "dict").mkdir(exist_ok=True)
    (OUT / "dict" / "scribe_std_4k.zdict").write_bytes(D.as_bytes())

    docs = {}
    qb, ib = S.qsl(), S.ics213()
    docs["qsl"] = qb.build(include=("H", "S", "D", "A"))
    docs["ics213"] = ib.build(include=("H", "S", "D", "A"))
    docs["map"] = S.mapsketch().build()
    docs["anim"] = S.animation().build()
    docs["diagram"] = compile_svg(S.DIAGRAM_SVG)
    (SAMP / "diagram_source.svg").write_text(S.DIAGRAM_SVG)
    templ = {"qsl": (qb, 1, S.qsl_fields()), "ics213": (ib, 2, S.ics_values())}
    sizes = {"qsl": [(320, 256), (640, 496)], "map": [(320, 256), (640, 496)],
             "diagram": [(320, 256), (640, 496)], "anim": [(320, 256)],
             "ics213": [(320, 400), (640, 800)]}

    for name, doc in docs.items():
        print("sample", name)
        r = {}
        raw = encode(doc)
        assert encode(decode(raw)) == raw
        (SAMP / f"{name}.sbrd").write_bytes(F.as_file(raw))
        r["scribe_raw"] = len(raw)
        r["scribe_nocrc"] = len(encode(doc, with_crc=False))
        r["n_chunks"] = len(doc)
        prog_doc = None
        if name != "anim":
            # progressive version: draw chunks <= 160 bytes (fits one AX.25 frame)
            if name == "qsl":
                prog_doc = qb.build(max_chunk=160, include=("H", "S", "D"))
            elif name == "ics213":
                prog_doc = ib.build(max_chunk=160, include=("H", "S", "D"))
            elif name == "map":
                prog_doc = S.mapsketch().build(max_chunk=160)
            else:
                from scribe.svgio import SvgCompiler
                prog_doc = SvgCompiler(S.DIAGRAM_SVG, max_chunk=160).compile()
            pb = encode(prog_doc)
            r["scribe_prog"] = len(pb)
            r["scribe_prog_chunks"] = len(prog_doc)
            r["scribe_prog_zstd_dict_perchunk"] = 3 + sum(len(zs(F.frame_chunk(c), D)) + 3 for c in prog_doc)
        r["deflate"] = len(deflate(raw))
        r["brotli"] = len(br(raw))
        r["zstd"] = len(zs(raw))
        r["zstd_dict4k"] = len(zs_rt(raw, D))
        r["zstd_dict2k"] = len(zs(raw, dicts[2048]))
        r["zstd_dict8k"] = len(zs(raw, dicts[8192]))
        r["zstd_dict_loo"] = len(zs(raw, loo[name]))
        r["scribe_best"] = min(r["scribe_raw"], r["zstd_dict4k"])
        svg = to_svg(decode(raw)).encode()
        (SAMP / f"{name}.svg").write_bytes(svg)
        r["svg"] = len(svg)
        r["svg_gzip"] = len(gzip.compress(svg, 9, mtime=0))
        r["svg_brotli"] = len(br(svg))
        if name in templ:
            b, tid, vals = templ[name]
            tch = b.template_chunk(tid)
            fch = b.fields_chunk(tid, vals)
            tb = encode([tch])
            fb = encode([fch])
            (SAMP / f"{name}_template.sbrd").write_bytes(F.as_file(tb))
            (SAMP / f"{name}_fields.sbrd").write_bytes(F.as_file(fb))
            r["template_once"] = len(tb)
            r["template_once_zstd_dict"] = len(zs(tb, D))
            r["fields_msg"] = len(fb)
            r["fields_msg_zstd_dict"] = len(zs_rt(fb, D))
            r["fields_text_only"] = len("|".join(vals).encode())
            # render from template + fields to prove it's equivalent
            cache = {}
            render_png([tch], templates=cache)
            img = render_img(decode(fb), (640, 512 if name == "qsl" else 800), templates=cache)
            img.save(SAMP / f"{name}_from_template.png")
        # renders
        big = (1280, 1024) if name != "ics213" else (1280, 1600)
        if name == "anim":
            frames = []
            for k in range(30):
                frames.append(render_img(doc, (320, 256), t=k / 10))
            frames[0].save(SAMP / "anim.gif", save_all=True, append_images=frames[1:], duration=100, loop=0)
            strip = Image.new("RGB", (320 * 6, 256))
            for i, k in enumerate((0, 5, 10, 15, 20, 25)):
                strip.paste(frames[k], (320 * i, 0))
            strip.save(SAMP / "anim_frames.png")
            bio = io.BytesIO()
            frames[0].save(bio, "WEBP", save_all=True, append_images=frames[1:], duration=100, quality=60, method=6)
            r["anim_webp_q60_30f"] = len(bio.getvalue())
            bio = io.BytesIO()
            frames[0].save(bio, "GIF", save_all=True, append_images=frames[1:], duration=100, optimize=True)
            r["anim_gif_30f"] = len(bio.getvalue())
            render_img(doc, (640, 512), t=1.0).save(SAMP / "anim.png")
        else:
            render_img(doc, big).save(SAMP / f"{name}.png")
        r["raster"] = {}
        for sz in sizes[name]:
            img = render_img(doc, sz, t=1.0)
            img.save(SAMP / f"{name}_{sz[0]}x{sz[1]}.png")
            r["raster"][f"{sz[0]}x{sz[1]}"] = raster_sizes(img)
        R["samples"][name] = r

    # robustness demo: corrupt one draw chunk of progressive QSL
    pdoc = qb.build(max_chunk=160, include=("H", "S", "D"))
    stream = bytearray(encode(pdoc))
    framed = [F.frame_chunk(c) for c in pdoc]
    off = 3 + sum(len(x) for x in framed[:3]) + 10   # corrupt the 3rd draw chunk
    stream[off] ^= 0x5A
    rep = []
    dmg = decode(bytes(stream), report=rep)
    render_img(dmg, (640, 512)).save(SAMP / "qsl_one_chunk_lost.png")
    R["robustness"] = {"chunks": len(pdoc), "report": rep}
    # truncated (first 40%) -> progressive preview
    cut = bytes(encode(pdoc))[: int(len(encode(pdoc)) * 0.4)]
    render_img(decode(cut), (640, 512)).save(SAMP / "qsl_first_40pct.png")

    R["dict_sizes"] = {k: len(v.as_bytes()) for k, v in dicts.items()}
    R["spline"] = [(a, b, c, None if d is None else float(d), None if e is None else float(e))
                   for a, b, c, d, e in spline_bench.bench()]
    json.dump(R, open(OUT / "results.json", "w"), indent=1)
    return R


if __name__ == "__main__":
    main()
