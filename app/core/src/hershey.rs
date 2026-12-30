//! Hershey stroke fonts exported from the public-domain set the reference uses.
//! Coordinates are already shifted so the baseline is y = 0 (Python subtracts 9).
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use std::sync::OnceLock;

pub const CAP: f64 = 21.0;

pub struct Glyph {
    pub width: i32,
    draw_work: usize,
    pub strokes: Vec<Vec<(i16, i16)>>,
}

pub struct Font {
    pub glyphs: Vec<Option<Glyph>>,
}

fn fonts() -> &'static [Font] {
    static F: OnceLock<Vec<Font>> = OnceLock::new();
    F.get_or_init(|| decode_fonts(include_bytes!("../assets/hershey.bin")).unwrap_or_default())
}

fn decode_fonts(bytes: &[u8]) -> Option<Vec<Font>> {
    let mut words = bytes.strip_prefix(b"HRS1")?.chunks_exact(2);
    let mut read = || Some(u16::from_le_bytes(words.next()?.try_into().ok()?));
    let nfonts = usize::from(read()?);
    let mut fonts = Vec::with_capacity(crate::read::cap(nfonts));
    for _ in 0..nfonts {
        let ng = usize::from(read()?);
        let mut glyphs = Vec::new();
        for _ in 0..ng {
            let code = usize::from(read()?);
            let width = i32::from(i16::from_le_bytes(read()?.to_le_bytes()));
            let ns = usize::from(read()?);
            let mut strokes = Vec::with_capacity(crate::read::cap(ns));
            let mut draw_work = ns;
            for _ in 0..ns {
                let np = usize::from(read()?);
                draw_work = draw_work.saturating_add(np);
                let mut stroke = Vec::with_capacity(crate::read::cap(np));
                for _ in 0..np {
                    let x = i16::from_le_bytes(read()?.to_le_bytes());
                    let y = i16::from_le_bytes(read()?.to_le_bytes());
                    stroke.push((x, y));
                }
                strokes.push(stroke);
            }
            if glyphs.len() <= code {
                glyphs.resize_with(code.checked_add(1)?, || None);
            }
            *glyphs.get_mut(code)? = Some(Glyph { width, draw_work, strokes });
        }
        fonts.push(Font { glyphs });
    }
    Some(fonts)
}

pub fn font(id: usize) -> &'static Font {
    static EMPTY: Font = Font { glyphs: Vec::new() };
    let f = fonts();
    f.get(id).or_else(|| f.first()).unwrap_or(&EMPTY)
}

/// Characters the stroke renderer draws itself because the Hershey data has no glyph:
/// the middle dot and multiplication sign used as separators in the bundled art.
pub(crate) fn synthesized(ch: char) -> bool {
    matches!(ch, '·' | '×')
}

pub(crate) fn drafted(ch: char) -> bool {
    matches!(ch, '°' | '±' | '⌀' | 'Ω' | 'λ')
}

/// Borrow consecutive stroke-font or drafting-symbol runs without staging the text.
pub(crate) fn draft_runs(mut text: &str) -> impl Iterator<Item = (bool, &str)> {
    std::iter::from_fn(move || {
        let special = drafted(text.chars().next()?);
        let end = text.find(|ch| drafted(ch) != special).unwrap_or(text.len());
        let (run, rest) = text.split_at(end);
        text = rest;
        Some((special, run))
    })
}

pub(crate) fn draft_advance(ch: char, size: f64, map_label: bool) -> f64 {
    size * if map_label && ch == '°' { 0.5 } else { 0.7 }
}

fn synthesized_width(ch: char) -> f64 {
    if ch == '·' { 10.0 } else { 16.0 }
}

/// Strokes for a synthesized character, offset by `xoff` Hershey units.
fn synthesized_strokes(ch: char, xoff: f64) -> Vec<Vec<(f64, f64)>> {
    if ch == '·' {
        // A small ring at mid x-height reads as a dot once stroked.
        let (cx, cy, r) = (xoff + 5.0, -7.0, 1.6);
        let n = 8;
        let ring = (0..=n)
            .map(|i| {
                let a = std::f64::consts::TAU * i as f64 / n as f64;
                (cx + r * a.cos(), cy + r * a.sin())
            })
            .collect();
        vec![ring]
    } else {
        vec![
            vec![(xoff + 3.0, -12.0), (xoff + 13.0, -2.0)],
            vec![(xoff + 3.0, -2.0), (xoff + 13.0, -12.0)],
        ]
    }
}

pub fn has_char(fid: usize, ch: char) -> bool {
    if synthesized(ch) { return true; }
    let f = font(fid);
    let c = ch as usize;
    f.glyphs.get(c).and_then(|g| g.as_ref()).is_some()
}

/// Count the retained shape data without materializing stroke vectors.
pub(crate) fn glyph_work(fid: usize, ch: char) -> usize {
    if ch == '°' { return 10; } // The synthesized stroke has nine points.
    if synthesized(ch) { return if ch == '·' { 10 } else { 6 }; } // strokes plus points
    font(fid).glyphs.get(ch as usize).and_then(Option::as_ref)
        .map_or(0, |g| g.draw_work)
}

/// Advance in canvas units; does not build or traverse stroke arrays.
pub(crate) fn advance_width(fid: usize, s: &str, size: f64) -> f64 {
    let f = font(fid);
    let width = s.chars().fold(0.0, |width, ch| {
        width + if ch == '°' { 12.0 } else if synthesized(ch) { synthesized_width(ch) } else {
            f.glyphs.get(ch as usize).and_then(Option::as_ref)
                .map_or(0.0, |g| f64::from(g.width))
        }
    });
    width * (size / CAP)
}

