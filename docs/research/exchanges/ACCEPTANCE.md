# Replay contract for the exchange editor

Run each of the 50 `x1-*.json` files twice, once from empty local stores plus the fixture's setup, and once with a close/reopen checkpoint. Use one offline client instance, clock, receiver, outbox, log and note store **per station**. The baseline comprises 364 events and 852 station-screen observations per pass. Fixture steps are observer labels. Two real clients never share fixture step numbers, expected displays or a global index of original messages. [X1 data dictionary](README.md) · [Local state and gates](../../adr/proposed-exchange-client.md)

## Inputs and expectations

| Feed to the indicated adapter | Reserve for the test observer |
|---|---|
| Initial profile, band/mode, calls and roles; intentional setup from `initial_state`; local clock, local operator choices, send result, received original/fragments or control as actually observed. Scope the envelope, group binding and receiver availability per station. | `screens`, `refs[].event`, expected digest, airtime, filed records, notes expected at other desks, and the sender's complete bytes where the listener heard only energy or a fragment. Never use expected focus, thread or step to advance the client. |
| Sender enters the authored body, template and public comment (or supply the original bytes to a transport-only adapter). Apply the scripted choice to the correct local composer, peer/parent and mode. For local-only events inject the operator gesture and elapsed eligible windows. | Compare decoded slots/form fields, references, initial send/retry identity and serialized cost. `kind` and the operator's narrative describe intent. A fixture label such as QSL is not an extra field carried by every representation. |
| Use separate scripted selection, filing and private-note gestures for the indicated operator. The fixture names a record, owner, event and time when the operator actually saves it. | Check eligibility independently against profile evidence, then check local row, perspective, idempotence, time and ownership. Receiving a message, rendering a screen or reading a fixture row cannot file someone else's record. |

Initialize the special cases from their explicit setup. X1-15 seeds a same-band digital contest row. X1-26 has two independent relay hops. X1-38 has one monitor on the three agreed lanes. X1-39 starts the third station at event 3 with an empty store. X1-42 starts with an earlier QSO in both logs. X1-48 closes the first local session before opening a second encounter under the same calls. All cases are independent; the repeated fictional calls never share state across files.

## Drive one step

1. Advance virtual time to `start_utc`. Prepare the specified local action using the same editor entry point an operator would use. For a production-copy-independent test, translate narrative gestures into a small script (select caller, reply to visible item, apply fill, end wait, file, etc.) before the run. Freeze that script independently of the implementation. For example the X1-07 runner follows incoming activity while unpinned on steps 2–3, then chooses the first caller for step 4. In X1-50 the runner pins the new caller on step 7. The late close on step 8 supplies no selection gesture.
2. Decode the sender's `stream_b64` to original bytes. Where supplied, use the existing DIRECT/REPLY envelope, or reconstruct compact DATA from the transfer binding and fragment indices. Interpret `frame_hex` as the actual ACK frame. A full repeat and a selective repair use the original immutable bytes. Keep harness IDs outside the simulated protocol. Record a map from local receipt/arrival handles to fixture occurrences for **comparison only**.
3. Deliver each local adapter input according to the reception table below. Validate transport completeness and framing/CRC before admitting a content identity. Match REF and envelope evidence using the client. For the fixture's single partial image, deliver indices 0–3 of five to the listener; index 4 first reaches it at the repair. Keep the whole object available only at the sender until then.
4. Advance to `end_utc`, process callbacks and take an observation at every station. For equal `simultaneous_group` use one transaction over all participants and compare every member's expected screen at `snapshot_utc`. Do not invent a period in which a transmitting member heard its neighbors. Record local Log eligibility before applying the scripted filing. Apply owner-only notes at the designated after-step. Filing does not advance the conversational turn.
5. Compare the visible projection and local side effects. On mismatch report scenario, step/batch, station, UTC, field, expected vs actual, local receipt/binding and prior selection. Run the same projection in Day and Night Field and at phone and desktop widths. On a small screen an inactive pane can be inspected by navigation with Back; it must restore the pinned target and draft.

| `reception` (X1 count) | Input and assertion |
|---|---|
| sent (354), copied (414) | Own transmitted turn or locally decoded item/control. A matching bitmap updates transfer state. A duplicate preserves one content delivery. |
| band only (44) | Envelope/activity indication only. May show heard calls/direction; no decoded content, reply target or inbox addition. |
| no event (11), local (10) | Other desk sees no action and retains its prior view. At the acting desk, apply the explicit wait, timeout, abandon, review, spot or delivery decision. Zero radio bytes. |
| unheard (7), undecoded (5) | Off path/unavailable or energy with failed decode. Only the latter gives energy evidence. Supply no invented peer, body or reference. |
| half-duplex (6), partial (1) | Receive muted during own burst, or locally valid fragments/bitmap only. Incomplete content cannot become a reference target. |

## Check each screen

