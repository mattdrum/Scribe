# 10. Custom form data alongside the picture (proposed ADR for 0.2)

Status: proposed, docs only. Ships in the 0.2 breaking release; the implementation goes in the apps slice. No encoder, decoder or app change is made here.

## Decision wanted
A custom form sends its filled-in data along with the picture: a tagged copy the receiver can read as data (for example Power = 100), so it can be reopened, replied to or exported, the way library forms already do. This is on by default (Matthew, Dec 13, 2026).

## Context: how library forms carry their data today
- Library forms (ICS 213, Radiogram, SKYWARN, ...) send one ancillary `x` chunk, extension id 68, capability bit 262144 (SPEC 32.6). Revision 1 payload: version, flags, optional box, `form_id`, field count, then (field_id, value) pairs. Revision 2 (SPEC 32.6.1) adds edition, binding and typed values.
- Only ids and values travel. Labels, types and order come from the forms dictionary (dictionary 4), which every receiver already has. Field ids are per form and append-only.
- A form, field or code the receiver's dictionary does not know is skipped with a notice. A v1-only reader skips a revision-2 record and shows the drawing.

## Why custom forms cannot use it unchanged
- A custom form is defined by the user on their PC (`app/web/custom-form-model.mjs`: title, up to 24 fields with a string id, label, type, required, options). It is not in dictionary 4 and never will be, because each user makes their own.
- Extension 68 has no place for a schema: no form title, field labels or option labels. Its field ids only mean something against a dictionary the receiver has.
- A custom form sent under a new or unknown `form_id` would give the receiver bare ids and values with no labels, and today's readers skip unknown forms.
- Other existing records do not fit. META keys are a fixed list. Private record kv keys are numbers with no labels, and a private convention is not interoperable. Text in the picture is not data.
- So a format addition is needed. Until 0.2, the app sends the drawing only (#248).

## Proposal
A new revision of the extension 68 record, **revision 3, "custom form"**, carrying the schema and the answers together so any receiver can show labels without a dictionary. No new registry id.

```
b 03, b flags, str title, [schema_hash optional],
u field_count,
field_count x (str field_id, str label, b role, b type, value)
role: 0 none, then the standard role list: 1 To, 2 From, 3 Date/time, 4 Subject, 5 Message, 6 Location, 7 Callsign, 8 Priority
type: 1 text, 2 long text, 3 boolean, 4 one choice, 5 many choices, 6 combo
value: text -> str; boolean -> b 0/1; one/combo -> str shown label; many -> u n, n x str labels
```

Decisions (PM, Dec 13, 2026):
1. Revision 3 of extension 68, not a new extension id.
2. Choice answers travel as the shown label text, not option ids, so the receiver needs nothing else.
3. An optional role per field, from the standard role list (To, From, Date/time, Subject, Message, Location, Callsign, Priority), so replies can map To and From. Role 0 means no role. The role byte is always present; a reader ignores a role it does not know.

Rules:
- Readers that do not know revision 3 skip the record and show the drawing, as for revision 2. Old receivers still see the picture.
- Bound it like revision 2: record at most 65,536 bytes, at most 256 fields, a string at most 8,192 bytes.
- Integers use the shortest encodings of the 0.2 grammar.
- Cost is roughly the labels plus the answers in UTF-8 plus a few bytes of framing per field. Labels repeat what the drawing shows; that is the price of being self-describing.

## App work (apps slice of 0.2)
- Send: when a custom form response is handed to the editor ("Review & send"), add the revision-3 record next to the drawing. On by default.
- Receive: when the record is present, offer the filled-form view (labels and answers), reopen it in Custom forms, reply (using the To and From roles), and export (CSV/JSON).
- Keep the picture and the record in step (see issue #245 for library forms).
- Custom forms editor: let the author pick a role for a field. Optional UI; a field without a role sends role 0.

## Test vectors
Add vectors for a revision-3 record with and without roles, an unknown role, and a reader that skips revision 3 and shows the drawing.
