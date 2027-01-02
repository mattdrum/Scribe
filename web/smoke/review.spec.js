import { expectAirSize } from "./air-size.mjs";
import { test, expect } from "@playwright/test";
import { openAdvanced } from "./tool-helper.mjs";
import { createHash, generateKeyPairSync, sign } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import * as core from "../dist/pkg/scribe_preview.js";
import { blankDoc } from "../model.js";

const file = path => fileURLToPath(new URL(path, import.meta.url));
core.initSync({ module: readFileSync(file("../dist/pkg/scribe_preview_bg.wasm")) });
const sha = data => createHash("sha256").update(data).digest("hex");
const encode = doc => Buffer.from(core.encode(JSON.stringify(doc)));
const decode = data => JSON.parse(core.decode_json(data));
const gallery = file("../../app/web/examples/");

async function opened(page) {
  await page.goto("/");
  await expect(page.locator("#name")).toHaveText("QSL card");
  await expectAirSize(page);
}

async function load(page, name, buffer) {
  await page.locator("#file").setInputFiles({ name, mimeType: "application/octet-stream", buffer });
  await expect(page.locator("#name")).toHaveText(name);
}

async function download(page, selector) {
  const event = page.waitForEvent("download");
  await page.locator(selector).click();
  if (selector === "#save-new") await page.getByRole("button", { name: "Save copy" }).click();
  return readFileSync(await (await event).path());
}

async function shot(page, info, name) {
  await page.screenshot({ path: info.outputPath(name + ".png") });
}

function mapDoc(flags) {
  const doc = blankDoc(480, 360);
  doc.caps = 65;
  doc.chunks[1].ops = [
    ["MAPVIEW", [10, 10], 460, 340, 3700000, -8400000, 3500000, -8200000, 0, 0],
    ["MOPT", flags, 0, 0],
    ["MTEXT", 3600000, -8300000, 0, "Alpha"],
    ["MTEXT", 3600000, -8300000, 0, "Bravo"],
  ];
  return doc;
}

function signedMap() {
  const doc = mapDoc(1);
  doc.caps |= 1024;
  const original = encode(doc);
  const { privateKey, publicKey } = generateKeyPairSync("ed25519");
  const key = publicKey.export({ type: "spki", format: "der" }).subarray(-32);
  const signature = sign(null, original.subarray(8), privateKey);
  doc.chunks.push({ type: "r", cmode: 0, ops: [["SIG", 1, "TEST", { $hex: key.toString("hex") }, { $hex: signature.toString("hex") }]] });
  return encode(doc);
}

test("map label leader and collision layout agree across renderers", async ({ page }, info) => {
  await opened(page);
  for (const flags of [0, 1]) {
    const bytes = encode(mapDoc(flags));
    const input = info.outputPath("map-" + flags + ".sbrd");
    const output = info.outputPath("map-" + flags + ".svg");
    writeFileSync(input, bytes);
    execFileSync(file("../scribe-wasm/target/release/dump_rgba"), ["--svg", input, output]);
    const svg = readFileSync(output, "utf8");
    for (let run = 0; run < 2; run++) expect(core.svg(bytes)).toBe(svg);
    // Native SVG with placement disabled and the reference Hershey bearings.
    // The shared map clip is now emitted once rather than once per draw.
    if (!flags) {
      expect(svg.match(/<clipPath /g)).toHaveLength(1);
      // Python MTEXT at (240, 180) starts 5 units east with a 12-unit
      // cap height centred in a 15-unit line. Check the first A stroke.
      expect(svg).toContain("M250.143 172.5L245.571 184.5");
      expect(sha(svg)).toBe("feca475b496d5999d01d0aa33d663f02292e28225fc4453c7a8f40a5f0e4d9b1");
    }
    await load(page, "map-" + flags, bytes);
    const paths = page.locator("#picture svg > path");
    if (flags) {
      // Each label renders as one Hershey path. The displaced label follows its leader.
      const geometry = await paths.evaluateAll(nodes => nodes.filter(node => !(node.getAttribute("stroke") || "").startsWith("rgba(255,255,255")).slice(-3).map(node => {
        const r = node.getBBox();
        return { x: r.x, y: r.y, w: r.width, h: r.height, d: node.getAttribute("d") };
      }));
      const [alpha, leader, bravo] = geometry;
      expect(leader.d).toMatch(/^M[^ML]+L[^ML]+$/);
      expect(alpha.y + alpha.h <= bravo.y || bravo.y + bravo.h <= alpha.y ||
        alpha.x + alpha.w <= bravo.x || bravo.x + bravo.w <= alpha.x).toBe(true);
      await shot(page, info, "map-labels");
    }
  }
});

