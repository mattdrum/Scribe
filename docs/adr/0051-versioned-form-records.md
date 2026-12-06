# ADR 0051 (draft): versioned form records, layouts, replies and approvals

**Review checkpoint: S2. Not allocated or implemented.** This draft is
prepared on main with the [S1-approved WP1 baseline](https://github.com/mattdrum/Scribe/tree/057203e3a845bcec56d7618af4830016a59f4d42)
as a dependency for activation, not a dependency for reading or testing
the proposal. Nothing in this PR changes a production encoder, decoder,
dictionary, authority policy, public build, or transmitted format.

## Context and alternatives

Ext 68 record revision 1 in [§32.6](../../spec/scribe-1.0.md#326-forms-dictionary-4-and-form-records-ext-68)
has positional, schema-directed values. Both current decoders reject a newer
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
form ID, never a substitute for it. An ext 68 body in slot 141 uses the same
internal revision byte, but no revised body may be authored by reference
until legacy handling and available fallbacks are proven. This includes
legacy §32.6 readers that skip the whole record rather than retain raw fields.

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
flags: bit 0 = non-core dictionary binding follows
       bit 1 = drill follows edition
       bits 2–7 sent as zero; ignored and never change revision-2 meaning
without bit 0: dictionary_id=4, use the immutable bundled core edition table
```

Core form IDs are 1–255, with 1–10 unchanged; the proposed next 10 catalog
IDs remain gated. For non-core require a registered dictionary namespace
(`dictionary >= 256`), `form_id >= 256`, positive dictionary version and
exact SHA-256 of the installed manifest entry. Identity is
`(dictionary, dict_version, hash, form_id, edition)` for non-core. For core
it is `(4, form_id, edition)`; the shipped immutable manifest maps that
tuple to exactly one schema/label snapshot. An incompatible edit gets a new
edition and does not mutate that tuple. S2 must confirm whether binding all
core editions in that table is adequate or whether core also needs an
explicit hash. Edition is strictly positive, append-only per form; it is
not guessed from the display string (FEMA v3/v3.1) or date.

A non-core receiver without the exact binding, or any receiver seeing an
unrecognized edition/form ID, displays the header, numeric field IDs and
immediately readable Core values with a missing-edition/dictionary notice.
If a type or label requires an unavailable dictionary, show its raw code
or a bounded byte preview, retain exact received bytes in the document and
mark the view incomplete. Do not install a dictionary just because it
arrived. Optional existing ext 69 discovery cannot be the only read rung.

Authors emit positive, unique field IDs in ascending order. Receiver
admission: reject record on duplicate, zero ID, unsorted fields, inadmissible
header, missing slice boundary, total cap or trailing bytes. An unknown
field/type or a bad bounded known value preserves that bounded entry and
shows a notice; independent siblings continue. If a global ledger debit is
refused, stop dispatch, retain committed siblings and show truncation.
Do not use unchecked arithmetic or allocations driven by counts. No new
run-time cap or minimum is qualified by this ADR.

The receiver may optionally offer a separate schema-aware form view. The v2
record does not paint an automatic boxed overlay. When an older/subset reader
is possible, package a plain readable SCRIBE draw fallback in the same
document or use revision 1 if it conveys all values without loss. The
fall-back always includes drill state when applicable. Never flatten away
the typed record silently. On legacy readers, only the draw fallback is
readable; on a v2 reader, do not double-paint it and the interactive preview
in the document view. Do not transmit any v2-only value until this path
passes old-reader and capability tests.

## Values and measured cost boundary

| Type byte | Meaning | Exact value body, before its outer length |
|---:|---|---|
| 1 | text | exact UTF-8, no additional length; no silent transliteration or NFC rewrite |
| 2 | signed scalar | `s integer`; the schema declares scale and a frozen unit ID; author must preserve exact entered value with type 1 or 14 when not representable |
| 3 | date | `s days` since 2020-01-01 UTC, retaining existing calendar semantics |
| 4 | wall time | `u minute, b zone`; 0–1439, zones 0 unspecified/1 explicit local/2 UTC, never infer a UTC conversion |
| 5 | absolute time | `s seconds` from 2025-01-01T00:00:00Z per R64-09; separate local draft time remains typed text until operator confirms a zone |
| 6 | enum | `u code, u table_version`; table_version is a positive Gregorian date code YYYYMMDD, validated; unknown codes/version remain numeric, not today's label |
| 7 | position | `s lat_e5, s lon_e5` within ±9,000,000 / ±18,000,000; no fabricated precision; display-only mode switches never rewrite this value |
| 8 | table | `u rows`, then per row `u cells` + cells encoded like fields, IDs are the declared positive column IDs. Nested tables are unavailable in v2. Bounds and skip behavior as below. |
| 9 | checkbox | `b 00` explicitly unchecked or `01` checked; omitted field means unset. Three semantic states cannot fit one bit without presence. |
| 10 | checks | `u n, n×u index` for strictly increasing checked IDs, each positive; explicit none is `00`; absent means unset. Schema caps ≤64 list entries. Unknown positive index has numerical view but is outside the known list and does not count as a valid checked option. |
| 11 | declarant | `str name, str position, s seconds` as type 5; name required, each text operand ≤128 UTF-8 bytes. UI: “sender states” only. Not proof that the named person signed or authorized an action. |
| 12 | figure | `b kind, u ref, str caption`; kind 1 existing internal draw/symbol reference, 2 existing internal map record index, 3 existing internal raster/IMAGE index; no URL. The named parent document and referenced object must be admitted and complete. Selector namespace for each kind is to be pinned by vectors before use. |
| 13 | frequency | `u hertz`; exact integer, no raw tuning command. Type 1 for exact display spelling that numeric encoding cannot restore. |
| 14 | quantity | `u unit, s numerator, u denominator, str original`; positive denominator, minimum terms, scale and unit from the frozen registry. Original optional spelling is an empty string only when the exact intended textual representation is recoverable. Store sender's units; conversion switch 11 is display only. |

Type 12 is held if any drawing/map reference kind is ambiguous: a
reader must not guess the same numeric ID means the same object across
contexts. Render Core vector figures when supported; Core raster is an
inert placeholder and caption plus the separately qualified bound ALT.
Missing/mismatched references keep the caption and show a local notice.
Never fetch external imagery automatically. All other type bytes unassigned;
old v2 readers can skip by length even when unsupported.

Typical field overhead = 1 B ID + 1 B type + 1 B length = 3 B for small
values. Relative to v1 there is one additional core header byte for edition,
plus optional 1 B drill. A small checkbox field costs 4 B; absent 0 B.
A two-item checks group with 1-byte indices costs 6 B including field header.
Enum 1-byte code and 20251116 version cost 8 B total (4 B version).
For two six-byte declarant strings and near-epoch 1-byte time, cost is
18 B including field header; use real generated values for actual estimates.
Third-party pin adds at least 36 B for 2-byte dictionary ID + 1-byte version
+ 32 B digest + 1 extra B for form ID ≥256. File magic, CRC, draw fallback
and REF framing are separate. The 9 B reply remains a warm-envelope research
target, not the size of a v2 form record. Do not relax legacy 1,281 budgets.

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
total, 64 layout blocks/page, 16 repeating regions, 256 fields, 256 rows
total, 32 cells/row, 4,096 cells per document, 16 KiB per string, 128 KiB
per record plus cumulative input/work/pixel limits. Bound descriptor
admission before compilation and ledger debit visits, lookups, row
expansion, text measurement and staging. Values are provisional and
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

Standalone v2 bit 1 carries drill 1 real, 2 exercise, 3 test; in a TPLREF
the WP1 slot 199 is the binding instead (no extra bytes if not duplicated).
If both are present they must agree; if mismatch, unknown or absent on a
gated form then flag unclassified, show notice and do not queue for send.
On a gated form operator must explicitly choose one, never default real;
keep the choice only in the current draft/session and show text banners
in all styles, export and fallback. Acks for a drill copy marker when
necessary; the 12 B unmarked ordinary ACK form remains unchanged.
No relay may discard drill and still present classified traffic. Old readers
that cannot tell real from practice must get readable independent text
fallback or the authoring action is unavailable.

Exact operator preview and confirmation for **every** outbound field
(including location), no default transmission of personal location.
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

Propose REF relation 7 `approve` (extended relation offset 0), 8 `deliver`
(offset 1), selector kind 7 `form-field` body `u form_id,u field_id`.
Relation 9 remains the current unknown test. Selector applies only if the
exact verified target has one unambiguous matching form record/field.
Ambiguous same-ID repetitions show document-level notice and never apply
a targeted approval. Known target requires a complete object ID; a
short 4–7 B prefix is only for human-scale replies; explicit structured
form references use at least 8 B. If there is a prefix collision or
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
  bounded fields and table rows, tri-state, checked set, typed name, figure,
  dated enum, distinct numeric units, unknown edition/namespace/type,
  malformed value/sibling, and REF layout/unknown relation/ACK.
- Before authoring v2: exact Python/Rust/browser parity; legacy revision 1
  byte goldens; old-reader read of drawn fallback, no duplicate rendering,
  P4 cost/limit paths (at and one-past), identity and pin mismatch guards.
  None of those are claimed by the proposal checker.
- WP4 source verification: [FEMA publication index](https://training.fema.gov/emiweb/is/icsresource/icsforms/)
  lists official forms including ICS 213RR v3; geometry/AcroForm stability
  and rights still have to be measured per edition. The [California EMSA 2014 appendix](https://emsa.ca.gov/wp-content/uploads/sites/71/2017/07/All-forms_5.pdf#page=28) independently identifies HICS 213; that is not FEMA ICS 213 or permission to redistribute it. Verify ARC/Winlink editions and license export constraints, authoritative
  NTS label tables, measured SKYWARN field list and all catalog “verify”
  claims before adoption. Winlink V1 export is text and PDF only, no XML
  or imports. 20 real encoder and annotated PDF goldens are WP4, not here.
- **S2 decisions**: accept or revise ext 68 record revision vs new ext ID;
  core dictionary implicit binding, local numeric ceilings, on-air fallback
  and marker placement, REF relation/selector numbers and authority
  hold, figure selectors, and G44 sender-unit encoding. No assignments,
  production code, or WP3 gallery enabled by this draft.

### Hold for a later, separately approved library pass

The standard QSL positions are both known Maidenhead grid locators; if both are
present, the renderer can derive the two endpoints and great-circle line
without carrying route or imagery bytes. Do not guess missing locators or use
a route graphic as proof of an award. This does not change the forms envelope.
Optional versioned park/landmark, incident/SAR and military symbol packs and
editable special-event presets remain proposals only; this draft assigns none.
The [WP2 dark/light sheet](../review/wp2/README.md) uses existing draw ops.
