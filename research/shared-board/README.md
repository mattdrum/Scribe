# Shared board · local UX prototype

**For Matthew’s decision.** Two operators on a full-bandwidth peer link take short, alternating turns. Each can draw while the other holds the turn. Ink becomes visible to the other operator when a complete object arrives. On a scheduled HF net, several marks share a grant. The study observed about 2–7 marks per minute across a narrow-HF QSO and fewer on a net. The full-bandwidth estimate below comes from the peer session’s payload rate.

[Peer, desktop Day](frames/peer-desktop-day.png) · [Peer, phone Night Field](frames/peer-phone-night.png) · [Net, desktop Night Field and history](frames/net-desktop-night.png) · [Net, phone Day and late join](frames/net-phone-day.png)

## Try the replay

From a checkout with the project’s Python dependencies installed, run:

```sh
PYTHONPATH=scribe python research/shared-board/serve.py
```

Open `http://127.0.0.1:8797` on that computer. The local server supplies the existing packaged WASM and shared editor, and constructs objects with the Python reference writer. All receipts, local drafts, role selections and request history stay in this browser’s local storage. The server binds to loopback. Finishing a turn, requesting an ID or replaying a grant acts on fictional local data. There is no modem, network peer, forwarding, upload, hand-raise or grant writer. A future external upload would require a separate explicit opt-in.

1. **Peer to peer opens first.** K2XYZ holds the turn and WA4XAB is next by the observed handoff. Pick a tool and tap or drag. Add a note, move the last draft mark or undo it for free. **Add study bundle** builds the three measured marks together. Change the last transfer’s delivered bytes or elapsed time and watch the estimate change. **Finish local turn** freezes its receipt. **Replay peer turn** supplies the other end of the exchange. Reload to recover the board or unfinished draft.
2. **Try a missed update.** A turn holder or a grant alone cannot identify an active transmitter. **Replay heard DATA** identifies a sender only during the observed replay interval. A missed update shows “ETA unknown.” The peer replay charges ID when the session reports it due, once for that event. It does not add a new ID to each turn.
3. **Switch to Net.** W1AW opens as the claimed host. **Replay grant beacon** is an explicit fixture event. Finishing a turn consumes the local grant and the next grant stays unknown. Turn authoring never sets the hand-raise priority bit. Select **Enable proposed hide (relation 10)**, then **Show hidden marks**. Read the history for the author hide, the NCS hide, the unapplied request and the NCS un-hide. Reverse receipt order and the board stays the same.
4. **Try the one-byte boundary.** In Net, add the study bundle, enable the hide experiment, and choose **Hide** on K2XYZ’s arrow while replaying as K2XYZ. The composer changes from 99 to 113 B and identifies the second HF burst. Undo the draft hide to fit one grant again. The full-bandwidth peer calculation uses the session’s own capacity.
5. **Try a late join.** **Replay a gap** withholds a parent and lists its ID. The missing parent has provisional depth 1 and its child draws at depth 2. Descendants follow it, and arrival of the parent recalculates the paint order. Each **Request** builds one local FETCH. **Replay late join** opens a partial view of the advertised epoch with a **Fetch snapshot** banner. The banner names the designated sender or the longest-present fallback. Taking that offer retrieves only the root. Quoted history remains optional. A stored original, including a hidden turn or an earlier epoch, opens by its eight-byte ID.

6. **Replay a host handoff.** In Net, choose W1AW under **Replay as** and designate WA4XAB as the late-join snapshot sender. Advance nine minutes under **Replay station activity**. Replay a station ID for K2XYZ and WA4XAB, then advance one minute. W1AW is marked gone, K2XYZ becomes host, and the pending snapshot passes to K2XYZ. K2XYZ can designate WA4XAB again. A join for W1QTH can now reuse W1AW’s number. The old receipts still identify W1AW. The same controls work for a two-station peer board.

Use **Add a fitted or dedicated drawing** to place a #114 export into a local turn. A standard-library V1 vector file supplies its D ops directly in board grid units. Curved and marked arrows, cubic and smooth cubic runs, open and closed B-splines, filled rings, ellipses and positioned library symbols retain their original command order. Undo removes the import from the draft. The writer measures the complete new turn before accepting the import.

## What a station can show