test("signed map navigation preserves the receipt, fixed badge, and framed export", async ({ page }, info) => {
  await opened(page);
  const bytes = signedMap();
  await load(page, "signed-map", bytes);
  const chip = page.locator("#verify");
  await expect(chip).toHaveText(/^Signed · unknown key · [0-9a-f:]+$/);
  const fixed = page.locator("#picture .scribe-verification").first();
  const badge = await fixed.boundingBox();
  const canvas = await page.locator("#picture svg").boundingBox();
  await page.mouse.move(canvas.x + 150, canvas.y + 110);
  await page.mouse.wheel(0, -200);
  await expect(page.locator("#picture .map-view")).toHaveCount(1);
  expect(await fixed.boundingBox()).toEqual(badge);
  await page.keyboard.down("Alt");
  await page.mouse.down();
  await page.mouse.move(canvas.x + 205, canvas.y + 145);
  await page.mouse.up();
  await page.keyboard.up("Alt");
  expect(await fixed.boundingBox()).toEqual(badge);
  await expect(page.locator("#picture svg > rect").first()).toHaveAttribute("fill", "#fff");
  await expect(chip).toHaveText(/^Signed · unknown key · [0-9a-f:]+$/);
  await shot(page, info, "signed-map");
  const transformed = await page.locator("#picture .map-view").getAttribute("transform");
  for (const marked of [false, true]) {
    await page.locator("#include-verify").setChecked(marked);
    const svg = (await download(page, "#export-svg")).toString();
    expect(svg).toContain(transformed);
    expect(svg.includes("scribe-verification")).toBe(marked);
    expect(svg).not.toMatch(/scribe-attribution|Natural Earth|OpenStreetMap/i);
    const png = await download(page, "#export-png");
    const jpeg = await download(page, "#export-jpeg");
    const pdf = await download(page, "#export-pdf");
    // Decode the reference SVG and compare the entire raster. PDF embeds this JPEG.
    const expected = await page.evaluate(async markup => {
      const image = new Image();
      image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(markup);
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = image.width; canvas.height = image.height;
      canvas.getContext("2d").drawImage(image, 0, 0);
      return [canvas.toDataURL("image/png"), canvas.toDataURL("image/jpeg", 0.92)]
        .map(url => url.split(",")[1]);
    }, svg);
    expect(png).toEqual(Buffer.from(expected[0],"base64"));
    expect(jpeg).toEqual(Buffer.from(expected[1],"base64"));
    expect(pdf.includes(jpeg)).toBe(true);
  }
  const side = JSON.parse((await download(page, "#save-view")).toString());
  expect(side.mapZoom).toBeGreaterThan(1);
  expect(side.mapPan.x).not.toEqual(0);
  await expect(page.locator("#reset-view")).toBeHidden();
  await page.locator("#clear-adjustments").click();
  await expect(page.locator("#picture .map-view")).toHaveCount(0);
  expect(sha(await download(page, "#export"))).toBe(sha(bytes));
});

