"""SCRIBE in a QR code (SPEC section 17).

`export`   bytes -> one QR code (byte mode, smallest version for the chosen ECC level) or, when the data does not
           fit version 40, a *sequence* of QR codes built from the stream's own chunks.
`decode_images`  images -> the original bytes (scans with zxing-cpp, else OpenCV, else pyzbar).

A single QR carries the **file form** (8-byte magic + stream), so a scanned code is a complete `.sbrd`.

Each part repeats the complete stream header, which carries the grammar-2 canvas and palette.
For alpha streams it also repeats the canvas H chunk. Each part adds a q marker (index, total,
set ID) and its share of the framed chunks. The marker and any split record chunks use the
CRC mode declared by the stream header. Each part can be rendered on its own. merge_parts
accepts parts in any order and emits one header and one copy of any repeated alpha canvas.
"""
from __future__ import annotations

import io
import struct

from . import format as F, hdr02, raster, reassembly as guard

ECC_LEVELS = ("L", "M", "Q", "H")
# data capacity in bytes of a version-40 symbol in byte mode (ISO/IEC 18004), per error-correction level
MAX_BYTES = {"L": 2953, "M": 2331, "Q": 1663, "H": 1273}
QR_PART_CHUNK = "q"


class QrTooBig(ValueError):
    pass


# ----------------------------------------------------------------------------- single symbols
def _segno():
    try:
        import segno
    except ImportError as e:                       # pragma: no cover
        raise RuntimeError("scribe qr needs the 'segno' package (pip install segno)") from e
    return segno


def make(data: bytes, ecc: str = "M", min_version=None, max_version=None):
    """One QR code, byte mode, the smallest version that holds `data` at `ecc` (segno does not raise the error
    level on its own, boost_error=False). Raises QrTooBig past version 40 (or past max_version)."""
    ecc = ecc.upper()
    if ecc not in ECC_LEVELS:
        raise ValueError(f"ECC level must be one of {ECC_LEVELS}")
    if len(data) > MAX_BYTES[ecc]:
        raise QrTooBig(f"{len(data)} bytes does not fit one QR code at ECC {ecc} (version 40 holds {MAX_BYTES[ecc]})")
    seg = _segno()
    qr = seg.make(data, mode="byte", error=ecc, micro=False, boost_error=False, version=min_version,
                  encoding=None)
    if max_version and qr.version > max_version:
        raise QrTooBig(f"needs version {qr.version} at ECC {ecc}, above the requested maximum {max_version}")
    return qr


def versions(data: bytes) -> dict:
    """{ecc: version or None (does not fit)} for the four error-correction levels"""
    out = {}
    for e in ECC_LEVELS:
        try:
            out[e] = make(data, e).version
        except QrTooBig:
            out[e] = None
    return out


def capacity(version: int, ecc: str) -> int:
    """byte-mode data capacity of a version/ECC (found by probing segno; cached)."""
    key = (version, ecc.upper())
    if key not in _CAP:
        seg = _segno()
        lo, hi = 1, MAX_BYTES[ecc.upper()]
        while lo < hi:                                   # largest n that still fits `version`
            mid = (lo + hi + 1) // 2
            try:
                q = seg.make(bytes(mid), mode="byte", error=ecc.upper(), micro=False, boost_error=False, version=version)
                ok = q.version == version
            except Exception:
                ok = False
            lo, hi = (mid, hi) if ok else (lo, mid - 1)
        _CAP[key] = lo
    return _CAP[key]


_CAP: dict = {}


def to_image(qr, scale: int = 8, border: int = 4, dark="black", light="white"):
    """PIL image of a segno QR (quiet zone `border` modules, as the standard requires: 4)"""
    from PIL import Image
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=scale, border=border, dark=dark, light=light)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


