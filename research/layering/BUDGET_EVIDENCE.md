# Phase 1c byte neutrality and compression

Scope: Python 3.12, [main 8f76abf](https://github.com/mattdrum/Scribe/tree/8f76abfec1c27b409e74d3259644c4fde3b1384c). Receiver-only classification/projection; no framing, transport, code outside research or production changes.

## Test 3: measured baseline only

- Exact-main [hosted tests](https://github.com/mattdrum/Scribe/actions/runs/47407376453/job/145301424715) and local `budget_probe.py` each pass **1,281/1,281** complete TPLREF payload budgets against the same-input alpha and per-template ceilings. Local no-pack textual projection before re-encode leaves **1,281/1,281** exact TPLREF byte matches: max +0 B, aggregate +0 B.
- The **14 existing valid conformance files** match canonical writer output before and after read-only chunk/reference projection, 6,849 B combined. Originals total 6,875 B. **13/14** match original bytes and retain the tested 8 B ID. For `unknown_extension_op.sbrd`, both canonical paths are **144 → 118 B** and change the ID. This is unknown-body loss, not an efficiency success. Preserve/forward from retained raw frames, not regenerated canonical output.
- New Tier 1 models have no frozen SCRIBE encoding or same-input alpha comparison. Their lab bytes are separate. This local read uses existing valid files only, not malformed/historical fixtures, and does not show independent implementation parity.

Run `python research/layering/budget_probe.py --repo .` in the project Python environment.

## Test 7: compression/scope evidence

| Input | Raw / plain-zstd candidate / dictionary candidate (stream bytes) |
|---|---|
| Fictional minimal QSL by reference (49 B TPLREF body) | 66 / 66 / 66 |
| Same fully drawn | 445 / 405 / 371 |
| Same with one canvas, reference and duplicated draw | 499 / 459 / 425 |
| Existing chart | 451 / 451 / 443 |
| Existing ICS-213 | 786 / 709 / 370 |
| Existing map | 812 / 705 / 268 |

Fictional case: minimal-l, N0SIM, Sample Operator, Fictional Valley, AA00aa, correspondent W1AW, 2026-12-03 1857Z, 40 m CW, 599/579. Compare `templates.fill_ref` / `templates.fill` using `format.encode(..., file=False, compress=None/"robust"/"dict")`; duplicate compound is `Doc([full[0], ref[1], full[1]])`, only a byte-cost control, not a preview wire design. Duplicating a drawing adds 433 / 393 / 359 B versus reference alone. Compression chooses raw if smaller. Without dictionaries (`dicts={}`), compound retains H/x but its dictionary-compressed D is undecodable; raw/plain zstd keeps all applicable chunks.

Layering does not force duplication or change existing choices (TPLREF, STX1, varints, geometry deltas, chunk-level compression). Missing decompression dictionaries or delta bases are dependencies **before** human-readable lowering; keep mandatory-to-read content independently decodable or explicitly accept a notice. Unknown stateful primitives cannot be approximated from their bytes automatically. An attached alternative costs bytes when selected. Exact framed bytes and local display state remain separate.
