import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";

const app = "http://127.0.0.1:4187/";
test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

async function downloaded(page, name) {
  const [file] = await Promise.all([
    page.waitForEvent("download"), page.getByRole("button", { name, exact: true }).tap(),
  ]);
  const bytes = await readFile(await file.path());
  return { bytes, doc: JSON.parse(bytes.toString("utf8")) };
}
async function open(page, bytes) {
  await page.locator("#open-form").setInputFiles({
    name: "fictional-survey.json", mimeType: "application/json", buffer: bytes,
  });
}

test("field roles persist in saved designs and responses", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  const roles = ["None", "To", "From", "Date/time", "Subject", "Message", "Location", "Callsign", "Priority"];
  const schema = { title: "Fictional relay", fields: roles.map((_, index) => ({
    id: `field${index}`, label: `Entry ${index}`, type: "text", required: false,
  })) };
  const schemaHash = createHash("sha256").update(JSON.stringify(schema)).digest("hex");
  const bytes = Buffer.from(JSON.stringify({
    format: "scribe-local-form", version: 1, kind: "design", schemaHash, schema,
  }, null, 2) + "\n");
  await open(page, bytes);
  const editField = page.getByRole("combobox", { name: "Edit field", exact: true });
  const role = page.getByRole("combobox", { name: "Role", exact: true });
  await expect(role).toHaveValue("0");
  await expect(role.locator("option")).toHaveText(roles);
  await role.selectOption("1");
  await role.selectOption("0");
  expect((await downloaded(page, "Download design")).bytes.equals(bytes)).toBe(true);

  for (let index = 1; index < roles.length; index++) {
    await editField.selectOption({ index });
    await expect(role).toHaveValue("0");
    await role.selectOption({ label: roles[index] });
    await expect(role).toHaveValue(String(index));
  }
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  const { doc: design } = await downloaded(page, "Download design");
  expect(design.schema.fields.map(field => field.role ?? 0)).toEqual([0, 1, 2, 3, 4, 5, 6, 7, 8]);
  expect(design.schema.fields[0]).toEqual(schema.fields[0]);
  expect(design.schemaHash).not.toBe(schemaHash);

  await page.reload();
  await page.getByRole("button", { name: /Fictional relay ·/ }).tap();
  for (let index = 0; index < roles.length; index++) {
    await editField.selectOption({ index });
    await expect(role).toHaveValue(String(index));
  }
  await page.getByRole("button", { name: "Fill this form" }).tap();
  await page.getByRole("textbox", { name: "Entry 7", exact: true }).fill("K2XYZ");
  const response = await downloaded(page, "Download response");
  expect(response.doc.schema).toEqual(design.schema);
  expect(response.doc.schemaHash).toBe(design.schemaHash);
  expect(response.doc.answers).toEqual({ field7: "K2XYZ" });
  await open(page, response.bytes);
  await expect(page.getByRole("status")).toContainText("Local file opened");
  await expect(page.getByRole("textbox", { name: "Entry 7", exact: true })).toHaveValue("K2XYZ");
  await page.getByRole("button", { name: "Edit form design" }).tap();
  await editField.selectOption({ index: 7 });
  await expect(role).toHaveValue("7");
});