test("animation step order, retiming and hit testing follow the displayed pose", async ({page}) => {
  const doc = blankDoc(420,240);
  doc.chunks[1].ops = [["PUSH"],["OBJ",1,[0,0]],["RECT",[20,20],30,30],["OBJ_END"],["POP"]];
  doc.chunks.push({type:"A", cmode:0, ops:[
    ["TIMELINE",400,8,0],["TRACK",1,0,0,[[0,0],[400,200]]],
    ["TRACK",1,1,0,[[100,20],[400,20]]],
  ]});
  await opened(page);
  await load(page,"K2XYZ-motion.sbrd",encode(doc));
  await page.locator("#mode").click();
  const pane = page.locator("#animation-pane"), steps = pane.getByLabel("Animation steps");
  await steps.selectOption({index:1});
  await pane.getByRole("button",{name:"Move earlier"}).click();
  await expect(steps.locator("option:checked")).toHaveText(/1\. Position Y.*0 ms/);
  await expect(pane.getByRole("button",{name:"Move earlier"})).toBeDisabled();
  const ops = decode(await download(page,"#save")).chunks.at(-1).ops;
  expect(ops.filter(op=>op[0]==="TRACK").map(op=>[op[2],op[4][0][0]])).toEqual([[1,0],[0,100]]);
  // At 3 seconds the translated rectangle, including its Y offset, is the hit target.
  await pane.getByLabel("Animation time").evaluate(el=>{
    el.value = 3000; el.dispatchEvent(new Event("input",{bubbles:true}));
  });
  await page.locator("#picture svg").click({position:{x:130,y:55}});
  await expect(page.locator('#tree [data-id="c1.o0"]')).toHaveAttribute("aria-selected","true");
  await pane.getByRole("button",{name:"Preview from start"}).click();
  await pane.getByRole("button",{name:"Stop Preview"}).click();
  await expect(pane.getByLabel("Animation time")).toHaveValue("3000");
  await expect(steps.locator("option:checked")).toHaveText(/Position Y/);
});

test("inspecting a real schematic part keeps the received SHA-256", async ({ page }, info) => {
  await opened(page);
  const input = readFileSync(file("../../scribe/samples/schematic/qrp_tx_schem_netlist.sbrd"));
  await load(page, "qrp", input);
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  const part = JSON.parse(core.receiver(input, 0)).components.find(p => p.reference.startsWith("R"));
  const [l,t,r,b] = part.bounds;
  const pos = await page.locator("#picture svg").evaluate((svg, p) => {
    const pt = new DOMPoint(...p).matrixTransform(svg.getScreenCTM());
    return { x: pt.x, y: pt.y };
  }, [(l+r)/2,(t+b)/2]);
  await page.mouse.click(pos.x, pos.y);
  await expect(page.locator("#popover")).toContainText(part.reference);
  await expect(page.locator("#popover")).toContainText(part.value);
  expect(sha(await download(page, "#save"))).toBe(sha(input));
  await shot(page, info, "component");
});

test("temporary and stored drags round-trip through the correct downloads", async ({ page }, info) => {
  const doc = blankDoc(420, 240);
  doc.chunks[1].ops = [["PUSH"],["TRANSLATE",70,60],["TSIZE",20],["TEXT",[0,0],"Label"],["POP"]];
  const input = encode(doc);
  await opened(page);
  await load(page, "text", input);
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  // Snap is now a master toggle in the bottom status strip.
  const snapMaster = page.locator("#snap-strip .snap-master");
  if (await snapMaster.getAttribute("aria-pressed") === "true") await snapMaster.click();
  const image = page.locator("#picture svg");
  async function drag(x, y, dx, dy) {
    // The export controls can scroll the page between drags.
    await image.scrollIntoViewIfNeeded();
    const box = await image.boundingBox();
    const scale = box.width / 420;
    await page.mouse.move(box.x+x*scale, box.y+y*scale);
    await page.mouse.down();
    await page.mouse.move(box.x+(x+dx)*scale, box.y+(y+dy)*scale, { steps: 3 });
    await page.mouse.up();
  }
  const before = await download(page, "#export-svg");
  await page.locator("#viewonly").check();
  await drag(74,56,40,20);
  expect(sha(await download(page,"#save"))).toBe(sha(input));
  expect(await download(page,"#export-svg")).toEqual(before);
  const position = data => decode(data).chunks.find(c => c.type === "D").ops.find(op => op[0] === "TRANSLATE");
  expect(position(await download(page,"#save-new"))).toEqual(["TRANSLATE",70,60]);
  expect(JSON.parse(await download(page,"#save-view")).nudges[0][1]).toEqual({dx:40,dy:20});
  await shot(page, info, "local-drag");
  await page.locator("#clear-adjustments").click();
  await page.locator("#viewonly").uncheck();
  await drag(74,56,40,20);
  const saved = await download(page,"#save-new");
  expect(position(saved)).toEqual(["TRANSLATE",110,80]);
  expect(await download(page,"#export-svg")).not.toEqual(before);
  expect(JSON.parse(core.receiver(saved,0)).verified).toBeNull();
  expect(JSON.stringify(decode(saved))).not.toContain("locally edited");
  await page.locator("#reset-view").click();
  expect(sha(await download(page,"#save"))).toBe(sha(input));
});

