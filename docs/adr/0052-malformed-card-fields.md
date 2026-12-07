# ADR 0052. Malformed fields in a V1 card

**Decision.** Matthew, December 6, 2026. Applies to card readers, including Python, native Rust and WASM. It amends ADR 0013 and SPEC §§19, 31.2 and 31.6. The decision changes receiver behavior and adds no wire bytes.

## Reading a card

Determine the field boundary before interpreting the value. For keyed slots, classes 0 and 1 end at the checked varint terminator. Classes 2 and 3 have an explicit byte count. For class 3 the count includes the mandatory semantic-version varint. Forms have the boundaries declared by their record revision. Validate every length against its immediate enclosing slice, with checked arithmetic and the existing receive limits.

| Observation | Required visible result | Next read |
|---|---|---|
| The known field, type and version contain a valid value | Render the received value at its normal position. | Next field. |
| The field end is established, but a known value is malformed | Skip the value. Show a visible field-error indicator at its position and the notice **some fields could not be read** once per card. | Resume exactly at the established end. |
| An unfamiliar or reserved field, slot type or semantic version has intact common framing | Skip silently. Preserve its original bytes for storage, forwarding and explicit source inspection. | Resume exactly at the established end. |
| A length, key or scalar is broken and there is no reliable boundary at which to resume the card | Render only the validated prefix. Show **damaged card** once. | Stop at the break. Nothing after it is trusted as part of this card. |

A completed scalar outside its permitted range, invalid callsign bytes and an algorithm-1 image selector whose digest prefix has other than eight bytes are malformed known values. The same rule applies to an internal value that cannot be read inside an otherwise valid field slice. A zero-length typed escape lacks its mandatory semantic version even when its type is unfamiliar. Its outer end is known, so mark that occurrence and continue. An intact unfamiliar type or version can carry arbitrary opaque bytes. Preserve any existing algorithm-specific unsupported status without reporting malformed data solely because the algorithm is unknown.

A field-error indicator occupies the binding where its value would have appeared. If the template has no binding for a known field, or only its key is readable, place the indicator in the ordered field list at that occurrence. Never substitute an empty string, zero, a default, a previous duplicate or repaired text for the bad occurrence. Each bad occurrence gets its own indicator. Valid duplicates retain the format's normal precedence. A later valid duplicate does not erase an earlier error from the card. A source inspector may expose opaque bytes separately from the rendered card.

An overrun cannot consume bytes belonging to the next field, slot, chunk or integrity record. Never scan the damaged suffix for plausible tags. Apply recovery from the inside out. If an inner table or embedded record breaks but its outer field has an independently established end, abandon the unreadable inner suffix, retain its validated prefix, mark that bounded field and resume at the outer end. If the card's field list itself has no such recovery boundary, even an apparently valid later field is unavailable. Separately framed neighboring cards remain independent. A malformed container header before the field list yields an empty prefix when it prevents field framing. Existing must-understand, CRC admission and work limits still apply.

## Verification and parity

Object verification requires both a successful integrity check over the original covered octets and well-formed fields in the protected object. Any malformed field or unrecoverable framing break in that object fails verification. Show **unverified** with the same field indicators and notices as an unsigned rendering. A matching CRC, SHA-256 digest or Ed25519 signature cannot override this result. Opaque, correctly framed future fields remain part of the protected bytes and do not by themselves fail verification. Preserve original bytes. A clipped or repaired rendering cannot serve as a verified replacement for the original.

Compare receiver results by logical field occurrence in received order. The shared vectors number occurrences from zero, counting skipped unknowns. Each visible entry gives the occurrence, slot ID, and either its value or an error indicator. The stop position names the first unreadable occurrence. Card notices are deduplicated in first-observed order. The verification badge is separate. All three readers MUST agree on that projection, including indicators on fields a layout does not place. The reference English notices are exactly **some fields could not be read** and **damaged card**. Localized readers use the corresponding notice identities.

## Conformance

The fixtures are complete, CRC-framed SCRIBE streams. Their expected outputs are independent of any production decoder. They include valid controls, first/middle/last malformed fields, bounded and unbounded typed escapes, an apparent good field beyond a break, and real SIG and HASH records whose protected bytes still match. The fixture signing key has only test significance.

Run `python conformance/freeze/check_field_recovery.py` to verify the bytes and expected results. To check application outputs, pass `--results python.json rust.json wasm.json`. Each file is an object mapping every vector name to that reader's observed projection with the same keys as `expected`. [Shared vectors](../../conformance/freeze/field-recovery.json) · [Conformance checker](../../conformance/freeze/check_field_recovery.py)

## Steward alignment with #142

At audit head `a62666a1b3867030340bcc2ad228022d286c53ef`, the decoder and pack-boundary suites returned 964 passes, 43 failures and 12 skips. The failures group as follows. Format-specific rendering of lexicon segments remains governed by #130. A future segment's display token is distinct from a malformed-field notice. [Pinned audit tests](https://github.com/mattdrum/Scribe/blob/a62666a1b3867030340bcc2ad228022d286c53ef/scribe/tests/test_freeze_decoders.py)

| Failing case IDs | Backends | Count | Expected disposition |
|---|---|---:|---|
| `explicit_library_version_one` | Python, Rust, WASM | 3 | Valid ext 67 header. Render the call. |
| `dims_kind_7` through `dims_kind_14` | Python, Rust, WASM | 24 | Skip the intact reserved item. Retain the following SETUP and NOTE. |
| `param_future` | Python, Rust, WASM | 3 | Skip the framed unknown PARAM key and retain subsequent known overrides. |
| `form_lex_sub_7`, `form_lex_sub_8`, `form_lex_sub_127` | Python, Rust, WASM | 9 | Preserve the known containing form field and later text. |
| `lex_sub_7`, `lex_sub_8`, `lex_sub_127` | Python | 3 | Continue the standalone lexicon carrier at the following segment. |
| `equipment_form_escape` | Python | 1 | Skip the framed equipment escape and render the following free text. |

The audit's 43 failures do not include its open malformed-value questions. Align the following assertions as well.

- `callsign_invalid` is explicitly excluded from the parameterized run. Its bounded value gets an inline indicator and the next field renders. `callsign_charset` remains a valid control.
- For type 54, kind 4, algorithm 1, a prefix shorter or longer than eight bytes is malformed when its outer length is intact. The audit includes the valid `slot_type_image` and opaque `image_hash_unknown` cases, but neither exercises a wrong width.
- Change `missing_typed_version` from whole-reference drop to field error at occurrence 0, slot 198. The following W1AW renders. For `incomplete_typed_field` the declared length overruns the list. Show “damaged card”. The bytes resembling W1AW are inside the lost suffix.
- `truncated_13` through `truncated_16` exercise loss of framing inside independently bounded carriers. Keep the validated prefix and never search the abandoned suffix. `future_multibyte_semver`, `future_semver_*` and `unknown_type_*` remain silent when their envelopes are intact.
