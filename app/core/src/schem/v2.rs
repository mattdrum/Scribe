//! Only flags and placement headers change in grammar 2. The schematic reader
//! finds their boundaries while parsing the common part tails and extensions.

use crate::encode::{pack_delta_nibbles, W};
use crate::read::{ReadError, R};
use crate::v02_tables::{SCHEM_HOT_DVK, SCHEM_WIRE_OF_LEGACY};

const COMPACT: u64 = 1 << 4;
const NOEXT: u64 = 1 << 5;
const ESC: u8 = 31;

// V2 bit masks in alpha flag-bit order: IEC, RKM, HOP, NOREF, NOVAL, EXT, NETS, WIRES.
const FLAGS: [u64; 8] = [128, 4, 8, 256, 512, 64, 2, 1];

// The generated legacy map is a permutation. Other wire IDs retain their
// number for the existing unknown-part fallback and payload-defined symbols.
fn legacy_id(wire: u64) -> u64 {
    static INVERSE: std::sync::LazyLock<[u16; SCHEM_WIRE_OF_LEGACY.len()]> =
        std::sync::LazyLock::new(|| {
            let mut inverse = [0; SCHEM_WIRE_OF_LEGACY.len()];
            for (legacy, &wire) in (0u16..).zip(&SCHEM_WIRE_OF_LEGACY) {
                *inverse
                    .get_mut(usize::from(wire))
                    .expect("legacy wire permutation") = legacy;
            }
            inverse
        });
    usize::try_from(wire)
        .ok()
        .and_then(|i| INVERSE.get(i))
        .copied()
        .map(u64::from)
        .unwrap_or(wire)
}