test("orbit, seek and playback are local to the open file", async ({ page }, info) => {
  await opened(page);
  const model = readFileSync(join(gallery,"model_yagi/model_yagi.sbrd"));
  await load(page,"model",model);
  await page.locator("#playback [data-stop]").click();
  const first = await download(page,"#export-svg");
  await page.locator("#yaw-right").click();
  expect(await download(page,"#export-svg")).not.toEqual(first);
  expect(await download(page,"#save")).toEqual(model);
  await shot(page, info, "orbit");
  await page.locator("#orbit-reset").click();
  expect(await download(page,"#export-svg")).toEqual(first);
  for (const id of ["anim_radar","audio_jingle"]) {
    const input = readFileSync(join(gallery,id,id+".sbrd"));
    await load(page,id,input);
    const time = page.locator("#scrub");
    await expect(page.locator("#play")).toHaveText("Pause");
    await expect.poll(() => time.inputValue().then(Number)).toBeGreaterThan(100);
    await page.locator("#play").click();
    await expect(page.locator("#play")).toHaveText("Play");
    const at = await time.inputValue();
    await page.waitForTimeout(150);
    expect(await time.inputValue()).toBe(at);
    await time.fill("450");
    await page.locator("#play").click();
    await expect.poll(() => time.inputValue().then(Number)).toBeGreaterThan(500);
    await page.locator("#play").click();
    await shot(page, info, id);
    await page.getByRole("button", {name:"Stop", exact:true}).click();
    await expect(page.locator("#reset-view")).toBeHidden();
    expect(await time.inputValue()).toBe("0");
    expect(await download(page,"#save")).toEqual(input);
  }
});

test("scrubbed audio starts inside the active tone and skips the earlier one", async ({page}) => {
  await opened(page);
  const values = await page.evaluate(async () => {
    const { playClip } = await import("/audio.js");
    const clip = [["TEMPO",120],["TPQ",4],["TONE",0,400,4,100,0],["TONE",4,800,4,100,0]];
    const ctx = new OfflineAudioContext(1, 24000, 48000);
    playClip(clip, ctx, 0, 0.75);
    const samples = (await ctx.startRendering()).getChannelData(0);
    const crossings = samples.slice(1000, 5800).reduce((n,x,i,a) => n + (i && x > 0 && a[i-1] <= 0 ? 1 : 0), 0);
    return { duration: playClip(clip, null), crossings, tail: samples.slice(14000).some(x => Math.abs(x) > 0.00001) };
  });
  expect(values.duration).toBe(1);
  expect(values.crossings).toBeGreaterThanOrEqual(79);
  expect(values.crossings).toBeLessThanOrEqual(81);
  expect(values.tail).toBe(false);
});

