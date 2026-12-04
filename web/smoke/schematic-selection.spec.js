import { test, expect } from "@playwright/test";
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
  await page.locator("#ungroup").click();
  await expect(page.locator("#status")).toHaveText("Nothing to ungroup.");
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
