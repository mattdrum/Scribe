"""Capture receiver evidence from real local Pages UI, using synthetic artwork."""

import json
import os
from pathlib import Path

from layout import SHOTS
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROME") or None, args=["--no-sandbox"]
    )
    page = browser.new_page(
        viewport={"width": 1440, "height": 900},
        color_scheme="dark",
        service_workers="block",
    )
    page.route(
        "**/*",
        lambda r: (
            r.continue_()
            if r.request.url.startswith(("http://127.0.0.1:", "data:", "blob:"))
            else r.abort()
        ),
    )
    page.goto("http://127.0.0.1:4174")
    page.locator("#picture svg.recv").wait_for()
    for name in ["lines", "paint"]:
        raw = page.evaluate(
            """async name=>{
          const {blankDoc}=await import('./model.js'),api=await(await import('./core.js')).loadCore();
          const d=blankDoc(750,170);d.chunks[0].bg=2;
          const ops=d.chunks[1].ops;
          if(name==='lines'){
            for(const [i,title] of ['Straight','Great circle','Rhumb'].entries()){
              ops.push(['PUSH'],['TSIZE',15],['TEXT',[12+250*i,18],title],
                ['MAPVIEW',[8+250*i,28],230,132,8500000,-17000000,-8500000,17000000,0,0],
                ['WIDTH',4],['MLINE',5500000,-12000000,-1000000,11000000,i,''],['POP']);
            }
          }else{
            d.chunks[0].ops=[['HATCH',20,4,8,3,1,2],['PATTERN',21,8,8,[['FILL',5],['RECT',[0,0],4,4]]]];
            for(const [i,title] of ['Solid','Hatch','Tile pattern'].entries()){
              ops.push(['PUSH'],['TSIZE',15],['TEXT',[12+250*i,24],title],['STROKE',[1,21,22][i]],['WIDTH',20],['MOVE',[20+250*i,132]],
                ['POLYLINE',[[20+250*i,132],[120+250*i,48],[220+250*i,132]]],['POP']);
            }
          }
          return Array.from(api.encode(JSON.stringify(d)));
        }""",
            name,
        )
        filename = "audit-" + name + ".sbrd"
        page.locator("#file").set_input_files(
            {
                "name": filename,
                "mimeType": "application/octet-stream",
                "buffer": bytes(raw),
            }
        )
        page.wait_for_function(
            "n=>document.querySelector('#name').textContent.includes(n)", arg=filename
        )
        if name == "lines":
            # Render the same file without the optional local geographic reference overlay.
            page.evaluate(
                """async bytes=>{
              const api=await(await import('./core.js')).loadCore();
              const ink=new DOMParser().parseFromString(api.svg(Uint8Array.from(bytes)),'image/svg+xml').documentElement;
              document.querySelector('#picture svg').replaceChildren(...Array.from(ink.children));
            }""",
                raw,
            )
        page.locator("#picture svg.recv").screenshot(
            path=SHOTS
            / (
                "pages-main-desktop-dark-"
                + ("06-map-lines" if name == "lines" else "07-stroke-paints")
                + ".png"
            )
        )
    signed = next(
        v
        for v in json.loads(Path("spec/vectors/vectors.json").read_text())
        if v["name"] == "signed"
    )
    page.locator("#file").set_input_files(
        {
            "name": "signed.sbrd",
            "mimeType": "application/octet-stream",
            "buffer": bytes.fromhex(signed["hex"]),
        }
    )
    page.locator("#verify").wait_for()
    # Only the public verification status is photographed.
    page.locator("#verify").screenshot(
        path=SHOTS / "pages-main-desktop-dark-08-signature-status.png"
    )
    browser.close()
