# Phase 4 boundary check: do not foreclose later hypermedia

**Decision (Matthew, December 4, 2026): Low-bandwidth hypermedia is not a V1 objective or release requirement. V1 must not rule it out.** This check adds no opcode, selector, capability, URI syntax, state machine, new routes or placeholder bytes. It is not authorization to build a viewer/server, set an allocation, or transmit.

| Future need | V1 check | Limit of this confirmation |
|---|---|---|
| Forward/copy/cache a link to an immutable object and anchor | A full SCRIBE-ID1 names the original carried object independent of the transport, file wrapper and advisory routing metadata. If a future link pins that full digest and an anchor scoped to those exact bytes, forwarding the untouched stream and caching it by the verified exact digest keep the anchor's subject stable. Preserve raw carried bytes; a re-encode, edited edition or a different layout is a different object. Do not silently substitute by title, origin claim or short prefix. | Existing REF prefix selectors (including draw op ranges, cells and fields) show the anchor model but do not carry a full 32 B pin; existing LINK actions do not provide a normative hash-link resolver. There is no guarantee of fetching a missing target or carrying anchors across edits. Current work establishes the compatibility path, not end-to-end deployment. |
| Link to a changing document by name | **Reserve the feature concept only**: a separately framed, versioned, optional link-by-mutable-name record. Leave the numeric record/ext ID, name syntax, namespace, trusted resolution and cache/expiry rules unassigned. A name is not the object's identity. A viewer that doesn't support it skips it and still renders the independently useful base card. | Do not give a new meaning to D0 LINK actions, a legacy REF selector, ignored padding, or an unframed raw hole. No reserved bytes in existing documents. |
| Layout that adapts to the display | A future optional, bounded presentation layer can reference the stable edition/object and offer layout hints or alternative views. Fixed-coordinate L1 geometry remains independently drawable and is the fallback, with no old-byte reinterpretation. If a proposal would change the meaning of following drawing bytes, it cannot be slipped into the optional path; follow the existing rule for independently readable approximation or defer it. | The current decoder need not implement reflow. Changing local layout cannot change ID/REF meaning, suppress essential information without fallback, or grant network actions. New formats and any selection rules wait for separate review. |

Receiving a matching object ID is not proof that two copies have the same capability handling or that bytes were fully validated. Cache and forwarding implementations must preserve, check and honor the received interpretation context; the format does not make an ID a trust decision.

Navigation, routing, name lookup, sessions, requests/replies, server execution, cache transport, and user consent belong to the viewer or transport adapter, not the SCRIBE format. No document automatically fetches a link, installs a resource, or transmits a form reply. A missing or ambiguous target remains inert and visibly unresolved.

**Post-alpha research only:** Build a bulletin, map, and report form over TCP/IP. Compare the same useful content against plain text and compact HTML/SVG, giving all approaches equivalent caching. Count first-visit bytes (including acquisition), repeat visits, and small update bytes. Report time to useful content, offline fallback, and interrupted-transfer recovery. QUILL is not a dependency.

Sources: [pinned V1 identity, recovery and REF rules](https://github.com/mattdrum/Scribe/blob/22511c5/SPEC_V1.md#L55-L120), [legacy LINK semantics](https://github.com/mattdrum/Scribe/blob/8f76abf/spec/scribe-1.0.md#L448), [legacy REF selectors](https://github.com/mattdrum/Scribe/blob/8f76abf/spec/scribe-1.0.md#L1460-L1488), and [future compatibility inventory](https://github.com/mattdrum/Scribe/blob/0c2d49a/docs/V1_GAP_AUDIT.md#L116-L134).

### Recheck against merged main (PR #66)

A local, read-only receipt/cache check used the non-minimal-library [independent
known answer](../../conformance/security/identity-kat.json). The checked path was
stream → SCRIBE file wrapper → verified admission → exact full-digest cache.
An existing 8-byte REF prefix with an op-range anchor was unresolved until the
target arrived, then selected the original RECT operation. A different edition
with an edited rectangle did not replace the original. This checks edition and
legacy-anchor stability, not a future full-digest link format or a network
cache. It needs no decision on a mutable-name record or reflow.

Reproduce from the repository root using the stock reference package:

```sh
PYTHONPATH=scribe python - <<'PY'
import json
from pathlib import Path
from scribe import format as F, refs as R

rows = json.loads(Path("conformance/security/identity-kat.json").read_text())["vectors"]
row = next(r for r in rows if r["name"] == "default_nonminimal_libset")
parent = bytes.fromhex(row["stream_hex"])
full_id = bytes.fromhex(row["sha256"])
anchor = R.sel_ops(2)
legacy = R.make_ref(parent, R.REL["annotate"], n=8, target=anchor)
card = F.encode(F.Doc([R.ref_chunk([legacy])]), file=False)

cache = R.Store()
received = cache.add(F.as_file(card))
(link,) = received.refs
assert received.raw == card and link.target == anchor
assert cache.find(link) is None
edition = cache.add(F.as_file(parent))
assert edition.raw == parent and edition.digest == full_id
assert cache.msgs[full_id] is edition and cache.find(link) is edition
assert [c.ops[2] for c in edition.doc if c.type == "D"] == [("RECT", (1, 2), 10, 8)]

edited = F.decode(parent)
edited[1].ops[2] = ("RECT", (2, 2), 10, 8)
assert cache.add(F.encode(edited, file=False)).digest != full_id
assert cache.find(link) is edition
PY
```

No numeric mutable-name reservation, resolver, or optional presentation carrier
is assigned by this check. Those layouts and any normative unknown-feature
fallback remain for #64 review or later design.
