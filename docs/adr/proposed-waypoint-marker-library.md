# Proposed ADR — Filled waypoint markers and installed library identity

**Status** Draft for review. The examples use the existing V1 encoding.

### Decision requested

Keep library 10 indices 0–48 and their USE IDs 512–560 as waypoint markers. Preserve each GPX name, APRS mapping and anchor. Keep general 129 as the line Yagi; waypoint 539 places the same subject inside a radio marker. Adopt the compound artwork for authored maps. Consider registration of a separately versioned library 10 after the visual review. A receiver that advertises the issued hash must continue to reproduce the issued bodies.

### What V1 already carries

A symbol inherits drawing state. Its body can scope a paint or width and call another symbol. A sender can emit `FILL face; STROKE glyph; USE compound` inside a saved drawing state. The compound locally draws its cased frame and calls the centreline glyph after restoring the caller’s stroke. The author resolves named colours at the placement. A new pair of casing paints can require a new local wrapper while sharing the same inner definition. One document can therefore show two differently coloured instances of the same subject.

A nonzero document-local ID works with GEOMARK on both receivers. The WPT record still stores the issued library index, retaining the feature identity for export. A plain MWPT command asks for the installed waypoint library and carries only the record selector, flags and size. [V1 §§3–5, §15 and §23](../../spec/scribe-1.0.md) · [Library table](../../spec/appendix-libraries.md)

### Minimum future change

For new installed art, issue a new library version/hash with the same assignments. Describe the casing defaults, anchors and dependencies in the library manifest. Retain the old version for pinned documents and use the existing mismatch policy on an older receiver. A stock reference would then cost the original reference bytes. Document-local compounds remain the V1 path for custom per-placement paints.

A single V1 USE has no variable-length list of named paint parameters. Automatic recolouring of already transmitted bytes whenever the receiver switches its UI theme would require a separate receiver-side contract. The pilot resolves roles at authoring time. No opcode, reserved ID, recipient UI-theme dependency or reinterpretation of a pinned MWPT is proposed for this package. [Authoring guide and map proofs](../review/map-site/README.md)