test("creates a reusable version and reopens answers on a second phone session", async ({ page, browser }) => {
  await page.goto(app);
  await page.getByRole("link", { name: "Custom forms", exact: true }).tap();
  await page.getByRole("button", { name: "Edit sample design" }).tap();
  await page.getByLabel("Form title").fill("Lantern Ridge drill");
  await page.getByLabel("Library tags").fill("drill, survey");
  await page.getByLabel("Pin in library").check();
  // Build a new field in the designer, rather than only exercising the starter.
  await page.getByRole("button", { name: "Add field" }).tap();
  const extra = page.getByRole("group", { name: "Field 6", exact: true });
  await extra.getByLabel("Field key").fill("crew");
  await extra.getByLabel("Field label").fill("Crew identifier");
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  await page.getByLabel("Search titles and tags").fill("survey");
  await expect(page.getByRole("button", { name: /★ Lantern Ridge drill/ })).toBeVisible();
  await page.getByLabel("Search titles and tags").clear();
  const design = await downloaded(page, "Download design");
  await page.getByRole("button", { name: "Fill this form" }).tap();

  const ready = page.getByRole("group", { name: "Ready to relay? (required)" });
  await expect(ready.getByRole("radio", { name: "Yes", exact: true })).not.toBeChecked();
  await expect(page.getByRole("button", { name: "Download response" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Download response" })).toHaveAttribute("aria-description", /Ready to relay/);
  await ready.getByRole("radio", { name: "No", exact: true }).check(); // Explicit No.
  const resources = page.getByRole("group", { name: "Resources available" });
  await resources.getByLabel("Battery").check();
  await resources.getByLabel("Spare antenna").check();
  await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("south");
  const relay = page.getByRole("group", { name: "Relay point" });
  await relay.getByRole("combobox").selectOption("#other");
  await relay.getByLabel("Written answer").fill("Tin Roof");
  const notes = page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox");
  const long = "Fictional notes for the drill.\n".repeat(20).trim();
  await notes.fill(long);
  expect(await notes.evaluate(e => e.scrollHeight - e.clientHeight)).toBeLessThanOrEqual(1);
  await page.getByRole("group", { name: "Crew identifier" }).getByRole("textbox").fill("Team Birch");
  const response = await downloaded(page, "Download response");
  expect(response.doc.schemaHash).toBe(design.doc.schemaHash);
  expect(design.doc.schemaHash).toBe(createHash("sha256").update(JSON.stringify(design.doc.schema)).digest("hex"));
  expect(response.doc.answers).toEqual({
    ready: false, resources: ["battery", "antenna"], sector: "south",
    station: { text: "Tin Roof" }, notes: long, crew: "Team Birch",
  });

  // A revised design remains alongside the earlier version in the first device's library.
  await page.getByRole("button", { name: "Edit form design" }).tap();
  await page.getByLabel("Form title").fill("Lantern Ridge drill revised");
  await page.getByRole("combobox", { name: "Edit field", exact: true }).selectOption({index: 3});
  await page.getByRole("group", { name: "Field 4" }).getByLabel("Allow a written answer").uncheck();
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  const revised = await downloaded(page, "Download design");
  expect(revised.doc.schemaHash).not.toBe(design.doc.schemaHash);
  await page.reload();
  await expect(page.getByRole("button", { name: /Lantern Ridge drill revised ·/ })).toBeVisible();
  await expect(page.getByRole("button", { name: /Lantern Ridge drill ·/ })).toBeVisible();

  const second = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  try {
    const fresh = await second.newPage();
    await fresh.goto(app + "custom-forms.html");
    await open(fresh, response.bytes);
    await expect(fresh.getByRole("heading", { name: "Lantern Ridge drill", exact: true })).toBeVisible();
    const reopened = fresh.getByRole("group", { name: "Ready to relay? (required)" });
    await expect(reopened.getByRole("radio", { name: "No", exact: true })).toBeChecked();
    await expect(reopened.getByRole("radio", { name: "Yes", exact: true })).not.toBeChecked();
    await expect(fresh.getByLabel("Written answer")).toHaveValue("Tin Roof");
    await expect(fresh.getByRole("group", { name: "Exercise notes" }).getByRole("textbox")).toHaveValue(long);
    await expect(fresh.getByText("No matching saved versions.")).toHaveCount(1);
    expect((await downloaded(fresh, "Download response")).bytes.equals(response.bytes)).toBe(true);
    await open(fresh, revised.bytes);
    await expect(fresh.getByRole("status")).toContainText("wasn’t added to the library");
    await fresh.getByRole("button", { name: "Fill this form" }).tap();
    await expect(fresh.getByRole("option", { name: "Write my own answer" })).toHaveCount(0);
  } finally { await second.close(); }
});

test("keeps unknown or oversized files out of the designer", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  await open(page, Buffer.alloc(131073));
  await expect(page.getByRole("status")).toContainText("at most 128 KiB");
  await open(page, Buffer.from(JSON.stringify({ format: "scribe-local-form", version: 1, kind: "design",
    schemaHash: "0".repeat(64), schema: { title: "Exercise", fields: [
      { id: "signal", label: "Signal", type: "text", required: false },
    ] } })));
  await expect(page.getByRole("status")).toContainText("does not match the saved version");
  await expect(page.getByRole("heading", { name: "Design a form" })).not.toBeVisible();
});

test("opens the custom form designer offline after the app caches it", async ({ page, context }) => {
  await page.goto(app);
  await page.evaluate(() => navigator.serviceWorker.ready);
  await expect.poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller))).toBe(true);
  await context.setOffline(true);
  try {
    await page.getByRole("link", { name: "Custom forms", exact: true }).tap();
    await page.getByRole("button", { name: "Edit sample design" }).tap();
    const file = await downloaded(page, "Download design");
    expect(file.doc.schema.title).toBe("Lantern Ridge exercise survey");
  } finally { await context.setOffline(false); }
});

