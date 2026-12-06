#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! TPLREF list selection and the frozen one-byte tags from ADR 0013 §4.5.
use crate::compact_slots;
use crate::encode::W;
use crate::keyed_slots::{self as wire, Field, Value};
use crate::read::{unzz, ReadError, R};

const BASE: u8 = 0x40;
const LAST: u8 = BASE + 48;
const BAND_OTHER: u64 = 23;

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn selector(byte: u8) -> bool {
    (BASE + 1..=LAST).contains(&byte)
}

fn keyed_count(block: Vec<u8>) -> Vec<u8> {
    let Some((&first, rest)) = block.split_first() else { return block };
    if !selector(first) { return block; }
    let mut escaped = Vec::with_capacity(block.len().saturating_add(1));
    escaped.extend_from_slice(&[first | 0x80, 0]);
    escaped.extend_from_slice(rest);
    escaped
}

#[deny(clippy::arithmetic_side_effects)]
fn class(id: u64) -> Option<u8> {
    if id == 1 {
        Some(2)
    } else {
        compact_slots::class(id)
    }
}

#[deny(clippy::arithmetic_side_effects)]
fn enum_other(id: u64) -> Option<(u64, u64)> {
    match id {
        7 => Some((5, BAND_OTHER)),
        8 => Some((6, 0)),
        _ => None,
    }
}

#[deny(clippy::arithmetic_side_effects)]
fn text(d: &[u8]) -> Result<&str, ReadError> {
    std::str::from_utf8(d).map_err(|_| ReadError("invalid UTF-8 in short slot".into()))
}

#[deny(clippy::arithmetic_side_effects)]
fn row_text(r: &mut R, w: &mut W, to_short: bool) -> Result<(), ReadError> {
    if to_short {
        w.tstr(text(wire::blob(r)?)?);
    } else {
        let s = crate::decode::tstr(r)?;
        if !crate::fuel::charge(s.len().saturating_add(10)) {
            return Err(ReadError(crate::fuel::EXHAUSTED.into()));
        }
        w.u(s.len() as u64);
        w.raw(s.as_bytes());
    }
    Ok(())
}

#[deny(clippy::arithmetic_side_effects)]
fn qso_rows(r: &mut R, w: &mut W, to_short: bool) -> Result<(), ReadError> {
    let count = wire::uint(r)?;
    w.u(count);
    for _ in 0..count {
        if !to_short && !crate::fuel::charge(60) {
            return Err(ReadError(crate::fuel::EXHAUSTED.into()));
        }
        row_text(r, w, to_short)?;
        w.u(wire::uint(r)?); // UTC
        for other in [BAND_OTHER, 0] {
            let index = wire::uint(r)?;
            w.u(index);
            if index == other {
                row_text(r, w, to_short)?;
            }
        }
        w.u(wire::uint(r)?); // reports sent and received
        w.u(wire::uint(r)?);
    }
    Ok(())
}

pub(crate) fn short_tags(fields: &[Field]) -> Result<Option<Vec<u8>>, ReadError> {
    if !(1..=48).contains(&fields.len()) {
        return Ok(None);
    }
    let mut w = W::new();
    let count = u8::try_from(fields.len()).ok().and_then(|n| BASE.checked_add(n))
        .ok_or_else(|| ReadError("short slot count out of range".into()))?;
    w.u8(count);
    for f in fields {
        let Some(wc) = class(f.slot_id) else {
            return Ok(None);
        };
        w.u8(u8::try_from(f.slot_id).map_err(|_| ReadError("short slot ID out of range".into()))?);
        let other = enum_other(f.slot_id);
        match (wc, &f.value) {
            (0, Value::Unsigned(n)) if other.map(|(_, v)| v) != Some(*n) => w.u(*n),
            (1, Value::Signed(n)) => w.s(*n),
            (2, Value::Bytes(d)) if f.slot_id == 34 => {
                let mut r = R::new(d);
                qso_rows(&mut r, &mut w, true)?;
                if r.more() {
                    return Err(ReadError("trailing keyed QSO data".into()));
                }
            }
            (2, Value::Bytes(d)) => w.tstr(text(d)?),
            (
                _,
                Value::Typed {
                    type_id,
                    version: 0,
                    payload,
                },
            ) => {
                let Some((_, index)) = other.filter(|(t, _)| t == type_id) else {
                    return Ok(None);
                };
                w.u(index);
                w.tstr(text(payload)?);
            }
            _ => return Ok(None),
        }
    }
    Ok(Some(w.b))
}

