//! Stream framing shared by the decoder and receipt scanners. The message
//! block is bounded separately, so a bad entry cannot consume a chunk.
use crate::decode::{read_ops, SkippedOps, MAX_TABLE_WORK};
use crate::encode::{parse_hex, write_palette, W};
use crate::read::{crc16, hex_encode, ReadError, R};
use serde_json::{json, Map, Value};

pub(crate) const GRAMMAR: u8 = 2;
pub(crate) const MSG: u8 = 0x08;
pub(crate) const NOCRC: u8 = 0x10;
pub(crate) const LIBSET: u8 = 0x20;
pub(crate) const CANVAS: u8 = 0x40;
pub(crate) const LITE: u8 = 0x80;
pub(crate) const DEFAULT_LIBSET: u64 = 1;
pub(crate) const DAMAGED: &str = "message header damaged";
const MAX_HEADER: usize = 2048;
const MAX_TO: usize = 64;

pub(crate) fn is_v02(byte: u8) -> bool {
    byte & 7 == GRAMMAR
}

fn has_header_crc(flags: u8) -> bool {
    flags & (MSG | CANVAS) != 0 && flags & NOCRC == 0
}

pub(crate) struct Header<'a> {
    pub caps: u64,
    pub libset: u64,
    pub canvas: Option<Value>,
    pub entries: Option<&'a [u8]>,
    pub crc_error: Option<&'static str>,
    pub nocrc: bool,
    pub id_bytes: &'a [u8],
}

/// Advance a stream cursor past the complete header and report whether chunks carry CRCs.
pub fn skip_stream_header(r: &mut R) -> Result<bool, ReadError> {
    let byte = r.u8()?;
    Ok(!scan_header(r, byte)?.nocrc)
}

pub(crate) fn scan_header<'a>(r: &mut R<'a>, byte: u8) -> Result<Header<'a>, ReadError> {
    let mut table_work = MAX_TABLE_WORK;
    read_header(r, byte, |_, _, _| Ok(()), &mut SkippedOps::default(), &mut table_work)
}

/// The cursor starts immediately after byte 0, relative to the stream (no magic).
pub(crate) fn read_header<'a>(
    r: &mut R<'a>,
    byte: u8,
    mut library: impl FnMut(u64, u64, &[u8]) -> Result<(), ReadError>,
    skipped: &mut SkippedOps,
    table_work: &mut usize,
) -> Result<Header<'a>, ReadError> {
    let flags = if is_v02(byte) { byte } else { 0 };
    let caps = r.u()?;
    let start = r.p;
    let libset = if flags == 0 || flags & LIBSET != 0 {
        r.u()?
    } else {
        DEFAULT_LIBSET
    };
    if libset == 0 {
        let count = r.size()?;
        if count > r.end.saturating_sub(r.p) / 4 {
            return Err(ReadError("short library list".into()));
        }
        for _ in 0..count {
            library(r.u()?, r.u()?, r.raw(2)?)?;
        }
    }
    let canvas = if flags & CANVAS != 0 {
        let (w, h, bg, npal) = (r.u()?, r.u()?, r.u()?, r.u()?);
        if npal > r.end.saturating_sub(r.p) as u64 {
            return Err(ReadError("read past end".into()));
        }
        let count = usize::try_from(npal).map_err(|_| ReadError("read past end".into()))?;
        // Admit the retained op list before materializing it, including during header scans.
        if !crate::fuel::charge(count.saturating_mul(64)) {
            return Err(ReadError(crate::fuel::EXHAUSTED.into()));
        }
        let ops = read_ops(r, r.end, GRAMMAR, skipped, table_work, Some(count))?;
        Some(Value::Object(Map::from_iter([
            ("w".into(), w.into()), ("h".into(), h.into()), ("bg".into(), bg.into()),
            ("npal".into(), npal.into()), ("ops".into(), Value::Array(ops)),
        ])))
    } else {
        None
    };
    let entries = if flags & MSG != 0 {
        let n = r.size().map_err(|_| ReadError(DAMAGED.into()))?;
        if n > MAX_HEADER {
            return Err(ReadError(DAMAGED.into()));
        }
        Some(r.raw(n).map_err(|_| ReadError(DAMAGED.into()))?)
    } else {
        None
    };
    let end = r.p;
    let nocrc = flags & NOCRC != 0;
    let crc_error = if has_header_crc(flags) {
        let error = if entries.is_some() { DAMAGED } else { "stream header damaged" };
        let covered = r.b.get(..end).ok_or_else(|| ReadError(error.into()))?;
        let check = r.raw(2).map_err(|_| ReadError(error.into()))?;
        if !crate::fuel::charge(covered.len()) {
            return Err(ReadError(crate::fuel::EXHAUSTED.into()));
        }
        (crc16(covered).to_be_bytes() != check).then_some(error)
    } else {
        None
    };
    let id_bytes =
        r.b.get(start..end)
            .ok_or_else(|| ReadError(DAMAGED.into()))?;
    Ok(Header {
        caps,
        libset,
        canvas,
        entries,
        crc_error,
        nocrc,
        id_bytes,
    })
}

