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
        return id.saturating_add(u64::from(UNDEFINED_BASE));
    }
    // An unmapped id is written as is. If that value decodes back to another id
    // (a remap destination or the undefined escape range), it cannot be represented.
    if alpha_use_id(id) != id {
        USE_ALIAS.with(|f| f.set(true));
    }
    id
}

thread_local! {
    static USE_ALIAS: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

/// True (and clears the flag) if a USE id that cannot be represented was encoded since the last call.
pub(crate) fn take_use_alias() -> bool {
    USE_ALIAS.with(|f| f.replace(false))
}

/// True if a grammar-2 wire USE id is unknown but lands on a legacy or undefined IR id,
/// which the alpha IR cannot hold without aliasing that symbol.
pub(crate) fn unknown_wire_use_aliases(global: u64) -> bool {
    if USE_LEGACY.iter().any(|&(_, g)| u64::from(g) == global) {
        return false;
    }
    let legacy = global.checked_sub(u64::from(UNDEFINED_BASE));
    if legacy.is_some_and(|id| (u64::from(UNDEFINED_LO)..u64::from(UNDEFINED_HI)).contains(&id)) {
        return false;
    }
    USE_LEGACY.iter().any(|&(a, _)| u64::from(a) == global)
        || (u64::from(UNDEFINED_LO)..u64::from(UNDEFINED_HI)).contains(&global)
}