pub(crate) fn smallest(ordinary: &[u8]) -> Result<Vec<u8>, ReadError> {
    let mut r = R::new(ordinary);
    let fields = wire::decode(&mut r)?;
    if r.more() {
        return Err(ReadError("trailing keyed data".into()));
    }
    let mut best = keyed_count(ordinary.to_vec());
    let grouped = keyed_count(compact_slots::group_candidate(&fields)?);
    if grouped.len() < best.len() {
        best = grouped;
    }
    if let Some(short) = short_tags(&fields)? {
        if short.len() < best.len() {
            best = short;
        }
    }
    Ok(best)
}

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn decode_list(r: &mut R) -> Result<Vec<u8>, ReadError> {
    let start = r.p;
    let lead = r.u8()?;
    if !selector(lead) {
        r.p = start;
        return compact_slots::unpack(r);
    }
    let count = lead.checked_sub(BASE)
        .ok_or_else(|| ReadError("short slot count out of range".into()))?;
    let mut w = W::new();
    w.u(u64::from(count));
    for _ in 0..count {
        let id = u64::from(r.u8()?);
        visit_short_field(r, id, |value| {
            let value = value.ok_or_else(|| ReadError("invalid short string".into()))?;
            wire::write_received_field(&mut w, &Field {slot_id:id, value})
        })?;
    }
    if r.more() {
        return Err(ReadError("trailing short-tag data".into()));
    }
    Ok(w.b)
}

pub(crate) fn visit_short_field(r: &mut R, id: u64, visit: impl FnOnce(Option<Value>) -> Result<(), ReadError>) -> Result<(), ReadError> {
    let mut body = W::new();
    let s;
    let value = match class(id) {
        Some(0) => {
            let n = wire::uint(r)?;
            if let Some((type_id, _)) = enum_other(id).filter(|(_, other)| *other == n) {
                let Some(text) = wire::text_value(r)? else { return visit(None) };
                s = text;
                Value::Typed {
                    type_id,
                    version: 0,
                    payload: s.as_bytes(),
                }
            } else {
                Value::Unsigned(n)
            }
        }
        Some(1) => Value::Signed(unzz(wire::uint(r)?)),
        Some(2) if id == 34 => {
            qso_rows(r, &mut body, false)?;
            Value::Bytes(&body.b)
        }
        Some(2) => {
            let Some(text) = wire::text_value(r)? else { return visit(None) };
                s = text;
            Value::Bytes(s.as_bytes())
        }
        _ => return Err(ReadError("undefined short slot tag".into())),
    };
    visit(Some(value))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keyed_count_borders_short_selectors() {
        let _request = crate::fuel::Scope::enter();
        for (n, prefix) in [
            (0, &[0][..]),
            (64, &[0x40]),
            (65, &[0xc1, 0]),
            (112, &[0xf0, 0]),
            (113, &[0x71]),
            (128, &[0x80, 1]),
        ] {
            let fields: Vec<_> = (0..n)
                .map(|i| Field {
                    slot_id: 201,
                    value: Value::Unsigned(i),
                })
                .collect();
            let ordinary = wire::encode(&fields).unwrap();
            let result = smallest(&ordinary).unwrap();
            assert!(result.starts_with(prefix));
            assert_eq!(decode_list(&mut R::new(&result)).unwrap(), ordinary);
        }
    }

    #[test]
    fn highest_alpha_slot_in_short_and_compact_lists() {
        let _request = crate::fuel::Scope::enter();
        let expected = wire::encode(&[Field {
            slot_id: 48,
            value: Value::Unsigned(127),
        }])
        .unwrap();
        let short = [0x41, 48, 127]; // one short slot
        assert_eq!(decode_list(&mut R::new(&short)).unwrap(), expected);

        let mut group = W::new();
        group.u(1u64 << 47); // presence bit for slot 48
        group.u(127);
        let compact = wire::encode(&[Field {
            slot_id: 0,
            value: Value::Bytes(&group.b),
        }])
        .unwrap();
        assert_eq!(decode_list(&mut R::new(&compact)).unwrap(), expected);
    }

    #[test]
    fn invalid_short_lists() {
        let _request = crate::fuel::Scope::enter();
        for bytes in [
            &[0x41, 0][..],
            &[0x41, 49],
            &[0x41, 48],
            &[0x41, 48, 0, 0],
            &[0x41, 23, 6, 97],
        ] {
            assert!(decode_list(&mut R::new(bytes)).is_err());
        }
    }
}
