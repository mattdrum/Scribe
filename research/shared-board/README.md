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
5. **Try a late join.** **Replay a gap** withholds a parent and lists its ID. The child stays on the canvas at provisional depth 1. Descendants follow it, and arrival of the parent recalculates the paint order. Each **Request** builds one local FETCH. **Replay late join** opens a partial view of the advertised epoch with a **Fetch snapshot** banner. The banner names the designated sender or the longest-present fallback. Taking that offer retrieves only the root. Quoted history remains optional. A stored original, including a hidden turn or an earlier epoch, opens by its eight-byte ID.

6. **Replay a host handoff.** In Net, choose W1AW under **Replay as** and designate WA4XAB as the late-join snapshot sender. Advance nine minutes under **Replay station activity**. Replay a join for K2XYZ and WA4XAB, then advance one minute. W1AW is marked gone, K2XYZ becomes host, and the pending snapshot passes to K2XYZ. K2XYZ can designate WA4XAB again. A join for W1QTH can now reuse W1AW’s number. The old receipts still identify W1AW. The same controls work for a two-station peer board.

Use **Add a fitted or dedicated drawing** to place a #114 export into a local turn. A standard-library V1 vector file supplies its D ops directly in board grid units. Curved and marked arrows, cubic and smooth cubic runs, open and closed B-splines, filled rings, ellipses and positioned library symbols retain their original command order. Undo removes the import from the draft. The writer measures the complete new turn before accepting the import.

## What a station can show

| View | Evidence and behaviour |
|---|---|
| Board | Compose the current root and all admitted turns directly on one canvas. A mark carries the operator’s callsign label as well as a roster colour. Dashed draft/ghost marks also carry text. Day and Night Field have separate palettes. The phone puts the board and cost before history. |
| Floor | Peer mode shows the observed handoff. Net mode shows the current heard grant, any observed DATA sender and “next unknown” unless scheduling evidence is available. Airtime estimates exclude contention, turnaround, retries and waiting for a grant. |
| History | Each row shows claimed author, local receipt time in UTC, original byte length, relations, ID and status. **Original** opens the frozen bytes. After finishing a turn, undo creates a proposed hide of the selected original range. |
| Incomplete history | Draw the child at provisional depth 1 when its reply target is missing. Show the gap and recompute descendant depths when the parent arrives. List each missing ID once. The study’s addressed FETCH is 11 B for one eight-byte ID, including the one-byte source handle. Joining or discovering a gap never queues requests. |

## Objects and ordering

The blank board is an ordinary 12 B root. Its eight-byte SCRIBE-ID1 prefix is the board ID. A drawing turn has no H chunk. Its D ops use the root’s canvas, with one REF chunk carrying `annotate → board` and `reply → previous turn` (22 B framed). The first turn replies to the board. The fixture forks three ways after the arrow. Sort by reply depth and then eight-byte ID in ascending byte order. Receipt time is history metadata. Repeated copies add no ink. Conflicting claims stay unresolved.

