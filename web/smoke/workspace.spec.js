import {expect, test} from "@playwright/test";
import {readFile} from "node:fs/promises";

const app = "http://127.0.0.1:4187/";
test.use({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true});
async function radioStub(page) {
  await page.addInitScript(() => {
    window.radioCalls = [];
    window.__TAURI_INTERNALS__ = {invoke: async (name, args) => {
      if (name.startsWith("plugin:scribefm|")) window.radioCalls.push({name, args});
      if (name.endsWith("|poll")) return {listening: true, events: []};
      return null;
    }};
  });
}
async function station(page, name, call = "TEST/P") {
  await page.getByRole("button", {name: "My station"}).tap();
  const dialog = page.getByRole("dialog", {name: "My station"});
  await dialog.getByLabel("Callsign").fill(call);
  await dialog.getByLabel("Operator name").fill(name);
  await dialog.getByRole("button", {name: "Save station"}).tap();
}
const sent = page => page.evaluate(() => window.radioCalls.filter(c => c.name.includes("|transmit")));
async function decodeDocument(bytes) {
  const {instance: {exports: wasm}} = await WebAssembly.instantiate(await readFile(new URL("../../app/web/scribe_core.wasm", import.meta.url)));
  const input = wasm.scribe_in(bytes.length);
  new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
  const ptr = wasm.scribe_doc(bytes.length);
  const size = new DataView(wasm.memory.buffer).getUint32(ptr, true);
  return JSON.parse(new TextDecoder().decode(new Uint8Array(wasm.memory.buffer, ptr + 4, size)));
}
async function onScreen(locator) {
  await expect(locator).toBeInViewport({ratio: 1});
  expect(await locator.evaluate(node => {
    const b = node.getBoundingClientRect();
    return node.contains(document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2));
  })).toBe(true);
}

