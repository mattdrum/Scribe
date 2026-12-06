import { generateKeyPairSync, sign } from "node:crypto";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";
import { blankDoc } from "../../app/web/editor-model.mjs";

const read = (path) => readFileSync(new URL(path, import.meta.url));
core.initSync({ module: read("../dist/pkg/scribe_preview_bg.wasm") });
export const decode = (bytes) => JSON.parse(core.decode_json(bytes));
export const frame = (bytes) => JSON.parse(core.receiver(bytes, 0));
const encode = (doc) => Buffer.from(core.encode(JSON.stringify(doc)));
const geometry = blankDoc(480, 300);
geometry.chunks[0].bg = 2;
geometry.chunks[1].ops = [
  [
    "M3_MESH",
    7,
    5,
    [
      [-50, -20, 0],
      [50, -20, 0],
      [0, 50, 8],
    ],
    [[0, 1, 2]],
  ],
  ["M3_DRAW", 7, [240, 150], 16, 3],
];
export const mesh = encode(geometry);
const signedDoc = structuredClone(geometry);
const { publicKey, privateKey } = generateKeyPairSync("ed25519");
const publicBytes = publicKey
  .export({ format: "der", type: "spki" })
  .subarray(-32);
signedDoc.chunks.push({
  type: "r",
  cmode: 0,
  ops: [
    [
      "SIG",
      1,
      "W1QTH",
      { $hex: publicBytes.toString("hex") },
      { $hex: sign(null, mesh.subarray(8), privateKey).toString("hex") },
    ],
  ],
});
export const signed = encode(signedDoc);
const symbols = blankDoc(480, 300);
symbols.chunks[0].bg = 2;
symbols.chunks.splice(1, 0, {
  type: "S",
  cmode: 0,
  ops: [
    [
      "SYMDEF",
      1,
      [
        ["MOVE", [-35, 0]],
        ["LINE", [35, 0]],
      ],
    ],
  ],
});
symbols.chunks[2].ops = [
  ["PUSH"],
  ["WIDTH", 1],
  ["USE", 1, [240, 150], 16],
  ["POP"],
];
export const symbol = encode(symbols);
export const received = Buffer.from(
  JSON.parse(read("../../conformance/security/template-crc-parity.json"))
    .vectors[0].hex,
  "hex",
);

// WP2 provisional vector “core header, absent checkbox” at 2c7a9104.
// This reader only inspects its revision byte.
const nextForm = structuredClone(geometry);
nextForm.chunks.push({
  type: "x",
  cmode: 0,
  ext_id: 68,
  data: { $hex: "0200010100" },
  ops: [],
});
export const newerForm = encode(nextForm);
