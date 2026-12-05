//! Optional emergency-ops packs (REB1). Not compiled into the app.
//! `set_pack` / `scribe_region` installs bytes the dictionary update downloaded.
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::read::R;
use crate::view::Interp;
use std::sync::Mutex;

static PACK: Mutex<Vec<u8>> = Mutex::new(Vec::new());

pub fn set_pack(bytes: Vec<u8>) {
    if let Ok(mut installed) = PACK.lock() {
        *installed = if bytes.len() <= crate::fuel::MAX_INPUT_BYTES { bytes } else { Vec::new() };
    }
}

pub fn clear_pack() {
    if let Ok(mut installed) = PACK.lock() { installed.clear(); }
}

struct Road(Vec<(i32, i32)>);
struct Town { lat: i32, lon: i32 }
struct Fac { kind: u8, lat: i32, lon: i32 }

struct Region {
    fips: u16,
    roads: Vec<Road>,
    towns: Vec<Town>,
    fac: Vec<Fac>,
}

fn little_u16(r: &mut R) -> Option<u16> {
    Some(u16::from_le_bytes(r.raw(2).ok()?.try_into().ok()?))
}

fn little_count(r: &mut R) -> Option<usize> {
    usize::try_from(u32::from_le_bytes(r.raw(4).ok()?.try_into().ok()?)).ok()
}

fn lat_lon(r: &mut R) -> Option<(i32, i32)> {
    let lat = i32::from_le_bytes(r.raw(4).ok()?.try_into().ok()?);
    let lon = i32::from_le_bytes(r.raw(4).ok()?.try_into().ok()?);
    Some((lat, lon))
}

fn skip_name(r: &mut R) -> Option<()> {
    let length = usize::from(r.u8().ok()?);
    r.raw(length).ok()?;
    Some(())
}

fn parse(b: &[u8]) -> Option<Region> {
    let raw = b.strip_prefix(b"REB1")?;
    let mut r = R::new(raw);
    if r.u8().ok()? != 1 {
        return None;
    }
    let fips = little_u16(&mut r)?;
    skip_name(&mut r)?;
    let nroads = little_count(&mut r)?;
    let mut roads = Vec::with_capacity(crate::read::cap(nroads));
    for _ in 0..nroads {
        let np = usize::from(little_u16(&mut r)?);
        let mut ring = Vec::with_capacity(crate::read::cap(np));
        for _ in 0..np {
            ring.push(lat_lon(&mut r)?);
        }
        roads.push(Road(ring));
    }
    let ntowns = little_count(&mut r)?;
    let mut towns = Vec::with_capacity(crate::read::cap(ntowns));
    for _ in 0..ntowns {
        let (lat, lon) = lat_lon(&mut r)?;
        skip_name(&mut r)?;
        towns.push(Town { lat, lon });
    }
    let nfac = little_count(&mut r)?;
    let mut fac = Vec::with_capacity(crate::read::cap(nfac));
    for _ in 0..nfac {
        let kind = r.u8().ok()?;
        let (lat, lon) = lat_lon(&mut r)?;
        skip_name(&mut r)?;
        fac.push(Fac { kind, lat, lon });
    }
    Some(Region { fips, roads, towns, fac })
}

pub fn notice(fips: u64) -> String {
    let state = if fips == 47 { "Tennessee" } else { "this state" };
    format!("Regional detail for {state} is not installed. Showing Natural Earth. Download the emergency-ops pack. Upgrade recommended.")
}

/// Draw the installed pack. False when this receiver does not have that state.
pub fn draw(it: &mut Interp, fips: u64) -> bool {
    let _fuel = crate::fuel::Scope::enter();
    let bytes = {
        let Ok(installed) = PACK.lock() else { return false };
        if !crate::fuel::charge(installed.len()) { return false; }
        installed.clone()
    };
    let Some(reg) = parse(&bytes) else { return false };
    if reg.fips as u64 != fips {
        return false;
    }
    it.slots_color(229, (180, 90, 40, 255));
    let saved_w = it.st.width;
    it.st.width = 1.2;
    let mv = it.st.map.clone();
    for road in &reg.roads {
        if road.0.len() < 2 {
            continue;
        }
        let Some(mv) = mv.as_ref() else { break };
        let dp: Vec<_> = road.0.iter().map(|&(la, lo)| it.project(mv, la as f64 / 1e5, lo as f64 / 1e5)).collect();
        let saved_f = it.st.fill;
        let saved_s = it.st.stroke;
        it.st.fill = 0;
        it.st.stroke = 229;
        it.shape(it.poly(&dp, false), false, true, false, true);
        it.st.fill = saved_f;
        it.st.stroke = saved_s;
    }
    it.st.width = saved_w;
    for t in &reg.towns {
        it.geomark(t.lat as f64, t.lon as f64, 0, "");
    }
    for f in &reg.fac {
        let label = match f.kind { 1 => "H", 2 => "S", 4 => "F", _ => "" };
        it.geomark(f.lat as f64, f.lon as f64, 0, label);
    }
    true
}