test("phone workspace exposes modes and keeps an open canvas through gallery, radio and template visits", async ({page}) => {
  await page.setViewportSize({width: 320, height: 568});
  await page.goto(app);
  await expect(page.locator("#startup")).toBeHidden();
  for (const name of ["Listen", "Send", "Chat"]) {
    await onScreen(page.getByRole("link", {name, exact: true}));
  }
  for (const name of ["Designer", "Templates", "Custom forms"]) {
    await onScreen(page.getByRole("navigation", {name: "Main navigation"}).getByRole("link", {name, exact: true}));
  }
  await page.getByRole("link", {name: "Browse examples", exact: true}).tap();
  await page.locator("#ex-search").fill("pie");
  await page.getByRole("button", {name: /chart pie/i}).tap();
  await expect(page.locator("#viewport svg")).toBeVisible();
  await page.getByRole("link", {name: "Designer", exact: true}).tap();
  await page.locator("#add-layer").tap();
  await page.getByRole("link", {name: "Radio", exact: true}).tap();
  await expect(page.getByRole("button", {name: "Listen", exact: true})).toBeVisible();
  await page.getByRole("link", {name: "Chat", exact: true}).tap();
  await expect(page.getByRole("heading", {name: "Conversations"})).toBeVisible();
  await page.getByRole("link", {name: "Templates", exact: true}).tap();
  await expect(page.locator("#template-picture svg")).toBeVisible();
  await page.getByRole("link", {name: "Designer", exact: true}).tap();
  await expect(page.locator("#layers li")).toHaveCount(2);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test("favorite template stores blank station fields, uses current station details and reviews before sending", async ({page}) => {
  await radioStub(page);
  await page.goto(app + "#templates");
  await station(page, "Rowan", "W1AW");
  await page.getByLabel("Find a template").fill("POTA");
  await page.getByLabel("Contact callsign").fill("K2XYZ");
  await page.getByLabel("Band", {exact:true}).fill("20 m");
  await page.getByLabel("Setup name").fill("Park contact");
  await page.getByRole("button", {name: "Favorite", exact: true}).tap();
  await expect(page.locator("#card-status")).toContainText("favorite");
  const slots = await page.evaluate(() => {
    const key = "scribe.card-presets.v1", rows = JSON.parse(localStorage.getItem(key));
    const stored = {...rows[0].spec.slots};
    // A pre-R7 favorite can still have saved station and contact overrides.
    Object.assign(rows[0].spec.slots, { call: "W1AW", name: "Rowan", their_call: "K2XYZ" });
    localStorage.setItem(key, JSON.stringify(rows));
    return stored;
  });
  expect(slots).toEqual({band: "20 m"});
  await page.reload();
  await station(page, "Alex", "K2XYZ");
  await page.getByRole("link", {name: "Designer", exact: true}).tap();
  await page.locator("#add-layer").tap();
  await page.getByRole("link", {name:"Workspace", exact:true}).tap();
  await page.locator("#quick-pick").selectOption({label: "Park contact"});
  await expect(page.getByLabel("Contact callsign")).toHaveValue("");
  await expect(page.locator("#slot-call")).toHaveValue("K2XYZ");
  await expect(page.getByLabel("Band", {exact:true})).toHaveValue("20 m");
  await expect(page.locator("#slot-name")).toHaveValue("Alex");
  await page.getByRole("button", {name: "Review & send"}).tap();
  const review = page.getByRole("region", {name: "Review before sending"});
  await expect(review.locator("svg")).toBeVisible();
  await expect(review).toContainText("Park contact");
  await expect(review).toContainText("K2XYZ");
  expect(await sent(page)).toEqual([]);
  await review.getByRole("button", {name: "Back"}).tap();
  expect(await sent(page)).toEqual([]);
  await page.getByRole("button", {name: "Send bulletin", exact: true}).tap();
  await review.getByRole("button", {name: "Confirm send"}).tap();
  await expect.poll(async () => (await sent(page)).map(c => c.name)).toEqual(["plugin:scribefm|transmit"]);
  await page.getByRole("link", {name: "Designer", exact: true}).tap();
  await expect(page.locator("#layers li")).toHaveCount(2);
  await page.locator("#send-current").tap();
  await expect(page.locator("#radio-source")).toHaveText("Open document · drawing");
});

test("the send screen restores an example link and history keeps the correct document", async ({page}) => {
  await page.goto(app + "?example=chart_bars#send");
  await expect(page.locator("#radio-source")).toHaveText("Open document · chart_bars");
  await page.getByRole("link", {name:"Workspace", exact:true}).tap();
  await page.getByRole("link", {name:"Browse examples", exact:true}).tap();
  await page.getByRole("button", {name:/chart pie/i}).tap();
  await expect(page.locator("#document-title")).toHaveText("chart pie");
  await page.goBack();
  await expect(page.locator("#examples")).toBeVisible();
  await page.goBack();
  await page.goBack();
  await expect(page.locator("#radio-source")).toHaveText("Open document · chart_bars");
});

test("favorite form uses profile and saved defaults only on new responses", async ({page}) => {
  await page.goto(app + "custom-forms.html?start=design");
  await station(page, "Rowan", "W1AW");
  await page.getByLabel("Form title").fill("Station update");
  await page.getByLabel("Field label").fill("Operator name");
  await page.getByLabel("Field key").fill("operator_name");
  await page.getByLabel("Pin in library").check();
  await page.getByRole("button", {name: "Save to library"}).tap();
  await page.getByRole("link", {name:"Back to SCRIBE"}).tap();
  const pick = page.locator("#quick-pick optgroup[label='Favorite forms'] option");
  await page.locator("#quick-pick").selectOption(await pick.getAttribute("value"));
  await page.getByRole("button", {name: "Forms home"}).tap();
  await page.getByLabel("Favorites only").check();
  await page.getByRole("button", {name: "Fill Station update", exact: true}).tap();
  const operator = page.getByRole("textbox", {name: "Operator name"});
  await expect(operator).toHaveValue("Rowan");
  await operator.fill("Field operator");
  await page.getByRole("button", {name: "Use answers as defaults"}).tap();
  await page.getByRole("button", {name: "Save in SCRIBE"}).tap();
  await page.getByRole("button", {name: "Forms home"}).tap();
  await page.getByRole("button", {name: "Fill Station update", exact: true}).tap();
  await expect(operator).toHaveValue("Rowan");
  expect(await page.evaluate(() => Object.values(JSON.parse(localStorage.getItem("scribe.form-defaults.v1")))))
    .toEqual([{}]);
  await station(page, "Alex", "K2XYZ");
  await page.getByRole("button", {name: "Saved responses", exact: true}).tap();
  await page.getByRole("button", {name: "Open response"}).tap();
  await expect(operator).toHaveValue("Field operator");
});

test("reviewed answers travel as a standalone readable document and survive a cancelled send", async ({page}, testInfo) => {
  await radioStub(page);
  await page.goto(app);
  await station(page, "Rowan");
  await page.getByRole("link", {name: "Fill sample survey"}).tap();
  await page.getByRole("radio", {name: "No", exact: true}).check();
  await page.getByRole("checkbox", {name: "Battery"}).check();
  await page.getByRole("group", {name: "Exercise sector (required)"}).getByRole("combobox").selectOption("north");
  await page.getByRole("textbox", {name: "Exercise notes"}).fill("All present.\nKeep both lines.");
  await page.getByRole("button", {name: "Preview answers"}).tap();
  await page.getByRole("button", {name: "Review & send"}).tap();
  await expect(page.locator("#radio-source")).toContainText("Lantern Ridge exercise survey");
  const review = page.getByRole("region", {name: "Review before sending"});
  await expect(review.locator("#review-font-note pre")).toContainText("All present.");
  await expect(review.locator("svg")).toBeVisible();
  await review.getByRole("button", {name: "Back"}).tap();
  expect(await sent(page)).toEqual([]);
  await page.getByRole("link", {name: "Back to answers"}).tap();
  await expect(page.getByRole("textbox", {name: "Exercise notes"})).toHaveValue("All present.\nKeep both lines.");
  await page.getByRole("button", {name: "Review & send"}).tap();
  await expect(page.locator("#radio-source")).toContainText("Lantern Ridge");
  await review.getByRole("button", {name: "Confirm send"}).tap();
  await expect.poll(() => sent(page)).toHaveLength(1);
  const calls = await sent(page);
  expect(calls).toHaveLength(1);
  const bytes = Buffer.from(calls[0].args.documentB64, "base64");
  expect(bytes.subarray(1,5).toString()).toBe("SCRB");
  const receiver = await page.context().newPage();
  await receiver.goto(app);
  await expect(receiver.locator("#newdoc")).toBeEnabled();
  await receiver.locator("#file").setInputFiles({name:"field-report.sbrd",mimeType:"application/vnd.scribe",buffer:bytes});
  await expect(receiver.locator("#viewport svg")).toBeVisible();
  const download = receiver.waitForEvent("download");
  await receiver.locator("#save").click();
  const file = await download;
  const path = testInfo.outputPath(file.suggestedFilename());
  expect(path).toMatch(/\.sbrd$/u);
  await file.saveAs(path);
  expect(await readFile(path)).toEqual(bytes);
  await receiver.reload();
  await expect(receiver.locator("#newdoc")).toBeEnabled();
  await receiver.locator("#file").setInputFiles(path);
  await expect(receiver.locator("#viewport svg")).toBeVisible();
  const document = await decodeDocument(bytes);
  const lines = document.chunks.flatMap(c => c.ops).filter(op => op[0] === "TEXT").map(op => op[2]);
  expect(lines.join(" ")).toBe(["Lantern Ridge exercise survey", "Ready to relay?", "No", "Resources available",
    "Battery", "Exercise sector", "North", "Relay point", "Not answered", "Exercise notes",
    "All present.", "Keep both lines."].join(" "));
  expect(lines.slice(-2)).toEqual(["All present.", "Keep both lines."]);
});

test("reviewing a second survey keeps both unsaved drafts through Back, reload and the Forms shelf", async ({page}) => {
  await radioStub(page);
  await page.goto(app);
  await station(page, "Rowan");
  await page.getByRole("link", {name: "Fill sample survey"}).tap();
  const sector = page.getByRole("group", {name: "Exercise sector (required)"}).getByRole("combobox");
  const notes = page.getByRole("textbox", {name: "Exercise notes"});
  const review = page.getByRole("region", {name: "Review before sending"});
  for (const value of ["north", "south"]) {
    if (value === "south") {
      await page.getByRole("link", {name: "Use a form"}).tap();
      await page.getByRole("button", {name: "Fill sample survey"}).tap();
    }
    await page.getByRole("radio", {name: "Yes", exact: true}).check();
    await sector.selectOption(value);
    await notes.fill("Draft for " + value);
    await page.getByRole("button", {name: "Review & send"}).tap();
    await review.getByRole("button", {name: "Back"}).tap();
  }
  await page.goBack();
  await page.reload();
  await expect(notes).toHaveValue("Draft for south");
  await page.goBack();
  await page.getByRole("link", {name: "Back to answers"}).tap();
  await expect(notes).toHaveValue("Draft for north");
  await page.getByRole("button", {name: "Forms home"}).tap();
  const drafts = page.getByRole("region", {name: "Reviewed in this tab"});
  const south = drafts.getByRole("listitem").filter({hasText: "South"});
  await expect(drafts.getByRole("listitem")).toHaveCount(2);
  await south.getByRole("button", {name: "Back to answers"}).tap();
  await expect(sector).toHaveValue("south");
  await page.getByRole("button", {name: "Saved responses", exact: true}).tap();
  await expect(page.getByText("No saved responses yet.")).toBeVisible();
  await page.getByRole("button", {name: "Forms home"}).tap();
  page.once("dialog", dialog => dialog.accept());
  await south.getByRole("button", {name: "Remove review"}).tap();
  await expect(drafts.getByRole("listitem")).toHaveCount(1);
  await expect(drafts).toContainText("North");
});

test("native chat keeps the draft on cancel and hands the reviewed text to the existing transport once", async ({page}) => {
  await radioStub(page);
  await page.goto(app + "#fm-chat");
  await page.getByLabel("Station callsign").fill("TEST");
  await page.getByLabel("Message", {exact:true}).fill("At the meeting point.");
  const send = page.getByRole("button", {name: "Send text", exact: true});
  await send.tap();
  const review = page.getByRole("region", {name: "Review before sending"});
  await expect(review).toContainText("At the meeting point.");
  await review.getByRole("button", {name: "Back"}).tap();
  expect(await sent(page)).toEqual([]);
  await expect(page.locator("#fm-text")).toHaveValue("At the meeting point.");
  await send.tap();
  await review.getByRole("button", {name: "Confirm send"}).tap();
  await expect.poll(() => sent(page)).toHaveLength(1);
  expect((await sent(page))[0].args.text).toBe("At the meeting point.");
  await expect(page.locator("#fm-text-log")).toContainText("TEST (you)");
});

test("web chat plays only after review and the packaged receiver decodes the original plain text", async ({page, context}) => {
  await page.goto(app + "#fm-chat");
  await page.getByLabel("Transmitting callsign").fill("TEST");
  await page.getByLabel("Message", {exact:true}).fill("Field team ready");
  await page.evaluate(() => {
    // Capture the generated waveform without routing it to a physical audio output.
    AudioBufferSourceNode.prototype.start = function() { window.chatPcm = Array.from(this.buffer.getChannelData(0)); };
  });
  await page.getByRole("button", {name:"Send text"}).tap();
  expect(await page.evaluate(() => window.chatPcm)).toBeUndefined();
  await page.getByRole("region",{name:"Review before sending"}).getByRole("button", {name:"Confirm send"}).tap();
  await expect(page.locator("#rx-status")).toContainText("Playing text");
  const pcm = await page.evaluate(() => window.chatPcm);
  await page.getByRole("button", {name:"Stop playback"}).tap();
  const rx = await context.newPage();
  await rx.goto(app + "#fm-chat");
  await rx.evaluate(pcm => {
    let ctx;
    const Audio = window.AudioContext;
    window.AudioContext = class extends Audio { constructor(...args) { super(...args); ctx = this; } };
    navigator.mediaDevices.getUserMedia = async () => {
      const dest = ctx.createMediaStreamDestination(), source = ctx.createBufferSource();
      source.buffer = ctx.createBuffer(1, pcm.length + 8000, 8000);
      source.buffer.copyToChannel(Float32Array.from(pcm), 0, 4000);
      source.connect(dest); source.loop = true;
      window.playFixture = () => source.start();
      return dest.stream;
    };
  }, pcm);
  await rx.getByRole("button", {name:"Listen", exact:true}).tap();
  await expect(rx.locator("#rx-status")).toContainText(/^Listening (on|for SCRIBE)/);
  await rx.evaluate(() => window.playFixture());
  await expect(rx.locator("#fm-text-log")).toContainText("Field team ready", {timeout:15000});
  await rx.getByRole("button", {name:"Stop listening"}).tap();
});

test("international and multipage forms send native text readable on a fresh receiver", async ({page}) => {
  await radioStub(page);
  await page.goto(app + "custom-forms.html");
  await station(page, "Rowan", "TEST");
  const data = await page.evaluate(async () => {
    const {makeForm} = await import("./custom-form-model.mjs");
    const schema = {title:"Field log", fields:[
      {id:"place",label:"Place",type:"text",required:true},
      {id:"notes",label:"Observations",type:"long",required:false},
    ]};
    return JSON.stringify(await makeForm(schema, {place:"Dépôt", notes:"Report line\n".repeat(36) + "東京 🧭"}));
  });
  await page.locator("#open-form").setInputFiles({name:"log.json",mimeType:"application/json",buffer:Buffer.from(data)});
  await page.getByRole("button", {name:"Preview answers"}).tap();
  await page.getByRole("button", {name:"Review & send"}).tap();
  await expect(page.locator("#radio-source")).toContainText("Field log");
  const review = page.getByRole("region", {name:"Review before sending"});
  await expect(review.locator("svg image")).toHaveCount(0);
  await expect(review.locator("#review-font-note pre")).toContainText("Dépôt");
  await expect(review.locator("pre")).toContainText("Dépôt");
  await expect(review.locator("pre")).toContainText("東京 🧭");
  const pages = review.getByRole("combobox", {name:"Page to review"});
  expect(await pages.locator("option").count()).toBeGreaterThan(1);
  await pages.selectOption({index:1});
  await expect(review.locator("svg image")).toHaveCount(0);
  await review.getByRole("button", {name:"Confirm send"}).tap();
  await expect.poll(() => sent(page)).toHaveLength(1);
  const bytes = Buffer.from((await sent(page))[0].args.documentB64, "base64");
  const doc = await decodeDocument(bytes);
  const ops = doc.chunks.flatMap(chunk => chunk.ops || []);
  expect(ops.filter(op => op[0] === "IMAGE")).toHaveLength(0);
  expect(doc.caps & 128).toBe(0);
  expect(ops.filter(op => op[0] === "TEXT").map(op => op[2])).toEqual(expect.arrayContaining(["Dépôt", "東京 🧭"]));
  const receiver = await page.context().newPage();
  for (const url of [app, "/"]) {
    await receiver.goto(url);
    if (url === app) await expect(receiver.locator("#newdoc")).toBeEnabled();
    else await expect(receiver.locator("#picture svg.recv")).toBeVisible();
    await receiver.locator("#file").setInputFiles({name:"log.sbrd",mimeType:"application/vnd.scribe",buffer:bytes});
    await receiver.locator("#document-text summary").click();
    await expect(receiver.locator("#document-text pre")).toContainText("Dépôt");
    await expect(receiver.locator("#document-text pre")).toContainText("東京 🧭");
  }
  await page.getByRole("link", {name:"Back to answers"}).tap();
  await expect(page.getByRole("textbox", {name:"Place"})).toHaveValue("Dépôt");
  await page.getByRole("button", {name:"Save in SCRIBE"}).tap();
  await page.getByRole("button", {name:"Open response"}).tap();
  await expect(page.getByRole("textbox", {name:"Place"})).toHaveValue("Dépôt");
});

for (const background of ["chart_bars", ""]) {
  test(`desktop exports the confirmed response with ${background || "no document"} open`, async ({page, browser}) => {
    await radioStub(page);
    await page.goto(app + "?desktop=1" + (background ? "&example=" + background : "") + "#send");
    if (background) await expect(page.locator("#radio-source")).toContainText(background);
    await page.locator("#send-transport").selectOption("fm");
    await page.locator("#fm-call").fill("TEST");
    await page.getByRole("link", {name:"Workspace", exact:true}).click();
    await page.getByRole("link", {name:"Fill sample survey"}).click();
    const form = page.frameLocator("#desktop-forms");
    await form.getByRole("radio", {name:"Yes", exact:true}).check();
    await form.getByRole("group", {name:"Exercise sector (required)"}).getByRole("combobox").selectOption("north");
    const answer = "Dépôt\tBlue\n\n東京 🧭";
    await form.getByRole("textbox", {name:"Exercise notes"}).fill(answer);
    await form.getByRole("button", {name:"Review & send"}).click();
    const review = page.getByRole("region", {name:"Review before sending"});
    await expect(review.locator("pre")).toBeVisible();
    expect(await review.locator("pre").textContent()).toContain(answer);
    await expect(page.getByRole("region", {name:"QUILL receive pane"})).toBeVisible();
    await review.getByRole("button", {name:"Confirm send"}).click();
    await expect.poll(() => sent(page)).toHaveLength(1);
    const [{args}] = await sent(page);
    await page.getByRole("link", {name:"View document"}).click();
    await expect(page.locator("#document-title")).toHaveText("Lantern Ridge exercise survey");
    const download = page.waitForEvent("download");
    await page.getByRole("button", {name:"Save .sbrd", exact:true}).click();
    const file = await download;
    expect(file.suggestedFilename()).toBe("Lantern Ridge exercise survey.sbrd");
    // The sent copy is the trimmed air snapshot; the saved file is the exact local card.
    expect(Buffer.from(args.documentB64, "base64").subarray(0, 8)).toEqual(Buffer.from([137, 83, 67, 82, 66, 13, 10, 26]));
    const reader = await browser.newPage();
    try {
      await reader.goto(app);
      await expect(reader.locator("#ex-grid button").first()).toBeAttached();
      await reader.locator("#file").setInputFiles(await file.path());
      await reader.locator("#document-text summary").click();
      expect(await reader.locator("#document-text pre").textContent()).toContain(answer);
    } finally { await reader.close(); }
  });
}