# ----------------------------------------------------------------------------- raw chunk handling
def _split(stream: bytes, *, allow_standalone=False):
    """Return header bytes, raw chunks and the chunk CRC mode."""
    r = F.R(stream, fuel=F.ReceiveFuel())
    v02 = bool(stream) and hdr02.is_v02(stream[0])
    if v02:
        byte = r.u8()
        header = hdr02.read_header(r, byte)
        with_crc = not (byte & hdr02.NOCRC)
    else:
        F.read_header(r, F.Doc(), F.ALL_CAPS, "best-effort")
        with_crc = True
    head = stream[:r.p]
    trailer = 2 if with_crc else 0
    chunks = []
    while r.more():
        start = r.p
        typ = chr(r.u8() & 0x7F)
        if v02 and typ == "H":
            raise ValueError("invalid grammar-2 chunk")
        n = r.u()
        # Check the whole chunk (including CRC trailer) before copying,
        # then copy only the retained raw frame, not an intermediate payload.
        if n + trailer > r.end - r.p:
            raise ValueError("short read")
        r.p += n + trailer
        chunks.append((typ, stream[start:r.p]))
    # A single scanned file goes to the normal best-effort decoder. For a
    # multipart transfer, check the CRC covering the repeated folded canvas.
    if v02 and header.crc_error and (not allow_standalone or any(t == QR_PART_CHUNK for t, _ in chunks)):
        raise ValueError(header.crc_error)
    return head, chunks, with_crc


def _part_chunk(idx: int, total: int, setid: int, with_crc=True) -> bytes:
    w = F.W(); w.u(idx); w.u(total); w.raw(struct.pack(">H", setid))
    return F._frame(QR_PART_CHUNK, bytes(w.b), with_crc=with_crc)


def _read_part(part: bytes):
    """-> (idx, total, setid, header, canvas, [(type, raw chunk)]) or None if the bytes carry no `q` chunk"""
    head, chunks, with_crc = _split(F.as_stream(part), allow_standalone=True)
    marker = None
    canvas = None
    if not any(t == QR_PART_CHUNK for t, _ in chunks):
        return None
    for t, raw in chunks:
        if with_crc:
            frame = memoryview(raw)
            if F.crc16(frame[:-2]) != int.from_bytes(frame[-2:], "big"):
                raise ValueError(f"invalid QR part '{t}' chunk CRC")
        if t == QR_PART_CHUNK:
            if marker is not None:
                raise ValueError("duplicate QR part marker")
            marker = raw
        elif t == "H":
            if canvas is not None and canvas != raw:
                raise ValueError("inconsistent QR canvas within part")
            canvas = raw
    r = F.R(marker)
    if r.u8() & F.CHUNK_COMP_FLAG:
        raise ValueError("compressed QR part marker")
    n = r.u()
    pr = F.R(r.raw(n))
    idx, total = pr.u(), pr.u()
    setid = struct.unpack(">H", pr.raw(2))[0]
    if pr.more():
        raise ValueError("trailing QR part marker bytes")
    guard.check_index(idx - 1, total)
    return idx, total, setid, head, canvas, chunks


def _shrink(t, raw, room, version=F.CORE_VERSION, with_crc=True):
    """An oversized raw `r` (records) chunk is cut at record boundaries into several `r` chunks, which the format allows
    (records are independent ops). Other chunks, and single records larger than `room`, are returned unchanged."""
    if len(raw) <= room or t != "r" or raw[0] & F.CHUNK_COMP_FLAG:
        return [(t, raw)]
    r = F.R(raw); r.u8(); n = r.u()
    chunk = F.parse_payload("r", r.raw(n), version=version)
    out, cur = [], []
    def frame(ops):
        return F._frame("r", F.chunk_payload(F.Chunk("r", ops=list(ops)), version=version), with_crc=with_crc)
    def flush():
        if cur:
            out.append(("r", frame(cur)))
            cur.clear()
    for op in chunk.ops:
        trial = frame(cur + [op])
        if len(trial) > room and cur:
            flush()
        cur.append(op)
    flush()
    return out


