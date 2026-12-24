from gbr import *
from collections import defaultdict,Counter
b,f=board();c=cpl()
fp=load('F_Paste');fm=load('F_Mask');bm=load('B_Mask');bp=load('B_Paste');H_=drills('PTH')+drills('NPTH')
by=defaultdict(list)
for o in fp: by[o['C']].append(o)
print('paste comps not placed:',[k for k in by if k not in c]); print('placed without paste',[k for k in c if k not in by])
print('B paste',Counter(o['C'] for o in bp))
bad=0
def ov(poly,objs,s=100):
    x0,y0,x1,y1=bb(poly);w=int((x1-x0+.4)*s)+1;h=int((y1-y0+.4)*s)+1
    def r(ps):
        im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im)
        for p in ps:d.polygon([((x-x0+.2)*s,(y-y0+.2)*s) for x,y in p],fill=255)
        return np.array(im)>0
    P0=r([poly]);Q=r([o['poly'] for o in objs]);return (P0&Q).sum()/P0.sum(), (Q&~P0).sum()/s/s
def padpoly(p,F):
    a=math.radians(p['a']); w,h=p['w']/2,p['h']/2
    if p['shape']=='custom': return None
    if p['shape']=='circle': return circ(p['x'],p['y'],w)
    return [(p['x']+u*math.cos(a)-v*math.sin(a),p['y']+u*math.sin(a)+v*math.cos(a)) for u,v in((-w,-h),(w,-h),(w,h),(-w,h))]
rows=[]
for r in f:
    F=f[r]; cop=[p for p in F['pads'] if 'F.Cu' in p['layers'] or '*.Cu' in p['layers']]
    seen={}
    for p in cop:
        pp=padpoly(p,F)
        if not pp: pp=circ(p['x'],p['y'],.1)
        if p['n'] and p['type']=='smd':
            near=[o for o in fp if o['C']==r]; cov,_=ov(pp,near) if near else (0,0)
            mcov,_=ov(pp,[o for o in fm if abs(bb(o['poly'])[0]-p['x'])<6 and abs(bb(o['poly'])[1]-p['y'])<6])
            rows.append((r,p['n'],p['w'],p['h'],round(cov,2),round(mcov,2)))
g=defaultdict(list)
for r,n,w,h,cv,m in rows:
    g[(f[r]['name'].split(':')[-1])].append((cv,m,r,n,w,h))
for k,v in g.items(): print(k,'paste cover min %.2f max %.2f'%(min(v)[0],max(v)[0]),'mask min %.2f'%min(q[1] for q in v), 'LOW:' ,sorted(set((q[3],q[4],q[5],q[0]) for q in v if q[0]<.8))[:8])
# vias in pads / paste on holes
print('--- paste over holes')
cnt=defaultdict(Counter)
for x,y,d,_,t in H_:
    for o in fp:
        x0,y0,x1,y1=bb(o['poly'])
        if x0-.5<x<x1+.5 and y0-.5<y<y1+.5:
            if inside((x,y),o['poly']) : cnt[o['C']][(d,'in')]+=1
            else:
                e=min(seg((x,y),o['poly'][i-1],o['poly'][i]) for i in range(len(o['poly'])))
                if e<d/2: cnt[o['C']][(d,'edge')]+=1
for k,v in sorted(cnt.items()):print(k,dict(v))
# holes in mask openings
print('--- holes open in mask'); 
for nm,ob in(('F',fm),('B',bm)):
    cc=Counter()
    for x,y,d,_,t in H_:
        for o in ob:
            if inside((x,y),o['poly']): cc[(o['C'],d)]+=1;break
    print(nm,dict(cc))
