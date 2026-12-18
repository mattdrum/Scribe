import { test, expect } from "@playwright/test";
import { openAdvanced } from "./tool-helper.mjs";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";
import { blankDoc } from "../model.js";

const qrp = readFileSync(new URL("../../scribe/samples/schematic/qrp_tx_schem_netlist.sbrd", import.meta.url));
core.initSync({module: readFileSync(new URL("../dist/pkg/scribe_preview_bg.wasm", import.meta.url))});
const doc = JSON.parse(core.decode_json(qrp));
const drawing = doc.chunks.find(c => c.ops?.some(op => op[0] === "SCHEM"));
const command = drawing.ops.find(op => op[0] === "SCHEM");
const scene = JSON.parse(core.schematic_info(command[1].$hex));
const partRows = p => p.locator('#tree [data-id*="/part/"]');
const netRows = p => p.locator('#tree [data-id*="/net/"]');
async function open(page, bytes = qrp) {
  await page.goto("/");
  await page.locator("#file").setInputFiles({name:"circuit.sbrd",mimeType:"application/octet-stream",buffer:bytes});
  await expect(page.locator("#name")).toHaveText("circuit.sbrd");
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  await openAdvanced(page);
}
async function point(page, x, y) {
  const pos = await page.locator("#picture svg").evaluate((svg, [x,y]) => {
    const screen = new DOMPoint(x,y).matrixTransform(svg.getScreenCTM());
    return {x:screen.x, y:screen.y};
  }, [x,y]);
  await page.mouse.click(pos.x,pos.y);
}

test("all 31 QRP components are individually inspectable from the canvas and tree", async ({page}, info) => {
  await open(page);
  await expect(partRows(page)).toHaveCount(31);
  await expect(netRows(page)).toHaveCount(10);
  const expected = JSON.parse(core.receiver(qrp,0)).components;
  expect(expected).toHaveLength(31);
  for (const [i, part] of expected.entries()) {
    const [l,t,r,b] = part.bounds;
    await point(page,(l+r)/2,(t+b)/2);
    await expect(partRows(page).nth(i)).toHaveAttribute("aria-selected","true");
    await expect(page.locator("#props dd").nth(1)).toHaveText(part.kind);
    await expect(page.locator("#overlay .sel")).toHaveCount(1);
  }
  const r = scene.parts.findIndex(p => p.reference === "R1");
  await partRows(page).nth(r).click();
  await expect(page.locator("#props dd")).toHaveText(["R1","resistor","47k","30","14","90°","No"]);
  const [l,t,rgt,b] = scene.parts[r].labels[0];
  await point(page,(l+rgt)/2,(t+b)/2);
  await expect(partRows(page).nth(r)).toHaveAttribute("aria-selected","true");
  await page.locator("#edit-properties").click();
  await page.screenshot({path:info.outputPath("qrp-component-selected.png")});
  await netRows(page).first().click();
  await expect(page.locator("#props")).toContainText("Connected pins");
  await expect(page.locator("#props dd").last()).toContainText(".");
  await page.locator("#props").focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator("#ungroup")).toBeDisabled();
  await expect(page.locator("#ungroup")).toHaveAttribute("aria-description", "Select one group");
  await page.locator("#tree .node-line").filter({has:page.locator(".op",{hasText:/^SCHEM$/})}).click();
  await expect(page.locator("#overlay .sel")).toHaveCount(1);
  await expect(page.locator("#tree [aria-selected=true] .cost")).toHaveText("211 B");
  const save = page.waitForEvent("download");
  await page.locator("#save").click();
  expect(readFileSync(await (await save).path())).toEqual(qrp);
});

test("schematic hit targets follow a transformed second schematic and ignore the background",async ({page}) => {
  const d = blankDoc(1600,800);
  d.chunks[1].ops = [["RECT",[0,0],1600,800],command,["PUSH"],["TRANSLATE",780,30],command,["POP"]];
  await open(page,Buffer.from(core.encode(JSON.stringify(d))));
  await expect(partRows(page)).toHaveCount(62);
  const i = scene.parts.findIndex(p => p.reference === "R1");
  const [l,t,r,b] = scene.parts[i].bounds;
  await point(page,r+780+3,(t+b)/2+30);
  await expect(partRows(page).nth(i+31)).toHaveAttribute("aria-selected","true");
  await expect(page.locator("#props dd").first()).toHaveText("R1");
});

