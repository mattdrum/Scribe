# Custom forms: local editor checkpoint

This is a separate app-only draft from the bundled typed forms in #71. The
packaged app's **Custom forms** tool opens an offline designer and library. It
adds no wire grammar, registry IDs, SCRIBE-ID1 changes, signatures, automatic
install, network fetch of designs, or transport format. Reviewed answers can be sent as an ordinary SCRIBE drawing.

## Editor review alongside #71

Review both editors from common base `f16456f`. Multiline answers should grow
as the operator types. Preserve an unanswered optional field separately from
an explicit No, and identify a missing required answer before confirmation.
Menu labels should distinguish filling, designing, previewing and sending.
Reader notices should say which fields or characters can be displayed and
what the received file retains.

In #71 the registry supplies the schema and the .sbrd carries typed values,
including repeated rows. Here JSON carries the editable design and answers.
The exported .sbrd contains a drawing a recipient can read.

## Try it

1. Open **Forms** from the workspace. **Fill sample survey** goes
   straight to the questions. Saved designs have a **Fill** shortcut. To edit
   the design, choose **Design a form** or **Edit sample design**. Use fictional
   data. Enter a title, then add keyed fields.
   Field and choice keys are independent of their display labels; keep them
   stable when making revisions. Available controls are short or expanding
   text, explicit Yes/No, multi-select checklist, single-choice dropdown,
   and a combo box whose write-in option is off unless explicitly enabled.
2. Use **Preview blank form** to check labels and choices, then go back to
   the designer. Save to the device library. Tag it and pin it if useful. Download the design
   file in a supported browser if you want a portable copy. Opening a file
   never adds it to the library.
3. Fill the form. Tap **Yes** or **No** to answer a boolean field. Unanswered
   fields stay absent. **None selected** records an explicit empty optional checklist.
   **My station** prefills matching text fields on new copies. **Use answers as defaults**
   stores the current answers for that exact version. Reopening a response restores its saved answers. Required fields are checked before
   save or export. Multiline answers grow in the page rather than scrolling in a box.
4. Tap **Preview answers**. Check No, unanswered, selected labels and the
   last line of long text. Tap **Save in SCRIBE** to save on the device
   and go to **Saved responses**. SCRIBE confirms the save after the device database
   commits the response with strict durability. Close and reopen the app, go to **Custom
   forms → Saved responses**, search by title or answer, and tap **Open response**.
   The shelf shows a short summary using answers that distinguish copies of the same form. Edit and save an
   opened response to update that copy. A fresh form creates a separate response.
   If the earlier app is still open, its later saves appear here too. Different answers
   saved under the same ID appear as a separate **Recovered copy from the earlier app**.
   Deleting an imported copy here removes it from this list. The earlier app keeps its
   own shelf. If the new shelf is full, the response remains available from the earlier
   shelf until space opens for the import. If that shelf is unreadable, SCRIBE shows a
   recovery warning. Current responses remain available in IndexedDB, and the earlier
   app’s stored bytes remain available for recovery.

   SCRIBE remembers previously handled revisions when the earlier shelf changes or
   empties. Its history retains up to 256 exact SHA-256 fingerprints. Older fingerprints
   go into a fixed 8 KiB Bloom filter with the latest date among those entries. An exact
   replay of a deleted revision stays deleted. If an older save only matches the filter,
   SCRIBE prompts the operator to review or export it in the earlier app. Saves dated
   after the filter’s cutoff remain eligible for automatic recovery.
5. In supported browsers, **Download response** is a separate portable export.
   On Android, **Save editable response** is in the form actions and writes
   that same file through the system document picker. **Save .sbrd** stays
   the readable drawing and does not restore form controls. Opening the
   editable file from Workspace restores that saved schema hash and its
   answers in the form editor. The hash identifies the version; the title
   does not. A file whose version is unknown or does not match its
   definition is reported and is not opened as a different form.
   In-app save and reopening do not rely on Downloads. Portable files carry the
   exact definition and full SHA-256 version so a cold device needs no
   library. A hash binds a response to a definition, not to a trusted source.

6. Choose **Review & send** from the filled form or the answers preview. Enter a
   callsign if the station profile has none. Check the actual document, including
   subsequent pages, and confirm. Titles, labels and answers use standard UTF-8
   SCRIBE `TEXT` operations. When a receiver’s stroke font may omit characters,
   the send review offers **Read document text**. A recipient can also read the
   original characters in the viewer. Text answers use no raster payload.
   **Back to answers** reopens the editable response. **Forms → Reviewed in this tab**
   lists each review until you remove it or close the tab. Use **Save in SCRIBE**
   to keep answers across sessions. Local response JSON
   stays on the sender’s device unless they explicitly export it.

## Bounds and non-goals

The preview supports up to 24 fields, 16 options per choice field, 240 UTF-16
code units per short answer and 2,048 per multiline answer. Files are checked
against 128 KiB before loading. The shelf holds 24 responses or 1 MiB,
with no automatic eviction. These saves are device-local and can be lost if app data is cleared
or the app is uninstalled. The design library is bounded to 24 versions and
768 KiB; the user can still download designs if it's full. These are local app
storage limits. The JSON is for local import/export only. It
deliberately duplicates the form definition so responses are portable.

The final form review shows the selectable text decoded from the outgoing
drawing. Tabs and empty paragraphs survive in its TEXT operations. Each
line break in this transcript follows the page layout, including word wrap.
The editable response JSON retains the answer as entered. On desktop,
**View document** opens the prepared response for export. On Android,
**Save .sbrd** passes its bytes to the system document picker. **Save
editable response** passes the local form file to that same picker.

Real Android/iOS keyboard, file picker, native save, and offline mobile testing
are not qualified by Chromium touch-viewport tests. No survey tally,
branching logic, automatic location, or editable form schema transfer is implemented. Local files are plaintext, with the same disclosure risk as
any downloaded document. The next transport research should measure a
pre-shared design once per net versus a cold standalone submission, show
envelope and answer bytes separately, and retain the offline fallback. Do
not treat the local JSON size as radio airtime or allocate a wire record
without ADR review.
