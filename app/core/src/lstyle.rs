//! Grammar-2 line styles. Keep the field order and fallback in sync with scribe/lstyle.py.
pub mod geom;
pub mod kinds_a;
pub mod kinds_b;
pub mod markers;
pub mod recipe;
use crate::encode::{byte_of, i_of, parse_hex, u_of, W};
use crate::read::{hex_encode, ReadError, R};
use serde_json::{json, Map, Value};

type Fields = Map<String, Value>;
pub(crate) const ROW: u8 = 0xde;
pub(crate) const SELECT: u8 = 0xdf;
pub(crate) const MAX_ROWS: u64 = 63;
pub(crate) const ROW_LIMIT: &str = "Line style row limit exceeded. Extra rows are ignored.";
const FIELDS: [&str; 16] = [
    "kind", "dash", "tones", "markers", "pattern", "motion", "params", "pathgrad", "valmap",
    "glow", "profile", "capjoin", "pattern2", "ac", "geometry", "closed",
];
const PARAMS: [&str; 16] = [
    "PS", "PP", "GAP", "PH", "DU", "DA", "DP", "MC", "SD", "CY", "ST", "BT", "WD", "RT", "CM", "DS",
];
const MARKER_PARTS: [&str; 5] = [
    "start_size",
    "end_size",
    "start_offset",
    "end_offset",
    "inset",
];

pub(crate) fn row_number(kind: u64) -> Option<u64> {
    kind.checked_sub(16320)?
        .checked_add(1)
        .filter(|&row| row <= MAX_ROWS)
}

pub(crate) fn base_dash(kind: u64) -> &'static [u8] {
    match kind {
        1 => &[14, 6],
        2 => &[7, 5],
        3 => &[1, 6],
        4 => &[14, 5, 1, 5],
        5 => &[14, 5, 1, 5, 1, 5],
        10 => &[22, 4, 5, 4, 5, 4],
        11 => &[4, 3],
        12 => &[6, 6],
        36 => &[13, 6],
        38 => &[14, 5, 2, 5, 2, 5],
        49 => &[22, 4, 5, 4],
        61 => &[18, 3, 3, 3, 3, 3],
        65 => &[20, 3, 2, 3],
        77 => &[6, 5],
        78 => &[16, 7],
        90 => &[16, 10],
        91 => &[18, 4, 4, 4],
        92 => &[16, 8],
        95 | 98 => &[8, 4],
        96 => &[10, 6],
        99 => &[12, 5],
        _ => &[],
    }
}

#[derive(Debug)]
pub(crate) enum RowError {
    Limit(String),
    Invalid(ReadError),
}
impl From<ReadError> for RowError {
    fn from(error: ReadError) -> Self {
        Self::Invalid(error)
    }
}
type RowResult<T> = Result<T, RowError>;

fn count_limit(name: &str) -> u64 {
    if name == "tones" {
        8
    } else {
        16
    }
}

fn check_count(name: &str, count: u64) -> RowResult<()> {
    let limit = count_limit(name);
    if count > limit {
        Err(RowError::Limit(format!(
            "Line style {name} exceeds {limit} entries. Row ignored."
        )))
    } else {
        Ok(())
    }
}

fn check_marker_size(size: u64) -> RowResult<()> {
    if size > 64 {
        Err(RowError::Limit(
            "Line style marker size exceeds 64 half units. Row ignored.".into(),
        ))
    } else {
        Ok(())
    }
}

pub(crate) fn within_limits(row: u64, fields: &Value) -> bool {
    (1..=MAX_ROWS).contains(&row)
        && ["dash", "tones", "pathgrad", "profile", "valmap"]
            .into_iter()
            .all(|name| {
                let mut value = fields.get(name);
                if name == "valmap" {
                    value = value.and_then(Value::as_array).and_then(|a| a.last());
                }
                value
                    .and_then(Value::as_array)
                    .is_none_or(|a| a.len() as u64 <= count_limit(name))
            })
        && ["start_size", "end_size"].into_iter().all(|name| {
            fields
                .get("markers")
                .and_then(|markers| markers.get(name))
                .and_then(Value::as_u64)
                .is_none_or(|size| check_marker_size(size).is_ok())
        })
}

