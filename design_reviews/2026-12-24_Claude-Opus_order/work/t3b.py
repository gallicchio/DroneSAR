from gbr import *
b,f=board()
o=load('F_Cu'); im=ras(o)
bo=[]
for z in ga(b,'zone'):
    for q in ga(z,'filled_polygon'):
        if g(q,'layer')[1]=='F.Cu': bo.append(dict(poly=[(float(p[1])-150,158-float(p[2])) for p in ga(g(q,'pts'),'xy')],pol=1))
for s in ga(b,'segment'):
    if g(s,'layer')[1]=='F.Cu':
        w=float(g(s,'width')[1]); a,e=[(float(g(s,k)[1])-150,158-float(g(s,k)[2])) for k in('start','end')]; bo.append(dict(poly=hull(circ(*a,w/2)+circ(*e,w/2)),pol=1))
ex=im&~ras(bo)&~ras([q for q in o if q['kind']=='flash'])
ex=ex[1:-1,1:-1]&ex[:-2,1:-1]&ex[2:,1:-1]&ex[1:-1,:-2]&ex[1:-1,2:]
ys,xs=np.nonzero(ex); from collections import Counter
print(Counter((round(x/S-2),round(H-2-y/S)) for x,y in zip(xs,ys)).most_common(20))
for k in ('gr_line','gr_poly','gr_rect','gr_circle','gr_arc'):
    for q in ga(b,k): 
        if 'Cu' in g(q,'layer')[1]: print(str(q)[:300])
for r,F in f.items():
    for q in F['raw']:
        if isinstance(q,list) and q[0].startswith('fp_') and g(q,'layer') and 'Cu' in g(q,'layer')[1]: print(r,str(q)[:200])
