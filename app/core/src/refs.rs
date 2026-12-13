//! Received SCRIBE content identity and inert REF classifications.
//!
//! Outer admission is not a presentation verdict. It requires positive delivery
//! completeness and validates all carried frames even when a viewer can salvage
//! part of a damaged input. No signature or origin claims confer authority here.


use crate::fuel;
use crate::decode::{stream_inflate_budget, zstd_decode, DICT_V1, MAX_CHUNKS};
use crate::read::{crc16, hex_encode, ReadError, R};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";
const ID_DOMAIN: &[u8] = b"SCRIBE-ID1";
const ID_LENS: [usize; 4] = [4, 5, 6, 8];
const MAX_PRECISE_JSON_INT: u128 = (1 << 53) - 1;

#[derive(Debug, PartialEq, Eq)]
pub struct Reference {
    pub relation: u128,
    pub target: Vec<u8>,
    pub origin: Option<String>,
    pub selector_kind: Option<u8>,
}

impl Reference {
    fn kind(&self) -> &'static str {
        match self.relation {
            0 => "reply",
            1 => "quote",
            2 => "annotate",
            3 => "proposal",
            4 => "ack",
            5 => "forward",
            6 => "root",
            _ => "unknown",
        }
    }

    fn label(&self) -> String {
        match self.kind() {
            "proposal" => "proposed correction".into(),
            "unknown" => format!("reference relation {}", self.relation),
            kind => kind.into(),
        }
    }

    fn to_json(&self) -> Value {
        let relation = if self.relation <= MAX_PRECISE_JSON_INT {
            json!(u64::try_from(self.relation).expect("53-bit relation fits"))
        } else {
            // Preserve extension ordinals past JavaScript's exact integer range.
            json!(self.relation.to_string())
        };
        json!({
            "relation": relation, "target": hex_encode(&self.target),
            "origin": self.origin, "selector_kind": self.selector_kind,
            "kind": self.kind(), "label": self.label(),
        })
    }
}

#[derive(Debug, PartialEq, Eq)]
pub struct ReceiptReferences {
    pub digest: [u8; 32],
    pub carried_caps: u64,
    pub entries: Vec<Reference>,
    pub notices: Vec<&'static str>,
}

impl ReceiptReferences {
    pub fn to_json(&self) -> Value {
        let _scope = fuel::Scope::enter();
        let mut entries = Vec::new();
        let mut notices = self.notices.clone();
        for entry in &self.entries {
            let origin_len = entry.origin.as_deref().map_or(0, str::len);
            if !fuel::charge(32usize.saturating_add(origin_len.saturating_mul(2))) {
                notices.push(fuel::EXHAUSTED);
                break;
            }
            entries.push(entry.to_json());
        }
        // Legacy single-entry REF with a 4-byte target, no origin or selector.
        let mut authoring = [0; 5];
        authoring[1..].copy_from_slice(&self.digest[..4]);
        let reply4 = hex_encode(&authoring);
        authoring[0] = 2 << 5;
        let annotate4 = hex_encode(&authoring);
        let mut output = json!({
            "digest": hex_encode(&self.digest), "id4": hex_encode(&self.digest[..4]),
            "reply4": reply4, "annotate4": annotate4,
            "error": null, "notices": notices,
        });
        if let Some(fields) = output.as_object_mut() {
            fields.insert("entries".into(), Value::Array(entries));
        }
        output
    }
}