fn read_array(r: &mut R, name: &str) -> RowResult<Value> {
    let count = r.u()?;
    check_count(name, count)?;
    let mut values = Vec::new();
    for _ in 0..count {
        values.push(if matches!(name, "dash" | "tones") {
            json!(r.u()?)
        } else {
            json!([r.u8()?, r.u()?])
        });
    }
    Ok(Value::Array(values))
}

fn read_markers(r: &mut R) -> RowResult<Value> {
    let start = r.u()?;
    let end = r.u()?;
    let flags = r.u8()?;
    if flags & 128 != 0 {
        return Err(ReadError("reserved marker flags".into()).into());
    }
    let mut markers = Fields::from_iter([
        ("start_type".into(), json!(start)),
        ("end_type".into(), json!(end)),
        ("mflags".into(), json!(flags)),
    ]);
    for (bit, name) in MARKER_PARTS.into_iter().enumerate() {
        if flags & (1 << bit) != 0 {
            let value = if name.ends_with("_offset") {
                json!(r.s()?)
            } else {
                let n = r.u()?;
                if name.ends_with("_size") {
                    check_marker_size(n)?;
                }
                json!(n)
            };
            markers.insert(name.into(), value);
        }
    }
    Ok(Value::Object(markers))
}

fn read_params(r: &mut R) -> RowResult<(Value, u64)> {
    let mask = r.u()?;
    let mut params = Fields::new();
    for (bit, name) in PARAMS.into_iter().enumerate() {
        if mask & (1 << bit) == 0 {
            continue;
        }
        let value = match name {
            "CM" => Value::Bool(true),
            "DU" | "DP" => json!(r.u8()?),
            "BT" => {
                let bits = r.u()?;
                let len =
                    usize::try_from(bits.div_ceil(8)).map_err(|_| ReadError("short BT".into()))?;
                let bytes = r.raw(len)?;
                if !crate::fuel::charge(len.saturating_mul(2)) {
                    return Err(ReadError(crate::fuel::EXHAUSTED.into()).into());
                }
                json!([bits, hex_encode(bytes)])
            }
            _ => json!(r.u()?),
        };
        params.insert(name.into(), value);
    }
    Ok((params.into(), mask & !0xffff))
}

fn pattern_tail(name: &str, head: u8, flags: u8) -> usize {
    match name {
        "pattern" => usize::from(head == 31).saturating_add(usize::from(flags & 24 == 24)),
        "pattern2" => usize::from(head == 31),
        _ => usize::from(head & 4 != 0),
    }
}

fn read_fields(r: &mut R, mask: u64, start: usize) -> RowResult<Fields> {
    let mut fields = Fields::new();
    for (bit, name) in FIELDS.into_iter().enumerate().skip(start) {
        if mask & (1 << bit) == 0 {
            continue;
        }
        let value = match name {
            "kind" | "ac" => json!(r.u()?),
            "motion" => json!(r.s()?),
            "capjoin" => json!(r.u8()?),
            "dash" | "tones" | "pathgrad" | "profile" => read_array(r, name)?,
            "markers" => read_markers(r)?,
            "params" => {
                let (value, unknown) = read_params(r)?;
                if unknown != 0 {
                    fields.insert(name.into(), value);
                    fields.insert("unknown_pmask".into(), json!(unknown));
                    return Ok(fields);
                }
                value
            }
            "valmap" => {
                let source = r.u()?;
                let mut args = vec![json!(source)];
                if source == 2 {
                    args.push(json!(r.u()?));
                }
                args.push(read_array(r, name)?);
                Value::Array(args)
            }
            "glow" | "geometry" => {
                let mut args = vec![json!(r.u()?)];
                if r.more() {
                    let next = bit.saturating_add(1);
                    if mask >> next != 0 {
                        let (optional, suffix) = optional_tail(r, mask, next)?;
                        args.extend(optional.map(Value::from));
                        fields.insert(name.into(), Value::Array(args));
                        fields.extend(suffix);
                        return Ok(fields);
                    }
                    args.push(json!(r.u()?));
                }
                Value::Array(args)
            }
            _ => {
                let head = r.u8()?;
                let mut args = vec![json!(head)];
                let flags = if name == "pattern" {
                    let flags = r.u8()?;
                    args.push(json!(flags));
                    flags
                } else {
                    0
                };
                for _ in 0..pattern_tail(name, head, flags) {
                    args.push(json!(r.u()?));
                }
                Value::Array(args)
            }
        };
        fields.insert(name.into(), value);
    }
    if mask >> 16 != 0 {
        fields.insert("unknown_mask".into(), json!(mask & !0xffff));
    } else if r.more() {
        return Err(ReadError("trailing bytes in SSTYLE".into()).into());
    }
    Ok(fields)
}

