//! Pinned Art Studio faces. Aliases share the inflated bytes, parsed tables and glyph paths.
use crate::geom::{Mat, Pt, Seg};
use crate::hershey;
use flate2::read::DeflateDecoder;
use std::{io::Read, sync::OnceLock};
use ttf_parser::{
    gpos::{PairAdjustment, PositioningSubtable},
    Face, GlyphId, OutlineBuilder,
};

include!(concat!(env!("OUT_DIR"), "/outline_fonts.rs"));

pub(crate) fn hershey_fallback_id(fid: usize) -> usize {
    let Some(index) = fid.checked_sub(20) else {
        return fid;
    };
    usize::from(FALLBACK.get(index).copied().unwrap_or(0))
}

pub(crate) fn resolve(fid: usize) -> Option<&'static OutlineFace> {
    let i = FACES.binary_search_by_key(&fid, |entry| entry.0).ok()?;
    let &(_, blob, cap) = FACES.get(i)?;
    static BYTES: [OnceLock<Vec<u8>>; BLOBS.len()] = [const { OnceLock::new() }; BLOBS.len()];
    static PARSED: [OnceLock<OutlineFace>; BLOBS.len()] = [const { OnceLock::new() }; BLOBS.len()];
    let compressed = *BLOBS.get(blob)?;
    let bytes = BYTES.get(blob)?.get_or_init(|| {
        let mut bytes = Vec::new();
        DeflateDecoder::new(compressed)
            .read_to_end(&mut bytes)
            .expect("bundled TTF");
        bytes
    });
    let metadata = METADATA.get(blob)?;
    Some(
        PARSED
            .get(blob)?
            .get_or_init(|| OutlineFace::new(bytes, cap, metadata)),
    )
}

pub(crate) fn advance_width(fid: usize, text: &str, size: f64) -> f64 {
    match resolve(fid) {
        Some(face) => face.advance_width(text, size),
        None => hershey::advance_width(hershey_fallback_id(fid), text, size),
    }
}

/// Width of what the text painter will actually draw, including drafting signs.
pub(crate) fn label_width(fid: usize, text: &str, size: f64, map_label: bool) -> f64 {
    if let Some(face) = resolve(fid) {
        return face.advance_width(text, size);
    }
    let fid = hershey_fallback_id(fid);
    hershey::draft_runs(text)
        .map(|(drafted, run)| {
            if drafted {
                run.chars()
                    .map(|ch| hershey::draft_advance(ch, size, map_label))
                    .sum()
            } else {
                hershey::advance_width(fid, run, size)
            }
        })
        .sum()
}

pub(crate) struct OutlineFace {
    font: Face<'static>,
    cap_height: f64,
    pairs: Vec<PairAdjustment<'static>>,
    paths: Vec<OnceLock<GlyphPath>>,
    metadata: &'static [GlyphMeta],
}

impl OutlineFace {
    fn new(bytes: &'static [u8], cap: u16, metadata: &'static [GlyphMeta]) -> Self {
        let font = Face::parse(bytes, 0).expect("pinned TTF");
        let cap = if cap > 0 {
            cap
        } else {
            font.capital_height()
                .filter(|h| *h > 0)
                .or_else(|| Some(font.glyph_bounding_box(font.glyph_index('H')?)?.y_max))
                .and_then(|h| u16::try_from(h).ok())
                .filter(|h| *h > 0)
                .unwrap_or(font.units_per_em())
        };
        let mut pairs = Vec::new();
        if let Some(gpos) = font.tables().gpos {
            for lookup in gpos.lookups {
                for sub in lookup.subtables.into_iter::<PositioningSubtable>() {
                    if let PositioningSubtable::Pair(pair) = sub {
                        pairs.push(pair);
                    }
                }
            }
        }
        let paths = (0..font.number_of_glyphs())
            .map(|_| OnceLock::new())
            .collect();
        Self {
            font,
            cap_height: f64::from(cap),
            pairs,
            paths,
            metadata,
        }
    }

