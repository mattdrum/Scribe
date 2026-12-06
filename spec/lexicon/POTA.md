# POTA parks: why the park list is not bundled

**Decision: SCRIBE does not ship the Parks on the Air park list.** It ships a structured reference codec instead (SPEC 30.3,
`US-2942` in 5 bytes with no table) and a local importer (`tools/pota_import.py`) that builds a park table from the user's
own download.

What was checked (2 December 2026, US Eastern):

* The export `https://pota.app/all_parks_ext.csv` is publicly downloadable: 106,158 parks with reference, name, active
  flag, entity, location, latitude, longitude and grid (about 6,540 inactive). Reference formats seen: two-letter prefix
  with 4 digits (93,726) or 5 digits (12,431). The reference codec handles both (and 1-3 letter prefixes).
* No licence or redistribution grant was found with the export or the API. The site states *Copyright (c) 2018-2026 Parks on
  the Air(R)*, and *Parks on the Air* is a registered service mark.
* The terms-of-use page `https://parksontheair.com/terms-of-use/` refused the build box's fetches (HTTP 403), so its
  text could not be read.

Without a grant, bundling 106k names and positions would be redistribution of a compiled database we have no clear right
to copy. If the POTA terms (or written permission from Parks on the Air) allow it, `tools/pota_import.py` already writes
the table format a bundle would use; adding it is a data change only (a new lexicon table, appended).

The gallery sample `pota_spot` quotes the public facts of one park (US-2942, Davy Crockett Birthplace State Park,
US-TN, 36.2069 N 82.6564 W, FN42cd) as an example.