**Board view** composes raw draw ops independent of arrival order. It bypasses the annotation wash and the thread viewer’s depth limit for this view alone. The study’s first mark went through grey values 0, 120, 184, 217, 235 and 244 over depths one through six under ordinary annotation rendering. Ordinary annotations continue to use §28.5. [V1 references, selectors and annotation rendering](../../spec/scribe-1.0.md#28-references-threads-and-store-and-forward)

**The hide experiment is off by default.** On December 6, 2026, Sparky, under Matthew’s delegation, assigned board hide to relation **10** (extended offset **3**). The writer and board view read the same [relation allocation](relations.json). Existing receipts carrying relation 7 stay available by ID and have no hide effect. A relation-10 entry targets a receipt with the existing zero-based ops[first,count] selector. A hide costs 39 B alone or 14 B per entry in a bundle with short selector operands. Matthew’s December 6 decision permits the item’s author or the current host to hide or un-hide it in either mode. Other operators see a disabled action. An incoming control uses its original claimed author and the host claim observed with that turn. The receiver retains this evidence alongside the original. A handoff, number reuse or fetch from a different sender cannot grant retroactive permission. A denied request remains in history with “Hide requested by W1QTH, not applied.” Every active authorized hide covers its target even when the target arrives later. A hide of a hide withdraws that tombstone. An independent active hide still covers the same mark. Originals stay intact. The replay uses [0,1] to address a hide-only receipt’s single control entry. A V1 ops selector normally indexes D ops, so this interpretation requires Matthew’s decision.

**Snapshot and clear.** Write visible drawing emissions to a new root with `root → previous board`. Write one eight-byte `quote` per considered source-operation row in paint order. A bundled turn gets one row. Hidden drawings, hides, un-hides and unapplied requests each retain their history row. A later snapshot carries prior audit rows forward in order. A clear is a blank successor with only its root link. A receiver can draw the new root before obtaining its sources. The source list shows IDs and locally retained author claims and decisions, including denied requests. An operator blocked in the composer produces no turn to quote. A received denial contributes one quote. A quote alone carries its source ID; the decision text is local audit metadata. The snapshot compiler owns the new drawing. A quote’s position identifies an audit row and does not identify an individual visible mark. The bare blank canvas costs 12 B. A linked clear costs **25 B**, including its old-board REF. Dimensions and background alone can give separate blank boards the same content ID. The replay scopes the blank root to its peer session or net. [Ordered-source proposal #107](https://github.com/mattdrum/Scribe/pull/107)

## Presence and late join

The first join establishes the replay host. The shared reader decodes the full claimed callsign from the join’s ordinary V1 text. Each admission gets a fresh local binding so delayed activity under a released number cannot refresh its new holder. The local session assigns a one-byte number for activity, roles and the FETCH source field. Finishing a turn freezes the callsign and the observed host alongside its receipt. The local replay simulates joins and designation using existing V1 objects and local delivery metadata.

A station becomes gone exactly ten minutes after its last observed join or activity. The receiver releases its number and hands the host role to the longest continuously present station. Equal join times use recorded admission order. A repeated join from an active callsign refreshes activity and preserves seniority. A join after expiry starts a new presence interval. With everyone gone the board has no host or sender until the next join. The board checks elapsed time on reload as well as while open.

Only the active host can designate a present late-join snapshot sender. An empty designation or a departed sender selects the longest-present station. A host handoff clears the previous designation. The successor serves the pending request and can name another sender. The banner names the selected responding callsign. **Fetch snapshot** records one explicit request under the requester’s short number. Use **Replay granted snapshot turn** to simulate a response from a bound station. A turn from another sender leaves the request pending. The response preserves the original compiler and ordered source quotes. Designating a sender confers neither hide authority nor a transmission grant.

## Composer costs and limits

| Local measurement or study case | What the operator sees |
|---|---|
| Full-bandwidth peer replay | The example’s last transfer delivered 240 opaque B in 6 s, or 320 bit/s. A 99 B turn plus the 34 B directed envelope costs 133 B, **3.3 s DATA**. Doubling that session rate gives 1.7 s. Missing timing gives **ETA unknown**. The simulated link accepts 512 opaque B per burst. A current session ID costs 0 s on this turn. An ID due in this example adds one 2.5 s session event. All three link parameters are replay assumptions. |
| Reference-writer figures reproduced here | Arrow **75 B**, circle **40 B**, 20-character note **46 B**, bundled **99 B**, bundle plus hide **113 B**. The costs come from actual encoded objects with eight-byte IDs. Coordinates, text and pen state affect lengths. The preview remeasures the draft after each edit. |
| Scheduled HF profile | 112 opaque B per fragment, one burst per granted drawing turn. **99 B = one burst, 22.5 s DATA + ID** in the supplied study. **113 B = two bursts**, one byte over. The composer holds the oversized draft for editing. The study’s optional signature adds **87 B** and takes that 99 B example to two fragments. |
| Supplied session study | The live net fixture is **372 B** across its blank root and nine turns. The separate #110 study totals **536 B** for ten turns. #110’s late-join snapshot service uses **364 B / four fragments**, including its 337 B snapshot plus the announcement, request and acknowledgement. Ten individual fetches use **806 B / ten grants**. Those totals describe the supplied study. Each replay row reports its independently written size. |
| Epoch limits | 1,792 B per object in the study profile. Around **50 marks** fit a typical epoch snapshot. Suggest cutting near **30**. Cap the prototype epoch at **256** drawing marks and control entries. Count hidden marks toward the limit. Keep the deterministic overflow in history. Only vector marks and notes are admitted. |

[QUILL payload profile](../../quill/PAYLOAD.md) · [Directed envelope](../../quill/NO_NET.md) · [Net scheduling research](../../quill/research/NET_DESIGN.md)

## Open for Matthew

- Should a full-bandwidth peer session negotiate a byte ceiling, delivered-payload rate and ID-due event separately? Which link events can establish the observed floor or clear a stale estimate?
- Approve board-specific flat rendering and a way for peers to recognize a board? The prototype selects that view locally. How should independently started, byte-identical blank roots be distinguished across sessions?
- What should a selector mean on a hide-only or mixed drawing/control turn? The prototype labels author and host authority **claimed**.
- How should peers reconcile simultaneous successor roots? Matthew settled who designates the late-join sender. Should copied marks retain per-op selectors across multiple snapshots? The suggested 30-mark interval, 256-op cap and one-root late join remain proposals.

## Verification

```sh
PYTHONPATH=scribe python -m pytest -q research/shared-board/test_writer.py
PYTHON=python3 node research/shared-board/model.test.mjs
```

The writer checks exact sizes, original IDs, linked clears, selector cost and quote order. The allocation regression uses the target ID and ops[2,1] selector from [the #110 vector](https://github.com/mattdrum/Scribe/blob/df51e0a4abc50ca0f0d3c3751da993a0d250db0e/docs/research/shared-board/ref_hide.json) and checks the complete updated entry and chunk, including the CRC. The replay also opens a frozen relation-7 receipt and checks that its target stays visible. The receiver check uses the packaged WASM to read each reference-written receipt, then compares 128 shuffled deliveries, duplicates, manual gap recovery, author/host outcomes and a 257-turn chain. Session cases cover the timeout boundary, simultaneous expiry, seniority ties, number reuse, designation and fallback. The same replay test reads the [#110 timed roster](https://github.com/mattdrum/Scribe/blob/df51e0a4abc50ca0f0d3c3751da993a0d250db0e/docs/research/shared-board/roster.json) alongside its session vector when available in the checkout. An explicit vector directory can also be passed to the Node command. It checks all joins and snapshot deliveries, both leases of station 1, host-only controls and the three exact rejection records. Hosted CI runs both board tests. The four wireframes are captures of the running prototype.
