# Decided insertion for QUILL_SPEC_V1.md §3

**Choice A adopted by Matthew on December 6, 2026.** Insert immediately after the eight-byte hand-raise layout in §3. This draft insertion travels with #102 because the target document lives on the V1 spec branch. [Target paragraph and §4 grant](https://github.com/mattdrum/Scribe/blob/7475bb8/QUILL_SPEC_V1.md#3-control-frame-research-layouts-not-v1-numeric-allocations)

> Byte 5 contains version (b7:6), intent (b5:4), three reserved bits (b3:1, send zero and ignore on receipt), and the version-0 advisory priority hint (b0, mask 0x01). A bound station may mark a pending chat or recovery request of at most seven demand units. A receiver ignoring b0 schedules the request normally. Only the subsequent valid committed grant's priority bits (byte 3 b6:5) evidence honor. Apply both rolling budgets (one actual promotion per four open grants per station and across the channel), the FIFO tie-break, demotion and no-preemption rules in the ADR.

The baseline corpus demonstrates ordinary requests. The separate replay compares the hint and ordinary scheduling. [Decision, vectors and costs](../adr/proposed-hand-raise-priority.md)
