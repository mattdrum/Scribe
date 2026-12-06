# X2-03 · Two threads at the relief desk

KA0XTT and WA4XAB handle a five-step exercise ICS-213 at the west desk. Later they exchange ten short chat messages about a print in the hall album. KC2XDE copies both exchanges directly and keeps the admitted originals. The relief operator, KE3XKL, has copied only the two tips when opening history. The two panes below distinguish the original exchanges from the relief operator’s later requests.

| Authored step | Sender | Text carried in the form or chat | REF to prior object | Original B |
|---|---|---|---|---:|
| form-1 | KA0XTT | Please deliver six exercise log pads. | None | 134 |
| form-2 | WA4XAB | Six exercise pads available. | reply form-1 | 205 |
| form-3 | KA0XTT | Use the west exercise desk. | annotate form-2 | 205 |
| form-4 | WA4XAB | Correction to the desk label: West Two. | supersede form-3 | 210 |
| form-5 | KA0XTT | Copied West Two; this completes the desk exchange. | reply form-4 | 213 |
| chat-1 | KA0XTT | Is the album at the hall? | None | 46 |
| chat-2 | WA4XAB | Yes, on the west table. | reply chat-1 | 57 |
| chat-3 | KA0XTT | Does it have the bridge print? | reply chat-2 | 60 |
| chat-4 | WA4XAB | The east view is on page four. | reply chat-3 | 61 |
| chat-5 | KA0XTT | Which edge shows the notch? | reply chat-4 | 60 |
| chat-6 | WA4XAB | Look at the left post. | reply chat-5 | 57 |
| chat-7 | KA0XTT | I see the pencil tick there. | reply chat-6 | 60 |
| chat-8 | WA4XAB | That marks the first evening. | reply chat-7 | 59 |
| chat-9 | KA0XTT | Shall we keep both captions? | reply chat-8 | 62 |
| chat-10 | WA4XAB | Yes, keep the dates with both. | reply chat-9 | 61 |

The first pane shows form-5 above a placeholder for form-4. The second shows chat-10 above a placeholder for chat-9. Both tips can be read immediately. Opening either pane alone submits zero requests. KE3XKL authorizes a bounded walk on each branch. KC2XDE supplies the immediate missing object on its next available turn. The form-4 correction remains a proposal throughout.

| Branch | Child revealing the gap | FETCH target | Request B | Returned original + wrapper B | Next gap visible in this branch |
|---|---|---|---:|---:|---|
| form | form-5 | form-4 | 11 | 210 + 16 | form-3 |
| form | form-4 | form-3 | 11 | 205 + 16 | form-2 |
| form | form-3 | form-2 | 11 | 205 + 16 | form-1 |
| form | form-2 | form-1 | 11 | 134 + 16 | Root reached |
| chat | chat-10 | chat-9 | 11 | 62 + 16 | chat-8 |
| chat | chat-9 | chat-8 | 11 | 59 + 16 | chat-7 |
| chat | chat-8 | chat-7 | 11 | 60 + 16 | chat-6 |
| chat | chat-7 | chat-6 | 11 | 57 + 16 | chat-5 |
| chat | chat-6 | chat-5 | 11 | 60 + 16 | chat-4 |
| chat | chat-5 | chat-4 | 11 | 61 + 16 | chat-3 |
| chat | chat-4 | chat-3 | 11 | 60 + 16 | chat-2 |
| chat | chat-3 | chat-2 | 11 | 57 + 16 | chat-1 |
| chat | chat-2 | chat-1 | 11 | 46 + 16 | Root reached |

The relief operator can stop after any row. The other branch keeps its selection and pending state. If the parent arrives from another station while its request waits, cancel the request and record the newly observed path. When the roots are present, render five linked form versions and ten linked chat messages. Viewing either chain again costs zero service bytes.

The direct examples cost 1,012 B and 673 B respectively. On the same receiver after three relays the last-leg costs become 1,117 B and 883 B. Repairing only the missing parents in this late-join replay costs 862 B and 765 B, including the FETCH controls and the archive’s one-relay wrappers. Each answer contains just the selected original.

[Exact form and chat streams, request hex and byte accounting](x2-03-history.json) · [History pricing and limits](../../adr/proposed-forwarding-history.md#local-history-and-priced-repair)

| Directed-net walk | FETCH rows | Answer rows (112 B fragments) | Elapsed through last row |
|---|---:|---:|---:|
| Form | 4 | 9 | 13 × 90 s = 1,170 s |
| Chat | 9 sequential | 9 | 18 × 90 s = 1,620 s |

One granted DATA row carries each tagged PARTS FETCH. These elapsed estimates start at the first grant and exclude waiting on other traffic. A missing archive item produces no answer, leaves the placeholder and runs the bounded retry schedule in [X2-04](x2-04-late-desk-storm.md).