test("cancelling Custom forms navigation keeps a drawing and its unsaved layer", async ({ page }) => {
  await page.goto(app);
  await expect(page.locator("#mode-label")).toHaveText("viewer");
  await page.locator("#newdoc").tap();
  await expect(page.locator("#mode-label")).toHaveText("designer");
  await page.locator("#add-layer").tap();
  await expect(page.locator("#viewport svg")).toBeVisible();
  // Leaving edit mode must not make unsaved content expendable.
  await page.locator("#mode").tap();
  await expect(page.locator("#mode-label")).toHaveText("viewer");
  const link = page.getByRole("link", { name: "Custom forms", exact: true });
  let message;
  page.once("dialog", async dialog => { message = dialog.message(); await dialog.dismiss(); });
  await link.tap();
  expect(message).toContain("drawing has edits in memory");
  await expect(page).toHaveURL(app + "#document");
  await expect(page.locator("#viewport svg")).toBeVisible();
  await page.locator("#mode").tap();
  await expect(page.locator("#layers li")).toHaveCount(2);
  page.once("dialog", dialog => dialog.accept());
  await link.tap();
  await expect(page).toHaveURL(app + "custom-forms.html");
  await page.getByRole("link", { name: "Back to SCRIBE" }).tap();
  await expect(page).toHaveURL(app + "index.html");
});

test("editing after fill or response import preserves a version’s tags and pin", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  await page.getByRole("button", { name: "Edit sample design" }).tap();
  await page.getByLabel("Library tags").fill("drill");
  await page.getByLabel("Pin in library").check();
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  const version = page.getByRole("button", { name: /★ Lantern Ridge exercise survey/ });
  await expect(version).toBeVisible();
  await page.getByRole("button", { name: "Fill this form" }).tap();
  await page.getByRole("button", { name: "Edit form design" }).tap();
  await expect(page.getByLabel("Library tags")).toHaveValue("drill");
  await expect(page.getByLabel("Pin in library")).toBeChecked();
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  await page.getByRole("button", { name: "Fill this form" }).tap();
  await page.getByRole("group", { name: "Ready to relay? (required)" }).getByRole("radio", { name: "No", exact: true }).check();
  await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("north");
  const response = await downloaded(page, "Download response");
  await open(page, response.bytes);
  await expect(page.getByRole("status")).toContainText("wasn’t added to the library");
  await page.getByRole("button", { name: "Edit form design" }).tap();
  await expect(page.getByLabel("Library tags")).toHaveValue("drill");
  await expect(page.getByLabel("Pin in library")).toBeChecked();
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  await page.getByLabel("Search titles and tags").fill("drill");
  await expect(version).toBeVisible();
});

test("near-cap responses reopen and download as compact JSON without losing answers", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  const options = Array.from({ length: 16 }, (_, i) => ({ id: "o" + i, label: "水".repeat(80) }));
  const schema = { title: "Large fictional exercise", fields: [
    ...Array.from({ length: 16 }, (_, i) => ({ id: "choice" + i, label: "Options " + i,
      type: "many", required: false, options })),
    ...Array.from({ length: 8 }, (_, i) => ({ id: "notes" + i, label: "Notes " + i,
      type: "long", required: false })),
  ] };
  const answers = Object.fromEntries(schema.fields.filter(f => f.type === "long")
    .map(f => [f.id, "火".repeat(2048)]));
  // Independent preimage: keys above already use the application's defined order.
  const schemaHash = createHash("sha256").update(JSON.stringify(schema)).digest("hex");
  const doc = { format: "scribe-local-form", version: 1, kind: "response", schemaHash, schema, answers };
  const bytes = Buffer.from(JSON.stringify(doc));
  expect(bytes.length).toBeLessThanOrEqual(131072);
  expect(Buffer.byteLength(JSON.stringify(doc, null, 2))).toBeGreaterThan(131072);
  await open(page, bytes);
  await expect(page.getByRole("heading", { name: schema.title })).toBeVisible();
  const saved = await downloaded(page, "Download response");
  expect(saved.bytes.equals(bytes)).toBe(true);
});

