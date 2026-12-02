import json,re
rows=json.load(open('rp_rows.json'))
BASEDIR={'mischam':'mischam','miscrx':'miscrx'}
big={'icom','kenwood','yaesu'}
def yr(r):
    m=re.match(r'(\d{4})$',r['year']); return int(m.group(1)) if m else None
def y3(r): return r['year'][:3]
def ok(r):
    s,sec=r['src'],r['sec']; y=yr(r); d=y3(r)
    recent = lambda lo: (y is not None and y>=lo) or (y is None and d in [str(i)[:3] for i in range(lo,2030)])
    if s=='mischam':
        if sec=='ht': return recent(2005)
        if sec=='hfandmore': return recent(2000)
        if sec in('mobile','mobilevuhf','basevuhf'): return recent(2010)
        return False
    if s=='miscrx':
        return sec in('sdr',) or (sec=='base' and recent(2005))
    if sec=='ht' and re.search(r'(^|[^0-9.])(10|20|40|80|160)(-\d+)?\s*m\b',r['bands']) and (y or 0)>=1995: return True
    if sec in('ht','mobilevuhf','basevuhf'):
        return recent(2005 if s in big else (2008 if s=='alinco' else 2003))
    if sec in('hfandmore','rx','rxbasemobile','rxportable','sdr','lora','hf','hftrcvr','trcvrs','conventional','computer'):
        if s in('heathkit','standard'): return False
        if s in('collins','drake','tentec'): return y is not None and y>=1975
        return recent(1980)
    return False
sel=[r for r in rows if ok(r)]
if __name__=='__main__':
    from collections import Counter
    print(len(sel),Counter(r['src'] for r in sel).most_common())
json.dump(sel,open('sel.json','w'),indent=0,ensure_ascii=False)