test("identical circuits and repeated symbols keep independent tree addresses", async ({page}) => {
  const d = blankDoc(1600,700);
  d.chunks[1].ops = [command,command,["REPEAT",2,0,300,0,[command]]];
  await open(page,Buffer.from(core.encode(JSON.stringify(d))));
  const index = scene.parts.findIndex(p => p.reference === "R1");
  const [l,t,r,b] = scene.parts[index].bounds;
  const rows = partRows(page);
  await rows.nth(index).click();
  await expect(page.locator("#overlay .sel")).toHaveCount(1);
  await rows.nth(index+31).click();
  await expect(page.locator("#overlay .sel")).toHaveCount(1);
  await rows.nth(index+62).click();
  await expect(page.locator("#overlay .sel")).toHaveCount(2);
  await point(page,(l+r)/2,(t+b)/2+300);
  await expect(rows.nth(index+62)).toHaveAttribute("aria-selected","true");
  await expect(page.locator("#overlay .sel")).toHaveCount(1);
});

async function saved(page) {
  const download = page.waitForEvent("download");
  await page.locator("#save").click();
  return readFileSync(await (await download).path());
}

test("changing R1, moving it and undoing restores the received QRP file", async ({page}) => {
  await open(page);
  const i = scene.parts.findIndex(p=>p.reference==="R1");
  const edit = page.getByRole("button",{name:"Apply component changes"});
  await partRows(page).nth(i).click();
  await page.getByLabel("Edit value",{exact:true}).fill("4.7k");
  await edit.click();
  await expect(page.locator("#props dd").nth(2)).toHaveText("4.7k");
  const before = await saved(page);
  await page.getByLabel("Edit value",{exact:true}).fill("47k");
  await edit.click();
  expect(await saved(page)).toEqual(qrp);
  await page.locator("#undo").click();
  await partRows(page).nth(i).click();
  const picture = await page.locator("#picture svg.recv").innerHTML();
  await page.getByLabel("Component grid X",{exact:true}).fill("32");
  await edit.click();
  const after = await saved(page);
  const inspect = bytes => JSON.parse(core.schematic_info(JSON.parse(core.decode_json(bytes)).chunks.find(c=>c.type==="D").ops.at(-1)[1].$hex));
  expect(inspect(after).parts[i].grid).toEqual([32,14]);
  expect(inspect(after).nets).toEqual(scene.nets);
  expect(await page.locator("#picture svg.recv").innerHTML()).not.toBe(picture);
  await page.locator("#undo").click();
  expect(await saved(page)).toEqual(before);
  await page.locator("#undo").click();
  expect(await saved(page)).toEqual(qrp);
});

test("place and wire all 31 QRP parts from scratch and reopen the result", async ({page},info) => {
  test.setTimeout(180000);
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  await page.locator("#circuit-tools > summary").click();
  const menu = page.getByLabel("Library component");
  await expect(menu.locator("option")).toHaveCount(145);
  await page.getByLabel("Find a component").fill("resistor");
  expect(await menu.locator("option").count()).toBeLessThan(145);
  await page.getByLabel("Find a component").fill("");
  await page.getByLabel("Circuit title").fill(drawing.ops.find(op=>op[0]==="TEXT")[2]);
  await page.getByRole("button",{name:"Add a schematic"}).click();
  for (const p of scene.parts) {
    await menu.selectOption({label:p.kind.replaceAll("_"," ")});
    await page.getByLabel("Component value",{exact:true}).fill(p.value);
    await page.getByLabel("Placement rotation").selectOption(String(p.rotation));
    await page.getByLabel("Mirror component",{exact:true}).setChecked(p.mirror);
    await page.getByLabel("Alternate label placement",{exact:true}).setChecked(p.flip);
    await page.getByLabel("Grid column").fill(String(p.grid[0]));
    await page.getByLabel("Grid row").fill(String(p.grid[1]));
    await page.getByRole("button",{name:"Place at grid position"}).click();
  }
  await expect(partRows(page)).toHaveCount(31);
  for (const net of scene.nets) {
    for (const pin of net.pins.slice(1)) {
      await page.getByLabel("From pin").selectOption(net.pins[0].part+","+net.pins[0].index);
      await page.getByLabel("To pin").selectOption(pin.part+","+pin.index);
      await page.getByRole("button",{name:"Connect selected pins"}).click();
    }
  }
  await expect(netRows(page)).toHaveCount(10);
  const bytes = await saved(page);
  const built = JSON.parse(core.decode_json(bytes)).chunks.flatMap(c=>c.ops || []).find(op=>op[0]==="SCHEM");
  expect(built).toEqual(command);
  // New drawings are still written as alpha by the editor (slice 6 moves it to 0.2); the shipped QRP is now the smaller 0.2 file.
  expect(bytes.length).toBeLessThanOrEqual(Math.ceil(qrp.length*1.25));
  await page.locator("#file").setInputFiles({name:"bench-qrp.sbrd",mimeType:"application/octet-stream",buffer:bytes});
  await expect(page.locator("#name")).toHaveText("bench-qrp.sbrd");
  await expect(partRows(page)).toHaveCount(31);
  expect(await saved(page)).toEqual(bytes);
  const {writeFileSync} = await import("node:fs");
  writeFileSync(info.outputPath("bench-qrp.sbrd"),bytes);
  await page.locator("#picture svg.recv").screenshot({path:info.outputPath("bench-qrp.png")});
});

