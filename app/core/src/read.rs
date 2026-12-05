#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Byte cursor, varints and CRC-16/CCITT-FALSE. Matches `scribe/format.py`.


#[derive(Debug)]
pub struct ReadError(pub String);

impl std::fmt::Display for ReadError {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        write!(f, "{}", self.0)
    }
}

/// Run one bounded receive operation, e.g. reading fields with a public
/// byte cursor. Nesting shares the active allowance and cannot refill it.
pub fn with_receive_scope<T>(f: impl FnOnce() -> T) -> T {
    let _scope = crate::fuel::Scope::enter();
    f()
}

/// Debit already-admitted output work before a host adapter rasterizes it.
pub fn admit_receive_work(units: usize) -> bool {
    crate::fuel::charge_cursor(units)
}

pub struct R<'a> {
    pub b: &'a [u8],
    pub p: usize,
    pub end: usize,
}

impl<'a> R<'a> {
    pub fn new(b: &'a [u8]) -> Self {
        Self { b, p: 0, end: b.len() }
    }
    pub fn slice(b: &'a [u8], end: usize) -> Self {
        Self { b, p: 0, end }
    }
    pub fn more(&self) -> bool {
        self.p < self.end
    }
    pub fn u8(&mut self) -> Result<u8, ReadError> {
        if !crate::fuel::charge_cursor(1) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
        if self.p >= self.end {
            return Err(ReadError("read past end".into()));
        }
        let v = self.b.get(self.p).copied().ok_or_else(|| ReadError("read past end".into()))?;
        self.p = self.p.checked_add(1).ok_or_else(|| ReadError("cursor out of range".into()))?;
        Ok(v)
    }
    pub fn u(&mut self) -> Result<u64, ReadError> {
        let mut v = 0u64;
        for sh in (0..=63).step_by(7) {
            let x = self.u8()?;
            // At bit 63 exactly one payload bit fits and this must be the final byte.
            if sh == 63 && x & 0xfe != 0 {
                return Err(ReadError("varint overflow".into()));
            }
            v |= ((x & 0x7f) as u64) << sh;
            if x & 0x80 == 0 {
                return Ok(v);
            }
        }
        Err(ReadError("varint overflow".into()))
    }
    pub fn size(&mut self) -> Result<usize, ReadError> {
        usize::try_from(self.u()?).map_err(|_| ReadError("length or count does not fit".into()))
    }
    pub fn s(&mut self) -> Result<i64, ReadError> {
        Ok(unzz(self.u()?))
    }
    pub fn raw(&mut self, n: usize) -> Result<&'a [u8], ReadError> {
        if !crate::fuel::charge_cursor(1) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
        let end = self.p.checked_add(n).filter(|&end| end <= self.end)
            .ok_or_else(|| ReadError("short read".into()))?;
        let d = self.b.get(self.p..end).ok_or_else(|| ReadError("short read".into()))?;
        if n != 0 && !crate::fuel::charge_cursor(n) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
        self.p = end;
        Ok(d)
    }
    pub fn i(&mut self) -> Result<i64, ReadError> {
        let u = self.u()?;
        i64::try_from(u).map_err(|_| ReadError("integer does not fit".into()))
    }
}

/// Preallocation size for a count read from untrusted input. The vector still grows
/// to `n` when the data really is there; a bogus huge count no longer aborts the process.
pub fn cap(n: usize) -> usize {
    n.min(4096)
}

pub fn unzz(u: u64) -> i64 {
    // Shifting off the sign bit proves the remainder fits i64.
    let n = i64::try_from(u >> 1).expect("zigzag magnitude fits i64");
    if u & 1 == 1 {
        !n
    } else {
        n
    }
}

/// CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF).
pub fn crc16(data: &[u8]) -> u16 {
    let mut crc: u16 = 0xffff;
    for &b in data {
        crc ^= (b as u16) << 8;
        for _ in 0..8 {
            if crc & 0x8000 != 0 {
                crc = (crc << 1) ^ 0x1021;
            } else {
                crc <<= 1;
            }
        }
    }
    crc
}

pub fn hex_encode(data: &[u8]) -> String {
    let mut s = String::with_capacity(cap(data.len().saturating_mul(2)));
    for &b in data {
        s.push(char::from_digit(u32::from(b >> 4), 16).unwrap_or('0'));
        s.push(char::from_digit(u32::from(b & 0xf), 16).unwrap_or('0'));
    }
    s
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn independent_cursor_requires_explicit_admission() {
        let mut cursor = R::new(b"abc");
        assert_eq!(cursor.u8().unwrap_err().0, crate::fuel::EXHAUSTED);
        assert_eq!(cursor.raw(2).unwrap_err().0, crate::fuel::EXHAUSTED);
        assert_eq!(cursor.p, 0);
        assert_eq!(with_receive_scope(|| cursor.raw(2)).unwrap(), b"ab");
    }

    #[test]
    fn uleb64_shared_scalar_vectors() {
        let _scope = crate::fuel::Scope::enter();
        let vectors = include_str!("../../../conformance/security/uleb64.tsv");
        for row in vectors.lines().filter(|line| !line.starts_with('#')) {
            let mut fields = row.split('\t');
            let name = fields.next().unwrap();
            let hex = fields.next().unwrap();
            let want = fields.next().unwrap();
            assert!(fields.next().is_none());
            let input: Vec<_> = hex.as_bytes().chunks_exact(2)
                .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
                .collect();
            let mut r = R::new(&input);
            match want {
                "overflow" => assert_eq!(r.u().unwrap_err().0, "varint overflow", "{name}"),
                "eof" => assert_eq!(r.u().unwrap_err().0, "read past end", "{name}"),
                value => {
                    assert_eq!(r.u().unwrap(), value.parse::<u64>().unwrap(), "{name}");
                    assert_eq!(r.p, input.len(), "{name}");
                }
            }
        }
    }

    #[test]
    fn lengths_check_host_size_without_narrowing() {
        let _scope = crate::fuel::Scope::enter();
        let value = [0x80, 0x80, 0x80, 0x80, 0x10]; // 2^32 as a standalone scalar.
        let expected = usize::try_from(1u64 << 32);
        let actual = R::new(&value).size();
        match expected {
            Ok(n) => assert_eq!(actual.unwrap(), n),
            Err(_) => assert_eq!(actual.unwrap_err().0, "length or count does not fit"),
        }
    }

    #[test]
    fn zigzag_matches_python() {
        assert_eq!(unzz(0), 0);
        assert_eq!(unzz(1), -1);
        assert_eq!(unzz(2), 1);
        assert_eq!(unzz(3), -2);
    }
    #[test]
    fn crc_empty() {
        assert_eq!(crc16(b""), 0xffff);
    }
}
