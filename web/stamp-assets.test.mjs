import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { assetFiles, buildVersion } from "./stamp-assets.mjs";

test("precache and version use the same URL paths on every platform", t => {
  const dir = mkdtempSync(join(tmpdir(), "scribe-assets-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  mkdirSync(join(dir, "icons"));
  writeFileSync(join(dir, "icons", "icon-192.png"), "icon");
  writeFileSync(join(dir, "index.html"), "page");
  writeFileSync(join(dir, "sw.js"), "previous worker");
  writeFileSync(join(dir, "size.json"), "{}");
  const files = ["icons/icon-192.png", "index.html"];
  assert.deepEqual(assetFiles(dir), files);
  const hash = createHash("sha256").update(files[0]).update("icon").update(files[1]).update("page");
  assert.equal(buildVersion(dir).version, hash.digest("hex").slice(0, 12));
});