test("untouched imported multiline answers retain their original line endings", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  const schema = { title: "Fictional line endings", fields: [
    { id: "notes", label: "Notes", type: "long", required: true },
    { id: "crew", label: "Crew", type: "text", required: false },
  ] };
  const raw = "first\r\nsecond\rthird";
  const schemaHash = createHash("sha256").update(JSON.stringify(schema)).digest("hex");
  const doc = { format: "scribe-local-form", version: 1, kind: "response", schemaHash,
    schema, answers: { notes: raw, crew: "Team Paper" } };
  await open(page, Buffer.from(JSON.stringify(doc)));
  const notes = page.getByRole("group", { name: "Notes (required)" }).getByRole("textbox");
  await expect(notes).toHaveValue("first\nsecond\nthird");
  expect((await downloaded(page, "Download response")).doc.answers.notes).toBe(raw);
  await page.getByRole("group", { name: "Crew" }).getByRole("textbox").fill("Team Birch");
  expect((await downloaded(page, "Download response")).doc.answers).toEqual({ notes: raw, crew: "Team Birch" });
  await notes.fill("edited\nanswer");
  expect((await downloaded(page, "Download response")).doc.answers.notes).toBe("edited\nanswer");
});

test("an unfinished polyline in an existing saved drawing warns before leaving", async ({ page }) => {
  await page.goto(app + "?example=chart_bars");
  const drawing = page.locator("#viewport svg");
  await expect(drawing).toBeVisible();
  await page.locator("#mode").tap();
  await page.getByRole("combobox", { name: "Drawing tool", exact: true }).selectOption("polyline");
  await drawing.tap({ position: { x: 30, y: 30 } });
  await drawing.tap({ position: { x: 75, y: 55 } });
  const points = page.locator("#overlay circle");
  await expect(points).toHaveCount(2);

  const link = page.getByRole("link", { name: "Custom forms", exact: true });
  let warning;
  page.once("dialog", async dialog => { warning = dialog.message(); await dialog.dismiss(); });
  await link.tap();
  expect(warning).toContain("unfinished gesture");
  await expect(page).toHaveURL(app + "?example=chart_bars");
  await expect(points).toHaveCount(2);
  // Cancelling the actual tool gesture now makes the drawing safe to leave.
  await page.keyboard.press("Escape");
  await expect(points).toHaveCount(0);
  await link.tap();
  await expect(page).toHaveURL(app + "custom-forms.html");
});

test("reimporting a design preserves the exact saved version’s tags and pin", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  await page.getByRole("button", { name: "Edit sample design" }).tap();
  await page.getByLabel("Library tags").fill("drill");
  await page.getByLabel("Pin in library").check();
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  const original = await downloaded(page, "Download design");

  // A different version with the same title must not supply the metadata.
  await page.getByRole("group", { name: "Field 1", exact: true }).getByLabel("Field label").fill("Ready to send?");
  await page.getByLabel("Library tags").fill("later");
  await page.getByLabel("Pin in library").uncheck();
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");

  await open(page, original.bytes);
  await expect(page.getByRole("status")).toContainText("wasn’t added to the library");
  await expect(page.getByLabel("Library tags")).toHaveValue("drill");
  await expect(page.getByLabel("Pin in library")).toBeChecked();
  await page.getByRole("button", { name: "Save to library" }).tap();
  await expect(page.getByRole("status")).toContainText("Design saved");
  await page.getByLabel("Search titles and tags").fill("drill");
  await expect(page.getByRole("button", { name: /★ Lantern Ridge exercise survey/ })).toBeVisible();
  expect((await downloaded(page, "Download design")).bytes.equals(original.bytes)).toBe(true);
});