fn read_entry(r: &mut R<'_>, prev_origin: Option<&str>) -> Result<Reference, ReadError> {
    let flags = r.u8()?;
    let rel = flags >> 5;
    let relation = if rel == 7 {
        u128::from(r.u()?).checked_add(u128::from(rel)).ok_or_else(|| ReadError("reference timestamp out of range".into()))?
    } else {
        u128::from(rel)
    };
    let len = ID_LENS.get(usize::from((flags >> 3) & 3)).copied().ok_or_else(|| ReadError("invalid reference ID length".into()))?;
    let target = r.raw(len)?.to_vec();
    let origin = if flags & 4 != 0 {
        let n = r.size()?;
        match r.raw(n)? {
            [a, b] => Some(format!("@{:04x}", u16::from_be_bytes([*a, *b]))),
            body if body.len() >= 3 => {
                if !fuel::charge(body.len().saturating_mul(3)) {
                    return Err(ReadError(fuel::EXHAUSTED.into()));
                }
                Some(body.iter().map(|&b| {
                    if b.is_ascii() { char::from(b) } else { '\u{fffd}' }
                }).collect())
            }
            _ => None,
        }
    } else if flags & 1 != 0 {
        if let Some(origin) = prev_origin {
            if !fuel::charge(origin.len()) {
                return Err(ReadError(fuel::EXHAUSTED.into()));
            }
        }
        prev_origin.map(str::to_owned)
    } else {
        None
    };
    let selector_kind = if flags & 2 != 0 {
        let n = r.size()?;
        Some(*r.raw(n)?.first().ok_or_else(|| ReadError("empty REF selector".into()))?)
    } else {
        None
    };
    Ok(Reference { relation, target, origin, selector_kind })
}

fn read_entries(data: &[u8], entries: &mut Vec<Reference>) -> bool {
    let mut r = R::new(data);
    let before = entries.len();
    while r.more() {
        if !fuel::charge(16) { return false; }
        let prev_origin = if entries.len() == before { None }
            else { entries.last().and_then(|entry| entry.origin.as_deref()) };
        let Ok(entry) = read_entry(&mut r, prev_origin) else { return false };
        entries.push(entry);
    }
    true
}

/// Present entries already decoded from a CRC-valid chunk. This preview-only
/// path does not inspect the enclosing transfer and cannot grant identity.
pub(crate) fn reference_notices_hex(encoded: &str) -> Vec<String> {
    let _scope = crate::fuel::Scope::enter();
    if encoded.len() > fuel::MAX_INPUT_BYTES.saturating_mul(2)
        || !fuel::charge(encoded.len()) {
        return vec!["A REF chunk could not be shown.".into()];
    }
    let mut pairs = encoded.as_bytes().chunks_exact(2);
    let data: Option<Vec<_>> = pairs.by_ref().map(|pair| {
        u8::from_str_radix(std::str::from_utf8(pair).ok()?, 16).ok()
    }).collect();
    let Some(data) = data.filter(|_| pairs.remainder().is_empty()) else {
        return vec!["A REF chunk could not be shown.".into()];
    };
    let mut entries = Vec::new();
    let complete = read_entries(&data, &mut entries);
    let mut notices = Vec::new();
    for entry in entries {
        if !fuel::charge(16) {
            notices.push(fuel::EXHAUSTED.into());
            break;
        }
        notices.push(format!("{} #{}", entry.label(), hex_encode(&entry.target)));
    }
    if !complete {
        let notice = if fuel::denied() { fuel::EXHAUSTED }
            else { "An incomplete REF entry was ignored." };
        if !notices.iter().any(|item| item == notice) {
            notices.push(notice.into());
        }
    }
    notices
}

fn inflate_ref(data: &[u8], budget: usize) -> Option<Vec<u8>> {
    let mut r = R::new(data);
    match r.u().ok()? {
        1 => zstd_decode(data.get(r.p..)?, None, budget).ok(),
        2 if r.u().ok()? == 1 => zstd_decode(data.get(r.p..)?, Some(DICT_V1), budget).ok(),
        _ => None,
    }
}

