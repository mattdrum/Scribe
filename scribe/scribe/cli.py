#!/usr/bin/env python3
"""SCRIBE command line (`python scribe.py ...` or `python -m scribe ...`).
  scribe encode in.svg out.sbrd [--chunk 160] [--compress none|robust|dict] (default robust)
  scribe pack in.sbrd out.sbrd [--compress none|robust|dict]   recompress per chunk
  scribe render in.sbrd out.png [--w 1280 --h 1024] [--t 1.0] [--templates dir]
  scribe svg in.sbrd out.svg                      SCRIBE -> SVG
  scribe dump in.sbrd                             chunk summary + ops
  scribe disasm in.sbrd [out.scribe-asm]              SCRIBE assembly for alpha and grammar 2
  scribe asm in.scribe-asm out.sbrd                   assemble (.scribe, optional .msg and .canvas for grammar 2, .chunk)
  scribe info in.sbrd                             header: version, caps, libraries, decoder verdict
  scribe render in.sbrd out.png [--page N] [--best-effort]
  scribe gpx2sbrd in.gpx out.sbrd [--simplify M] [--robust]   waypoints/routes/tracks -> records-only SCRIBE
  scribe geo2sbrd in.(gpx|kml|geojson) out.sbrd [--tolerance-m N] [--png out.png]
      GPX/KML/GeoJSON -> auto-fitted map card (markers, polylines, area outlines; existing primitives only)
  scribe qr in.sbrd [out.png] [--ecc L|M|Q|H] [--scale 8] [--border 4] [--max-version V] [--svg]
                                                    QR code of the file (byte mode, smallest version for the ECC level, default M);
                                                    no out.png = print the version needed at each ECC level. Past version 40 it warns and
                                                    writes a multi-QR sequence out-1of3.png ... built from the stream's chunks
  scribe qr-decode scan.png|dir|'glob*' [out.sbrd]    read a QR code (or a whole sequence) back into a .sbrd; zxing-cpp, OpenCV or pyzbar
  scribe adif2qso in.adi out.sbrd [--my-grid G] [--call CALL] [--title T] [--subtitle S] [--legend band|mode]
                                  [--labels plain|box] [--size N | --w N --h N] [--png out.png]
                                                    ADIF log (Ham2K PoLo, other loggers) -> "QSO report" map card:
                                                    V1 QSO records + packed station GRID, a line from the station to each
                                                    contact's grid-square centre, legend counts, activation header
  scribe sbrd2gpx in.sbrd out.gpx                   map records -> GPX (also: kml2sbrd, sbrd2kml; old names gpx2vr etc. still work)
  scribe spice2sbrd in.cir out.sbrd [--png out.png]  SPICE netlist (.cir/.net/.sp) -> library-9 schematic (netlist-only;
                                                    the receiver autoroutes the wires)
"""
import argparse
import io
import os
import sys
from pathlib import Path
from scribe.animlint import ScribeLintWarning, lint_animation, lint_loop_seams, print_authoring_warnings
from scribe.format import ScribeReject, encode, decode, frame_chunk, crc16, as_file, as_stream
from scribe.receive_io import InputLimit, MAX_FILE_BYTES, read_file
from scribe.svgio import compile_svg, to_svg
from scribe.render import render_png


def _thread_files(directory):
    """Preflight a bounded batch before decoding any of its messages."""
    from scribe.refs import Store
    files, total = [], 0
    with os.scandir(directory) as entries:
        for i, entry in enumerate(entries):
            if i >= 4096:
                raise InputLimit("thread directory exceeds 4096 entries")
            if not entry.name.endswith(".sbrd") or not entry.is_file(follow_symlinks=False):
                continue
            if len(files) >= Store.MAX_MESSAGES:
                raise InputLimit("too many thread files")
            size = entry.stat(follow_symlinks=False).st_size
            total += size
            if total > Store.MAX_RAW_BYTES:
                raise InputLimit("thread files exceed the history byte limit")
            files.append((Path(entry.path), min(size, MAX_FILE_BYTES)))
    return sorted(files)


