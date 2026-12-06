# Exchange editor · operator interaction specification

**Draft for the editor session.** Keep the recipient, selected occurrence, send cost and permission to take a turn visible together. Use the [client decisions](../adr/proposed-exchange-client.md), [X1 replay contract](../research/exchanges/ACCEPTANCE.md) and [X1b queue findings](../research/exchanges-x1b/FINDINGS.md).

## Working surfaces

| Surface | Contents and interaction |
|---|---|
| Band activity | Show time, direction, known call/addressee, lane/offset, mode and decode status. Distinguish energy, own TX/mute, an overheard envelope and a complete object. Fold a repeat into the transfer count. Tapping an invitation opens it. Hearing a new burst leaves a pinned editor in place. Retain both offsets for split operation. |
| Conversations | One row per occurrence or shared session, with peer/room, last usable turn, local outcome, unread count and outstanding question. Under a CQ show callers separately. Under a shared session show separate subjects. Park preserves the selection, draft, caret and scroll. Open a late-close badge deliberately; Back restores the current caller. |
| Thread | Show call, time, direction, public comment, media and typed links. Jump to the original and return to the prior scroll anchor. Missing parents retain readable content and Ask for context. Ambiguous ones offer inspection. Show corrections alongside originals. Filter media by author, day, type and caption. Quote pins the selected original; a root groups subjects. |
| Step and next action | Derive the local step from evidence. Everyday progression is Invitation → Selected → Report → Copy acknowledged → Confirmed/Closed. For other profiles use the actual outstanding question, field, receipt or grant. Show one primary action labeled with its peer or target. One tap prepares a draft, opens review or continues listening. Transmit evidence begins only on an actual simulated send. |
| Composer and comment | Keep target, occurrence, relation and mode in the header. Shortcuts insert a template into a draft. Place Public comment beside the outgoing preview. Revalidate recipient, parent, cost and grant before releasing a previewed turn. On change, retain the draft and explain what needs review. |
| Log and private notes | Offer the eligible record class, including Log QSO, Record custody or Save attempt. Show the reason if disabled. Review the local perspective and original fields; Update opens the linked row. A separate pane labeled **Private note · saved on this device** saves directly to local storage. Public comments have their own input. |
| Outbox and chair | Show own position, age, target, revision, priority reason, mode, outstanding fragments and basis of ETA. Edit/cancel before release. A current decoded grant shows lane, expiry and countdown. An expired grant returns to waiting. Chair can poll/grant, defer, recall for a fresh grant, hand off the human list or close intake. On an open frequency operators listen, yield, retry or clear their own draft. |

## Desktop · the old 73 arrives

At KA0XTT in X1-50 step 8, WA4XAB closes the earlier confirmed contact. The selected new caller stays in the editor. [Step-by-step views](../research/exchanges/x1-50-a-delayed-close-after-a-fresh-cq.md)

```text
Band activity                 Conversations           Working thread · KC2XDE
16:03  WA4XAB → KA0XTT  73     ▸ KC2XDE  Selected       #6 KA0XTT → ALL
       Late close              WA4XAB  Closed · 1 new    CQ short contacts again
       [Open old contact]                             #7 KC2XDE → KA0XTT
                                                         FN31
                                                      Caller selected
                                                      [Prepare report to KC2XDE]
                                                      [Favorites]  [Park]
```

Prepare report opens the step 9 draft. The measurement is local or operator-entered. Preview keeps the visible thread at steps 6–7.

```text
To KC2XDE · Reply to #7 FN31 · HF250 normal
Signal report   -02 dB          Public comment [                       ]
46 B SCRIBE + 34 B REPLY = 80 B payload          92 B logical link
1 burst · 18.616 s DATA + 3.900 s ID = 22.516 s
[Review turn]   [Park draft]
```

Its REF points to `f6442119`; the transport response echoes 50007. The late 73's REF points to `4a28b4e6`. Opening that branch and returning restores the new caller's draft, parent and insertion point.

## Local log review and locked note pane

At X1-50 step 5 KA0XTT reviews the first contact from its own perspective. Log review is a local action. Opening the separate locked pane retains the current occurrence; the public composer has its own comment input. The accessible label is plain text (“Private note · only on this device”). Render the adjacent lock as a decorative icon with aria-hidden=true or a null native content description.

```text
Log review · KA0XTT                          🔒 Private note · only on this device
Peer     WA4XAB       20 m / QUILL           Owner         KA0XTT
Filed at 16:02:08Z    Confirmed #5           Contact       WA4XAB · first occurrence
Sent     -03 dB       Copied -04 dB          [First hunter's closing arrived between the
                                              next caller and its report.]
[Confirm log]  [Back]                        [Save private note]  [Back to local log]
[Open private note]
```

