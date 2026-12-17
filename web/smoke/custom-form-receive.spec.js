import {test, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";
import {newDrawingDoc} from "../../app/web/editor-model.mjs";

core.initSync({module: readFileSync(new URL("../dist/pkg/scribe_preview_bg.wasm", import.meta.url))});
test.use({serviceWorkers: "block", storageState: {cookies: [], origins: []}});

const title = "Relay report";
const fields = [
  {id: "bands", label: "Bands", role: 0, type: 5, value: ["2 m", "70 cm"]},
  {id: "log", label: 'Log, "quoted"', role: 5, type: 2, value: 'At FN31pr, "ready"\r\nStanding by.'},
  {id: "other", label: "Other", role: 254, type: 1, value: "K2XYZ"},
  {id: "dest", label: "Route", role: 1, type: 4, value: "W1AW"},
  {id: "later", label: "Second route", role: 1, type: 1, value: "K2XYZ"},
  {id: "ready", label: "Ready", role: 0, type: 3, value: false},
];

function card(rows) {
  const doc = newDrawingDoc();
  doc.msg = {from: "K2XYZ"};
  doc.chunks[0].ops.push(["TEXT", [20, 30], "Relay picture"]);
  if (rows) {
    const data = core.encode_custom_form(JSON.stringify({title, fields: rows}), true);
    doc.chunks.push({type: "x", ext_id: 68, data: {$hex: Buffer.from(data).toString("hex")}});
    doc.caps |= 262144;
  }
  return Buffer.from(core.encode(JSON.stringify(doc)));
}

async function openCard(page, bytes, name = "report.sbrd") {
  await page.locator("#file").setInputFiles({name, mimeType: "application/vnd.scribe", buffer: bytes});
}

async function download(page, button) {
  const pending = page.waitForEvent("download");
  await button.click();
  return readFileSync(await (await pending).path());
}

for (const [host, url, picture] of [
  ["Pages", "/", "#picture svg"],
  ["Workspace", "http://127.0.0.1:4187/?example=chart_bars", "#viewport svg"],
]) {
  test(host + " opens, exports and reopens a received form in a fresh profile", async ({page}) => {
    await page.addInitScript(() => localStorage.setItem("scribe.station.v1", JSON.stringify({call: "K2XYZ"})));
    await page.goto(url);
    await expect(page.locator(picture).first()).toBeVisible();
    expect(await page.evaluate(() => localStorage.getItem("scribe.local-custom-forms.v1"))).toBeNull();
    await openCard(page, card(fields));
    const form = page.locator("#received-forms");
    await expect(form.getByRole("heading")).toHaveText(title);
    await expect(form.locator("dt")).toHaveText(fields.map(f => f.label));
    expect(await form.locator("dd").allTextContents()).toEqual([
      "2 m\n70 cm", fields[1].value, "K2XYZ", "W1AW", "K2XYZ", "No",
    ]);
    await expect(form.getByRole("textbox")).toHaveCount(0);
    const csv = await download(page, form.getByRole("button", {name: "Export CSV"}));
    expect(csv.toString()).toBe('Bands,"Log, ""quoted""",Other,Route,Second route,Ready\r\n' +
      '2 m; 70 cm,"At FN31pr, ""ready""\r\nStanding by.",K2XYZ,W1AW,K2XYZ,false\r\n');
    const json = await download(page, form.getByRole("button", {name: "Export JSON"}));
    expect(JSON.parse(json)).toEqual({title, fields: fields.map(({id, ...rest}) => rest)});
    await form.getByRole("button", {name: "Reopen in Custom forms"}).click();
    await expect(page.locator("#fill-title")).toHaveText(title);
    await expect(page.getByRole("checkbox", {name: "2 m", exact: true})).toBeChecked();
    await expect(page.getByRole("checkbox", {name: "70 cm", exact: true})).toBeChecked();
    await expect(page.getByRole("textbox", {name: fields[1].label})).toHaveValue(fields[1].value.replace("\r\n", "\n"));
    await expect(page.getByRole("radio", {name: "No", exact: true})).toBeChecked();
    const schema = await page.evaluate(() =>
      JSON.parse(JSON.parse(localStorage.getItem("scribe.local-custom-forms.v1"))[0].data).schema);
    expect(schema.fields.map(f => f.label)).toEqual(fields.map(f => f.label));
    expect(schema.fields[2].role ?? 0).toBe(0);
    expect(schema.fields[3].role).toBe(1);
  });
}

test("a reply uses the first To role, My station and the original receipt REF", async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({call: "K2XYZ", send: "file"}));
    Object.defineProperty(navigator, "canShare", {value: () => false});
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  const parent = card(fields);
  await openCard(page, parent);
  await expect(page.locator("#received-forms")).toBeVisible();
  await page.locator("#reply-card").click();
  await expect(page.getByLabel("Contact callsign")).toHaveValue("W1AW");
  const reply = JSON.parse(core.decode_json(await download(page, page.locator("#send-card"))));
  expect(reply.msg).toMatchObject({from: "K2XYZ", to: [{call: "W1AW"}]});
  expect(reply.chunks.find(c => c.type === "p").data.$hex).toBe(JSON.parse(core.reply_info(parent)).reply_ref);
});

test("Workspace falls back to the first From role and links the parent drawing", async ({page}) => {
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1", JSON.stringify({call: "K2XYZ"})));
  await page.goto("http://127.0.0.1:4187/?example=chart_bars");
  await expect(page.locator("#viewport svg")).toBeVisible();
  const parent = card([fields[2], {...fields[3], role: 2}, {...fields[4], role: 2}]);
  await openCard(page, parent);
  await expect(page.locator("#received-forms")).toBeVisible();
  await page.locator("#reply").click();
  await expect(page.locator("#document-title")).toContainText("-reply");
  const reply = JSON.parse(core.decode_json(await download(page, page.locator("#save"))));
  expect(reply.msg).toMatchObject({from: "K2XYZ", to: [{call: "W1AW"}]});
  expect(reply.chunks.find(c => c.type === "p").data.$hex).toBe("00" + JSON.parse(core.reply_info(parent)).id);
});

test("large forms stay read-only and a picture-only receipt clears all form actions", async ({page}) => {
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1", "{}"));
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  const many = Array.from({length: 25}, (_, i) => ({...fields[2], id: "f" + i, label: "Field " + i}));
  await openCard(page, card(many));
  const form = page.locator("#received-forms");
  await expect(form.locator("dt")).toHaveCount(25);
  await expect(form.getByRole("button", {name: "Reopen in Custom forms"})).toHaveCount(0);
  await expect(form.getByRole("button", {name: "Export JSON"})).toBeVisible();
  await openCard(page, card(many.slice(0, 24)), "editable.sbrd");
  await expect(form.locator("dt")).toHaveCount(24);
  await expect(form.getByRole("button", {name: "Reopen in Custom forms"})).toBeVisible();
  await openCard(page, card(), "picture.sbrd");
  await expect(page.locator("#name")).toHaveText("picture.sbrd");
  await expect(page.locator("#picture svg path")).not.toHaveCount(0);
  await expect(form).toBeHidden();
  await expect(form.getByRole("button")).toHaveCount(0);
});
