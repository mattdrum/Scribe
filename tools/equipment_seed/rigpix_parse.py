import re,glob,html,json,os
def c(x): return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',x))).strip()
rows=[]
for f in sorted(glob.glob('rp/*.html')):
    brand=os.path.basename(f)[:-5]
    h=open(f,encoding='latin1').read()
    # walk through tables
    pos=0
    sec='';title=''
    for m in re.finditer(r'<a name="([^"]+)"></a>|<h3>(.*?)</h3>|(<tr bgcolor="#ffffcc">.*?</table>)',h,re.S|re.I):
        if m.group(1): sec=m.group(1)
        elif m.group(2) is not None: title=c(m.group(2))
        else:
            tb=m.group(3)
            hdr=re.search(r'<tr bgcolor="#ffffcc">(.*?)</tr>',tb,re.S|re.I)
            cols=[c(x) for x in re.findall(r'<th[^>]*>(.*?)</th>',hdr.group(1),re.S|re.I)]
            for tr in re.findall(r'<tr>(.*?)</tr>',tb,re.S|re.I):
                tds=re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S|re.I)
                if len(tds)!=len(cols): continue
                d=dict(zip(cols,tds))
                a=re.search(r'<a href="([^"]+)">',d['Model'])
                if not a: continue
                rows.append(dict(src=brand,sec=sec,sectitle=title,href=a.group(1),model=c(d['Model']),bands=c(d['Band/QRG']),modes=c(d['Mode']),power=c(d.get('Max O/P','')),year=c(d['Year']),note=c(d['Quicknote'])))
json.dump(rows,open('rp_rows.json','w'),indent=0,ensure_ascii=False)
from collections import Counter
print(len(rows)); print(sorted(Counter((r['src'],r['sec'],r['sectitle']) for r in rows).items()))
