use ed25519_dalek::{Keypair, PublicKey, SecretKey, Signer};
use scribe_core::{
    decode, encode_doc, render_doc_with_trusted_keys, sig, Policy, SignatureStatus::*,
    TrustedKeyMap,
};
use serde_json::{json, Value};

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

#[test]
fn coverage_identity_and_short_key_resolution() {
    let file = include_bytes!("../../../docs/media/readme-v2/signed.sbrd");
    let stream = file.strip_prefix(b"\x89SCRB\r\n\x1a").unwrap();
    let offset = sig::r_chunk_starts(stream).pop().unwrap();
    let prefix = &stream[..offset];
    let mut model = decode(stream, Policy::BestEffort).unwrap().value;
    let record = model["chunks"].as_array_mut().unwrap().last_mut().unwrap();
    let mut renamed = record["ops"][0].clone();
    renamed[2] = json!("W1AW");
    let document = |ops: Vec<Value>| {
        let mut model = model.clone();
        let record = model["chunks"].as_array_mut().unwrap().last_mut().unwrap();
        record["cmode"] = json!(0);
        record["ops"] = json!(ops);
        let encoded = encode_doc(&model).unwrap();
        let offset = sig::r_chunk_starts(&encoded).pop().unwrap();
        [prefix, &encoded[offset..]].concat()
    };
    let empty = TrustedKeyMap::new();
    let view =
        |bytes: &[u8], keys: &TrustedKeyMap| render_doc_with_trusted_keys(bytes, 0.0, 0, keys);
    assert!(view(prefix, &empty).signature.is_none());
    assert_eq!(
        view(&document(vec![renamed]), &empty)
            .signature
            .unwrap()
            .status,
        DemoKey
    );
    let secret = SecretKey::from_bytes(&[23; 32]).unwrap();
    let public = PublicKey::from(&secret);
    let key = Keypair { public, secret };
    let signed = key.sign(prefix);
    let op = json!(["SIG", 1, "W1AW", {"$hex":hex(public.as_bytes())}, {"$hex":hex(&signed.to_bytes())}]);
    let full = document(vec![op.clone()]);
    let pins = TrustedKeyMap::from([(" w1aw ".into(), public.to_bytes())]);
    let other = TrustedKeyMap::from([("W1AW".into(), [7; 32])]);
    assert_eq!(view(&full, &empty).signature.unwrap().status, UnknownKey);
    assert_eq!(view(&full, &pins).verified, Some(true));
    assert_eq!(view(&full, &other).signature.unwrap().status, KeyMismatch);
    // Encode the SIG payload as a single-segment zstd frame with one raw block.
    let payload = &full[prefix.len() + 2..full.len() - 2];
    assert_eq!(usize::from(full[prefix.len() + 1]), payload.len());
    let mut frame = vec![0x28, 0xb5, 0x2f, 0xfd, 0x20, payload.len() as u8];
    let block_header = ((payload.len() as u32) << 3) | 1;
    frame.extend(&block_header.to_le_bytes()[..3]);
    frame.extend(payload);
    for suffix in [&[][..], b"junk", &frame] {
        let len = 1 + frame.len() + suffix.len();
        let mut chunk = vec![b'r' | 0x80];
        if len >= 128 {
            chunk.extend([(len as u8) | 0x80, (len >> 7) as u8]);
        } else {
            chunk.push(len as u8);
        }
        chunk.push(1);
        chunk.extend(&frame);
        chunk.extend(suffix);
        chunk.extend(scribe_core::read::crc16(&chunk).to_be_bytes());
        let received = view(&[prefix, &chunk].concat(), &pins);
        if suffix.is_empty() {
            assert_eq!(received.verified, Some(true));
        } else {
            assert_ne!(received.verified, Some(true));
            assert!(received.signature.is_none_or(|info| !info.intact));
        }
    }
    let mut compact = op.clone();
    compact[3] = json!({"$hex":hex(&sig::key_id(public.as_bytes()))});
    let compact = document(vec![compact]);
    assert_eq!(view(&compact, &pins).signature.unwrap().status, Verified);
    assert_eq!(
        view(&compact, &other).signature.unwrap().status,
        KeyMismatch
    );
    assert_eq!(view(&compact, &empty).signature.unwrap().status, Invalid);
    let mixed = document(vec![
        op.clone(),
        json!(["WPT", 1, 2, 3, null, null, 0, "point", ""]),
    ]);
    let mut closing = op.clone();
    closing[4] = json!({"$hex":hex(&key.sign(&mixed).to_bytes())});
    let suffix = document(vec![closing]);
    let superseded = [&mixed[..], &suffix[prefix.len()..]].concat();
    assert_eq!(view(&superseded, &pins).verified, Some(true));

    let mut unsupported = op.clone();
    unsupported[1] = json!(2);
    assert_eq!(
        view(&document(vec![unsupported, op.clone()]), &pins)
            .signature
            .unwrap()
            .status,
        Invalid
    );

    let mut trailing = full;
    let mut drawing = vec![b'D', 0];
    drawing.extend(scribe_core::read::crc16(&drawing).to_be_bytes());
    trailing.extend(drawing);
    for bytes in [mixed, trailing] {
        let info = view(&bytes, &pins).signature.unwrap();
        assert_eq!(info.status, Partial);
        assert!(!info.full_coverage && !info.intact);
    }
    let mut bad = op.clone();
    bad[4] = json!({"$hex":hex(&[0;64])});
    assert_eq!(
        view(&document(vec![bad, op]), &pins)
            .signature
            .unwrap()
            .status,
        Invalid
    );
}