const ALPHABET: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 /-";

fn pack_text(w: &mut W, text: &str) -> Result<(), String> {
    if text.len() > MAX_HEADER {
        return Err(DAMAGED.into());
    }
    w.u(text.len() as u64);
    for group in text.as_bytes().chunks(3) {
        let mut v = 0u16;
        for b in group.iter().copied().chain(std::iter::repeat(b' ')).take(3) {
            let digit = ALPHABET
                .iter()
                .position(|c| *c == b.to_ascii_uppercase())
                .ok_or("invalid base-40 character")?;
            v = v
                .checked_mul(40)
                .and_then(|n| n.checked_add(u16::try_from(digit).ok()?))
                .ok_or("base-40 overflow")?;
        }
        w.raw(&v.to_be_bytes());
    }
    Ok(())
}

fn unpack_text(n: usize, data: &[u8]) -> Option<String> {
    let mut s = String::new();
    for &[a, b] in data.as_chunks::<2>().0 {
        let v = u16::from_be_bytes([a, b]);
        for digit in [v / 1600, v / 40 % 40, v % 40] {
            let ch = ALPHABET.get(usize::from(digit))?;
            if s.len() < n {
                s.push(char::from(*ch));
            }
        }
    }
    Some(s)
}

// Most-significant field first. The two-character form uses the otherwise
// unused tail of the four-character word.
const GRID: [(u8, u8); 6] = [
    (b'A', 18),
    (b'A', 18),
    (b'0', 10),
    (b'0', 10),
    (b'a', 24),
    (b'a', 24),
];

fn pack_grid(s: &str) -> Option<u32> {
    if !matches!(s.len(), 2 | 4 | 6) {
        return None;
    }
    let mut v = 0u32;
    for (b, (base, radix)) in s.bytes().zip(GRID) {
        let digit = b
            .to_ascii_uppercase()
            .checked_sub(base.to_ascii_uppercase())?;
        if digit >= radix {
            return None;
        }
        v = v
            .checked_mul(u32::from(radix))?
            .checked_add(u32::from(digit))?;
    }
    if s.len() == 2 {
        v.checked_add(32400)
    } else {
        Some(v)
    }
}

fn unpack_grid(mut v: u32, long: bool) -> Option<String> {
    let size = if long {
        6
    } else if v >= 32400 {
        v = v.checked_sub(32400)?;
        2
    } else {
        4
    };
    let mut letters = Vec::new();
    for &(base, radix) in GRID.get(..size)?.iter().rev() {
        let radix = u32::from(radix);
        letters.push(base.checked_add(u8::try_from(v.checked_rem(radix)?).ok()?)?);
        v = v.checked_div(radix)?;
    }
    letters.reverse();
    (v == 0).then(|| letters.into_iter().map(char::from).collect())
}

const TARGETS: [&str; 63] = [
    "NA", "SA", "EU", "AF", "AS", "OC", "AN", "AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DC", "DE",
    "FL", "GA", "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA", "MD", "ME", "MI", "MN", "MO",
    "MS", "MT", "NC", "ND", "NE", "NH", "NJ", "NM", "NV", "NY", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY", "US-AS", "US-GU", "US-MP", "US-PR",
    "US-VI",
];

fn cq_value(n: u8) -> Value {
    match n {
        0 => json!("DX"),
        1..=40 => json!(format!("Z{n}")),
        _ => TARGETS
            .get(usize::from(n).saturating_sub(41))
            .map_or_else(|| json!({"raw":n}), |s| json!(s)),
    }
}

