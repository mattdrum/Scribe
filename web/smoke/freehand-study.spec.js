import { test, expect } from "@playwright/test";
import { pickTool, pickMarker, openFreehandStudy } from "./tool-helper.mjs";
import { readFileSync } from "node:fs";
import { decode } from "./shared-editor-fixtures.js";

for (const packaged of [false, true]) {
  const host = packaged ? "packaged editor" : "Pages";
  test(
    host +
      " saves exact tools, accepts a bounded curve and undoes an optional snap",
    async ({ page }) => {
      await page.goto(packaged ? "http://127.0.0.1:4187/" : "/");
      if (!packaged)
        await expect(page.locator("#bytes")).toContainText("bytes");
      await page.locator(packaged ? "#newdoc" : "#new").click();
      const surface = page
        .locator(packaged ? "#viewport svg" : "#picture svg.recv")
        .first();
      const tools = page.locator(packaged ? "#tool-row" : "#tools");
      async function drag() {
        await surface.scrollIntoViewIfNeeded();
        const b = await surface.boundingBox();
        const at = (x, y) => [b.x + b.width * x, b.y + b.height * y];
        await page.mouse.move(...at(0.28, 0.32));
        await page.mouse.down();
        await page.mouse.move(...at(0.69, 0.57), { steps: 5 });
        await page.mouse.up();
        return at;
      }
      async function saved() {
        const pending = page.waitForEvent("download");
        await page.locator(packaged ? "#save" : "#export").click();
        return readFileSync(await (await pending).path());
      }
      const ops = (bytes) => decode(bytes).chunks.flatMap((c) => c.ops || []);
      if (packaged) await tools.locator('[data-tool="circle"]').click(); else await pickTool(page, "circle");
      await drag();
      if (packaged) await tools.locator('[data-tool="arrow"]').click(); else {
        await page.keyboard.press("Escape");
        await page.keyboard.press("Escape");
        await pickTool(page, "arrow");
      }
      if (packaged) await page.locator("#arrow-head").selectOption("double");
      else {
        await pickMarker(page, "start", 1);
        await pickMarker(page, "end", 1);
      }
      await page.locator("#arrow-curved").check();
      const at = await drag();
      await page.mouse.click(...at(0.45, 0.2));
      if (packaged) {
        await tools.locator('[data-tool="icon"]').click();
        await page.locator("#symbol-pick").selectOption("529");
        await page.locator("#symbol-size").fill("24");
        await page.locator("#symbol-angle").fill("90");
        await surface.click();
      }
      const before = await saved();
      expect(ops(before)).toEqual(
        expect.arrayContaining([
          packaged ? ["MARKERS", 1, 1, 14] : ["LSTYLE", 16320],
          ["P_QUAD", [expect.any(Array), expect.any(Array)]],
          ["CIRCLE", expect.any(Array), expect.any(Number)],
        ]),
      );
      if (!packaged) {
        expect(decode(before).canvas.ops).toContainEqual(["SSTYLE", 1, { markers: { start_type: 1, end_type: 1, mflags: 0 } }]);
        expect(ops(before).some(op => op[0] === "MARKERS")).toBe(false);
      }
      if (packaged)
        expect(ops(before)).toEqual(
          expect.arrayContaining([
            ["USE", 529, [0, 0], 24],
            ["ROTATE", 256],
          ]),
        );

      const field = (key) => page.locator('[data-k="' + key + '"]');
      await openFreehandStudy(page);
      await expect(field("snap")).not.toBeChecked();
      await field("example").selectOption("2");
      await expect(field("metrics")).toContainText("max error");
      await expect(field("shape")).toBeHidden();
      await field("snap").check();
      await expect(field("shape")).toBeVisible();
      await field("shape").click();
      await expect(field("metrics")).toContainText("Accepted");
      await field("undo").click();
      await field("close").click();
      expect(await saved()).toEqual(before);

      await openFreehandStudy(page);
      await field("example").selectOption("4");
      await field("keep").click();
      await expect(field("metrics")).toContainText("Accepted");
      await field("close").click();
      const after = ops(await saved());
      expect(
        after.some((op) =>
          ["P_BSPLINE_CL", "P_CUBICS", "P_SCUBICS"].includes(op[0]),
        ),
      ).toBe(true);
      expect(after).toContainEqual(["P_END", 7]);
      expect(after.some((op) => op[0] === "P_LINES")).toBe(false);
    },
  );
}

