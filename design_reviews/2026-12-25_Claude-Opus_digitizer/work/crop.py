from shp import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, sys
def crop(x0,y0,x1,y1,layer,fn,dpi=80,names=True):
    nets=sorted({q['net'] for f in FP.values() for q in f['pads']}|{s['net'] for s in SEG})
    cm=plt.get_cmap('tab20'); fig,a=plt.subplots(figsize=(13,13*(y1-y0)/(x1-x0))); B=box(x0,y0,x1,y1); k=0
    for n in nets:
        if not n: continue
        g=copper(n,layer).intersection(B)
        if g.is_empty: continue
        c='0.8' if n=='GND' else cm(k%20); k+= n!='GND'
        for p in (g.geoms if hasattr(g,'geoms') else [g]):
            if p.geom_type!='Polygon': continue
            a.fill(*p.exterior.xy,color=c,lw=0)
            for h in p.interiors: a.fill(*h.xy,color='w')
            if n!='GND' and p.area>.12 and names: q=p.representative_point(); a.text(q.x,q.y,n,fontsize=7,ha='center')
    for v in VIA:
        if B.contains(Point(v['x'],v['y'])): a.add_patch(plt.Circle((v['x'],v['y']),v['h']/2,color='k'))
    for r,f in FP.items():
        for q in f['pads']:
            if q['num'] and onlayer(q,layer) and B.contains(Point(q['x'],q['y'])):
                g=padpoly(q); a.plot(*(g.exterior.xy),color='r',lw=.7); a.text(q['x'],q['y'],r+'.'+q['num'],fontsize=6,color='b',ha='center',va='center')
    a.set_xlim(x0,x1);a.set_ylim(y1,y0);a.set_aspect('equal');a.grid(alpha=.3);plt.tight_layout();plt.savefig(fn,dpi=dpi);plt.close()
if __name__=='__main__':
    crop(190,103,206,116,'F.Cu','img/c_u7.png')
    crop(164,116,192,133,'F.Cu','img/c_u1.png')
