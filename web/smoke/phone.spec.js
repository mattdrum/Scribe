import {devices, expect, test} from "@playwright/test";
import {readFileSync} from "node:fs";

test.use({...devices["Pixel 7"]});
const receiver = "http://127.0.0.1:4187/";
const tab = (p,name) => p.locator("#destinations").getByRole("button",{name,exact:true});
async function chooseTool(p,id) {
  await p.locator("#choose-tool").tap();
  await p.locator('[data-tool="'+id+'"]').tap();
}

test("create artwork, select by layer, edit, save and reopen the drawing on a phone", async ({page}) => {
  await page.goto(receiver);
  await page.locator("#newdoc").tap();
  await chooseTool(page,"text");
  await page.locator("#viewport svg").tap({position:{x:70,y:60}});
  await page.locator("#object-text").fill("CQ from camp");
  await page.getByRole("button",{name:"Apply",exact:true}).tap();
  await tab(page,"Objects").tap();
  await page.getByRole("button",{name:"Text · CQ from camp"}).tap();
  await expect(page.locator("#screen-title")).toHaveText("Edit");
  await page.locator("#edit-object-text").tap();
  await page.locator("#object-text").fill("Received at camp");
  await page.getByRole("button",{name:"Apply",exact:true}).tap();
  await tab(page,"Objects").tap();
  await page.locator("#add-layer").tap();
  await expect(page.locator("#layers summary")).toHaveCount(2);
  await tab(page,"Edit").tap();
  const file = page.waitForEvent("download");
  await page.locator("#save").tap();
  const bytes = readFileSync(await (await file).path());
  await page.reload();
  await page.locator("#file").setInputFiles({name:"Camp.sbrd",mimeType:"application/octet-stream",buffer:bytes});
  await expect(page.locator("#phone-doc")).toHaveText("Camp.sbrd");
  await tab(page,"Objects").tap();
  await expect(page.getByRole("button",{name:"Text · Received at camp"})).toBeVisible();
  const again = page.waitForEvent("download");
  await page.locator("#save").tap();
  expect(readFileSync(await (await again).path())).toEqual(bytes);
});

test("tasks and their primary actions stay on screen at phone sizes",async ({page}) => {
  await page.goto(receiver);
  for (const size of [{width:360,height:640},{width:750,height:360}]) {
    await page.setViewportSize(size);
    for (const name of ["Edit","Objects","Send","Receive","Files"]) {
      await tab(page,name).tap();
      await expect(page.locator("[data-screen]:visible")).toHaveCount(1);
      await expect(page.locator("#screen-title")).toHaveText(name);
      const rect = await page.locator("#destinations").boundingBox();
      expect(rect.y+rect.height).toBeLessThanOrEqual(size.height+1);
      expect(await page.evaluate(()=>[document.documentElement.scrollHeight,document.documentElement.scrollWidth])).toEqual([size.height,size.width]);
    }
  }
});

test("open a field-only gallery card and build a compact station card from the phone library",async ({page}) => {
  await page.goto(receiver);
  await page.getByRole("button",{name:"Browse examples"}).tap();
  await page.locator("#ex-grid button").filter({hasText:"qsl fields"}).tap();
  await expect(page.locator("#phone-doc")).toHaveText("qsl_fields");
  await expect(page.locator("#viewport svg")).toHaveAttribute("viewBox","0 0 640 400");
  await tab(page,"Files").tap();
  await page.getByRole("button",{name:"Create from template"}).tap();
  await page.locator("#slot-call").fill("K1ABC");
  await page.locator("#make-card").tap();
  await expect(page.locator("#screen-title")).toHaveText("Edit");
  await tab(page,"Send").tap();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await expect(page.locator(".document-name")).toHaveText("card-ref");
  await tab(page,"Receive").tap();
  await expect(page.locator("#listen")).toBeInViewport();
});

test("keep unsaved work when backing out of a replacement and zoom without leaving the canvas", async ({page}) => {
  await page.goto(receiver);
  await page.locator("#newdoc").tap();
  await chooseTool(page,"qr");
  await page.locator("#viewport svg").tap({position:{x:55,y:45}});
  await page.locator("#object-text").fill("https://example.org");
  await page.getByRole("button",{name:"Apply",exact:true}).tap();
  await expect(page.locator("#text-entry")).toBeHidden();
  const svg = page.locator("#viewport svg");
  await expect(svg).toBeVisible();
  const before = await svg.evaluate(el => el.getBoundingClientRect().width);
  await page.getByRole("button",{name:"Zoom in",exact:true}).tap();
  await expect.poll(() => svg.evaluate(el => el.getBoundingClientRect().width)).toBeGreaterThan(before);
  await tab(page,"Files").tap();
  await page.locator("#newdoc").tap();
  await page.getByRole("button",{name:"Keep drawing"}).tap();
  await tab(page,"Objects").tap();
  await expect(page.getByRole("button",{name:"QR code"})).toBeVisible();
});

test("draw a rectangle with touch and move the selected object from the layer tree",async ({page}) => {
  await page.goto(receiver);
  await page.locator("#newdoc").tap();
  await chooseTool(page,"rect");
  const session = await page.context().newCDPSession(page);
  const drag = async (from,to) => {
    await session.send("Input.dispatchTouchEvent",{type:"touchStart",touchPoints:[from]});
    await session.send("Input.dispatchTouchEvent",{type:"touchMove",touchPoints:[to]});
    await session.send("Input.dispatchTouchEvent",{type:"touchEnd",touchPoints:[]});
  };
  const box = await page.locator("#viewport svg").boundingBox();
  await drag({x:box.x+50,y:box.y+50},{x:box.x+150,y:box.y+120});
  await tab(page,"Objects").tap();
  await page.getByRole("button",{name:"Rectangle",exact:true}).tap();
  const shape = page.locator("#viewport svg path").last();
  const before = await shape.getAttribute("d"), r = await shape.boundingBox();
  const center = {x:r.x+r.width/2,y:r.y+r.height/2};
  await drag(center,{x:center.x+32,y:center.y+24});
  await expect(shape).not.toHaveAttribute("d",before);
  const after = await shape.getAttribute("d");
  await page.locator("#undo").tap();
  await expect(shape).toHaveAttribute("d",before);
  await page.locator("#redo").tap();
  await expect(shape).toHaveAttribute("d",after);
});