test("GIF and supported WebM downloads contain moving frames", async ({ page }, info) => {
  await opened(page);
  await load(page,"radar",readFileSync(join(gallery,"anim_radar/anim_radar.sbrd")));
  const gif = await download(page,"#export-gif");
  expect(gif.subarray(0,6).toString()).toBe("GIF89a");
  const frames = await page.evaluate(async data => {
    const decoder = new ImageDecoder({ data: new Uint8Array(data), type: "image/gif" });
    await decoder.tracks.ready;
    const track = decoder.tracks.selectedTrack;
    const hashes = [];
    for (const frameIndex of [0, Math.max(1, Math.floor(track.frameCount / 3))]) {
      const {image} = await decoder.decode({frameIndex});
      const canvas = new OffscreenCanvas(image.displayWidth,image.displayHeight);
      const ctx = canvas.getContext("2d");
      ctx.drawImage(image,0,0);
      hashes.push(String(new Uint8Array(await crypto.subtle.digest("SHA-256",ctx.getImageData(0,0,canvas.width,canvas.height).data))));
      image.close();
    }
    decoder.close();
    return hashes;
  }, [...gif]);
  expect(frames[0]).not.toBe(frames[1]);
  if (await page.locator("#export-webm").isEnabled()) {
    const movie = await download(page,"#export-webm");
    expect(movie.subarray(0,4).toString("hex")).toBe("1a45dfa3");
    expect(await page.evaluate(async data => {
      const video = document.createElement("video");
      const url = URL.createObjectURL(new Blob([new Uint8Array(data)],{type:"video/webm"}));
      video.src = url; video.muted = true;
      try {
        await video.play();
        return await new Promise(resolve => { video.onended = () => resolve(video.getVideoPlaybackQuality().totalVideoFrames); });
      } finally { URL.revokeObjectURL(url); }
    }, [...movie])).toBeGreaterThan(1);
  }
  await shot(page, info, "animation-export");
});

test("the site samples and every catalog example open without browser errors", async ({ page }) => {
  test.setTimeout(120000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
  await page.route("https://basemap.nationalmap.gov/**", route => route.fulfill({
    path: file("../../app/src-tauri/icons/32x32.png"), contentType: "image/png",
    headers: { "Access-Control-Allow-Origin": "*" },
  }));
  await opened(page);
  for (const sample of JSON.parse(readFileSync(file("../samples.json")))) {
    await page.locator(`#samples button[data-id="${sample.id}"]`).click();
    await expect(page.locator("#name")).toHaveText(sample.title);
    await expectAirSize(page);
  }
  for (const item of JSON.parse(readFileSync(join(gallery,"catalog.json")))) {
    const input = readFileSync(join(gallery,item.file));
    await load(page,item.id,input);
    await expect(page.locator("#picture svg")).toBeVisible();
    if (core.edit_admitted(input)) await expectAirSize(page);
    else await expect(page.locator("#export")).toBeDisabled();
  }
  expect(errors).toEqual([]);
});

test("click, shift and box selection agree with the command tree", async ({page}, info) => {
  await opened(page);
  const doc = blankDoc(400,220);
  doc.chunks[1].ops = [["RECT",[50,50],60,50],["RECT",[175,80],60,50]];
  await load(page,"selection",encode(doc));
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  const picture = page.locator("#picture svg");
  await openAdvanced(page);
  const first = page.locator('[data-id="c1.o0"]');
  const second = page.locator('[data-id="c1.o1"]');
  await picture.click({position:{x:80,y:70}});
  await expect(first).toHaveAttribute("aria-selected","true");
  await picture.click({position:{x:200,y:100},modifiers:["Shift"]});
  await expect(second).toHaveAttribute("aria-selected","true");
  await expect(page.locator("#overlay .sel")).toHaveCount(2);
  await picture.dragTo(picture,{sourcePosition:{x:25,y:24},targetPosition:{x:250,y:150}});
  await expect(first).toHaveAttribute("aria-selected","true");
  await expect(second).toHaveAttribute("aria-selected","true");
  await first.click();
  await expect(page.locator("#overlay .sel")).toHaveCount(1);
  await expect(second).toHaveAttribute("aria-selected","false");
  await shot(page, info, "selection");
});
