from gbr import *
from collections import defaultdict,Counter
b,f=board();c=cpl()
for nm in('F_Mask','B_Mask'):
    ob=load(nm);B=[bb(o['poly']) for o in ob]; res=[]
    for i in range(len(ob)):
        for j in range(i):
            A,D=B[i],B[j]
            if A[0]-D[2]>.25 or D[0]-A[2]>.25 or A[1]-D[3]>.25 or D[1]-A[3]>.25: continue
            d=pdist(ob[i]['poly'],ob[j]['poly'])
            if d<.2: res.append((round(d,3),ob[i]['C'],ob[j]['C'],round(sum(B[i][::2])/2,2),round(sum(B[i][1::2])/2,2)))
    res.sort(); print(nm,len(ob),'strips<0.2:',Counter((r[0],)+tuple(sorted({r[1],r[2]})) for r in res if r[0]>0).most_common(80)[:0])
    agg=defaultdict(list)
    for r in res: agg[(r[0],f[r[1]]['name'].split(':')[-1][:22] if r[1] in f else r[1],r[1]==r[2])].append(r)
    for k in sorted(agg)[:28]: print('  ',k,len(agg[k]),agg[k][0])
# drill classes
from collections import Counter
print(Counter((h[2],h[4]) for h in drills('PTH')))
t2=[h for h in drills('PTH') if h[4] in '23']
for r,F in f.items():
    n=[p for p in F['pads'] if p['drill'] and float(p['drill'][0])<.5]
    if n: print(r,Counter((p['n'],p['drill'][0],p['w']) for p in n),n[0]['x'],n[0]['y'],n[0]['layers'])
print(len(t2))
vs=ga(b,'via'); print('vias',len(vs),Counter((g(v,'size')[1],g(v,'drill')[1],tuple(g(v,'layers')[1:])) for v in vs)); 
P0={(round(float(g(v,'at')[1])-150,3),round(158-float(g(v,'at')[2]),3)) for v in vs}
dr={(round(h[0],3),round(h[1],3)) for h in drills('PTH')}
pp={(round(p['x'],3),round(p['y'],3)) for F in f.values() for p in F['pads'] if p['drill']}
print('drill not in board',[d for d in dr if d not in P0|pp][:10],'board not in drill',[d for d in P0|pp if d not in dr])
hs=drills('PTH')+drills('NPTH'); m=sorted((round(math.hypot(a[0]-q[0],a[1]-q[1])-a[2]/2-q[2]/2,3),a[:3],q[:3]) for i,a in enumerate(hs) for q in hs[:i] if abs(a[0]-q[0])<1 and abs(a[1]-q[1])<1); print('hole-hole edge',m[:6]); 
print('slots',[h for h in hs if h[3]])
print('hole to edge',sorted((round(min(h[0],100-h[0],h[1],58-h[1])-h[2]/2,3),h[:3]) for h in hs)[:4])
