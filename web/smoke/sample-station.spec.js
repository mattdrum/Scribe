import { test, expect } from "@playwright/test";
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { OP_GROUPS, MORE_GROUPS } from "../op-inserter.js";
import { planPaints, matchSolid, definedSlots, EXTRA_SLOT_FIRST } from "../document-colors.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const banned = [
  /\bN0SIM\b/,
  /\bK2QRP\b/,
  /\bRedford\b/,
  /\bTennessee\b/,
  /(^|[^A-Z])TN\b/,
  /\bFN42\b/,
  /\bHAIL PEA\b/,
  /\bGreene\b/,
  /\b3620000\b/,
  /\b-8272000\b/,
];
// Default payloads only — not comments, examples, or sample cards.
const payloadFiles = ["op-inserter.js"];

test("Add any command defaults use only the approved sample station", () => {
  for (const file of payloadFiles) {
    const text = readFileSync(join(root, file), "utf8");
    for (const pat of banned) {
      const hit = text.split(/\n/).map((line, i) => pat.test(line) && `${file}:${i + 1}: ${line.trim()}`).filter(Boolean);
      expect(hit, `banned ${pat} in ${file}`).toEqual([]);
    }
  }
});

test("Add any command lists every authorable op, and the count is honest", () => {
  const labels = [...OP_GROUPS, ...MORE_GROUPS].flatMap(([, rows]) => rows.map(r => r[0]));
  const first = new Set(labels.map(l => l.split(" ·")[0]));
  for (const name of ["IMAGE", "CHART", "MAPVIEW", "GEOPATH", "GEOMARK", "USE", "PUSH"]) {
    expect(first.has(name), name).toBeTruthy();
  }
  const system = ["END", "REQLIB", "XOP", "XOPM", "MOVE", "HASH", "SIG"];
  for (const name of system) expect(first.has(name), name).toBeFalsy();
  expect(labels.length).toBe(122);
  expect(first.size).toBe(122);
});

test("custom colours reuse a standard slot and otherwise start at 48", () => {
  const doc = { chunks: [{ type: "H", ops: [] }] };
  const plan = planPaints(doc);
  expect(plan.solid(0, 0, 0, 255)).toBe(1);
  expect(plan.ops()).toEqual([]);
  const paint = plan.solid(51, 102, 153, 255);
  expect(paint).toBe(EXTRA_SLOT_FIRST + 1);
  expect(plan.ops()[0]).toEqual(["COLOR", EXTRA_SLOT_FIRST, 51, 102, 153]);
  const again = planPaints({ chunks: [{ type: "H", ops: plan.ops() }] });
  expect(again.solid(51, 102, 153, 255)).toBe(paint);
  expect(again.ops()).toEqual([]);
});
