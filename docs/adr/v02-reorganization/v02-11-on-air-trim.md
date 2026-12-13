# 11. On-air trim (ADR amendment for 0.2)

Status: decided by the PM, Dec 13, 2026 (all items as recommended in the on-air trim design review). Amends the 0.2 reorganization ADR. Item 1 is a wire-format change and lands in 0.2 (Slice 5b). Items 2 to 9 are encoder and app rules: they change which bytes a sender writes, not how a receiver reads them.

## Principle
On air carries only what the receiver draws or plays, or needs for reply and log autofill, routing and integrity. Library metadata, gallery authorship and descriptions stay local.

## Decisions

| # | Decision | Kind | Slice |
|---|---|---|---|
| T1 | **Template call slots bind to the message header.** A template slot named `call` takes the header From callsign, and `their_call` takes the first callsign in the header To, when the TPLREF leaves the slot out. A slot that is present always wins (a card without a header, or a call that differs from From, for example a club call). With no header and no slot, the template default applies as before. The binding is a fixed rule of the slot registry: no per-card bytes, no flag. To CQ (or any To entry that is not a callsign) gives `their_call` nothing. The encoder leaves out `call` when it equals From and `their_call` when it equals the first To callsign. Full and Lite receivers that draw templates apply the same rule. | wire | 5b |
| T2 | **META is library metadata.** It moves to a local companion file (`name.sbrd.meta.json`) and is stripped on every send (Send, QR, share, export for air). | app | 6 |
| T3 | **No GRID records.** Card location lives in the header Location (U3). The encoder drops a GRID record that duplicates the header Location, VCARD GRID or a drawn grid. | encoder | 5b/6 |
| T4 | **VCARD only on contact cards**, without NOTE and without fields that repeat the header (callsign, grid). | app | 6 |
| T5 | **Subject is sent only when the user typed one** and it is not already drawn on the card. | app | 6 |
| T6 | **Send only the slots the template draws**, and leave out slots equal to the template default. | encoder | 5b |
| T7 | **By-reference cards leave out the canvas** unless it carries palette ops; the template supplies the canvas. | encoder | 5b |
| T8 | **The encoder drops unused palette entries and no-op state ops** (a state set to the value it already has). | encoder | 5b |
| T9 | **Empty or undecodable input opens as an "empty card"** with Send off, never an error or traceback. Valid blank cards (blank canvas, template with defaults) can still be sent. | app | 6 |
| T10 | **Templates and custom cards are shared as a zip bundle** (`.scribe-bundle`: card.sbrd, meta.json, thumb.png). Bundle author is shown as "shared by", never as the card's From. | app | 6 |

## Consequences
- The three-card exchange (CQ, reply, 73) drops from 122 B to about 86 B with CRC on (110 B to about 74 B NOCRC), measured by `smallest-exchange.py`.
- The 1,281 slot budgets are unchanged: they measure a TPLREF payload without a header, which still carries every slot.
- IDs and signatures of the samples change once, when Slice 6 regenerates them with the trims.

## Alternatives considered
- Sender copies header values into the slots: valid today, saves nothing.
- A per-card binding flag: costs bytes on every card. Rejected.
- A per-template binding list in the pack manifest: same effect as the registry rule, but every template would have to repeat it. Rejected.
