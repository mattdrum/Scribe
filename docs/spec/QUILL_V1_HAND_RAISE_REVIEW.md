# Proposed insertion for QUILL_SPEC_V1.md §3

**For Matthew and the V1 draft session, pending decision.** Insert immediately after the eight-byte hand-raise layout in §3. This draft insertion travels with #102 because the target document lives on the V1 spec branch. [Target paragraph and §4 grant](https://github.com/mattdrum/Scribe/blob/a2d2d3c538f01b1723519d7993753b21b6685307/QUILL_SPEC_V1.md#3-control-frame-research-layouts-not-v1-numeric-allocations)

> Byte 5 contains version (b7:6), intent (b5:4), and a low nibble whose allocation is subject to the pre-freeze decision. **Choice A:** b0 (mask 0x01) advises priority for a bound pending chat or recovery request of at most seven demand units. b3:1 are reserved. Only a subsequent valid grant's priority bits (byte 3 b6:5) evidence honor. Apply the station budget, FIFO tie-break, demotion and no-preemption rules in the decision proposal. **Choice B:** reserve b3:0 in V1. Send zero and ignore on receipt. A later indication requires spending a distinct version value; it cannot redefine these bits in this profile.

Pending selection, the corpus continues to use ordinary requests. [Candidate rules, vectors and costs](../adr/proposed-hand-raise-priority.md)
