import {expect, test} from "@playwright/test";
import {execFileSync} from "node:child_process";
import {fileURLToPath} from "node:url";

const forms = "http://127.0.0.1:4187/custom-forms.html";
const oldRevision = "a38255b935c5fa128e5ea1fc108d40dc34bb527d";
const repo = fileURLToPath(new URL("../../", import.meta.url));
test.use({serviceWorkers: "block"});

async function oldForm(context) {
  const page = await context.newPage();
  // Only this tab receives #72's page and scripts. Both versions share the exact URL and storage.
  await page.route(/\/[^/]+\.(html|m?js|css)(?:\?[^/]*)?$/, async route => {
    const name = new URL(route.request().url()).pathname.slice(1);
    const body = execFileSync("git", ["show", oldRevision + ":app/web/" + name], {cwd: repo});
    const contentType = name.endsWith(".html") ? "text/html" : name.endsWith(".css") ? "text/css" : "text/javascript";
    await route.fulfill({body, contentType});
  });
  await page.goto(forms + "?start=sample");
  return page;
}

async function save(page, answer) {
  await page.getByRole("radio", {name: "Yes", exact: true}).check();
  await page.getByRole("group", {name: "Exercise sector (required)"}).getByRole("combobox").selectOption("north");
  await page.getByRole("textbox", {name: "Exercise notes"}).fill(answer);
  await page.getByRole("button", {name: "Save in SCRIBE", exact: true}).click();
  await expect(page.getByRole("status")).toContainText("Response saved in SCRIBE");
}

async function findSaved(page, answer) {
  await page.locator("#response-search").fill(answer);
  const row = page.locator("#saved-responses li").filter({has: page.getByRole("button", {name: "Open response"})});
  await expect(row).toHaveCount(1);
  await expect(row).toContainText(answer);
  return row;
}

test("a second #72 save after migration survives reopening the new page", async ({page, context}) => {
  const old = await oldForm(context);
  await save(old, "Birch before migration");

  await page.goto(forms + "?start=saved");
  await findSaved(page, "Birch before migration");
  await page.goto(forms + "?start=sample");
  await save(page, "Maple in the new app"); // Commit the IndexedDB migration.
  await old.getByRole("button", {name: "Forms home"}).click();
  await old.getByRole("button", {name: "Fill sample survey"}).click();
  await save(old, "Cedar after migration");
  await old.close();
  await page.close();

  const reopened = await context.newPage();
  await reopened.goto(forms + "?start=saved");
  for (const answer of ["Birch before migration", "Maple in the new app", "Cedar after migration"]) {
    await findSaved(reopened, answer);
  }
  await reopened.getByRole("button", {name: "Open response"}).click();
  await expect(reopened.getByRole("textbox", {name: "Exercise notes"})).toHaveValue("Cedar after migration");
});

test("a stale #72 edit cannot replace the new app's edit to the same response", async ({page, context}) => {
  const old = await oldForm(context);
  await save(old, "Original exercise notes");
  await old.getByRole("button", {name: "Open response"}).click();
  await page.goto(forms + "?start=saved");
  await page.getByRole("button", {name: "Open response"}).click();
  await save(page, "New app revision");
  await save(old, "Late old-tab revision");
  await page.reload();
  await findSaved(page, "New app revision");
  const recovered = await findSaved(page, "Late old-tab revision");
  await expect(recovered).toContainText("Recovered copy from the earlier app");
  await old.getByRole("button", {name: "Open response"}).click();
  await save(old, "Late old-tab revision"); // A fresh timestamp alone does not create another copy.
  await recovered.getByRole("button", {name: "Open response"}).click();
  await expect(page.getByRole("textbox", {name: "Exercise notes"})).toHaveValue("Late old-tab revision");
  await page.goto(forms + "?start=saved");
  await expect(page.locator("#saved-responses li")).toHaveCount(2);
  await findSaved(page, "Late old-tab revision");
  page.once("dialog", dialog => dialog.accept());
  await page.getByRole("button", {name: "Delete response"}).click();
  await expect(page.getByRole("status")).toContainText("deleted");
  await page.reload();
  await expect(page.locator("#saved-responses li")).toHaveCount(1);
  await findSaved(page, "New app revision");
});

