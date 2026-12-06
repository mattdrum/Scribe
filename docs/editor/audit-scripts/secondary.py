"""Measure catalog interaction and exercise the secondary authoring menus."""

import json
import os
import tempfile
from pathlib import Path

from layout import blank
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright
from selection import at, click, save, tool


def decode(decoder, raw):
    return decoder.evaluate(
        """async bytes=>{
      const api=await(await import('./core.js')).loadCore();
      const doc=JSON.parse(api.decode_json(Uint8Array.from(bytes)));
      return {chunks:doc.chunks.map(c=>c.type), extensions:doc.chunks.filter(c=>c.type==='x').map(c=>c.ext_id),
        instances:doc.chunks.flatMap(c=>c.ops||[]).filter(o=>o[0]==='USE').map(o=>o[1]), ops:[...new Set(doc.chunks.flatMap(c=>c.ops||[]).map(o=>o[0]))],caps:doc.caps,bytes:bytes.length};
    }""",
        list(raw),
    )


def run(page, decoder, folder, host, port):
    pages = host == "Pages"
    origin = f"http://127.0.0.1:{port}/"
    svg = "#picture svg.recv" if pages else "#viewport svg"
    page.goto(origin)
    blank(page, pages)
    results = {}

    def record(key):
        results[key] = decode(decoder, save(page, "#save", folder / "audit.sbrd"))

    if pages:
        page.get_by_label("Card design").select_option("5")
        page.get_by_label("Your callsign", exact=True).fill("W1QTH")
        page.get_by_label("Contact callsign").fill("W4XAB")
        record("compact")
    else:
        if host == "App-78":
            page.goto(origin + "#templates")
        page.locator("#tpl").select_option("5")
        if not page.locator("#slot-call").is_visible():
            page.get_by_text("Station details and style", exact=True).click()
        for id, value in [
            ("call", "W1QTH"),
            ("name", "Operator"),
            ("qth", "Test site"),
            ("grid", "AA00"),
        ]:
            page.locator("#slot-" + id).fill(value)
        page.locator("#byref").check()
        page.locator("#make-card").click()
        if host == "App-78" and not page.locator("#save").is_visible():
            raise ValueError(page.locator("#card-status").inner_text())
        record("compact")
        page.goto(origin)
        blank(page, False)
        if host == "App-78":
            page.locator('[data-panel="dictionary"]').click()
        for query, kind in [("IC-7300", "equipment"), ("CQ", "word")]:
            page.locator("#lookup").fill(query)
            first = (
                page.locator("#lookup-hits button")
                .filter(has_text="· " + ("equip" if kind == "equipment" else "term"))
                .first
            )
            if first.is_visible() or first.count():
                first.click()
                record(kind)
            else:
                try:
                    first.wait_for(timeout=2000)
                except PlaywrightTimeoutError:
                    continue
                first.click()
                record(kind)
        if host == "App-78":
            page.locator('[data-panel="details"]').click()
        page.locator("#add-layer").click()
        record("layer")
        if host == "App-78":
            page.locator('[data-panel="insert"]').click()
        page.locator("#blocks button").first.click()
        record("block")
    page.goto(origin)
    blank(page, pages)
    tool(page, "icon")
    # The App cycles eight IDs, while Pages keeps the chosen definition active.
    for i in range(2 if pages else 9):
        click(page, svg, 80 + 32 * i, 120)
    record("reuse")
    assert len(set(results["reuse"]["instances"])) < len(results["reuse"]["instances"])
    page.goto(origin)
    blank(page, pages)
    if pages:
        catalog = json.loads(Path("web/samples.json").read_text())
        sample = max([Path(i["path"]) for i in catalog], key=lambda p: p.stat().st_size)
    else:
        catalog = json.loads(Path("app/web/examples/catalog.json").read_text())
        sample = max(
            [Path("app/web/examples") / i["file"] for i in catalog],
            key=lambda p: p.stat().st_size,
        )
    page.locator("#file").set_input_files(sample)
    page.wait_for_function(
        "name=>document.querySelector('#name,#meta')?.textContent.includes(name)",
        arg=sample.name,
    )
    if not pages and page.locator("#mode").inner_text() == "Edit":
        page.locator("#mode").click()
    page.evaluate("""() => {window.lag={input:[],pointermove:[]};
      for(const type of Object.keys(lag)) addEventListener(type,e=>{
        if(type==='pointermove' && !(e.buttons&1))return;
        const start=performance.now();requestAnimationFrame(()=>requestAnimationFrame(()=>lag[type].push(performance.now()-start)));
      }, {capture:true});}""")
    if pages:
        page.locator("#label").press_sequentially("W1QTH W4XAB W1QTH", delay=40)
    tool(page, "rect")
    start = at(page, svg, 64, 64)
    page.mouse.move(*start)
    page.mouse.down()
    for i in range(22):
        page.mouse.move(start[0] + 2 * i, start[1] + i)
        page.evaluate("new Promise(requestAnimationFrame)")
    page.mouse.up()
    page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    results["performance"] = {
        "sample": sample.as_posix(),
        "bytes": sample.stat().st_size,
        "twoFramesMs": page.evaluate("window.lag"),
    }
    if not pages:
        # Native modal text entry in the App cannot expose per-key DOM timings.
        tool(page, "text")

        click(page, svg, 60, 60)
        record("promptCommit")
    return results


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as temp:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROME") or None, args=["--no-sandbox"]
        )
        decoder = browser.new_page()
        decoder.goto("http://127.0.0.1:4173/")
        for host, port in [("Pages", 4174), ("App", 4188), ("App-78", 4189)]:
            page = browser.new_page(
                viewport={"width": 1440, "height": 900}, service_workers="block"
            )
            page.set_default_timeout(6500)
            page.on(
                "dialog",
                lambda d: d.accept("W1QTH") if d.type == "prompt" else d.accept(),
            )
            page.route(
                "**/*",
                lambda r: (
                    r.continue_()
                    if r.request.url.startswith(("http://127.0.0.1:", "data:", "blob:"))
                    else r.abort()
                ),
            )
            print(
                json.dumps([host, run(page, decoder, Path(temp), host, port)]),
                flush=True,
            )
            page.close()
        browser.close()
