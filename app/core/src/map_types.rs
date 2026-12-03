//! A named MAPVIEW resolves its display settings from the receiver's registry.
use std::sync::OnceLock;

type Style = (u8, u8, u8); // projection, basemap and frame flags, geographic guides

pub(crate) fn resolve(projection: u8, code: u8) -> Style {
    if code < 64 {
        return (projection, code, 0);
    }
    if code < 128 {
        return (projection & 3, code & 63, (projection >> 2) & 7);
    }
    static TYPES: OnceLock<[Option<Style>; 256]> = OnceLock::new();
    let types = TYPES.get_or_init(|| {
        let rows: Vec<serde_json::Value> =
            serde_json::from_str(include_str!("../../web/map-types.json"))
                .expect("map type registry");
        let mut table = [None; 256];
        for row in rows {
            let byte = |key: &str| {
                row[key]
                    .as_u64()
                    .and_then(|n| u8::try_from(n).ok())
                    .expect("map registry byte")
            };
            table[usize::from(byte("id"))] =
                Some((byte("projection"), byte("base"), byte("guides")));
        }
        table
    });
    types[usize::from(code)].unwrap_or((projection, code & 63, 0))
}
