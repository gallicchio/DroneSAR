from shp import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
z=[z for z in ZON if z['net']=='1V1' and 'In2.Cu' in z['layers']][0]
print('outline',z['poly']); print('min thickness',kid(z['raw'],'min_thickness'),kid(kid(z['raw'],'fill') or [],'thermal_gap'))
p=Polygon([P for l,P in z['fill']][0]).buffer(0)
for w in [x/100 for x in range(8,20)]:
    e=p.buffer(-w/2); n=len(e.geoms) if hasattr(e,'geoms') else 1
    A=sorted([round(q.area,1) for q in (e.geoms if hasattr(e,'geoms') else [e])],reverse=True)
    print(w,n,A[:4])
fig,ax=plt.subplots(1,2,figsize=(16,8))
for a,(b,t) in zip(ax,[((194,117,222,140),'In2 1V1'),((202,120.8,205.6,124.4),'neck')]):
    for zz in ZON:
        for l,P in zz['fill']:
            if l=='In2.Cu': a.fill(*zip(*P),alpha=.8 if zz['net']=='1V1' else .25,color={'1V1':'r','V6':'g','3V3':'orange'}.get(zz['net'],'b'))
    for v in VIA: a.add_patch(plt.Circle((v['x'],v['y']),v['d']/2,color='k' if v['net']!='1V1' else 'y'))
    a.set_xlim(b[0],b[2]);a.set_ylim(b[3],b[1]);a.set_aspect('equal');a.set_title(t);a.grid(1)
plt.savefig('img/neck.png',dpi=70)
