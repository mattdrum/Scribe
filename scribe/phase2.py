"""Phase-2 outputs and measurements -> samples/p2/*, results.json['phase2']."""
import datetime as dt
import io
import json
import shutil
import subprocess
from pathlib import Path

import zstandard as zstd
from PIL import Image

import samples_gen as S
import samples2 as S2
from scribe import format as F, records as RC, asm
from scribe.format import encode, decode, Chunk, W, encode_ops, frame_chunk
from scribe.render import render_png, surface_to_pil, Interpreter, CairoBackend
from scribe.audio import render_audio, write_wav, AudioBuilder

ROOT = Path(__file__).parent
OUT = ROOT / "samples" / "p2"
OUT.mkdir(parents=True, exist_ok=True)
DICT = zstd.ZstdCompressionDict((ROOT / "dict/scribe_std_4k.zdict").read_bytes())


def zs(b, d=None):
    return len(zstd.ZstdCompressor(level=19, dict_data=d, write_checksum=False, write_content_size=False,
                                   write_dict_id=False).compress(b))


def opbytes(op):
    w = W(); encode_ops([op], w); return len(w.b)


def frames(doc, dur, fps, size):
    return [surface_to_pil(render_png(doc, size=size, t=k / fps)) for k in range(int(dur * fps))]


def gif(fr, path, fps):
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=64) for f in fr]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=round(1000 / fps), loop=0, optimize=True)
    return path.stat().st_size


