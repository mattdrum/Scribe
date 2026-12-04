"""Turns results.json into results.md and comparison_chart.png."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from measure import LINKS, SSTV, SOURCES, fmt_t

OUT = Path(__file__).parent
R = json.load(open(OUT / "results.json"))
S = R["samples"]
NICE = {"qsl": "QSL card", "ics213": "ICS-213 form", "map": "Map sketch (splines)",
        "anim": "Animation (3 s, 30 fr)", "diagram": "Block diagram (from SVG)"}
L = []
P = L.append


def row(*c):
    P("| " + " | ".join(str(x) for x in c) + " |")


P("# SCRIBE prototype - measurements\n")
P("All numbers produced by `measure.py` (re-run it to regenerate). Byte counts are "
  "complete on-air streams: 3-byte header (version, caps, libset; the 8-byte file magic is *not* counted, it exists only on disk) + chunk headers + CRC-16 per chunk. Vector grid = 640x512 "
  "(ICS-213: 640x800, animation: 320x256) integer units.\n")

P("## 1. Encoded size per sample (bytes)\n")
row("Sample", "SCRIBE raw", "deflate", "brotli", "zstd", "zstd+dict (4 KB, std)", "zstd+dict LOO", "plain SVG",
    "SVG+gzip", "SVG+brotli")
row(*["---"] * 10)
for n, r in S.items():
    row(NICE[n], r["scribe_raw"], r["deflate"], r["brotli"], r["zstd"], f"**{r['zstd_dict4k']}**",
        r["zstd_dict_loo"], r["svg"], r["svg_gzip"], r["svg_brotli"])
P("")
P("* **zstd+dict (std)**: a 4 KB zstd dictionary trained on ~150 generated variants of each "
  "sample family (different calls, colours, text, geometry; the canonical samples are not in the "
  "training set). It is assumed to be **pre-installed at every receiver** as part of the standard. "
  "This is optimistic: it shows what a community 'standard dictionary' of common card and form "
  "layouts buys you. The animation, QSL and diagram families share most of their structure with "
  "their training variants, so they compress dramatically.")
P("* **zstd+dict LOO** (leave-one-family-out) is the conservative number: the dictionary never saw "
  "that kind of picture. The gain over plain zstd is then small: "
  + ", ".join(f"{NICE[n].split(' (')[0]} {100 * (1 - r['zstd_dict_loo'] / r['zstd']):.0f}%" for n, r in S.items()) + ".")
P(f"* Dictionary size sweep (bytes, zstd+dict): " + "; ".join(
    f"{NICE[n]}: 2K={r['zstd_dict2k']} / 4K={r['zstd_dict4k']} / 8K={r['zstd_dict8k']}" for n, r in S.items()))
P("* Plain SVG is the minified output of the SCRIBE SVG writer: integer coordinates, short "
  "attributes, `<text>` elements using system fonts. That is already smaller than a typical "
  "Inkscape file, which is often 3-10x larger.\n")

P("## 2. Templates: sending only field data\n")
row("Template", "template chunk (sent once, cached)", "…with zstd+dict", "per-message F chunk (raw)",
    "F chunk zstd+dict", "field text alone (UTF-8, '|' sep)")
row(*["---"] * 6)
for n in ("qsl", "ics213"):
    r = S[n]
    row(NICE[n], r["template_once"], r["template_once_zstd_dict"], f"**{r['fields_msg']}**",
        r["fields_msg_zstd_dict"], r["fields_text_only"])
P("\nThe F chunk carries the template id, a CRC-16 of the template (so a stale cache is detected) "
  "and the length-prefixed field strings. Overhead beyond the raw text is about 12 bytes. Use "
  "whichever of raw or compressed is smaller: compression doesn't help on tiny messages. "
  "`samples/*_from_template.png` are rendered from the cached template plus the F chunk alone.\n")

P("## 3. Progressive / robust chunking\n")
row("Sample", "single-chunk stream", "progressive stream (draw chunks <=160 B)", "#chunks",
    "per-chunk zstd+dict (independently decodable)")
row(*["---"] * 5)
for n, r in S.items():
    if "scribe_prog" in r:
        row(NICE[n], r["scribe_raw"], r["scribe_prog"], r["scribe_prog_chunks"], r["scribe_prog_zstd_dict_perchunk"])
rb = R["robustness"]
P(f"\nRobustness demo: in the progressive QSL stream ({rb['chunks']} chunks), one byte in the "
  f"3rd draw chunk was corrupted. Decoder report: {rb['report']}. The rest still renders "
  "(`samples/qsl_one_chunk_lost.png`). `samples/qsl_first_40pct.png` shows the picture "
  "after receiving only the first 40% of the stream. Splitting costs 3-8% in bytes. "
  "Compressing each chunk separately (so each stays decodable alone) costs 1.5-2x the bytes of "
  "whole-stream compression, but stays far below raster.\n")

P("## 4. Raster equivalents (same render)\n")
P("PSNR is measured against the lossless render, in dB. For flat-colour synthetic art, "
  "28-30 dB means visible ringing around text.\n")
row("Sample", "res", "PNG", "PNG-8 (64c)", "JPEG q60", "JPEG q30", "WebP q60", "WebP q30", "AVIF q40",
    "AVIF q20", "SCRIBE best")
row(*["---"] * 11)
for n, r in S.items():
    for res, v in r["raster"].items():
        cells = [f"{v[k][0]:,} ({v[k][1]:.0f})" if k not in ("PNG",) else f"{v[k][0]:,}"
                 for k in ("PNG", "PNG-8 (64 col)", "JPEG q60", "JPEG q30", "WebP q60", "WebP q30",
                           "AVIF q40", "AVIF q20")]
        row(NICE[n], res, *cells, f"{r['scribe_best']} / {r['scribe_raw']} raw")
a = S["anim"]
P(f"\nAnimation: SCRIBE {a['scribe_raw']} B raw for 3 s of animation, which the receiver can render at "
  f"any fps or resolution. The same 30 frames at 320x256 are {a['anim_webp_q60_30f']:,} B as "
  f"animated WebP q60 and {a['anim_gif_30f']:,} B as GIF. Analog SSTV has no equivalent.\n")

P("## 5. Airtime\n")
P("Net throughput figures are user bytes per second **after** FEC, ARQ repeats and protocol "
  "overhead. Typical means a fair channel (HF: Watterson MPG 2-path at 10 dB SNR). Optimistic "
  "means a strong, clean channel. Link setup is not included. A connected ARQ session (VARA, "
  "ARDOP, PACTOR, AX.25) adds roughly 5-20 s (est.) for connect and disconnect, and short "
  "files never reach the top speed level. **For payloads under 1 KB, that fixed overhead "
  "dominates.**\n")
row("Link", "typical B/s", "optimistic B/s", "basis", "sources")
row(*["---"] * 5)
for name, t, o, note, src in LINKS:
    row(name, t, o, note, ", ".join(f"[{s}]" for s in src))
P("")
P("### 5a. Seconds to send (typical / optimistic), payload only\n")
cols = [("SCRIBE best", lambda r: r["scribe_best"]), ("SCRIBE raw", lambda r: r["scribe_raw"]),
        ("AVIF q40 SSTV-res", lambda r: list(r["raster"].values())[0]["AVIF q40"][0]),
        ("JPEG q60 SSTV-res", lambda r: list(r["raster"].values())[0]["JPEG q60"][0]),
        ("AVIF q40 hi-res", lambda r: list(r["raster"].values())[-1]["AVIF q40"][0])]
for n in ("qsl", "ics213", "map"):
    r = S[n]
    P(f"**{NICE[n]}** - payloads: " + ", ".join(f"{c} = {f(r):,} B" for c, f in cols)
      + (f", template fields only = {r['fields_msg']} B" if "fields_msg" in r else "") + "\n")
    hdr = ["Link"] + [c for c, _ in cols] + (["fields only"] if "fields_msg" in r else [])
    row(*hdr)
    row(*["---"] * len(hdr))
    for name, t, o, note, src in LINKS:
        cells = [f"{fmt_t(f(r) / t)} / {fmt_t(f(r) / o)}" for _, f in cols]
        if "fields_msg" in r:
            cells.append(f"{fmt_t(r['fields_msg'] / t)} / {fmt_t(r['fields_msg'] / o)}")
        row(name, *cells)
    P("")
OVH = {"JS8Call": 15, "FSQ": 3, "ARDOP": 15, "AX.25 1200": 3, "KG-STV": 3, "D-STAR": 1, "VARA HF 500": 12,
       "AX.25 9600": 1.5, "PACTOR 3": 10, "VARA HF 2300": 12, "HamDRM": 8, "PACTOR 4": 10, "M17": 0.5,
       "VARA FM": 5}


def ovh(name):
    for k, v in OVH.items():
        if name.startswith(k):
            return v
    return 0


P("### 5a-2. QSL card end to end, typical channel, including an estimated fixed overhead\n")
P("Fixed overhead is an estimate, not a measurement. It covers ARQ connect, speed ramp-up and "
  "disconnect; the DRM lead-in; one JS8 frame of addressing; AX.25 SABM/UA plus TXDELAY. Use "
  "it as an order of magnitude.\n")
r = S["qsl"]
row("Link", "fixed (est.)", "SCRIBE template fields", "SCRIBE best", "SCRIBE raw", "AVIF q40 320x256", "JPEG q60 320x256",
    "vs Robot36 / Scottie S1")
row(*["---"] * 8)
for name, t, o, note, src in LINKS:
    f0 = ovh(name)
    vals = [r["fields_msg"], r["scribe_best"], r["scribe_raw"], r["raster"]["320x256"]["AVIF q40"][0],
            r["raster"]["320x256"]["JPEG q60"][0]]
    row(name, f"{f0}s", *[fmt_t(f0 + v / t) for v in vals], "36s / 110s")
P("")
P("### 5b. Analog SSTV (fixed time per frame, independent of content)\n")
row("Mode", "seconds", "resolution")
row("---", "---", "---")
for m, s, res in SSTV:
    row(m, s, res)
P("\nSource: [sstv]. Add about 1 s for the VIS header. Analog SSTV degrades gracefully in noise, "
  "but small text becomes unreadable well before the picture does. The ICS-213 form isn't "
  "legible at any analog SSTV resolution: it needs about 640x800, which would take two or "
  "more PD290 frames (about 10 minutes).\n")

P("## 6. Spline encodings (same curve, every form)\n")
P("Each curve is fitted to a dense 'pen' input (600-700 samples) at about 1.5-2 grid-unit "
  "tolerance. Bytes are SCRIBE op bytes (MOVE + curve op + P_END). The error columns compare the "
  "binary round trip against the dense reference, in grid units.\n")
row("Curve", "Encoding", "bytes", "max err", "mean err")
row(*["---"] * 5)
for c, enc, b, e1, e2 in R["spline"]:
    if b is None:
        row(c, f"*{enc}*", "", "", "")
    else:
        row(c, enc, f"**{b}**" if "CATMULL" in enc or "T-chain" in enc else b, f"{e1:.2f}", f"{e2:.2f}")
P("""
Findings:
* **Catmull-Rom through points (P_CATMULL)** is the best general freehand/organic primitive.
  It costs about 2 bytes per knot. At the same accuracy it is about 2.8x smaller than
  explicit cubics, about 2x smaller than smooth-cubic (S) chains, 1.6-2.7x smaller than an
  RDP-simplified polyline, and 8-11x smaller than SVG path text.
