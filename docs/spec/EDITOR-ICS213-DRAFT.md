# Editor milestone: first ICS-213 slice (draft)

This is a first offline authoring workflow in the packaged web app used by the viewer's desktop and Android wrappers. It is not the entire ADR 0013 editor milestone and does not change wire grammar. The public Pages editor has not gained typed form authoring in this change.

- **Fill a form** opens the ICS-213 fields from the bundled forms registry. Fill valid date and time in UTC; date/time use the existing typed representation. Message and Reply grow without nested scrolling, including in the focus view.
- **Preview filled fields** presents the full semantic text and actual .sbrd file bytes. Save makes a file only; nothing is transmitted. Approval name and title are optional reported text, not verified and not a signature. No signature data is generated; a received signature label is displayed as unverified content.
- **Read form fields** opens the complete, CRC-validated ICS-213 record. A separately authored reply uses the existing short reply reference from the verified original; it does not rewrite the opened file or claim authority. Unsupported, damaged, multi-form and partial files get no typed-reply target from this editor.
- Remaining: local draft recovery, full edit history, edits of received forms, formal style choice, the template/style/theme picker, symbol art and OTA. Native device checks also remain open.

## Manual check

1. At phone width, open the packaged app and choose **Fill a form**. Enter fictional To, From, Subject, UTC date/time and multiline Message. Leave approval empty, then try it with a fictional optional name. Preview and check text and byte count.
2. With the device keyboard open, expand a long Message and return. Verify the dialog itself scrolls, its textarea does not, controls remain reachable, and text matches. On desktop try the same and cancel a close of unsaved changes. Test actual iOS Safari and Android Chrome before qualification; emulated touch and reduced viewport height are not device results.
3. Save the file; in a fresh session open it and choose **Read form fields**. Verify every field, exact newlines, UTC, and no invented approval. Save the opened original unchanged.
4. Draft a linked reply, expand or grow its text, preview and save. Reopen that reply and verify its fields and target. Recover the original unchanged. A damaged or partial original never enables a typed reply.
5. Run the Chromium touch-viewport test and the Python cross-check of actual files authored by browser WASM. No hardware or on-air tests.

No IDs, registry changes, signing, release, or wire changes.
