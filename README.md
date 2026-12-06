# SCRIBE

**Project status:** See the [SCRIBE and QUILL V1 roadmap](ROADMAP.md) for owners, checkpoints and freeze gates.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/scribe-icon/icon-192.png" alt="SCRIBE mint S and fountain pen" width="84" height="84">

[Download the SCRIBE logo source](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/scribe-icon/scribe-icon.sbrd).

**Rich documents. Hundreds of bytes.** SCRIBE is an open file format for exchanging maps, forms, drawings, and other structured documents over slow links. It started with amateur radio: when airtime is scarce, a screenshot of a search map or circuit diagram can cost far more than the information that makes it useful.

**Send the instructions, not the image.** A 287-byte search overlay tells a receiver where to draw the sector, markers, range rings, and scale. The receiver draws those elements at its own resolution. A satellite basemap, if available, adds context but is not in the 287-byte file. The overlay still draws without it.

[![SCRIBE Night Field showcase: exercise map, form, custom art, 3D still, schematic, dimensional drawing, chart and QSL](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/showcase/scribe-readme.png)](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/showcase/scribe-showcase-4x.png)

**The entire showcase is a SCRIBE drawing.** The layout, lettering, and panels are vectors; the poster embeds one backdrop raster. The separate 287-byte map overlay does not include that image.

