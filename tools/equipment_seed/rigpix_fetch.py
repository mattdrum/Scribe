import json,re,os,time,subprocess,html
sel=json.load(open('sel.json'))
os.makedirs('pages',exist_ok=True)
for r in sel:
    d=r['src']; url=f"https://rigpix.com/{d}/{r['href']}"
    r['url']=url
    fn='pages/'+d+'__'+r['href']
    if not os.path.exists(fn):
        subprocess.run(['curl','-sL','-m','30','-A','Mozilla/5.0',url,'-o',fn]); time.sleep(0.35)
json.dump(sel,open('sel_url.json','w'),indent=0,ensure_ascii=False)
print('done')