test("the phone shortcut fills directly and previews exact answers without mutating them", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  await page.getByRole("button", { name: "Fill sample survey" }).tap();
  await expect(page.getByRole("heading", { name: "Design a form" })).toBeHidden();
  await expect(page.getByRole("heading", { name: "Lantern Ridge exercise survey" })).toBeVisible();
  const openPreview = page.getByRole("button", { name: "Preview answers" });
  await openPreview.tap();
  const preview = page.getByRole("region", { name: /Response preview:/ });
  await expect(preview.getByText("Required answer missing")).toHaveCount(2);
  await expect(preview.getByText("Not answered")).toHaveCount(3);
  await expect(preview.getByRole("button", { name: "Download response" })).toBeDisabled();
  await expect(preview.getByRole("button", { name: "Download response" })).toHaveAttribute("aria-description", /Check the answer/);
  await preview.getByRole("button", { name: "Back to answers" }).tap();
  await expect(openPreview).toBeFocused();

  await page.getByRole("group", { name: "Ready to relay? (required)" }).getByRole("radio", { name: "No", exact: true }).check();
  await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("north");
  const resources = page.getByRole("group", { name: "Resources available" });
  await resources.getByLabel("Battery").check();
  const relay = page.getByRole("group", { name: "Relay point" });
  await relay.getByRole("combobox").selectOption("#other");
  await relay.getByLabel("Written answer").fill("Tin Roof");
  const notes = page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox");
  const long = "Fictional start\n" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ".repeat(14) + "\nLast line";
  await notes.fill(long);
  await openPreview.tap();
  const fields = preview.locator("dd");
  await expect(fields).toHaveCount(5);
  await expect(fields.nth(0)).toHaveText("No");
  await expect(fields.nth(1)).toHaveText("Battery");
  await expect(fields.nth(2)).toHaveText("North");
  await expect(fields.nth(3)).toHaveText("Tin Roof");
  expect(await fields.nth(4).textContent()).toBe(long);
  expect(await fields.nth(4).evaluate(node => node.scrollWidth <= node.clientWidth)).toBe(true);
  await expect(page.getByText("No matching saved versions.")).toHaveCount(1);
  const file = await downloaded(page, "Download response");
  expect(file.doc.answers).toEqual({ ready: false, resources: ["battery"], sector: "north",
    station: { text: "Tin Roof" }, notes: long });
  await preview.getByRole("button", { name: "Back to answers" }).tap();
  await expect(notes).toHaveValue(long);
});

test("blank preview shows form options and returns to the unsaved design", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  await page.getByRole("button", { name: "Edit sample design" }).tap();
  await page.getByLabel("Form title").fill("Fictional preview only");
  await page.getByRole("button", { name: "Preview blank form" }).tap();
  const preview = page.getByRole("region", { name: "Blank form preview: Fictional preview only" });
  await expect(preview.getByText("Combo box (write-in allowed)")).toBeVisible();
  await expect(preview.getByText("Spare antenna")).toBeVisible();
  await expect(preview.getByText("Ready to relay? (required)")).toBeVisible();
  await expect(preview.getByRole("button", { name: "Download response" })).toHaveCount(0);
  await preview.getByRole("button", { name: "Back to designer" }).tap();
  await expect(page.getByLabel("Form title")).toHaveValue("Fictional preview only");
  await expect(page.getByText("No matching saved versions.")).toHaveCount(1);
});

