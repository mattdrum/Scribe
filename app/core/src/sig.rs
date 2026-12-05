#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Ed25519 signatures over the bytes that precede the `r` chunk holding the SIG record.
//! A 32-byte key in the record is checked directly. An 8-byte key id cannot be checked
//! without the signer's key, so that record stays unverified.


use crate::read::R;
use ed25519_dalek::{PublicKey, Signature, Verifier};
use sha2::{Digest, Sha256};

const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";

/// Offsets, into the stream form (no file magic), of each uncompressed `r` chunk.
pub fn r_chunk_starts(data: &[u8]) -> Vec<usize> {
    let _scope = crate::fuel::Scope::enter();
    if data.len() > crate::fuel::MAX_INPUT_BYTES { return Vec::new(); }
    let body = data.strip_prefix(FILE_MAGIC).unwrap_or(data);
    let mut r = R::new(body);
    if r.u8().is_err() || r.u().is_err() {
        return vec![];
    }
    let Ok(libset) = r.u() else { return vec![] };
    if libset == 0 {
        let Ok(n) = r.size() else { return vec![] };
        for _ in 0..n {
            if r.u().is_err() || r.u().is_err() || r.raw(2).is_err() {
                return vec![];
            }
        }
    }
    let mut starts = Vec::new();
    while r.more() {
        let start = r.p;
        let Ok(typ) = r.u8() else { break };
        let Ok(n) = r.size() else { break };
        if r.raw(n).is_err() || r.raw(2).is_err() {
            break;
        }
        if typ == b'r' {
            starts.push(start);
        }
    }
    starts
}

pub fn key_id(pub_key: &[u8]) -> [u8; 8] {
    let d = Sha256::digest(pub_key);
    let mut id = [0u8; 8];
    for (byte, hash) in id.iter_mut().zip(d.iter()) { *byte = *hash; }
    id
}

/// `message` is every stream byte before the chunk. `key` is 32 bytes or an 8-byte id.
pub fn verify(message: &[u8], key: &[u8], sig: &[u8]) -> bool {
    if key.len() != 32 || sig.len() != 64 {
        return false;
    }
    let mut kb = [0u8; 32];
    kb.copy_from_slice(key);
    let mut sb = [0u8; 64];
    sb.copy_from_slice(sig);
    let Ok(vk) = PublicKey::from_bytes(&kb) else { return false };
    let Ok(signature) = Signature::from_bytes(&sb) else { return false };
    vk.verify(message, &signature).is_ok()
}
