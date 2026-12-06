"""Compare selection of the exact same Pages-authored file in the three editors."""
from pathlib import Path
import hashlib
import json
import os
import tempfile
from playwright.sync_api import sync_playwright
from layout import SHOTS, blank

def at(page, selector, x, y):
    svg=page.locator(selector)
    svg.scroll_into_view_if_needed()
    return svg.evaluate("""(svg,[x,y])=>{
      const r=svg.getBoundingClientRect(),v=svg.viewBox.baseVal;
      return [r.x+r.width*x/v.width,r.y+r.height*y/v.height];
    }""",[x,y])

def click(page, svg, x, y):
    page.mouse.click(*at(page,svg,x,y))

def drag(page, svg, a,b):
    start=at(page,svg,*a)
    end=at(page,svg,*b)
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(*end,steps=8)
    page.mouse.up()

def tool(page, name):
    button=page.locator('[data-tool="'+name+'"]')
    if button.is_visible():
        button.click()
    else:
        page.locator('#tool-choice').select_option(name)

def save(page, selector, destination):
    with page.expect_download() as d:
        page.locator(selector).click()
    d.value.save_as(destination)
    return Path(destination).read_bytes()

def app_case(page, port, file, cx, cy, target):
    page.goto(f"http://127.0.0.1:{port}/")
    page.locator('#newdoc').wait_for()
    page.wait_for_function("!document.querySelector('#newdoc').disabled")
    page.locator('#file').set_input_files(file)
    page.wait_for_function("name=>document.querySelector('#meta').textContent.includes(name)",arg=file.name)
    page.locator('#viewport svg').wait_for()
    if page.locator('#mode').inner_text()=="Edit":
        page.locator('#mode').click()
    tool(page,'select')
    click(page,'#viewport svg',cx,cy)
    selectable=page.locator('#del').is_enabled()
    drag(page,'#viewport svg',(cx,cy),(cx+50,cy+30))
    drag_recorded=page.locator('#undo').is_enabled()
    reopened=save(page,'#save',file.parent/(target+'.sbrd'))
    if target=='app-78':
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=SHOTS/'app-78-desktop-light-02-reopened-symbol.png')
    native=(440,344)
    tool(page,'icon')
    click(page,'#viewport svg',*native)
    tool(page,'select')
    click(page,'#viewport svg',*native)
    control=page.locator('#del').is_enabled()
    caps=page.evaluate("""async()=>{const {module}=await WebAssembly.instantiateStreaming(fetch('scribe_core.wasm'),{});
      return WebAssembly.Module.exports(module).map(x=>x.name).filter(n=>/schem|dim_move|scribe_doc$/.test(n));}""")
    return {"selectImported":selectable,"moveRecorded":drag_recorded,"selectNative":control,"dragChangedBytes":reopened!=file.read_bytes(),"coreExports":caps}

def run():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROME") or None,args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1440,"height":900},color_scheme="light",service_workers="block")
        page.set_default_timeout(10000)
        page.on('dialog',lambda d:d.accept())
        page.goto("http://127.0.0.1:4174/")
        blank(page,True)
        picture='#picture svg.recv'
        tool(page,'ellipse')
        drag(page,picture,(160,128),(288,224))
        page.locator('#symbol').click()
        saved=Path(tmp)/'ellipse.sbrd'
        raw=save(page,'#save',saved)
        inspected=page.evaluate("""async bytes=>{
          const api=await (await import('./core.js')).loadCore();
          const doc=JSON.parse(api.decode_json(Uint8Array.from(bytes)));
          return {ops:doc.chunks.find(c=>c.type==='D').ops,chunks:doc.chunks.map(c=>c.type),
          caps:['schematic_palette','schematic_new','schematic_info','schematic_change'].filter(n=>typeof api[n]==='function')};}""",list(raw))
        x,y=next(op[1:] for op in inspected['ops'] if op[0]=='TRANSLATE')
        print(json.dumps({"fileBytes":len(raw),"digest":hashlib.sha256(raw).hexdigest(),"meter":page.locator('#airtime').inner_text(),"decoded":inspected}),flush=True)
        for name,port in [('pages-main',4174),('pages-merged',4173)]:
            page.goto(f"http://127.0.0.1:{port}/")
            page.wait_for_function("document.querySelector('#bytes')?.textContent.includes('bytes')")
            page.locator('#file').set_input_files(saved)
            page.locator('#tree .op',has_text='SYMDEF').first.wait_for()
            tool(page,'select')
            click(page,picture,x,y)
            props=page.locator('#props').inner_text()
            print(json.dumps({"target":name,"properties":props,"symbolScaleControl":page.locator('#props').get_by_label('Symbol scale',exact=False).count()}),flush=True)
            for field, value in [('Symbol scale', '32'), ('Rotation (1/1024 turn)', '256')]:
                control=page.locator('#props').get_by_label(field,exact=False)
                control.fill(value)
                control.press('Tab')
            changed=save(page,'#save',Path(tmp)/(name+'.sbrd'))
            drawing=page.evaluate("""async raw=>{
                const api=await (await import('./core.js')).loadCore();
                return JSON.parse(api.decode_json(Uint8Array.from(raw))).chunks.find(c=>c.type==='D').ops;
            }""",list(changed))
            assert ['ROTATE',256] in drawing and ['USE',1,[0,0],32] in drawing, drawing
            print(json.dumps({"target":name,"afterEdit":drawing}),flush=True)
            if name=='pages-main':
                page.locator('#props').screenshot(path=SHOTS/'pages-main-desktop-light-02-symbol-properties.png')
        for name,port in [('app-main',4188),('app-78',4189),('app-merged',4187)]:
            print(json.dumps({"target":name,**app_case(page,port,saved,x,y,name)}),flush=True)
        browser.close()

if __name__=="__main__":
    run()
