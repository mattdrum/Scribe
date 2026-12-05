# Custom forms: local editor checkpoint

This is a separate app-only draft from the bundled typed forms in #71. The
packaged app's **Custom forms** tool opens an offline designer and library. It
adds no wire grammar, registry IDs, SCRIBE-ID1 changes, signatures, automatic
install, network fetch of designs, or transmit path.

## Try it

1. Open **Custom forms** from the packaged viewer. **Fill sample survey** goes
   straight to the questions. For design, choose **New form** or **Try a
   sample survey**. Use fictional data. Enter a title, then add keyed fields.
   Field and choice keys are independent of their display labels; keep them
   stable when making revisions. Available controls are short or expanding
   text, Yes/No checkbox, multi-select checklist, single-choice dropdown,
   and a combo box whose write-in option is off unless explicitly enabled.
2. Use **Preview blank form** to check labels and choices, then go back to
   the designer. Save to the device library. Tag it and pin it if useful. Download the design
   file if you want a portable copy. Opening a file never adds it to the library.
3. Fill the form. An unchecked Yes/No box counts as No **only** if the operator
   explicitly answers that field. Unanswered fields stay absent. An answered
   checklist may be empty if it is optional. Required fields are checked before
   download. Multiline answers grow in the page rather than scrolling in a box.
4. Tap **Preview answers**. Confirm that No, unanswered, selected labels and
   the last line of long text are shown accurately. The read-only preview does
   not save or alter the draft. Download the response and open it in a second session. It carries the exact
   form definition and full SHA-256 version, so a cold device does not need the
   local library to show its answers. Editing and saving a design leaves the old
   version intact. A hash is not a signature; it binds this response to a
   definition, not to a trusted source.

## Bounds and non-goals

The preview supports up to 24 fields, 16 options per choice field, 240 UTF-16
code units per short answer and 2,048 per multiline answer. Files are checked
against 128 KiB before loading. The library is bounded to 24 saved versions and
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