pub(super) enum Conversion<'a> {
    // Alpha wire admission historically requires extents to fit i64.
    ValidateAlpha,
    // The renderer and inspector receive an admitted logical body from either grammar.
    Logical,
    Pack(&'a mut W),
    Unpack(&'a mut W),
}

pub(super) struct Flags {
    pub alpha: u8,
    pub compact: bool,
    pub missing_extent_at: Option<usize>,
}

impl Conversion<'_> {
    pub fn output(&mut self) -> Option<&mut W> {
        match self {
            Self::ValidateAlpha | Self::Logical => None,
            Self::Pack(w) | Self::Unpack(w) => Some(w),
        }
    }

    pub fn copy(&mut self, bytes: &[u8], from: usize, to: usize) -> Result<(), ReadError> {
        if let Some(w) = self.output() {
            let span = bytes
                .get(from..to)
                .ok_or_else(|| ReadError("invalid schematic span".into()))?;
            w.raw(span);
        }
        Ok(())
    }

    pub fn header(&mut self, r: &mut R, ox: i64, oy: i64, step: u64) -> Result<Flags, ReadError> {
        if let Some(w) = self.output() {
            w.s(ox);
            w.s(oy);
            w.u(step);
        }
        let (alpha, compact, missing_extent_at) = match self {
            Self::Unpack(w) => {
                let flags = r.u()?;
                let mut alpha = 0;
                for (bit, mask) in FLAGS.iter().enumerate() {
                    if flags & mask != 0 {
                        alpha |= 1 << bit;
                    }
                }
                w.u8(alpha);
                (
                    alpha,
                    flags & COMPACT != 0,
                    (flags & NOEXT != 0).then_some(w.b.len()),
                )
            }
            Self::Pack(w) => {
                let alpha = r.u8()?;
                let mut flags = COMPACT;
                for (bit, mask) in FLAGS.iter().enumerate() {
                    if alpha & (1 << bit) != 0 {
                        flags |= mask;
                    }
                }
                w.u(flags);
                (alpha, false, None)
            }
            Self::ValidateAlpha | Self::Logical => (r.u8()?, false, None),
        };
        if missing_extent_at.is_none() {
            for _ in 0..2 {
                if matches!(self, Self::ValidateAlpha) {
                    r.i()?;
                } else {
                    let cells = r.u()?;
                    if let Some(w) = self.output() {
                        w.u(cells);
                    }
                }
            }
        }
        Ok(Flags {
            alpha,
            compact,
            missing_extent_at,
        })
    }

    pub fn part(&mut self, r: &mut R, compact: bool) -> Result<Placement, ReadError> {
        if compact {
            let orientation_at = r.p;
            let head = r.u8()?;
            if head & 31 != ESC {
                let hot = head & 31;
                let kind = SCHEM_HOT_DVK
                    .get(usize::from(hot))
                    .ok_or_else(|| ReadError("invalid hot type".into()))?;
                let (dx, dy) = if head & 128 != 0 {
                    let n = r.u8()?;
                    let signed = |v: u8| i64::from(i8::from_ne_bytes([v << 4]) >> 4);
                    (signed(n >> 4), signed(n & 15))
                } else {
                    (r.s()?, r.s()?)
                };
                let part = Placement {
                    ty: legacy_id(u64::from(hot)),
                    o: (head >> 5 & 1) | (head & 64) | (kind << 3),
                    dx,
                    dy,
                    orientation_at,
                };
                if let Self::Unpack(w) = self {
                    part.write_long(w, part.ty);
                }
                return Ok(part);
            }
            if head != ESC {
                return Err(ReadError("reserved SCHEM ESC head bits".into()));
            }
        }
        let ty = r.u()?;
        let orientation_at = r.p;
        let mut part = Placement {
            ty,
            orientation_at,
            o: r.u8()?,
            dx: r.s()?,
            dy: r.s()?,
        };
        match self {
            Self::ValidateAlpha | Self::Logical => (),
            Self::Pack(w) => part.write_v2(w),
            Self::Unpack(w) => {
                part.ty = legacy_id(ty);
                part.write_long(w, part.ty);
            }
        }
        Ok(part)
    }

    pub fn insert_extent(&mut self, at: usize, far_edge: [i128; 2]) -> Result<(), ReadError> {
        if let Self::Unpack(w) = self {
            let mut size = W::new();
            for edge in far_edge {
                let cells = edge
                    .checked_add(1)
                    .and_then(|n| u64::try_from(n).ok())
                    .ok_or_else(|| ReadError("SCHEM NOEXT extent out of range".into()))?;
                size.u(cells);
            }
            super::spend(w.b.len())?;
            w.b.splice(at..at, size.b);
        }
        Ok(())
    }
}

pub(super) struct Placement {
    pub ty: u64,
    pub orientation_at: usize,
    pub o: u8,
    pub dx: i64,
    pub dy: i64,
}

impl Placement {
    fn write_long(&self, w: &mut W, ty: u64) {
        w.u(ty);
        w.u8(self.o);
        w.s(self.dx);
        w.s(self.dy);
    }

    fn write_v2(&self, w: &mut W) {
        let wire = usize::try_from(self.ty)
            .ok()
            .and_then(|i| SCHEM_WIRE_OF_LEGACY.get(i))
            .copied();
        let hot = wire
            .and_then(|n| u8::try_from(n).ok())
            .filter(|&h| SCHEM_HOT_DVK.get(usize::from(h)) == Some(&(self.o >> 3 & 3)));
        if let Some(h) = hot.filter(|_| self.o & (2 | 4 | 32 | 128) == 0) {
            let head = h | ((self.o & 1) << 5) | (self.o & 64);
            if (-8..=7).contains(&self.dx) && (-8..=7).contains(&self.dy) {
                w.u8(head | 128);
                w.u8(pack_delta_nibbles(self.dx, self.dy));
            } else {
                w.u8(head);
                w.s(self.dx);
                w.s(self.dy);
            }
        } else {
            w.u8(ESC);
            self.write_long(w, wire.map(u64::from).unwrap_or(self.ty));
        }
    }
}
