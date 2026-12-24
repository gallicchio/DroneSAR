from lib import *
import numpy as np
from PIL import Image,ImageDraw
G=P+'order/gerbers/DroneSAR-C-'
def circ(x,y,r,n=24): return [(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n)) for i in range(n)]
def hull(p):
    p=sorted(set((round(a,6),round(b,6)) for a,b in p))
    def h(q):
        o=[]
        for a in q:
            while len(o)>1 and (o[-1][0]-o[-2][0])*(a[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(a[0]-o[-2][0])<=0:o.pop()
            o.append(a)
        return o
    a=h(p);c=h(p[::-1]);return a[:-1]+c[:-1]
def load(name):
    """objects: dict(poly, pol, C, P, N, kind, ap)"""
    t=open(G+name+'.gbr').read(); ap={};mac={}
    for m in re.finditer(r'%AM(\w+)\*\n(.*?)%\n',t,re.S): mac[m.group(1)]=m.group(2)
    t2=re.sub(r'%AM(\w+)\*\n(.*?)%\n','',t,flags=re.S)
    def shape(d):
        n,a=d; v=[float(q) for q in a.split('X')] if a else []
        if n=='C': return circ(0,0,v[0]/2)
        if n=='R': w,h=v[0]/2,v[1]/2; return [(-w,-h),(w,-h),(w,h),(-w,h)]
        if n=='O':
            w,h=v[0],v[1]; r=min(w,h)/2; dx,dy=w/2-r,h/2-r; return hull(circ(-dx,-dy,r)+circ(dx,dy,r))
        if n=='RoundRect': return hull(sum([circ(v[1+2*i],v[2+2*i],v[0]) for i in range(4)],[]))
        if n.startswith('FreePoly'):
            q=[x for x in re.sub(r'\s','',mac[n]).rstrip('*').split(',')]; k=int(q[2]); c=[float(x) for x in q[3:3+2*(k+1)]]
            a=math.radians(v[0]); return [(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)) for x,y in zip(c[::2],c[1::2])]
        raise Exception(n)
    objs=[];cur=None;x=y=0;reg=None;pol=1;at={};mode='G01'
    for tok in re.findall(r'%[^%]*%|[^*%]+\*',t2):
        s=tok.strip()
        if s.startswith('%'):
            s=s.strip('%')
            for q in s.split('*'):
                q=q.strip()
                if q.startswith('ADD'):
                    m=re.match(r'ADD(\d+)([A-Za-z_]\w*),?(.*)',q); ap[m.group(1)]=(m.group(2),m.group(3))
                elif q=='LPD':pol=1
                elif q=='LPC':pol=0
                elif q.startswith('TO.'):
                    k,_,v=q[3:].partition(','); at[k]=v
                elif q=='TD': at={}
                elif q.startswith('TD.O') or q.startswith('TD.'): at.pop(q[4:],None)
            continue
        s=s.rstrip('*').strip()
        if s.startswith('G04'): continue
        if s=='G36': reg=[];continue
        if s=='G37':
            for r in reg:
                if len(r)>2: objs.append(dict(poly=r,pol=pol,kind='region',**{k:at.get(k) for k in 'CPN'}))
            reg=None;continue
        if s in('G01','G02','G03'): mode=s;continue
        m=re.match(r'^D(\d+)$',s)
        if m and int(m.group(1))>=10: cur=m.group(1);continue
        m=re.match(r'(G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])$',s)
        if not m: continue
        if m.group(1): mode=m.group(1)
        nx=int(m.group(2))/1e6 if m.group(2) else x; ny=int(m.group(3))/1e6 if m.group(3) else y; d=m.group(6)
        if d=='2':
            if reg is not None: reg.append([(nx,ny)])
        elif d=='1':
            pts=[(x,y),(nx,ny)]
            if mode!='G01':
                cx=x+int(m.group(4) or 0)/1e6; cy=y+int(m.group(5) or 0)/1e6; r=math.hypot(x-cx,y-cy)
                a0=math.atan2(y-cy,x-cx);a1=math.atan2(ny-cy,nx-cx)
                if mode=='G03' and a1<=a0+1e-9:a1+=2*math.pi
                if mode=='G02' and a1>=a0-1e-9:a1-=2*math.pi
                k=16; pts=[(cx+r*math.cos(a0+(a1-a0)*i/k),cy+r*math.sin(a0+(a1-a0)*i/k)) for i in range(k+1)]
            if reg is not None: reg[-1]+=pts[1:]
            else:
                sh=shape(ap[cur])
                for a,b in zip(pts,pts[1:]): objs.append(dict(poly=hull([(a[0]+u,a[1]+v) for u,v in sh]+[(b[0]+u,b[1]+v) for u,v in sh]),pol=pol,kind='draw',ap=ap[cur],a=a,b=b,**{k:at.get(k) for k in 'CPN'}))
        else:
            objs.append(dict(poly=[(nx+u,ny+v) for u,v in shape(ap[cur])],pol=pol,kind='flash',ap=ap[cur],x=nx,y=ny,**{k:at.get(k) for k in 'CPN'}))
        x,y=nx,ny
    return objs
S=50; W,H=104,62   # px/mm, margin 2mm
def ras(objs,sel=lambda o:True,s=S):
    im=Image.new('L',(W*s,H*s),0);d=ImageDraw.Draw(im)
    for o in objs:
        if sel(o): d.polygon([((x+2)*s,(H-2-y)*s) for x,y in o['poly']],fill=255 if o['pol'] else 0)
    return np.array(im)>0
def ras1(poly,s=S): return ras([dict(poly=poly,pol=1)],s=s)
def px(x,y,s=S): return int((H-2-y)*s),int((x+2)*s)
def drills(n):
    tl={};c=None;h=[]
    for l in open(G+n+'.drl'):
        m=re.match(r'T(\d+)C([\d.]+)',l)
        if m: tl[m.group(1)]=float(m.group(2));continue
        m=re.match(r'T(\d+)$',l.strip())
        if m:c=m.group(1);continue
        m=re.match(r'X(-?[\d.]+)Y(-?[\d.]+)(.*)',l)
        if m:h.append((float(m.group(1)),float(m.group(2)),tl[c],m.group(3).strip(),c))
    return h
def seg(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L))
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def inside(p,q):
    c=False
    for i in range(len(q)):
        a,b=q[i-1],q[i]
        if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]: c=not c
    return c
def pdist(A,B):
    if any(inside(p,B) for p in A) or any(inside(p,A) for p in B): return 0
    return min(min(seg(p,B[i-1],B[i]) for p in A for i in range(len(B))),min(seg(p,A[i-1],A[i]) for p in B for i in range(len(A))))
def bb(p): xs=[a for a,_ in p];ys=[b for _,b in p];return min(xs),min(ys),max(xs),max(ys)
