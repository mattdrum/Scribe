#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Ed25519 signatures over the bytes that precede the `r` chunk holding the SIG record.
//! A 32-byte key in the record is checked directly. An 8-byte key id cannot be checked
//! without the signer's key, so that record stays unverified.


use crate::{decode::MAX_CHUNKS, fuel, read::R};
use ed25519_dalek::{PublicKey, Signature, Verifier};
use sha2::{Digest, Sha256};
use std::collections::HashMap;

const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";

// One conservative, fixed verification charge in addition to the bytes Ed25519
// hashes. This is a receive guard, not a hardware timing or a wire-format limit.
const ATTEMPT_UNITS: usize = 4096;
const MAX_ATTEMPTS: usize = 16;

pub(crate) fn stream_bytes(data: &[u8]) -> &[u8] {
    data.strip_prefix(FILE_MAGIC).unwrap_or(data)
}

/// Offsets, into the stream form (no file magic), of each uncompressed `r` chunk.
pub fn r_chunk_starts(data: &[u8]) -> Vec<usize> {
    scan_record_starts(data, false).unwrap_or_default()
}

/// Enumerate raw frame positions together; a partial scan cannot establish
/// which received record owns a parsed SIG. This includes compressed records
/// because Ed25519 covers the original prefix, not the decompressed contents.
pub(crate) fn scan_record_starts(data: &[u8], include_compressed: bool) -> Option<Vec<usize>> {
    let _scope = fuel::Scope::enter();
    if data.len() > fuel::MAX_INPUT_BYTES { return None; }
    let mut r = R::new(stream_bytes(data));
    r.u8().ok()?;
    r.u().ok()?;
    let libset = r.u().ok()?;
    if libset == 0 {
        let n = r.size().ok()?;
        for _ in 0..n {
            r.u().ok()?;
            r.u().ok()?;
            r.raw(2).ok()?;
        }
    }
    let mut starts = Vec::new();
    for _ in 0..MAX_CHUNKS {
        if !r.more() { break; }
        let start = r.p;
        let typ = r.u8().ok()?;
        let n = r.size().ok()?;
        r.raw(n).ok()?;
        r.raw(2).ok()?;
        if typ == b'r' || (include_compressed && typ & 0x7f == b'r') {
            starts.push(start);
        }
    }
    (!r.more()).then_some(starts)
}

/// A verifier belongs to one original input stream. Never reuse across
/// messages or over decoded/reserialized bytes.
pub(crate) struct StreamVerifier<'a> {
    stream: &'a [u8],
    results: HashMap<(usize, [u8; 32]), ([u8; 64], bool)>,
}

impl<'a> StreamVerifier<'a> {
    pub(crate) fn new(data: &'a [u8]) -> Self {
        Self { stream: stream_bytes(data), results: HashMap::new() }
    }

    pub(crate) fn verify(&mut self, offset: usize, key: [u8; 32], sig: [u8; 64]) -> bool {
        self.verify_using(offset, key, sig, verify_admitted)
    }

    fn verify_using(
        &mut self, offset: usize, key: [u8; 32], sig: [u8; 64],
        check: impl FnOnce(&[u8], &[u8; 32], &[u8; 64]) -> bool,
    ) -> bool {
        let _scope = fuel::Scope::enter();
        let Some(prefix) = self.stream.get(..offset) else { return false };
        if let Some((original_sig, valid)) = self.results.get(&(offset, key)) {
            // A second, different signature for the same public key and exact
            // signed bytes is not a duplicate. Treat the set as unverified.
            return original_sig == &sig && *valid;
        }
        if self.results.len() >= MAX_ATTEMPTS || !charge_attempt(prefix) {
            return false;
        }
        let valid = check(prefix, &key, &sig);
        self.results.insert((offset, key), (sig, valid));
        valid
    }
}

fn charge_attempt(prefix: &[u8]) -> bool {
    prefix.len() <= fuel::MAX_INPUT_BYTES
        && fuel::charge(prefix.len().saturating_add(ATTEMPT_UNITS))
}