def mp4(fr, path, fps, wav=None, crf=28):
    W_, H_ = fr[0].size
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}",
           "-r", str(fps), "-i", "-"]
    if wav:
        cmd += ["-i", str(wav), "-c:a", "aac", "-b:a", "64k", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in fr:
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    return path.stat().st_size


def robust_costs_and_demo(res):
    """Per-chunk --robust vs dictionary compression, plus the library-mismatch notice demo."""
    from scribe.libs import LIBSETS, lib_hash
    from scribe.builder import Builder
    dct = (ROOT / "dict/scribe_std_4k.zdict").read_bytes()

    def measure(raw):
        doc = decode(raw)
        rob = encode(doc, compress="robust")
        chd = encode(doc, compress="dict")
        return {"raw": len(raw), "robust": len(rob), "per_chunk_dict": len(chd),
                "whole_zstd_dict": len(F._zstd_comp(raw, dct)),     # measurement only: SCRIBE has no whole-stream container
                "whole_zstd": len(F._zstd_comp(raw, None)),
                "robust_cmodes": {c.type: c.cmode for c in decode(rob)}}

    out = {}
    for name, path in (("qsl", "samples/qsl.sbrd"), ("ics213", "samples/ics213.sbrd"),
                       ("qsl_fields", "samples/qsl_fields.sbrd"),
                       ("ics213_fields", "samples/ics213_fields.sbrd"),
                       ("qsl_template", "samples/qsl_template.sbrd"),
                       ("ics213_template", "samples/ics213_template.sbrd")):
        out[name] = measure(F.as_stream((ROOT / path).read_bytes()))
    res["robust"] = out

    b = Builder(640, 512)
    S.draw_qsl(b, b, S.qsl_fields(), call="N4SOS", name="Demo Radio Team",
               qth="Fictional Island  AA00")
    b.use(199, 70, 78, 3.0)
    doc = b.build(include=("H", "S", "D"))
    doc.libset = 0
    doc.libs = tuple((2, 2, b"\xab\xcd") if i == 2 else (i, v, lib_hash(i)[:2])
                     for i, v in LIBSETS[1].items())
    stream = encode(doc)
    (OUT / "lib_mismatch.sbrd").write_bytes(F.as_file(stream))
    render_png(decode(stream), str(OUT / "lib_mismatch.png"), scale=2)
    res["lib_mismatch_demo"] = {"bytes": len(stream), "notice": decode(stream).warnings[0],
                                "png": "samples/p2/lib_mismatch.png"}


def main():
    res = {"samples": {}, "records": [], "anim3d": {}}
    # ---------------------------------------------------------------- samples
    t_pick = {"tree3d": 2.0, "tower3d": 1.0}
    for n, fn in S2.PHASE2.items():
        doc = fn().build()
        b = encode(doc)
        assert encode(decode(b)) == b and asm.assemble(asm.disassemble(b)) == b
        (OUT / f"{n}.sbrd").write_bytes(F.as_file(b))
        render_png(decode(b), str(OUT / f"{n}.png"), scale=2, t=t_pick.get(n, 0))
        chunks = {}
        for c in doc:
            chunks[c.type] = chunks.get(c.type, 0) + len(frame_chunk(c))
        res["samples"][n] = {"raw": len(b), "zstd": zs(b), "zstd_dict": zs(b, DICT), "chunks": chunks,
                             "header": len(b) - sum(chunks.values()), "caps": decode(b).caps}
    # hidden layer shown
    render_png(decode((OUT / "features.sbrd").read_bytes()), None)
    # multipage + html viewer with image maps
    mp = decode((OUT / "multipage.sbrd").read_bytes())
    html = ["<html><body style='font-family:sans-serif'><h3>SCRIBE multipage demo (click the tabs / links)</h3>"]
    for pg in range(3):
        info = {}
        render_png(mp, str(OUT / f"multipage_p{pg}.png"), scale=2, page=pg, info=info)
        html.append(f"<div id='p{pg}' class='pg' style='display:{'block' if pg == 0 else 'none'}'>"
                    f"<img src='multipage_p{pg}.png' usemap='#m{pg}'><map name='m{pg}'>")
        for (x0, y0), (x1, y1), act, tgt in info["links"]:
            coords = f"{x0 * 2:.0f},{y0 * 2:.0f},{x1 * 2:.0f},{y1 * 2:.0f}"
            href = f"javascript:show({tgt})" if act == 1 else tgt
            html.append(f"<area shape='rect' coords='{coords}' href=\"{href}\">")
        html.append("</map></div>")
    html.append("<script>function show(n){document.querySelectorAll('.pg').forEach((e,i)=>e.style.display=i==n?'block':'none')}</script></body></html>")
    (OUT / "multipage.html").write_text("\n".join(html))
    # extension handling demo
    ext = S2.ext_demo()
    eb = encode(ext)
    (OUT / "ext_demo.sbrd").write_bytes(F.as_file(eb))
    try:
        decode(eb); verdict = "accepted"
    except F.ScribeReject as e:
        verdict = f"rejected: {e}"
    render_png(decode(eb, policy="best-effort"), str(OUT / "ext_demo_best_effort.png"), scale=2)
    res["ext_demo"] = {"bytes": len(eb), "strict": verdict}
    # ---------------------------------------------------------------- 3D animations
    tree = S2.tree3d().build()
    tb = encode(tree)
    fr = frames(decode(tb), 6.0, 15, (320, 256))
    g = gif(fr, OUT / "tree3d.gif", 15)
    fr20 = frames(decode(tb), 20.5, 20, (640, 512))
    y = render_audio(decode(tb))
    write_wav(OUT / "tree3d.wav", y)
    m = mp4(fr20, OUT / "tree3d.mp4", 20, OUT / "tree3d.wav", crf=23)
    m_noaudio = mp4(frames(decode(tb), 6.0, 15, (320, 256)), Path("/tmp/tree_na.mp4"), 15, crf=28)
    one = io.BytesIO(); fr[0].save(one, "AVIF", quality=40)
    res["anim3d"]["tree3d"] = {"scribe_total": len(tb), "scribe_no_audio": len(encode([c for c in tree if c.type != "u"])),
                               "u_chunk": sum(len(frame_chunk(c)) for c in tree if c.type == "u"),
                               "gif_6s_320x256_15fps": g, "mp4_6s_320x256_crf28": m_noaudio,
                               "mp4_20s_640x512_with_audio": m, "avif_one_frame": len(one.getvalue())}
    tw = S2.tower3d().build()
    twb = encode(tw)
    fr = frames(decode(twb), 12.0, 15, (320, 256))
    g = gif(fr, OUT / "tower3d.gif", 15)
    m = mp4(fr, OUT / "tower3d.mp4", 15, crf=28)
    one = io.BytesIO(); fr[0].save(one, "AVIF", quality=40)
    res["anim3d"]["tower3d"] = {"scribe_total": len(twb), "gif_12s_320x256_15fps": g, "mp4_12s_320x256_crf28": m,
                                "avif_one_frame": len(one.getvalue())}
    strip = Image.new("RGB", (5 * 320, 512))
    trf = frames(decode(tb), 6.0, 1, (320, 256))
    for i, f in enumerate(trf[:5]):
        strip.paste(f, (i * 320, 0))
    for i, k in enumerate(range(0, 12, 12 // 5)[:5]):
        strip.paste(surface_to_pil(render_png(decode(twb), size=(320, 256), t=k)), (i * 320, 256))
    strip.save(OUT / "3d_frames.png")
    # ---------------------------------------------------------------- audio pattern loops
    u_flat = Chunk("u", ops=S.jingle(AudioBuilder()).ops())
    u_pat = Chunk("u", ops=S.jingle(AudioBuilder(), patterns=True).ops())
    res["audio_patterns"] = {"flat": len(frame_chunk(u_flat)), "patdef_play": len(frame_chunk(u_pat))}
    # ---------------------------------------------------------------- records vs text
    b = S2.Builder(10, 10)
    S2.station_records(b)
    rec = {op[0]: op for op in b.records}
    qth = S2.QTH
    texts = {
        "GEO": f"{qth[0]:.5f},{qth[1]:.5f} Home QTH alt 12 m",
        "GRID": "FN42li",
        "META": json.dumps({"title": "N1VEC station pack", "author": "N1VEC", "created": "2026-12-01T12:00Z",
                            "license": "CC0", "software": "scribe 0.2"}, separators=(",", ":")),
        "VCARD": RC.vcard_text(RC.unkv(RC.VCARD, rec["VCARD"][1])),
        "APRS": RC.aprs_text("N1VEC", *qth, "/", "_", wx=RC.unkv(RC.APRSX, rec["APRS"][5])).split(":", 1)[1],
        "QSO": RC.adif_text(RC.unkv(RC.QSO, rec["QSO"][1])),
        "SCHED": "start_utc,dur_min,freq_hz,mode,label,every_days\n2026-12-01 12:00,60,3940000,LSB,ARES net,7\n"
                 "2026-12-01 14:30,30,146520000,FM,Simplex check,\n2026-12-02 12:00,120,14100000,SCRIBE,SCRIBE test,\n",
        "DATASET": "f_mhz,yagi,dipole\n" + "".join(
            f"{14 + 0.02 * i:.2f},{a / 100:.2f},{c / 100:.2f}\n"
            for i, (a, c) in enumerate(zip(rec["DATASET"][3][0][1], rec["DATASET"][3][1][1]))),
        "ORBIT": "\n".join(S2.TLE) + "\n",
    }
    for k, txt in texts.items():
        res["records"].append({"type": k, "scribe_op": opbytes(rec[k]), "text": len(txt.encode()),
                               "text_kind": {"GEO": "decimal text", "GRID": "locator text", "META": "JSON",
                                             "VCARD": "vCard 4.0", "APRS": "APRS info field (uncompressed wx)",
                                             "QSO": "ADIF .adi record", "SCHED": "CSV", "DATASET": "CSV",
                                             "ORBIT": "3-line TLE"}[k]})
    # exactness checks
    assert RC.tle_unpack(rec["ORBIT"])[1:] == S2.TLE[1:]
    # QR: op vs raster
    import segno
    url = "https://qrz.com/db/N1VEC"
    q = segno.make_qr(url, error="m", mode="byte", boost_error=False)
    bio = io.BytesIO(); q.save(bio, kind="png", scale=1, border=4); png1 = len(bio.getvalue())
    res["qr"] = {"scribe_op": opbytes(("QR", (0, 0), 3, 1, url)), "png_1px_module": png1, "data_len": len(url),
                 "version": q.version}
    # signature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
    priv = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))      # demo key (public!)
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    qsl = encode(S.qsl().build(include=("H", "S", "D")))
    sig_op = RC.sign_stream(qsl, priv, "W1QTH")
    signed = qsl + frame_chunk(Chunk("r", ops=[sig_op]))
    (OUT / "qsl_signed.sbrd").write_bytes(F.as_file(signed))
    ok = RC.verify_stream(signed, {RC.key_id(pub): pub})
    bad = bytearray(signed); bad[40] ^= 1
    res["signature"] = {"qsl": len(qsl), "signed": len(signed), "overhead": len(signed) - len(qsl),
                        "verify": ok, "tampered_verify": RC.verify_stream(bytes(bad), {RC.key_id(pub): pub}),
                        "demo_pubkey_hex": pub.hex()}
    # ---------------------------------------------------------------- short-text coding
    def fields_bytes(vals, coding):
        F.TEXT_CODING = coding
        n = len(frame_chunk(Chunk("F", tid=2, tcrc=0, values=list(vals))))
        F.TEXT_CODING = True
        return n
    tc = {}
    for name, vals in (("ics213", S.ics_values()), ("qsl", S.qsl_fields())):
        joined = "\n".join(vals).encode()
        tc[name] = {"strings": len(vals), "utf8_bytes": sum(len(v.encode()) for v in vals),
                    "F_raw": fields_bytes(vals, False), "F_stx": fields_bytes(vals, True),
                    "F_raw_zstd": zs(F.encode([Chunk("F", tid=2, values=[F.RawStr(v) for v in vals])], header=False)),
                    "F_raw_zstd_dict": zs(F.encode([Chunk("F", tid=2, values=[F.RawStr(v) for v in vals])], header=False), DICT),
                    "F_stx_zstd": zs(F.encode([Chunk("F", tid=2, values=list(vals))], header=False)),
                    "joined_zstd": zs(joined)}
    res["textcode"] = tc
    import random
    rng = random.Random(77)
    var = [S.ics_values(rng, canonical=False) for _ in range(20)]
    res["textcode"]["ics213_random_variants_20"] = {
        "utf8": sum(len(v.encode()) for vs in var for v in vs),
        "stx": sum(min(len(v.encode()), len(__import__("scribe.textcode", fromlist=["x"]).encode(v))) for vs in var for v in vs)}
    # ---------------------------------------------------------------- header cost, ASM
    hdr = {}
    for n, fn in list(S.SAMPLES.items()):
        b = encode(fn().build())
        hdr[n] = len(b) - sum(len(frame_chunk(c)) for c in decode(b))
    expl = F.Doc(); expl.libset = 0
    from scribe.libs import LIBSETS, lib_hash
    expl.libs = tuple((i, v, lib_hash(i)[:2]) for i, v in LIBSETS[1].items())
    wh = W(); F.write_header(wh, expl)
    res["header"] = {"per_sample_total_header": hdr, "explicit_libs_header": len(wh.b),
                     "default_header": 3, "file_header": 3 + len(F.FILE_MAGIC), "previous_default_header": 5}
    robust_costs_and_demo(res)
    qb = encode(S.qsl().build(include=("H", "S", "D")))
    qasm = asm.disassemble(qb)
    (OUT / "qsl.scribe-asm").write_text(qasm)
    res["asm"] = {"qsl_binary": len(qb), "qsl_asm_text": len(qasm.encode()), "qsl_asm_zstd": zs(qasm.encode()),
                  "roundtrip_all": True}
    R = json.load(open(ROOT / "results.json"))
    R["phase2"] = res
    json.dump(R, open(ROOT / "results.json", "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
