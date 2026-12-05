//! Receive-side static raster admission. Never calls a codec.
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

pub(crate) const MAX_BYTES: usize = 2 * 1024 * 1024;
pub(crate) const MAX_SIDE: u32 = 4096;
pub(crate) const MAX_PIXELS: u32 = 4 * 1024 * 1024;
pub(crate) const NOTICE: &str = "raster omitted: unsupported, invalid, or over receive limit";
pub(crate) const FALLBACK_RESERVE: usize = 32;
type Dims = (u32, u32);

fn block(b: &[u8], at: usize, n: usize) -> Option<&[u8]> {
    b.get(at..at.checked_add(n)?)
}

fn byte(b: &[u8], p: usize) -> Option<u8> {
    b.get(p).copied()
}

fn be16(b: &[u8], at: usize) -> Option<u16> {
    Some(u16::from_be_bytes(block(b, at, 2)?.try_into().ok()?))
}

fn be32(b: &[u8], at: usize) -> Option<u32> {
    Some(u32::from_be_bytes(block(b, at, 4)?.try_into().ok()?))
}

fn le16(b: &[u8], at: usize) -> Option<u32> {
    Some(u16::from_le_bytes(block(b, at, 2)?.try_into().ok()?).into())
}

fn le32(b: &[u8], at: usize) -> Option<u32> {
    Some(u32::from_le_bytes(block(b, at, 4)?.try_into().ok()?))
}

fn le24(b: &[u8], at: usize) -> Option<u32> {
    let [x,y,z] = <[u8; 3]>::try_from(block(b, at, 3)?).ok()?;
    Some(u32::from_le_bytes([x,y,z,0]))
}

fn png(b: &[u8]) -> Option<Dims> {
    if !b.starts_with(b"\x89PNG\r\n\x1a\n\0\0\0\x0dIHDR") { return None; }
    let dims = (be32(b, 16)?, be32(b, 20)?);
    let mut rest = b.get(33..)?;
    let mut pixels = false;
    loop {
        let n = usize::try_from(be32(rest, 0)?).ok()?;
        let k = block(rest, 4, 4)?;
        rest = rest.get(n.checked_add(12)?..)?;
        match k {
            b"IEND" => return (n == 0 && rest.is_empty() && pixels).then_some(dims),
            b"IDAT" => pixels = true,
            b"PLTE" | b"tRNS" | b"sRGB" | b"cHRM" | b"gAMA" | b"pHYs" | b"sBIT" |
                b"bKGD" | b"hIST" | b"tIME" | b"tEXt" | b"eXIf" => {},
            // No animated, duplicate IHDR or compressed ancillary chunks.
            _ => return None,
        }
    }
}

fn jpeg(b: &[u8]) -> Option<Dims> {
    let mut rest = b.strip_prefix(b"\xff\xd8")?;
    let (mut in_scan, mut scanned, mut dims) = (false, false, None);
    loop {
        if in_scan {
            rest = rest.get(rest.iter().position(|&b| b == 255)?..)?;
        }
        rest = rest.strip_prefix(&[255])?;
        if let Some(k) = rest.iter().position(|&b| b != 255) {
            rest = rest.get(k..)?;
        }
        let (&marker, after) = rest.split_first()?;
        rest = after;
        if in_scan && (marker == 0 || (0xd0..=0xd7).contains(&marker)) { continue; }
        in_scan = false;
        if marker == 0xd9 { return if scanned && rest.is_empty() { dims } else { None }; }
        let n = usize::from(be16(rest, 0)?);
        if n < 2 { return None; }
        let segment = rest.get(..n)?;
        rest = rest.get(n..)?;
        match marker {
            0xc0..=0xc2 if dims.is_none() && n >= 8 && byte(segment, 2)? == 8 => {
                dims = Some((be16(segment, 5)?.into(), be16(segment, 3)?.into()));
            }
            0xda if dims.is_some() => { in_scan = true; scanned = true; }
            0xe2 if segment.get(2..)?.starts_with(b"MPF\0") => return None,
            0xc4 | 0xdb | 0xdd | 0xfe | 0xe0..=0xef => {},
            // Also excludes alternate frames, DNL and nested SOI.
            _ => return None,
        }
    }
}

