"""Exercise authoring from a blank document. Run with the local audit servers."""

import base64
import json
import os
import tempfile
from pathlib import Path

from layout import SHOTS, blank
from playwright.sync_api import sync_playwright
from selection import click, drag, save, tool


def run(browser, target, port, decoder, folder):
    pages = target == "Pages main"
    page = browser.new_page(
        viewport={"width": 1440, "height": 900}, service_workers="block"
    )
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))

    def on_dialog(dlg):
        dlg.accept("W1QTH") if dlg.type == "prompt" else dlg.accept()

    page.on("dialog", on_dialog)
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(("http://127.0.0.1:", "blob:", "data:"))
            else route.abort()
        ),
    )
    url = f"http://127.0.0.1:{port}/"
    svg = "#picture svg.recv" if pages else "#viewport svg"

    def fresh():
        page.goto(url)
        blank(page, pages)

    def summary(name):
        dest = folder / (name + ".sbrd")
        raw = save(page, "#save", dest)
        report = decoder.evaluate(
            """async bytes=>{
          const api=await(await import('./core.js')).loadCore();
          const m=await import('./model.js');
          const doc=JSON.parse(api.decode_json(Uint8Array.from(bytes)));
          const names=new Set(); function visit(ops) { for (const op of ops??[]) {
            names.add(op[0]); if(op[0]==='SYMDEF')visit(op[2]); if(op[0]==='REPEAT')visit(op[5]);}}
          doc.chunks.forEach(c=>visit(c.ops));
          return {ops:[...names], chunks:doc.chunks.map(c=>c.type),caps:doc.caps,
              bytes:bytes.length,air:m.airtime(bytes.length)};
        }""",
            list(raw),
        )
        return report

    logs = {}
    tools = [
        "text",
        "line",
        "polyline",
        "rect",
        "ellipse",
        "arc",
        "arrow",
        "icon",
        "chart",
        "qr",
        "image",
        "dim",
        "pin",
        "path",
    ]
    for name in tools:
        fresh()
        if pages:
            page.locator("#label").fill("W1QTH")
        tool(page, name)
        if name == "image":
            png = base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
            )
            inp = page.locator("input[type=file][accept*='image']").first
            if inp.count():
                inp.set_input_files(
                    {"name": "dot.png", "mimeType": "image/png", "buffer": png}
                )
        if name in ["line", "rect", "ellipse", "arrow"] or name == "dim" and pages:
            drag(page, svg, (96, 104), (232, 192))
        elif name in ["polyline", "arc", "path"] or name == "dim":
            for x, y in [(112, 112), (200, 144), (152, 216)][
                : 2 if name == "dim" else 3
            ]:
                click(page, svg, x, y)
            if name in ["polyline", "path"]:
                finish = page.locator("#finish-points" if pages else "#finish-path")
                if finish.is_visible():
                    finish.click()
                else:
                    page.keyboard.press("Enter")
        elif name == "image" and not pages:
            with page.expect_file_chooser() as choice:
                click(page, svg, 120, 120)
            choice.value.set_files(
                {"name": "dot.png", "mimeType": "image/png", "buffer": png}
            )
            page.wait_for_function(
                "document.querySelector('#viewport svg image')!==null"
            )
        else:
            click(page, svg, 120, 120)
        logs[name] = summary(name)
        if pages:
            logs[name]["hint"] = page.locator("#tool-hint").inner_text()
        if name == "chart" and pages:
            page.locator(svg).screenshot(
                path=SHOTS / "pages-main-desktop-dark-03-chart.png"
            )
        if name == "text":
            before = Path(folder / "text.sbrd").read_bytes()
            page.locator("#undo").click()
            empty = summary("undo")
            page.locator("#redo").click()
            after = summary("redo")
            logs[name]["undoRedo"] = (
                "TEXT" not in empty["ops"] and "TEXT" in after["ops"]
            )
            page.locator("#file").set_input_files(folder / "text.sbrd")
            page.wait_for_function(
                "document.querySelector('#name,#document-title,#meta')?.textContent.includes('text.sbrd') || document.querySelector('#meta')?.textContent.includes('text.sbrd')"
            )
            summary("reopened")
            logs[name]["reopenedIdentical"] = (
                before == (folder / "reopened.sbrd").read_bytes()
            )
            raw = save(page, "#export-png" if pages else "#png", folder / "qsl.png")
            logs[name]["png"] = raw.startswith(b"\x89PNG\r\n\x1a\n")
            if pages:
                page.locator("#tree .node-line").filter(
                    has=page.locator(".op", has_text="TEXT")
                ).last.click()
                field = page.locator("#props").get_by_label("Text", exact=True)
                field.fill("W4XAB")
                field.press("Tab")
                logs[name]["editText"] = (
                    page.locator("#tree").get_by_text("W4XAB", exact=False).count() > 0
                )
        if name == "pin":
            tool(page, "path")
            click(page, svg, 224, 176)
            click(page, svg, 320, 224)
            finish = page.locator("#finish-points" if pages else "#finish-path")
            if finish.is_visible():
                finish.click()
            else:
                page.keyboard.press("Enter")
            logs["map"] = summary("map")
        if name == "icon":
            click(page, svg, 320, 160)
            logs["secondIcon"] = summary("secondIcon")
    # Attempt a real placement edit on each App object. Verify the target's
    # operands in the downloaded file, since enabled toolbar buttons can mislead.
    if not pages:
        for name, op, xy in [
            ("text", "TEXT", (120, 120)),
            ("rect", "RECT", (144, 144)),
            ("line", "LINE", (232, 192)),
            ("ellipse", "ELLIPSE", (164, 148)),
            ("arrow", "LINE", (232, 192)),
            ("arc", "ARC", (112, 112)),
            ("icon", "USE", (120, 120)),
            ("qr", "QR", (120, 120)),
            ("chart", "CHART", (125, 125)),
            ("image", "IMAGE", (120, 120)),
            ("dim", "XOP", (112, 112)),
            ("polyline", "POLYLINE", (112, 112)),
            ("pin", "GEOMARK", (120, 120)),
            ("path", "GEOPATH", (112, 112)),
        ]:
            src = folder / (name + ".sbrd")
            page.locator("#file").set_input_files(src)
            page.wait_for_function(
                "name=>document.querySelector('#meta').textContent.includes(name)",
                arg=src.name,
            )
            if page.locator("#mode").inner_text() == "Edit":
                page.locator("#mode").click()
            tool(page, "select")
            drag(page, svg, xy, (xy[0] + 32, xy[1] + 16))
            moved = save(page, "#save", folder / "moved.sbrd")

            def read_ops(raw, op=op):
                return decoder.evaluate(
                    """async ({bytes,op})=>{
                  const api=await(await import('./core.js')).loadCore();
                  return JSON.parse(api.decode_json(Uint8Array.from(bytes))).chunks.flatMap(c=>c.ops||[]).filter(o=>o[0]===op);
                }""",
                    {"bytes": list(raw), "op": op},
                )

            original = read_ops(src.read_bytes())
            logs[name]["moveTarget"] = original != read_ops(moved)
            click(page, svg, xy[0] + 32, xy[1] + 16)
            if page.locator("#del").is_enabled():
                page.locator("#del").click()
            deleted = save(page, "#save", folder / "deleted.sbrd")
            logs[name]["deleteTarget"] = len(read_ops(deleted)) < len(original)
    fresh()
    # A card from blank primitives, independent of the template library.
    tool(page, "rect")
    drag(page, svg, (32, 32), (512, 280))
    for message, y in [("QSL DE W1QTH", 88), ("TO W4XAB", 152), ("REPORT 599", 216)]:
        if pages:
            page.locator("#label").fill(message)
        else:
            page.remove_listener("dialog", on_dialog)

            def answer(dlg, message=message):
                dlg.accept(message) if dlg.type == "prompt" else dlg.accept()

            page.on("dialog", answer)
        tool(page, "text")
        click(page, svg, 64, y)
        if not pages:
            page.remove_listener("dialog", answer)
            page.on("dialog", on_dialog)
    logs["card"] = summary("card")
    if pages:
        page.locator(svg).screenshot(path=SHOTS / "pages-main-desktop-dark-04-card.png")
    if not pages:
        page.locator("#reply").click()
        logs["reply"] = summary("reply")
    if pages:
        fresh()
        tool(page, "part")
        if not page.locator("#circuit-new").is_visible():
            page.locator("#circuit-tools summary").first.click()
        page.locator("#circuit-new").click()
        page.locator("#circuit-symbol").select_option(label="resistor")
        page.locator("#circuit-value").fill("1k")
        page.locator("#circuit-at").click()
        page.locator("#circuit-x").fill("20")
        page.locator("#circuit-at").click()
        page.locator("#circuit-from").select_option("0,0")
        page.locator("#circuit-to").select_option("1,0")
        page.locator("#circuit-connect").click()
        logs["circuit"] = summary("circuit")
        page.locator(svg).screenshot(
            path=SHOTS / "pages-main-desktop-dark-05-circuit.png"
        )
        logs["circuit"]["parts"] = page.locator('#tree [data-id*="/part/"]').count()
        logs["circuit"]["nets"] = page.locator('#tree [data-id*="/net/"]').count()
    logs["errors"] = errors
    page.close()
    return logs


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as temp:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROME") or None, args=["--no-sandbox"]
        )
        decoder = browser.new_page()
        decoder.goto("http://127.0.0.1:4173/")
        for name, port in [("Pages main", 4174), ("App main", 4188), ("App #78", 4189)]:
            print(
                json.dumps([name, run(browser, name, port, decoder, Path(temp))]),
                flush=True,
            )
        browser.close()
