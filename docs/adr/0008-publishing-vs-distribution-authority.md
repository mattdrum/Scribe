# 0008. Publishing authority is separate from distribution authority

**Status:** accepted. **Spec:** §24, §28.9-§28.10, §32.3-§32.3.1, `spec/registry.md` ("Authority and
reserved namespaces").

**History.** Revised before the alpha merged (Matthew, review of PR #16). The first draft said that a
resource learned over the air is never fetched or installed. That was too restrictive: on a grid-down
net, RF is the only channel there is.

**Context.** SCRIBE messages name things the receiver must already hold: extension ids, dictionaries
and their versions, template packs, libraries, originators. Two separate questions get mixed up:

1. *Publishing authority*: who decides what dictionary 3 version 2 **is**, or what extension 67
   **means**. If a message could decide that, one hostile packet could redefine a code for everyone.
2. *Distribution authority*: which channels may **carry** the bytes of such a resource to a station.
   If only HTTPS may carry them, a station that never sees the internet can never decode a newer
   message, which defeats the point of a radio format.

**Decision.**

The alpha template library has a release-specific rule (ADR 0013 §8.1). Its inventory and objects, including dictionary 7 and its companion, come only from the installed app. Refuse separate downloads, local imports, cached copies and OTA library objects, including provisional installation. The general distribution rules below apply to other resources.

- **The registry is the source of truth.** Publishing authority belongs only to the specification,
  the registry (`spec/registry.md`, `spec/dictionaries/manifest.json`) and the publishers it names.
  A canonical resource is identified by its registry identity (for a dictionary: id, version, size and
  SHA-256 in the manifest; for an extension: its registry row).
- **Any channel may distribute.** HTTPS, a file copied from a USB stick, Winlink, PARTS over RF and a
  neighbour's FETCH reply are all acceptable carriers. RF distribution is a secondary, contingency path
  that stations MUST be able to use to retrieve missing canonical resources; it is never the
  authority.
- **Identity survives the channel.** A resource whose bytes match an entry of a manifest the station
  already trusts (bundled, or verified with a trusted Ed25519 key) is that canonical resource, however it
  arrived. Checking it is the same check as for HTTPS: size, SHA-256, and the signature when the station
  holds a trusted key.
- **Receipt alone confers no authority.** Bytes that match no trusted manifest entry are an *unknown
  resource*. A station MAY acquire it, MUST quarantine it, MAY validate it, and MAY install it
  according to its local trust policy, but only as a **provisional** resource.
- **Provisional resources live in isolated namespaces.** A provisional resource is stored apart from
  canonical ones, keyed by its own hash; it never satisfies a lookup for a canonical id, never replaces
  or shadows a canonical version, is never redistributed as canonical, and is shown to the user as
  provisional. If the registry later publishes the same bytes, the station promotes it by the hash
  match, not by anything the sender said.
- **Reserved namespaces** (unchanged) keep experiments from colliding with assigned ids: ext ids
  4096-16383 local/experimental, 16384-65535 third party, 65536 and up reserved; dictionary ids 0-63
  core, 64-1023 third party, 1024 and up local/experimental.

**Consequences.**

- An unknown id in a stream is still skipped or rejected by the class rules (§3.1.1, §3); naming an id
  never installs anything. What changes is that a station may now go and *get* the resource over RF.
- A valid signature on a message proves who signed it, not that its content is canonical.
- The alpha's reference code implements the canonical path (HTTPS with the manifest checks of §32.3,
  bundled data). It does not yet implement RF retrieval, quarantine or provisional installs; those rules
  are normative for implementations that accept resources from other channels, and the wire format for
  asking for a resource over RF is roadmap step 4 (`ROADMAP.md`).
