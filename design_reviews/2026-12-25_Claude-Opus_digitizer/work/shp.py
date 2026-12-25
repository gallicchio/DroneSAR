# shapely copper of a net on a layer: tracks, pads, vias, zone fills
from geo import *
from shapely.geometry import Polygon,LineString,Point,box
from shapely.affinity import rotate,translate
from shapely.ops import unary_union
def padpoly(q):
    # pad rot is absolute angle in file
    if q['shape'] in('circle',): return Point(q['x'],q['y']).buffer(q['w']/2)
    g=box(-q['w']/2,-q['h']/2,q['w']/2,q['h']/2)
    if q['shape']=='custom':
        ps=[g]
        for pr in kids(kid(q['raw'],'primitives'),'gr_poly'):
            P=[(float(a[1]),float(a[2])) for a in kids(kid(pr,'pts'),'xy')]; ps.append(Polygon(P).buffer(float(kid(pr,'width')[1])/2 if kid(pr,'width') else 0))
        g=unary_union(ps)
    g=rotate(g,-q['rot'],origin=(0,0)); return translate(g,q['x'],q['y'])
def onlayer(q,l): return any(a==l or (a=='*.Cu') or (a=='F&B.Cu' and l in('F.Cu','B.Cu')) for a in q['layers'])
def copper(net,layer,zones=True):
    g=[]
    for s in SEG:
        if s['net']==net and s['layer']==layer: g.append(LineString([(s['x1'],s['y1']),(s['x2'],s['y2'])]).buffer(s['w']/2) if (s['x1'],s['y1'])!=(s['x2'],s['y2']) else Point(s['x1'],s['y1']).buffer(s['w']/2))
    for v in VIA:
        if v['net']==net: g.append(Point(v['x'],v['y']).buffer(v['d']/2))
    for f in FP.values():
        for q in f['pads']:
            if q['net']==net and onlayer(q,layer): g.append(padpoly(q))
    if zones:
        for z in ZON:
            if z['net']==net:
                for l,P in z['fill']:
                    if l==layer: g.append(Polygon(P).buffer(0))
    return unary_union(g)
