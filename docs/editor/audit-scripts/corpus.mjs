// Run from the repository root after building web/dist.
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { blankDoc } from "../../../web/model.js";
import { codecs } from "./codecs.mjs";

const json = (path) => JSON.parse(readFileSync(path, "utf8"));
const tracked = process.env.SCRIBE_TRACKED_FILES
  ? readFileSync(process.env.SCRIBE_TRACKED_FILES, "utf8")
  : execFileSync("git", ["ls-files", "-z", "*.sbrd"], { encoding: "utf8" });
export function* corpus() {
  for (const path of tracked.split("\0").filter(Boolean)) {
    yield { path, bytes: readFileSync(path) };
  }
  // These fields are complete file- or stream-form receipts. Other hex fields
  // in the same manifests are digests, preimages or individual operands.
  for (const [path, key] of [
    ["spec/vectors/vectors.json", "hex"],
    ["spec/vectors/alpha-scopes.json", "hex"],
    ["conformance/app-completeness/spice.json", "hex"],
    ["conformance/app-completeness/typed-form.json", "file_hex"],
    ["conformance/security/reference-parity.json", "hex"],
    ["conformance/security/template-crc-parity.json", "hex"],
    ["conformance/security/identity-kat.json", "stream_hex"],
    ["conformance/security/receive-admission.json", "wire_hex"],
    ["conformance/security/table-admission.json", "wire_hex"],
    ["conformance/security/nested-width.json", "wire_hex"],
  ]) {
    const data = json(path);
    for (const [i, row] of (data.vectors || data).entries()) {
      if (typeof row[key] !== "string") throw Error(path + " missing " + key);
      yield { path: path + "#" + i, bytes: Buffer.from(row[key], "hex") };
    }
  }
  const transport = "scribe/scribe/transport/data/";
  for (const name of readdirSync(transport)
    .filter((n) => n.endsWith(".bin"))
    .sort()) {
    yield { path: transport + name, bytes: readFileSync(transport + name) };
  }
  for (const [path, rows] of [
    ["conformance/app/f03-route.json", (d) => [d.hex]],
    ["conformance/security/form-field-scope.json", (d) => d],
    [
      "research/phase3/drawing/vectors.json",
      (d) => Object.values(d).map((v) => v.native_file_hex || v.valid_file_hex),
    ],
  ]) {
    for (const [i, hex] of rows(json(path)).entries()) {
      if (typeof hex !== "string") throw Error("Missing full receipt in " + path);
      yield { path: path + "#" + i, bytes: Buffer.from(hex, "hex") };
    }
  }
  const partial = "scribe/scribe/transport/results/partial_demo/map_chunk100.bin";
  yield { path: partial, bytes: readFileSync(partial) };
  for (const [path, id, rows, keys] of [
    ["spec/equipment/vectors.json", 65, null, ["payload_hex"]],
    ["spec/starter/vectors.json", 67, "tplref", ["payload_hex"]],
    ["spec/library/short-tag-vectors.json", 67, null, ["payload_hex"]],
    ["spec/library/compact-vectors.json", 67, null, ["ordinary", "compact"]],
    ["spec/library/keyed-wire-vectors.json", 67, null, ["slots_hex"]],
    ["spec/starter/vectors.json", 67, "slots", ["encoded_hex"]],
  ]) {
    const manifest = json(path);
    for (const [i, item] of (rows ? manifest[rows] : manifest).entries()) {
      for (const key of keys) {
        const doc = blankDoc();
        doc.chunks.push({
          type: "x",
          ext_id: id,
          data: {
            $hex:
              (["ordinary", "compact", "slots_hex", "encoded_hex"].includes(key) ? "0805" : "") + item[key],
          },
          cmode: 0,
        });
        yield { path: path + "#" + i + "." + key, bytes: codecs.Pages.encode(doc) };
      }
    }
  }
  for (const [i, row] of json("spec/library/short-tag-vectors.json").entries()) {
    for (const [kind, hex] of Object.entries(row.candidates)) {
      const d = blankDoc();
      d.chunks.push({ type: "x", ext_id: 67, data: { $hex: "0805" + hex }, cmode: 0 });
      yield {
        path: "spec/library/short-tag-vectors.json#" + i + "." + kind,
        bytes: codecs.Pages.encode(d),
      };
    }
  }
}
