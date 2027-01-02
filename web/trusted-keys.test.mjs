import assert from "node:assert/strict";
import test from "node:test";
import {readKeys, saveKey, demoKey, normalizeCall} from "./trusted-keys.mjs";

test("pins survive reload, replacement and removal with normalized callsigns", () => {
  const data = new Map();
  const storage = {getItem: k => data.get(k), setItem: (k,v) => data.set(k,v)};
  const key = "AB".repeat(32), replacement = "23".repeat(32);
  assert.equal(normalizeCall("  w1ß  "), "W1ß");
  saveKey(" w1aw ", key, storage);
  assert.deepEqual(JSON.parse(data.get("scribe.trustedKeys.v1")), {W1AW:key.toLowerCase()});
  saveKey("w1aw", replacement, storage);
  assert.deepEqual({...readKeys(storage)}, {W1AW:replacement});
  for (const invalid of [demoKey, demoKey.toUpperCase(), "ff"]) {
    assert.throws(() => saveKey("W1AW", invalid, storage));
  }
  saveKey(" W1Aw", null, storage);
  assert.deepEqual({...readKeys(storage)}, {});
  storage.setItem("scribe.trustedKeys.v1", "{");
  assert.deepEqual({...readKeys(storage)}, {});
});

test("manually stored demo keys are excluded from saved station keys", () => {
  const station = "ab".repeat(32);
  const storage = {getItem: () => JSON.stringify({ONE:demoKey, TWO:demoKey.toUpperCase(), THREE:station})};
  assert.deepEqual({...readKeys(storage)}, {THREE:station});
});
