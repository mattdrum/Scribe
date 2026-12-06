use super::*;
use std::{
    borrow::Cow,
    collections::{HashMap, VecDeque},
};

/// Edit one admitted frame. Copy unchanged operation spellings, including non-minimal
/// integers and dictionary strings. Re-evaluate relative operands after a predecessor moves.
pub fn edit_frame(raw: &[u8], json: &str) -> Result<Vec<u8>, String> {
    let _scope = crate::fuel::AuthorScope::enter();
    let _read = crate::fuel::Scope::enter();
    if raw.len().saturating_add(json.len()) > crate::MAX_INPUT_BYTES {
        return Err("edit exceeds input limit".into());
    }
    let draft: Value = serde_json::from_str(json).map_err(|e| e.to_string())?;
    admit_author_value(&draft)?;
    let mut r = R::new(raw);
    let tag = r.u8().map_err(|e| e.0)?;
    let len = r.size().map_err(|e| e.0)?;
    let body = r.raw(len).map_err(|e| e.0)?;
    let end = r.p;
    let stored = r.raw(2).map_err(|e| e.0)?;
    if r.more() || stored != crc16(raw.get(..end).ok_or("frame extent")?).to_be_bytes() {
        return Err("invalid source frame".into());
    }
    let ty = tag & 127;
    if draft.get("type").and_then(Value::as_str) != Some(&char::from(ty).to_string()) {
        return Err("frame type changed".into());
    }
    let payload = if tag & 128 != 0 {
        let mut cr = R::new(body);
        let dict = match cr.u().map_err(|e| e.0)? {
            1 => None,
            2 if cr.u().map_err(|e| e.0)? == 1 => Some(crate::decode::DICT_V1),
            _ => return Err("unsupported compression".into()),
        };
        Cow::Owned(crate::decode::zstd_decode(
            body.get(cr.p..).ok_or("compression header")?,
            dict,
            crate::decode::stream_inflate_budget(raw.len()),
        )?)
    } else {
        Cow::Borrowed(body)
    };
    if ty == b'F' {
        return edit_fill(&payload, &draft);
    }
    let Some(ops) = draft
        .get("ops")
        .and_then(Value::as_array)
        .filter(|_| b"HDTSruA".contains(&ty))
    else {
        return frame(ty, &chunk_payload(&draft)?);
    };
    let mut source = R::new(&payload);
    let mut prefix = W::metered();
    let mut unchanged_prefix = true;
    for field in match ty {
        b'H' => &["w", "h", "bg"][..],
        b'T' => &["tid", "w", "h", "bg"][..],
        b'D' => &["pass"][..],
        _ => &[][..],
    } {
        let value = u_of(draft.get(*field).ok_or("missing frame header")?)?;
        if ty == b'D' {
            unchanged_prefix &= u64::from(source.u8().map_err(|e| e.0)?) == value;
            prefix.u8(byte_of(draft.get(*field).ok_or("missing frame header")?)?);
        } else {
            unchanged_prefix &= source.u().map_err(|e| e.0)? == value;
            prefix.u(value);
        }
    }
    let mut w = W::metered();
    w.raw(if unchanged_prefix {
        payload.get(..source.p).ok_or("frame prefix")?
    } else {
        &prefix.b
    });
    write_operations(
        &mut w,
        payload.get(source.p..).ok_or("operation extent")?,
        ops,
        &mut EditorReader::new(),
        0,
        draft.get("_editorSources"),
    )?;
    frame(ty, &w.b)
}

fn edit_fill(payload: &[u8], draft: &Value) -> Result<Vec<u8>, String> {
    let mut source = R::new(payload);
    let mut w = W::metered();
    copy_uint(&mut w, &mut source, u_of(&draft["tid"])?)?;
    let _original_crc = source.raw(2).map_err(|e| e.0)?;
    w.raw(
        &u16::try_from(u_of(&draft["tcrc"])?)
            .map_err(|_| "template CRC out of range")?
            .to_be_bytes(),
    );
    let values = draft["values"].as_array().ok_or("F values")?;
    let received = copy_uint(&mut w, &mut source, values.len() as u64)?;
    let mut vals = values.iter();
    for _ in 0..received {
        let start = source.p;
        let original = crate::decode::tstr(&mut source).map_err(|e| e.0)?;
        if let Some(next) = vals.next() {
            if next.as_str() == Some(&original) {
                w.raw(payload.get(start..source.p).ok_or("field extent")?);
            } else {
                w.tstr(next.as_str().ok_or("field text")?);
            }
        }
    }
    for next in vals {
        w.tstr(next.as_str().ok_or("field text")?);
    }
    w.raw(payload.get(source.p..).ok_or("form trailer")?);
    frame(b'F', &w.b)
}

fn copy_uint(w: &mut W, r: &mut R, next: u64) -> Result<u64, String> {
    let start = r.p;
    let value = r.u().map_err(|e| e.0)?;
    if next == value {
        w.raw(r.b.get(start..r.p).ok_or("integer extent")?);
    } else {
        w.u(next);
    }
    Ok(value)
}

