# Architecture decision records

One short file per decision that other parts of SCRIBE depend on. Format: context, decision,
consequences. A record is never edited to change the decision; a later record supersedes it.

| # | Decision | Status | Spec |
|---|---|---|---|
| [0001](0001-chunks-and-crc.md) | Chunks with a per-chunk CRC-16 | accepted | §3 |
| [0002](0002-capability-bit-classes.md) | The class of a capability bit is its position | accepted | §3.1.1 |
| [0003](0003-ref-chunk-and-message-id.md) | REF chunk and a content-derived message ID | accepted | §28 |
| [0004](0004-versioned-dictionaries-signed-manifest.md) | Immutable versioned dictionaries, signed manifest | accepted | §32 |
| [0005](0005-template-by-reference.md) | Template-by-reference (ext 67) | accepted | §31 |
| [0006](0006-receiver-side-basemap.md) | The basemap lives on the receiver | accepted | §15 |
| [0007](0007-fm-bulletin.md) | FM audio bulletin | in progress | §33 (not yet in the spec) |
| [0008](0008-ota-receipt-confers-no-authority.md) | Receiving something over the air never makes it canonical | accepted | §24, registry |
| [0009](0009-decoder-resource-limits.md) | Decoder resource limits are normative | accepted | §21 |
