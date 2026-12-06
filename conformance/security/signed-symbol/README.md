# Signed drawing resource

Both files carry a reusable symbol (SYMDEF 7) and a drawing that uses it.
The first has a rectangle eight units wide. The second changes the width to
nine and recomputes the symbol chunk CRC. Both have complete, decodable
framing and the identical trailing SIG. Only the first verifies.

The fixture uses the public test seed consisting of bytes 0 through 31,
Ed25519, signer W4XAB and the full public key in the SIG. The signature
covers the stream before the record chunk, excluding file magic (§28).
This tests signed content integrity. Canonical resource admission is a
separate size and SHA-256 check against a trusted manifest (§32.3.1).