On a matching §3.5 key, replace Confirm log with **Already logged · compare fields** and **Update existing row**. Keep both occurrences accessible in history. The note shown is a later local edit. [X1-50 filings](../research/exchanges/x1-50-a-delayed-close-after-a-fresh-cq.md)

## Phone · the missing photo fragment

WA4XAB in X1-43 after step 3 (left), then after repair at step 5 (right). The thread gains the original once. The partial bitmap, repair and full bitmap have separate costs. [Photo trace](../research/exchanges/x1-43-a-photo-is-missing-its-last-fragment.md)

```text
‹ Conversations     KA0XTT        ‹ Conversations     KA0XTT
40 m · HF250 normal               40 m · HF250 normal
#1 One small field photo …        #1 One small field photo …
#2 Ready for the thumbnail        #2 Ready for the thumbnail
                                  #3 [Antenna photo]   [Open]
Incomplete transfer · 4/5         Image complete · CRC checked
Last fragment missing             Reply to image available
[Review missing fragment]         [Review full bitmap receipt]
[Park]    [Local log]             [Favorite]   [Local log]
```

The step 4 partial bitmap is 0x000f. Step 5 sends fragment index 4 only, 55 opaque B and 67 logical B. WA4XAB can file the attachment after validation while KA0XTT waits. Step 6 returns 0x001f. The human acknowledgment on step 7 is another message.

## Phone · a routine status waits

KB7XFG's local outbox while base reads the subject-found report in Lantern. The field member KE3XKL heard the priority opening. The ridge leader has no evidence of its position in the net-wide queue. [X1b-02, steps 13–20](../research/exchanges-x1b/x1b-02-lantern-search-exercise.md)

```text
‹ Lantern · 40 m                ‹ Outbox · KB7XFG
PRIORITY · KE3XKL               Ridge status   Held
Subject found · B3 footbridge   First in my outbox
[Open report] [View read-back]  Awaiting grant · ETA unknown
                                Quote my gate check-in #4
Routine status still held       [Edit draft]  [Cancel draft]
[View my outbox · 1]            [Return to net]
```

Base reads back the report on step 15. The priority banner preserves keyboard focus. After a decoded grant show “Assigned row · starts in …” and expiry. Cancelling removes the local draft; a previously announced reservation can still go unused. After first DATA, preserve the bytes for retries. Subsequent edits create a new draft.

### Chair console · Lantern cycle 34

```text
KA0XTT · Lantern chair           Decoded requests           Heard intent
Broad window 33                  KE3XKL  seq 14  +2993.950   chat · 6 units
                                 KB7XFG  seq 20  +3001.950   chat · 5 units
Cycle 34 · KE3XKL assigned       DATA +3082.000–3100.616 s · ID ends +3104.636 s
Beacon decoded +3072.472 s       Starts in 9.528 s           Urgency unknown
[Defer next routine row]  [Review pending KB7XFG]  [Close intake]
```

Only the completed subject-found report changes the indicator to Priority. Before that, receipt order breaks the tie between two chat requests. The ridge request remains pending through the response polls. After a missed beacon the requesting desk returns to “Await grant · ETA unknown.” Defer or recall operates on future grants. [Request and grant ledger](../research/exchanges-x1b/x1b-02-lantern-search-exercise.json)

**Navigation and accessibility.** Desktop can show three panes. At phone width show one active pane with labeled Back, an anchored primary action and separate Activity, Conversations, Outbox and Local log views. Restore scroll, focus and draft on return. Day and Night Field share labels and controls. Identify priority, unread, partial and failed states with text and shape as well as color. Announce state transitions and urgent reports without moving the user's selection. Avoid announcing every countdown tick. The X1b skim provides both themes and a turn table alongside the timelines.

## Composer cost and burst warning