/// Inspect received bytes after the caller confirms delivery is complete. A
/// whole absent chunk is indistinguishable from an omitted chunk on the wire,
/// so transports must never pass `true` for salvage/fragments/partial previews.
/// The digest excludes carried CRC, file magic and capability metadata, but
/// capability bits are still read afresh; this API never grants interpretation.
pub fn inspect(bytes: &[u8], complete: bool) -> Result<ReceiptReferences, ReadError> {
    let _fuel = crate::fuel::Scope::enter();
    if bytes.len() > crate::fuel::MAX_INPUT_BYTES {
        return Err(ReadError("input exceeds the SCRIBE receive limit".into()));
    }
    if !complete {
        return Err(ReadError("partial transfer has no complete-object identity".into()));
    }
    let raw = if bytes.first() == Some(&0x89) {
        bytes.strip_prefix(FILE_MAGIC)
            .ok_or_else(|| ReadError("damaged SCRIBE file magic".into()))?
    } else {
        bytes
    };
    let mut r = R::new(raw);
    let version = r.u8()?;
    let v02 = crate::hdr02::is_v02(version);
    if !v02 && !(1..0x80).contains(&version) {
        return Err(ReadError("invalid SCRIBE version byte".into()));
    }
    let header = crate::hdr02::scan_header(&mut r, version)?;
    if let Some(error) = header.crc_error { return Err(ReadError(error.into())); }
    let carried_caps = header.caps;
    let mut hash = Sha256::new();
    if v02 {
        hash.update(b"SCRIBE-ID2");
    } else {
        hash.update(ID_DOMAIN);
        hash.update([version]);
    }
    hash.update(header.id_bytes);
    let mut framed_refs = Vec::new();
    let mut seen = 0usize;
    while r.more() {
        if seen == MAX_CHUNKS {
            return Err(ReadError("too many chunks for complete message admission".into()));
        }
        seen = seen.saturating_add(1);
        let start = r.p;
        let typ = r.u8()?;
        if !(typ & 0x7f).is_ascii_alphabetic() {
            return Err(ReadError("invalid chunk type".into()));
        }
        let len = r.size()?;
        let data = r.raw(len)?;
        let carried = raw.get(start..r.p).ok_or_else(|| ReadError("invalid chunk frame".into()))?;
        if !crate::fuel::charge(carried.len().saturating_add(carried.len())) {
            return Err(ReadError(crate::fuel::EXHAUSTED.into()));
        }
        if !header.nocrc && crc16(carried).to_be_bytes() != r.raw(2)? {
            return Err(ReadError("chunk CRC failed".into()));
        }
        if typ & 0x7f == b'q' {
            // SPEC 17: q marks one QR sequence fragment. Reassembly removes it.
            return Err(ReadError("QR sequence fragment has no complete-object identity".into()));
        }
        hash.update(carried);
        if typ & 0x7f == b'p' {
            framed_refs.push((typ & 0x80 != 0, data));
        }
    }

    // Classify only after validation of the *entire* object. Reuse the viewer's
    // bounded inflater; unrelated compressed chunks need not be inflated at all.
    let mut entries = Vec::new();
    let mut notices = Vec::new();
    let mut budget = stream_inflate_budget(raw.len());
    for (compressed, data) in framed_refs {
        if !crate::fuel::charge(1) {
            notices.push(crate::fuel::EXHAUSTED.into());
            break;
        }
        let ok = if compressed {
            if let Some(inflated) = inflate_ref(data, budget) {
                budget = budget.saturating_sub(inflated.len());
                read_entries(&inflated, &mut entries)
            } else {
                notices.push("A compressed REF chunk could not be decoded.");
                continue;
            }
        } else {
            read_entries(data, &mut entries)
        };
        if !ok {
            if fuel::denied() {
                notices.push(fuel::EXHAUSTED);
                break;
            }
            notices.push("An incomplete REF entry was ignored.");
        }
    }
    Ok(ReceiptReferences { digest: hash.finalize().into(), carried_caps, entries, notices })
}

pub fn inspection_json(bytes: &[u8], complete: bool) -> Value {
    let _scope = fuel::Scope::enter();
    match inspect(bytes, complete) {
        Ok(info) => info.to_json(),
        Err(err) => json!({
            "digest": null, "id4": null, "reply4": null, "annotate4": null, "entries": [],
            "error": err.to_string(), "notices": [],
        }),
    }
}

fn meta_author(chunks: &[Value]) -> Option<&str> {
    for chunk in chunks.iter().filter(|c| c["type"] == "r") {
        for op in chunk["ops"].as_array()?.iter().filter(|op| op[0] == "META") {
            // META AUTHOR is string key 1, encoded as (1 << 1) | 1.
            for row in op[1].as_array()? {
                if row[0] == 3 {
                    if let Some(author) = row[1].as_str().map(str::trim).filter(|s| !s.is_empty()) {
                        return Some(author);
                    }
                }
            }
        }
    }
    None
}

fn starter_call(chunks: &[Value]) -> Option<String> {
    let reference = chunks.iter().find(|c| c["type"] == "x" && c["ext_id"] == 67)?;
    let call = crate::starter::received_call(reference.pointer("/data/$hex")?.as_str()?)?;
    let call = call.trim();
    (!call.is_empty()).then(|| call.to_owned())
}