struct Spelling<'a> {
    raw: &'a [u8],
    before: Pen,
    after: Pen,
    opaque_before: &'a [u8],
    op: Value,
}

// JavaScript exposes decoded integers above 2^53 through IEEE doubles.
// If that is the only difference, the received spelling is the exact value.
fn same_model_value(received: &Value, proposed: &Value) -> bool {
    if received == proposed {
        return true;
    }
    match (received, proposed) {
        (Value::Number(a), Value::Number(b)) => {
            a.as_f64() == b.as_f64()
                && a.as_f64()
                    .is_some_and(|v| v.abs() >= 9_007_199_254_740_992.0)
        }
        (Value::Array(a), Value::Array(b)) => {
            a.len() == b.len() && a.iter().zip(b).all(|(l, r)| same_model_value(l, r))
        }
        _ => false,
    }
}

fn write_operations(
    w: &mut W,
    raw: &[u8],
    ops: &[Value],
    reader: &mut EditorReader,
    depth: u32,
    origins: Option<&Value>,
) -> Result<(), String> {
    if depth > crate::decode::MAX_NEST_DEPTH {
        return Err("nested edit limit".into());
    }
    let mut r = R::new(raw);
    let mut pen = Pen::default();
    let mut source = Vec::new();
    let mut pending = 0;
    while r.more() {
        let start = r.p;
        let before = pen;
        let op = reader.next(&mut r, &mut pen)?;
        check_encoder_work(r.p.saturating_sub(start))?;
        if let Some(op) = op {
            source.push(Spelling {
                raw: raw.get(start..r.p).ok_or("operation extent")?,
                opaque_before: raw.get(pending..start).ok_or("opaque extent")?,
                before,
                after: pen,
                op,
            });
            pending = r.p;
        }
    }
    let mut used = vec![false; source.len()];
    let mut matches = vec![None; ops.len()];
    if let Some(order) = origins.and_then(Value::as_array) {
        if order.len() != ops.len() {
            return Err("operation mapping length".into());
        }
        for ((op, slot), reference) in ops.iter().zip(matches.iter_mut()).zip(order) {
            if reference.is_null() {
                continue;
            }
            let pos = reference
                .as_u64()
                .or_else(|| reference.get(0)?.as_u64())
                .and_then(|v| usize::try_from(v).ok())
                .ok_or("operation source index")?;
            let entry = source.get(pos).ok_or("operation source extent")?;
            let taken = used.get_mut(pos).ok_or("operation source extent")?;
            if !*taken && entry.op.get(0) == op.get(0) {
                *taken = true;
                *slot = Some(pos);
            }
        }
    }
    let mut exact = HashMap::<&Value, VecDeque<usize>>::new();
    for (i, entry) in source.iter().enumerate() {
        if used.get(i) == Some(&false) {
            exact.entry(&entry.op).or_default().push_back(i);
        }
    }
    for (op, slot) in ops.iter().zip(matches.iter_mut()) {
        if slot.is_some() {
            continue;
        }
        *slot = exact.get_mut(op).and_then(VecDeque::pop_front);
        if let Some(i) = *slot {
            *used.get_mut(i).ok_or("operation index")? = true;
        }
    }
    // Anchor opaque bytes from deleted objects to the next surviving source
    // object, retaining their order. New operations have no received spelling.
    let mut types = HashMap::<&Value, VecDeque<usize>>::new();
    for (i, entry) in source.iter().enumerate() {
        if used.get(i) == Some(&false) {
            types
                .entry(entry.op.get(0).ok_or("missing opcode")?)
                .or_default()
                .push_back(i);
        }
    }
    for (i, op) in matches.iter_mut().zip(ops) {
        if i.is_none() {
            *i = types.get_mut(&op[0]).and_then(VecDeque::pop_front);
        }
        if let Some(pos) = *i {
            *used.get_mut(pos).ok_or("operation index")? = true;
        }
    }
    let mut anchors = HashMap::new();
    let mut orphaned = Vec::new();
    for (i, entry) in source.iter().enumerate() {
        if !entry.opaque_before.is_empty() {
            orphaned.push(entry.opaque_before);
        }
        if used.get(i) == Some(&true) && !orphaned.is_empty() {
            anchors.insert(i, std::mem::take(&mut orphaned));
        }
    }
    pen = Pen::default();
    for (next, (op, index)) in ops.iter().zip(matches).enumerate() {
        let Some(i) = index else {
            enc_op(w, &mut pen, op)?;
            continue;
        };
        if let Some(prefix) = anchors.remove(&i) {
            for parts in prefix {
                w.raw(parts);
            }
        }
        let entry = source.get(i).ok_or("operation index")?;
        if same_model_value(&entry.op, op) {
            if pen == entry.before {
                w.raw(entry.raw);
                pen = entry.after;
                continue;
            }
            let mut probe = R::new(entry.raw);
            let mut trial = pen;
            if reader.next(&mut probe, &mut trial)?.as_ref() == Some(&entry.op) && !probe.more() {
                w.raw(entry.raw);
                pen = trial;
                continue;
            }
        }
        match op[0].as_str() {
            Some("SYMDEF" | "REPEAT") => edit_scope(
                w,
                entry.raw,
                op,
                reader,
                depth.saturating_add(1),
                origins.and_then(|v| v.get(next)).and_then(|v| v.get(1)),
            )?,
            Some(name) if code_of(name).is_some_and(|(_, fields)| fields == ["!"]) => {
                edit_delimited(w, entry.raw, op, name)?
            }
            _ => enc_op(w, &mut pen, op)?,
        }
    }
    for part in orphaned {
        w.raw(part);
    }
    w.raw(raw.get(pending..).ok_or("opaque trailer")?);
    Ok(())
}

