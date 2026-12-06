# Proposed ADR: bind optional ALT text to raster IMAGE

**Status:** Draft, not accepted. Allocation, implementation, and freeze are
out of scope. This does not change any current wire bytes.

## Context

[Phase 1c decision 4](https://github.com/mattdrum/Scribe/blob/020182c1612f28c90a83d0914b709e78e3031604/docs/V1_LAYERING_VALIDATION.md#accepted-phase-1c-decisions-matthew-master-r3)
puts faithful raster in Standard and requires Core to render an inert
placeholder plus ALT when supplied. The legacy `IMAGE` opcode (`D1 P u(w)
u(h) b(codec) bytes`) has no ALT operand. The
[reviewed V1 draft](https://github.com/mattdrum/Scribe/pull/64) treats legacy
image capability 128 as a presentation difference, not a Core rejection by
itself. Current receiver admission limits still apply before raster decode.

## Recommendation: adjacent, bound text

Use an **optional ignorable XOP companion**, provisionally called
`RASTER_ALT`, directly following `IMAGE` in the same CRC chunk and immediate
operation list. It is text, but **not** a regular `TEXT` draw command. No
object ID, new capability bit, coordinate operands, or changes to `IMAGE`.
Do not allocate an extension ID until the registry reconciliation confirms
what is free and Matthew approves. Proposed decoded byte shape:

```text
0E | u(extension_id, TBD) | u(N) | N bytes of plain UTF-8
```

- The physically adjacent `IMAGE` is the only target. Any intervening
  operation (including a skipped unknown operation), a list boundary, or a
  CRC chunk boundary breaks adjacency. A repeated or symbol body binds
  locally at its definition; replay does not bind a neighboring caller's
  image. At most one companion per image; a directionless/orphan companion
  does nothing. An invalid first companion cannot be replaced by a second.
- Propose **1–256 UTF-8 bytes**, one plain-language label. Zero length,
  malformed UTF-8, or Unicode C0/C1 control characters omit that attachment,
  not the image or good siblings. No markup, links, scripting, registry
  dependency, or STX. Canonical writers emit minimal lengths; the settled
  V1 preservation rules control accepted encodings. Text is processed as
  inert data with the receiver's work and glyph budgets.
- Core renders the bounded image rectangle as an inert placeholder, with
  the bound ALT visibly adjacent to it. Standard/Full render admitted
  pixels and expose ALT as the image's accessible description, not as an
  extra visible label. If a codec or admission limit prevents pixel display,
  use the same Core placeholder and ALT. A missing or unusable attachment
  leaves just the placeholder and normal notice. Do not inflate the image
  or fetch anything to recover ALT.
- A receiver unaware of the companion skips its framed XOP. No promise that
  a pre-change viewer can display bound ALT; authors needing legacy visible
  captions may still send independent `TEXT`. New Core conformance cannot
  require that captions be duplicated. Persistence and forwarding retain
  original bytes, including unknown companions; adding/changing ALT creates
  a different SCRIBE-ID1. A partial transfer never gets a complete-object ID.
  Untrusted or failed chunk CRC never contributes a binding.

## Alternatives

| Option | Byte cost | Compatibility |
|---|---:|---|
| Append an optional operand to legacy `IMAGE` | Potentially one length + text | Reject. An old decoder cannot tell where the new operand ends and the next opcode begins. |
| Define a replacement length-framed IMAGE with embedded ALT | New envelope + text | Reject for V1. Legacy receivers skip both the image and description, and encoders would have to duplicate a fallback to restore old display. |
| Reuse adjacent ordinary draw `TEXT` | Text plus positions/style where needed | Reject as the binding. Older viewers draw it even on a successful image; adjacency is ambiguous for existing art. Still useful as an independent legacy caption. |
| Optional adjacent XOP attachment | `1 + ulen(id) + ulen(N) + N` uncompressed bytes | Recommended. Unknown XOP skips; the old IMAGE and later operations keep their original meanings. |

With a one-byte extension ID, a 32-byte caption adds **35 B** and a 128-byte
caption adds **132 B** before chunk compression. A two-byte ID adds one
more byte. Exact extent/CRC deltas across framing boundaries are included
in a real measurement, not hidden in those operation-only figures.

## Slots-only budget gate

Existing documents and templates with no bound ALT add **0 B**. No new
slot, slot default, built-in table entry, or compulsory caption can raise
an alpha slots-only ceiling. Existing captions are not automatically
duplicated. Before implementation is accepted: pass all **1,281** same-input
alpha cases with unchanged ceilings; verify no-ALT reference encodings are
byte-identical; report framed before/after bytes separately for standalone
and transport-compressed cards. A proposed template migration that cannot
fit its original ceiling is deferred, not exempted.

## Conformance vectors to build after approval

1. Legacy IMAGE with no ALT, followed by an unrelated draw op; with/without
   legacy raster cap 128 under Core. Neither draw nor independent sibling lost.
2. One valid bound UTF-8 ALT and one independent ordinary TEXT. Core shows a
   placeholder and ALT; Standard shows pixels with accessible ALT, and no
   duplicate visible ALT. Repeat for unsupported codec and pixel-limit fallback.
3. Two images with different labels; orphan, duplicate, intervening unknown
   skippable op, and cross-chunk or nested-list boundary. No misassociation.
4. Valid multibyte UTF-8 at 256 B; 0 B, 257 B, invalid UTF-8, control characters,
   and safely framed unknown extension ID. No unbounded output or damage to
   unrelated chunks.
5. Unknown viewer skips the companion and renders a trailing draw op. Preserve
   mode reproduces original framed bytes and ID; editing ALT changes ID;
   incomplete transfer and CRC-failed chunk never establish a binding.
6. Tight work/glyph budget and ordinary valid inputs, using small test-only
   limits. Leave the placeholder when ALT cannot be shown. Compare Core,
   Standard and Full results in Python, native Rust and WASM.

**Release note (draft):** Embedded images can carry an optional, bound text
description. Core shows it with the placeholder, and viewers that display the
image expose it as an accessible description.

**Open for Matthew:** Confirm the companion rather than a replacement
IMAGE, the 256-byte ceiling and placement policy, and the reconciled extension
ID. No assignment is made in this draft.