fn plain_callsign(sender: &str) -> bool {
    sender.len() >= 3
        && sender.bytes().any(|b| b.is_ascii_digit())
        && sender.bytes().any(|b| b.is_ascii_alphabetic())
        && sender.split('/').all(|part| !part.is_empty() && part.bytes().all(|b| b.is_ascii_alphanumeric()))
}

/// Identify a complete received card and encode a single reply REF entry for it.
pub fn reply_info_json(bytes: &[u8]) -> Value {
    reply_info_with_transport(bytes, None)
}

pub fn reply_info_with_transport(bytes: &[u8], transport_sender: Option<&str>) -> Value {
    let _scope = fuel::Scope::enter();
    let error = |message: String| json!({
        "id": null, "digest": null, "sender": null, "sender_source": null,
        "reply_ref": null, "error": message,
    });
    let info = match inspect(bytes, true) {
        Ok(info) => info,
        Err(err) => return error(err.to_string()),
    };
    let doc = match crate::decode(bytes, crate::Policy::BestEffort) {
        Ok(doc) => doc,
        Err(err) => return error(err.to_string()),
    };
    let Some(chunks) = doc.value.get("chunks").and_then(Value::as_array) else {
        return error("decoded card has no chunk list".into());
    };
    let header_from = doc.value.pointer("/msg/from").and_then(Value::as_str)
        .map(str::trim).filter(|s| !s.is_empty());
    let transport = transport_sender.map(str::trim).filter(|s| !s.is_empty());
    let (sender, source) = if let Some(call) = header_from {
        (Some(call.to_owned()), Some("header"))
    } else if let Some(call) = transport {
        (Some(call.to_ascii_uppercase()), Some("transport"))
    } else if doc.value.get("grammar").and_then(Value::as_u64) != Some(2) {
        // Preserve the original REF origin for alpha cards opened from disk.
        meta_author(chunks).map(|s| (s.to_owned(), "meta"))
            .or_else(|| starter_call(chunks).map(|s| (s, "starter"))).unzip()
    } else {
        (None, None)
    };
    if fuel::denied() || !fuel::charge(sender.as_ref().map_or(0, |s| s.len().saturating_mul(6))) {
        return error(fuel::EXHAUSTED.into());
    }
    let origin = sender.as_deref().filter(|s| plain_callsign(s));
    let id = &info.digest[..4];
    let mut entry = crate::encode::W::new();
    entry.u8(if origin.is_some() { 4 } else { 0 });
    entry.raw(id);
    if let Some(call) = origin {
        entry.u(call.len() as u64);
        entry.raw(call.to_ascii_uppercase().as_bytes());
    }
    json!({
        "id": hex_encode(id), "digest": hex_encode(&info.digest), "sender": sender,
        "sender_source": source, "reply_ref": hex_encode(&entry.b), "error": null,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn push_short_frame(raw: &mut Vec<u8>, typ: u8, body: &[u8]) {
        let start = raw.len();
        raw.extend_from_slice(&[typ, u8::try_from(body.len()).unwrap()]);
        raw.extend_from_slice(body);
        let checksum = crc16(&raw[start..]);
        raw.extend_from_slice(&checksum.to_be_bytes());
    }

    fn add_author(card: &mut Vec<u8>, author: &str) {
        let mut body = crate::encode::W::new();
        body.raw(&[0xa0, 1, 3]); // META with one AUTHOR row
        body.tstr(author);
        push_short_frame(card, b'r', &body.b);
    }

    fn parsed_reply(info: &Value) -> Reference {
        let _scope = fuel::Scope::enter();
        let hex = info["reply_ref"].as_str().unwrap();
        let bytes: Vec<_> = (0..hex.len()).step_by(2)
            .map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap()).collect();
        let mut entries = Vec::new();
        assert!(read_entries(&bytes, &mut entries));
        assert_eq!(entries.len(), 1);
        entries.pop().unwrap()
    }

    #[test]
    fn reply_to_meta_author() {
        let mut card = vec![1, 0, 1];
        add_author(&mut card, " K2XYZ ");
        let info = reply_info_json(&card);
        let inspection = inspection_json(&card, true);
        assert_eq!(info["error"], Value::Null);
        assert_eq!(info["id"], inspection["id4"]);
        assert_eq!(info["digest"], inspection["digest"]);
        assert_eq!(info["sender"], "K2XYZ");
        assert_eq!(info["sender_source"], "meta");
        let entry = parsed_reply(&info);
        assert_eq!(entry.relation, 0);
        assert_eq!(hex_encode(&entry.target), info["id"]);
        assert_eq!(entry.origin.as_deref(), Some("K2XYZ"));
        assert_eq!(entry.selector_kind, None);
    }

    #[test]
    fn reply_to_starter_with_meta_fallback_precedence() {
        let authored = crate::starter::card(&json!({
            "template": 1, "slots": {"call": "W1AW"}, "by_ref": true,
        })).unwrap();
        let reference = crate::decode(&authored, crate::Policy::Reject).unwrap().value["chunks"][0].clone();
        // META and starter slots are sender fallbacks for alpha receipts.
        let mut card = crate::encode_doc(&json!({
            "form": "file", "version": 1, "libset": 1, "chunks": [reference],
        })).unwrap();
        let info = reply_info_json(&card);
        assert_eq!(info["sender"], "W1AW");
        assert_eq!(info["sender_source"], "starter");
        assert_eq!(parsed_reply(&info).origin.as_deref(), Some("W1AW"));
        add_author(&mut card, "   ");
        assert_eq!(reply_info_json(&card)["sender"], "W1AW");
        add_author(&mut card, "k2xyz/p");
        let info = reply_info_json(&card);
        assert_eq!(info["sender"], "k2xyz/p");
        assert_eq!(info["sender_source"], "meta");
        assert_eq!(parsed_reply(&info).origin.as_deref(), Some("K2XYZ/P"));
    }

    #[test]
    fn reply_to_legacy_starter_reference() {
        let mut payload = vec![0, 1, 1, 1, 12];
        payload.extend_from_slice(b"N0CALL");
        let doc = json!({
            "version": 1, "libset": 1, "caps": 0,
            "chunks": [{"type": "x", "ext_id": 67, "data": {"$hex": hex_encode(&payload)}}]
        });
        let card = crate::encode_doc(&doc).unwrap();
        let info = reply_info_json(&card);
        assert_eq!(info["sender"], "N0CALL");
        assert_eq!(info["sender_source"], "starter");
        assert_eq!(parsed_reply(&info).origin.as_deref(), Some("N0CALL"));
    }

    #[test]
    fn reply_without_origin_matches_reply4() {
        let mut card = vec![1, 0, 1];
        push_short_frame(&mut card, b'H', &[32, 24, 2]);
        let info = reply_info_json(&card);
        assert!(info["sender"].is_null() && info["sender_source"].is_null());
        assert_eq!(parsed_reply(&info).origin, None);
        assert_eq!(info["reply_ref"], inspection_json(&card, true)["reply4"]);
        add_author(&mut card, "Field Day Club");
        let info = reply_info_json(&card);
        assert_eq!(info["sender"], "Field Day Club");
        assert_eq!(info["reply_ref"], inspection_json(&card, true)["reply4"]);
    }

    #[test]
    fn transport_origin_uses_received_identity_and_defers_to_header_from() {
        for (msg, sender, source) in [
            (json!({"to": [{"cq": null}]}), "W1AW", "transport"),
            (json!({"from": "K2XYZ"}), "K2XYZ", "header"),
        ] {
            let bytes = crate::encode_doc(&json!({
                "form": "file", "grammar": 2, "version": 2, "msg": msg, "chunks": [],
            })).unwrap();
            let info = reply_info_with_transport(&bytes, Some(" w1aw "));
            let entry = parsed_reply(&info);
            assert_eq!(info["sender"], sender);
            assert_eq!(info["sender_source"], source);
            assert_eq!(entry.origin.as_deref(), Some(sender));
            assert_eq!(hex_encode(&entry.target), inspection_json(&bytes, true)["id4"]);
        }
    }

    #[test]
    fn reply_to_truncated_card_returns_only_error() {
        let card = [1, 0, 1, b'H', 3, 32];
        let error = inspection_json(&card, true)["error"].clone();
        assert!(error.is_string());
        assert_eq!(reply_info_json(&card), json!({
            "id": null, "digest": null, "sender": null, "sender_source": null,
            "reply_ref": null, "error": error,
        }));
    }

    #[test]
    fn received_ref_origin_reuse_is_debited_before_copying() {
        let _scope = fuel::Scope::enter();
        let first = [4, 1, 2, 3, 4, 5, b'N', b'0', b'S', b'I', b'M'];
        let mut entries = Vec::new();
        assert!(read_entries(&first, &mut entries));
        assert_eq!(entries.first().and_then(|r| r.origin.as_deref()), Some("N0SIM"));
        // An ordinary reply with previous-origin inheritance, under a small
        // budget; leave enough for framing but not the inherited text copy.
        let reused = [1, 5, 6, 7, 8];
        assert!(fuel::charge(fuel::remaining().saturating_sub(9)));
        let error = read_entry(&mut R::new(&reused), Some("N0SIM")).unwrap_err();
        assert_eq!(error.0, fuel::EXHAUSTED);
    }

    #[test]
    fn all_refs_even_in_compressed_chunks_and_after_unknown_chunks() {
        let mut raw = vec![1, 0, 1];
        push_short_frame(&mut raw, b'p', &[0, 1, 2, 3, 4, 0x60, 5, 6, 7, 8]);
        push_short_frame(&mut raw, b'Z', b"optional preview may differ");
        let refs = [0x40, 7, 8, 9, 10, 0x60, 11, 12, 13, 14];
        // A tiny single-segment zstd frame with one final raw block.
        let mut compressed = vec![1, 0x28, 0xb5, 0x2f, 0xfd, 0x20, 10, 81, 0, 0];
        compressed.extend_from_slice(&refs);
        push_short_frame(&mut raw, b'p' | 0x80, &compressed);
        let result = inspect(&raw, true).unwrap();
        assert!(result.notices.is_empty());
        assert_eq!(result.entries.iter().map(Reference::kind).collect::<Vec<_>>(),
                   ["reply", "proposal", "annotate", "proposal"]);
        assert_eq!(result.entries[3].target, [11, 12, 13, 14]);
        let body = result.to_json();
        let id4 = body["id4"].as_str().unwrap();
        assert_eq!(body["reply4"], format!("00{id4}"));
        assert_eq!(body["annotate4"], format!("40{id4}"));
        assert!(inspection_json(&raw, false)["digest"].is_null());
    }

    #[test]
    fn view_labels_all_proposals_without_applying_any() {
        let mut raw = vec![1, 0, 1];
        push_short_frame(&mut raw, b'H', &[32, 24, 2]);
        let original = crate::render_doc(&raw, 0.0, 0);
        push_short_frame(&mut raw, b'p', &[0, 1, 2, 3, 4, 0x60, 5, 6, 7, 8]);
        push_short_frame(&mut raw, b'p', &[0x60, 9, 10, 11, 12]);
        let with_proposals = crate::render_doc(&raw, 0.0, 0);
        assert_eq!(with_proposals.svg, original.svg);
        assert!(with_proposals.notices.contains(&"reply #01020304".into()));
        assert!(with_proposals.notices.contains(&"proposed correction #05060708".into()));
        assert!(with_proposals.notices.contains(&"proposed correction #090a0b0c".into()));
    }

    #[test]
    fn qr_sequence_marker_is_not_admitted_even_if_part_frames_are_intact() {
        let mut raw = vec![1, 0, 1];
        push_short_frame(&mut raw, b'H', &[32, 24, 2]);
        push_short_frame(&mut raw, b'q', &[1, 2, 0x12, 0x34]);
        let result = inspection_json(&raw, true);
        assert!(result["digest"].is_null());
        assert!(result["reply4"].is_null());
        assert!(result["annotate4"].is_null());
    }

    #[test]
    fn malformed_inner_reference_does_not_invent_an_entry() {
        let mut raw = vec![1, 0, 1];
        push_short_frame(&mut raw, b'p', &[0x60, 1, 2, 3, 4, 0]);
        push_short_frame(&mut raw, b'p', &[0x60, 5, 6, 7, 8]);
        let result = inspect(&raw, true).unwrap();
        assert_eq!(result.entries.len(), 2);
        assert_eq!(result.entries[1].target, [5, 6, 7, 8]);
        assert_eq!(result.notices.len(), 1);
    }
}
