# 0007. FM audio bulletin

**Status:** in progress. **Spec:** §33, not yet in the spec. The implementation is in its own PR
(`cursor/fm-vhf-bulletin-f3ed`) and is intentionally not part of the alpha-prep PR.

**Context.** Many users have a VHF/UHF FM handheld and a phone, and nothing else. A bundled
transmit-and-receive in the app, in the style of Rattlegram, lets SCRIBE messages cross a repeater
or simplex link with no extra hardware or digital-mode software.

**Decision so far (from the project owner's answers).** The modem is part of the alpha. The primary
path is acoustic (phone speaker and microphone to the radio's microphone and speaker). A bulletin
repeats every 10 minutes and once more at the end. Data rate, framing and the spec text are settled
in the FM PR and will be recorded here when that PR merges.

**Consequences.** Until then §33 is not normative and `ROADMAP.md` marks it in progress. The modem
carries ordinary SCRIBE streams, so it does not change the format.
