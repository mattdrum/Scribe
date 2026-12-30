# 0025. Logbook records in the ext 70 namespace

**Status:** proposed for Phase 2 checkpoint; ext 70 carrier is the maintainer decision.

## Context
ADR 0014’s draft LOGREC/LOGBATCH raw AB/AC conflict with the existing WPT/ROUTE allocations. A5 legacy QSO and ext 67 are already deployed ways to show a simple card; ext 70 provides bounded optional richer logbook records without changing either.

## Decision
Carry logbook semantics in length-delimited optional extension **70**, not raw AB/AC (those are WPT/ROUTE). Compare typed single and bounded batch forms with existing A5 and template references; keep desktop SQLite/query and ADIF file I/O local under explicit viewer actions. Do not redefine A5, auto-import a received object into a log or infer a QSL confirmation from transport ACK. Missing ext 70 support does not stop unrelated drawing; use labeled known values, optional ALT or honest notice.

Candidate body/version decisions: independent length-bounded rows, preserve order and unknown fields; normalized band/mode with carry-through ADIF tags when supported, distinguish station/contact, sent/received confirmation, signed epoch seconds for new time fields, UTC for interchange and explicit unknown/missing rather than lossy defaults. Set bounded text/row limits after the fictional schema/size comparison; V1 wire row IDs and enum values remain ADR review items.

## Alternatives rejected
- **Reuse raw AB/AC:** rejected, existing waypoints/routes would misdecode.
- **Change A5 encoding or make all richer forms TPLREF-only:** rejected, would change legacy semantics or make data interpretation contingent on a renderer/template pack rather than preserving log fields. Existing A5 remains useful.
- **Transmit SQLite/query instructions or import received records automatically:** rejected; persistent state and executing queries belong to an explicit local viewer action; no card chooses what to log.

## Wire layout, byte costs and budget-gate impact
Decided carrier: ext **70** in an ignorable `x` chunk. Existing framing is `type, u payload_len, u ext_id, body, CRC16`; ext 70 is `46` hex, 1 B in ULEB128. For body length N, incremental stream cost `1 + width_u(1+N) + 1 + N + 2` = **N+5 B** for **N≤126**, **N+6 B** for N=127–16,382. A standalone default stream adds 3 B; file adds 8 B magic. No body/header added to any unrelated object. Body version, subtype, field IDs, optional fields and whether per-row lengths use `u` are **UNDECIDED**. Candidate semantics: exact immutable record/time/provenance, scoped batch count and row boundaries, retained unknown opaque slots, no query language. Price repeated row overhead locally, not assuming implicit body bytes are free.

## Core, Standard and Full degradation
**Core** skips intact optional carrier without losing unrelated chunks, renders independent registry text/ALT/typed fields when available, no log import. **Standard** reads known data/batches, distinguishes operator confirmation vs technical ACK; unknown body type stays raw/incomplete. **Full** may expose exact-file ADIF mapping and review/export as a viewer action, never a command from the object. All preserve opaque frames.

## Required conformance vectors (planned, not built)
- `ab_ac_unchanged`: original WPT and ROUTE decode exactly as baseline, followed by an X-carrier-independent suffix.
- `ext70_optional_old_viewer`: ignores ext 70 by outer length while retaining subsequent draw content and raw bytes.
- `logbook_adif_round_trip`: fictional contact/station separately, UTC crossing, unknown optional ADIF field and independently sent/received QSL confirmations retained.
- `logbook_bounded_batch`: valid mixed rows, unknown version, over-limit count, truncated last boundary yields specified discard/incomplete, never local mutation.
- `logbook_gate`: absent costs 0 B across old fixtures; report single/batch optional costs vs existing A5 without shrinking its semantics.

Additional source/evidence gate: AB/AC existing old vectors unchanged, unknown ext skipped, known aggregate/vector valid and malformed bounded fields, round-trip for fictional ADIF records and exact byte preservation for opaque additions. No ext bytes when absent. Source: [ADR 0014 draft](https://github.com/mattdrum/Scribe/pull/47) and [#60](https://github.com/mattdrum/Scribe/pull/60).

## Security, privacy and Part 97
No executing queries, no automatic imports, no side effects or remote URLs, no sender-authorship inference from CRC or object ID. Use fictional records. Human confirmation is not a broadcast/reply authorization; no TX here.

## Open questions
**UNDECIDED:** version/subtype values, future row classifier and limits, exact ADIF tags and alias table, rendering and presence of normalized ADIF residual, bounds/defaults and unknown record behavior *inside* ext 70. Ext 70 carrier choice is settled; no registry file is changed by this draft.

## Release-notes line (when implemented)
Rich logbook records use optional extension 70 while retaining the existing waypoint, route, and legacy QSO encodings.