* **Smooth cubic chains (S)** save about 30% over explicit cubics. Explicit cubics use a
  handle-relative layout (c1-P0, e-P0, c2-e), so the handles are short deltas.
* **Smooth quadratic T-chains** tie with Catmull-Rom on regular waves (75 vs 74 B) and need no
  fitting: you send only the zero crossings.
* **B-splines** fitted by least squares need 2-3x more control points than Catmull-Rom
  needs knots, because a uniform B-spline doesn't pass through its control points. They suit
  shapes designed by hand in an editor (dragging a control polygon), not tracing.
* **SHIFT** (a coarse 2^n grid) only pays off when it lets deltas fall into the 4-bit nibble
  form. Dense pen strokes already get 1 byte per point at SHIFT 0 (608 B for 600 samples).
""")

A = R.get("audio")
if A:
    d = A["duration_s"]
    P("## 7. Audio: receiver-synthesized music vs sampled audio (same 20.5 s clip)\n")
    P(f"Demo `samples/xmas.*`: 8 bars of 'Jingle Bells' (glockenspiel melody, acoustic bass, "
      f"tambourine) + a 300-1500 Hz chirp + CW 'MERRY XMAS 73' at 22 wpm. The clip starts on "
      f"the tree's first rocking key (START_KEY) and lasts {d} s. The whole demo picture + animation + audio "
      f"is {A['scribe_whole_demo']:,} B raw, {A['scribe_whole_demo_zstd']:,} B zstd (no dict).\n")
    items = [("SCRIBE U chunk (notes + CW + chirp), raw", A["scribe_U_chunk"]),
             ("SCRIBE U chunk, zstd", A["scribe_U_zstd"]),
             ("Standard MIDI file (notes only, no CW/chirp)", A["mid_notes_only"]),
             ("Standard MIDI file, zstd", A["mid_zstd"]),
             ("Codec2 700C (8 kHz speech codec)", A["codec2_700C"]),
             ("Codec2 1200", A["codec2_1200"]),
             ("Codec2 3200", A["codec2_3200"]),
             ("Opus 6 kb/s mono (Ogg file)", A["opus_6k_ogg"]),
             ("Opus 12 kb/s mono (Ogg file)", A["opus_12k_ogg"]),
             ("Opus 24 kb/s mono (Ogg file)", A["opus_24k_ogg"]),
             ("WAV PCM 16-bit 22.05 kHz", A["wav_pcm16_22k"])]
    row("Encoding", "bytes", "avg bit/s", "x SCRIBE raw")
    row(*["---"] * 4)
    for n, v in items:
        row(n, f"{v:,}", f"{v * 8 / d:,.0f}", f"{v / A['scribe_U_chunk']:.1f}")
    P("")
    P(f"Importing the .mid back gives a {A['scribe_U_from_mid_import']} B U chunk (notes only), so SCRIBE NOTES are "
      f"about {A['mid_notes_only'] / A['scribe_U_from_mid_import']:.1f}x smaller than SMF for the same notes "
      "(no per-event status/meta bytes, no note-off events, velocity only when it changes).\n")
    P("**Seconds to send (typical / optimistic), payload only:**\n")
    pay = [("SCRIBE U zstd", A["scribe_U_zstd"]), ("SCRIBE whole demo zstd", A["scribe_whole_demo_zstd"]),
           (".mid zstd", A["mid_zstd"]), ("Codec2 700C", A["codec2_700C"]), ("Opus 6k", A["opus_6k_ogg"])]
    row("Link", *[f"{n} ({v:,} B)" for n, v in pay])
    row(*["---"] * (len(pay) + 1))
    for name, t, o, note, src in LINKS:
        row(name, *[f"{fmt_t(v / t)} / {fmt_t(v / o)}" for _, v in pay])
    P("")
    P("Caveats:\n")
    P("* This is not like-for-like. Opus and Codec2 send *any* sound; SCRIBE sends a score that the receiver "
      "plays on its own synth. That works for jingles, IDs, alert tones and CW, but not for voice "
      "or recorded music.")
    P("* Codec2 is a speech vocoder. It models a single voiced pitch, so chords, bells and percussion "
      "are expected to come out badly (listen: `samples/xmas_codec2_700C_decoded.wav`). Opus at 6 kb/s is "
      "narrowband but music-capable (`samples/xmas_opus_6k.opus`). Opus is VBR and in an Ogg container, so "
      "files run above the nominal bitrate × duration (6k: 17.5 KB vs 15.4 KB nominal).")
    P("* Timbre depends on the receiver's synth (General MIDI fixes the instrument family, not the sound). "
      "One tempo per clip. CW and chirps cannot be exported to .mid.")
    P("")

P2 = R.get("phase2")
if P2:
    P("## 8. Phase 2: extensibility, records, 3D and other commands\n")
    H = P2["header"]
    P(f"**Stream header.** version byte, caps, libset: **{H['default_header']} bytes** on the air in the "
      f"default case (was {H['previous_default_header']} with the two-byte `VR` magic; +1 more if caps ≥ 128, e.g. pages/raster/interactive). "
      f"The *file form* adds an 8-byte PNG-style magic (`89 53 43 52 42 0D 0A 1A`): **{H['file_header']} bytes** on disk, "
      f"nothing extra on the air. An explicit list of all {(H['explicit_libs_header'] - 4) // 4} versioned "
      f"libraries instead costs {H['explicit_libs_header']} bytes.\n")
    P("**Phase-2 samples** (bytes; zstd+dict uses the phase-1 dictionary, which never saw these):\n")
    row("Sample", "SCRIBE raw", "zstd", "zstd+dict", "caps", "chunks")
    row(*["---"] * 6)
    for n, v in P2["samples"].items():
        row(n, v["raw"], v["zstd"], v["zstd_dict"], hex(v["caps"]),
            ", ".join(f"{k} {b}" for k, b in v["chunks"].items()))
    P("")
    A3 = P2["anim3d"]
    t, w = A3["tree3d"], A3["tower3d"]
    P("**3D animations vs video** (same render):\n")
    row("Animation", "SCRIBE", "GIF 320x256 15 fps", "MP4 H.264 320x256 crf28", "one AVIF frame")
    row(*["---"] * 5)
    row(f"3D tree, 6 s loop (+ jingle audio: total {t['scribe_total']} B)", f"{t['scribe_no_audio']}",
        f"{t['gif_6s_320x256_15fps']:,}", f"{t['mp4_6s_320x256_crf28']:,}", f"{t['avif_one_frame']:,}")
    row("Lattice tower + turning yagi, 12 s loop", f"{w['scribe_total']}", f"{w['gif_12s_320x256_15fps']:,}",
        f"{w['mp4_12s_320x256_crf28']:,}", f"{w['avif_one_frame']:,}")
    P("")
    vara = [l for l in LINKS if l[0].startswith("VARA HF 2300")][0]
    ax = [l for l in LINKS if l[0].startswith("AX.25 1200")][0]
    P(f"On VARA HF 2300 (typical {vara[1]} B/s) the tree with music takes {fmt_t(t['scribe_total'] / vara[1])}; "
      f"the 6 s MP4 without sound takes {fmt_t(t['mp4_6s_320x256_crf28'] / vara[1])}. On AX.25 1200 "
      f"({ax[1]} B/s): {fmt_t(t['scribe_total'] / ax[1])} vs {fmt_t(t['mp4_6s_320x256_crf28'] / ax[1])}.\n")
    P("**Typed records vs their usual text form** (record op bytes; text is what you would otherwise send):\n")
    row("Record", "SCRIBE bytes", "text bytes", "text form", "ratio")
    row(*["---"] * 5)
    for r in P2["records"]:
        row(r["type"], r["scribe_op"], r["text"], r["text_kind"], f"{r['text'] / r['scribe_op']:.1f}x")
    q = P2["qr"]
    row("QR (QSO URL)", q["scribe_op"], q["png_1px_module"], f"smallest PNG of the same QR (v{q['version']}, 1 px/module)",
        f"{q['png_1px_module'] / q['scribe_op']:.1f}x")
    P("")
    P("The ORBIT record rebuilds the exact TLE lines, checksums included (tested). Compressed APRS "
      "(base-91) would be about 13 bytes for the position alone; the SCRIBE record carries position plus 9 "
      "weather fields in 33 bytes.\n")
    T = P2["textcode"]
    i = T["ics213"]
    P("**Short-text coder (STX1) on ICS-213 field data** (the F message; the template is cached):\n")
    row("Encoding of the 15 field values", "bytes")
    row("---", "---")
    for k, lbl in (("utf8_bytes", "UTF-8 text only"), ("F_raw", "F message, raw strings"),
                   ("F_raw_zstd", "F message raw, zstd"), ("F_raw_zstd_dict", "F message raw, zstd + std dict"),
                   ("F_stx", "**F message, STX1**"), ("F_stx_zstd", "F message STX1, then zstd")):
        row(lbl, i[k])
    v = T["ics213_random_variants_20"]
    P("")
    P(f"STX1 saves {100 * (1 - i['F_stx'] / i['F_raw']):.0f}% on the canonical message, which is not in the "
      f"model's training text, and beats zstd with the dictionary on short messages, because "
      f"zstd finds few repeats to match inside a few hundred bytes of text. On 20 generated variants it saves "
      f"{100 * (1 - v['stx'] / v['utf8']):.0f}% (optimistic: their word list overlaps the phrasebook). Very "
      f"short fields (calls, RST) are sent raw automatically: the QSL field message goes "
      f"{T['qsl']['F_raw']} → {T['qsl']['F_stx']} B.\n")
    sg = P2["signature"]
    P(f"**Signature.** An Ed25519 SIG record (8-byte key id, 64-byte signature) adds {sg['overhead']} bytes "
      f"to the {sg['qsl']}-byte QSL. Verifies: {sg['verify'][0][1]}; with one bit flipped: "
      f"{sg['tampered_verify'][0][1]}.\n")
    ap = P2["audio_patterns"]
    P(f"**Audio pattern loops** (PATDEF/PLAY): Jingle Bells clip {ap['flat']} → {ap['patdef_play']} bytes, "
      "same notes.\n")
    a = P2["asm"]
    P(f"**SCRIBE ASM**: the QSL is {a['qsl_binary']} B binary and {a['qsl_asm_text']:,} B as assembly text "
      f"({a['qsl_asm_zstd']} B zstd). assemble(disassemble(x)) == x for every sample.\n")
    P(f"**Extension handling demo** (`samples/p2/ext_demo*`): strict decoder → \"{P2['ext_demo']['strict']}\"; "
      "best-effort viewer renders the known parts with an INCOMPLETE badge; the unknown ancillary chunk is "
      "skipped silently.\n")
    RB = P2.get("robust")
    if RB:
        P("**`--robust` vs full dictionary** (per-chunk min of uncompressed or plain zstd, vs zstd with the standard dictionary). "
          "A `--robust` stream stays fully decodable if the receiver has a different dictionary or none at all; "
          "a dictionary-compressed stream cannot open those chunks without a matching library 4. "
          "Field messages are already short, so compression does not help. The last column (zstd + dictionary over the whole stream) is only a transport-level comparison: SCRIBE no longer defines a whole-stream container.\n")
        row("Stream", "raw SCRIBE", "--robust", "per-chunk + dict", "whole-stream zstd+dict (transport)")
        row(*["---"] * 5)
        labels = {"qsl": "QSL card (H+D)", "ics213": "ICS-213 form (H+D)",
                  "qsl_template": "QSL template (cached T)", "ics213_template": "ICS-213 template (cached T)",
                  "qsl_fields": "QSL field message (F)", "ics213_fields": "ICS-213 field message (F)"}
        for k in ("qsl", "ics213", "qsl_template", "ics213_template", "qsl_fields", "ics213_fields"):
            r = RB[k]
            row(labels[k], r["raw"], r["robust"], r["per_chunk_dict"], r["whole_zstd_dict"])
        P("")
        q, i = RB["qsl"], RB["ics213"]
        P(f"On the QSL, `--robust` is {q['robust']} B against {q['raw']} B raw "
          f"({q['raw'] - q['robust']} B saved) and {q['whole_zstd_dict']} B for whole-stream zstd+dict "
          f"(+{q['robust'] - q['whole_zstd_dict']} B to survive a mismatch). "
          f"On ICS-213: {i['robust']} B `--robust` vs {i['raw']} B raw vs {i['whole_zstd_dict']} B whole-stream zstd+dict. "
          f"The library-mismatch notice (render with the local copy, overlay the wording, placeholder box for an unknown symbol) is `samples/p2/lib_mismatch.png`.\n")
MP = R.get("maps")
if MP:
    sar, ham, trk, at = MP["sar"], MP["ham"], MP["track"], MP["airtime"]
    P("## 9. Maps: waypoints, routes, tracks, areas, range rings, projections (SPEC section 15)\n")
    P("New records (WPT, ROUTE, GTRACK, AREA) and 14 drawing ops (waypoint/route/track/area drawing, range rings, "
      "great-circle / rhumb lines, bearing rays, lat-lon and Maidenhead grids, scale bar, north arrow, legend, "
      "coordinate labels in DD/DDM/DMS/UTM/MGRS/Maidenhead, text, optional label collision avoidance), "
      "Web Mercator and azimuthal equidistant projections, a 49-symbol waypoint library (APRS-style codes and GPX names), "
      "and GPX/KML import and export. All are length-prefixed, so an older decoder skips them.\n")
    P("Demos (fictional scenario, offline: no basemap tiles for the local map): "
      "[`samples/p3/sar.png`](samples/p3/sar.png) (SAR/ARES: 9 waypoints, a 3-leg route with distance/bearing labels, a 90-minute "
      "540-fix track coloured by elevation, a hatched search area with a 3x3 sector grid, range rings from a repeater, "
      "MGRS coordinate, scale bar, north arrow, legend) and [`samples/p3/ham.png`](samples/p3/ham.png) "
      "(azimuthal equidistant centred on EM86qe, whole globe, Maidenhead field grid, 5000 km rings, great-circle lines with distance and "
      "bearing to JN58, PM95, QF56, JF96, GG87, BL11 and RE78, beam heading ray).\n")
    P("**Bytes** (a `.sbrd` stream including header; *records only* = just the data, no picture; GPX written with 6-decimal "
      "coordinates from the unquantised source, minified):\n")
    row("Item", "SCRIBE raw", "SCRIBE `--robust`", "GPX (min)", "GPX gzip", "GPX zstd-19", "KML zstd-19")
    row(*["---"] * 7)
    g = sar["gpx"]
    row("SAR data only (9 wpt, route, 540-fix track)", sar["records_only"]["raw"], sar["records_only"]["robust"], g["minified"],
        g["gzip"], g["zstd19"], sar["kml"]["zstd19"])
    d5 = MP["sar_dp5"]
    row("same, track simplified to 5 m", d5["records_only"]["raw"], d5["records_only"]["robust"], "-", "-", "-", "-")
    row("SAR map as drawn (data + picture)", sar["full"]["raw"], sar["full"]["robust"], "-", "-", "-", "-")
    row("Ham map (AEQD, land basemap, 7 lines)", ham["full"]["raw"], ham["full"]["robust"], "-", "-", "-", "-")
    P("")
    P(f"The SAR data is **{g['minified'] / sar['records_only']['raw']:.0f}x smaller than minified GPX** (raw SCRIBE), "
      f"**{g['zstd19'] / sar['records_only']['robust']:.1f}x smaller than GPX+zstd-19** (`--robust`), and the finished map with its "
      f"drawing instructions ({sar['full']['robust']} B) is still smaller than the GPX with zstd ({g['zstd19']} B). "
      "The picture itself costs "
      f"{sar['full']['raw'] - sar['records_only']['raw']} B: labels, leg distances, ring radii, grid and furniture are computed at the receiver.\n")
    P("**Recorded track, 540 fixes at 10 s** (synthetic walk with 2 m GPS noise; SCRIBE quantises to 1e-5 deg = 1.1 m and 0.1 m elevation; "
      "the GPX baseline keeps the unquantised 6-decimal coordinates; for simplified tracks the GPX holds the same retained fixes):\n")
    row("Track", "fixes", "max error", "SCRIBE raw", "SCRIBE robust", "GPX min", "GPX gzip", "GPX zstd-19")
    row(*["---"] * 8)
    for k, v in trk.items():
        row(k, v["points"], f"{v['max_dev_m']} m" if "max_dev_m" in v else "-", v["scribe_raw"], v["scribe_robust"], v["gpx_min"], v["gpx_gzip"],
            v["gpx_zstd19"])
    P("")
    P("**Seconds to send** (typical / optimistic throughput from section 5), payload only:\n")
    keys = list(at["payload_B"])
    row("Link", *[f"{k} ({at['payload_B'][k]:,} B)" for k in keys])
    row(*["---"] * (len(keys) + 1))
    for lk, vals in at["links"].items():
        row(lk, *[vals[k] for k in keys])
    P("")
    P("Caveats:\n")
    P("* GPX has no picture, and a SCRIBE SAR map carries one; the fair comparison is the records-only row.")
    P("* The track is synthetic (heading steered toward targets, 2 m Gaussian GPS noise, smooth elevation), not a real log. Absolute sizes will differ on real logs in both formats; treat the ratios as indicative.")
    P("* The ham map has no data beyond the centre and seven grids; the land comes from library 8, so the whole picture is a few hundred bytes. "
      "That only holds when the receiver has the libraries (see section 8 on mismatches).")
    P("* Geodesy is WGS84 ellipsoidal (Karney, via `geographiclib`; verified against its documented example, the GDA94 manual's Flinders-Buninyong line and PROJ's independent implementation to < 1 micrometre). A sphere (R = 6371.0088 km, up to 0.5% off) and rhumb lines are explicit options. UTM and MGRS are WGS84 and match pyproj to 0.2 micrometres and the `mgrs` package to 1 m rounding.")
    P("* Magnetic declination (WMM2025), contour layers and the precision selector are described below; OSM tiles are still not part of this version.\n")
    PR = MP.get("precision")
    if PR:
        P("### 9.1 Precision levels, declination and layers\n")
        P("**Precision selector.** One byte announced by a flag bit gives a record (or a coordinate draw op) its own coordinate unit "
          "(1e-5 / 1e-6 / 1e-7 / 1e-8 degree = 1.1 m / 11 cm / 1.1 cm / 1.1 mm), elevation unit (0.1 m / 0.01 m / 1 m / 1 mm), "
          "time unit (1 s / 0.1 s / 0.01 s / 1 ms) and optionally a datum code. The default (1.1 m, 0.1 m, 1 s, WGS84) has no byte at all. "
          f"One waypoint costs {PR['one_waypoint']['standard']} B at the default, {PR['one_waypoint']['fine']} B fine, "
          f"{PR['one_waypoint']['survey']} B survey and {PR['one_waypoint']['survey+NAD83']} B with a datum code.\n")
        P(f"**Byte cost on the SAR data** ({PR['track_points']}-fix track regenerated *unrounded* with 2 m GPS noise, so the finer levels spend bits on real noise, the worst case; RTK-quality tracks cost less):\n")
        row("Level", "coordinate unit", "elevation", "time", "track only (raw / robust)", "track B per fix", "vs standard", "all SAR records (raw / robust)")
        row(*["---"] * 8)
        for n, lv in PR["levels"].items():
            row(n, f"{lv['coord_unit_m']:g} m", f"{lv['ele_unit_m']:g} m", f"{lv['time_unit_s']:g} s",
                f"{lv['track_only']['raw']:,} / {lv['track_only']['robust']:,}", lv["track_bytes_per_point"],
                f"{lv['track_vs_standard_pct']:+.0f}%", f"{lv['sar_records']['raw']:,} / {lv['sar_records']['robust']:,}")
        P("")
        P("One resolution at a time (track raw bytes, the other two at the default): coordinates " +
          ", ".join(f"{k}: {v:,}" for k, v in PR["coordinate_only"].items()) + "; elevation " +
          ", ".join(f"{k}: {v:,}" for k, v in PR["elevation_only"].items()) + "; time " +
          ", ".join(f"{k}: {v:,}" for k, v in PR["time_only"].items()) +
          ". Each extra coordinate digit costs about 1 B per fix when the noise is larger than the step; time is almost free because a regular interval is sent once.\n")
        P("**Declination.** The sender sets a flag (label bearings magnetic) or adds the diagram op (4-5 B); the receiver evaluates WMM2025 "
          "for the map centre and date (`samples/p3/sar.png`, top right). All 100 rows of NOAA's official WMM2025 test file match to 0.01 degree. "
          "**Layers.** `MLAYER` names a receiver-side layer (contours 20 m here) in about 5 B and sends no geometry; the contours in "
          "`samples/p3/sar.png` come from a 0.3 MB SRTM crop installed at the receiver. A receiver without the layer draws a grid and a notice.\n")
QRJ = OUT / "samples" / "qr" / "qr_results.json"
if QRJ.exists():
    import json as _j
    Qr = _j.loads(QRJ.read_text())
    P("## 10. SCRIBE in QR codes (`scribe qr`, `scribe qr-decode`)\n")
    P("A QR code holds the **file form** (magic included) in byte mode; the encoder picks the smallest version (1-40) for the chosen ECC level (default M). "
      "Each PNG below was scanned back with zxing-cpp and compared byte for byte with the original. Data that does not fit version 40 becomes a "
      "sequence of codes built from the stream's own chunks (each code is a complete SCRIBE file; any scan order). "
      "Images: [`samples/qr/`](samples/qr/), including [`qsl_card_with_rig_qr.png`](samples/qr/qsl_card_with_rig_qr.png) (a QSL card whose QR is the rig schematic).\n")
    row("Sample", "file form", "ECC L", "ECC M", "ECC Q", "ECC H", "scan round trip")
    row(*["---"] * 7)
    for k, r in Qr.items():
        if k.startswith("_"):
            continue
        cells = []
        for e in "LMQH":
            c = r["ecc"][e]
            cells.append("does not fit (one record is bigger than a code)" if c["codes"] is None else
                         f"v{c['version']}" if c["codes"] == 1 else f"{c['codes']} codes (v{', v'.join(map(str, c['version']))})")
        row(r["title"], f"{r['bytes_file_form']} B", *cells,
            "all OK" if all(c.get("scan_roundtrip") for c in r["ecc"].values() if c["codes"]) else "FAIL")
    P("")
    P("v13 = 69x69 modules, v20 = 97x97, v40 = 177x177. The 8-byte file magic raises the needed version in about 1 of 5 cases. "
      "A phone's built-in scanner shows the bytes as garbage; use `scribe qr-decode` or a SCRIBE reader (the magic identifies the data).\n")
P("## Sources\n")
for k, v in SOURCES.items():
    P(f"* [{k}] {v}")
P("* AVIF/WebP/JPEG are from Pillow 11 (libavif/libwebp/libjpeg-turbo); zstd is from python-zstandard (level 19).")
(OUT / "results.md").write_text("\n".join(L) + "\n")

# ------------------------------------------------------------------ chart
fig = plt.figure(figsize=(16, 11), dpi=110)
fig.subplots_adjust(wspace=0.38, hspace=0.3)
fig.suptitle("SCRIBE vector bytecode vs raster & SSTV  (all numbers from measure.py)", fontsize=16, weight="bold")
ax = fig.add_subplot(2, 2, 1)
names = ["qsl", "ics213", "map", "diagram", "anim"]
series = [("SCRIBE zstd+dict", lambda r: r["zstd_dict4k"], "#2a9d8f"),
          ("SCRIBE raw", lambda r: r["scribe_raw"], "#8ab17d"),
          ("SVG+brotli", lambda r: r["svg_brotli"], "#e9c46a"),
          ("AVIF q40 SSTV-res", lambda r: list(r["raster"].values())[0]["AVIF q40"][0], "#f4a261"),
          ("JPEG q60 SSTV-res", lambda r: list(r["raster"].values())[0]["JPEG q60"][0], "#e76f51"),
          ("PNG SSTV-res", lambda r: list(r["raster"].values())[0]["PNG"][0], "#9d0208")]
import numpy as np
x = np.arange(len(names))
w = 0.13
for i, (lab, f, col) in enumerate(series):
    vals = [f(S[n]) for n in names]
    ax.bar(x + (i - 2.5) * w, vals, w, label=lab, color=col)
ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels([NICE[n].split(" (")[0] for n in names], rotation=10)
ax.set_ylabel("bytes (log)"); ax.set_title("Encoded size per sample"); ax.legend(fontsize=8, ncol=2)
ax.grid(axis="y", which="both", alpha=.3)

ax = fig.add_subplot(2, 2, 2)
r = S["qsl"]
pay = [("SCRIBE template fields", r["fields_msg"]), ("SCRIBE zstd+dict", r["zstd_dict4k"]), ("SCRIBE raw", r["scribe_raw"]),
       ("AVIF q40 320x256", r["raster"]["320x256"]["AVIF q40"][0]),
       ("JPEG q60 320x256", r["raster"]["320x256"]["JPEG q60"][0]),
       ("AVIF q40 640x496", r["raster"]["640x496"]["AVIF q40"][0])]
links = [l for l in LINKS if l[0].split(" (")[0] in ("AX.25 1200 AFSK", "VARA HF 2300", "HamDRM/EasyPal", "VARA HF 500",
                                                     "ARDOP 2000", "JS8Call Normal", "VARA FM wide")]
cols = ["#264653", "#2a9d8f", "#8ab17d", "#f4a261", "#e76f51", "#9d0208"]
y = np.arange(len(links))
h = 0.13
for i, (lab, b) in enumerate(pay):
    ax.barh(y + (i - 2.5) * h, [b / l[1] for l in links], h, color=cols[i], label=f"{lab} ({b:,} B)")
for s, c in (("Robot 36", 36), ("Scottie S1", 110), ("PD120", 126)):
    ax.axvline(c, ls="--", color="gray"); ax.text(c * 1.05, len(links) - 0.6, s, rotation=90, fontsize=8, color="gray")
ax.set_xscale("log"); ax.set_yticks(y); ax.set_yticklabels([l[0].split(" (")[0] for l in links], fontsize=8)
ax.set_xlabel("seconds (log), typical channel, payload only"); ax.set_title("QSL card airtime vs analog SSTV (dashed)")
ax.legend(fontsize=7, loc="lower right"); ax.grid(axis="x", which="both", alpha=.3)

ax = fig.add_subplot(2, 2, 3)
sp = [s for s in R["spline"] if s[2] is not None and s[0] == "coastline (organic)"]
labs = [s[1].replace(" (text bytes)", "") for s in sp]
ax.barh(range(len(sp)), [s[2] for s in sp], color=["#2a9d8f" if "CATMULL" in l or "T-chain" in l else "#e76f51" if "SVG" in l else "#8ab17d" for l in labs])
for i, s in enumerate(sp):
    ax.text(s[2] * 1.02, i, f"{s[2]} B  (max err {s[3]:.1f})", va="center", fontsize=7)
ax.set_yticks(range(len(sp))); ax.set_yticklabels(labs, fontsize=7); ax.invert_yaxis()
ax.set_xlabel("bytes"); ax.set_title("Same organic coastline curve, each spline encoding")
ax.set_xlim(0, max(s[2] for s in sp) * 1.35)

ax = fig.add_subplot(2, 2, 4)
ax.axis("off")
from PIL import Image
ims = [Image.open(OUT / "samples" / f) for f in ("qsl.png", "map.png", "diagram.png", "anim.png")]
for i, im in enumerate(ims):
    sub = fig.add_axes([0.53 + (i % 2) * 0.22, 0.27 - (i // 2) * 0.22, 0.2, 0.2])
    sub.imshow(im); sub.axis("off")
    sub.set_title(["QSL %d B" % S["qsl"]["scribe_raw"], "Map %d B" % S["map"]["scribe_raw"],
                   "Diagram %d B" % S["diagram"]["scribe_raw"], "Anim %d B" % S["anim"]["scribe_raw"]][i], fontsize=9)
fig.savefig(OUT / "comparison_chart.png", bbox_inches="tight")
print("ok")