test("a full migrated shelf exposes a late #72 save and imports it when space opens", async ({page, context}) => {
  await page.goto(forms);
  // Existing installs of the first IndexedDB build have only the responses key.
  await page.evaluate(async () => {
    const {demo, makeForm} = await import("./custom-form-model.mjs");
    const rows = [];
    for (let n = 0; n < 24; n++) {
      const doc = await makeForm(demo, {ready: true, sector: "north", notes: "Stored parcel " + n});
      rows.push({id: crypto.randomUUID(), updated: new Date().toISOString(), title: demo.title, data: JSON.stringify(doc)});
    }
    await new Promise((resolve, reject) => {
      const open = indexedDB.open("scribe.saved-responses", 1);
      open.onupgradeneeded = () => open.result.createObjectStore("shelf");
      open.onerror = () => reject(open.error);
      open.onsuccess = () => {
        const db = open.result;
        const tx = db.transaction("shelf", "readwrite");
        tx.objectStore("shelf").put(JSON.stringify(rows), "responses");
        tx.oncomplete = () => { db.close(); resolve(); };
        tx.onabort = () => { db.close(); reject(tx.error); };
      };
    });
  });
  const old = await oldForm(context);
  await save(old, "Willow from the old tab");
  await page.goto(forms + "?start=saved");
  await expect(await findSaved(page, "Willow from the old tab")).toContainText("Free space");
  const original = await findSaved(page, "Stored parcel 17");
  page.once("dialog", dialog => dialog.accept());
  await original.getByRole("button", {name: "Delete response"}).click();
  await expect(page.getByRole("status")).toContainText("deleted");
  await expect(await findSaved(page, "Willow from the old tab")).not.toContainText("Free space");

  // Remove the source using #72's own delete action to verify the copy is now durable.
  old.once("dialog", dialog => dialog.accept());
  await old.getByRole("button", {name: "Delete response"}).click();
  await page.reload();
  await expect(page.locator("#saved-responses li")).toHaveCount(24);
  await findSaved(page, "Willow from the old tab");
});

const legacyKey = "scribe.local-custom-responses.v1";

test("a deleted import stays deleted when #72 omits and then replays its original shelf", async ({page, context}) => {
  const old = await oldForm(context);
  await save(old, "Birch to remove");
  const original = await old.evaluate(key => localStorage.getItem(key), legacyKey);
  await page.goto(forms + "?start=saved");
  const row = await findSaved(page, "Birch to remove");
  page.once("dialog", dialog => dialog.accept());
  await row.getByRole("button", {name: "Delete response"}).click();
  await expect(page.getByRole("status")).toContainText("deleted");

  await old.evaluate(key => localStorage.setItem(key, "[]"), legacyKey);
  // A fresh open completes a shelf transaction against the empty old snapshot.
  await page.reload();
  await expect(page.getByText("No saved responses yet.")).toBeVisible();
  await old.evaluate(([key, raw]) => localStorage.setItem(key, raw), [legacyKey, original]);
  await page.reload();
  await expect(page.getByText("No saved responses yet.")).toBeVisible();
  await expect(page.getByRole("button", {name: "Open response"})).toHaveCount(0);

  await old.getByRole("button", {name: "Open response"}).click();
  await save(old, "Birch with new answers");
  await findSaved(page, "Birch with new answers");
});

