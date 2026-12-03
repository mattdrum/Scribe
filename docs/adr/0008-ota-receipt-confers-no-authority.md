# 0008. Receiving something over the air never makes it canonical

**Status:** accepted. **Spec:** §24, `spec/registry.md` ("Reserved namespaces").

**Context.** SCRIBE is a parser of untrusted input that arrives from strangers on an open channel.
Messages name extension ids, dictionary ids and versions, template packs and originators. If a
receiver learned any of those from a message, one malicious packet could redefine what a code means
for everyone downstream.

**Decision.** The rule: **receipt over the air (or in any file) never confers canonical authority.**
A message may *name* an extension id, a dictionary and version, a pack, a library or an originator;
it can never *define* one for the receiver. Canonical meaning comes only from the specification, the
registry, bundled data, or a dictionary update that passes ADR 0004 (HTTPS, size and SHA-256, and
the signature when the receiver has a trusted key). Data a message carries itself (an inline user
table, a private payload) is scoped to that message and is discarded with it. Namespaces are
reserved in the registry so that experiments cannot collide with assigned ids: ext ids 4096-16383
local/experimental, 16384-65535 third party (assigned by a registry row), 65536 and up reserved;
dictionary ids 0-63 core, 64-1023 third party, 1024 and up local/experimental. These are
documentation-only reservations: no decoder behaviour changes.

**Consequences.** An unknown id in a stream is skipped or rejected by the class rules (§3.1.1, §3);
it is never fetched or installed. Signed streams prove who signed, not that the content is canonical.
