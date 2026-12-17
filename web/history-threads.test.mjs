import test from "node:test";
import assert from "node:assert/strict";
import { groupThreads, matchingReceipts } from "./history-threads.mjs";

test("follows a reply chain with parents later in the input", () => {
  const first = { id: "a", at: 1, toMe: false };
  const second = { id: "b", at: 2, toMe: true, reply: "a" };
  const third = { id: "c", at: 3, toMe: false, reply: "b" };
  assert.deepEqual(groupThreads([third, first, second]), [
    { rootId: "a", items: [first, second, third], toMe: true, latestAt: 3 },
  ]);
});

test("uses an explicit root even when the root entry is absent", () => {
  const entry = { id: "a", at: 1, toMe: false, root: "root" };
  assert.deepEqual(groupThreads([entry]), [
    { rootId: "root", items: [entry], toMe: false, latestAt: 1 },
  ]);
});

test("falls back to the entry ID when a reply parent is missing", () => {
  const entry = { id: "a", at: 1, toMe: false, reply: "missing" };
  assert.deepEqual(groupThreads([entry]), [
    { rootId: "a", items: [entry], toMe: false, latestAt: 1 },
  ]);
});

test("gives each entry in a reply cycle its own thread", () => {
  const a = { id: "a", at: 1, toMe: false, reply: "b" };
  const b = { id: "b", at: 2, toMe: false, reply: "a" };
  assert.deepEqual(groupThreads([a, b]), [
    { rootId: "b", items: [b], toMe: false, latestAt: 2 },
    { rootId: "a", items: [a], toMe: false, latestAt: 1 },
  ]);
});

test("toMeOnly keeps entire matching threads", () => {
  const first = { id: "a", at: 1, toMe: true };
  const reply = { id: "b", at: 2, toMe: false, reply: "a" };
  const other = { id: "c", at: 3, toMe: false };
  assert.deepEqual(groupThreads([first, reply, other], { toMeOnly: true }), [
    { rootId: "a", items: [first, reply], toMe: true, latestAt: 2 },
  ]);
});

test("orders threads by latest time and preserves input order for item ties", () => {
  const root = { id: "a", at: 1, toMe: false };
  const b = { id: "b", at: 4, toMe: false, root: "a" };
  const c = { id: "c", at: 4, toMe: false, root: "a" };
  const other = { id: "d", at: 3, toMe: true };
  assert.deepEqual(groupThreads([other, c, b, root]), [
    { rootId: "a", items: [root, c, b], toMe: false, latestAt: 4 },
    { rootId: "d", items: [other], toMe: true, latestAt: 3 },
  ]);
});

test("To me filtering preserves tied arrivals and keeps the context of a marked reply", () => {
  const entries = [
    {id: "general", at: 8, toMe: false},
    {id: "grid", at: 7, toMe: true},
    {id: "reply", at: 7, reply: "parent", toMe: true},
    {id: "parent", at: 3, toMe: false},
    {id: "direct", at: 1, toMe: true},
  ];
  const all = groupThreads(entries);
  assert.deepEqual(all.map(thread => thread.rootId), ["general", "grid", "parent", "direct"]);
  const filtered = groupThreads(entries, {toMeOnly: true});
  assert.deepEqual(filtered, all.slice(1));
  assert.deepEqual(filtered[1].items, [entries[3], entries[2]]);
  assert.deepEqual(groupThreads(entries), all);
});

test("the receive list filters thread membership without moving interleaved cards", () => {
  const root = {toMe: false, refs: {digest: "abcd1234".padEnd(64, "0")}};
  const other = {toMe: true, refs: null};
  const general = {toMe: false, refs: null};
  for (const length of [8, 10, 12, 16]) {
    const reply = {toMe: true, refs: {digest: "1234abcd".padEnd(64, "0"),
      reply: {target: root.refs.digest.slice(0, length)}}};
    const arrivals = [general, reply, other, root];
    assert.deepEqual(matchingReceipts(arrivals), [reply, other, root]);
    assert.deepEqual(arrivals, [general, reply, other, root]);
  }
});
