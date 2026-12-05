# ADR 0041: Validate a complete receipt before admitting SCRIBE-ID1

**Status:** Phase 4 defensive implementation note; draft. No wire change or freeze.

SCRIBE-ID1 is content identity, not a check that all bytes arrived, presentation is supported, or the sender had authority. The independent known answers in [draft #65](https://github.com/mattdrum/Scribe/blob/ca1c7f5/research/phase3/core/identity-kat.json) preserve the carried library-set/list bytes, including accepted non-minimal forms. Production must apply the same integrity precondition: validate the wrapper, header and all typed chunk boundaries and carried CRCs before admitting a received ID. Hash the original scoped bytes without decompression, normalizing varints, or modifying hints. A complete receipt with unsupported presentation still has an identity; an incomplete receipt, CRC failure or torn wrapper does not.

The delivery adapter must identify partial transfers explicitly; dropping a whole frame can leave bytes indistinguishable from a shorter valid stream. Python's receipt API carries this condition via `transfer_complete=False`. Standalone `decode` preview remains available independently and cannot populate the identity store. The deliberate legacy CRC-free helper option remains for locally encoded measurements only. A transport routing token, part/fragment CRC, or cached ID is not a substitute for complete-object admission.

**Vectors:** `scribe/tests/test_identity_admission.py` verifies the byte-exact known answer and unchanged wrapper identity, exact explicit-library and non-minimal handling, invalid/partial cases leaving the receipt store empty, and the identity of fully framed content whose presentation is unsupported. It does not replay captured failures.

**Wire/compatibility impact:** 0 bytes; already valid streams keep their IDs. The production Python ID/thread tools decline damaged input rather than presenting it as a complete identity. Per-copy capabilities are covered by ADR 0043. No trust, hardware or transport qualification.
