import { pickLook } from "./picker-helper.mjs";
import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

test.use({ serviceWorkers: "block" });

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", send: "file" }));
    Object.defineProperty(navigator, "canShare", { value: () => false });
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await pickLook(page, { template: 5 });
});

async function chooseQr(page) {
  await page.getByRole("button", { name: "Send as…" }).click();
  await page.getByRole("menuitem", { name: "QR code" }).click();
}

test("File default and one-time QR send the same QSO card with header From, which the scanner opens", async ({ page }) => {
  await page.getByLabel("Contact callsign").fill("W1AW");
  const name = await page.locator("#filename").inputValue();
  const next = page.waitForEvent("download");
  await page.locator("#send-card").click();
  const download = await next;
  expect(download.suggestedFilename()).toBe(name + ".sbrd");
  const bytes = [...await readFile(await download.path())];
  expect(bytes.slice(0, 8)).toEqual([137, 83, 67, 82, 66, 13, 10, 26]);
  const sender = await page.evaluate(async data => {
    const api = await (await import("/core.js")).loadCore();
    const { chunks, msg } = JSON.parse(api.decode_json(Uint8Array.from(data)));
    const author = chunks.filter(c => c.type === "r").flatMap(c => c.ops)
      .filter(op => op[0] === "META").flatMap(op => op[1]).filter(([key]) => key === 3);
    return { from: msg.from, author };
  }, bytes);
  expect(sender).toEqual({ from: "K2XYZ", author: [] });

  await chooseQr(page);
  const dialog = page.getByRole("dialog", { name: "QR code", exact: true });
  await expect(dialog).toBeVisible();
  const result = await dialog.locator("canvas").evaluate(code => {
    const frame = document.createElement("canvas");
    frame.width = code.width;
    frame.height = code.height;
    const ctx = frame.getContext("2d");
    ctx.drawImage(code, 0, 0);
    const image = ctx.getImageData(0, 0, frame.width, frame.height);
    const decoded = window.jsQR(image.data, image.width, image.height);
    // Feed the actual rendered symbol back into the live scanner without camera hardware.
    navigator.mediaDevices.getUserMedia = async constraints => {
      window.scanConstraints = constraints;
      const stream = frame.captureStream(10);
      window.scanTrack = stream.getVideoTracks()[0];
      const timer = setInterval(() => {
        if (window.scanTrack.readyState === "ended") clearInterval(timer);
        else ctx.putImageData(image, 0, 0);
      }, 100);
      return stream;
    };
    return { bytes: decoded.binaryData, modes: decoded.chunks.map(chunk => chunk.type) };
  });
  expect(result).toEqual({ bytes, modes: ["byte"] });
  await dialog.getByRole("button", { name: "Close" }).click();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("scribe.station.v1")).send)).toBe("file");

  await page.getByRole("button", { name: "Customize" }).click();
  await page.locator("#menubar summary").getByText("File", { exact: true }).click();
  const opening = page.waitForEvent("worker", {
    predicate: worker => new URL(worker.url()).pathname.endsWith("/file-preview-worker.mjs"),
  });
  await page.getByRole("button", { name: "Scan QR code" }).click();
  // Sending the contact didn't save the design opened by Customize.
  await expect(page.locator("#replace-dialog")).toBeVisible();
  await page.locator("#replace-discard").click();
  await opening;
  await expect(page.locator("#history-cards li")).toHaveCount(1);
  await expect.poll(() => page.evaluate(() => window.scanTrack?.readyState)).toBe("ended");
  await expect(page.locator("#name")).toHaveText(/^(qr\.sbrd|Minimal QSL.*)$/);
  await expect(page.locator("#scan-dialog")).toBeHidden();
  expect(await page.evaluate(() => window.scanConstraints.video.facingMode)).toBe("environment");
  expect(await page.evaluate(() => window.scanTrack.readyState)).toBe("ended");
  const reopened = page.waitForEvent("download");
  await page.locator("#save").click();
  expect([...await readFile(await (await reopened).path())]).toEqual(bytes);
});

test("QR refuses an empty required field before opening the dialog", async ({ page }) => {
  const contact = page.getByLabel("Contact callsign");
  await contact.fill("W1AW");
  await contact.clear();
  await chooseQr(page);
  await expect(contact).toBeFocused();
  await expect(contact).toHaveAttribute("aria-invalid", "true");
  await expect(page.locator("#qr-dialog")).toBeHidden();
});

test("a card above both transport limits can still be sent by File", async ({ page }) => {
  await expect(page.locator("#bytes")).toContainText(" · QR max 2.9 KB");
  const bytes = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.blank(240, 240));
    doc.chunks[1].ops = Array.from({ length: 2000 }, (_, i) => ["MOVE", [i % 240, 0]]);
    return [...api.encode(JSON.stringify(doc))];
  });
  await page.locator("#file").setInputFiles({
    name: "large.sbrd", mimeType: "application/octet-stream", buffer: Buffer.from(bytes),
  });
  await expect(page.locator("#name")).toHaveText("large.sbrd");
  await expect(page.locator("#send-card")).toBeEnabled();
  await page.getByRole("button", { name: "Send as…" }).click();
  const qr = page.locator('#send-menu [data-send="qr"]');
  await expect(qr).toBeDisabled();
  await expect(qr).toHaveAttribute("title", "Too large for one QR code");
  await expect(page.getByRole("menuitem", { name: "Audio" })).toBeDisabled();
  const download = page.waitForEvent("download");
  await page.getByRole("menuitem", { name: "File" }).click();
  const file = await readFile(await (await download).path());
  const prefixBytes = file.subarray(1, 5).toString() === "SCRB" ? 0 : 8;
  await expect(qr).toHaveText(`QR: ${((file.length + prefixBytes) / 1024).toFixed(1)} KB of 2.9 KB max`);
  await pickLook(page, { template: 5 });
  await expect(qr).toBeEnabled();
  await expect(qr).toHaveText("QR code");
});

test("the published schematic QR carries the downloadable sample bytes", async ({ page }) => {
  const root = new URL("../../scribe/samples/", import.meta.url);
  const png = await readFile(new URL("qr/qrp_schematic_M.png", root));
  const sample = await readFile(new URL("schematic/qrp_tx_schem_netlist.sbrd", root));
  const bytes = await page.evaluate(async data => {
    const image = new Image();
    image.src = "data:image/png;base64," + data;
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = image.width;
    canvas.height = image.height;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(image, 0, 0);
    const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
    return window.jsQR(pixels.data, pixels.width, pixels.height)?.binaryData;
  }, png.toString("base64"));
  expect(bytes).toEqual([...sample]);
});
