//! Hershey stroke fonts exported from the public-domain set the reference uses.
//! Coordinates are already shifted so the baseline is y = 0 (Python subtracts 9).

use std::sync::OnceLock;

pub const CAP: f64 = 21.0;

pub struct Glyph {
    pub width: i32,
    pub strokes: Vec<Vec<(i16, i16)>>,
}

pub struct Font {
    pub glyphs: Vec<Option<Glyph>>,
}

fn fonts() -> &'static [Font] {
    static F: OnceLock<Vec<Font>> = OnceLock::new();
    F.get_or_init(|| {
        let b = include_bytes!("../assets/hershey.bin");
        let mut p = 4usize; // HRS1
        let nfonts = u16::from_le_bytes([b[p], b[p + 1]]) as usize;
        p += 2;
        let mut fonts = Vec::with_capacity(crate::read::cap(nfonts));
        for _ in 0..nfonts {
            let ng = u16::from_le_bytes([b[p], b[p + 1]]) as usize;
            p += 2;
            let mut tmp: Vec<Option<Glyph>> = Vec::new();
            for _ in 0..ng {
                let code = u16::from_le_bytes([b[p], b[p + 1]]) as usize;
                p += 2;
                let width = i16::from_le_bytes([b[p], b[p + 1]]) as i32;
                p += 2;
                let ns = u16::from_le_bytes([b[p], b[p + 1]]) as usize;
                p += 2;
                let mut strokes = Vec::with_capacity(crate::read::cap(ns));
                for _ in 0..ns {
                    let np = u16::from_le_bytes([b[p], b[p + 1]]) as usize;
                    p += 2;
                    let mut st = Vec::with_capacity(crate::read::cap(np));
                    for _ in 0..np {
                        let x = i16::from_le_bytes([b[p], b[p + 1]]);
                        p += 2;
                        let y = i16::from_le_bytes([b[p], b[p + 1]]);
                        p += 2;
                        st.push((x, y));
                    }
                    strokes.push(st);
                }
                if tmp.len() <= code {
                    tmp.resize_with(code + 1, || None);
                }
                tmp[code] = Some(Glyph { width, strokes });
            }
            fonts.push(Font { glyphs: tmp });
        }
        fonts
    })
}

pub fn font(id: usize) -> &'static Font {
    let f = fonts();
    &f[id.min(f.len().saturating_sub(1))]
}

pub fn has_char(fid: usize, ch: char) -> bool {
    let f = font(fid);
    let c = ch as usize;
    f.glyphs.get(c).and_then(|g| g.as_ref()).is_some()
}

pub fn text_layout(fid: usize, s: &str) -> (f64, Vec<Vec<(f64, f64)>>) {
    let f = font(fid);
    let mut width = 0.0;
    let mut strokes = Vec::new();
    let mut xoff = 0.0;
    for ch in s.chars() {
        let g = f.glyphs.get(ch as usize).and_then(|g| g.as_ref());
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
    use super::*;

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
                assert_eq!(strokes[stroke][0].0, x);
                stroke += text_layout(font, &ch.to_string()).1.len();
            }
        }
    }
}
