#!/usr/bin/env python3
"""Measure committed README gallery sources and produce reproducible cost tables.

Only reads local files and invokes offline encoders. This never opens a radio
or mailbox. See docs/review/README_COSTS.md for the comparison contract.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import gzip
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/media/readme-v2/examples.json"
sys.path.insert(0, str(ROOT / "scribe"))

# Illustrative one-lane compact DATA estimate: see quill/PAYLOAD.md.
BODY_PER_BURST = 112
MAX_BURSTS = 16
KEYED_PER_BURST = 18.616
VARA = 100.0  # assumed net B/s, no connection establishment
PACTOR3 = 80.0
VOICE_WPM = 120
VOICE_TURN_S = 1.0
FORMS = {"form", "ics", "ics213"}
APPROVED = {"K2XYZ", "WA4XAB", "KA0XTT", "W1QTH", "W1AW", "K2XYZ", "KA0XTT"}
SUMMARY_MARKER = "readme-cost-summary"
DETAIL_MARKER = "readme-cost-detail"
os.environ.setdefault("SCRIBE_TILES", "offline")


@dataclass(frozen=True)
class Baseline:
    method: str
    byte_count: int | None
    mode: str
    seconds: float
    equivalent: bool = True
    note: str = ""
    pactor_seconds: float | None = None


def make_jpeg_webp_png(png: bytes) -> tuple[bytes, bytes]:
    from PIL import Image

    with Image.open(BytesIO(png)) as opened:
        image = opened.convert("RGB")
    jpeg, webp = BytesIO(), BytesIO()
    image.save(jpeg, "JPEG", quality=82, subsampling=0, optimize=True)
    image.save(webp, "WEBP", quality=80, method=4, exact=True)
    return jpeg.getvalue(), webp.getvalue()


def gzip_bytes(data: bytes, level: int = 6) -> bytes:
    result = BytesIO()
    with gzip.GzipFile(filename="", fileobj=result, mode="wb", compresslevel=level, mtime=0) as stream:
        stream.write(data)
    return result.getvalue()


def zstd_bytes(data: bytes) -> bytes:
    import zstandard

    return zstandard.ZstdCompressor(level=3, write_content_size=True, write_checksum=False).compress(data)


def form_xml(fields: dict[str, str], sender: str, *, reply: bool = False) -> bytes:
    """Representative cached-template ICS-213 variables, not proprietary output."""
    root = ET.Element("RMS_Express_Form")
    params = ET.SubElement(root, "form_parameters")
    for key, value in (
        ("xml_file_version", "1.0"),
        ("submission_datetime", "20261206120000"),
        ("senders_callsign", sender),
        ("display_form", "ICS213_Reply_Viewer.html" if reply else "ICS213_Initial_Viewer.html"),
    ):
        ET.SubElement(params, key).text = value
    variables = ET.SubElement(root, "variables")
    aliases = {
        "from": "from_name",
        "to": "to_name",
        "subject": "subjectline",
        "approved": "approved_name",
    }
    for key, val in fields.items():
        tag = aliases.get(key, re.sub(r"[^a-z0-9_]+", "_", key.lower()).strip("_"))
        if not tag or not re.fullmatch(r"[a-z_][a-z0-9_]*", tag):
            raise ValueError(f"invalid form field key: {key!r}")
        ET.SubElement(variables, tag).text = str(val)
    return ET.tostring(root, xml_declaration=True, encoding="UTF-8")


def ascii_body(text: str) -> bytes:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("comparison text must be nonempty")
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n").encode("ascii")


def b2f(text: str, number: int, sender: str, recipient: str, subject: str,
        attachment: tuple[str, bytes] | None = None) -> bytes:
    if sender not in APPROVED or recipient not in APPROVED:
        raise ValueError("example radio address not approved")
    body = ascii_body(text)
    subject = " ".join(subject.split())[:128]
    lines = [
        f"Mid: RDME{number:08d}",
        "Date: 2026/12/06 12:00",
        "Type: Private",
        f"From: {sender}",
        f"To: {recipient}",
        f"Subject: {subject}",
        f"Body: {len(body)}",
    ]
    tail = b""
    if attachment:
        name, content = attachment
        lines.append(f"File: {len(content)} {name}")
        tail = content + b"\r\n"
    return "\r\n".join(lines).encode("ascii") + b"\r\n\r\n" + body + b"\r\n" + tail


def standalone_pdf(png: bytes) -> bytes:
    """One-page lossless raster PDF, retaining exactly the measured RGB pixels."""
    import zlib
    from PIL import Image

    with Image.open(BytesIO(png)) as opened:
        image = opened.convert("RGB")
    w, h = image.size
    # Preserve the pixel grid but choose a conventional printable-size page.
    factor = min(612 / w, 792 / h)
    pw, ph = (f"{dim * factor:.4f}" for dim in (w, h))
    picture = zlib.compress(image.tobytes(), level=6)
    drawing = f"q {pw} 0 0 {ph} 0 0 cm /Im0 Do Q\n".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pw} {ph}] /Contents 4 0 R "
            "/Resources << /XObject << /Im0 5 0 R >> >> >>"
        ).encode("ascii"),
        f"<< /Length {len(drawing)} >>\nstream\n".encode("ascii") + drawing + b"endstream",
        (
            f"<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB "
            f"/BitsPerComponent 8 /Filter /FlateDecode /Length {len(picture)} >>\nstream\n"
        ).encode("ascii") + picture + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    )
    return bytes(output)


def pdf_bytes(png: bytes, svg: bytes | None) -> tuple[bytes, str]:
    # Compare an ordinary vector PDF when its same-form SVG is available.
    if svg is not None:
        import cairocffi
        from cairosvg.surface import PDFSurface

        class StablePDF(PDFSurface):
            def _create_surface(self, w, h):
                surface, width, height = super()._create_surface(w, h)
                surface.set_metadata(cairocffi.PDF_METADATA_CREATE_DATE, "2026-12-06T12:00:00Z")
                return surface, width, height

        return StablePDF.convert(bytestring=svg, unsafe=False), "same-form vector PDF"
    return standalone_pdf(png), "lossless RGB page PDF"


def aprs_frame(monitor: str) -> tuple[bytes, float]:
    """For a position-only comparison, count the framed AX.25 UI packet."""
    src, rest = monitor.split(">", 1)
    addrs, message = rest.split(":", 1)
    if src not in APPROVED:
        raise ValueError("APRS sample source is not approved")
    if not re.match(r"^[!=]\d{4}\.\d{2}[NS].\d{5}\.\d{2}[EW].", message):
        raise ValueError("APRS baseline expects a standalone uncompressed position")
    dest, *path = addrs.split(",")
    if len(path) > 2:
        raise ValueError("APRS baseline only admits two digipeater addresses")

    def address(value: str, final: bool) -> bytes:
        call, _, ssid = value.partition("-")
        if not re.fullmatch("[A-Z0-9]{1,6}", call) or (ssid and not ssid.isdecimal()):
            raise ValueError("invalid AX.25 address")
        n = int(ssid or 0)
        if n > 15:
            raise ValueError("invalid AX.25 SSID")
        return bytes([*(ord(c) << 1 for c in call.ljust(6)), 0x60 | (n << 1) | int(final)])

    values = [dest, src, *path]
    frame = b"".join(address(v, i == len(values) - 1) for i, v in enumerate(values))
    frame += b"\x03\xf0" + message.encode("ascii")
    crc = 0xFFFF
    for value in frame:
        crc ^= value
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8408 if crc & 1 else 0)
    frame += (crc ^ 0xFFFF).to_bytes(2, "little")
    consecutive = stuffed = 0
    for value in frame:
        for bit in range(8):
            consecutive = consecutive + 1 if value & (1 << bit) else 0
            if consecutive == 5:
                stuffed += 1
                consecutive = 0
    packet = b"\x7e" + frame + b"\x7e"
    return packet, .3 + (8 * len(packet) + stuffed) / 1200


def read_asset(relative: str) -> bytes:
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"missing committed gallery path: {relative}")
    return path.read_bytes()


def voice_text(legs: list[str]) -> tuple[bytes, float, int]:
    # The transcript is modeled as voice, not treated as actual transmitted bytes.
    lines = "\r\n".join(legs)
    units = 0
    for token in re.findall(r"[A-Za-z0-9]+(?:[.'][A-Za-z0-9]+)*", lines):
        if any(c.isdigit() for c in token):
            units += len(token)  # speak numeric/callsign characters individually
        else:
            units += 1
    return lines.encode("ascii"), units * 60 / VOICE_WPM + max(0, len(legs) - 1) * VOICE_TURN_S, units


def normal_messages(example: dict) -> list[tuple[str, str, str]]:
    raw = example.get("messages")
    if raw is None:
        raw = [line for line in example.get("text", "").splitlines() if line.strip()]
    calls = "|".join(sorted(APPROVED))
    words = " ".join(entry.get("text", "") if isinstance(entry, dict) else entry for entry in raw)
    stations = list(dict.fromkeys(re.findall(rf"\b(?:{calls})\b", words)))
    if len(stations) != 2:
        stations = ["K2XYZ", "W1QTH"]
    out = []
    for index, entry in enumerate(raw):
        source, destination = stations[index % 2], stations[(index + 1) % 2]
        if isinstance(entry, dict):
            source = entry.get("from", source)
            destination = entry.get("to", destination)
            text = entry["text"]
        else:
            text = entry
            prefix = re.match(rf"^({calls})\b(?:\s+(?:replies\s+)?to\s+({calls})\b)?", text)
            if prefix:
                source = prefix.group(1)
                destination = prefix.group(2) or next(station for station in stations if station != source)
        out.append((source, destination, text))
    return out


def measurements(example: dict, baseline_root: Path | None, lzhuf: str | None) -> dict:
    kind = example["category"]
    name = example["id"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError(f"{name!r}: invalid example id")
    sources = example["source"]
    if not isinstance(sources, list) or not sources:
        raise ValueError(f"{name}: expecting one or more native objects")
    from scribe.format import FILE_MAGIC

    documents = [read_asset(path) for path in sources]
    if not all(doc.startswith(FILE_MAGIC) for doc in documents):
        raise ValueError(f"{name}: expected SCRIBE file form for every carried object")
    parts = [len(doc) for doc in documents]
    stream_parts = [len(doc) - len(FILE_MAGIC) for doc in documents]
    bursts = [math.ceil(n / BODY_PER_BURST) for n in stream_parts]
    if not all(0 < n <= MAX_BURSTS for n in bursts):
        raise ValueError(f"{name}: source doesn't fit the compact DATA profile")
    png = read_asset(example["png"])
    from PIL import Image

    with Image.open(BytesIO(png)) as art:
        width, height = art.size
    out: list[Baseline] = []

    def write(file: str, data: bytes) -> None:
        if baseline_root is not None:
            destination = baseline_root / name
            destination.mkdir(parents=True, exist_ok=True)
            (destination / file).write_bytes(data)

    def file(method: str, basename: str, data: bytes, *, note: str = "", equivalent: bool = True) -> None:
        write(basename, data)
        out.append(Baseline(method, len(data), "VARA HF model", len(data) / VARA, equivalent, note, len(data) / PACTOR3))

    def linked_mail(label: str, messages: list[bytes], *, note: str = "") -> None:
        plain = b"".join(messages)
        # Each leg is a separate message; set/reset compression at each turn.
        for n, message in enumerate(messages, 1):
            write(f"winlink-{n:02}.b2f", message)
        out.append(Baseline(label + " (raw B2F)", len(plain), "VARA HF upper estimate", len(plain) / VARA, True,
                            "Uncompressed reference; not what normal Winlink forwards. " + note, len(plain) / PACTOR3))
        gz = b"".join(gzip_bytes(m) for m in messages)
        for n, message in enumerate(messages, 1):
            write(f"winlink-{n:02}.b2f.gz", gzip_bytes(message))
        out.append(Baseline(label + " (Pat gzip)", len(gz), "VARA HF model", len(gz) / VARA, True,
                            "Pat-to-Pat negotiated gzip extension; core Winlink normally uses LZHUF. " + note,
                            len(gz) / PACTOR3))
        if lzhuf:
            compressed = []
            # Reference CLI: lzhuf e input output. Never execute a downloaded helper.
            with tempfile.TemporaryDirectory(prefix="readme-mail-") as d:
                for n, message in enumerate(messages, 1):
                    src, dst = Path(d) / "input.b2f", Path(d) / "output.lzhuf"
                    src.write_bytes(message)
                    dst.unlink(missing_ok=True)
                    subprocess.run([lzhuf, "e", str(src), str(dst)], check=True, timeout=30,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    blob = dst.read_bytes()
                    if len(blob) < 6 or int.from_bytes(blob[2:6], "little") != len(message):
                        raise ValueError("use the CRC-prefixed B2F build of lzhuf, not the generic FBB CLI")
                    restored = Path(d) / "decoded.b2f"
                    restored.unlink(missing_ok=True)
                    subprocess.run([lzhuf, "d", str(dst), str(restored)], check=True, timeout=30,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    if restored.read_bytes() != message:
                        raise ValueError("LZHUF did not round trip the exact B2F message")
                    compressed.append(blob)
                    write(f"winlink-{n:02}.b2f.lzhuf", blob)
            size = sum(map(len, compressed))
            out.append(Baseline(label + " (LZHUF)", size, "VARA HF model", size / VARA, True,
                                "Offline B2F compression, no session wrapper. " + note, size / PACTOR3))

    if kind == "qsl":
        jpeg, webp = make_jpeg_webp_png(png)
        file("JPEG", "card.jpg", jpeg, note=f"{width}×{height}, quality 82, 4:4:4.")
        file("WebP", "card.webp", webp, note=f"{width}×{height}, quality 80, method 4.")
        with Image.open(BytesIO(png)) as art:
            for mode, w, h, sec in (("Robot 36", 320, 240, 36.0), ("Martin M1", 320, 256, 114.0)):
                frame = art.convert("RGB")
                frame.thumbnail((w, h), Image.Resampling.LANCZOS)
                fitted = Image.new("RGB", (w, h), "white")
                fitted.paste(frame, ((w-frame.width)//2, (h-frame.height)//2))
                buf = BytesIO()
                fitted.save(buf, "PNG")
                write(f"sstv-{mode.lower().replace(' ', '-')}-input.png", buf.getvalue())
                out.append(Baseline(mode, None, "analog SSTV", sec, False,
                                    f"Same composition fitted to {w}×{h}; lower resolution, not a byte stream."))
    elif kind in FORMS:
        fields = example["fields"]
        body = example.get("text") or "\r\n".join(f"{key}: {value}" for key, value in fields.items())
        sender = str(fields.get("from", "WA4XAB")).split()[0]
        recipient = str(fields.get("to", "K2XYZ")).split()[0]
        xml = form_xml(fields, sender)
        file("ICS-213 XML fields", "ics213.xml", xml,
             note="Same fields; cached Winlink template assumed. Full message also shown below.")
        linked_mail("Winlink ICS-213", [b2f(body, 1, sender, recipient, "ICS 213 exercise", ("RMS_Express_Form_ICS213.xml", xml))])
        if "svg" in example:
            svg = read_asset(example["svg"])
        elif "art" in example:
            from scribe.format import decode
            from scribe.svgio import to_svg

            svg = to_svg(decode(read_asset(example["art"])), hershey_paths=True).encode("utf-8")
        else:
            svg = None
        pdf, method = pdf_bytes(png, svg)
        file("PDF", "ics213.pdf", pdf, note=f"{method.capitalize()}, matching layout and values.")
    elif kind == "map":
        file("PNG screenshot", "map.png", png,
             note=f"Same {width}×{height} map, route and markers. Bundled layers only.")
        if example.get("aprs"):
            monitor = example["aprs"]
            packet, seconds = aprs_frame(monitor)
            write("position.aprs.txt", monitor.encode("ascii") + b"\n")
            write("position.ax25", packet)
            out.append(Baseline("APRS position", len(packet), "1200 bit/s AX.25 FM", seconds, False,
                                "One point only, no route, drawing or map framing; two flags and a 0.30 s key-up assumption."))
    elif kind in {"schematic", "dimensions", "model-3d", "chart"}:
        notes = {
            "schematic": "No editable circuit semantics assumed.",
            "dimensions": "Dimensions are baked labels, not recomputed from geometry.",
            "model-3d": "The same camera view, not editable 3D geometry.",
            "chart": "The same chart view, not the underlying structured dataset.",
        }
        file("PNG", f"{name}.png", png, note=f"Same {width}×{height} drawing. {notes[kind]}")
        if "svg" not in example:
            raise ValueError(f"{name}: comparison requires a same-source SVG")
        svg = read_asset(example["svg"])
        file("SVG", f"{name}.svg", svg, note=f"Same vector view. {notes[kind]}")
        if kind == "chart":
            import csv
            from io import StringIO
            from scribe.format import decode
            from scribe.records import DATA, unkv

            (_, _, attrs, series), = (op for chunk in decode(documents[0]) for op in chunk.ops if op[0] == "DATASET")
            meta = unkv(DATA, attrs)
            (label, values), = series
            if meta.get("XEXP", 0) or meta.get("YEXP", 0):
                raise ValueError(f"{name}: update CSV baseline for scaled values")
            dest = StringIO(newline="")
            writer = csv.writer(dest, lineterminator="\n")
            writer.writerow((meta["XLABEL"], label))
            writer.writerows((meta["X0"] + i * meta["DX"], value) for i, value in enumerate(values))
            file("CSV values only", "chart.csv", dest.getvalue().encode("ascii"), equivalent=False,
                 note="Same numbers and labels; requires a separate chart tool and style.")
    elif kind == "audio":
        import wave

        wav = read_asset(example["wav"])
        with wave.open(BytesIO(wav)) as clip:
            seconds = clip.getnframes() / clip.getframerate()
            details = f"{seconds:.2f} s, {clip.getframerate()} Hz, mono {clip.getsampwidth()*8}-bit PCM"
        file("WAV audio", "audio.wav", wav,
             note=f"Exact receiver-synthesized cue ({details}); no accompanying card art.")
        file("Standard MIDI file", "audio.mid", read_asset(example["midi"]),
             note="Same score and program; sound depends on synth and there is no card art.")
    elif kind == "chat":
        data = example["text"].encode("ascii")
        file("Plain ASCII", "chat.txt", data, note="Same message text; no card layout or message structure.")
        file("gzip ASCII", "chat.txt.gz", gzip_bytes(data), note="gzip level 6, no filename or timestamp.")
        file("zstd ASCII", "chat.txt.zst", zstd_bytes(data), note="zstd level 3, no dictionary.")
    elif kind == "signed":
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

        # Public demonstration seed, never a real operator key.
        priv = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        pub = priv.public_key()
        signature = priv.sign(png)
        pub.verify(signature, png)
        package = png + pub.public_bytes(Encoding.Raw, PublicFormat.Raw) + signature
        file("PNG + Ed25519", "receipt.png.ed25519", package,
             note="Same visible receipt with a real detached 32 B public key and 64 B test signature; no trust claim.")
    elif kind == "animation":
        gif = read_asset(example["gif"])
        mp4 = read_asset(example["mp4"])
        if len(gif) > 200_000:
            raise ValueError(f"{name}: rendered GIF exceeds the 200 KB embed limit")
        fps = example["fps"]
        duration = example["seconds"]
        with Image.open(BytesIO(gif)) as animation:
            if animation.size != (width, height) or animation.n_frames != round(fps * duration):
                raise ValueError(f"{name}: GIF dimensions or frames do not match native generation settings")
        file("GIF", "animation.gif", gif,
             note=f"Same {width}×{height} native frames, {fps} fps nominal, {duration} s; Shared 48-color palette, frame deltas, no audio.")
        file("MP4", "animation.mp4", mp4,
             note=f"Same {width}×{height}, {fps} fps, {duration} s; H.264 CRF 23, 4:2:0, no audio.")
    elif kind == "exchange":
        legs = normal_messages(example)
        if not legs:
            raise ValueError(f"{name}: exchange has no transcript")
        if example.get("turns", len(legs)) != len(legs):
            raise ValueError(f"{name}: turns do not match the supplied transcript")
        winlink = []
        fields = example.get("fields")
        for n, (sender, recipient, body) in enumerate(legs, 1):
            attachment = None
            if fields and n == 1:
                xml = form_xml({key: val for key, val in fields.items() if key != "reply"}, sender)
                attachment = ("RMS_Express_Form_ICS213.xml", xml)
                write("ics213.xml", xml)
            elif fields and n == 2 and "reply" in fields:
                xml = form_xml({"from": sender, "to": recipient, "reply": fields["reply"]}, sender, reply=True)
                attachment = ("RMS_Express_Form_ICS213_Reply.xml", xml)
                write("ics213-reply.xml", xml)
            winlink.append(b2f(body, n, sender, recipient, "README exchange exercise", attachment))
        linked_mail("Winlink exchange", winlink, note=f"{len(legs)} message legs; does not reproduce live net scheduling.")
        transcript, voice, words = voice_text([body if body.startswith(sender) else f"{sender}: {body}" for sender, _, body in legs])
        write("voice-transcript.txt", transcript)
        out.append(Baseline("Voice relay", None, "SSB voice model", voice, False,
                            f"{words} spoken units, {len(legs)} turns; {len(transcript)} B of reference transcript, not sent as bytes."))
    else:
        raise ValueError(f"{name}: unexpected category {kind!r}")
    return {"id": name, "title": example["title"], "category": kind, "parts": parts,
            "source": sources, "render": example["png"], "scribe_bytes": sum(parts),
            "stream_parts": stream_parts, "stream_bytes": sum(stream_parts),
            "fragments": sum(bursts), "quill_seconds": sum(bursts) * KEYED_PER_BURST,
            "data_frame_bytes": sum(stream_parts) + 12 * sum(bursts),
            "baseline": [asdict(b) for b in out]}


def readable_seconds(n: float) -> str:
    if n >= 120:
        return f"{n / 60:.1f} min"
    return f"{n:.1f} s"


def bytes_label(n: int | None) -> str:
    return "not a byte stream" if n is None else f"{n:,} B"


def savings_ratio(scribe: int, baseline: int) -> str:
    if scribe == baseline:
        return "same size"
    larger, smaller = max(scribe, baseline), min(scribe, baseline)
    ratio = larger / smaller
    value = f"{ratio:,.0f}" if ratio >= 10 else f"{ratio:.2f}".rstrip("0").rstrip(".")
    return f"{value}× {'smaller' if baseline > scribe else 'larger'}"


def delta(quill: float, other: float) -> str:
    difference = other - quill
    return f"{readable_seconds(abs(difference))} {'saved' if difference >= 0 else 'slower'}"


def eligible(row: dict) -> list[dict]:
    # Raw B2F is a diagnostic, not a normal transmitted format.
    return [b for b in row["baseline"] if b["equivalent"] and b["byte_count"] is not None and "(raw B2F)" not in b["method"]]


def summary_markdown(rows: list[dict]) -> str:
    lines = [
        "| Example | SCRIBE bytes | Smallest comparable alternate | Size ratio | Modeled airtime saved |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        baselines = eligible(row)
        if not baselines:
            continue
        best = min(baselines, key=lambda b: (b["byte_count"], b["seconds"]))
        n, q, s = best["byte_count"], row["quill_seconds"], row["scribe_bytes"]
        lines.append(f"| [{row['title']}](#{row['id']}) | {bytes_label(s)} | {bytes_label(n)} ({best['method']}) | "
                     f"{savings_ratio(s, n)} | {delta(q, best['seconds'])} |")
    lines += ["", "SCRIBE byte counts are on disk; airtime excludes the 8-byte file marker per object. "
              "Airtime is modeled, not measured on air: QUILL HF compact DATA vs. alternate file bodies at "
              "an assumed 100 B/s VARA HF. The alternate is the smallest comparable candidate in each row; "
              "the columns do not compare reception at equal SNR. See [methods and limitations](docs/review/README_COSTS.md)."]
    return "\n".join(lines)


def per_example_markdown(row: dict) -> str:
    q, s = row["quill_seconds"], row["scribe_bytes"]
    label = (f"**{bytes_label(s)} SCRIBE on disk ({bytes_label(row['stream_bytes'])} stream) "
             f"· ≈{readable_seconds(q)} QUILL HF DATA.**")
    if len(row["parts"]) > 1 or row["category"] == "exchange":
        label += f" All {len(row['parts'])} carried objects; {bytes_label(row['data_frame_bytes'])} including DATA-frame overhead, before padding and ACKs."
    lines = [label, "", "| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |",
             "|---|---:|---:|---:|---|"]
    for b in row["baseline"]:
        n = b["byte_count"]
        ratio = savings_ratio(s, n) if n is not None and b["equivalent"] else "different capability"
        time = f"{readable_seconds(b['seconds'])} ({b['mode']})"
        if b["pactor_seconds"] is not None:
            time += f"; {readable_seconds(b['pactor_seconds'])} (PACTOR 3 model)"
        note = b["note"].replace("|", "\\|")
        lines.append(f"| {b['method']} | {bytes_label(n)} | {time} | {ratio} | {note} |")
    return "\n".join(lines)


def detail_markdown(rows: list[dict]) -> str:
    return "\n\n".join(f"<a id=\"{row['id']}\"></a>\n\n### {row['title']}\n\n{per_example_markdown(row)}" for row in rows)


def splice_markdown(markdown: str, marker: str, content: str) -> str:
    start, end = f"<!-- {marker}:start -->", f"<!-- {marker}:end -->"
    pattern = re.escape(start) + r"\n.*?\n" + re.escape(end)
    result, count = re.subn(pattern, lambda m: f"{start}\n{content}\n{end}", markdown, flags=re.DOTALL)
    if count != 1:
        raise ValueError(f"README must have exactly one {marker} block")
    return result


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, default=MANIFEST)
    p.add_argument("--baseline-dir", type=Path, help="also write the actual baseline assets and transcripts here")
    p.add_argument("--lzhuf", help="optional trusted Winlink-compatible lzhuf CLI; include its measured result")
    view = p.add_mutually_exclusive_group()
    view.add_argument("--summary", action="store_true", help="print summary Markdown")
    view.add_argument("--detail", action="store_true", help="print detailed Markdown")
    view.add_argument("--json", action="store_true", help="print machine-readable JSON")
    view.add_argument("--write-readme", type=Path, help="update summary and each per-example Markdown marker block")
    view.add_argument("--check-readme", type=Path, help="validate summary and each per-example Markdown marker block")
    a = p.parse_args()
    try:
        examples = json.loads(a.manifest.read_text(encoding="utf-8"))["examples"]
        ids = [example["id"] for example in examples]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("manifest must provide unique example ids")
        rows = [measurements(e, a.baseline_dir, a.lzhuf) for e in examples]
        if a.json:
            print(json.dumps({"examples": rows}, indent=2, ensure_ascii=False))
        elif a.write_readme or a.check_readme:
            readme = a.write_readme or a.check_readme
            original = readme.read_text(encoding="utf-8")
            updated = splice_markdown(original, SUMMARY_MARKER, summary_markdown(rows))
            for row in rows:
                updated = splice_markdown(updated, f"{DETAIL_MARKER}-{row['id']}", per_example_markdown(row))
            if a.check_readme and original != updated:
                print(f"{readme}: generated README cost blocks are stale", file=sys.stderr)
                return 1
            if a.write_readme:
                readme.write_text(updated, encoding="utf-8")
        elif a.detail:
            print(detail_markdown(rows))
        else:
            print(summary_markdown(rows))
        return 0
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