fn webp(b: &[u8]) -> Option<Dims> {
    if !b.starts_with(b"RIFF") || block(b, 8, 4)? != b"WEBP" ||
        usize::try_from(le32(b, 4)?).ok()?.checked_add(8)? != b.len() { return None; }
    let mut rest = b.get(12..)?;
    let (mut canvas, mut dims, mut first) = (None, None, true);
    while !rest.is_empty() {
        let (kind, n) = (rest.get(..4)?, usize::try_from(le32(rest, 4)?).ok()?);
        let data = block(rest, 8, n)?;
        rest = rest.get(n.checked_add(8)?.checked_add(n & 1)?..)?;
        match kind {
            b"VP8X" if first && n == 10 && byte(data, 0)? & 2 == 0 => {
                canvas = Some((le24(data, 4)?.checked_add(1)?, le24(data, 7)?.checked_add(1)?));
            }
            b"VP8 " if dims.is_none() && n >= 10 && byte(data, 0)? & 1 == 0 &&
                block(data, 3, 3)? == b"\x9d\x01*" => {
                dims = Some((le16(data, 6)? & 0x3fff, le16(data, 8)? & 0x3fff));
            }
            b"VP8L" if dims.is_none() && n >= 5 && byte(data, 0)? == 0x2f => {
                let v = le32(data, 1)?;
                dims = Some(((v & 0x3fff).checked_add(1)?, ((v >> 14) & 0x3fff).checked_add(1)?));
            }
            b"ALPH" | b"ICCP" | b"EXIF" | b"XMP " => {},
            _ => return None,
        }
        first = false;
    }
    if canvas.is_none() || canvas == dims { dims } else { None }
}

type Boxes<'a> = Vec<(&'a [u8], &'a [u8])>;

fn boxes(mut b: &[u8]) -> Option<Boxes<'_>> {
    let mut out = Vec::new();
    for _ in 0..24 {
        if b.is_empty() { return Some(out); }
        let n = usize::try_from(be32(b, 0)?).ok()?;
        if n < 8 { return None; }
        out.push((block(b, 4, 4)?, b.get(8..n)?));
        b = b.get(n..)?;
    }
    b.is_empty().then_some(out)
}

fn unique<'a, const N: usize>(b: &'a [u8], kinds: [&[u8]; N]) -> Option<[&'a [u8]; N]> {
    let entries = boxes(b)?;
    if entries.len() != N { return None; }
    let mut out = [b"".as_slice(); N];
    for (kind, dst) in kinds.into_iter().zip(out.iter_mut()) {
        let mut matching = entries.iter().filter(|(k, _)| *k == kind);
        *dst = matching.next()?.1;
        if matching.next().is_some() { return None; }
    }
    Some(out)
}

fn av1_bits(b: &[u8], p: &mut usize, width: u32) -> Option<u32> {
    let mut field = 0_u32;
    for _ in 0..width {
        let bit_index = 7_usize.checked_sub(*p & 7)?;
        let bit = byte(b, *p >> 3)? >> bit_index & 1;
        field = field.checked_shl(1)? | u32::from(bit);
        *p = p.checked_add(1)?;
    }
    Some(field)
}

fn av1_size(mut b: &[u8]) -> Option<Dims> {
    let (mut dims, mut frame) = (None, false);
    for i in 0..8 {
        if b.is_empty() { return if frame { dims } else { None }; }
        let (&header, next) = b.split_first()?;
        b = next;
        if header & 0x87 != 2 { return None; } // explicit size; no extension or reserved bits
        let mut n = None;
        let mut length = 0_usize;
        for shift in [0, 7, 14, 21] {
            let (&v, next) = b.split_first()?;
            b = next;
            length |= usize::from(v & 127).checked_shl(shift)?;
            if v < 128 { n = Some(length); break; }
        }
        let n = n?;
        let unit = b.get(..n)?;
        b = b.get(n..)?;
        match (header >> 3) & 15 {
            2 if n == 0 && i == 0 => {},
            1 if dims.is_none() && !frame && (3..=64).contains(&n) => {
                let mut p = 0;
                if av1_bits(unit, &mut p, 3)? != 0 || av1_bits(unit, &mut p, 2)? != 3 { return None; }
                av1_bits(unit, &mut p, 5)?; // level
                let w = av1_bits(unit, &mut p, 4)?.checked_add(1)?;
                let h = av1_bits(unit, &mut p, 4)?.checked_add(1)?;
                dims = Some((av1_bits(unit, &mut p, w)?.checked_add(1)?, av1_bits(unit, &mut p, h)?.checked_add(1)?));
            }
            6 if dims.is_some() && !frame && n != 0 => frame = true,
            _ => return None,
        }
    }
    None
}

