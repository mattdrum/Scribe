# WP0b: QUILL HF/FM card study, no wire allocation

Forward-only research port of #45 on top of WP0a. The original #44 and #45 stay untouched. Both cards are offline examples with fictional values; no application picker, modem, radio, export integration, or TX change.

| Research example | Old #45 draft bytes | Fictional replay | FT8 ceiling | Standalone document |
| --- | ---: | ---: | ---: | ---: |
| [HF landscape](hf-landscape.png) | 47 | 48 | 147 | 587 |
| [FM portrait](fm-portrait.png) | 47 | 48 | 161 | 597 |

The first two byte columns are complete TPLREF payloads, not airtime. The extra byte comes from replacing the previous example with a five-character fictional callsign. The normal budget gate remains 1,281 cases; the two QUILL cases are measured separately, not passed as deployed-registry cases.

## What is carried and what waits

Both layouts are carried as ordinary drawings, including the variant, bit rate, lane, network status, SNR and UTC to the second. The original #45 numeric proposals are isolated in the offline vector checker; nothing imports that table in an app or production library. Production Python and WASM tests show that the old experimental reference retains its original bytes and falls back rather than assigning the unapproved style, mode, or extension slots. No proposed identifier, header order or enum is promoted here. Exact compact-wire authoring and picker behavior remain blocked on written WP1 review; these cards and measurements are not authorization to add allocations.

| #67 path | Bound and behavior | Reproducible check |
| --- | --- | --- |
| By-value drawing | Fixed authoring input and ordinary op set; no new receiver or layout interpreter. Existing ingress, decode and draw ledger. | Strict read/round trip and assertions for the key visible fields. |
| Unknown style and proposed slots | Read via WP0a; use the default style, show extra fields, keep source and independent drawing. No secondary parser in production. | Two production WASM vectors, plus Python preservation check. |
| New algorithms, registries, signatures | None. | Both shipped registry files and the checked-in WASM are unchanged relative to WP0a. |

Commands: `python tools/check_quill_card_research.py --check`, `node conformance/security/check-provisional-quill-wasm.mjs app/web/scribe_core.wasm`, `python tools/check_slot_budgets.py`. The former preview generator is not distributed in apps. The prior PNGs with real example calls were not ported.