test("a phone saves in SCRIBE and reopens after reload without using Downloads", async ({ browser }) => {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true,
    userAgent: "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36",
  });
  await context.addInitScript(() => { window.__TAURI_INTERNALS__ = {}; });
  try {
    const page = await context.newPage();
    await page.goto(app + "custom-forms.html");
    await page.getByRole("button", { name: "Saved responses", exact: true }).tap();
    await expect(page.getByText("No saved responses yet.")).toBeVisible();
    await page.getByRole("button", { name: "Forms home" }).tap();
    await page.getByRole("button", { name: "Fill sample survey" }).tap();
    const ready = page.getByRole("group", { name: "Ready to relay? (required)" });
    await ready.getByRole("radio", { name: "No", exact: true }).check();
    await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("south");
    const note = "First line\nFictional long answer\nLast line";
    await page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox").fill(note);
    await page.getByRole("button", { name: "Preview answers" }).tap();
    await expect(page.getByRole("button", { name: "Download response" })).toHaveCount(0);
    await page.getByRole("button", { name: "Save in SCRIBE" }).tap();
    await expect(page.getByRole("status")).toContainText("Response saved in SCRIBE");
    await expect(page.getByRole("heading", { name: "Saved responses", exact: true })).toBeVisible();

    await page.close();
    const reopened = await context.newPage();
    await reopened.goto(app + "custom-forms.html");
    await reopened.getByRole("button", { name: "Saved responses", exact: true }).tap();
    await reopened.getByRole("button", { name: "Open response", exact: true }).tap();
    const restored = reopened.getByRole("group", { name: "Ready to relay? (required)" });
    await expect(restored.getByRole("radio", { name: "No", exact: true })).toBeChecked();
    await expect(restored.getByRole("radio", { name: "Yes", exact: true })).not.toBeChecked();
    await expect(reopened.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox")).toHaveValue("south");
    const savedNotes = reopened.getByRole("group", { name: "Exercise notes" }).getByRole("textbox");
    await expect(savedNotes).toHaveValue(note);
    await savedNotes.fill("Edited but not saved");
    reopened.once("dialog", dialog => dialog.accept());
    await reopened.getByRole("button", { name: "Saved responses", exact: true }).tap();
    await reopened.getByRole("button", { name: "Open response", exact: true }).tap();
    await expect(savedNotes).toHaveValue(note);
    await savedNotes.fill("Edited and saved");
    await reopened.getByRole("button", { name: "Save in SCRIBE" }).tap();
    await expect(reopened.getByRole("button", { name: "Open response", exact: true })).toHaveCount(1);
    await reopened.getByRole("button", { name: "Open response", exact: true }).tap();
    await expect(savedNotes).toHaveValue("Edited and saved");
  } finally { await context.close(); }
});

test("two saved surveys can be distinguished and found by their answers after reopening", async ({ page, context }) => {
  await page.goto(app + "custom-forms.html");
  for (const sector of ["north", "south"]) {
    await page.getByRole("button", {name: "Fill sample survey"}).tap();
    await page.getByRole("radio", {name: "Yes", exact: true}).check();
    await page.getByRole("group", {name: "Exercise sector (required)"}).getByRole("combobox").selectOption(sector);
    await page.getByRole("textbox", {name: "Exercise notes"}).fill(sector === "south" ? "Arrived at the depot" : "Ready");
    await page.getByRole("button", {name: "Save in SCRIBE"}).tap();
    await expect(page.getByText("Response saved in SCRIBE.", {exact: false})).toBeVisible();
    await page.getByRole("button", {name: "Forms home"}).tap();
  }
  await page.close();
  const reopened = await context.newPage();
  await reopened.goto(app + "custom-forms.html?start=saved");
  const rows = reopened.locator("#saved-responses").getByRole("listitem");
  await expect(rows).toHaveCount(2);
  await expect(rows.nth(0)).toContainText("South");
  await expect(rows.nth(1)).toContainText("North");
  const search = reopened.getByRole("searchbox", {name: "Find a response"});
  await search.fill("sOuTh");
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText("South");
  await search.fill("depot");
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText("Arrived at the depot");
  await rows.getByRole("button", {name: "Open response"}).tap();
  await expect(reopened.getByRole("group", {name: "Exercise sector (required)"}).getByRole("combobox")).toHaveValue("south");
});

test("a full review store preserves live edits and the previous app version’s review", async ({page}) => {
  await page.goto(app + "custom-forms.html");
  const token = await page.evaluate(async () => {
    const {demo, makeForm} = await import("./custom-form-model.mjs");
    const data = JSON.stringify(await makeForm(demo, {ready: true, sector: "north", notes: "Original"}));
    const token = crypto.randomUUID();
    sessionStorage.setItem("scribe.reviewed-form.v1", JSON.stringify({token, savedId: null, data}));
    return token;
  });
  await page.goto(app + "custom-forms.html?resume=" + token);
  const note = page.getByRole("textbox", {name: "Exercise notes"});
  await expect(note).toHaveValue("Original");
  await note.fill("Still here");
  await page.evaluate(() => {
    const write = Storage.prototype.setItem;
    Storage.prototype.setItem = function(key, value) {
      if (this === sessionStorage) throw new DOMException("Storage full", "QuotaExceededError");
      return write.call(this, key, value);
    };
  });
  await page.getByRole("button", {name: "Review & send"}).tap();
  await expect(page.getByRole("status")).toContainText("Your answers are still here");
  await expect(note).toHaveValue("Still here");
  await page.getByRole("button", {name: "Save in SCRIBE"}).tap();
  await expect(page.locator("#saved-responses")).toContainText("Still here");
  await page.goto(app + "custom-forms.html?resume=" + token);
  await expect(note).toHaveValue("Original");
});

