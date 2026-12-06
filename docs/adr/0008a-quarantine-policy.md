# 0008A. Quarantine, provisional installation and conflicting resource identities

**Decision owner:** Matthew. **Status:** V1 policy approved for this draft, 2026-12-06.
This addendum completes the local trust policy in [ADR 0008](0008-publishing-vs-distribution-authority.md).

## Admission and installation

Receipt of an unknown file puts it in quarantine under the SHA-256 of its bytes. The default
decision on provisional installation is **deny**. To grant an exception, the station must show
a warning identifying the **hash, acquisition source and size in bytes** of the particular item.
The user must explicitly select that item after seeing its warning. Silence, pinning for retention,
approving a different hash and remembering a source do not authorize a provisional installation.
An approved item stays in the isolated provisional namespace specified by ADR 0008.

An unambiguous match of both size and SHA-256 against a trusted manifest is the existing canonical
admission path. An unknown file may therefore be promoted after receipt. A trusted match identifies
canonical bytes and does not require provisional approval. Conflicting assignments follow the
separate decision below.

## Storage

| User-configurable setting | Default |
|---|---:|
| Maximum stored quarantine bytes | 64 MiB (67,108,864 bytes) |
| Maximum stored quarantine items | 1,000 |
| Retention | 30 days |
| Eviction order | Oldest eligible item first |
| Keep an individual item | User pin |

Enforce both capacity ceilings. Reaching either ceiling is sufficient to require space management
before admitting bytes that would exceed it. Expire eligible items older than the retention window.
If capacity still needs to be freed, evict unpinned items in the configured order until both
ceilings hold. Compare the age of distinct items held in quarantine; fetching more copies of the
same content does not create additional hash-addressed items. User-pinned items survive retention
and capacity pressure. If pins exhaust the available capacity, report the capacity condition and
leave the pins intact. A user can change settings or explicitly unpin an item.

## Conflicting trusted manifests

Two trusted manifests can name the same canonical destination (including version and companion
filename) and identify different bytes. On detecting the conflict, keep both available candidates
in quarantine and surface the destination, competing identities and trust evidence. Require the
user to choose before resolving the conflict. Show missing bytes as unavailable when only a
manifest claim has arrived.

Present competing evidence in the following order.

1. User-pinned identity.
2. Manifest whose signature verifies under a user-trusted key.
3. Other trusted manifest.

A higher rank does not select an item automatically. Receipt or publication time cannot break a tie
or outrank trust. An equal hash and size from two trusted sources corroborate one identity. A user
choice resolves only the disputed destination. A pin protects an item from eviction; it cannot
silently authorize installation or decide a conflict.

## Conformance

The vectors cover missing warning fields, consent for a different item, trusted promotion,
independent capacity ceilings, retention, pins under pressure, conflicts of unequal and equal
rank and explicit resolution. Their small configured quotas exercise the same decisions as the
defaults. The policy applies to station behavior; cache layout, warning wording and UI placement
are implementation details. [Machine-readable vectors](../../conformance/security/quarantine-policy.json)
