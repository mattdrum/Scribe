# Concepts

## A document, not a screenshot

<!-- wiki-legacy-generated:start -->
<a name="1-design-principles"></a>
<!-- wiki-legacy-generated:end -->

A SCRIBE object can contain vector drawing instructions and structured records. The receiver supplies drawing code, fonts and other assets. A map may carry waypoints and routes but not the background imagery. A schematic may send components and connections for the renderer to lay out. Animation uses timed instructions; synthesized audio is not the same as a recording or a radio waveform. See the [draft format](https://github.com/mattdrum/Scribe/blob/main/spec/scribe-1.0.md) for the exact behavior of each feature.

## A file, a stream, and a transport

A `.sbrd` file starts with an eight-byte file signature; the stream omits that signature. A link may add its own framing, integrity checks, fragmentation and retries. Count the saved file, the stream and the transport cost separately. A receiver's drawing or a PNG export is not the original object.

Chunks carry length and CRC. Where boundaries are known, a receiver may recover independent chunks even when others are damaged. An unknown optional extension or missing cosmetic asset need not block the whole document. An unrecognized required feature or an ambiguous boundary can prevent safe decoding or interpretation. A best-effort preview is not a complete object. See the [format reference](Format-Reference) for current rules, not a promise that every file renders in every viewer.

## Templates, dictionaries and replies

A filled template includes its drawing instructions. A template reference sends field values and names a shared template, so the receiver needs the appropriate pack to reconstruct the layout. Keep the explicit field fallback readable. Dictionaries and symbol libraries need the right versions; an arbitrary newer table is not a substitute for the intended meaning. Installed local assets and their licenses are separate from the transmitted bytes.

A human reply or QSL confirmation is not a link-layer acknowledgment. A claim about an author or a visible signature indicator is not proof that a correction should replace a prior message. Do not use a partial decode or unauthenticated replacement as the authoritative copy.

For a practical workflow, see [Editor](Editor). For Core, Standard and Full presentation levels, see [Profiles and compatibility](Profiles-and-Compatibility). For modem and link evidence, see [QUILL](QUILL).
