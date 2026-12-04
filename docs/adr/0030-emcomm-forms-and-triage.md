# 0030. Versioned EmComm forms, inventories and triage reports

**Status:** proposed for Phase 2 checkpoint, Tier 1.

## Context
Existing ext 68 v1 form parser is schema-shaped, not generally field-skippable. The selected common form reference targets are useful only if exact editions encode the same data and unknown types still degrade safely.

## Decision
Use ext 68 and optional TPLREF keyed form versions rather than separate opcodes. Baseline ICS-205/213 stay unchanged; design candidates 202/203/204/207/209/210/215/217A/218/220; preserve official form edition, row identity/order and arbitrary safe text as appropriate. Separate checked/unanswered/unknown states, field unit and provenance. Inventory/213RR: row ID, item code or literal, qty/unit/status; SAR grid status and reported POD refer to known MAREA cells without modifying MAREA bytes. Include common fictional damage assessment and check-in; compare pinned references versus inline form, not layout duplication.

Triage card represents a reported observation only: site-scoped opaque patient label, reported START class, reported rates/duration with units, mental state code, coarse position and observation time, transport status. It does not infer classifications, diagnoses or decisions, and missing is never “normal.” Keep consent/local privacy separate, fictional fixtures and no personal data. Viewer-native confirmed replies/tallies follow ADR 0024.

Use [FEMA ICS forms](https://training.fema.gov/emiweb/is/icsresource/icsforms/) as schema reference; verify rights and pin canonical form/RTLT editions before bundling. Exact matching semantic table yields labels, missing table yields typed values/IDs and notice, with optional ALT. 0 B when absent.

## Alternatives rejected
- **One opcode per form or always draw full forms:** rejected; duplication and lost editable fields.
- **Drop a new field into legacy ext 68 v1 or change its field width:** rejected; unknown field width is not self-describing. New forms needing field-level skip require a separately bounded representation; exact carrier/version **UNDECIDED**.
- **Auto-decision or dynamic rules for triage:** rejected; value records only with human workflow outside the card.

## Wire layout, byte costs and budget-gate impact
Existing ext 68 v1: version byte, flags byte (box b0, dictionary list b1), optional box/list, u form ID, u nfields and schema-shaped field ID/value pairs; unrecognized form/field/code causes record skip with notice. Legacy 2020 day/minute fields and layout stay unchanged. Empty ICS-213 body **4 B** per §32.6; with short ext68 framing + default header **12 B stream / 20 B file**, without drawing. Existing whole-file examples ICS-213 709→258 B, six-channel ICS-205 541→298 B are spec examples, not fresh results. Candidate independently bounded new typed row with presence states and signed 2025 time, clear unknown/inapplicable; a TPLREF class-3-style slot costs `V(key)+V(type)+V(length)+V(sem_ver)+value bytes` (hypothetical 5 B value = **10 B** with 2+1+1+1 B header portions, assuming length includes sem_ver). Exact field IDs/limits, carrier/version and MAREA reference selector **UNDECIDED**. No fees on absent forms; compare full stream/repeated rows/common-form pin amortization and verify 1,281 same-input slots ceilings.

## Core, Standard and Full degradation
**Core** legacy unrecognized schema notice vs bounded new typed raw fields/ALT when available; never mislabel edition/triage readings. **Standard** exact edition forms/rows printable through L1, with data/notice for missing optional assets. **Full** may edit, display official data and show explicit replies, retains exact form fields/version and does not dispatch.

## Required conformance vectors (planned, not built)
- `form_legacy_unknown`: skip entire legacy form with notice, retain neighboring independent chunks.
- `form_new_independent_unknown`: new independently bounded field/row preserves opaque bytes and later ordered safe fields.
- `form_exact_edition_no_table`: wrong edition never substitutes; numbered values or notice.
- `triage_missing_not_zero`: explicit zero preserved, absent reported unknown, status uses recorded category only.
- `sar_cell_out_of_bounds`: missing/overflow cell cannot produce wrong region; repeated row bounds and all listed fictional form variants.
- `form_reference_cold_warm_budget`: phase3 matched form and referent acquisition measured against inline, with pinned edition check and old budget untouched.

Additional source/evidence gate: Sparse/full per-template fictional fixtures, validity/presence, row/cell ordering, repeat rows, unknown field skip/raw preservation, missing table, unknown health status vs zero, printable/static Core and exact same-input slot budget. No deployment/clinical/radio qualification.

## Security, privacy and Part 97
No medical decision/diagnostic or dispatch algorithms, no personal-data samples, and no implicit publish or remedy. A licensed source/schema isn't permission to send operational or sensitive data; separate privacy/Part 97 review before deployment, no TX here.

## Open questions
**UNDECIDED:** exact official editions/resource licensing; form/carrier/schema IDs and row bounds/status; inventory precision and MAREA binding; safe location defaults, publication/consent and exact preview; compare later Phase 3 cost before adoption.

## Release-notes line (when implemented)
Adds versioned EmComm form, inventory and reported-triage decisions with edition-safe fallback.
