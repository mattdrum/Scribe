//! Bounded token reader for the native linear mathematics fallback (§G).
use crate::read::{ReadError, R};
use serde_json::Value;
use std::sync::OnceLock;

fn invalid() -> ReadError {
    ReadError("unsupported or excessive math expression".into())
}
fn codepoint(t: u8) -> Option<char> {
    static LIB: OnceLock<Value> = OnceLock::new();
    let d = LIB.get_or_init(|| {
        serde_json::from_str(include_str!(
            "../../../spec/parametric/reference/math-glyphs-v1.json"
        ))
        .unwrap()
    });
    let s = d["symbols"].get((t - 128) as usize)?["codepoint"]
        .as_str()?
        .strip_prefix("U+")?;
    char::from_u32(u32::from_str_radix(s, 16).ok()?)
}
fn children(r: &mut R, n: u64, depth: u8, remaining: &mut usize) -> Result<Vec<String>, ReadError> {
    if n > *remaining as u64 {
        return Err(invalid());
    }
    (0..n).map(|_| node(r, depth + 1, remaining)).collect()
}
fn node(r: &mut R, depth: u8, remaining: &mut usize) -> Result<String, ReadError> {
    if depth >= 24 || *remaining == 0 {
        return Err(invalid());
    }
    *remaining -= 1;
    let t = r.u8()?;
    Ok(match t {
        0 => String::new(),
        1 | 0x18..=0x1c => {
            let n = if t == 1 {
                r.u()?
            } else {
                (t - 0x18 + 2) as u64
            };
            children(r, n, depth, remaining)?.concat()
        }
        2 | 4 | 5 | 6 | 18 | 19 | 20 => {
            let a = node(r, depth + 1, remaining)?;
            let b = node(r, depth + 1, remaining)?;
            match t {
                2 => format!("({a})/({b})"),
                4 => format!("root({a}, {b})"),
                5 => format!("{a}^({b})"),
                6 => format!("{a}_({b})"),
                18 => format!("over({a}, {b})"),
                19 => format!("under({a}, {b})"),
                _ => format!("choose({a}, {b})"),
            }
        }
        3 => format!("√({})", node(r, depth + 1, remaining)?),
        7 | 8 => {
            let a = children(r, 3, depth, remaining)?;
            format!("{}_({})^({})", a[0], a[1], a[2])
        }
        9 | 10 | 11 | 16 => {
            let k = r.u8()?;
            let x = node(r, depth + 1, remaining)?;
            match t {
                9 => format!("{}({x})", FUNCTIONS.get(k as usize).unwrap_or(&"function")),
                10 => format!("accent {k} ({x})"),
                11 => format!("({x})"),
                _ => x,
            }
        }
        12 => {
            let _style = r.u8()?;
            let (m, n) = (r.u()?, r.u()?);
            if !(1..=16).contains(&m) || !(1..=16).contains(&n) {
                return Err(invalid());
            }
            let mut rows = Vec::new();
            for _ in 0..m {
                rows.push(children(r, n, depth, remaining)?.join(", "));
            }
            format!("[{}]", rows.join("; "))
        }
        13 | 14 => {
            let n = r.u()?;
            if n > 32 {
                return Err(invalid());
            }
            let mut rows = Vec::new();
            for _ in 0..n {
                let cols = if t == 13 {
                    2
                } else {
                    let _flags = r.u8()?;
                    r.u()?
                };
                if cols > 8 {
                    return Err(invalid());
                }
                rows.push(children(r, cols, depth, remaining)?.join(" "));
            }
            rows.join("; ")
        }
        15 => {
            let n = r.u()?;
            if n > (r.end - r.p) as u64 {
                return Err(invalid());
            }
            std::str::from_utf8(r.raw(n as usize)?)
                .map_err(|_| invalid())?
                .to_owned()
        }
        17 => {
            let _space = r.u8()?;
            " ".into()
        }
        21 => {
            let m = r.s()?;
            let exp = r.s()?;
            let unit = r.u()?;
            let symbol = crate::units::symbol(unit >> 1).unwrap_or("?");
            if exp == 0 {
                format!("{m} {symbol}")
            } else {
                format!("{m}×10^({exp}) {symbol}")
            }
        }
        22 => crate::units::symbol(r.u()? >> 1).unwrap_or("?").into(),
        23 => format!("({})", r.u()?),
        0x21..=0x7e => char::from(t).to_string(),
        0x7f => char::from_u32(u32::try_from(r.u()?).map_err(|_| invalid())?)
            .ok_or_else(invalid)?
            .to_string(),
        0x80..=0xe8 => codepoint(t).ok_or_else(invalid)?.to_string(),
        _ => return Err(invalid()),
    })
}
pub(crate) fn linear(raw: &[u8]) -> Result<String, ReadError> {
    if raw.len() > 4096 {
        return Err(invalid());
    }
    let mut r = R::new(raw);
    let mut remaining = 2000;
    let mut out = String::new();
    while r.p < r.end {
        out.push_str(&node(&mut r, 0, &mut remaining)?);
    }
    Ok(out)
}

const FUNCTIONS: &[&str] = &[
    "sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh",
    "ln", "log", "exp", "lim", "limsup", "liminf", "max", "min", "sup", "inf", "det", "dim", "ker",
    "deg", "gcd", "arg", "mod", "Pr", "Re", "Im",
];
