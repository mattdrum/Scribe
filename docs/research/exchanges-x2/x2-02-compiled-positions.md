# X2-02 · Four teams, twenty fixes

In an exercise, four teams report five rounds of positions on a shared local plotting board. KA0XTT admits each complete report as it arrives. KE3XKL joins after the team reports and receives a compiled map. Coordinates are drawing units on a fictional board. Each numbered plot in the summary denotes one source, and all four reports in a round use the same observation minute.

| Step / row | Observed UTC | Team → KA0XTT | Board (x, y) | Immediate REF parent | Stream B | Desk history after copy |
|---:|---|---|---|---|---:|---|
| 1 | 16:00Z | WA4XAB | 30, 36 | None | 208 | Open team branch · 1 received |
| 2 | 16:00Z | KC2XDE | 78, 36 | None | 101 | Open team branch · 2 received |
| 3 | 16:00Z | KB7XFG | 126, 36 | None | 101 | Open team branch · 3 received |
| 4 | 16:00Z | KD5XHJ | 174, 36 | None | 100 | Open team branch · 4 received |
| 5 | 16:01Z | WA4XAB | 34, 52 | annotate pos-01 | 109 | Attach report to prior fix · 5 received |
| 6 | 16:01Z | KC2XDE | 82, 52 | annotate pos-02 | 114 | Attach report to prior fix · 6 received |
| 7 | 16:01Z | KB7XFG | 130, 52 | annotate pos-03 | 115 | Attach report to prior fix · 7 received |
| 8 | 16:01Z | KD5XHJ | 178, 52 | annotate pos-04 | 113 | Attach report to prior fix · 8 received |
| 9 | 16:02Z | WA4XAB | 38, 68 | annotate pos-05 | 109 | Attach report to prior fix · 9 received |
| 10 | 16:02Z | KC2XDE | 86, 68 | annotate pos-06 | 112 | Attach report to prior fix · 10 received |
| 11 | 16:02Z | KB7XFG | 134, 68 | annotate pos-07 | 114 | Attach report to prior fix · 11 received |
| 12 | 16:02Z | KD5XHJ | 182, 68 | annotate pos-08 | 112 | Attach report to prior fix · 12 received |
| 13 | 16:03Z | WA4XAB | 42, 84 | annotate pos-09 | 109 | Attach report to prior fix · 13 received |
| 14 | 16:03Z | KC2XDE | 90, 84 | annotate pos-10 | 114 | Attach report to prior fix · 14 received |
| 15 | 16:03Z | KB7XFG | 138, 84 | annotate pos-11 | 114 | Attach report to prior fix · 15 received |
| 16 | 16:03Z | KD5XHJ | 186, 84 | annotate pos-12 | 114 | Attach report to prior fix · 16 received |
| 17 | 16:04Z | WA4XAB | 46, 100 | annotate pos-13 | 110 | Attach report to prior fix · 17 received |
| 18 | 16:04Z | KC2XDE | 94, 100 | annotate pos-14 | 113 | Attach report to prior fix · 18 received |
| 19 | 16:04Z | KB7XFG | 142, 100 | annotate pos-15 | 115 | Attach report to prior fix · 19 received |
| 20 | 16:04Z | KD5XHJ | 190, 100 | annotate pos-16 | 113 | Attach report to prior fix · 20 received |

| Step | Operator action and receiving screen | Service bytes |
|---:|---|---:|
| 21 | KA0XTT sends KE3XKL a compiled map under its own call. KE3XKL sees twenty numbered plots with source IDs and twenty missing-source rows. The map verifies under KA0XTT’s fixture key. | 723 original + 9 direct |
| 22 | WA4XAB sends KA0XTT the creek track with an annotate REF to pos-17, its fifth fix. The desk sees the track as a child of that marker. The earlier compiled map stays selectable. | 169 original + 9 direct |
| 23 | KE3XKL selects source row 1 and requests that ID. Remaining rows stay idle. KA0XTT holds a matching original. | 11 control |
| 24 | KA0XTT returns the unchanged pos-01 from WA4XAB. KE3XKL verifies that source signature, marks row 1 present and leaves nineteen gaps. | 208 original + 16 via one relay |

Only the first source report carries an individual signature. A received unsigned source can be displayed with its author claim. The compiler’s signature covers its map and ordered references. A source signature badge requires that source’s own verified bytes. The screen can select a row even when it has no source yet. A new fix or correction never overwrites that row’s original.

[Exact streams, ordered rows and selective repair](x2-02-compiled-positions.json) · [Shared source-list proposal](../../adr/proposed-forwarding-history.md#a-common-parent-and-source-list-for-exchanges-and-symbols)

In the 723 B summary the late desk sees no source owners until it receives individual originals. Rows above describe the compiler’s crosswalk. The JSON also contains a 427 B owner/time summary and a 757 B attributed summary with ordered origin-scoped sources across two REF chunks. Onward delivery of all twenty originals costs 2,630 B. Sending the source-linked summary directly costs 732 B.

The decided eight-byte REF width is already included in the 180 B source-list body and 185 B framed chunk. An existing six-byte list of the same length would be 145 B framed on receipt. The new writer always emits the 185 B form for twenty unscoped rows in one chunk.
