#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Self-delimiting TPLREF fields (ADR 0013 §4). Values borrow the message bytes.

use crate::encode::W;
use crate::read::{ReadError, R};

#[derive(Debug, PartialEq)]
pub enum Value<'a> {
    Unsigned(u64),
    Signed(i64),
    Bytes(&'a [u8]),
    Typed {
        type_id: u64,
        version: u64,
        payload: &'a [u8],
    },
}

#[derive(Debug, PartialEq)]
pub struct Field<'a> {
    pub slot_id: u64,
    pub value: Value<'a>,
}

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn uint(r: &mut R) -> Result<u64, ReadError> {
    // The underlying reader already rejects out-of-range tenth octets.
    r.u()
}

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn blob<'a>(r: &mut R<'a>) -> Result<&'a [u8], ReadError> {
    let size =
        usize::try_from(uint(r)?).map_err(|_| ReadError("field length out of range".into()))?;
    r.raw(size)
}

#[deny(clippy::arithmetic_side_effects)]
pub fn decode<'a>(r: &mut R<'a>) -> Result<Vec<Field<'a>>, ReadError> {
    let count = r.size()?;
    let mut fields = Vec::new();
    for _ in 0..count {
        let key = uint(r)?;
        if !crate::fuel::charge(4) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
        let value = read_value(r, key)?.ok_or_else(|| ReadError("invalid typed field version".into()))?;
        fields.push(Field {
            slot_id: key >> 2,
            value,
        });
    }
    Ok(fields)
}

/// Separate a tagged string's outer length from errors inside its body.
pub(crate) fn text_value(r: &mut R) -> Result<Option<String>, ReadError> {
    let tag = r.u()?;
    let n = usize::try_from(tag >> 1).map_err(|_| ReadError("string length out of range".into()))?;
    let bytes = r.raw(n)?;
    match crate::decode::tagged_string(tag, bytes) {
        Ok(text) => Ok(Some(text)),
        Err(e) if crate::fuel::denied() => Err(e),
        Err(_) => Ok(None),
    }
}

/// None identifies an invalid version inside an independently bounded field.
pub(crate) fn read_value<'a>(r: &mut R<'a>, key: u64) -> Result<Option<Value<'a>>, ReadError> {
    let value = match key & 3 {
        0 => Value::Unsigned(uint(r)?),
        1 => Value::Signed(crate::read::unzz(uint(r)?)),
        2 => Value::Bytes(blob(r)?),
        _ => {
            let type_id = uint(r)?;
            let mut body = R::new(blob(r)?);
            let Ok(version) = uint(&mut body) else {
                if crate::fuel::denied() { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
                return Ok(None);
            };
            let remaining = body.end.checked_sub(body.p)
                .ok_or_else(|| ReadError("typed payload extent out of range".into()))?;
            let payload = body.raw(remaining)?;
            Value::Typed {
                type_id,
                version,
                payload,
            }
        }
    };
    Ok(Some(value))
}

pub fn encode(fields: &[Field]) -> Result<Vec<u8>, ReadError> {
    let mut w = W::new();
    w.u(fields.len() as u64);
    for field in fields {
        write_field(&mut w, field)?;
    }
    Ok(w.b)
}

/// Receive-side slot normalization uses W without an authoring scope.
pub(crate) fn write_received_field(w: &mut W, field: &Field) -> Result<(), ReadError> {
    let payload = match field.value {
        Value::Bytes(data) | Value::Typed { payload: data, .. } => data.len(),
        _ => 0,
    };
    let cost = payload.saturating_add(40); // at most four encoded scalar fields
    if !crate::fuel::charge(cost) {
        return Err(ReadError(crate::fuel::EXHAUSTED.into()));
    }
    write_field(w, field)
}

// Also used by receive-side normalization of slot lists.
#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn write_field(w: &mut W, field: &Field) -> Result<(), ReadError> {
    let wc = match field.value {
        Value::Unsigned(_) => 0,
        Value::Signed(_) => 1,
        Value::Bytes(_) => 2,
        Value::Typed { .. } => 3,
    };
    if field.slot_id > u64::MAX >> 2 {
        return Err(ReadError("field key out of range".into()));
    }
    w.u(field.slot_id << 2 | wc);
    match field.value {
        Value::Unsigned(n) => w.u(n),
        Value::Signed(n) => w.s(n),
        Value::Bytes(data) => {
            w.u(data.len() as u64);
            w.raw(data);
        }
        Value::Typed {
            type_id,
            version,
            payload,
        } => {
            w.u(type_id);
            let mut prefix = W::new();
            prefix.u(version);
            let size = prefix.b.len().checked_add(payload.len())
                .and_then(|n| u64::try_from(n).ok())
                .ok_or_else(|| ReadError("typed field length out of range".into()))?;
            w.u(size);
            w.raw(&prefix.b);
            w.raw(payload);
        }
    }
    Ok(())
}