pub fn key_id(pub_key: &[u8]) -> [u8; 8] {
    let d = Sha256::digest(pub_key);
    let mut id = [0u8; 8];
    for (byte, hash) in id.iter_mut().zip(d.iter()) { *byte = *hash; }
    id
}

/// `message` is every stream byte before the chunk. `key` is 32 bytes or an 8-byte id.
pub fn verify(message: &[u8], key: &[u8], sig: &[u8]) -> bool {
    let _scope = fuel::Scope::enter();
    let Ok(key) = <&[u8; 32]>::try_from(key) else { return false };
    let Ok(sig) = <&[u8; 64]>::try_from(sig) else { return false };
    charge_attempt(message) && verify_admitted(message, key, sig)
}

fn verify_admitted(message: &[u8], key: &[u8; 32], sig: &[u8; 64]) -> bool {
    let Ok(vk) = PublicKey::from_bytes(key) else { return false };
    let Ok(signature) = Signature::from_bytes(sig) else { return false };
    vk.verify(message, &signature).is_ok()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn memo_debits_original_prefix_and_only_reuses_exact_signatures() {
        let _scope = fuel::Scope::enter();
        let mut verifier = StreamVerifier::new(b"fictional card");
        let calls = Cell::new(0usize);
        let verify = |prefix: &[u8], _: &[u8; 32], _: &[u8; 64]| {
            assert_eq!(prefix, b"fictional");
            calls.set(calls.get().saturating_add(1));
            true
        };
        let before = fuel::remaining();
        assert!(verifier.verify_using(9, [1; 32], [2; 64], verify));
        assert_eq!(before.checked_sub(fuel::remaining()), Some(ATTEMPT_UNITS.saturating_add(9)));
        let before = fuel::remaining();
        assert!(verifier.verify_using(9, [1; 32], [2; 64], verify));
        assert!(!verifier.verify_using(9, [1; 32], [3; 64], verify));
        assert_eq!(before, fuel::remaining());
        assert_eq!(calls.get(), 1);
    }

    #[test]
    fn distinct_attempt_cap_and_failed_fuel_admission_never_call_verifier() {
        let _scope = fuel::Scope::enter();
        let mut verifier = StreamVerifier::new(b"fictional card");
        let calls = Cell::new(0usize);
        let verify = |_: &[u8], _: &[u8; 32], _: &[u8; 64]| {
            calls.set(calls.get().saturating_add(1));
            true
        };
        for i in 0..MAX_ATTEMPTS {
            let key = u8::try_from(i).unwrap();
            assert!(verifier.verify_using(0, [key; 32], [2; 64], verify));
        }
        assert!(!verifier.verify_using(0, [200; 32], [2; 64], verify));
        assert_eq!(calls.get(), MAX_ATTEMPTS);
        assert!(fuel::charge(fuel::remaining().saturating_sub(ATTEMPT_UNITS)));
        let mut verifier = StreamVerifier::new(b"another fictional card");
        assert!(!verifier.verify_using(1, [1; 32], [2; 64], verify));
        assert_eq!(calls.get(), MAX_ATTEMPTS);
    }

    #[test]
    fn bundled_signed_card_verifies_over_its_original_prefix() {
        let signed = include_bytes!("../../../samples/gallery/signed_message/signed_message.sbrd");
        assert_eq!(crate::render_doc(signed, 0.0, 0).verified, Some(true));
        let key_id_only = include_bytes!("../../../conformance/valid/signed_qsl.sbrd");
        assert_eq!(crate::render_doc(key_id_only, 0.0, 0).verified, Some(false));
    }

    #[test]
    fn identical_failed_result_cannot_turn_into_success() {
        let mut verifier = StreamVerifier::new(b"fictional drawing");
        assert!(!verifier.verify_using(4, [1; 32], [2; 64], |_, _, _| false));
        assert!(!verifier.verify_using(4, [1; 32], [2; 64], |_, _, _| panic!("failed result should be memoized")));
    }
}