Dry-run the same public serializer and envelope choice used by the draft. Measure the SCRIBE stream with its slots, optional comment, REF widths/origins and any signature. Display SCRIBE, envelope, opaque and logical bytes; number of bursts, one-way DATA airtime and separate ID. Distinguish actual controls, retries and estimated queue/service time. A private note changes none of these figures. [X1 accounting](../research/exchanges/README.md#bytes-and-airtime)

For compact HF, let L be opaque bytes, including the actual envelope selected for this turn. No-net DIRECT/REPLY adds 34 B on HF250, H2 or A1; a shared turn has 0 B of peer envelope even when a chair directs the net. Choose the envelope by addressing context before selecting the PHY cost formula. For a legal object, fragments = max(1, ceil(L / 112)); logical bytes = L + 12 × fragments. DATA costs 18.616 s/fragment on normal and 50.624 s/fragment on flutter. Above 1,792 opaque B (16 fragments) show “Exceeds this transfer profile” and keep the draft held. Price H2 and A1 using their whole-message calculators over L. An unavailable mode displays measured bytes and “Airtime unavailable.” Price a repair by the indices actually sent. [QUILL payload](../../quill/PAYLOAD.md) · [Mode formulas](../research/exchanges/README.md#bytes-and-airtime)

**Reproducible boundary.** Take X1-50 step 9 with its slots and REF. Set the template greeting (public comment) to “Clear on the ridge with the small vertical at sunset and steady again on the loop”. The reference writer produces 78 SCRIBE B. Appending a single period produces 79 B with the reference writer and this compressed template. The +1 B crossing depends on the actual text encoding/compression. Other comments or serializers can have a different byte delta for the same keystroke.

| Directed draft | Opaque / logical B | Normal DATA + this trace's ID | Feedback |
|---|---:|---:|---|
| Comment through “loop” | 112 / 124 | 18.616 + 3.900 = 22.516 s | 1 burst · full |
| Append period | 113 / 137 | 37.232 + 3.900 = 41.132 s | **Comment adds a second HF burst · +18.616 s DATA** |

```text
Review turn · KC2XDE · -02 dB
Public comment   … steady again on the loop.
⚠ Comment crosses 112 B · 1 → 2 bursts
79 B SCRIBE + 34 B REPLY = 113 B · 137 B logical link
37.232 s DATA + 3.900 s ID = 41.132 s   (+18.616 s)
[Edit comment]  [Keep and review]
```

**X1b shared-turn comparison.** Dry-run Lantern step 1 with its original CQ slots and a public greeting of “Please keep the creek team on this net until base has copied the field report and the board marker at the north footbridge before the next roll call”. Keep shared addressing in both revisions. KA0XTT's ID is 3.900 s per DATA fragment in this profile. [Original Lantern CQ](../research/exchanges-x1b/x1b-02-lantern-search-exercise.json)

| HF250 normal shared draft | SCRIBE + envelope → opaque / logical B | Grants | DATA | ID per fragment | Occupied with IDs |
|---|---:|---:|---:|---:|---:|
| Through “call” | 112 + 0 → 112 / 124 | 1 | 18.616 s | 1 × 3.900 s | 22.516 s |
| Append period | 113 + 0 → 113 / 137 | 2 | 37.232 s | 2 × 3.900 s | 45.032 s |

The extra grant adds 22.516 s of occupied time including its ID. Elapsed service also includes the wait for that grant. A 79 B *shared* draft by itself fits in one HF burst. H2 and A1 apply their whole-message model to the serialized opaque length. For example X1-09 #2 (H2) prices 45 + 34 B; X1-03 #2 (A1) prices 53 + 34 B. X1b A1 turns price the whole shared stream + 0 B envelope, plus their ordinary PHY framing. [X1 accounting](../research/exchanges/README.md#bytes-and-airtime)

Compare with the previous revision and the same draft minus its public comment. Attribute a crossing to the comment only when the measured delta supports it. Addressing and REF width can change the cost too. Warn once on crossing each new multiple of 112, show increment and total, and clear on reversal. Reprice queued edits. The X1b directed profile adds an ID and grant for each fragment; show occupied time and earliest feasible completion separately.

## Step favorites and profile defaults

Rank the operator's pin for this profile and step first, then the profile default, then compatible alternatives. Offer Edit and Preview. Resolve peer, occurrence, target, measured report and current activity references when recalled. Preserve a serial on a same-exchange fill. Changing caller clears caller-specific values. Save only chosen public template values. Exclude private notes, stale bindings, queue state and obsolete measurements.

| Profile | Offer on opening → working turn → completion |
|---|---|
| Normal HF/VHF, DX | CQ/grid or sked → measured report / R + report / repeat field → RR73 or courtesy close. DX adds selected caller, split listening offset and next caller. |
| Contest | Run CQ or search reply → serial/name/section or Field Day class/section → field-only fill, TU, next caller or QSY. Show applicable dupe scope. |
| POTA/SOTA | CQ park/summit → own/other reference and applicable report → P2P/S2S read-back, close or separate spot draft. |
| Nets and SAR | Open roster → offer traffic, grant/check-in, assignment, status or exercise marker → handoff/read-back, defer, release or close intake. |
| Weather, ARES, NTS | Observation/form → measurement/basis, fill, exact forward or two-source master → custody, whole-form reply or local delivery review. |
| Ragchew, technical, group | Invite/join → free line, quote old photo/card, diagram, comparison reading or named handoff → human receipt, save attachment/session, optional 73. |
| Recovery at any step | Unconfirmed → inspect binding and offer exact retry. Partial → review missing indices. QRM → request field only. Timeout/abandon → save attempt or resume. |

Selecting a favorite while another station holds a grant fills a local draft. A proposed correction opens side-by-side review. Link confirmed, human copy, filed and delivered remain separate labels. Filing gates and detailed local recovery rules are in the [client ADR](../adr/proposed-exchange-client.md).
