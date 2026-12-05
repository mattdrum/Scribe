# E. App completeness (parallel with D / Phase 4)

This draft addresses observable application behavior from independent report F01–F04.
It does not change the SCRIBE wire format, extend V1, qualify installed clients,
or authorize a merge, a release, hardware, or transmission.

| Item | Acceptance |
|---|---|
| E1 / F02 | Read back the browser's SPICE download and check the decoded R/C topology, node identifiers, ground, references and numeric values. Unsupported topology has no enabled SPICE download. |
| E2 / F03 | Read back the browser's GPX download, validate it against GPX 1.1 and check the named, ordered route and coordinates. Unsupported fields or partial output must not be presented as complete. |
| E3 / F01 | Both implementations show the typed form's field labels and values, including wrapped and multiline fields, and give actionable feedback when a dictionary is missing or mismatched. |
| E4 / F04 | Both web surfaces navigate pages and page links; an edit/download/reopen retains all pages in order and their content. |

See the fixtures and semantic assertions for [SPICE and typed forms](../../conformance/app-completeness/), [GPX](../../conformance/app/F03-gpx.md) and [multipage](../../conformance/completeness/README-f04.md).
These synthetic, report-derived fixtures are independently reconstructed; the
report's separately delivered archive was not available. Do not confuse exact
preservation with evidence of readable display, working edit/export, or transmit.

## SPICE scope

The browser exports a single explicit decoded netlist containing supported
two-terminal elements with numeric values (R, C, L and supported DC sources).
It preserves explicit names and electrical ground, assigns stable identifiers
to anonymous nets and distinct nodes to unconnected terminals, and ignores
drawing-only choices such as rotation and hidden labels. No nets are inferred
from geometric crossings or wires. A wires-only scene, unsupported device/model,
nested schematic, or ambiguous/invalid netlist disables download instead of
returning a partial deck. The downloaded file represents the circuit, not a simulation testbench.