| View | Evidence and behaviour |
|---|---|
| Board | Compose the current root and all admitted turns directly on one canvas. A mark carries the operator’s callsign label as well as a roster colour. Dashed draft/ghost marks also carry text. Day and Night Field have separate palettes. The phone puts the board and cost before history. |
| Floor | Peer mode shows the observed handoff. Net mode shows the current heard grant, any observed DATA sender and “next unknown” unless scheduling evidence is available. Airtime estimates exclude contention, turnaround, retries and waiting for a grant. |
| History | Each row shows claimed author, local receipt time in UTC, original byte length, relations, ID and status. **Original** opens the frozen bytes. After finishing a turn, undo creates a proposed hide of the selected original range. |
| Incomplete history | Give the missing reply target provisional depth 1 and draw its child at depth 2. Show the gap and recompute descendant depths when the parent arrives. List each missing ID once. The study’s addressed FETCH is 11 B for one eight-byte ID, including the one-byte source handle. Joining or discovering a gap never queues requests. |

## Objects and ordering

The blank board is an ordinary 12 B root. Its eight-byte SCRIBE-ID1 prefix is the board ID. A drawing turn has no H chunk. Its D ops use the root’s canvas, with one REF chunk carrying `annotate → board` and `reply → previous turn` (22 B framed). The first turn replies to the board. The fixture forks three ways after the arrow. Sort by reply depth and then eight-byte ID in ascending byte order. Receipt time is history metadata. Repeated copies add no ink. Conflicting claims stay unresolved.

