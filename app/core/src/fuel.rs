//! Monotonic work budget for one synchronous receive operation.
//! Nested decode, expansion and render calls share the outer request's fuel.

use std::cell::Cell;

pub(crate) const LIMIT: usize = 16_777_216;
pub(crate) const EXHAUSTED: &str = "receive work budget exhausted";

thread_local! {
    static LEFT: Cell<Option<usize>> = const { Cell::new(None) };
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

pub(crate) fn remaining() -> usize {
    LEFT.with(|left| left.get().unwrap_or(usize::MAX))
}

/// Charge before starting work. A denied charge drains the remainder: retrying
/// a failed operation under another nested scope cannot reset the budget.
pub(crate) fn charge(units: usize) -> bool {
    LEFT.with(|left| match left.get() {
        None => true, // local editing/encoding has its own admission policy
        Some(0) => false,
        Some(n) => match n.checked_sub(units) {
            Some(rem) => { left.set(Some(rem)); true }
            None => { left.set(Some(0)); false }
        },
    })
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
