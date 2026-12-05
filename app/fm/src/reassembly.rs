//! Receiver admission shared by native and browser bulletin assembly.
//! Keep with scribe/reassembly.py and the packaged host guard.
pub(crate) const MAX_PARTS: usize = 4096;
pub(crate) const MAX_BYTES: usize = 4 * 1024 * 1024;
const LIMIT: &str = "bulletin exceeds receive reassembly limits";

pub(crate) fn validate_part(count: usize, index: usize) -> Result<(), &'static str> {
    if (1..=MAX_PARTS).contains(&count) && index < count { Ok(()) } else { Err(LIMIT) }
}

pub(crate) fn padded_size(count: usize, width: usize) -> Result<usize, &'static str> {
    validate_part(count, 0)?;
    count.checked_mul(width).filter(|n| *n <= MAX_BYTES).ok_or(LIMIT)
}

pub(crate) fn add_bytes(used: usize, bytes: usize) -> Result<usize, &'static str> {
    used.checked_add(bytes).filter(|n| *n <= MAX_BYTES).ok_or(LIMIT)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_limits_as_metadata_without_allocating() {
        assert_eq!(padded_size(MAX_PARTS, MAX_BYTES / MAX_PARTS), Ok(MAX_BYTES));
        assert!(padded_size(MAX_PARTS, MAX_BYTES / MAX_PARTS + 1).is_err());
        assert!(validate_part(MAX_PARTS, MAX_PARTS - 1).is_ok());
        assert!(validate_part(MAX_PARTS, MAX_PARTS).is_err());
        assert!(validate_part(0, 0).is_err());
        assert_eq!(add_bytes(MAX_BYTES - 1, 1), Ok(MAX_BYTES));
        assert!(add_bytes(MAX_BYTES, 1).is_err());
    }
}
