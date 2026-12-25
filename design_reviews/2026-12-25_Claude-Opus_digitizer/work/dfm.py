from shp import *
from collections import Counter
import re
# vias in pads
P=[(r,q,padpoly(q),'F.Cu' if FP[r]['layer']=='F.Cu' else 'B.Cu') for r,f in FP.items() for q in f['pads'] if q['type']=='smd' and q['num']]
n=0;c=Counter();part=Counter()
for v in VIA:
    pt=Point(v['x'],v['y'])
    for r,q,g,l in P:
        if g.distance(pt)<v['h']/2:
            k='full' if g.contains(pt.buffer(v['h']/2)) else 'partial'
            c[k]+=1; part[(k,re.match('[A-Z]+',r).group())]+=1; break
print('vias',len(VIA),'whose hole touches an smd pad',dict(c)); print(part)
print('via sizes',Counter((v['d'],v['h']) for v in VIA))
# hole to hole
H=[(v['x'],v['y'],v['h'],'via '+v['net']) for v in VIA]+[(q['x'],q['y'],max(float(a) for a in q['drill'] if a!='oval') ,r+'.'+q['num']) for r,f in FP.items() for q in f['pads'] if q['drill']]
m=[]
for i in range(len(H)):
    for j in range(i):
        d=math.hypot(H[i][0]-H[j][0],H[i][1]-H[j][1])-(H[i][2]+H[j][2])/2
        if d<.3: m.append((round(d,3),H[i][3],H[j][3],round(H[i][0],2),round(H[i][1],2)))
print('hole to hole under 0.3:',len(m),sorted(m)[:6])
# pad-pad gaps on F.Cu mask
from shapely.strtree import STRtree
for L in('F.Cu','B.Cu'):
    G=[(r,q,g) for r,q,g,l in P if l==L]; T=STRtree([g for *_,g in G]); s=[]
    for i,(r,q,g) in enumerate(G):
        for j in T.query(g.buffer(.2)):
            if j<i:
                d=g.distance(G[j][2])
                if d<.2 and q['net']!=G[j][1]['net'] or d<0.15 and r!=G[j][0]: s.append((round(d,3),r+'.'+q['num'],G[j][0]+'.'+G[j][1]['num']))
    cc=Counter((a,re.match('[A-Z]+\d*',b).group() ) for a,b,_ in s)
    print(L,'gaps under 0.2',len(s)); print(sorted((k,v) for k,v in cc.items())[:40])
    print([x for x in sorted(s) if x[1].split('.')[0]!=x[2].split('.')[0]][:30])
# distance to edge
E=box(150,92,250,158)
d=sorted((round(min(g.bounds[0]-150,250-g.bounds[2],g.bounds[1]-92,158-g.bounds[3]),2),r+'.'+q['num']) for r,q,g,l in P)
print('nearest to edge',d[:12])
t=sorted((round(min(min(s['x1'],s['x2'])-150,250-max(s['x1'],s['x2']),min(s['y1'],s['y2'])-92,158-max(s['y1'],s['y2']))-s['w']/2,2),s['net'],s['layer']) for s in SEG)
print('tracks nearest edge',t[:6])
for h in('H1','H2','H3','H4'):
    x0,y0=FP[h]['x'],FP[h]['y']; pt=Point(x0,y0)
    a=sorted((round(g.distance(pt),2),r+'.'+q['num'],l) for r,q,g,l in P)[:4]
    b=sorted((round(LineString([(s['x1'],s['y1']),(s['x2'],s['y2'])]).distance(pt)-s['w']/2,2),s['net'],s['layer']) for s in SEG if (s['x1'],s['y1'])!=(s['x2'],s['y2']))[:3]
    print(h,a,b)
