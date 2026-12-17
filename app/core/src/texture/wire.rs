use crate::encode::W;
use crate::read::{ReadError, R};
use serde_json::{json, Map, Value};

const FIELDS: [&str; 8] = [
    "seed", "scale", "angle", "amount", "colors", "base", "motion", "variant",
];

pub(crate) fn decode(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let (slot, preset, mask) = (r.u()?, r.u()?, r.u()?);
    let mut opts = Map::new();
    for (bit, name) in FIELDS.into_iter().enumerate() {
        if mask & (1 << bit) == 0 {
            continue;
        }
        let value = match name {
            "colors" => {
                let count = r.u8()?;
                if !(1..=3).contains(&count) {
                    return Err(ReadError("texture color count".into()));
                }
                json!((0..count).map(|_| r.u()).collect::<Result<Vec<_>, _>>()?)
            }
            "base" => {
                let mode = r.u8()?;
                if !(1..=2).contains(&mode) {
                    return Err(ReadError("texture base mode".into()));
                }
                json!([u64::from(mode), r.u()?])
            }
            "angle" | "motion" => json!(r.s()?),
            "amount" | "variant" => json!(r.u8()?),
            _ => json!(r.u()?),
        };
        opts.insert(name.into(), value);
    }
    Ok(vec![json!(slot), json!(preset), Value::Object(opts)])
}

pub(crate) fn encode(w: &mut W, args: &[Value]) -> Result<(), String> {
    let [slot, preset, opts] = args else {
        return Err("texture arity".into());
    };
    let uint = |v: &Value| v.as_u64().ok_or("texture unsigned operand");
    let byte = |v: &Value| u8::try_from(uint(v)?).map_err(|_| "texture byte operand");
    let opts = opts.as_object().ok_or("texture options")?;
    let mask = FIELDS.iter().enumerate().fold(0u64, |mask, (i, name)| {
        mask | (u64::from(opts.contains_key(*name)) << i)
    });
    if usize::try_from(mask.count_ones()).ok() != Some(opts.len()) {
        return Err("unknown texture option".into());
    }
    w.u(uint(slot)?);
    w.u(uint(preset)?);
    w.u(mask);
    for name in FIELDS {
        let Some(value) = opts.get(name) else {
            continue;
        };
        match name {
            "colors" => {
                let refs = value
                    .as_array()
                    .filter(|a| (1..=3).contains(&a.len()))
                    .ok_or("texture color count")?;
                w.u8(u8::try_from(refs.len()).map_err(|_| "texture color count")?);
                for item in refs {
                    w.u(uint(item)?);
                }
            }
            "base" => {
                let [mode, refer] = value.as_array().ok_or("texture base")?.as_slice() else {
                    return Err("texture base".into());
                };
                let mode = byte(mode)?;
                if !(1..=2).contains(&mode) {
                    return Err("texture base mode".into());
                }
                w.u8(mode);
                w.u(uint(refer)?);
            }
            "angle" | "motion" => w.s(value.as_i64().ok_or("texture signed operand")?),
            "amount" | "variant" => w.u8(byte(value)?),
            _ => w.u(uint(value)?),
        }
    }
    Ok(())
}
