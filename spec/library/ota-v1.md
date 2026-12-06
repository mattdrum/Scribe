# Ext 69 library object, revision 1

One ancillary `x` chunk contains a ULEB128 extension ID 69 followed by exactly one message. The advisory capability is 524288 (bit 19). A reader without this feature skips the chunk. All `u` are shortest unsigned LEB128 (up to 64 bits), `b` is an octet, `bytes` is a `u` count and that many octets. Fields are consecutive in the printed order. An empty or truncated message is malformed.

**Alpha admission.** The installed app is the only source of template-library objects. An alpha reader MUST skip ext 69 and continue with the next chunk. It MUST refuse every offered or returned object, including a signed REPLY with a matching digest or pin. Receipt creates no cache entry, installation, trust change or outgoing request. The verification and local-only caching rules below apply to a later app release with trusted update keys.

```text
message    = b version=1, b kind, body
REQUEST    = call, u lib_have, list                     ; kind 0
REPLY      = call, u lib_version, selector, u obj_version,
             full_hash, bytes object, [signature]        ; kind 1
NOTHAVE    = list                                        ; kind 2
OFFER      = u lib_version, list                         ; kind 3
CAPABILITY = u lib_version, u lib_caps                   ; kind 4
list       = u count, count × bytes entry
entry      = selector, [prefix_hash]
selector   = b flags, [u pack_id], u obj_type, u obj_id, [u scope]
prefix_hash = b hash_alg, prefix digest for this algorithm
full_hash   = b hash_alg, full digest for this algorithm
signature   = b sig_alg, 8 octets key_id, bytes signature_value
call        = bytes uppercase ASCII callsign (A–Z, 0–9, slash, nonempty)
```

Flags apply to that selector alone. Bit 0 carries pack_id (omitted = master 1). Bit 1 carries scope. Bit 2 carries prefix_hash in REQUEST and OFFER entries. REQUEST may set it, OFFER must set it, and NOTHAVE and REPLY must clear it. Bit 3 carries the trailing signature in REPLY only. Writers clear bits 4–7. Versions, namespace, scope (when present) and object IDs are positive, except that lib_have may be zero for an empty cache. Counts are 1–256. Enforce the enclosing chunk length before inspecting entries. A REPLY object is at most 4,096 bytes, measured before parsing its contents.

| Object type | ID | Scope |
|---:|---|---|
| 1 | template | absent |
| 2 | style index | required style set |
| 3 | theme | absent |
| 4 | registry entry | required, 1 slot or 2 type |
| 5 | enum table | absent |
| 6 | manifest delta, target library version | required base library version, less than target |

For master styles the numeric set IDs 1 through 14 correspond, in order, to QSL, LOG, CQ, QSO, PORTABLE, CONTEST, NET, FORM, EMCOMM, WX, EVENT, STATUS, STATION and SAT (ADR 0013 §7.1). Other namespaces define their own sets. A manifest delta is a UTF-8 JSON object with `base_sha256` (64 lowercase hex digits covering exact base manifest bytes) and `append` (array of immutable object entries in the library manifest vocabulary). It describes available objects. Only a complete authenticated manifest can change a trusted catalog or keyring.

Algorithm 1 uses SHA-256 over the exact object bytes, 32 octets in REPLY and the first 8 in REQUEST/OFFER. Length follows the algorithm and context. Algorithm 0 is invalid. Unknown algorithms, selector flags, types or scopes are skipped at their entry boundary in a list, or at the enclosing chunk boundary in REPLY. No lookup, verification, installation or response is inferred from an opaque entry. An unknown message version or kind skips the entire chunk. A recognized entry must consume its entire slice. A malformed known entry invalidates that list message. A truncated length, crossing slice, invalid flag combination or trailing message bytes invalidates that message without affecting subsequent chunks.

The detached reply signature is a field within this message. Its algorithm 1 is Ed25519 with exactly 64 signature octets. The eight-octet key ID is the first eight octets of SHA-256 of the raw 32-octet public key. The signing input is ASCII `SCRIBE-OTA69`, one zero octet, then every original message octet from the version byte through the signature length prefix inclusive. The length prefix for algorithm 1 is the single byte 40 hex. The extension ID, chunk length and CRC are outside this input. A signer thus binds namespace, scope, object ID and version, library version, digest, object, call and signer ID. A bad known digest, pin mismatch, bad signature or revoked signer rejects the object. An unknown signature algorithm cannot authorize installation. A verified digest without an authorized signature is local-only. A project signature must match the full digest and identity in a trusted manifest for master installation. A delegated signature qualifies only within its endorsed namespace. An ambiguous key ID cannot select a signer.

REQUEST and REPLY carry the requester's and replier's calls respectively. Signing a reply asserts the object identity under its signing key. The call string alone confers no authority. Operator confirmation is required for each request and reply. FETCH, OFFER, receipt, cache updates and capability discovery never initiate transmission. Runtime, UI and RF operation are outside the alpha wire gate. [ADR 0013](../../docs/adr/0013-template-registry-v1.md)
