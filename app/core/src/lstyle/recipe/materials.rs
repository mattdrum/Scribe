use super::*;
pub(super) fn material(name: &str) -> Result<[Rgba; 5]> {
    let values: [u32; 5] = match name {
        "bamboo" => [0x43541a, 0x7d9232, 0xadc455, 0xd3e48a, 0xf0f7c4],
        "stone" => [0x3c3a36, 0x6a665f, 0x938e85, 0xb7b2a8, 0xdedad2],
        "dirt" => [0x5a4326, 0x8a6a3c, 0xb99461, 0xd6b987, 0xefdcb4],
        "cactus" => [0x1f4a32, 0x2f6b46, 0x46905b, 0x78b985, 0xc4e6c6],
        "sea" => [0x0e3b5c, 0x1c6a94, 0x2f94c0, 0x6cc3e3, 0xd6f3fb],
        "quilt" => [0x3a2a52, 0x614589, 0x8a63c4, 0xb39ad9, 0xe8e0f3],
        "wire_green" => [0x173a1c, 0x235a2b, 0x2f7a3a, 0x4a9a55, 0x9fd3a6],
        "brick" => [0x4f2119, 0x86402e, 0xb4573f, 0xcf7656, 0xeba98b],
        "mortar" => [0x6e6860, 0xa39d92, 0xc9c3b8, 0xe1ddd3, 0xf4f1ea],
        "rope" => [0x5a3f1c, 0x8d6a38, 0xc19a5b, 0xe1c488, 0xf6e8c3],
        "dark" => [0x101216, 0x23262d, 0x3a3e47, 0x5b6070, 0x9097a3],
        "ginger" => [0x5c3414, 0x8e4f1f, 0xb8742e, 0xd99a52, 0xf1c58a],
        "paper" => [0x9a9690, 0xcfcbc2, 0xf1eee6, 0xfbfaf6, 0xffffff],
        "green" => [0x1e4a22, 0x2f6e36, 0x3f8a45, 0x69b06c, 0xb5dcb3],
        "leaf" => [0x1d5a24, 0x2f8334, 0x4aa447, 0x7cc765, 0xc4eea6],
        "ice" => [0x3a78a6, 0x78b4dc, 0xb2dbf2, 0xdcf0fb, 0xffffff],
        "mud" => [0x3a2f26, 0x5a4a3c, 0x7a6552, 0x9a8670, 0xbca98f],
        "wood" => [0x5a3a1c, 0x8f6234, 0xc39560, 0xdfba8a, 0xf3dcb8],
        "gold" => [0x7a5a08, 0xb8870d, 0xe0ad1e, 0xf4cf5c, 0xfff3bd],
        "silver" => [0x4d565f, 0x8a949e, 0xc3cad1, 0xe8ecef, 0xffffff],
        "copper" => [0x5e3212, 0x99561f, 0xc47a35, 0xe6a869, 0xfde6c4],
        "heart_red" => [0x571212, 0x921d1d, 0xd02a2a, 0xe07575, 0xf6d4d4],
        "star_gold" => [0x614d00, 0xa28100, 0xe8b800, 0xf0d159, 0xfaf1cc],
        "ribbon_pink" => [0x5e243c, 0x9d3c64, 0xe0568f, 0xeb91b6, 0xf9dde9],
        "steel" => [0x2f343b, 0x5f6670, 0x8f97a2, 0xc3c9d1, 0xffffff],
        "popcorn" => [0xb99a52, 0xe3cf93, 0xf6ecc6, 0xfffaea, 0xffffff],
        "bark" => [0x3a2514, 0x5d3d22, 0x7d5632, 0xa37a4c, 0xcba579],
        "grass" => [0x2d6a2c, 0x468c3f, 0x6aae56, 0x8fcb74, 0xc6ecaa],
        "bill" => [0x2a4a2c, 0x4d7a4f, 0x86ad7e, 0xbcd5ae, 0xe9f2dc],
        "cloud" => [0x8aa0b8, 0xbccbdd, 0xe6eef7, 0xf8fbff, 0xffffff],
        "candy_red" => [0x5b1012, 0x971f1f, 0xd8262c, 0xe57376, 0xf7d4d5],
        _ => return Err(Invalid),
    };
    Ok(values.map(|c| {
        let [_, r, g, b] = c.to_be_bytes();
        [r, g, b, 255]
    }))
}
pub(super) fn cycle(name: &str) -> Result<&'static [&'static str]> {
    Ok(match name {
        "flag" => &["#d02a2a", "#f2c200", "#2a6fd6", "#2e9e44", "#e0568f"],
        "paper" => &["#e0302a", "#2e9e44", "#f2c200", "#2a6fd6"],
        "candy" => &["#e0302a", "#2a8fd6", "#f2c200", "#2e9e44", "#e0568f"],
        "coin" => &["gold", "silver", "copper"],
        "bulb" => &["#e0302a", "#f2c200", "#2e9e44", "#2a6fd6", "#e0701c"],
        "petal" => &["#e0568f", "#f2c200", "#b06ad8", "#f28c28", "#e0302a"],
        "party" => &[
            "#e0302a", "#2a6fd6", "#f2c200", "#2e9e44", "#e0568f", "#7b2fa0",
        ],
        "fish" => &["#3d7fbf", "#f29e4c", "#4fae8a", "#d9625c"],
        "gem" => &[
            "#d0203c", "#2a5fd6", "#1f9a5a", "#8a3fc0", "#f0b020", "#cfe6f5",
        ],
        "shell" => &["#f2b8b0", "#f0e2c6", "#f29a52", "#d9b7e0"],
        "autumn" => &["#c8321e", "#e8821c", "#e0b422", "#9a5a22", "#b83a1e"],
        "note" => &["#1b1f2a", "#6a2c91", "#1b1f2a", "#b0306a"],
        "fletch" => &["#d02a2a", "#2a6fd6", "#f2c200", "#2e9e44"],
        "feather" => &["#f4efe6", "#a8744a", "#3d87c4", "#c43a3a", "#4a4a52"],
        "pebble" => &[
            "#8d8a84", "#a89c8a", "#6f7580", "#b4a58e", "#7c6f64", "#9ba3a5",
        ],
        _ => return Err(Invalid),
    })
}
pub(super) fn derived(c: Rgba) -> [Rgba; 5] {
    [
        mix(c, [0; 4], 0.58),
        mix(c, [0; 4], 0.30),
        c,
        mix(c, [255; 4], 0.35),
        mix(c, [255; 4], 0.80),
    ]
}
pub(super) fn slots(name: &str, mut ramp: [Rgba; 5], palette: Option<&LinePalette>) -> [Rgba; 5] {
    if let Some(palette) = palette.filter(|p| !p.is_empty()) {
        for (slot, role) in ramp
            .iter_mut()
            .zip(["outline", "shade", "base", "light", "specular"])
        {
            if let Some(&[r, g, b]) = palette.get(&format!("{name}.{role}")) {
                *slot = [r, g, b, 255];
            }
        }
    }
    ramp
}
