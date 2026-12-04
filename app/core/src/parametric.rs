//! Length-framed drawing operations from ADR 0017.
use crate::encode::W;
use crate::read::{ReadError, R};
use serde_json::{json, Map, Value};
use std::sync::OnceLock;

static TEXTURE_SCHEMA: OnceLock<Value> = OnceLock::new();
const TEXTURE: &str = include_str!("../../../spec/parametric/texture-wire-v1.json");
const CHART: &str = include_str!("../../../spec/parametric/chart-wire-v1.json");
static CHART_SCHEMA: OnceLock<Value> = OnceLock::new();

const WIDGETS: &str = include_str!("../../../spec/parametric/widgets-wire-v1.json");
static WIDGET_SCHEMA: OnceLock<Value> = OnceLock::new();
fn schema(name: &str, kind: u64) -> Option<&'static Value> {
    let schema = match name {
        "TEXTURE" => TEXTURE_SCHEMA
            .get_or_init(|| serde_json::from_str(TEXTURE).unwrap())
            .get(name),
        "PRIM" | "TFX" => {
            let table = WIDGET_SCHEMA.get_or_init(|| serde_json::from_str(WIDGETS).unwrap());
            if name == "TFX" {
                table.get(name)
            } else {
                table.get(kind.to_string()).or_else(|| table.get("0"))
            }
        }
        "CHARTX" => CHART_SCHEMA
            .get_or_init(|| serde_json::from_str(CHART).unwrap())
            .get(name),
        _ => None,
    };
    schema
}

pub(crate) fn uses_v2(ops: &Value) -> bool {
    ops.as_array().into_iter().flatten().any(|op| {
        let Some(name) = op.get(0).and_then(Value::as_str) else {
            return false;
        };
        matches!(name, "MATH" | "DIAGRAM" | "ALT")
            || schema(name, 0).is_some()
            || matches!(name, "PATTERN" | "SYMDEF" | "REPEAT")
                && op.as_array().and_then(|a| a.last()).is_some_and(uses_v2)
    })
}

fn field(r: &mut R, t: u8) -> Result<Value, ReadError> {
    Ok(match t {
        b'u' => json!(r.u()?),
        b's' => json!(r.s()?),
        b'b' => json!(r.u8()?),
        b'p' => json!([r.s()?, r.s()?]),
        b't' => {
            let n = usize::try_from(r.u()?).map_err(|_| ReadError("string length".into()))?;
            if n > r.end - r.p {
                return Err(ReadError("truncated UTF-8".into()));
            }
            json!(std::str::from_utf8(r.raw(n)?).map_err(|_| ReadError("invalid UTF-8".into()))?)
        }
        _ => return Err(ReadError("unknown field type".into())),
    })
}

fn read(r: &mut R, schema: &Value) -> Result<Value, ReadError> {
    if let Some(fmt) = schema.as_str() {
        if fmt.len() == 1 {
            return field(r, fmt.as_bytes()[0]);
        }
        return fmt
            .bytes()
            .map(|t| field(r, t))
            .collect::<Result<Vec<_>, _>>()
            .map(Value::Array);
    }
    if let Some(fields) = schema.as_array() {
        let mask = r.u()?;
        let mut data = Map::new();
        for (i, pair) in fields.iter().enumerate() {
            if mask & (1 << i) != 0 {
                data.insert(pair[0].as_str().unwrap().into(), read(r, &pair[1])?);
            }
        }
        return Ok(Value::Object(data));
    }
    let count = field(r, schema["count"].as_str().unwrap().as_bytes()[0])?
        .as_u64()
        .unwrap();
    if count > schema["limit"].as_u64().unwrap() {
        return Err(ReadError("array limit".into()));
    }
    (0..count)
        .map(|_| read(r, &schema["array"]))
        .collect::<Result<Vec<_>, _>>()
        .map(Value::Array)
}

fn write_field(w: &mut W, t: u8, v: &Value) -> Result<(), String> {
    match t {
        b'u' => w.u(v.as_u64().ok_or("unsigned integer")?),
        b's' => w.s(v.as_i64().ok_or("signed integer")?),
        b'b' => w.u8(u8::try_from(v.as_u64().ok_or("byte")?).map_err(|_| "byte overflow")?),
        b'p' => {
            w.s(v.get(0).and_then(Value::as_i64).ok_or("x coordinate")?);
            w.s(v.get(1).and_then(Value::as_i64).ok_or("y coordinate")?);
        }
        b't' => {
            let b = v.as_str().ok_or("text")?.as_bytes();
            w.u(b.len() as u64);
            w.raw(b);
        }
        _ => return Err("unknown field type".into()),
    }
    Ok(())
}

fn write(w: &mut W, schema: &Value, v: &Value) -> Result<(), String> {
    if let Some(fmt) = schema.as_str() {
        if fmt.len() == 1 {
            return write_field(w, fmt.as_bytes()[0], v);
        }
        let vals = v.as_array().ok_or("tuple")?;
        if vals.len() != fmt.len() {
            return Err("field arity".into());
        }
        for (t, arg) in fmt.bytes().zip(vals) {
            write_field(w, t, arg)?;
        }
    } else if let Some(fields) = schema.as_array() {
        let obj = v.as_object().ok_or("optional field map")?;
        let mut mask = 0u64;
        for (i, pair) in fields.iter().enumerate() {
            if obj.contains_key(pair[0].as_str().unwrap()) {
                mask |= 1 << i;
            }
        }
        if mask.count_ones() as usize != obj.len() {
            return Err("unknown optional field".into());
        }
        w.u(mask);
        for pair in fields {
            if let Some(arg) = obj.get(pair[0].as_str().unwrap()) {
                write(w, &pair[1], arg)?;
            }
        }
    } else {
        let vals = v.as_array().ok_or("array")?;
        if vals.len() as u64 > schema["limit"].as_u64().unwrap() {
            return Err("array limit".into());
        }
        write_field(
            w,
            schema["count"].as_str().unwrap().as_bytes()[0],
            &json!(vals.len()),
        )?;
        for arg in vals {
            write(w, &schema["array"], arg)?;
        }
    }
    Ok(())
}

