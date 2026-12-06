# ADR 0013a (draft): style and form registry additions

**Status: Requested for S1 review. All new numbers and bytes below are provisional.**
This addendum proposes changes to [ADR 0013](0013-template-registry-v1.md).
Existing alpha aliases, readers and release registries are not changed by this PR.
The ratification boxes in the [QSL catalog](../research/QSL_STYLE_CATALOG_V1.md)
and [template catalog](../research/TEMPLATE_CATALOG_V1.md) take precedence.
[Coverage and slot accounting](../review/wp1/coverage.md) are part of this proposal.

## Context and decisions

### G23 / G42: make names resolve to the intended layouts

Retain the same alias bytes and template targets. Resolve 11 to LOG 3
`pota-log-L`; 12/13 to PORTABLE 3/4 SOTA landscape/portrait; 21/22 to
QSL 11/12 SWL landscape/portrait; 23/24 to QSL 9/10 FT8 landscape/portrait.
All other aliases retain their targets and spelling. The pre-freeze test must
assert the intended layout name for **each** alias (not merely that a style with
the numeric ID exists). Compare legacy renders before activation. This is a
style lookup fix, not a new encoding, but a stale library can draw the wrong
layout; do not silently reuse a published library version or hash.

Propose STATION 12 station-compact, SAT 9 sat-compact, NET 7 traffic-list-P
for 103, NET 8 schedule-board-L for 104, and NET 1 plus 9 (relay detail) for
106. These are curation labels, not assignments. No changes to the carried
style IDs. Reconcile STATION 12's duplicate catalog claim and SAT's 9/9+
labels before allocating. New QSL styles append at 26 after curation;
all eight ratified Tier C styles stay in the gallery. Use generic template 120
for form payloads carried in slot 141 (ext 68 body, first member `u form_id`);
proposed aliases 150–154 in order are ICS 202, ICS 213RR, HICS 213,
ARC Daily Shelter and Damage Survey. Keep 155–159 spare. An alias narrows
the expected form, not its meaning: on mismatch show the carried fields and
a notice, never render them under the alias's labels. No `120+n` allocation.
Third-party form IDs start at 256 and resolve in the verified dictionary
namespace, not in the core numeric table; unknown dictionaries/IDs display
raw preserved fields with a notice. Exact edition/namespace binding is WP2.

### G1–G5 / G13: contact metadata (ordinary keyed list)

Slots 200 and 201 carry no address/email by default. Prefer a locally cached,
operator-selected, verified sender station card scoped to this sender.
A same-callsign claim alone is not proof of provenance. Do not fetch, send,
or display an unverified cached address as authoritative. If no suitable
reference exists, omit the address and leave the print field blank. Per-card
explicit opt-in with exact preview is required to carry the fields; that
does not imply future consent. Address is bounded literal type-14 text and
email is bounded UTF-8 type-1 string. Display exactly, never dereference a
carried email address automatically.

Notation: `u` = shortest ULEB128 for authored values, `s` = existing signed
encoding, `str` = byte-counted UTF-8. Carry accepted legacy bytes unchanged
in preserve mode. Every proposed field uses the ordinary keyed list, never a
new compact selector or short tag. The key is `u((slot<<2)|wc)`; for **199
and 200–271 it is 2 B**, not 1 B. Omitted field costs 0 B before any list-count
boundary. Known length-delimited fields require exact consumption; a malformed
field degrades locally when its enclosing boundary is verified. A missing
boundary suppresses the bounded card, not independent siblings.

| Type | Shape inside the keyed field | Bounds, failure and cost |
|---|---|---|
| 60 `rsv` | wc0 `u (100R+10S+V)`; R=1–5, S=1–9, V=1–5 | 1–2 B value. Validate all digits, not just the numeric range; label RSV. An invalid code shows a notice, never an RST. Existing RST unchanged. Defer custom RSV type escapes until a use case is evidenced. |
| 61 `calls` | wc2 `u len, u n, n×str` | 1–32 calls; each 1–16 uppercase ASCII letters/digits/slash, checked with the existing call grammar. Omit empty. E.g. 2 five-character calls cost 14 B including length (+2 B key). Any malformed member suppresses this field only. |
| 62 `flags` | wc0 `u mask` | unsigned 64-bit maximum, immutable named bit table per slot. Unknown bits preserved/displayed as unknown, never interpreted as certified capabilities; 1–10 B value. |
| 63 `states` | wc2 `u len, u n, n×(u item,u state)` | 1–64 strictly increasing item IDs, proposed 1–255; 0 unknown, 1 OK, 2 impaired, 3 out. Unknown codes stay raw with notice. Duplicate or descending items reject the field, not good siblings. Two small items cost 6 B including length (+2 B key). No binding for this type is activated here. |

