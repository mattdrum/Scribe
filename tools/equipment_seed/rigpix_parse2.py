import re,html,json
def c(x): return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',x))).strip()
out={}
for f in ['rotators','poweramps','psu','antennas','accessories','cwgear','microphones']:
    h=open(f'rp2/{f}.html',encoding='latin1').read()
    rows=[];title=''
    for m in re.finditer(r'<h3>(.*?)</h3>|(<tr bgcolor="#ffffcc">.*?</table>)',h,re.S|re.I):
        if m.group(1) is not None: title=c(m.group(1)); continue
        tb=m.group(2)
        cols=[c(x) for x in re.findall(r'<th[^>]*>(.*?)</th>',re.search(r'<tr bgcolor="#ffffcc">(.*?)</tr>',tb,re.S|re.I).group(1),re.S)]
        for tr in re.findall(r'<tr>(.*?)</tr>',tb,re.S):
            tds=re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)
            if len(tds)!=len(cols): continue
            d={k:c(v) for k,v in zip(cols,tds)}
            a=re.search(r'<a href="([^"]+)">',dict(zip(cols,tds))['Model'])
            d['href']=a.group(1) if a else ''; d['brand']=title; d['file']=f
            rows.append(d)
    out[f]=rows; print(f,len(rows))
json.dump(out,open('rp2_rows.json','w'),ensure_ascii=False,indent=0)
