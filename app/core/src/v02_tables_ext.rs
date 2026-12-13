use crate::v02_tables::{UNDEFINED_BASE, UNDEFINED_HI, UNDEFINED_LO, USE_LEGACY};

pub(crate) const USE: u8 = 0x59;
pub(crate) const CLASS: u8 = 0x5a;
pub(crate) const USEG: u8 = 0x5b;

pub(crate) fn alpha_use_id(global: u64) -> u64 {
    if let Some(&(id, _)) = USE_LEGACY.iter().find(|&&(_, g)| u64::from(g) == global) {
        return u64::from(id);
    }
    global
        .checked_sub(u64::from(UNDEFINED_BASE))
        .filter(|id| (u64::from(UNDEFINED_LO)..u64::from(UNDEFINED_HI)).contains(id))
        .unwrap_or(global)
}

pub(crate) fn global_use_id(id: u64) -> u64 {
    if let Ok(index) = USE_LEGACY.binary_search_by_key(&id, |&(a, _)| u64::from(a)) {
        if let Some(&(_, global)) = USE_LEGACY.get(index) {
            return u64::from(global);
        }
    }
    if (u64::from(UNDEFINED_LO)..u64::from(UNDEFINED_HI)).contains(&id) {
        id.saturating_add(u64::from(UNDEFINED_BASE))
    } else {
        id
    }
}
