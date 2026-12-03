//! Byte cursor, varints and CRC-16/CCITT-FALSE. Matches `scribe/format.py`.

#[derive(Debug)]
pub struct ReadError(pub String);

impl std::fmt::Display for ReadError {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        write!(f, "{}", self.0)
    }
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
        if self.p >= self.end {
            return Err(ReadError("read past end".into()));
        }
        let v = self.b[self.p];
        self.p += 1;
        Ok(v)
    }
    pub fn u(&mut self) -> Result<u64, ReadError> {
        let mut v: u64 = 0;
        let mut sh = 0;
        loop {
            let x = self.u8()?;
            if sh >= 64 {
                return Err(ReadError("varint overflow".into()));
            }
            v |= ((x & 0x7f) as u64) << sh;
            if x & 0x80 == 0 {
                return Ok(v);
            }
            sh += 7;
            if sh > 63 {
                return Err(ReadError("varint overflow".into()));
            }
        }
    }
    pub fn s(&mut self) -> Result<i64, ReadError> {
        Ok(unzz(self.u()?))
    }
    pub fn raw(&mut self, n: usize) -> Result<&'a [u8], ReadError> {
        if n > self.end.saturating_sub(self.p) {
            return Err(ReadError("short read".into()));
        }
        let d = &self.b[self.p..self.p + n];
        self.p += n;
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
    let n = (u >> 1) as i64;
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
    const H: &[u8; 16] = b"0123456789abcdef";
    let mut s = String::with_capacity(data.len() * 2);
    for &b in data {
        s.push(H[(b >> 4) as usize] as char);
        s.push(H[(b & 0xf) as usize] as char);
    }
    s
}

#[cfg(test)]
mod tests {
    use super::*;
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