/// Debit character scans and the geometry to be staged before building paths.
pub(crate) fn admit_strokes(fid: usize, s: &str, mut charge: impl FnMut(usize) -> bool) -> bool {
    if !charge(s.len()) { return false; }
    charge(s.chars().fold(0usize, |n, ch|
        n.saturating_add(glyph_work(fid, ch).saturating_mul(4))))
}

/// Wrap one paragraph using borrowed words, measuring each once. The return
/// flag is set only when another line would have been emitted.
pub(crate) fn wrap_lines(s: &str, max_width: f64, max_lines: usize, space: f64,
    mut width: impl FnMut(&str) -> f64, mut charge: impl FnMut(usize) -> bool,
) -> Option<(Vec<String>, bool)> {
    if !charge(s.len().saturating_add(1)) { return None; }
    let mut out = Vec::new();
    let mut line = String::new();
    let mut used = 0.0;
    for word in s.split_whitespace() {
        if out.len() == max_lines { return Some((out, true)); }
        let w = width(word);
        if !line.is_empty() && used + space + w > max_width {
            out.push(std::mem::take(&mut line));
            if out.len() == max_lines { return Some((out, true)); }
            used = 0.0;
        }
        if !line.is_empty() {
            line.push(' ');
            used += space;
        }
        line.push_str(word);
        used += w;
    }
    if !line.is_empty() { out.push(line); }
    Some((out, false))
}

pub fn text_layout(fid: usize, s: &str) -> (f64, Vec<Vec<(f64, f64)>>) {
    let f = font(fid);
    let mut width = 0.0;
    let mut strokes = Vec::new();
    let mut xoff = 0.0;
    for ch in s.chars() {
        let g = f.glyphs.get(ch as usize).and_then(|g| g.as_ref());
        if synthesized(ch) {
            let w = synthesized_width(ch);
            strokes.extend(synthesized_strokes(ch, xoff));
            xoff += w;
            width += w;
            continue;
        }
        if ch == '°' {
            let mut st = Vec::new();
            let (cx, cy, r) = (xoff + 6.0, -14.0, 4.0);
            let n = 8;
            for i in 0..=n {
                let a = std::f64::consts::TAU * i as f64 / n as f64;
                st.push((cx + r * a.cos(), cy + r * a.sin()));
            }
            strokes.push(st);
            xoff += 12.0;
            width += 12.0;
            continue;
        }
        let Some(g) = g else { continue };
        for st in &g.strokes {
            strokes.push(st.iter().map(|(x, y)| (*x as f64 + xoff, *y as f64)).collect());
        }
        xoff += g.width as f64;
        width += g.width as f64;
    }
    (width, strokes)
}

/// Polylines in canvas units, and the advance width.
pub fn place(fid: usize, s: &str, x: f64, y: f64, size: f64, talign: u8) -> (Vec<Vec<(f64, f64)>>, f64) {
    let (w, strokes) = text_layout(fid, s);
    let k = size / CAP;
    let ha = talign & 3;
    let va = (talign >> 2) & 3;
    let ox = x - if ha == 1 { w * k / 2.0 } else if ha == 2 { w * k } else { 0.0 };
    let oy = y + if va == 1 { size / 2.0 } else if va == 2 { size } else { 0.0 };
    let lines = strokes
        .into_iter()
        .map(|st| st.into_iter().map(|(px, py)| (ox + px * k, oy + py * k)).collect())
        .collect();
    (lines, w * k)
}

#[cfg(test)]
mod tests {
    #[test]
    fn unknown_ids_use_font_zero() {
        for id in [super::fonts().len(), usize::MAX] {
            assert!(std::ptr::eq(super::font(id), super::font(0)));
        }
    }

    use super::*;

    #[test]
    fn wrapping_measures_words_once_and_bounds_lines() {
        let mut seen = Vec::new();
        let mut charged = 0;
        let (lines, omitted) = wrap_lines("one two three four", 7.0, 2, 1.0, |word| {
            seen.push(word.to_owned());
            super::advance_width(0, word, 4.0)
        }, |n| { charged = n; true }).unwrap();
        assert_eq!(lines, ["one", "two"]);
        assert!(omitted);
        assert_eq!(seen, ["one", "two", "three"]);
        assert_eq!(charged, 19);
    }

    #[test]
    fn glyph_admission_metadata_matches_ordinary_layout() {
        let s = "QSL 73°";
        let (strokes, width) = place(0, s, 0.0, 0.0, 7.0, 0);
        assert_eq!(advance_width(0, s, 7.0), width);
        let staged = strokes.iter().fold(strokes.len(), |n, stroke| n.saturating_add(stroke.len()));
        let measured = s.chars().fold(0usize, |n, ch| n.saturating_add(glyph_work(0, ch)));
        assert_eq!(measured, staged);
    }

    #[test]
    fn narrow_i_keeps_its_bearings_in_diagram_labels() {
        // First points and total advances from the Python reference at native cap height.
        for (font, starts, advance) in [
            (0, [4.0, 25.0, 47.0], 50.0),
            (1, [4.0, 24.0, 47.0], 50.0),
        ] {
            let (width, strokes) = text_layout(font, "RIG");
            assert_eq!(width, advance);
            let mut stroke = 0;
            for (ch, x) in "RIG".chars().zip(starts) {
                let start = strokes.get(stroke).and_then(|line| line.first());
                assert_eq!(start.map(|point| point.0), Some(x));
                stroke = stroke.checked_add(text_layout(font, &ch.to_string()).1.len()).unwrap();
            }
        }
    }
}