fn edit_scope(
    w: &mut W,
    original: &[u8],
    op: &Value,
    reader: &mut EditorReader,
    depth: u32,
    origins: Option<&Value>,
) -> Result<(), String> {
    let mut r = R::new(original);
    w.u8(r.u8().map_err(|e| e.0)?);
    copy_uint(w, &mut r, u_of(&op[1])?)?;
    let body = if op[0] == "REPEAT" {
        for i in 2..5 {
            copy_uint(w, &mut r, zz(i_of(&op[i])?))?;
        }
        &op[5]
    } else {
        &op[2]
    };
    let len_at = r.p;
    let len = r.size().map_err(|e| e.0)?;
    let prefix = r.b.get(len_at..r.p).ok_or("nested extent")?;
    let src = r.raw(len).map_err(|e| e.0)?;
    let mut changed = W::metered();
    write_operations(
        &mut changed,
        src,
        body.as_array().ok_or("nested operations")?,
        reader,
        depth,
        origins,
    )?;
    if len == changed.b.len() {
        w.raw(prefix);
    } else {
        w.u(changed.b.len() as u64);
    }
    w.raw(&changed.b);
    Ok(())
}

fn edit_delimited(w: &mut W, original: &[u8], op: &Value, name: &str) -> Result<(), String> {
    let mut r = R::new(original);
    w.u8(r.u8().map_err(|e| e.0)?);
    let len = r.size().map_err(|e| e.0)?;
    let mut body = R::new(r.raw(len).map_err(|e| e.0)?);
    let mut table = crate::decode::MAX_TABLE_WORK;
    crate::decode::dec_codec(name, &mut body, &mut table).map_err(|e| e.0)?;
    let mut changed = W::metered();
    enc_codec(
        &mut changed,
        name,
        op.as_array()
            .and_then(|a| a.get(1..))
            .ok_or("missing operands")?,
    )?;
    changed.raw(body.b.get(body.p..).ok_or("operation trailer")?);
    w.u(changed.b.len() as u64);
    w.raw(&changed.b);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn edits_copy_unmodified_siblings_inside_and_outside_a_definition() {
        // Non-minimal spellings for the symbol ID and both unchanged widths.
        let old = [
            0x78, 0x81, 0x00, 5, 0x12, 0x81, 0x00, 0x12, 2, 0x12, 0x83, 0x00,
        ];
        let expected = [
            0x78, 0x81, 0x00, 5, 0x12, 0x81, 0x00, 0x12, 4, 0x12, 0x83, 0x00,
        ];
        let proposed =
            json!({"type":"S","ops":[["SYMDEF",1,[["WIDTH",1],["WIDTH",4]]],["WIDTH",3]]});
        assert_eq!(
            edit_frame(&frame(b'S', &old).unwrap(), &proposed.to_string()).unwrap(),
            frame(b'S', &expected).unwrap()
        );
    }

    #[test]
    fn deleting_the_first_of_two_equal_ops_preserves_the_second_spelling() {
        let original = [0x12, 1, 0x12, 0x81, 0];
        let draft = json!({"type":"S","ops":[["WIDTH",1]],"_editorSources":[1]});
        assert_eq!(
            edit_frame(&frame(b'S', &original).unwrap(), &draft.to_string()).unwrap(),
            frame(b'S', &[0x12, 0x81, 0]).unwrap()
        );
    }

    #[test]
    fn editing_a_fill_copies_the_other_string_spellings_and_trailer() {
        let old = [0x87, 0, 0, 7, 0x82, 0, 0x82, 0, b'A', 2, b'B', 0xfe];
        let expected = [0x87, 0, 0, 7, 0x82, 0, 0x82, 0, b'A', 2, b'C', 0xfe];
        let proposed = json!({"type":"F","tid":7,"tcrc":7,"values":["A","C"]});
        assert_eq!(
            edit_frame(&frame(b'F', &old).unwrap(), &proposed.to_string()).unwrap(),
            frame(b'F', &expected).unwrap()
        );
    }
}
