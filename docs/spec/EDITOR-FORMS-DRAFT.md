# Editor milestone: registry-driven forms (draft)

A first offline authoring workflow for the packaged app shared by the viewer's desktop and Android wrappers. This is not the full ADR 0013 editor milestone. There are no wire, registry, ID, signing, release, or TX changes. The public Pages editor does not gain authoring in this draft.

## Current scope

- **Fill a form** selects among the ten schemas in the bundled forms registry. Their field keys, labels, types, choices, and table columns drive one editor and one codec. Fields for time, datetime, or table times are explicitly UTC. Coordinates accept up to five decimal places; frequency uses MHz, with the existing 100 Hz representation; no implicit rounding. Place text is kept as entered using the existing literal representation; it is not presented as a verified dictionary match.
- The editor uses growing multiline fields with no inner scroll, choice lists, optional yes/no checkboxes, and add/remove rows for tables. Unanswered, Yes, and No are distinct; unchecked alone does not imply No. Signed approvals or autograph images are not authored; approval name/title are optional, reported and unverified.
- **Preview filled fields** presents all decoded values and actual .sbrd file bytes. **Read form fields** verifies full framing/CRCs and shows one supported typed form. Opening or saving a received form does not alter its bytes. An unsupported or incomplete form never gains a typed-reply action.
- A linked reply is offered for the approved ICS-213 reply workflow, not globally. It uses the existing short reference, saves a separate object and does not rewrite the original. It is not evidence of authority. Other schemas do not gain reply semantics by having a text field named “reply.”
- The current editor limits each authored text field to 4,096 UTF-8 bytes and each table to 64 rows, with a bounded authoring request and checked encoding. These are local limits, not new format limits. Display and decoded file values remain distinct from a particular form-control widget.

## Surveys and custom forms: required follow-up, not claimed by this draft

- A control is presentation, not a wire type. Allow an ordinary form author to choose a checkbox, choice list, editable combo where free text is allowed, or another accessible control independently of the stored value definition. For surveys include single choice, multiple choice, optional booleans, tables and free text; do not reinterpret empty as false or pack a selection into a string the receiver must guess.
- Custom forms need a local declarative designer and versioned library: stable field keys, bounded field/choice counts, no executable content, immutable saved revisions, preview, import/export, tag/favorite/pin, and operator-confirmed saving of received designs. An older stored reply must resolve against its original schema version. Reuse the same editor controls and validation as the bundled forms.
- Keep any on-air custom schema or survey interactions behind the accepted extension rules and separate approval. Per ADR 0013 / the V1 review, optional controls do not change base semantics, static fallback must remain readable, and unrecognized schema must not be mistaken for a known bundled form. No ad hoc ext 68 IDs, automatic fetch/install, hidden state, or new transmission behavior. Qualify a fictional survey and custom form with low-bandwidth, offline, missing-schema, and cross-renderer tests before claiming interoperable authoring.
- Still open: crash recovery/edit history, edits of arbitrary received forms, formal style choice, broader template/style/theme picker, symbol art, and OTA. Native devices and phone software keyboards are not yet qualified.

## Manual and automated checks

1. ICS-213: complete required fictional fields on a phone, grow and expand a long multiline message, preview, save and reopen it, then save a linked reply. Verify original bytes and the reply target. Confirm unsaved changes are warned about and an incomplete original has no reply action.
2. ICS-214: add two activity rows, one sparse, and confirm the exact order, dates and text survive a save/reopen. Verify no ICS-213-style reply action appears.
3. SKYWARN: use event and measurement choice controls, typed coordinates and integer wind, and confirm the received fields independently. Invalid coordinates must be rejected rather than silently normalized.
4. ICS-206: try optional yes/no checkboxes as not answered, Yes and No, and verify that an unanswered field is omitted while explicit No is retained. Repeat with the same type in a table.
5. The Chromium tests cover touch and a reduced keyboard-like viewport. Repeat on actual Android Chrome and iOS Safari with the keyboard open before qualification. The independent Python check decodes and re-encodes bytes manufactured by browser WASM, including tables, enums and typed coordinates. No hardware or on-air tests.
