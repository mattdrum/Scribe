import {test,expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";

test("standard maps lock settings and Custom choices survive a file round trip",async({page})=>{
  await page.route("https://basemap.nationalmap.gov/**",r=>r.abort());
  await page.route("https://tile.openstreetmap.org/**",r=>r.abort());
  await page.goto("/");
  await page.locator("#new").click();
  const panel=page.locator("#map-controls"),type=panel.getByRole("combobox",{name:"Map type",exact:true});
  await panel.locator("summary").click();
  await type.selectOption("imagery");
  await expect(panel.getByLabel("Basemap")).toBeHidden();
  await panel.getByRole("button",{name:"Add map"}).click();
  await expect(type).toHaveValue("imagery");
  await type.selectOption("custom");
  await panel.getByLabel("Basemap").selectOption("4");
  await panel.getByLabel("County lines and labels").check();
  await panel.getByLabel("Cities and towns").check();
  await panel.getByRole("button",{name:"Apply map type"}).click();
  const download=page.waitForEvent("download");
  await page.locator("#save").click();
  const file=await (await download).path();
  const result=await page.evaluate(async bytes=>{
    const core=await (await import("/core.js")).loadCore(),raw=new Uint8Array(bytes);
    const doc=JSON.parse(core.decode_json(raw));
    return {frame:doc.chunks.flatMap(c=>c.ops || []).find(o=>o[0]==="MAPVIEW").slice(8),
      source:JSON.parse(core.receiver_view(raw,0,0,0,1)).tiles[0].source};
  },[...readFileSync(file)]);
  expect(result).toEqual({frame:[25,68],source:"osm"});
  await page.locator("#file").setInputFiles(file);
  await expect(type).toHaveValue("custom");
  await expect(panel.getByLabel("Cities and towns")).toBeChecked();
  await expect(panel.getByLabel("State lines and labels")).not.toBeChecked();
  await type.selectOption("topographic");
  await panel.getByRole("button",{name:"Apply map type"}).click();
  await expect(panel.getByLabel("Basemap")).toBeHidden();
});

test("each weather product retains its type in a text-only reply",async({page})=>{
  await page.goto("/");
  const codes=await page.evaluate(async()=>{
    const {products,replyDocument}=await import("/info-service.js");
    const core=await (await import("/core.js")).loadCore();
    const result=[];
    for(const product of products.filter(p=>p.id===2 || p.id>=7)){
      const doc=await replyDocument({product,zip:"12345",canonical:[1,2],gateway:"W1GW"},"K1ABC",
        {rows:["No observations available."],fetched:0});
      const raw=core.encode(JSON.stringify(doc)),decoded=JSON.parse(core.decode_json(raw));
      if(JSON.parse(core.receiver_view(raw,0,0,0,1)).notices.some(n=>n.includes("extension 70")))throw Error("Receiver rejected the map type");
      result.push(decoded.chunks.find(c=>c.type==="x" && c.ext_id===70).data.$hex);
    }
    return result;
  });
  expect(codes).toEqual(["92","a2","b2","c2","d2","e2","f2"]);
});

test("desktop viewer honors the recorded type and exposes configuration only for Custom in Edit",async({page})=>{
  const root=new URL("../../app/web/",import.meta.url);
  await page.route("**/native-maps/**",async route=>{
    const name=new URL(route.request().url()).pathname.slice("/native-maps/".length) || "index.html";
    const file=new URL(name,root);
    if(name==="sw.js" || !file.pathname.startsWith(root.pathname))return route.abort();
    await route.fulfill({path:fileURLToPath(file)});
  });
  await page.goto("/native-maps/index.html");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.locator("#file").setInputFiles(fileURLToPath(new URL("../../samples/info/flash-flood-warning-71009.sbrd",import.meta.url)));
  const panel=page.locator("#map-controls"),type=panel.getByRole("combobox",{name:"Map type",exact:true});
  await panel.locator("summary").click();
  await expect(type).toHaveValue("alerts");
  await expect(type).toBeDisabled();
  await page.locator("#mode").click();
  await expect(type).toBeEnabled();
  await expect(panel.getByLabel("Basemap")).toBeHidden();
  await type.selectOption("custom");
  await expect(panel.getByLabel("Cities and towns")).toBeChecked();
  await panel.getByLabel("Cities and towns").uncheck();
  await panel.getByRole("button",{name:"Apply map type"}).click();
  await page.locator("#mode").click();
  await expect(type).toBeDisabled();
  await expect(panel.getByLabel("Cities and towns")).toBeDisabled();
  await expect(panel.getByLabel("Cities and towns")).not.toBeChecked();
});
