# Proposed ADR — optional HF250 station ID announcement in Testing mode

**Status:** draft for review. The experimental implementation is confined to deliberate local Testing mode. No V1 allocation is accepted by this proposal.

## Operation

The station starts each process in normal mode. On the active terminal select `testing on` and confirm `TESTING`, then use `announce on [WPM ["SHORT TEXT"]]`. The prompt displays TESTING MODE. For the configured call, text and speed, `settings` shows the added airtime and the complete standalone ID duration. `testing off` clears the selection. A private station file may provide `id_preferences` with `text` and `wpm`. It cannot enable the mode or the announcement. Outside Testing mode its setting is hidden. The legal call is read from the station’s private configuration.

The announcement rides on **standalone IDs only**. The operator can send the closing ID with `send BURST_ID LANE id`, or a due ten-minute ID during an open exchange with `send BURST_ID LANE id periodic`. Both require local SEND. The periodic form keeps the contact open and resets the ID clock on success. The timer never keys the station. IDs attached to DATA, ACK or any other emission carry just the ordinary call. These bursts skip the announcement silently.

The ordinary CW call goes first at its usual speed and level. The addition is seven Morse units of silence, the full default Morse text `DE <CALL> QUILL INFO GITHUB.COM/MATTDRUM/SCRIBE`, 0.2 s silence and the same text in the ASCII identity record. A listener with a CW receiver can copy the project address. Both forms share the original keyed buffer, PTT owner and deadline. Custom text replaces the portion after the call. Use 1–48 uppercase printable Morse-compatible characters, single internal spaces, at 12–35 WPM (default 20). A peer may receive the public information field even in normal mode.

A standalone ID must fit the RF edges, bandwidth, burst limit (maximum 45 s), session budget and ID deadline. An addition that exceeds a limit falls back to the byte-for-byte ordinary ID and logs `announcement did not fit` once for that burst. VOX uses the ordinary ID because unmeasured hang could rekey across the silence. A busy channel, disarming or hardware fault still blocks the ordinary emission.

| Example call, full default at 20 WPM | Ordinary standalone ID | Addition | Standalone total in settings | Outcome at the 45 s cap |
|---|---:|---:|---:|---|
| W1AW | 3.266 s | 39.024 s | 42.290 s | Fits in one key-down |
| WA4XAB | 4.332 s | 39.984 s | 44.316 s | Fits in one key-down |
| WA4XAB/P | 6.332 s | 41.784 s | 48.116 s | Send 6.332 s ordinary ID and log the skip |

These are generated audio measurements. The default 99%-power and −26 dB spectrum for a normal ID is in H’s bandwidth table. With the default announcement the standalone −26 dB width reached 298.83 Hz over the two example calls and nine lanes. The implementation also checks the actual PCM when considering each announcement. Radio-chain timing, VOX hang and spectral purity require conducted qualification.

## Proposed ID record and compatibility

The embedded DATA and ACK audio fixtures in the mocked station tests use the **legacy length-only HF250 header**. Compact DATA has protected word + CRC `007C A214` and a locally supplied session/source binding. ACK uses `000F ECE0`. The [cascade IQ fixture manifest](../../quill/modem/fixtures/hf250-cascade/index.json) records the legacy kind for each file. These recordings test historical replay. The revision-1 proposal (#135) assigns `117C 9256` and `120F 89F1` to the corresponding DATA and ACK headers.

Ordinary identity, ACK and DATA bodies stay byte-identical. A supporting receiver recognizes a supplementary identity record in the same keyed emission. Legacy receivers can still decode the preceding baseline frame and CW. They ignore the unknown protected information length. Reusing the legacy 28-byte identity would change its CRC or field meaning for old receivers. Encoding the URI as a normal directed DATA message could trigger an ACK. A distinct identity record avoids training the peer or eliciting a response.

| Field | Encoding |
|---|---|
| Experimental type | One octet, 0x41 |
| Text length | One unsigned octet, exact number of following ASCII octets |
| Information | Literal `DE `, valid local call, one space, text. No terminator |
| Integrity | Big-endian CRC-32/ISO-HDLC over type, length and information |
| Padding and PHY | Zero-fill to the smallest sufficient information length in {64,80}. The experimental capture uses the legacy length-only encoder, FEC, pilots and HF250 modulation. Revision 1 in #135 assigns no profile to these lengths. Reject other tags, malformed text, CRC failure, noncanonical length and nonzero fill |

The field receiver uses `listen LANE id` for a 48 s observation, enough for one complete 45 s closing burst with a short noise prefix. The file receiver recognizes the same record on the normal discovery path. The console logs canonical ASCII in the per-burst CSV under `event=rx-announcement` and `state`. Supporting terminals render a clickable HTTPS link. For a physical console without clickable links, run `python -m quill.onair.console announcements BURST_LOG.csv > received-ids.html` and open the local file. It contains visible anchor text and has no script or radio access. Review the field allocation and demonstration code together. [Vectors](../../conformance/proposals/quill-id-info.json) · [Wire parser](../../quill/modem/announce.py) · [Mocked bench and receiver replay](../../quill/onair/test_announcement.py)
