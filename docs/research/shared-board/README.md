# Shared board · offline replay

W1AW chairs a scratch-pad exercise with K2XYZ, WA4XAB, KA0XTT and W1QTH. Each object below has an actual reference-writer stream and a content-derived ID. The roster and direct grant observations provide local claims for this exercise. A late desk with no author evidence keeps a hide unapplied. [Draft ADR](../../adr/proposed-shared-board.md) · [Exact streams, expected paint order and budgets](session.json) · [ref_hide entry](ref_hide.json)

The standalone root is `b03ced00b1a0dd9d` (12 B). The first op’s annotate and reply both reference it. All later ops annotate that same board. The table gives an authored receipt order. The paint-order column is the op’s position after every parent arrives.

| Receipt | Claimed author | Op · 8 B ID | Replied to | Depth | Final order | B | Receiver outcome |
|---:|---|---|---|---:|---:|---:|---|
| 1 | W1AW | opening-arrow · `6c24a5b1f6a95b0d` | board | 1 | 1 | 75 | The chair opens the board and draws an arrow. |
| 2 | K2XYZ | circle · `b29fa9a968e185aa` | opening-arrow | 2 | 3 | 40 | Lane A adds a red circle. |
| 3 | KA0XTT | note · `2a065f32bf798872` | opening-arrow | 2 | 2 | 46 | Lane B writes “Meet at the west hut”. |
| 4 | WA4XAB | three-marks · `fe837ef2c330d2c3` | opening-arrow | 2 | 4 | 99 | Lane C bundles an arrow, circle and note in one fragment. |
| 5 | K2XYZ | author-hide · `7d0b973b0bf12254` | circle | 3 | 6 | 39 | The circle author hides its paint operator at index 2. |
| 6 | W1AW | chair-hide · `36c3370d214e8a40` | note | 3 | 5 | 39 | The board host hides the note at index 0. |
| 7 | W1QTH | unapplied-arrow · `a786a3ad58c94445` | chair-hide | 4 | 8 | 39 | A third operator tries to hide another author’s arrow. Reject and log the request. |
| 8 | WA4XAB | unapplied-circle · `2a567b84b6f385d6` | author-hide | 4 | 7 | 39 | Reject and log this non-host’s request. The circle remains hidden by its author. |
| 9 | W1AW | restore-note · `8bf9c55e3b868916` | unapplied-arrow | 5 | 9 | 39 | The chair hides slot 0 of its own erase-only object. The original note reappears. |
| 10 | W1QTH | closing-arrow · `7263bd8cd1e3f5a6` | restore-note | 6 | 10 | 81 | The last operator adds a marked arrow. The earlier author hide still conceals only the standalone circle. |

All three fork children reply to the opening arrow. After sorting their IDs, the note paints before the standalone circle and the bundle. The owner’s hide suppresses only the standalone circle. The bundle’s independently drawn circle stays visible. The rejected requests remain selectable in history.

## Loss, repair and known answers

Start a second desk with all ten ops except the standalone circle and note. The two accepted hide objects each carry a reply to one of those missing originals. Both targets are missing even though their IDs also appear in hide entries. Coalesce the duplicates. The generic tagged PARTS FETCH is `c901c12a065f32bf798872b29fa9a968e185aa` (19 B). After both originals arrive, compare *every* visible (object ID, D index) and the full ordered paint sequence with the lossless desk.

Run `python tools/check_shared_board_vectors.py` from the repository root with the reference writer dependencies. It reads the checked-in bytes, admits the IDs and REF selectors, and replays 500 distinct permutations from a fixed seed. It also checks the two unauthorized hides, the un-hide, the missing-parent request and repair, the signed price fixture, source quote order, and the fragment-boundary examples. The vectors and checker exercise a proposed interpretation only.

In `session.json`, `objects` supplies the exact ten on-air-format streams and separate expected local issuer claims. The roster replay derives those issuers from the original numbered turns and their join bindings. `expected` is the final receiver oracle. `loss` is the missing-input variant. `prices` contains independent comparison objects and the compiled snapshot. `late_join` records the ordinary announcement, targeted request and optional human receipt. No transmit path is used.

Matthew decided on December 6 that all new REF entries use eight-byte IDs. The CI replay enforces that width for all ten turns and the new snapshot. Three explicitly labelled legacy price comparisons remain readable in the vector catalogue. [Decision and four-width reader vectors](https://github.com/mattdrum/Scribe/blob/e9c45a1/docs/research/exchanges-x2/ref-widths.json)

**Hide allocation, December 6.** The five hide entries use relation 10 (extended offset 3). Each standalone hide is 39 B and its REF entry is 14 B. The old IDs for hide objects, their descendants and the signed and snapshot examples have been recomputed.


## Timed roster replay

The join messages carry full callsigns. The host answers each join with a 28 B assignment that quotes the join and carries the short board number and a never-reused join sequence in one TEXT field (`N S`). Subsequent event inputs use only the board-assigned number and its original grant binding. Host succession uses the lowest live join sequence, so two desks that hear the same assignments in different orders elect the same successor. Names shown as expected results come from the receiver’s retained roster. [Events, exact join bytes, assignments and log oracle](roster.json)

| Time after opening | Expected receiver state |
|---|---|
| 0–40 s | W1AW opens as host #1 and assigns itself join sequence 1. K2XYZ, KA0XTT, WA4XAB and W1QTH join and receive numbers 2–5 with sequences 2–5. Each assignment is 28 B. |
| 120 and 130 s | Two non-author, non-host hides are rejected. The log records each issuer, object, target and reason. |
| 160–180 s | Host #1 designates #4. A snapshot from #3 does not satisfy the request; #4’s does. |
| 750 and 759 s | Silent member #5 expires. The host, last heard at 160 s, remains active at 759 s. |
| 760–763 s | Host #1 expires exactly at ten minutes. The lowest live join sequence is #2 (sequence 2), who takes over and can send the snapshot. The old designation lapses. #4 cannot designate itself; #2 designates #3, whose snapshot is accepted. |
| 764–767 s | W1QTH sends a fresh 33 B join (it annotates the board so the ID is new) and receives freed number #1 with join sequence 6. An old #1 grant is stale. The new #1 cannot hide W1AW’s old arrow; the rejection is logged. Host #2 can hide it. |
| 1360 s | Member #4, at 599 s after its last hearing, hides its own marks. The hide is admitted and later keeps that authority. |
| 1960 s | Member #4 expires at 600 s. A hide from its former binding is not admitted, has no effect and is not logged as a rejected hide. |
| Agreement | Two desks admit the same five opening assignments in different orders. After W1AW expires, both elect K2XYZ, the lowest remaining join sequence, even though K2XYZ arrived first on one desk and last on the other. |
