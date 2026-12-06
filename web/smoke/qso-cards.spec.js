import { test, expect, devices } from "@playwright/test";
import { readFileSync } from "node:fs";

test.use({ ...devices["Pixel 7"] });

async function save(page) {
  const next = page.waitForEvent("download");
  await page.locator("#save").tap();
  return readFileSync(await (await next).path());
}

test("QSO palette supplies the fields needed to author a card", async ({page}) => {
  await page.goto("/");
  const palette = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.starter_palette());
  });
  expect(palette.slots).toEqual(expect.arrayContaining([
    expect.objectContaining({id: 1, name: "call", type: "str"}),
    expect.objectContaining({id: 5, name: "date", type: "date"}),
    expect.objectContaining({id: 9, name: "rst_s", type: "rst"}),
    expect.objectContaining({id: 10, name: "rst_r", type: "rst"}),
    expect.objectContaining({id: 12, name: "their_call", type: "str"}),
    expect.objectContaining({id: 34, name: "qsos", type: "qsos"}),
  ]));
  const picker = page.getByLabel("Card design");
  await picker.selectOption("5");
  await expect(page.getByLabel("Your callsign", {exact: true})).toBeVisible();
  await expect(page.getByLabel("Contact callsign", {exact: true})).toBeVisible();
  const multi = palette.templates.find(t => t.slots.includes("qsos"));
  expect(multi).toBeDefined();
  await picker.selectOption(String(multi.id));
  await expect(page.getByRole("button", {name: "Add contact", exact: true})).toBeVisible();
});

test("fill, decorate, reopen and unlock a compact QSO card on a phone", async ({page}, info) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.getByLabel("Card design").selectOption("5");
  await expect(page.locator("#tools")).toBeHidden();
  const call = page.getByLabel("Your callsign", {exact:true});
  await call.fill("W4XAB");
  await page.getByLabel("Contact callsign").fill("W1AW");
  const report = page.getByLabel("Signal report sent");
  await report.fill("5X");
  await expect(page.locator("#save")).toBeDisabled();
  await page.locator("#radio-send").tap();
  await expect(page.locator("#rx-status")).toContainText("Correct the invalid card fields");
  await report.fill("599");
  await page.getByLabel("Signal report received").fill("579");
  await page.getByLabel("UTC", {exact:true}).fill("1432");
  await page.getByLabel("Date", {exact:true}).fill("2026-12-03");
  await page.getByLabel("Band", {exact:true}).fill("20 m");
  await page.getByLabel("Mode", {exact:true}).fill("SSB");
  await page.getByLabel("Theme", {exact:true}).selectOption({label:"Sunset gradient"});
  const svg = page.locator("#picture svg.recv");
  await page.getByLabel("Library symbol").selectOption({label:"star"});
  const before = await svg.innerHTML();
  await page.getByRole("button",{name:"Place symbol"}).tap();
  await svg.tap({position:{x:48,y:33}});
  const artwork = await svg.innerHTML();
  expect(artwork).not.toBe(before);
  await svg.tap({position:{x:48,y:33}});
  await page.keyboard.press("Delete");
  expect(await svg.innerHTML()).toBe(artwork);
  await svg.screenshot({path: info.outputPath("qso-card.png")});
  const original = await save(page);
  const describe = bytes => page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes)));
  }, [...bytes]);
  const compact = await describe(original);
  expect(compact.chunks.map(c=>c.type)).toEqual(["H","x","D"]);
  expect(compact.chunks[1].ext_id).toBe(67);
  expect(compact.chunks[2].ops).toContainEqual(["USE",132,[0,0],16]);
  await page.locator("#new").tap();
  await page.locator("#file").setInputFiles({name:"contact.sbrd",mimeType:"application/octet-stream",buffer:original});
  await expect(call).toHaveValue("W4XAB");
  await expect(report).toHaveValue("599");
  expect(await save(page)).toEqual(original);
  await expect(page.getByLabel("Theme",{exact:true})).toHaveValue("13");
  await expect(svg).toBeVisible();
  expect(await svg.innerHTML()).toBe(artwork);
  await page.getByRole("button",{name:"Open template in editor"}).tap();
  await expect(page.locator("#tools")).toBeVisible();
  const expanded = await describe(await save(page));
  expect(expanded.chunks.some(c=>c.ext_id===67)).toBe(false);
  expect(expanded.chunks.flatMap(c=>c.ops).some(op=>op[0]==="TEXT" && String(op[2]).includes("W4XAB"))).toBe(true);
  expect(await svg.innerHTML()).toBe(artwork);
});

