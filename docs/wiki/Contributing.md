# Contributing

Start with the [roadmap](../../ROADMAP.md) and the [ADR index](../adr/README.md). Keep documentation improvements separate from format changes.

For a proposed wire change, explain the use case and existing alternatives, then identify exact byte layouts, defaults, limits, unknown-value handling and a readable fallback. Reserve or allocate IDs in the [registry](../../spec/registry.md) only after approval. Include a short ADR, byte-level valid and invalid conformance vectors, and a release-notes line. Show before/after byte costs and keep the same-input slots-only gate green. For behavior that is not implemented or not tested across runtimes, say so.

Work from main on a separate branch and open a draft PR. Include the tested revision, checks run and anything skipped. Use fictional data in docs, demos and newly authored samples. Don't publish vulnerability details, personal captures or reproduction files in public issues; report suspected vulnerabilities privately to the maintainer.

See [Format reference](Format-Reference.md) for the canonical technical sources.
