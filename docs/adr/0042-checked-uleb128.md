# ADR 0042: Check ULEB128 before shifting or narrowing

Status: Phase 4 hardening draft. No wire change or freeze.

## Decision

The shared unsigned primitive reads a checked unsigned 64-bit value in at
most ten octets. In the tenth octet, only the single remaining payload bit
is valid and the continuation bit must be clear. Any out-of-range scalar
fails rather than aliasing an in-range value. An incomplete scalar fails
at its enclosing read boundary. Zigzag uses the same checked unsigned
primitive before interpreting the signed value.

Rust native and WASM share the reader; Python applies the same primitive
limit. Rust header library counts and chunk lengths use a checked
conversion to the host size type before being used for framing; the
WASM reader cannot silently narrow them. This change does not establish
new portable scalar subdomains for every semantic field, resolve other
field limit decisions, or permit allocations from declared counts alone.
The existing received-width allowance for non-minimal encodings that
fit the bound is unchanged; an identity/preservation path keeps their
original bytes rather than re-encoding. New writer output is unchanged.

## Vectors and verification

`conformance/security/uleb64.tsv` records independent expected answers
for ordinary standalone scalar boundaries, a non-minimal in-range form,
out-of-domain rejection and short input. It is shared by the Python
checker and the native Rust reader unit test. Confirm that a WASM build
uses the same checked reader and execute corresponding tests where a
WASM test runner is available. Exact per-field range checks, conversion
audits beyond outer framing and full viewer conformance are separate
Phase 4 work.

Run the focused checks from repository root:

```sh
python conformance/security/check_uleb64.py
rustc --edition 2021 --test app/core/src/read.rs -o /tmp/scribe-uleb-native
/tmp/scribe-uleb-native
rustc --edition 2021 --target wasm32-unknown-unknown --crate-type cdylib \
  conformance/security/uleb64_wasm.rs -o /tmp/scribe-uleb.wasm
node conformance/security/check_uleb64_wasm.mjs /tmp/scribe-uleb.wasm
```

The final command executes the actual shared reader compiled for wasm32
through a fixture-only interface. That interface is not exported from
the production viewer.
