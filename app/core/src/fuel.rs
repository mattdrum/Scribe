#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Monotonic work budget for one synchronous receive operation.
//! Nested decode, expansion and render calls share the outer request's fuel.

use std::cell::Cell;

pub(crate) const LIMIT: usize = 16_777_216;
pub const MAX_INPUT_BYTES: usize = 4_194_304;
pub(crate) const EXHAUSTED: &str = "receive work budget exhausted";

thread_local! {
    static LEFT: Cell<Option<usize>> = const { Cell::new(None) };
    static BUNDLED: Cell<bool> = const { Cell::new(false) };
}

/// An inner operation borrows the active budget and never replenishes it.
pub(crate) struct Scope(bool, #[allow(dead_code)] crate::stx::Scope);
impl Scope {
    pub(crate) fn enter() -> Self {
        LEFT.with(|left| {
            let outer = left.get().is_none();
            if outer { left.set(Some(LIMIT)); }
            Self(outer, crate::stx::Scope::enter())
        })
    }
}
impl Drop for Scope {
    fn drop(&mut self) {
        if self.0 { LEFT.with(|left| left.set(None)); }
    }
}

/// Run only compile-time bundled asset initialization without debiting a
/// caller's receive budget. Never put runtime/caller-provided bytes here.
pub(crate) fn with_bundled_assets<T>(f: impl FnOnce() -> T) -> T {
    struct Restore(bool);
    impl Drop for Restore {
        fn drop(&mut self) { BUNDLED.with(|flag| flag.set(self.0)); }
    }
    let _restore = Restore(BUNDLED.with(|flag| flag.replace(true)));
    f()
}

pub(crate) fn is_bundled_asset() -> bool {
    BUNDLED.with(Cell::get)
}

pub(crate) fn remaining() -> usize {
    if is_bundled_asset() { return usize::MAX; }
    LEFT.with(|left| left.get().unwrap_or(usize::MAX))
}

/// Charge before starting work. A denied charge drains the remainder: retrying
/// a failed operation under another nested scope cannot reset the budget.
pub(crate) fn charge(units: usize) -> bool {
    if is_bundled_asset() { return true; }
    LEFT.with(|left| match left.get() {
        None => true, // local editing/encoding has its own admission policy
        Some(0) => false,
        Some(n) => match n.checked_sub(units) {
            Some(rem) => { left.set(Some(rem)); true }
            None => { left.set(Some(0)); false }
        },
    })
}

/// Unlike local authoring work, a public byte cursor cannot spend from a
/// missing budget. Callers must admit an explicit request or trusted bundle.
pub(crate) fn charge_cursor(units: usize) -> bool {
    (is_bundled_asset() || LEFT.with(|left| left.get().is_some())) && charge(units)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn nested_scopes_do_not_reset_and_failed_work_drains_balance() {
        let outer = Scope::enter();
        assert!(charge(LIMIT.saturating_sub(2)));
        {
            let _inner = Scope::enter();
            assert_eq!(remaining(), 2);
            assert!(!charge(3));
        }
        assert!(!charge(1));
        drop(outer);
        let _next = Scope::enter();
        assert_eq!(remaining(), LIMIT);
    }

    #[test]
    fn bundled_init_restores_exhausted_receive_ledger() {
        use crate::read::R;
        let _outer = Scope::enter();
        assert!(charge(LIMIT));
        assert!(R::new(b"a").u8().is_err());
        with_bundled_assets(|| {
            assert_eq!(R::new(b"a").u8().unwrap(), b'a');
            assert!(charge(1));
        });
        assert_eq!(remaining(), 0);
        assert!(R::new(b"a").u8().is_err());
    }

    #[test]
    fn debug_counter_bounds_work_and_keeps_completed_chunk() {
        use crate::decode::{decode, Policy};
        use serde_json::json;
        let doc = json!({"form":"stream", "version":1, "libset":1, "chunks":[
            {"type":"D", "pass":0, "ops":[["NOP"]]},
            {"type":"D", "pass":1, "ops":[["NOP"]]}
        ]});
        let wire = crate::encode_doc(&doc).expect("encode ordinary two-chunk stream");
        let outer = Scope::enter();
        let result = decode(&wire, Policy::Reject).expect("decode with normal fuel");
        assert_eq!(result.value["chunks"].as_array().unwrap().len(), 2);
        let normal_spend = LIMIT.checked_sub(remaining()).expect("monotonic");
        assert!(normal_spend > 1 && normal_spend <= LIMIT);
        drop(outer);

        let cap = normal_spend.checked_sub(1).unwrap();
        LEFT.with(|left| left.set(Some(cap))); // unit-test limit only
        let low_scope = Scope(true, crate::stx::Scope::enter());
        let partial = decode(&wire, Policy::Reject).expect("bounded, scoped outcome");
        assert_eq!(remaining(), 0);
        let charged = cap.checked_sub(remaining()).expect("no increase");
        assert!(charged <= cap);
        assert_eq!(partial.value["chunks"].as_array().unwrap().len(), 1);
        assert!(partial.value["warnings"].as_array().unwrap().iter()
            .any(|w| w.as_str().is_some_and(|text| text.contains(EXHAUSTED))));
        drop(low_scope);
    }

}