    fn kern(&self, left: GlyphId, right: GlyphId) -> f64 {
        // The reference overwrites earlier entries with the last nonzero GPOS pair.
        for pair in self.pairs.iter().rev() {
            let Some(index) = pair.coverage().get(left) else {
                continue;
            };
            let values = match pair {
                PairAdjustment::Format1 { sets, .. } => {
                    sets.get(index).and_then(|set| set.get(right))
                }
                PairAdjustment::Format2 {
                    classes, matrix, ..
                } => {
                    // fontTools' classDefs enumerates only nonzero right classes.
                    let right_class = classes.1.get(right);
                    if right_class == 0 {
                        continue;
                    }
                    matrix.get((classes.0.get(left), right_class))
                }
            };
            if let Some((a, b)) = values {
                let adjustment = f64::from(a.x_advance) + f64::from(b.x_advance);
                if adjustment != 0.0 {
                    return adjustment;
                }
            }
        }
        self.font
            .tables()
            .kern
            .into_iter()
            .flat_map(|kern| kern.subtables)
            // fontTools accepts every legacy format-0 kernTable, including zero overrides.
            .filter(|sub| matches!(sub.format, ttf_parser::kern::Format::Format0(_)))
            .filter_map(|sub| sub.glyphs_kerning(left, right))
            .last()
            .map_or(0., f64::from)
    }

    fn scale(&self, size: f64) -> f64 {
        size / self.cap_height
    }

    pub(crate) fn glyph(&self, ch: char) -> Option<GlyphId> {
        self.font.glyph_index(ch)
    }

    fn advance(&self, id: GlyphId) -> f64 {
        f64::from(self.font.glyph_hor_advance(id).unwrap_or_default())
    }

    pub(crate) fn char_width(&self, ch: char, size: f64) -> f64 {
        self.advance(self.glyph(ch).unwrap_or(GlyphId(0))) * self.scale(size)
    }

    /// Visit each baseline origin in font units. Missing characters occupy .notdef's advance.
    fn walk(
        &self,
        text: &str,
        scale: f64,
        mut visit: impl FnMut(char, Option<GlyphId>, f64),
    ) -> f64 {
        let mut pos = 0.;
        let mut prev = None;
        for ch in text.chars() {
            let glyph = self.glyph(ch);
            let id = glyph.unwrap_or(GlyphId(0));
            if let Some(left) = prev {
                pos += self.kern(left, id) * scale;
            }
            visit(ch, glyph, pos);
            pos += self.advance(id) * scale;
            prev = Some(id);
        }
        pos
    }

    pub(crate) fn advance_width(&self, text: &str, size: f64) -> f64 {
        self.walk(text, 1., |_, _, _| {}) * self.scale(size)
    }

    fn path(&self, id: GlyphId) -> Option<&GlyphPath> {
        let index = usize::from(id.0);
        let meta = self.metadata.get(index)?;
        Some(self.paths.get(index)?.get_or_init(|| {
            let mut path = GlyphPath {
                turns: meta.turns,
                ..Default::default()
            };
            self.font.outline_glyph(id, &mut path);
            path
        }))
    }

    pub(crate) fn charge_work(&self, text: &str, mut charge: impl FnMut(usize) -> bool) -> bool {
        if !charge(text.len()) {
            return false;
        }
        let work = text.chars().fold(0usize, |work, ch| {
            let id = self.glyph(ch).unwrap_or(GlyphId(0));
            let points = self
                .metadata
                .get(usize::from(id.0))
                .map_or(0, |m| usize::from(m.points));
            work.saturating_add(points.max(2).saturating_add(4))
        });
        charge(work.saturating_mul(4))
    }

    pub(crate) fn layout_run(
        &self,
        text: &str,
        x: f64,
        y: f64,
        size: f64,
        align: u8,
    ) -> (Vec<Seg>, Vec<(char, Pt)>) {
        let k = self.scale(size);
        let ox = x - match align & 3 {
            1 => self.advance_width(text, size) / 2.,
            2 => self.advance_width(text, size),
            _ => 0.,
        };
        let oy = y + match (align >> 2) & 3 {
            1 => size / 2.,
            2 => size,
            _ => 0.,
        };
        let mut segs = Vec::new();
        let mut missing = Vec::new();
        self.walk(text, k, |ch, glyph, pos| {
            let gx = ox + pos;
            if let Some(path) = glyph.and_then(|id| self.path(id)) {
                path.append([k, 0., 0., -k, gx, oy], &mut segs);
            } else {
                missing.push((ch, Pt(gx, oy)));
            }
        });
        (segs, missing)
    }