fn cq_number(v: &Value) -> Option<u8> {
    if let Some(n) = v.get("raw") {
        return u8::try_from(n.as_u64()?).ok();
    }
    let s = v.as_str()?.to_ascii_uppercase();
    if s == "DX" {
        return Some(0);
    }
    if let Some(zone) = s.strip_prefix('Z') {
        return zone.parse::<u8>().ok().filter(|n| (1..=40).contains(n));
    }
    let name = match s.as_str() {
        "GU" => "US-GU",
        "MP" => "US-MP",
        "PR" => "US-PR",
        "VI" => "US-VI",
        s => s,
    };
    u8::try_from(TARGETS.iter().position(|s| *s == name)?)
        .ok()?
        .checked_add(41)
}

/// For raw entries hex covers the entire framed body following the tag,
/// including the count or length, so even an opaque base-40 entry is reversible.
fn entry_body<'a>(r: &mut R<'a>, tag: u64) -> Result<(usize, &'a [u8]), ReadError> {
    let mut chars = 0;
    let len = match tag {
        0..=7 => 0,
        8..=15 => 1,
        16..=23 => 2,
        24..=31 => 4,
        32..=47 => {
            chars = r.size()?;
            chars
                .div_ceil(3)
                .checked_mul(2)
                .ok_or_else(|| ReadError(DAMAGED.into()))?
        }
        _ => r.size()?,
    };
    Ok((chars, r.raw(len)?))
}

fn role(tag: u64) -> Option<&'static str> {
    Some(match tag {
        0 | 1 | 9 | 16 | 24 | 32 | 33 | 51 => "to",
        8 => "priority",
        17 | 25 | 50 => "loc",
        26 => "time",
        34 => "from",
        35 => "callsign",
        48 => "subject",
        49 => "message",
        _ => return None,
    })
}

fn entry_value(tag: u64, chars: usize, body: &[u8]) -> Option<Value> {
    let grid = |long| {
        unpack_grid(
            if long {
                u32::from_be_bytes(body.try_into().ok()?)
            } else {
                u32::from(u16::from_be_bytes(body.try_into().ok()?))
            },
            long,
        )
    };
    Some(match tag {
        0 => json!({"cq":null}),
        1 => json!({"everyone":true}),
        8 => json!(body.first()?),
        9 => json!({"cq":cq_value(*body.first()?)}),
        16 | 24 => json!({"cq_grid":grid(tag==24)?}),
        17 | 25 => json!({"grid":grid(tag==25)?}),
        26 => json!(u32::from_be_bytes(body.try_into().ok()?)),
        32 => json!({"call":unpack_text(chars,body)?}),
        33 => json!({"group":unpack_text(chars,body)?}),
        34 | 35 => json!(unpack_text(chars, body)?),
        48 | 49 => json!(std::str::from_utf8(body).ok()?),
        50 => {
            let mut r = R::new(body);
            let lat = r.s().ok()?;
            let lon = r.s().ok()?;
            if r.more() {
                return None;
            }
            json!({"lat_e5":lat,"lon_e5":lon,"lat":lat as f64 / 1e5,"lon":lon as f64 / 1e5})
        }
        51 => json!({"group":std::str::from_utf8(body).ok()?}),
        _ => return None,
    })
}

pub(crate) fn decode_message(data: &[u8], notices: &mut Vec<String>) -> Result<Value, ReadError> {
    let mut r = R::new(data);
    let mut msg = Map::new();
    let mut to = Vec::new();
    let mut unknown = Vec::new();
    let mut seen = std::collections::HashSet::new();
    let mut n_to = 0usize;
    while r.more() {
        let tag = r.u()?;
        let start = r.p;
        let (chars, body) = entry_body(&mut r, tag)?;
        if !crate::fuel::charge(32usize.saturating_add(body.len().saturating_mul(2))) {
            return Err(ReadError(crate::fuel::EXHAUSTED.into()));
        }
        let key = role(tag);
        if key == Some("to") {
            n_to = n_to.saturating_add(1);
            if n_to > MAX_TO {
                if n_to == MAX_TO + 1 {
                    notices.push("extra To entries ignored".into());
                }
                continue;
            }
        } else if let Some(key) = key {
            if !seen.insert(key) {
                notices.push(format!("duplicate {key} ignored"));
                continue;
            }
        }
        if let Some((key, v)) = key.zip(entry_value(tag, chars, body)) {
            if key == "to" {
                to.push(v);
            } else {
                msg.insert(key.into(), v);
            }
        } else {
            if key.is_some() {
                notices.push(format!("invalid message header tag {tag} kept raw"));
            }
            let raw = data
                .get(start..r.p)
                .ok_or_else(|| ReadError(DAMAGED.into()))?;
            unknown.push(json!({"tag":tag,"hex":hex_encode(raw)}));
        }
    }
    if !to.is_empty() {
        msg.insert("to".into(), Value::Array(to));
    }
    if !unknown.is_empty() {
        msg.insert("unknown".into(), Value::Array(unknown));
    }
    Ok(Value::Object(msg))
}