def split_parts(data: bytes, ecc: str = "M", max_version: int = 40) -> list:
    """Deal the chunks of a SCRIBE file/stream out to as few QR payloads as possible, each at most the byte-mode capacity of
    `max_version` at `ecc`. Every payload is a complete .sbrd (file form). Raises QrTooBig if one chunk alone is too large
    (rebuild the picture with a smaller `--chunk`)."""
    ecc = ecc.upper()
    stream = F.as_stream(data)
    head, chunks, with_crc = _split(stream)
    h_chunk = next((c for t, c in chunks if t == "H"), b"")
    body = [(t, c) for t, c in chunks if t != "H"]
    cap = capacity(max_version, ecc)
    setid = F.crc16(stream)
    fixed = len(F.FILE_MAGIC) + len(head) + len(h_chunk) + len(_part_chunk(127, 127, 0, with_crc))
    room = cap - fixed
    if room < 16:
        raise QrTooBig("QR version too small for even the framing of a part; raise max_version")
    pieces = []
    for t, c in body:
        pieces += _shrink(t, c, room, F.CORE_VERSION if not hdr02.is_v02(stream[0]) else hdr02.GRAMMAR, with_crc)
    for t, c in pieces:
        if len(c) > room:
            hint = ("one record (a long track?) is bigger than a part; simplify it (--simplify) or use a larger QR version/lower ECC"
                    if t == "r" else "re-encode with a smaller --chunk")
            raise QrTooBig(f"a '{t}' chunk of {len(c)} B does not fit in {room} B of room per QR part "
                           f"(version {max_version}, ECC {ecc}); {hint}")

    def deal(limit):
        gs, cur, used = [], [], 0
        for t, c in pieces:
            if used + len(c) > limit and cur:
                gs.append(cur); cur, used = [], 0
            cur.append(c); used += len(c)
        if cur or not gs:
            gs.append(cur)
        return gs
    groups = deal(room)
    lo, hi = max(len(c) for _, c in pieces) if pieces else 1, room      # balance: smallest limit that keeps the part count
    while lo < hi:
        mid = (lo + hi) // 2
        if len(deal(mid)) == len(groups):
            hi = mid
        else:
            lo = mid + 1
    groups = deal(hi)
    n = len(groups)
    parts = []
    for i, g in enumerate(groups):
        parts.append(F.FILE_MAGIC + head + _part_chunk(i + 1, n, setid, with_crc) + h_chunk + b"".join(g))
    return parts


def merge_parts(parts) -> bytes:
    """payloads of one set (any order, each index exactly once) -> the original file-form bytes.
    Raises ValueError listing the missing part numbers if the set is incomplete or mixes sets."""
    by = {}
    used = 0
    identity = None
    for scan, part in enumerate(parts, 1):
        guard.check_count(scan)
        used = guard.add_bytes(used, memoryview(part).nbytes)
        info = _read_part(part)
        if info is None:
            raise ValueError("a payload is not a SCRIBE QR part (no 'q' chunk)")
        idx, total, setid, head, canvas, chunks = info
        if identity is None:
            identity = (total, setid, head, canvas)
        elif identity[:3] != (total, setid, head):
            raise ValueError("payloads from different sets or with inconsistent headers/counts")
        elif identity[3] != canvas:
            raise ValueError("inconsistent QR canvas across parts")
        if idx in by:
            raise ValueError("duplicate QR part index")
        by[idx] = chunks
    if identity is None:
        raise ValueError("no QR parts supplied")
    total, _, head, _ = identity
    missing = [k for k in range(1, total + 1) if k not in by]
    if missing:
        raise ValueError(f"missing QR part(s) {missing} of {total}")
    output = [F.FILE_MAGIC, head]
    used = guard.add_bytes(len(F.FILE_MAGIC), len(head))
    h_done = False
    for k in range(1, total + 1):
        for t, raw in by[k]:
            if t == QR_PART_CHUNK:
                continue
            if t == "H":
                if h_done:
                    continue
                h_done = True
            used = guard.add_bytes(used, len(raw))
            output.append(raw)
    return b"".join(output)


