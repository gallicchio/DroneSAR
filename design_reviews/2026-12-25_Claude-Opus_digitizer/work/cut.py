from shp import *

class nx:
    class Graph:
        def __init__(s): s.p={}
        def add_node(s,a): s.p.setdefault(a,a)
        def f(s,a):
            while s.p[a]!=a: a=s.p[a]
            return a
        def add_edge(s,a,b): s.p[s.f(a)]=s.f(b)
    @staticmethod
    def connected_components(G):
        d={}
        for a in G.p: d.setdefault(G.f(a),set()).add(a)
        return d.values()
def comps(net,cut=None):
    G=nx.Graph(); parts={}
    for l in ('F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'):
        g=copper(net,l)
        if g.is_empty: continue
        if cut is not None and l=='In2.Cu': g=g.difference(cut)
        parts[l]=[p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.area>.001]
        for i,_ in enumerate(parts[l]): G.add_node((l,i))
    for v in VIA:
        if v['net']!=net: continue
        c=Point(v['x'],v['y']).buffer(v['d']/2); t=[(l,i) for l in parts for i,p in enumerate(parts[l]) if p.intersects(c)]
        for a in t[1:]: G.add_edge(t[0],a)
    for r,f in FP.items():
        for q in f['pads']:
            if q['net']==net and q['type']=='thru_hole':
                c=padpoly(q); t=[(l,i) for l in parts for i,p in enumerate(parts[l]) if p.intersects(c)]
                for a in t[1:]: G.add_edge(t[0],a)
    out=[]
    for c in nx.connected_components(G):
        pads=sorted({r+'.'+q['num'] for r,f in FP.items() for q in f['pads'] if q['net']==net for l,i in c if onlayer(q,l) and parts[l][i].intersects(padpoly(q))})
        out.append(pads)
    return out
if __name__=='__main__':
    for c in comps('1V1',box(203.5,121.85,203.8,122.55)): print(len(c),c)