test("every listed QSO layout can be themed, saved and reopened", async ({page}) => {
  await page.goto("/");
  const picker = page.getByLabel("Card design");
  await expect(picker.locator("option")).toHaveCount(27);
  test.setTimeout(180000);
  await expect(picker.locator("optgroup")).toHaveCount(11);
  const options = await picker.locator("option").evaluateAll(items => items.map(o => o.value).filter(Boolean));
  for (const id of options) {
    await picker.selectOption(id);
    await page.getByLabel("Your callsign", {exact:true}).fill("TEST" + id);
    await page.getByLabel("Theme", {exact:true}).selectOption("13");
    const bytes = await save(page);
    await page.locator("#new").tap();
    await page.locator("#file").setInputFiles({name:"bench.sbrd",mimeType:"application/octet-stream",buffer:bytes});
    await expect(picker).toHaveValue(id);
    await expect(page.getByLabel("Your callsign", {exact:true})).toHaveValue("TEST" + id);
    expect(await save(page)).toEqual(bytes);
  }
});

test.describe("first visit", () => {
  test.use({ serviceWorkers: "block" });

  test("a late gallery download keeps the card already being filled in", async ({page}) => {
    let deliverSample;
    const pending = new Promise(resolve => { deliverSample = resolve; });
    await page.route("**/samples/qsl.sbrd", async route => {
      await pending;
      await route.fulfill({body: readFileSync(new URL("../dist/samples/qsl.sbrd", import.meta.url))});
    });
    const requested = page.waitForRequest("**/samples/qsl.sbrd");
    await page.goto("/", {waitUntil: "domcontentloaded"});
    await requested;
    await page.getByLabel("Card design").selectOption("4");
    const call = page.getByLabel("Your callsign", {exact:true});
    await call.fill("TEST4");
    const displayed = await save(page);
    const downloaded = page.waitForResponse("**/samples/qsl.sbrd");
    deliverSample();
    await (await downloaded).finished();
    // A round trip through the UI allows the fetch continuation to update the drawing.
    expect(await save(page)).toEqual(displayed);
    await expect(call).toHaveValue("TEST4");
  });
});

test("search the library and save user-entered multi-contact rows", async ({page}) => {
  await page.goto("/");
  const design = page.getByLabel("Card design");
  await expect(design.locator("option")).toHaveCount(27);
  const multi = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.starter_palette()).templates.find(t => t.slots.includes("qsos"));
  });
  await page.getByLabel("Find a template").fill(multi.label);
  await expect(design.locator("option")).toHaveCount(2);
  await design.selectOption(String(multi.id));
  await expect(page.locator("#template-cost")).toContainText("Expanded");
  await page.getByRole("button",{name:"Add contact"}).click();
  const row = page.getByRole("group",{name:"Contact 1"});
  for (const [i,value] of ["KA0XTT","1430","20 m","CW","579","599"].entries())
    await row.locator("input").nth(i).fill(value);
  const bytes = await save(page);
  await page.locator("#new").click();
  await page.locator("#file").setInputFiles({name:"multi.sbrd",mimeType:"application/octet-stream",buffer:bytes});
  await expect(row.getByLabel("Callsign")).toHaveValue("KA0XTT");
  await expect(page.getByLabel("Your callsign",{exact:true})).toBeEmpty();
  expect(await save(page)).toEqual(bytes);
});
