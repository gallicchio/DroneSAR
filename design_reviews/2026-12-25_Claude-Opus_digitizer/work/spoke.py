from shp import *
Z={}
def fill(net,l):
    k=(net,l)
    if k not in Z: Z[k]=unary_union([Polygon(P).buffer(0) for z in ZON if z['net']==net for L,P in z['fill'] if L==l]+[LineString([(s['x1'],s['y1']),(s['x2'],s['y2'])]).buffer(s['w']/2) for s in SEG if s['net']==net and s['layer']==l and (s['x1'],s['y1'])!=(s['x2'],s['y2'])])
    return Z[k]
def spoke(r,num):
    for q in FP[r]['pads']:
        if q['num']!=num or not q['net']: continue
        g=padpoly(q); out={}
        for l in ['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']:
            if not onlayer(q,l) and not (q['type']=='thru_hole'): continue
            f=fill(q['net'],l)
            if f.is_empty: continue
            ring=g.buffer(.12).exterior; out[l]=round(ring.intersection(f).length,2)
        nv=sum(1 for v in VIA if v['net']==q['net'] and g.buffer(.05).contains(Point(v['x'],v['y'])))
        print(r,num,q['net'],'perim %.1f'%g.exterior.length,'copper across the edge mm:',out,'vias in pad',nv,'zone_connect',q['zc'])
for r,n in [('J1','1'),('J1','2'),('F1','1'),('F1','2'),('Q1','2'),('Q1','3'),('R102','1'),('R102','2'),('D1','1'),('D1','2'),('C101','1'),('C101','2'),('C102','1'),('C102','2'),('C103','2'),('C104','2'),('U1','2'),('U1','7'),('U1','8'),('D2','1'),('D2','2'),('L1','1'),('L1','2'),('C112','2'),('C113','2'),('C114','2'),('C115','2'),('FB1','1'),('FB1','2'),('U7','5'),('U7','6'),('U7','8'),('C202','2'),('U2','4'),('U2','6'),('L2','2'),('C204','2'),('C205','2'),('C206','2'),('U3','4'),('U3','6'),('C304','2'),('C305','2'),('J2','37'),('J2','38'),('J2','39'),('J2','35'),('J2','36'),('J2','19'),('J2','3'),('U4','2'),('U5','2'),('U6','2'),('J5','1'),('J5','6'),('J4','A12')]: spoke(r,n)
