import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, serviceWorkers: "block" });
const packaged = "http://127.0.0.1:4187/";
const body = Array.from({length: 12}, (_, i) => `Line ${i+1}: Three mock kits staged at North Relay.`).join("\n");

async function fill(page, key, value) {
  await page.locator("#ics-" + key).fill(value);
}
async function open(page, bytes, name) {
  await page.locator("#file").setInputFiles({name,buffer:bytes,mimeType:"application/vnd.scribe"});
  await expect(page.locator("#meta")).toContainText(name);
  await expect(page.locator("#viewport svg")).toBeVisible();
}
async function save(page) {
  const started = page.waitForEvent("download");
  await page.getByRole("button",{name:"Save .sbrd",exact:true}).last().tap();
  const file = await started;
  return readFileSync(await file.path());
}

const wasm = await WebAssembly.instantiate(readFileSync(new URL("../../app/web/scribe_core.wasm", import.meta.url)));
const core = wasm.instance.exports;
function inspect(bytes, complete = true) {
  const input = core.scribe_in(bytes.length);
  new Uint8Array(core.memory.buffer, input, bytes.length).set(bytes);
  const out = core.scribe_form_read(bytes.length, complete ? 1 : 0);
  const len = new DataView(core.memory.buffer).getUint32(out,true);
  return JSON.parse(Buffer.from(new Uint8Array(core.memory.buffer,out+4,len)));
}

test("touch editor saves typed ICS-213 fields, reopens them, and saves a separate linked reply", async ({page,browser}) => {
  await page.goto(packaged);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.getByRole("button",{name:"Fill a form",exact:true}).tap();
  for (const [key,value] of Object.entries({to:"North Relay",from:"Field Desk",subject:"Battery kits",
    date:"2026-11-11",time:"19:42",message:body})) await fill(page,key,value);
  const height = await page.locator("#ics-message").evaluate(e=>[e.clientHeight,e.scrollHeight,getComputedStyle(e).overflowY]);
  expect(height[1]).toBeLessThanOrEqual(height[0]+1);
  expect(height[2]).toBe("hidden");
  await page.getByRole("button",{name:"Expand message"}).tap();
  await page.setViewportSize({width:390,height:465}); // keyboard-like reduced height; not a device keyboard test
  await expect(page.locator("#form-editor")).toHaveClass(/ics-expanded/);
  await fill(page,"message",body+"\nFinal line");
  await page.getByRole("button",{name:"Back to form"}).tap();
  await expect(page.locator("#ics-message")).toHaveValue(body+"\nFinal line");
  await page.setViewportSize({width:390,height:844});
  await page.getByRole("button",{name:"Preview filled fields"}).tap();
  await expect(page.locator("#form-readback")).toContainText("Final line");
  await expect(page.locator("#form-feedback")).toContainText(/\d+ B/);
  const original = await save(page);
  const parsed = inspect(original);
  expect(parsed.fields).toEqual({to:"North Relay",from:"Field Desk",subject:"Battery kits",
    date:"2026-11-11",time:"1942Z",message:body+"\nFinal line"});
  expect(inspect(original,false)).toBeNull();

  const context = await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:"block"});
  try {
    const second = await context.newPage();
    await second.goto(packaged);
    await expect(second.locator("#ex-grid button").first()).toBeAttached();
    await open(second,original,"drill.sbrd");
    const originalDownload = second.waitForEvent("download");
    await second.locator("#save").tap();
    expect(readFileSync(await (await originalDownload).path())).toEqual(original);
    await second.getByRole("button",{name:"Read form fields"}).tap();
    await expect(second.locator("#form-readback")).toContainText("1942Z");
    await second.getByRole("button",{name:"Draft linked reply"}).tap();
    await fill(second,"reply","Received all three kits.\nMock receipt only.");
    await fill(second,"replied_name","North Relay");
    await second.getByRole("button",{name:"Preview filled fields"}).tap();
    const reply = await save(second);
    const reread = inspect(reply);
    expect(reread.fields).toEqual({reply:"Received all three kits.\nMock receipt only.",replied_name:"North Relay"});
    expect(reread.references).toHaveLength(1);
    expect(reread.references[0].relation).toBe(0);
    expect(reread.references[0].target).toBe(parsed.reply4.slice(2));
    await second.getByRole("button",{name:"Close",exact:true}).last().tap();
    await open(second,reply,"linked-reply.sbrd");
    await second.getByRole("button",{name:"Read form fields"}).tap();
    await expect(second.locator("#form-readback")).toContainText("Mock receipt only.");
    expect(inspect(original)).toEqual(parsed);
  } finally {await context.close();}
});

