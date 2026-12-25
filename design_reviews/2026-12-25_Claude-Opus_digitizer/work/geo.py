from kp import *
import math
x=pcb()
def num(l,i): return float(l[i])
FP={}
for f in kids(x,'footprint'):
    at=kid(f,'at'); X,Y=float(at[1]),float(at[2]); R=float(at[3]) if len(at)>3 else 0.
    ref=[p[2] for p in kids(f,'property') if p[1]=='Reference'][0]
    lay=kid(f,'layer')[1]
    pads=[]
    a=math.radians(R)
    for p in kids(f,'pad'):
        pa=kid(p,'at'); px,py=float(pa[1]),float(pa[2]); pr=float(pa[3]) if len(pa)>3 else 0.
        gx=X+px*math.cos(a)+py*math.sin(a); gy=Y-px*math.sin(a)+py*math.cos(a)
        s=kid(p,'size'); n=kid(p,'net'); 
        net=(n[-1] if n else '')
        d=kid(p,'drill'); 
        pads.append(dict(num=p[1],type=p[2],shape=p[3],x=gx,y=gy,rot=pr,w=float(s[1]),h=float(s[2]),net=net,layers=kid(p,'layers')[1:],drill=d[1:] if d else None,zc=(kid(p,'zone_connect') or [0,None])[1],raw=p))
    FP[ref]=dict(x=X,y=Y,r=R,layer=lay,pads=pads,raw=f,name=f[1])
SEG=[]
for s in kids(x,'segment'):
    a,b=kid(s,'start'),kid(s,'end'); SEG.append(dict(x1=num(a,1),y1=num(a,2),x2=num(b,1),y2=num(b,2),w=num(kid(s,'width'),1),layer=kid(s,'layer')[1],net=kid(s,'net')[1]))
ARC=kids(x,'arc')
VIA=[]
for v in kids(x,'via'):
    a=kid(v,'at'); VIA.append(dict(x=num(a,1),y=num(a,2),d=num(kid(v,'size'),1),h=num(kid(v,'drill'),1),net=kid(v,'net')[1],layers=kid(v,'layers')[1:],raw=v))
NETN={n[1]:n[2] for n in kids(x,'net') if len(n)>2}
for l in (SEG,VIA):
    for s in l: s['net']=NETN.get(s['net'],s['net'])
ZON=[]
for z in kids(x,'zone'):
    nn=(kid(z,'net_name') or [0,''])[1]; n=kid(z,'net'); 
    if n and not nn: nn=NETN.get(n[1],n[1])
    lays=(kid(z,'layers') or kid(z,'layer') or [0])[1:]
    ZON.append(dict(net=nn,layers=lays,name=(kid(z,'name') or [0,''])[1],prio=(kid(z,'priority') or [0,0])[1],keep=kid(z,'keepout'),poly=[[ (float(q[1]),float(q[2])) for q in kids(kid(pp,'pts'),'xy')] for pp in kids(z,'polygon')],
      fill=[(kid(fp,'layer')[1],[(float(q[1]),float(q[2])) for q in kids(kid(fp,'pts'),'xy')]) for fp in kids(z,'filled_polygon')],conn=kid(z,'connect_pads'),raw=z))
def pad(ref,n): return [p for p in FP[ref]['pads'] if p['num']==n]