fn text(v: &Value) -> Result<&str, String> {
    v.as_str()
        .ok_or_else(|| "expected message header string".into())
}

fn write_bytes(w: &mut W, tag: u8, data: &[u8]) -> Result<(), String> {
    if data.len() > MAX_HEADER {
        return Err(DAMAGED.into());
    }
    w.u8(tag);
    w.u(data.len() as u64);
    w.raw(data);
    Ok(())
}

fn write_grid(w: &mut W, v: &Value, location: bool) -> Result<(), String> {
    let s = text(v)?;
    let n = pack_grid(s).ok_or("invalid grid")?;
    if s.len() == 6 {
        w.u8(if location { 25 } else { 24 });
        w.raw(&n.to_be_bytes());
    } else {
        w.u8(if location { 17 } else { 16 });
        w.raw(&u16::try_from(n).map_err(|_| "invalid grid")?.to_be_bytes());
    }
    Ok(())
}

fn write_to(w: &mut W, v: &Value) -> Result<(), String> {
    if let Some(cq) = v.get("cq") {
        if cq.is_null() {
            w.u8(0);
        } else {
            w.raw(&[9, cq_number(cq).ok_or("invalid CQ target")?]);
        }
    } else if v["everyone"] == true {
        w.u8(1);
    } else if let Some(grid) = v.get("cq_grid") {
        write_grid(w, grid, false)?;
    } else if let Some(call) = v.get("call") {
        w.u8(32);
        pack_text(w, text(call)?)?;
    } else if let Some(group) = v.get("group") {
        let s = text(group)?;
        if s.is_empty() || s.starts_with('@') {
            return Err("expected group without @".into());
        }
        if s.len() <= 12 && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-') {
            w.u8(33);
            pack_text(w, s)?;
        } else {
            write_bytes(w, 51, s.as_bytes())?;
        }
    } else {
        return Err("invalid To entry".into());
    }
    Ok(())
}

fn coord(loc: &Value, key: &str, fixed: &str) -> Result<i64, String> {
    if let Some(n) = loc.get(fixed) {
        return n.as_i64().ok_or_else(|| "invalid fixed coordinate".into());
    }
    let n = loc[key].as_f64().ok_or("missing coordinate")? * 1e5;
    crate::casts::render_grid(n).ok_or_else(|| "coordinate out of range".into())
}

fn encode_message(msg: &Value) -> Result<Vec<u8>, String> {
    let m = msg.as_object().ok_or("expected message header object")?;
    let mut w = W::new();
    if let Some(to) = m.get("to") {
        let entries = to.as_array().ok_or("expected To list")?;
        if entries.len() > MAX_TO {
            return Err("too many To entries".into());
        }
        for v in entries {
            write_to(&mut w, v)?;
            if w.b.len() > MAX_HEADER {
                return Err(DAMAGED.into());
            }
        }
    }
    if let Some(v) = m.get("priority") {
        w.raw(&[
            8,
            u8::try_from(v.as_u64().ok_or("invalid priority")?).map_err(|_| "invalid priority")?,
        ]);
    }
    for (key, tag) in [("from", 34), ("callsign", 35)] {
        if let Some(v) = m.get(key) {
            w.u8(tag);
            pack_text(&mut w, text(v)?)?;
        }
    }
    if let Some(v) = m.get("time") {
        w.u8(26);
        w.raw(
            &u32::try_from(v.as_u64().ok_or("invalid time")?)
                .map_err(|_| "invalid time")?
                .to_be_bytes(),
        );
    }
    for (key, tag) in [("subject", 48), ("message", 49)] {
        if let Some(v) = m.get(key) {
            write_bytes(&mut w, tag, text(v)?.as_bytes())?;
        }
    }
    if let Some(loc) = m.get("loc") {
        if let Some(grid) = loc.get("grid") {
            write_grid(&mut w, grid, true)?;
        } else {
            let mut xy = W::new();
            xy.s(coord(loc, "lat", "lat_e5")?);
            xy.s(coord(loc, "lon", "lon_e5")?);
            write_bytes(&mut w, 50, &xy.b)?;
        }
    }
    if let Some(raw) = m.get("unknown") {
        for e in raw.as_array().ok_or("expected unknown entry list")? {
            let tag = e["tag"].as_u64().ok_or("invalid raw tag")?;
            let hex = text(&e["hex"])?;
            if hex.len() > MAX_HEADER * 2 {
                return Err(DAMAGED.into());
            }
            let data = parse_hex(hex)?;
            let mut r = R::new(&data);
            entry_body(&mut r, tag).map_err(|_| "invalid raw entry")?;
            if r.more() {
                return Err("invalid raw entry".into());
            }
            w.u(tag);
            w.raw(&data);
            if w.b.len() > MAX_HEADER {
                return Err(DAMAGED.into());
            }
        }
    }
    if w.b.len() > MAX_HEADER {
        return Err(DAMAGED.into());
    }
    Ok(w.b)
}

