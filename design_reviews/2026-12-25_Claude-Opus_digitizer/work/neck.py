from shp import *
import sys
def necks(net,layer,zones=True):
    g=copper(net,layer)
    ps=[Polygon(P).buffer(0) for z in ZON if z['net']==net for l,P in z['fill'] if l==layer]
    for p in ps:
        vs=[v for v in VIA if v['net']==net and p.buffer(.05).contains(Point(v['x'],v['y']))]
        if p.area<3 or len(vs)<2: continue
        prev=None
        for w in [0.1,0.12,0.15,0.2,0.25,0.3,0.4,0.5,0.7,1.0,1.5]:
            e=p.buffer(-w/2)
            parts=[q for q in (e.geoms if hasattr(e,'geoms') else [e]) if not q.is_empty]
            # group vias by part
            grp={}
            for v in vs:
                d=[(q.distance(Point(v['x'],v['y'])),i) for i,q in enumerate(parts)]
                if d and min(d)[0]<w/2+.35: grp.setdefault(min(d)[1],[]).append((round(v['x'],1),round(v['y'],1)))
            if len(grp)>1 and len(grp)!=prev:
                print(net,layer,'area %.0f'%p.area,'splits below width',w,'into',[ (len(k),k[:4]) for k in sorted(grp.values(),key=len,reverse=True)][:5])
                prev=len(grp)
                if len(grp)>5: break
for n in sys.argv[1:]:
    for l in ('F.Cu','In2.Cu'): necks(n,l)