test("registry chooses ICS-214 row fields and SKYWARN typed controls", async ({page}) => {
  await page.goto(packaged);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.getByRole("button",{name:"Fill a form",exact:true}).tap();
  await page.locator("#form-select").selectOption("2");
  await fill(page,"name","North Relay");
  const add = page.getByRole("button",{name:/Add row.*Activity Log/i});
  await add.tap();
  await fill(page,"log-0-date","2026-11-11");
  await fill(page,"log-0-time","19:42");
  await fill(page,"log-0-activity","Staged mock kits.");
  await add.tap();
  await fill(page,"log-1-activity","Second entry.");
  await page.getByRole("button",{name:"Preview filled fields"}).tap();
  await expect(page.locator("#form-readback")).toContainText("Second entry.");
  const log = await save(page);
  expect(inspect(log)).toMatchObject({form:2,reply4:null,fields:{name:"North Relay",
    log:[{date:"2026-11-11",time:"1942Z",activity:"Staged mock kits."},{activity:"Second entry."}]}});
  await page.getByRole("button",{name:"Close",exact:true}).last().tap();
  await open(page,log,"activity-log.sbrd");
  await page.getByRole("button",{name:"Read form fields"}).tap();
  await expect(page.getByRole("button",{name:"Draft linked reply"})).toBeHidden();
  await expect(page.locator("#form-readback")).toContainText("Staged mock kits.");
  await page.getByRole("button",{name:"Close",exact:true}).last().tap();

  await page.getByRole("button",{name:"Fill a form",exact:true}).tap();
  await page.locator("#form-select").selectOption("10");
  await page.locator("#ics-event").selectOption({label:"Hail"});
  await fill(page,"latlon","35.12345, -82.12345");
  await fill(page,"wind_mph","42");
  await page.locator("#ics-wind_basis").selectOption({label:"estimated"});
  await page.getByRole("button",{name:"Preview filled fields"}).tap();
  await expect(page.locator("#form-readback")).toContainText("Hail");
  const sky = await save(page);
  expect(inspect(sky)).toMatchObject({form:10,reply4:null,fields:{
    event:"Hail",latlon:"35.12345, -82.12345",wind_mph:"42",wind_basis:"estimated"}});
});

test("optional checkboxes distinguish Yes, No and unanswered", async ({page}) => {
  await page.goto(packaged);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.getByRole("button",{name:"Fill a form",exact:true}).tap();
  await page.locator("#form-select").selectOption("5");
  const bool = page.locator("#ics-aviation");
  const include = page.locator("#ics-aviation-include");
  await expect(bool).toBeDisabled();
  await include.tap();
  await expect(bool).toBeEnabled();
  await expect(bool).not.toBeChecked();
  await page.getByRole("button",{name:"Preview filled fields"}).tap();
  expect(inspect(await save(page)).fields).toEqual({aviation:"No"});
  await page.getByRole("button",{name:"Back to fields"}).tap();
  await bool.tap();
  await page.getByRole("button",{name:"Preview filled fields"}).tap();
  expect(inspect(await save(page)).fields).toEqual({aviation:"Yes"});
  await page.getByRole("button",{name:"Back to fields"}).tap();
  await include.tap();
  await fill(page,"incident_name","Drill Delta");
  await page.getByRole("button",{name:"Preview filled fields"}).tap();
  expect(inspect(await save(page)).fields).toEqual({incident_name:"Drill Delta"});
});
