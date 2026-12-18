import { loadCore } from "./core.js";
import { preparePreview, PreviewLimitError } from "./file-preview.mjs";

self.onmessage = async ({ data }) => {
  self.onmessage = null;
  try {
    const response = preparePreview(await loadCore(data.module), data.input);
    const { doc, view, account } = response;
    self.postMessage(response, view ? [doc, view, account] : [doc]);
  } catch (error) {
    // Do not send document content or unbounded exception text back.
    self.postMessage({ error: error instanceof PreviewLimitError ? "limit" : "failed" });
  }
};