    pub(crate) fn glyph_at(
        &self,
        id: GlyphId,
        center: Pt,
        size: f64,
        angle: f64,
        segs: &mut Vec<Seg>,
    ) {
        let k = self.scale(size);
        let half = self.advance(id) * k / 2.;
        let (sa, ca) = angle.sin_cos();
        if let Some(path) = self.path(id) {
            path.append(
                [
                    ca * k,
                    sa * k,
                    sa * k,
                    -ca * k,
                    center.0 - ca * half,
                    center.1 - sa * half,
                ],
                segs,
            );
        }
    }
}

struct GlyphMeta {
    points: u16,
    turns: &'static [u16],
}

#[derive(Default)]
struct GlyphPath {
    segs: Vec<Seg>,
    contour_start: usize,
    turns: &'static [u16],
}

impl GlyphPath {
    fn point(x: f32, y: f32) -> Pt {
        Pt(f64::from(x), f64::from(y))
    }

    fn append(&self, m: Mat, segs: &mut Vec<Seg>) {
        segs.extend(self.segs.iter().map(|seg| seg.transformed(m)));
    }
}

impl OutlineBuilder for GlyphPath {
    fn move_to(&mut self, x: f32, y: f32) {
        let p = Self::point(x, y);
        self.contour_start = self.segs.len();
        self.segs.push(Seg::M(p));
    }
    fn line_to(&mut self, x: f32, y: f32) {
        let p = Self::point(x, y);
        self.segs.push(Seg::L(p));
    }
    fn quad_to(&mut self, x1: f32, y1: f32, x: f32, y: f32) {
        let a = Self::point(x1, y1);
        let b = Self::point(x, y);
        self.segs.push(Seg::Q(a, b));
    }
    fn curve_to(&mut self, x1: f32, y1: f32, x2: f32, y2: f32, x: f32, y: f32) {
        let a = Self::point(x1, y1);
        let b = Self::point(x2, y2);
        let c = Self::point(x, y);
        self.segs.push(Seg::C(a, b, c));
    }
    fn close(&mut self) {
        // The reference starts at the first explicit on-curve point and lets Z
        // supply a final straight edge. ttf-parser may start at an implied point.
        let rotation = self.turns.split_first().map_or(0, |(&n, rest)| {
            self.turns = rest;
            usize::from(n)
        });
        if let Some((start, edges)) = self
            .segs
            .get_mut(self.contour_start..)
            .and_then(|c| c.split_first_mut())
        {
            if rotation > 0 && rotation < edges.len() {
                edges.rotate_left(rotation);
                if let Some(Seg::Q(_, p)) = edges.last() {
                    *start = Seg::M(*p);
                }
            }
            if matches!(edges.last(), Some(Seg::L(_))) {
                self.segs.pop();
            }
        }
        self.segs.push(Seg::Z);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn cubic_pen_preserves_both_controls_and_closes_once() {
        let mut path = GlyphPath::default();
        path.move_to(0., 0.);
        path.curve_to(0., 4., 3., 4., 3., 0.);
        path.line_to(0., 0.);
        path.close();
        let mut segs = Vec::new();
        path.append([2., 0., 0., -2., 5., 10.], &mut segs);
        assert_eq!(
            segs,
            [
                Seg::M(Pt(5., 10.)),
                Seg::C(Pt(5., 2.), Pt(11., 2.), Pt(11., 10.)),
                Seg::Z
            ]
        );
    }

    #[cfg(feature = "bundled-outline-fonts")]
    #[test]
    fn notdef_kerns_with_both_neighbors_and_gpos_overrides_legacy_kern() {
        // The Studio fonts have GPOS but no legacy kern table. Add a format-0
        // subtable to a local test face, including pairs involving glyph zero.
        let pinned = resolve(105).unwrap();
        let raw = pinned.font.raw_face();
        let table = |tag| raw.table(ttf_parser::Tag::from_bytes(tag)).unwrap();
        let a = pinned.glyph('A').unwrap().0;
        let v = pinned.glyph('V').unwrap().0;
        let mut kern = vec![0, 0, 0, 1, 0, 0, 0, 32, 0, 0, 0, 3, 0, 12, 0, 1, 0, 6];
        for (left, right, value) in [(0, v, -13i16), (a, 0, -17), (a, v, -1)] {
            kern.extend(left.to_be_bytes());
            kern.extend(right.to_be_bytes());
            kern.extend(value.to_be_bytes());
        }
        let font = Face::from_raw_tables(ttf_parser::RawFaceTables {
            head: table(b"head"),
            hhea: table(b"hhea"),
            maxp: table(b"maxp"),
            cmap: Some(table(b"cmap")),
            hmtx: Some(table(b"hmtx")),
            kern: Some(kern.leak()),
            ..Default::default()
        })
        .unwrap();
        let mut face = OutlineFace::new(raw.data, 1456, pinned.metadata);
        face.font = font;
        assert_eq!(face.advance_width("AV", 1456.), 2847.);
        assert_eq!(face.advance_width("A\u{7f}V", 1456.), 4085. - 17. - 13.);
        let (_, missing) = face.layout_run("A\u{7f}V", 0., 0., 1456., 0);
        assert_eq!(missing, [('\u{7f}', Pt(1512. - 17., 0.))]);
    }

    #[cfg(feature = "bundled-outline-fonts")]
    #[test]
    fn denied_geometry_does_not_populate_the_glyph_cache() {
        let pinned = resolve(105).unwrap();
        let face = OutlineFace::new(pinned.font.raw_face().data, 0, pinned.metadata);
        assert_eq!(face.cap_height, pinned.cap_height);
        assert!(!face.charge_work("ééé", |units| units <= "ééé".len()));
        assert!(face.paths.iter().all(|p| p.get().is_none()));
    }

    #[cfg(feature = "bundled-outline-fonts")]
    #[test]
    fn all_pinned_contours_advances_and_kerning_match_the_python_reference() {
        use sha2::{Digest, Sha256};
        use std::{
            collections::{BTreeSet, HashMap},
            process::Command,
        };
        let python = std::env::var_os("SCRIBE_PYTHON").unwrap_or_else(|| "python3".into());
        let output = Command::new(python)
            .arg(concat!(
                env!("CARGO_MANIFEST_DIR"),
                "/tests/support/outline_reference.py"
            ))
            .args(FACES.iter().map(|entry| entry.0.to_string()))
            .output()
            .unwrap();
        assert!(
            output.status.success(),
            "{}",
            String::from_utf8_lossy(&output.stderr)
        );
        type Reference = (usize, Vec<(u32, u16, f64, String)>, Vec<(u16, u16, f64)>);
        let faces: Vec<Reference> = serde_json::from_slice(&output.stdout).unwrap();
        assert_eq!(faces.len(), FACES.len());
        for (fid, glyphs, pairs) in faces {
            let face = resolve(fid).unwrap();
            let mut mapped = BTreeSet::new();
            for table in face
                .font
                .tables()
                .cmap
                .unwrap()
                .subtables
                .into_iter()
                .filter(|t| t.is_unicode())
            {
                table.codepoints(|cp| {
                    if table.glyph_index(cp).is_some() {
                        mapped.insert(cp);
                    }
                });
            }
            assert_eq!(mapped, glyphs.iter().map(|g| g.0).collect());
            for (cp, gid, advance, expected_path) in glyphs {
                let ch = char::from_u32(cp).unwrap();
                assert_eq!(face.glyph(ch), Some(GlyphId(gid)));
                assert_eq!(face.char_width(ch, face.cap_height), advance);
                let (segs, missing) =
                    face.layout_run(ch.encode_utf8(&mut [0; 4]), 0., 0., face.cap_height, 0);
                assert!(missing.is_empty());
                let mut digest = Sha256::new();
                for seg in segs {
                    let (op, points): (u8, &[Pt]) = match seg {
                        Seg::M(p) => (b'M', &[p]),
                        Seg::L(p) => (b'L', &[p]),
                        Seg::Q(a, b) => (b'Q', &[a, b]),
                        Seg::C(a, b, c) => (b'C', &[a, b, c]),
                        Seg::Z => (b'Z', &[]),
                    };
                    digest.update([op]);
                    for Pt(x, y) in points {
                        digest.update((x + 0.).to_le_bytes());
                        digest.update((y + 0.).to_le_bytes());
                    }
                }
                assert_eq!(
                    format!("{:x}", digest.finalize()),
                    expected_path,
                    "FONT {fid} U+{cp:04X}"
                );
            }
            let expected: HashMap<_, _> = pairs.into_iter().map(|(a, b, k)| ((a, b), k)).collect();
            for a in 0..face.font.number_of_glyphs() {
                for b in 0..face.font.number_of_glyphs() {
                    assert_eq!(
                        face.kern(GlyphId(a), GlyphId(b)),
                        expected.get(&(a, b)).copied().unwrap_or(0.),
                        "FONT {fid} pair {a},{b}"
                    );
                }
            }
        }
    }

    #[cfg(feature = "bundled-outline-fonts")]
    #[test]
    fn studio_faces_match_python_metrics_and_aliases() {
        // OutlineFace.advance_units("AVATAR") from the pinned Python faces.
        let metrics = [
            (28, 714., 3600.),
            (29, 714., 3600.),
            (36, 714., 2856.),
            (37, 714., 3210.),
            (64, 700., 3668.),
            (65, 700., 3787.),
            (66, 700., 3592.),
            (76, 730., 3600.),
            (77, 730., 3600.),
            (80, 698., 3600.),
            (96, 700., 2334.),
            (97, 700., 2608.),
            (104, 1456., 7860.),
            (105, 1456., 8118.),
            (176, 1187., 7368.),
            (177, 1187., 7368.),
            (188, 560., 2400.),
            (189, 560., 2400.),
        ];
        assert_eq!(FACES.len(), metrics.len());
        assert_eq!(BLOBS.len(), 17);
        for (id, cap, units) in metrics {
            let face = resolve(id).unwrap();
            assert_eq!(advance_width(id, "AVATAR", cap), units, "FONT {id}");
            let (path, missing) = face.layout_run("A", 0., 0., 10., 0);
            assert!(missing.is_empty() && path.contains(&Seg::Z), "FONT {id}");
        }
        assert!(std::ptr::eq(resolve(188).unwrap(), resolve(189).unwrap()));
    }

    #[cfg(feature = "bundled-outline-fonts")]
    #[test]
    fn roboto_slab_metrics_include_both_gpos_formats_and_notdef() {
        // "At" is an explicit pair, "AV" a class pair in Roboto Slab Bold.
        for (text, units) in [("At", 2130.), ("AV", 2847.), ("A\u{7f}V", 4085.)] {
            assert_eq!(advance_width(105, text, 20.), units * (20. / 1456.));
        }
    }

    #[cfg(feature = "bundled-outline-fonts")]
    #[test]
    fn admission_depends_on_glyph_complexity() {
        let face = resolve(105).unwrap();
        let charge = |text| {
            let mut cost = 0usize;
            assert!(face.charge_work(text, |n| {
                cost = cost.saturating_add(n);
                true
            }));
            cost
        };
        assert!(charge("B") > charge("I"));
        assert_eq!(charge("BB"), charge("B").saturating_mul(2));
        assert!(!face.charge_work("B", |n| n <= 1));
    }

    #[cfg(not(feature = "bundled-outline-fonts"))]
    #[test]
    fn lite_omits_all_outline_data_and_uses_catalog_metrics() {
        assert!(BLOBS.is_empty() && FACES.is_empty());
        for (id, fallback) in [(105, 6), (25, 6), (usize::MAX, 0)] {
            assert!(resolve(id).is_none());
            assert_eq!(
                advance_width(id, "AV", 12.),
                hershey::advance_width(fallback, "AV", 12.)
            );
        }
    }
}
