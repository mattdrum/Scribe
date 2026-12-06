import { test, expect } from "@playwright/test";

const app = "http://127.0.0.1:4187/";
const android = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36";
const notes = "Fictional relay café\n第二行 stays\nLast line";
const edited = "Edited fictional line\nStill café";

async function androidApp(browser) {
  const page = await browser.newPage({
    userAgent: android, viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true,
  });
  const writes = [];
  await page.exposeFunction("androidCommand", (name, args) => {
    if (name === "desktop_workspace") return false;
    if (name === "save_android_document") { writes.push(args); return true; }
    return null;
  });
  await page.addInitScript(() => {
    window.__TAURI_INTERNALS__ = { invoke: (...args) => window.androidCommand(...args) };
  });
  return { page, writes };
}

function savedDocument(write) {
  return JSON.parse(Buffer.from(write.bytes, "base64").toString("utf8"));
}

test("Android saves an editable response through the document provider and restores that version", async ({ browser }) => {
  test.setTimeout(120000);
  const { page, writes } = await androidApp(browser);
  try {
    await page.goto(app + "custom-forms.html");
    await page.getByRole("button", { name: "Edit sample design" }).tap();
    await page.getByLabel("Form title").fill("Harbor Watch");
    await page.getByRole("button", { name: "Save to library" }).tap();
    await expect(page.getByRole("status")).toContainText("Design saved");
    const versionA = (await page.getByRole("button", { name: /Harbor Watch ·/ }).textContent()).split("·")[1].trim();
    await page.getByRole("button", { name: /Harbor Watch ·/ }).tap();
    await page.getByRole("button", { name: "Add field" }).tap();
    const extra = page.getByRole("group", { name: "Field 6", exact: true });
    await extra.getByLabel("Field key").fill("dispatch");
    await extra.getByLabel("Field label").fill("Dispatch log");
    await page.getByRole("button", { name: "Save to library" }).tap();
    await expect(page.getByRole("status")).toContainText("Design saved");
    await expect(page.getByRole("button", { name: /Harbor Watch ·/ })).toHaveCount(2);

    const row = page.locator("#library li").filter({ hasText: versionA });
    await row.getByRole("button", { name: "Fill Harbor Watch" }).tap();
    await expect(page.getByRole("group", { name: "Exercise notes" })).toBeVisible();
    await expect(page.getByRole("group", { name: "Dispatch log" })).toHaveCount(0);
    await page.getByRole("group", { name: "Ready to relay? (required)" }).getByRole("radio", { name: "No", exact: true }).check();
    const resources = page.getByRole("group", { name: "Resources available" });
    await resources.getByLabel("Battery").check();
    await resources.getByLabel("Spare antenna").check();
    await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("south");
    const relay = page.getByRole("group", { name: "Relay point" });
    await relay.getByRole("combobox").selectOption("#other");
    await relay.getByLabel("Written answer").fill("Café 水");
    await page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox").fill(notes);
    await page.getByRole("button", { name: "Save editable response" }).tap();
    await expect(page.getByRole("status")).toContainText("Editable response saved");
    expect(writes[0].mime).toBe("application/json");
    expect(writes[0].name).toBe(`scribe-response-${versionA}.json`);
    const original = savedDocument(writes[0]);
    expect(original.schemaHash.startsWith(versionA)).toBe(true);
    expect(original.answers).toEqual({
      ready: false, resources: ["battery", "antenna"], sector: "south",
      station: { text: "Café 水" }, notes,
    });
    expect(original.schema.fields.some(field => field.label === "Dispatch log")).toBe(false);

    async function openBytes(name, buffer, mime = "application/octet-stream") {
      await page.goto(app);
      await expect(page.getByRole("button", { name: "Open file", exact: true }).filter({ visible: true }).first()).toBeEnabled();
      await page.locator("#file").setInputFiles({ name, mimeType: mime, buffer });
    }
    await openBytes(writes[0].name, Buffer.from(writes[0].bytes, "base64"));
    await expect(page).toHaveURL(/custom-forms\.html\?open=device/);
    await expect(page.getByRole("status")).toContainText("wasn’t added to the library");
    await expect(page.locator("#form-version")).toContainText(versionA);
    await expect(page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox")).toHaveValue(notes);
    await expect(page.getByRole("group", { name: "Resources available" }).getByLabel("Battery")).toBeChecked();
    await expect(page.getByRole("group", { name: "Resources available" }).getByLabel("Spare antenna")).toBeChecked();
    await expect(page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox")).toHaveValue("south");
    await expect(page.getByLabel("Written answer")).toHaveValue("Café 水");
    await expect(page.getByRole("radio", { name: "No", exact: true })).toBeChecked();
    await expect(page.getByRole("group", { name: "Dispatch log" })).toHaveCount(0);

    await page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox").fill(edited);
    await page.getByRole("group", { name: "Resources available" }).getByLabel("Battery").uncheck();
    await page.getByRole("button", { name: "Save editable response" }).tap();
    await expect(page.getByRole("status")).toContainText("Editable response saved");
    await openBytes(writes[1].name, Buffer.from(writes[1].bytes, "base64"));
    await expect(page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox")).toHaveValue(edited);
    await expect(page.getByRole("group", { name: "Resources available" }).getByLabel("Battery")).not.toBeChecked();
    await expect(page.getByRole("group", { name: "Resources available" }).getByLabel("Spare antenna")).toBeChecked();
    await expect(page.locator("#form-version")).toContainText(versionA);

    const library = await page.evaluate(() => JSON.parse(localStorage.getItem("scribe.local-custom-forms.v1")));
    const other = library.find(row => row.hash !== original.schemaHash);
    const mismatched = { ...original, schemaHash: other.hash };
    await openBytes("mismatched.json", Buffer.from(JSON.stringify(mismatched)));
    await expect(page.locator("#app-error")).toContainText("does not match the saved version");
    await expect(page).not.toHaveURL(/custom-forms/);
    await expect(page.getByRole("group", { name: "Dispatch log" })).toHaveCount(0);
    await expect(page.locator("#answer-fields")).toHaveCount(0);
    await openBytes("unknown.json", Buffer.from(JSON.stringify({ ...original, version: 2 })));
    await expect(page.locator("#app-error")).toContainText("Unsupported local form file");
    await expect(page.locator("#answer-fields")).toHaveCount(0);
    expect(other.hash).not.toBe(original.schemaHash);

    await openBytes(writes[1].name, Buffer.from(writes[1].bytes, "base64"));
    await page.getByRole("button", { name: "Review & send" }).tap();
    await expect(page.getByRole("link", { name: "View document" })).toBeVisible();
    await page.getByRole("link", { name: "View document" }).tap();
    await expect(page.locator("#viewport svg")).toBeVisible();
    await page.getByRole("button", { name: "Save .sbrd", exact: true }).tap();
    await expect(page.locator("#file-save-result")).toContainText("Saved ");
    const drawing = writes.at(-1);
    expect(drawing.mime).toBeUndefined();
    const drawingBytes = Buffer.from(drawing.bytes, "base64");
    expect(drawingBytes.subarray(0, 8)).toEqual(Buffer.from([0x89, 0x53, 0x43, 0x52, 0x42, 0x0d, 0x0a, 0x1a]));
    expect(drawingBytes[0]).not.toBe(0x7b);
    await page.locator("#file").setInputFiles({
      name: drawing.name, mimeType: "application/octet-stream", buffer: drawingBytes,
    });
    await expect(page.locator("#viewport svg")).toBeVisible();
    await expect(page.locator("#answer-fields")).toHaveCount(0);
    await expect(page).not.toHaveURL(/custom-forms/);
    await page.locator("#document-text summary").click();
    await expect(page.locator("#document-text pre")).toContainText("Edited fictional line");
    await expect(page.locator("#document-text pre")).toContainText("Still café");
  } finally {
    await page.close();
  }
});
