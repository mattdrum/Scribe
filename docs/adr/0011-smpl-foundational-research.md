# 0011. SMPL: composable protocol definitions, investigated as a foundation

**Status:** proposed (research). No implementation in the alpha. **Relates to:** ADR 0008 (governance
and distribution of definitions), ADR 0009 (resource limits), ADR 0010 (the 1.0 freeze waits for this).

**Context.** Every new application today (equipment lists, lexicon text, starter packs, forms) needed a
new extension and new receiver code. A receiver in the field is updated rarely, if ever. If SCRIBE could
carry small, compact *definitions* of new message types, built from a minimal and stable set of
composable primitives, a new application protocol would need no change to the native receiver. That
would make SMPL a foundational capability of SCRIBE rather than one more extension, and it bears
directly on which operations should stay native (ADR 0010).

**Objective.** A minimal, stable set of composable primitives capable of expressing future application
protocols without modifying the native receiver, maximising useful information per transmitted bit while
keeping the permanent core small.

**Proof-of-concept acceptance criteria.** The PoC passes only if it demonstrates all of:

1. Creating an entirely new application protocol without modifying the receiver implementation.
2. Composing existing tools into new reusable tools.
3. Recursive composition of tools, subject to bounded execution and dependency constraints.
4. A compact binary representation of protocol definitions.
5. Acquiring missing definitions over a simulated bandwidth-constrained transport.
6. Deterministic semantic interpretation across Python and Rust (same vectors, same results).
7. Continued operation without access to the authoritative registry.
8. Graceful degradation when definitions or dependencies are unavailable.
9. Preservation of the original meaning of historical documents (a message keeps meaning what it meant
   when sent, after definitions are revised).

**Trade-offs to measure, not assume.** Computational expressiveness; interpreter complexity (lines of
code, both languages); security (the resource limits it needs, in the form of ADR 0009, and what can be
proved about them); definition size; runtime efficiency. Each design option is reported on all five.

**Design guard rails.**

- Avoid unnecessarily specialized primitives: a primitive earns its place by being used by several
  unrelated protocols in the PoC.
- Do not pursue computational universality at the expense of practical communications efficiency.
  Bounded execution is a requirement (criterion 3), not an afterthought.
- Definitions are resources under ADR 0008: canonical through the registry, distributable over any
  channel including RF, provisional and isolated when unknown.

**Metric: lifetime transmission cost.** For a protocol *P* used for *n* messages:
`cost(P, n) = definition acquisition bytes + dependency acquisition bytes + sum of message bytes`,
including retransmission overhead on the simulated link. Compare against (a) the same protocol as a
native extension (0 acquisition bytes, but a receiver release), and (b) generic encodings
(CBOR, compressed text). Report the break-even *n* and the cost when the receiver already holds the
definition.

**Process.** Time-boxed (ROADMAP step 3). Go or no-go from the measured numbers. The result feeds step
5: re-evaluating the native instruction set.

**Consequences.** Until the result is in, no new specialized native instructions and no dictionary
expansion (ADR 0010). If the result is no-go, the record says why and the 1.0 freeze proceeds on the
current core.
