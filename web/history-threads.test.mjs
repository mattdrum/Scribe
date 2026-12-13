import test from "node:test";
import assert from "node:assert/strict";
import { groupThreads } from "./history-threads.mjs";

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
