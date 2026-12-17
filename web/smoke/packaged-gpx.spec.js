import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { newDrawingDoc, appendOps } from "../model.js";
import { encode } from "./shared-editor-fixtures.js";
import { fileURLToPath } from "node:url";

const fixture = JSON.parse(readFileSync(new URL("../../conformance/app/f03-route.json", import.meta.url), "utf8"));
const checker = fileURLToPath(new URL("../../conformance/app/check_gpx.py", import.meta.url));

test.use({ serviceWorkers: "block" });

test("packaged GPX download contains ordered routes and schema-valid geometry", async ({ page }) => {
  await page.goto("http://127.0.0.1:4187/");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const exporter = page.getByRole("button", { name: "GPX geometry only" });
  await expect(exporter).toBeHidden();
  await expect(page.locator("#gpx")).toBeDisabled();
  await page.locator("#file").setInputFiles({
    name: "f03-route.sbrd", mimeType: "application/vnd.scribe", buffer: Buffer.from(fixture.hex, "hex"),
  });
  await expect(exporter).toBeEnabled();
  const [file] = await Promise.all([page.waitForEvent("download"), exporter.click()]);
  expect(file.suggestedFilename()).toMatch(/\.gpx$/);
  const schema = process.env.GPX11_XSD ? ["--schema", process.env.GPX11_XSD] : [];
  execFileSync(process.env.SCRIBE_PYTHON || "python3", [checker, await file.path(), ...schema], { stdio: "pipe" });
});

test("editor Path and Pin drawings enable a GPX download without separate GPS records", async ({ page }) => {
  const doc = newDrawingDoc(360, 240);
  appendOps(doc, [
    ["MAPVIEW", [10, 10], 340, 220, 4300000, -7400000, 4100000, -7100000, 0, 1],
    ["PUSH"], ["STROKE", 5], ["GEOPATH", 0, [0, [[4200000, -7300000], [4200010, -7299980], [4200030, -7299960]]]], ["POP"],
    ["PUSH"], ["TSIZE", 12], ["GEOMARK", 4200000, -7300000, 0, "Start & check"], ["POP"],
    ["PUSH"], ["TSIZE", 12], ["GEOMARK", 4200030, -7299960, 0, "End"], ["POP"],
  ]);
  await page.goto("http://127.0.0.1:4187/");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.locator("#file").setInputFiles({ name: "drawn.sbrd", mimeType: "application/vnd.scribe", buffer: encode(doc) });
  const exporter = page.getByRole("button", { name: "GPX geometry only" });
  await expect(exporter).toBeEnabled();
  const [file] = await Promise.all([page.waitForEvent("download"), exporter.click()]);
  const xml = readFileSync(await file.path(), "utf8");
  const geometry = await page.evaluate(text => {
    const gpx = new DOMParser().parseFromString(text, "application/xml");
    return {
      names: [...gpx.querySelectorAll("wpt name")].map(el => el.textContent),
      track: [...gpx.querySelectorAll("trk > trkseg > trkpt")].map(el => [el.getAttribute("lat"), el.getAttribute("lon")]),
    };
  }, xml);
  expect(geometry.names).toEqual(["Start & check", "End"]);
  expect(geometry.track).toEqual([["42.00000", "-73.00000"], ["42.00010", "-72.99980"], ["42.00030", "-72.99960"]]);
});
