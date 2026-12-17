#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Monotonic work budget for one synchronous receive operation.
//! Nested decode, expansion and render calls share the outer request's fuel.
//! Local authoring uses an independent budget, even when called from a
//! thread with an active receive request.

use std::cell::Cell;

pub(crate) const LIMIT: usize = 16_777_216;
pub const MAX_INPUT_BYTES: usize = 4_194_304;
pub(crate) const AUTHOR_LIMIT: usize = 33_554_432;
pub(crate) const AUTHOR_EXHAUSTED: &str = "authoring work budget exhausted";
pub(crate) const EXHAUSTED: &str = "receive work budget exhausted";

thread_local! {
    static LEFT: Cell<Option<usize>> = const { Cell::new(None) };
    static AUTHOR_LEFT: Cell<Option<usize>> = const { Cell::new(None) };
    static DENIED: Cell<bool> = const { Cell::new(false) };
    static AUTHOR_DENIED: Cell<bool> = const { Cell::new(false) };
    static AUTHORING: Cell<bool> = const { Cell::new(false) };
    static BUNDLED: Cell<bool> = const { Cell::new(false) };
}

/// An inner operation borrows the active budget and never replenishes it.
pub(crate) struct Scope(bool, bool, #[allow(dead_code)] crate::stx::Scope);
impl Scope {
    pub(crate) fn enter() -> Self {
        LEFT.with(|left| {
            let outer = left.get().is_none();
            if outer { left.set(Some(LIMIT)); DENIED.with(|denied| denied.set(false)); }
            Self(outer, AUTHORING.with(|mode| mode.replace(false)), crate::stx::Scope::enter())
        })
    }
}
impl Drop for Scope {
    fn drop(&mut self) {
        if self.0 { LEFT.with(|left| left.set(None)); DENIED.with(|denied| denied.set(false)); }
        AUTHORING.with(|mode| mode.set(self.1));
    }
}

/// Local authoring has an independent, nested ledger. It cannot reset, spend
/// or borrow any active receive balance. A separately entered receive scope
/// still picks its own ledger and restores this mode when it returns.
pub(crate) struct AuthorScope(bool, bool);
impl AuthorScope {
    pub(crate) fn enter() -> Self {
        let outer = AUTHOR_LEFT.with(|left| {
            let outer = left.get().is_none();
            if outer { left.set(Some(AUTHOR_LIMIT)); AUTHOR_DENIED.with(|denied| denied.set(false)); }
            outer
        });
        Self(outer, AUTHORING.with(|mode| mode.replace(true)))
    }
}
impl Drop for AuthorScope {
    fn drop(&mut self) {
        if self.0 { AUTHOR_LEFT.with(|left| left.set(None)); AUTHOR_DENIED.with(|denied| denied.set(false)); }
        AUTHORING.with(|mode| mode.set(self.1));
    }
}

pub(crate) fn authoring() -> bool { AUTHORING.with(Cell::get) }

pub(crate) fn active_exhausted() -> &'static str {
    if authoring() { AUTHOR_EXHAUSTED } else { EXHAUSTED }
}

fn with_active<T>(f: impl FnOnce(&Cell<Option<usize>>) -> T) -> T {
    if authoring() { AUTHOR_LEFT.with(f) } else { LEFT.with(f) }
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
    with_active(|left| left.get().unwrap_or(usize::MAX))
}

/// Unlike a balance of exactly zero after a successful charge, denial means
/// the active object could not finish and must roll back.
pub(crate) fn denied() -> bool {
    if is_bundled_asset() { return false; }
    if authoring() { AUTHOR_DENIED.with(Cell::get) } else { DENIED.with(Cell::get) }
}

/// Charge before starting work. A denied charge drains the remainder: retrying
/// a failed operation under another nested scope cannot reset the budget.
pub(crate) fn charge(units: usize) -> bool {
    if is_bundled_asset() { return true; }
    if denied() { return false; }
    let admitted = with_active(|left| match left.get() {
        None => true, // local editing/encoding has its own admission policy
        Some(n) => match n.checked_sub(units) {
            Some(rem) => { left.set(Some(rem)); true }
            None => { left.set(Some(0)); false }
        },
    });
    if !admitted {
        if authoring() { AUTHOR_DENIED.with(|denied| denied.set(true)); }
        else { DENIED.with(|denied| denied.set(true)); }
    }
    admitted
}

