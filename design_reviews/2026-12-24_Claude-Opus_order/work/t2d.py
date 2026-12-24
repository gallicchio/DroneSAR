from lib import *
b,f=board();vs=[(float(g(v,'at')[1])-150,158-float(g(v,'at')[2])) for v in ga(b,'via')]
for r in cpl():
    if r[0]!='U': continue
    ps=[p for p in f[r]['pads'] if p['n'] and p['type']=='smd']; p=max(ps,key=lambda p:p['w']*p['h'])
    if p['w']<.9 and p['h']<1.5 or min(p['w'],p['h'])<.65: continue
    h=vs+[(q['x'],q['y']) for q in f[r]['pads'] if q['drill']]
    a=(p['w'],p['h']) if (p['a']%180)<1 else (p['h'],p['w'])
    n=sum(abs(x-p['x'])<a[0]/2 and abs(y-p['y'])<a[1]/2 for x,y in h)
    print(r,p['n'],p['w'],p['h'],'holes in EP',n,'paste pieces',sum('F.Paste' in q['layers'] and not q['n'] for q in f[r]['pads']))
