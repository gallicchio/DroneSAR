from gbr import *
from collections import Counter,defaultdict
b,f=board();c=cpl()
T=[]
def txt(n,own,F=None):
    for t in ga(n,'gr_text')+ga(n,'fp_text')+ga(n,'property'):
        ly=g(t,'layer'); 
        if not ly or 'SilkS' not in ly[1] or g(t,'hide'): continue
        s=t[2] if t[0]!='gr_text' else t[1]
        e=g(g(t,'effects'),'font'); at=[float(v) for v in g(t,'at')[1:]]
        x,y=at[0],at[1]
        if F: dx,dy=rot(x,y,F['rot']);x,y=F['x']+dx,F['y']-dy
        else: x,y=x-150,158-y
        T.append((ly[1],s,float(g(e,'size')[1]),float(g(e,'size')[2]),float((g(e,'thickness') or [0,0])[1]),round(x,2),round(y,2),at[2] if len(at)>2 else 0,own))
txt(b,'board')
for r,F in f.items(): txt(F['raw'],r,F)
print('smallest',sorted((t[2],t[3],t[4],t[1]) for t in T)[:6],'thinnest',sorted((t[4],t[2],t[1]) for t in T)[:5],Counter((t[2],t[3],t[4]) for t in T))
for t in sorted(T): print('  ',t)
print('silk line widths',Counter(float(o['ap'][1].split('X')[0]) for n in('F_Silkscreen','B_Silkscreen') for o in load(n) if o['kind']=='draw'))
for n,m in(('F_Silkscreen','F_Mask'),('B_Silkscreen','B_Mask')):
    o=load(n); k=next(i for i,q in enumerate(o) if q['pol']==0); print(n,'first clear',k,'of',len(o),'dark after',sum(q['pol'] for q in o[k:]))
    dark=ras([q for q in o if q['pol']]); mk=ras(load(m)); hit=dark&mk
    ink=ras(o); print('  ink on mask opening px',int((ink&mk).sum()),'clipped px',int(hit.sum()))
    # what is clipped
    cl=Counter()
    mo=load(m)
    import itertools
    for q in o:
        if q['pol'] and q['kind']!='x':
            B1=bb(q['poly'])
            for w in mo:
                B2=bb(w['poly'])
                if B1[0]<B2[2] and B2[0]<B1[2] and B1[1]<B2[3] and B2[1]<B1[3] and pdist(q['poly'],w['poly'])==0: cl[(q['C'],w['C'])]+=1
    print('  clipped objs',cl)
    hs=drills('PTH')+drills('NPTH'); hh=ras([dict(poly=circ(x,y,d/2),pol=1) for x,y,d,_,_ in hs]); 
    hv=[(x,y,d) for x,y,d,_,_ in hs if (lambda i:ink[i])(px(x,y))]; print('  silk over holes px',int((ink&hh).sum()),'holes centre under ink',len(hv),hv[:10])