test("the benchmark can save its offline result through the Android document picker", async ({
  browser,
}) => {
  const context = await browser.newContext({
    userAgent: "Mozilla/5.0 (Linux; Android 14) Mobile",
  });
  try {
    await context.addInitScript(() => {
      window.__TAURI_INTERNALS__ = {
        invoke: async (cmd, args) => {
          if (cmd === "save_android_document") {
            window.benchmarkFile = args;
            return true;
          }
          return null;
        },
      };
    });
    const page = await context.newPage();
    await page.goto("http://127.0.0.1:4187/");
    await page.locator("#newdoc").click();
    await openFreehandStudy(page);
    await page.getByText("Phone benchmark", { exact: true }).click();
    await page.getByRole("button", { name: "Run benchmark" }).click();
    await expect(page.locator('[data-k="progress"]')).toContainText(
      "Complete",
      { timeout: 30000 },
    );
    await page.getByRole("button", { name: "Save benchmark JSON" }).click();
    const file = await page.evaluate(() => window.benchmarkFile);
    expect(file.name).toBe("freehand-benchmark.json");
    const report = JSON.parse(Buffer.from(file.bytes, "base64").toString());
    expect(report.strokes).toHaveLength(10);
    const human = report.gestures.filter((row) => row.human);
    expect(human).toHaveLength(42);
    expect(human.filter((row) => row.offered === row.expected)).toHaveLength(
      17,
    );
    expect(
      human.filter((row) => row.offered && row.offered !== row.expected),
    ).toEqual([]);
    expect(
      human.filter(
        (row) => ["Radio", "Tent"].includes(row.expected) && row.offered,
      ),
    ).toEqual([]);
    expect(report.strokes.every((row) => row.bound <= report.tolerance)).toBe(
      true,
    );
  } finally {
    await context.close();
  }
});

test("a bucket tracing keeps the outer ring and its hole in the saved even-odd path", async () => {
  const { traceRegion } = await import("../../app/web/freehand/bucket.mjs");
  const { fitStroke, wrap } = await import("../../app/web/freehand/fit.mjs");
  const { strokeDoc } = await import("../../app/web/freehand/bench.mjs");
  const { encode } = await import("../dist/pkg/scribe_preview.js");
  const image = {
    width: 21,
    height: 21,
    data: new Uint8ClampedArray(21 * 21 * 4),
  };
  for (let y = 2; y < 19; y++)
    for (let x = 2; x < 19; x++) {
      if (x >= 7 && x < 14 && y >= 7 && y < 14) continue;
      image.data[4 * (y * 21 + x) + 3] = 255;
    }
  const rings = traceRegion(image, 4, 4);
  expect(rings).toHaveLength(2);
  const wire = (ops) => encode(JSON.stringify(strokeDoc(ops)));
  const paths = rings.map((ring) => {
    expect(ring[0]).toEqual(ring.at(-1));
    const fit = fitStroke(ring, {
      closed: true,
      tolerance: 1,
      size: (ops) => wire(ops).length,
    });
    expect(fit.best.bound).toBeLessThanOrEqual(1);
    return fit.best.ops;
  });
  const file = decode(wire(wrap(paths, true)));
  expect(file.chunks[0].ops.filter((op) => op[0] === "P_MOVE")).toHaveLength(2);
  expect(file.chunks[0].ops).toContainEqual(["P_END", 7]);
});

test("X geometry requires two strokes crossing away from their endpoints", async () => {
  const { recognize } = await import("../../app/web/freehand/recognize.mjs");
  const crossing = recognize([
    [
      [0, 0],
      [100, 110],
    ],
    [
      [10, 75],
      [70, 15],
    ],
  ]);
  expect(crossing.offered).toBe(true);
  expect(crossing.label).toBe("X");
  expect(crossing.ops.filter((op) => op[0] === "LINE")).toHaveLength(2);
  for (const second of [
    [
      [110, 0],
      [200, 100],
    ],
    [
      [90, 100],
      [150, 30],
    ],
  ])
    expect(
      recognize([
        [
          [0, 0],
          [90, 100],
        ],
        second,
      ])?.offered,
    ).toBeFalsy();
});