fn avif(b: &[u8]) -> Option<Dims> {
    let [ft, meta, data] = unique(b, [b"ftyp", b"meta", b"mdat"])?;
    if !ft.starts_with(b"avif") || ft.get(8..)?.chunks(4).any(|x| x == b"avis") { return None; }
    let [handler, pitm, loc, info, properties] =
        unique(meta.strip_prefix(&[0; 4])?, [b"hdlr", b"pitm", b"iloc", b"iinf", b"iprp"])?;
    if block(handler, 8, 4)? != b"pict" || pitm.len() != 6 || be32(pitm, 0)? != 0 { return None; }
    let item = be16(pitm, 4)?;
    if loc.len() != 22 || !loc.starts_with(b"\0\0\0\0D\0\0\x01") ||
        be16(loc, 8)? != item || block(loc, 10, 4)? != b"\0\0\0\x01" { return None; }
    let start = usize::try_from(be32(loc, 14)?).ok()?;
    let n = usize::try_from(be32(loc, 18)?).ok()?;
    // One undivided av01 item occupying the final mdat.
    if start.checked_add(n)? != b.len() || n != data.len() || b.get(start..)?.as_ptr() != data.as_ptr() {
        return None;
    }
    let [infe] = unique(info.strip_prefix(b"\0\0\0\0\0\x01")?, [b"infe"])?;
    if !infe.starts_with(b"\x02\0\0\0") || be16(infe, 4)? != item ||
        block(infe, 6, 6)? != b"\0\0av01" { return None; }
    let [p, a] = unique(properties, [b"ipco", b"ipma"])?;
    let props = boxes(p)?;
    let count = props.len();
    if !matches!(count, 3 | 4) || a.len() != count.checked_add(11)? || be32(a, 0)? != 0 ||
        be32(a, 4)? != 1 || be16(a, 8)? != item || usize::from(byte(a, 10)?) != count { return None; }
    let mut indices: Vec<usize> = a.get(11..)?.iter().map(|i| usize::from(i & 127)).collect();
    indices.sort_unstable();
    if !indices.into_iter().eq(1..=count) { return None; }
    let (ispe, config) = if count == 3 {
        let [ispe, config, _] = unique(p, [b"ispe", b"av1C", b"pixi"])?;
        (ispe, config)
    } else {
        let [ispe, config, _, _] = unique(p, [b"ispe", b"av1C", b"pixi", b"colr"])?;
        (ispe, config)
    };
    if ispe.len() != 12 || be32(ispe, 0)? != 0 || config.len() != 4 || byte(config, 0)? != 0x81 { return None; }
    let dims = (be32(ispe, 4)?, be32(ispe, 8)?);
    (av1_size(data)? == dims).then_some(dims)
}

pub(crate) fn dimensions(codec: u8, data: &[u8], max_pixels: u32) -> Option<Dims> {
    if data.is_empty() || data.len() > MAX_BYTES { return None; }
    let (w, h) = match codec { 1 => png(data), 2 => jpeg(data), 3 => webp(data), 4 => avif(data), _ => None }?;
    ((1..=MAX_SIDE).contains(&w) && (1..=MAX_SIDE).contains(&h) &&
        w.checked_mul(h)? <= max_pixels.min(MAX_PIXELS)).then_some((w, h))
}

pub(crate) fn mime(codec: u8) -> Option<&'static str> {
    match codec {
        1 => Some("image/png"), 2 => Some("image/jpeg"), 3 => Some("image/webp"),
        4 => Some("image/avif"), _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ordinary_codecs_fit_exact_tiny_pixel_limit() {
        let fixtures: [(u8, &[u8]); 4] = [
            (1, include_bytes!("../../../conformance/security/raster/tiny.png")),
            (2, include_bytes!("../../../conformance/security/raster/tiny.jpg")),
            (3, include_bytes!("../../../conformance/security/raster/tiny.webp")),
            (4, include_bytes!("../../../conformance/security/raster/tiny.avif")),
        ];
        for (codec, data) in fixtures {
            assert_eq!(dimensions(codec, data, 6), Some((3, 2)));
            assert_eq!(dimensions(codec, data, 5), None);
        }
    }
}
