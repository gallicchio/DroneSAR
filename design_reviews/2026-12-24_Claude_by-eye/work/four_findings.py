"""Check the four rank C findings on the board file: vias near the frames' lands, FL2's ground, J20's pins, the texts on each side."""
import sys, os, math
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),*['..']*3)); sys.path[:0]=[R+'/tools',R+'/head/gen']
import board_info as BI
from sexp import parse,kids,kid,val
d=parse(open(BI.PCB,encoding='utf-8').read())[0]
names={val(n,1):val(n,2) for n in kids(d,'net')}
net=lambda s:(lambda n:names.get(n,n))(val(kid(s,'net'),1)) if kid(s,'net') else ''
f=lambda n,i:float(val(n,i))
vias=[(f(kid(v,'at'),1),f(kid(v,'at'),2),f(kid(v,'size'),1),net(v)) for v in kids(d,'via')]
pads={}
for fp in kids(d,'footprint'):
    ref=next((val(p,2) for p in kids(fp,'property') if val(p)=='Reference'),'')
    at=kid(fp,'at'); a=math.radians(f(at,3) if len(at)>3 else 0)
    for p in kids(fp,'pad'):
        q=kid(p,'at'); s=kid(p,'size'); x,y=f(q,1),f(q,2)
        ang=f(q,3) if len(q)>3 else 0
        pads.setdefault(ref,[]).append((val(p,1),val(p,2),f(at,1)+x*math.cos(a)+y*math.sin(a),f(at,2)-x*math.sin(a)+y*math.cos(a),f(s,1),f(s,2),math.radians(ang),net(p)))
def gap(v,p):                                   # via copper to a rectangular pad
    dx,dy=v[0]-p[2],v[1]-p[3]; c,s=math.cos(p[6]),math.sin(p[6])
    u,w=dx*c-dy*s,dx*s+dy*c
    return math.hypot(max(abs(u)-p[4]/2,0),max(abs(w)-p[5]/2,0))-v[2]/2
out=[]
for sh in ('SH1','SH2','SH3'):
    for v in vias:
        if v[3]=='GND': continue
        g,p=min((gap(v,p),p[0]) for p in pads[sh])
        if g<0.35: out.append((round(g,3),sh,v))
for o in sorted(out): print('via near frame',o)
for sh in ('SH1','SH2','SH3'): print(sh,len(pads[sh]),'lands; sizes',sorted({(p[4],p[5]) for p in pads[sh]}), 'x %.2f..%.2f y %.2f..%.2f'%(min(p[2] for p in pads[sh]),max(p[2] for p in pads[sh]),min(p[3] for p in pads[sh]),max(p[3] for p in pads[sh])))
g=[(p[2],p[3]) for q in pads.values() for p in q if p[1]=='thru_hole' and p[7]=='GND']+[(v[0],v[1]) for v in vias if v[3]=='GND']
for p in pads['FL2']: print('FL2',p[0],p[1],round(p[2],2),round(p[3],2),p[4],p[5],p[7],'nearest ground holes',[round(x,2) for x in sorted(math.hypot(a-p[2],b-p[3]) for a,b in g)[:5]])
print('J20',{p[0]:p[7] for p in pads['J20'] if p[0] in ('1','2','35','36','37','38','39','40')})
for t in kids(d,'gr_text'):
    s=val(t,1)
    if any(k in s.lower() for k in ('v12','load','air','26 v','dbm','antenna')): print(val(kid(t,'layer'),1),repr(s))
