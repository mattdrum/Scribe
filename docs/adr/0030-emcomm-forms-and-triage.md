# 0030. Versioned EmComm forms, inventories and triage reports
**Status:** proposed for Phase 2 checkpoint, Tier 1.

## Decision
Use ext 68 and optional TPLREF keyed form versions rather than separate opcodes. Baseline ICS-205/213 stay unchanged; design candidates 202/203/204/207/209/210/215/217A/218/220; preserve official form edition, row identity/order and arbitrary safe text as appropriate. Separate checked/unanswered/unknown states, field unit and provenance. Inventory/213RR: row ID, item code or literal, qty/unit/status; SAR grid status and reported POD refer to known MAREA cells without modifying MAREA bytes. Include common fictional damage assessment and check-in; compare pinned references versus inline form, not layout duplication.

Triage card represents a reported observation only: site-scoped opaque patient label, reported START class, reported rates/duration with units, mental state code, coarse position and observation time, transport status. It does not infer classifications, diagnoses or decisions, and missing is never “normal.” Keep consent/local privacy separate, fictional fixtures and no personal data. Viewer-native confirmed replies/tallies follow ADR 0024.

Use [FEMA ICS forms](https://training.fema.gov/emiweb/is/icsresource/icsforms/) as schema reference; verify rights and pin canonical form/RTLT editions before bundling. Exact matching semantic table yields labels, missing table yields typed values/IDs and notice, with optional ALT. 0 B when absent.

## Evidence
Sparse/full per-template fictional fixtures, validity/presence, row/cell ordering, repeat rows, unknown field skip/raw preservation, missing table, unknown health status vs zero, printable/static Core and exact same-input slot budget. No deployment/clinical/radio qualification.
