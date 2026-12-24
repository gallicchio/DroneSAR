from gbr import *
from collections import Counter,defaultdict
b,f=board()
L=['F_Cu','In1_Cu','In2_Cu','In3_Cu','In4_Cu','B_Cu']
hs=drills('PTH');nh=drills('NPTH')
allp={(round(p['x'],3),round(p['y'],3)):(r,p['n'],p['net']) for r,F in f.items() for p in F['pads'] if p['drill']}
bv=[(float(g(v,'at')[1])-150,158-float(g(v,'at')[2]),float(g(v,'drill')[1]),g(v,'net')[-1]) for v in ga(b,'via')]
bh=bv+[(p['x'],p['y'],float(p['drill'][0]),p['net']) for F in f.values() for p in F['pads'] if p['drill']]
def near(a,S): return min(math.hypot(a[0]-s[0],a[1]-s[1])+(9 if abs(a[2]-s[2])>.001 else 0) for s in S)
print('holes drill',len(hs)+len(nh),'board',len(bh),'max mismatch',max(near(a,bh) for a in hs+nh),max(near(a,hs+nh) for a in bh))
E=load('Edge_Cuts');print('edge ends',Counter((round(q[0],3),round(q[1],3)) for o in E for q in (o['a'],o['b'])).most_common()[-1], bb(sum([o['poly'] for o in E],[])))
# board fills
Z=defaultdict(list)
for z in ga(b,'zone'):
    for fpg in ga(z,'filled_polygon'):
        ly=g(fpg,'layer')[1]; pts=[(float(p[1])-150,158-float(p[2])) for p in ga(g(fpg,'pts'),'xy')]; Z[ly].append((pts,(g(z,'net_name') or g(z,'net') or ['',''])[-1]))
print('zones',len(ga(b,'zone')),{k:len(v) for k,v in Z.items()},'unfilled',[ (g(z,'name'),g(z,'layer') or g(z,'layers')) for z in ga(b,'zone') if not ga(z,'filled_polygon')])
segs=defaultdict(list)
for s in ga(b,'segment'): segs[g(s,'layer')[1]].append((float(g(s,'width')[1]),[(float(g(s,k)[1])-150,158-float(g(s,k)[2])) for k in('start','end')]))
print('arcs',len(ga(b,'arc')),'min track',{k:min(w for w,_ in v) for k,v in segs.items()})
for l in L+['F_Mask','B_Mask','F_Paste','B_Paste','F_Silkscreen','B_Silkscreen']:
    o=load(l); a=bb(sum([q['poly'] for q in o],[])); im=ras(o)
    print(l,len(o),'extents',[round(v,3) for v in a],Counter(q['kind'] for q in o))
    if l in L:
        kl=l.replace('_','.')
        # rasterise board: tracks, zones, vias (pads via flashes excluded)
        bo=[dict(poly=p,pol=1) for p,_ in Z[kl]]
        for w,(s,e) in segs[kl]: bo.append(dict(poly=hull(circ(*s,w/2)+circ(*e,w/2)),pol=1))
        bi=ras(bo); miss=bi&~im; extra=im&~bi
        fl=ras([q for q in o if q['kind']=='flash']); ex2=extra&~fl
        from numpy import ndarray
        def er(m): return m[1:-1,1:-1]&m[:-2,1:-1]&m[2:,1:-1]&m[1:-1,:-2]&m[1:-1,2:]
        print('   board copper absent from gerber px',int(er(miss).sum()),'gerber not on board px',int(er(ex2).sum()))
        # drill holes in copper connect: copper to edge
        ys,xs=np.nonzero(im); X=xs/S-2;Y=H-2-ys/S
        em=ras1([(0.19,0.19),(99.81,.19),(99.81,57.81),(.19,57.81)])
        q=[r for r in o if (lambda B:B[0]<.19 or B[1]<.19 or B[2]>99.81 or B[3]>57.81)(bb(r['poly']))]
        print('   <0.19 of edge objs:',Counter((r['kind'],r['C']) for r in q),'min edge dist other',round(min(min(B[0],B[1],100-B[2],58-B[3]) for r in o if not(r['C'] or '').startswith('J') for B in [bb(r['poly'])]),3))
