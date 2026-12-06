# WP0a: ADR 0013 style library port

This is a draft port of #44, not a wire-format ratification. The existing #44 and its dependent #45 have not been updated. The port retains the original alias table, preserved ordered fields and fallback rules. G23 and registry decisions remain WP1 work.

| Receive path | Admission and accounting | Evidence |
| --- | --- | --- |
| Bundled SBTL | Compile-time local asset only; not installable via TPLREF. Compressed and expanded data bounded to 128 KiB; Python checks the pinned SHA-256 before old-Brotli fallback. External SBTP remains on the existing bounded parser. | Existing bundled-pack cache/ledger tests; checked asset digest and sizes. |
| Selected style program | Flat literal/theme selection, no jumps or recursive references. Maximum 256 tokens and 65,536 output bytes. Both implementations charge token work and fragment bytes before parsing or staging; invalid theme choices or fragment indices fail without allocation. T decoding and CRC share the active ledger. | New style-program admission tests in Python and Rust; native historical T parity across all 364 published pairs. |
| Extended TPLREF / extra fields | Preserve exact keyed references for forwarding; strict cursor and wrapper bounds. Debit received-field copies and formatting, legend rows and CRC work. Browser renders at most 128 extra rows and 4,096 characters per preview field; omissions are explicitly marked and original bytes are retained. | Existing compact and incomplete extended-header cases, archived fallback vectors and field-order assertions. |
| Fallback and alias lookup | No alias chains; only one trusted table lookup. Unknown style/theme uses the existing default or the existing plain-data fallback with a notice. A budget refusal stops expansion; no reset or partial template publication. | 26 aliases in alpha, keyed and explicit forms; Python and native fallback vectors; packaged WASM 26-pair and postcard suite. |
| Hash/signature algorithms | No new received algorithm selector or registry from this port. The local pack digest is SHA-256, constant and checked before use by Python. Existing wire hash/signature behavior is unchanged. | No new algorithm IDs or wire test required; proposed algorithms remain WP1. |

The full #81 privacy checker is **not green on the base**: #81 is still open and its checker reports inherited sample/document hits on main. No new matching path was introduced in this port; diff-added examples use fictional data. The original postcard sample callsign was replaced with fictional N0SIM and its payload vector regenerated. The two carried preview crops show only fictional extras. This PR does not alter unrelated historical samples or #81.

Budget baseline and candidate: **1,281/1,281**. Keep the old library checksum available as the reference; no new ID is approved for release by this port.

## Privacy and publication checks

The SBTL is byte-for-byte the same draft artwork program already present on #44. The verification decodes its authored JSON, all 1,095 fragment byte strings, and all 378 generated style/theme combinations, then checks the serialized data and decoded operands against the fictional-fixture privacy needles. There are no matching callsigns, places, or grid examples. The native viewer uses a checked render-only projection of the historical starter manifest (templates and themes); old sample/operator values are not copied into the rebuilt WASM. Legacy normative text is untouched. The full repository-wide privacy result remains inherited from unmerged #81; modified publication blobs were separately inspected.

The initial full Python run reproduced two raster-test failures with the local Cairo binding, and both fail identically on untouched main in this same environment. They are not counted as WP0 passes. No IDs, alias-table corrections, or normative spec changes are included.
