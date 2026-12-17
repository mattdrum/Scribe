//! Binary64 expressions in the library-17 grammar. Parsing never executes host code.
use super::*;
use std::f64::consts::TAU;

pub(super) type Env<'a> = HashMap<&'a str, Val>;
#[derive(Clone, Copy)]
pub(super) enum Val {
    Num(f64),
    Integer(i128),
    Colour(Rgba),
    Ramp([Rgba; 5]),
}
impl Val {
    pub fn num(self) -> Result<f64> {
        match self {
            Self::Num(n) if n.is_finite() => Ok(n),
            Self::Integer(n) => Ok(n as f64),
            _ => Err(Invalid),
        }
    }
    // Preserve wire seeds and signed lattice indices through stream selection.
    // Other expressions enter arithmetic as binary64, as on the Python receiver.
    fn integral(self) -> Result<Self> {
        if let Self::Integer(_) = self {
            return Ok(self);
        }
        let n = self.num()?;
        if n.fract() != 0. {
            return Err(Invalid);
        }
        if n >= i64::MIN as f64 && n < -(i64::MIN as f64) {
            Ok(Self::Integer(i128::from(f64_i64(n))))
        } else if (0. ..18446744073709551616.).contains(&n) {
            Ok(Self::Integer(i128::from(crate::casts::f64_u64(n))))
        } else {
            Ok(Self::Num(n))
        }
    }
    pub fn int(self) -> Result<i64> {
        match self.integral()? {
            Self::Integer(n) => i64::try_from(n).map_err(|_| Invalid),
            _ => Err(Invalid),
        }
    }
    pub fn modulo(self, divisor: Self) -> Result<Self> {
        let x = self.integral()?;
        let y = divisor.integral()?;
        if y.num()? <= 0. {
            return Err(Invalid);
        }
        if let (Self::Integer(a), Self::Integer(b)) = (x, y) {
            return Ok(Self::Integer(a.checked_rem_euclid(b).ok_or(Invalid)?));
        }
        num(x.num()?.rem_euclid(y.num()?))
    }
    pub fn word(self) -> Result<u32> {
        u32::try_from(self.modulo(Self::Integer(1i128 << 32))?.int()?).map_err(|_| Invalid)
    }
    pub fn colour(self) -> Result<Rgba> {
        if let Self::Colour(c) = self {
            Ok(c)
        } else {
            Err(Invalid)
        }
    }
    pub fn ramp(self) -> Result<[Rgba; 5]> {
        if let Self::Ramp(r) = self {
            Ok(r)
        } else {
            Err(Invalid)
        }
    }
}
fn num(n: f64) -> Result<Val> {
    if n.is_finite() {
        Ok(Val::Num(n))
    } else {
        Err(Invalid)
    }
}
pub(super) fn hex(s: &str) -> Result<Rgba> {
    let s = s.strip_prefix('#').ok_or(Invalid)?;
    if !matches!(s.len(), 6 | 8) || !s.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err(Invalid);
    }
    let mut c = [255; 4];
    for (out, pair) in c.iter_mut().zip(s.as_bytes().as_chunks::<2>().0) {
        *out = u8::from_str_radix(std::str::from_utf8(pair).map_err(|_| Invalid)?, 16)
            .map_err(|_| Invalid)?;
    }
    Ok(c)
}
pub(super) fn mix(a: Rgba, b: Rgba, t: f64) -> Rgba {
    let mut out = [255; 4];
    for ((dst, x), y) in out.iter_mut().take(3).zip(a).zip(b) {
        let x = f64::from(x);
        *dst = f64_u8((x + (f64::from(y) - x) * t).round_ties_even());
    }
    out
}
fn power(mut x: f64, y: f64) -> f64 {
    let mut whole = y.abs().floor();
    let mut fraction = y.abs() - whole;
    let mut acc = 1.;
    let mut root = x;
    while fraction > 0. {
        root = root.sqrt();
        fraction *= 2.;
        if fraction >= 1. {
            acc *= root;
            fraction -= 1.;
        }
    }
    while whole >= 1. {
        if whole % 2. != 0. {
            acc *= x;
        }
        whole = (whole / 2.).floor();
        if whole >= 1. {
            x *= x;
        }
    }
    if y < 0. {
        1. / acc
    } else {
        acc
    }
}
pub(super) enum Expr {
    Lit(Val),
    Name(String),
    Slot(String, Box<Expr>),
    Unary(bool, Box<Expr>),
    Binary(u8, Box<Expr>, Box<Expr>),
    Call(String, Vec<Expr>),
}
impl Expr {
    pub fn eval(&self, env: &Env) -> Result<Val> {
        match self {
            Self::Lit(v) => Ok(*v),
            Self::Name(s) => env.get(s.as_str()).copied().ok_or(Invalid),
            Self::Slot(s, i) => {
                let r = env.get(s.as_str()).ok_or(Invalid)?.ramp()?;
                let i = usize::try_from(i.eval(env)?.int()?).map_err(|_| Invalid)?;
                Ok(Val::Colour(*r.get(i).ok_or(Invalid)?))
            }
            Self::Unary(neg, x) => {
                let x = x.eval(env)?.num()?;
                num(if *neg { -x } else { x })
            }
            Self::Binary(op, a, b) => {
                let a = a.eval(env)?.num()?;
                let b = b.eval(env)?.num()?;
                num(match op {
                    b'+' => a + b,
                    b'-' => a - b,
                    b'*' => a * b,
                    b'/' => a / b,
                    _ => power(a, b),
                })
            }
            Self::Call(f, args) => {
                let mut values = [Val::Num(0.); 4];
                if matches!(f.as_str(), "min" | "max") {
                    let mut acc = None;
                    for e in args {
                        let n = e.eval(env)?.num()?;
                        acc = Some(
                            acc.map_or(n, |a: f64| if f == "min" { a.min(n) } else { a.max(n) }),
                        );
                    }
                    return num(acc.ok_or(Invalid)?);
                }
                for (dst, e) in values.iter_mut().zip(args) {
                    *dst = e.eval(env)?;
                }
                let [a, b, c, d] = values;
                match f.as_str() {
                    "sel" => Ok(if a.num()? < 0. { b } else { c }),
                    "mix" => Ok(Val::Colour(mix(a.colour()?, b.colour()?, c.num()?))),
                    "alpha" => {
                        let mut col = a.colour()?;
                        col[3] = f64_u8((b.num()?.clamp(0., 1.) * 255. + 0.5).floor());
                        Ok(Val::Colour(col))
                    }
                    "mod" => a.modulo(b),
                    "rand" | "noise" => {
                        let seed = a.word()?;
                        let kind = b.word()?;
                        if f == "rand" {
                            let draw = d.int()?;
                            if !(1..=256).contains(&draw) {
                                return Err(Invalid);
                            }
                            let n = g::unit_stream(seed, kind, i64::from(c.word()?))
                                .nth(usize::try_from(draw.saturating_sub(1)).map_err(|_| Invalid)?)
                                .ok_or(Invalid)?;
                            num(f64::from(n) / 4294967296.)
                        } else {
                            let w = d.num()?;
                            if w <= 0. {
                                return Err(Invalid);
                            }
                            num(g::value_noise(seed, kind, c.num()?, w))
                        }
                    }
                    _ => {
                        let x = a.num()?;
                        num(match f.as_str() {
                            "abs" => x.abs(),
                            "sin" => g::sin_turn(x / TAU),
                            "cos" => g::cos_turn(x / TAU),
                            "sqrt" => x.sqrt(),
                            "round" => x.round_ties_even(),
                            "floor" => x.floor(),
                            _ => return Err(Invalid),
                        })
                    }
                }
            }
        }
    }
    pub fn names_valid(&self, names: &std::collections::HashSet<&str>) -> bool {
        match self {
            Self::Lit(_) => true,
            Self::Name(n) => names.contains(n.as_str()),
            Self::Slot(n, i) => names.contains(n.as_str()) && i.names_valid(names),
            Self::Unary(_, a) => a.names_valid(names),
            Self::Binary(_, a, b) => a.names_valid(names) && b.names_valid(names),
            Self::Call(_, args) => args.iter().all(|a| a.names_valid(names)),
        }
    }
}
struct Parser<'a> {
    rest: &'a str,
    nodes: usize,
}
impl<'a> Parser<'a> {
    fn take(&mut self, s: &str) -> bool {
        self.rest = self.rest.trim_start();
        if let Some(t) = self.rest.strip_prefix(s) {
            self.rest = t;
            true
        } else {
            false
        }
    }
    fn add(&mut self, n: usize) -> Result<()> {
        self.nodes = self.nodes.saturating_add(n);
        if self.nodes > 256 {
            Err(Invalid)
        } else {
            Ok(())
        }
    }
    fn expr(&mut self, prec: u8, depth: usize) -> Result<Expr> {
        if depth > 256 {
            return Err(Invalid);
        }
        self.rest = self.rest.trim_start();
        let deeper = depth.saturating_add(1);
        let mut left = if self.rest.starts_with(['+', '-']) {
            let neg = self.take("-");
            if !neg {
                self.take("+");
            }
            self.add(2)?;
            Expr::Unary(neg, Box::new(self.expr(3, deeper)?))
        } else if self.take("(") {
            let e = self.expr(0, deeper)?;
            if !self.take(")") {
                return Err(Invalid);
            }
            e
        } else if self.rest.starts_with(['\'', '"']) {
            let delim = self.rest.chars().next().ok_or(Invalid)?;
            let (colour, rest) = self
                .rest
                .strip_prefix(delim)
                .and_then(|v| v.split_once(delim))
                .ok_or(Invalid)?;
            self.rest = rest;
            self.add(1)?;
            Expr::Lit(Val::Colour(hex(colour)?))
        } else if self
            .rest
            .starts_with(|c: char| c.is_ascii_alphabetic() || c == '_')
        {
            let n = self
                .rest
                .find(|c: char| !c.is_ascii_alphanumeric() && c != '_')
                .unwrap_or(self.rest.len());
            let (name, rest) = self.rest.split_at(n);
            self.rest = rest;
            self.add(2)?;
            if self.take("(") {
                self.add(1)?;
                let mut args = vec![self.expr(0, deeper)?];
                while self.take(",") {
                    args.push(self.expr(0, deeper)?);
                }
                if !self.take(")")
                    || !match name {
                        "abs" | "sqrt" | "sin" | "cos" | "floor" | "round" => args.len() == 1,
                        "mod" | "alpha" => args.len() == 2,
                        "sel" | "mix" => args.len() == 3,
                        "rand" | "noise" => args.len() == 4,
                        "min" | "max" => true,
                        _ => false,
                    }
                {
                    return Err(Invalid);
                }
                Expr::Call(name.into(), args)
            } else if self.take("[") {
                self.add(2)?;
                let i = self.expr(0, deeper)?;
                if !self.take("]") {
                    return Err(Invalid);
                }
                Expr::Slot(name.into(), Box::new(i))
            } else {
                Expr::Name(name.into())
            }
        } else {
            let start = self.rest;
            let digits = |c: char| c.is_ascii_digit();
            self.rest = self.rest.trim_start_matches(digits);
            if let Some(t) = self.rest.strip_prefix('.') {
                self.rest = t.trim_start_matches(digits);
            }
            if let Some(t) = self.rest.strip_prefix(['e', 'E']) {
                self.rest = t
                    .strip_prefix(['+', '-'])
                    .unwrap_or(t)
                    .trim_start_matches(digits);
            }
            let end = start.len().saturating_sub(self.rest.len());
            self.add(1)?;
            Expr::Lit(num(start
                .get(..end)
                .ok_or(Invalid)?
                .parse()
                .map_err(|_| Invalid)?)?)
        };
        loop {
            self.rest = self.rest.trim_start();
            let (op, p, r) = if self.rest.starts_with("**") {
                ("^", 4, 3)
            } else {
                match self.rest.as_bytes().first() {
                    Some(b'+') => ("+", 1, 2),
                    Some(b'-') => ("-", 1, 2),
                    Some(b'*') => ("*", 2, 3),
                    Some(b'/') => ("/", 2, 3),
                    _ => break,
                }
            };
            if p < prec {
                break;
            }
            self.take(if op == "^" { "**" } else { op });
            self.add(2)?;
            left = Expr::Binary(
                *op.as_bytes().first().ok_or(Invalid)?,
                Box::new(left),
                Box::new(self.expr(r, deeper)?),
            );
        }
        Ok(left)
    }
}
pub(super) fn parse(s: &str) -> Result<Expr> {
    if s.len() > 4096 {
        return Err(Invalid);
    }
    if s.starts_with('#') {
        return Ok(Expr::Lit(Val::Colour(hex(s)?)));
    }
    let mut p = Parser { rest: s, nodes: 0 };
    let e = p.expr(0, 0)?;
    if p.rest.trim().is_empty() {
        Ok(e)
    } else {
        Err(Invalid)
    }
}