test("tap a library symbol onto the canvas and connect two highlighted pins",async ({page})=>{
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  await page.locator("#circuit-tools > summary").click();
  await page.getByLabel("Library component").selectOption({label:"resistor"});
  for (const x of [100,200]) {
    await page.getByRole("button",{name:"Place on canvas"}).click();
    await page.locator("#picture svg.recv").scrollIntoViewIfNeeded();
    await point(page,x,100);
  }
  await expect(partRows(page)).toHaveCount(2);
  await page.getByRole("button",{name:"Pick two pins on canvas"}).click();
  const circles=page.locator("#overlay .wire-pin");
  await expect(circles).toHaveCount(4);
  for (const i of [1,2]) {
    const xy=await circles.nth(i).evaluate(c=>[c.cx.baseVal.value,c.cy.baseVal.value]);
    await page.locator("#picture svg.recv").scrollIntoViewIfNeeded();
    await point(page,...xy);
  }
  await expect(netRows(page)).toHaveCount(1);
});

test("dragging and keyboard edits operate on the selected schematic component",async ({page}) => {
  await open(page);
  const i=scene.parts.findIndex(p=>p.reference==="R1");
  const p=scene.parts[i], [l,t,r,b]=p.bounds;
  const svg=page.locator("#picture svg.recv");
  const coords=await svg.evaluate((el,[x,y,step])=>{
    const m=el.getScreenCTM();
    return [new DOMPoint(x,y).matrixTransform(m),new DOMPoint(x+2*step,y).matrixTransform(m)].map(p=>[p.x,p.y]);
  },[(l+r)/2,(t+b)/2,scene.step]);
  await page.mouse.move(...coords[0]);await page.mouse.down();
  await page.mouse.move(...coords[1],{steps:6});await page.mouse.up();
  await expect(page.getByLabel("Component grid X")).toHaveValue(String(p.grid[0]+2));
  await page.locator("#props").focus();
  await page.keyboard.press("r");
  await expect(page.getByLabel("Component rotation")).toHaveValue("180");
  await page.keyboard.press("m");
  await expect(page.getByLabel("Mirrored component")).toBeChecked();
  for (let j=0;j<3;j++) await page.locator("#undo").click();
  expect(await saved(page)).toEqual(qrp);
});

test("a circuit chosen during engine startup opens when the decoder is ready", async ({page}) => {
  let resume;
  const paused = new Promise(resolve => {resume = resolve;});
  await page.route("**/scribe_preview_bg.wasm", async route => { await paused; await route.continue(); });
  const requested = page.waitForRequest("**/scribe_preview_bg.wasm");
  await page.goto("/",{waitUntil:"domcontentloaded"});
  await requested;
  await page.locator("#file").setInputFiles({name:"early.sbrd",mimeType:"application/octet-stream",buffer:qrp});
  resume();
  await expect(page.locator("#name")).toHaveText("early.sbrd");
  await expect(partRows(page)).toHaveCount(31);
  expect(await saved(page)).toEqual(qrp);
});
