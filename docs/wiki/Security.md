# Security

Part of the [[Home|SCRIBE 1.0 draft]]. [[Mismatch-Policy]] [[Registry]]

## 21. Security considerations

SCRIBE is a drawing program that arrives from a radio, a QR symbol, or a file. A decoder is a parser of untrusted input.

**Signatures.** `SIG` is Ed25519 (algorithm 1) over every stream byte before the chunk that holds the signature. `HASH` is SHA-256 (algorithm 1) over the same prefix when the scope is 0. The key field is either the 32-byte public key or an 8-byte key id, the first 8 bytes of SHA-256 of the raw public key. A signature does not encrypt and does not hide the picture. A verifier MUST treat an unknown key as "not verified", not as success. The gallery's signed sample uses the public demo key whose private half is `00 01 … 1f`. That key signs the sample. It signs nothing else.

**Compression.** zstd expands. The reference decoder does not impose an output cap. A receiver SHOULD refuse to expand one chunk beyond 1 MiB or 64 times the compressed payload, whichever is smaller, skip that chunk, and record a notice. This cap is not yet enforced by the reference decoder (TBD).

**Text.** The STX1 decoder refuses an output longer than 100 000 symbols. Strings that are not in its alphabet are raw UTF-8. Table cells are raw UTF-8 with the length in the high bits of the cell header, not STX1.

**XML.** GPX and KML import MUST refuse a buffer whose text matches a `<!DOCTYPE` or `<!ENTITY` declaration, before the XML parser runs. The reference importer does this and does not resolve external entities. A receiver MUST NOT pass GPX or KML to a parser that honours DTDs.

**Pictures.** `IMAGE` carries a PNG, JPEG, WebP or AVIF blob. A receiver SHOULD bound the decoded pixel count. Map layers and the basemap are local data; a stream only names them. Schematic expansion and 3D projection are bounded by the operator counts in the file; a receiver SHOULD still cap operator count, chunk count and canvas area so a hostile file cannot ask for a billion-unit canvas.

**Transport.** PARTS keeps at most 4 incomplete messages and 32 KiB of shard bytes in the reference receiver, and drops the least recently updated message past that. It is not an authenticated channel. Use the link's own protection, or a SCRIBE signature, when the sender matters.

**Privacy.** A file can carry a callsign, a grid, a track and a contact. That is the point of the records. A viewer that logs decoded records SHOULD treat them as personal data when a person is identified.

## 22. Part 97

The project's reading of the amateur rules, as already stated in `SPEC.md` and `quill/REPORT.md`, is the one this draft relies on. Stations have to read the current text of 47 CFR Part 97 themselves. Nothing here is legal advice.

- **97.113.** The rule the format is written against forbids messages encoded for the purpose of obscuring their meaning, and it also restricts music and broadcasting. Compression, a binary drawing language, and an open signature do not obscure meaning when the grammar, the libraries and a disassembler are public. `scribe.py dump` is that disassembler. A tune carried by the audio operators is still subject to the music restriction if it is transmitted on an amateur frequency. The gallery's jingle is a synthesis example, not a suggested emission.
- **97.309.** An unspecified digital code is allowed where the rules allow it when the code is published and is not used to obscure meaning, and when the station can record what was sent if asked. This specification, the reference encoder and the reference decoder are that publication.
- **97.119.** Identification is in the service rules, not in the file format. A SCRIBE message can carry the callsign in text, in `META` or `VCARD`, or as a CW operator. QUILL's airtime cap is one way to keep a single transmission inside the ten-minute identification interval. It is not the only way.
- **Bandwidth, symbol rate, and automatic control** are properties of the emission. They are discussed for the QUILL designs in `spec/quill.md`. SCRIBE itself does not transmit.
