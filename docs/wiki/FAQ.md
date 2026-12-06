# FAQ

**Do I need QUILL to use SCRIBE?** No. Save, open or exchange the file without QUILL. See [Getting started](Getting-Started).

**Can I use a PNG instead?** An ordinary PNG is best when the recipient only needs a picture. SCRIBE may save bytes and preserve useful drawing structure or fields when both sides understand it.

**Will every receiver draw exactly the same result?** No. Missing optional tables, local imagery, fonts and platform rasterizers can affect the picture. A missing required feature can prevent correct interpretation. See [Concepts](Concepts).

**Why are the file and stream sizes different?** A SCRIBE file has an eight-byte signature not present in the stream. Transport frames, coding and retry costs are separate. See [QUILL](QUILL) for research evidence.

**Can I deploy this for real incident traffic or put QUILL on the air now?** The project is developing EmComm reference forms, but prototype examples are not operational qualification or an authorization to transmit. Use established procedures for actual incidents.

**Is QUILL on the air?** No on-air mode is qualified. M1 and M2 exercise offline file/I/Q processing. M2 covers lanes, binding, fragmentation and selective acknowledgments in file replay. This does not qualify live receiver timing, a physical radio, or on-air use. See [QUILL](QUILL).

**What amateur rules apply?** In the United States, the FCC rules cover message content, station ID, control and emissions. Do not encode to obscure meaning, and check the station-identification requirements. A local document, publicly specified compression or a valid signature does not authorize a radio transmission. See [Licensing and amateur rules](Licensing-and-Amateur-Rules).

**Is the project frozen?** No. Start with [Format reference](Format-Reference) for the current draft and accepted ADRs.