[Download the full showcase .sbrd](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/showcase/scribe-readme.sbrd) · [Zoom into the 4× render](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/showcase/scribe-showcase-4x.png) · [Every render and its source](https://github.com/mattdrum/Scribe/blob/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/RENDERS.md)

## What is a SCRIBE document?

SCRIBE stands for **Symbolic Compact Radio Instruction-Based Exchange**. A file can combine drawing instructions with data that keeps its meaning after rendering: a coordinate is still a coordinate, a component still has a value, and a field still has an answer. Documents can range from a single card or chart to diagrams, maps, pages, and timed content. The viewer turns those instructions into something people can read; the .sbrd remains the document behind the picture.

For example, there are three useful things someone might share about an antenna: a photo showing how it was mounted, a plan showing the element lengths and spacing, or a chart showing its measured SWR. Those are different jobs. SCRIBE is most useful for the plan and chart, when the recipient wants clear dimensions or structured data without receiving every pixel of a photograph.

## Examples you can open

Each preview was rendered by SCRIBE. Click an image to enlarge it, or download the actual .sbrd to open in the viewer. Operator and exercise data are fictional.

<table>
<tr>
<td width="50%" valign="top"><h3>Search map</h3><a href="docs/media/readme-gallery/search-map.png"><img src="docs/media/readme-gallery/search-map.png" alt="Search sector and range rings shown on a satellite backdrop" width="430"></a><p>Search sector, markers, range rings, and scale. The photo is not in the 287-byte overlay.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/search-sector.sbrd">Download .sbrd (287 B)</a> · <a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/sar-satellite-preview.sbrd">Download the illustrated map source</a></p></td>
<td width="50%" valign="top"><h3>General message form</h3><a href="docs/media/readme-gallery/ics213.png"><img src="docs/media/readme-gallery/ics213.png" alt="Completed fictional ICS-213 form, with sender, message, and reply" width="430"></a><p>A practice ICS-213 message and its reply.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/ics213.sbrd">Download .sbrd (646 B)</a></p></td>
</tr>
<tr>
<td width="50%" valign="top"><h3>Dimensional drawing</h3><a href="docs/media/readme-gallery/antenna.png"><img src="docs/media/readme-gallery/antenna.png" alt="Dimensioned plan of a three-element Yagi antenna" width="430"></a><p>A three-element Yagi plan with measurements.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/antenna.sbrd">Download .sbrd (556 B)</a></p></td>
<td width="50%" valign="top"><h3>Circuit schematic</h3><a href="docs/media/readme-gallery/schematic.png"><img src="docs/media/readme-gallery/schematic.png" alt="Diagram of a CW audio filter showing components and connections" width="430"></a><p>A CW audio-filter circuit with component references and values.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/schematic.sbrd">Download .sbrd (345 B)</a></p></td>
</tr>
<tr>
<td width="50%" valign="top"><h3>Graph</h3><a href="docs/media/readme-gallery/sparkline.png"><img src="docs/media/readme-gallery/sparkline.png" alt="SWR sparkline with axes and a blue trend line" width="430"></a><p>An SWR sparkline.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/sparkline.sbrd">Download .sbrd (125 B)</a></p></td>
<td width="50%" valign="top"><h3>QSL card</h3><a href="docs/media/readme-gallery/qsl.png"><img src="docs/media/readme-gallery/qsl.png" alt="Fictional radio contact card for N0SIM and N1SIM" width="430"></a><p>A contact confirmation with band, mode, and reports.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/qsl.sbrd">Download .sbrd (781 B)</a></p></td>
</tr>
<tr>
<td width="50%" valign="top"><h3>Contact log</h3><a href="docs/media/readme-gallery/training-log.png"><img src="docs/media/readme-gallery/training-log.png" alt="Table of fictional FT8 contacts and signal reports" width="430"></a><p>Structured QSO entries with fictional data.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/training-log.sbrd">Download .sbrd (447 B)</a></p></td>
<td width="50%" valign="top"><h3>Custom design</h3><a href="docs/media/readme-gallery/custom-design.png"><img src="docs/media/readme-gallery/custom-design.png" alt="A frog with a handheld radio calling into the Lunar Net" width="430"></a><p>Original artwork drawn in SCRIBE vectors.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/custom-design.sbrd">Download .sbrd (630 B)</a></p></td>
</tr>
<tr>
<td width="50%" valign="top"><h3>3D study</h3><a href="docs/media/readme-gallery/model.gif"><img src="docs/media/readme-gallery/model.gif" alt="Animated low-poly model turning to show its brown walls and red roof" width="430"></a><p>A rotating low-poly model. No MIDI audio in this file.</p><p><a href="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/examples/model.sbrd">Download .sbrd (202 B)</a></p></td>
<td width="50%" valign="top"><h3>Radar animation</h3><a href="docs/media/readme-gallery/radar.gif"><img src="docs/media/readme-gallery/radar.gif" alt="Animated simulated green radar sweep" width="430"></a><p>A synthetic sweep you can play in the viewer.</p><p><a href="samples/gallery/anim_radar/anim_radar.sbrd?raw=1">Download .sbrd (163 B)</a></p></td>
</tr>
</table>

The byte counts are for the complete native files, not the PNG previews or airtime. A radio link adds its own framing, error correction, and retries.

## Where it helps

### Amateur radio

A QSL card can carry the calls, band, mode, and reports as a readable record. A club can circulate a compact antenna plan or circuit diagram that readers can zoom into instead of decoding measurements from a fuzzy image. A set of station plots or chat-related cards can travel as files without coupling the contents to one particular modem. QUILL research takes on the separate question of how a weak-signal link should discover stations, share airtime, and recover missing data.

### Field teams and emergency communications

Imagine a practice search divided into sectors. One station needs to pass a rally point, two markers, and a boundary, not send the same satellite backdrop to everyone. The overlay puts those instructions in one small document. A team with cached imagery can display it over terrain context; another can still read the geometry without that imagery. A structured message form serves a different purpose: it keeps the sender, subject, text, and reply distinguishable even when the recipient changes how it looks. These are training examples, not an indication that the pre-alpha app is qualified for incidents.

### Engineering, teaching, and technical records

A circuit diagram is more useful when parts and connections aren't just pixels. A dimensioned drawing keeps lengths and labels legible as the receiver zooms. A graph can carry a concise visual result; a low-poly model or animation can explain motion without shipping a video. Authors can preserve an editable document for later review and provide a PNG or SVG when someone only needs to see it. A semantic export such as SPICE or GPX is a separate feature and works only where the reader supports the relevant content.

### Other constrained exchanges

Nothing about a .sbrd requires RF. It can be saved for later, handed off as a file, or placed in a QR code when the payload fits. This also makes it possible to try the format in a browser or CLI without a radio. On relatively fast links, a regular image may be the simplest choice. SCRIBE earns its keep when bytes are scarce or when the structure matters enough to preserve.

## How it is designed

1. **Send meaning where possible.** Lines, text, geometric features, and typed fields make a document smaller and more useful than a flattened image. Maps can carry geometry instead of imagery; a schematic can carry a netlist instead of a picture of the wires. Raster and other richer content have their own support limits; this is not a claim that every file is a few hundred bytes.
2. **Reuse resources the receiver already has.** Fonts, symbols, templates, and dictionaries don't need to be resent for every card. A template reference can carry just the fields, but exact layout or meaning can depend on the right resource version. A fallback or notice should tell the reader what is missing rather than silently changing the content.
3. **Treat incomplete as incomplete.** Lengths, integrity checks, and receiver limits help contain malformed or damaged data. Where the decoder can separate independent content, it can keep that content without pretending it understood a missing or required part. A view that opens is not necessarily safe to use as the authoritative record.
4. **Keep the document separate from the link.** SCRIBE defines what the bytes mean. QUILL is the companion weak-signal waveform, modem, and traffic controller that can carry them. Saving a file, displaying it, editing it, exporting it, and transmitting it are different capabilities. No QUILL installation or radio is required to try SCRIBE.
5. **Protect compatibility before freezing V1.** Byte definitions, shared resources, and unknown-feature behavior belong in the spec, registry, and conformance vectors. The [profiles and compatibility guide](docs/wiki/Profiles-and-Compatibility.md) explains the goals; a label or a successful demo does not prove support for every feature.

## How SCRIBE and QUILL fit together

| Layer | Job |
| --- | --- |
| **SCRIBE document** | Describes what the sender wants the recipient to see or retain: the map features, drawing, fields, records, and other content. |
| **Viewer or editor** | Decodes and presents the document, uses the appropriate local resources, and reports what could not be interpreted. |
| **Transport, such as QUILL** | Moves bytes. QUILL research covers the modem, framing, error recovery, and traffic control; the link need not understand a circuit or a form. |

This separation matters when measuring a result. A file byte count measures the encoded document. A link test measures delivered bytes or time after framing, redundancy, recovery, and scheduling. A receiver may produce a much larger PNG without receiving those pixels over the link. Keep the three numbers separate when comparing SCRIBE with other methods.

To see that distinction for yourself, go to the wiki’s [getting-started guide](docs/wiki/Getting-Started.md) or [hands-on walkthrough](docs/wiki/Hands-On.md). Both work without a radio.

## What is ready, and what is not

**SCRIBE is pre-alpha.** The browser viewer/editor and Python reference are useful for trying the examples and testing interoperability. A passing sample or signed test installer is not a release. The compatibility freeze for permanent V1 has not been declared. Read the [implementation baseline](spec/scribe-1.0.md), [allocation registry](spec/registry.md), and [decision records](docs/adr/README.md); the [V1 spec draft](https://github.com/mattdrum/Scribe/pull/64) is still under review.

**QUILL is under development.** The [QUILL guide](quill/README.md) links offline I/Q file-modem tests, weak-signal simulations, discovery, and scheduled net research. Those results do not qualify continuous real-time performance, a particular hardware setup, or operation on the air. Experimental FM/Rattlegram handling is a separate transport, not QUILL-VHF.

## Explore the project

| Start here | You'll find |
| --- | --- |
| [Project guide](docs/wiki/Home.md) and [FAQ](docs/wiki/FAQ.md) | Concepts, workflows, compatibility, and common questions. |
| [Viewer and editor](app/README.md) and [Python reference](scribe/README.md) | Build notes, test installers, renderer, and CLI. |
| [Format reference](docs/wiki/Format-Reference.md) and [conformance](conformance/README.md) | Wire references, registries, and tests, with draft and baseline distinguished. |
| [Roadmap](ROADMAP.md) and [Contributing](docs/wiki/Contributing.md) | Current priorities and how to propose a change with evidence. |

[About and credits](docs/wiki/About.md) · [Brand and media](docs/wiki/Brand-and-Media.md) · [License](LICENSE)

<!-- hero:start (generated by samples/gallery/build.py) -->
<!-- Legacy baseline for the existing file-size check: **1,011 bytes**. This asset is not the public showcase. -->
<!-- hero:end -->

<!-- sizes-pics:start (generated by samples/thumbs/build.py) -->
<!-- Compatibility inventory for the existing gallery-size regression check (not displayed).
src="samples/thumbs/qsl.png" render="scribe/samples/qsl_640x496.png" file="scribe/samples/qsl.sbrd" size="497 B"
src="samples/thumbs/ics213.png" render="scribe/samples/ics213_640x800.png" file="scribe/samples/ics213.sbrd" size="794 B"
src="samples/thumbs/qsl_fields.png" render="scribe/samples/qsl_from_template.png" file="scribe/samples/qsl_fields.sbrd" size="51 B"
src="samples/thumbs/anim.png" render="scribe/samples/anim.png" file="scribe/samples/anim.sbrd" size="416 B"
src="samples/thumbs/qrp_tx.png" render="scribe/samples/schematic/qrp_tx_autoroute.png" file="scribe/samples/schematic/qrp_tx_schem_netlist.sbrd" size="313 B"
src="samples/thumbs/sar.png" render="scribe/samples/p3/sar.png" file="scribe/samples/p3/sar.sbrd" size="2,386 B"
src="samples/thumbs/ham.png" render="scribe/samples/p3/ham.png" file="scribe/samples/p3/ham.sbrd" size="458 B"
src="samples/thumbs/xmas.png" render="scribe/samples/xmas.png" file="scribe/samples/xmas.sbrd" size="1,462 B"
-->
<!-- sizes-pics:end -->