/// A byte cursor must have an admitted receive request, admitted authoring
/// request (e.g. validating generated slot bytes), or a trusted bundle.
pub(crate) fn charge_cursor(units: usize) -> bool {
    (is_bundled_asset() || with_active(|left| left.get().is_some())) && charge(units)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_balance_is_not_a_refusal_until_work_remains() {
        let _outer = Scope::enter();
        assert!(charge(LIMIT));
        assert_eq!(remaining(), 0);
        assert!(charge(0));
        assert!(!denied());
        assert!(!charge(1));
        assert!(denied());
        assert!(!charge(0));
    }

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
    fn authoring_is_bounded_and_does_not_spend_exhausted_receive_fuel() {
        use serde_json::json;
        let _receive = Scope::enter();
        assert!(charge(LIMIT));
        let _author = AuthorScope::enter();
        let start = remaining();
        let doc = json!({"form":"stream", "version":1, "libset":1, "chunks":[
            {"type":"D", "pass":0, "ops":[["NOP"]]}
        ]});
        let output = crate::encode_doc(&doc).unwrap();
        assert!(!output.is_empty());
        let after_encode = remaining();
        assert!(after_encode < start);
        let text = "Riverbend radio club";
        let packed = crate::stx::encode(text).unwrap();
        assert_eq!(crate::stx::decode(&packed).unwrap(), text);
        assert!(remaining() < after_encode);
        let card = crate::starter::card(&json!({"template": 4, "slots":{"grid": "AA00"}})).unwrap();
        assert!(!card.is_empty());
        let filled_card = crate::starter::card(&json!({"template": 4, "by_ref":false, "slots":{"grid": "AA00"}})).unwrap();
        assert!(!filled_card.is_empty());
        let after_card = remaining();
        assert!(after_card < after_encode);
        {
            let _nested_receive = Scope::enter();
            assert_eq!(remaining(), 0);
            assert!(!charge(1));
        }
        assert_eq!(remaining(), after_card);
        assert!(charge(after_card));
        assert_eq!(crate::encode_doc(&doc).unwrap_err(), "authoring value exceeds work or nesting limit");
        drop(_author);
        assert_eq!(remaining(), 0);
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
        let low_scope = Scope(true, false, crate::stx::Scope::enter());
        let partial = decode(&wire, Policy::Reject).expect("bounded, scoped outcome");
        assert_eq!(remaining(), 0);
        let charged = cap.checked_sub(remaining()).expect("no increase");
        assert!(charged <= cap);
        assert_eq!(partial.value["chunks"].as_array().unwrap().len(), 1);
        assert!(partial.value["warnings"].as_array().unwrap().iter()
            .any(|w| w.as_str().is_some_and(|text| text.contains(EXHAUSTED))));
        drop(low_scope);
    }
    // Compare the same healthy TABLE and REPEAT card at each implementation's
    // own measured cost. Never override a production limit or modify the wire.
    #[test]
    fn reviewed_table_budget_outcomes() {
        use crate::decode::{decode, Policy};
        use serde_json::{json, Value};

        let python = std::env::var_os("SCRIBE_PYTHON").unwrap_or_else(|| "python3".into());
        let output = std::process::Command::new(python)
            .arg(concat!(env!("CARGO_MANIFEST_DIR"), "/../../conformance/security/make_receive_smoke.py"))
            .arg("--budget-outcomes")
            .output().expect("run the reviewed table reference");
        assert!(output.status.success(), "table reference failed");
        let reference: Value = serde_json::from_slice(&output.stdout).unwrap();
        let hex = reference["wire"].as_str().unwrap();
        assert!(!hex.is_empty() && hex.len() <= 1024 && hex.len().is_multiple_of(2));
        let wire: Vec<_> = hex.as_bytes().chunks_exact(2)
            .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
            .collect();

        for (name, policy) in [("strict", Policy::Reject), ("best_effort", Policy::BestEffort)] {
            let spent = {
                let _scope = Scope::enter();
                assert!(decode(&wire, policy).unwrap().complete_parse);
                LIMIT.checked_sub(remaining()).unwrap()
            };
            assert!(spent > 1);
            let mut rows = Vec::new();
            for short in [false, true] {
                let _scope = Scope::enter();
                let allowance = spent.checked_sub(usize::from(short)).unwrap();
                assert!(charge(LIMIT.checked_sub(allowance).unwrap()));
                let doc = decode(&wire, policy).expect("bounded table outcome");
                assert_eq!(remaining(), 0);
                assert_eq!(denied(), short);
                assert_eq!(doc.complete_parse, !short);
                assert_eq!(doc.value["undecodable"], json!([]));
                let chunks = doc.value["chunks"].as_array().unwrap();
                let types: Vec<_> = chunks.iter().map(|c| &c["type"]).collect();
                let drawings: Vec<_> = chunks.iter().filter(|c| c["type"] == "D").map(|c| {
                    let ops: Vec<_> = c["ops"].as_array().unwrap().iter().map(|op| &op[0]).collect();
                    json!([c["pass"], ops])
                }).collect();
                let warnings: Vec<_> = doc.value["warnings"].as_array().unwrap().iter()
                    .map(|w| w.as_str().is_some_and(|s| s.contains(EXHAUSTED))).collect();
                rows.push(json!({"denied": denied(), "warnings": warnings, "chunks": types, "drawings": drawings}));
            }
            assert!(json!(rows) == reference[name], "table budget outcomes differ under {name}");
        }
    }

}
