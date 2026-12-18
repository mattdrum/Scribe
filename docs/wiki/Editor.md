# Editor

The [viewer and editor](https://github.com/mattdrum/Scribe/blob/main/app/README.md) share the same document. Use **View** to open a file and inspect notices. Use **Edit** for supported drawing and template operations. For a clean example, open a [practice document](Samples-Gallery) without connecting a radio.

- **Save .sbrd** to keep the document. PNG or SVG is a rendered view, not an editable source project or a byte-identical copy.
- **Pick the send form intentionally.** By reference can save bytes if the recipient has the required pack; a filled card carries the drawing. Inspect the preview and note whether a size counts file bytes or stream bytes.
- **Review before sharing.** Use fictional operator and incident data in public examples. Open any exported sample in a fresh viewer and verify the text, layout, links and missing-resource notices without depending on your local cache.

The editing surface is a prototype. Do not assume a complete rich source/wire round trip, universal platform parity, or readiness for real incident traffic. See the [roadmap](https://github.com/mattdrum/Scribe/blob/main/ROADMAP.md) for future work and the [application build guide](https://github.com/mattdrum/Scribe/blob/main/app/README.md) for platform status.

Treat preserve, display, edit, export, and transmit as separate capabilities. For status and evidence, see [profiles and compatibility](Profiles-and-Compatibility) and the [application completeness checks](https://github.com/mattdrum/Scribe/blob/main/docs/spec/APP-COMPLETENESS.md). A test-branch screenshot or installer is not a released capability.

## Style a bar chart for existing readers

Select a standalone bar chart and open **Data → Style bars…**. Set the Y range and tick step, choose series colours and toggle grid lines or the legend. The range must include zero and every value. For an axis from 0 to 30 with a step of 10, the chart labels 0, 10, 20 and 30.

Choose a point by its row number to add a one- or two-line X caption and an annotation for each series. A dot beside a point indicates saved labels in the preview. If the stroke font cannot show an en dash or middle dot, the dialog offers a punctuation substitution.

Choose **Back to data** to adjust values and **Resume bar preview…** to redraw with the same settings. Labels stay on their original rows. Check any numbers you typed into annotations. A value outside the fixed range blocks download until you adjust the range or the data. **Cancel** discards changes since the last **Back to data**. **Clear preview** removes the kept settings.

**Save style** downloads `bar-chart.style.json`. It keeps the axis settings, colours, grid, legend, point labels and punctuation choice. Save the live `.sbrd` separately for the data. The style file includes the text you typed into labels, so review it before sharing.

To resume later, open the live drawing, select the chart and choose **Data → Style bars… → Load style…**. The editor matches series and points by position. Use the same series order and number of points in each series. Check the labels if the values or row order changed. If the style does not fit the data or chart frame, the current preview stays intact.

The live chart keeps its standard appearance. Reopening a file, restoring a history snapshot, replacing a table or changing its shape clears the in-tab preview. You can reload a saved style for a matching table.

**Download chart** saves the preview as a separate `bar-chart.sbrd` drawing. The file contains the bars, axes and visible labels. It leaves out the dataset, the rest of the page and the source signature. The preview shows the file size and uses white paper if the source has a non-solid background. Your live chart stays editable. Choose **Cancel** when you finish downloading to return to it.

**Convert to shapes** replaces the chart with individually editable drawing objects. It keeps the original dataset for other charts and exports. The converted shapes no longer follow data changes and usually take more bytes. Use **Undo** to restore the chart in one step.
