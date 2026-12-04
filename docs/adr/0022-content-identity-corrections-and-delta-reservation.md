# 0022. Authoritative identity, corrections, and reserved patches
**Status:** proposed for Phase 2 checkpoint.

## Decision
- Object ID is full SHA-256 SCRIBE-ID1 over the exact framing in [ADR 0003](0003-ref-chunk-and-message-id.md): domain, version, libset/list and ordered chunk type (including compression), encoded lengths and carried payload; omit magic, caps and CRC per the existing rule. Transfer ID, hops, TTL and cache freshness are transport metadata outside this domain. A partial, damaged or salvaged preview never receives a complete object ID, authorizes a correction or serves as a patch base.
- Four-byte prefixes are only human-scale reply pointers. Use at least eight bytes for human-visible correction/base references; ambiguous prefixes do not resolve. Any future automatic apply uses the full 32 B object ID. An ephemeral handle is not an identity: resolve in the correct scoped cache to the full ID, or decline.
- An unverified correction appears as a reply; never replace from META AUTHOR, callsign hash, mere SIG presence or digest ordering. Replacement requires a verified signature to a trusted key and the exact target; the trust model is post-alpha, so no authoritative in-place replacement ships in pre-alpha. ACK/transport state and QSL/user confirmation stay separate.
- Reserve a length-delimited general object-patch extension hook and ID candidate in the registry (recommend hold **74**, subject to live namespace reconciliation), with **no patch protocol or automatic merge in V1**. TELEM keyframe deltas are typed schema data under a different namespace. Preserve original raw frames for forwarding; do not regenerate unknowns from canonical IR. Findings [#62](https://github.com/mattdrum/Scribe/pull/62): canonical copying changed one valid optional-extension object from 144→118 B and changed its ID; that is not a budget saving.

## Evidence
Verify full hash/known-answer, prefix ambiguity, distinct raw/canonical paths, lost chunk and unknown-extension preservation in Phase 4. Confirm no spoofed or unverified correction replaces or becomes privileged. Reserve the future hook without attaching bytes to unrelated objects.