// Glow paint and geometry pitch have no presence flag. Try the explicit operand
// first. With just these two optional fields there are at most four suffix parses.
fn optional_tail(r: &mut R, mask: u64, next: usize) -> RowResult<(Option<u64>, Fields)> {
    let pos = r.p;
    let explicit = (|| {
        let n = r.u()?;
        Ok((Some(n), read_fields(r, mask, next)?))
    })();
    let Err(long_error) = explicit else {
        return explicit;
    };
    if crate::fuel::denied() {
        return Err(long_error);
    }
    r.p = pos;
    match read_fields(r, mask, next) {
        Ok(fields) => Ok((None, fields)),
        Err(e @ RowError::Limit(_)) => Err(e),
        Err(e) if crate::fuel::denied() => Err(e),
        Err(_) => Err(long_error),
    }
}

pub(crate) fn decode_row(r: &mut R) -> RowResult<Vec<Value>> {
    let row = r.u()?;
    if !(1..=MAX_ROWS).contains(&row) {
        return Err(RowError::Limit(
            "Line style row outside 1..63. Row ignored.".into(),
        ));
    }
    let mask = r.u()?;
    Ok(vec![json!(row), read_fields(r, mask, 0)?.into()])
}

pub(crate) fn decode_selection(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let kind = r.u()?;
    if r.more() {
        return Err(ReadError("trailing bytes in LSTYLE".into()));
    }
    Ok(vec![json!(kind)])
}

fn mask_of(fields: &Fields, names: &[&str]) -> Result<u64, String> {
    let mut mask = 0u64;
    for (bit, name) in names.iter().enumerate() {
        if fields.contains_key(*name) {
            mask |= 1 << bit;
        }
    }
    if mask.count_ones() as usize != fields.len() {
        return Err("reserved line style fields".into());
    }
    Ok(mask)
}

fn array(value: &Value) -> Result<&[Value], String> {
    value
        .as_array()
        .map(Vec::as_slice)
        .ok_or_else(|| "expected line style array".into())
}

fn write_array(w: &mut W, name: &str, value: &Value) -> Result<(), String> {
    let entries = array(value)?;
    w.u(entries.len() as u64);
    for item in entries {
        if matches!(name, "dash" | "tones") {
            w.u(u_of(item)?);
        } else {
            let [offset, value] = array(item)? else {
                return Err("expected line style stop pair".into());
            };
            w.u8(byte_of(offset)?);
            w.u(u_of(value)?);
        }
    }
    Ok(())
}

fn write_markers(w: &mut W, markers: &Value) -> Result<(), String> {
    let flags = byte_of(&markers["mflags"])?;
    let keys = markers
        .as_object()
        .ok_or("expected line style markers")?
        .len();
    if flags & 128 != 0 || keys != 3usize.saturating_add((flags & 31).count_ones() as usize) {
        return Err("marker fields disagree with mflags".into());
    }
    w.u(u_of(&markers["start_type"])?);
    w.u(u_of(&markers["end_type"])?);
    w.u8(flags);
    for (bit, name) in MARKER_PARTS.into_iter().enumerate() {
        if flags & (1 << bit) != 0 {
            if name.ends_with("_offset") {
                w.s(i_of(&markers[name])?);
            } else {
                w.u(u_of(&markers[name])?);
            }
        }
    }
    Ok(())
}

fn write_params(w: &mut W, params: &Value) -> Result<(), String> {
    let params = params.as_object().ok_or("expected line style params")?;
    w.u(mask_of(params, &PARAMS)?);
    for name in PARAMS {
        let Some(value) = params.get(name) else {
            continue;
        };
        match name {
            "CM" if value != &Value::Bool(true) => return Err("CM is a presence flag".into()),
            "CM" => (),
            "DU" | "DP" => w.u8(byte_of(value)?),
            "BT" => {
                let [bits, packed] = array(value)? else {
                    return Err("BT requires bit count and hex".into());
                };
                let n = u_of(bits)?;
                let data = parse_hex(packed.as_str().ok_or("expected BT hex")?)?;
                if data.len() as u64 != n.div_ceil(8) {
                    return Err("BT bit count and byte length disagree".into());
                }
                w.u(n);
                w.raw(&data);
            }
            _ => w.u(u_of(value)?),
        }
    }
    Ok(())
}

