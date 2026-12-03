# KJV and WEB verse dictionaries

| ID | Edition | Books | Entries | eBible.org archive |
| ---: | --- | ---: | ---: | --- |
| 9 | King James Version, standardized 1769 text with Apocrypha | 80 | 36,822 | [eng-kjv VPL](https://ebible.org/Scriptures/eng-kjv_vpl.zip) |
| 10 | World English Bible Classic, 2020 stable Protestant edition | 66 | 31,103 | [engwebp VPL](https://ebible.org/Scriptures/engwebp_vpl.zip) |

The builder reads the publisher’s verse-per-line XML. Each entry preserves the verse text with surrounding whitespace removed and its USFM book, chapter and verse. An empty source verse retains its ordinal. KJV and WEB have independent numberings and book sets. The public-domain dedication for WEB and the UK printing-rights notice for KJV appear on the [WEB edition page](https://ebible.org/engwebp/copyright.htm) and [KJV edition page](https://ebible.org/eng-kjv/copyright.htm).

To reproduce version 1, run `python tools/build_scripture.py eng-kjv_vpl.zip engwebp_vpl.zip`. The builder verifies the archive digests. The dictionary manifest also pins the derived JSON sizes and SHA-256 hashes. A revised source needs a new pack version.

The editor encodes a passage as an ext 66 text with a dictionary version list and a generic entry for each verse (§32.4). Select **Attach passage by reference** to send these indices. **Place citation on canvas** separately places readable text for other receivers. Open **Read passage** on a received card to expand the attachment. A verified edition stays in the browser cache for offline reading while that cache is retained. The browser supports whole chapters and ranges of up to 256 verses per attachment.
