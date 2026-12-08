import extra_tunes as X, checkbars as C
import mel
for t in X.EXTRA:
    _, st = C.build(t['bars'], t['pickup'])
    lens = [st[i+1]-st[i] for i in range(len(st)-1)]
    p = C.problems(t['bars'], t['pickup'])
    if p:
        print(t['title'], [' / '.join(b.split()).replace('/', '/') for b in t['bars']])
        print('    lens', [str(x) for x in lens], 'pickup' if t['pickup'] else '')
