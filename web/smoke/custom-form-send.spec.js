import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";

core.initSync({ module: readFileSync(new URL("../dist/pkg/scribe_preview_bg.wasm", import.meta.url)) });

test.use({ serviceWorkers: "block" });
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", send: "file" }));
    Object.defineProperty(navigator, "canShare", { value: () => false });
  });
});

async function downloadCard(page, button) {
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator(button).click()]);
  const bytes = readFileSync(await download.path());
  expect(bytes.subarray(0, 8)).toEqual(Buffer.from("89534352420d0a1a", "hex"));
  expect(bytes[8] & 7).toBe(2);
  const doc = JSON.parse(core.decode_json(bytes));
  expect(doc.grammar).toBe(2);
  return doc;
}

async function sendFile(page) {
  const doc = await downloadCard(page, "#send-card");
  expect(doc.msg.from).toBe("K2XYZ");
  return doc;
}

function drawingText(doc) {
  return doc.chunks.filter(c => c.type === "D").flatMap(c => c.ops)
    .filter(op => op[0] === "TEXT").map(op => op[2]);
}

function expectResponse(doc, title, fields) {
  const records = doc.chunks.filter(c => c.type === "x" && c.ext_id === 68);
  expect(records).toHaveLength(1);
  const record = JSON.parse(core.form_info(Buffer.from(records[0].data.$hex, "hex")));
  expect(record).toMatchObject({revision: 3, title, schema_hash: expect.any(Number)});
  expect(record.fields).toEqual(fields.filter(f => f.value !== undefined));
  const text = drawingText(doc);
  expect(text.slice(0, text.indexOf(fields[0].label)).join(" ")).toBe(title);
  const expected = fields.flatMap(({label, value}) => {
    if (value === undefined) return [label, "Not answered"];
    if (typeof value === "boolean") return [label, value ? "Yes" : "No"];
    if (Array.isArray(value)) return [label, ...(value.length ? value : ["None selected"])];
    return [label, ...value.split("\n")];
  });
  expect(text.slice(text.indexOf(fields[0].label))).toEqual(expected);
}

test("sends the drawing and typed answers together after each structured review", async ({page}) => {
  await page.goto("/custom-forms.html");
  const token = await page.evaluate(async () => {
    const { demo, makeForm } = await import("/custom-form-model.mjs");
    const { stageResponse } = await import("/form-bulletin.mjs");
    const schema = {title: "Relay survey", fields: [
      {id: "destination", label: "Recipient", type: "text", required: true, role: 1},
      ...demo.fields,
      {id: "ack", label: "Acknowledged", type: "boolean", required: false},
    ]};
    return stageResponse(await makeForm(schema, {destination: "W1AW", ready: false,
      resources: ["battery", "antenna"], sector: "north", station: {choice: "ridge"},
      notes: "Pack spare batteries\nfor relay"}));
  });
  await page.goto("/index.html?response=" + token);
  const fields = [
    {id: "destination", label: "Recipient", role: 1, type: 1, value: "W1AW"},
    {id: "ready", label: "Ready to relay?", role: 0, type: 3, value: false},
    {id: "resources", label: "Resources available", role: 0, type: 5, value: ["Battery", "Spare antenna"]},
    {id: "sector", label: "Exercise sector", role: 0, type: 4, value: "North"},
    {id: "station", label: "Relay point", role: 0, type: 6, value: "Lantern Ridge"},
    {id: "notes", label: "Exercise notes", role: 0, type: 2, value: "Pack spare batteries\nfor relay"},
    {id: "ack", label: "Acknowledged", role: 0, type: 3},
  ];
  await expect(page.locator("#name")).toHaveText("Relay survey");
  await expect(page.locator("#picture svg")).toBeVisible();
  await expect(page.getByRole("region", { name: "Review before sending" })).toBeHidden();
  expectResponse(await downloadCard(page, "#save"), "Relay survey", fields);
  expectResponse(await sendFile(page), "Relay survey", fields);

  await page.goto("/custom-forms.html?resume=" + token);
  await page.getByRole("checkbox", {name: "None selected"}).check();
  await page.getByRole("group", {name: "Relay point"}).getByRole("combobox").selectOption("#other");
  await page.getByLabel("Written answer").fill("FN31pr");
  await page.locator("#remember-answers").click();
  const defaults = await page.evaluate(() => Object.values(JSON.parse(localStorage.getItem("scribe.form-defaults.v1"))));
  expect(defaults).toHaveLength(1);
  expect(defaults[0]).not.toHaveProperty("destination");
  await page.locator("#review-filled").click();
  await expect(page.locator("#name")).toHaveText("Relay survey");
  expectResponse(await sendFile(page), "Relay survey", fields.map(f =>
    f.id === "resources" ? {...f, value: []} : f.id === "station" ? {...f, value: "FN31pr"} : f));

  await page.goto("/custom-forms.html?resume=" + token);
  await page.getByLabel("Include form data").uncheck();
  await page.locator("#review-filled").click();
  await expect(page.locator("#name")).toHaveText("Relay survey");
  const drawingOnly = await sendFile(page);
  expect(drawingOnly.chunks.some(c => c.type === "x" && c.ext_id === 68)).toBe(false);
  expect(drawingText(drawingOnly)).toContain("FN31pr");
});

test("sends a roleless library response and detaches its record on a drawing edit", async ({page}) => {
  await page.goto("/custom-forms.html");
  await page.getByRole("button", { name: "Edit sample design" }).click();
  await page.getByRole("button", { name: "Save to library" }).click();
  await expect(page.getByRole("status")).toContainText("Design saved");
  await page.reload();
  await page.getByRole("button", { name: /Lantern Ridge exercise survey ·/ }).click();
  await page.getByRole("button", { name: "Fill this form" }).click();
  await page.getByRole("radio", { name: "Yes", exact: true }).check();
  await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("north");
  await page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox").fill("Relay at FN31pr");
  await page.locator("#review-filled").click();
  await expect(page.locator("#name")).toHaveText("Lantern Ridge exercise survey");
  await expect(page.locator("#picture svg")).toBeVisible();
  const fields = [
    {id: "ready", label: "Ready to relay?", role: 0, type: 3, value: true},
    {id: "resources", label: "Resources available", role: 0, type: 5},
    {id: "sector", label: "Exercise sector", role: 0, type: 4, value: "North"},
    {id: "station", label: "Relay point", role: 0, type: 6},
    {id: "notes", label: "Exercise notes", role: 0, type: 2, value: "Relay at FN31pr"},
  ];
  expectResponse(await downloadCard(page, "#save"), "Lantern Ridge exercise survey", fields);
  expectResponse(await sendFile(page), "Lantern Ridge exercise survey", fields);

  await page.locator("#mode").click();
  await page.locator("#layers").getByText("Text: Relay at FN31pr", {exact: true}).click();
  await page.locator("#label").fill("Relay from W1AW");
  await page.locator("#label").press("Enter");
  const edited = await sendFile(page);
  expect(drawingText(edited)).toContain("Relay from W1AW");
  expect(edited.chunks.filter(c => c.type === "x" && c.ext_id === 68)).toHaveLength(0);
  await page.locator("#undo").click();
  expectResponse(await sendFile(page), "Lantern Ridge exercise survey", fields);
});