**Board view** composes raw draw ops independent of arrival order. It bypasses the annotation wash and the thread viewer’s depth limit for this view alone. The study’s first mark went through grey values 0, 120, 184, 217, 235 and 244 over depths one through six under ordinary annotation rendering. Ordinary annotations continue to use §28.5. [V1 references, selectors and annotation rendering](../../spec/scribe-1.0.md#28-references-threads-and-store-and-forward)

**The hide experiment is off by default.** On December 6, 2026, Sparky, under Matthew’s delegation, assigned board hide to relation **10** (extended offset **3**). The writer and board view read the same [relation allocation](relations.json). Existing receipts carrying relation 7 stay available by ID and have no hide effect. A relation-10 entry targets a receipt with the existing zero-based ops[first,count] selector. A hide costs 39 B alone or 14 B per entry in a bundle with short selector operands. Matthew’s December 6 decision permits the item’s author or the current host to hide or un-hide it in either mode. Other operators see a disabled action. An incoming control uses its original claimed author and the host claim observed with that turn. The receiver retains this evidence alongside the original. A handoff, number reuse or fetch from a different sender cannot grant retroactive permission. A denied request remains in history with “Hide requested by W1QTH, not applied.” Every active authorized hide covers its target even when the target arrives later. A hide of a hide withdraws that tombstone. An independent active hide still covers the same mark. Originals stay intact. For a board hide, number the D ops first and then the individual control entries in REF order. A single hide with no drawing occupies slot 0. A hide of one bundled control leaves the other entries active.

**Snapshot and clear.** Write visible drawing emissions to a new root with `root → previous board`. Write one eight-byte `quote` per considered source-operation row in paint order. A bundled turn gets one row. Hidden drawings, hides, un-hides and unapplied requests each retain their history row. A later snapshot carries prior audit rows forward in order. A clear is a blank successor with only its root link. A receiver can draw the new root before obtaining its sources. The source list shows IDs and locally retained author claims and decisions, including denied requests. An operator blocked in the composer produces no turn to quote. A received denial contributes one quote. A quote alone carries its source ID; the decision text is local audit metadata. The snapshot compiler owns the new drawing. A quote’s position identifies an audit row and does not identify an individual visible mark. The bare blank canvas costs 12 B. A linked clear costs **25 B**, including its old-board REF. Dimensions and background alone can give separate blank boards the same content ID. The replay scopes the blank root to its peer session or net. [Ordered-source proposal #107](https://github.com/mattdrum/Scribe/pull/107)

## Presence and late join

The opener quotes its join and self-assigns short number 1 and join sequence 1. Every later assignment comes from the host. Its single quote identifies the join by its eight-byte ID. Its TEXT holds the lowest free number and the next never-reused sequence as decimal integers separated by one space. All six assignments in the study are 28 B each. A turn still uses its short number and delivery binding. Each receipt retains the station’s claimed callsign, join sequence and host at admission.

The desk measures 600 seconds of silence on its own monotonic clock. The loopback replay server supplies a steady clock origin across page reloads, and the browser measures elapsed receive time with its performance clock. UTC in history is for display. A direct station ID refreshes a live binding. Replaying an assigned join cannot refresh it. A stable OS boot ID also preserves leases across replay-server restarts on Linux and macOS. When the desk cannot establish continuity of its clock, it keeps the receipts, sequences and drafts and reacquires live memberships.

Expiry happens before a turn at the same instant. The desk releases the short number and hands pending snapshot service and host duty to the live member with the lowest host-issued sequence. A missing sequence holds host-only actions. A rejoin needs a fresh ID. In the study, W1QTH’s 33 B rejoin annotates the board and receives freed number 1 with sequence 6. A further rejoin can also reply to its preceding join to keep the ID distinct.

A stale-binding hide contributes neither a drawing change nor a rejection record. A hide admitted while its binding was live keeps its original authority through handoff and number reuse. A bound, unauthorized request still occupies a snapshot audit row.

Only the host may designate a live snapshot sender. On host loss the successor takes over pending requests and can designate again. If only the sender expires, the host can confirm the lowest-sequence fallback or select another sender. **Fetch snapshot** records one request. **Replay granted snapshot turn** simulates the actual response. A response from the former designee after handoff remains available for inspection and leaves the request open. A snapshot already admitted continues to draw. [Merged ADR](../../docs/adr/proposed-shared-board.md)

## Composer costs and limits

| Local measurement or study case | What the operator sees |
|---|---|
| Full-bandwidth peer replay | The example’s last transfer delivered 240 opaque B in 6 s, or 320 bit/s. A 99 B turn plus the 34 B directed envelope costs 133 B, **3.3 s DATA**. Doubling that session rate gives 1.7 s. Missing timing gives **ETA unknown**. The simulated link accepts 512 opaque B per burst. A current session ID costs 0 s on this turn. An ID due in this example adds one 2.5 s session event. All three link parameters are replay assumptions. |
| Reference-writer figures reproduced here | Arrow **75 B**, circle **40 B**, 20-character note **46 B**, bundled **99 B**, bundle plus hide **113 B**. The costs come from actual encoded objects with eight-byte IDs. Coordinates, text and pen state affect lengths. The preview remeasures the draft after each edit. |
| Scheduled HF profile | 112 opaque B per fragment, one burst per granted drawing turn. **99 B = one burst, 22.5 s DATA + ID** in the supplied study. **113 B = two bursts**, one byte over. The composer holds the oversized draft for editing. The study’s optional signature adds **87 B** and takes that 99 B example to two fragments. |
| Supplied session study | The live net fixture is **372 B** across its blank root and nine turns. The separate #110 study totals **536 B** for ten turns. #110’s late-join snapshot service uses **364 B / four fragments**, including its 337 B snapshot plus the announcement, request and acknowledgement. Ten individual fetches use **806 B / ten grants**. Those totals describe the supplied study. Each replay row reports its independently written size. |
| Epoch limits | 1,792 B per object in the study profile. Around **50 marks** fit a typical epoch snapshot. Suggest cutting near **30**. Cap the prototype epoch at **256** drawing marks and control entries. Count hidden marks toward the limit. An over-cap epoch shows its last admitted root and keeps its operations in history. Only vector marks and notes are admitted. |

[QUILL payload profile](../../quill/PAYLOAD.md) · [Directed envelope](../../quill/NO_NET.md) · [Net scheduling research](../../quill/research/NET_DESIGN.md)

## Open for Matthew

- Should a full-bandwidth peer session negotiate a byte ceiling, delivered-payload rate and ID-due event separately? Which link events can establish the observed floor or clear a stale estimate?
- How should the operator distinguish independently started, byte-identical blank roots across sessions?
- How should peers reconcile simultaneous successor roots? Matthew settled who designates the late-join sender. Should copied marks retain per-op selectors across multiple snapshots? The 30-mark interval is a sizing recommendation.

## Verification

```sh
PYTHONPATH=scribe python -m pytest -q research/shared-board/test_writer.py
PYTHON=python3 node research/shared-board/model.test.mjs
```

The hosted writer test reproduces the full relation-10 entry and CRC, the 39 B hide object, all six assignments and the fresh rejoin. The hosted WASM replay reads the checked-in session and roster, exercises both desks’ assignment orders, and verifies the 599/600 s hide race and snapshot handoff. It also checks ordered paint and gap repair, mixed drawing/control slots, 128 shuffled deliveries and the 256-operation cap. [Hide bytes](../../docs/research/shared-board/ref_hide.json) · [Session](../../docs/research/shared-board/session.json) · [Timed roster and successor agreement](../../docs/research/shared-board/roster.json)
