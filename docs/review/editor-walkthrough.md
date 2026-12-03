# Editor walkthrough

Start on the website with **New**. The Draw panel has a five-step guide under **How to make a card or graphic**. Each tool also gives its own instructions beside the canvas. On a phone, use the Canvas, Draw, Library and Properties links. Use **Finish** to close a path or polyline. Choose **Save** to download an editable drawing, then **Open** to bring it back.

### Drawings built with the editor

Four cards started with blank paper: a business card, a QSL card, a club-net announcement and a trail check-in drawn with touch controls. A signal report graphic combines a trace, arc, dimension, chart and an imported JPEG. A survey map combines three named pins, a route and a caption below the map. Each walkthrough downloaded the file, reopened it through the file picker and saved it again. Both downloads matched byte for byte. A separate network run loaded all 16 planned USGS tiles for the survey route.

[Four cards](editor/drawn-cards.png) · [Signal graphic](editor/drawn-signal-report.png) · [Survey map with live tiles](editor/drawn-route.png) · [Editable samples and sizes](../../samples/editor/README.md)

### SSTV-style cards and shared symbols

Open **Template library** and choose a layout. **QSO cards** groups classic, contest, activation and other contact layouts. Calling, reception, station, business and greeting cards have their own groups. The preview updates as you fill the fields or change the theme. For your own mark or caption, choose **Add artwork**, choose **Place on card**, then tap the preview. **Save** keeps the compact template reference and the additions. Reopening the file restores its fields. **Open template in editor** expands the same artwork into ordinary editable drawing commands. Use that version for a receiver without the shared library. Under Draw, **Fill style** offers solid, horizontal, vertical and radial fills. Choose both gradient colours before drawing a rectangle or ellipse, or use **Apply fill to selection**.

All 399 layout-and-theme combinations produce identical SVG output from the compact reference and from the expanded drawing. The CQ, received and signal-report samples use 116, 113 and 117 bytes. A browser walkthrough also personalized a classic QSO card with a gradient, an accent color and a star, saved the 58-byte compact reference, reopened its fields, then unlocked the same artwork.

The station symbol sheet is a 97-byte editable file. The draw chunk has five USE instructions: star (132), GitHub (640), IC-7300 (16384), FT-891 (16385) and UV-5R (16386). The header identifies the two optional libraries once. Both native and web receivers ship the vector artwork. A high ID keeps its private meaning in an older drawing without a matching library requirement.

The station layouts measure the filled text in the stroke font before drawing it. Each line fits its own column. The CQ spacing test uses the supplied frequency and grid, a longer simplex description, and a line of 80 wide letters at desktop and phone widths.

[CQ card at full size](editor/cq-card.png) · [Radio cards](editor/radio-cards.png) · [Shared radio symbols](editor/radio-symbols.png)

### Station diagrams and project parts

Open **Libraries → Equipment** to browse by equipment class and manufacturer. Searching for `IC7300`, `IC-7300` or `Icom 7300` finds the same front panel. Choose it, then click the canvas. **Properties** shows the selected model’s details and source links, including manual pages where available. Search for **rear panel** for the IC-7300 or FT-891 connector view. Most models use a class pictogram and their model label. Five radios have individual front-panel artwork.

For a parts sheet, search for `PL259`, choose **PL-259 plug**, then select **Mates with · SO-239 socket** to find its counterpart. The **Projects** folder also includes IC packages with related schematic views, printable enclosures and board-fit references. These details come from the installed library when the file is opened.

For an original QSO card, open **Card artwork** for badges, dividers, banners and callsign panels. From a locked template use **Add artwork → Find artwork or equipment** to place the same shared symbols. The station diagram, summit card and Pico sheet in **Samples** were made on blank canvases and reopened through the website.

[Station diagram](editor/station-chain.png) · [Summit QSO card](editor/summit-qso.png) · [Pico project parts](editor/pico-parts.png)

### Links, contacts and calendar