| Fixture field | Observable comparison |
|---|---|
| `band_activity` | Last displayed observation: direction, observed participant/address/lane if available, and energy, collision/mute, orphan/late or fragment status. Preserve the previous observation on `no event`. |
| `focus` | Active local peer/occurrence, band invitation or shared session. Distinguish two invitations with identical bytes. Check pinned recipient, draft parent and scroll anchor unchanged across a parked arrival. |
| `thread` | Ordered list of visible, delivered original occurrence handles, projected to fixture step numbers. Compare the entire list. Controls belong to transfer progress. Sibling cards appear independently. A partial/duplicate does not add a row. |
| `step` | Compare displayed meaning and role using the client's accessibility/state projection: invite, selected, requested field, copy, confirmed, closed, waiting/ended, partial, proposed correction, link confirmed, etc. Check direction and counts/qualifiers. “Receipt returned” at the receiver and “Link confirmed” at the sender are different expectations. |
| `next` | Compare action and referent, including intentional waiting, field to repeat, peer/card to target and role authorized to act. “Keep the new caller selected” asserts no focus/target change. A review action opens a preview with the selected evidence. Use an explicit reviewed mapping from fixture English to action + arguments when UI copy differs. Treat an unmapped expectation as a failing/incomplete test, never as a wildcard. |

The expected English is suitable as a literal golden for a reference presenter. A localized product can instead compare these semantic projections. A trace with free-form text or an arbitrary operator choice may need a scripted gesture or assigned local intent from the human script. It cannot require a client to deduce that choice from the over-air bytes. Keep product-copy snapshots separate from this behavioral check.

## Checkpoints that catch false positives

| Fixture and observation | Result required |
|---|---|
| X1-01 #5, X1-30 #4 | Bilateral exchange can be filed before courtesy 73; a ragchew can continue after filing. Filing twice links to one local occurrence. |
| X1-25 #6 / X1-26 #3–8 / X1-27 #6–7 | The weather master quotes both actual observations. Preserve the two-hop form's origin and reply block. A radiogram accepted into custody cannot appear as delivered until the separate local delivery gesture. |
| X1-38 #2–4 | At the batch boundary the album keeper sees [1,2,3,4]; each sender sees [1, own card]. All three siblings point to #1. |
| X1-39 #3 | Late KC2XDE sees [3], original unavailable. On a variant replay inject a valid missed parent afterward and verify in-place resolution without scrolling. With a second prefix match, show ambiguity; no guessed binding or fabricated earlier arrival. |
| X1-42 #1–5 | WA4XAB has one card after #1. KA0XTT is unconfirmed after #3, then gets its full ACK at #5. Repeating the same complete binding adds no card or new contact. |
| X1-43 #3–7 | At #3 sender sees [1,2,3], receiver [1,2] plus 4/5 fragments. The repair completes original #3 at the receiver. The #6 full bitmap and #7 human copy remain separate evidence. |
| X1-45 / X1-49 | Signed and unsigned proposed corrections preserve originals. Explicit review must precede a log amendment. |
| X1-48 #3 and #6 / X1-50 #8 | Preserve two filings across byte-identical roots and reopen; compare unique occurrence handles. At the runner in #50 keep [6,7] and KC2XDE while the old branch gains #8. |

For the restart pass choose a pre-terminal checkpoint (after partial/timeout/pending result where present), close the client, reopen its local store, replay the last committed receipt and finish. Compare views, log multiplicity, pending parents, held drafts and private-note ownership with the uninterrupted run. Inject a stale binding as a separate negative variant: keep the history and suppress an unbound retry. A passing report covers **50/50 scenarios, 364/364 ordered turns and 852/852 station observations per pass**, with zero unmatched fields or unapproved oracle exceptions.

## Private-note leak test

Add an owner-only note containing a unique Unicode sentinel after a saved X1-32 exhibit contact. Keep a different known public caption on the card. Reopen, edit the note, update the log and recall a favorite. Exercise fresh card composition, reply, forward, favorite save/recall/instantiate, signature, receipt/ACK, retry, export and share-preview paths. Compare each public serialization byte-for-byte to the same action from a note-free twin store with clock, keys, randomness, message number and binding fixed. Decode/reassemble outputs and inspect nested slots, form fields, extras, ADIF COMMENT, original wire blob and favorite persistence. The public caption must survive wherever appropriate. Neither private sentinel may appear, including after transcription/compression/encoding. The owner still sees the edited note after reopen; the other station and every outgoing preview see neither. This catches both a slot-175 mapping mistake and accidental copying of a whole database row into a public object. [Draft logbook ADR](https://github.com/mattdrum/Scribe/blob/e589cf100d679d8b7410a7dc258de08f4be7ab8c/docs/adr/0014-log-database.md)

## X1b extension

Run the same station projection for the 12 shared-channel fixtures, with 267 successful public turns and 1,760 end-of-turn observations. Drive simulated time through each burst, outbox action and interval boundary. At a queued/changed/cancelled draft check the acting station's outbox and the absence of any new wire object. At a decoded grant compare remaining countdown with the grant boundary. On open contention compare retries and mute/energy; reveal no other station's private queue. Recompute occupied time from the union of burst intervals, then compare the elapsed and occupied costs of each large image. Test overnight resume, two-source master, proposed drawing correction and priority overtaking the held ridge status. [X1b ledger and data dictionary](../exchanges-x1b/README.md)