pub(crate) fn decode(name: &str, r: &mut R) -> Result<Vec<Value>, ReadError> {
    if name == "ALT" {
        let role = r.u8()?;
        let order = if role & 128 != 0 {
            json!(r.u8()?)
        } else {
            Value::Null
        };
        let n = r.u()?;
        if n > 1024 || n > (r.end - r.p) as u64 {
            return Err(ReadError("ALT text length".into()));
        }
        let text =
            std::str::from_utf8(r.raw(n as usize)?).map_err(|_| ReadError("ALT UTF-8".into()))?;
        return Ok(vec![json!(role & 127), order, json!(text)]);
    }
    if name == "DIAGRAM" {
        let point = field(r, b'p')?;
        if r.end - r.p > 512 * 1024 {
            return Err(ReadError("diagram size limit".into()));
        }
        return Ok(vec![
            point,
            json!({"$hex":crate::read::hex_encode(r.raw(r.end-r.p)?)}),
        ]);
    }
    if name == "MATH" {
        let flags = r.u8()?;
        let anchor = field(r, b'p')?;
        let mut opts = Map::new();
        for (bit, key) in [(0, "display"), (2, "numbered")] {
            if flags & (1 << bit) != 0 {
                opts.insert(key.into(), json!(true));
            }
        }
        for (bit, key, ty) in [
            (1, "size", b'u'),
            (3, "tag", b't'),
            (4, "width", b'u'),
            (5, "fallback", b't'),
        ] {
            if flags & (1 << bit) != 0 {
                opts.insert(key.into(), field(r, ty)?);
            }
        }
        if r.end - r.p > 4096
            || opts
                .get("fallback")
                .and_then(Value::as_str)
                .is_some_and(|s| s.len() > 1024)
        {
            return Err(ReadError("math size limit".into()));
        }
        return Ok(vec![
            anchor,
            Value::Object(opts),
            json!({"$hex":crate::read::hex_encode(r.raw(r.end-r.p)?)}),
        ]);
    }
    let offset = r.p;
    let kind = if name == "PRIM" { r.u()? } else { 0 };
    r.p = offset;
    let schema = schema(name, kind).ok_or_else(|| ReadError("unknown opcode".into()))?;
    let mut args = Vec::new();
    for t in schema[0].as_str().unwrap().bytes() {
        args.push(field(r, t)?);
    }
    args.push(read(r, &schema[1])?);
    Ok(args)
}

pub(crate) fn encode(name: &str, w: &mut W, args: &[Value]) -> Result<(), String> {
    if name == "ALT" {
        if args.len() != 3 {
            return Err("ALT arity".into());
        }
        let role = args[0].as_u64().filter(|v| *v < 128).ok_or("ALT role")? as u8;
        let text = args[2]
            .as_str()
            .filter(|s| s.len() <= 1024)
            .ok_or("ALT text")?;
        w.u8(role | if args[1].is_null() { 0 } else { 128 });
        if !args[1].is_null() {
            write_field(w, b'b', &args[1])?;
        }
        w.u(text.len() as u64);
        w.raw(text.as_bytes());
        return Ok(());
    }
    if name == "DIAGRAM" {
        if args.len() != 2 {
            return Err("diagram arity".into());
        }
        write_field(w, b'p', &args[0])?;
        let blob = crate::encode::hex_bytes(&args[1])?;
        if blob.len() > 512 * 1024 {
            return Err("diagram size limit".into());
        }
        w.raw(&blob);
        return Ok(());
    }
    if name == "MATH" {
        if args.len() != 3 {
            return Err("math arity".into());
        }
        let opts = &args[1];
        let mut flags = if opts["display"] == true { 1 } else { 0 };
        if opts["numbered"] == true {
            flags |= 4;
        }
        let fields = [
            (1, "size", b'u'),
            (3, "tag", b't'),
            (4, "width", b'u'),
            (5, "fallback", b't'),
        ];
        for (bit, key, _) in fields {
            if opts.get(key).is_some() {
                flags |= 1 << bit;
            }
        }
        w.u8(flags);
        write_field(w, b'p', &args[0])?;
        for (bit, key, ty) in fields {
            if flags & (1 << bit) != 0 {
                write_field(w, ty, &opts[key])?;
            }
        }
        let pay = crate::encode::hex_bytes(&args[2])?;
        if pay.len() > 4096 || opts["fallback"].as_str().is_some_and(|s| s.len() > 1024) {
            return Err("math size limit".into());
        }
        w.raw(&pay);
        return Ok(());
    }
    let schema =
        schema(name, args.first().and_then(Value::as_u64).unwrap_or(0)).ok_or("unknown opcode")?;
    let fmt = schema[0].as_str().unwrap();
    if args.len() != fmt.len() + 1 {
        return Err("opcode arity".into());
    }
    for (t, arg) in fmt.bytes().zip(args) {
        write_field(w, t, arg)?;
    }
    write(w, &schema[1], args.last().unwrap())
}
