# Custom forms: local editor checkpoint

This is a separate app-only draft from the bundled typed forms in #71. The
packaged app's **Custom forms** tool opens an offline designer and library. It
adds no wire grammar, registry IDs, SCRIBE-ID1 changes, signatures, automatic
install, network fetch of designs, or transmit path.

## Try it

1. Open **Custom forms** from the packaged viewer. **Fill sample survey** goes
   straight to the questions. Saved designs have a **Fill** shortcut. To edit
   the design, choose **Design a form** or **Edit sample design**. Use fictional
   data. Enter a title, then add keyed fields.
   Field and choice keys are independent of their display labels; keep them
   stable when making revisions. Available controls are short or expanding
   text, Yes/No checkbox, multi-select checklist, single-choice dropdown,
   and a combo box whose write-in option is off unless explicitly enabled.
2. Use **Preview blank form** to check labels and choices, then go back to
   the designer. Save to the device library. Tag it and pin it if useful. Download the design
   file in a supported browser if you want a portable copy. Opening a file
   never adds it to the library.
3. Fill the form. An unchecked Yes/No box counts as No **only** if the operator
   explicitly answers that field. Unanswered fields stay absent. An answered
   checklist may be empty if it is optional. Required fields are checked before
   save or export. Multiline answers grow in the page rather than scrolling in a box.
4. Tap **Preview answers**. Check No, unanswered, selected labels and the
   last line of long text. Tap **Save in SCRIBE** to save on the device
   and go to **Saved responses**. Close and reopen the app, go to **Custom
   forms → Saved responses**, and tap **Open response**. Edit and save an
   opened response to update that copy. A fresh form creates a separate response.
5. In supported browsers, **Download response** is a separate portable export.
   Android hides it until a native export flow is qualified. In-app save
   and reopening do not rely on Downloads. Portable files carry the
   exact definition and full SHA-256 version so a cold device needs no
   library. A hash binds a response to a definition, not to a trusted source.

## Bounds and non-goals

The preview supports up to 24 fields, 16 options per choice field, 240 UTF-16
code units per short answer and 2,048 per multiline answer. Files are checked
against 128 KiB before loading. The shelf holds 24 responses or 1 MiB,
with no automatic eviction. These saves are device-local and can be lost if app data is cleared
or the app is uninstalled. The design library is bounded to 24 versions and
768 KiB; the user can still download designs if it's full. These are local app
limits, not wire constants. The JSON is for local import/export only. It
deliberately duplicates the form definition so responses are portable.

Real Android/iOS keyboard, file picker, native save, and offline mobile testing
are not qualified by Chromium touch-viewport tests. No survey tally,
branching logic, bindings, on-air forms, automatic location, or .sbrd export
is claimed here. Local files are plaintext, with the same disclosure risk as
any downloaded document. The next transport research should measure a
pre-shared design once per net versus a cold standalone submission, show
envelope and answer bytes separately, and retain the offline fallback. Do
not treat the local JSON size as radio airtime or allocate a wire record
without ADR review.
