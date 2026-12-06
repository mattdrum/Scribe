# 0022. Authoritative identity, corrections, and reserved patches

**Status:** proposed for Phase 2 checkpoint.

## Context
[ADR 0003](0003-ref-chunk-and-message-id.md) identifies exact content; #62’s canonical exporter lost an optional body (144→118 B). That demonstrates why visually equivalent or re-rendered scenes cannot be used as identity or as proof of authority.

## Decision
- Object ID is full SHA-256 SCRIBE-ID1 over the exact framing in [ADR 0003](0003-ref-chunk-and-message-id.md): domain, version, libset/list and ordered chunk type (including compression), encoded lengths and carried payload; omit magic, caps and CRC per the existing rule. Transfer ID, hops, TTL and cache freshness are transport metadata outside this domain. A partial, damaged or salvaged preview never receives a complete object ID, authorizes a correction or serves as a patch base.
- Four-byte prefixes are only human-scale reply pointers. Use at least eight bytes for human-visible correction/base references; ambiguous prefixes do not resolve. Any future automatic apply uses the full 32 B object ID. An ephemeral handle is not an identity: resolve in the correct scoped cache to the full ID, or decline.
- An unverified correction appears as a reply; never replace from META AUTHOR, callsign hash, mere SIG presence or digest ordering. Replacement requires a verified signature to a trusted key and the exact target; the trust model is post-alpha, so no authoritative in-place replacement ships in pre-alpha. ACK/transport state and QSL/user confirmation stay separate.
- Reserve a length-delimited general object-patch extension hook and ID candidate in the registry (recommend hold **74**, subject to live namespace reconciliation), with **no patch protocol or automatic merge in V1**. TELEM keyframe deltas are typed schema data under a different namespace. Preserve original raw frames for forwarding; do not regenerate unknowns from canonical IR. Findings [#62](https://github.com/mattdrum/Scribe/pull/62): canonical copying changed one valid optional-extension object from 144→118 B and changed its ID; that is not a budget saving.

## Alternatives rejected
- Reject hash over canonicalized IR, graphics or local assets: removes opaque bytes and changes identity.
- Reject “latest hash wins,” claimed authorship, CRC, ACK, 4/8 B prefixes and transport keys as automatic correction authority.
- Reject general V1 patch protocol/mandatory signature fields; reserve the hook, use typed TELEM deltas for observations.

## Wire layout, byte costs and budget-gate impact
SCRIBE-ID1 uses SHA-256 (32 B result), over the existing domain, 1 B version, exact libset/list bytes and each carried chunk type (including compression bit), encoded length and body in order; file magic, caps and CRC bytes are not digest input, but receiver validates completeness and framing/CRC first. Object computation adds 0 B. Existing bare REF is 1 B control + prefix (4 B human reply or 8 B human-visible correction/base) = 5/9 B payload; 3 B default stream + 4 B short-chunk framing gives **12/16 B standalone** (file +8 B). Existing REF’s prefix lengths are 4/5/6/8; optional origin/selector charges measured separately. Future automatic application needs full 32 B identity; explicit full-ID reference cost ≥32 B when carried, but ID carrier/authentication/patch reserved **UNDECIDED** and absent in V1. Do not squeeze it into old REF. 0 B new for transport metadata outside SCRIBE; keep the 1,281 same-input ceilings and track raw vs canonical export separately.

## Core, Standard and Full degradation
**Core** incomplete preview has no object ID; unsupported content reports notice and exact bounded raw preservation. **Standard** may resolve nonprivileged human references, or show unresolved/ambiguous; displays unverified corrections as replies. **Full** can show curated local history but has no valid pre-alpha privileged replacement, no different identity calculation and no overwrite on hash-only match.

## Required conformance vectors (planned, not built)
- `id_rect_kat`: ADR 0003 rectangle retains prefix 1e47b3b2b95ee1be, same full digest raw/file and allowed advisory caps change.
- `id_encoded_framing_distinct`: different bounded opaque or compressed frames, even same pixels, have distinct IDs.
- `id_unknown_passthrough_144`: retained exact 144 B; canonical 118 B exporter result is not an original-preserve pass.
- `id_partial_no_complete_id` and `ref_same_prefix_ambiguous`: no auto action from partial base or colliding IDs.
- `correction_claim_not_authorship` and `patch_reserved_no_apply`: META/larger digest/SIG presence/ACK remain reply/notice, reserve-only general patch never alters a card.

Additional source/evidence gate: Verify full hash/known-answer, prefix ambiguity, distinct raw/canonical paths, lost chunk and unknown-extension preservation in Phase 4. Confirm no spoofed or unverified correction replaces or becomes privileged. Reserve the future hook without attaching bytes to unrelated objects.

## Security, privacy and Part 97
Strictly separate integrity/identity/authority and use fictional fixtures. No implicit local writes, actions or forwarding; ACK and TTL cannot become authenticated data. No privacy by obscuring meaning on RF.

## Open questions
**UNDECIDED:** post-alpha trusted verification/full-ID carriers; candidate reserve 74 and exact skip class; delayed or ambiguous target retention and UI handling. Preserve/canonical fixture divergence remains production work.

## Release-notes line (when implemented)
Preserves SCRIBE-ID1 over complete original framing and keeps unverified corrections as replies.
