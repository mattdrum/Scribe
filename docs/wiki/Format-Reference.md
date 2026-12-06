# Format reference

The wiki is a guide, not a wire specification. Use the source documents below rather than copying opcodes or layouts into wiki pages.

| If you need… | Go here |
|---|---|
| Implemented SCRIBE baseline | [Draft format specification](https://github.com/mattdrum/Scribe/blob/main/spec/scribe-1.0.md) and [allocation registry](https://github.com/mattdrum/Scribe/blob/main/spec/registry.md) |
| Design decisions and why they were made | [ADR index](https://github.com/mattdrum/Scribe/blob/main/docs/adr/README.md) |
| Proposed permanent V1 definitions and open review items | [SCRIBE and QUILL spec draft, PR #64](https://github.com/mattdrum/Scribe/pull/64) |
| Known-answer and compatibility evidence | [Conformance corpus](https://github.com/mattdrum/Scribe/blob/main/conformance/README.md), [spec vectors](https://github.com/mattdrum/Scribe/tree/main/spec/vectors), and [Phase 3 measurements](https://github.com/mattdrum/Scribe/tree/main/research/phase3) |
| Opaque payload framing for QUILL | [QUILL payload framing](https://github.com/mattdrum/Scribe/blob/main/quill/PAYLOAD.md) and [receiver contract](https://github.com/mattdrum/Scribe/blob/main/quill/RECEIVER.md) |
| Separate PARTS adapter | [PARTS transport draft](https://github.com/mattdrum/Scribe/blob/main/spec/transport.md) |

## Wire structure and drawing operations

<!-- wiki-legacy-generated:start -->
<a name="10-audio-u-chunk-ancillary"></a>
<a name="101-opcodes"></a>
<a name="102-timing-normative"></a>
<a name="12-typed-data-records-r-chunk-ancillary"></a>
<a name="13-simple-3d-for-animation"></a>
<a name="161-payload"></a>
<a name="162-connectivity-normative"></a>
<a name="163-autorouting-informative"></a>
<a name="164-extensibility"></a>
<a name="17-scribe-in-qr-codes-nfc-tags-and-on-paper"></a>
<a name="2-primitive-encodings"></a>
<a name="25-media-type"></a>
<a name="283-ref-chunk-p"></a>
<a name="3-stream-and-chunks"></a>
<a name="315-template-reference-payload"></a>
<a name="33-compression-per-chunk-and-whole-stream"></a>
<a name="34-short-text-stx1"></a>
<a name="35-opcode-space-and-registry"></a>
<a name="4-default-state-and-coordinate-model"></a>
<a name="5-opcodes"></a>
<a name="7-curve-definitions-normative"></a>
<a name="8-choosing-a-curve-form-encoder-guidance-from-measurements"></a>
<a name="animation-a-chunk-ancillary"></a>
<!-- wiki-legacy-generated:end -->

Use the [format specification](https://github.com/mattdrum/Scribe/blob/main/spec/scribe-1.0.md) for chunk framing, field encodings, drawing commands, coordinates, and ancillary records. The [registry](https://github.com/mattdrum/Scribe/blob/main/spec/registry.md) lists allocated wire values.

## Shared resources and registries

<!-- wiki-legacy-generated:start -->
<a name="154-symbol-library-10-map-symbols-v1"></a>
<a name="165-library-9-symbols-schematic-std-v1"></a>
<a name="24-registry-procedure"></a>
<a name="29-equipment-dictionary-x-chunk-ext-id-65-capability-bit-32768"></a>
<a name="291-carriage"></a>
<a name="292-the-dictionary"></a>
<a name="293-payload"></a>
<a name="295-custom-entries"></a>
<a name="296-integration-with-other-features"></a>
<a name="30-lexicon-text-ham-terms-names-park-references-greetings-x-chunk-ext-id-66-capability-bit-65536"></a>
<a name="301-carriage"></a>
<a name="302-tables-lexicon-version-1-speclexiconlexicon-v1json"></a>
<a name="303-payload"></a>
<a name="305-holidays-and-greetings"></a>
<a name="307-optional-receiver-side-lookups-not-bundled"></a>
<a name="308-suggest-or-replace-non-normative-encoder-guidance"></a>
<a name="314-the-pack-and-its-manifest"></a>
<a name="32-dictionaries-registry-manifest-and-updates-places-forms-weather-phrase-book-x-chunk-ext-id-68-capability-bit-262144"></a>
<a name="32-standard-libraries-versioned-separately-from-the-core"></a>
<a name="321-registry"></a>
<a name="322-dictionary-versions-in-a-payload"></a>
<a name="323-manifest-and-update-protocol"></a>
<a name="324-new-lexicon-segments-ext-66-subs-36"></a>
<a name="325-places-dictionary-3"></a>
<a name="327-weather-dictionary-5"></a>
<a name="328-phrase-book-dictionary-6"></a>
<a name="6-standard-tables-pre-installed"></a>
<a name="b1-registry"></a>
<a name="b2-palette-library-3"></a>
<a name="b3-hershey-fonts-library-1"></a>
<a name="b4-general-symbols-library-2-use-ids"></a>
<a name="b5-schematic-use-symbols-library-5"></a>
<a name="b6-map-symbols-library-10"></a>
<a name="b7-part-number-table-library-9-text-values"></a>
<a name="b8-ic-pin-name-table"></a>
<a name="chunk-types"></a>
<a name="dictionary-ids-spec-321"></a>
<a name="examples"></a>
<a name="extension-ids"></a>
<a name="libraries"></a>
<a name="opcode-blocks"></a>
<a name="record-kv-indexes"></a>
<a name="ref-relations-and-selector-kinds-spec-283"></a>
<a name="text"></a>
<a name="the-data"></a>
<a name="updates-viewer-summary"></a>
<!-- wiki-legacy-generated:end -->

Look up [the dictionary catalog](https://github.com/mattdrum/Scribe/blob/main/spec/dictionaries/README.md) and the [allocation registry](https://github.com/mattdrum/Scribe/blob/main/spec/registry.md) before depending on versioned resources. See [profiles and compatibility](Profiles-and-Compatibility) for the visible effect of missing or mismatched resources.

## Measured behavior and vectors

<!-- wiki-legacy-generated:start -->
<a name="14-conformance"></a>
<a name="156-conformance-for-maps"></a>
<a name="26-test-vectors"></a>
<a name="297-size"></a>
<a name="306-smallest-on-air-encoder-rule"></a>
<a name="318-byte-cost"></a>
<a name="329-measured-specdictionariessavingsmd"></a>
<a name="byte-cost-per-theme"></a>
<a name="byte-savings"></a>
<a name="gallery-samples-whole-stream-every-option"></a>
<!-- wiki-legacy-generated:end -->

Use the [conformance corpus](https://github.com/mattdrum/Scribe/blob/main/conformance/README.md) and [Phase 3 measurements](https://github.com/mattdrum/Scribe/tree/main/research/phase3) for checked behavior, and the [gallery](Samples-Gallery) for measured sample costs. Historical figures are not carried forward as current measurements.

## Link and transport framing

<!-- wiki-legacy-generated:start -->
<a name="1-links-and-mtu"></a>
<a name="2-packet-format"></a>
<a name="3-erasure-code"></a>
<a name="4-repair-requests-feedback"></a>
<a name="5-reassembly-rules"></a>
<a name="7-limits-and-non-goals-v0"></a>
<a name="parts-packet-kinds-and-control-subtypes"></a>
<!-- wiki-legacy-generated:end -->

See the [PARTS transport draft](https://github.com/mattdrum/Scribe/blob/main/spec/transport.md) for the separate fragmentation adapter and [QUILL framing](https://github.com/mattdrum/Scribe/blob/main/quill/PAYLOAD.md) for that modem's payload contract. For examples of references and replies, see [Exchanges](Exchanges#references-and-delivery).

A merged implementation, accepted ADR, proposed allocation, and frozen wire rule are not interchangeable. Nothing in this guide approves a new opcode or declares a freeze. Start with [profiles and compatibility](Profiles-and-Compatibility) for the non-normative explanation.
