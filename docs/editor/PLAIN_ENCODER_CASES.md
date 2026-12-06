# The 49 plain-encoder differences

Baseline `7b856900`. Each row names one input in the 516-receipt Phase 0 census. Sizes are received bytes and the Phase 0 plain encoder’s output. “Rejected” means it produced no bytes. All 49 remain eligible for an exact receipt copy.
**38 unsupported input** · **9 intentional normalization** · **2 encoder bug**.


| Input | Received | Plain | Classification | Reason |
|---|---:|---:|---|---|
| `app/core/tests/fuzz_regressions/bomb-zstd-64mib.sbrd` | 2084 | 11 | Unsupported input | Receiver cannot admit the compressed frame. |
| `app/core/tests/fuzz_regressions/hang-map-grid.sbrd` | 293 | 51 | Unsupported input | Frame table contains data absent from the salvage model. |
| `app/core/tests/fuzz_regressions/oom-capacity-alloc.sbrd` | 764 | 45 | Unsupported input | Frame table contains data absent from the salvage model. |
| `app/core/tests/fuzz_regressions/panic-3d-sort-nan.sbrd` | 499 | 497 | Intentional normalization | Accepted alternative encoding. The plain writer emits its preferred spelling and decoding that output yields the same header and chunks. |
| `app/core/tests/fuzz_regressions/slow-a.sbrd` | 2386 | 2380 | Intentional normalization | Accepted alternative encoding. The plain writer emits its preferred spelling and decoding that output yields the same header and chunks. |
| `app/core/tests/fuzz_regressions/slow-ground-track.sbrd` | 306 | 315 | Intentional normalization | Accepted alternative encoding. The plain writer emits its preferred spelling and decoding that output yields the same header and chunks. |
| `app/web/starter/blocks/qr.sbrd` | 66 | 63 | Intentional normalization | The writer uses a shorter equivalent string spelling. The QR operands and decoded text match. |
| `conformance/invalid/bad_crc_drawing_chunk.sbrd` | 496 | 120 | Unsupported input | CRC failure. The receiver omits the damaged frame. |
| `conformance/invalid/bad_crc_header_chunk.sbrd` | 496 | 387 | Unsupported input | CRC failure. The receiver omits the damaged frame. |
| `conformance/invalid/bad_crc_stored.sbrd` | 496 | 120 | Unsupported input | CRC failure. The receiver omits the damaged frame. |
| `conformance/invalid/bad_length_huge_varint.sbrd` | 138 | 120 | Unsupported input | Invalid or incomplete framing. A receiver preview omits damaged data. |
| `conformance/invalid/bad_length_overrun.sbrd` | 128 | 120 | Unsupported input | Invalid or incomplete framing. A receiver preview omits damaged data. |
| `conformance/invalid/bad_length_varint_overflow.sbrd` | 25 | 11 | Unsupported input | Invalid or incomplete framing. A receiver preview omits damaged data. |
| `conformance/invalid/bad_magic.sbrd` | 496 | 12 | Unsupported input | Invalid or incomplete framing. A receiver preview omits damaged data. |
| `conformance/invalid/empty.sbrd` | 0 | 12 | Unsupported input | Invalid or incomplete framing. A receiver preview omits damaged data. |
| `conformance/invalid/magic_only.sbrd` | 8 | 12 | Unsupported input | Invalid or incomplete framing. A receiver preview omits damaged data. |
| `conformance/invalid/nesting_too_deep.sbrd` | 239 | 25 | Unsupported input | Operation nesting exceeds the receiver limit. |
| `conformance/invalid/too_many_chunks.sbrd` | 100018 | 81933 | Unsupported input | Frame count exceeds the receiver limit. |
| `conformance/invalid/unknown_cmode.sbrd` | 504 | 496 | Unsupported input | Unrecognized compression mode. |
| `conformance/invalid/zstd_bomb_64mib.sbrd` | 2084 | 11 | Unsupported input | Inflation exceeds the receiver limit. |
| `conformance/invalid/zstd_stream_budget.sbrd` | 978 | Rejected | Unsupported input | Inflation exceeds the receiver limit. |
| `conformance/truncated/magic_cut_in_half.sbrd` | 4 | 12 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/map_inside_crc.sbrd` | 161 | 11 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/map_inside_first_chunk.sbrd` | 87 | 11 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/map_inside_last_chunk.sbrd` | 698 | 576 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/map_one_byte_short.sbrd` | 819 | 576 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/qsl_inside_crc.sbrd` | 119 | 11 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/qsl_inside_first_chunk.sbrd` | 65 | 11 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/qsl_inside_last_chunk.sbrd` | 308 | 120 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/qsl_one_byte_short.sbrd` | 495 | 120 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/schematic_inside_crc.sbrd` | 19 | 11 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/schematic_inside_first_chunk.sbrd` | 15 | 11 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/schematic_inside_last_chunk.sbrd` | 173 | 20 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/schematic_one_byte_short.sbrd` | 325 | 20 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `conformance/truncated/stream_header_cut.sbrd` | 9 | 12 | Unsupported input | Incomplete receipt. The salvage model has only complete frames. |
| `spec/vectors/vectors.json#11` | 32 | 18 | Unsupported input | Invalid or incomplete framing. A receiver preview omits damaged data. |
| `conformance/security/reference-parity.json#2` | 25 | 24 | Intentional normalization | Accepted non-minimal header integer. The writer emits shortest LEB128. |
| `conformance/security/reference-parity.json#5` | 77 | Rejected | Unsupported input | Valid compressed frame. The plain authoring codec accepts uncompressed chunks. |
| `conformance/security/reference-parity.json#10` | 66 | 52 | Unsupported input | Incomplete or damaged final reference frame. No complete received identity. |
| `conformance/security/reference-parity.json#11` | 67 | 52 | Unsupported input | Incomplete or damaged final reference frame. No complete received identity. |
| `conformance/security/template-crc-parity.json#0` | 110 | 109 | Encoder bug | Canonicalizing T invalidated a matching F. The plain encoder now fails closed when a changed checksum would change a binding. |
| `conformance/security/template-crc-parity.json#1` | 110 | 109 | Encoder bug | Canonicalizing T activated a stale F. The plain encoder now fails closed when a changed checksum would change a binding. |
| `conformance/security/identity-kat.json#1` | 25 | 24 | Intentional normalization | Accepted non-minimal header integer. The writer emits shortest LEB128. |
| `conformance/security/identity-kat.json#2` | 25 | 24 | Intentional normalization | Accepted non-minimal header integer. The writer emits shortest LEB128. |
| `conformance/security/identity-kat.json#4` | 30 | 29 | Intentional normalization | Accepted non-minimal header integer. The writer emits shortest LEB128. |
| `conformance/security/identity-kat.json#5` | 32 | 29 | Intentional normalization | Accepted non-minimal header integer. The writer emits shortest LEB128. |
| `conformance/security/receive-admission.json#0` | 22 | 17 | Unsupported input | The receiver omits the unavailable compressed or table body. |
| `conformance/security/table-admission.json#0` | 28 | 16 | Unsupported input | The receiver omits the unavailable compressed or table body. |
| `conformance/security/table-admission.json#1` | 32 | 16 | Unsupported input | The receiver omits the unavailable compressed or table body. |
