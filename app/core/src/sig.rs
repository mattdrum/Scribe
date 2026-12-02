//! Ed25519 signatures over the bytes that precede the `r` chunk holding the SIG record.
//! A 32-byte key in the record is checked directly. An 8-byte key id cannot be checked
//! without the signer's key, so that record stays unverified.

use crate::read::R;
use ed25519_dalek::{PublicKey, Signature, Verifier};
use sha2::{Digest, Sha256};

const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";

/// Offsets, into the stream form (no file magic), of each uncompressed `r` chunk.
pub fn r_chunk_starts(data: &[u8]) -> Vec<usize> {
    let body = if data.len() >= FILE_MAGIC.len() && &data[..FILE_MAGIC.len()] == FILE_MAGIC {
        &data[FILE_MAGIC.len()..]
    } else {
        data
    };
    let mut r = R::new(body);
    if r.u8().is_err() {
        return vec![];
    }
    if r.u().is_err() || r.u().is_err() {
        return vec![];
    }
    // libset was consumed. Re-read is impossible; the header is version, caps, libset.
    // When libset is 0 the header continues with a library list. Recover by restarting.
    let mut r = R::new(body);
    let _ = r.u8();
    let _ = r.u();
    let libset = r.u().unwrap_or(1);
    if libset == 0 {
        let n = r.u().unwrap_or(0);
        for _ in 0..n {
            let _ = r.u();
            let _ = r.u();
            let _ = r.raw(2);
        }
    }
    let mut starts = Vec::new();
    while r.more() {
        let start = r.p;
        let Ok(typ) = r.u8() else { break };
        let Ok(n) = r.u() else { break };
        if r.raw(n as usize).is_err() || r.raw(2).is_err() {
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
    id.copy_from_slice(&d[..8]);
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
