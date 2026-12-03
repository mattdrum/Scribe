# 0010. The alpha freeze is a compatibility freeze, not the 1.0 architectural freeze

**Status:** accepted. **Spec:** §3 ("The core grammar is frozen" paragraph), §9, §23. **Relates to:**
ADR 0011 (SMPL).

**Context.** The draft spec said "the core grammar is frozen", and the first ROADMAP marked §3 stable on
that basis. That promise is stronger than the evidence. The SMPL research (ADR 0011) may show that some
native operations are better expressed as composable definitions, or that a few primitives are missing.
Freezing the grammar for ever before that research would lock in whatever the alpha happens to contain.

**Decision.** There are two freezes, with different promises.

1. **Alpha compatibility freeze (now).** Every stream that decodes under this alpha keeps decoding,
   with the same meaning, in later alphas, wherever that is practical. The conformance vectors
   (`conformance/`, `spec/vectors/`) pin it. A change that breaks a vector needs a reason in the commit
   message, a new or changed vector, and an entry in the release notes. Version byte 1 is not reused for
   a different grammar. In practice this means: no renumbered opcodes, no changed field encodings, no
   removed chunk types.
2. **1.0 architectural freeze (later).** The permanent freeze of the core grammar, after which only
   extensions, libraries and dictionaries grow (§23). It happens only after the SMPL proof of concept
   has been evaluated and the native instruction set re-evaluated against its results (ROADMAP steps 3
   and 5). Until then the core may still gain a primitive, or have an op re-expressed as a definition
   (behind a version bump and with a compatibility path for alpha streams).

Meanwhile, per Matthew: no new specialized native instructions and no dictionary expansion until SMPL
has been evaluated. Fixes to existing behaviour are allowed.

**Consequences.** The spec's "frozen" wording is read as the alpha compatibility freeze. ROADMAP lists
§3-§9 as "stable (alpha compatibility)" rather than "permanent". The decision rule of §9 (what goes in
the core) is provisional until step 5.