test("a failed local save keeps the answers on screen and never reports success", async ({ page }) => {
  await page.goto(app + "custom-forms.html");
  await page.getByRole("button", { name: "Fill sample survey" }).tap();
  await page.getByRole("group", { name: "Ready to relay? (required)" }).getByRole("radio", { name: "No", exact: true }).check();
  await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("north");
  const notes = page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox");
  await notes.fill("Keep this unsaved answer");
  await page.evaluate(() => {
    const original = IDBObjectStore.prototype.put;
    IDBObjectStore.prototype.put = function(...args) {
      if (this.transaction.db.name === "scribe.saved-responses") throw new DOMException("Storage full", "QuotaExceededError");
      return original.apply(this, args);
    };
  });
  await page.getByRole("button", { name: "Save in SCRIBE" }).tap();
  await expect(page.getByRole("status")).toContainText("Storage full");
  await expect(notes).toHaveValue("Keep this unsaved answer");
  await expect(page.getByRole("heading", { name: "Saved responses" })).toBeHidden();
});

test("legacy responses survive an aborted migration and simultaneous saves from two tabs", async ({page, context}) => {
  await page.goto(app + "custom-forms.html");
  await page.evaluate(async () => {
    const {makeForm, demo} = await import("./custom-form-model.mjs");
    const doc = await makeForm(demo, {ready:true, sector:"north", notes:"From the earlier app"});
    localStorage.setItem("scribe.local-custom-responses.v1", JSON.stringify([{
      id: crypto.randomUUID(), title: demo.title, updated: new Date().toISOString(), data: JSON.stringify(doc),
    }]));
  });
  const other = await context.newPage();
  for (const [tab, area] of [[page, "north"], [other, "south"]]) {
    await tab.goto(app + "custom-forms.html?start=sample");
    await tab.getByRole("radio", {name:"Yes", exact:true}).check();
    await tab.getByRole("group", {name:"Exercise sector (required)"}).getByRole("combobox").selectOption(area);
    await tab.getByRole("textbox", {name:"Exercise notes"}).fill("New " + area);
  }
  await page.evaluate(() => {
    const put = IDBObjectStore.prototype.put;
    IDBObjectStore.prototype.put = function(...args) {
      const request = put.apply(this, args);
      if (this.transaction.db.name === "scribe.saved-responses") {
        window.saveDurability = this.transaction.durability;
        request.addEventListener("success", () => this.transaction.abort());
        IDBObjectStore.prototype.put = put;
      }
      return request;
    };
  });
  await page.getByRole("button", {name:"Save in SCRIBE"}).tap();
  await expect(page.getByRole("status")).toContainText("interrupted");
  await expect(page.getByRole("textbox", {name:"Exercise notes"})).toHaveValue("New north");
  expect(await page.evaluate(() => window.saveDurability)).toBe("strict");
  expect(await page.evaluate(() => localStorage.getItem("scribe.local-custom-responses.v1"))).toContain("earlier app");
  await Promise.all([page, other].map(async tab => {
    await tab.getByRole("button", {name:"Save in SCRIBE"}).tap();
    await expect(tab.getByRole("status")).toContainText("Response saved in SCRIBE");
  }));
  await page.goto(app + "custom-forms.html?start=saved");
  const list = page.locator("#saved-responses");
  await expect(list.getByRole("listitem")).toHaveCount(3);
  for (const text of ["From the earlier app", "New north", "New south"]) await expect(list).toContainText(text);
  expect(await page.evaluate(() => localStorage.getItem("scribe.local-custom-responses.v1"))).toContain("earlier app");
});
