from shp import *
import shapely
nets=sorted({q['net'] for f in FP.values() for q in f['pads'] if q['net'] and not q['net'].startswith('unconn')})
LAY=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
def islands(net):
    parts=[]
    for l in LAY:
        g=copper(net,l)
        if g.is_empty: continue
        for p in (g.geoms if hasattr(g,'geoms') else [g]): parts.append((l,p))
    par=list(range(len(parts)))
    def find(i):
        while par[i]!=i: i=par[i]
        return i
    links=[(v['x'],v['y']) for v in VIA if v['net']==net]+[(q['x'],q['y']) for f in FP.values() for q in f['pads'] if q['net']==net and q['type']=='thru_hole']
    for x0,y0 in links:
        P=Point(x0,y0); k=[i for i,(l,p) in enumerate(parts) if p.distance(P)<.02 ]
        # through-hole annulus: pad has hole not modelled, fine
        for i in k[1:]: par[find(i)]=find(k[0])
    return parts,[find(i) for i in range(len(parts))]
if __name__=='__main__':
    bad=0
    for n in nets:
        parts,r=islands(n)
        # which islands hold pads
        S={}
        for ref,f in FP.items():
            for q in f['pads']:
                if q['net']!=n: continue
                for i,(l,p) in enumerate(parts):
                    if onlayer(q,l) and p.distance(Point(q['x'],q['y']))<.02: S.setdefault(r[i],set()).add(ref+'.'+q['num'])
        if len(S)>1: bad+=1; print(n,'ISLANDS',[sorted(s)[:12] for s in S.values()])
    print(len(nets),'nets, split:',bad)
