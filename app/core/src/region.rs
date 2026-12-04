//! Optional emergency-ops packs (REB1). Not compiled into the app.
//! `set_pack` / `scribe_region` installs bytes the dictionary update downloaded.

use crate::view::Interp;
use std::sync::Mutex;

static PACK: Mutex<Vec<u8>> = Mutex::new(Vec::new());

pub fn set_pack(bytes: Vec<u8>) {
    *PACK.lock().unwrap() = bytes;
}

pub fn clear_pack() {
    PACK.lock().unwrap().clear();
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

fn parse(b: &[u8]) -> Option<Region> {
    if b.len() < 8 || &b[..4] != b"REB1" || b[4] != 1 {
        return None;
    }
    let mut p = 5usize;
    let fips = u16::from_le_bytes(b.get(p..p + 2)?.try_into().ok()?);
    p += 2;
    let n = *b.get(p)? as usize;
    p += 1 + n;
    let nroads = usize::try_from(u32::from_le_bytes(b.get(p..p + 4)?.try_into().ok()?)).ok()?;
    p += 4;
    let mut roads = Vec::with_capacity(crate::read::cap(nroads));
    for _ in 0..nroads {
        let np = u16::from_le_bytes(b.get(p..p + 2)?.try_into().ok()?) as usize;
        p += 2;
        let mut ring = Vec::with_capacity(crate::read::cap(np));
        for _ in 0..np {
            let lat = i32::from_le_bytes(b.get(p..p + 4)?.try_into().ok()?);
            let lon = i32::from_le_bytes(b.get(p + 4..p + 8)?.try_into().ok()?);
            p += 8;
            ring.push((lat, lon));
        }
        roads.push(Road(ring));
    }
    let ntowns = usize::try_from(u32::from_le_bytes(b.get(p..p + 4)?.try_into().ok()?)).ok()?;
    p += 4;
    let mut towns = Vec::with_capacity(crate::read::cap(ntowns));
    for _ in 0..ntowns {
        let lat = i32::from_le_bytes(b.get(p..p + 4)?.try_into().ok()?);
        let lon = i32::from_le_bytes(b.get(p + 4..p + 8)?.try_into().ok()?);
        p += 8;
        let ln = *b.get(p)? as usize;
        p += 1 + ln;
        towns.push(Town { lat, lon });
    }
    let nfac = usize::try_from(u32::from_le_bytes(b.get(p..p + 4)?.try_into().ok()?)).ok()?;
    p += 4;
    let mut fac = Vec::with_capacity(crate::read::cap(nfac));
    for _ in 0..nfac {
        let kind = *b.get(p)?;
        p += 1;
        let lat = i32::from_le_bytes(b.get(p..p + 4)?.try_into().ok()?);
        let lon = i32::from_le_bytes(b.get(p + 4..p + 8)?.try_into().ok()?);
        p += 8;
        let ln = *b.get(p)? as usize;
        p += 1 + ln;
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
    let bytes = PACK.lock().unwrap().clone();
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
