#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Receiver-side Web Mercator tile plan for MAPVIEW basemap 1.
//! The stream never carries imagery. This names the tiles a receiver may fetch;
//! the web shell fetches them, caches them, and paints them under the vectors.
//! Nothing here touches the network, so tests and an offline receiver stay offline.

use crate::casts::{f64_i32};
use crate::view::Mv;
use serde_json::{json, Value};

pub const MAX_TILES: usize = 40;

pub struct Source {
    pub name: &'static str,
    pub url: &'static str,
    pub ext: &'static str,
    pub maxz: i32,
    pub credit: &'static str,
    pub license: &'static str,
}

pub const SOURCES: &[Source] = &[
    Source {
        name: "usgs-topo",
        url: "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
        ext: "jpg",
        maxz: 16,
        credit: "Basemap: USGS The National Map, public domain",
        license: "Public domain (USGS)",
    },
    Source {
        name: "usgs-imagery",
        url: "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
        ext: "jpg",
        maxz: 17,
        credit: "Imagery: USDA, USGS The National Map, public domain",
        license: "Public domain (USDA, USGS)",
    },
    Source {
        name: "osm",
        url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        ext: "png",
        maxz: 17,
        credit: "Basemap: © OpenStreetMap contributors (ODbL)",
        license: "ODbL 1.0",
    },
    Source {
        name: "opentopomap",
        url: "https://a.tile.opentopomap.org/{z}/{x}/{y}.png",
        ext: "png",
        maxz: 15,
        credit: "© OSM contributors, SRTM | OpenTopoMap (CC-BY-SA)",
        license: "CC-BY-SA 3.0",
    },
];

fn merc(lat: f64) -> f64 {
    let lat = lat.clamp(-85.05112878, 85.05112878);
    (std::f64::consts::FRAC_PI_4 + lat.to_radians() / 2.0).tan().ln()
}

fn world_xy(lat: f64, lon: f64, z: i32) -> (f64, f64) {
    let n = 256.0 * 2f64.powi(z);
    ((lon + 180.0) / 360.0 * n, (1.0 - merc(lat) / std::f64::consts::PI) / 2.0 * n)
}

fn choose_zoom(src: &Source, w_px: f64, lon_span: f64, bounds: (f64, f64, f64, f64)) -> i32 {
    let mut z = f64_i32((360.0 * w_px / (lon_span.max(1e-9) * 256.0)).log2().round());
    z = z.clamp(0, src.maxz);
    let (la0, lo0, la1, lo1) = bounds;
    while z > 0 {
        let (x0, y0) = world_xy(la0, lo0, z);
        let (x1, y1) = world_xy(la1, lo1, z);
        let idx = |v: f64| i64::from(f64_i32(v.div_euclid(256.0)));
        let n = idx(x1).saturating_sub(idx(x0)).saturating_add(1).unsigned_abs()
            .saturating_mul(idx(y1).saturating_sub(idx(y0)).saturating_add(1).unsigned_abs());
        if usize::try_from(n).is_ok_and(|n| n <= MAX_TILES) {
            break;
        }
        z = z.saturating_sub(1);
    }
    z
}

/// Tile rectangles in canvas space, plus the credit the renderer paints last.
pub fn plan(mv: &Mv, source: &str) -> Value {
    let Some(src) = SOURCES.iter().find(|s| s.name == source).or_else(|| SOURCES.first()) else { return Value::Null };
    if mv.proj > 1 {
        return json!({"source": src.name, "credit": src.credit, "license": src.license, "tiles": []});
    }
    let bounds = (mv.la0.max(mv.la1), mv.lo0.min(mv.lo1), mv.la0.min(mv.la1), mv.lo0.max(mv.lo1));
    let z = choose_zoom(src, mv.w, (mv.lo1 - mv.lo0).abs(), bounds);
    let n = 2i32.pow(u32::try_from(z).expect("zoom is clamped to nonnegative source range"));
    let (x_nw, y_nw) = world_xy(mv.la0, mv.lo0, z);
    let (x_se, y_se) = world_xy(mv.la1, mv.lo1, z);
    let tx0 = f64_i32(x_nw.min(x_se).div_euclid(256.0));
    let tx1 = f64_i32(x_nw.max(x_se).div_euclid(256.0));
    let ty0 = f64_i32(y_nw.min(y_se).div_euclid(256.0));
    let ty1 = f64_i32(y_nw.max(y_se).div_euclid(256.0));
    let mut tiles = Vec::new();
    'outer: for tx in tx0..=tx1 {
        for ty in ty0..=ty1 {
            if tiles.len() >= MAX_TILES {
                break 'outer;
            }
            let x = tx.checked_rem_euclid(n).unwrap_or_default();
            let url = src.url.replace("{z}", &z.to_string()).replace("{x}", &x.to_string()).replace("{y}", &ty.to_string());
            let lon_a = tx as f64 / n as f64 * 360.0 - 180.0;
            let lon_b = (f64::from(tx) + 1.0) / n as f64 * 360.0 - 180.0;
            let lat_a = (std::f64::consts::PI * (1.0 - 2.0 * ty as f64 / n as f64)).sinh().atan().to_degrees();
            let lat_b = (std::f64::consts::PI * (1.0 - 2.0 * (f64::from(ty) + 1.0) / n as f64)).sinh().atan().to_degrees();
            // Canvas rectangle of this tile inside the view. Equirect and Mercator are both linear in lon;
            // Mercator is linear in merc(lat), which is exactly the tile y axis, so the tile is a rectangle.
            let (x0, y0) = corner(mv, lat_a, lon_a);
            let (x1, y1) = corner(mv, lat_b, lon_b);
            tiles.push(json!({
                "z": z, "x": x, "y": ty, "url": url,
                "dx": x0.min(x1), "dy": y0.min(y1),
                "dw": (x1 - x0).abs(), "dh": (y1 - y0).abs(),
            }));
        }
    }
    json!({
        "source": src.name,
        "zoom": z,
        "credit": src.credit,
        "license": src.license,
        "max": MAX_TILES,
        "pause_ms": 250,
        "user_agent": "SCRIBE-viewer/1.0 (+https://github.com/mattdrum/Scribe; cached, low volume)",
        "tiles": tiles,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::view::Mv;

    #[test]
    fn zoom_matches_the_reference_chooser() {
        let mv = Mv { x: 16.0, y: 44.0, w: 608.0, h: 300.0, la0: 70.0, lo0: -130.0, la1: 10.0, lo1: -40.0, proj: 0 };
        let plan = plan(&mv, "usgs-topo");
        assert_eq!(plan["zoom"], 3);
        assert!(plan["credit"].as_str().unwrap().contains("USGS"));
        let n = plan["tiles"].as_array().unwrap().len();
        assert!(n > 0 && n <= MAX_TILES, "{n}");
        assert!(plan["tiles"][0]["url"].as_str().unwrap().contains("USGSTopo"));
    }
}

fn corner(mv: &Mv, lat: f64, lon: f64) -> (f64, f64) {
    let px = mv.x + (lon - mv.lo0) / (mv.lo1 - mv.lo0) * mv.w;
    let py = if mv.proj == 1 {
        let m0 = merc(mv.la0);
        let m1 = merc(mv.la1);
        mv.y + (m0 - merc(lat)) / (m0 - m1) * mv.h
    } else {
        mv.y + (mv.la0 - lat) / (mv.la0 - mv.la1) * mv.h
    };
    (px, py)
}
