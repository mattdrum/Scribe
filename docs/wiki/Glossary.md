# Glossary

| Term | Meaning here |
|---|---|
| ADR | Architecture decision record. An accepted ADR documents a choice; a proposed one is not an on-wire allocation. |
| Ancillary | A feature that can be omitted or skipped when its enclosing length and semantics permit it. |
| Chunk | A typed, length-delimited section of a SCRIBE stream with a CRC. |
| File | A SCRIBE stream preceded by its eight-byte file signature, conventionally named `.sbrd`. |
| File I/Q | Offline modem input/output using stored in-phase and quadrature samples, not a real-time radio test. |
| Filled template | A document carrying the rendered layout's instructions rather than relying on a shared template reference. |
| Must-understand | A feature the receiver cannot safely interpret by guessing; use the defined incomplete, fallback or strict-reject behavior. |
| Object ID | A content-derived identifier for a complete SCRIBE object; not the ID used to repair a radio transfer. |
| SCRIBE presentation level | Core, Standard, or Full describes presentation capabilities; not a wire version, and no guarantee of complete edit/export/transmit support. |
| QUILL profile | A radio link configuration and framing contract; a research configuration need not be standardized or hardware-qualified. |
| Stream | SCRIBE bytes without the file signature and before transport framing. |
| Template reference | Shared template identity plus slot values, with fallback where supported. |
| Transfer ID | Transport/session bookkeeping; not the content ID. |

[Return to the wiki](Home).