test("unreadable old saves leave current responses usable and the original bytes intact", async ({page, context}) => {
  const old = await oldForm(context);
  await save(old, "Later recoverable old response");
  const original = await old.evaluate(key => localStorage.getItem(key), legacyKey);
  await old.evaluate(key => localStorage.removeItem(key), legacyKey);
  await page.goto(forms + "?start=sample");
  await save(page, "Intact IndexedDB response");

  const broken = original.slice(0, -3);
  await old.evaluate(([key, raw]) => localStorage.setItem(key, raw), [legacyKey, broken]);
  await page.goto(forms + "?start=saved");
  await expect(page.getByText(/couldn’t recover saved responses from the earlier app/i)).toBeVisible();
  await (await findSaved(page, "Intact IndexedDB response")).getByRole("button", {name: "Open response"}).click();
  await expect(page.getByRole("textbox", {name: "Exercise notes"})).toHaveValue("Intact IndexedDB response");
  await save(page, "Edited while old saves were unreadable");
  await expect(page.getByText(/couldn’t recover saved responses from the earlier app/i)).toBeVisible();
  await page.goto(forms + "?start=sample");
  await save(page, "New response while old saves were unreadable");
  await page.goto(forms + "?start=saved");
  await findSaved(page, "Edited while old saves were unreadable");
  await findSaved(page, "New response while old saves were unreadable");
  expect(await old.evaluate(key => localStorage.getItem(key), legacyKey)).toBe(broken);

  await old.evaluate(([key, raw]) => localStorage.setItem(key, raw), [legacyKey, original]);
  await findSaved(page, "Later recoverable old response");
  await expect(page.getByText(/couldn’t recover saved responses from the earlier app/i)).toBeHidden();
});

test("replay history stays bounded across more deletions than it can fingerprint individually", async ({page}) => {
  await page.goto(forms);
  const results = await page.evaluate(async key => {
    const {responseShelf, responseShelfWithWarning} = await import("./response-store.mjs");
    const {demo, makeForm} = await import("./custom-form-model.mjs");
    const data = JSON.stringify(await makeForm(demo, {ready: true, sector: "north", notes: "Churn sentinel"}));
    const rows = Array.from({length: 288}, (_, i) => ({
      id: "00000000-0000-4000-8000-" + i.toString(16).padStart(12, "0"),
      updated: new Date(Date.UTC(2020, 1, 1) + i).toISOString(), title: demo.title, data,
    }));
    for (let i = 0; i < rows.length; i += 24) {
      localStorage.setItem(key, JSON.stringify(rows.slice(i, i + 24)));
      await responseShelf(() => []); // Delete this batch, including any pending imports.
    }
    localStorage.removeItem(key);
    await responseShelf();
    const history = await new Promise((resolve, reject) => {
      const open = indexedDB.open("scribe.saved-responses");
      open.onerror = () => reject(open.error);
      open.onsuccess = () => {
        const db = open.result;
        const get = db.transaction("shelf").objectStore("shelf").get("legacy-history");
        get.onsuccess = () => { db.close(); resolve(get.result); };
        get.onerror = () => { db.close(); reject(get.error); };
      };
    });
    // Replay both an evicted fingerprint and a recent one alongside a new save.
    const newer = {...rows[0], id: "bead0000-0000-4000-8000-00000000cafe", updated: "2026-01-01T00:00:00.000Z"};
    const unseen = {...rows[7], id: "bead0000-0000-4000-8000-00000000bead", updated: "2019-01-01T00:00:00.000Z"};
    localStorage.setItem(key, JSON.stringify([rows[0], rows.at(-1), newer, unseen]));
    const {rows: recovered, warning} = await responseShelfWithWarning();
    return {
      timestamps: recovered.map(row => row.updated),
      warning,
      fingerprints: history.entries.length,
      filterBytes: history.bits.byteLength,
      through: history.through,
      serialized: JSON.stringify(history.entries),
    };
  }, legacyKey);
  expect(results.timestamps).toEqual(["2026-01-01T00:00:00.000Z", "2019-01-01T00:00:00.000Z"]);
  expect(results.warning).toContain("Open them in the earlier app");
  expect(results.fingerprints).toBe(256);
  expect(results.filterBytes).toBe(8192);
  expect(results.through).toBe(Date.UTC(2020, 1, 1) + 31);
  expect(results.serialized.length + results.filterBytes).toBeLessThan(32 * 1024);
  expect(results.serialized).not.toContain("Churn sentinel");
});
