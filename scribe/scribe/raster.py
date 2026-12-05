"""Small receive-side header gate; never invokes an image decoder."""

MAX_BYTES = 2 * 1024 * 1024
MAX_SIDE = 4096
MAX_PIXELS = 4 * 1024 * 1024
FORMATS = {1: "PNG", 2: "JPEG", 3: "WEBP", 4: "AVIF"}
NOTICE = "raster omitted: unsupported, invalid, or over receive limit"
FALLBACK_RESERVE = 32


def _u(b, p, n, order="big"):
    if p < 0 or p + n > len(b):
        raise ValueError("short raster header")
    return int.from_bytes(b[p:p+n], order)


def _png(b):
    if b[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\x0dIHDR":
        return None
    dims = _u(b, 16, 4), _u(b, 20, 4)
    p, seen_pixels = 33, False
    while p + 12 <= len(b):
        n, kind = _u(b, p, 4), b[p+4:p+8]
        p += 12 + n
        if p > len(b):
            return None
        if kind == b"IEND":
            return dims if n == 0 and p == len(b) and seen_pixels else None
        if kind == b"IDAT":
            seen_pixels = True
        elif kind not in (b"PLTE", b"tRNS", b"sRGB", b"cHRM", b"gAMA", b"pHYs",
                          b"sBIT", b"bKGD", b"hIST", b"tIME", b"tEXt", b"eXIf"):
            # No dimension-changing, animated or compressed ancillary chunks.
            return None
    return None


def _jpeg(b):
    if b[:2] != b"\xff\xd8":
        return None
    p, in_scan, dims, scanned = 2, False, None, False
    while p < len(b):
        if in_scan:
            p = b.find(b"\xff", p)
            if p < 0:
                return None
        if b[p] != 255:
            return None
        while p < len(b) and b[p] == 255:
            p += 1
        if p == len(b):
            return None
        marker = b[p]
        p += 1
        if in_scan and (marker == 0 or 0xD0 <= marker <= 0xD7):
            continue
        in_scan = False
        if marker == 0xD9:
            return dims if scanned and p == len(b) else None
        n = _u(b, p, 2)
        if n < 2 or p + n > len(b):
            return None
        if marker in (0xC0, 0xC1, 0xC2):
            if dims is not None or n < 8 or b[p+2] != 8:
                return None
            dims = _u(b, p+5, 2), _u(b, p+3, 2)
        elif marker == 0xDA:
            if dims is None:
                return None
            in_scan = scanned = True
        elif marker not in (0xC4, 0xDB, 0xDD, 0xFE) and not 0xE0 <= marker <= 0xEF:
            # Includes alternate frames, DNL (late dimensions) and nested SOI.
            return None
        elif marker == 0xE2 and n >= 6 and b[p+2:p+6] == b"MPF\x00":
            return None
        p += n
    return None


def _webp(b):
    if b[:4] != b"RIFF" or b[8:12] != b"WEBP" or _u(b, 4, 4, "little") + 8 != len(b):
        return None
    p, canvas, dims = 12, None, None
    while p + 8 <= len(b):
        kind, n = b[p:p+4], _u(b, p+4, 4, "little")
        start, end = p + 8, p + 8 + n
        next_p = end + (n & 1)
        if next_p > len(b):
            return None
        if kind == b"VP8X":
            if p != 12 or n != 10 or b[start] & 2:
                return None
            canvas = 1 + _u(b, start+4, 3, "little"), 1 + _u(b, start+7, 3, "little")
        elif kind == b"VP8 ":
            if dims is not None or n < 10 or b[start] & 1 or b[start+3:start+6] != b"\x9d\x01*":
                return None
            dims = (_u(b, start+6, 2, "little") & 0x3FFF, _u(b, start+8, 2, "little") & 0x3FFF)
        elif kind == b"VP8L":
            if dims is not None or n < 5 or b[start] != 0x2F:
                return None
            v = _u(b, start+1, 4, "little")
            dims = (1 + (v & 0x3FFF), 1 + ((v >> 14) & 0x3FFF))
        elif kind not in (b"ALPH", b"ICCP", b"EXIF", b"XMP "):
            return None
        p = next_p
    return dims if p == len(b) and (canvas is None or canvas == dims) else None


def _boxes(raw):
    """Bounded box iterator; a raster may not hide nested or open-ended boxes."""
    p = 0
    for _ in range(24):
        if p == len(raw):
            return
        n = _u(raw, p, 4)
        if n < 8 or p + n > len(raw):
            break
        yield bytes(raw[p+4:p+8]), raw[p+8:p+n]
        p += n
    if p != len(raw):
        raise ValueError("unbounded AVIF boxes")


def _unique(raw, expected):
    boxes = list(_boxes(raw))
    d = dict(boxes)
    if len(d) != len(boxes) or set(d) != expected:
        raise ValueError("unsupported AVIF box layout")
    return d


def _av1_size(raw):
    # Reduced still sequence: 3 profile + still and reduced flags + 5 level,
    # then fixed-width fields describing the maximum coded dimensions.
    p, dims, frames = 0, None, 0
    for i in range(8):
        if p == len(raw):
            return dims if frames == 1 else None
        header = _u(raw, p, 1)
        p += 1
        if header & 0x87 != 2:  # no extension/reserved bits; explicit size
            return None
        kind, n = (header >> 3) & 15, 0
        for i in range(4):
            v = _u(raw, p, 1)
            p += 1
            n |= (v & 127) << (7 * i)
            if v < 128:
                break
        else:
            return None
        unit = raw[p:p+n]
        if len(unit) != n:
            return None
        p += n
        if kind == 2 and n == 0 and i == 0:
            continue
        if kind == 1 and dims is None and frames == 0 and 3 <= n <= 64:
            bits = int.from_bytes(unit, "big")
            left = 8 * n
            def read(width):
                nonlocal left
                left -= width
                if left < 0:
                    raise ValueError("short AV1 header")
                return bits >> left & ((1 << width) - 1)
            if read(3) != 0 or read(2) != 3:
                return None
            read(5)
            wb, hb = 1 + read(4), 1 + read(4)
            dims = 1 + read(wb), 1 + read(hb)
        elif kind == 6 and dims is not None and frames == 0 and n:
            frames = 1
        else:
            return None
    return None


def _avif(b):
    entries = list(_boxes(memoryview(b)))
    top = dict(entries)
    if len(entries) != 3 or set(top) != {b"ftyp", b"meta", b"mdat"} or entries[-1][0] != b"mdat":
        return None
    ft = top[b"ftyp"]
    if bytes(ft[:4]) != b"avif" or any(bytes(ft[i:i+4]) == b"avis" for i in range(8, len(ft), 4)):
        return None
    raw = top[b"meta"]
    if bytes(raw[:4]) != b"\0" * 4:
        return None
    meta = _unique(raw[4:], {b"hdlr", b"pitm", b"iloc", b"iinf", b"iprp"})
    if bytes(meta[b"hdlr"][8:12]) != b"pict":
        return None
    pitm = meta[b"pitm"]
    if len(pitm) != 6 or _u(pitm, 0, 4) != 0:
        return None
    item = _u(pitm, 4, 2)
    loc = meta[b"iloc"]
    if (len(loc) != 22 or bytes(loc[:8]) != b"\0\0\0\0D\0\0\x01"
            or _u(loc, 8, 2) != item or bytes(loc[10:14]) != b"\0\0\0\x01"):
        return None
    start, n = _u(loc, 14, 4), _u(loc, 18, 4)
    # Strict subset: one undivided av01 item occupying the final mdat.
    if start + n != len(b) or n != len(top[b"mdat"]):
        return None
    info = meta[b"iinf"]
    if bytes(info[:6]) != b"\0\0\0\0\0\x01":
        return None
    infe = _unique(info[6:], {b"infe"})[b"infe"]
    if (bytes(infe[:4]) != b"\x02\0\0\0" or _u(infe, 4, 2) != item
            or bytes(infe[6:12]) != b"\0\0av01"):
        return None
    p = _unique(meta[b"iprp"], {b"ipco", b"ipma"})
    props = list(_boxes(p[b"ipco"]))
    assoc = p[b"ipma"]
    if (len(props) not in (3, 4) or len(assoc) != 11 + len(props) or _u(assoc, 0, 4) != 0
            or _u(assoc, 4, 4) != 1 or _u(assoc, 8, 2) != item or assoc[10] != len(props)
            or sorted(i & 127 for i in assoc[11:]) != list(range(1, len(props) + 1))):
        return None
    prop = dict(props)
    if len(prop) != len(props) or set(prop) not in (
            {b"ispe", b"pixi", b"av1C"}, {b"ispe", b"pixi", b"av1C", b"colr"}):
        return None
    ispe, config = prop[b"ispe"], prop[b"av1C"]
    if len(ispe) != 12 or _u(ispe, 0, 4) != 0 or len(config) != 4 or config[0] != 0x81:
        return None
    dims = _u(ispe, 4, 4), _u(ispe, 8, 4)
    return dims if _av1_size(top[b"mdat"]) == dims else None


def dimensions(codec, data, *, max_pixels=MAX_PIXELS):
    """Return checked (width, height) for a supported static raster, or None."""
    if not (0 < len(data) <= MAX_BYTES):
        return None
    parser = {1: _png, 2: _jpeg, 3: _webp, 4: _avif}.get(codec)
    if parser is None:
        return None
    try:
        d = parser(data)
    except (ValueError, KeyError, IndexError):
        return None
    if d and 0 < d[0] <= MAX_SIDE and 0 < d[1] <= MAX_SIDE and d[0] * d[1] <= max_pixels:
        return d
    return None
