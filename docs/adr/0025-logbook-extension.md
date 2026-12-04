# 0025. Logbook records in the ext 70 namespace
**Status:** proposed for Phase 2 checkpoint; ext 70 carrier is the maintainer decision.

## Decision
Carry logbook semantics in length-delimited optional extension **70**, not raw AB/AC (those are WPT/ROUTE). Compare typed single and bounded batch forms with existing A5 and template references; keep desktop SQLite/query and ADIF file I/O local under explicit viewer actions. Do not redefine A5, auto-import a received object into a log or infer a QSL confirmation from transport ACK. Missing ext 70 support does not stop unrelated drawing; use labeled known values, optional ALT or honest notice.

Candidate body/version decisions: independent length-bounded rows, preserve order and unknown fields; normalized band/mode with carry-through ADIF tags when supported, distinguish station/contact, sent/received confirmation, signed epoch seconds for new time fields, UTC for interchange and explicit unknown/missing rather than lossy defaults. Set bounded text/row limits after the fictional schema/size comparison; V1 wire row IDs and enum values remain ADR review items.

## Evidence
AB/AC existing old vectors unchanged, unknown ext skipped, known aggregate/vector valid and malformed bounded fields, round-trip for fictional ADIF records and exact byte preservation for opaque additions. No ext bytes when absent. Source: [ADR 0014 draft](https://github.com/mattdrum/Scribe/pull/47) and [#60](https://github.com/mattdrum/Scribe/pull/60).