Open **Links, contacts and calendar** on a drawing or a locked template. Under **Add a link**, paste a URL, or choose a service and enter a handle, article title, product ID or callsign. **Attach link to** lets you choose the whole card, a contact or an event. Received links open on click, and **Save link** downloads an Internet shortcut. For hardware and model links, choose **Parts suppliers**, **Amateur-radio dealers**, or **3D printing and CAD** in the service menu. For example, choose **Ham Radio Outlet (HRO)** and enter `71-002065`, **McMaster-Carr** and enter `91251A540`, or **Thingiverse** and enter `763622`. For sites with descriptive product paths, paste the full link. The receiver restores its exact path, query and fragment.

For a hardware reference, open **Manuals and datasheets** or paste a direct PDF URL. Enter **Manual page (optional)** to open a particular sheet. For example, choose **Texas Instruments datasheets**, enter `ne555.pdf` and page `12`. PDF numbers count from the first sheet, including the cover. For an Icom download listing, open the manual and use the PDF URL for a page link. ManualsLib links use the site’s page selector. For an HTML manual on another site, paste its own page or section link.

Under **Radio references**, choose **RadioReference trunked system** or **RadioReference county** and enter its numeric ID. **RadioReference Wiki** accepts an article title. RepeaterBook, FCC ULS, POTA, SOTLAS, aprs.fi, ARRL, AMSAT and eHam are also available. Paste the full URL to keep query parameters, coordinates or a section anchor.

A calendar feed can be shared as a `webcal://` link.

A business card’s filled fields are available through **Download contacts (.vcf)**. On another drawing, use **Add a contact** first. Card-level links are included when there is one contact. For a calendar invitation, enter the event title, UTC start, duration and optional recurrence, then choose **Download calendar (.ics)**. Existing SCHED records also export to CSV, and QSO records to ADIF. Saving the .sbrd keeps the attached fields with the drawing.

### Flags and opacity

Search **Libraries → Flags** by name or code. The 263 country and territory designs include the 249 ISO 3166-1 countries and territories. In **Template library**, choose **Background flag**, set its opacity, and choose a uniform, horizontal, vertical or radial fade. A CQ call from Ontario with a Canadian flag fading from 45% to 10% saves as a 134-byte file. The background and fields reappear when it opens.

For a state flag, open **Flags → United States → State flags**, or search for a name such as “Ohio flag” or a code such as “US-OH”. Choose the symbol and tap the canvas to place it. In the template maker, the **Background flag** menu groups all 50 states under **U.S. states**. Oregon has a separate choice for its beaver reverse. A CQ card with that reverse and a radial fade saved and reopened in 141 bytes. [View all state flag designs](editor/us-state-flags.png)

For a drawing, select an item and change **Selected opacity (%)** in Properties. Open **Gradient on an object** to fade its original colours or paint a colour gradient through its silhouette. Set the opacity at either end. These controls also work on groups and imported images. The gradient moves with the object. Shared flags and symbols keep their IDs, and a custom source is stored once.

[Preview the Canadian CQ card](editor/canada-cq.png) · [Open the editable card](../../samples/editor/canada-cq.sbrd)

### Verse references

Open **Bible verses and passages**, choose KJV or WEB, and enter a reference such as *John 3:16–18*. **Place citation on canvas** places a readable reference. **Attach passage by reference** lets the receiver read the text with the same edition. In both editions the three-verse attachment has a 21-byte ext 66 payload. The joined UTF-8 text is 421 bytes in KJV and 400 in WEB. Each complete example card with its caption is 112 bytes. The walkthroughs reloaded the website, disconnected the network, reopened each file and read its verses from the verified cached edition. They also checked a range across a chapter boundary and a reversed range.

[Edition sources and reproduction instructions](../../spec/scripture/SOURCES.md)

### Test coverage

The Chromium suite exercises all 14 authoring tools, selections and overlapping layers, group and ungroup, reusable symbols, properties, resizing and rotation, layer order, delete, undo and redo, maps, pan and zoom, 3D orbit, animation, audio playback, listening and decoding a real modem waveform via a synthetic microphone, and exports to SCRIBE, SVG, PNG, JPEG, PDF, GIF and supported WebM. The rendering comparison checks native and WASM pixels and SVG output. Touch tests use browser emulation. Physical Android, Safari and radio-to-microphone reception were outside this walkthrough.

The public GitHub Pages build blocked the card workflow when an object popover covered a later canvas target. The complete authoring walkthroughs ran against the pull-request version. GitHub Pages publishes after merge.
