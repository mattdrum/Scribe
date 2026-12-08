"""Run from the repo root with Python Playwright and the four local sites served."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

SHOTS = Path("docs/editor/audit-shots")
TARGETS = {"pages-main": 4174, "app-main": 4188, "app-78": 4189, "pages-merged": 4173, "app-merged": 4187}

def blank(page, pages):
    if pages:
        page.wait_for_function("document.querySelector('#bytes')?.textContent.includes('bytes')")
        page.locator("#new").click()
        page.locator("#picture svg").wait_for()
    else:
        page.locator("#newdoc").click()
        page.locator("#viewport svg").wait_for()

def run(browser, target, port, viewport, width, height, scheme):
    pages = target.startswith("pages")
    context = browser.new_context(viewport={"width":width,"height":height},
                                  color_scheme="light" if scheme=="system" else scheme,
                                  service_workers="block")
    page = context.new_page()
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type=="error" else None)
    page.on("dialog", lambda dlg: dlg.accept())
    page.route("**/*",lambda route: route.continue_() if route.request.url.startswith(("http://127.0.0.1:", "data:", "blob:")) else route.abort())
    page.add_init_script("""window.framesNearPaint=[]; let n=0; function sample(t) {
      framesNearPaint.push([Math.round(t),document.documentElement.dataset.mode||null,
          document.body && getComputedStyle(document.body).backgroundColor]);
      if (++n<30) requestAnimationFrame(sample); } requestAnimationFrame(sample);""")
    page.goto(f"http://127.0.0.1:{port}/")
    if page.locator("[data-appearance]").count():
        appearance=page.locator("[data-appearance]").first
        if not appearance.is_visible():
            page.locator("details.menu summary").click()
        appearance.click()
        appearance_mode=page.locator('.appearance-dialog [name=mode]')
        default_mode=appearance_mode.input_value()
        appearance_mode.select_option(scheme)
        page.locator(".appearance-dialog button").last.click()
        page.reload()
    else:
        default_mode=None
    blank(page,pages)
    page.evaluate("window.scrollTo(0,0)")
    selector="#view" if pages else "#stage"
    page.wait_for_timeout(150)
    result = page.evaluate("""selector => {
      const rect = s => { let r=document.querySelector(s)?.getBoundingClientRect(); return r?.height ? Math.round(r.top+scrollY):null; };
      return {canvasTop:rect(selector), toolsTop:rect('#tool-row') ?? rect('#tools'), pageHeight:document.documentElement.scrollHeight,
        label:document.documentElement.dataset.mode || null, bg:getComputedStyle(document.body).backgroundColor,
        paint:performance.getEntriesByType('paint').map(p=>[p.name,Math.round(p.startTime)]),frames:window.framesNearPaint,
        tools:[...document.querySelectorAll('[data-tool]')].map(e=>e.textContent.trim()), documentWidth:document.documentElement.scrollWidth};
    }""",selector)
    if scheme=="system":
        page.emulate_media(color_scheme="dark")
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        result["onOsDark"]=page.evaluate("({mode:document.documentElement.dataset.mode || null,bg:getComputedStyle(document.body).backgroundColor})")
        page.emulate_media(color_scheme="light")
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
    result.update(target=target,viewport=viewport,scheme=scheme,defaultMode=default_mode,errors=sorted(set(errors)))
    # The blank document is synthetic. Conceal pre-existing sample titles and station defaults.
    masks=page.locator("#samples button,#ex-grid .card,#qso-form input,#slot-call,#slot-name,#slot-qth,#slot-grid,#fm-call,#radio-call,#lookup,[data-query]")
    if not target.endswith("merged"):
        page.screenshot(path=SHOTS / f"{target}-{viewport}-{scheme}-01-new.png",mask=[masks],mask_color="#59635f")
    context.close()
    return result

if __name__=="__main__":
    SHOTS.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROME") or None,args=["--no-sandbox"])
        for target,port in TARGETS.items():
            for viewport,w,h in [("desktop",1440,900),("phone",390,844)]:
                for scheme in ("dark","light","system"):
                    print(json.dumps(run(browser,target,port,viewport,w,h,scheme)),flush=True)
        browser.close()
