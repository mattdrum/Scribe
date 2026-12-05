# ADR 0050: Separate successful exact spend from refused global work

**Status:** accepted direction for draft #64; not a Phase 5 freeze.

**Decision (R64-06):** admit before staging, bound reassembly, charge nested work to the enclosing ledger. Exact zero after a successful debit can commit. Actual global refusal rolls back, never refunds, stops dispatch and preserves earlier output with a notice. Local failure does not imply global refusal. No wire or byte-cost change.

**Alternatives:** treating exact zero as refusal discards completed work; refunding failed work or resetting nested scopes defeats the cumulative bound. Do not freeze implementation prices as capacities.

**Conformance to build:** compare exact spend without a later request, same spend with a next refused debit, local failure with good sibling, nested and failed-work debits, transactional state/output rollback, and at-limit/one-past ingress and reassembly. Keep compatible ADR 0009 limits; confirm cross-runtime isolation and measurements before new numeric guarantees.
