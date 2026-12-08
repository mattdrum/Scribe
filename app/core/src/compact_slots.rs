#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Compact groups use only the frozen alpha slot layout. Everything else stays keyed.
use crate::encode::W;
use crate::keyed_slots::{self as wire, Field, Value};
use crate::read::{ReadError, R};

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn tagged_bytes<'a>(r: &mut R<'a>) -> Result<std::borrow::Cow<'a, [u8]>, ReadError> {
    let tag = r.u()?;
    let len = usize::try_from(tag >> 1).map_err(|_| ReadError("slot text length".into()))?;
    let bytes = r.raw(len)?;
    if tag & 1 == 0 {
        Ok(std::borrow::Cow::Borrowed(bytes))
    } else {
        Ok(std::borrow::Cow::Owned(crate::stx::decode(bytes)?.into_bytes()))
    }
}

pub(crate) fn class(id: u64) -> Option<u8> {
    match id {
        2 | 3 | 12 | 14..=18 | 21..=30 | 32..=34 | 36 | 41 | 45..=47 => Some(2),
        20 => Some(1),
        4..=11 | 13 | 19 | 31 | 35 | 37..=40 | 42..=44 | 48 => Some(0),
        _ => None,
    }
}

fn eligible(f: &Field) -> bool {
    matches!(
        (class(f.slot_id), &f.value),
        (Some(0), Value::Unsigned(_)) | (Some(1), Value::Signed(_)) | (Some(2), Value::Bytes(_))
    )
}

fn group(out: &mut W, run: &[Field]) -> Result<u64, ReadError> {
    if run.is_empty() {
        return Ok(0);
    }
    let mut body = W::new();
    let mask = run.iter().try_fold(0u64, |mask, f| {
        let bit = f.slot_id.checked_sub(1).and_then(|n| u32::try_from(n).ok())
            .and_then(|n| 1u64.checked_shl(n))
            .ok_or_else(|| ReadError("slot out of compact mask range".into()))?;
        Ok::<_, ReadError>(mask | bit)
    })?;
    body.u(mask);
    let mut ordinary = W::new();
    for f in run {
        wire::write_field(&mut ordinary, f)?;
        match f.value {
            Value::Unsigned(n) => body.u(n),
            Value::Signed(n) => body.s(n),
            Value::Bytes(d) if f.slot_id == 34 => {
                body.u(d.len() as u64);
                body.raw(d);
            }
            Value::Bytes(d) => {
                body.tstr(std::str::from_utf8(d).map_err(|_| ReadError("compact UTF-8".into()))?)
            }
            _ => return Err(ReadError("unsupported compact field".into())),
        }
    }
    let mut packed = W::new();
    wire::write_field(
        &mut packed,
        &Field {
            slot_id: 0,
            value: Value::Bytes(&body.b),
        },
    )?;
    if packed.b.len() < ordinary.b.len() {
        out.raw(&packed.b);
        Ok(1)
    } else {
        out.raw(&ordinary.b);
        Ok(run.len() as u64)
    }
}

pub(crate) fn group_candidate(fields: &[Field]) -> Result<Vec<u8>, ReadError> {
    let mut body = W::new();
    let (mut start, mut count) = (0usize, 0u64);
    for (i, f) in fields.iter().enumerate() {
        if f.slot_id == 0 {
            return Err(ReadError("reserved compact key".into()));
        }
        let previous = i.checked_sub(1).and_then(|n| fields.get(n));
        if !eligible(f) || (i > start && previous.is_some_and(|p| p.slot_id >= f.slot_id)) {
            let before = fields.get(start..i).ok_or_else(|| ReadError("invalid compact group".into()))?;
            count = count.checked_add(group(&mut body, before)?)
                .and_then(|n| n.checked_add(1))
                .ok_or_else(|| ReadError("too many compact groups".into()))?;
            wire::write_field(&mut body, f)?;
            start = i.saturating_add(1);
        }
    }
    let after = fields.get(start..).ok_or_else(|| ReadError("invalid compact group".into()))?;
    count = count.checked_add(group(&mut body, after)?)
        .ok_or_else(|| ReadError("too many compact groups".into()))?;
    let mut result = W::new();
    result.u(count);
    result.raw(&body.b);
    Ok(result.b)
}

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn unpack(r: &mut R) -> Result<Vec<u8>, ReadError> {
    let mut body = W::new();
    let mut count = 0u64;
    for f in wire::decode(r)? {
        if let (0, Value::Bytes(d)) = (f.slot_id, &f.value) {
            let mut inner = R::new(d);
            let mask = inner.u()?;
            if mask == 0 || mask & 1 != 0 || mask >> 48 != 0 {
                return Err(ReadError("invalid compact presence map".into()));
            }
            // Alpha IDs 2 through 48 correspond to presence bits 1 through 47.
            for (id, bit) in (2..=48).zip(1..=47) {
                if mask & (1u64 << bit) == 0 {
                    continue;
                }
                let text;
                let v = match class(id) {
                    Some(0) => Value::Unsigned(inner.u()?),
                    Some(1) => Value::Signed(inner.s()?),
                    Some(2) if id == 34 => {
                        let n = usize::try_from(inner.u()?)
                            .map_err(|_| ReadError("QSO length".into()))?;
                        Value::Bytes(inner.raw(n)?)
                    }
                    Some(2) => {
                        text = tagged_bytes(&mut inner)?;
                        Value::Bytes(&text)
                    }
                    _ => return Err(ReadError("undefined compact field".into())),
                };
                wire::write_received_field(
                    &mut body,
                    &Field {
                        slot_id: id,
                        value: v,
                    },
                )?;
                count = count.checked_add(1)
                    .ok_or_else(|| ReadError("compact field count out of range".into()))?;
            }
            if inner.more() {
                return Err(ReadError("trailing compact data".into()));
            }
        } else {
            wire::write_received_field(&mut body, &f)?;
            count = count.checked_add(1)
                .ok_or_else(|| ReadError("compact field count out of range".into()))?;
        }
    }
    if !crate::fuel::charge(body.b.len().saturating_add(10)) {
        return Err(ReadError(crate::fuel::EXHAUSTED.into()));
    }
    let mut out = W::new();
    out.u(count);
    out.b.append(&mut body.b);
    Ok(out.b)
}
