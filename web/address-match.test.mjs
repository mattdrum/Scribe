import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";
import { lookupCountry, matchesMe, parseCtyDat } from "../app/web/address-match.mjs";
import { saveStation, station } from "../app/web/station.mjs";

const bundled = readFileSync(new URL("../scribe/lib/cty.dat", import.meta.url), "utf8");
const me = { call: "K2XYZ", grid: "FN31pr", state: "CT" };
const usa = { country: "United States", continent: "NA", cqZone: 5 };
const canada = { country: "Canada", continent: "NA", cqZone: 5 };
beforeEach(() => parseCtyDat(bundled));

test("bundled country data resolves home and portable operating locations", () => {
  assert.deepEqual(lookupCountry(" k2xyz "), usa);
  assert.deepEqual(lookupCountry("K2XYZ/P"), usa);
  assert.deepEqual(lookupCountry("ve3/k2xyz/p"), canada);
  assert.deepEqual(lookupCountry("K2XYZ/VE3"), canada);
  assert.equal(lookupCountry(""), null);
  assert.equal(lookupCountry("QQ0/K2XYZ"), null);
});

test("exact calls precede the longest prefix and retain alias overrides", () => {
  parseCtyDat(`United States: 05: 08: NA: 0: 0: 0: K:
    K,K2(4)[8],W;
Canada: 05: 09: NA: 0: 0: 0: VE:
    VE,=K2XYZ(2),=W1AW/P;
Japan: 25: 45: AS: 0: 0: 0: JA:
    JA,JA1{OC};`);
  assert.deepEqual(lookupCountry("K2XYZ/P"), { ...canada, cqZone: 2 });
  assert.deepEqual(lookupCountry("K2XYZ1"), { ...usa, cqZone: 4 });
  assert.deepEqual(lookupCountry("W1AW/P"), canada);
  assert.deepEqual(lookupCountry("W1AW"), usa);
  assert.deepEqual(lookupCountry("JA1/W1AW"), { country: "Japan", continent: "OC", cqZone: 25 });
});

test("own callsign compares exactly after removing portable affixes on both sides", () => {
  for (const call of ["K2XYZ", "k2xyz/4", "VE3/K2XYZ", "VE3/K2XYZ/P"]) {
    assert.equal(matchesMe([{ call }], me), true, call);
    assert.equal(matchesMe([{ call: "K2XYZ/P" }], { call }), true, call);
  }
  for (const call of ["K2", "K2XY", "K2XYZ1", "VE3/W1AW"]) {
    assert.equal(matchesMe([{ call }], me), false, call);
  }
});

test("group membership and state come from the stored station profile", () => {
  const values = new Map();
  const storage = Object.getOwnPropertyDescriptor(globalThis, "localStorage");
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true, value: { getItem: key => values.get(key), setItem: (key, value) => values.set(key, value) },
  });
  try {
    saveStation({ ...me, groups: ["@ScribeNet", "EVERYONE"] });
    const saved = station();
    assert.equal(matchesMe([{ group: "SCRIBENET" }], saved), true);
    assert.equal(matchesMe([{ group: "SCRIBE" }], saved), false);
    assert.equal(matchesMe([{ group: "EVERYONE" }], saved), false);
    assert.equal(matchesMe([{ cq: "CT" }], saved), true);
  } finally {
    if (storage) Object.defineProperty(globalThis, "localStorage", storage);
    else delete globalThis.localStorage;
  }
});

test("any directed recipient suffices and general traffic alone never matches", () => {
  const general = [{ cq: null }, { everyone: true }, { group: "@Everyone" }, { cq: { raw: 255 } }];
  assert.equal(matchesMe(undefined, me), false);
  assert.equal(matchesMe([], me), false);
  assert.equal(matchesMe(general, me), false);
  assert.equal(matchesMe([...general, { call: "W1AW" }, { call: "K2XYZ" }], me), true);
});

test("CQ zone, continent, state and 2/4/6-character grids match independently", () => {
  for (const cq of ["Z5", "na", "CT"]) assert.equal(matchesMe([{ cq }], me), true, cq);
  for (const cq of ["Z4", "EU", "TN"]) assert.equal(matchesMe([{ cq }], me), false, cq);
  for (const cq_grid of ["fn", "FN31", "FN31PR"]) assert.equal(matchesMe([{ cq_grid }], me), true, cq_grid);
  for (const cq_grid of ["FM", "FN30", "FN31ps"]) assert.equal(matchesMe([{ cq_grid }], me), false, cq_grid);
  assert.equal(matchesMe([{ cq_grid: "FN31pr" }], { grid: "FN31" }), false);
  assert.equal(matchesMe([{ cq: "CT" }], { call: "K2XYZ" }), false);
});

test("CQ DX requires two known, different operating countries", () => {
  const dx = [{ cq: "DX" }];
  const sender = lookupCountry("W1AW");
  assert.equal(matchesMe(dx, me, sender), false);
  assert.equal(matchesMe(dx, me, lookupCountry("VE3/W1AW")), true);
  assert.equal(matchesMe(dx, { call: "VE3/K2XYZ" }, sender), true);
  assert.equal(matchesMe(dx, me, lookupCountry("")), false);
  assert.equal(matchesMe(dx, { call: "" }, sender), false);
  assert.equal(matchesMe(dx, {}, null), false);
});

test("CQ AS matches Asia and CQ US-AS matches American Samoa", () => {
  const asia = { call: "JA/K2XYZ" };
  const samoa = { call: "KH8/W1AW", state: "AS" };
  assert.equal(matchesMe([{ cq: "AS" }], asia), true);
  assert.equal(matchesMe([{ cq: "US-AS" }], asia), false);
  assert.equal(matchesMe([{ cq: "AS" }], samoa), false);
  assert.equal(matchesMe([{ cq: "US-AS" }], samoa), true);
});
