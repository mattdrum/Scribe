# F04: access to every page

This is an independent fictional reconstruction of the external F04 report,
not the report's original sample archive. The original was not attached with
the report. The assembly and compiled stream include the same feature mix:
a table with inventory values, a chart tied to a dataset, a QR with an inert
fictional URL, non-ASCII text, and page-link action 1.

The stream uses page IDs 0, 9 and 4 in that order. The Python and Rust tests
check content and per-page link destinations. Both browser applications'
tests follow page controls and a drawn link region, edit the third page,
inspect the actual Save download for unchanged first and second pages and for
retained content on the third, and reopen the resulting full document.

PNG/SVG and other frame exports are the selected page, not a whole-document
export. Saving SCRIBE retains all pages. Click a page link directly on the
bundled picture in view (not Edit), or in the Pages app with “Move on this
screen only” enabled. Page-link buttons are available in both apps in all modes.
