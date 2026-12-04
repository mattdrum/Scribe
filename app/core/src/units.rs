//! Exact unit factors from ADR 0017 §D. Wire quantities remain unchanged.
use serde_json::Value;
use std::sync::OnceLock;

fn table() -> &'static Value {
    static TABLE: OnceLock<Value> = OnceLock::new();
    TABLE.get_or_init(|| {
        serde_json::from_str(include_str!(
            "../../../spec/parametric/reference/units-v1.json"
        ))
        .unwrap()
    })
}

#[derive(Copy, Clone, Debug, PartialEq)]
pub struct Ratio {
    pub n: i128,
    pub d: i128,
}

impl Ratio {
    fn new(n: i128, d: i128) -> Option<Self> {
        if d <= 0 {
            return None;
        }
        let (mut a, mut b) = (n.checked_abs()?, d);
        while b != 0 {
            (a, b) = (b, a % b);
        }
        Some(Self { n: n / a, d: d / a })
    }
    fn parse(s: &str) -> Option<Self> {
        let (n, d) = s.split_once('/').unwrap_or((s, "1"));
        Self::new(n.parse().ok()?, d.parse().ok()?)
    }
    fn mul(self, v: Self) -> Option<Self> {
        let a = Self::new(self.n, v.d)?;
        let b = Self::new(v.n, self.d)?;
        Self::new(a.n.checked_mul(b.n)?, a.d.checked_mul(b.d)?)
    }
    fn add(self, v: Self) -> Option<Self> {
        let ratio = Self::new(self.d, v.d)?;
        Self::new(
            self.n
                .checked_mul(ratio.d)?
                .checked_add(v.n.checked_mul(ratio.n)?)?,
            self.d.checked_mul(ratio.d)?,
        )
    }
}

fn row(unit: u64) -> Option<&'static Value> {
    table()["units"].get(usize::try_from(unit.checked_sub(1)?).ok()?)
}
pub fn convert(value: Ratio, from: u64, to: u64) -> Option<Ratio> {
    let (src, dst) = (row(from)?, row(to)?);
    if src["dimension"] != dst["dimension"] {
        return None;
    }
    let ratio = |r: &Value, k: &str| Ratio::parse(r[k].as_str()?);
    let offset = ratio(dst, "offset")?;
    let factor = ratio(dst, "factor")?;
    value
        .mul(ratio(src, "factor")?)?
        .add(ratio(src, "offset")?)?
        .add(Ratio::new(-offset.n, offset.d)?)?
        .mul(Ratio::new(factor.d, factor.n)?)
}
pub fn symbol(uq: u64) -> Option<&'static str> {
    row(uq & 127)?["symbol"].as_str()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_vectors() {
        let v: Value = serde_json::from_str(include_str!(
            "../../../spec/parametric/reference/vectors-units.json"
        ))
        .unwrap();
        for r in v["vectors"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|r| r["name"] == "conv_exact")
        {
            assert_eq!(
                convert(
                    Ratio::parse(r["value"].as_str().unwrap()).unwrap(),
                    r["from_unit"].as_u64().unwrap(),
                    r["to_unit"].as_u64().unwrap()
                ),
                Ratio::parse(r["exact"].as_str().unwrap())
            );
        }
    }
}