def _open_card(path):
    b = read_file(path)
    report = []
    try:
        doc = decode(b, report=report, policy="best-effort")
    except ValueError:
        return b, None, report
    if doc or getattr(doc, "canvas", None) is not None or getattr(doc, "msg", None):
        return b, doc, report
    if not report:
        # A complete header alone can also be a valid blank card.
        from scribe.refs import MessageIntegrityError, message_id
        try:
            message_id(b)
        except MessageIntegrityError:
            pass
        else:
            return b, doc, report
    return b, None, report


def dump(b, doc, rep):
    print(f"# {len(b)} bytes ({'file' if b[:1] == b'\x89' else 'stream'} form), {len(rep)} chunks: {rep}")
    for c in doc:
        fb = frame_chunk(c)
        head = {"H": f"canvas {c.w}x{c.h} bg={c.bg}", "D": f"pass {c.pass_}",
                "T": f"template id={c.tid} canvas {c.w}x{c.h}",
                "F": f"fields for template {c.tid} (crc {c.tcrc:04x}): {c.values}",
                "S": "symbols", "A": "animation", "u": "audio", "r": "records",
                "G": f"page {c.page} {c.title!r}"}.get(c.type, f"extension/unknown ({len(c.data)} B)")
        print(f"[{c.type}] {len(fb)} B  {head}")
        for op in c.ops:
            print("   ", op[0], *[repr(a) for a in op[1:]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("inp")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--chunk", type=int, default=None)
    ap.add_argument("--w", type=int)
    ap.add_argument("--h", type=int)
    ap.add_argument("--t", type=float, default=0.0)
    ap.add_argument("--page", type=int, default=0)
    ap.add_argument("--best-effort", action="store_true")
    ap.add_argument("--ecc", choices=["L", "M", "Q", "H", "l", "m", "q", "h"], default="M", help="qr: error-correction level")
    ap.add_argument("--scale", type=int, default=8, help="qr: pixels per module")
    ap.add_argument("--border", type=int, default=4, help="qr: quiet zone in modules (the standard asks for 4)")
    ap.add_argument("--max-version", type=int, default=None, help="qr: never use a bigger symbol than this; longer data becomes a sequence")
    ap.add_argument("--svg", action="store_true", help="qr: write SVG instead of PNG")
    ap.add_argument("--png", default=None, help="spice2sbrd/geo2sbrd/adif2qso: also render a PNG preview")
    ap.add_argument("--stream", action="store_true",
                    help="write the on-air stream form (no 8-byte file magic) instead of the file form")
    ap.add_argument("--my-grid", default=None, help="adif2qso: station Maidenhead locator (default: MY_GRIDSQUARE in the log)")
    ap.add_argument("--call", default=None, help="adif2qso: station callsign for the header (default: STATION_CALLSIGN)")
    ap.add_argument("--title", default=None, help="adif2qso: header title (default: CALL at park/summit reference)")
    ap.add_argument("--subtitle", default=None, help="adif2qso: second header line, e.g. the park name")
    ap.add_argument("--legend", choices=["band", "mode"], default="band", help="adif2qso: legend and line colours")
    ap.add_argument("--labels", choices=["plain", "box"], default="plain",
                    help="adif2qso: plain callsign labels, or coloured boxes drawn with ordinary ops (until LBOX lands)")
    ap.add_argument("--size", type=int, default=None, help="adif2qso: square card side in card units (default 1024)")
    ap.add_argument("--simplify", type=float, default=None, help="gpx2sbrd: Douglas-Peucker tolerance in metres")
    ap.add_argument("--tolerance-m", type=float, default=None, metavar="N",
                    help="geo2sbrd: Douglas-Peucker simplification tolerance in metres (default 8; 0 disables)")
    ap.add_argument("--robust", action="store_true",
                    help="per-chunk min(raw, plain zstd); survives a dictionary mismatch")
    ap.add_argument("--compress", choices=["none", "robust", "dict"], default=None,
                    help="per-chunk compression (default robust): none = raw, robust = no dictionary, dict = also try zstd+dict")
    ap.add_argument("--id-len", type=int, choices=[4, 5, 6, 8], default=8, help="id: ID length in bytes")
    a = ap.parse_args()
    a.cmd = {"gpx2vr": "gpx2sbrd", "kml2vr": "kml2sbrd", "vr2gpx": "sbrd2gpx", "vr2kml": "sbrd2kml"}.get(a.cmd, a.cmd)

    air_commands = ("pack", "qr")
    if a.cmd in (*air_commands, "render", "disasm", "info", "svg", "dump", "sbrd2gpx", "sbrd2kml"):
        try:
            b, doc, report = _open_card(a.inp)
        except (InputLimit, OSError) as e:
            sys.exit(str(e))
        if doc is None:
            print("empty card")
            sys.exit(int(a.cmd in air_commands))

    def _out(b):
        """file form by default (what lives on disk); --stream for the bare on-air bytes"""
        return b if a.stream else as_file(b)

    def _compress():
        # 0.2 decision (d): the Python tools compress by default; --compress none writes raw.
        if a.robust or a.compress is None:
            return "robust"
        return None if a.compress == "none" else a.compress
    if a.cmd == "encode":
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ScribeLintWarning)
            doc = compile_svg(Path(a.inp).read_text(), max_chunk=a.chunk)
        print_authoring_warnings(doc)
        b = encode(doc, compress=_compress())
        Path(a.out).write_bytes(_out(b))
        print(f"{len(b)} bytes (stream form; file form {len(b) + 8})" + (f"  compress={_compress()}" if _compress() else ""))
    elif a.cmd == "pack":
        b = encode(doc, compress=_compress() or "robust")
        Path(a.out).write_bytes(_out(b))
        print(f"{len(b)} bytes (stream form)  compress={_compress() or 'robust'}")
    elif a.cmd == "render":
        if not a.best_effort:
            try:
                doc = decode(b)
            except ScribeReject as e:
                sys.exit(f"rejected: {e}  (use --best-effort to render what is understood)")
        render_png(doc, a.out, size=(a.w, a.h) if a.w else None, t=a.t, page=a.page)
    elif a.cmd == "disasm":
        from scribe.asm import disassemble
        t = disassemble(b)
        Path(a.out).write_text(t) if a.out else print(t)
    elif a.cmd == "asm":
        from scribe.asm import assemble
        b = assemble(Path(a.inp).read_text())
        print_authoring_warnings(decode(b, policy="best-effort"))
        Path(a.out).write_bytes(b if a.stream else as_file(b))
        print(f"{len(b)} bytes (stream form)")
    elif a.cmd == "id":
        from scribe import refs as RF
        try:
            b = read_file(a.inp)
            m = RF.parse_message(b)
        except (RF.MessageIntegrityError, InputLimit) as exc:
            sys.exit(f"no complete SCRIBE-ID1: {exc}")
        print(f"id {m.id_n(a.id_len).hex()}  (id4 {m.id.hex()}, id8 {m.id_n(8).hex()})"
              f"  originator {m.origin or '-'}")
        for r in m.refs:
            print(f"  {r}")
    elif a.cmd == "thread":
        # inp: a directory of .sbrd files in arrival order (sorted by name); out: PNG of the thread of the last one
        from scribe import refs as RF, threadview as TV
        st, last = RF.Store(), None
        try:
            files = _thread_files(a.inp)
        except (InputLimit, OSError) as exc:
            sys.exit(f"cannot load thread directory: {exc}")
        for i, (f, limit) in enumerate(files):
            try:
                last = st.add(read_file(f, limit), arrived=float(i))
            except (RF.MessageIntegrityError, InputLimit) as exc:
                print(f"skipped {f.name}: no complete SCRIBE-ID1 ({exc})", file=sys.stderr)
        if last is None:
            sys.exit("no complete .sbrd messages in " + a.inp)
        TV.render_thread(st, st.root_of(last)).save(a.out)
        print(f"thread of {len(st)} messages written to {a.out}")
    elif a.cmd == "info":
        from scribe.format import CAPS
        try:
            d = decode(b); verdict = "OK"
        except ScribeReject as e:
            d = doc; verdict = f"REJECT: {e}"
        print(f"{d.form} form  core v{d.version}  caps 0x{d.caps:x} ({' '.join(n for n, (bit, _) in CAPS.items() if d.caps & bit)})"
              f"  libset {d.libset} {list(d.libs)}  -> {verdict}")
        for w in d.warnings:
            print("  notice:", w)
        for w in lint_animation(d):
            print("  authoring:", w)
        for t, reason in d.undecodable:
            print(f"  undecodable [{t}]:", reason)
        modes = [c.cmode for c in d if getattr(c, "cmode", 0)]
        if modes:
            print("  compressed chunks:", sum(1 for c in d if c.cmode), "of", len(d))
    elif a.cmd == "svg":
        try:
            doc = decode(b)
        except ScribeReject as e:
            sys.exit(f"rejected: {e}")
        Path(a.out).write_text(to_svg(doc, scribe_attrs=True))
    elif a.cmd == "dump":
        dump(b, doc, report)
    elif a.cmd in ("gpx2sbrd", "kml2sbrd"):
        from scribe import maps
        from scribe.builder import Builder
        txt = Path(a.inp).read_text()
        recs = maps.gpx_import(txt, simplify_m=a.simplify, elev_res_m=1.0 if a.simplify else None) \
            if a.cmd == "gpx2sbrd" else maps.kml_import(txt)
        bl = Builder(1, 1)
        for r in recs:
            bl.record(*r)
        b = encode(bl.build(include=("H", "r")), compress=_compress())
        Path(a.out).write_bytes(_out(b))
        print(f"{len(b)} bytes: " + ", ".join(f"{sum(1 for r in recs if r[0] == k)} {k}" for k in ("WPT", "ROUTE", "GTRACK", "AREA")))
    elif a.cmd == "geo2sbrd":
        from scribe import geo_import as GI
        if not a.out:
            ap.error("geo2sbrd needs an output file")
        tol = a.tolerance_m if a.tolerance_m is not None else GI.DEFAULT_TOL_M
        try:
            imp = GI.parse(Path(a.inp))
        except ValueError as e:
            sys.exit(f"geo2sbrd: {e}")
        for note in imp.skipped:
            print("skipped:", note, file=sys.stderr)
        doc = GI.to_doc(imp, tolerance_m=tol).build()
        raw = _out(encode(doc, compress=_compress()))
        Path(a.out).write_bytes(raw)
        n = {k: sum(1 for f in imp.features if f.kind == k) for k in ("wpt", "route", "track", "area")}
        print(f"{len(raw)} bytes ({'stream' if a.stream else 'file'} form): "
              f"{n['wpt']} waypoints, {n['route']} routes, {n['track']} tracks, {n['area']} areas"
              + (f", {len(imp.skipped)} skipped" if imp.skipped else ""))
        if a.png:
            GI.render_preview(raw, a.png)
            print(f"png={a.png}")
    elif a.cmd in ("sbrd2gpx", "sbrd2kml"):
        from scribe import maps
        recs = [op for c in doc if c.type == "r" for op in c.ops]
        Path(a.out).write_text(maps.gpx_export(recs) if a.cmd == "sbrd2gpx" else maps.kml_export(recs))
        print(f"{len(recs)} records")
    elif a.cmd == "qr":
        from scribe import qr as Q
        data = as_file(b)                            # a QR always carries the file form (magic included)
        ecc = a.ecc.upper()
        if not a.out:
            print(f"{a.inp}: {len(data)} bytes in file form")
            for e, v in Q.versions(data).items():
                print(f"  ECC {e}: " + (f"QR version {v} ({4 * v + 17}x{4 * v + 17} modules)" if v else
                                        f"does not fit one code (version 40 holds {Q.MAX_BYTES[e]} B); use a sequence"))
            return
        try:
            codes, notes = Q.export(data, ecc, max_version=a.max_version)
        except Q.QrTooBig as e:
            sys.exit(f"cannot make QR codes: {e}")
        for n in notes:
            print(n, file=sys.stderr)
        out = Path(a.out)
        names = [out] if len(codes) == 1 else [out.with_name(f"{out.stem}-{i + 1}of{len(codes)}{out.suffix}") for i in range(len(codes))]
        for c, nm in zip(codes, names):
            if a.svg:
                c.save(str(nm), kind="svg", scale=a.scale / 4, border=a.border)
            else:
                Q.to_image(c, a.scale, a.border).save(nm)
            print(f"{nm}: version {c.version}, ECC {ecc}, {4 * c.version + 17}x{4 * c.version + 17} modules")
        if len(codes) > 1:
            print(f"scan all {len(codes)} codes in any order: scribe qr-decode '{out.with_name(out.stem + '-*' + out.suffix)}' out.sbrd")
    elif a.cmd == "qr-decode":
        import glob
        from PIL import Image
        from scribe import qr as Q
        src = Path(a.inp)
        from itertools import islice
        scan_paths = src.glob("*.png") if src.is_dir() else (Path(f) for f in glob.iglob(a.inp))
        files = sorted(islice(scan_paths, 257))
        if not files and not src.is_dir():
            files = [src]
        def admitted_scans():
            from scribe import raster
            for file in files:
                body = read_file(file)
                for codec, fmt in raster.FORMATS.items():
                    dims = raster.dimensions(codec, body)
                    if dims is not None:
                        with Image.open(io.BytesIO(body), formats=[fmt]) as image:
                            if image.size != dims or image.n_frames != 1:
                                raise ValueError("scan image dimensions did not match its header")
                            yield image
                        break
                else:
                    raise ValueError("scan image is unsupported or exceeds the pixel limit")
        try:
            if len(files) > 256:
                raise InputLimit("too many QR scan files")
            data, notes = Q.decode_images(admitted_scans())
        except ValueError as e:
            sys.exit(f"qr-decode: {e}")
        if a.out:
            Path(a.out).write_bytes(data if not a.stream else as_stream(data))
        print(f"{len(files)} image(s): {'; '.join(notes)} -> {len(data)} bytes (file form)" + (f" -> {a.out}" if a.out else ""))
    elif a.cmd == "adif2qso":
        from scribe import adif as AD
        if not a.out:
            ap.error("adif2qso needs an output file")
        try:
            text = Path(a.inp).read_bytes().decode("utf-8-sig", errors="replace")
            log = AD.read_log(text, my_grid=a.my_grid, station=a.call)
        except AD.AdifError as e:
            sys.exit(f"adif2qso: {e}")
        side = a.size or 1024
        size = (a.w or side, a.h or side)
        doc = AD.build_card(log, legend=a.legend, labels=a.labels, title=a.title, subtitle=a.subtitle,
                            size=size).build()
        b = encode(doc, compress=_compress())
        out = _out(b)
        Path(a.out).write_bytes(out)
        n_grid = sum(1 for c in log.contacts if c.grid)
        print(f"{len(out)} bytes ({'stream' if a.stream else 'file'} form): {len(log.contacts)} QSO records, "
              f"{n_grid} with GRIDSQUARE; station {log.station or '-'} {log.my_grid or '(no grid)'}"
              + (f"; refs {', '.join(log.refs)}" if log.refs else ""))
        for note in log.notes:
            print("note:", note, file=sys.stderr)
        if a.png:
            render_png(decode(b), a.png)
            print(f"png={a.png}")
    elif a.cmd == "spice2sbrd":
        from scribe.schematic import spice_import as SI
        if not a.out:
            ap.error("spice2sbrd needs an output file")
        s = SI.parse(Path(a.inp).read_text(encoding="utf-8", errors="replace"))
        for wmsg in s.warnings:
            print("warning:", wmsg, file=sys.stderr)
        raw = _out(encode(SI.schematic_stream(s), compress=_compress()))
        Path(a.out).write_bytes(raw)
        print(f"parts: {len(s.parts)}  nets: {len(s.nets)}  {len(raw)} bytes "
              f"({'stream' if a.stream else 'file'} form) -> {a.out}")
        if a.png:
            e = SI.render_png_file(s, a.png)
            for wmsg in getattr(e, "warn", None) or []:
                print("router warning:", wmsg, file=sys.stderr)
            print(f"png={a.png}")
    else:
        ap.error("unknown command")


if __name__ == "__main__":
    main()
