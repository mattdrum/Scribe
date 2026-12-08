# 0004. Immutable versioned dictionaries, signed manifest

**Status:** accepted. **Spec:** §29-§32 (§32.1 registry, §32.3 manifest and updates).

**Context.** Codes for equipment, terms, places, forms, weather and phrases save bytes only if both
ends hold the same table. Tables must grow, but a message sent last year must still decode next year,
and a receiver must work with no network at all.

**Decision.** Each dictionary is independent and **append-only**: a published version is never
changed or deleted, and a new version only adds codes. A payload may name the versions it used;
without a list, version 1 is assumed. `spec/dictionaries/manifest.json` lists every file and every
version with size, SHA-256 and URL. An optional detached Ed25519 signature `manifest.json.sig`
covers the exact manifest bytes; a receiver configured with trusted keys rejects a manifest that does
not verify and keeps its cache. A receiver fetches conditionally (ETag), checks size and hash, keeps
all versions side by side, prefers the newest, and falls back to the bundled copy. Updating never
blocks decoding. Codes newer than the installed dictionary draw as placeholders with an *Upgrade
recommended* notice.

**Template library trust amendment.** The template-library master uses the two-key trust section and sequence rules of ADR 0013 §14.2. The alpha policy is **unsigned, app-bundled only**. The installed app supplies the template library, including dictionary 7. Refuse external manifests, cached updates and OTA objects until an app release ships the primary and backup public keys. That later release requires a verified detached signature for independent master updates. The independent dictionary manifest retains its §32.3 layout. [Published manifest schema](../../spec/library/manifest-v1.schema.json)

**Consequences.** Storage grows by one file per version, which is small. No private key lives in the
repository. A message naming a dictionary never installs it; a dictionary file that arrives over any channel is canonical only if it matches a trusted manifest entry (ADR 0008). Expansion of dictionary
content is frozen until after the alpha; the framework is not.

**Pre-alpha exception (2026-12-03).** The maintainer authorized one reissue of the starter v1 preview JSON to remove personal example data. The dictionary manifest records its new size and SHA-256. The compiled template pack retains its published SHA-256. Older pins to the preview JSON are invalid. This exception applies only to this reissue. Future changes require a new version.
