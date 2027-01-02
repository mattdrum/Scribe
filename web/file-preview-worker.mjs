import { readCardBundle } from "./card-bundle.mjs";
import { libraryMeta } from "./card-metadata.mjs";
import { loadCore } from "./core.js";
import { preparePreview, PreviewLimitError } from "./file-preview.mjs";

async function prepareBundle(core, input) {
  const { bundleDesign } = await import("./editor-session.mjs");
  const archive = await readCardBundle(input).catch(() => null);
  if (!archive) return { error: "bundle" };
  const { card, meta } = archive;
  const design = bundleDesign(core, card);
  return preparePreview(core, design, {
    ...libraryMeta(meta),
    shared_by: typeof meta.shared_by === "string" ? meta.shared_by : "",
  });
}

self.onmessage = async ({ data }) => {
  self.onmessage = null;
  try {
    const core = await loadCore(data.module);
    core.set_trusted_keys(data.trustedKeys);
    const response = data.bundle
      ? await prepareBundle(core, data.input)
      : preparePreview(core, data.input);
    const buffers = Object.values(response).filter(value => value instanceof ArrayBuffer);
    self.postMessage(response, buffers);
  } catch (error) {
    // Do not send document content or unbounded exception text back.
    self.postMessage({ error: error instanceof PreviewLimitError ? "limit" : "failed" });
  }
};