fn write_pattern(w: &mut W, name: &str, value: &Value) -> Result<(), String> {
    let (first, tail) = array(value)?
        .split_first()
        .ok_or("missing pattern operand")?;
    let head = byte_of(first)?;
    w.u8(head);
    let (flags, tail) = if name == "pattern" {
        let (flags, rest) = tail.split_first().ok_or("missing pattern flags")?;
        let flags = byte_of(flags)?;
        w.u8(flags);
        (flags, rest)
    } else {
        (0, tail)
    };
    if tail.len() != pattern_tail(name, head, flags) {
        return Err(format!("invalid {name} operands"));
    }
    for item in tail {
        w.u(u_of(item)?);
    }
    Ok(())
}

pub(crate) fn encode_row(w: &mut W, args: &[Value]) -> Result<(), String> {
    let [row, fields] = args else {
        return Err("SSTYLE requires row and fields".into());
    };
    let row = u_of(row)?;
    if !(1..=MAX_ROWS).contains(&row) {
        return Err("SSTYLE row must be 1..63".into());
    }
    let fields = fields.as_object().ok_or("expected SSTYLE fields")?;
    w.u(row);
    if fields.contains_key("unknown_mask") || fields.contains_key("unknown_pmask") {
        // A writer can only forward the understood fallback.
        let base = json!(base_dash(
            fields.get("kind").and_then(Value::as_u64).unwrap_or(0)
        ));
        let dash = fields.get("dash").unwrap_or(&base);
        if array(dash)?.is_empty() {
            w.u(0);
        } else {
            w.u(2);
            write_array(w, "dash", dash)?;
        }
        return Ok(());
    }
    let mask = mask_of(fields, &FIELDS)?;
    w.u(mask);
    let mut check_optional = false;
    for (bit, name) in FIELDS.into_iter().enumerate() {
        let Some(v) = fields.get(name) else { continue };
        match name {
            "kind" | "ac" => w.u(u_of(v)?),
            "motion" => w.s(i_of(v)?),
            "capjoin" => w.u8(byte_of(v)?),
            "dash" | "tones" | "pathgrad" | "profile" => write_array(w, name, v)?,
            "markers" => write_markers(w, v)?,
            "params" => write_params(w, v)?,
            "valmap" => {
                let (source, rest) = array(v)?.split_first().ok_or("missing valmap source")?;
                let source = u_of(source)?;
                w.u(source);
                let stops = match (source, rest) {
                    (2, [series, stops]) => {
                        w.u(u_of(series)?);
                        stops
                    }
                    (2, _) => return Err("valmap source 2 requires series and stops".into()),
                    (_, [stops]) => stops,
                    _ => return Err("expected valmap stops".into()),
                };
                write_array(w, name, stops)?;
            }
            "glow" | "geometry" => {
                let args = array(v)?;
                if !(1..=2).contains(&args.len()) {
                    return Err(format!("invalid {name} operands"));
                }
                check_optional |= args.len() == 1 && mask >> bit.saturating_add(1) != 0;
                for item in args {
                    w.u(u_of(item)?);
                }
            }
            _ => write_pattern(w, name, v)?,
        }
    }
    if check_optional {
        match decode_row(&mut R::new(&w.b)) {
            Ok(decoded) => {
                for name in ["glow", "geometry"] {
                    if fields.get(name).and_then(Value::as_array).map(Vec::len)
                        != decoded
                            .get(1)
                            .and_then(|f| f.get(name))
                            .and_then(Value::as_array)
                            .map(Vec::len)
                    {
                        return Err(format!(
                            "ambiguous omitted {name} operand before another field"
                        ));
                    }
                }
            }
            Err(RowError::Invalid(error)) => return Err(error.0),
            Err(RowError::Limit(_)) => (),
        }
    }
    Ok(())
}