Use existing UTF-8 literal form for `ref_name` (max 96 bytes); only use a
verified, pinned local name table as an optional fallback. For a lighthouse
the operator should see the exact name/reference before exporting; see
[ARLHS rules](https://arlhs.com/awards/general-rules/). No award acceptance
promise. Propose SSTV mode codes 1 onward in catalog G3 order: Robot 8, 12,
24, 36, 72; Martin M1–M4; Scottie S1, S2, DX; PD50/90/120/160/180/240/290;
Wraase SC2-180; AVT 90. Zero means not supplied; unknown values remain raw.
Only modes corroborated against original mode documentation/source can be
named in the final table; unverified names remain provisional, not an
interop claim. This is metadata for a still picture, not SSTV audio support.

Append without renumbering: QSL route OQRS, bureau-only, direct-only,
LoTW uploaded, QRZ.com and Club Log OQRS only; QSL request PSE via OQRS and
bureau-only. Leave existing manager label/index intact. Do not claim upload,
delivery or award credit based on an enum. Keep genref ARLHS distinct from
ILLW; reserve proposed ARLHS, DOK, WAB, RDA, JCC/JCG and USA-CA appends
behind G14 until the shipped styles need them. The allocation reconciliation
must pin the exact last occupied indices of all three actual tables before
activation; the labels here are ordered append proposals, not existing codes.

### G16/G17/G18/G19/G49: art regions and display switches

Library style descriptor (not transmitted with every card): a unique name
and bounded instance index, kind `hero|corner|sidebar|background|sticker|strip`,
signed z-order plus stable declaration-order tiebreak, position/size in
frame grid, integer aspect numerator/denominator, clip
`rect|rounded|circle|roundel`, one binding to logo/photo or art1–art8, and
empty behaviour `collapse|orn|editor-only`. Propose ≤16 regions per style,
positive size/aspect, checked bounds, clip to own rectangle and canvas.
Reject invalid style descriptors and fall back to the pinned default style,
never allocate based on unvalidated dimensions. No descriptor bytes in a
by-reference card. Do not show an editor-only placeholder on receive:
it paints nothing there. Collapse uses a bounded predeclared alternate
layout; ornament selects an existing theme role. Receivers do not fetch
remote art implicitly.

The slot uses ADR 0013 type 54 `image` (verify the implementation
at integration; no new art body in WP1). Symbol and index references in these regions are capped at 65,535; hash references remain eight bytes. Core can draw a verified library
symbol or bounded local vector definition; handle absent/mismatched pins
locally. Standard can draw admitted raster; Core uses the inert placeholder
and bound ALT when the separate raster ALT ADR is qualified (#69).
No invented ALT association and no claiming full support until then.
Dynamic kinds chart, map, badge are renderer-only: respectively bounded
ordered series and units; validated positions/extent plus local basemap
availability; and verified reference label/status. Absent inputs use the
empty rule, not invented values. No extra wire bytes.

Propose switch 15 `frame` (13 `face`, 14 `coords`): values 1 = 320×240,
2 = 320×256, 3 = 640×496, 4 = 640×160 label strip. Only declared frames
apply. Missing/unknown/unsupported values give the ordinary style frame;
report a fallback if the author requested a known but unsupported frame.
Picture layouts only; dimensions are SCRIBE frame choices, not a claim
about every source SSTV image crop. Face 1 front / 2 data / 3 both;
coordinates 1 decimal / 2 DM / 3 DMS / 4 MGRS / 5 grid. Missing or
unknown values use the style default; preserve underlying coordinates.
Never fabricate a grid/coordinate when source precision is insufficient.
Switch 12 value 4 shows `DD Mon YYYY` for QSL-set styles by default;
canonical English three-letter months; UTC date is unchanged, days since
2020-01-01. Explicit override uses the existing switch map encoding (1 B
key + 1 B value for these choices, plus first-map/count overhead if needed).
Omission does not change a stored date; verify existing defaults/previews
before enabling. Style and art hashes wait for ADR 0047 render comparison.

### G29/G33/G35/G38/G39/G47: operations and forms

`drill` proposes IDs 1 real, 2 exercise, 3 test, wc0. Missing/unknown is
unclassified, **never real by default**. All EmComm, FORM, WX and STATUS
styles (compact/thread included) visibly show EXERCISE - NOT REAL or
TEST - NOT REAL when appropriate and a warning for an unknown value.
Ack copies the marker; relay preserves it. Refuse an incompatible downgrade
rather than allowing a drill to pass as real. Explicit choice before send for
the 20 v1 forms is a WP2/WP5 requirement. Confirm whether a dedicated
mandatory Core rule is necessary for old readers that skip the key
before activating any drill-marked workflow. Cost is **3 B** (2 B key,
1 B value), plus any field-count growth. A 1 B key at ID 199 is impossible
with the current ULEB encoding; do not invent a short tag.

Damage/structure use 1-based enum indices in the ratified table order
(affected/minor/major/destroyed; residential/business/government/
infrastructure); missing/unknown not assessed, never default to unaffected.
SKYWARN slots are not form field IDs. Exact NWS fields/thresholds and
dictionary edits require primary-source checks in WP2/WP4. WP6 measures
wind/precip quantization without changing existing units on the wire.

`netci`: avoid inserting fields into an old undecorated positional body.
Propose wc3 type 37 semantic version 1 for an extended row; leave version
0 byte-for-byte unchanged. Body = `u sem_ver=1, u base_len, base[base_len],
b x, [str loc], [str tactical]`. Base is the exact existing netci value
body (without outer length), with bit 7 set only in this version; version-1
decoder clears that bit for legacy base parsing. Extension bits 0 dropped,
1 returning, 2 QRU, 3 loc present, 4 tactical present; 5–7 must be zero
on emit, ignored on read; loc ≤48 B, tactical ≤16 B, no defaults or
implicit location disclosure. Missing/overlength/trailing data invalidate
that field; old receivers skip the typed value by length, preserving
siblings. Cost over the legacy body is `1 + U(base_len) + 1` plus each
present string's prefix and bytes, plus typed-escape type byte and any
changed outer length. It is not universally 2 B. Confirm replacement
vs a separate optional extension field if old receivers must retain the
basic check-in even when optional detail exists.

`gen_exch`: a society abbreviation is not a numeric zone. ARRL's
[IARU rules](https://www.arrl.org/iaru-hf-world-championship) distinguish
HQ abbreviations from ITU zones. Propose wc3 type 30 semantic version 1
(`u 1, u old_len, old_body, str society_or_DOK`), using the next mask bit
only **after** old-body definition reconciliation. Prefer an independent
optional slot if preserving the legacy exchange view is critical; no bit
assigned here. Max 12 ASCII alphanumeric characters; no automatic score
or membership claim. Omit at 0 B; present cost = 1 B version +
`U(old_len)+U(text_len)+text_len` plus typed-escape type byte/length delta.
Do not label any DOK as an IARU society without its contest registry context.

## Admission, variants and alternatives

No release reader or author emits this proposal. Per-field bounds above
are ceilings, not allocations: length and count admission before copying;
debit each byte, enum lookup, element, path construction and expansion to
the existing cumulative receive ledger, including failed attempts.
On refusal stop dispatch and keep already committed siblings. On local
failure roll back the style/object, preserve data and disclose incomplete
display. No new decompressor, raster path, cache, or decoder here. WP2+
must enforce these in Python, Rust and WASM. Reject unbounded descriptor
programs, painted substitute ALT, automatic address transmission, reusing
RST, inserting new positional fields into old records, and preassigning
style IDs: each loses semantics, locality, interoperability or review.

[Provisional test vectors and command](../../conformance/wp1-provisional/README.md)
cover positive and negative encodings offline. Runtime integration must add
old-reader skip + healthy sibling, preserve-mode round trip, Core/Standard
ALT, alias names across both renderers, imported manifests, wrong hash,
hostile view layout, and rendered drill/fallback goldens before approval
to ship. No case or limit is removed from the alpha budget gate.

**S1 questions:** approve the two-byte key reality and genuinely required
P1 slots; select old-reader policy for drill and extended net/exchange
fields; confirm artwork bounds, switch 15 and proposed style conflicts;
approve no emission pending actual table reconciliation and bound ALT.

## Matthew's Dec 5 addition: palette policy (provisional)

A **style** chooses geometry, layout, artwork, symbol treatment and
typography. A **theme** supplies palette role colors only; it does not
reflow fields, swap art, change a font, or reinterpret data. Printed marks
and color-coded items must also have text, shape or another non-color cue.
Keep the existing style/theme selects and pin keys; no extra on-air key,
opcode, header, charge or default byte. The change is to hash-pinned
library definitions. An older reader may still display an allowed theme
normally; it is not entitled to claim the appearance is exact for an
invalid combination. Preserve the authored request and show a notice
when presentation falls back.

Proposed canonical, sorted-key JSON inside the style definition:
`"palette_policy":{"kind":"any"}`,
`{"kind":"curated","ids":[...]}`, or
`{"kind":"fixed","ids":[...]}`. `ids` is absent for any, 2–8 unique
ascending global theme IDs for curated, and exactly one for fixed. The
existing `default_theme` is mandatory for new styles and must be in the
allowed set; absence of the policy on an old style means any. A color
theme's role mapping includes both dark and light appearances with
identical role names; a legacy single palette remains usable only as
its declared appearance. A single fixed palette identity can carry
both appearances without turning into two theme IDs. Resolve explicit
appearance for previews and export; record which appearance produced
a golden. Never resolve a bad pin by changing the pinned object.

| Policy | Writer and picker | Receiver |
|---|---|---|
| any | Offer every qualified palette; omit explicit default | Apply verified request or verified default, with notice on bad/unavailable explicit request |
| curated | Offer only listed palettes; omit first-choice default | Disallowed request renders with verified default and notice; preserve the request |
| fixed | Do not expose a palette override; omit the field | Same, but use the single verified palette; equivalent legacy explicit selection is valid and preserved |

Order: validate style hash/version → admit its policy → check availability
and pin of requested theme → allowed/default resolution → select appearance.
A malformed or unknown policy invalidates the style descriptor and uses the
existing fallback style, with notice. A missing or invalid allowed default
uses the existing safe independent style/theme fallback with notice, not a
different palette silently advertised as the chosen theme. If the chosen
palette lacks requested dark/light appearance, use its available qualified
variant with an appearance notice; never recolor on the fly. Handmade
overrides remain subject to the same contrast/role gate; WP3 must define
how unqualified overrides are identified without claiming readable output.
Any/curated/fixed, ordered list, and both appearances are hash inputs;
changing these creates a version, retaining the old object. Reject
unbounded list sizes, unrecognized role sets and unvalidated RGB before
hashing/rendering remote definitions; use pre-debit and existing ledger.
Signature/authorization behavior is unchanged.

**Contrast gate.** Convert sRGB channels (c\in[0,1]) to linear using
(c/12.92) when (c\le0.04045), otherwise
(((c+0.055)/1.055)^{2.4}). Relative luminance is
(0.2126R+0.7152G+0.0722B); contrast is
((L_\mathrm{lighter}+0.05)/(L_\mathrm{darker}+0.05)).
Every actual text/accent/secondary text pair must reach 4.5:1 in **both**
appearances; essential graphics and boundaries require at least 3:1
against adjacent colors. If foreground is over art, test the composited
worst-case background or require a qualified opaque text backing surface.
Do not test only the best-looking or default theme. See [WCAG
contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
and [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html).
A failure disqualifies the palette/appearance or the style that misuses
the roles; never silently remove a palette from an any-policy picker.
The [review palette vectors](../../conformance/wp1-provisional/palette-vectors.json)
exercise policy, default, unknown/disallowed request and contrast logic
offline; no production behavior is implemented.

**Reserved family ranges.** See the [catalog](../research/QSL_STYLE_CATALOG_V1.md)
for proposed two-byte ranges. Reserve ranges in the style set, not a global
registry; no assignments now, keep the entire reserved block outside
ordinary append allocation. First curated styles still append from each
set's next ID (e.g. QSL 26), prioritizing 1–127. Future family variants can
consume a reserved range only by append in that block plus registry
versioning, conformance and approval. Do not backfill, shift existing IDs
or change the 26 legacy aliases. Verify actual occupied ranges across
drafts before reservation is ratified.
