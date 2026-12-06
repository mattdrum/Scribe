# ADR 0051 (draft): versioned form records, layouts, replies and approvals

**Review checkpoint: S3 review pending (S2 decisions ratified). Not allocated or implemented.** This draft is
prepared on main with the [WP1 baseline approved in writing at 057203e](https://github.com/mattdrum/Scribe/tree/057203e3a845bcec56d7618af4830016a59f4d42)
as a dependency for activation, not a dependency for reading or testing
the proposal. Nothing in this PR changes a production encoder, decoder,
dictionary, authority policy, public build, or transmitted format.

## Ratified S2 decisions

1. Add bounded revision 2 inside ext 68. Leave revision 1 and the existing 12 B profile ACK untouched.
2. Matthew amended the binding rule on December 6, 2026. The existing core forms dictionary (4 v1) keeps its immutable, hash-free wire representation. Later core versions and third-party bindings carry a dictionary ID, explicit version and full 32-byte SHA-256.
3. Generate a bound drawing from the record; hide only a verified match on v2 readers. Carry the drill marker in the record header; slot 199 is only for documents without ext 68.
4. Admit at most 64 KiB per logical record and 8 KiB per UTF-8 string. These limits are raise-only; see the admission rules below.
5. Leave REF approve and deliver relations reserved with no emission before a separate authority ADR.
6. Defer figure and quantity selectors. This draft assigns neither, authorizes no emission, and keeps their research layouts non-normative.
7. Preserve sender units using a frozen unit table. Conversion is display-only and never changes the stored value or signature preimage.

Ratification does not allocate IDs, qualify new record emission, or authorize
the WP3 gallery. WP3 may begin only after this revision passes review and
only within the previously approved scope.

## Context and alternatives

Ext 68 record revision 1 in [§32.6](../../spec/scribe-1.0.md#326-forms-dictionary-4-and-form-records-ext-68)
has positional, schema-directed values. Both current form readers decline to interpret a newer
record revision; changing or inserting fields in revision 1 would let an
old decoder misread the form ID, row mask, or subsequent values. Its receiver
also cannot skip unknown fields within the record. Retain revision 1 exactly.
A length-delimited revision inside the existing ancillary ext 68 gives old
readers a detectable, local downgrade without bumping the stream version.
Do not overload old reserved flags or change their existing reject semantics.
Do not add a separate format for each form or clone third-party layouts.

The first scope is the ten currently bundled dictionary-4 forms plus the
ten ratified Tier A forms, not all 70 catalog entries. Keep template 120 and
the five proposed aliases from WP1. Alias binding is a check on the carried
form ID, never a substitute for it. Slot 141 is a length-delimited existing ext 68 record body: first byte
is the record revision, then the revision-specific header, then the carried
form ID. ADR 0013a's “first member u form_id” describes a logical field,
not its wire offset, and would be incorrect if taken as an encoding rule.
This draft records the required clarification without editing #91.
Revision 1 is unchanged. Hold v2 in slot 141 until the existing readers
are shown to preserve the sibling document and the fallback is qualified;
the adjacency flag below applies only to a standalone x/68 chunk.

## Proposed record revision 2

These are proposed values, not registry assignments. `u` is shortest
unsigned LEB128 (u64 max); `s` is SCRIBE signed ZigZag; `str` is
`u bytes, valid UTF-8 bytes`. Retain original bytes of already accepted
revision 1 instances in preserve mode. Within new v2, reject non-minimal
varints for interpretation; a raw preservation copy does not normalize
or claim that a damaged value was interpreted. The existing chunk CRC
and total receive caps still apply before hashing/reporting an ID.

```text
form = b 02, b flags, [u dictionary, u dict_version, 32B dictionary_SHA256],
       u form_id, u edition, [b drill], u nfields,
       nfields × (u field_id, b type, u length, length bytes)
flags: bit 0 = explicit dictionary binding follows (later core or non-core)
       bit 1 = drill follows edition
       bit 2 = exactly one bound fallback D chunk immediately follows
       bits 3–7 sent as zero; ignored and never change revision-2 meaning
without bit 0: dictionary_id=4, dictionary_version=1, immutable existing core edition table
```

Core form IDs are 1–255. IDs 1–10 keep their shipped bytes and the proposed next 10 catalog IDs remain gated. Omit bit 0 for the existing core snapshot. Explicit 4 v1 bindings are invalid in revision 2. The tuple `(4, form_id, edition)` then selects dictionary 4 v1 permanently, including on a receiver with newer dictionaries. Every later core dictionary sets bit 0 and carries its registered dictionary ID, explicit version and SHA-256 over the exact distributed file bytes. For the current forms lineage this means ID 4 and version greater than 1. A newly assigned core forms dictionary would carry the explicit binding from its first version. Non-core dictionaries use a registered dictionary ID ≥256, a positive version, and form IDs ≥256. Both explicit forms select `(dictionary, dict_version, hash, form_id, edition)`. Check the full digest against the trusted catalog and the candidate file before looking up a label. Reject a same-ID/version candidate with a different digest and show the record as unverified. Preserve the original bytes. Substitution of labels from another snapshot is forbidden. An incompatible edit gets a new edition.
Edition is strictly positive, append-only per form; it is
not guessed from the display string (FEMA v3/v3.1) or date.

A receiver missing the requested dictionary snapshot, or any receiver seeing an
unrecognized edition/form ID, displays the header, numeric field IDs and
immediately readable Core values with a missing-edition/dictionary notice.
If a type or label requires an unavailable dictionary, show its raw code
or a bounded byte preview, retain exact received bytes in the document and
mark the view incomplete. Do not install a dictionary just because it
arrived. Optional existing ext 69 discovery cannot be the only read rung.

Authors emit positive, unique field IDs in ascending order. Receiver
admission: reject record on duplicate, zero ID, unsorted fields, inadmissible
header, missing slice boundary, total cap or trailing bytes. Preserve the original input. When field framing cannot resume, display the validated prefix and “damaged card”. An intact bounded unknown field/type is skipped silently. A malformed known value gets a field-position indicator and the card notice “some fields could not be read”. Continue with independently bounded siblings. Malformation leaves a protected record unverified. If a global ledger debit is
refused, stop dispatch, retain committed siblings and show truncation.
Do not use unchecked arithmetic or allocations driven by counts. No new
run-time cap or minimum is qualified by this ADR.

The receiver may optionally offer a separate schema-aware form view.
The record never paints an automatic boxed overlay. When bit 2 is set,
its sole candidate fallback is the immediately next physical chunk in the
same page: one admitted, self-contained pass-0 D using explicit style,
drawing all readable values including the drill banner, and not depending
on earlier drawing state. A page change, intervening/failed chunk or a
different chunk type breaks adjacency; never scan forward or suppress a
later sibling. That D is generated from the record by the selected pinned
edition's canonical fallback builder, not edited independently or used as
the source for typed values. Editing requires rebuilding the pair.

An old reader skips the ext 68 revision and draws the D plus all independent
siblings. The fallback layout must keep the drill banner and values clear
of legacy unsupported-form overlays; do not assume a notice is outside the
canvas. A v2 reader verifies the association by reproducing the expected
logical D payload byte-for-byte from the admitted record and the pinned
fallback builder, after admitting both chunks. Only then may its structured
view hide that one D to prevent double paint. If an adjacent candidate
disagrees, show the record as authoritative for its fields, show a mismatch
notice, and never use the drawing as form data. Keep the received drawing
and record recoverable and show an unverified adjacent D as ordinary content,
not as a verified form: adjacency alone never suppresses content. If the
dictionary or builder is unavailable, present the readable drawing in place,
mark the form incomplete and don't claim it was checked. A missing
candidate gives a local notice. Exact layout, canonical comparison and
old-reader behavior in every viewer are emission gates.

## Values and measured cost boundary

| Type byte | Meaning | Exact value body, before its outer length |
|---:|---|---|
| 1 | text | exact UTF-8, no additional length; no silent transliteration or NFC rewrite |
| 2 | signed scalar | `s integer`; the schema declares scale; this is dimensionless only. Use 13 for integer hertz, or 1 for exact spelling not representable as 13 |
| 3 | date | `s days` since 2025-01-01 UTC; convert a v1 date from its existing 2020 epoch without reinterpreting v1 bytes |
| 4 | wall time | `u minute, b zone`; 0–1439, zones 0 unspecified/1 explicit local/2 UTC, never infer a UTC conversion |
| 5 | absolute time | `s seconds` from 2025-01-01T00:00:00Z per R64-09; separate local draft time remains typed text until operator confirms a zone |
| 6 | enum | `u code, u table_version`; table_version is a positive Gregorian date code YYYYMMDD, validated; unknown codes/version remain numeric, not today's label |
| 7 | position | `s lat_e5, s lon_e5` within ±9,000,000 / ±18,000,000; no fabricated precision; display-only mode switches never rewrite this value |
| 8 | table | `u rows`, then per row `u cells` + cells encoded like fields, IDs are the declared positive column IDs. Nested tables are unavailable in v2. Bounds and skip behavior as below. |
| 9 | checkbox | `b 00` explicitly unchecked or `01` checked; omitted field means unset. Three semantic states cannot fit one bit without presence. |
| 10 | checks | `u n, n×u index` for strictly increasing checked IDs, each positive; explicit none is `00`; absent means unset. Schema caps ≤64 list entries. Unknown positive index has numerical view but is outside the known list and does not count as a valid checked option. |
| 11 | declarant | `str name, str position, s seconds` as type 5; name required, each text operand ≤128 UTF-8 bytes. UI: “sender states” only. Not proof that the named person signed or authorized an action. |
| 12 | figure (held; research only) | `b kind, u ref, str caption`; kind 1 existing internal draw/symbol reference, 2 existing internal map record index, 3 existing internal raster/IMAGE index; no URL. The named parent document and referenced object must be admitted and complete. Selector namespace for each kind is to be pinned by vectors before use. |
| 13 | frequency | `u hertz`; exact integer, no raw tuning command. V1 stores units of 100 Hz for an exact typed frequency; convert by checked multiplication by 100, never copying its numeric operand. Use 1 if exact spelling cannot be retained. |
| 14 | quantity (held; research only) | `u unit, s numerator, u denominator, str original`; positive denominator, minimum terms, unit from the frozen registry. For a frequency use 13 when exactly representable as integer hertz and spelling can be retained; 14 is for fractional/sender-unit quantities. Original optional spelling is an empty string only when the exact intended textual representation is recoverable. Store sender's units; conversion switch 11 is display only. |

The proposed 12 and 14 layouts are cost-study sketches only. No v2
writer may emit them and a v2 receiver skips them as opaque bounded fields.
For future figure work, selector scope must be unambiguous: a
reader must not guess the same numeric ID means the same object across
contexts. Render Core vector figures when supported; Core raster is an
inert placeholder and caption plus the separately qualified bound ALT.
Missing/mismatched references keep the caption and show a local notice.
Never fetch external imagery automatically. All other type bytes unassigned;
old v2 readers can skip by length even when unsupported.

Baseline v2 drops revision 1's lexicon and phrase-book compression: type 1
carries literal UTF-8. Propose a separate, unnumbered lexicon-text type.
Its bounded body would reuse the revision-1 text-segment grammar and pin
the exact segment dependencies by immutable bundled versions or a verified
explicitly pinned later-core or non-core dictionary. No new type is assigned. Require decoded length and work
caps, a strict admitted-body end, and byte-exact Unicode round-trip. Use
it only when smaller than literal text; a receiver missing the pins keeps
raw bytes and marks the field incomplete, and any nearby fallback remains
readable. Measure with the real forms corpus before assigning a type.

Typical field overhead = 1 B ID + 1 B type + 1 B length = 3 B per field for small
values, plus 4 B per typical dated enum version. Relative to v1 there is one additional core header byte for edition,
plus optional 1 B drill. A small checkbox field costs 4 B; absent 0 B.
A two-item checks group with 1-byte indices costs 6 B including field header.
Enum 1-byte code and 20251116 version cost 8 B total (4 B version).
For two six-byte declarant strings and near-epoch 1-byte time, cost is
18 B including field header; use real generated values for actual estimates.
Third-party pin adds at least 36 B for 2-byte dictionary ID + 1-byte version
+ 32 B digest + 1 extra B for form ID ≥256. File magic, CRC, draw fallback
and REF framing are separate. The 9 B reply remains a warm-envelope research
target, not the size of a v2 form record. Do not relax legacy 1,281 budgets.

Independent S2 review measured one ICS 213 at **78 B** (v1), **137 B**
(v2), and approximately **707 B** (v2 with the drawn fallback). Those
figures are example sizes, not a general protocol constant. The committed
[reproducible second sample](../../conformance/wp2-provisional/README.md)
measures **85 B** v1 and **146 B** v2 as record bodies, or **90/152 B**
including the ext chunk framing. Its small framed D adds **265 B**, so v2
plus that fallback is **417 B** including both chunk frames, excluding the
file header and independent sibling. Its message alone is **65 B** literal
UTF-8 versus **30 B** in the existing v1 lexicon segment body. The compact
text type above is a proposal only, not a promise those savings apply to
every field or that these two fallback designs have the same size.

## Layout descriptors, validation and honest preview

Descriptor is immutable JSON in the verified dictionary (0 transmitted
layout bytes). Definition: `layout.pages[]` provides width and height
in 1/100 inch and declared portrait/landscape. `blocks[]` provides page
index (0-based), positive field ID, printable block number, rectangle
`[x,y,w,h]` in the same units. `regions[]` binds one table field to a
page rectangle, bounded row height, `max_rows`, `header_repeat` and the
continuation page template. Page count = base pages + the necessary
continuations in document order, computed from the admitted row count and
descriptor capacities, never from a sender-allocated page array.
No overlaps except explicitly declared nested areas; right/bottom extents
must fit the page with checked addition. Proposed ceilings: 64 pages
total, 64 layout blocks/page, 16 repeating regions, 256 fields, 256 rows and 4,096 cells cumulatively across tables per record,
32 cells/row, with a separate document-global production ledger. The
revision-2 string limit is 8,192 UTF-8 bytes (not code points, excluding
length prefix); the revision-2 record limit is 65,536 bytes of logical
ext 68 body including its revision and header, excluding outer framing.
Validate the logical size after bounded decompression if applicable and
before parsing fields. A body exactly at the limit is admissible; one
byte past rejects the record. A string past the cap in a bounded field
degrades that field or cell. The two ceilings are raise-only: a later
approved and qualified revision or profile may advertise higher capacity;
no sender assumes it and the revision-2 contract is not lowered.
Cumulative input/work/pixel limits still apply independently. Bound descriptor
admission before compilation and ledger debit visits, lookups, row
expansion, text measurement and staging. A cell with a valid boundary
but an unknown/invalid value (including nested table type) stays opaque;
other cells in that table still display. A table whose row or cell framing
cannot be bounded, is out of order, or exceeds a structural table budget
degrades that whole bounded table field; independent fields survive.
Admitted attempted row/cell charges are not refunded. Other numerical ceilings remain provisional and
subject to P3-BOUNDS; one-past cases, sums across successive records,
independent siblings and reset/recovery must be tested. Repeated labels
and rows must never consume unbounded work or silently clip. Layout
overflow preserves next-page content or shows a clear omission notice.
Do not infer paper geometry from web sketches. FEMA AcroForm filling is
an export adapter only, not the screen/print layout authority. WP4 pins
edition, official rectangles, PDF form field names and rights before
bundling; no third-party PDF shipped here.

Field descriptors explicitly contain `required` (never/always/on-reply/
if with typed equality), `min`/`max` inclusive in declared units, a
bounded linear pattern (propose an anchored value alphabet or restricted
regular expression with no recursion/backrefs), `unit`, `computed`,
`pii` and optional stable label binding. Validation dependencies form an
acyclic DAG; 0 is not absent. Do not recompute old records on receipt:
computed values remain authored values. `word_count` uses an explicit
edition-pinned check metric, `sum` exact rational arithmetic over admitted
cells, `row_count` admitted nonempty rows, `now` captures an
operator-confirmed authoring instant before preview. No UI timer changes
the payload after review. Block later send on required misses for the
ratified 20 only; warn for other forms. Unknown requirements or units
disclose incomplete support rather than clearing requirements by default.
Ratings and checks are semantic; picker metadata `category,tier,tags,
issuer,edition_date` is library/local only, free of on-air bytes.

## Drill, privacy and labels

V2 bit 1 carries drill 1 real, 2 exercise, 3 test, whether placed in
a standalone record or eventually in slot 141. Slot 199 is only for
templates with no ext 68 record (including no embedded slot 141 ext 68
body). With an ext 68 record, a supplied slot 199 is invalid even if it
agrees; a discrepancy is unclassified, produces a notice and blocks
send. A v1 record has no drill header and still cannot use slot 199;
a gated form needing a drill header must use a qualified v2 path or
an explicitly labeled standalone drawing instead. Unknown or absent
classification on a gated form also stays unclassified.
On a gated form operator must explicitly choose one, never default real;
keep the choice only in the current draft/session and show text banners
in all styles, export and fallback. Acks for a drill copy marker when
necessary; the 12 B unmarked ordinary ACK form remains unchanged.
No relay may discard drill and still present classified traffic. Old readers
that cannot tell real from practice must get readable independent text
fallback or the authoring action is unavailable.

Exact operator preview and confirmation for **every** outbound field
(including location), no default transmission of personal location.
Forms have no private or local-only fields; local log notes stay outside
form storage and exports under [#102's private-note leak contract](https://github.com/mattdrum/Scribe/pull/102).
`pii` is a schema hint not permission. Disclose amateur transmissions
are public and not a way to send private data. Prevent patient/casualty/
missing-person samples from containing personal data, keep these forms
Tier C and default to no-names; strip names, unneeded contact and precision
before generating the preview. This does not certify anonymity. An enum
code or badge does not authenticate training, authority or credentials.
See official [§97.113](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.113)
and [§97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.309)
for restrictions on obscuring meaning and data codes. No bandwidth,
channel, legal clearance, approval authority, automatic send or TX is
authorized by this proposal.

Freeze each immutable date-coded label table separately (G34). For NTS,
the [ARRL NTS update](https://nts2.arrl.org/2025/11/23/new-handling-instructions-and-arl-numbered-radiogram-texts/)
announces changed HX and ARL lists. Do not reuse IDs or fill in a possible
fifth precedence from memory. The [NTS handling rules](https://nts2.arrl.org/handling-instructions/)
describe check counting for encoded complex forms; the exact algorithms
and authoritative precedence/edition inventories must be pinned and
verified in WP4. The [NWS spotter guide](https://www.weather.gov/spotterguide/reports)
and [Boston NWS](https://www.weather.gov/box/skywarn) document what to
report, including measured versus estimated wind and tornado/funnel/
wall-cloud observations; thresholds vary by office. Carry actual units,
time and basis; do not bake in a universal local threshold. WP4 maps
and verifies all field IDs from sources (includes flood trend, hail,
lightning damage, observer ID and optional tornado path/duration if
confirmed). No real observer location in samples. 64 and 65 mph must
remain distinct as recorded; WP6 covers the independent native template bug.

## REF, consent and delivery

Relations 7 and 8 remain reserved: no emission or effect pending a
separate authority ADR. For review only, reserve the possible purposes
approve and deliver (extended offsets 0 and 1). Proposed selector kind 7
`form-field` body is `u form_id,u edition,u field_id` and targets only
admitted, understood single-valued fields. Typed tables, rows, columns,
multi-selection groups, and opaque held/unknown fields are not addressable.
Such targets are unresolved, not coerced.
Relation 9 remains the current unknown test. Selector applies only if the
exact verified target has one unambiguous matching form record/field.
Ambiguous same-ID repetitions show document-level notice and never apply
a targeted approval. Known target requires a complete object ID; a
short 4–6 B prefix is only for human-scale replies; explicit structured
form references use exactly 8 B. If there is a prefix collision or
edition mismatch, stop binding. Relinking based on a title or origin hash
is forbidden.

Approval is a separate claim containing the REF and an explicit approver/
role/time statement. Only a verified signature **and** a locally trusted
approval role over this exact verified target may show `authorized approval`.
A verified signature without established authority, unknown signer,
replay or malformed target never replaces the original; label as
unverified or separately reported approval, not a correction. This PR
does not define enrollment/revocation, perform signing, or enable
approval; hold emission and effect until a separate authority model is
approved and evaluated on the complete target. This proposal is the draft
addendum to [ADR 0003](0003-ref-chunk-and-message-id.md); no existing REF
relation, selector, ID or ACK layout is changed. Delivery reports are also
separate, timestamped claims; do not infer delivery from ACK, use a typed
value or optional operator-approved call/role for recipient (default
omitted), and never automatic forwarding. NTS HXC/HXD are source mappings,
not transport ACK meanings.

## Acceptance and gates

- [Proposed offline vectors](../../conformance/wp2-provisional/README.md):
  bounded fields and table rows, tri-state, checked set, typed name,
  dated enum, unknown edition/namespace/type (including held figure and quantity),
  malformed value/sibling, and REF layout/unknown relation/ACK.
- Before authoring v2: exact Python/Rust/browser parity; legacy revision 1
  byte goldens; old-reader read of drawn fallback, no duplicate rendering,
  P4 cost/limit paths (at and one-past), identity and pin mismatch guards.
  The proposal checker covers the Python legacy view and reference framing only. It does not claim a production v2 implementation or Rust/WASM parity.
- WP4 source verification: [FEMA publication index](https://training.fema.gov/emiweb/is/icsresource/icsforms/)
  lists official forms including ICS 213RR v3; geometry/AcroForm stability
  and rights still have to be measured per edition. The [California EMSA 2014 appendix](https://emsa.ca.gov/wp-content/uploads/sites/71/2017/07/All-forms_5.pdf#page=28) independently identifies HICS 213; that is not FEMA ICS 213 or permission to redistribute it. Verify ARC/Winlink editions and license export constraints, authoritative
  NTS label tables, measured SKYWARN field list and all catalog “verify”
  claims before adoption. Winlink V1 export is text and PDF only, no XML
  or imports. 20 real encoder and annotated PDF goldens are WP4, not here.
- **S3**: This revision awaits written review. No assignments,
  production code or WP3 gallery are enabled by this draft.

### Hold for a later, separately approved library pass

The standard QSL positions are both known Maidenhead grid locators; if both are
present, the renderer can derive the two endpoints and great-circle line
without carrying route or imagery bytes. Do not guess missing locators or use
a route graphic as proof of an award. This does not change the forms envelope.
Optional versioned park/landmark, incident/SAR and military symbol packs and
editable special-event presets remain proposals only; this draft assigns none.
The [WP2 dark/light sheet](../review/wp2/README.md) uses existing draw ops.
