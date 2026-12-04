# Fictional example data

Use fictional station and contact details in samples, examples, previews,
templates, and documentation. The preview privacy test checks both tracked
paths and their contents in those areas, including generated assets and
conformance examples. It is not a general-purpose personal-data scanner;
review rendered previews and newly added example locations before publishing.

`app/core/tests/fuzz_regressions/` is explicitly outside that check. Its
historical captures reproduced decoder crashes or hangs that have since been
fixed. They remain byte-for-byte inputs to the regression suite, not examples
or documentation assets. Do not copy them into public-facing samples or
previews, or make individual allowlist entries to quiet the example scan.