# ----------------------------------------------------------------------------- export
def export(data: bytes, ecc: str = "M", max_version=None):
    """-> (list of segno QR codes, notes). One code when it fits; otherwise a sequence (notes explain)."""
    notes = []
    data = F.as_file(data)
    try:
        return [make(data, ecc, max_version=max_version)], notes
    except QrTooBig as e:
        cap_v = max_version or 40
        notes.append(f"WARNING: {len(data)} bytes does not fit a single QR code at ECC {ecc.upper()} "
                     f"(version {cap_v} holds {capacity(cap_v, ecc)} bytes). Using a multi-QR sequence built from the stream's chunks.")
    parts = split_parts(data, ecc, max_version or 40)
    return [make(p, ecc, max_version=max_version) for p in parts], notes


# ----------------------------------------------------------------------------- scanning
def _decode_zxing(img):
    import zxingcpp
    import numpy as np
    out = []
    for r in zxingcpp.read_barcodes(np.asarray(img.convert("L")), formats=zxingcpp.BarcodeFormat.QRCode):
        out.append(bytes(r.bytes))
    return out


def _decode_cv(img):
    import cv2
    import numpy as np
    arr = np.asarray(img.convert("RGB"))[:, :, ::-1].copy()
    det = cv2.QRCodeDetector()
    out = []
    if hasattr(det, "detectAndDecodeBytesMulti"):
        ok, vals, _pts, _ = det.detectAndDecodeBytesMulti(arr)
        if ok:
            out += [bytes(v) for v in vals if v]
    if not out and hasattr(det, "detectAndDecodeBytes"):
        v = det.detectAndDecodeBytes(arr)[0]
        if v:
            out.append(bytes(v))
    return out


def _decode_zbar(img):
    from pyzbar import pyzbar
    return [bytes(d.data) for d in pyzbar.decode(img) if d.type == "QRCODE"]


BACKENDS = (("zxing-cpp", _decode_zxing), ("opencv", _decode_cv), ("pyzbar", _decode_zbar))


def _scan_size_allowed(w, h):
    return 0 < w <= raster.MAX_SIDE and 0 < h <= raster.MAX_SIDE and w * h <= raster.MAX_PIXELS


def decode_image(img):
    """-> (list of payload bytes found in the image, backend name). Tries each installed backend; also retries with the
    image scaled up and with a quiet-zone border, which helps tight crops."""
    # Pillow exposes dimensions without loading the pixels of a lazy image.
    # Admit the source and each optional retry before conversion or copying.
    w, h = img.size
    if not _scan_size_allowed(w, h):
        raise ValueError("QR scan image dimensions exceed the pixel or side limit")
    from PIL import Image, ImageOps
    errors = []
    variants = [img]
    border = 40
    pad_ok = _scan_size_allowed(w + 2 * border, h + 2 * border)
    zoom_ok = max(w, h) < 400 and _scan_size_allowed(w * 4, h * 4)
    if pad_ok or zoom_ok:
        rgb = img.convert("RGB")
        if pad_ok:
            variants.append(ImageOps.expand(rgb, border=border, fill="white"))
        if zoom_ok:
            variants.append(rgb.resize((w * 4, h * 4), Image.Resampling.NEAREST))
    for name, fn in BACKENDS:
        for v in variants:
            try:
                got = fn(v)
            except ImportError as e:
                errors.append(f"{name}: {e}")
                break
            except Exception as e:                         # a backend that chokes is not fatal
                errors.append(f"{name}: {e}")
                continue
            if got:
                return got, name
    raise ValueError("no QR code found" + (" (" + "; ".join(errors) + ")" if errors else ""))


def decode_images(images):
    """list of PIL images -> (original file-form bytes, notes). A single payload is returned as is; payloads with `q` chunks are merged."""
    payloads, notes, used, scanned = [], [], 0, 0
    for count, im in enumerate(images, 1):
        guard.check_count(count)
        got, backend = decode_image(im)
        notes.append(f"{len(got)} code(s) via {backend}")
        for raw in got:
            scanned += 1
            guard.check_count(scanned)
            guard.add_bytes(0, len(raw), max(MAX_BYTES.values()))
            used = guard.add_bytes(used, len(raw))
            payloads.append(raw)
    if payloads:
        raw = payloads[0]
        if all(p == raw for p in payloads) and _read_part(raw) is None:
            return F.as_file(raw), notes
    return merge_parts(payloads), notes