pub(crate) fn write_header(
    w: &mut W,
    doc: &Value,
    caps: u64,
    libset: u64,
    canvas: Option<&Value>,
    nocrc: bool,
) -> Result<(), String> {
    let start = w.b.len();
    let msg = doc.get("msg");
    let mut byte = GRAMMAR;
    if msg.is_some() {
        byte |= MSG;
    }
    if nocrc {
        byte |= NOCRC;
    }
    if libset != DEFAULT_LIBSET {
        byte |= LIBSET;
    }
    if canvas.is_some() {
        byte |= CANVAS;
    }
    if doc["lite"] == true {
        byte |= LITE;
    }
    w.u8(byte);
    w.u(caps);
    if byte & LIBSET != 0 {
        crate::encode::write_libset(w, doc, libset)?;
    }
    if let Some(c) = canvas {
        for k in ["w", "h", "bg"] {
            w.u(c[k].as_u64().ok_or("invalid canvas")?);
        }
<<<<<<< HEAD
        write_palette(w, c)?;
=======
        let ops = c
            .get("ops")
            .map(|v| v.as_array().ok_or("invalid canvas palette"))
            .transpose()?;
        // The emitted count is the number of retained ops: a decoded skippable
        // palette op is dropped, so the received wire count may be larger.
        if let Some(count) = c.get("npal") {
            count.as_u64().ok_or("invalid npal")?;
        }
        let n = ops.map_or(0, Vec::len) as u64;
        w.u(n);
        if ops.is_some() { write_ops(w, c)?; }
>>>>>>> feat/v02-slice2-tables
    }
    if let Some(msg) = msg {
        let entries = encode_message(msg)?;
        w.u(entries.len() as u64);
        w.raw(&entries);
    }
    if has_header_crc(byte) {
        let covered = w.b.get(start..).ok_or("invalid header start")?;
        w.raw(&crc16(covered).to_be_bytes());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn base40_roundtrips_and_padding() {
        for s in ["K", "K2", "K2X", "K2XYZ", "W1AW", "W1AW/P", "A-Z 0/9"] {
            let mut w = W::new();
            pack_text(&mut w, &s.to_ascii_lowercase()).unwrap();
            assert_eq!(unpack_text(s.len(), &w.b[1..]).as_deref(), Some(s));
            if s == "K2XYZ" {
                assert_eq!(w.b, [5, 0x42, 0xf7, 0x9a, 0x0c]);
            }
        }
        assert!(pack_text(&mut W::new(), "@").is_err());
        assert!(unpack_text(3, &64000u16.to_be_bytes()).is_none());
        assert!(unpack_text(3, &39u16.to_be_bytes()).is_none());
    }

    #[test]
    fn grid_roundtrips_and_unused_words() {
        for (s, canonical) in [("fn", "FN"), ("fn18", "FN18"), ("fn31PR", "FN31pr")] {
            let n = pack_grid(s).unwrap();
            assert_eq!(unpack_grid(n, s.len() == 6).as_deref(), Some(canonical));
        }
        for n in 0..32724 {
            assert_eq!(pack_grid(&unpack_grid(n, false).unwrap()), Some(n));
        }
        assert!(unpack_grid(32724, false).is_none());
        assert!(unpack_grid(18_662_400, true).is_none());
        assert!(pack_grid("FN31zz").is_none());
    }

    #[test]
    fn cq_targets_and_territory_aliases() {
        for n in 0..=255 {
            assert_eq!(cq_number(&cq_value(n)), Some(n));
        }
        for (s, n) in [
            ("AS", 45),
            ("US-AS", 99),
            ("gu", 100),
            ("MP", 101),
            ("PR", 102),
            ("VI", 103),
        ] {
            assert_eq!(cq_number(&json!(s)), Some(n));
        }
    }
}
